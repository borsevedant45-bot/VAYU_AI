"""Orchestrate claim issuance, independent validation, and validated lookup registration."""

from __future__ import annotations

import logging
from typing import Any

from backend.app.schemas.claims import (
    ClaimValidationStatus,
    PlanArtifacts,
    PlannerDraft,
    ValidatedPlanPresentation,
    ValidationIssue,
    ValidationIssueCode,
)
from backend.app.schemas.optimizer import OptimizerRequest
from backend.app.services.claim_registry import ClaimRegistry, claim_registry, receipt_registry
from backend.app.services.claims import issue_plan_artifacts
from backend.app.services.claim_validator import validate_and_render as _validate_and_render


logger = logging.getLogger("vayu.claim_pipeline")
_VALIDATION_FAILURE_TEXT = "We couldn't validate the generated explanation. Review the plan status and evidence receipt."


def _rejected_presentation() -> ValidatedPlanPresentation:
    issue = ValidationIssue(
        code=ValidationIssueCode.VALIDATOR_INTERNAL_ERROR,
        message="An internal validation check failed; generated output was withheld.",
    )
    return ValidatedPlanPresentation(
        text=_VALIDATION_FAILURE_TEXT,
        validation_status=ClaimValidationStatus.REJECTED,
        issues=[issue],
        display_claims=[],
        receipts=[],
        fallback_used=True,
    )


def validate_claim_artifacts(
    artifacts: PlanArtifacts,
    request: OptimizerRequest,
    registry: ClaimRegistry,
    *,
    draft: PlannerDraft | dict[str, Any] | None = None,
) -> ValidatedPlanPresentation:
    """Run the independent validator, then publish only its validated outputs."""
    try:
        presentation = _validate_and_render(artifacts, request, registry, draft=draft)
    except Exception as exc:
        # Do not expose exception text or household/profile content in logs or responses.
        logger.error("Claim validation failed closed (error_type=%s)", type(exc).__name__)
        return _rejected_presentation()

    if presentation.validation_status is not ClaimValidationStatus.VALIDATED:
        return presentation

    try:
        registry.mark_validated(presentation.display_claims)
        receipt_registry.register_validated_batch(presentation.receipts)
    except Exception as exc:
        # The lookup stores are written only after full independent validation.
        logger.error("Validated claim registration failed closed (error_type=%s)", type(exc).__name__)
        return _rejected_presentation()
    return presentation


def run_claim_pipeline(
    request: OptimizerRequest,
    *,
    registry: ClaimRegistry | None = None,
    draft: PlannerDraft | dict[str, Any] | None = None,
) -> tuple[PlanArtifacts, ValidatedPlanPresentation]:
    """Coordinate deterministic issuance followed by independent validation."""
    active_registry = registry or claim_registry
    try:
        artifacts = issue_plan_artifacts(request, registry=active_registry)
    except Exception as exc:
        # Issuer failures cannot be converted to a successful-looking empty plan.
        logger.error("Claim issuance failed closed (error_type=%s)", type(exc).__name__)
        raise
    presentation = validate_claim_artifacts(artifacts, request, active_registry, draft=draft)
    return artifacts, presentation


def validate_and_render(
    artifacts: PlanArtifacts,
    request: OptimizerRequest,
    registry: ClaimRegistry,
    *,
    draft: PlannerDraft | dict[str, Any] | None = None,
) -> ValidatedPlanPresentation:
    """Compatibility name for pipeline-owned validation and publication orchestration."""
    return validate_claim_artifacts(artifacts, request, registry, draft=draft)
