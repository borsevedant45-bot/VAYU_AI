"""Pure policy-applicability logic; never derives GRAP stage from AQI."""

from backend.app.schemas.policy import (
    GRAPRetrievalState,
    GRAPStatus,
    PolicyContext,
    PolicyDecision,
    PolicyRule,
    PolicySourceStatus,
)


_AQI_ORDER = {
    "Good": 0,
    "Satisfactory": 1,
    "Moderate": 2,
    "Moderately polluted": 2,
    "Poor": 3,
    "Very Poor": 4,
    "Severe": 5,
}


def policy_rules_from_registry(registry: dict) -> list[PolicyRule]:
    """Parse registry rows into typed rules; unverified rows stay non-applicable."""
    if not registry.get("registry_version") or not isinstance(registry.get("policies"), list):
        raise ValueError("Policy registry must include a version and policies array")
    result: list[PolicyRule] = []
    for entry in registry["policies"]:
        metadata = entry.get("verification_metadata", {})
        if (entry.get("status") != "official_source_checked"
                or metadata.get("verification_status") != "official_source_checked"):
            continue
        applicability = entry["applicability"]
        source_status = PolicySourceStatus.OFFICIAL_SOURCE_CHECKED
        categories = applicability.get("aqi_categories")
        activities = applicability.get("target_activities", [])
        entities = applicability.get("affected_entities", [])
        if not categories:
            # Legacy AQI ranges are deliberately not translated into policy
            # activation: only GRAP's fetched order state can activate GRAP.
            if entry["source_id"].startswith("src_caqm_grap"):
                continue
            continue
        minimum_category = min(categories, key=lambda category: _AQI_ORDER.get(category, 99))
        for entity in entities:
            for activity in activities:
                result.append(PolicyRule(
                    policy_id=entry["policy_id"], issuer=entry["issuer"],
                    jurisdiction=entry["jurisdiction"], entity=entity,
                    activity=activity, source_id=entry["source_id"],
                    source_status=source_status,
                    effective_start=entry["effective_start"],
                    expires_on=entry.get("effective_end"),
                    legal_status=entry.get("policy_type") == "legal_restriction",
                    minimum_aqi_category=minimum_category,
                ))
    return result


def grap_status(
    retrieval_state: GRAPRetrievalState,
    *,
    official_stages: list[int] | None = None,
    order_stage: int | None = None,
    order_verified: bool = False,
    source_reference: str | None = None,
    source_url: str | None = None,
    aqi: int | None = None,
) -> GRAPStatus:
    """Return only retrieved/verified GRAP status; AQI is intentionally ignored."""
    del aqi
    official_ca_qm_url = bool(source_url and source_url.startswith("https://caqm.nic.in/"))
    if (retrieval_state is GRAPRetrievalState.OFFICIAL_AUTOMATED
            and official_stages is not None and official_ca_qm_url and source_reference):
        stages = sorted(set(official_stages))
        if any(stage not in {1, 2, 3, 4} for stage in stages):
            return GRAPStatus(retrieval_state=retrieval_state, reason="Official status contained an unsupported stage.")
        return GRAPStatus(retrieval_state=retrieval_state, confirmed_stages=stages,
            source_reference=source_reference, source_url=source_url,
            reason="Stage status supplied by the official automated source.")
    if (retrieval_state is GRAPRetrievalState.TEAM_ENTERED_OFFICIAL_ORDER
            and order_verified and order_stage in {1, 2, 3, 4}
            and source_reference and official_ca_qm_url):
        return GRAPStatus(retrieval_state=retrieval_state, confirmed_stages=[order_stage],
            source_reference=source_reference, source_url=source_url,
            reason="Stage recorded from a team-entered official order with its source verified.")
    if retrieval_state is GRAPRetrievalState.COULD_NOT_VERIFY:
        return GRAPStatus(retrieval_state=retrieval_state, reason="Could not verify current GRAP status from an official source.")
    return GRAPStatus(retrieval_state=retrieval_state, reason="No verified GRAP status was supplied.")


def evaluate_policy(rule: PolicyRule, context: PolicyContext) -> PolicyDecision:
    """Evaluate every explicit applicability gate before returning a constraint."""
    def rejected(reason: str) -> PolicyDecision:
        return PolicyDecision(applies=False, policy_id=rule.policy_id, source_id=rule.source_id, reason=reason)

    if rule.source_status is not PolicySourceStatus.OFFICIAL_SOURCE_CHECKED:
        return rejected("Policy source is unverified; it is not active in the evaluator.")
    if rule.jurisdiction != context.jurisdiction:
        return rejected("Jurisdiction does not match.")
    if rule.entity != context.entity or rule.activity != context.activity:
        return rejected("Affected entity or activity does not match.")
    if context.today < rule.effective_start:
        return rejected("Policy is not yet effective.")
    if rule.expires_on is not None and context.today > rule.expires_on:
        return rejected("Policy has expired.")
    if any(exception.entity == context.entity and exception.activity == context.activity
           and exception.exception_id == context.exception_id for exception in rule.exceptions):
        return rejected("A matching policy exception applies.")
    if rule.minimum_aqi_category is not None:
        category_level = _AQI_ORDER.get(context.aqi_category or "")
        minimum_level = _AQI_ORDER.get(rule.minimum_aqi_category)
        if category_level is None or minimum_level is None or category_level < minimum_level:
            return rejected("The AQI category threshold is not met or is unavailable.")

    if context.activity == "external_window_opening":
        if context.local_time_band not in {"morning", "late_evening"}:
            return rejected("The NCDC restriction on opening external windows is limited to morning and late-evening hours.")
        if context.indoor_combustion_present is None:
            return PolicyDecision(applies=True, policy_id=rule.policy_id, source_id=rule.source_id, abstain=True,
                reason="Indoor combustion status is unknown; no ventilation instruction is issued.")
        if context.indoor_combustion_present:
            return PolicyDecision(applies=True, policy_id=rule.policy_id, source_id=rule.source_id,
                constraint="maintain_safe_combustion_ventilation", abstain=True,
                safety_warning="Indoor combustion in a closed, confined space can cause fatal CO/CO₂ buildup. Do not recommend closing ventilation; NCDC advises adequately ventilating cooking areas.",
                reason="The household combustion safeguard overrides reduced external-window opening advice.")
        return PolicyDecision(applies=True, policy_id=rule.policy_id, source_id=rule.source_id,
            constraint="avoid_external_window_opening", reason="NCDC advises avoiding external door/window opening in morning and late-evening hours on poor-to-severe AQI days.")

    # NCDC's AQI advice is a protective recommendation, never a legal ban.
    if not rule.legal_status and context.activity == "outdoor_exertion":
        constraint = "minimize_exposure" if context.is_fixed and context.is_essential else "avoid_discretionary_exertion"
        alternatives = sorted(set(rule.permitted_indoor_alternative_ids).intersection(context.eligible_indoor_alternative_ids))
        minimization_options = sorted(set(rule.permitted_minimization_option_ids).intersection(
            context.eligible_minimization_option_ids)) if context.is_fixed and context.is_essential else []
        postponement_options = sorted(set(rule.permitted_postponement_option_ids).intersection(
            context.eligible_postponement_option_ids))
        must_abstain = context.all_outdoor_options_constrained and not (
            alternatives or minimization_options or postponement_options)
        return PolicyDecision(applies=True, policy_id=rule.policy_id, source_id=rule.source_id, constraint=constraint,
            preserves_commitment=context.is_fixed and context.is_essential,
            suggested_alternative_ids=alternatives, suggested_minimization_option_ids=minimization_options,
            suggested_postponement_option_ids=postponement_options, abstain=must_abstain,
            reason=("Advisory recommends avoiding discretionary outdoor exertion; fixed essential commitments remain."
                    if context.is_fixed and context.is_essential else
                    "Advisory applies as a recommendation; indoor alternatives are listed only when explicitly eligible."))
    return PolicyDecision(applies=True, policy_id=rule.policy_id, source_id=rule.source_id,
        constraint="legal_restriction" if rule.legal_status else "recommendation",
        reason="Verified source, date, jurisdiction, entity and activity match.")
