# Numerical Claim Integrity, Evidence Receipts, and Abstention

**Implementation version:** 1.0.0  
**Configuration:** `data/claims_config.json` version 1.0.0  
**Status:** Backend issuance and validation implemented; the versioned plan API currently abstains before optimizer/claim issuance because complete live household inputs are unavailable. No model gateway is enabled.

## Trust boundary

`issue_plan_artifacts()` calls the deterministic optimizer itself. It derives claims only from complete `ExposureComparison` tool outputs and records each canonical claim payload in a bounded process-local registry. Claim IDs are content-derived and deterministic. The registry is read-only to the HTTP surface; `GET /api/v1/claims/{claim_id}` returns a claim only after the independent validator promotes it. Unknown, pending, evicted, fixture, rejected, or otherwise unavailable claims return the same 404 response. The registry has a configured capacity of 512 and is intentionally not persistent; restart or eviction means the value is unavailable and must be re-issued and revalidated.

The UI's `ClaimValue` component fetches a claim by ID and renders only finite, schema-checked, `available`, `validated`, non-fixture claim objects. It does not parse values from prose. The current app shell has no plan-number display or model route; this component is the only added numerical rendering path. No request endpoint accepts client-authored claims or tool results.

`PlannerDraft` accepts only text, approved action IDs, and claim references. Extra fields such as numeric values or retrieved evidence text are rejected. Model response text is rejected if it contains digits other than configured technical tokens (`PM2.5`, `N95`) or syntactically valid `{{claim:...}}` references. A reference must exist in the server registry and match a claim in the tool output. No model is enabled in this phase.

## Claim fields and issuance

Typed claims cover low/central/high trip reductions, low/central/high daily reductions, baseline and proposed low/central/high concentration-time totals, avoided vehicle kilometres, and CO₂e only when the optimizer supplies a supported value. Each claim includes a content-derived ID, metric/value/unit, calculation method/version, baseline/proposed identifiers, source IDs and provenance, source support timestamps, provider retrieval time, calculation time, averaging periods, assumptions, availability, validation status, and fixture marker.

Exposure values must match the optimizer's deterministic Prompt 07 comparison and `concentration-time-proxy/1.0.0`; daily metrics require the complete comparable-day result. Unit is fixed by metric. Transport metrics are not generated unless the optimizer output supplies them; unsupported emissions remain absent. A fixture claim is always `fixture_only` and cannot be fetched or rendered, even if all contract checks pass.

## Evidence receipt contents

Each selected alternative receives a deterministic receipt with recommendation ID, approved action IDs and selected action, optimizer reason, evidence IDs, source title/publisher/status/publication and review dates/registry version, provider/source identity, coarse locality, spatial/temporal resolution, retrieval/freshness/quality state, normalized observation/forecast input values and timestamps, applicable verified policy references and evaluator decisions, claim IDs, assumptions, limitations, and validation state. Receipts do not include household titles or raw household descriptions. Adult-confirmed inputs are labelled user-reported; test data are labelled fixture-only.

Household cost and route-distance evidence identifiers must use the `adult-confirmed:` namespace. This prevents a user-supplied evidence label from impersonating a source-registry record. Official source identifiers are generated and verified against their own provider/evidence path.

## Independent validator rules

The validator applies all of these checks before accepting model prose or exposing numerical values:

1. Re-parse the complete plan and model-draft schemas with unknown fields forbidden.
2. Require a claim ID already registered by backend issuance, and exact canonical payload equality; reject unknown IDs, duplicates, and changed values.
3. Re-derive each claim metric from its optimizer alternative and compare value, metric, unit, baseline/proposed IDs, calculation version, source IDs, provenance, averaging periods, support timestamps, retrieval timestamp, and injected calculation time.
4. Require the supported exposure engine version, available status/value consistency, compatible units, timezone-aware timestamps, and source IDs present in the reviewed source registry. Fixture and adult-reported identifiers retain those weaker labels and cannot be relabelled official.
5. Require a complete 1,440-minute baseline/proposed comparison from the Prompt 07 engine for daily values. Reject incomplete comparisons and unsupported method versions.
6. Recheck the existing optimizer retrieval age limit and provider quality/freshness flags. It is read from `data/optimizer_config.json`; the validator introduces no separate age threshold.
7. Compare output provider, product identity, locality, resolution, retrieval time, AQI methodology version, and fixture state with the exact optimizer request context.
8. Require the proposed schedule to preserve fixed commitments with the existing timeline validator.
9. Recheck official verified policy references, dates, jurisdiction/entity/activity decisions, and the Poor-or-worse outdoor exertion constraint. Recheck action IDs, action source review, action-to-recommendation linkage, and combustion/purifier preconditions.
10. Require receipt evidence/source/action/policy/claim links, dates, status, versions, provider metadata, assumptions, limitations, and relevant normalized input values to match canonical registries and deterministic optimizer output.
11. Reject model action IDs outside the selected validated recommendations and claim references outside the backend-issued claim set.
12. Reject unsupported digits in model prose. `PM2.5` and `N95` are the only configured technical-token exemptions; numerical values must be fetched from the validated claim endpoint.
13. On any failure, expose no claim values or generated prose, use the approved deterministic fallback, and log only validation code/error type (never household details or draft contents).

## Deterministic abstention

`evaluate_abstention()` returns a versioned reason-code record with deterministic ordering. Reasons currently include station unavailable, observation unavailable/stale, required forecast missing/stale, less than the methodology's complete 1,440-minute coverage, unsupported/uncertain indoor scenario, incompatible units, invalid provenance, invalid policy status, failed provider quality/freshness, no feasible alternative, and unavailable deterministic result. A future forecast is required when the explicit versioned configuration says so. Insufficient coverage is compared to the 1,440-minute full-day method requirement.

The null `max_station_distance_km` and `max_observation_age_hours` values remain unresolved in `claims_config.json`; these gates are disabled. No guessed distance or observation-age threshold was added. The already implemented optimizer planning-data limit of 180 minutes and the AQI service's source-specific three-hour gate remain separate, existing checks. A station-specific observation claim is not enabled because CPCB/OpenAQ access/matching remains unavailable; the verified Open-Meteo product is model-derived, not a station observation.

Missing reviewed indoor evidence remains an abstention for live household daily calculations. The indoor factor registry is empty, so outdoor forecasts alone cannot support full-day household claims. Live validated claims were not produced in this phase. The 24 claim contract tests use labelled synthetic fixture data and explicitly verify that fixture numbers never reach the display response.

## Current integration boundary

The Prompt 10 `ModelGateway` contract and planner service now exist, but there is no enabled provider adapter, no external call path, and no API accepting model-written claim/tool output. The routine endpoint accepts only ephemeral text and returns a narrow generic grammar parse; it does not create a full profile or send text to a provider. Planner output can only be rendered after the Prompt 09 validator. Claim issuance still occurs inside backend deterministic orchestration, not from user-supplied air-quality values. See `docs/ai-provider-review.md`; external provider approval remains NO-GO.
