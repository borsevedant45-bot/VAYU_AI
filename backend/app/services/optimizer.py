"""Deterministic, constraint-first optimizer for hour-aligned routine swaps."""

import json
from collections.abc import Iterator
from datetime import date, datetime, timedelta, timezone
from json import JSONDecodeError
from pathlib import Path
from typing import Any

from backend.app.schemas.aqi import AQIStatus
from backend.app.schemas.exposure import (
    ExposureInterval, ExposureProvenance, ExposureScenario, ExposureStatus,
)
from backend.app.schemas.optimizer import (
    OptimizerAlternative, OptimizerRequest, OptimizerResult, OptimizerResultStatus,
    PlanningData, PlanningSlot, RejectedOptimizerOption, ScheduleMoveOption, ScoreComponents,
    TransportImpact,
)
from backend.app.schemas.policy import PolicyContext, PolicyRule
from backend.app.schemas.timeline import (
    ActivityCategory, ActivityInterval, DailyTimeline, EnvironmentType, HouseholdProfile,
)
from backend.app.services.aqi import METHODOLOGY_SOURCE, METHODOLOGY_VERSION
from backend.app.services.exposure import compare_daily_exposure
from backend.app.services.exposure import calculate_daily_exposure
from backend.app.services.policy import evaluate_policy, policy_rules_from_registry
from backend.app.services.timeline import validate_proposed_schedule_preserves_fixed


_ROOT = Path(__file__).resolve().parents[3]
_CONFIG_PATH = _ROOT / "data" / "optimizer_config.json"
_ACTION_PATH = _ROOT / "data" / "action_library.json"
_SOURCE_PATH = _ROOT / "data" / "source_registry.json"
_POLICY_PATH = _ROOT / "data" / "policy_registry.json"
_NO_ALTERNATIVE = "No safe/feasible alternative can be established from current inputs."


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must contain a JSON object")
    return value


def _unavailable(request: OptimizerRequest, message: str, config_version: str = "unavailable") -> OptimizerResult:
    return OptimizerResult(
        status=OptimizerResultStatus.UNAVAILABLE, reason=message, reasons=[message],
        optimizer_config_version=config_version, source_registry_version="unavailable",
        policy_registry_version="unavailable",
        action_library_version="unavailable", provider=request.planning_data.provider,
        source_identity=request.planning_data.source_identity,
        locality_id=request.planning_data.locality_id,
        spatial_resolution=request.planning_data.spatial_resolution,
        temporal_resolution_minutes=request.planning_data.temporal_resolution_minutes,
        provider_retrieval_timestamp=request.planning_data.retrieval_timestamp,
        freshness_state=request.planning_data.freshness_state,
        data_quality_status=request.planning_data.data_quality_status,
        aqi_methodology_version=(request.planning_data.national_aqi.methodology_version
                                 if request.planning_data.national_aqi else None),
        is_fixture=request.planning_data.is_fixture,
    )


def _timezone(name: str) -> timezone:
    if name == "Asia/Kolkata":
        return timezone(timedelta(hours=5, minutes=30))
    if name == "UTC":
        return timezone.utc
    raise ValueError("Optimizer supports only UTC and Asia/Kolkata timeline zones")


def _data_gate(request: OptimizerRequest, config: dict[str, Any]) -> str | None:
    data = request.planning_data
    max_age = int(config["maximum_retrieval_age_minutes"])
    age = request.as_of - data.retrieval_timestamp
    if data.freshness_state != "fresh" or data.data_quality_status != "valid":
        return "Hourly planning data is stale or failed provider quality validation."
    if age < timedelta(0) or age > timedelta(minutes=max_age):
        return f"Planning data is outside the {max_age}-minute freshness window."
    if data.temporal_resolution_minutes != config["temporal_resolution_minutes"]:
        return "Planning data resolution does not match the scoring configuration."
    if not data.spatial_resolution.strip() or not data.source_identity.strip():
        return "Planning data is missing spatial or provider-product provenance."
    if data.locality_id != request.profile.locality_id:
        return "Planning data does not match the profile's confirmed coarse locality."
    return None


def _has_outdoor_exertion(profile: HouseholdProfile) -> bool:
    return any(
        interval.environment is EnvironmentType.OUTDOOR
        and interval.activity_category is ActivityCategory.EXERCISE_LEISURE
        for interval in profile.baseline_schedule.intervals
    )


def _aqi_gate(request: OptimizerRequest) -> str | None:
    if not _has_outdoor_exertion(request.profile):
        return None
    result = request.planning_data.national_aqi
    if result is None or result.status is not AQIStatus.COMPLETE or not result.category or result.overall_aqi is None:
        return "A complete CPCB National AQI result is required to evaluate discretionary outdoor exertion."
    if result.methodology_source != METHODOLOGY_SOURCE or result.methodology_version != METHODOLOGY_VERSION:
        return "AQI methodology source/version does not match the verified CPCB calculation service."
    if not 0 <= result.overall_aqi <= 500:
        return "CPCB overall AQI must be within the supported 0–500 range."
    if len(result.pollutant_subindices) < 3 or not ({"PM2.5", "PM10"} & set(result.pollutant_subindices)):
        return "AQI classification lacks pollutant sub-index provenance."
    if any(item.valid_hour_count < 16 for item in result.pollutant_subindices.values()):
        return "AQI contains a pollutant sub-index below CPCB's minimum completeness requirement."
    for pollutant, item in result.pollutant_subindices.items():
        expected_period = "8h" if pollutant in {"CO", "O3"} else "24h"
        expected_unit = "mg/m³" if pollutant == "CO" else "µg/m³"
        if item.averaging_period != expected_period or item.unit != expected_unit:
            return f"AQI sub-index for {pollutant} has an incompatible CPCB averaging period or unit."
        if item.window_end.tzinfo is None or item.window_end.utcoffset() is None:
            return "AQI sub-index timestamps must be timezone-aware."
        if not item.source_id.strip() or not item.station_id.strip():
            return "AQI sub-index is missing its source or station identity."
    worst_pollutant, worst_index = max(
        result.pollutant_subindices.items(), key=lambda item: item[1].subindex,
    )
    if result.overall_aqi != worst_index.subindex or result.dominant_pollutant != worst_pollutant:
        return "AQI overall value/dominant pollutant does not match its validated sub-indices."
    expected_category = (
        "Good" if result.overall_aqi <= 50 else
        "Satisfactory" if result.overall_aqi <= 100 else
        "Moderately polluted" if result.overall_aqi <= 200 else
        "Poor" if result.overall_aqi <= 300 else
        "Very Poor" if result.overall_aqi <= 400 else "Severe"
    )
    if result.category != expected_category:
        return "AQI category does not match its CPCB overall index."
    window_ends = {item.window_end for item in result.pollutant_subindices.values()}
    sources = {item.source_id for item in result.pollutant_subindices.values()}
    stations = {item.station_id for item in result.pollutant_subindices.values()}
    if len(window_ends) != 1 or len(sources) != 1 or len(stations) != 1:
        return "AQI sub-index provenance is not from one source, station and time window."
    window_end = next(iter(window_ends))
    age = request.as_of - window_end
    if age < timedelta(0) or age > timedelta(hours=3):
        return "National AQI classification is outside the three-hour freshness window."
    return None


def _slot_map(data: PlanningData) -> dict[int, PlanningSlot]:
    return {slot.start_minute: slot for slot in data.slots}


def _scenario_for_timeline(
    timeline: DailyTimeline,
    data: PlanningData,
    as_of: datetime,
    scenario_id: str,
) -> ExposureScenario:
    slots = _slot_map(data)
    intervals: list[ExposureInterval] = []
    source_ids = set(data.source_ids)
    for activity in timeline.intervals:
        if activity.start_minute % 60 or activity.end_minute % 60:
            raise ValueError("Schedule activity boundaries do not align to validated hourly resolution.")
        for start_minute in range(activity.start_minute, activity.end_minute, 60):
            slot = slots[start_minute]
            profile = slot.concentrations.get(activity.environment)
            if profile is None:
                raise ValueError(f"Missing {activity.environment.value} concentration at minute {start_minute}.")
            if profile.temporal_support_minutes != 60 or profile.unit != "µg/m³":
                raise ValueError(f"Incompatible unit or averaging resolution at minute {start_minute}.")
            if not set(profile.source_ids).issubset(source_ids):
                raise ValueError("A concentration profile does not match the selected provider source identity.")
            if profile.provenance is ExposureProvenance.SCENARIO_ASSUMPTION and not data.is_fixture:
                raise ValueError("Live optimizer inputs cannot use unregistered scenario-assumption concentrations.")
            support_start = profile.support_start
            support_end = profile.support_end
            if support_start and support_end and support_start >= as_of:
                if profile.provenance is ExposureProvenance.OBSERVED and not data.is_fixture:
                    raise ValueError("Future concentration intervals cannot be labelled as observed.")
            if activity.environment is EnvironmentType.INDOOR:
                if profile.provenance is ExposureProvenance.USER_REPORTED:
                    raise ValueError("User-reported indoor concentration cannot support a quantitative impact claim.")
                if (profile.provenance in {ExposureProvenance.MODELLED, ExposureProvenance.SCENARIO_ASSUMPTION}
                        and not data.is_fixture):
                    raise ValueError("Reviewed indoor scenario evidence is unavailable for live impact calculation.")
            intervals.append(ExposureInterval(
                interval_id=f"{activity.interval_id}:{start_minute}",
                start_minute=start_minute, end_minute=start_minute + 60,
                is_trip=(activity.environment is EnvironmentType.COMMUTE
                         or activity.activity_category is ActivityCategory.COMMUTE),
                concentration=profile,
            ))
    prefix = "fixture:" if data.is_fixture else "optimizer:"
    return ExposureScenario(
        scenario_id=f"{prefix}{scenario_id}", local_date=date.fromisoformat(timeline.date),
        timezone=timeline.timezone, intervals=intervals,
    )


def _window_contains(interval: ActivityInterval, start: int, end: int) -> bool:
    window = interval.feasible_window
    return window is not None and start >= window.start_minute and end <= window.end_minute


def _swap_schedule(
    baseline: DailyTimeline,
    moving: ActivityInterval,
    destination: ActivityInterval,
) -> DailyTimeline:
    source_start, source_end = moving.start_minute, moving.end_minute
    target_start, target_end = destination.start_minute, destination.end_minute
    updated: list[ActivityInterval] = []
    for item in baseline.intervals:
        if item.interval_id == moving.interval_id:
            updated.append(item.model_copy(update={"start_minute": target_start, "end_minute": target_end}))
        elif item.interval_id == destination.interval_id:
            updated.append(item.model_copy(update={"start_minute": source_start, "end_minute": source_end}))
        else:
            updated.append(item.model_copy(deep=True))
    updated.sort(key=lambda item: (item.start_minute, item.end_minute, item.interval_id))
    return DailyTimeline(
        timeline_id=f"{baseline.timeline_id}:candidate:{moving.interval_id}:{target_start}",
        date=baseline.date, timezone=baseline.timezone, intervals=updated,
    )


def _action_rejection(option: ScheduleMoveOption, activity: ActivityInterval, target_start: int,
                      request: OptimizerRequest,
                      actions: dict[str, dict[str, Any]], reviewed_source_ids: set[str], config: dict[str, Any]) -> str | None:
    if not option.action_ids:
        return None
    if not option.eligibility_confirmed:
        return "Action preconditions have not been confirmed by the adult."
    for action_id in option.action_ids:
        action = actions.get(action_id)
        if action is None:
            return f"Unknown action ID {action_id}; it is not in the reviewed Action Library."
        if action.get("review_status") != "source-checked":
            return f"Action {action_id} is not source-checked."
        evidence = set(action.get("evidence_ids", []))
        if not evidence or not evidence.issubset(reviewed_source_ids):
            return f"Action {action_id} has missing or unverified evidence references."
        rule = config.get("supported_action_rules", {}).get(action_id)
        if rule is None:
            return f"Action {action_id} has no typed optimizer eligibility rule."
        expected_category = rule.get("category")
        if rule.get("requires_no_indoor_source") and (
            request.profile.has_combustion_cooking or request.profile.has_combustion_heating
            or request.profile.smoking_in_home or request.profile.incense_or_coils_used
        ):
            return "Indoor combustion or another indoor source makes this action unsafe or inapplicable."
        if rule.get("requires_purifier") and not request.profile.has_indoor_purifier:
            return "The household does not confirm the purifier precondition for this action."
        if expected_category == "indoor" and activity.environment is not EnvironmentType.INDOOR:
            return f"Action {action_id} does not apply to the selected indoor activity."
        if expected_category == "outdoor_exertion" and not (
            activity.environment is EnvironmentType.OUTDOOR
            and activity.activity_category is ActivityCategory.EXERCISE_LEISURE
        ):
            return f"Action {action_id} does not apply to discretionary outdoor exertion."
        minimum_aqi = rule.get("minimum_aqi")
        aqi = request.planning_data.national_aqi
        if minimum_aqi is not None and (aqi is None or aqi.status is not AQIStatus.COMPLETE
                                        or aqi.overall_aqi is None or aqi.overall_aqi < minimum_aqi):
            return f"AQI trigger for action {action_id} is not met or is unavailable."
        target_minimum = rule.get("target_start_minute_min")
        target_maximum = rule.get("target_start_minute_max_exclusive")
        if target_minimum is not None and not (target_minimum <= target_start < target_maximum):
            return f"Feasible window does not match the supported time band for action {action_id}."
    return None


def _policy_rejection(
    timeline: DailyTimeline,
    request: OptimizerRequest,
    policy_rules: list[PolicyRule],
) -> str | None:
    aqi_result = request.planning_data.national_aqi
    for activity in timeline.intervals:
        outdoor_exertion = (
            activity.environment is EnvironmentType.OUTDOOR
            and activity.activity_category is ActivityCategory.EXERCISE_LEISURE
        )
        if outdoor_exertion:
            if aqi_result is None or aqi_result.status is not AQIStatus.COMPLETE or not aqi_result.category:
                return "AQI is unavailable for discretionary outdoor-exertion policy evaluation."
            if aqi_result.overall_aqi is not None and aqi_result.overall_aqi >= 201:
                return "Poor-or-worse AQI constrains discretionary outdoor exertion under the adopted NCDC advisory."
        policy_activities = {activity.activity_category.value}
        if activity.activity_category is ActivityCategory.COMMUTE:
            policy_activities.add("commute")
            if activity.commute_mode in {"car_ac", "car_non_ac", "two_wheeler", "auto_rickshaw"}:
                policy_activities.update({"vehicle_use", "personal_transport"})
        if outdoor_exertion:
            policy_activities.add("outdoor_exertion")
        for rule in policy_rules:
            if rule.activity not in policy_activities:
                continue
            if rule.minimum_aqi_category and (
                aqi_result is None or aqi_result.status is not AQIStatus.COMPLETE or not aqi_result.category
            ):
                return f"AQI is unavailable to evaluate policy {rule.policy_id}."
            decision = evaluate_policy(rule, PolicyContext(
                jurisdiction=request.jurisdiction, entity=request.entity,
                activity=rule.activity, today=date.fromisoformat(timeline.date),
                aqi_category=aqi_result.category if aqi_result else None,
                is_fixed=activity.is_fixed,
                is_essential=(activity.is_fixed and activity.activity_category in {
                    ActivityCategory.COMMUTE, ActivityCategory.WORK_STUDY,
                }),
            ))
            if decision.applies and decision.constraint == "avoid_discretionary_exertion":
                return f"Applicable public-health advice constrains outdoor exertion: {decision.reason}"
            if decision.applies and decision.constraint == "legal_restriction" and not activity.is_fixed:
                return f"Applicable official restriction blocks outdoor exertion: {decision.reason}"
    return None


def _make_candidates(
    timeline: DailyTimeline,
    options: list[ScheduleMoveOption],
    resolution: int,
) -> Iterator[
    tuple[
        ScheduleMoveOption,
        ActivityInterval | None,
        tuple[ActivityInterval, DailyTimeline] | None,
        str | None,
    ]
]:
    by_start = {item.start_minute: item for item in timeline.intervals}
    baseline_ids = {item.interval_id for item in timeline.intervals}
    for option in options:
        moving = next((item for item in timeline.intervals if item.interval_id == option.interval_id), None)
        if moving is None:
            yield option, None, None, f"Unknown baseline interval ID {option.interval_id}."
            continue
        if moving.is_fixed:
            yield option, None, None, f"Interval {moving.interval_id} is fixed and cannot be moved."
            continue
        window = moving.feasible_window
        if window is None:
            yield option, moving, None, f"Interval {moving.interval_id} has no adult-confirmed feasible window."
            continue
        if moving.start_minute % resolution or moving.duration_minutes % resolution:
            yield option, moving, None, "Activity duration or start is finer than the validated data resolution."
            continue
        found = False
        first = ((window.start_minute + resolution - 1) // resolution) * resolution
        last = window.end_minute - moving.duration_minutes
        for target_start in range(first, last + 1, resolution):
            if target_start == moving.start_minute:
                continue
            destination = by_start.get(target_start)
            if destination is None or destination.interval_id == moving.interval_id:
                continue
            if destination.duration_minutes != moving.duration_minutes or destination.is_fixed:
                continue
            if destination.start_minute % resolution or not _window_contains(destination, moving.start_minute,
                                                                               moving.start_minute + moving.duration_minutes):
                continue
            found = True
            schedule = _swap_schedule(timeline, moving, destination)
            if {item.interval_id for item in schedule.intervals} != baseline_ids:
                yield option, moving, None, "Candidate did not preserve every baseline activity."
                continue
            valid, error = validate_proposed_schedule_preserves_fixed(timeline, schedule)
            if not valid:
                yield option, moving, None, error or "Candidate changed a fixed commitment."
                continue
            yield option, moving, (destination, schedule), None
        if not found:
            yield option, moving, None, "No matching-duration, adjustable destination exists inside both confirmed feasible windows."


def _scenario_profile_error(
    data: PlanningData,
    timeline: DailyTimeline,
    as_of: datetime,
) -> str | None:
    try:
        scenario = _scenario_for_timeline(timeline, data, as_of, "validation")
        result = calculate_daily_exposure(scenario)
        if result.status is not ExposureStatus.COMPLETE:
            return "; ".join(result.reasons)
    except (ValueError, KeyError) as exc:
        return str(exc)
    return None


def _transport_impact(
    option: ScheduleMoveOption,
    config: dict[str, Any],
    source_rows: dict[str, dict[str, Any]],
) -> tuple[TransportImpact, float]:
    reasons: list[str] = []
    if option.avoided_vehicle_km is None:
        reasons.append("Avoided vehicle-kilometre data is unavailable or unsupported.")
        sustainability = 0.0
        vehicle_km = None
    else:
        vehicle_km = option.avoided_vehicle_km
        sustainability = min(1.0, vehicle_km / option.baseline_vehicle_km)
    co2e = None
    selected_factor = None
    if option.emission_factor_id and vehicle_km is not None:
        factors = config.get("emission_factors", {})
        factor = factors.get(option.emission_factor_id)
        source = source_rows.get(factor.get("source_id", "")) if isinstance(factor, dict) else None
        if (factor and factor.get("unit") == "kg_CO2e/vehicle_km"
                and source and source.get("transport_emission_factor_eligible") is True
                and source.get("review_status") in {"source-checked", "expert-reviewed"}):
            co2e = vehicle_km * factor["value"]
            selected_factor = option.emission_factor_id
        else:
            reasons.append("Requested emission factor is not registered, applicable, and source-checked.")
    if co2e is None and not any("emission factor" in reason.lower() for reason in reasons):
        reasons.append("No reviewed, applicable emission factor is registered; CO₂e is unavailable.")
    return TransportImpact(avoided_vehicle_km=vehicle_km, co2e_kg=co2e,
                           emission_factor_id=selected_factor, reasons=reasons), sustainability


def optimize_routine(request: OptimizerRequest) -> OptimizerResult:
    """Enumerate feasible hour-aligned swaps, apply hard gates, then rank survivors."""
    try:
        config = _read_json(_CONFIG_PATH)
        action_library = _read_json(_ACTION_PATH)
        source_registry = _read_json(_SOURCE_PATH)
        policy_registry = _read_json(_POLICY_PATH)
    except (OSError, JSONDecodeError, ValueError) as exc:
        return _unavailable(request, f"Optimizer registry/configuration unavailable: {type(exc).__name__}.")

    config_version = str(config.get("config_version", "unknown"))
    weights = config.get("scoring_weights", {})
    expected_weights = {"exposure_benefit", "practical_feasibility", "sustainability", "cost_suitability"}
    if set(weights) != expected_weights or any(not 0 <= value <= 1 for value in weights.values()) or abs(sum(weights.values()) - 1) > 1e-9:
        return _unavailable(request, "Optimizer scoring configuration has invalid weights.", config_version)
    try:
        data_error = _data_gate(request, config)
    except (KeyError, TypeError, ValueError):
        return _unavailable(request, "Optimizer configuration is malformed or incomplete.", config_version)
    if data_error:
        return _unavailable(request, data_error, config_version)
    if not request.profile_confirmed_by_adult:
        return _unavailable(request, "Routine profile must be explicitly confirmed by an adult.", config_version)
    date_error = None
    try:
        _timezone(request.profile.baseline_schedule.timezone)
    except ValueError as exc:
        date_error = str(exc)
    if date_error:
        return _unavailable(request, date_error, config_version)
    if any(item.start_minute % 60 or item.end_minute % 60
           for item in request.profile.baseline_schedule.intervals):
        return _unavailable(request, "Baseline activity boundaries do not align to the validated 60-minute provider resolution.", config_version)
    baseline_data_error = _scenario_profile_error(
        request.planning_data, request.profile.baseline_schedule, request.as_of,
    )
    if baseline_data_error:
        return _unavailable(request, f"A complete concentration scenario cannot be built: {baseline_data_error}", config_version)

    # Current AQI policy cannot be guessed from PM2.5 forecast values.
    if _has_outdoor_exertion(request.profile) and _aqi_gate(request):
        return _unavailable(request, _aqi_gate(request) or "AQI unavailable.", config_version)

    actions = {row["id"]: row for row in action_library.get("actions", []) if isinstance(row, dict) and row.get("id")}
    reviewed_source_ids = {
        row["source_id"] for row in source_registry.get("sources", [])
        if row.get("review_status") in {"source-checked", "expert-reviewed"} and row.get("source_id")
    }
    source_rows = {row["source_id"]: row for row in source_registry.get("sources", [])
                   if isinstance(row, dict) and row.get("source_id")}
    try:
        verified_policy_rules = policy_rules_from_registry(policy_registry)
    except (KeyError, TypeError, ValueError):
        return _unavailable(request, "Verified policy registry cannot be loaded safely.", config_version)
    rejected: list[RejectedOptimizerOption] = []
    survivors: list[OptimizerAlternative] = []
    baseline_scenario = _scenario_for_timeline(
        request.profile.baseline_schedule, request.planning_data, request.as_of, "baseline",
    )
    baseline_exposure = None

    for option, moving, generated, generation_error in _make_candidates(
        request.profile.baseline_schedule, request.move_options,
        int(config["temporal_resolution_minutes"]),
    ):
        action_ids = option.action_ids
        if generation_error:
            rejected.append(RejectedOptimizerOption(candidate_id=f"move:{option.interval_id}:none",
                interval_id=option.interval_id, action_ids=action_ids, reason=generation_error))
            continue
        if moving is None or generated is None:
            rejected.append(RejectedOptimizerOption(candidate_id=f"move:{option.interval_id}:none",
                interval_id=option.interval_id, action_ids=action_ids,
                reason="Candidate generation did not produce a complete schedule."))
            continue
        destination, schedule = generated
        candidate_id = f"move:{moving.interval_id}:{destination.start_minute:04d}"
        if option.cost_inr > request.household_budget_inr:
            rejected.append(RejectedOptimizerOption(candidate_id=candidate_id, interval_id=option.interval_id,
                action_ids=action_ids, reason="Incremental cost exceeds the adult-confirmed household budget."))
            continue
        action_error = _action_rejection(
            option, moving, destination.start_minute, request, actions, reviewed_source_ids, config,
        )
        if action_error:
            rejected.append(RejectedOptimizerOption(candidate_id=candidate_id, interval_id=option.interval_id,
                action_ids=action_ids, reason=action_error))
            continue
        if option.avoided_vehicle_km is not None:
            supported_transport = any(
                config.get("supported_action_rules", {}).get(action_id, {}).get("category") == "transport"
                for action_id in action_ids
            )
            if moving.activity_category is not ActivityCategory.COMMUTE or not supported_transport:
                rejected.append(RejectedOptimizerOption(candidate_id=candidate_id,
                    interval_id=option.interval_id, action_ids=action_ids,
                    reason="Vehicle-kilometre changes require a typed, supported transport alternative and route evidence."))
                continue
        if option.practical_feasibility <= 0:
            rejected.append(RejectedOptimizerOption(candidate_id=candidate_id, interval_id=option.interval_id,
                action_ids=action_ids, reason="Adult-confirmed practical feasibility is zero."))
            continue
        policy_error = _policy_rejection(schedule, request, verified_policy_rules)
        if policy_error:
            rejected.append(RejectedOptimizerOption(candidate_id=candidate_id, interval_id=option.interval_id,
                action_ids=action_ids, reason=policy_error))
            continue
        if option.cost_inr > 0 and not option.cost_evidence_id.strip():
            rejected.append(RejectedOptimizerOption(candidate_id=candidate_id, interval_id=option.interval_id,
                action_ids=action_ids, reason="Positive incremental cost has no evidence reference."))
            continue
        try:
            proposed_scenario = _scenario_for_timeline(
                schedule, request.planning_data, request.as_of, candidate_id,
            )
        except (ValueError, KeyError) as exc:
            rejected.append(RejectedOptimizerOption(candidate_id=candidate_id, interval_id=option.interval_id,
                action_ids=action_ids, reason=f"Candidate concentration coverage unavailable: {exc}"))
            continue
        exposure = compare_daily_exposure(baseline_scenario, proposed_scenario)
        if exposure.status is not ExposureStatus.COMPLETE or exposure.full_day_reduction.low_percent is None:
            rejected.append(RejectedOptimizerOption(candidate_id=candidate_id, interval_id=option.interval_id,
                action_ids=action_ids, reason="Comparable complete 24-hour exposure is unavailable."))
            continue
        conservative_benefit = max(0.0, exposure.full_day_reduction.low_percent / 100)
        if conservative_benefit <= 0:
            rejected.append(RejectedOptimizerOption(candidate_id=candidate_id, interval_id=option.interval_id,
                action_ids=action_ids, reason="The conservative low scenario does not establish a positive exposure benefit."))
            continue
        transport, sustainability = _transport_impact(option, config, source_rows)
        cost_suitability = 1.0 if request.household_budget_inr == 0 else max(
            0.0, 1.0 - option.cost_inr / request.household_budget_inr)
        weights = config["scoring_weights"]
        score = (
            weights["exposure_benefit"] * conservative_benefit
            + weights["practical_feasibility"] * option.practical_feasibility
            + weights["sustainability"] * sustainability
            + weights["cost_suitability"] * cost_suitability
        )
        if baseline_exposure is None:
            baseline_exposure = calculate_daily_exposure(baseline_scenario)
        assumptions = [
            f"Optimizer configuration {config_version}.",
            f"Provider temporal resolution preserved at {request.planning_data.temporal_resolution_minutes} minutes.",
            "Conservative exposure benefit uses the low scenario reduction; low/central/high are not calibrated confidence intervals.",
        ]
        evidence_ids = sorted(set(request.planning_data.source_ids + [option.cost_evidence_id]))
        for action_id in action_ids:
            evidence_ids.extend(actions[action_id].get("evidence_ids", []))
        evidence_ids = sorted(set(evidence_ids))
        if option.avoided_vehicle_km is not None and option.vehicle_km_evidence_id:
            evidence_ids.append(option.vehicle_km_evidence_id)
        if option.baseline_vehicle_km_evidence_id:
            evidence_ids.append(option.baseline_vehicle_km_evidence_id)
        if exposure.is_fixture:
            assumptions.append("Planning inputs are recorded test fixtures; this is not a live recommendation.")
        survivors.append(OptimizerAlternative(
            candidate_id=candidate_id, moved_interval_id=moving.interval_id,
            schedule=schedule, action_ids=action_ids, claim_inputs=exposure, score=score,
            score_components=ScoreComponents(exposure_benefit=conservative_benefit,
                feasibility=option.practical_feasibility, sustainability=sustainability,
                cost_suitability=cost_suitability),
            transport=transport, reasons=["Preserves fixed commitments and confirmed feasible windows."],
            assumptions=assumptions, evidence_ids=evidence_ids,
            is_fixture=exposure.is_fixture or request.planning_data.is_fixture,
        ))

    survivors.sort(key=lambda item: (
        -item.score,
        -item.score_components.exposure_benefit,
        -item.score_components.feasibility,
        item.candidate_id,
    ))
    if not survivors:
        return OptimizerResult(
            status=OptimizerResultStatus.NO_FEASIBLE_ALTERNATIVE, reason=_NO_ALTERNATIVE,
            reasons=[_NO_ALTERNATIVE], alternatives=[], rejected=rejected,
            optimizer_config_version=config_version,
            source_registry_version=str(source_registry.get("registry_version", "unknown")),
            policy_registry_version=str(policy_registry.get("registry_version", "unknown")),
            action_library_version=str(action_library.get("library_version", "unknown")),
            provider=request.planning_data.provider, source_identity=request.planning_data.source_identity,
            locality_id=request.planning_data.locality_id,
            spatial_resolution=request.planning_data.spatial_resolution,
            temporal_resolution_minutes=request.planning_data.temporal_resolution_minutes,
            provider_retrieval_timestamp=request.planning_data.retrieval_timestamp,
            freshness_state=request.planning_data.freshness_state,
            data_quality_status=request.planning_data.data_quality_status,
            aqi_methodology_version=(request.planning_data.national_aqi.methodology_version
                                     if request.planning_data.national_aqi else None),
            is_fixture=request.planning_data.is_fixture,
        )
    return OptimizerResult(
        status=OptimizerResultStatus.RANKED, reason="Feasible alternatives were generated and ranked after hard constraints.",
        reasons=[], baseline_exposure=baseline_exposure, alternatives=survivors, rejected=rejected,
        optimizer_config_version=config_version,
        source_registry_version=str(source_registry.get("registry_version", "unknown")),
        policy_registry_version=str(policy_registry.get("registry_version", "unknown")),
        action_library_version=str(action_library.get("library_version", "unknown")),
        provider=request.planning_data.provider, source_identity=request.planning_data.source_identity,
        locality_id=request.planning_data.locality_id,
        spatial_resolution=request.planning_data.spatial_resolution,
        temporal_resolution_minutes=request.planning_data.temporal_resolution_minutes,
        provider_retrieval_timestamp=request.planning_data.retrieval_timestamp,
        freshness_state=request.planning_data.freshness_state,
        data_quality_status=request.planning_data.data_quality_status,
        aqi_methodology_version=(request.planning_data.national_aqi.methodology_version
                                 if request.planning_data.national_aqi else None),
        is_fixture=request.planning_data.is_fixture,
    )
