"""Versioned HTTP contracts for the guest golden path."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.schemas.air_quality import NormalizedForecast, NormalizedObservation
from backend.app.schemas.claims import (
    AbstentionRecord,
    AbstentionReasonCode,
    ClaimValidationStatus,
    EvidenceReceipt,
    NumericalClaim,
)
from backend.app.schemas.optimizer import ScheduleMoveOption
from backend.app.schemas.timeline import DailyTimeline, HouseholdProfile


class StationContext(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    station_id: str
    station_name: str
    coordinates: dict[str, float]
    access_status: Literal["unavailable_until_verified"] = "unavailable_until_verified"


class LocalityContextResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    locality_id: str
    name: str
    zone: str
    station: StationContext


class AirQualityShareability(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    shareable: bool
    reason: Literal["approved_source_terms", "not_live", "archived_fixture", "stale_or_degraded", "source_not_approved", "pm25_unavailable"]
    source_id: str | None = None
    attribution: str | None = None
    licence_url: str | None = None


class ObservationContextResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    status: Literal["available"] = "available"
    observation: NormalizedObservation
    shareability: AirQualityShareability


class ForecastContextResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    status: Literal["available"] = "available"
    forecast: NormalizedForecast


class ProfileValidationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"]
    profile: HouseholdProfile


class ProfileValidationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    valid: Literal[True] = True
    locality_id: str
    timeline_date: str
    timeline_timezone: str
    coverage_minutes: Literal[1440] = 1440
    interval_count: int = Field(ge=1)
    adult_confirmation_required_for_planning: Literal[True] = True


class ActionEvidenceReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    publisher: str = Field(min_length=1)
    url: str = Field(min_length=1)
    licence_terms: str = Field(min_length=1)
    review_status: Literal["source-checked"]


class IndoorActionLibraryItem(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    action_id: str = Field(pattern=r"^act_in_[0-9]{3}$")
    category: Literal["indoor"]
    trigger: str = Field(min_length=1)
    preconditions: list[str]
    exclusions: list[str]
    safety_flags: list[str]
    evidence: list[ActionEvidenceReference] = Field(min_length=1)
    english_text: str = Field(min_length=1)
    hindi_text: str = Field(min_length=1)
    review_status: Literal["source-checked"]
    review_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    current_applicability: Literal["not_assessed"] = "not_assessed"


class IndoorActionLibraryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    library_version: str = Field(min_length=1)
    actions: list[IndoorActionLibraryItem]


class PlanGenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"]
    profile: HouseholdProfile
    profile_confirmed_by_adult: Literal[True]
    move_options: list[ScheduleMoveOption] = Field(max_length=64)
    household_budget_inr: float = Field(ge=0, allow_inf_nan=False)
    jurisdiction: str = Field(min_length=1, max_length=80)
    entity: str = Field(min_length=1, max_length=80)


class PlanDataContext(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    locality_id: str
    provider: str | None = None
    source_identity: str | None = None
    spatial_resolution: str | None = None
    temporal_resolution_minutes: int | None = None
    retrieval_timestamp: str | None = None
    freshness_state: Literal["fresh", "stale", "unknown", "unavailable"]
    data_quality_status: str
    provenance: str | None = None
    is_live: bool
    is_fixture: bool


class ProposedScheduleResult(BaseModel):
    """Baseline plus an independently validated proposal, or explicit abstention."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schedule_schema_version: Literal["1.0"] = "1.0"
    status: Literal["not_generated", "no_feasible_alternative", "proposed"]
    feasibility_status: Literal["not_evaluated", "infeasible", "feasible"]
    validation_status: Literal["not_attempted", "validated"]
    baseline: DailyTimeline
    proposed: DailyTimeline | None = None
    unchanged_activity_ids: list[str] = Field(default_factory=list)
    modified_activity_ids: list[str] = Field(default_factory=list)
    change_reasons: dict[str, str] = Field(default_factory=dict)
    reason_codes: list[AbstentionReasonCode] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    constraint_references: list[str] = Field(default_factory=list)
    data_provenance: PlanDataContext

    @model_validator(mode="after")
    def validate_schedule_state(self):
        if self.proposed is None:
            if self.status == "proposed" or self.validation_status == "validated":
                raise ValueError("proposed schedules require independent validation")
            expected_feasibility = "infeasible" if self.status == "no_feasible_alternative" else "not_evaluated"
            if self.feasibility_status != expected_feasibility:
                raise ValueError("schedule feasibility status does not match its generation status")
            if self.modified_activity_ids or self.unchanged_activity_ids:
                raise ValueError("activity comparisons require a proposed schedule")
            if self.change_reasons:
                raise ValueError("activity change reasons require a proposed schedule")
            if not self.reasons or not self.reason_codes:
                raise ValueError("schedule abstentions require machine-readable reasons")
            return self

        if self.status != "proposed" or self.validation_status != "validated":
            raise ValueError("proposed schedules require independent validation")
        if self.feasibility_status != "feasible":
            raise ValueError("proposed schedules must have feasible status")
        if not self.modified_activity_ids or not self.reasons or not self.constraint_references:
            raise ValueError("validated proposals require changed activities, reasons, and constraint references")
        if (set(self.change_reasons) != set(self.modified_activity_ids)
                or any(not reason.strip() for reason in self.change_reasons.values())):
            raise ValueError("each modified activity requires a supported change reason")
        if self.baseline.date != self.proposed.date or self.baseline.timezone != self.proposed.timezone:
            raise ValueError("baseline and proposed schedules must use the same date and timezone")
        baseline_by_id = {item.interval_id: item for item in self.baseline.intervals}
        proposed_by_id = {item.interval_id: item for item in self.proposed.intervals}
        if baseline_by_id.keys() != proposed_by_id.keys():
            raise ValueError("proposed schedule must preserve every baseline activity")
        actual_modified = {
            item_id for item_id, baseline_item in baseline_by_id.items()
            if (baseline_item.start_minute != proposed_by_id[item_id].start_minute
                or baseline_item.end_minute != proposed_by_id[item_id].end_minute
                or baseline_item.model_dump(exclude={"start_minute", "end_minute"})
                != proposed_by_id[item_id].model_dump(exclude={"start_minute", "end_minute"}))
        }
        if (len(set(self.modified_activity_ids)) != len(self.modified_activity_ids)
                or len(set(self.unchanged_activity_ids)) != len(self.unchanged_activity_ids)
                or len(set(self.constraint_references)) != len(self.constraint_references)):
            raise ValueError("activity comparison identifiers must be unique")
        if actual_modified != set(self.modified_activity_ids):
            raise ValueError("activity change summary does not match the proposed schedule")
        if set(self.unchanged_activity_ids) != baseline_by_id.keys() - actual_modified:
            raise ValueError("unchanged activity summary does not match the proposed schedule")
        if any(baseline_by_id[item_id].is_fixed for item_id in actual_modified):
            raise ValueError("a proposed schedule cannot change a fixed activity")
        for item_id in actual_modified:
            original = baseline_by_id[item_id]
            candidate = proposed_by_id[item_id]
            if original.model_dump(exclude={"start_minute", "end_minute"}) != candidate.model_dump(
                    exclude={"start_minute", "end_minute"}):
                raise ValueError("proposed schedules may change activity times only")
            if (original.environment != candidate.environment
                    or original.activity_category != candidate.activity_category):
                raise ValueError("a proposed schedule cannot change an activity's confirmed category or environment")
            if original.duration_minutes != candidate.duration_minutes:
                raise ValueError("a proposed move must preserve the activity's confirmed duration")
            window = original.feasible_window
            if (window is None or candidate.start_minute < window.start_minute
                    or candidate.end_minute > window.end_minute):
                raise ValueError("a proposed activity move must remain inside its confirmed feasible window")
        return self


class PlanGenerationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    status: Literal["validated", "abstained", "unavailable", "rejected"]
    explanation: str
    abstention: AbstentionRecord | None = None
    data_context: PlanDataContext
    # Optional for old cached 1.0 responses; the current route always provides it.
    schedule: ProposedScheduleResult | None = None
    claims: list[NumericalClaim] = Field(default_factory=list)
    receipts: list[EvidenceReceipt] = Field(default_factory=list)
    external_model_used: Literal[False] = False

    @model_validator(mode="after")
    def validate_status_payload(self):
        if (self.schedule is not None and self.abstention is not None
                and self.schedule.reason_codes != self.abstention.reason_codes):
            raise ValueError("schedule and plan abstention reasons must match")
        if self.status == "validated":
            if self.abstention is not None or not self.claims or not self.receipts:
                raise ValueError("validated plans require claims and receipts without an abstention")
            if self.schedule is None or self.schedule.proposed is None:
                raise ValueError("validated plans require an independently validated proposed schedule")
            if any(
                claim.validation_status is not ClaimValidationStatus.VALIDATED or claim.is_fixture
                for claim in self.claims
            ):
                raise ValueError("validated plans cannot contain fixture or unvalidated claims")
            if any(receipt.validation_status is not ClaimValidationStatus.VALIDATED for receipt in self.receipts):
                raise ValueError("validated plans cannot contain unvalidated receipts")
        elif self.claims or self.receipts:
            raise ValueError("non-validated plans cannot expose claims or evidence receipts")
        elif self.schedule is not None and self.schedule.proposed is not None:
            raise ValueError("non-validated plans cannot expose a proposed schedule")
        if self.status in {"abstained", "unavailable"} and self.abstention is None:
            raise ValueError("abstained or unavailable plans require a deterministic abstention record")
        return self


class ReceiptLookupResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    receipt: EvidenceReceipt


class ClaimLookupResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    claim: NumericalClaim
