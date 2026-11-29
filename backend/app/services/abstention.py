"""Shared deterministic abstention context and policy evaluation."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

from backend.app.schemas.claims import (
    AbstentionContext,
    AbstentionReasonCode,
    AbstentionRecord,
)
from backend.app.schemas.exposure import ExposureProvenance
from backend.app.schemas.optimizer import OptimizerRequest, OptimizerResult
from backend.app.schemas.timeline import EnvironmentType
from backend.app.services.claim_resources import CLAIMS_CONFIG_PATH, load_json_object


_REASON_TEXT = {
    AbstentionReasonCode.STATION_UNAVAILABLE: "No verified monitoring station is available for this request.",
    AbstentionReasonCode.OBSERVATION_UNAVAILABLE: "A required current observation is unavailable.",
    AbstentionReasonCode.STALE_OBSERVATION: "A required observation is outside its supported freshness state.",
    AbstentionReasonCode.FORECAST_MISSING: "A validated forecast is required for this future comparison but is unavailable.",
    AbstentionReasonCode.FORECAST_STALE: "The forecast is not in a fresh state.",
    AbstentionReasonCode.INSUFFICIENT_COVERAGE: "The concentration inputs do not cover the complete 24-hour day.",
    AbstentionReasonCode.INDOOR_SCENARIO_UNCERTAIN: "A reviewed, scenario-matched indoor concentration is unavailable.",
    AbstentionReasonCode.INCOMPATIBLE_UNITS: "The supplied concentration units are incompatible with the calculation method.",
    AbstentionReasonCode.INVALID_PROVENANCE: "One or more inputs lack valid source or timestamp provenance.",
    AbstentionReasonCode.INVALID_POLICY_STATUS: "Policy applicability could not be verified from the current registry.",
    AbstentionReasonCode.NATIONAL_AQI_UNAVAILABLE: "A complete verified CPCB National AQI result is unavailable for this activity.",
    AbstentionReasonCode.DATA_QUALITY_FAILURE: "Provider quality or freshness gates did not pass.",
    AbstentionReasonCode.NO_FEASIBLE_ALTERNATIVE: "No safe or feasible alternative survives the hard constraints.",
    AbstentionReasonCode.UNAVAILABLE_RESULT: "The required deterministic calculation is unavailable.",
}


def build_abstention_context(request: OptimizerRequest, result: OptimizerResult) -> AbstentionContext:
    """Summarize input readiness without replacing missing values with estimates."""
    profiles = [profile for slot in request.planning_data.slots for profile in slot.concentrations.values()]
    timeline = request.profile.baseline_schedule
    complete_minutes = 0
    for interval in timeline.intervals:
        covered = True
        for minute in range(0, interval.duration_minutes, request.planning_data.temporal_resolution_minutes):
            slot_minute = interval.start_minute + minute
            slot = next((item for item in request.planning_data.slots if item.start_minute == slot_minute), None)
            if slot is None or interval.environment not in slot.concentrations:
                covered = False
                break
        if covered:
            complete_minutes += interval.duration_minutes

    zone = timezone(timedelta(hours=5, minutes=30)) if timeline.timezone == "Asia/Kolkata" else timezone.utc
    local_as_of = request.as_of.astimezone(zone)
    local_midnight = datetime.combine(date.fromisoformat(timeline.date), time.min, tzinfo=zone)
    slot_map = {slot.start_minute: slot for slot in request.planning_data.slots}
    future_profiles = []
    for activity in timeline.intervals:
        for minute in range(activity.start_minute, activity.end_minute,
                            request.planning_data.temporal_resolution_minutes):
            if local_midnight + timedelta(minutes=minute) <= local_as_of:
                continue
            slot = slot_map.get(minute)
            future_profiles.append(slot.concentrations.get(activity.environment) if slot else None)
    future_required = bool(future_profiles)
    forecast_state = (
        "stale" if request.planning_data.freshness_state == "stale" else
        "fresh" if future_profiles and all(profile is not None
                                           and profile.provenance is ExposureProvenance.FORECAST
                                           for profile in future_profiles) else
        "missing"
    )
    indoor_required = any(interval.environment is EnvironmentType.INDOOR for interval in timeline.intervals)
    indoor_profiles = [
        slot_map.get(minute).concentrations.get(EnvironmentType.INDOOR)
        if slot_map.get(minute) else None
        for activity in timeline.intervals if activity.environment is EnvironmentType.INDOOR
        for minute in range(activity.start_minute, activity.end_minute,
                            request.planning_data.temporal_resolution_minutes)
    ]
    indoor_supported = bool(indoor_profiles) and all(profile is not None for profile in indoor_profiles) and all(
        not (profile.provenance in {ExposureProvenance.MODELLED, ExposureProvenance.SCENARIO_ASSUMPTION}
             and request.planning_data.is_live)
        for profile in indoor_profiles
    )
    policy_status = "verified" if result.policy_registry_version not in {"unavailable", "unknown"} else "unverified"
    return AbstentionContext(
        station_required=False,
        observation_required=False,
        future_comparison=future_required,
        forecast_status=forecast_state if future_required else "not_required",
        coverage_minutes=complete_minutes,
        indoor_scenario_required=indoor_required,
        indoor_scenario_status=("available" if indoor_supported else "uncertain")
        if indoor_required else "not_required",
        unit_status="incompatible" if any(profile.unit not in {"µg/m³", "mg/m³"} for profile in profiles)
        else "compatible",
        provenance_status="invalid" if any(not profile.source_ids for profile in profiles) else "valid",
        policy_required=True, policy_status=policy_status,
        data_quality_status=("valid" if result.data_quality_status == "valid"
                             and result.freshness_state == "fresh" else "stale"),
        optimizer_status=result.status.value,
    )


def evaluate_abstention(context: AbstentionContext) -> AbstentionRecord:
    """Apply configured deterministic refusal rules without inferred thresholds."""
    config = load_json_object(CLAIMS_CONFIG_PATH)
    codes: list[AbstentionReasonCode] = []
    if context.station_required and context.station_status == "unavailable":
        codes.append(AbstentionReasonCode.STATION_UNAVAILABLE)
    if context.observation_required and context.observation_status == "missing":
        codes.append(AbstentionReasonCode.OBSERVATION_UNAVAILABLE)
    if context.observation_required and context.observation_status == "stale":
        codes.append(AbstentionReasonCode.STALE_OBSERVATION)
    if context.future_comparison and config.get("require_forecast_for_future_comparison"):
        if context.forecast_status == "missing":
            codes.append(AbstentionReasonCode.FORECAST_MISSING)
        elif context.forecast_status == "stale":
            codes.append(AbstentionReasonCode.FORECAST_STALE)
    if context.coverage_minutes < int(config["daily_coverage_minutes"]):
        codes.append(AbstentionReasonCode.INSUFFICIENT_COVERAGE)
    if context.indoor_scenario_required and context.indoor_scenario_status in {"uncertain", "missing"}:
        codes.append(AbstentionReasonCode.INDOOR_SCENARIO_UNCERTAIN)
    if context.unit_status == "incompatible":
        codes.append(AbstentionReasonCode.INCOMPATIBLE_UNITS)
    if context.provenance_status == "invalid":
        codes.append(AbstentionReasonCode.INVALID_PROVENANCE)
    if context.policy_required and context.policy_status == "unverified":
        codes.append(AbstentionReasonCode.INVALID_POLICY_STATUS)
    if context.national_aqi_required and context.national_aqi_status == "unavailable":
        codes.append(AbstentionReasonCode.NATIONAL_AQI_UNAVAILABLE)
    if context.data_quality_status != "valid":
        codes.append(AbstentionReasonCode.DATA_QUALITY_FAILURE)
    if context.optimizer_status == "no_feasible_alternative":
        codes.append(AbstentionReasonCode.NO_FEASIBLE_ALTERNATIVE)
    elif context.optimizer_status == "unavailable" and not codes:
        codes.append(AbstentionReasonCode.UNAVAILABLE_RESULT)
    reason_codes = list(dict.fromkeys(codes))
    return AbstentionRecord(
        configuration_version=str(config["configuration_version"]),
        reason_codes=reason_codes,
        reasons=[_REASON_TEXT[code] for code in reason_codes],
        abstained=bool(reason_codes),
    )
