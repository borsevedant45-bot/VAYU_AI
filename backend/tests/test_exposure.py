"""Test-first contracts for the 24-hour concentration-time exposure proxy."""

from datetime import date, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from backend.app.schemas.exposure import (
    ExposureProvenance,
    ExposureScenario,
    ExposureStatus,
    ConcentrationProfile,
)
from backend.app.schemas.indoor import IndoorScenarioContext, IndoorScenarioRegistry
from backend.app.services.exposure import (
    calculate_daily_exposure,
    compare_daily_exposure,
    convert_concentration_to_ug_m3,
)
from backend.app.services.indoor import estimate_level1_indoor


FIXTURE_SOURCE = "fixture:prompt-07-golden-case"
FIXTURE_ASSUMPTION = "fixture:illustrative-concentration-assumption"


def concentration(value: float, start: int, end: int, *, unit: str = "µg/m³",
                  low: float | None = None, high: float | None = None,
                  provenance: ExposureProvenance = ExposureProvenance.SCENARIO_ASSUMPTION,
                  source_id: str = FIXTURE_SOURCE,
                  assumption_id: str | None = FIXTURE_ASSUMPTION,
                  support_start: datetime | None = None,
                  support_end: datetime | None = None) -> ConcentrationProfile:
    return ConcentrationProfile(
        pollutant="PM2.5", low=value if low is None else low,
        central=value, high=value if high is None else high,
        unit=unit, source_ids=[source_id], provenance=provenance,
        assumption_id=assumption_id,
        support_start=support_start, support_end=support_end,
        temporal_support_minutes=end - start,
    )


def golden_scenario(name: str, trip_value: float, *, rest_value: float = 100,
                    unit: str = "µg/m³", trip_low: float | None = None,
                    trip_high: float | None = None) -> ExposureScenario:
    return ExposureScenario(
        scenario_id=f"fixture:{name}", local_date=date(2026, 1, 15),
        timezone="Asia/Kolkata", intervals=[
            {
                "interval_id": "trip", "start_minute": 0, "end_minute": 60,
                "is_trip": True,
                "concentration": concentration(trip_value, 0, 60, unit=unit, low=trip_low, high=trip_high),
            },
            {
                "interval_id": "remainder", "start_minute": 60, "end_minute": 1440,
                "is_trip": False,
                "concentration": concentration(rest_value, 60, 1440, unit=unit),
            },
        ],
    )


def test_golden_baseline_and_proposed_exposure_totals_and_separate_percentages():
    baseline = golden_scenario("baseline", 200)
    proposed = golden_scenario("proposed", 140)

    baseline_result = calculate_daily_exposure(baseline)
    proposed_result = calculate_daily_exposure(proposed)
    comparison = compare_daily_exposure(baseline, proposed)

    assert baseline_result.status == ExposureStatus.COMPLETE
    assert baseline_result.central_total == 2500
    assert proposed_result.central_total == 2440
    assert comparison.trip_reduction.central_percent == 30.0
    assert comparison.full_day_reduction.central_percent == 2.4
    assert comparison.unit == "µg·h/m³"
    assert comparison.is_fixture is True
    assert comparison.trip_reduction is not comparison.full_day_reduction


def test_zero_baseline_denominator_returns_non_computable_percentages():
    baseline = golden_scenario("zero-baseline", 0, rest_value=0)
    proposed = golden_scenario("positive-proposed", 10, rest_value=1)

    comparison = compare_daily_exposure(baseline, proposed)

    assert comparison.status == ExposureStatus.NON_COMPUTABLE
    assert comparison.baseline.central_total == 0
    assert comparison.trip_reduction.central_percent is None
    assert comparison.full_day_reduction.central_percent is None
    assert any("baseline" in reason.lower() and "zero" in reason.lower() for reason in comparison.reasons)


def test_23_hour_scenario_has_no_full_day_result():
    scenario = ExposureScenario(
        scenario_id="fixture:23-hours", local_date=date(2026, 1, 15), timezone="Asia/Kolkata",
        intervals=[{
            "interval_id": "partial", "start_minute": 0, "end_minute": 1380,
            "is_trip": False, "concentration": concentration(100, 0, 1380),
        }],
    )

    result = calculate_daily_exposure(scenario)

    assert result.status == ExposureStatus.UNAVAILABLE
    assert result.central_total is None
    assert any("24 hours" in reason for reason in result.reasons)


def test_comparison_rejects_different_baseline_and_proposed_coverage():
    baseline = golden_scenario("full-baseline", 200)
    incomplete = ExposureScenario(
        scenario_id="fixture:partial-proposed", local_date=date(2026, 1, 15), timezone="Asia/Kolkata",
        intervals=[{"interval_id": "partial", "start_minute": 0, "end_minute": 1380,
            "is_trip": True, "concentration": concentration(140, 0, 1380)}],
    )

    result = compare_daily_exposure(baseline, incomplete)

    assert result.status == ExposureStatus.NON_COMPUTABLE
    assert result.full_day_reduction.central_percent is None
    assert any("coverage" in reason.lower() for reason in result.reasons)


def test_gaps_and_overlaps_do_not_produce_exposure_results():
    gap = ExposureScenario(scenario_id="fixture:gap", local_date=date(2026, 1, 15), timezone="UTC", intervals=[
        {"interval_id": "a", "start_minute": 0, "end_minute": 600, "concentration": concentration(100, 0, 600)},
        {"interval_id": "b", "start_minute": 601, "end_minute": 1440, "concentration": concentration(100, 601, 1440)},
    ])
    overlap = ExposureScenario(scenario_id="fixture:overlap", local_date=date(2026, 1, 15), timezone="UTC", intervals=[
        {"interval_id": "a", "start_minute": 0, "end_minute": 700, "concentration": concentration(100, 0, 700)},
        {"interval_id": "b", "start_minute": 699, "end_minute": 1440, "concentration": concentration(100, 699, 1440)},
    ])

    assert calculate_daily_exposure(gap).central_total is None
    assert calculate_daily_exposure(overlap).central_total is None


def test_nonchronological_input_is_rejected_instead_of_silently_sorted():
    with pytest.raises(ValidationError):
        ExposureScenario(scenario_id="fixture:unsorted", local_date=date(2026, 1, 15), timezone="UTC", intervals=[
            {"interval_id": "late", "start_minute": 600, "end_minute": 1440, "concentration": concentration(100, 600, 1440)},
            {"interval_id": "early", "start_minute": 0, "end_minute": 600, "concentration": concentration(100, 0, 600)},
        ])


def test_interval_requires_compatible_temporal_support():
    scenario = ExposureScenario(scenario_id="fixture:period-mismatch", local_date=date(2026, 1, 15), timezone="UTC", intervals=[
        {"interval_id": "mismatch", "start_minute": 0, "end_minute": 60,
         "concentration": concentration(100, 0, 60).model_copy(update={"temporal_support_minutes": 30})},
        {"interval_id": "remainder", "start_minute": 60, "end_minute": 1440,
         "concentration": concentration(100, 60, 1440)},
    ])

    result = calculate_daily_exposure(scenario)

    assert result.status == ExposureStatus.UNAVAILABLE
    assert result.central_total is None
    assert any("temporal support" in reason.lower() for reason in result.reasons)


def test_measured_timestamp_window_must_match_local_interval():
    start = datetime(2026, 1, 15, 0, 0, tzinfo=timezone.utc)
    end = start + timedelta(hours=1)
    measured = concentration(100, 0, 60, provenance=ExposureProvenance.OBSERVED,
        assumption_id=None, support_start=start + timedelta(minutes=5), support_end=end + timedelta(minutes=5))
    scenario = ExposureScenario(scenario_id="fixture:misaligned-measurement", local_date=date(2026, 1, 15), timezone="UTC", intervals=[
        {"interval_id": "hour", "start_minute": 0, "end_minute": 60, "concentration": measured},
        {"interval_id": "rest", "start_minute": 60, "end_minute": 1440, "concentration": concentration(100, 60, 1440)},
    ])

    result = calculate_daily_exposure(scenario)

    assert result.status == ExposureStatus.UNAVAILABLE
    assert any("timestamp window" in reason.lower() for reason in result.reasons)


def test_scenarios_must_match_date_timezone_and_trip_duration_for_each_metric():
    baseline = golden_scenario("baseline", 200)
    proposed = golden_scenario("proposed", 140).model_copy(update={"timezone": "UTC"})
    result = compare_daily_exposure(baseline, proposed)
    assert result.status == ExposureStatus.NON_COMPUTABLE
    assert result.full_day_reduction.central_percent is None

    shorter_trip = ExposureScenario(scenario_id="fixture:short-trip", local_date=date(2026, 1, 15), timezone="Asia/Kolkata", intervals=[
        {"interval_id": "trip", "start_minute": 0, "end_minute": 30, "is_trip": True, "concentration": concentration(140, 0, 30)},
        {"interval_id": "rest", "start_minute": 30, "end_minute": 1440, "is_trip": False, "concentration": concentration(100, 30, 1440)},
    ])
    trip_result = compare_daily_exposure(baseline, shorter_trip)
    assert trip_result.full_day_reduction.central_percent is not None
    assert trip_result.trip_reduction.central_percent is None
    assert any("trip duration" in reason.lower() for reason in trip_result.reasons)


def test_unit_conversion_is_explicit_and_preserves_conversion_provenance():
    mg_profile = concentration(0.2, 0, 60, unit="mg/m³")
    scenario = golden_scenario("mg-input", 0.2, rest_value=0.1, unit="mg/m³")

    direct_result = calculate_daily_exposure(scenario)
    converted = convert_concentration_to_ug_m3(mg_profile)

    assert direct_result.status == ExposureStatus.UNAVAILABLE
    assert converted.central == 200
    assert converted.original_unit == "mg/m³"
    assert converted.unit_conversion == "mg/m³ to µg/m³ × 1000"

    converted_scenario = golden_scenario("converted-mg-input", 0.2)
    converted_scenario.intervals[0].concentration = converted
    converted_scenario.intervals[1].concentration = convert_concentration_to_ug_m3(
        concentration(0.1, 60, 1440, unit="mg/m³")
    )
    result = calculate_daily_exposure(converted_scenario)
    assert result.status == ExposureStatus.COMPLETE
    assert result.central_total == 2500


def test_unknown_unit_missing_source_and_missing_time_or_assumption_are_rejected():
    with pytest.raises(ValidationError):
        concentration(100, 0, 60, unit="ppm")
    with pytest.raises(ValidationError):
        concentration(100, 0, 60, source_id=" ")
    with pytest.raises(ValidationError):
        concentration(100, 0, 60, provenance=ExposureProvenance.OBSERVED, assumption_id=None)
    with pytest.raises(ValidationError):
        concentration(-1, 0, 60)
    with pytest.raises(ValidationError):
        concentration(1600, 0, 60)
    with pytest.raises(ValidationError):
        concentration(2, 0, 60, unit="mg/m³")
    with pytest.raises(ValidationError):
        ConcentrationProfile(pollutant="PM2.5", low=120, central=100, high=150,
            unit="µg/m³", source_ids=[FIXTURE_SOURCE], provenance=ExposureProvenance.SCENARIO_ASSUMPTION,
            assumption_id=FIXTURE_ASSUMPTION, temporal_support_minutes=60)


def test_malformed_or_naive_measurement_timestamps_are_rejected():
    with pytest.raises(ValidationError):
        ConcentrationProfile(pollutant="PM2.5", low=100, central=100, high=100,
            unit="µg/m³", source_ids=[FIXTURE_SOURCE], provenance=ExposureProvenance.OBSERVED,
            support_start="not-a-time", support_end="also-not-a-time", temporal_support_minutes=60)
    with pytest.raises(ValidationError):
        ConcentrationProfile(pollutant="PM2.5", low=100, central=100, high=100,
            unit="µg/m³", source_ids=[FIXTURE_SOURCE], provenance=ExposureProvenance.OBSERVED,
            support_start=datetime(2026, 1, 15), support_end=datetime(2026, 1, 15, 1),
            temporal_support_minutes=60)


def test_uncertainty_is_propagated_as_scenario_bounds_not_confidence_intervals():
    baseline = golden_scenario("baseline-range", 200, rest_value=100, trip_low=180, trip_high=220)
    proposed = golden_scenario("proposed-range", 140, rest_value=100, trip_low=120, trip_high=160)

    comparison = compare_daily_exposure(baseline, proposed)

    assert comparison.baseline.low_total == 2480
    assert comparison.baseline.central_total == 2500
    assert comparison.baseline.high_total == 2520
    assert comparison.full_day_reduction.low_percent < comparison.full_day_reduction.central_percent
    assert comparison.full_day_reduction.central_percent < comparison.full_day_reduction.high_percent
    assert "confidence interval" not in comparison.uncertainty_label.lower()
    assert "scenario" in comparison.uncertainty_label.lower()


def test_percentage_is_suppressed_when_baseline_uncertainty_includes_zero():
    baseline = golden_scenario("baseline-low-zero", 0, rest_value=0, trip_low=0, trip_high=20)
    proposed = golden_scenario("positive", 10, rest_value=1)

    comparison = compare_daily_exposure(baseline, proposed)

    assert comparison.full_day_reduction.central_percent is None
    assert comparison.trip_reduction.central_percent is None
    assert any("uncertainty" in reason.lower() for reason in comparison.reasons)


def test_indoor_level1_is_unavailable_when_reviewed_factor_evidence_is_absent():
    registry = IndoorScenarioRegistry.load_default()
    outdoor = concentration(80, 0, 60, provenance=ExposureProvenance.MODELLED,
        assumption_id=None, support_start=datetime(2026, 1, 15, tzinfo=timezone.utc),
        support_end=datetime(2026, 1, 15, 1, tzinfo=timezone.utc))
    context = IndoorScenarioContext(combustion_cooking=False, combustion_heating=False,
        indoor_smoking=False, incense_or_coils=False, purifier_active=False, windows_closed=True)

    result = estimate_level1_indoor(outdoor, "scen_closed_clean", context, registry)

    assert result.status == ExposureStatus.UNAVAILABLE
    assert result.concentration is None
    assert any("reviewed factor" in reason.lower() for reason in result.reasons)


def test_clean_indoor_factor_cannot_be_reused_when_combustion_is_present():
    registry = IndoorScenarioRegistry.load_default()
    outdoor = concentration(80, 0, 60, provenance=ExposureProvenance.MODELLED,
        assumption_id=None, support_start=datetime(2026, 1, 15, tzinfo=timezone.utc),
        support_end=datetime(2026, 1, 15, 1, tzinfo=timezone.utc))
    context = IndoorScenarioContext(combustion_cooking=True, combustion_heating=False,
        indoor_smoking=False, incense_or_coils=False, purifier_active=False, windows_closed=True)

    result = estimate_level1_indoor(outdoor, "scen_closed_clean", context, registry)

    assert result.status == ExposureStatus.UNAVAILABLE
    assert any("combustion" in reason.lower() for reason in result.reasons)


def test_factor_triplet_arithmetic_preserves_low_central_high_order():
    # Illustrative unit-test values only; they are not registered evidence or live data.
    from backend.app.services.indoor import scale_concentration_range

    assert scale_concentration_range((100, 120, 150), (0.5, 0.75, 0.9)) == (50, 90, 135)


def test_indoor_combustion_context_requires_co_safety_check_before_estimation():
    registry = IndoorScenarioRegistry.load_default()
    outdoor = concentration(80, 0, 60, provenance=ExposureProvenance.MODELLED,
        assumption_id=None, support_start=datetime(2026, 1, 15, tzinfo=timezone.utc),
        support_end=datetime(2026, 1, 15, 1, tzinfo=timezone.utc))
    context = IndoorScenarioContext(combustion_cooking=True, combustion_heating=False,
        indoor_smoking=False, incense_or_coils=False, purifier_active=False, windows_closed=True,
        co_safety_checked=False)

    result = estimate_level1_indoor(outdoor, "scen_combustion_present", context, registry)

    assert result.status == ExposureStatus.UNAVAILABLE
    assert any("co" in reason.lower() for reason in result.reasons)
