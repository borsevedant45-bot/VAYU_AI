"""Server-side claim issuance, independent checks, receipts, and safe fallback."""

from __future__ import annotations

import logging
from datetime import date

from backend.app.schemas.claims import (
    ClaimMetric,
    ClaimUnit,
    ClaimValidationStatus,
    EvidenceReceipt,
    NumericalClaim,
    PlanArtifacts,
    PolicyReference,
    ReceiptInput,
    ReceiptSource,
)
from backend.app.schemas.exposure import ExposureStatus
from backend.app.schemas.optimizer import OptimizerRequest, OptimizerResult, OptimizerResultStatus
from backend.app.schemas.policy import PolicyContext
from backend.app.schemas.timeline import ActivityCategory, EnvironmentType
from backend.app.services.exposure import CALCULATION_VERSION
from backend.app.services.optimizer import optimize_routine
from backend.app.services.policy import evaluate_policy, policy_rules_from_registry
from backend.app.services.abstention import build_abstention_context, evaluate_abstention
from backend.app.services.claim_registry import (
    ClaimRegistry,
    claim_registry,
    receipt_id_for,
)
from backend.app.services.claim_resources import (
    POLICY_REGISTRY_PATH,
    SOURCE_REGISTRY_PATH,
    load_json_object,
)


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
logger = logging.getLogger("vayu.claims")


def _dedupe(values):
    return list(dict.fromkeys(values))


def _input_profiles(request: OptimizerRequest, alternative) -> list[ReceiptInput]:
    environments = {
        interval.environment for interval in request.profile.baseline_schedule.intervals
    } | {interval.environment for interval in alternative.schedule.intervals}
    slots = {slot.start_minute: slot for slot in request.planning_data.slots}
    result: list[ReceiptInput] = []
    for start_minute in range(0, 1440, request.planning_data.temporal_resolution_minutes):
        slot = slots.get(start_minute)
        if slot is None:
            continue
        for environment in sorted(environments, key=lambda item: item.value):
            profile = slot.concentrations.get(environment)
            if profile is None:
                continue
            result.append(ReceiptInput(
                start_minute=start_minute, environment=environment.value,
                pollutant=profile.pollutant, low=profile.low, central=profile.central,
                high=profile.high, unit=profile.unit, provenance=profile.provenance,
                source_ids=profile.source_ids, support_start=profile.support_start,
                support_end=profile.support_end,
                temporal_support_minutes=profile.temporal_support_minutes,
            ))
    return result


def _source_references(evidence_ids: list[str], source_registry: dict, fixture: bool) -> list[ReceiptSource]:
    rows = {row.get("source_id"): row for row in source_registry.get("sources", []) if isinstance(row, dict)}
    version = str(source_registry.get("registry_version", "unknown"))
    sources: list[ReceiptSource] = []
    for source_id in sorted(set(evidence_ids)):
        if source_id.startswith("fixture:"):
            if fixture:
                sources.append(ReceiptSource(
                    source_id=source_id, title="Provenance-labelled test fixture",
                    publisher="Test fixture", source_status="fixture-only",
                    source_version="fixture-only",
                ))
            continue
        if source_id.startswith("adult-confirmed:"):
            sources.append(ReceiptSource(
                source_id=source_id, title="Adult-confirmed input", publisher="Household profile",
                source_status="user-reported", source_version="adult-confirmation",
            ))
            continue
        row = rows.get(source_id)
        if not row:
            continue
        status = row.get("review_status")
        if status not in {"source-checked", "expert-reviewed"}:
            continue
        sources.append(ReceiptSource(
            source_id=source_id, title=str(row.get("title", "")),
            publisher=str(row.get("publisher", "")), source_status=status,
            publication_date=row.get("publication_date"),
            access_review_date=row.get("access_review_date"),
            expires_on=row.get("expiry_date"), source_version=version,
        ))
    return sources


def _policy_references(request: OptimizerRequest, alternative, policy_registry: dict) -> list[PolicyReference]:
    rules = policy_rules_from_registry(policy_registry)
    aliases = {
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
    for activity in alternative.schedule.intervals:
        for rule in rules:
            if rule.activity not in aliases.get(activity.activity_category, set()):
                continue
            decision = evaluate_policy(rule, PolicyContext(
                jurisdiction=request.jurisdiction, entity=request.entity,
                activity=rule.activity, today=date.fromisoformat(alternative.schedule.date),
                aqi_category=category, is_fixed=activity.is_fixed,
                is_essential=activity.is_fixed and activity.activity_category in {
                    ActivityCategory.COMMUTE, ActivityCategory.WORK_STUDY,
                },
            ))
            references[rule.policy_id] = PolicyReference(
                policy_id=rule.policy_id, source_id=rule.source_id,
                verification_status="official_source_checked",
                decision="applies" if decision.applies else "not_applicable",
                reason=decision.reason,
            )
    return [references[key] for key in sorted(references)]


def _metric_values(alternative) -> list[tuple[ClaimMetric, float]]:
    comparison = alternative.claim_inputs
    values: list[tuple[ClaimMetric, float]] = []
    metrics = (
        (ClaimMetric.TRIP_REDUCTION_LOW, comparison.trip_reduction.low_percent),
        (ClaimMetric.TRIP_REDUCTION_CENTRAL, comparison.trip_reduction.central_percent),
        (ClaimMetric.TRIP_REDUCTION_HIGH, comparison.trip_reduction.high_percent),
        (ClaimMetric.DAILY_REDUCTION_LOW, comparison.full_day_reduction.low_percent),
        (ClaimMetric.DAILY_REDUCTION_CENTRAL, comparison.full_day_reduction.central_percent),
        (ClaimMetric.DAILY_REDUCTION_HIGH, comparison.full_day_reduction.high_percent),
        (ClaimMetric.BASELINE_TOTAL_LOW, comparison.baseline.low_total),
        (ClaimMetric.BASELINE_TOTAL_CENTRAL, comparison.baseline.central_total),
        (ClaimMetric.BASELINE_TOTAL_HIGH, comparison.baseline.high_total),
        (ClaimMetric.PROPOSED_TOTAL_LOW, comparison.proposed.low_total),
        (ClaimMetric.PROPOSED_TOTAL_CENTRAL, comparison.proposed.central_total),
        (ClaimMetric.PROPOSED_TOTAL_HIGH, comparison.proposed.high_total),
        (ClaimMetric.AVOIDED_VEHICLE_KM, alternative.transport.avoided_vehicle_km),
        (ClaimMetric.CO2E_KG, alternative.transport.co2e_kg),
    )
    return [(metric, value) for metric, value in metrics if value is not None]


def _receipt_limitations(is_fixture: bool) -> list[str]:
    return [
        "Concentration-time proxy is not inhaled dose, personal dose, or a health-risk score.",
        "Low/central/high scenario estimates are not calibrated confidence intervals.",
        "Fixture inputs are test-only and must never be presented as live data."
        if is_fixture else
        "Claims use only the provider source, time resolution, and provenance listed in this receipt.",
    ]


def _claims_for_alternative(request: OptimizerRequest, alternative, registry: ClaimRegistry) -> list[NumericalClaim]:
    comparison = alternative.claim_inputs
    if comparison.status is not ExposureStatus.COMPLETE:
        return []
    profiles = _input_profiles(request, alternative)
    source_ids = sorted(set(comparison.baseline.source_ids + comparison.proposed.source_ids))
    provenance = _dedupe([profile.provenance for profile in profiles])
    timestamps = sorted({timestamp for profile in profiles
                         for timestamp in (profile.support_start, profile.support_end) if timestamp is not None})
    periods = sorted({profile.temporal_support_minutes for profile in profiles})
    assumptions = sorted(set(comparison.baseline.assumption_ids + comparison.proposed.assumption_ids
                             + [assumption for profile in request.planning_data.slots
                                for concentration in profile.concentrations.values()
                                for assumption in [concentration.assumption_id] if assumption]))
    claims: list[NumericalClaim] = []
    for metric, value in _metric_values(alternative):
        base = NumericalClaim(
            claim_id="clm_" + "0" * 24,
            metric=metric, value=value, unit=_EXPECTED_UNITS[metric],
            calculation_method="Σ(Cᵢ × interval-hours) with matched baseline/proposed intervals",
            calculation_version=comparison.calculation_version,
            baseline_id=request.profile.baseline_schedule.timeline_id,
            proposed_id=alternative.candidate_id,
            source_ids=source_ids, provenance=provenance,
            source_timestamps=timestamps,
            retrieval_timestamp=request.planning_data.retrieval_timestamp,
            calculated_at=request.as_of, averaging_periods_minutes=periods,
            assumption_ids=assumptions, status="available",
            validation_status=(ClaimValidationStatus.FIXTURE_ONLY if alternative.is_fixture
                               else ClaimValidationStatus.PENDING),
            is_fixture=alternative.is_fixture,
        )
        claims.append(registry.register_issued(base))
    return claims


def _receipt_for_alternative(
    request: OptimizerRequest,
    result: OptimizerResult,
    alternative,
    claims: list[NumericalClaim],
    source_registry: dict,
    policy_registry: dict,
) -> EvidenceReceipt:
    evidence_ids = sorted(set(alternative.evidence_ids))
    sources = _source_references(evidence_ids, source_registry, alternative.is_fixture)
    selected_action = alternative.action_ids[0] if alternative.action_ids else None
    reason = (alternative.reasons[0] if alternative.reasons else
              "Selected by deterministic optimization after hard-constraint checks.")
    receipt_core = {
        "recommendation_id": alternative.candidate_id,
        "action_ids": alternative.action_ids,
        "selected_action_id": selected_action,
        "reason": reason,
        "provider": result.provider,
        "source_identity": result.source_identity,
        "locality_id": result.locality_id,
        "spatial_resolution": result.spatial_resolution,
        "temporal_resolution_minutes": result.temporal_resolution_minutes,
        "retrieved_at": result.provider_retrieval_timestamp,
        "freshness_state": result.freshness_state,
        "data_quality_status": result.data_quality_status,
        "evidence_ids": evidence_ids,
        "sources": [source.model_dump(mode="json") for source in sources],
        "source_registry_version": result.source_registry_version,
        "policy_registry_version": result.policy_registry_version,
        "relevant_inputs": [item.model_dump(mode="json") for item in _input_profiles(request, alternative)],
        "policy_references": [item.model_dump(mode="json")
                              for item in _policy_references(request, alternative, policy_registry)],
        "impact_claim_ids": [claim.claim_id for claim in claims],
        "assumptions": alternative.assumptions,
        "limitations": _receipt_limitations(alternative.is_fixture),
        "validation_status": (ClaimValidationStatus.FIXTURE_ONLY.value if alternative.is_fixture
                              else ClaimValidationStatus.PENDING.value),
    }
    return EvidenceReceipt(receipt_id=receipt_id_for(receipt_core), **receipt_core)


def issue_plan_artifacts(
    request: OptimizerRequest,
    *,
    registry: ClaimRegistry | None = None,
) -> PlanArtifacts:
    """Run the deterministic tool and issue claims only from its own output."""
    registry = registry or claim_registry
    result = optimize_routine(request)
    if result.status is not OptimizerResultStatus.RANKED:
        return PlanArtifacts(optimizer_result=result, abstention=evaluate_abstention(
            build_abstention_context(request, result),
        ))
    try:
        source_registry = load_json_object(SOURCE_REGISTRY_PATH)
        policy_registry = load_json_object(POLICY_REGISTRY_PATH)
    except (OSError, ValueError):
        unavailable = result.model_copy(update={
            "status": OptimizerResultStatus.UNAVAILABLE,
            "reason": "Evidence registries are unavailable; no claims were issued.",
            "alternatives": [], "reasons": ["Evidence registries are unavailable; no claims were issued."],
        })
        return PlanArtifacts(optimizer_result=unavailable, abstention=evaluate_abstention(
            build_abstention_context(request, unavailable),
        ))
    claims: list[NumericalClaim] = []
    receipts: list[EvidenceReceipt] = []
    for alternative in result.alternatives:
        candidate_claims = _claims_for_alternative(request, alternative, registry)
        claims.extend(candidate_claims)
        receipts.append(_receipt_for_alternative(
            request, result, alternative, candidate_claims, source_registry, policy_registry,
        ))
    return PlanArtifacts(optimizer_result=result, claims=claims, receipts=receipts)
