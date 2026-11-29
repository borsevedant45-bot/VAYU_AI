"""Controlled planner orchestration with a production-locked template fallback."""

from __future__ import annotations

import logging
import json
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Protocol

from pydantic import ValidationError

from backend.app.schemas.claims import (
    ClaimValidationStatus,
    PlanArtifacts,
    PlannerDraft,
    ValidatedPlanPresentation,
)
from backend.app.schemas.optimizer import OptimizerRequest
from backend.app.schemas.planner import (
    ModelInput,
    ModelTask,
    RoutineInterpretationResult,
    RoutineSegment,
)
from backend.app.schemas.timeline import ActivityCategory, EnvironmentType
from backend.app.services.claim_pipeline import validate_and_render
from backend.app.services.claim_registry import ClaimRegistry
from backend.app.services.claims import issue_plan_artifacts

logger = logging.getLogger("vayu.planner")

MODEL_CALL_TIMEOUT_SECONDS = 2.5
MODEL_MAX_INPUT_BYTES = 8192
MODEL_MAX_OUTPUT_BYTES = 16000
MODEL_MAX_OUTPUT_TOKENS = 512
MAX_ROUTINE_TEXT_LENGTH = 4000
# This is a code-level eligibility lock. Environment variables cannot approve a provider.
EXTERNAL_PROVIDER_APPROVED = False


class GatewayFailureKind(str, Enum):
    ELIGIBILITY_FAILURE = "eligibility_failure"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"
    MALFORMED_OUTPUT = "malformed_output"


class GatewayFailure(Exception):
    def __init__(self, kind: GatewayFailureKind):
        super().__init__(kind.value)
        self.kind = kind


class ModelGateway(Protocol):
    """Replaceable transport contract. It receives no raw user or evidence prose."""

    def complete(self, model_input: ModelInput, *, timeout_seconds: float,
                 max_output_tokens: int) -> dict[str, Any]:
        """Return untrusted structured output within byte, token and transport bounds."""


class DisabledModelGateway:
    """Explicit unavailable adapter used while provider eligibility is not approved."""

    def complete(self, model_input: ModelInput, *, timeout_seconds: float,
                 max_output_tokens: int) -> dict[str, Any]:
        del model_input
        del timeout_seconds
        del max_output_tokens
        raise GatewayFailure(GatewayFailureKind.PROVIDER_UNAVAILABLE)


@dataclass(frozen=True)
class RuntimeEligibility:
    approved: bool = EXTERNAL_PROVIDER_APPROVED
    provider: str = "none"
    model: str = "none"


_ROUTINE_PATTERNS: tuple[tuple[re.Pattern[str], ActivityCategory, EnvironmentType], ...] = (
    (re.compile(r"^(?:sleep|rest)\s+(\d{1,2}):(\d{2})\s*(?:-|to)\s*(\d{1,2}):(\d{2})$", re.I),
     ActivityCategory.SLEEP, EnvironmentType.INDOOR),
    (re.compile(r"^(?:work|study|work/study)\s+(\d{1,2}):(\d{2})\s*(?:-|to)\s*(\d{1,2}):(\d{2})$", re.I),
     ActivityCategory.WORK_STUDY, EnvironmentType.INDOOR),
    (re.compile(r"^(?:commute|travel)\s+(\d{1,2}):(\d{2})\s*(?:-|to)\s*(\d{1,2}):(\d{2})$", re.I),
     ActivityCategory.COMMUTE, EnvironmentType.COMMUTE),
    (re.compile(r"^(?:exercise|walk|outdoor activity)\s+(\d{1,2}):(\d{2})\s*(?:-|to)\s*(\d{1,2}):(\d{2})$", re.I),
     ActivityCategory.EXERCISE_LEISURE, EnvironmentType.OUTDOOR),
    (re.compile(r"^(?:home|home routine|household tasks)\s+(\d{1,2}):(\d{2})\s*(?:-|to)\s*(\d{1,2}):(\d{2})$", re.I),
     ActivityCategory.HOME_ROUTINE, EnvironmentType.INDOOR),
    (re.compile(r"^(?:errand|essential errand)\s+(\d{1,2}):(\d{2})\s*(?:-|to)\s*(\d{1,2}):(\d{2})$", re.I),
     ActivityCategory.ESSENTIAL_ERRANDS, EnvironmentType.OUTDOOR),
)


def _minutes(hour_text: str, minute_text: str) -> int | None:
    hour, minute = int(hour_text), int(minute_text)
    if hour > 23 or minute > 59:
        return None
    return hour * 60 + minute


def interpret_routine_text(raw_text: str) -> RoutineInterpretationResult:
    """Parse only a tiny generic grammar; unmatched text is discarded and never retained."""
    if not isinstance(raw_text, str) or len(raw_text) > MAX_ROUTINE_TEXT_LENGTH:
        return RoutineInterpretationResult(
            status="needs_clarification", reasons=["Routine text is missing or exceeds the supported input size."],
        )

    segments: list[RoutineSegment] = []
    for fragment in re.split(r"[;\n]+", raw_text):
        candidate = fragment.strip()
        for pattern, category, environment in _ROUTINE_PATTERNS:
            match = pattern.fullmatch(candidate)
            if not match:
                continue
            start = _minutes(match.group(1), match.group(2))
            end = _minutes(match.group(3), match.group(4))
            if start is None or end is None or end <= start:
                continue
            segments.append(RoutineSegment(
                start_minute=start,
                end_minute=end,
                environment=environment,
                activity_category=category,
                # Work and commute are conservatively fixed; all segments need adult review.
                is_fixed=category in {ActivityCategory.WORK_STUDY, ActivityCategory.COMMUTE},
            ))
            break

    if not segments:
        return RoutineInterpretationResult(
            status="needs_clarification",
            reasons=["Use generic activity labels and start-end times; the free text was not retained."],
        )
    segments.sort(key=lambda segment: (segment.start_minute, segment.end_minute))
    if any(current.start_minute < prior.end_minute
           for prior, current in zip(segments, segments[1:])):
        return RoutineInterpretationResult(
            status="needs_clarification",
            reasons=["Routine entries overlap; edit the times before confirming. Raw text was not retained."],
        )
    return RoutineInterpretationResult(
        status="needs_adult_confirmation",
        segments=segments,
        reasons=["Parsed segments are editable and are not a complete 24-hour profile until confirmed."],
    )


class PlannerService:
    """Run deterministic tools first; optionally validate a constrained model explanation."""

    def __init__(self, gateway: ModelGateway | None = None,
                 eligibility: RuntimeEligibility | None = None):
        self.gateway = gateway or DisabledModelGateway()
        self.eligibility = eligibility or RuntimeEligibility()

    def runtime_status(self) -> dict[str, Any]:
        enabled = self.eligibility.approved and EXTERNAL_PROVIDER_APPROVED
        return {
            "mode": "external_enabled" if enabled else "template",
            "provider": self.eligibility.provider if enabled else "none",
            "external_calls_enabled": enabled,
        }

    def _draft(self, model_input: ModelInput) -> PlannerDraft:
        if len(model_input.model_dump_json().encode("utf-8")) > MODEL_MAX_INPUT_BYTES:
            raise GatewayFailure(GatewayFailureKind.MALFORMED_OUTPUT)
        try:
            raw_output = self.gateway.complete(
                model_input,
                timeout_seconds=MODEL_CALL_TIMEOUT_SECONDS,
                max_output_tokens=MODEL_MAX_OUTPUT_TOKENS,
            )
        except GatewayFailure:
            raise
        except Exception as exc:
            # Never propagate provider details because they can contain prompts or secrets.
            raise GatewayFailure(GatewayFailureKind.PROVIDER_UNAVAILABLE) from exc
        try:
            output_json = json.dumps(raw_output, ensure_ascii=False, separators=(",", ":"))
            if len(output_json.encode("utf-8")) > MODEL_MAX_OUTPUT_BYTES:
                raise GatewayFailure(GatewayFailureKind.MALFORMED_OUTPUT)
            return PlannerDraft.model_validate(raw_output)
        except GatewayFailure:
            raise
        except (ValidationError, TypeError, ValueError) as exc:
            raise GatewayFailure(GatewayFailureKind.MALFORMED_OUTPUT) from exc

    def explain(self, request: OptimizerRequest, *,
                registry: ClaimRegistry) -> ValidatedPlanPresentation:
        """Use only backend-generated artifacts; return the deterministic template on any failure."""
        artifacts: PlanArtifacts = issue_plan_artifacts(request, registry=registry)
        template = validate_and_render(artifacts, request, registry)
        if template.validation_status is not ClaimValidationStatus.VALIDATED:
            return template
        # The environment setting is intentionally insufficient to enable this gate.
        if not (self.eligibility.approved and EXTERNAL_PROVIDER_APPROVED):
            return template

        model_input = ModelInput(
            task=ModelTask.RECOMMENDATION_EXPLANATION,
            allowed_action_ids=sorted({action_id for receipt in artifacts.receipts
                                       for action_id in receipt.action_ids}),
            evidence_ids=sorted({evidence_id for receipt in artifacts.receipts
                                 for evidence_id in receipt.evidence_ids}),
            claim_references=sorted(claim.claim_id for claim in artifacts.claims),
        )
        try:
            draft = self._draft(model_input)
            return validate_and_render(artifacts, request, registry, draft=draft)
        except GatewayFailure as failure:
            logger.warning("Planner model unavailable (reason_code=%s)", failure.kind.value)
            return template
        except Exception as exc:
            logger.error("Planner failed closed (error_type=%s)", type(exc).__name__)
            return template


planner_service = PlannerService()
