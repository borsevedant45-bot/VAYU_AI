"""Strict contracts for server-issued claims, evidence receipts, and abstention."""

from datetime import date, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.schemas.exposure import ExposureProvenance
from backend.app.schemas.optimizer import OptimizerResult


class ClaimMetric(str, Enum):
    TRIP_REDUCTION_LOW = "trip_reduction_low"
    TRIP_REDUCTION_CENTRAL = "trip_reduction_central"
    TRIP_REDUCTION_HIGH = "trip_reduction_high"
    DAILY_REDUCTION_LOW = "daily_reduction_low"
    DAILY_REDUCTION_CENTRAL = "daily_reduction_central"
    DAILY_REDUCTION_HIGH = "daily_reduction_high"
    BASELINE_TOTAL_LOW = "baseline_total_low"
    BASELINE_TOTAL_CENTRAL = "baseline_total_central"
    BASELINE_TOTAL_HIGH = "baseline_total_high"
    PROPOSED_TOTAL_LOW = "proposed_total_low"
    PROPOSED_TOTAL_CENTRAL = "proposed_total_central"
    PROPOSED_TOTAL_HIGH = "proposed_total_high"
    AVOIDED_VEHICLE_KM = "avoided_vehicle_km"
    CO2E_KG = "co2e_kg"


class ClaimUnit(str, Enum):
    PERCENT = "percent"
    CONCENTRATION_TIME = "µg·h/m³"
    VEHICLE_KM = "vehicle_km"
    KG_CO2E = "kg_CO2e"


class ClaimValidationStatus(str, Enum):
    PENDING = "pending"
    VALIDATED = "validated"
    FIXTURE_ONLY = "fixture_only"
    ABSTAINED = "abstained"
    REJECTED = "rejected"


class NumericalClaim(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    claim_id: str = Field(pattern=r"^clm_[a-f0-9]{24}$")
    metric: ClaimMetric
    value: float | None = Field(allow_inf_nan=False)
    unit: ClaimUnit
    calculation_method: str = Field(min_length=1, max_length=120)
    calculation_version: str = Field(min_length=1, max_length=80)
    baseline_id: str = Field(min_length=1, max_length=160)
    proposed_id: str = Field(min_length=1, max_length=160)
    source_ids: list[str] = Field(min_length=1, max_length=128)
    provenance: list[ExposureProvenance] = Field(min_length=1)
    source_timestamps: list[datetime] = Field(default_factory=list)
    retrieval_timestamp: datetime
    calculated_at: datetime
    averaging_periods_minutes: list[int] = Field(min_length=1)
    assumption_ids: list[str] = Field(default_factory=list)
    status: Literal["available", "unavailable"]
    validation_status: ClaimValidationStatus
    is_fixture: bool

    @field_validator("source_ids", "assumption_ids")
    @classmethod
    def identifiers_are_unique_and_nonempty(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)) or any(not value.strip() for value in values):
            raise ValueError("claim identifiers must be unique and non-empty")
        return values

    @field_validator("retrieval_timestamp", "calculated_at")
    @classmethod
    def required_timestamps_are_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("claim timestamps must include a timezone")
        return value

    @field_validator("source_timestamps")
    @classmethod
    def source_timestamps_are_aware(cls, values: list[datetime]) -> list[datetime]:
        if any(value.tzinfo is None or value.utcoffset() is None for value in values):
            raise ValueError("source timestamps must include a timezone")
        return values

    @model_validator(mode="after")
    def validate_metric_unit_and_value(self):
        expected_unit = (
            ClaimUnit.PERCENT if "reduction" in self.metric.value else
            ClaimUnit.CONCENTRATION_TIME if "total" in self.metric.value else
            ClaimUnit.VEHICLE_KM if self.metric is ClaimMetric.AVOIDED_VEHICLE_KM else
            ClaimUnit.KG_CO2E
        )
        if self.unit is not expected_unit:
            raise ValueError(f"{self.metric.value} requires {expected_unit.value}")
        if (self.status == "available") != (self.value is not None):
            raise ValueError("available claims require a value; unavailable claims must not contain one")
        if self.status == "unavailable" and self.validation_status is ClaimValidationStatus.VALIDATED:
            raise ValueError("unavailable claims cannot be marked validated")
        if self.is_fixture and self.validation_status is ClaimValidationStatus.VALIDATED:
            raise ValueError("fixture claims can never be marked validated for display")
        if any(period <= 0 for period in self.averaging_periods_minutes):
            raise ValueError("averaging periods must be positive")
        return self


class ReceiptSource(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: str
    title: str
    publisher: str
    source_status: Literal["source-checked", "expert-reviewed", "fixture-only", "user-reported"]
    publication_date: date | None = None
    access_review_date: date | None = None
    expires_on: date | None = None
    source_version: str


class ReceiptInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    start_minute: int = Field(ge=0, lt=1440)
    environment: Literal["indoor", "outdoor", "commute"]
    pollutant: Literal["PM2.5"]
    low: float = Field(ge=0, allow_inf_nan=False)
    central: float = Field(ge=0, allow_inf_nan=False)
    high: float = Field(ge=0, allow_inf_nan=False)
    unit: Literal["µg/m³", "mg/m³"]
    provenance: ExposureProvenance
    source_ids: list[str] = Field(min_length=1)
    support_start: datetime | None = None
    support_end: datetime | None = None
    temporal_support_minutes: int = Field(gt=0)


class PolicyReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    policy_id: str
    source_id: str
    verification_status: Literal["official_source_checked"]
    decision: Literal["applies", "not_applicable"]
    reason: str


class EvidenceReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    receipt_id: str = Field(pattern=r"^rcpt_[a-f0-9]{24}$")
    recommendation_id: str
    action_ids: list[str] = Field(default_factory=list)
    selected_action_id: str | None = None
    reason: str
    provider: str
    source_identity: str
    locality_id: str
    spatial_resolution: str
    temporal_resolution_minutes: int = Field(gt=0)
    retrieved_at: datetime
    freshness_state: Literal["fresh", "stale", "unknown"]
    data_quality_status: Literal["valid", "degraded", "invalid"]
    evidence_ids: list[str] = Field(min_length=1)
    sources: list[ReceiptSource] = Field(min_length=1)
    source_registry_version: str
    policy_registry_version: str
    relevant_inputs: list[ReceiptInput] = Field(min_length=1)
    policy_references: list[PolicyReference] = Field(default_factory=list)
    impact_claim_ids: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    validation_status: ClaimValidationStatus

    @field_validator("retrieved_at")
    @classmethod
    def retrieval_timestamp_is_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("receipt retrieval timestamp must include a timezone")
        return value


class AbstentionReasonCode(str, Enum):
    STATION_UNAVAILABLE = "STATION_UNAVAILABLE"
    OBSERVATION_UNAVAILABLE = "OBSERVATION_UNAVAILABLE"
    STALE_OBSERVATION = "STALE_OBSERVATION"
    FORECAST_MISSING = "FORECAST_MISSING"
    FORECAST_STALE = "FORECAST_STALE"
    INSUFFICIENT_COVERAGE = "INSUFFICIENT_COVERAGE"
    INDOOR_SCENARIO_UNCERTAIN = "INDOOR_SCENARIO_UNCERTAIN"
    INCOMPATIBLE_UNITS = "INCOMPATIBLE_UNITS"
    INVALID_PROVENANCE = "INVALID_PROVENANCE"
    INVALID_POLICY_STATUS = "INVALID_POLICY_STATUS"
    NATIONAL_AQI_UNAVAILABLE = "NATIONAL_AQI_UNAVAILABLE"
    DATA_QUALITY_FAILURE = "DATA_QUALITY_FAILURE"
    NO_FEASIBLE_ALTERNATIVE = "NO_FEASIBLE_ALTERNATIVE"
    UNAVAILABLE_RESULT = "UNAVAILABLE_RESULT"


class AbstentionContext(BaseModel):
    """Internal normalized facts for deterministic claim eligibility checks."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    station_required: bool = False
    station_status: Literal["available", "unavailable", "not_required"] = "not_required"
    observation_required: bool = False
    observation_status: Literal["fresh", "stale", "missing", "not_required"] = "not_required"
    future_comparison: bool = False
    forecast_status: Literal["fresh", "stale", "missing", "not_required"] = "not_required"
    coverage_minutes: int = Field(default=1440, ge=0, le=1440)
    indoor_scenario_required: bool = False
    indoor_scenario_status: Literal["available", "uncertain", "missing", "not_required"] = "not_required"
    unit_status: Literal["compatible", "incompatible"] = "compatible"
    provenance_status: Literal["valid", "invalid"] = "valid"
    policy_required: bool = False
    policy_status: Literal["verified", "unverified", "not_applicable"] = "not_applicable"
    national_aqi_required: bool = False
    national_aqi_status: Literal["available", "unavailable", "not_required"] = "not_required"
    data_quality_status: Literal["valid", "stale", "invalid"] = "valid"
    optimizer_status: Literal["ranked", "no_feasible_alternative", "unavailable"] = "ranked"


class AbstentionRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    configuration_version: str
    reason_codes: list[AbstentionReasonCode]
    reasons: list[str]
    abstained: bool


class PlannerDraft(BaseModel):
    """Untrusted model output: prose and references only, never numeric values."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    text: str = Field(min_length=1, max_length=4000)
    action_ids: list[str] = Field(default_factory=list, max_length=32)
    claim_references: list[str] = Field(default_factory=list, max_length=64)

    @model_validator(mode="after")
    def references_are_unique(self):
        if len(set(self.action_ids)) != len(self.action_ids):
            raise ValueError("action IDs must be unique")
        if len(set(self.claim_references)) != len(self.claim_references):
            raise ValueError("claim references must be unique")
        return self


class ValidationIssueCode(str, Enum):
    RESPONSE_SCHEMA_INVALID = "RESPONSE_SCHEMA_INVALID"
    VALIDATOR_INTERNAL_ERROR = "VALIDATOR_INTERNAL_ERROR"
    ACTION_ID_UNKNOWN = "ACTION_ID_UNKNOWN"
    EVIDENCE_ID_UNKNOWN = "EVIDENCE_ID_UNKNOWN"
    CLAIM_ID_UNKNOWN = "CLAIM_ID_UNKNOWN"
    CLAIM_TAMPERED = "CLAIM_TAMPERED"
    CLAIM_VALUE_MISMATCH = "CLAIM_VALUE_MISMATCH"
    CLAIM_UNIT_INVALID = "CLAIM_UNIT_INVALID"
    CLAIM_TIMESTAMP_INVALID = "CLAIM_TIMESTAMP_INVALID"
    CLAIM_PROVENANCE_INVALID = "CLAIM_PROVENANCE_INVALID"
    CLAIM_METHOD_INVALID = "CLAIM_METHOD_INVALID"
    DAILY_COVERAGE_INVALID = "DAILY_COVERAGE_INVALID"
    FIXED_SCHEDULE_VIOLATION = "FIXED_SCHEDULE_VIOLATION"
    SCHEDULE_FEASIBILITY_INVALID = "SCHEDULE_FEASIBILITY_INVALID"
    SAFETY_CONSTRAINT_VIOLATION = "SAFETY_CONSTRAINT_VIOLATION"
    POLICY_STATUS_INVALID = "POLICY_STATUS_INVALID"
    POLICY_CONSTRAINT_VIOLATION = "POLICY_CONSTRAINT_VIOLATION"
    DATA_FRESHNESS_INVALID = "DATA_FRESHNESS_INVALID"
    DATA_QUALITY_INVALID = "DATA_QUALITY_INVALID"
    SOURCE_STATUS_INVALID = "SOURCE_STATUS_INVALID"
    SOURCE_EXPIRED = "SOURCE_EXPIRED"
    PROSE_UNSUPPORTED_NUMBER = "PROSE_UNSUPPORTED_NUMBER"
    DRAFT_ACTION_MISMATCH = "DRAFT_ACTION_MISMATCH"


class ValidationIssue(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    code: ValidationIssueCode
    message: str


class PlanArtifacts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    optimizer_result: OptimizerResult
    claims: list[NumericalClaim] = Field(default_factory=list)
    receipts: list[EvidenceReceipt] = Field(default_factory=list)
    abstention: AbstentionRecord | None = None


class ValidatedPlanPresentation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    text: str
    validation_status: ClaimValidationStatus
    issues: list[ValidationIssue] = Field(default_factory=list)
    display_claims: list[NumericalClaim] = Field(default_factory=list)
    receipts: list[EvidenceReceipt] = Field(default_factory=list)
    fallback_used: bool

