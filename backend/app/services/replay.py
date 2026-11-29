"""Historical replay orchestration with the same provider and abstention rules."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from backend.app.integrations.archive import ArchivedAirQualityProvider, OPEN_METEO_MODEL_FAMILY
from backend.app.integrations.service import DELHI_LOCALITIES
from backend.app.schemas.air_quality import NormalizedForecast, ProviderUnavailableReason
from backend.app.schemas.claims import AbstentionContext
from backend.app.schemas.replay import (
    HistoricalReplayRequest,
    HistoricalReplayResponse,
    ReplayCoverage,
    ReplayPipelineTrace,
    ReplayStage,
    ReplayStationReference,
)
from backend.app.services.abstention import evaluate_abstention


class HistoricalReplayError(ValueError):
    """A safe replay request/provider error suitable for an API response."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _hour_coverage(forecast: NormalizedForecast, replay_date: date) -> tuple[int, bool]:
    covered_hours: set[int] = set()
    aligned = True
    for interval in forecast.intervals:
        timestamp = datetime.fromisoformat(interval.timestamp.replace("Z", "+00:00"))
        if timestamp.date() != replay_date:
            aligned = False
            continue
        if timestamp.minute != 0 or timestamp.second != 0 or timestamp.microsecond != 0:
            aligned = False
            continue
        covered_hours.add(timestamp.hour)
    complete = aligned and len(forecast.intervals) == 24 and covered_hours == set(range(24))
    return len(covered_hours), complete


async def replay_archived_forecast(
    request: HistoricalReplayRequest,
    *,
    archive_path: Path | str | None = None,
) -> HistoricalReplayResponse:
    """Load a fixed archive and abstain unless a complete validated plan is possible.

    The archived forecast is normalized by the existing Open-Meteo adapter. The
    current archive lacks station measurements, CPCB AQI completeness, reviewed
    indoor ranges, and a household routine, so downstream plan stages must not run.
    """
    locality = DELHI_LOCALITIES.get(request.locality_id)
    if locality is None:
        raise HistoricalReplayError("LOCALITY_NOT_FOUND", "Select a supported Delhi locality.", 404)
    if request.station_id != locality["station_id"]:
        raise HistoricalReplayError(
            "STATION_LOCALITY_MISMATCH", "The station does not match the selected locality.", 422,
        )

    provider = ArchivedAirQualityProvider(
        locality_id=request.locality_id,
        historical_date=request.historical_date,
        station_name=locality["station_name"],
        **({"archive_path": archive_path} if archive_path is not None else {}),
    )
    provider_result = await provider.get_hourly_forecast(
        coordinates=locality["coordinates"], hours=24,
    )
    if not provider_result.success or provider_result.data is None:
        if provider_result.error_code is ProviderUnavailableReason.STATION_NOT_FOUND:
            raise HistoricalReplayError(
                "ARCHIVE_DATE_UNAVAILABLE", "No archived forecast exists for that locality and date.", 404,
            )
        raise HistoricalReplayError(
            "ARCHIVE_UNAVAILABLE", "The archived replay data is unavailable or failed validation.", 503,
        )

    forecast = provider_result.data
    available_hours, complete_day = _hour_coverage(forecast, request.historical_date)
    coverage_minutes = available_hours * 60
    abstention = evaluate_abstention(AbstentionContext(
        future_comparison=False,
        coverage_minutes=coverage_minutes,
        indoor_scenario_required=True,
        indoor_scenario_status="uncertain",
        policy_required=True,
        policy_status="unverified",
        national_aqi_required=True,
        national_aqi_status="unavailable",
        data_quality_status="valid",
        optimizer_status="unavailable",
    ))

    coverage_reason = (
        "The archive contains 24 aligned hourly model intervals for this local date."
        if complete_day else
        f"The archive contains {available_hours} of 24 aligned hourly intervals for this local date."
    )
    return HistoricalReplayResponse(
        historical_date=request.historical_date,
        locality_id=request.locality_id,
        station=ReplayStationReference(
            station_id=locality["station_id"],
            station_name=locality["station_name"],
            relationship="locality_mapping_only",
            note="This is the locality's mapped station reference. The replay values are gridded Open-Meteo model output, not station measurements.",
        ),
        provider=forecast.provider,
        source_identity=forecast.source_identity,
        model_family=OPEN_METEO_MODEL_FAMILY,
        original_archive_retrieval_timestamp=datetime.fromisoformat(
            forecast.retrieval_timestamp.replace("Z", "+00:00"),
        ),
        spatial_resolution=forecast.spatial_resolution,
        coverage=ReplayCoverage(
            available_hourly_intervals=available_hours,
            complete_local_day=complete_day,
        ),
        forecast=forecast,
        pipeline=ReplayPipelineTrace(
            archive=ReplayStage(status="complete", reason="The fixed, checked-in archive record was loaded."),
            normalization=ReplayStage(status="complete", reason="The existing Open-Meteo parser normalized and validated units, timestamps, provenance, and pollutant records."),
            quality=ReplayStage(
                status="complete" if complete_day else "partial",
                reason=coverage_reason,
            ),
            aqi=ReplayStage(status="unavailable", reason="This model forecast does not provide qualifying station-based CPCB averaging windows or hourly completeness counts."),
            policy=ReplayStage(status="unavailable", reason="Historical household policy applicability requires a validated AQI, activity profile, and effective policy context."),
            exposure=ReplayStage(status="unavailable", reason="No complete household environment profiles, indoor assumptions, or lower/central/upper inputs are archived."),
            optimizer=ReplayStage(status="not_run", reason="No production PlanningData can be built from this archive; Prompt 11B remains blocked."),
            claim_generation=ReplayStage(status="not_run", reason="No optimizer result or defensible baseline/proposed exposure comparison exists."),
            independent_validation=ReplayStage(status="not_run", reason="There are no plan artifacts or claims for the plan validator to validate."),
        ),
        abstention=abstention,
        limitations=[
            "REPLAY / HISTORICAL DATA; this archived forecast is not current air quality.",
            "The source is a roughly 45 km model grid; the mapped monitoring station is reference context only.",
            "A complete outdoor forecast is not a complete household exposure profile.",
            "No historical CPCB AQI, applicable household policy decision, validated proposed schedule, impact claim, or evidence receipt is produced.",
        ],
    )
