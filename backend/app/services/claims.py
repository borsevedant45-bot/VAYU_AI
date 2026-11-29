"""Server-side claim issuance, independent checks, receipts, and safe fallback."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
from collections import OrderedDict
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from backend.app.schemas.claims import (
    AbstentionContext,
    AbstentionReasonCode,
    AbstentionRecord,
    ClaimMetric,
    ClaimUnit,
    ClaimValidationStatus,
    EvidenceReceipt,
    NumericalClaim,
    PlanArtifacts,
    PlannerDraft,
    PolicyReference,
    ReceiptInput,
    ReceiptSource,
    ValidatedPlanPresentation,
    ValidationIssue,
    ValidationIssueCode,
)
from backend.app.schemas.exposure import ExposureProvenance, ExposureStatus
from backend.app.schemas.optimizer import OptimizerRequest, OptimizerResult, OptimizerResultStatus
from backend.app.schemas.policy import PolicyContext
from backend.app.schemas.timeline import ActivityCategory, EnvironmentType
from backend.app.services.exposure import CALCULATION_VERSION
from backend.app.services.optimizer import optimize_routine
from backend.app.services.policy import evaluate_policy, policy_rules_from_registry
from backend.app.services.timeline import validate_proposed_schedule_preserves_fixed


_ROOT = Path(__file__).resolve().parents[3]
_CLAIMS_CONFIG_PATH = _ROOT / "data" / "claims_config.json"
_OPTIMIZER_CONFIG_PATH = _ROOT / "data" / "optimizer_config.json"
_SOURCE_REGISTRY_PATH = _ROOT / "data" / "source_registry.json"
_ACTION_LIBRARY_PATH = _ROOT / "data" / "action_library.json"
_POLICY_REGISTRY_PATH = _ROOT / "data" / "policy_registry.json"
_FALLBACK_TEXT = "We couldn't validate the generated explanation. Review the plan status and evidence receipt."
_ABSTENTION_TEXT = "No safe or feasible alternative can be established from current inputs."
_NUMBER_PATTERN = re.compile(r"\d")
_CLAIM_PLACEHOLDER_PATTERN = re.compile(r"\{\{claim:([a-zA-Z0-9_-]+)\}\}")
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
_REASON_TEXT = {
    AbstentionReasonCode.STATION_UNAVAILABLE: "No verified monitoring station is available for this request.",
    AbstentionReasonCode.OBSERVATION_UNAVAILABLE: "A required current observation is unavailable.",
    AbstentionReasonCode.STALE_OBSERVATION: "A required observation is outside its supported freshness state.",
    AbstentionReasonCode.FORECAST_MISSING: "A validated forecast is required for this future comparison but is unavailable.",
    AbstentionReasonCode.FORECAST_STALE: "The forecast is not in a fresh state.",
    AbstentionReasonCode.INSUFFICIENT_COVERAGE: "The concentration inputs do not cover the complete 24-hour day.",
    AbstentionReasonCode.INDOOR_SCENARIO_UNCERTAIN: "A reviewed, scenario-matched indoor concentration is unavailable.",
    AbstentionReasonCode.INCOMPATIBLE_UNITS: "The supplied concentration units are incompatible with the calculation method.",
    AbstentionReasonCode.INVALID_PROVENANCE: "One or more inputs lack valid source or timestamp provenance.",
    AbstentionReasonCode.INVALID_POLICY_STATUS: "Policy applicability could not be verified from the current registry.",
    AbstentionReasonCode.NATIONAL_AQI_UNAVAILABLE: "A complete verified CPCB National AQI result is unavailable for this activity.",
    AbstentionReasonCode.DATA_QUALITY_FAILURE: "Provider quality or freshness gates did not pass.",
    AbstentionReasonCode.NO_FEASIBLE_ALTERNATIVE: "No safe or feasible alternative survives the hard constraints.",
    AbstentionReasonCode.UNAVAILABLE_RESULT: "The required deterministic calculation is unavailable.",
}

logger = logging.getLogger("vayu.claims")


def _load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must contain a JSON object")
    return value


def _canonical_claim_payload(claim: NumericalClaim | dict[str, Any]) -> bytes:
    payload = claim.model_dump(mode="json") if isinstance(claim, NumericalClaim) else dict(claim)
    payload.pop("claim_id", None)
    payload.pop("validation_status", None)
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _claim_id(payload: bytes) -> str:
    return "clm_" + hashlib.sha256(payload).hexdigest()[:24]


def _receipt_id(payload: dict[str, Any]) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        default=lambda value: value.isoformat() if isinstance(value, (date, datetime)) else str(value),
    ).encode("utf-8")
    return "rcpt_" + hashlib.sha256(encoded).hexdigest()[:24]


class ClaimRegistry:
    """Bounded process-local registry; claims are never accepted for arbitrary writes."""

    def __init__(self, max_entries: int | None = None) -> None:
        configuration = _load_json(_CLAIMS_CONFIG_PATH)
        capacity = (int(configuration["claim_registry_capacity"])
                    if max_entries is None else max_entries)
        if capacity <= 0:
            raise ValueError("claim registry capacity must be positive")
        self._capacity = capacity
        self._entries: OrderedDict[str, tuple[bytes, bool]] = OrderedDict()
        self._lock = threading.RLock()

    def _register_backend_claim(self, claim: NumericalClaim, *, validated: bool = False) -> None:
        with self._lock:
            prior = self._entries.get(claim.claim_id)
            core = _canonical_claim_payload(claim)
            already_validated = prior is not None and prior[0] == core and prior[1]
            self._entries[claim.claim_id] = (core, validated or already_validated)
            self._entries.move_to_end(claim.claim_id)
            while len(self._entries) > self._capacity:
                self._entries.popitem(last=False)

    def matches(self, claim: NumericalClaim) -> bool:
        with self._lock:
            entry = self._entries.get(claim.claim_id)
            if entry is None:
                return False
            self._entries.move_to_end(claim.claim_id)
            return entry[0] == _canonical_claim_payload(claim)

    def contains_id(self, claim_id: str) -> bool:
        with self._lock:
            return claim_id in self._entries

    def get_validated(self, claim_id: str) -> NumericalClaim | None:
        """Lookup only approved claims; fixture, pending, and absent IDs are hidden."""
        with self._lock:
            entry = self._entries.get(claim_id)
            if entry is None or not entry[1]:
                return None
            try:
                claim_data = json.loads(entry[0])
                claim_data["claim_id"] = claim_id
                claim_data["validation_status"] = ClaimValidationStatus.VALIDATED.value
                claim = NumericalClaim.model_validate(claim_data)
            except (json.JSONDecodeError, ValidationError):
                return None
            if claim.is_fixture:
                return None
            return claim


claim_registry = ClaimRegistry()


class ReceiptRegistry:
    """Bounded process-local lookup for receipts returned by validated plans."""

    def __init__(self, max_entries: int | None = None) -> None:
        configuration = _load_json(_CLAIMS_CONFIG_PATH)
        capacity = (int(configuration["claim_registry_capacity"])
                    if max_entries is None else max_entries)
        if capacity <= 0:
            raise ValueError("receipt registry capacity must be positive")
        self._capacity = capacity
        self._entries: OrderedDict[str, EvidenceReceipt] = OrderedDict()
        self._lock = threading.RLock()

    def register_validated(self, receipt: EvidenceReceipt) -> None:
        if receipt.validation_status is not ClaimValidationStatus.VALIDATED:
            raise ValueError("only validated receipts may be registered")
        with self._lock:
            self._entries[receipt.receipt_id] = receipt
            self._entries.move_to_end(receipt.receipt_id)
            while len(self._entries) > self._capacity:
                self._entries.popitem(last=False)

    def get_validated(self, receipt_id: str) -> EvidenceReceipt | None:
        with self._lock:
            receipt = self._entries.get(receipt_id)
            if receipt is None:
                return None
            self._entries.move_to_end(receipt_id)
            return receipt


receipt_registry = ReceiptRegistry()


def _register_claim(claim: NumericalClaim, registry: ClaimRegistry) -> NumericalClaim:
    core = _canonical_claim_payload(claim)
    issued = claim.model_copy(update={"claim_id": _claim_id(core)})
    registry._register_backend_claim(issued)
    return issued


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
        claims.append(_register_claim(base, registry))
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
    return EvidenceReceipt(receipt_id=_receipt_id(receipt_core), **receipt_core)


def _abstention_context(request: OptimizerRequest, result: OptimizerResult) -> AbstentionContext:
    profiles = [profile for slot in request.planning_data.slots for profile in slot.concentrations.values()]
    timeline = request.profile.baseline_schedule
    complete_minutes = 0
    for interval in timeline.intervals:
        covered = True
        for minute in range(interval.start_minute, interval.end_minute, request.planning_data.temporal_resolution_minutes):
            slot = next((item for item in request.planning_data.slots if item.start_minute == minute), None)
            if slot is None or interval.environment not in slot.concentrations:
                covered = False
                break
        if covered:
            complete_minutes += interval.duration_minutes
    zone = timezone(timedelta(hours=5, minutes=30)) if timeline.timezone == "Asia/Kolkata" else timezone.utc
    local_as_of = request.as_of.astimezone(zone)
    local_midnight = datetime.combine(date.fromisoformat(timeline.date), time.min, tzinfo=zone)
    slot_map = {slot.start_minute: slot for slot in request.planning_data.slots}
    future_profiles = []
    for activity in timeline.intervals:
        for minute in range(activity.start_minute, activity.end_minute,
                            request.planning_data.temporal_resolution_minutes):
            if local_midnight + timedelta(minutes=minute) <= local_as_of:
                continue
            slot = slot_map.get(minute)
            future_profiles.append(slot.concentrations.get(activity.environment) if slot else None)
    future_required = bool(future_profiles)
    forecast_state = (
        "stale" if request.planning_data.freshness_state == "stale" else
        "fresh" if future_profiles and all(profile is not None
                                           and profile.provenance is ExposureProvenance.FORECAST
                                           for profile in future_profiles) else
        "missing"
    )
    indoor_required = any(interval.environment is EnvironmentType.INDOOR for interval in timeline.intervals)
    indoor_profiles = [
        slot_map.get(minute).concentrations.get(EnvironmentType.INDOOR)
        if slot_map.get(minute) else None
        for activity in timeline.intervals if activity.environment is EnvironmentType.INDOOR
        for minute in range(activity.start_minute, activity.end_minute,
                            request.planning_data.temporal_resolution_minutes)
    ]
    indoor_supported = bool(indoor_profiles) and all(profile is not None for profile in indoor_profiles) and all(
        not (profile.provenance in {ExposureProvenance.MODELLED, ExposureProvenance.SCENARIO_ASSUMPTION}
             and request.planning_data.is_live)
        for profile in indoor_profiles
    )
    policy_status = "verified" if result.policy_registry_version not in {"unavailable", "unknown"} else "unverified"
    return AbstentionContext(
        station_required=False,
        observation_required=False,
        future_comparison=future_required,
        forecast_status=forecast_state if future_required else "not_required",
        coverage_minutes=complete_minutes,
        indoor_scenario_required=indoor_required,
        indoor_scenario_status=("available" if indoor_supported else "uncertain")
        if indoor_required else "not_required",
        unit_status="incompatible" if any(profile.unit not in {"µg/m³", "mg/m³"} for profile in profiles)
        else "compatible",
        provenance_status="invalid" if any(not profile.source_ids for profile in profiles) else "valid",
        policy_required=True, policy_status=policy_status,
        data_quality_status=("valid" if result.data_quality_status == "valid"
                             and result.freshness_state == "fresh" else "stale"),
        optimizer_status=result.status.value,
    )


def evaluate_abstention(context: AbstentionContext) -> AbstentionRecord:
    """Apply explicit, deterministic refusal rules without invented thresholds."""
    config = _load_json(_CLAIMS_CONFIG_PATH)
    codes: list[AbstentionReasonCode] = []
    if context.station_required and context.station_status == "unavailable":
        codes.append(AbstentionReasonCode.STATION_UNAVAILABLE)
    if context.observation_required and context.observation_status == "missing":
        codes.append(AbstentionReasonCode.OBSERVATION_UNAVAILABLE)
    if context.observation_required and context.observation_status == "stale":
        codes.append(AbstentionReasonCode.STALE_OBSERVATION)
    if context.future_comparison and config.get("require_forecast_for_future_comparison"):
        if context.forecast_status == "missing":
            codes.append(AbstentionReasonCode.FORECAST_MISSING)
        elif context.forecast_status == "stale":
            codes.append(AbstentionReasonCode.FORECAST_STALE)
    if context.coverage_minutes < int(config["daily_coverage_minutes"]):
        codes.append(AbstentionReasonCode.INSUFFICIENT_COVERAGE)
    if context.indoor_scenario_required and context.indoor_scenario_status in {"uncertain", "missing"}:
        codes.append(AbstentionReasonCode.INDOOR_SCENARIO_UNCERTAIN)
    if context.unit_status == "incompatible":
        codes.append(AbstentionReasonCode.INCOMPATIBLE_UNITS)
    if context.provenance_status == "invalid":
        codes.append(AbstentionReasonCode.INVALID_PROVENANCE)
    if context.policy_required and context.policy_status == "unverified":
        codes.append(AbstentionReasonCode.INVALID_POLICY_STATUS)
    if context.national_aqi_required and context.national_aqi_status == "unavailable":
        codes.append(AbstentionReasonCode.NATIONAL_AQI_UNAVAILABLE)
    if context.data_quality_status != "valid":
        codes.append(AbstentionReasonCode.DATA_QUALITY_FAILURE)
    if context.optimizer_status == "no_feasible_alternative":
        codes.append(AbstentionReasonCode.NO_FEASIBLE_ALTERNATIVE)
    elif context.optimizer_status == "unavailable" and not codes:
        codes.append(AbstentionReasonCode.UNAVAILABLE_RESULT)
    codes = _dedupe(codes)
    return AbstentionRecord(
        configuration_version=str(config["configuration_version"]),
        reason_codes=codes, reasons=[_REASON_TEXT[code] for code in codes],
        abstained=bool(codes),
    )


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
            _abstention_context(request, result),
        ))
    try:
        source_registry = _load_json(_SOURCE_REGISTRY_PATH)
        policy_registry = _load_json(_POLICY_REGISTRY_PATH)
    except (OSError, json.JSONDecodeError, ValueError):
        unavailable = result.model_copy(update={
            "status": OptimizerResultStatus.UNAVAILABLE,
            "reason": "Evidence registries are unavailable; no claims were issued.",
            "alternatives": [], "reasons": ["Evidence registries are unavailable; no claims were issued."],
        })
        return PlanArtifacts(optimizer_result=unavailable, abstention=evaluate_abstention(
            _abstention_context(request, unavailable),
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


def run_claim_pipeline(
    request: OptimizerRequest,
    *,
    registry: ClaimRegistry | None = None,
    draft: PlannerDraft | dict[str, Any] | None = None,
) -> tuple[PlanArtifacts, ValidatedPlanPresentation]:
    """Optimize, issue backend claims, independently validate, and choose safe text."""
    active_registry = registry or claim_registry
    artifacts = issue_plan_artifacts(request, registry=active_registry)
    presentation = validate_and_render(artifacts, request, active_registry, draft=draft)
    return artifacts, presentation


def validate_and_render(
    artifacts: PlanArtifacts,
    request: OptimizerRequest,
    registry: ClaimRegistry,
    *,
    draft: PlannerDraft | dict[str, Any] | None = None,
) -> ValidatedPlanPresentation:
    """Delegate to the independent validator without exposing client claim writes."""
    from backend.app.services.claim_validator import validate_and_render as validate

    presentation = validate(artifacts, request, registry, draft=draft)
    if presentation.validation_status is ClaimValidationStatus.VALIDATED:
        for receipt in presentation.receipts:
            receipt_registry.register_validated(receipt)
    return presentation
