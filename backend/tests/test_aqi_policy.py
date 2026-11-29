"""Test CPCB AQI completeness and deterministic policy applicability."""

from datetime import date, datetime, timezone
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.app.schemas.aqi import AQIObservation, AQIPollutantAverage, AQIStatus
from backend.app.services.aqi import calculate_national_aqi, convert_to_cpcb_unit
from backend.app.schemas.policy import (
    GRAPRetrievalState,
    PolicyContext,
    PolicyException,
    PolicyRule,
    PolicySourceStatus,
)
from backend.app.services.policy import evaluate_policy, grap_status, policy_rules_from_registry


def pollutant(p, value, unit="µg/m³", period="24h", hours=24):
    return AQIPollutantAverage(
        pollutant=p, value=value, unit=unit, averaging_period=period,
        valid_hour_count=hours, source_id="fixture:contract-test",
        station_id="fixture-station-1", window_end=datetime(2026, 11, 24, tzinfo=timezone.utc),
    )


def test_overall_aqi_requires_three_pollutants_including_pm():
    result = calculate_national_aqi(AQIObservation(pollutants=[pollutant("PM2.5", 30), pollutant("NO2", 40)]))
    assert result.status == AQIStatus.PARTIAL
    assert result.overall_aqi is None
    assert "three" in " ".join(result.reasons).lower()


def test_overall_aqi_uses_worst_subindex_and_keeps_concentration_separate():
    result = calculate_national_aqi(AQIObservation(pollutants=[
        pollutant("PM2.5", 60), pollutant("NO2", 40), pollutant("SO2", 40),
    ]))
    assert result.status == AQIStatus.COMPLETE
    assert result.overall_aqi == 100
    assert result.dominant_pollutant == "PM2.5"
    assert result.pollutant_subindices["PM2.5"].concentration == 60
    assert result.pollutant_subindices["PM2.5"].unit == "µg/m³"


def test_cpcb_official_category_wording_is_preserved():
    result = calculate_national_aqi(AQIObservation(pollutants=[
        pollutant("PM2.5", 75), pollutant("NO2", 40), pollutant("SO2", 40),
    ]))
    assert result.category == "Moderately polluted"


def test_cpcb_published_pm25_interpolation_example():
    result = calculate_national_aqi(AQIObservation(pollutants=[
        pollutant("PM2.5", 45), pollutant("NO2", 40), pollutant("SO2", 40),
    ]))
    assert result.pollutant_subindices["PM2.5"].subindex == 75


@pytest.mark.parametrize("pollutant_name,period", [("PM2.5", "8h"), ("CO", "24h")])
def test_pollutant_specific_averaging_period_is_required(pollutant_name, period):
    unit = "mg/m³" if pollutant_name == "CO" else "µg/m³"
    with pytest.raises(ValidationError):
        pollutant(pollutant_name, 1, unit, period)


def test_insufficient_hourly_completeness_prevents_subindex():
    result = calculate_national_aqi(AQIObservation(pollutants=[
        pollutant("PM2.5", 50, hours=15), pollutant("NO2", 40), pollutant("SO2", 40),
    ]))
    assert result.status == AQIStatus.PARTIAL
    assert "PM2.5" not in result.pollutant_subindices
    assert any("16" in reason for reason in result.reasons)


def test_invalid_value_and_unsupported_unit_rejected():
    with pytest.raises(ValidationError):
        pollutant("PM2.5", -1)
    with pytest.raises(ValidationError):
        pollutant("PM2.5", 20, "ppm")


def test_missing_fields_and_malformed_timestamps_are_rejected():
    with pytest.raises(ValidationError):
        AQIPollutantAverage(pollutant="PM2.5", value=20, unit="µg/m³", averaging_period="24h",
            valid_hour_count=24, source_id="fixture:contract-test", station_id="fixture-station-1")
    with pytest.raises(ValidationError):
        AQIPollutantAverage(pollutant="PM2.5", value=20, unit="µg/m³", averaging_period="24h",
            valid_hour_count=24, source_id="fixture:contract-test", station_id="fixture-station-1",
            window_end="not-a-timestamp")
    with pytest.raises(ValidationError):
        AQIObservation(pollutants=[])


def test_co_supported_conversion_micrograms_to_milligrams():
    assert convert_to_cpcb_unit("CO", 2500, "µg/m³") == (2.5, "mg/m³")
    with pytest.raises(ValueError):
        convert_to_cpcb_unit("PM2.5", 1, "mg/m³")


def test_duplicate_pollutant_average_is_rejected():
    with pytest.raises(ValidationError):
        AQIObservation(pollutants=[pollutant("PM2.5", 20), pollutant("PM2.5", 30)])


@pytest.mark.parametrize("field,value", [("station_id", "another-station"), ("source_id", "other-source"),
                                           ("window_end", datetime(2026, 11, 23, tzinfo=timezone.utc))])
def test_aqi_does_not_merge_different_sources_stations_or_windows(field, value):
    first = pollutant("PM2.5", 20)
    second = pollutant("NO2", 30).model_copy(update={field: value})
    with pytest.raises(ValidationError):
        AQIObservation(pollutants=[first, second])


def test_grap_three_state_retrieval_never_infers_stage_from_aqi():
    assert grap_status(GRAPRetrievalState.COULD_NOT_VERIFY).confirmed_stages == []
    assert grap_status(GRAPRetrievalState.OFFICIAL_AUTOMATED, aqi=450).confirmed_stages == []
    assert grap_status(GRAPRetrievalState.TEAM_ENTERED_OFFICIAL_ORDER, order_stage=2).confirmed_stages == []
    assert grap_status(GRAPRetrievalState.OFFICIAL_AUTOMATED, official_stages=[1, 2],
        source_reference="CAQM current status page", source_url="https://caqm.nic.in/landingpage/pages/home").confirmed_stages == [1, 2]
    assert grap_status(GRAPRetrievalState.OFFICIAL_AUTOMATED, official_stages=[1, 2],
        source_reference="fake host", source_url="https://example.org/stages").confirmed_stages == []
    assert grap_status(GRAPRetrievalState.TEAM_ENTERED_OFFICIAL_ORDER, order_stage=2, order_verified=True,
        source_reference="CAQM order dated 2026-11-02", source_url="https://caqm.nic.in/order.pdf").confirmed_stages == [2]


def test_unverified_or_expired_policy_does_not_apply():
    rule = PolicyRule(policy_id="order-1", issuer="CAQM", jurisdiction="Delhi NCR", entity="household",
        activity="commute", source_id="fixture:policy-contract", source_status=PolicySourceStatus.UNVERIFIED,
        effective_start=date(2026, 1, 1), expires_on=date(2026, 12, 31), legal_status=True)
    context = PolicyContext(jurisdiction="Delhi NCR", entity="household", activity="commute", today=date(2026, 11, 24))
    assert evaluate_policy(rule, context).applies is False
    expired = rule.model_copy(update={"source_status": PolicySourceStatus.OFFICIAL_SOURCE_CHECKED, "expires_on": date(2026, 1, 1)})
    assert evaluate_policy(expired, context).applies is False


def test_policy_rejects_future_effective_date_jurisdiction_and_entity_mismatch():
    rule = PolicyRule(policy_id="rule-1", issuer="NCDC", jurisdiction="India", entity="school", activity="outdoor_sports",
        source_id="fixture:policy-contract", source_status=PolicySourceStatus.OFFICIAL_SOURCE_CHECKED,
        effective_start=date(2026, 12, 1), legal_status=False)
    base = dict(entity="school", activity="outdoor_sports", today=date(2026, 11, 24))
    assert not evaluate_policy(rule, PolicyContext(jurisdiction="India", **base)).applies
    assert not evaluate_policy(rule.model_copy(update={"effective_start": date(2026, 1, 1)}),
        PolicyContext(jurisdiction="Delhi NCR", **base)).applies
    assert not evaluate_policy(rule.model_copy(update={"effective_start": date(2026, 1, 1)}),
        PolicyContext(jurisdiction="India", **{**base, "entity": "household"})).applies


def test_policy_exception_excludes_matching_entity_activity():
    rule = PolicyRule(policy_id="rule-1", issuer="CAQM", jurisdiction="Delhi NCR", entity="worksite", activity="construction",
        source_id="fixture:policy-contract", source_status=PolicySourceStatus.OFFICIAL_SOURCE_CHECKED,
        effective_start=date(2026, 1, 1), legal_status=True,
        exceptions=[PolicyException(entity="worksite", activity="construction", exception_id="emergency-repair")])
    context = PolicyContext(jurisdiction="Delhi NCR", entity="worksite", activity="construction",
        today=date(2026, 11, 24), exception_id="emergency-repair")
    assert not evaluate_policy(rule, context).applies


def test_poor_advisory_preserves_fixed_essential_commute():
    rule = PolicyRule(policy_id="ncdc-poor", issuer="MoHFW/NCDC", jurisdiction="India", entity="general_public",
        activity="outdoor_exertion", source_id="fixture:policy-contract", source_status=PolicySourceStatus.OFFICIAL_SOURCE_CHECKED,
        effective_start=date(2025, 11, 1), legal_status=False, minimum_aqi_category="Poor")
    context = PolicyContext(jurisdiction="India", entity="general_public", activity="outdoor_exertion",
        today=date(2026, 11, 24), aqi_category="Poor", is_fixed=True, is_essential=True)
    decision = evaluate_policy(rule, context)
    assert decision.applies
    assert decision.source_id == "fixture:policy-contract"
    assert decision.constraint == "minimize_exposure"
    assert decision.preserves_commitment


def test_fixed_commitment_only_returns_minimization_options_verified_and_eligible():
    rule = PolicyRule(policy_id="ncdc-poor", issuer="MoHFW/NCDC", jurisdiction="India", entity="general_public",
        activity="outdoor_exertion", source_id="fixture:policy-contract", source_status=PolicySourceStatus.OFFICIAL_SOURCE_CHECKED,
        effective_start=date(2025, 11, 1), legal_status=False, minimum_aqi_category="Poor",
        permitted_minimization_option_ids=["act-supported", "act-ineligible"])
    decision = evaluate_policy(rule, PolicyContext(jurisdiction="India", entity="general_public", activity="outdoor_exertion",
        today=date(2026, 11, 24), aqi_category="Poor", is_fixed=True, is_essential=True,
        eligible_minimization_option_ids=["act-supported", "act-other"]))
    assert decision.preserves_commitment
    assert decision.suggested_minimization_option_ids == ["act-supported"]


def test_unknown_policy_does_not_invent_indoor_alternative():
    rule = PolicyRule(policy_id="ncdc-poor", issuer="MoHFW/NCDC", jurisdiction="India", entity="general_public",
        activity="outdoor_exertion", source_id="fixture:policy-contract", source_status=PolicySourceStatus.OFFICIAL_SOURCE_CHECKED,
        effective_start=date(2025, 11, 1), legal_status=False, minimum_aqi_category="Poor")
    decision = evaluate_policy(rule, PolicyContext(jurisdiction="India", entity="general_public", activity="outdoor_exertion",
        today=date(2026, 11, 24), aqi_category="Poor", all_outdoor_options_constrained=True))
    assert decision.suggested_alternative_ids == []
    assert decision.abstain is True


def test_postponement_is_returned_only_when_rule_and_context_allow_it():
    rule = PolicyRule(policy_id="ncdc-poor", issuer="MoHFW/NCDC", jurisdiction="India", entity="general_public",
        activity="outdoor_exertion", source_id="fixture:policy-contract", source_status=PolicySourceStatus.OFFICIAL_SOURCE_CHECKED,
        effective_start=date(2025, 11, 1), legal_status=False, minimum_aqi_category="Poor",
        permitted_postponement_option_ids=["postpone-supported"])
    decision = evaluate_policy(rule, PolicyContext(jurisdiction="India", entity="general_public", activity="outdoor_exertion",
        today=date(2026, 11, 24), aqi_category="Poor", all_outdoor_options_constrained=True,
        eligible_postponement_option_ids=["postpone-supported", "postpone-unverified"]))
    assert decision.suggested_postponement_option_ids == ["postpone-supported"]
    assert not decision.abstain


@pytest.mark.parametrize("combustion", [None, True, False])
def test_ventilation_advice_checks_time_and_indoor_combustion(combustion):
    rule = PolicyRule(policy_id="ncdc-windows", issuer="MoHFW/NCDC", jurisdiction="India", entity="household",
        activity="external_window_opening", source_id="fixture:policy-contract", source_status=PolicySourceStatus.OFFICIAL_SOURCE_CHECKED,
        effective_start=date(2025, 11, 1), legal_status=False, minimum_aqi_category="Poor")
    decision = evaluate_policy(rule, PolicyContext(jurisdiction="India", entity="household", activity="external_window_opening",
        today=date(2026, 11, 24), aqi_category="Poor", local_time_band="morning", indoor_combustion_present=combustion))
    if combustion is None:
        assert decision.applies and decision.abstain and decision.constraint is None
    elif combustion:
        assert decision.safety_warning and decision.abstain
        assert "CO/CO₂" in decision.safety_warning
        assert decision.constraint == "maintain_safe_combustion_ventilation"
    else:
        assert decision.constraint == "avoid_external_window_opening"
    outside_advisory_window = evaluate_policy(rule, PolicyContext(jurisdiction="India", entity="household",
        activity="external_window_opening", today=date(2026, 11, 24), aqi_category="Poor",
        local_time_band="daytime_12_16", indoor_combustion_present=False))
    assert not outside_advisory_window.applies


def test_matching_active_policy_does_not_apply_to_fixed_nonessential_activity_as_ban():
    rule = PolicyRule(policy_id="ncdc-poor", issuer="MoHFW/NCDC", jurisdiction="India", entity="general_public",
        activity="outdoor_exertion", source_id="fixture:policy-contract", source_status=PolicySourceStatus.OFFICIAL_SOURCE_CHECKED,
        effective_start=date(2025, 11, 1), legal_status=False, minimum_aqi_category="Poor")
    decision = evaluate_policy(rule, PolicyContext(jurisdiction="India", entity="general_public", activity="outdoor_exertion",
        today=date(2026, 11, 24), aqi_category="Poor", is_fixed=True, is_essential=True))
    assert decision.constraint == "minimize_exposure"
    assert decision.preserves_commitment
    assert not decision.abstain


def test_ncdc_school_outdoor_advisory_applies_only_to_school_entity():
    registry = json.loads(Path("data/policy_registry.json").read_text(encoding="utf-8"))
    rule = next(rule for rule in policy_rules_from_registry(registry)
                if rule.policy_id == "pol_ncdc_school_outdoor_activity")
    school = evaluate_policy(rule, PolicyContext(jurisdiction="India (National)", entity="school",
        activity="school_outdoor_activity", today=date(2026, 11, 24), aqi_category="Poor"))
    household = evaluate_policy(rule, PolicyContext(jurisdiction="India (National)", entity="household",
        activity="school_outdoor_activity", today=date(2026, 11, 24), aqi_category="Poor"))
    assert school.applies and school.constraint == "recommendation"
    assert not household.applies


def test_future_or_missing_aqi_does_not_apply_category_advisory():
    rule = PolicyRule(policy_id="ncdc-poor", issuer="MoHFW/NCDC", jurisdiction="India", entity="general_public",
        activity="outdoor_exertion", source_id="fixture:policy-contract", source_status=PolicySourceStatus.OFFICIAL_SOURCE_CHECKED,
        effective_start=date(2025, 11, 1), legal_status=False, minimum_aqi_category="Poor")
    for category in (None, "Moderate"):
        decision = evaluate_policy(rule, PolicyContext(jurisdiction="India", entity="general_public", activity="outdoor_exertion",
            today=date(2026, 11, 24), aqi_category=category))
        assert not decision.applies


def test_registry_loader_excludes_unverified_orders_and_aqi_triggered_grap():
    registry = json.loads(Path("data/policy_registry.json").read_text(encoding="utf-8"))
    rules = policy_rules_from_registry(registry)
    assert rules
    assert all(rule.source_id == "src_ncdc_advisory_2025" for rule in rules)
    assert not any("caqm_grap" in rule.policy_id for rule in rules)
    unverified_order = next(row for row in registry["policies"] if row["policy_id"] == "pol_caqm_grap_stage1")
    unverified_order["status"] = "active"
    unverified_order["verification_metadata"] = {"verified_by": "untrusted legacy field"}
    assert not any(rule.policy_id == "pol_caqm_grap_stage1" for rule in policy_rules_from_registry(registry))


def test_open_ended_severe_band_does_not_fabricate_numeric_subindex():
    result = calculate_national_aqi(AQIObservation(pollutants=[
        pollutant("PM2.5", 700), pollutant("NO2", 40), pollutant("SO2", 40),
    ]))
    assert result.status == AQIStatus.PARTIAL
    assert "PM2.5" not in result.pollutant_subindices
    assert result.overall_aqi is None
    assert any("open-ended" in reason for reason in result.reasons)
