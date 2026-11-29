"""Application-level orchestration around provider and domain services."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.app.integrations.service import AirQualityService, LocalityRecord
from backend.app.schemas.api import (
    LocalityContextResponse,
    PlanDataContext,
    PlanGenerationRequest,
    PlanGenerationResponse,
    ProposedScheduleResult,
    ProfileValidationResponse,
    StationContext,
)
from backend.app.schemas.claims import AbstentionContext, AbstentionRecord
from backend.app.schemas.air_quality import NormalizedForecast, ProviderResponse
from backend.app.schemas.timeline import HouseholdProfile
from backend.app.services.abstention import evaluate_abstention


_ROOT = Path(__file__).resolve().parents[3]
_INDOOR_REGISTRY = _ROOT / "data" / "indoor_scenario_registry.json"
_OPTIMIZER_CONFIG = _ROOT / "data" / "optimizer_config.json"
_NO_PLAN_TEXT = "No safe or feasible alternative can be established from current verified inputs."
logger = logging.getLogger("vayu.api.orchestration")


class ApiOrchestrationError(ValueError):
    """A safe, user-correctable API orchestration failure."""

    def __init__(self, code: str, message: str, status_code: int):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def validate_profile(profile: HouseholdProfile, air_quality: AirQualityService) -> ProfileValidationResponse:
    """Validate coarse locality and the already-schema-checked complete timeline."""
    locality = air_quality.get_locality(profile.locality_id)
    if locality is None:
        raise ApiOrchestrationError("LOCALITY_NOT_FOUND", "Select a supported locality.", 404)
    if profile.station_id and profile.station_id != locality["station_id"]:
        raise ApiOrchestrationError(
            "STATION_LOCALITY_MISMATCH", "The selected station does not match the confirmed locality.", 422,
        )
    timeline = profile.baseline_schedule
    if timeline.timezone not in {"Asia/Kolkata", "UTC"}:
        raise ApiOrchestrationError(
            "TIMEZONE_UNSUPPORTED", "The timeline timezone is not supported for planning.", 422,
        )
    return ProfileValidationResponse(
        locality_id=profile.locality_id,
        timeline_date=timeline.date,
        timeline_timezone=timeline.timezone,
        interval_count=len(timeline.intervals),
    )


def locality_context(locality: LocalityRecord) -> LocalityContextResponse:
    """Build a station context while clearly exposing its unverified live access state."""
    coordinates = locality["coordinates"]
    return LocalityContextResponse(
        locality_id=locality["id"], name=locality["name"], zone=locality["zone"],
        station=StationContext(
            station_id=locality["station_id"], station_name=locality["station_name"],
            coordinates={"latitude": coordinates.latitude, "longitude": coordinates.longitude},
        ),
    )


def _indoor_evidence_available() -> bool:
    try:
        with _INDOOR_REGISTRY.open(encoding="utf-8") as handle:
            registry = json.load(handle)
        return registry.get("status") == "available" and bool(registry.get("scenarios"))
    except (OSError, json.JSONDecodeError, AttributeError):
        return False


def _requires_national_aqi(profile: HouseholdProfile) -> bool:
    return any(
        activity.environment.value == "outdoor"
        and activity.activity_category.value == "exercise_leisure"
        for activity in profile.baseline_schedule.intervals
    )


def _maximum_retrieval_age_minutes() -> int | None:
    try:
        with _OPTIMIZER_CONFIG.open(encoding="utf-8") as handle:
            config = json.load(handle)
        value = config.get("maximum_retrieval_age_minutes")
        return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None
    except (OSError, json.JSONDecodeError, AttributeError):
        return None


def _forecast_age_state(data: NormalizedForecast, now: datetime, maximum_age_minutes: int | None) -> str:
    if maximum_age_minutes is None:
        return "unknown"
    try:
        retrieved = datetime.fromisoformat(data.retrieval_timestamp.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return "unknown"
    if retrieved.tzinfo is None or retrieved.utcoffset() is None:
        return "unknown"
    age = now - retrieved
    if age < timedelta(0) or age > timedelta(minutes=maximum_age_minutes):
        return "stale"
    if not data.is_live or data.is_archived_fixture:
        return "unknown"
    return "fresh"


def _schedule_abstention(request: PlanGenerationRequest, data_context: PlanDataContext,
                         abstention: AbstentionRecord) -> ProposedScheduleResult:
    """Preserve the confirmed routine when safe optimizer inputs cannot be built."""
    return ProposedScheduleResult(
        status="not_generated",
        feasibility_status="not_evaluated",
        validation_status="not_attempted",
        baseline=request.profile.baseline_schedule,
        proposed=None,
        reason_codes=abstention.reason_codes,
        reasons=abstention.reasons,
        constraint_references=[],
        data_provenance=data_context,
    )


async def generate_plan(request: PlanGenerationRequest, air_quality: AirQualityService) -> PlanGenerationResponse:
    """Fetch provider forecast and fail closed where the reviewed model is incomplete."""
    validate_profile(request.profile, air_quality)
    try:
        provider_result: ProviderResponse = await air_quality.get_hourly_forecast(
            request.profile.locality_id, hours=24,
        )
    except Exception as exc:
        # Provider details and request/profile contents never enter API errors or logs.
        logger.warning("Plan provider retrieval failed (error_type=%s)", type(exc).__name__)
        provider_result = None

    now = datetime.now(timezone.utc)
    if provider_result is None or not provider_result.success or provider_result.data is None:
        abstention = evaluate_abstention(AbstentionContext(
            future_comparison=True, forecast_status="missing", coverage_minutes=0,
            indoor_scenario_required=any(
                activity.environment.value == "indoor"
                for activity in request.profile.baseline_schedule.intervals
            ),
            indoor_scenario_status="uncertain", policy_required=True,
            policy_status="unverified", data_quality_status="invalid", optimizer_status="unavailable",
            national_aqi_required=_requires_national_aqi(request.profile),
            national_aqi_status="unavailable" if _requires_national_aqi(request.profile) else "not_required",
        ))
        data_context = PlanDataContext(
            locality_id=request.profile.locality_id, freshness_state="unavailable",
            data_quality_status="provider unavailable", is_live=False, is_fixture=False,
        )
        return PlanGenerationResponse(
            status="unavailable", explanation=_NO_PLAN_TEXT, abstention=abstention,
            data_context=data_context,
            schedule=_schedule_abstention(request, data_context, abstention),
        )

    forecast = provider_result.data
    freshness = _forecast_age_state(forecast, now, _maximum_retrieval_age_minutes())
    indoor_required = any(
        activity.environment.value == "indoor"
        for activity in request.profile.baseline_schedule.intervals
    )
    indoor_available = _indoor_evidence_available()
    reason_context = AbstentionContext(
        future_comparison=True,
        forecast_status="fresh" if freshness == "fresh" else "stale" if freshness == "stale" else "missing",
        coverage_minutes=0,
        indoor_scenario_required=indoor_required,
        indoor_scenario_status="available" if indoor_available else "uncertain",
        unit_status="compatible",
        provenance_status="valid" if forecast.source_identity.strip() else "invalid",
        policy_required=True,
        policy_status="unverified",
        national_aqi_required=_requires_national_aqi(request.profile),
        national_aqi_status="unavailable" if _requires_national_aqi(request.profile) else "not_required",
        data_quality_status=("valid" if freshness == "fresh" and forecast.data_quality_status == "valid"
                             else "stale" if freshness == "stale" else "invalid"),
        optimizer_status="unavailable",
    )
    abstention = evaluate_abstention(reason_context)
    # Outdoor model forecasts do not establish an indoor concentration model or AQI.
    if not abstention.reason_codes:
        abstention = evaluate_abstention(reason_context.model_copy(update={
            "coverage_minutes": 0,
            "indoor_scenario_required": True,
            "indoor_scenario_status": "uncertain",
        }))
    elif indoor_required and not indoor_available:
        # Add the explicit indoor reason even when another gate also failed.
        from backend.app.schemas.claims import AbstentionReasonCode

        if AbstentionReasonCode.INDOOR_SCENARIO_UNCERTAIN not in abstention.reason_codes:
            abstention = evaluate_abstention(reason_context.model_copy(update={
                "indoor_scenario_required": True,
                "indoor_scenario_status": "uncertain",
            }))

    data_context = PlanDataContext(
        locality_id=request.profile.locality_id,
        provider=forecast.provider,
        source_identity=forecast.source_identity,
        spatial_resolution=forecast.spatial_resolution,
        temporal_resolution_minutes=60,
        retrieval_timestamp=forecast.retrieval_timestamp,
        freshness_state=freshness,
        data_quality_status=forecast.data_quality_status,
        provenance="Forecast",
        is_live=forecast.is_live,
        is_fixture=forecast.is_archived_fixture or not forecast.is_live,
    )
    return PlanGenerationResponse(
        status="abstained", explanation=_NO_PLAN_TEXT, abstention=abstention,
        data_context=data_context,
        schedule=_schedule_abstention(request, data_context, abstention),
    )
