"""Archive replay integrity, fail-closed integration, and reproducibility tests."""

import json
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.app.integrations.archive import ArchivedAirQualityProvider
from backend.app.api.v1.replay import create_historical_replay
from backend.app.integrations.service import DELHI_LOCALITIES
from backend.app.schemas.air_quality import ProviderUnavailableReason
from backend.app.schemas.policy import PolicyContext, PolicyRule, PolicySourceStatus
from backend.app.schemas.replay import HistoricalReplayRequest
from backend.app.services.policy import evaluate_policy
from backend.app.services.replay import HistoricalReplayError, replay_archived_forecast
from backend.app.main import create_app


ARCHIVE = Path("data/fixtures/delhi_open_meteo_probe_fixture.json")
LOCALITY_ID = "loc_delhi_central"
STATION_ID = "site_0145"
STATION_NAME = DELHI_LOCALITIES[LOCALITY_ID]["station_name"]
COMPLETE_DATE = date(2026, 11, 25)


def request_for(day: date = COMPLETE_DATE, station_id: str = STATION_ID) -> HistoricalReplayRequest:
    return HistoricalReplayRequest(
        schema_version="1.0", locality_id=LOCALITY_ID, station_id=station_id, historical_date=day,
    )


def run_without_event_loop(awaitable):
    """Drive this local-file-only coroutine without Windows socketpair setup."""
    try:
        awaitable.send(None)
    except StopIteration as result:
        return result.value
    finally:
        awaitable.close()
    raise AssertionError("Archived replay unexpectedly attempted asynchronous I/O")


def write_archive(tmp_path: Path, mutate) -> Path:
    archive = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    mutate(archive[LOCALITY_ID])
    path = tmp_path / "archive.json"
    path.write_text(json.dumps(archive, ensure_ascii=False), encoding="utf-8")
    return path


def test_complete_day_replay_is_historical_model_data_and_abstains_deterministically():
    first = run_without_event_loop(replay_archived_forecast(request_for()))
    second = run_without_event_loop(replay_archived_forecast(request_for()))

    assert first.model_dump(mode="json") == second.model_dump(mode="json")
    assert first.replay_label == "REPLAY / HISTORICAL DATA"
    assert first.historical_date == COMPLETE_DATE
    assert first.station.station_id == STATION_ID
    assert first.station.relationship == "locality_mapping_only"
    assert first.provider == "Open-Meteo"
    assert first.provenance == "Forecast"
    assert first.forecast.is_archived_fixture is True
    assert first.forecast.is_live is False
    assert first.coverage.complete_local_day is True
    assert first.coverage.available_hourly_intervals == 24
    assert first.status == "abstained"
    assert first.abstention.abstained is True
    assert first.claims == []
    assert first.receipts == []
    assert first.validated_household_plan is False
    assert first.pipeline.optimizer.status == "not_run"
    assert first.pipeline.claim_generation.status == "not_run"
    assert first.pipeline.independent_validation.status == "not_run"


def test_versioned_http_route_and_openapi_contract_are_wired():
    result = run_without_event_loop(create_historical_replay(request_for()))
    assert result.replay_label == "REPLAY / HISTORICAL DATA"
    schema = create_app().openapi()
    route = schema["paths"]["/api/v1/replay"]["post"]
    assert route["requestBody"]["content"]["application/json"]["schema"]["$ref"] == (
        "#/components/schemas/HistoricalReplayRequest"
    )
    assert "HistoricalReplayResponse" in schema["components"]["schemas"]


def test_archive_date_with_only_partial_forecast_coverage_abstains():
    partial_day = date(2026, 11, 24)
    result = run_without_event_loop(replay_archived_forecast(request_for(partial_day)))

    assert result.coverage.available_hourly_intervals == 15
    assert result.coverage.complete_local_day is False
    assert result.pipeline.quality.status == "partial"
    assert "INSUFFICIENT_COVERAGE" in {code.value for code in result.abstention.reason_codes}


def test_missing_archive_fails_with_typed_provider_error(tmp_path):
    adapter = ArchivedAirQualityProvider(LOCALITY_ID, COMPLETE_DATE, STATION_NAME, tmp_path / "missing.json")
    result = run_without_event_loop(adapter.get_hourly_forecast(DELHI_LOCALITIES[LOCALITY_ID]["coordinates"]))
    assert result.success is False
    assert result.error_code is ProviderUnavailableReason.PROVIDER_ERROR
    with pytest.raises(HistoricalReplayError) as error:
        run_without_event_loop(replay_archived_forecast(request_for(), archive_path=tmp_path / "missing.json"))
    assert error.value.status_code == 503


def test_malformed_archive_and_duplicate_json_fields_are_rejected(tmp_path):
    malformed = tmp_path / "malformed.json"
    malformed.write_text("{not json", encoding="utf-8")
    adapter = ArchivedAirQualityProvider(LOCALITY_ID, COMPLETE_DATE, STATION_NAME, malformed)
    assert run_without_event_loop(adapter.get_hourly_forecast(DELHI_LOCALITIES[LOCALITY_ID]["coordinates"])).error_code is ProviderUnavailableReason.MALFORMED_PAYLOAD

    duplicate_fields = tmp_path / "duplicate-fields.json"
    duplicate_fields.write_text('{"loc_delhi_central":{},"loc_delhi_central":{}}', encoding="utf-8")
    duplicate_adapter = ArchivedAirQualityProvider(LOCALITY_ID, COMPLETE_DATE, STATION_NAME, duplicate_fields)
    assert run_without_event_loop(duplicate_adapter.get_hourly_forecast(DELHI_LOCALITIES[LOCALITY_ID]["coordinates"])).error_code is ProviderUnavailableReason.MALFORMED_PAYLOAD


def test_duplicate_timestamps_are_rejected_by_shared_open_meteo_normalizer(tmp_path):
    def duplicate(record):
        times = record["response"]["hourly"]["time"]
        times[5] = times[4]

    path = write_archive(tmp_path, duplicate)
    adapter = ArchivedAirQualityProvider(LOCALITY_ID, COMPLETE_DATE, STATION_NAME, path)
    result = run_without_event_loop(adapter.get_hourly_forecast(DELHI_LOCALITIES[LOCALITY_ID]["coordinates"]))
    assert result.success is False
    assert result.error_code is ProviderUnavailableReason.MALFORMED_PAYLOAD


def test_missing_hour_is_returned_as_partial_and_never_filled(tmp_path):
    def remove_hour(record):
        hourly = record["response"]["hourly"]
        for values in hourly.values():
            values.pop(30)

    path = write_archive(tmp_path, remove_hour)
    result = run_without_event_loop(replay_archived_forecast(request_for(), archive_path=path))
    assert result.coverage.available_hourly_intervals == 23
    assert result.coverage.complete_local_day is False
    assert result.pipeline.quality.status == "partial"
    assert len(result.forecast.intervals) == 23


def test_misaligned_hour_is_not_counted_as_complete_coverage(tmp_path):
    def shift_minute(record):
        times = record["response"]["hourly"]["time"]
        times[30] = times[30].replace("T06:00", "T06:30")

    path = write_archive(tmp_path, shift_minute)
    result = run_without_event_loop(replay_archived_forecast(request_for(), archive_path=path))
    assert result.coverage.available_hourly_intervals == 23
    assert result.coverage.complete_local_day is False
    assert result.pipeline.quality.status == "partial"
    assert len(result.forecast.intervals) == 24


def test_invalid_units_and_incompatible_timezone_are_rejected(tmp_path):
    invalid_unit_path = write_archive(
        tmp_path, lambda record: record["response"]["hourly_units"].__setitem__("pm2_5", "ppm"),
    )
    invalid_unit = ArchivedAirQualityProvider(LOCALITY_ID, COMPLETE_DATE, STATION_NAME, invalid_unit_path)
    assert run_without_event_loop(invalid_unit.get_hourly_forecast(DELHI_LOCALITIES[LOCALITY_ID]["coordinates"])).error_code is ProviderUnavailableReason.MALFORMED_PAYLOAD

    timezone_path = write_archive(tmp_path, lambda record: record["response"].update(timezone="UTC", utc_offset_seconds=0))
    incompatible = ArchivedAirQualityProvider(LOCALITY_ID, COMPLETE_DATE, STATION_NAME, timezone_path)
    assert run_without_event_loop(incompatible.get_hourly_forecast(DELHI_LOCALITIES[LOCALITY_ID]["coordinates"])).error_code is ProviderUnavailableReason.MALFORMED_PAYLOAD


def test_wrong_station_identity_is_rejected(tmp_path):
    with pytest.raises(HistoricalReplayError) as error:
        run_without_event_loop(replay_archived_forecast(request_for(station_id="site_0142")))
    assert error.value.code == "STATION_LOCALITY_MISMATCH"

    wrong_mapping = write_archive(
        tmp_path,
        lambda record: record["locality"].update(cpcb_station_name="A different mapped station"),
    )
    adapter = ArchivedAirQualityProvider(LOCALITY_ID, COMPLETE_DATE, STATION_NAME, wrong_mapping)
    assert run_without_event_loop(adapter.get_hourly_forecast(DELHI_LOCALITIES[LOCALITY_ID]["coordinates"])).error_code is ProviderUnavailableReason.MALFORMED_PAYLOAD


def test_unknown_date_is_not_filled_from_adjacent_archive_days():
    with pytest.raises(HistoricalReplayError) as error:
        run_without_event_loop(replay_archived_forecast(request_for(date(2026, 11, 26))))
    assert error.value.code == "ARCHIVE_DATE_UNAVAILABLE"


def test_historical_policy_expiry_uses_the_replayed_date():
    rule = PolicyRule(
        policy_id="replay-expired-policy", issuer="CAQM", jurisdiction="Delhi NCR",
        entity="household", activity="commute", source_id="fixture:replay-policy",
        source_status=PolicySourceStatus.OFFICIAL_SOURCE_CHECKED,
        effective_start=date(2026, 1, 1), expires_on=date(2026, 11, 24), legal_status=True,
    )
    decision = evaluate_policy(rule, PolicyContext(
        jurisdiction="Delhi NCR", entity="household", activity="commute", today=COMPLETE_DATE,
    ))
    assert decision.applies is False
    assert "expired" in decision.reason.lower()


def test_replay_contract_rejects_claims_and_non_archived_data():
    replay = run_without_event_loop(replay_archived_forecast(request_for()))
    payload = replay.model_dump(mode="python")
    payload["claims"] = [{"unsupported": "claim"}]
    with pytest.raises(ValidationError):
        type(replay).model_validate(payload)

    payload = replay.model_dump(mode="python")
    payload["forecast"]["is_archived_fixture"] = False
    with pytest.raises(ValidationError):
        type(replay).model_validate(payload)


def test_replay_request_rejects_unversioned_or_extra_inputs():
    with pytest.raises(ValidationError):
        HistoricalReplayRequest(locality_id=LOCALITY_ID, station_id=STATION_ID, historical_date=COMPLETE_DATE)
    with pytest.raises(ValidationError):
        HistoricalReplayRequest(
            schema_version="1.0", locality_id=LOCALITY_ID, station_id=STATION_ID,
            historical_date=COMPLETE_DATE, profile={"private": "not accepted"},
        )
