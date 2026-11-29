"""
Test-First Suite for VAYU 24-Hour Timeline Domain & Invariants:
1. Exactly 1,440-minute daily coverage
2. Gap detection (internal and edge gaps)
3. Overlap detection
4. Zero-duration and inverted-interval rejection
5. Midnight interval splitting
6. Preservation of fixed commitments in proposed schedules
7. Time string <-> minute conversions
8. Timezone and local-date validation
9. Privacy-minimizing household profile validation
"""

import pytest
from pydantic import ValidationError
from backend.app.schemas.timeline import (
    ActivityCategory,
    ActivityInterval,
    CommuteMode,
    DailyTimeline,
    EnvironmentType,
    HouseholdProfile,
    TimeWindow,
)
from backend.app.services.timeline import (
    minutes_to_time_str,
    normalize_schedule_from_raw_intervals,
    split_midnight_interval,
    time_str_to_minutes,
    validate_proposed_schedule_preserves_fixed,
)


def create_sample_interval(
    interval_id: str,
    start: int,
    end: int,
    env: EnvironmentType = EnvironmentType.INDOOR,
    cat: ActivityCategory = ActivityCategory.HOME_ROUTINE,
    is_fixed: bool = False,
    title: str = "Test Activity",
) -> ActivityInterval:
    return ActivityInterval(
        interval_id=interval_id,
        start_minute=start,
        end_minute=end,
        environment=env,
        activity_category=cat,
        is_fixed=is_fixed,
        title=title,
    )


# -------------------------------------------------------------
# 1. Time conversion & helper tests
# -------------------------------------------------------------
def test_time_str_to_minutes():
    assert time_str_to_minutes("00:00") == 0
    assert time_str_to_minutes("06:30") == 390
    assert time_str_to_minutes("12:00") == 720
    assert time_str_to_minutes("23:59") == 1439
    assert time_str_to_minutes("24:00") == 1440

    with pytest.raises(ValueError):
        time_str_to_minutes("25:00")
    with pytest.raises(ValueError):
        time_str_to_minutes("12:60")
    with pytest.raises(ValueError):
        time_str_to_minutes("invalid")


def test_minutes_to_time_str():
    assert minutes_to_time_str(0) == "00:00"
    assert minutes_to_time_str(390) == "06:30"
    assert minutes_to_time_str(720) == "12:00"
    assert minutes_to_time_str(1440) == "24:00"

    with pytest.raises(ValueError):
        minutes_to_time_str(-1)
    with pytest.raises(ValueError):
        minutes_to_time_str(1441)


# -------------------------------------------------------------
# 2. Interval Invariants (Zero duration, Inverted, Bounds)
# -------------------------------------------------------------
def test_zero_duration_interval_rejected():
    with pytest.raises(ValidationError) as exc:
        create_sample_interval("int_0", 480, 480)
    assert "must be strictly greater than start_minute" in str(exc.value)


def test_inverted_interval_rejected():
    with pytest.raises(ValidationError) as exc:
        create_sample_interval("int_0", 600, 480)
    assert "must be strictly greater than start_minute" in str(exc.value)


def test_out_of_bounds_interval_rejected():
    with pytest.raises(ValidationError):
        create_sample_interval("int_0", -10, 100)
    with pytest.raises(ValidationError):
        create_sample_interval("int_0", 100, 1441)


# -------------------------------------------------------------
# 3. Full 24-Hour Coverage (1,440 Minutes Exact)
# -------------------------------------------------------------
def test_valid_24h_timeline_passes():
    intervals = [
        create_sample_interval("i1", 0, 360, EnvironmentType.INDOOR, ActivityCategory.SLEEP),
        create_sample_interval("i2", 360, 480, EnvironmentType.INDOOR, ActivityCategory.HOME_ROUTINE),
        create_sample_interval("i3", 480, 540, EnvironmentType.COMMUTE, ActivityCategory.COMMUTE, is_fixed=True),
        create_sample_interval("i4", 540, 1020, EnvironmentType.INDOOR, ActivityCategory.WORK_STUDY, is_fixed=True),
        create_sample_interval("i5", 1020, 1080, EnvironmentType.COMMUTE, ActivityCategory.COMMUTE, is_fixed=True),
        create_sample_interval("i6", 1080, 1200, EnvironmentType.OUTDOOR, ActivityCategory.EXERCISE_LEISURE),
        create_sample_interval("i7", 1200, 1380, EnvironmentType.INDOOR, ActivityCategory.HOME_ROUTINE),
        create_sample_interval("i8", 1380, 1440, EnvironmentType.INDOOR, ActivityCategory.SLEEP),
    ]

    timeline = DailyTimeline(
        timeline_id="time_001",
        date="2026-11-24",
        timezone="Asia/Kolkata",
        intervals=intervals,
    )
    assert timeline.total_duration_minutes == 1440
    assert len(timeline.intervals) == 8


def test_incomplete_timeline_23h_rejected():
    # Only 1380 minutes (missing last hour)
    intervals = [
        create_sample_interval("i1", 0, 360),
        create_sample_interval("i2", 360, 1380),
    ]
    with pytest.raises(ValidationError) as exc:
        DailyTimeline(
            timeline_id="time_gap",
            date="2026-11-24",
            intervals=intervals,
        )
    assert "Timeline must end at midnight (minute 1,440)" in str(exc.value)


def test_incomplete_timeline_start_boundary_rejected():
    # Starts at minute 60 instead of 0
    intervals = [
        create_sample_interval("i1", 60, 1440),
    ]
    with pytest.raises(ValidationError) as exc:
        DailyTimeline(
            timeline_id="time_bad_start",
            date="2026-11-24",
            intervals=intervals,
        )
    assert "Timeline must start at midnight (minute 0)" in str(exc.value)


def test_timeline_with_internal_gap_rejected():
    # Gap between 480 and 510
    intervals = [
        create_sample_interval("i1", 0, 480),
        create_sample_interval("i2", 510, 1440),
    ]
    with pytest.raises(ValidationError) as exc:
        DailyTimeline(
            timeline_id="time_internal_gap",
            date="2026-11-24",
            intervals=intervals,
        )
    assert "Discontinuous timeline: gap detected" in str(exc.value)


def test_overlapping_intervals_rejected():
    # Overlap between i1 (ends 540) and i2 (starts 510)
    intervals = [
        create_sample_interval("i1", 0, 540),
        create_sample_interval("i2", 510, 1440),
    ]
    with pytest.raises(ValidationError) as exc:
        DailyTimeline(
            timeline_id="time_overlap",
            date="2026-11-24",
            intervals=intervals,
        )
    assert "Overlapping intervals detected" in str(exc.value)


def test_unsorted_intervals_rejected():
    intervals = [
        create_sample_interval("i2", 500, 1440),
        create_sample_interval("i1", 0, 500),
    ]
    with pytest.raises(ValidationError) as exc:
        DailyTimeline(
            timeline_id="time_unsorted",
            date="2026-11-24",
            intervals=intervals,
        )
    assert "Intervals must be sorted in strictly ascending chronological order" in str(exc.value)


# -------------------------------------------------------------
# 4. Midnight Splitting Service
# -------------------------------------------------------------
def test_midnight_split_helper():
    # Sleep from 22:00 (1320) to 06:00 (360) next day
    parts = split_midnight_interval(
        start_minute=1320,
        end_minute=360,
        environment=EnvironmentType.INDOOR,
        activity_category=ActivityCategory.SLEEP,
        title="Night Sleep",
        interval_id="sleep_raw",
    )
    assert len(parts) == 2
    part1, part2 = parts
    assert part1.start_minute == 1320
    assert part1.end_minute == 1440
    assert part1.interval_id == "sleep_raw_part1"

    assert part2.start_minute == 0
    assert part2.end_minute == 360
    assert part2.interval_id == "sleep_raw_part2"


def test_normalize_schedule_from_raw():
    raw = [
        {"title": "Sleep", "start": "22:00", "end": "06:00", "env": "indoor", "cat": "sleep", "is_fixed": True},
        {"title": "Work", "start": "06:00", "end": "14:00", "env": "indoor", "cat": "work_study", "is_fixed": True},
        {"title": "Evening", "start": "14:00", "end": "22:00", "env": "indoor", "cat": "home_routine", "is_fixed": False},
    ]
    timeline = normalize_schedule_from_raw_intervals(raw, date="2026-11-24")
    assert timeline.total_duration_minutes == 1440
    assert len(timeline.intervals) == 4
    # First interval should be 00:00 to 06:00 (from split)
    assert timeline.intervals[0].start_minute == 0
    assert timeline.intervals[0].end_minute == 360
    # Last interval should be 22:00 to 24:00 (from split)
    assert timeline.intervals[-1].start_minute == 1320
    assert timeline.intervals[-1].end_minute == 1440


# -------------------------------------------------------------
# 5. Fixed Commitment Preservation
# -------------------------------------------------------------
def test_proposed_preserves_fixed_commitments_passes():
    baseline_intervals = [
        create_sample_interval("b1", 0, 480, EnvironmentType.INDOOR, ActivityCategory.SLEEP, is_fixed=False),
        create_sample_interval("b2", 480, 540, EnvironmentType.COMMUTE, ActivityCategory.COMMUTE, is_fixed=True),
        create_sample_interval("b3", 540, 1020, EnvironmentType.INDOOR, ActivityCategory.WORK_STUDY, is_fixed=True),
        create_sample_interval("b4", 1020, 1440, EnvironmentType.INDOOR, ActivityCategory.HOME_ROUTINE, is_fixed=False),
    ]
    baseline = DailyTimeline(timeline_id="base", date="2026-11-24", intervals=baseline_intervals)

    # Proposed changes adjustable b1 and b4, but preserves fixed b2 and b3 exactly
    proposed_intervals = [
        create_sample_interval("p1", 0, 450, EnvironmentType.INDOOR, ActivityCategory.SLEEP, is_fixed=False),
        create_sample_interval("p_adj", 450, 480, EnvironmentType.INDOOR, ActivityCategory.HOME_ROUTINE, is_fixed=False),
        create_sample_interval("p2", 480, 540, EnvironmentType.COMMUTE, ActivityCategory.COMMUTE, is_fixed=True),
        create_sample_interval("p3", 540, 1020, EnvironmentType.INDOOR, ActivityCategory.WORK_STUDY, is_fixed=True),
        create_sample_interval("p4", 1020, 1440, EnvironmentType.INDOOR, ActivityCategory.HOME_ROUTINE, is_fixed=False),
    ]
    proposed = DailyTimeline(timeline_id="prop", date="2026-11-24", intervals=proposed_intervals)

    is_valid, error_msg = validate_proposed_schedule_preserves_fixed(baseline, proposed)
    assert is_valid is True
    assert error_msg is None


def test_proposed_violates_fixed_commitments_rejected():
    baseline_intervals = [
        create_sample_interval("b1", 0, 480, EnvironmentType.INDOOR, ActivityCategory.SLEEP, is_fixed=False),
        create_sample_interval("b2", 480, 540, EnvironmentType.COMMUTE, ActivityCategory.COMMUTE, is_fixed=True),
        create_sample_interval("b3", 540, 1440, EnvironmentType.INDOOR, ActivityCategory.WORK_STUDY, is_fixed=True),
    ]
    baseline = DailyTimeline(timeline_id="base", date="2026-11-24", intervals=baseline_intervals)

    # Proposed moves fixed commute to 07:30 (450)
    proposed_intervals = [
        create_sample_interval("p1", 0, 450, EnvironmentType.INDOOR, ActivityCategory.SLEEP, is_fixed=False),
        create_sample_interval("p2", 450, 510, EnvironmentType.COMMUTE, ActivityCategory.COMMUTE, is_fixed=True),
        create_sample_interval("p3", 510, 1440, EnvironmentType.INDOOR, ActivityCategory.WORK_STUDY, is_fixed=True),
    ]
    proposed = DailyTimeline(timeline_id="prop", date="2026-11-24", intervals=proposed_intervals)

    is_valid, error_msg = validate_proposed_schedule_preserves_fixed(baseline, proposed)
    assert is_valid is False
    assert "Fixed commitment violation" in error_msg


# -------------------------------------------------------------
# 6. Privacy & Profile Validation
# -------------------------------------------------------------
def test_household_profile_validation():
    baseline_intervals = [
        create_sample_interval("b1", 0, 1440, EnvironmentType.INDOOR, ActivityCategory.HOME_ROUTINE, is_fixed=False)
    ]
    baseline = DailyTimeline(timeline_id="base", date="2026-11-24", intervals=baseline_intervals)

    profile = HouseholdProfile(
        profile_id="prof_001",
        locality_id="loc_delhi_central",
        persona_preset="school_family",
        baseline_schedule=baseline,
        has_indoor_purifier=True,
    )
    assert profile.locality_id == "loc_delhi_central"
    assert profile.baseline_schedule.total_duration_minutes == 1440


def test_profile_rejects_empty_locality():
    baseline_intervals = [
        create_sample_interval("b1", 0, 1440, EnvironmentType.INDOOR, ActivityCategory.HOME_ROUTINE, is_fixed=False)
    ]
    baseline = DailyTimeline(timeline_id="base", date="2026-11-24", intervals=baseline_intervals)

    with pytest.raises(ValidationError):
        HouseholdProfile(
            profile_id="prof_001",
            locality_id="",
            baseline_schedule=baseline,
        )
