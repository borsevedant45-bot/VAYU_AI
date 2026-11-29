# VAYU — Requirements Traceability Matrix

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Standard:** Complete Lifecycle Traceability (IDEATION.md -> Architecture -> Code -> Verification)  
**Last Updated:** 2026-11-24

This document maps every core requirement from [IDEATION.md](file:///c:/Users/VEDANT/OneDrive/Desktop/aarya%20project/VAYU_AI/IDEATION.md) and [AGENTS.md](file:///c:/Users/VEDANT/OneDrive/Desktop/aarya%20project/VAYU_AI/AGENTS.md) to its priority classification, responsible planned module, execution phase, and acceptance test criteria.

---

## 1. Prioritization Framework (MoSCoW)

- **MUST (M):** Mandatory for Hackathon MVP and golden path evaluation. Non-negotiable.
- **SHOULD (S):** Important features planned for release candidate readiness.
- **COULD (C):** High-value supporting demonstrations if prerequisites and time permit.
- **WON'T (W):** Explicitly excluded from MVP scope to prevent architectural bloat and privacy violations.

---

## 2. Requirements Traceability Matrix

| Req ID | Priority | Description & Invariants | IDEATION Section | Planned Module / File | Phase | Acceptance Evidence & Test Criteria |
| :--- | :---: | :--- | :--- | :--- | :---: | :--- |
| **REQ-CORE-01** | **MUST** | **Complete 24-Hour Timeline Domain:** Normalized 1,440-minute day, no missing/overlapping intervals, fixed vs adjustable commitments, midnight split handling. | Sec 2.4 | `backend/app/schemas/timeline.py`<br>`backend/app/services/timeline.py` | Phase 04 | Unit tests pass for 1440-minute exact coverage, midnight wrap, overlap rejection, gap rejection, and fixed activity preservation. |
| **REQ-CORE-02** | **MUST** | **Deterministic Exposure Model:** Calculate concentration-time exposure proxy $E_{day} = \sum C_i t_i$ ($\mu g \cdot h / m^3$). Trip vs daily reduction separated. | Sec 2.4, 6.4 | `backend/app/intelligence/exposure/` | Phase 07 | Mathematical golden tests pass: Trip reduction = 30%, Day reduction = 2.4%. Zero-denominator and missing-interval abstentions pass. |
| **REQ-CORE-03** | **MUST** | **Indoor Scenario Estimation:** Level 1 $F_{I/O}$ factor ranges based on reviewed Indian literature; combustion screening; Level 2 first-order differential model labelled Unvalidated. | Sec 2.4, 4.2 | `backend/app/intelligence/exposure/indoor.py` | Phase 07 | Low/central/high ranges emitted; combustion hazard suppresses reduced ventilation advice; Unvalidated status rendered. |
| **REQ-CORE-04** | **MUST** | **CPCB National AQI Calculation:** Multi-pollutant sub-indices, 24h averaging rules, minimum 3 pollutants including PM2.5/PM10. Never calculate AQI from PM2.5 alone. | Sec 3.3, 6.4 | `backend/app/intelligence/aqi/` | Phase 06 | Rejects single-pollutant AQI calculation; validates averaging periods; unit conversion tests (CO $\mu g/m^3 \leftrightarrow mg/m^3$) pass. |
| **REQ-CORE-05** | **MUST** | **Deterministic Policy & GRAP Engine:** CAQM GRAP 3-state evaluation (automated, manual order, unverified); MoHFW/NCDC advisory constraints; preserve essential commutes. | Sec 3.4, 6.4 | `backend/app/policies/` | Phase 06 | Identical input yields identical policy state; unverified GRAP handled safely; Poor AQI eliminates discretionary exertion without dropping work commute. |
| **REQ-CORE-06** | **MUST** | **Action Library v1:** 20–30 curated, source-backed interventions with preconditions, exclusions, safety flags, and Hindi translations. | Sec 6.3 | `data/action_library.json`<br>`data/source_registry.json` | Phase 02 | Schema validation passes; every active action references valid evidence ID; review statuses strictly honest (drafted/source-checked/expert-reviewed). |
| **REQ-CORE-07** | **MUST** | **Deterministic Routine Optimizer:** Generate feasible alternative windows; apply hard constraints before weighted scoring; preserve fixed activities. | Sec 3.5 | `backend/app/intelligence/optimizer/` | Phase 08 | Optimization is 100% deterministic in pure Python; ranking preserves hard safety constraints; low/central/high uncertainty propagated. |
| **REQ-CORE-08** | **MUST** | **Server-Minted Claim Registry & Receipts:** Numerical claims created server-side with claim IDs; evidence receipts generated; LLM prohibited from authoring numbers. | Sec 3.7 | `backend/app/intelligence/claims/` | Phase 09 | Frontend renders numbers exclusively from claim objects; claim schema validation passes; receipt metadata contains full provenance. |
| **REQ-CORE-09** | **MUST** | **Independent Claim & Output Validator:** Verify response schemas, approved action IDs, backend claim existence, unit consistency, and prose-number prohibition. | Sec 3.7 | `backend/app/intelligence/validator/` | Phase 09 | Validator rejects fabricated numbers in model prose, unknown action IDs, or expired policies; triggers template fallback. |
| **REQ-CORE-10** | **MUST** | **Deterministic Abstention Service:** Pre-registered refusal rules for distant stations, stale readings, missing forecasts, uncalibrated indoor scenarios. | Sec 3.8 | `backend/app/intelligence/abstention.py` | Phase 09 | Identical inputs produce identical refusal codes; refusal reasons surfaced cleanly in UI without fabricated fallbacks. |
| **REQ-CORE-11** | **MUST** | **Provider-Independent ModelGateway & No-LLM Mode:** Clean abstraction over external LLMs; fully functional template fallback mode without API keys. | Sec 3.6 | `backend/app/intelligence/planner/` | Phase 10 | Golden path completes 100% offline or without API key using deterministic templates; external provider verified against terms before use. |
| **REQ-CORE-12** | **MUST** | **Air Data Provider Integration:** Normalization of station observations and forecasts; strict provenance tracking (`Observed`, `Forecast`, `Modelled`). | Sec 3.3 | `backend/app/integrations/` | Phase 05 | Preserves provider, coordinates, timestamp, units; model-derived conditions never labelled as Observed; timeouts/retries bounded. |
| **REQ-CORE-13** | **MUST** | **Core Frontend Experience (PWA):** Calm environmental intelligence UI (deep teal/soft blue); Today's Air, 24h Plan, Impact Lab screens. | Sec 4.1, 4.2 | `frontend/src/features/` | Phase 12 | Responsive layout; clear provenance tags; visible non-color status badges; accessible keyboard navigation; production build passes. |
| **REQ-CORE-14** | **MUST** | **Zero-Login Public Golden Path:** Complete household journey accessible immediately over public HTTPS without signup or credentials. | Sec 5.1 | `frontend/src/app/` | Phase 11, 12 | Incognito browser tests pass; no authentication wall encountered; profile stored locally in browser `IndexedDB`. |
| **REQ-CORE-15** | **MUST** | **Privacy Controls & Child Protection:** No child accounts, no names, no precise GPS/home addresses; prompt sanitization; data download and deletion controls. | Sec 5.2, 5.3 | `frontend/src/features/privacy/`<br>`backend/app/core/sanitizer.py` | Phase 14 | Local profile deletion clears IndexedDB; data export produces JSON; zero child-identifiable data transmitted to external LLM. |
| **REQ-SEC-01** | **SHOULD** | **Bilingual Essential Guidance:** English and human-reviewed Hindi translations for critical safety advisories and Today's Air Card. | Sec 4.4, 6.1 | `frontend/src/locales/`<br>`data/action_library.json` | Phase 14 | Hindi text rendered accurately with compact font subset; safety-critical warnings human-checked, not raw machine translation. |
| **REQ-SEC-02** | **SHOULD** | **PWA Service Worker & Offline Confirmed Plan:** Offline caching of app shell and last confirmed plan with visible "Offline/Stale" indicator. | Sec 4.4, 6.1 | `frontend/public/sw.js` | Phase 14 | Service worker launches offline; displays cached plan with timestamp; disables live generation with honest explanation. |
| **REQ-SEC-03** | **SHOULD** | **Shareable Today's Air Card:** User-controlled export/sharing of air guidance card excluding private schedules or exact coordinates. | Sec 4.2 | `frontend/src/features/air-card/` | Phase 13 | Card rendered with explicit source/date; share action uses Web Share API or clipboard copy; zero automatic WhatsApp uploads. |
| **REQ-SEC-04** | **SHOULD** | **Sustainable Transport & Emissions:** Avoided vehicle-km and $CO_2e$ calculations with documented emission factors separated from exposure proxy. | Sec 2.5 | `backend/app/intelligence/optimizer/emissions.py` | Phase 08, 13 | Avoided emissions calculated only when emission factor exists; clearly separated from health/exposure metrics. |
| **REQ-SEC-05** | **SHOULD** | **Action Receipts & User-Reported Completion:** Tracking of user-marked completed actions labelled strictly as `User-reported`. | Sec 6.1 | `frontend/src/features/action-receipts/` | Phase 13 | User-reported status preserved; never promoted to Verified; does not claim unmeasured ambient improvements. |
| **REQ-COMM-01** | **COULD** | **Community Coordinator Mode:** Aggregate planning for school/RWA administrators (assemblies, PE, bus consolidation) without individual child data. | Sec 2.1, 2.6 | `frontend/src/features/coordinator/` | Phase 13 | Coordinator schedule uses aggregate headcounts; applies CAQM/NCDC school advisories; no student profiles or social posts. |
| **REQ-COMM-02** | **COULD** | **Archived Smog Replay:** Historical severe pollution scenario replay routed through the exact same provider adapter and calculation pipeline. | Sec 3.9 | `backend/app/integrations/replay/`<br>`data/replay/` | Phase 15 | Replay prominently labelled "Replay — Historical Date / Archived"; runs through identical validator; no hardcoded replay shortcuts. |
| **REQ-EXCL-01** | **WON'T** | **Public Carpool Marketplace / Board:** Excluded to avoid rider safety liability and unverified user interactions. | Sec 2.6, 6.1 | N/A (Excluded) | All | Strictly excluded from code and specifications. |
| **REQ-EXCL-02** | **WON'T** | **Public Venues / Clean-Air Directory:** Excluded due to lack of verifiable indoor sensor validation across commercial establishments. | Sec 2.6, 6.1 | N/A (Excluded) | All | Strictly excluded from code and specifications. |
| **REQ-EXCL-03** | **WON'T** | **User-Generated Social Discussions / Chat:** Excluded to maintain calm utility, eliminate moderation risks, and prevent misinformation. | Sec 6.1 | N/A (Excluded) | All | Strictly excluded from code and specifications. |
| **REQ-EXCL-04** | **WON'T** | **Independent Child Accounts / Tracking:** Excluded to comply with DPDP principles and ethical safety standards. | Sec 5.2, 5.3 | N/A (Excluded) | All | Strictly excluded from code and specifications. |
| **REQ-EXCL-05** | **WON'T** | **Multi-City Rollout / Marathi Expansion:** Excluded for Hackathon MVP to focus 100% engineering depth on Delhi/NCR golden path. | Sec 6.1 | N/A (Excluded) | All | Strictly excluded from code and specifications. |
| **REQ-EXCL-06** | **WON'T** | **Physical IoT Sensor Integrations:** Excluded for MVP; reserved for post-hackathon Phase 4 roadmap. | Sec 6.1, 7.5 | N/A (Excluded) | All | Strictly excluded from code and specifications. |

---

## 3. Implementation Roadmap & Gate Mapping

```mermaid
flowchart TD
    P00["Phase 00: Reconnaissance & Governance (PASSED)"] --> P01["Phase 01: Data Feasibility Spike (CPCB/Open-Meteo)"]
    P01 --> P02["Phase 02: Evidence Registry & Action Library v1"]
    P02 --> P03["Phase 03: Architecture Scaffold & API Contracts"]
    P03 --> P04["Phase 04: 24h Timeline Domain & Validation"]
    P04 --> P05["Phase 05: Provider Adapters & Normalization"]
    P05 --> P06["Phase 06: AQI Calculation & Policy Engine"]
    P06 --> P07["Phase 07: Exposure Engine & Golden Math Tests"]
    P07 --> P08["Phase 08: Deterministic Optimizer"]
    P08 --> P09["Phase 09: Claim Registry, Validator & Abstention"]
    P09 --> P10["Phase 10: ModelGateway & No-LLM Fallback"]
    P10 --> P11["Phase 11: Backend Golden Path Orchestration"]
    P11 --> P12["Phase 12: Core Frontend Experience (PWA)"]
    P12 --> P13["Phase 13: Indoor Planner & Coordinator Mode"]
    P13 --> P14["Phase 14: Privacy Controls & Offline Storage"]
    P14 --> P15["Phase 15: Historical Replay Adapter"]
    P15 --> P16["Phase 16: Full Regression, Security & Hardening"]
    P16 --> P17["Phase 17: Deployment & Final Submission"]
```
