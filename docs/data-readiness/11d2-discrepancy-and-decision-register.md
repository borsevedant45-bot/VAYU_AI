# 11D.2 Discrepancy & Decision Register

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Date:** 2026-11-27 (IST)  
**Phase:** 11D.2 — Architecture and Readiness Decisions  
**Status:** PROPOSED — NOT IMPLEMENTED  
**Purpose:** Single register for evidence discrepancies, documentation defects, proposed decisions and owner decisions. No production code, registry or configuration was changed.

**Status vocabulary:** `PASS`, `CONDITIONAL`, `BLOCKED`, `UNAVAILABLE`, `UNKNOWN`, `PROPOSED`.

---

## 1. Summary

| Category | Count | State |
|----------|-------|-------|
| Open evidence/capability discrepancies | 27 | Unresolved or blocked |
| Documentation defects corrected in 11D.2 drafts | 8 | Corrected in draft; governance not yet updated |
| Governance defects | 5 | Open |
| Proposed decisions (DEC-045–DEC-051) | 7 | Recorded; not approved/applied |
| Accepted/current decisions (DEC-043, DEC-044) | 2 | Current governance |
| Owner decisions required | 10 | Open |

**Overall:** The six 11D.2 deliverables can be completed as **architecture/readiness specification**, but the validated planning capability remains **BLOCKED**. Documentation completion is not implementation approval.

---

## 2. Open Discrepancies

### 2.1 Data and Provider Discrepancies

| ID | Discrepancy | Evidence | Impact | Status |
|----|-------------|----------|--------|--------|
| D-001 | Five Delhi localities collapse to two unique Open-Meteo PM2.5 series | `open-meteo-spatial-grid.json`; central/east/west/north fingerprint `9d1d1e91a131deed`; south `b227730344005487` | Locality-level claims are unsupported; use “city-scale modelled context” | OPEN |
| D-002 | No live CPCB station data | `provider-probe-results.json`; live CPCB path returns `AUTH_REQUIRED` | Observed station, National AQI and validated trip/full-day paths blocked | BLOCKED |
| D-003 | CPCB fixture is not live data | `cpcb_delhi_station_fixture.json`; `is_live=false`, `is_archived_fixture=true` | Fixture must never be shown as current | CONTROLLED — label required |
| D-004 | OpenAQ v3 requires authentication and has no registry row | Probe `AUTH_REQUIRED`; `data/source_registry.json` | Cannot use as fallback; licence unresolved | BLOCKED |
| D-005 | data.gov.in live resource requires a key; schema/access not verified | Probe `AUTH_REQUIRED`/unknown | CPCB live mapping remains unvalidated | BLOCKED |
| D-006 | National AQI cannot be computed from one PM2.5 value | `aqi.py` requires ≥16 valid hours, ≥3 sub-indices, ≥1 PM | Single-pollutant AQI claims are invalid | OPEN — no live data |
| D-007 | Indoor scenario factors are unavailable | `indoor_scenario_registry.json`: `status=unavailable`, `scenarios={}` | Indoor and full-day household exposure blocked | UNAVAILABLE |
| D-008 | Commuter/route evidence is not connected | No route/vehicle input path; `move_options=[]`, `budget=0` | Trip-level and optimized commute claims blocked | BLOCKED |
| D-009 | GRAP registry entries are unverified | `policy_registry.json`: 5 GRAP rows `unverified`; `policy.py` skips them | Automated current-stage claims unsupported | BLOCKED |
| D-010 | CAQM endpoint is undocumented and date-specific | `caqm-grap-verification.json`; 94 orders; latest 2026-11-17 | Manual verification only; not a current-stage API | CONDITIONAL |
| D-011 | DPCC live access/terms unresolved | No probe success or registry row | Delhi-specific station path unavailable | BLOCKED |
| D-012 | Optimizer inputs/config are incomplete | `emission_factors={}`; public request has empty move options/budget 0 | Optimizer environmental/CO₂e path blocked | BLOCKED |
| D-013 | National AQI PM rule was misstated as requiring both PM2.5 and PM10 | `aqi.py:95` uses `PM_REQUIRED.intersection(subindices)` | Correct rule: at least one of PM2.5/PM10 | CORRECTED IN DRAFT |
| D-014 | Replay example used PM2.5 `71.0` at `07:00` with wrong retrieval | Fixture has `71.0` at `2026-11-24T09:00`; retrieval `2026-11-24T03:01:20Z` | Wrong provenance example | CORRECTED IN DRAFT |
| D-015 | CPCB `247.0` was fabricated | Fixture values are `242.0`, `184.0`, `196.0`; no `247.0` | Invalid evidence | CORRECTED IN DRAFT |
| D-016 | Source registry lacks OpenAQ/data.gov.in/CCR/DPCC rows; `licence_terms` conflates data licence and API terms | `source_registry.json`; 16 rows | Licence/use decisions cannot be complete | OPEN |
| D-017 | All sources are `source-checked`, none `expert_reviewed` | Registry review status | Cannot claim expert review | OPEN |
| D-018 | “Inhaled dose”/medical-outcome language overstates the model | Exposure is a concentration-time proxy | Must use proxy terminology and limitations | CORRECTED IN DRAFT |

### 2.2 Documentation and Governance Discrepancies

| ID | Discrepancy | Evidence | Impact | Status |
|----|-------------|----------|--------|--------|
| D-019 | Prior 11D.2 drafts had duplicate JSON keys/sections | Existing files before rewrite | Invalid/ambiguous schemas | CORRECTED IN DRAFT |
| D-020 | Prior drafts marked blocked capabilities as PASS | Existing files before rewrite | False readiness claims | CORRECTED IN DRAFT |
| D-021 | Prior drafts invented station/policy TTLs (10 min, 24 h) | No code support; `service.py`/`cache.py` differ | Misleading policy | CORRECTED IN DRAFT |
| D-022 | `DECISION_LOG.md` has `DEC-042` → `DEC-044` → `DEC-045–051` → duplicate `DEC-044` → out-of-order `DEC-043` | Lines 497, 512–605, 619, 634 | Decision history unreliable | OPEN |
| D-023 | `docs/architecture.md` says “12-dimension” and has duplicate/incomplete 11D.2 item numbering | Line 25 and addendum list | Conflicts with 13-dimension contract | OPEN |
| D-024 | `docs/data-sources.md` 11D.2 addendum has duplicate item numbering | Addendum | Ambiguous requirements | OPEN |
| D-025 | `docs/EXECUTION_STATE.md` claims 11D.2 complete but has no 11D.1/11D.2 verification section | 442 lines; ends at 11C | Premature completion claim | OPEN |
| D-026 | `orchestration.py` compares forecast quality to `"valid"` while live forecast status is `"live provider payload validated; model forecast"`; `PlanningData` says “verified 60-minute resolution” despite unresolved cadence | `orchestration.py`; `schemas/optimizer.py` | Plan may be marked invalid for the wrong reason; cadence overclaim | OPEN — code defect |
| D-027 | IndexedDB validates cached air context but has no age/freshness gate on read | `localData.ts:155-169`, `300-321` | Old cached context could be shown without a stale label | OPEN |
| D-028 | `DEC-047` says “12 Quality Dimensions” but lists 13, repeats item `3`, and includes “policy 24h” with no code support | `DECISION_LOG.md:545-557` | Internal conflict and invented threshold | OPEN |
| D-029 | `DEC-051` evidence cites `DEC-044, DEC-044` | `DECISION_LOG.md:614` | Duplicate reference | OPEN |
| D-030 | `DEC-049` registry corrections are recorded but not applied | `DECISION_LOG.md:573-588`; registry unchanged | Registry still has defects | OPEN |
| D-031 | No automated Markdown/schema validator is configured | Repository tooling | Verification is ad hoc | OPEN |
| D-032 | No canonical field records native model cadence certainty | Current schemas lack cadence status | Validated-use gate cannot be enforced structurally | OPEN |

**Note:** D-026 is a production-code defect recorded for a future implementation phase. It must not be fixed in 11D.2.

---

## 3. Corrections Made in the 11D.2 Drafts

These corrections exist in the rewritten drafts. They are **not** governance approvals.

| ID | Correction | Draft location |
|----|------------|----------------|
| R-001 | Removed fabricated CPCB `247.0`; used actual `242.0`, `184.0`, `196.0` | `environmental-data-contract-11d2.md` |
| R-002 | Replay example corrected to `71.0` at `2026-11-24T09:00`, retrieval `2026-11-24T03:01:20Z` | Contract |
| R-003 | Replaced “12 dimensions” with 13 named dimensions | Contract; quality policy |
| R-004 | Removed invented 10-minute station cache and 24-hour policy cache TTLs | Quality policy; licensing/cache |
| R-005 | Replaced PASS labels for blocked capabilities with `CONDITIONAL`/`BLOCKED`/`UNAVAILABLE` | Architecture; contract |
| R-006 | Corrected National AQI rule to “at least one of PM2.5/PM10” | Quality policy |
| R-007 | Removed duplicate JSON keys/sections from the contract | Contract |
| R-008 | Added `record_context`, `is_live`, `is_archived_fixture`, per-use eligibility and typed failures | Contract; architecture; provider mapping |

---

## 4. Decision Register

### 4.1 Current/Accepted Decisions

| ID | Decision | State | Effect |
|----|----------|-------|--------|
| DEC-043 | Keep public optimizer NO-GO pending verified planning inputs; keep Prompt 11B BLOCKED | Accepted/current | No optimizer connection; no substitution of modelled data for stations |
| DEC-044 | 11D.1 capability separation: Level 1 `IMPLEMENTABLE_AFTER_INPUT_UI`; Level 2a `EXPLORATORY_ONLY`; Levels 2b–2d/3 blocked | Accepted/current | Capability labels must not be collapsed |

**Governance defect:** DEC-044 appears twice (lines 497 and 619), and DEC-043 appears after DEC-051. The content is consistent; ordering/duplication must be corrected without changing the decisions.

### 4.2 Proposed Decisions (Not Approved/Applied)

| ID | Proposal | Current state | Required action |
|----|----------|---------------|-----------------|
| DEC-045 | Adopt canonical environmental data model (10 entities) | Recorded in DECISION_LOG; contract drafted | Correct 12→13 dimension reference; owner approval; implementation later |
| DEC-046 | Standardize provider adapter mappings (`Direct`/`Normalized`/`Derived`/`Unavailable`/`Unknown`) | Recorded; mapping drafted | Owner approval; no adapter code changed |
| DEC-047 | Adopt quality/freshness/coverage policy | Recorded but internally defective | Fix 12 vs 13, duplicate item `3`, remove unsupported “policy 24h”; approve thresholds |
| DEC-048 | Adopt licence/cache boundary architecture | Recorded; licensing draft written | Owner/legal approval; resolve missing registry rows |
| DEC-049 | Apply source-registry URL corrections | Recorded; not applied | Review and apply in a separate registry-change task |
| DEC-050 | Add `ScheduleResultStatus` enum | Recorded; not implemented | Schema/API change in a later implementation phase |
| DEC-051 | Gate `FEASIBILITY_ONLY`/`EXPLORATORY_MODELLED_SCENARIO` outputs | Recorded; not implemented | Enforce in claims/receipts/Air Card/offline cache later |

**Status rule:** These seven entries are presented as decisions in the log but have no explicit approval state. For 11D.2 they are treated as **PROPOSED — NOT APPROVED** until owner sign-off is recorded.

---

## 5. Owner Decisions Required

| ID | Decision | Why it matters | Recommended default |
|----|----------|----------------|---------------------|
| O-01 | Approve 13 quality dimensions | Contract/governance consistency | Approve the 13 listed dimensions |
| O-02 | Approve station distance and age thresholds | Current `10 km`/`3 h` are proposed, not exercised | Approve only after station access exists |
| O-03 | Approve policy/order freshness | No threshold exists | Require manual date/document verification; no automatic TTL |
| O-04 | Approve display coverage threshold | `0.9` is only a proposal | Keep exploratory label until approved |
| O-05 | Resolve Open-Meteo commercial/self-host terms | Blocks commercial deployment | Obtain written terms |
| O-06 | Resolve data.gov.in/CPCB/OpenAQ/DPCC access and licence | Blocks live station path | Obtain keys/terms before adapter work |
| O-07 | Approve indoor factor set and reviewer | Blocks indoor/full-day model | Require documented expert review |
| O-08 | Appoint an expert reviewer | No `expert_reviewed` source exists | Record reviewer and date |
| O-09 | Decide IndexedDB offline age display/gate | Old cached context may look current | Show `cached_at` and stale label; add age gate later |
| O-10 | Correct governance ordering/duplication and approval states | Decision history is unreliable | Fix DEC ordering; mark proposals explicitly |

No owner decision is recorded as approved in this phase.

---

## 6. Release and Phase Gates

| Gate | State | Rule |
|------|-------|------|
| Prompt 11B validated planner | BLOCKED | Do not reopen by weakening validation |
| 11D.2 documentation | PASS after governance edits and checks | Specification only; no implementation |
| 11D.3 | NOT STARTED | Requires 11D.2 completion and owner decisions |
| Prompt 17 | NOT STARTED | Do not begin |
| Production code changes | NONE | Separate implementation phase |
| Registry/config changes | NONE | Separate reviewed task |
| Provider probes/credentials | NONE in this phase | Do not add secrets |

---

## 7. Verification

| Check | Result |
|-------|--------|
| Discrepancies deduplicated | Yes |
| Fabricated values removed | Yes — CPCB `247.0` |
| Replay timestamp corrected | Yes |
| Blocked capabilities not marked PASS | Yes |
| Accepted vs proposed decisions separated | Yes |
| Owner decisions listed | Yes — 10 |
| Production code changed | No |
| Registry/config changed | No |
| Governance files changed | Not yet |
| JSON examples validated | Not yet |
| Automated docs validator available | No |

---

## 8. Next Actions

1. Update `docs/DECISION_LOG.md`: remove duplicate DEC-044, reorder DEC-043, mark DEC-045–DEC-051 `PROPOSED — NOT APPROVED`, fix DEC-047 12/13 and duplicate item, fix DEC-051 duplicate reference.
2. Update `docs/architecture.md`: replace “12-dimension” with 13; fix addendum numbering.
3. Update `docs/data-sources.md`: fix duplicate numbering and provider status wording.
4. Update `docs/EXECUTION_STATE.md`: correct 11D.2 completion claim and add a verification section.
5. Update `docs/OPEN_QUESTIONS.md`: add O-01–O-10 and unresolved licence/provider questions.
6. Run read-only JSON/Markdown consistency checks; record exact commands/results.
7. Produce the Prompt 11D.2 completion report.

---

**END OF DISCREPANCY & DECISION REGISTER**  
*No production code, registry, configuration, dependency or provider data was changed.*
