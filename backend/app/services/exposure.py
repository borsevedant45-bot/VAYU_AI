"""Pure, provenance-preserving concentration-time calculations."""

from datetime import datetime, time, timedelta, timezone

from backend.app.schemas.exposure import (
    ConcentrationProfile, ExposureComparison, ExposureEstimate, ExposureProvenance,
    ExposureScenario, ExposureStatus, ReductionMetric,
)

CALCULATION_VERSION = "concentration-time-proxy/1.0.0"
MINUTES_PER_DAY = 1440


def convert_concentration_to_ug_m3(profile: ConcentrationProfile) -> ConcentrationProfile:
    """Explicitly convert supported mg/m³ input to µg/m³, retaining its origin."""
    if profile.unit == "µg/m³":
        return profile.model_copy(deep=True)
    if profile.unit != "mg/m³":
        raise ValueError(f"unsupported concentration unit: {profile.unit}")
    return profile.model_copy(update={
        "low": profile.low * 1000,
        "central": profile.central * 1000,
        "high": profile.high * 1000,
        "unit": "µg/m³",
        "original_unit": profile.original_unit or "mg/m³",
        "unit_conversion": "mg/m³ to µg/m³ × 1000",
    })


def _trace(scenario: ExposureScenario) -> tuple[list[str], list[str], bool]:
    sources = sorted({source for item in scenario.intervals for source in item.concentration.source_ids})
    assumptions = sorted({
        item.concentration.assumption_id
        for item in scenario.intervals
        if item.concentration.assumption_id
    })
    fixture = (
        any(item.startswith("fixture:") for item in sources + assumptions)
        or scenario.scenario_id.startswith("fixture:")
    )
    return sources, assumptions, fixture


def _invalid_reasons(scenario: ExposureScenario) -> list[str]:
    reasons: list[str] = []
    intervals = scenario.intervals
    if intervals[0].start_minute != 0 or intervals[-1].end_minute != MINUTES_PER_DAY:
        reasons.append("scenario must cover exactly 24 hours from minute 0 through minute 1440")
    for previous, current in zip(intervals, intervals[1:]):
        if current.start_minute != previous.end_minute:
            reasons.append("interval coverage contains a gap or overlap")
            break
    zone = timezone(timedelta(hours=5, minutes=30)) if scenario.timezone == "Asia/Kolkata" else timezone.utc
    local_midnight = datetime.combine(scenario.local_date, time.min, tzinfo=zone)
    for interval in intervals:
        profile = interval.concentration
        duration = interval.end_minute - interval.start_minute
        if profile.temporal_support_minutes != duration:
            reasons.append(f"interval {interval.interval_id} temporal support does not match its duration")
        if profile.unit != "µg/m³":
            reasons.append(f"interval {interval.interval_id} requires explicit conversion to µg/m³")
        if profile.provenance != ExposureProvenance.SCENARIO_ASSUMPTION:
            expected_start = local_midnight.timestamp() + interval.start_minute * 60
            expected_end = local_midnight.timestamp() + interval.end_minute * 60
            if profile.support_start.timestamp() != expected_start or profile.support_end.timestamp() != expected_end:
                reasons.append(f"interval {interval.interval_id} timestamp window does not match local interval")
    return list(dict.fromkeys(reasons))


def _estimate(scenario: ExposureScenario, *, trip_only: bool = False) -> ExposureEstimate:
    sources, assumptions, fixture = _trace(scenario)
    reasons = _invalid_reasons(scenario)
    if reasons:
        return ExposureEstimate(status=ExposureStatus.UNAVAILABLE, reasons=reasons,
            calculation_version=CALCULATION_VERSION, source_ids=sources,
            assumption_ids=assumptions, is_fixture=fixture)
    selected = [i for i in scenario.intervals if i.is_trip] if trip_only else scenario.intervals
    if not selected:
        return ExposureEstimate(status=ExposureStatus.UNAVAILABLE,
            reasons=["scenario has no trip intervals"], calculation_version=CALCULATION_VERSION,
            source_ids=sources, assumption_ids=assumptions, is_fixture=fixture)
    totals = [0.0, 0.0, 0.0]
    for item in selected:
        hours = (item.end_minute - item.start_minute) / 60
        totals[0] += item.concentration.low * hours
        totals[1] += item.concentration.central * hours
        totals[2] += item.concentration.high * hours
    return ExposureEstimate(status=ExposureStatus.COMPLETE, low_total=totals[0],
        central_total=totals[1], high_total=totals[2], calculation_version=CALCULATION_VERSION,
        source_ids=sources, assumption_ids=assumptions, is_fixture=fixture)


def calculate_daily_exposure(scenario: ExposureScenario) -> ExposureEstimate:
    """Compute Σ(Cᵢ × interval-hours) for one complete, traceable local day."""
    return _estimate(scenario)


def _reduction(baseline: ExposureEstimate, proposed: ExposureEstimate) -> ReductionMetric:
    if baseline.status != ExposureStatus.COMPLETE or proposed.status != ExposureStatus.COMPLETE:
        return ReductionMetric(status=ExposureStatus.NON_COMPUTABLE,
            reasons=["baseline and proposed coverage must both be complete"])
    totals = (
        baseline.low_total, baseline.central_total, baseline.high_total,
        proposed.low_total, proposed.central_total, proposed.high_total,
    )
    if any(total is None for total in totals):
        return ReductionMetric(status=ExposureStatus.NON_COMPUTABLE, reasons=["required totals are unavailable"])
    if baseline.low_total <= 0:
        return ReductionMetric(status=ExposureStatus.NON_COMPUTABLE,
            reasons=["baseline uncertainty includes zero; percentage denominator is not defensible"])
    return ReductionMetric(
        low_percent=round((1 - proposed.high_total / baseline.low_total) * 100, 10),
        central_percent=(
            round((1 - proposed.central_total / baseline.central_total) * 100, 10)
            if baseline.central_total > 0 else None
        ),
        high_percent=(
            round((1 - proposed.low_total / baseline.high_total) * 100, 10)
            if baseline.high_total > 0 else None
        ),
        status=ExposureStatus.COMPLETE,
    )


def compare_daily_exposure(baseline: ExposureScenario, proposed: ExposureScenario) -> ExposureComparison:
    """Compare matching-day scenarios, reporting separate trip and full-day metrics."""
    base = calculate_daily_exposure(baseline)
    prop = calculate_daily_exposure(proposed)
    reasons: list[str] = []
    if baseline.local_date != proposed.local_date or baseline.timezone != proposed.timezone:
        reasons.append("baseline and proposed coverage dates/timezones must match")
    if base.status != ExposureStatus.COMPLETE or prop.status != ExposureStatus.COMPLETE:
        reasons.append("baseline and proposed coverage must both be complete and compatible")
    trip_base = _estimate(baseline, trip_only=True)
    trip_prop = _estimate(proposed, trip_only=True)
    base_trip_duration = sum(i.end_minute - i.start_minute for i in baseline.intervals if i.is_trip)
    prop_trip_duration = sum(i.end_minute - i.start_minute for i in proposed.intervals if i.is_trip)
    trip = _reduction(trip_base, trip_prop)
    if base_trip_duration != prop_trip_duration:
        trip = ReductionMetric(status=ExposureStatus.NON_COMPUTABLE,
            reasons=["baseline and proposed trip duration must match"])
        reasons.append("baseline and proposed trip duration must match for trip-level comparison")
    full = _reduction(base, prop)
    if baseline.local_date != proposed.local_date or baseline.timezone != proposed.timezone:
        full = ReductionMetric(status=ExposureStatus.NON_COMPUTABLE,
            reasons=["baseline and proposed coverage dates/timezones must match"])
    if full.status != ExposureStatus.COMPLETE:
        reasons.extend(full.reasons)
    if trip.status != ExposureStatus.COMPLETE:
        reasons.extend(trip.reasons)
    coverage_mismatch = baseline.local_date != proposed.local_date or baseline.timezone != proposed.timezone
    comparison_status = (
        ExposureStatus.COMPLETE
        if full.status == ExposureStatus.COMPLETE and not coverage_mismatch
        else ExposureStatus.NON_COMPUTABLE
    )
    return ExposureComparison(status=comparison_status, baseline=base, proposed=prop,
        trip_reduction=trip, full_day_reduction=full, reasons=list(dict.fromkeys(reasons)),
        calculation_version=CALCULATION_VERSION, is_fixture=base.is_fixture or prop.is_fixture)
