"""Indoor-model input and registry contracts; absent evidence stays unavailable."""

import json
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator
from backend.app.schemas.exposure import ConcentrationProfile, ExposureStatus


class IndoorScenarioStatus(str, Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"


class IndoorScenarioContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    combustion_cooking: bool
    combustion_heating: bool
    indoor_smoking: bool
    incense_or_coils: bool
    purifier_active: bool
    windows_closed: bool
    co_safety_checked: bool = False

    @property
    def has_indoor_source(self) -> bool:
        return self.combustion_cooking or self.combustion_heating or self.indoor_smoking or self.incense_or_coils


class IndoorFactorScenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    factor: tuple[float, float, float]
    evidence_source_ids: list[str] = Field(min_length=1)
    review_status: str
    indoor_source_present: bool
    windows_closed: bool | None = None
    purifier_active: bool | None = None

    @model_validator(mode="after")
    def validate_factor_and_evidence(self):
        if any(value < 0 for value in self.factor) or not self.factor[0] <= self.factor[1] <= self.factor[2]:
            raise ValueError("factor values must be nonnegative and ordered low <= central <= high")
        if self.review_status not in {"source-checked", "expert-reviewed"}:
            raise ValueError("indoor factor must have a review status that permits evaluation")
        duplicate_ids = len(set(self.evidence_source_ids)) != len(self.evidence_source_ids)
        blank_ids = any(not value.strip() for value in self.evidence_source_ids)
        if duplicate_ids or blank_ids:
            raise ValueError("evidence_source_ids must be unique and non-empty")
        return self


class IndoorScenarioRegistry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    registry_version: str
    status: IndoorScenarioStatus
    scenarios: dict[str, IndoorFactorScenario]
    blocker: str

    @classmethod
    def load_default(cls) -> "IndoorScenarioRegistry":
        path = Path(__file__).resolve().parents[3] / "data" / "indoor_scenario_registry.json"
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
        return cls.model_validate(data)


class IndoorEstimateResult(BaseModel):
    status: ExposureStatus
    concentration: ConcentrationProfile | None = None
    reasons: list[str]
    model_label: str = "Level 1 scenario estimate"
