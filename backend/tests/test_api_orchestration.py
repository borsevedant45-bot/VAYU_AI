"""HTTP contract tests using controlled provider responses, never live data."""

from datetime import datetime, timedelta, timezone
import os
import sys

import httpx
import pytest

from backend.app.integrations import service as integration_service
from backend.app.main import app
from backend.app.schemas.air_quality import (
    HourlyForecastInterval,
    NormalizedForecast,
    ProviderResponse,
    ProviderUnavailableReason,
)
from backend.app.schemas.common import GeoCoordinates, PollutantType, ProvenanceLabel, StandardUnit
from backend.app.schemas.air_quality import PollutantReading
from backend.app.schemas.api import PlanGenerationRequest, PlanGenerationResponse, ProposedScheduleResult
from backend.app.schemas.claims import AbstentionReasonCode
from backend.app.services.orchestration import generate_plan


RUN_WINDOWS_ASGI_TESTS = os.environ.get("VAYU_RUN_WINDOWS_ASGI_TESTS") == "1"
SKIP_WINDOWS_ASGI_TESTS = sys.platform == "win32" and not RUN_WINDOWS_ASGI_TESTS
WINDOWS_ASGI_SKIP_REASON = (
    "Set VAYU_RUN_WINDOWS_ASGI_TESTS=1 when running outside the restricted Windows sandbox"
)


class ControlledAirQualityService:
    """A test double whose recorded values are explicitly fixture-only."""

    forecast_mode = "fixture"

    async def get_hourly_forecast(self, locality_id: str, hours: int = 24):
        now = datetime.now(timezone.utc)
        if self.forecast_mode == "outage":
            return ProviderResponse(
                success=False,
                error_code=ProviderUnavailableReason.TIMEOUT,
                error_message="controlled fixture timeout",
                provider_identity="fixture provider",
                retrieval_timestamp=now.isoformat(),
            )
        retrieval_timestamp = (
            (now - timedelta(days=2)).isoformat()
            if self.forecast_mode == "stale"
            else now.isoformat()
        )
        forecast = NormalizedForecast(
            provider="Open-Meteo",
            coordinates=GeoCoordinates(latitude=28.63, longitude=77.20),
            retrieval_timestamp=retrieval_timestamp,
            source_identity="open-meteo:air-quality-api; fixture test double",
            spatial_resolution="~45 km model grid (recorded fixture test double)",
            intervals=[
                HourlyForecastInterval(
                    timestamp=(now + timedelta(hours=index + 1)).isoformat(),
                    readings={PollutantType.PM2_5: PollutantReading(
                        pollutant=PollutantType.PM2_5,
                        value=40.0,
                        unit=StandardUnit.UG_M3,
                        averaging_period="1h",
                        status="fixture",
                    )},
                    provenance=ProvenanceLabel.FORECAST,
                )
                for index in range(hours)
            ],
            data_quality_status="fixture-only; contract test",
            is_live=False,
            is_archived_fixture=True,
        )
        return ProviderResponse(
            success=True, data=forecast, provider_identity="Open-Meteo",
            retrieval_timestamp=now.isoformat(),
        )

    async def get_current_observation(self, locality_id: str, **kwargs):
        now = datetime.now(timezone.utc).isoformat()
        return ProviderResponse(
            success=False,
            error_code=ProviderUnavailableReason.TIMEOUT,
            error_message="controlled fixture timeout",
            provider_identity="fixture provider",
            retrieval_timestamp=now,
        )

    def list_localities(self):
        return integration_service.DELHI_LOCALITIES

    def get_locality(self, locality_id: str):
        return integration_service.DELHI_LOCALITIES.get(locality_id)


@pytest.fixture
def controlled_service(monkeypatch):
    service = ControlledAirQualityService()
    monkeypatch.setattr(
        "backend.app.api.v1.context.air_quality_service", service,
    )
    monkeypatch.setattr("backend.app.api.v1.plans.air_quality_service", service)
    return service


@pytest.fixture
async def client():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client


@pytest.mark.asyncio
@pytest.mark.skipif(
    SKIP_WINDOWS_ASGI_TESTS,
    reason=WINDOWS_ASGI_SKIP_REASON,
)
async def test_locality_context_is_coarse_and_versioned(client, controlled_service):
    response = await client.get("/api/v1/localities/loc_delhi_central")
    assert response.status_code == 200
    payload = response.json()
    assert payload["schema_version"] == "1.0"
    assert payload["locality_id"] == "loc_delhi_central"
    assert payload["station"]["station_id"] == "site_0145"


@pytest.mark.asyncio
@pytest.mark.skipif(
    SKIP_WINDOWS_ASGI_TESTS,
    reason=WINDOWS_ASGI_SKIP_REASON,
)
async def test_provider_timeout_is_explicit_unavailable_not_empty_success(client, controlled_service):
    response = await client.get("/api/v1/air-quality/loc_delhi_central/observation")
    assert response.status_code == 503
    payload = response.json()
    assert payload["detail"]["code"] == "OBSERVATION_UNAVAILABLE"
    assert payload["detail"]["provider_reason"] == "TIMEOUT"


@pytest.mark.asyncio
@pytest.mark.skipif(
    SKIP_WINDOWS_ASGI_TESTS,
    reason=WINDOWS_ASGI_SKIP_REASON,
)
async def test_plan_uses_forecast_context_then_abstains_without_indoor_evidence(
    client, controlled_service,
):
    request = {
        "schema_version": "1.0",
        "profile_confirmed_by_adult": True,
        "profile": {
            "profile_id": "guest-profile",
            "locality_id": "loc_delhi_central",
            "station_id": "site_0145",
            "baseline_schedule": {
                "timeline_id": "day-1",
                "date": "2026-11-24",
                "timezone": "Asia/Kolkata",
                "intervals": [{
                    "interval_id": "day",
                    "start_minute": 0,
                    "end_minute": 1440,
                    "environment": "indoor",
                    "activity_category": "home_routine",
                    "title": "Home",
                    "is_fixed": True,
                }],
            },
        },
        "move_options": [],
        "household_budget_inr": 0,
        "jurisdiction": "IN-DL",
        "entity": "household",
    }
    response = await client.post("/api/v1/plans", json=request)
    assert response.status_code == 200
    payload = response.json()
    assert payload["schema_version"] == "1.0"
    assert payload["status"] == "abstained"
    assert "INDOOR_SCENARIO_UNCERTAIN" in payload["abstention"]["reason_codes"]
    assert payload["claims"] == []
    assert payload["receipts"] == []
    assert payload["data_context"]["is_fixture"] is True


@pytest.mark.asyncio
@pytest.mark.skipif(
    SKIP_WINDOWS_ASGI_TESTS,
    reason=WINDOWS_ASGI_SKIP_REASON,
)
async def test_incomplete_profile_is_rejected_before_provider_call(client, controlled_service):
    response = await client.post("/api/v1/profiles/validate", json={
        "schema_version": "1.0",
        "profile": {"profile_id": "guest-profile", "locality_id": "unknown"},
    })
    assert response.status_code == 422
    assert "detail" in response.json()


def test_orchestration_service_uses_explicit_fixture_abstention(controlled_service):
    request = PlanGenerationRequest.model_validate({
        "schema_version": "1.0",
        "profile_confirmed_by_adult": True,
        "profile": {
            "profile_id": "guest-profile",
            "locality_id": "loc_delhi_central",
            "baseline_schedule": {
                "timeline_id": "day-1", "date": "2026-11-24", "timezone": "Asia/Kolkata",
                "intervals": [{
                    "interval_id": "day", "start_minute": 0, "end_minute": 1440,
                    "environment": "indoor", "activity_category": "home_routine",
                    "title": "Home", "is_fixed": True,
                }],
            },
        },
        "move_options": [], "household_budget_inr": 0,
        "jurisdiction": "IN-DL", "entity": "household",
    })
    operation = generate_plan(request, controlled_service)
    with pytest.raises(StopIteration) as completed:
        operation.send(None)
    result = completed.value.value
    assert result.status == "abstained"
    assert result.data_context.is_fixture is True
    assert result.claims == []
    assert result.receipts == []
    assert result.external_model_used is False
    assert result.schedule.baseline == request.profile.baseline_schedule
    assert result.schedule.proposed is None
    assert result.schedule.status == "not_generated"
    assert result.schedule.validation_status == "not_attempted"
    assert result.schedule.constraint_references == []
    assert "INDOOR_SCENARIO_UNCERTAIN" in {
        reason.value for reason in result.schedule.reason_codes
    }


def test_provider_outage_is_unavailable_without_success_shaped_context(controlled_service):
    controlled_service.forecast_mode = "outage"
    request = _valid_plan_request()

    result = _complete_without_async_io(generate_plan(request, controlled_service))

    assert result.status == "unavailable"
    assert result.data_context.freshness_state == "unavailable"
    assert result.claims == []
    assert result.receipts == []
    assert result.schedule.baseline == request.profile.baseline_schedule
    assert result.schedule.proposed is None
    assert result.schedule.status == "not_generated"


def test_stale_fixture_forecast_abstains_and_never_mints_claims(controlled_service):
    controlled_service.forecast_mode = "stale"
    request = _valid_plan_request()

    result = _complete_without_async_io(generate_plan(request, controlled_service))

    assert result.status == "abstained"
    assert result.data_context.freshness_state == "stale"
    assert "FORECAST_STALE" in {reason.value for reason in result.abstention.reason_codes}
    assert result.claims == []
    assert result.receipts == []


def test_incomplete_timeline_is_rejected_at_versioned_request_boundary():
    payload = _valid_plan_payload()
    payload["profile"]["baseline_schedule"]["intervals"][0]["end_minute"] = 1439

    with pytest.raises(ValueError, match="end at midnight|1,440 minutes"):
        PlanGenerationRequest.model_validate(payload)


def test_plan_request_requires_explicit_schema_version():
    payload = _valid_plan_payload()
    payload.pop("schema_version")

    with pytest.raises(ValueError, match="schema_version"):
        PlanGenerationRequest.model_validate(payload)


def test_response_schema_rejects_success_without_validated_claims_and_receipts():
    with pytest.raises(ValueError, match="validated plans require claims and receipts"):
        PlanGenerationResponse.model_validate({
            "schema_version": "1.0",
            "status": "validated",
            "explanation": "Plan ready.",
            "data_context": {
                "locality_id": "loc_delhi_central",
                "freshness_state": "fresh",
                "data_quality_status": "valid",
                "is_live": True,
                "is_fixture": False,
            },
        })


def test_response_schema_rejects_proposed_timeline_without_independent_validation():
    request = _valid_plan_request()
    payload = {
        "schema_version": "1.0",
        "status": "abstained",
        "explanation": "Inputs are incomplete.",
        "abstention": {
            "configuration_version": "test",
            "reason_codes": ["INDOOR_SCENARIO_UNCERTAIN"],
            "reasons": ["Indoor data is unavailable."],
            "abstained": True,
        },
        "data_context": {
            "locality_id": request.profile.locality_id,
            "freshness_state": "unknown",
            "data_quality_status": "invalid",
            "is_live": False,
            "is_fixture": False,
        },
        "schedule": {
            "schedule_schema_version": "1.0",
            "status": "proposed",
                "feasibility_status": "feasible",
            "validation_status": "not_attempted",
            "baseline": request.profile.baseline_schedule.model_dump(mode="json"),
            "proposed": request.profile.baseline_schedule.model_dump(mode="json"),
            "unchanged_activity_ids": [],
            "modified_activity_ids": ["day"],
                "change_reasons": {"day": "A supported schedule move."},
            "reason_codes": [],
            "reasons": ["A schedule was proposed."],
            "constraint_references": ["FEASIBLE_WINDOWS"],
                "data_provenance": {
                    "locality_id": request.profile.locality_id,
                    "freshness_state": "unknown",
                    "data_quality_status": "invalid",
                    "is_live": False,
                    "is_fixture": False,
                },
        },
    }

    with pytest.raises(ValueError, match="proposed schedules require independent validation"):
        PlanGenerationResponse.model_validate(payload)


def test_schedule_contract_checks_activity_diff_and_fixed_commitments():
    baseline = PlanGenerationRequest.model_validate({
        **_valid_plan_payload(),
        "profile": {
            **_valid_plan_payload()["profile"],
            "baseline_schedule": {
                "timeline_id": "day-2", "date": "2026-11-24", "timezone": "Asia/Kolkata",
                "intervals": [
                    {"interval_id": "sleep", "start_minute": 0, "end_minute": 600,
                     "environment": "indoor", "activity_category": "sleep", "title": "Sleep", "is_fixed": True},
                    {"interval_id": "walk", "start_minute": 600, "end_minute": 660,
                     "environment": "outdoor", "activity_category": "exercise_leisure", "title": "Walk",
                     "feasible_window": {"start_minute": 660, "end_minute": 720}},
                    {"interval_id": "home", "start_minute": 660, "end_minute": 720,
                     "environment": "indoor", "activity_category": "home_routine", "title": "Home routine",
                     "feasible_window": {"start_minute": 600, "end_minute": 660}},
                    {"interval_id": "rest", "start_minute": 720, "end_minute": 1440,
                     "environment": "indoor", "activity_category": "home_routine", "title": "Rest"},
                ],
            },
        },
    }).profile.baseline_schedule
    proposed = baseline.model_copy(deep=True)
    proposed.intervals[1].start_minute = 660
    proposed.intervals[1].end_minute = 720
    proposed.intervals[2].start_minute = 600
    proposed.intervals[2].end_minute = 660
    proposed.intervals.sort(key=lambda interval: interval.start_minute)
    provenance = {
        "locality_id": "loc_delhi_central", "provider": "Fixture provider",
        "source_identity": "fixture:optimizer", "spatial_resolution": "fixture grid",
        "temporal_resolution_minutes": 60, "retrieval_timestamp": "2026-11-24T00:00:00+00:00",
        "freshness_state": "fresh", "data_quality_status": "valid", "provenance": "Modelled",
        "is_live": False, "is_fixture": True,
    }

    result = ProposedScheduleResult.model_validate({
        "status": "proposed", "feasibility_status": "feasible", "validation_status": "validated",
        "baseline": baseline.model_dump(mode="json"),
        "proposed": proposed.model_dump(mode="json"), "unchanged_activity_ids": ["sleep", "rest"],
        "modified_activity_ids": ["walk", "home"],
        "change_reasons": {"walk": "Moves within the confirmed window.", "home": "Swaps with the moved walk."},
        "reason_codes": [],
        "reasons": ["Deterministic optimizer moved two adjustable activities."],
        "constraint_references": ["FIXED_COMMITMENT_PRESERVATION", "FEASIBLE_WINDOWS"],
        "data_provenance": provenance,
    })
    assert result.validation_status == "validated"
    response_schedule = result.model_copy(update={
        "reason_codes": [AbstentionReasonCode.INDOOR_SCENARIO_UNCERTAIN],
    })

    with pytest.raises(ValueError, match="non-validated plans cannot expose a proposed schedule"):
        PlanGenerationResponse.model_validate({
            "status": "abstained", "explanation": "A plan cannot expose this proposal.",
            "abstention": {
                "configuration_version": "test", "reason_codes": ["INDOOR_SCENARIO_UNCERTAIN"],
                "reasons": ["Required indoor data is unavailable."], "abstained": True,
            },
            "data_context": provenance, "schedule": response_schedule.model_dump(mode="json"),
        })

    proposed = baseline.model_copy(deep=True)
    proposed.intervals[0].end_minute = 540
    proposed.intervals[1].start_minute = 600
    proposed.intervals[1].end_minute = 660
    proposed.intervals[2].start_minute = 540
    proposed.intervals[2].end_minute = 600
    proposed.intervals[3].start_minute = 660
    proposed.intervals.sort(key=lambda interval: interval.start_minute)
    with pytest.raises(ValueError, match="fixed activity"):
        ProposedScheduleResult.model_validate({
            "status": "proposed", "feasibility_status": "feasible", "validation_status": "validated",
            "baseline": baseline.model_dump(mode="json"),
            "proposed": proposed.model_dump(mode="json"), "unchanged_activity_ids": ["walk"],
            "modified_activity_ids": ["sleep", "home", "rest"],
            "change_reasons": {"sleep": "change", "home": "change", "rest": "change"},
            "reason_codes": [],
            "reasons": ["Attempted unsafe fixed change."], "constraint_references": ["FIXED_COMMITMENT_PRESERVATION"],
            "data_provenance": provenance,
        })


def test_openapi_exposes_versioned_golden_path_contracts():
    schema = app.openapi()
    paths = schema["paths"]

    assert "/api/v1/localities/{locality_id}" in paths
    assert "/api/v1/air-quality/{locality_id}/forecast" in paths
    assert "/api/v1/profiles/validate" in paths
    assert "/api/v1/plans" in paths
    assert "/api/v1/claims/{claim_id}" in paths
    assert "/api/v1/receipts/{receipt_id}" in paths
    assert "/api/v1/action-library/indoor" in paths
    assert "IndoorActionLibraryResponse" in schema["components"]["schemas"]
    assert "PlanGenerationRequest" in schema["components"]["schemas"]
    assert "PlanGenerationResponse" in schema["components"]["schemas"]
    assert "ClaimLookupResponse" in schema["components"]["schemas"]
    assert "RoutineTextRequest" in schema["components"]["schemas"]
    assert "schema_version" in schema["components"]["schemas"]["RoutineTextRequest"]["properties"]
    assert "schema_version" in schema["components"]["schemas"]["RoutineTextRequest"]["required"]
    assert "schema_version" in schema["components"]["schemas"]["PlanGenerationRequest"]["required"]
    assert "ProposedScheduleResult" in schema["components"]["schemas"]
    assert "schedule" in schema["components"]["schemas"]["PlanGenerationResponse"]["properties"]


@pytest.mark.asyncio
@pytest.mark.skipif(SKIP_WINDOWS_ASGI_TESTS, reason=WINDOWS_ASGI_SKIP_REASON)
async def test_indoor_action_library_http_returns_source_checked_entries(client):
    response = await client.get("/api/v1/action-library/indoor")

    assert response.status_code == 200
    payload = response.json()
    assert payload["schema_version"] == "1.0"
    assert len(payload["actions"]) == 7
    assert all(action["review_status"] == "source-checked" for action in payload["actions"])
    assert all(action["current_applicability"] == "not_assessed" for action in payload["actions"])


def _valid_plan_payload():
    return {
        "schema_version": "1.0",
        "profile_confirmed_by_adult": True,
        "profile": {
            "profile_id": "guest-profile",
            "locality_id": "loc_delhi_central",
            "baseline_schedule": {
                "timeline_id": "day-1",
                "date": "2026-11-24",
                "timezone": "Asia/Kolkata",
                "intervals": [{
                    "interval_id": "day",
                    "start_minute": 0,
                    "end_minute": 1440,
                    "environment": "indoor",
                    "activity_category": "home_routine",
                    "title": "Home",
                    "is_fixed": True,
                }],
            },
        },
        "move_options": [],
        "household_budget_inr": 0,
        "jurisdiction": "IN-DL",
        "entity": "household",
    }


def _valid_plan_request() -> PlanGenerationRequest:
    return PlanGenerationRequest.model_validate(_valid_plan_payload())


def _complete_without_async_io(operation):
    """Run the service coroutine synchronously; these fixture adapters do no I/O."""
    with pytest.raises(StopIteration) as completed:
        operation.send(None)
    return completed.value.value

