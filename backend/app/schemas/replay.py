"""Versioned contracts for explicitly historical, archive-only replay."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.schemas.air_quality import NormalizedForecast
from backend.app.schemas.claims import AbstentionRecord, EvidenceReceipt, NumericalClaim


class HistoricalReplayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"]
    locality_id: str = Field(pattern=r"^loc_delhi_[a-z]+$")
    station_id: str = Field(pattern=r"^site_[0-9]{4}$")
    historical_date: date


class ReplayStage(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["complete", "partial", "unavailable", "not_run"]
    reason: str = Field(min_length=1, max_length=500)


class ReplayPipelineTrace(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    archive: ReplayStage
    normalization: ReplayStage
    quality: ReplayStage
    aqi: ReplayStage
    policy: ReplayStage
    exposure: ReplayStage
    optimizer: ReplayStage
    claim_generation: ReplayStage
    independent_validation: ReplayStage


class ReplayStationReference(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    station_id: str
    station_name: str
    relationship: Literal["locality_mapping_only"]
    note: str


class ReplayCoverage(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    temporal_resolution_minutes: Literal[60] = 60
    available_hourly_intervals: int = Field(ge=0, le=24)
    required_hourly_intervals: Literal[24] = 24
    complete_local_day: bool


class HistoricalReplayResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"] = "1.0"
    replay_label: Literal["REPLAY / HISTORICAL DATA"] = "REPLAY / HISTORICAL DATA"
    status: Literal["abstained"] = "abstained"
    historical_date: date
    archived: Literal[True] = True
    locality_id: str
    station: ReplayStationReference
    provider: str
    source_identity: str
    model_family: str
    provenance: Literal["Forecast"] = "Forecast"
    original_archive_retrieval_timestamp: datetime
    spatial_resolution: str
    coverage: ReplayCoverage
    forecast: NormalizedForecast
    pipeline: ReplayPipelineTrace
    abstention: AbstentionRecord
    claims: list[NumericalClaim] = Field(default_factory=list, max_length=0)
    receipts: list[EvidenceReceipt] = Field(default_factory=list, max_length=0)
    validated_household_plan: Literal[False] = False
    limitations: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def enforce_historical_abstention(self):
        if self.forecast.is_live or not self.forecast.is_archived_fixture:
            raise ValueError("Replay responses must contain only archived non-live data")
        if not self.abstention.abstained:
            raise ValueError("Historical replay response must carry a deterministic abstention")
        if self.pipeline.claim_generation.status != "not_run" or self.pipeline.optimizer.status != "not_run":
            raise ValueError("Claims and optimization cannot run without complete household inputs")
        if self.claims or self.receipts or self.validated_household_plan:
            raise ValueError("Historical demonstration cannot expose claims or a validated plan")
        return self
