# VAYU — Evidence Methodology & Indoor Exposure Framework

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Document Version:** 2.0.0  
**Status:** Indoor factor modelling suspended pending evidence review  
**Last Updated:** 2026-11-24  
**Auditor:** Evidence-Systems Engineer & Public Health Safety Reviewer

---

## 1. Purpose & Core Principles

This document establishes the scientific, legal, and epidemiological evidence foundation governing VAYU's recommendation library, policy applicability engine, and exposure calculations. 

### Non-Negotiable Operating Principles:
1. **Evidence-Locked:** Every actionable recommendation, constraint, and safety exclusion must trace directly to a verified statutory document, public health advisory, or peer-reviewed study in `data/source_registry.json`.
2. **Honest Review Statuses:** Review statuses (`drafted`, `source-checked`, `expert-reviewed`) must be rigorously factual. Content verified against primary documentation is designated `source-checked`. No action may be claimed as `expert-reviewed` unless an accredited clinical or air-quality expert has formally completed and signed off on that review.
3. **No Fabricated Certainty:** Where empirical evidence demonstrates high variability (such as indoor/outdoor particulate ratios across different dwelling types), the system must emit low, central, and high scenario ranges or abstain from presenting single-point impact claims.
4. **Safety Exclusions Take Absolute Precedence:** Reducing outdoor particulate infiltration must never create indoor asphyxiation or toxic chemical hazards (e.g., carbon monoxide buildup from indoor heating or ozone generation from electronic cleaners).

---

## 2. Evidence Precedence Hierarchy

When evaluating policy applicability and generating counterfactual recommendations, the system enforces a strict 4-tier hierarchy:

```mermaid
flowchart TD
    Tier1["Tier 1: Statutory Orders & Binding Law<br>CAQM Act 2021 Orders, Delhi Gazette Notifications<br>Precedence: BINDING CONSTRAINTS"] --> Tier2["Tier 2: National Public Health Advisories<br>MoHFW / NCDC Health Advisories<br>Precedence: RECOMMENDATION SAFEGUARDS"]
    Tier2 --> Tier3["Tier 3: International Scientific Guidelines<br>WHO Global Air Quality Guidelines 2021<br>Precedence: BENCHMARKS & CONTEXT"]
    Tier3 --> Tier4["Tier 4: Peer-Reviewed Scientific Research<br>Published empirical studies in Indian dwellings & transit<br>Precedence: PARAMETER ESTIMATES & UNCERTAINTY BOUNDS"]
```

### Applicability Filtering Rule:
Before any Tier 1 statutory rule or Tier 2 advisory is enforced, the engine verifies that:
- **Jurisdiction matches:** An order issued for NCT of Delhi does not apply to non-NCR states.
- **Entity matches:** Statutory restrictions targeting construction sites, commercial transport fleets, or diesel generator sets (>19 kW) must **never** be translated into restrictions on individual households.
- **Activity matches:** Discretionary outdoor physical exertion restrictions (NCDC) apply to morning jogs and outdoor sports, but must **never** cancel an unavoidable essential work shift or fixed livelihood commute.

---

## 3. Indoor PM2.5 Modelling & Empirical Scenario Factor Framework

### 3.1 Current implementation status — unavailable

The previously listed numerical indoor/outdoor factor table is suspended and MUST NOT be used. Bibliographic review found the Goyal & Khare record was linked to an unrelated DOI; the corrected study is about naturally ventilated classrooms near traffic, not the named residential scenarios. The Massey citation was also linked to the wrong publication; the corrected residential study does not substantiate the prior scenario-specific low/central/high ranges. See data/source_registry.json registry version 1.0.1 and data/indoor_scenario_registry.json version 2.0.0.

The Level 1 calculation C_indoor = C_outdoor × F_I/O is implemented only as an evidence-gated interface. The production factor registry is empty and returns an explicit unavailable result. No low, central, or high indoor estimate may be emitted until factors are traceable to reviewed evidence whose population, indoor-source conditions, and temporal/scenario scope match the selected scenario. Scenario ranges are not confidence intervals absent calibration evidence.

### 3.2 Level 2 household-adjusted model — unavailable and unvalidated

No household-adjusted mass-balance implementation is enabled. Required inputs (room volume, ventilation/infiltration assumptions, purifier CADR, indoor source strength, and time-varying activity intervals) and a measurement comparison for calibration are not yet established. Outdoor station data can validate only outdoor inputs, not indoor predictions. Any future Level 2 model must be labelled **Unvalidated** until compared with appropriate indoor measurements.

## 4. Mandatory Public Health Safety Exclusions

The recommendation engine strictly enforces four non-negotiable safety filters prior to presenting any indoor or outdoor intervention:

### 4.1 Carbon Monoxide (CO) & Asphyxiation Safeguard
- **Rule:** If a household indicates the presence of unvented combustion heating (coal/charcoal angithi, kerosene heaters, wood stoves) or unvented gas cookers in living quarters, recommendations to "close windows" or "seal exterior gaps" are **STRICTLY PROHIBITED**.
- **Evidence:** Centers for Disease Control and Prevention (CDC) CO guidelines (`src_cdc_co_hazards_2022`). Incomplete hydrocarbon combustion in sealed enclosures generates lethal concentrations of odorless, colorless carbon monoxide within 60–120 minutes.
- **System Action:** If combustion heating is detected, the engine suppresses all window-closing actions and issues a prominent high-priority safety alert advising against indoor burning.

### 4.2 Absolute Prohibition of Ozone-Generating Air Cleaners
- **Rule:** Recommendations to purchase or operate electronic air cleaners that intentionally produce ozone ("ozone generators", "activated oxygen air purifiers", or uncertified corona-discharge ionizers) are **STRICTLY PROHIBITED**.
- **Evidence:** US EPA Indoor Environments Division (`src_epa_ozone_cleaners_2020`). Ground-level ozone is a severe pulmonary irritant causing bronchial constriction, exacerbating asthma, and permanently damaging alveolar tissues even at concentrations below industrial detection thresholds.
- **System Action:** Action Library item `act_in_005` explicitly mandates True HEPA mechanical filtration and contains a permanent prohibition warning against ozone devices.

### 4.3 Essential Commute & Work-Shift Preservation
- **Rule:** Advisories from NCDC recommending avoidance of outdoor exertion during Poor/Very Poor AQI must **never** be used to cancel essential fixed commitments such as workplace shifts, delivery shifts, or school commutes.
- **Evidence:** MoHFW/NCDC Advisory (`src_ncdc_advisory_2025`); CAQM GRAP Citizens Charter (`src_caqm_grap_2026`).
- **System Action:** Fixed activities marked by the user as non-flexible retain their scheduled timing. The engine instead evaluates feasible exposure minimization actions (e.g., N95 respirator usage `act_out_003`, Metro transit substitution `act_trans_001`, or vehicle cabin recirculation `act_trans_003`).

### 4.4 Certified Respirator Filtration Limits
- **Rule:** Masks must be specified as certified particulate respirators (N95 / FFP2 / KN95). Cloth bandanas, surgical masks, and loose handkerchiefs do not provide seal-dependent filtration against sub-micron PM2.5 and must not be presented as high-efficiency protective solutions.
- **Medical Disclaimer:** Respirator advice must note that individuals with severe chronic obstructive pulmonary disease (COPD) or cardiovascular compromise should consult their healthcare provider if breathing resistance causes discomfort.

---

## 5. Machine-Checkable CAQM GRAP Three-State Architecture

In compliance with `IDEATION.md`, CAQM Graded Response Action Plan (GRAP) orders are handled under a three-state integrity model:

```mermaid
stateDiagram-v2
    [*] --> Automated: Official structured endpoint active
    [*] --> TeamEntered: Official order transcribed with audit trail
    [*] --> CouldNotVerify: Neither source verified
    
    Automated --> ActiveRules: Evaluated by Policy Engine
    TeamEntered --> ActiveRules: Evaluated by Policy Engine
    CouldNotVerify --> FallbackRules: Safe fallback (NCDC public health baseline)
```

1. **State 1 — Automated Retrieval:** Activated only if CAQM exposes an authenticated, verified machine-readable JSON feed. The retrieval timestamp and endpoint URL are preserved.
2. **State 2 — Team-Entered Official Order:** Transcribed from an official statutory order published by CAQM (e.g. `CAQM/Dir/2026/GRAP-01`). The entry in `data/policy_registry.json` must record:
   - Order Number & Issuance Date
   - Transcriber / Verifier Identity
   - Exact Verification Source URL
   - Effective Start and End Dates
   - Explicit prohibition: Never label a team-entered order as a live automated feed.
3. **State 3 — Could Not Verify:** If an order has expired and no new official order can be confirmed, the system enters the explicit state: *"Current GRAP status could not be verified."*
   - **Invariant:** The application must **NEVER** infer or guess the active GRAP stage from current AQI numbers.

---

## 6. What This Evidence Base Supports vs What It Refuses to Support

| System Capability | Supported by Evidence Base | Refused / Prohibited by System |
| :--- | :--- | :--- |
| **Exposure Metric** | PM2.5 Concentration-Time Exposure Proxy ($\mu g \cdot h / m^3$) | Inhaled biological dose, lung deposition fraction, or clinical health risk scores |
| **Comparisons** | Baseline vs Proposed daily exposure proxy with scenario uncertainty ranges | Single-point percentage claims when 24h coverage or indoor assumptions are incomplete |
| **Indoor Interventions** | Sourced scenario ranges for closed windows, HEPA filtration, and kitchen exhaust | Synthetic universal indoor multipliers; room sealing with active combustion |
| **Transport** | Mode comparison (Metro vs Car AC vs Auto) and avoided vehicle-km | Claims that a single household's commute choice reduces city-wide AQI |
| **Policy** | Machine-checkable applicability to specific entities and activities | Generalizing commercial construction or diesel truck bans to domestic households |
| **Air Quality** | CPCB National AQI sub-indices and Open-Meteo forecasts | Calculating India National AQI from PM2.5 alone; treating Open-Meteo as Observed station data |
