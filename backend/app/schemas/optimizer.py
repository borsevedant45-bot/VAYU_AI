"""Typed contracts for constrained routine optimization."""

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.schemas.aqi import NationalAQIResult
from backend.app.schemas.exposure import ConcentrationProfile, ExposureComparison, ExposureEstimate
from backend.app.schemas.timeline import EnvironmentType, HouseholdProfile, DailyTimeline


class OptimizerResultStatus(str, Enum):
    RANKED = "ranked"
    NO_FEASIBLE_ALTERNATIVE = "no_feasible_alternative"
    UNAVAILABLE = "unavailable"


class PlanningSlot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_minute: int = Field(ge=0, lt=1440)
    concentrations: dict[EnvironmentType, ConcentrationProfile] = Field(min_length=1)


class PlanningData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str = Field(min_length=1)
    source_identity: str = Field(min_length=1)
    locality_id: str = Field(min_length=1)
    source_ids: list[str] = Field(min_length=1, max_length=1)
    spatial_resolution: str = Field(min_length=1)
    temporal_resolution_minutes: int = Field(strict=True)
    retrieval_timestamp: datetime
    freshness_state: Literal["fresh", "stale", "unknown"]
    data_quality_status: Literal["valid", "invalid", "degraded"]
    is_live: bool
    is_fixture: bool = False
    national_aqi: NationalAQIResult | None = None
    slots: list[PlanningSlot] = Field(min_length=1, max_length=24)

    @field_validator("retrieval_timestamp")
    @classmethod
    def retrieval_timestamp_is_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("planning data retrieval_timestamp must be timezone-aware")
        return value

    @model_validator(mode="after")
    def validate_hourly_coverage(self):
        if self.temporal_resolution_minutes != 60:
            raise ValueError("optimizer supports only the provider's verified 60-minute resolution")
        expected = list(range(0, 1440, 60))
        if [slot.start_minute for slot in self.slots] != expected:
            raise ValueError("planning data must provide one chronological slot for every local hour")
        if not self.is_live and not self.is_fixture:
            raise ValueError("non-live planning data must be explicitly labelled as fixture or archive")
        if self.is_live and self.is_fixture:
            raise ValueError("live planning data cannot be labelled as a fixture")
        if not self.source_ids[0].strip():
            raise ValueError("planning source identity must be non-empty")
        if len(set(self.source_ids)) != len(self.source_ids):
            raise ValueError("planning source IDs must be unique")
        return self


class ScheduleMoveOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    interval_id: str = Field(min_length=1, max_length=64)
    cost_inr: float = Field(ge=0, allow_inf_nan=False)
    cost_evidence_id: str = Field(min_length=1)
    practical_feasibility: float = Field(ge=0, le=1, allow_inf_nan=False)
    action_ids: list[str] = Field(default_factory=list)
    eligibility_confirmed: bool = False
    avoided_vehicle_km: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    vehicle_km_evidence_id: str | None = None
    baseline_vehicle_km: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    baseline_vehicle_km_evidence_id: str | None = None
    emission_factor_id: str | None = None

    @field_validator("cost_evidence_id")
    @classmethod
    def cost_evidence_is_user_reported(cls, value: str) -> str:
        if not value.startswith("adult-confirmed:"):
            raise ValueError("household cost evidence must use the adult-confirmed namespace")
        return value

    @field_validator("vehicle_km_evidence_id", "baseline_vehicle_km_evidence_id")
    @classmethod
    def vehicle_evidence_is_user_reported(cls, value: str | None) -> str | None:
        if value is not None and not value.startswith("adult-confirmed:"):
            raise ValueError("household route-distance evidence must use the adult-confirmed namespace")
        return value

    @model_validator(mode="after")
    def validate_option_provenance(self):
        if self.avoided_vehicle_km is not None and not self.vehicle_km_evidence_id:
            raise ValueError("avoided vehicle-km requires a traceable evidence or user-confirmation ID")
        if self.avoided_vehicle_km is not None and (
            self.baseline_vehicle_km is None or not self.baseline_vehicle_km_evidence_id
        ):
            raise ValueError("sustainability scoring requires traceable baseline vehicle-km data")
        if (self.avoided_vehicle_km is not None and self.baseline_vehicle_km is not None
                and self.avoided_vehicle_km > self.baseline_vehicle_km):
            raise ValueError("avoided vehicle-km cannot exceed explicit baseline vehicle-km")
        if self.baseline_vehicle_km is not None and not self.baseline_vehicle_km_evidence_id:
            raise ValueError("baseline vehicle-km requires a traceable evidence or user-confirmation ID")
        if self.action_ids and not self.eligibility_confirmed:
            raise ValueError("Action Library preconditions must be explicitly confirmed")
        if len(set(self.action_ids)) != len(self.action_ids):
            raise ValueError("action_ids must be unique")
        return self


class OptimizerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile: HouseholdProfile
    profile_confirmed_by_adult: bool
    planning_data: PlanningData
    as_of: datetime
    move_options: list[ScheduleMoveOption] = Field(max_length=64)
    household_budget_inr: float = Field(ge=0, allow_inf_nan=False)
    jurisdiction: str = Field(min_length=1)
    entity: str = Field(min_length=1)

    @field_validator("as_of")
    @classmethod
    def as_of_is_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("as_of must be timezone-aware")
        return value

    @model_validator(mode="after")
    def validate_as_of_order(self):
        if self.planning_data.retrieval_timestamp > self.as_of:
            raise ValueError("planning data retrieval cannot be after the planning as_of time")
        ids = [item.interval_id for item in self.move_options]
        if len(ids) != len(set(ids)):
            raise ValueError("move options must name unique baseline intervals")
        return self


class ScoreComponents(BaseModel):
    exposure_benefit: float = Field(ge=0, le=1)
    feasibility: float = Field(ge=0, le=1)
    sustainability: float = Field(ge=0, le=1)
    cost_suitability: float = Field(ge=0, le=1)


class TransportImpact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    avoided_vehicle_km: float | None = None
    co2e_kg: float | None = None
    vehicle_km_unit: Literal["vehicle_km"] = "vehicle_km"
    co2e_unit: Literal["kg_CO2e"] = "kg_CO2e"
    emission_factor_id: str | None = None
    reasons: list[str] = Field(default_factory=list)
    scope_label: str = "Household transport only; no citywide pollution claim"


class OptimizerAlternative(BaseModel):
    candidate_id: str
    moved_interval_id: str
    schedule: DailyTimeline
    action_ids: list[str] = Field(default_factory=list)
    claim_inputs: ExposureComparison
    score: float = Field(ge=0, le=1)
    score_components: ScoreComponents
    transport: TransportImpact
    reasons: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    is_fixture: bool = False


class RejectedOptimizerOption(BaseModel):
    candidate_id: str
    interval_id: str
    action_ids: list[str] = Field(default_factory=list)
    reason: str


class OptimizerResult(BaseModel):
    status: OptimizerResultStatus
    reason: str
    reasons: list[str] = Field(default_factory=list)
    baseline_exposure: ExposureEstimate | None = None
    alternatives: list[OptimizerAlternative] = Field(default_factory=list)
    rejected: list[RejectedOptimizerOption] = Field(default_factory=list)
    optimizer_config_version: str
    source_registry_version: str
    policy_registry_version: str
    action_library_version: str
    provider: str
    source_identity: str
    locality_id: str
    spatial_resolution: str
    temporal_resolution_minutes: int
    provider_retrieval_timestamp: datetime
    freshness_state: str
    data_quality_status: str
    aqi_methodology_version: str | None = None
    is_fixture: bool = False
