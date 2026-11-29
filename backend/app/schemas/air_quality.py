"""
Normalized Air Quality Domain Schemas & Invariant Validators:
- Standardized multi-pollutant readings with strict unit & range validation
- Discrete observation & forecast models preserving provenance
- Explicit provider failure / unavailability states
"""

from datetime import datetime
from enum import Enum
from typing import Dict, Generic, List, Optional, TypeVar
from pydantic import BaseModel, Field, field_validator, model_validator
from backend.app.schemas.common import GeoCoordinates, PollutantType, ProvenanceLabel, StandardUnit


class ProviderUnavailableReason(str, Enum):
    AUTH_REQUIRED = "AUTH_REQUIRED"
    RATE_LIMITED = "RATE_LIMITED"
    TIMEOUT = "TIMEOUT"
    STATION_NOT_FOUND = "STATION_NOT_FOUND"
    NETWORK_ERROR = "NETWORK_ERROR"
    MALFORMED_PAYLOAD = "MALFORMED_PAYLOAD"
    STALE_OBSERVATION = "STALE_OBSERVATION"
    PROVIDER_ERROR = "PROVIDER_ERROR"


# Plausible pollutant concentration limits for urban environments (reject sensor spikes / corrupted bytes)
# Upper bounds are conservative: severe Delhi smog peaks PM2.5 at 600-900 µg/m³, upper limit set to 1500
POLLUTANT_VALIDATION_RANGES = {
    PollutantType.PM2_5: (0.0, 1500.0),
    PollutantType.PM10: (0.0, 3000.0),
    PollutantType.NO2: (0.0, 1000.0),
    PollutantType.SO2: (0.0, 1000.0),
    PollutantType.CO: (0.0, 100.0),       # in mg/m³ (if µg/m³, normalized to mg/m³)
    PollutantType.O3: (0.0, 1000.0),
    PollutantType.NH3: (0.0, 1000.0),
    PollutantType.PB: (0.0, 100.0),
}


class PollutantReading(BaseModel):
    pollutant: PollutantType = Field(..., description="Standardized pollutant identifier")
    value: float = Field(..., strict=True, allow_inf_nan=False, description="Measured or modelled concentration")
    unit: StandardUnit = Field(..., description="Standardized concentration unit")
    averaging_period: Optional[str] = Field(None, description="e.g. 1h, 8h, 24h")
    sub_index: Optional[int] = Field(None, description="Official sub-index if computed by authority")
    status: Optional[str] = Field(None, description="Raw provider status label (e.g. Active, Valid)")

    @model_validator(mode="after")
    def validate_range_and_unit(self):
        # Validate units before ranges because ranges are defined in canonical units.
        if self.pollutant == PollutantType.CO:
            if self.unit != StandardUnit.MG_M3:
                raise ValueError(f"CO must be normalized to mg/m³, got {self.unit.value}")
        else:
            if self.unit != StandardUnit.UG_M3:
                raise ValueError(f"Pollutant {self.pollutant.value} must have unit µg/m³, got {self.unit.value}")

        if self.pollutant in POLLUTANT_VALIDATION_RANGES:
            min_val, max_val = POLLUTANT_VALIDATION_RANGES[self.pollutant]
            if self.value < min_val or self.value > max_val:
                raise ValueError(
                    f"Pollutant {self.pollutant.value} value {self.value} is out of realistic physical range [{min_val}, {max_val}] {self.unit.value}"
                )
        return self


class NormalizedObservation(BaseModel):
    provider: str = Field(..., description="Name of the data source/provider (e.g. CPCB, OpenAQ, Open-Meteo)")
    station_id: Optional[str] = Field(None, description="Monitoring station identifier if applicable")
    station_name: Optional[str] = Field(None, description="Official monitoring station name")
    locality_id: Optional[str] = Field(None, description="Associated VAYU locality ID")
    source_identity: str = Field(..., description="Provider dataset/product identity")
    coordinates: Optional[GeoCoordinates] = Field(None, description="Station or reference coordinates")
    observation_timestamp: str = Field(..., description="ISO 8601 timestamp with timezone of observation")
    retrieval_timestamp: str = Field(..., description="ISO 8601 UTC timestamp of API retrieval")
    readings: Dict[PollutantType, PollutantReading] = Field(..., description="Pollutant measurements")
    provenance: ProvenanceLabel = Field(..., description="Provenance label (Observed, Modelled, etc.)")
    spatial_resolution: str = Field(..., description="Disclosure of spatial resolution")
    data_quality_status: str = Field(..., description="Provider validation/freshness status")
    is_live: bool = Field(True, description="Whether data was fetched live or from test fixture")
    is_archived_fixture: bool = Field(False, description="Explicit flag for historical reference fixture")

    @field_validator("observation_timestamp", "retrieval_timestamp")
    @classmethod
    def validate_obs_timestamp(cls, v: str) -> str:
        try:
            parsed = datetime.fromisoformat(v.replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError("timezone is required")
        except ValueError:
            raise ValueError(f"Invalid ISO 8601 observation_timestamp: {v}")
        return v

    @model_validator(mode="after")
    def validate_provenance_invariant(self):
        if not self.readings:
            raise ValueError("NormalizedObservation must contain at least one pollutant reading")
        # Open-Meteo must never be labelled Observed
        if "open-meteo" in self.provider.lower() and self.provenance == ProvenanceLabel.OBSERVED:
            raise ValueError("Invariant violation: Open-Meteo values must never be labelled 'Observed'")
        return self


class HourlyForecastInterval(BaseModel):
    timestamp: str = Field(..., description="ISO 8601 forecast interval timestamp")
    readings: Dict[PollutantType, PollutantReading] = Field(..., description="Modelled hourly concentrations")
    provenance: ProvenanceLabel = Field(ProvenanceLabel.FORECAST, description="Always Forecast")

    @field_validator("timestamp")
    @classmethod
    def validate_forecast_timestamp(cls, v: str) -> str:
        try:
            parsed = datetime.fromisoformat(v.replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError("timezone is required")
        except ValueError:
            raise ValueError(f"Invalid ISO 8601 forecast timestamp: {v}")
        return v


class NormalizedForecast(BaseModel):
    provider: str = Field(..., description="Forecast provider name (e.g. Open-Meteo)")
    coordinates: GeoCoordinates = Field(..., description="Forecast query coordinates")
    retrieval_timestamp: str = Field(..., description="ISO 8601 UTC timestamp of API retrieval")
    source_identity: str = Field(..., description="Provider dataset/product identity")
    spatial_resolution: str = Field(..., description="Explicit disclosure of model grid resolution")
    intervals: List[HourlyForecastInterval] = Field(..., description="Chronological hourly forecast intervals")
    data_quality_status: str = Field(..., description="Provider validation/freshness status")
    is_live: bool = Field(True, description="Whether forecast was retrieved live from provider")
    is_archived_fixture: bool = Field(False, description="Whether this payload came from a recorded fixture")

    @field_validator("retrieval_timestamp")
    @classmethod
    def validate_retrieval_timestamp(cls, value: str) -> str:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError("timezone is required")
        except ValueError:
            raise ValueError(f"Invalid timezone-aware ISO 8601 retrieval_timestamp: {value}")
        return value

    @model_validator(mode="after")
    def validate_forecast_intervals(self):
        if not self.intervals:
            raise ValueError("NormalizedForecast must contain at least one forecast interval")
        timestamps = [datetime.fromisoformat(item.timestamp.replace("Z", "+00:00")) for item in self.intervals]
        if timestamps != sorted(timestamps) or len(set(timestamps)) != len(timestamps):
            raise ValueError("Forecast intervals must have unique chronological timestamps")
        if any(not item.readings for item in self.intervals):
            raise ValueError("Forecast intervals must contain at least one pollutant reading")
        if any(item.provenance != ProvenanceLabel.FORECAST for item in self.intervals):
            raise ValueError("Forecast intervals must use Forecast provenance")
        return self


T = TypeVar("T")


class ProviderResponse(BaseModel, Generic[T]):
    success: bool = Field(..., description="Whether provider request succeeded and returned valid data")
    data: Optional[T] = Field(None, description="Normalized data payload if successful")
    error_code: Optional[ProviderUnavailableReason] = Field(None, description="Typed failure reason")
    error_message: Optional[str] = Field(None, description="Diagnostic human-readable error description")
    provider_identity: str = Field(..., description="Identifier of the provider attempted")
    retrieval_timestamp: str = Field(..., description="ISO 8601 UTC timestamp of attempt")

    @field_validator("retrieval_timestamp")
    @classmethod
    def validate_retrieval_timestamp(cls, value: str) -> str:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError("timezone is required")
        except ValueError:
            raise ValueError(f"Invalid timezone-aware ISO 8601 retrieval_timestamp: {value}")
        return value

    @model_validator(mode="after")
    def validate_result_state(self):
        if self.success and self.data is None:
            raise ValueError("Successful provider responses must contain data")
        if not self.success and self.error_code is None:
            raise ValueError("Unavailable provider responses must contain a typed error code")
        return self
