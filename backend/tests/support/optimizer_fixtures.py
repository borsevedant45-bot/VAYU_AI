"""Synthetic optimizer inputs shared by optimizer, planner, and claim tests."""

from datetime import date, datetime, timedelta, timezone

from backend.app.schemas.aqi import AQIStatus, NationalAQIResult, PollutantSubindex
from backend.app.schemas.exposure import ConcentrationProfile, ExposureProvenance
from backend.app.schemas.optimizer import (
    OptimizerRequest,
    PlanningData,
    PlanningSlot,
    ScheduleMoveOption,
)
from backend.app.schemas.timeline import (
    ActivityInterval,
    CommuteMode,
    DailyTimeline,
    EnvironmentType,
    HouseholdProfile,
    TimeWindow,
)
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
