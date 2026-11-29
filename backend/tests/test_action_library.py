"""Tests for evidence-filtered indoor Action Library API content."""

import json
from datetime import date

import pytest

from backend.app.api.v1.actions import get_indoor_action_library
from backend.app.api.v1 import context as context_api
from backend.app.schemas.air_quality import NormalizedObservation, PollutantReading, ProviderResponse
from backend.app.schemas.common import PollutantType, ProvenanceLabel, StandardUnit
from backend.app.services.air_quality_sharing import air_quality_shareability
from backend.app.main import app
from backend.app.services.action_library import get_reviewed_indoor_actions


def _observation(**updates):
    values = {
        "provider": "Open-Meteo",
        "source_identity": "Open-Meteo Air Quality API / CAMS Global",
        "observation_timestamp": "2026-11-25T09:00:00+05:30",
        "retrieval_timestamp": "2026-11-25T03:30:00+00:00",
        "readings": {PollutantType.PM2_5: PollutantReading(
            pollutant=PollutantType.PM2_5, value=30.0, unit=StandardUnit.UG_M3,
        )},
        "provenance": ProvenanceLabel.MODELLED,
        "spatial_resolution": "CAMS Global model grid",
        "data_quality_status": "live provider payload validated; modelled current",
        "is_live": True,
        "is_archived_fixture": False,
    }
    values.update(updates)
    return NormalizedObservation(**values)


def test_current_indoor_actions_have_source_checked_evidence():
    result = get_reviewed_indoor_actions(as_of=date(2026, 11, 25))

    assert result.schema_version == "1.0"
    assert result.library_version == "1.0.0"
    assert len(result.actions) == 7
    for action in result.actions:
        assert action.category == "indoor"
        assert action.review_status == "source-checked"
        assert action.current_applicability == "not_assessed"
        assert action.evidence
        assert all(source.review_status == "source-checked" for source in action.evidence)


def test_action_library_service_excludes_unreviewed_or_unresolved_rows(tmp_path):
    action_path = tmp_path / "actions.json"
    source_path = tmp_path / "sources.json"
    action_path.write_text(json.dumps({
        "library_version": "test-v1",
        "actions": [
            {
                "id": "act_in_001", "category": "indoor", "trigger": "AQI threshold",
                "preconditions": [], "exclusions": [], "safety_flags": [],
                "evidence_ids": ["src_ok"], "english_text": "Supported text", "hindi_text": "समर्थित",
                "review_status": "source-checked", "review_date": "2026-11-24",
            },
            {
                "id": "act_in_002", "category": "indoor", "trigger": "AQI threshold",
                "preconditions": [], "exclusions": [], "safety_flags": [],
                "evidence_ids": ["src_missing"], "english_text": "Unsupported text", "hindi_text": "असमर्थित",
                "review_status": "source-checked", "review_date": "2026-11-24",
            },
            {
                "id": "act_in_003", "category": "indoor", "trigger": "AQI threshold",
                "preconditions": [], "exclusions": [], "safety_flags": [],
                "evidence_ids": ["src_ok"], "english_text": "Unreviewed text", "hindi_text": "असमीक्षित",
                "review_status": "unreviewed", "review_date": "2026-11-24",
            },
            {
                "id": "act_out_001", "category": "outdoor", "trigger": "AQI threshold",
                "preconditions": [], "exclusions": [], "safety_flags": [],
                "evidence_ids": ["src_ok"], "english_text": "Outdoor", "hindi_text": "बाहरी",
                "review_status": "source-checked", "review_date": "2026-11-24",
            },
        ],
    }), encoding="utf-8")
    source_path.write_text(json.dumps({"sources": [{
        "source_id": "src_ok", "title": "Public source", "publisher": "Publisher",
        "url": "https://example.test/source", "licence_terms": "Public reference",
        "review_status": "source-checked", "expires_on": None,
    }]}), encoding="utf-8")

    result = get_reviewed_indoor_actions(
        action_library_path=action_path,
        source_registry_path=source_path,
        as_of=date(2026, 11, 25),
    )

    assert [action.action_id for action in result.actions] == ["act_in_001"]


def test_action_library_api_route_and_openapi_contract_are_mounted():
    result = get_indoor_action_library()
    openapi = app.openapi()

    assert result.actions
    assert "/api/v1/action-library/indoor" in openapi["paths"]
    assert openapi["paths"]["/api/v1/action-library/indoor"]["get"]["responses"]["200"]


def test_action_library_service_fails_closed_on_malformed_registry(tmp_path):
    malformed = tmp_path / "malformed.json"
    malformed.write_text("[not-an-object]", encoding="utf-8")
    with pytest.raises(ValueError, match="unavailable or malformed"):
        get_reviewed_indoor_actions(action_library_path=malformed)


def test_air_card_sharing_requires_live_approved_source_and_pm25():
    approved = air_quality_shareability(_observation())
    assert approved.shareable is True
    assert approved.reason == "approved_source_terms"
    assert approved.source_id == "src_open_meteo_data_license"
    assert approved.licence_url == "https://open-meteo.com/en/license"

    assert air_quality_shareability(_observation(is_live=False)).reason == "not_live"
    assert air_quality_shareability(_observation(is_archived_fixture=True)).reason == "archived_fixture"
    assert air_quality_shareability(_observation(data_quality_status="stale provider data")).reason == "stale_or_degraded"
    assert air_quality_shareability(_observation(provider="Other Provider")).reason == "source_not_approved"
    assert air_quality_shareability(_observation(source_identity="unknown provider")).reason == "source_not_approved"
    assert air_quality_shareability(_observation(provenance=ProvenanceLabel.FORECAST)).reason == "source_not_approved"
    pm10_only = {PollutantType.PM10: PollutantReading(
        pollutant=PollutantType.PM10, value=55.0, unit=StandardUnit.UG_M3,
    )}
    assert air_quality_shareability(_observation(readings=pm10_only)).reason == "pm25_unavailable"


def test_observation_api_marks_only_supported_live_source_as_shareable(monkeypatch):
    class ControlledService:
        def get_locality(self, locality_id):
            return {"id": locality_id}

        async def get_current_observation(self, locality_id):
            return ProviderResponse(
                success=True,
                data=_observation(),
                provider_identity="Open-Meteo",
                retrieval_timestamp="2026-11-25T03:30:00+00:00",
            )

    monkeypatch.setattr(context_api, "air_quality_service", ControlledService())
    operation = context_api.get_observation("loc_delhi_central")
    with pytest.raises(StopIteration) as completed:
        operation.send(None)
    response = completed.value.value

    assert response.shareability.shareable is True
    assert response.shareability.source_id == "src_open_meteo_data_license"
