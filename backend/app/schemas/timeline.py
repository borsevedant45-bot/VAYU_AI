"""
VAYU Timeline Domain Schemas & Invariant Validators:
- Complete 24-Hour Timeline Invariants (Exactly 1,440 minutes)
- Zero-gap, zero-overlap, and positive duration enforcement
- Privacy-minimizing Household Activity Profile
"""

import re
from datetime import date as date_type
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class EnvironmentType(str, Enum):
    INDOOR = "indoor"
    OUTDOOR = "outdoor"
    COMMUTE = "commute"


class ActivityCategory(str, Enum):
    SLEEP = "sleep"
    HOME_ROUTINE = "home_routine"
    WORK_STUDY = "work_study"
    EXERCISE_LEISURE = "exercise_leisure"
    COMMUTE = "commute"
    ESSENTIAL_ERRANDS = "essential_errands"


class CommuteMode(str, Enum):
    WALK = "walk"
    BICYCLE = "bicycle"
    TWO_WHEELER = "two_wheeler"
    AUTO_RICKSHAW = "auto_rickshaw"
    BUS = "bus"
    METRO = "metro"
    CAR_AC = "car_ac"
    CAR_NON_AC = "car_non_ac"


class TimeWindow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_minute: int = Field(..., ge=0, lt=1440, description="Start minute from midnight [0, 1439]")
    end_minute: int = Field(..., gt=0, le=1440, description="End minute from midnight [1, 1440]")

    @model_validator(mode="after")
    def validate_window_order(self):
        if self.end_minute <= self.start_minute:
            raise ValueError("end_minute must be strictly greater than start_minute in TimeWindow")
        return self


class ActivityInterval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    interval_id: str = Field(..., min_length=1, max_length=64, description="Unique identifier for interval")
    start_minute: int = Field(..., ge=0, lt=1440, description="Start minute from local midnight [0, 1439]")
    end_minute: int = Field(..., gt=0, le=1440, description="End minute from local midnight [1, 1440]")
    environment: EnvironmentType = Field(..., description="Environmental context (indoor, outdoor, commute)")
    activity_category: ActivityCategory = Field(..., description="High-level activity category")
    title: str = Field(..., min_length=1, max_length=100, description="Descriptive title of activity")
    is_fixed: bool = Field(False, description="Whether this activity timing is an immutable commitment")
    feasible_window: Optional[TimeWindow] = Field(None, description="Feasible alternative time window for flexible tasks")
    commute_mode: Optional[CommuteMode] = Field(None, description="Transport mode if environment is commute")
    indoor_scenario_id: Optional[str] = Field(None, description="Optional indoor dwelling scenario reference")

    @model_validator(mode="after")
    def validate_duration(self):
        if self.end_minute <= self.start_minute:
            raise ValueError(
                f"Invalid interval [{self.interval_id}]: end_minute ({self.end_minute}) must be strictly greater than start_minute ({self.start_minute})"
            )
        return self

    @property
    def duration_minutes(self) -> int:
        return self.end_minute - self.start_minute


class DailyTimeline(BaseModel):
    model_config = ConfigDict(extra="forbid")
    timeline_id: str = Field(..., min_length=1, max_length=64, description="Timeline identifier")
    date: str = Field(..., description="Local calendar date in YYYY-MM-DD format")
    timezone: str = Field("Asia/Kolkata", description="IANA Timezone string, defaulting to Asia/Kolkata")
    intervals: List[ActivityInterval] = Field(..., description="Chronologically ordered contiguous intervals")

    @model_validator(mode="after")
    def validate_date_format(self):
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", self.date):
            raise ValueError(f"Invalid date format '{self.date}'. Must be ISO 8601 YYYY-MM-DD.")
        try:
            date_type.fromisoformat(self.date)
        except ValueError:
            raise ValueError(f"Date '{self.date}' is not a valid calendar date.")
        return self

    @model_validator(mode="after")
    def validate_full_day_coverage_and_invariants(self):
        if not self.intervals:
            raise ValueError("DailyTimeline must contain at least one ActivityInterval")

        # 1. Chronological order check
        for i in range(len(self.intervals) - 1):
            curr = self.intervals[i]
            nxt = self.intervals[i + 1]
            if nxt.start_minute < curr.start_minute:
                raise ValueError("Intervals must be sorted in strictly ascending chronological order")

        # 2. Daily start boundary
        if self.intervals[0].start_minute != 0:
            raise ValueError(
                f"Timeline must start at midnight (minute 0). Starts at minute {self.intervals[0].start_minute}"
            )

        # 3. Daily end boundary
        if self.intervals[-1].end_minute != 1440:
            raise ValueError(
                f"Timeline must end at midnight (minute 1,440). Ends at minute {self.intervals[-1].end_minute}"
            )

        # 4. Contiguity: Gaps and Overlaps
        total_duration = 0
        for i in range(len(self.intervals)):
            curr = self.intervals[i]
            total_duration += curr.duration_minutes

            if i > 0:
                prev = self.intervals[i - 1]
                if curr.start_minute > prev.end_minute:
                    gap_size = curr.start_minute - prev.end_minute
                    raise ValueError(
                        f"Discontinuous timeline: gap detected between interval '{prev.interval_id}' (ends {prev.end_minute}) and '{curr.interval_id}' (starts {curr.start_minute}) of {gap_size} minutes"
                    )
                if curr.start_minute < prev.end_minute:
                    overlap_size = prev.end_minute - curr.start_minute
                    raise ValueError(
                        f"Overlapping intervals detected between interval '{prev.interval_id}' (ends {prev.end_minute}) and '{curr.interval_id}' (starts {curr.start_minute}) of {overlap_size} minutes"
                    )

        # 5. Total 1,440 Minutes Invariant
        if total_duration != 1440:
            raise ValueError(
                f"Timeline must cover exactly 1,440 minutes (24 hours). Current total: {total_duration} minutes"
            )

        return self

    @property
    def total_duration_minutes(self) -> int:
        return sum(i.duration_minutes for i in self.intervals)


class HouseholdProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile_id: str = Field(..., min_length=1, max_length=64, description="Anonymous profile identifier")
    locality_id: str = Field(..., min_length=1, max_length=64, description="Coarse locality identifier (e.g. loc_delhi_central)")
    station_id: Optional[str] = Field(None, max_length=64, description="Associated CAAQMS monitoring station")
    persona_preset: Optional[str] = Field(None, max_length=64, description="Optional persona preset name")
    baseline_schedule: DailyTimeline = Field(..., description="Adult-confirmed 24-hour baseline routine")
    has_indoor_purifier: bool = Field(False, description="Whether True HEPA purifier is available in home")
    has_combustion_cooking: bool = Field(False, description="Whether solid biomass/chulha/unvented flame is used")
    has_combustion_heating: bool = Field(False, description="Whether coal angithi/kerosene heating is used")
    smoking_in_home: bool = Field(False, description="Whether indoor tobacco smoking occurs")
    incense_or_coils_used: bool = Field(False, description="Whether agarbatti or mosquito coils are burned indoors")
