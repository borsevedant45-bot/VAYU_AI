"""Typed inputs and outputs for CPCB National AQI interpretation."""

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


Pollutant = Literal["PM10", "PM2.5", "NO2", "SO2", "CO", "O3", "NH3", "Pb"]


class AQIStatus(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"


class AQIPollutantAverage(BaseModel):
    """One provider-supplied CPCB-window average plus data completeness."""

    model_config = ConfigDict(extra="forbid")

    pollutant: Pollutant
    value: float = Field(ge=0, strict=True, allow_inf_nan=False)
    unit: Literal["µg/m³", "mg/m³"]
    averaging_period: Literal["24h", "8h"]
    valid_hour_count: int = Field(ge=0, le=24, strict=True)
    source_id: str = Field(min_length=1, max_length=200)
    station_id: str = Field(min_length=1, max_length=200)
    window_end: datetime

    @field_validator("window_end")
    @classmethod
    def timestamp_must_be_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("window_end must include a timezone")
        return value

    @model_validator(mode="after")
    def match_method_period_and_unit(self):
        expected_period = "8h" if self.pollutant in {"CO", "O3"} else "24h"
        expected_unit = "mg/m³" if self.pollutant == "CO" else "µg/m³"
        if self.averaging_period != expected_period:
            raise ValueError(f"{self.pollutant} requires a {expected_period} average")
        if self.unit != expected_unit and not (self.pollutant == "CO" and self.unit == "µg/m³"):
            raise ValueError(f"{self.pollutant} requires {expected_unit}; only CO supports µg/m³ conversion")
        return self


class AQIObservation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pollutants: list[AQIPollutantAverage] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def reject_duplicate_pollutants(self):
        names = [item.pollutant for item in self.pollutants]
        if len(set(names)) != len(names):
            raise ValueError("duplicate pollutant averages are ambiguous; provide one station-window average per pollutant")
        station_ids = {item.station_id for item in self.pollutants}
        source_ids = {item.source_id for item in self.pollutants}
        window_ends = {item.window_end for item in self.pollutants}
        if len(station_ids) != 1 or len(source_ids) != 1 or len(window_ends) != 1:
            raise ValueError("National AQI inputs must share one source, station and window end")
        return self


class PollutantSubindex(BaseModel):
    concentration: float
    unit: str
    averaging_period: str
    valid_hour_count: int
    subindex: int
    source_id: str
    station_id: str
    window_end: datetime


class NationalAQIResult(BaseModel):
    status: AQIStatus
    overall_aqi: int | None = None
    category: str | None = None
    dominant_pollutant: str | None = None
    pollutant_subindices: dict[str, PollutantSubindex] = Field(default_factory=dict)
    reasons: list[str] = Field(default_factory=list)
    methodology_source: str
    methodology_version: str

