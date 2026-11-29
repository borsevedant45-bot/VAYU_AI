"""Independent validation of claims, receipts, schedules, policies, and prose."""

from __future__ import annotations

import json
import logging
import re
from datetime import date, datetime, timedelta
from typing import Any

from pydantic import ValidationError

from backend.app.schemas.claims import (
    ClaimMetric,
    ClaimValidationStatus,
    ClaimUnit,
    NumericalClaim,
    PlanArtifacts,
    PlannerDraft,
    PolicyReference,
    ReceiptInput,
    ValidatedPlanPresentation,
    ValidationIssue,
    ValidationIssueCode,
)
from backend.app.schemas.exposure import ExposureStatus
from backend.app.schemas.optimizer import OptimizerAlternative, OptimizerRequest, OptimizerResultStatus
from backend.app.schemas.policy import PolicyContext
from backend.app.schemas.timeline import ActivityCategory, EnvironmentType
from backend.app.services.exposure import CALCULATION_VERSION
from backend.app.services.policy import evaluate_policy, policy_rules_from_registry
from backend.app.services.timeline import validate_proposed_schedule_preserves_fixed
from backend.app.services.abstention import build_abstention_context, evaluate_abstention
from backend.app.services.claim_registry import ClaimRegistry
from backend.app.services.claim_resources import (
    ACTION_LIBRARY_PATH,
    CLAIMS_CONFIG_PATH,
    OPTIMIZER_CONFIG_PATH,
    POLICY_REGISTRY_PATH,
    SOURCE_REGISTRY_PATH,
    load_json_object,
)

logger = logging.getLogger("vayu.claims")
_FALLBACK_TEXT = "We couldn't validate the generated explanation. Review the plan status and evidence receipt."
_ABSTENTION_TEXT = "No safe or feasible alternative can be established from current inputs."
_NUMBER_PATTERN = re.compile(r"\d")
_CLAIM_PLACEHOLDER_PATTERN = re.compile(r"\{\{claim:([a-zA-Z0-9_-]+)\}\}")
_COMMON_RECEIPT_LIMITATIONS = (
    "Concentration-time proxy is not inhaled dose, personal dose, or a health-risk score.",
    "Low/central/high scenario estimates are not calibrated confidence intervals.",
)
_FIXTURE_RECEIPT_LIMITATION = "Fixture inputs are test-only and must never be presented as live data."
_LIVE_RECEIPT_LIMITATION = "Claims use only the provider source, time resolution, and provenance listed in this receipt."
_EXPECTED_UNITS = {
    ClaimMetric.TRIP_REDUCTION_LOW: ClaimUnit.PERCENT,
    ClaimMetric.TRIP_REDUCTION_CENTRAL: ClaimUnit.PERCENT,
    ClaimMetric.TRIP_REDUCTION_HIGH: ClaimUnit.PERCENT,
    ClaimMetric.DAILY_REDUCTION_LOW: ClaimUnit.PERCENT,
    ClaimMetric.DAILY_REDUCTION_CENTRAL: ClaimUnit.PERCENT,
    ClaimMetric.DAILY_REDUCTION_HIGH: ClaimUnit.PERCENT,
    ClaimMetric.BASELINE_TOTAL_LOW: ClaimUnit.CONCENTRATION_TIME,
    ClaimMetric.BASELINE_TOTAL_CENTRAL: ClaimUnit.CONCENTRATION_TIME,
    ClaimMetric.BASELINE_TOTAL_HIGH: ClaimUnit.CONCENTRATION_TIME,
    ClaimMetric.PROPOSED_TOTAL_LOW: ClaimUnit.CONCENTRATION_TIME,
    ClaimMetric.PROPOSED_TOTAL_CENTRAL: ClaimUnit.CONCENTRATION_TIME,
    ClaimMetric.PROPOSED_TOTAL_HIGH: ClaimUnit.CONCENTRATION_TIME,
    ClaimMetric.AVOIDED_VEHICLE_KM: ClaimUnit.VEHICLE_KM,
    ClaimMetric.CO2E_KG: ClaimUnit.KG_CO2E,
}

def _add_issue(issues: list[ValidationIssue], code: ValidationIssueCode, message: str) -> None:
    if not any(issue.code is code and issue.message == message for issue in issues):
        issues.append(ValidationIssue(code=code, message=message))


def _expected_claim_values(alternative) -> dict[ClaimMetric, float]:
    """Re-map the optimizer's typed results independently of claim issuance."""
    comparison = alternative.claim_inputs
    values: dict[ClaimMetric, float | None] = {
        ClaimMetric.TRIP_REDUCTION_LOW: comparison.trip_reduction.low_percent,
        ClaimMetric.TRIP_REDUCTION_CENTRAL: comparison.trip_reduction.central_percent,
        ClaimMetric.TRIP_REDUCTION_HIGH: comparison.trip_reduction.high_percent,
        ClaimMetric.DAILY_REDUCTION_LOW: comparison.full_day_reduction.low_percent,
        ClaimMetric.DAILY_REDUCTION_CENTRAL: comparison.full_day_reduction.central_percent,
        ClaimMetric.DAILY_REDUCTION_HIGH: comparison.full_day_reduction.high_percent,
        ClaimMetric.BASELINE_TOTAL_LOW: comparison.baseline.low_total,
        ClaimMetric.BASELINE_TOTAL_CENTRAL: comparison.baseline.central_total,
        ClaimMetric.BASELINE_TOTAL_HIGH: comparison.baseline.high_total,
        ClaimMetric.PROPOSED_TOTAL_LOW: comparison.proposed.low_total,
        ClaimMetric.PROPOSED_TOTAL_CENTRAL: comparison.proposed.central_total,
        ClaimMetric.PROPOSED_TOTAL_HIGH: comparison.proposed.high_total,
        ClaimMetric.AVOIDED_VEHICLE_KM: alternative.transport.avoided_vehicle_km,
        ClaimMetric.CO2E_KG: alternative.transport.co2e_kg,
    }
    return {metric: value for metric, value in values.items() if value is not None}


def _expected_receipt_inputs(request: OptimizerRequest, alternative: OptimizerAlternative) -> list[ReceiptInput]:
    """Reconstruct provider inputs from the request instead of using the issuer's receipt builder."""
    environments = {
        interval.environment for interval in request.profile.baseline_schedule.intervals
    } | {interval.environment for interval in alternative.schedule.intervals}
    slots_by_start = {slot.start_minute: slot for slot in request.planning_data.slots}
    expected: list[ReceiptInput] = []
    resolution = request.planning_data.temporal_resolution_minutes
    for start_minute in range(0, 1440, resolution):
        slot = slots_by_start.get(start_minute)
        if slot is None:
            continue
        for environment in sorted(environments, key=lambda item: item.value):
            concentration = slot.concentrations.get(environment)
            if concentration is None:
                continue
            expected.append(ReceiptInput(
                start_minute=start_minute,
                environment=environment.value,
                pollutant=concentration.pollutant,
                low=concentration.low,
                central=concentration.central,
                high=concentration.high,
                unit=concentration.unit,
                provenance=concentration.provenance,
                source_ids=concentration.source_ids,
                support_start=concentration.support_start,
                support_end=concentration.support_end,
                temporal_support_minutes=concentration.temporal_support_minutes,
            ))
    return expected


def _expected_policy_references(
    request: OptimizerRequest,
    alternative: OptimizerAlternative,
    policy_registry: dict[str, Any],
) -> list[PolicyReference]:
    """Re-evaluate policy references independently of the receipt issuer."""
    activity_aliases = {
        ActivityCategory.EXERCISE_LEISURE: {"outdoor_exertion", "outdoor_walk_run_exercise"},
        ActivityCategory.COMMUTE: {"commute", "vehicle_use", "personal_transport"},
        ActivityCategory.SLEEP: {"sleep"},
        ActivityCategory.WORK_STUDY: {"work_study"},
        ActivityCategory.HOME_ROUTINE: {"home_routine"},
        ActivityCategory.ESSENTIAL_ERRANDS: {"essential_errands"},
    }
    aqi = request.planning_data.national_aqi
    category = aqi.category if aqi is not None and aqi.status.value == "complete" else None
    references: dict[str, PolicyReference] = {}
    rules = policy_rules_from_registry(policy_registry)
    for activity in alternative.schedule.intervals:
        for rule in rules:
            if rule.activity not in activity_aliases.get(activity.activity_category, set()):
                continue
            decision = evaluate_policy(rule, PolicyContext(
                jurisdiction=request.jurisdiction,
                entity=request.entity,
                activity=rule.activity,
                today=date.fromisoformat(alternative.schedule.date),
                aqi_category=category,
                is_fixed=activity.is_fixed,
                is_essential=activity.is_fixed and activity.activity_category in {
                    ActivityCategory.COMMUTE, ActivityCategory.WORK_STUDY,
                },
            ))
            references[rule.policy_id] = PolicyReference(
                policy_id=rule.policy_id,
                source_id=rule.source_id,
                verification_status="official_source_checked",
                decision="applies" if decision.applies else "not_applicable",
                reason=decision.reason,
            )
    return [references[key] for key in sorted(references)]


def _source_is_valid(source_id: str, source_registry: dict, is_fixture: bool, as_of: datetime) -> bool:
    if source_id.startswith("fixture:"):
        return is_fixture
    if source_id.startswith("adult-confirmed:"):
        return True
    rows = {row.get("source_id"): row for row in source_registry.get("sources", []) if isinstance(row, dict)}
    row = rows.get(source_id)
    if row is None or row.get("review_status") not in {"source-checked", "expert-reviewed"}:
        return False
    try:
        if row.get("publication_date") and date.fromisoformat(row["publication_date"]) > as_of.date():
            return False
        if row.get("access_review_date") and date.fromisoformat(row["access_review_date"]) > as_of.date():
            return False
        expiry = row.get("expiry_date")
        if expiry and as_of.date() > date.fromisoformat(expiry):
            return False
    except (TypeError, ValueError):
        return False
    return True


def _validate_registry_refs(artifacts: PlanArtifacts, request: OptimizerRequest,
                            source_registry: dict, action_library: dict,
                            policy_registry: dict, issues: list[ValidationIssue]) -> None:
    actions = {row.get("id"): row for row in action_library.get("actions", []) if isinstance(row, dict)}
    sources = {row.get("source_id"): row for row in source_registry.get("sources", []) if isinstance(row, dict)}
    reviewed = {key for key, row in sources.items()
                if row.get("review_status") in {"source-checked", "expert-reviewed"}}
    policy_rows = {row.get("policy_id"): row for row in policy_registry.get("policies", [])
                   if isinstance(row, dict)}
    for receipt in artifacts.receipts:
        result = artifacts.optimizer_result
        if (receipt.provider != result.provider or receipt.source_identity != result.source_identity
                or receipt.locality_id != result.locality_id
                or receipt.spatial_resolution != result.spatial_resolution
                or receipt.temporal_resolution_minutes != result.temporal_resolution_minutes
                or receipt.retrieved_at != result.provider_retrieval_timestamp
                or receipt.freshness_state != result.freshness_state
                or receipt.data_quality_status != result.data_quality_status):
            _add_issue(issues, ValidationIssueCode.CLAIM_PROVENANCE_INVALID,
                       "Receipt provider, locality, resolution, freshness, or retrieval provenance was altered.")
        for action_id in receipt.action_ids:
            action = actions.get(action_id)
            if action is None or action.get("review_status") != "source-checked":
                _add_issue(issues, ValidationIssueCode.ACTION_ID_UNKNOWN,
                           "A recommendation references an unknown or unreviewed Action Library ID.")
                continue
            action_sources = set(action.get("evidence_ids", []))
            if not action_sources or not action_sources.issubset(reviewed):
                _add_issue(issues, ValidationIssueCode.EVIDENCE_ID_UNKNOWN,
                           "An action references missing or unverified evidence IDs.")
        if receipt.selected_action_id and receipt.selected_action_id not in receipt.action_ids:
            _add_issue(issues, ValidationIssueCode.ACTION_ID_UNKNOWN,
                       "Selected action is not included in the recommendation action list.")
        for evidence_id in receipt.evidence_ids:
            if not _source_is_valid(evidence_id, source_registry, artifacts.optimizer_result.is_fixture,
                                    request.as_of):
                _add_issue(issues, ValidationIssueCode.EVIDENCE_ID_UNKNOWN,
                           "A recommendation references an unknown or unverified evidence ID.")
        for source in receipt.sources:
            if source.expires_on and request.as_of.date() > source.expires_on:
                _add_issue(issues, ValidationIssueCode.SOURCE_EXPIRED,
                           "A referenced source has passed its registered expiry date.")
            if source.source_id not in receipt.evidence_ids:
                _add_issue(issues, ValidationIssueCode.EVIDENCE_ID_UNKNOWN,
                           "A receipt includes a source reference that is not listed as evidence.")
            if source.source_id.startswith("fixture:"):
                if not artifacts.optimizer_result.is_fixture or source.source_status != "fixture-only":
                    _add_issue(issues, ValidationIssueCode.SOURCE_STATUS_INVALID,
                               "Fixture evidence cannot be represented as a verified live source.")
            elif source.source_id.startswith("adult-confirmed:"):
                if source.source_status != "user-reported":
                    _add_issue(issues, ValidationIssueCode.SOURCE_STATUS_INVALID,
                               "Adult-confirmed input cannot be represented as an official source.")
            else:
                row = sources.get(source.source_id)
                try:
                    publication_date = (date.fromisoformat(row["publication_date"])
                                        if row and row.get("publication_date") else None)
                    access_review_date = (date.fromisoformat(row["access_review_date"])
                                          if row and row.get("access_review_date") else None)
                    expiry_date = (date.fromisoformat(row["expiry_date"])
                                   if row and row.get("expiry_date") else None)
                except (TypeError, ValueError):
                    publication_date = access_review_date = expiry_date = None
                if (row is None or row.get("review_status") != source.source_status
                        or source.source_status not in {"source-checked", "expert-reviewed"}
                        or source.source_version != str(source_registry.get("registry_version", "unknown"))
                        or source.title != row.get("title") or source.publisher != row.get("publisher")
                        or source.publication_date != publication_date
                        or source.access_review_date != access_review_date
                        or source.expires_on != expiry_date):
                    _add_issue(issues, ValidationIssueCode.SOURCE_STATUS_INVALID,
                               "A receipt source status/version does not match the canonical source registry.")
        for reference in receipt.policy_references:
            row = policy_rows.get(reference.policy_id)
            metadata = row.get("verification_metadata", {}) if row else {}
            if (row is None or row.get("status") != "official_source_checked"
                    or metadata.get("verification_status") != "official_source_checked"
                    or row.get("source_id") != reference.source_id
                    or reference.verification_status != "official_source_checked"):
                _add_issue(issues, ValidationIssueCode.POLICY_STATUS_INVALID,
                           "A policy reference is missing canonical official-source verification.")
            elif receipt.recommendation_id in {
                alternative.candidate_id for alternative in artifacts.optimizer_result.alternatives
            }:
                candidate = next(
                    alternative for alternative in artifacts.optimizer_result.alternatives
                    if alternative.candidate_id == receipt.recommendation_id
                )
                if reference not in _expected_policy_references(request, candidate, policy_registry):
                    _add_issue(issues, ValidationIssueCode.POLICY_STATUS_INVALID,
                               "A policy reference does not match the evaluator's applicability decision.")


def _validate_safety_and_policy(artifacts: PlanArtifacts, request: OptimizerRequest,
                                policy_registry: dict, issues: list[ValidationIssue]) -> None:
    try:
        rules = policy_rules_from_registry(policy_registry)
    except (KeyError, TypeError, ValueError):
        _add_issue(issues, ValidationIssueCode.POLICY_STATUS_INVALID,
                   "The policy registry could not be verified.")
        return
    for alternative in artifacts.optimizer_result.alternatives:
        _validate_schedule_feasibility(
            request.profile.baseline_schedule, alternative.schedule, issues,
        )
        valid, _ = validate_proposed_schedule_preserves_fixed(
            request.profile.baseline_schedule, alternative.schedule,
        )
        if not valid:
            _add_issue(issues, ValidationIssueCode.FIXED_SCHEDULE_VIOLATION,
                       "A proposed schedule changes a fixed baseline commitment.")
        if alternative.claim_inputs.status is not ExposureStatus.COMPLETE:
            _add_issue(issues, ValidationIssueCode.DAILY_COVERAGE_INVALID,
                       "Daily claims require a complete baseline/proposed 24-hour comparison.")
        if (alternative.claim_inputs.baseline.status is not ExposureStatus.COMPLETE
                or alternative.claim_inputs.proposed.status is not ExposureStatus.COMPLETE
                or alternative.claim_inputs.calculation_version != CALCULATION_VERSION):
            _add_issue(issues, ValidationIssueCode.DAILY_COVERAGE_INVALID,
                       "Daily claim inputs are incomplete or use an unsupported calculation version.")
        activity_aliases = {
            ActivityCategory.EXERCISE_LEISURE: {"outdoor_exertion", "outdoor_walk_run_exercise"},
            ActivityCategory.COMMUTE: {"commute", "vehicle_use", "personal_transport"},
            ActivityCategory.WORK_STUDY: {"work_study"},
            ActivityCategory.SLEEP: {"sleep"},
            ActivityCategory.HOME_ROUTINE: {"home_routine"},
            ActivityCategory.ESSENTIAL_ERRANDS: {"essential_errands"},
        }
        for activity in alternative.schedule.intervals:
            for rule in rules:
                if rule.activity not in activity_aliases.get(activity.activity_category, set()):
                    continue
                aqi = request.planning_data.national_aqi
                context = PolicyContext(
                    jurisdiction=request.jurisdiction, entity=request.entity,
                    activity=rule.activity, today=date.fromisoformat(alternative.schedule.date),
                    aqi_category=aqi.category if aqi and aqi.status.value == "complete" else None,
                    is_fixed=activity.is_fixed,
                    is_essential=activity.is_fixed and activity.activity_category in {
                        ActivityCategory.COMMUTE, ActivityCategory.WORK_STUDY,
                    },
                )
                decision = evaluate_policy(rule, context)
                outdoor_exertion = (
                    activity.environment is EnvironmentType.OUTDOOR
                    and activity.activity_category is ActivityCategory.EXERCISE_LEISURE
                )
                if (decision.applies and (
                    decision.constraint == "legal_restriction" and not activity.is_fixed
                    or decision.constraint == "avoid_discretionary_exertion" and outdoor_exertion
                )):
                    _add_issue(issues, ValidationIssueCode.POLICY_CONSTRAINT_VIOLATION,
                               "A recommendation conflicts with an applicable verified outdoor-exertion constraint.")
        for action_id in alternative.action_ids:
            if action_id == "act_in_001" and (
                request.profile.has_combustion_cooking or request.profile.has_combustion_heating
                or request.profile.smoking_in_home or request.profile.incense_or_coils_used
            ):
                _add_issue(issues, ValidationIssueCode.SAFETY_CONSTRAINT_VIOLATION,
                           "An indoor action conflicts with the confirmed combustion/source safety state.")
            if action_id == "act_in_005" and not request.profile.has_indoor_purifier:
                _add_issue(issues, ValidationIssueCode.SAFETY_CONSTRAINT_VIOLATION,
                           "A purifier action lacks its confirmed equipment precondition.")


def _validate_claims(artifacts: PlanArtifacts, request: OptimizerRequest,
                     registry: ClaimRegistry, source_registry: dict,
                     issues: list[ValidationIssue]) -> None:
    alternatives = {alternative.candidate_id: alternative
                    for alternative in artifacts.optimizer_result.alternatives}
    seen: set[str] = set()
    for claim in artifacts.claims:
        if claim.claim_id in seen:
            _add_issue(issues, ValidationIssueCode.CLAIM_TAMPERED,
                       "The response contains duplicate claim IDs.")
            continue
        seen.add(claim.claim_id)
        if not registry.matches(claim):
            code = ValidationIssueCode.CLAIM_TAMPERED if registry.contains_id(claim.claim_id) else ValidationIssueCode.CLAIM_ID_UNKNOWN
            _add_issue(issues, code, "The claim is not an unchanged backend-issued registry entry.")
        try:
            NumericalClaim.model_validate(claim.model_dump())
        except ValidationError:
            _add_issue(issues, ValidationIssueCode.CLAIM_UNIT_INVALID,
                       "A claim has an unsupported unit, missing provenance, or malformed schema.")
        if claim.unit is not _EXPECTED_UNITS[claim.metric]:
            _add_issue(issues, ValidationIssueCode.CLAIM_UNIT_INVALID,
                       "Claim metric and unit do not match.")
        if claim.calculation_version != CALCULATION_VERSION:
            _add_issue(issues, ValidationIssueCode.CLAIM_METHOD_INVALID,
                       "The claim uses an unsupported exposure calculation version.")
        alternative = alternatives.get(claim.proposed_id)
        if alternative is None:
            _add_issue(issues, ValidationIssueCode.CLAIM_VALUE_MISMATCH,
                       "Claim proposed ID does not identify an optimizer alternative.")
        else:
            expected = _expected_claim_values(alternative).get(claim.metric)
            if expected is None or claim.value is None or abs(expected - claim.value) > 1e-10:
                _add_issue(issues, ValidationIssueCode.CLAIM_VALUE_MISMATCH,
                           "Claim value does not match the deterministic tool output.")
            if claim.baseline_id != request.profile.baseline_schedule.timeline_id:
                _add_issue(issues, ValidationIssueCode.CLAIM_VALUE_MISMATCH,
                           "Claim baseline ID does not match the confirmed profile.")
        if claim.retrieval_timestamp != request.planning_data.retrieval_timestamp:
            _add_issue(issues, ValidationIssueCode.CLAIM_TIMESTAMP_INVALID,
                       "Claim retrieval timestamp does not match provider input metadata.")
        if claim.calculated_at != request.as_of or any(
            timestamp.tzinfo is None or timestamp.utcoffset() is None for timestamp in claim.source_timestamps
        ):
            _add_issue(issues, ValidationIssueCode.CLAIM_TIMESTAMP_INVALID,
                       "Claim calculation/source timestamps are invalid or inconsistent.")
        if not claim.source_ids or any(not _source_is_valid(
            source_id, source_registry, claim.is_fixture, request.as_of,
        ) for source_id in claim.source_ids):
            _add_issue(issues, ValidationIssueCode.CLAIM_PROVENANCE_INVALID,
                       "Claim source IDs are missing, unregistered, expired, or unverified.")
        if alternative is not None:
            supporting_profiles = _expected_receipt_inputs(request, alternative)
            expected_source_ids = sorted(set(
                alternative.claim_inputs.baseline.source_ids
                + alternative.claim_inputs.proposed.source_ids
            ))
            expected_provenance = set(profile.provenance for profile in supporting_profiles)
            expected_periods = sorted(set(profile.temporal_support_minutes for profile in supporting_profiles))
            expected_timestamps = sorted({timestamp for profile in supporting_profiles
                                          for timestamp in (profile.support_start, profile.support_end)
                                          if timestamp is not None})
            if (claim.source_ids != expected_source_ids
                    or set(claim.provenance) != expected_provenance
                    or claim.averaging_periods_minutes != expected_periods
                    or claim.source_timestamps != expected_timestamps):
                _add_issue(issues, ValidationIssueCode.CLAIM_PROVENANCE_INVALID,
                           "Claim provenance, timestamps, or averaging periods do not match its source inputs.")
        if artifacts.optimizer_result.freshness_state != "fresh" or artifacts.optimizer_result.data_quality_status != "valid":
            _add_issue(issues, ValidationIssueCode.DATA_QUALITY_INVALID,
                       "Claim source data did not pass freshness and quality gates.")
        try:
            optimizer_configuration = load_json_object(OPTIMIZER_CONFIG_PATH)
            max_age = int(optimizer_configuration["maximum_retrieval_age_minutes"])
            age = request.as_of - claim.retrieval_timestamp
            if age < timedelta(0) or age > timedelta(minutes=max_age):
                _add_issue(issues, ValidationIssueCode.DATA_FRESHNESS_INVALID,
                           "Claim source data exceeds the existing optimizer freshness limit.")
        except (OSError, KeyError, ValueError, json.JSONDecodeError):
            _add_issue(issues, ValidationIssueCode.DATA_FRESHNESS_INVALID,
                       "The versioned data freshness configuration is unavailable.")


def _validate_receipts(artifacts: PlanArtifacts, request: OptimizerRequest,
                       source_registry: dict, policy_registry: dict,
                       issues: list[ValidationIssue]) -> None:
    alternatives = {alternative.candidate_id: alternative
                    for alternative in artifacts.optimizer_result.alternatives}
    alternative_ids = set(alternatives)
    claims_by_candidate: dict[str, set[str]] = {}
    for claim in artifacts.claims:
        claims_by_candidate.setdefault(claim.proposed_id, set()).add(claim.claim_id)
    for receipt in artifacts.receipts:
        if receipt.recommendation_id not in alternative_ids:
            _add_issue(issues, ValidationIssueCode.RESPONSE_SCHEMA_INVALID,
                       "A receipt does not reference an optimizer alternative.")
        else:
            alternative = alternatives[receipt.recommendation_id]
            expected_selected = alternative.action_ids[0] if alternative.action_ids else None
            if receipt.action_ids != alternative.action_ids or receipt.selected_action_id != expected_selected:
                _add_issue(issues, ValidationIssueCode.ACTION_ID_UNKNOWN,
                           "Receipt action selection does not match the deterministic recommendation.")
            expected_inputs = [item.model_dump(mode="json")
                               for item in _expected_receipt_inputs(request, alternative)]
            actual_inputs = [item.model_dump(mode="json") for item in receipt.relevant_inputs]
            if actual_inputs != expected_inputs:
                _add_issue(issues, ValidationIssueCode.CLAIM_PROVENANCE_INVALID,
                           "Receipt concentration inputs do not match the provider data used by the optimizer.")
            if receipt.reason != (alternative.reasons[0] if alternative.reasons else
                                  "Selected by deterministic optimization after hard-constraint checks."):
                _add_issue(issues, ValidationIssueCode.RESPONSE_SCHEMA_INVALID,
                           "Receipt reason does not match the deterministic optimizer output.")
            expected_policy_refs = _expected_policy_references(request, alternative, policy_registry)
            if receipt.policy_references != expected_policy_refs:
                _add_issue(issues, ValidationIssueCode.POLICY_STATUS_INVALID,
                           "Receipt policy references do not match the canonical applicability checks.")
            source_reference_ids = [source.source_id for source in receipt.sources]
            if (len(source_reference_ids) != len(set(source_reference_ids))
                    or set(source_reference_ids) != set(receipt.evidence_ids)):
                _add_issue(issues, ValidationIssueCode.SOURCE_STATUS_INVALID,
                           "Receipt source references do not completely and uniquely cover its evidence IDs.")
            expected_reason = (alternative.reasons[0] if alternative.reasons else
                               "Selected by deterministic optimization after hard-constraint checks.")
            expected_limitation = (_FIXTURE_RECEIPT_LIMITATION if alternative.is_fixture
                                   else _LIVE_RECEIPT_LIMITATION)
            if (receipt.evidence_ids != sorted(set(alternative.evidence_ids))
                    or receipt.assumptions != alternative.assumptions
                    or receipt.limitations != [*_COMMON_RECEIPT_LIMITATIONS, expected_limitation]
                    or receipt.reason != expected_reason):
                _add_issue(issues, ValidationIssueCode.RESPONSE_SCHEMA_INVALID,
                           "Receipt reasoning, assumptions, limitations, or evidence differ from optimizer output.")
            if (receipt.source_registry_version != artifacts.optimizer_result.source_registry_version
                    or receipt.policy_registry_version != artifacts.optimizer_result.policy_registry_version):
                _add_issue(issues, ValidationIssueCode.SOURCE_STATUS_INVALID,
                           "Receipt registry versions do not match the optimizer tool output.")
        if set(receipt.impact_claim_ids) != claims_by_candidate.get(receipt.recommendation_id, set()):
            _add_issue(issues, ValidationIssueCode.CLAIM_ID_UNKNOWN,
                       "A receipt impact-claim reference does not match the server claim registry.")
        if not receipt.relevant_inputs:
            _add_issue(issues, ValidationIssueCode.CLAIM_PROVENANCE_INVALID,
                       "A receipt lacks the observed/forecast inputs used by its recommendation.")


def _prose_has_unsupported_number(text: str, allowlist: list[str]) -> bool:
    without_claim_refs = _CLAIM_PLACEHOLDER_PATTERN.sub("", text)
    technical_tokens = "|".join(re.escape(token) for token in allowlist)
    token_pattern = re.compile(
        rf"(?<![A-Za-z0-9])(?:{technical_tokens})(?![A-Za-z0-9])",
        flags=re.IGNORECASE,
    ) if technical_tokens else None
    without_technical_tokens = (token_pattern.sub("", without_claim_refs)
                                if token_pattern else without_claim_refs)
    return _NUMBER_PATTERN.search(without_technical_tokens) is not None


def _validate_optimizer_context(artifacts: PlanArtifacts, request: OptimizerRequest,
                                issues: list[ValidationIssue]) -> None:
    result = artifacts.optimizer_result
    data = request.planning_data
    if (result.provider != data.provider or result.source_identity != data.source_identity
            or result.locality_id != data.locality_id or result.spatial_resolution != data.spatial_resolution
            or result.temporal_resolution_minutes != data.temporal_resolution_minutes
            or result.provider_retrieval_timestamp != data.retrieval_timestamp
            or result.freshness_state != data.freshness_state
            or result.data_quality_status != data.data_quality_status
            or result.is_fixture != data.is_fixture):
        _add_issue(issues, ValidationIssueCode.CLAIM_PROVENANCE_INVALID,
                   "Optimizer output does not match the supplied provider provenance context.")
    if any(alternative.is_fixture != result.is_fixture for alternative in result.alternatives):
        _add_issue(issues, ValidationIssueCode.SOURCE_STATUS_INVALID,
                   "Fixture/live status differs between the tool result and one or more recommendations.")
    if result.aqi_methodology_version != (
        data.national_aqi.methodology_version if data.national_aqi else None
    ):
        _add_issue(issues, ValidationIssueCode.POLICY_STATUS_INVALID,
                   "Optimizer AQI methodology version does not match its supplied interpretation input.")
    try:
        expected_config = load_json_object(OPTIMIZER_CONFIG_PATH)
        if result.optimizer_config_version != expected_config.get("config_version"):
            _add_issue(issues, ValidationIssueCode.DATA_QUALITY_INVALID,
                       "Optimizer output uses an unknown or stale scoring configuration version.")
    except (OSError, KeyError, ValueError, json.JSONDecodeError):
        _add_issue(issues, ValidationIssueCode.DATA_QUALITY_INVALID,
                   "Versioned optimizer configuration is unavailable for validation.")


def _validate_schedule_feasibility(baseline, proposed, issues: list[ValidationIssue]) -> None:
    """Independently verify activity identity, duration, and confirmed move windows."""
    if proposed.date != baseline.date or proposed.timezone != baseline.timezone:
        _add_issue(issues, ValidationIssueCode.SCHEDULE_FEASIBILITY_INVALID,
                   "Baseline and proposed schedules must use the same local date and timezone.")
    baseline_by_id = {item.interval_id: item for item in baseline.intervals}
    proposed_by_id = {item.interval_id: item for item in proposed.intervals}
    if baseline_by_id.keys() != proposed_by_id.keys():
        _add_issue(issues, ValidationIssueCode.SCHEDULE_FEASIBILITY_INVALID,
                   "A proposed schedule must preserve every baseline activity identity.")
        return

    for interval_id, original in baseline_by_id.items():
        candidate = proposed_by_id[interval_id]
        if (original.environment != candidate.environment
                or original.activity_category != candidate.activity_category
                or original.is_fixed != candidate.is_fixed):
            _add_issue(issues, ValidationIssueCode.SCHEDULE_FEASIBILITY_INVALID,
                       "A proposed schedule cannot change an activity's confirmed category or environment.")
            continue
        if (original.start_minute, original.end_minute) == (candidate.start_minute, candidate.end_minute):
            continue
        if original.is_fixed:
            # The dedicated fixed-commitment validator reports this invariant.
            continue
        if original.duration_minutes != candidate.duration_minutes:
            _add_issue(issues, ValidationIssueCode.SCHEDULE_FEASIBILITY_INVALID,
                       "A proposed move must preserve the activity's confirmed duration.")
            continue
        window = original.feasible_window
        if (window is None or candidate.start_minute < window.start_minute
                or candidate.end_minute > window.end_minute):
            _add_issue(issues, ValidationIssueCode.SCHEDULE_FEASIBILITY_INVALID,
                       "A proposed activity move falls outside its adult-confirmed feasible window.")


def validate_and_render(
    artifacts: PlanArtifacts,
    request: OptimizerRequest,
    registry: ClaimRegistry,
    *,
    draft: PlannerDraft | dict[str, Any] | None = None,
) -> ValidatedPlanPresentation:
    """Recheck tool output, registries, policy, schedule, claims, and model prose."""
    issues: list[ValidationIssue] = []
    try:
        artifacts = PlanArtifacts.model_validate(artifacts.model_dump())
    except ValidationError:
        issue = ValidationIssue(
            code=ValidationIssueCode.RESPONSE_SCHEMA_INVALID,
            message="Plan response does not match the strict backend response schema.",
        )
        logger.warning("Plan response rejected (validator_codes=%s)", issue.code.value)
        return ValidatedPlanPresentation(
            text=_FALLBACK_TEXT, validation_status=ClaimValidationStatus.REJECTED,
            issues=[issue], display_claims=[], receipts=[], fallback_used=True,
        )
    if draft is not None:
        try:
            draft = PlannerDraft.model_validate(draft)
        except ValidationError:
            issue = ValidationIssue(
                code=ValidationIssueCode.RESPONSE_SCHEMA_INVALID,
                message="Generated response does not match the strict prose/reference schema.",
            )
            logger.warning("Plan response rejected (validator_codes=%s)", issue.code.value)
            return ValidatedPlanPresentation(
                text=_FALLBACK_TEXT, validation_status=ClaimValidationStatus.REJECTED,
                issues=[issue], display_claims=[], receipts=[], fallback_used=True,
            )
    try:
        source_registry = load_json_object(SOURCE_REGISTRY_PATH)
        action_library = load_json_object(ACTION_LIBRARY_PATH)
        policy_registry = load_json_object(POLICY_REGISTRY_PATH)
        claim_config = load_json_object(CLAIMS_CONFIG_PATH)
    except (OSError, ValueError):
        source_registry, action_library, policy_registry = {}, {}, {}
        claim_config = {}
        _add_issue(issues, ValidationIssueCode.RESPONSE_SCHEMA_INVALID,
                   "Required versioned evidence/configuration registry is unavailable.")

    if artifacts.optimizer_result.status is not OptimizerResultStatus.RANKED:
        abstention = artifacts.abstention or evaluate_abstention(
            build_abstention_context(request, artifacts.optimizer_result),
        )
        logger.info("Plan abstained (reason_codes=%s)", ",".join(code.value for code in abstention.reason_codes))
        return ValidatedPlanPresentation(
            text=_ABSTENTION_TEXT, validation_status=ClaimValidationStatus.ABSTAINED,
            issues=[], display_claims=[], receipts=[], fallback_used=True,
        )

    if (artifacts.optimizer_result.source_registry_version != source_registry.get("registry_version")
            or artifacts.optimizer_result.policy_registry_version != policy_registry.get("registry_version")
            or artifacts.optimizer_result.action_library_version != action_library.get("library_version")):
        _add_issue(issues, ValidationIssueCode.SOURCE_STATUS_INVALID,
                   "Tool output registry versions do not match current canonical registries.")
    try:
        _validate_registry_refs(artifacts, request, source_registry, action_library, policy_registry, issues)
        _validate_optimizer_context(artifacts, request, issues)
        _validate_safety_and_policy(artifacts, request, policy_registry, issues)
        _validate_claims(artifacts, request, registry, source_registry, issues)
        _validate_receipts(artifacts, request, source_registry, policy_registry, issues)
    except Exception as exc:
        logger.error("Plan validator failed closed (error_type=%s)", type(exc).__name__)
        issue = ValidationIssue(
            code=ValidationIssueCode.VALIDATOR_INTERNAL_ERROR,
            message="An internal validation check failed; generated output was withheld.",
        )
        return ValidatedPlanPresentation(
            text=_FALLBACK_TEXT, validation_status=ClaimValidationStatus.REJECTED,
            issues=[issue], display_claims=[], receipts=[], fallback_used=True,
        )

    draft_actions: set[str] = set()
    if draft is not None:
        for action_id in draft.action_ids:
            if not any(action_id in receipt.action_ids for receipt in artifacts.receipts):
                _add_issue(issues, ValidationIssueCode.DRAFT_ACTION_MISMATCH,
                           "Generated prose references an action outside the validated recommendations.")
            if action_id not in {row.get("id") for row in action_library.get("actions", [])}:
                _add_issue(issues, ValidationIssueCode.ACTION_ID_UNKNOWN,
                           "Generated prose references an unknown Action Library ID.")
            draft_actions.add(action_id)
        available_ids = {claim.claim_id for claim in artifacts.claims}
        for claim_id in draft.claim_references:
            if claim_id not in available_ids:
                _add_issue(issues, ValidationIssueCode.CLAIM_ID_UNKNOWN,
                           "Generated prose references a claim that does not exist in the backend registry.")
        text_references = set(_CLAIM_PLACEHOLDER_PATTERN.findall(draft.text))
        if text_references - set(draft.claim_references):
            _add_issue(issues, ValidationIssueCode.CLAIM_ID_UNKNOWN,
                       "Generated prose contains an undeclared numerical claim reference.")
        if _prose_has_unsupported_number(draft.text, claim_config.get("prose_number_allowlist", [])):
            _add_issue(issues, ValidationIssueCode.PROSE_UNSUPPORTED_NUMBER,
                       "Generated prose contains a number that must come from a validated backend claim.")

    fixture_only = artifacts.optimizer_result.is_fixture or any(claim.is_fixture for claim in artifacts.claims)
    if fixture_only and not issues:
        for claim in artifacts.claims:
            if not registry.matches(claim):
                _add_issue(issues, ValidationIssueCode.CLAIM_TAMPERED,
                           "A fixture claim is not an unchanged backend-issued registry entry.")

    if issues:
        logger.warning("Plan response rejected (validator_codes=%s)",
                       ",".join(sorted({issue.code.value for issue in issues})))
        return ValidatedPlanPresentation(
            text=_FALLBACK_TEXT, validation_status=ClaimValidationStatus.REJECTED,
            issues=issues, display_claims=[], receipts=[], fallback_used=True,
        )
    if fixture_only:
        logger.info("Fixture plan withheld from display (validation_status=fixture_only)")
        return ValidatedPlanPresentation(
            text=_FALLBACK_TEXT, validation_status=ClaimValidationStatus.FIXTURE_ONLY,
            issues=[], display_claims=[], receipts=[], fallback_used=True,
        )

    validated_claims = [claim.model_copy(update={"validation_status": ClaimValidationStatus.VALIDATED})
                        for claim in artifacts.claims]
    validated_receipts = [receipt.model_copy(update={"validation_status": ClaimValidationStatus.VALIDATED})
                          for receipt in artifacts.receipts]
    text = draft.text if draft else "The plan passed deterministic checks. See its validated evidence receipt."
    return ValidatedPlanPresentation(
        text=text, validation_status=ClaimValidationStatus.VALIDATED,
        issues=[], display_claims=validated_claims, receipts=validated_receipts,
        fallback_used=draft is None,
    )
