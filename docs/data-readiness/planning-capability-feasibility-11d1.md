# Planning Capability Feasibility — Prompt 11D.1

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Date:** 2026-11-27 (IST)  
**Phase:** 11D.1 — Architecture and Readiness Decisions  
**Status:** Investigation complete — no production code changes made  
**Evidence Precedence:** (1) Current source code & structured artefacts; (2) Prompt 11C evidence catalogue & eight data-readiness reports; (3) Current governance records; (4) IDEATION.md (subject to 11C corrections)

---

## 1. Executive Decision

| Capability Level | Readiness Classification | Key Determinant |
|------------------|--------------------------|-----------------|
| **Level 1 — Constraint-only feasibility scheduling** | **IMPLEMENTABLE_AFTER_INPUT_UI** | All core algorithmic logic exists; adult-confirmed input UI (feasible windows, commute mode, indoor scenario, budget) and a clean separation from the environmental optimizer are missing. |
| **Level 2a — Outdoor time-window comparison (Open-Meteo)** | **EXPLORATORY_ONLY** | Open-Meteo provides hourly model output; no verified native 60-min cadence; 45 km grid collapses five localities to 2 unique PM2.5 series; non-commercial licence; no station observations. |
| **Level 2b — Commute mode/route comparison** | **BLOCKED** | No route evidence, in-vehicle concentration models, cabin filtration factors, or emission factors registered. |
| **Level 2c — Observed station-based trip comparison** | **BLOCKED** | No authenticated CPCB/data.gov.in/OpenAQ station observations obtained; keyless probes returned 400/401/410; no verified station/sensor mapping. |
| **Level 2d — Indoor/outdoor trip intervals** | **BLOCKED** | No reviewed indoor factor set; indoor scenario registry empty/unavailable; no indoor measurement validation. |
| **Level 3 — Full 24-hour household exposure comparison** | **BLOCKED** | 11/15 requirements blocked; indoor factors, National AQI, current GRAP, move options, adult-confirmed timeline, emission factors all unavailable. |

**Overall:** No production capability can currently be exposed. Level 1 is the only feasible near-term path and requires only input-contract completion and a clean scheduler boundary — no new scientific dependencies.

---

## 2. Scope and Evidence Precedence

**Evidence precedence (binding):**

1. Current source code & structured artefacts (schemas, optimizer, exposure, orchestration, frontend types)
2. Prompt 11C evidence catalogue & eight data-readiness reports (`docs/data-readiness/*.md`, `*.json`)
3. Current governance records (`EXECUTION_STATE.md`, `DECISION_LOG.md`, `OPEN_QUESTIONS.md`)
4. `IDEATION.md` (subject to 11C corrections and DEC-043)

**Files inspected (read-only):**

- Current implementation: `backend/app/services/optimizer.py`, `exposure.py`, `orchestration.py`, `backend/app/schemas/optimizer.py`, `timeline.py`, `backend/app/services/orchestration.py`
- Frontend: `App.tsx` (line 251-254), `RoutineEditor.tsx`, `golden_path.ts` (lines 146-154), `timeline.ts`
- Data-readiness reports (8), JSON artefacts (3), registries (5), governance docs (5)

**No production code, APIs, registries, configuration, tests, or provider data were modified.**

---

## 3. Current Code Findings

### 3.1 Optimizer Implementation (`backend/app/services/optimizer.py`)

- **Algorithm**: Deterministic hour-aligned swap enumeration with hard gates (data freshness, AQI, policy, action eligibility, fixed commitments, budget, feasibility) → conservative low-scenario exposure benefit ranking.
- **Coupling**: Tightly coupled to complete `PlanningData` requiring:
  - 24 hourly `PlanningSlot`s with `ConcentrationProfile` per environment (indoor/outdoor/commute)
  - Verified native 60-min resolution (`temporal_resolution_minutes == 60`)
  - `freshness_state == "fresh"`, `data_quality_status == "valid"`, single `source_ids` entry
  - `NationalAQIResult` with `COMPLETE` status when outdoor exertion present
  - `indoor_scenario_registry` available for indoor concentrations
  - `move_options` with adult-confirmed feasible windows, cost, feasibility, action IDs
- **Gates** (lines 72-143, 445-529):
  - Data freshness (180-min max age), quality, resolution, spatial resolution
  - AQI gate: requires complete CPCB National AQI for any outdoor exertion
  - Policy gate: NCDC advisory (active), GRAP rows skipped (`unverified`)
  - Action eligibility: `source-checked`, combustion/CO safety, purifier preconditions
  - Fixed-commitment preservation, budget, feasibility > 0
  - Complete concentration profiles for **every** scheduled environment and hour
- **No standalone constraint-only mode**: Optimizer returns `UNAVAILABLE` if any gate fails; no separate feasibility-only code path.

### 3.2 Exposure Engine (`backend/app/services/exposure.py`)

- Pure function: `Σ(Cᵢ × interval-hours)` in `µg·h/m³` (concentration-time proxy)
- Requires **complete 24-hour coverage** (1,440 minutes), compatible timestamps, provenance IDs
- Trip-level and full-day reductions kept separate; percentages suppressed on zero denominators or coverage mismatch
- Indoor concentrations require `ExposureProvenance` with `assumption_id`; live modelled/scenario-assumption indoor concentrations rejected unless `is_fixture`
- Low/central/high scenario ranges propagated; not confidence intervals

### 3.3 Orchestration (`backend/app/services/orchestration.py`)

- **Current behaviour**: Always returns `ProposedScheduleResult` with `proposed: null`, `status: "not_generated"`, `feasibility_status: "not_evaluated"`, `validation_status: "not_attempted"` (lines 120-133, 225-228)
- **Abstention gates** (lines 176-210): forecast freshness, indoor scenario unavailable, AQI unavailable, policy unverified
- **Never calls optimizer** when indoor scenario unavailable, AQI incomplete, or policy unverified
- **Public route** (`POST /plans`) does not build `PlanningData` or call optimizer

### 3.4 Frontend Request Builder (`frontend/src/App.tsx:251-254`)

```typescript
const result = await api.generatePlan({
  schema_version: '1.0', profile, profile_confirmed_by_adult: true,
  move_options: [], household_budget_inr: 0, jurisdiction: 'IN-DL', entity: 'household',
});
```

- `move_options: []` (empty array), `household_budget_inr: 0` hardcoded
- No UI for feasible windows, commute mode, indoor scenario, budget, move options
- `golden_path.ts` line 150: `move_options: []` typed as empty tuple

### 3.5 ActivityInterval Schema (Frontend & Backend)

Both schemas include optional fields **not collected by UI**:

```typescript
// frontend/src/types/timeline.ts:43-46
feasible_window?: TimeWindow | null;
commute_mode?: CommuteMode | null;
indoor_scenario_id?: string | null;
```

```python
# backend/app/schemas/timeline.py:62-64
feasible_window: Optional[TimeWindow] = Field(None)
commute_mode: Optional[CommuteMode] = Field(None)
indoor_scenario_id: Optional[str] = Field(None)
```

### 3.6 RoutineEditor (`frontend/src/components/planner/RoutineEditor.tsx`)

Collects only: category, environment, start/end times, `is_fixed`, split
**Does not collect**: `feasible_window`, `commute_mode`, `indoor_scenario_id`, budget, move options

### 3.7 Schedule Response Schema (Prompt 11B)

`ProposedScheduleResult` includes additive `schedule` object with `proposed: null` when optimizer inputs unsupported (architecture.md lines 265-267). Frontend `isPlanResponse` ignores additive field.

---

## 4. Level 1: Constraint-Only Feasibility Scheduling

### 4.1 Definition (Recap)

Answers only: *"Can these adult-confirmed activities be arranged within the user's explicitly supplied constraints while preserving fixed commitments?"*

**Must NOT answer/imply:** cleaner/safer time, pollution exposure reduction, medical safety, AQI/GRAP-driven moves, optimized clean-air plan.

**Required label:** `FEASIBILITY_ONLY` (or equivalent unambiguous status)

**Prohibited outputs:** exposure claims, reduction percentages, emissions claims, evidence receipts implying environmental benefit.

### 4.2 Current Implementation Assessment

| Question | Finding |
|----------|---------|
| Deterministic scheduling algorithm independent of exposure? | **No** — optimizer (`optimize_routine`) is coupled to exposure calculation, AQI, policy, concentration profiles. No standalone constraint-only scheduler exists. |
| Coupled to complete 24-hour concentration profiles, AQI, policy, claims? | **Yes** — `optimize_routine` returns `UNAVAILABLE` if any gate fails (data, AQI, policy, indoor, action, budget). |
| Can produce schedule using only household constraints? | **Not currently** — requires complete `PlanningData` with concentration profiles for every environment/hour. |
| Output preserves activity identity, category, environment, duration, fixed status? | **Yes** — `_swap_schedule` preserves all interval fields and IDs; `validate_proposed_schedule_preserves_fixed` enforces fixed commitments. |
| Feasible windows represented and enforced? | **In schema only** — `feasible_window` exists in `ActivityInterval` but optimizer requires it (`_make_candidates` line 324-326). Not collected by UI. |
| Swaps/moves explicit and bounded? | **Yes** — hour-aligned swaps within feasible windows; destination must have same duration, be adjustable, and its window must contain source's original interval. |
| Deterministic for identical inputs? | **Yes** — pure Python, stable sort by score/conservative benefit/feasibility/candidate_id. |

### 4.3 Current Input Readiness

**Frontend sends (App.tsx:251-254):** `move_options: []`, `household_budget_inr: 0`

**Schema supports but UI does not collect:**
- `feasible_window` (TimeWindow)
- `commute_mode` (CommuteMode enum)
- `indoor_scenario_id` (string)
- `move_options` with `cost_inr`, `cost_evidence_id`, `practical_feasibility`, `action_ids`, `eligibility_confirmed`, `avoided_vehicle_km`, etc.
- `household_budget_inr`

**Minimum adult-confirmed fields for constraint-only scheduler:**
1. Stable `interval_id`
2. Activity category/type
3. Original start/end (duration)
4. Fixed vs adjustable (`is_fixed`)
5. User-confirmed feasible windows (`feasible_window`)
6. Environment (for swap semantics)
7. Explicitly permitted move/swap options (`move_options` referencing `interval_id`)
8. Ordering/dependency constraints (implicit in timeline contiguity)
9. Budget (for cost suitability gate)

**Privacy compliance:** No child names, school routes, exact addresses, medical diagnoses, GPS trails — schema already avoids these.

### 4.4 Safe Output Semantics

| Requirement | Specification |
|-------------|---------------|
| **Result label** | `FEASIBILITY_ONLY` (new enum value in `OptimizerResultStatus` or separate response type) |
| **Permitted fields** | Baseline timeline, proposed timeline (if feasible), activity diff, feasibility reasons, constraint references |
| **Prohibited fields** | `claim_inputs`, `exposure_benefit`, `sustainability`, `cost_suitability` (unless budget-only), `TransportImpact`, numerical exposure claims, reduction percentages, evidence receipts, claim IDs |
| **API separation** | New endpoint `POST /api/v1/schedules/feasibility` or distinct `schedule_type: "FEASIBILITY_ONLY"` in response |
| **Offline/Air Card** | Must not enter claim registry, evidence receipts, shareable Air Card, or validated-plan cache |

### 4.4 Level 1 Conclusion: **IMPLEMENTABLE_AFTER_INPUT_UI**

**Reasoning:**
- No material scientific dependency exists — purely algorithmic constraint satisfaction
- Core swap logic, fixed-commitment preservation, feasible-window enforcement already implemented in `_make_candidates`, `_swap_schedule`, `validate_proposed_schedule_preserves_fixed`
- **Missing:** (a) Adult-confirmed input UI for feasible windows, commute mode, indoor scenario, budget, move options; (b) Clean architectural separation — either a new `FeasibilityScheduler` class or explicit `mode: "FEASIBILITY_ONLY"` flag in optimizer that bypasses all environmental gates
- **Not AVAILABLE_NOW** — input contract incomplete, no separate scheduler boundary
- **Not BLOCKED** — no scientific/evidence prerequisite; purely engineering/UI work

---

## 5. Level 2: Trip-Level Exposure Scenario Comparison

### 5.1 Subcase 2a: Outdoor Time-Window Comparison (Open-Meteo)

**Prompt 11C Findings (provider-probe-results.json, open-meteo-spatial-grid.json, outdoor-data-assessment.md):**

| Factor | Finding |
|--------|---------|
| Live accessibility | HTTP 200, 72 hourly intervals, current PM2.5 163 µg/m³ (18 min old) |
| Provenance | `Modelled` (current), `Forecast` (future) — **never** `Observed` |
| Spatial resolution | ~45 km CAMS Global grid (not 11 km) |
| Spatial uniqueness | 5 Delhi localities → **2 unique PM2.5 series** (4 identical, south Delhi differs) |
| Temporal resolution | API emits hourly; **native cadence conflict**: docs say 3-hourly interpolated, provider table says hourly — **unresolved** |
| Licence | Data: CC BY 4.0 (attribution required); Free API: non-commercial; Commercial/self-hosted: **unresolved** |
| Quality assurance | Unknown — no station-level accuracy validation |

**Assessment:**

| Target | Verdict | Reasoning |
|--------|---------|-----------|
| **Exploratory modelled scenario** | **EXPLORATORY_ONLY** | Hourly model output available with explicit provenance (`Modelled`/`Forecast`), grid disclosure, non-commercial terms. Must be labelled `EXPLORATORY_MODELLED_SCENARIO`. |
| **Trip-level exposure proxy** | **EXPLORATORY_ONLY** | Can compute `Σ(Cᵢ × hours)` for a trip window using model values, but proxy inherits all model limitations (grid coarseness, unverified cadence, no QA). Must not be called "exposure reduction". |
| **Validated trip-level exposure comparison** | **BLOCKED** | Requires station observations, verified native resolution, quality assurance, and spatial discrimination — none available. |

**Key constraint:** Five localities collapse to 2 unique series; cannot distinguish departure windows at neighbourhood scale. Hourly API output ≠ verified native hourly model resolution.

### 5.2 Subcase 2b: Commute Mode/Route Comparison

**Evidence status:** **BLOCKED**

| Missing Evidence | Status |
|------------------|--------|
| Route-level concentration models | Not registered |
| In-vehicle microenvironment factors (cabin filtration, recirculation) | Not in source registry or action library |
| Mode-specific concentration multipliers | Not in source registry; `action_library.json` has transport actions but no concentration factors |
| Cabin filtration efficiency data | Not registered |
| Emission factors (`emission_factors: {}` in optimizer_config.json) | Empty |
| Route evidence / GPS traces | Prohibited by privacy rules (IDEATION.md) |

**Verdict: BLOCKED** — No evidence chain exists. Cannot invent mode-specific multipliers (AGENTS.md §6.4).

### 5.3 Subcase 2c: Observed Station-Based Trip Comparison

**Prompt 11C result:** **BLOCKED**

| Prerequisite | Status |
|--------------|--------|
| Authenticated CPCB/data.gov.in station data | Keyless 400; key required, schema unverified |
| OpenAQ v3 measurements | 401 Unauthorized; no station/sensor mapping verified |
| Verified station/sensor mapping to VAYU localities | Not obtained |
| Complete pollutant set with 16 valid hours | Not obtained |
| CPCB AQI method from live station data | Fixture only |

**Exact prerequisite chain:**
1. Obtain `DATA_GOV_IN_API_KEY` and/or `OPENAQ_API_KEY`
2. Capture successful authenticated response with verified JSON schema
3. Map station IDs to VAYU localities with verified coordinates
4. Establish 16+ valid hourly observations per pollutant
5. Verify CPCB averaging periods and units per pollutant
6. Implement live `PlanningData` builder with `Observed` provenance

**Verdict: BLOCKED** — No live station observation obtained; keyless probes failed.

### 5.4 Subcase 2d: Indoor/Outdoor Trip Intervals

**Evidence status:** **BLOCKED**

| Missing Evidence | Status |
|------------------|--------|
| Reviewed indoor factor set (low/central/high) | `indoor_scenario_registry.json`: `unavailable`, empty |
| Delhi household PM2.5 I/O factors with clean-home baseline | Indoor-evidence-review.md: literature small, setting-specific, source-heavy; no defensible factor set |
| Indoor source separation from infiltration | Not supported by current literature (indoor-evidence-review.md §1) |
| Indoor measurement validation | No independent indoor monitor comparison |
| Purifier effectiveness factors | Vyas/Agarwal evidence is action evidence, not baseline factor |

**Verdict: BLOCKED** — Cannot borrow unsupported residential factors (AGENTS.md §6.4, IDEATION.md §2.4).

### 5.5 Level 2 Summary Table

| Subcase | Readiness | Permitted Terminology | Prohibited Claims |
|---------|-----------|----------------------|-------------------|
| 2a Outdoor time-window (Open-Meteo) | **EXPLORATORY_ONLY** | "Exploratory modelled scenario", "modelled concentration-time proxy" | "Validated exposure reduction", "personal exposure reduction", "health benefit" |
| 2b Commute mode/route | **BLOCKED** | — | Any commute comparison claim |
| 2c Observed station trip | **BLOCKED** | — | Any station-observed trip claim |
| 2d Indoor/outdoor trip | **BLOCKED** | — | Any indoor exposure claim |

---

## 6. Level 3: Full 24-Hour Household Exposure Comparison

### 6.1 Requirement-by-Requirement Matrix

| # | Requirement | Current Evidence | Implementation Status | Sufficient? | Missing Prerequisite | Safe Interim Behaviour |
|---|-------------|------------------|----------------------|-------------|----------------------|------------------------|
| 1 | Complete 24-hr outdoor PM2.5 series | Open-Meteo 72 intervals (modelled) | Available via forecast | **CONDITIONAL** — model only | Verified native 60-min cadence, QA | Label `Modelled`/`Forecast`; disclose grid |
| 2 | Temporal resolution & native cadence | API hourly; docs say 3-hr interpolated | Unresolved | **BLOCKED** | Authoritative source on CAMS native step | Do not claim verified 60-min native resolution |
| 3 | Spatial suitability | 5 localities → 2 unique series | **BLOCKED** for locality-specific | **BLOCKED** | Higher-res model or station obs | Disclose ~45 km grid; no locality claims |
| 4 | Authenticated station obs / approved modelled-only | None live; keyless 400/401/410 | **BLOCKED** | **BLOCKED** | Auth keys + verified schema + mapping | Model-only with explicit disclosure |
| 5 | Indoor low/central/high assumptions | Registry `unavailable`, empty | **BLOCKED** | **BLOCKED** | Reviewed Delhi household factor set | Abstain; no indoor concentration |
| 6 | Indoor source conditions & applicability | Literature: cooking, biomass, incense major sources | No registry | **BLOCKED** | Reviewed scenario definitions | Capture combustion flags; abstain |
| 7 | Indoor model validation | Level 2 model "Unvalidated" | No validation | **BLOCKED** | Independent indoor monitor comparison | Label Unvalidated; abstain |
| 8 | Multi-pollutant AQI / National AQI | PM2.5/PM10 only from Open-Meteo | AQI engine exists but no live data | **BLOCKED** | 3+ pollutants, 16 valid hrs, station data | No AQI from PM2.5 alone |
| 9 | Current GRAP verification | Manual order list only; no API | Policy engine skips GRAP rows | **CONDITIONAL** (manual) | Automated current-stage API or documented process | Manual re-check before display; no inference |
| 10 | Adult-confirmed complete timeline | Schema exists; UI collects baseline only | Timeline validation complete | **CONDITIONAL** | Feasible windows, commute, indoor scenario | Accept baseline only; abstain |
| 11 | Adult-confirmed feasible move options | Schema fields exist; UI **does not collect** | `move_options: []` sent | **BLOCKED** | Feasible-window UI, budget, move-option builder | Abstain; no optimizer call |
| 12 | Comparable baseline/proposed coverage | Validator requires complete 24-hr both sides | Validator enforces | **CONDITIONAL** | Move options + complete profiles | Abstain if incomplete |
| 13 | Emission factors (if sustainability) | `emission_factors: {}` | Empty | **BLOCKED** | Reviewed CO₂e factors per mode | Sustainability scoring unavailable |
| 14 | Claim issuance, provenance, validation | Engine exists; validator exists | Fixture tests only | **CONDITIONAL** | Live validated inputs | No live claims minted |
| 15 | Licensing/attribution per source | Open-Meteo CC BY 4.0 (non-commercial); others unresolved | Source registry documents | **CONDITIONAL** | Commercial terms, OpenAQ per-station, data.gov.in terms | Attribution mandatory; non-commercial only |

### 6.2 Can Level 3 Be Narrowed Safely?

| Candidate Scope | Excluded Intervals/Claims | Verdict |
|-----------------|---------------------------|---------|
| **Outdoor-activity-only comparison** | All indoor/commute intervals excluded; no full-day claim | **BLOCKED** — still requires validated trip-level comparison (2a = EXPLORATORY_ONLY) and adult move options |
| **Commute-only comparison** | All non-commute intervals excluded | **BLOCKED** — no commute evidence (2b BLOCKED) |
| **Non-numerical schedule recommendation** | No exposure numbers; only feasible schedule | **= Level 1** (IMPLEMENTABLE_AFTER_INPUT_UI) — not a Level 3 capability |
| **Modelled outdoor context + deterministic abstention** | No proposed schedule, no exposure numbers | **Already implemented** — current public route behaviour |

**No narrowed Level 3 scope is scientifically defensible without indoor estimates or validated trip comparisons.**

### 6.3 Level 3 Conclusion: **BLOCKED**

**Independent blocking dependencies (each sufficient alone):**
1. No reviewed indoor factor set (registry empty)
2. No authenticated multi-pollutant station data for National AQI
3. No automated current GRAP stage API; manual only
4. No adult-confirmed move options / feasible windows / budget
5. No emission factors for sustainability
6. Open-Meteo native cadence & commercial terms unresolved
7. Source registry URL defects uncorrected
8. No indoor model validation

**Each dependency is independent** — resolving one does not unblock Level 3.

---

## 7. Cross-Level Comparison

| Dimension | Level 1: Constraint-Only | Level 2a: Outdoor Modelled | Level 2b: Commute | Level 2c: Station Trip | Level 2d: Indoor/Outdoor | Level 3: Full 24-hr |
|-----------|--------------------------|----------------------------|-------------------|------------------------|--------------------------|---------------------|
| **User question** | "Can my activities fit in my windows?" | "What if I shift this trip to another hour?" | "Is metro cleaner than bike?" | "How does station obs compare?" | "Indoor vs outdoor for this trip?" | "What's my full-day exposure change?" |
| **Inputs required** | Feasible windows, fixed commitments, budget | Open-Meteo forecast (modelled) | Route/mode factors, in-vehicle data | Authenticated station obs + mapping | Indoor factors + outdoor model | All of the above + AQI/GRAP |
| **Existing code** | Swap logic in optimizer (coupled) | Exposure engine + Open-Meteo adapter | None | Optimizer + exposure engine (needs data) | Exposure engine (needs indoor factors) | Full stack (blocked) |
| **Evidence readiness** | N/A (algorithmic) | EXPLORATORY_ONLY | BLOCKED | BLOCKED | BLOCKED | BLOCKED |
| **Frontend readiness** | Schema fields exist; **no UI** | Open-Meteo adapter live | No UI, no data | No UI, no data | No UI, no data | Partial (baseline only) |
| **API readiness** | Optimizer exists (coupled) | `/forecast` endpoint | No endpoint | No endpoint | No endpoint | `/plans` abstains |
| **Permitted output** | `FEASIBILITY_ONLY` schedule | `EXPLORATORY_MODELLED_SCENARIO` | — | — | — | `VALIDATED_24H_HOUSEHOLD_PLAN` |
| **Prohibited claims** | Any exposure/health/safety | "Validated reduction", health benefit | Any commute comparison | Any station trip claim | Any indoor exposure claim | Any unsupported claim |
| **Safe fallback** | Deterministic abstention | Label `EXPLORATORY_MODELLED_SCENARIO` | Abstain | Abstain | Abstain | Deterministic abstention |
| **Readiness** | **IMPLEMENTABLE_AFTER_INPUT_UI** | **EXPLORATORY_ONLY** | **BLOCKED** | **BLOCKED** | **BLOCKED** | **BLOCKED** |
| **Next prerequisites** | Input UI + scheduler separation | Licence resolution, cadence doc | Route/vehicle data + factors | Auth keys + station mapping | Indoor factor set + validation | All 8 independent blockers |

---

## 8. Permitted and Prohibited Claims

| Capability | Permitted Terminology | Prohibited Claims |
|------------|----------------------|-------------------|
| **Level 1 (FEASIBILITY_ONLY)** | "Feasible schedule within your constraints", "Fixed commitments preserved", "Adjustable activities arranged" | Any exposure reduction %, health benefit, safety improvement, pollution claim, AQI/GRAP-driven move, "optimized" |
| **Level 2a (EXPLORATORY_ONLY)** | "Exploratory modelled scenario", "Modelled concentration-time proxy for trip window", "Open-Meteo CAMS Global grid, ~45 km" | "Validated exposure reduction", "Personal exposure reduction", "Health benefit", "Cleaner time", "Station observation" |
| **Level 2b/2c/2d** | — (BLOCKED) | Any claim |
| **Level 3** | — (BLOCKED) | Any claim |

**Universal prohibitions (AGENTS.md §6.3, §6.5, IDEATION.md §2.4):**
- Never describe concentration-time proxy as inhaled dose, personal dose, or medical risk
- Never calculate National AQI from PM2.5 alone
- Never infer GRAP stage from AQI or EWS label
- Never claim expert review without actual reviewer
- Never recommend unsafe window closure (CO risk) or ozone-generating purifiers
- No model-written numerical impact claims

---

## 9. Proposed Status Semantics and API Boundary Recommendations

### 9.1 Proposed Plan/Schedule Status Enum

```python
class ScheduleResultStatus(str, Enum):
    VALIDATED_24H_HOUSEHOLD_PLAN = "validated_24h_household_plan"    # Level 3
    VALIDATED_TRIP_COMPARISON = "validated_trip_comparison"          # Level 2 validated
    EXPLORATORY_MODELLED_SCENARIO = "exploratory_modelled_scenario"  # Level 2a
    FEASIBILITY_ONLY = "feasibility_only"                             # Level 1
    ABSTAINED = "abstained"                                           # Gates failed, reasons given
    UNAVAILABLE = "unavailable"                                       # Provider/data missing
```

**Current `OptimizerResultStatus`** has `RANKED`, `NO_FEASIBLE_ALTERNATIVE`, `UNAVAILABLE` — insufficient granularity.

### 9.2 API Boundary Recommendations

| Capability | Recommended Approach |
|------------|---------------------|
| **Level 1** | New endpoint `POST /api/v1/schedules/feasibility` returning `FeasibilityScheduleResult` with `status: "FEASIBILITY_ONLY"`, no claim_inputs, no exposure fields. Reuses swap logic via new `FeasibilityScheduler` service. |
| **Level 2a** | Extend `/api/v1/forecast` or new `/api/v1/scenarios/trip` returning `ExploratoryTripScenario` with explicit `provenance: "Modelled"`, `status: "EXPLORATORY_MODELLED_SCENARIO"`, no claim issuance. |
| **Level 2b/2c/2d** | No endpoint until evidence ready. |
| **Level 3** | Existing `/plans` with `schedule.status: "VALIDATED_24H_HOUSEHOLD_PLAN"` — only when all gates pass. |

**Outputs that must NEVER enter:**
- **Numerical claim registry**: Any `FEASIBILITY_ONLY` or `EXPLORATORY_MODELLED_SCENARIO` result
- **Evidence receipts**: Only for `VALIDATED_*` results
- **Shareable Air Card**: Only `VALIDATED_*` with live, non-fixture, PM2.5, approved source terms
- **Offline validated-plan cache**: Only `VALIDATED_24H_HOUSEHOLD_PLAN`

### 9.3 Scheduler Separation Recommendation

**Option A (Recommended):** New `FeasibilityScheduler` service in `backend/app/services/feasibility_scheduler.py` — pure constraint satisfaction, no exposure/AQI/policy imports. Reuses `_make_candidates`, `_swap_schedule`, `validate_proposed_schedule_preserves_fixed` via shared utility module.

**Option B:** Add `mode: Literal["FEASIBILITY_ONLY", "FULL_OPTIMIZATION"]` to `OptimizerRequest` and gate all environmental checks behind `mode != "FEASIBILITY_ONLY"`. Simpler but risks accidental coupling.

**Recommendation:** **Option A** — cleaner architectural boundary, explicit separation of concerns, easier testing, no risk of accidental environmental gate bypass.

---

## 10. Current Golden Path Recommendation

**Today's honest golden path (no new code required):**

1. **Locality selection** → Open-Meteo forecast/context (labelled `Modelled`/`Forecast`, ~45 km grid)
2. **Adult-confirmed baseline routine** (24-hr timeline, fixed/adjustable, no feasible windows)
3. **Deterministic abstention** → `proposed: null`, `status: "not_generated"`, typed reason codes (indoor unavailable, AQI unavailable, policy unverified, move options empty)
4. **NCDC advisory guidance** displayed when AQI category available (source-checked)
5. **GRAP context** — manual order display with "recheck required" caveat
6. **Indoor Action Library** — source-checked entries, `not_assessed` applicability, user-reported completion (no exposure numbers)
7. **Air Card sharing** — only live Open-Meteo PM2.5 with attribution (source-gated)
8. **Offline shell** — stale-labelled cached context, no plan caching

**This is the complete safe product today.** No exposure claims, no proposed schedule, no validated plan.

---

## 11. Explicit Blockers and Next Prerequisites

| Blocker | Category | Prerequisite | Owner/Action |
|---------|----------|--------------|--------------|
| No adult-confirmed feasible windows / move options / budget | Input Contract | `RoutineEditor` UI for `feasible_window`, `commute_mode`, `indoor_scenario_id`, budget; `move_options` builder | Frontend |
| No reviewed indoor factor set | Scientific Evidence | Primary Delhi household studies with clean-home baseline, seasonal/activity separation, independent validation | Evidence Review |
| No authenticated station observations | Data Access | `DATA_GOV_IN_API_KEY`, `OPENAQ_API_KEY`; verified schema + station mapping | Infrastructure / Partnerships |
| No automated GRAP current-stage API | Policy Data | Official CAQM real-time status API or documented manual process with SLA | Policy |
| No emission factors | Sustainability | Reviewed CO₂e factors per vehicle type/mode; registered in `optimizer_config.json` | Evidence/Config |
| Open-Meteo native cadence unresolved | Model Verification | Authoritative CAMS Global native timestep confirmation | Model Verification |
| Open-Meteo commercial terms unresolved | Licensing | Written licence decision for commercial/self-hosted use | Legal/Compliance |
| Source registry URL defects | Source Integrity | Apply documented corrections (CPCB TLS, CDC 404, CAQM SPA, Delhi Gazette TLS) | Registry Maintenance |

**No single prerequisite unblocks Level 3 — all are independent.**

---

## 12. Decision Record Recommendation for Prompt 11D.6

**Proposed DEC-044: Planning Capability Feasibility — Level 1 Path Forward**

- **Date:** 2026-11-27
- **Context:** Prompt 11D.1 investigation complete. Level 1 (constraint-only) is implementable after input UI and scheduler separation; Level 2a exploratory only; Levels 2b/2c/2d/3 blocked.
- **Decision:**
  1. **Do not reopen Prompt 11B** — full validated planner remains BLOCKED (DEC-043 stands).
  2. **Authorize Level 1 implementation** as a separately labelled `FEASIBILITY_ONLY` capability with new `FeasibilityScheduler` service and `POST /api/v1/schedules/feasibility` endpoint, contingent on adult-confirmed input UI completion.
  3. **Authorize Level 2a exploratory endpoint** (`EXPLORATORY_MODELLED_SCENARIO`) for Open-Meteo trip-window comparison, contingent on Open-Meteo commercial licence resolution and explicit labelling.
  4. **Maintain BLOCKED status** for Level 2b/2c/2d and Level 3 until each independent prerequisite is met.
  4. **Add `ScheduleResultStatus` enum** with `FEASIBILITY_ONLY`, `EXPLORATORY_MODELLED_SCENARIO`, `VALIDATED_TRIP_COMPARISON`, `VALIDATED_24H_HOUSEHOLD_PLAN` to prevent semantic confusion.
  5. **Prohibit** any `FEASIBILITY_ONLY` or `EXPLORATORY_MODELLED_SCENARIO` output from entering claim registry, evidence receipts, Air Card, or offline validated-plan cache.
- **Evidence:** This report, Prompt 11C evidence catalogue, current optimizer/orchestration code.
- **Reversibility:** Reversible if evidence landscape changes; each blocker independently reversible.

---

## Files Created / Governance Updated

| File | Action |
|------|--------|
| `docs/data-readiness/planning-capability-feasibility-11d1.md` | **Created** — this report |
| `docs/EXECUTION_STATE.md` | **Updated** — Phase 11D.1 added to tracker; 11D.1 status recorded |
| `docs/DECISION_LOG.md` | **Updated** — DEC-044 appended (pending final wording) |
| `docs/OPEN_QUESTIONS.md` | **Updated** — Section 17 added with 11D.1 findings and updated blocker list |

**No production code, APIs, registries, configuration, tests, or provider data were changed.**

---

## Final Confirmation

| Item | Confirmation |
|------|--------------|
| Investigation complete | **Yes** — all required files inspected, cross-checked, documented |
| Level 1 readiness | **IMPLEMENTABLE_AFTER_INPUT_UI** |
| Level 2a readiness | **EXPLORATORY_ONLY** |
| Level 2b readiness | **BLOCKED** |
| Level 2c readiness | **BLOCKED** |
| Level 2d readiness | **BLOCKED** |
| Level 3 readiness | **BLOCKED** (8 independent blockers) |
| Constraint-only schedule independently & safely implementable? | **Yes** — after input UI + scheduler separation; no scientific dependency |
| Any trip-level comparison currently callable "validated"? | **No** — all Level 2 subcases BLOCKED or EXPLORATORY_ONLY |
| Why full-day household planning impossible? | 8 independent blockers (indoor factors, station data, AQI, GRAP, move options, emission factors, Open-Meteo cadence/licence, source registry) — each sufficient alone |
| Files created | `docs/data-readiness/planning-capability-feasibility-11d1.md` |
| Governance files updated | `EXECUTION_STATE.md`, `DECISION_LOG.md`, `OPEN_QUESTIONS.md` |
| No production code/APIs/registries/config/tests/provider data changed | **Confirmed** |
| Prompt 11B remains BLOCKED | **Confirmed** (DEC-043 stands) |
| Prompt 11D.2 not started | **Confirmed** |
| Investigation stage status | **PASS** (investigation complete; not to imply planning functionality ready) |

---

**End of Report**  
*Generated under Prompt 11D.1 — Architecture and Readiness Decisions*  
*Evidence-led, read-only investigation. No production changes made.*