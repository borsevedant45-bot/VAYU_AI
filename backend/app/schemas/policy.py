"""Strict registry and decision models for applicability of sourced policies."""

from datetime import date
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PolicySourceStatus(str, Enum):
    OFFICIAL_SOURCE_CHECKED = "official_source_checked"
    TEAM_ENTERED_UNVERIFIED = "team_entered_unverified"
    UNVERIFIED = "unverified"


class PolicyException(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity: str
    activity: str
    exception_id: str


class PolicyRule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_id: str
    issuer: str
    jurisdiction: str
    entity: str
    activity: str
    source_id: str
    source_status: PolicySourceStatus
    effective_start: date
    expires_on: date | None = None
    legal_status: bool
    minimum_aqi_category: str | None = None
    exceptions: list[PolicyException] = Field(default_factory=list)
    permitted_indoor_alternative_ids: list[str] = Field(default_factory=list)
    permitted_minimization_option_ids: list[str] = Field(default_factory=list)
    permitted_postponement_option_ids: list[str] = Field(default_factory=list)


class PolicyContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jurisdiction: str
    entity: str
    activity: str
    today: date
    aqi_category: str | None = None
    local_time_band: Literal["morning", "daytime_12_16", "late_evening", "other"] | None = None
    indoor_combustion_present: bool | None = None
    is_fixed: bool = False
    is_essential: bool = False
    exception_id: str | None = None
    all_outdoor_options_constrained: bool = False
    eligible_indoor_alternative_ids: list[str] = Field(default_factory=list)
    eligible_minimization_option_ids: list[str] = Field(default_factory=list)
    eligible_postponement_option_ids: list[str] = Field(default_factory=list)


class PolicyDecision(BaseModel):
    applies: bool
    policy_id: str
    source_id: str
    constraint: str | None = None
    preserves_commitment: bool = False
    suggested_alternative_ids: list[str] = Field(default_factory=list)
    suggested_minimization_option_ids: list[str] = Field(default_factory=list)
    suggested_postponement_option_ids: list[str] = Field(default_factory=list)
    safety_warning: str | None = None
    abstain: bool = False
    reason: str


class GRAPRetrievalState(str, Enum):
    OFFICIAL_AUTOMATED = "official_automated_status"
    TEAM_ENTERED_OFFICIAL_ORDER = "team_entered_official_order"
    COULD_NOT_VERIFY = "could_not_verify"


class GRAPStatus(BaseModel):
    retrieval_state: GRAPRetrievalState
    confirmed_stages: list[int] = Field(default_factory=list)
    source_reference: str | None = None
    source_url: str | None = None
    reason: str

