"""
VAYU Air Quality Integrations Test Suite
Tests:
- Schema Invariants (unit check, range bounds, malformed timestamp, Open-Meteo provenance rule)
- In-memory TTL Safe Cache (expiry, eviction, no stale leakage)
- Open-Meteo Adapter Contract (fixture parsing, spatial resolution disclosure, error handling)
- CPCB Adapter Contract (fixture loading, is_live=False invariant, AUTH_REQUIRED state)
- OpenAQ Adapter Contract (AUTH_REQUIRED state, rate limit)
- Unified Service Hierarchy & Provenance Fallback
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
import copy
import time
import httpx
import pytest
from pydantic import ValidationError
from backend.app.integrations.cache import SafeAirQualityCache
from backend.app.integrations.cpcb import CpcbAirQualityAdapter
from backend.app.integrations.open_meteo import OpenMeteoAirQualityAdapter
from backend.app.integrations.openaq import OpenAqAirQualityAdapter
from backend.app.integrations.service import AirQualityService
from backend.app.schemas.air_quality import (
    NormalizedObservation,
    PollutantReading,
    ProviderUnavailableReason,
)
from backend.app.schemas.common import GeoCoordinates, PollutantType, ProvenanceLabel, StandardUnit


# ============================================================================
# 1. Schema Invariant & Payload Validation Tests
# ============================================================================

def test_valid_pollutant_reading():
    r = PollutantReading(
        pollutant=PollutantType.PM2_5,
        value=125.4,
        unit=StandardUnit.UG_M3,
        averaging_period="24h",
        sub_index=304,
    )
    assert r.value == 125.4
    assert r.unit == StandardUnit.UG_M3


def test_co_pollutant_accepts_mg_m3():
    r = PollutantReading(
        pollutant=PollutantType.CO,
        value=2.45,
        unit=StandardUnit.MG_M3,
        averaging_period="8h",
    )
    assert r.value == 2.45
    assert r.unit == StandardUnit.MG_M3


def test_normalized_co_rejects_unconverted_micrograms():
    with pytest.raises(ValidationError, match="normalized to mg/m³"):
        PollutantReading(
            pollutant=PollutantType.CO,
            value=2450.0,
            unit=StandardUnit.UG_M3,
            averaging_period="1h",
        )


def test_reject_invalid_pollutant_units():
    # PM2.5 must be µg/m³, not mg/m³
    with pytest.raises(ValidationError) as exc:
        PollutantReading(
            pollutant=PollutantType.PM2_5,
            value=125.4,
            unit=StandardUnit.MG_M3,
        )
    assert "must have unit µg/m³" in str(exc.value)


def test_reject_out_of_range_concentrations():
    # Negative value
    with pytest.raises(ValidationError) as exc:
        PollutantReading(
            pollutant=PollutantType.PM2_5,
            value=-5.0,
            unit=StandardUnit.UG_M3,
        )
    assert "out of realistic physical range" in str(exc.value)

    # Impossible physical value (> 1500 for PM2.5)
    with pytest.raises(ValidationError) as exc:
        PollutantReading(
            pollutant=PollutantType.PM2_5,
            value=2500.0,
            unit=StandardUnit.UG_M3,
        )
    assert "out of realistic physical range" in str(exc.value)


def test_reject_malformed_observation_timestamp():
    with pytest.raises(ValidationError) as exc:
        NormalizedObservation(
            provider="CPCB",
            source_identity="unit test payload",
            observation_timestamp="not-a-timestamp",
            retrieval_timestamp="2026-11-24T03:00:00Z",
            readings={
                PollutantType.PM2_5: PollutantReading(
                    pollutant=PollutantType.PM2_5, value=10, unit=StandardUnit.UG_M3
                )
            },
            provenance=ProvenanceLabel.OBSERVED,
            spatial_resolution="Station Point",
            data_quality_status="fixture",
        )
    assert "Invalid ISO 8601 observation_timestamp" in str(exc.value)


def test_open_meteo_never_labelled_observed_invariant():
    """MANDATORY INVARIANT: Open-Meteo values must never be labelled Observed."""
    with pytest.raises(ValidationError) as exc:
        NormalizedObservation(
            provider="Open-Meteo",
            source_identity="unit test payload",
            observation_timestamp="2026-11-24T08:30:00+05:30",
            retrieval_timestamp="2026-11-24T03:00:00Z",
            readings={
                PollutantType.PM2_5: PollutantReading(
                    pollutant=PollutantType.PM2_5, value=10, unit=StandardUnit.UG_M3
                )
            },
            provenance=ProvenanceLabel.OBSERVED,  # Prohibited!
            spatial_resolution="~45 km grid",
            data_quality_status="fixture",
        )
    assert "Open-Meteo values must never be labelled 'Observed'" in str(exc.value)


# ============================================================================
# 2. Safe Air Quality Cache Tests
# ============================================================================

def test_cache_fresh_hit_and_ttl_expiry():
    cache = SafeAirQualityCache(default_ttl_seconds=100.0)
    fake_obs = {"status": "ok", "pm25": 75.0}
    now_epoch = time.time()

    cache.set(
        key="test_loc",
        data=fake_obs,
        provider="Open-Meteo",
        source_timestamp="2026-11-24T08:00:00+05:30",
        retrieval_timestamp="2026-11-24T03:00:00Z",
        spatial_resolution="~45 km grid",
        provenance=ProvenanceLabel.MODELLED,
        ttl_seconds=50.0,
        now_epoch=now_epoch,
    )

    # Within TTL (now = 1020.0)
    hit = cache.get("test_loc", now_epoch=now_epoch + 20.0)
    assert hit is not None
    assert hit.data == fake_obs
    assert hit.provider == "Open-Meteo"
    assert hit.provenance == ProvenanceLabel.MODELLED
    assert hit.freshness_state == "fresh"

    # Expired (now = 1060.0 > 1050.0) -> Stale data must NEVER appear fresh
    expired = cache.get("test_loc", now_epoch=now_epoch + 60.0)
    assert expired is None
    assert cache.size() == 0  # Evicted


def test_cache_bounded_size_evicts_oldest():
    cache = SafeAirQualityCache(max_entries=2, default_ttl_seconds=1000.0)

    cache.set("k1", "data1", "P1", "t1", "t1", "res", ProvenanceLabel.OBSERVED, now_epoch=100.0)
    cache.set("k2", "data2", "P2", "t2", "t2", "res", ProvenanceLabel.OBSERVED, now_epoch=200.0)
    assert cache.size() == 2

    # Adding 3rd entry exceeds max_entries (2) -> k1 (oldest: 100.0) must be evicted
    cache.set("k3", "data3", "P3", "t3", "t3", "res", ProvenanceLabel.OBSERVED, now_epoch=300.0)
    assert cache.size() == 2
    assert cache.get("k1", now_epoch=301.0) is None
    assert cache.get("k2", now_epoch=301.0) is not None
    assert cache.get("k3", now_epoch=301.0) is not None


# ============================================================================
# 3. Open-Meteo Adapter Contract Tests (Offline Fixture)
# ============================================================================

def test_open_meteo_parse_recorded_fixture():
    fixture_path = os.path.join("data", "fixtures", "delhi_open_meteo_probe_fixture.json")
    assert os.path.exists(fixture_path), "Recorded Open-Meteo fixture missing"

    with open(fixture_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    adapter = OpenMeteoAirQualityAdapter()
    central_raw = data["loc_delhi_central"]["response"]
    coords = GeoCoordinates(latitude=28.63, longitude=77.20)

    # 1. Parse Current Context (Modelled)
    obs = adapter.parse_current_response(central_raw, coords)
    assert obs.provider == "Open-Meteo"
    assert obs.provenance == ProvenanceLabel.MODELLED
    assert obs.spatial_resolution == "~45 km grid (CAMS Global)"
    assert obs.is_live is False  # Parsing the recorded fixture never marks it live.
    assert PollutantType.PM2_5 in obs.readings
    assert obs.readings[PollutantType.PM2_5].value == 74.0
    assert obs.readings[PollutantType.PM2_5].unit == StandardUnit.UG_M3

    # 2. Parse Forecast Time Series (with multi-pollutant and CO converted to mg/m³)
    forecast_as_of = datetime.fromisoformat(data["loc_delhi_central"]["provenance"]["retrieved_at_utc"].replace("Z", "+00:00"))
    forecast = adapter.parse_forecast_response(central_raw, coords, as_of=forecast_as_of)
    assert forecast.provider == "Open-Meteo"
    assert forecast.is_live is False
    assert forecast.is_archived_fixture is True
    assert forecast.spatial_resolution == "~45 km grid (CAMS Global)"
    assert len(forecast.intervals) > 24
    assert datetime.fromisoformat(forecast.intervals[0].timestamp) > forecast_as_of
    assert forecast.source_identity == "Open-Meteo Air Quality API / CAMS Global"
    assert forecast.intervals[0].provenance == ProvenanceLabel.FORECAST
    assert PollutantType.CO in forecast.intervals[0].readings
    assert forecast.intervals[0].readings[PollutantType.CO].unit == StandardUnit.MG_M3


def load_open_meteo_fixture_payload():
    fixture_path = Path("data/fixtures/delhi_open_meteo_probe_fixture.json")
    return json.loads(fixture_path.read_text(encoding="utf-8"))["loc_delhi_central"]["response"]


def test_open_meteo_rejects_missing_units_and_malformed_timestamps():
    adapter = OpenMeteoAirQualityAdapter()
    coordinates = GeoCoordinates(latitude=28.63, longitude=77.20)
    payload = copy.deepcopy(load_open_meteo_fixture_payload())
    payload["current_units"].pop("pm2_5")
    with pytest.raises(ValueError, match="unit"):
        adapter.parse_current_response(payload, coordinates)

    payload = copy.deepcopy(load_open_meteo_fixture_payload())
    payload["current"]["time"] = "not-a-timestamp"
    with pytest.raises(ValueError):
        adapter.parse_current_response(payload, coordinates)


def test_open_meteo_rejects_conflicting_forecast_timeline_and_missing_hour():
    adapter = OpenMeteoAirQualityAdapter()
    coordinates = GeoCoordinates(latitude=28.63, longitude=77.20)
    payload = copy.deepcopy(load_open_meteo_fixture_payload())
    payload["hourly"]["time"][1] = payload["hourly"]["time"][0]
    with pytest.raises(ValueError, match="unique and chronological"):
        adapter.parse_forecast_response(payload, coordinates)

    payload = copy.deepcopy(load_open_meteo_fixture_payload())
    payload["hourly"]["pm2_5"].pop()
    with pytest.raises(ValueError, match="align"):
        adapter.parse_forecast_response(payload, coordinates)


def test_cpcb_reference_fixture_rejects_duplicate_station_and_missing_unit(tmp_path):
    original = json.loads(Path("data/fixtures/cpcb_delhi_station_fixture.json").read_text(encoding="utf-8"))
    duplicated = copy.deepcopy(original)
    duplicated["stations"].append(copy.deepcopy(duplicated["stations"][0]))
    duplicate_path = tmp_path / "duplicate.json"
    duplicate_path.write_text(json.dumps(duplicated), encoding="utf-8")
    result = CpcbAirQualityAdapter(fixture_path=str(duplicate_path)).load_archived_fixture("site_0142")
    assert result.error_code == ProviderUnavailableReason.MALFORMED_PAYLOAD

    malformed = copy.deepcopy(original)
    del malformed["stations"][0]["metrics"]["PM2.5"]["unit"]
    malformed_path = tmp_path / "missing-unit.json"
    malformed_path.write_text(json.dumps(malformed), encoding="utf-8")
    result = CpcbAirQualityAdapter(fixture_path=str(malformed_path)).load_archived_fixture("site_0142")
    assert result.error_code == ProviderUnavailableReason.MALFORMED_PAYLOAD


def test_cpcb_reference_fixture_reports_unknown_station():
    adapter = CpcbAirQualityAdapter(fixture_path="data/fixtures/cpcb_delhi_station_fixture.json")
    result = adapter.load_archived_fixture("site_not_in_fixture")
    assert result.error_code == ProviderUnavailableReason.STATION_NOT_FOUND


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status_code", "content", "expected"),
    [
        (429, b"{}", ProviderUnavailableReason.RATE_LIMITED),
        (200, b"{not json", ProviderUnavailableReason.MALFORMED_PAYLOAD),
    ],
)
async def test_open_meteo_maps_rate_limit_and_malformed_json(status_code, content, expected):
    transport = httpx.MockTransport(lambda request: httpx.Response(status_code, content=content))
    adapter = OpenMeteoAirQualityAdapter(transport=transport, max_retries=0)
    result = await adapter.get_hourly_forecast(GeoCoordinates(latitude=28.63, longitude=77.20))
    assert result.error_code == expected


@pytest.mark.asyncio
async def test_open_meteo_timeout_is_bounded_and_typed():
    attempts = 0

    def timeout_handler(request):
        nonlocal attempts
        attempts += 1
        raise httpx.ReadTimeout("fixture timeout")

    adapter = OpenMeteoAirQualityAdapter(transport=httpx.MockTransport(timeout_handler), max_retries=1)
    result = await adapter.get_hourly_forecast(GeoCoordinates(latitude=28.63, longitude=77.20))
    assert result.error_code == ProviderUnavailableReason.TIMEOUT
    assert attempts == 2


@pytest.mark.asyncio
async def test_open_meteo_rejects_stale_current_payload():
    payload = copy.deepcopy(load_open_meteo_fixture_payload())
    payload["current"]["time"] = "2020-01-01T00:00"
    adapter = OpenMeteoAirQualityAdapter(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
    )
    result = await adapter.get_current_observation(coordinates=GeoCoordinates(latitude=28.63, longitude=77.20))
    assert result.error_code == ProviderUnavailableReason.STALE_OBSERVATION


# ============================================================================
# 4. CPCB Adapter Contract Tests (Offline Reference Fixture & Auth Guard)
# ============================================================================

def test_cpcb_load_authentic_fixture():
    fixture_path = os.path.join("data", "fixtures", "cpcb_delhi_station_fixture.json")
    adapter = CpcbAirQualityAdapter(fixture_path=fixture_path)

    # 1. Anand Vihar station (site_0142)
    res_av = adapter.load_archived_fixture("site_0142", locality_id="loc_delhi_east")
    assert res_av.success is True
    assert res_av.data is not None
    obs = res_av.data
    assert obs.provider == "CPCB"
    assert obs.station_id == "site_0142"
    assert obs.station_name == "Anand Vihar, Delhi - DPCC"
    assert obs.provenance == ProvenanceLabel.OBSERVED
    assert obs.is_live is False  # Must never claim fixture is live
    assert obs.is_archived_fixture is True
    assert obs.readings[PollutantType.PM2_5].value == 242.0
    assert obs.readings[PollutantType.PM2_5].averaging_period == "24h"
    assert obs.readings[PollutantType.CO].value == 2.1
    assert obs.readings[PollutantType.CO].unit == StandardUnit.MG_M3

    # 2. Mandir Marg station (site_0145)
    res_mm = adapter.load_archived_fixture("site_0145", locality_id="loc_delhi_central")
    assert res_mm.success is True
    assert res_mm.data.station_id == "site_0145"
    assert res_mm.data.readings[PollutantType.PM2_5].value == 184.0

    # 3. Nonexistent station
    res_unknown = adapter.load_archived_fixture("site_9999")
    assert res_unknown.success is False
    assert res_unknown.error_code == ProviderUnavailableReason.STATION_NOT_FOUND


@pytest.mark.asyncio
async def test_cpcb_unauthenticated_live_query_returns_auth_required():
    adapter = CpcbAirQualityAdapter(api_key=None)  # Explicitly unauthenticated
    res = await adapter.get_current_observation(locality_id="loc_delhi_central", station_id="site_0145")
    assert res.success is False
    assert res.error_code == ProviderUnavailableReason.AUTH_REQUIRED
    assert "DATA_GOV_IN_API_KEY" in res.error_message


@pytest.mark.asyncio
async def test_cpcb_with_key_stays_unavailable_until_live_schema_is_verified():
    adapter = CpcbAirQualityAdapter(api_key="fixture-key")
    result = await adapter.get_current_observation(station_id="site_0145")
    assert result.error_code == ProviderUnavailableReason.PROVIDER_ERROR
    assert "schema" in result.error_message


# ============================================================================
# 5. OpenAQ Adapter Contract Tests
# ============================================================================

@pytest.mark.asyncio
async def test_openaq_unauthenticated_returns_auth_required():
    adapter = OpenAqAirQualityAdapter(api_key=None)
    res = await adapter.get_current_observation(locality_id="loc_delhi_central")
    assert res.success is False
    assert res.error_code == ProviderUnavailableReason.AUTH_REQUIRED
    assert "OPENAQ_API_KEY" in res.error_message


@pytest.mark.asyncio
async def test_openaq_with_key_does_not_select_unverified_station():
    adapter = OpenAqAirQualityAdapter(api_key="fixture-key")
    result = await adapter.get_current_observation(
        locality_id="loc_delhi_central", station_id="site_0145"
    )
    assert result.error_code == ProviderUnavailableReason.PROVIDER_ERROR
    assert "station/sensor match" in result.error_message


# ============================================================================
# 6. Unified Service Hierarchy & Provenance Fallback Tests
# ============================================================================

@pytest.mark.asyncio
async def test_service_fallback_to_modelled_downgrades_provenance():
    """
    When CPCB and OpenAQ are unauthenticated, service falls back to Open-Meteo.
    Invariant: Provenance MUST be Modelled, not Observed.
    """
    fixture_path = Path("data/fixtures/delhi_open_meteo_probe_fixture.json")
    recorded = json.loads(fixture_path.read_text(encoding="utf-8"))["loc_delhi_central"]["response"]
    recorded = copy.deepcopy(recorded)
    recorded["current"]["time"] = datetime.now(timezone.utc).astimezone().replace(minute=0, second=0, microsecond=0).isoformat(timespec="minutes")
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=recorded))
    service = AirQualityService(open_meteo_adapter=OpenMeteoAirQualityAdapter(transport=transport))
    # Unauthenticated CPCB and OpenAQ
    service.cpcb.api_key = None
    service.openaq.api_key = None

    # Fetch for Central Delhi with modelled fallback allowed
    res = await service.get_current_observation(
        locality_id="loc_delhi_central",
        allow_fixture_fallback=False,
        allow_modelled_fallback=True,
    )

    assert res.success and res.data
    assert res.data.provider == "Open-Meteo"
    assert res.data.provenance == ProvenanceLabel.MODELLED
    assert res.data.spatial_resolution == "~45 km grid (CAMS Global)"
    assert res.data.is_live is True


@pytest.mark.asyncio
async def test_service_fixture_fallback_returns_archived_fixture():
    service = AirQualityService()
    service.cpcb.api_key = None
    service.openaq.api_key = None

    # Fetch with fixture fallback permitted
    res = await service.get_current_observation(
        locality_id="loc_delhi_east",
        allow_fixture_fallback=True,
        allow_modelled_fallback=False,
    )
    assert res.success is True
    assert res.data is not None
    assert res.data.provider == "CPCB"
    assert res.data.is_live is False
    assert res.data.is_archived_fixture is True
    assert res.data.provenance == ProvenanceLabel.OBSERVED


@pytest.mark.asyncio
async def test_service_unknown_locality_abstained():
    service = AirQualityService()
    res = await service.get_current_observation("loc_unknown_zone")
    assert res.success is False
    assert res.error_code == ProviderUnavailableReason.STATION_NOT_FOUND
