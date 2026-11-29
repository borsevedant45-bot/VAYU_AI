"""Typed inputs and outputs for reproducible concentration-time estimates."""

from datetime import date, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

MAX_PM25_UG_M3 = 1500.0


class ExposureProvenance(str, Enum):
    OBSERVED = "observed"
    FORECAST = "forecast"
    MODELLED = "modelled"
    USER_REPORTED = "user_reported"
    SCENARIO_ASSUMPTION = "scenario_assumption"


class ExposureStatus(str, Enum):
    COMPLETE = "complete"
    UNAVAILABLE = "unavailable"
    NON_COMPUTABLE = "non_computable"


class ConcentrationProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pollutant: Literal["PM2.5"]
    low: float = Field(ge=0, allow_inf_nan=False)
    central: float = Field(ge=0, allow_inf_nan=False)
    high: float = Field(ge=0, allow_inf_nan=False)
    unit: Literal["µg/m³", "mg/m³"]
    source_ids: list[str] = Field(min_length=1)
    provenance: ExposureProvenance
    assumption_id: str | None = None
    support_start: datetime | None = None
    support_end: datetime | None = None
    temporal_support_minutes: int = Field(gt=0)
    original_unit: str | None = None
    unit_conversion: str | None = None

    @field_validator("source_ids")
    @classmethod
    def validate_sources(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values) or len(set(values)) != len(values):
            raise ValueError("source_ids must be non-empty and unique")
        return values

    @model_validator(mode="after")
    def validate_traceability_and_range(self):
        if not self.low <= self.central <= self.high:
            raise ValueError("concentration range must satisfy low <= central <= high")
        maximum = MAX_PM25_UG_M3 if self.unit == "µg/m³" else MAX_PM25_UG_M3 / 1000
        if self.high > maximum:
            raise ValueError(f"PM2.5 concentration exceeds supported maximum {maximum} {self.unit}")
        if self.provenance == ExposureProvenance.SCENARIO_ASSUMPTION:
            if not self.assumption_id or not self.assumption_id.strip():
                raise ValueError("scenario assumptions require an assumption_id")
        else:
            if self.support_start is None or self.support_end is None:
                raise ValueError("measured/modelled data require a timestamp support window")
            if self.support_start.tzinfo is None or self.support_end.tzinfo is None:
                raise ValueError("measurement timestamps must include a timezone")
            if self.support_end <= self.support_start:
                raise ValueError("support_end must follow support_start")
            if not self.assumption_id and not self.source_ids:
                raise ValueError("data require source provenance")
        return self


class ExposureInterval(BaseModel):
    model_config = ConfigDict(extra="forbid")

    interval_id: str = Field(min_length=1)
    start_minute: int = Field(ge=0, lt=1440)
    end_minute: int = Field(gt=0, le=1440)
    is_trip: bool = False
    concentration: ConcentrationProfile

    @model_validator(mode="after")
    def validate_interval(self):
        if self.end_minute <= self.start_minute:
            raise ValueError("interval end must follow its start")
        return self


class ExposureScenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str = Field(min_length=1)
    local_date: date
    timezone: str
    intervals: list[ExposureInterval] = Field(min_length=1)

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        # The deployment target is Windows, where the Python environment may not
        # ship an IANA database. Support the product's fixed-offset India zone
        # and UTC explicitly; reject other zones until tzdata is provisioned.
        if value not in {"UTC", "Asia/Kolkata"}:
            raise ValueError("timezone must be a supported IANA timezone (UTC or Asia/Kolkata)")
        return value

    @model_validator(mode="after")
    def validate_order(self):
        if len({i.interval_id for i in self.intervals}) != len(self.intervals):
            raise ValueError("interval_id values must be unique")
        if any(a.start_minute >= b.start_minute for a, b in zip(self.intervals, self.intervals[1:])):
            raise ValueError("intervals must be in strictly chronological order")
        return self


class ExposureEstimate(BaseModel):
    status: ExposureStatus
    low_total: float | None = None
    central_total: float | None = None
    high_total: float | None = None
    unit: Literal["µg·h/m³"] = "µg·h/m³"
    reasons: list[str] = Field(default_factory=list)
    calculation_version: str
    source_ids: list[str] = Field(default_factory=list)
    assumption_ids: list[str] = Field(default_factory=list)
    is_fixture: bool = False


class ReductionMetric(BaseModel):
    low_percent: float | None = None
    central_percent: float | None = None
    high_percent: float | None = None
    status: ExposureStatus
    reasons: list[str] = Field(default_factory=list)


class ExposureComparison(BaseModel):
    status: ExposureStatus
    baseline: ExposureEstimate
    proposed: ExposureEstimate
    trip_reduction: ReductionMetric
    full_day_reduction: ReductionMetric
    unit: Literal["µg·h/m³"] = "µg·h/m³"
    uncertainty_label: str = "Low/central/high scenario range estimates; calibration is not established"
    reasons: list[str] = Field(default_factory=list)
    calculation_version: str
    is_fixture: bool = False
