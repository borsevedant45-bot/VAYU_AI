"""
VAYU 24-Hour Timeline Normalization & Fixed Commitment Validation Services
"""

import re
from typing import Any, Dict, List, Optional, Tuple
from backend.app.schemas.timeline import (
    ActivityCategory,
    ActivityInterval,
    CommuteMode,
    DailyTimeline,
    EnvironmentType,
)


def time_str_to_minutes(time_str: str) -> int:
    """Convert 'HH:MM' string to minutes from midnight [0, 1440]."""
    if not isinstance(time_str, str):
        raise ValueError(f"Expected time string, got {type(time_str)}")

    match = re.match(r"^(\d{1,2}):(\d{2})$", time_str.strip())
    if not match:
        raise ValueError(f"Invalid time format '{time_str}'. Expected 'HH:MM'.")

    hours, minutes = int(match.group(1)), int(match.group(2))
    if hours == 24 and minutes == 0:
        return 1440
    if hours < 0 or hours > 23:
        raise ValueError(f"Hour must be in range [0, 23] (or 24:00), got {hours}")
    if minutes < 0 or minutes > 59:
        raise ValueError(f"Minute must be in range [0, 59], got {minutes}")

    return hours * 60 + minutes


def minutes_to_time_str(minutes: int) -> str:
    """Convert minutes from midnight [0, 1440] to 'HH:MM' string."""
    if minutes < 0 or minutes > 1440:
        raise ValueError(f"Minutes must be in range [0, 1440], got {minutes}")
    if minutes == 1440:
        return "24:00"

    hours = minutes // 60
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"


def split_midnight_interval(
    start_minute: int,
    end_minute: int,
    environment: EnvironmentType,
    activity_category: ActivityCategory,
    title: str,
    interval_id: str,
    is_fixed: bool = False,
    commute_mode: Optional[CommuteMode] = None,
    indoor_scenario_id: Optional[str] = None,
) -> List[ActivityInterval]:
    """Split intervals crossing local midnight into two contiguous segments:
    [start_minute, 1440] on day N and [0, end_minute] on day N+1.
    """
    if start_minute < end_minute:
        return [
            ActivityInterval(
                interval_id=interval_id,
                start_minute=start_minute,
                end_minute=end_minute,
                environment=environment,
                activity_category=activity_category,
                title=title,
                is_fixed=is_fixed,
                commute_mode=commute_mode,
                indoor_scenario_id=indoor_scenario_id,
            )
        ]

    # Interval crosses midnight (e.g. 22:00 (1320) to 06:00 (360))
    part1 = ActivityInterval(
        interval_id=f"{interval_id}_part1",
        start_minute=start_minute,
        end_minute=1440,
        environment=environment,
        activity_category=activity_category,
        title=f"{title} (Part 1)",
        is_fixed=is_fixed,
        commute_mode=commute_mode,
        indoor_scenario_id=indoor_scenario_id,
    )

    part2 = ActivityInterval(
        interval_id=f"{interval_id}_part2",
        start_minute=0,
        end_minute=end_minute,
        environment=environment,
        activity_category=activity_category,
        title=f"{title} (Part 2)",
        is_fixed=is_fixed,
        commute_mode=commute_mode,
        indoor_scenario_id=indoor_scenario_id,
    )

    return [part1, part2]


def normalize_schedule_from_raw_intervals(
    raw_intervals: List[Dict[str, Any]],
    date: str,
    timezone: str = "Asia/Kolkata",
    timeline_id: str = "timeline_normalized",
) -> DailyTimeline:
    """Transform user-entered intervals (handling midnight splits and sorting) into a validated DailyTimeline."""
    processed_intervals: List[ActivityInterval] = []

    for idx, raw in enumerate(raw_intervals):
        iid = raw.get("interval_id", f"int_{idx+1}")
        title = raw.get("title", f"Activity {idx+1}")

        start_val = raw.get("start")
        end_val = raw.get("end")

        start_min = time_str_to_minutes(start_val) if isinstance(start_val, str) else int(start_val)
        end_min = time_str_to_minutes(end_val) if isinstance(end_val, str) else int(end_val)

        env = EnvironmentType(raw.get("env", raw.get("environment", "indoor")))
        cat = ActivityCategory(raw.get("cat", raw.get("activity_category", "home_routine")))
        is_fixed = bool(raw.get("is_fixed", False))
        commute_mode = CommuteMode(raw["commute_mode"]) if raw.get("commute_mode") else None
        indoor_scen = raw.get("indoor_scenario_id")

        split_parts = split_midnight_interval(
            start_minute=start_min,
            end_minute=end_min,
            environment=env,
            activity_category=cat,
            title=title,
            interval_id=iid,
            is_fixed=is_fixed,
            commute_mode=commute_mode,
            indoor_scenario_id=indoor_scen,
        )
        processed_intervals.extend(split_parts)

    # Sort intervals strictly by start_minute
    processed_intervals.sort(key=lambda x: (x.start_minute, x.end_minute))

    # Pydantic validation handles 1,440-minute coverage, gaps, overlaps
    return DailyTimeline(
        timeline_id=timeline_id,
        date=date,
        timezone=timezone,
        intervals=processed_intervals,
    )


def validate_proposed_schedule_preserves_fixed(
    baseline: DailyTimeline,
    proposed: DailyTimeline,
) -> Tuple[bool, Optional[str]]:
    """Verify that all immutable fixed commitments in the baseline schedule
    are preserved identically in the proposed schedule (exact start, end, environment, category).
    """
    baseline_fixed = [i for i in baseline.intervals if i.is_fixed]

    for fixed in baseline_fixed:
        # Search for identical fixed interval in proposed schedule
        matched = False
        for prop in proposed.intervals:
            if (
                prop.start_minute == fixed.start_minute
                and prop.end_minute == fixed.end_minute
                and prop.environment == fixed.environment
                and prop.activity_category == fixed.activity_category
            ):
                matched = True
                break

        if not matched:
            time_range = f"{minutes_to_time_str(fixed.start_minute)} - {minutes_to_time_str(fixed.end_minute)}"
            return (
                False,
                f"Fixed commitment violation: Baseline fixed activity '{fixed.title}' ({fixed.activity_category.value}) at {time_range} was modified or displaced in proposed schedule.",
            )

    return (True, None)
