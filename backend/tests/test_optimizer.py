"""Fixture-labelled contracts for feasible deterministic routine optimization."""

from datetime import date, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from backend.app.schemas.aqi import AQIStatus, NationalAQIResult, PollutantSubindex
from backend.app.schemas.exposure import ConcentrationProfile, ExposureProvenance
from backend.app.schemas.optimizer import (
    OptimizerRequest,
    OptimizerResultStatus,
    PlanningData,
    PlanningSlot,
    ScheduleMoveOption,
)
from backend.app.schemas.timeline import (
    ActivityCategory,
    ActivityInterval,
    CommuteMode,
    DailyTimeline,
    EnvironmentType,
    HouseholdProfile,
    TimeWindow,
)
from backend.app.services.optimizer import optimize_routine
from backend.app.services.aqi import METHODOLOGY_SOURCE, METHODOLOGY_VERSION


FIXTURE_SOURCE = "fixture:optimizer-hourly-grid"
LOCAL_TZ = timezone(timedelta(hours=5, minutes=30))
PLAN_DATE = date(2026, 11, 24)
AS_OF = datetime(2026, 11, 24, 0, 0, tzinfo=LOCAL_TZ)


def make_profile(start_minute: int, value: float, *, low: float | None = None,
                 high: float | None = None) -> ConcentrationProfile:
    start = datetime.combine(PLAN_DATE, datetime.min.time(), tzinfo=LOCAL_TZ) + timedelta(minutes=start_minute)
    return ConcentrationProfile(
        pollutant="PM2.5", low=value * 0.9 if low is None else low, central=value,
        high=value * 1.1 if high is None else high, unit="µg/m³",
        source_ids=[FIXTURE_SOURCE], provenance=ExposureProvenance.OBSERVED,
        support_start=start, support_end=start + timedelta(hours=1), temporal_support_minutes=60,
    )


def baseline_timeline() -> DailyTimeline:
    intervals = [
        ActivityInterval(interval_id="sleep", start_minute=0, end_minute=360,
            environment="indoor", activity_category="sleep", title="Sleep"),
        ActivityInterval(interval_id="exercise", start_minute=360, end_minute=420,
            environment="outdoor", activity_category="exercise_leisure", title="Walk",
            feasible_window=TimeWindow(start_minute=720, end_minute=840)),
        ActivityInterval(interval_id="commute", start_minute=420, end_minute=480,
            environment="commute", activity_category="commute", title="Essential commute",
            is_fixed=True, commute_mode=CommuteMode.BUS),
        ActivityInterval(interval_id="work", start_minute=480, end_minute=720,
            environment="indoor", activity_category="work_study", title="Work shift", is_fixed=True),
        ActivityInterval(interval_id="rest", start_minute=720, end_minute=780,
            environment="indoor", activity_category="home_routine", title="Home routine",
            feasible_window=TimeWindow(start_minute=360, end_minute=420)),
        ActivityInterval(interval_id="rest2", start_minute=780, end_minute=840,
            environment="indoor", activity_category="home_routine", title="Home routine 2",
            feasible_window=TimeWindow(start_minute=360, end_minute=420)),
        ActivityInterval(interval_id="home", start_minute=840, end_minute=1440,
            environment="indoor", activity_category="home_routine", title="Home"),
    ]
    return DailyTimeline(timeline_id="fixture:baseline", date=PLAN_DATE.isoformat(),
        timezone="Asia/Kolkata", intervals=intervals)


def complete_aqi(category: str = "Good", value: int = 40) -> NationalAQIResult:
    window_end = AS_OF - timedelta(minutes=30)
    subindices = {
        pollutant: PollutantSubindex(
            concentration=55, unit="µg/m³", averaging_period="24h", valid_hour_count=16,
            subindex=value, source_id="fixture:aqi-window", station_id="fixture:station",
            window_end=window_end,
        )
        for pollutant in ("PM2.5", "PM10", "NO2")
    }
    return NationalAQIResult(status=AQIStatus.COMPLETE, overall_aqi=value,
        category=category, dominant_pollutant="PM2.5", pollutant_subindices=subindices,
        methodology_source=METHODOLOGY_SOURCE, methodology_version=METHODOLOGY_VERSION)


def planning_data(*, stale: bool = False, category: str = "Good",
                  omit_indoor_at: int | None = None, high_values: bool = False) -> PlanningData:
    slots = []
    for minute in range(0, 1440, 60):
        values = {
            EnvironmentType.INDOOR: 100.0,
            EnvironmentType.OUTDOOR: 200.0 if minute < 720 else 80.0,
            EnvironmentType.COMMUTE: 180.0,
        }
        profiles = {
            environment: make_profile(minute, value,
                low=value * (0.8 if high_values else 0.999),
                high=value * (1.2 if high_values else 1.001))
            for environment, value in values.items()
            if not (environment is EnvironmentType.INDOOR and minute == omit_indoor_at)
        }
        slots.append(PlanningSlot(start_minute=minute, concentrations=profiles))
    return PlanningData(
        provider="Fixture provider", source_identity="fixture:hourly-environment-grid",
        locality_id="loc_delhi_central",
        source_ids=[FIXTURE_SOURCE], spatial_resolution="fixture-only 1 km grid",
        temporal_resolution_minutes=60,
        retrieval_timestamp=AS_OF - timedelta(hours=4 if stale else 1),
        freshness_state="fresh", data_quality_status="valid",
        is_live=False, is_fixture=True, slots=slots,
        national_aqi=complete_aqi(category, 250 if category == "Poor" else 40),
    )


def optimizer_request(*, baseline: DailyTimeline | None = None, data: PlanningData | None = None,
                      options: list[ScheduleMoveOption] | None = None,
                      budget: float = 0) -> OptimizerRequest:
    timeline = baseline or baseline_timeline()
    profile = HouseholdProfile(profile_id="fixture:adult-confirmed", locality_id="loc_delhi_central",
        baseline_schedule=timeline)
    return OptimizerRequest(
        profile=profile, profile_confirmed_by_adult=True,
        planning_data=data or planning_data(), as_of=AS_OF,
        move_options=([ScheduleMoveOption(interval_id="exercise", cost_inr=0,
            cost_evidence_id="adult-confirmed:no-incremental-cost", practical_feasibility=1.0)]
            if options is None else options),
        household_budget_inr=budget, jurisdiction="India (National)", entity="general_public",
    )


def test_generates_feasible_swap_preserves_fixed_commitments_and_propagates_exposure_ranges():
    result = optimize_routine(optimizer_request(data=planning_data()))

    assert result.status is OptimizerResultStatus.RANKED
    assert len(result.alternatives) == 2
    alternative = result.alternatives[0]
    assert alternative.schedule.date == PLAN_DATE.isoformat()
    assert alternative.schedule.intervals[2].start_minute == 420
    assert alternative.schedule.intervals[2].is_fixed is True
    assert alternative.claim_inputs is not None
    assert alternative.claim_inputs.baseline.low_total < alternative.claim_inputs.baseline.central_total
    assert alternative.claim_inputs.baseline.central_total < alternative.claim_inputs.baseline.high_total
    assert alternative.is_fixture is True
    assert alternative.evidence_ids == sorted([FIXTURE_SOURCE, "adult-confirmed:no-incremental-cost"])
    assert result.alternatives[0].action_ids == []


def test_impossible_windows_are_rejected_without_forcing_a_candidate():
    timeline = baseline_timeline()
    timeline.intervals[1].feasible_window = TimeWindow(start_minute=900, end_minute=960)
    result = optimize_routine(optimizer_request(baseline=timeline))

    assert result.status is OptimizerResultStatus.NO_FEASIBLE_ALTERNATIVE
    assert result.alternatives == []
    assert "no safe/feasible alternative" in result.reason.lower()


def test_empty_candidate_set_and_unconfirmed_profile_abstain_explicitly():
    empty = optimize_routine(optimizer_request(options=[]))
    unconfirmed_request = optimizer_request()
    unconfirmed_request.profile_confirmed_by_adult = False
    unconfirmed = optimize_routine(unconfirmed_request)

    assert empty.status is OptimizerResultStatus.NO_FEASIBLE_ALTERNATIVE
    assert "no safe/feasible alternative" in empty.reason.lower()
    assert unconfirmed.status is OptimizerResultStatus.UNAVAILABLE
    assert any("confirmed by an adult" in item.lower() for item in unconfirmed.reasons)


def test_fixed_commute_is_never_a_move_candidate():
    result = optimize_routine(optimizer_request(options=[ScheduleMoveOption(
        interval_id="commute", cost_inr=0, cost_evidence_id="adult-confirmed:free",
        practical_feasibility=1.0,
    )]))

    assert result.status is OptimizerResultStatus.NO_FEASIBLE_ALTERNATIVE
    assert any("fixed" in rejection.reason.lower() for rejection in result.rejected)


def test_poor_aqi_and_applicable_ncdc_rule_reject_discretionary_outdoor_exertion():
    result = optimize_routine(optimizer_request(data=planning_data(category="Poor")))

    assert result.status is OptimizerResultStatus.NO_FEASIBLE_ALTERNATIVE
    assert any("outdoor exertion" in rejection.reason.lower() for rejection in result.rejected)
    assert result.baseline_exposure is None  # hard filters precede ranking/calculation


def test_stale_and_missing_hourly_data_are_unavailable():
    stale = optimize_routine(optimizer_request(data=planning_data(stale=True)))
    missing = optimize_routine(optimizer_request(data=planning_data(omit_indoor_at=600)))

    assert stale.status is OptimizerResultStatus.UNAVAILABLE
    assert any("freshness" in reason.lower() for reason in stale.reasons)
    assert missing.status is OptimizerResultStatus.UNAVAILABLE
    assert any("indoor" in reason.lower() for reason in missing.reasons)


def test_household_cost_limit_filters_candidate():
    option = ScheduleMoveOption(interval_id="exercise", cost_inr=25,
        cost_evidence_id="adult-confirmed:fare-change", practical_feasibility=0.8)
    result = optimize_routine(optimizer_request(options=[option], budget=10))

    assert result.status is OptimizerResultStatus.NO_FEASIBLE_ALTERNATIVE
    assert any("budget" in rejection.reason.lower() for rejection in result.rejected)


def test_ranked_order_is_deterministic_and_has_stable_tie_breaking():
    request = optimizer_request()
    first = optimize_routine(request)
    second = optimize_routine(request)

    assert [item.candidate_id for item in first.alternatives] == [item.candidate_id for item in second.alternatives]
    assert [item.score for item in first.alternatives] == [item.score for item in second.alternatives]
    assert [item.candidate_id for item in first.alternatives] == [
        "move:exercise:0720", "move:exercise:0780",
    ]


def test_policy_partial_aqi_and_missing_freshness_data_abstain():
    data = planning_data()
    data.national_aqi = complete_aqi()
    data.national_aqi.status = AQIStatus.PARTIAL
    data.national_aqi.category = None
    result = optimize_routine(optimizer_request(data=data))

    assert result.status is OptimizerResultStatus.UNAVAILABLE
    assert any("aqi" in reason.lower() for reason in result.reasons)


def test_indoor_combustion_actions_are_filtered_before_ranking():
    timeline = baseline_timeline()
    profile = HouseholdProfile(profile_id="fixture:combustion", locality_id="loc_delhi_central",
        baseline_schedule=timeline, has_combustion_cooking=True)
    option = ScheduleMoveOption(interval_id="exercise", cost_inr=0,
        cost_evidence_id="adult-confirmed:free", practical_feasibility=1,
        action_ids=["act_in_001"], eligibility_confirmed=True)
    result = optimize_routine(OptimizerRequest(
        profile=profile, profile_confirmed_by_adult=True,
        planning_data=planning_data(category="Poor"), as_of=AS_OF,
        move_options=[option], household_budget_inr=0,
        jurisdiction="India (National)", entity="general_public",
    ))

    assert result.status is OptimizerResultStatus.NO_FEASIBLE_ALTERNATIVE
    assert any("combustion" in rejection.reason.lower() for rejection in result.rejected)


def test_missing_emission_factor_never_produces_co2e_and_same_inputs_replay():
    request = optimizer_request()
    first = optimize_routine(request)
    second = optimize_routine(request)

    assert first.alternatives[0].transport.co2e_kg is None
    assert any("emission factor" in reason.lower() for reason in first.alternatives[0].transport.reasons)
    assert first.model_dump(mode="json") == second.model_dump(mode="json")


def test_wide_uncertainty_does_not_rank_a_candidate_without_conservative_benefit():
    result = optimize_routine(optimizer_request(data=planning_data(high_values=True)))

    assert result.status is OptimizerResultStatus.NO_FEASIBLE_ALTERNATIVE
    assert any("conservative low scenario" in rejection.reason.lower() for rejection in result.rejected)


def test_fixture_data_cannot_be_marked_live_and_unsupported_transport_is_rejected():
    payload = planning_data().model_dump()
    payload["is_live"] = True
    with pytest.raises(ValidationError):
        PlanningData.model_validate(payload)

    option = ScheduleMoveOption(interval_id="exercise", cost_inr=0,
        cost_evidence_id="adult-confirmed:free", practical_feasibility=1,
        avoided_vehicle_km=1.0, vehicle_km_evidence_id="adult-confirmed:trip-log",
        baseline_vehicle_km=10.0, baseline_vehicle_km_evidence_id="adult-confirmed:baseline-trips")
    result = optimize_routine(optimizer_request(options=[option]))
    assert result.status is OptimizerResultStatus.NO_FEASIBLE_ALTERNATIVE
    assert any("typed, supported transport alternative" in rejection.reason.lower()
               for rejection in result.rejected)


def test_invalid_data_resolution_and_unknown_action_are_rejected():
    data = planning_data()
    payload = data.model_dump()
    payload["temporal_resolution_minutes"] = 30
    with pytest.raises(ValidationError):
        PlanningData.model_validate(payload)
    option = ScheduleMoveOption(interval_id="exercise", cost_inr=0,
        cost_evidence_id="adult-confirmed:free", practical_feasibility=1,
        action_ids=["act_does_not_exist"], eligibility_confirmed=True)
    result = optimize_routine(optimizer_request(options=[option]))
    assert result.status is OptimizerResultStatus.NO_FEASIBLE_ALTERNATIVE
    assert any("unknown action" in rejection.reason.lower() for rejection in result.rejected)
