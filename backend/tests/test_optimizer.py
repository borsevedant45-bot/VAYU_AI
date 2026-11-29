"""Fixture-labelled contracts for feasible deterministic routine optimization."""

import pytest
from pydantic import ValidationError

from backend.app.schemas.aqi import AQIStatus
from backend.app.schemas.optimizer import (
    OptimizerRequest,
    OptimizerResultStatus,
    PlanningData,
    ScheduleMoveOption,
)
from backend.app.schemas.timeline import (
    HouseholdProfile,
    TimeWindow,
)
from backend.app.services.optimizer import optimize_routine
from backend.tests.support.optimizer_fixtures import (
    AS_OF,
    FIXTURE_SOURCE,
    PLAN_DATE,
    baseline_timeline,
    complete_aqi,
    optimizer_request,
    planning_data,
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
