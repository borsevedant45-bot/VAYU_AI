"""Privacy-minimized planner contracts; raw free text is not part of model input."""

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.schemas.timeline import ActivityCategory, EnvironmentType


class ModelTask(str, Enum):
    ROUTINE_INTERPRETATION = "routine_interpretation"
    RECOMMENDATION_EXPLANATION = "recommendation_explanation"


class RoutineSegment(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    start_minute: int = Field(ge=0, lt=1440)
    end_minute: int = Field(gt=0, le=1440)
    environment: EnvironmentType
    activity_category: ActivityCategory
    is_fixed: bool

    @model_validator(mode="after")
    def validate_duration(self):
        if self.end_minute <= self.start_minute:
            raise ValueError("Routine segment must not cross midnight or have zero duration")
        return self


class ModelInput(BaseModel):
    """Only deterministic identifiers and normalized schedule facts may cross the gateway."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    task: ModelTask
    routine_segments: list[RoutineSegment] = Field(default_factory=list, max_length=48)
    allowed_action_ids: list[str] = Field(default_factory=list, max_length=32)
    evidence_ids: list[str] = Field(default_factory=list, max_length=128)
    claim_references: list[str] = Field(default_factory=list, max_length=64)

    @field_validator("allowed_action_ids", "evidence_ids", "claim_references")
    @classmethod
    def identifiers_are_unique_and_bounded(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)) or any(not value or len(value) > 160 for value in values):
            raise ValueError("model input identifiers must be unique, non-empty and bounded")
        return values


class RoutineInterpretationResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    status: str = Field(pattern="^(needs_adult_confirmation|needs_clarification)$")
    segments: list[RoutineSegment] = Field(default_factory=list, max_length=48)
    reasons: list[str] = Field(default_factory=list, max_length=8)
    raw_text_persisted: bool = False


class RoutineTextRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"]
    description: str = Field(min_length=1, max_length=4000)


class PlannerRuntimeStatus(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    mode: str = Field(pattern="^(template|external_disabled|external_enabled)$")
    provider: str = Field(min_length=1, max_length=40)
    external_calls_enabled: bool
