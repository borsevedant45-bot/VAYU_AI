# VAYU — Decision Log

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Standard:** Architecture, Security, Data Quality, and Scientific Integrity  
**Format:** ID | Date | Context | Decision | Evidence / Source | Alternatives Considered | Consequence & Invariants | Reversibility

---

### DEC-001: Execution Sequence & Control Plane
- **Date:** 2026-11-24
- **Context:** The repository requires structured, test-driven implementation conforming to strict standards without premature feature coding or architectural drift.
- **Decision:** Adopt the phase-by-phase execution model governed by `VAYU_EXECUTION_MASTER_PROMPTS.md`, enforcing strict completion gates, persistent execution tracking in `docs/EXECUTION_STATE.md`, and requirements traceability.
- **Evidence / Source:** `VAYU_EXECUTION_MASTER_PROMPTS.md` Part I (Global Execution Contract), `AGENTS.md` Section 1.
- **Alternatives Considered:** Ad-hoc full-stack scaffolding or conversational prompting. Rejected due to high risk of hallucinated dependencies, skipped test gates, and scope creep.
- **Consequence:** Work must proceed strictly one phase at a time; no phase may start without verifying its predecessor's gate.
- **Reversibility:** Irreversible (Foundational governance).

---

### DEC-002: Internal Codename and Public Categorization
- **Date:** 2026-11-24
- **Context:** Product naming clearance is pending legal/brand review for external submission.
- **Decision:** Maintain **VAYU** as the internal codename and use **Counterfactual Clean-Air Planner** as the judges-facing category and public descriptor.
- **Evidence / Source:** `IDEATION.md` Section 20 ("Important project decisions"), `VAYU_EXECUTION_MASTER_PROMPTS.md` Prompt 00.
- **Alternatives Considered:** Inventing an unapproved commercial brand name. Rejected to prevent trademark conflict and evaluation disqualification.
- **Consequence:** User-facing and developer documentation will consistently use "VAYU (Counterfactual Clean-Air Planner)".
- **Reversibility:** Reversible upon formal naming clearance prior to final submission.

---

### DEC-003: Single-Service Modular Architecture vs. Distributed Stack
- **Date:** 2026-11-24
- **Context:** Early ideation documents suggested multi-agent, microservices, and distributed databases (Redis, PostGIS, pgvector).
- **Decision:** Consolidate into a single modular FastAPI backend (Python) and a lightweight React + TypeScript PWA (Vite). Exclude Redis, PostGIS, pgvector, Kubernetes, and microservices for the single-city Delhi MVP.
- **Evidence / Source:** `IDEATION.md` Section 3.1 & 483-495; `AGENTS.md` Section 4.4 ("Infrastructure discipline").
- **Alternatives Considered:** Distributed microservices with Docker Compose and Redis cache. Rejected as overengineering for a single-city prototype, increasing latency, maintenance burden, and deployment failure surface.
- **Consequence:** Architecture achieves high code modularity at the library/service boundary while maintaining zero deployment infrastructure complexity.
- **Reversibility:** Reversible in post-hackathon multi-city scale-out phases if justified by concurrent load.

---

### DEC-004: GenAI Runtime Restriction & Provider Independence
- **Date:** 2026-11-24
- **Context:** Google Gemini API terms (effective March 23, 2026) prohibit use in API clients directed towards or likely to be accessed by under-18s, and prohibit clinical practice or medical advice. A family-facing application cannot assume Gemini API runtime eligibility merely because an adult operates the interface.
- **Decision:** 
  1. Google Antigravity is used exclusively as the AI-assisted development IDE / workflow.
  2. The backend implements a provider-independent `ModelGateway` interface.
  3. Gemini API is NOT the default runtime provider for real household routines. External provider calls remain disabled until a provider is independently vetted against under-18 and privacy requirements.
  4. A fully operational, deterministic **No-LLM template mode** is a first-class citizen and must function flawlessly without any model API key.
- **Evidence / Source:** `IDEATION.md` lines 44-48, 796-800; `AGENTS.md` Section 3.6.
- **Alternatives Considered:** Silently sending household routines to Gemini or ignoring API terms. Rejected due to severe compliance, ethical, and disqualification risks.
- **Consequence:** Core planner, exposure math, claim generation, and UI are fully functional offline or without an active LLM connection.
- **Reversibility:** Reversible if Google updates terms or an approved eligible provider is integrated via `ModelGateway`.

---

### DEC-005: 24-Hour Complete Timeline & Concentration-Time Exposure Proxy
- **Date:** 2026-11-24
- **Context:** Traditional AQI apps report static outdoor numbers. Earlier prototypes evaluated incomplete 16-hour windows and confused exposure proxy with inhaled dose.
- **Decision:**
  1. All baseline and proposed schedules must represent exactly 1,440 minutes (24 hours), partitioned into contiguous, non-overlapping intervals.
  2. Metric is strictly the PM2.5 concentration-time exposure proxy: $E_{day} = \sum C_i \times t_i$ in $\mu g \cdot h / m^3$.
  3. Never describe the proxy as inhaled dose, biological dose, or a medical health-risk score.
  4. Separate trip-level percentage reductions ($R_{trip}$) from full-day percentage reductions ($R_{day}$).
  5. Enforce golden mathematical test cases ($R_{trip} = 30\%$, $R_{day} = 2.4\%$) before releasing the engine.
- **Evidence / Source:** `IDEATION.md` Section 2.4; `AGENTS.md` Section 5.3 ("Project-specific mathematical tests").
- **Alternatives Considered:** 16-hour waking day or trip-only calculations. Rejected because 23 hours of indoor exposure dominate full-day health impact and prevent false-precision claims.
- **Consequence:** Both indoor and outdoor segments must be accounted for across all 24 hours. Missing intervals trigger deterministic rejection.
- **Reversibility:** Irreversible (Core scientific foundation).

---

### DEC-006: Server-Minted Numerical Claims & Independent Validator
- **Date:** 2026-11-24
- **Context:** LLMs frequently hallucinate numbers, miscalculate arithmetic, or exaggerate impact percentages in prose.
- **Decision:** 
  1. Deterministic Python engines mint typed `Claim` objects server-side.
  2. The LLM receives only claim references (`{{claim:claim_id}}`) and is prohibited from creating numerical values.
  3. The frontend renders numbers exclusively from validated backend claim objects.
  4. An independent validator inspects every response, rejecting any unapproved numbers, unknown action IDs, or unverified claims, falling back to deterministic templates.
- **Evidence / Source:** `IDEATION.md` Section 3.7 & 6.5; `AGENTS.md` Section 6.5.
- **Alternatives Considered:** Allowing LLM to generate full text with embedded numbers. Rejected due to zero tolerance for hallucinated scientific/health claims.
- **Consequence:** Eliminates AI hallucination in quantitative claims.
- **Reversibility:** Irreversible (Core security and integrity constraint).

---

### DEC-007: Privacy-by-Design, Local-First Storage & Child Safeguards
- **Date:** 2026-11-24
- **Context:** The application serves families with school-going children in Delhi, subject to DPDP Act 2023 principles and children's privacy ethics.
- **Decision:**
  1. Golden path requires no login, no accounts, and no cloud database.
  2. Household profiles and confirmed schedules are stored locally in browser `IndexedDB`.
  3. No child accounts, no child names, no school identities, no exact residential addresses, and no persistent GPS trails.
  4. Raw natural-language onboarding descriptions are converted to structured intervals and never persisted.
  5. Explicit "Download my data" and "Delete my data" functions implemented on the frontend.
- **Evidence / Source:** `IDEATION.md` Section 5; `AGENTS.md` Section 3.5.
- **Alternatives Considered:** Mandatory Firebase / Supabase authentication with user accounts. Rejected to eliminate data collection liability and reduce friction for judges and families.
- **Consequence:** Zero personal data stored server-side for the golden path.
- **Reversibility:** Cloud sync may be introduced as an explicit, optional opt-in feature in post-MVP phases.

---

### DEC-008: Community Coordinator Scope (School / RWA Mode)
- **Date:** 2026-11-24
- **Context:** The problem statement requires community-level clean-air planning. Earlier concepts proposed social networks, public carpools, or user messaging.
- **Decision:** Scope coordinator mode strictly to adult administrators (e.g. school principals, RWA committee members) planning aggregate group schedules (e.g., rescheduling morning assembly, moving PE indoors, consolidating buses). No public forums, no social feeds, and no individual child tracking.
- **Evidence / Source:** `IDEATION.md` Section 1.1, 2.1, 2.6; `AGENTS.md` Section 6.1.
- **Alternatives Considered:** Public discussion boards or peer-to-peer carpool marketplace. Rejected due to moderation risks, safety liabilities, and unnecessary engineering complexity.
- **Consequence:** Focuses directly on high-impact administrative decision support with zero privacy risk.
- **Reversibility:** Irreversible for MVP.

---

### DEC-009: Toolchain & Execution Runtime Selection
- **Date:** 2026-11-24
- **Context:** Reconnaissance identified installed runtimes: Python 3.14.5 (system default), CPython 3.12.12 (via py launcher), uv 0.11.31, Node.js v24.16.0, npm 11.16.0, and Git 2.54.0.
- **Decision:**
  - Python: Target Python 3.12 via `uv` virtual environments for backend services to ensure 100% compatibility with NumPy, Pydantic, and FastAPI libraries.
  - Package Runner: Use `uv` for reproducible dependency management and running tools (`uv run pytest`, `uv run ruff`).
  - Frontend: Use Node.js v24 with `npm` (the installed package manager) for Vite + React + TypeScript scaffolding.
- **Evidence / Source:** Inspected system toolchains during Phase 00 reconnaissance; `AGENTS.md` Section 2.5.
- **Alternatives Considered:** Installing pnpm/yarn or forcing Python 3.14 system global packages. Rejected to prevent unneeded external tool installations and package incompatibility.
- **Consequence:** Fully reproducible local build and test cycle using existing tools.
- **Reversibility:** Reversible if package ecosystem fully tests Python 3.14 wheels.

---

### DEC-010: Air Quality Provider Hierarchy & Provenance Invariants
- **Date:** 2026-11-24
- **Context:** Phase 01 investigated live provider accessibility. Direct CPCB portal APIs require session tokens (HTTP 401); data.gov.in requires registered API keys (HTTP 403); OpenAQ v3 requires API keys (HTTP 401); Open-Meteo provides public forecasts without auth (HTTP 200).
- **Decision:**
  1. Define a strict provider fallback hierarchy: CPCB Station Observation (Primary) -> OpenAQ Station Observation (Supplementary) -> Open-Meteo Current Context (Modelled Fallback).
  2. Enforce provenance differentiation: Station readings are strictly `Observed`; Open-Meteo current condition is strictly `Modelled`; future projections are strictly `Forecast`; reference benchmarks are `Archived`.
  3. Never attach an `Observed` label to Open-Meteo values.
  4. Never silently splice unrelated stations or providers into a single time series.
- **Evidence / Source:** Phase 01 empirical probes (`docs/data-sources.md`), `AGENTS.md` Section 6.2.
- **Alternatives Considered:** Treating Open-Meteo current condition as station observation. Rejected because model assimilation cannot substitute for physical station monitors.
- **Consequence:** 100% truthful data provenance throughout the system.
- **Reversibility:** Irreversible (Foundational scientific integrity).

---

### DEC-011: Spatial Resolution Disclosure for Atmospheric Models
- **Date:** 2026-11-24
- **Context:** Empirical probing across 5 candidate Delhi coordinates demonstrated identical PM2.5 concentrations ($74.0\ \mu g/m^3$) across Connaught Place, Anand Vihar, Punjabi Bagh, and Jahangirpuri due to Open-Meteo's ~45 km CAMS Global model grid.
- **Decision:** The UI and data model must explicitly display the atmospheric model resolution (~45 km grid) and prohibit interpolating or fabricating false street-level variation.
- **Evidence / Source:** `docs/data-sources.md` Section 3.1, `data/fixtures/delhi_open_meteo_probe_fixture.json`.
- **Alternatives Considered:** Generating synthetic localized jitter. Rejected as a severe violation of anti-hallucination rules.
- **Consequence:** The user interface honestly represents atmospheric forecasting limits.
- **Reversibility:** Irreversible.

---

### DEC-012: Delhi Pilot Candidate Localities & Station Association
- **Date:** 2026-11-24
- **Context:** To evaluate counterfactual routines realistically, the Delhi pilot requires fixed representative localities with verified station mapping.
- **Decision:** Adopt five verified Delhi zones with explicit CAAQMS station mapping:
  1. Central: Connaught Place / Mandir Marg (`site_0145`, CPCB) — offset 0.72 km.
  2. East: Anand Vihar (`site_0142`, DPCC) — offset 0.52 km.
  3. South: R K Puram (`site_0148`, DPCC) — offset 0.75 km.
  4. West: Punjabi Bagh (`site_0149`, DPCC) — offset 1.15 km.
  5. North: Jahangirpuri (`site_0152`, DPCC) — offset 0.32 km.
- **Evidence / Source:** `docs/data-sources.md` Section 4; CPCB CAAQMS station network records.
- **Alternatives Considered:** Arbitrary zip code lookup. Rejected due to ambiguous station matching in Delhi NCR.
- **Consequence:** Localities have verifiable ground-truth monitoring points.
- **Reversibility:** Expandable to additional Delhi NCR stations in future phases.

---

### DEC-013: Baseline Data Quality & Abstention Thresholds
- **Date:** 2026-11-24
- **Context:** `IDEATION.md` left data quality thresholds null. Phase 01 investigated urban station density and temporal volatility.
- **Decision:**
  - `max_station_distance_km`: Proposed 10.0 km (matches Delhi CAAQMS inter-station spacing).
  - `max_observation_age_hours`: Proposed 3.0 hours (exceeding 3 hours fails to capture rapid morning/evening inversion shifts).
  - `min_timeline_coverage_hours`: Locked at 24.0 hours (mandatory for complete daily exposure proxy).
  - `min_valid_pm25_observations`: Locked at 16 hours (CPCB standard for 24-hour sub-index calculation).
- **Evidence / Source:** `docs/data-sources.md` Section 6; CPCB AQI Protocol (2015).
- **Alternatives Considered:** Accepting arbitrary age (e.g. 12-hour-old data). Rejected as unsafe for daily routine decision intelligence.
- **Consequence:** Engine deterministically refuses to calculate exposure proxy when thresholds are breached.
- **Reversibility:** Reversible if project owner refines operational boundaries.

---

### DEC-014: Four-Tier Evidence Precedence & Machine-Checkable Applicability Filter
- **Date:** 2026-11-24
- **Context:** VAYU must evaluate conflicting recommendations and legal mandates without legal or scientific hallucinations.
- **Decision:**
  1. Establish a 4-tier precedence hierarchy: (1) Statutory Orders & Binding Law -> (2) National Public Health Advisories -> (3) International Scientific Guidelines -> (4) Peer-Reviewed Empirical Studies.
  2. Enforce explicit applicability filtering: Orders targeting commercial construction or diesel truck fleets must never be generalized into domestic household obligations.
- **Evidence / Source:** `docs/evidence-methodology.md` Section 2; CAQM Act 2021; NCDC Health Advisory (2025).
- **Alternatives Considered:** Treating all guidelines with equal preference weighting. Rejected because legal bans and statutory directives override advisory suggestions.
- **Consequence:** Eliminates false legal restrictions on families while upholding statutory mandates.
- **Reversibility:** Irreversible (Foundational legal and safety logic).

---

### DEC-015: Action Library Review Statuses & Honest Labeling Invariant
- **Date:** 2026-11-24
- **Context:** In hackathon projects, teams frequently claim recommendations are "expert-reviewed" without evidence of accredited clinical or air quality reviewer sign-off.
- **Decision:**
  1. Action items in `data/action_library.json` verified against primary government or peer-reviewed literature are designated `source-checked`.
  2. No action item may be marked `expert-reviewed` unless an accredited clinical or air-quality expert actually reviewed and signed off on it.
  3. All 22 initial Action Library entries are marked `source-checked`.
- **Evidence / Source:** `AGENTS.md` Section 1 ("Never fabricate evidence") & Section 6.4 ("Do not claim expert review without an actual reviewer").
- **Alternatives Considered:** Marking actions as `expert-reviewed` based on team desk research. Strictly rejected per non-negotiable engineering standards.
- **Consequence:** 100% truthful, defensible evaluation status in technical audit.
- **Reversibility:** Items may be upgraded to `expert-reviewed` if accredited external review is conducted.

---

### DEC-016: Four Discrete Empirical Indoor Scenario Ranges ($F_{I/O}$) — SUPERSEDED
- **Date:** 2026-11-24
- **Context:** Literature in Delhi demonstrates wide variation in indoor/outdoor PM2.5 ratios ($0.4$ to $2.72$). Single universal multipliers produce misleading exposure claims.
- **Decision:**
  1. Replace universal multiplier with four evidence-backed scenarios:
     - `scen_closed_clean`: Low 0.45, Central 0.60, High 0.75
     - `scen_ventilated_clean`: Low 0.80, Central 0.88, High 0.95
     - `scen_hepa_active`: Low 0.20, Central 0.35, High 0.45
     - `scen_combustion_present`: Low 1.20, Central 1.80, High 2.70
  2. Level 2 differential model is permanently labelled **"Unvalidated Modelled Scenario"** until calibrated against local indoor monitor observations.
- **Evidence / Source:** Goyal & Khare (2010); Massey et al. (2012); `docs/evidence-methodology.md` Section 3.
- **Alternatives Considered:** Inventing a single 0.5 multiplier. Rejected due to severe scientific inaccuracy for dwellings with indoor combustion.
- **Consequence:** Exposure calculations propagate transparent uncertainty ranges ($E_{low}, E_{central}, E_{high}$).
- **Reversibility:** Reversible if new empirical field measurement datasets are incorporated.
- **Status Update (2026-11-24):** Superseded by DEC-024. The factor values and their evidence mapping were not sufficiently supported; they are removed from production use and retained here only as historical decision context.

---

### DEC-017: Mandatory Combustion & Ozone Prohibitions in Recommendation Engine
- **Date:** 2026-11-24
- **Context:** Recommending window closure in rooms with unvented combustion causes fatal Carbon Monoxide (CO) poisoning. Recommending ozone-generating purifiers causes direct pulmonary inflammation.
- **Decision:**
  1. Recommendations to close windows or reduce ventilation are strictly conditioned on `preconditions: ["Home does NOT use indoor solid fuel, coal angithi, or unvented flame"]`. If combustion heating is detected, window-closing advice is suppressed.
  2. Ozone-generating air cleaners, ionizers, and ozone generators are strictly prohibited; purifier advice mandates mechanical True HEPA filtration only.
- **Evidence / Source:** CDC Carbon Monoxide Poisoning Prevention Guidelines (`src_cdc_co_hazards_2022`); US EPA Ozone Cleaners Evaluation (`src_epa_ozone_cleaners_2020`).
- **Alternatives Considered:** Relying on generic user common sense. Rejected; automated systems must have hard deterministic safety guards against lethal advice.
- **Consequence:** System prevents dangerous indoor sealing and pulmonary toxic device recommendations.
- **Reversibility:** Irreversible (Foundational life safety requirement).

---

### DEC-018: FastAPI Application Factory & Lifespan Architecture
- **Date:** 2026-11-24
- **Context:** Phase 03 requires establishing a clean, modular backend scaffold conforming to production engineering standards.
- **Decision:**
  1. Adopt the application factory pattern (`create_app() -> FastAPI`) and async `lifespan` context manager.
  2. Strict configuration validation via Pydantic v2 `BaseSettings`.
  3. Mount versioned routes under `/api/v1`.
  4. Restrict CORS to explicit development origins (`http://localhost:5173`, `http://127.0.0.1:5173`).
- **Evidence / Source:** `docs/architecture.md` Section 2; `AGENTS.md` Section 2.3 & 3.3.
- **Alternatives Considered:** Global app instance without lifespan or factory. Rejected to maintain test isolation and deterministic setup/teardown.
- **Consequence:** Clean checkout can immediately test and launch the backend with zero side-effects.
- **Reversibility:** Reversible.

---

### DEC-019: Frontend Vite + React + Strict TypeScript Architecture
- **Date:** 2026-11-24
- **Context:** Phase 03 requires establishing a typed frontend shell without heavy third-party framework overhead.
- **Decision:**
  1. Use Vite + React 18 + strict TypeScript (`noImplicitAny`, `strict: true`).
  2. Keep styling in a pure CSS design system (`frontend/src/index.css`) rather than pulling in heavy styling libraries.
  3. Implement a centralized API client boundary (`frontend/src/services/api.ts`) with typed fetcher and safe error normalization.
- **Evidence / Source:** `docs/architecture.md` Section 2 & 4; `IDEATION.md` Section 4.1.
- **Alternatives Considered:** Next.js full-stack framework. Rejected per DEC-003 to maintain pure separation between Python scientific calculation backend and lightweight PWA frontend.
- **Consequence:** Sub-second production builds (1.27s) and zero runtime type errors.
- **Reversibility:** Reversible.

---

### DEC-020: Centralized Safe Error Handling & Stack Trace Redaction
- **Date:** 2026-11-24
- **Context:** Unhandled exceptions can expose internal file paths, environment variables, or database schemas to users or attackers.
- **Decision:**
  1. All custom exceptions inherit from `VayuException` with typed error codes.
  2. Centralized exception handlers catch `VayuException` and generic `Exception`.
  3. Internal stack traces and detailed error objects are logged server-side only; API responses return generic, sanitized messages (`INTERNAL_SERVER_ERROR`).
- **Evidence / Source:** `AGENTS.md` Section 2.4 & 3.1; `backend/app/core/errors.py`.
- **Alternatives Considered:** Default FastAPI exception handling with debug mode traces. Strictly rejected per zero-compromise security standards.
- **Consequence:** API boundaries never leak internal execution details.
- **Reversibility:** Irreversible (Core security standard).

---

### DEC-021: Minute-From-Midnight Timeline Normalization & Midnight Crossing Decomposition
- **Date:** 2026-11-24
- **Context:** Representing household schedules across 24 hours requires unambiguous time indexing, gap/overlap prevention, and handling activities that cross local midnight (e.g., sleep from 22:30 to 06:30).
- **Decision:**
  1. Internal timeline arithmetic is standardized to integer minutes from local midnight $[0, 1440]$, eliminating string parsing errors and timezone drift.
  2. Any activity interval crossing midnight ($start > end$ in clock time) is deterministically decomposed into two valid contiguous sub-intervals: $[start, 1440]$ on the primary date and $[0, end]$ on the same/subsequent calendar slice.
  3. Every `DailyTimeline` must cover exactly 1,440 minutes, start at minute 0, end at minute 1440, and have zero gaps or overlaps.
  4. Counterfactual proposed schedules must preserve all fixed commitments (`is_fixed == True`) without modification.
- **Evidence / Source:** `AGENTS.md` Section 5.3; `IDEATION.md` Section 2.4; `backend/app/schemas/timeline.py`.
- **Alternatives Considered:** Allowing wrap-around intervals ($start > end$) or floating timestamps. Rejected because wrap-arounds introduce subtle indexing bugs and corrupt cumulative duration calculations.
- **Consequence:** Guaranteed mathematical completeness for all baseline and proposed timelines before exposure calculation.
- **Reversibility:** Irreversible (Core timeline domain invariant).

---

### DEC-022: Disable Unverified Station Payload and Mapping Paths
- **Date:** 2026-11-24
- **Context:** Prompt 05 implementation review found that the CPCB data.gov.in adapter had no verified live record parser and the OpenAQ adapter selected the first Delhi location without proving station or sensor identity. The existing Open-Meteo fixture parser also marked recorded fixture responses as live.
- **Decision:**
  1. CPCB returns typed `AUTH_REQUIRED` when no data.gov.in key is configured and typed `PROVIDER_ERROR` with a key until an authenticated payload schema is captured and validated. It does not issue a live request against an unverified schema.
  2. OpenAQ remains supplementary and returns a typed unavailable state until a measurement response and exact location/sensor-to-station mapping are evidenced.
  3. Provider parsers mark payloads non-live by default; only successful network fetch methods set `is_live=true`.
  4. Normalized responses retain source/product identity and data-quality state; malformed units, timestamps, arrays, duplicate records and implausible values are rejected.
- **Evidence / Source:** Prompt 01 results in `docs/data-sources.md`, `docs/probe_results.json`, and current review of `backend/app/integrations/{cpcb,openaq,open_meteo}.py`.
- **Alternatives Considered:** Returning arbitrary aggregator stations or guessing the CPCB schema from an unauthenticated probe. Rejected because either could create plausible-looking but falsely attributed station observations.
- **Consequence:** Open-Meteo modelled current context/forecast remains the verified machine-readable product. A live station observation source is explicitly unavailable until its access and matching contract are verified.
- **Reversibility:** Reversible when verified station payloads and mappings are added with provenance-labelled contract fixtures.



### DEC-023: CPCB National AQI and Policy Applicability Gates
- **Date:** 2026-11-24
- **Context:** Prompt 06 requires a source-limited National AQI implementation and deterministic public-health/pollution-control applicability without fabricated active rules.
- **Decision:** Implement CPCB's published pollutant bands, averaging periods, unit requirements, linear interpolation, minimum 16 valid hourly observations, minimum three pollutants including PM2.5 or PM10, and maximum valid sub-index. Return partial/unavailable explicitly. Keep concentrations separate from AQI scores. Require same source/station/window. Require verified official source and exact entity/activity/jurisdiction/date/exception matches before applying rules. Model GRAP as official automated, team-entered official order, or could-not-verify; AQI never activates a GRAP stage. Mark legacy order rows without verified evidence unverified.
- **Evidence / Source:** `data/source_registry.json` sources `src_cpcb_aqi_about`, `src_cpcb_aqi_completeness`, `src_ncdc_advisory_2025`; CPCB official PDFs; MoHFW/NCDC document 4535088/2025/169; CAQM official GRAP page and 2026-11-17 order, live reviewed 2026-11-24.
- **Alternatives Considered:** Treating registry `active` fields as proof; deriving GRAP stage from AQI; assigning guessed slopes to the CPCB open-ended Severe bands. Rejected because those choices can misstate legal status or index precision.
- **Consequence:** Unsupported policies abstain; policy advice stays separate from legal prohibitions. Published breakpoint edge ambiguities are surfaced and the handling convention is documented pending CPCB clarification.
- **Reversibility:** Reversible by updating the source-versioned breakpoint and rule configuration when authoritative clarification or a newer official method is recorded.

### DEC-024: Provenance-Gated 24-Hour Exposure Proxy and Indoor Abstention
- **Date:** 2026-11-24
- **Context:** Prompt 07 requires deterministic concentration-time calculations, traceable data, compatible full-day comparisons, transparent uncertainty, and evidence-matched indoor modelling.
- **Decision:** Implement a pure `Σ(Cᵢ × interval-hours)` engine for explicitly normalized PM2.5 in `µg/m³`, returning `µg·h/m³`. Require exact contiguous 1,440-minute local-day coverage, compatible support windows, and provenance/assumption identifiers. Keep trip and full-day metrics separate; suppress percentages when coverage or baseline denominator is unsafe. Propagate low/central/high scenario ranges without calling them confidence intervals. Suspend the previously proposed indoor factor table and expose indoor estimates as unavailable until scenario-matched reviewed evidence is registered; keep Level 2 unavailable and unvalidated.
- **Evidence / Source:** `AGENTS.md` Section 5.3; `docs/impact-methodology.md` version 1.0.0; corrected literature records in source registry version 1.0.1; Springer DOI `10.1007/s10661-010-1600-7`; Elsevier DOI `10.1016/j.buildenv.2011.07.018`.
- **Alternatives Considered:** Retain the old numerical factor ranges based on broad indoor/outdoor literature and calculate despite partial coverage. Rejected because the cited metadata was wrong or the studies did not support the specified scenario factor ranges, and partial-day values cannot represent the required daily metric.
- **Consequence:** All daily claims are reproducible and provenance-linked; current indoor estimates abstain rather than fabricate factors. Golden inputs remain fixture-only.
- **Reversibility:** Reversible when primary evidence supports named scenario ranges and enters a reviewed, versioned registry; changes require new tests and methodology versioning.

### DEC-025: Constraint-First Deterministic Routine Optimizer
- **Date:** 2026-11-24
- **Context:** Prompt 08 requires feasible counterfactual routines that preserve adult-confirmed commitments, respect policy and safety gates, propagate exposure uncertainty, and abstain when source coverage cannot support a comparison.
- **Decision:** Implement a deterministic provider-independent optimizer with typed planning inputs and outputs. Search only mutually feasible equal-duration activity swaps aligned to the validated provider's 60-minute resolution. Apply data/freshness, CPCB AQI, canonical verified policy, Action Library safety, fixed-commitment, adult feasibility, and budget gates before scoring. Use Prompt 07's compatible PM2.5 concentration-time comparison; conservative low-scenario benefit is an eligibility input. Version weights are 0.55 benefit, 0.25 practical feasibility, 0.10 sustainability, and 0.10 cost suitability. Resolve ties by score, conservative benefit, feasibility, then stable candidate ID. Use caller-injected `as_of` for reproducible time gates.
- **Evidence / Source:** `IDEATION.md` Section 3.5; `docs/optimizer-methodology.md`; Prompt 07 exposure and Prompt 06 AQI/policy contracts; source/action/policy registries and `data/optimizer_config.json` version 1.0.0.
- **Alternatives Considered:** Infer indoor values from outdoor forecasts; create public transport or CO₂e benefits without typed route evidence and reviewed factors; or relax fixed commitments to force an alternative. Rejected because these would fabricate unsupported impact or violate feasibility constraints.
- **Consequence:** Fixture replay is deterministic and visibly marked. Live provider-only full-day optimization currently abstains because the reviewed indoor factor registry is empty. No transport-mode option or CO₂e output is enabled until typed route evidence and eligible factors are registered. No live optimizer probe was performed.
- **Reversibility:** Reversible through versioned provider/indoor evidence, action rules, emission factors, score configuration, and corresponding replay tests.

### DEC-026: Backend-Minted Claims and Validated-Only Display
- **Date:** 2026-11-24
- **Context:** Prompt 09 establishes the boundary between deterministic optimizer outputs, untrusted model prose, evidence registries, and the UI.
- **Decision:** Issue content-derived typed claim IDs only inside a backend service that runs the deterministic optimizer. Retain canonical payloads in a bounded 512-entry process-local registry. Independently compare claims to deterministic tool output and recheck method/units, source and policy registry status/dates, provider freshness/quality, source provenance/timestamps, complete daily coverage, fixed commitments, safety gates, action IDs and receipt links before setting a claim retrievable. Fixture claims remain fixture-only and cannot be displayed. The frontend retrieves claims from a read-only validated-claim endpoint; it never extracts numbers from prose. Reject model prose with unsupported digits and fall back to a static template, logging codes only.
- **Evidence / Source:** `IDEATION.md` Sections 3.7–3.8; `docs/claim-integrity.md`; Prompt 07 `concentration-time-proxy/1.0.0`; `data/optimizer_config.json` freshness setting; reviewed source/action/policy registries; exact full-day coverage requirement in `docs/impact-methodology.md`.
- **Alternatives Considered:** Accept model-supplied values, trust client-supplied claim JSON, or guess station-distance/observation-age thresholds. Rejected because these bypass provenance and validator trust; the unresolved gates remain null and affected outputs abstain.
- **Consequence:** No live claims were issued because current verified inputs do not support a complete live household scenario and no model/plan API exists yet. Registry entries are process-local and evicted at its configured capacity; unavailable IDs fail closed. Prompt 10 remains unstarted.
- **Reversibility:** Reversible via versioned schema/config changes and tests; unresolved thresholds require source and methodology evidence before activation.

### DEC-027: External Model Provider No-Go and Deterministic Planner
- **Date:** 2026-11-24
- **Context:** Prompt 10 requires an eligible provider before transmitting any family routine, while treating model output as untrusted and preserving a no-model path.
- **Decision:** Implement a replaceable `ModelGateway` contract and strict planner schemas, but approve no external runtime model. The code-level approval constant remains false; the disabled adapter performs no I/O and API credentials/configuration for LLMs were removed. Gemini API is rejected for the family-facing client because its current terms prohibit clients directed to or likely accessed by under-18s. OpenAI API remains unapproved pending organization-specific agreement/data controls and formal minor-safety, privacy and use-case review. Keep routine parsing on a narrow deterministic grammar and explanation on Prompt 09's independent validator/template path.
- **Evidence / Source:** `docs/ai-provider-review.md`; Gemini API Additional Terms effective 2026-03-23 (checked 2026-11-24); OpenAI Under-18 API Guidance, Data Controls, Usage Policies, Supported Countries and Data Residency pages (checked 2026-11-24); `AGENTS.md` Section 3.6; `VAYU_EXECUTION_MASTER_PROMPTS.md` Global Execution Contract.
- **Alternatives Considered:** Enable Gemini because an adult enters data; enable OpenAI from a developer API key without organization-level controls; send raw routine/evidence prose to an unapproved provider. Rejected because none establishes this product's eligibility, minor safeguards, processing region, or retention configuration.
- **Consequence:** No LLM request can be enabled by environment configuration. The template path and generic routine form require no key and persist no free text. General natural-language interpretation, live model explanations, full browser-to-plan golden-path orchestration, and provider approval remain unavailable. Prompt 11 has not started.
- **Reversibility:** Reconsider only after a new dated review names the exact provider/model and verifies contract, model availability, regional processing, retention controls, and application safeguards; enabling then requires tests and an explicit reviewed code/config change.

### DEC-028: Versioned Guest API and Verified-Input Abstention
- **Date:** 2026-11-24
- **Context:** Prompt 11 requires a backend request path connecting the existing provider, deterministic domain, claim, and planner boundaries without moving business logic into HTTP handlers.
- **Decision:** Add versioned locality/station, observation, forecast, full-day profile validation, plan, claim, and receipt operations. Plan requests accept an adult-confirmed structured profile and bounded move options, retrieve hourly forecast only through `AirQualityService`, and return the existing deterministic abstention when required indoor data or CPCB AQI inputs are unsupported. Do not fabricate `PlanningData`, invoke the optimizer with incomplete scenarios, issue fixture claims, or call an external model. Keep profiles in memory and add a bounded process-local request limiter and validated receipt registry.
- **Evidence / Source:** `docs/data-sources.md` Prompt 05–10 status; `data/indoor_scenario_registry.json` version 2.0.0 (`unavailable`); `data/optimizer_config.json`; current `AirQualityService`, `OptimizerRequest`, claim validator, and planner contracts.
- **Alternatives Considered:** Reuse outdoor Open-Meteo forecast values as indoor values, map them to commute exposures, or accept client-authored `PlanningData` and claims. Rejected because these choices would fabricate unsupported scenarios or bypass server provenance and validation.
- **Consequence:** The API can resolve coarse locality and provider context and returns a deterministic, traceable abstention for a household plan under current data readiness. Live household impact claims are not established. HTTPX ASGI integration tests are present but skipped on this Windows sandbox because the host blocks asyncio self-pipe socketpair initialization; fixture/service tests remain runnable.
- **Reversibility:** Reversible through a reviewed planning-data builder once compatible outdoor, commute, indoor, AQI, policy, and coverage inputs are established; then the existing optimizer/claim/validator pipeline can be invoked.

### DEC-029: Versioned Claim Lookup Envelope and Fail-Closed API Fixture Coverage
- **Date:** 2026-11-25
- **Context:** Prompt 11's versioning requirement applied to claim retrieval as well as plan/context responses. The prior claim lookup returned a bare domain claim object, and HTTPX ASGI tests cannot complete in the current Windows sandbox.
- **Decision:** Version claim lookup, planner status, and routine parsing request/response contracts with `schema_version: "1.0"`; require explicit versions on requests and validate those envelopes in the frontend before consuming results. Make the plan response contract reject validated status without validated non-fixture claims and receipts, and reject claims/receipts on all other outcomes. Extend deterministic service/OpenAPI tests for provider outage, stale data, incomplete timelines, no-model abstention, and published route schemas. Keep HTTPX tests present but skipped on this host; rely on direct controlled-fixture service and domain tests for current verification.
- **Evidence / Source:** `backend/app/schemas/api.py`, `backend/app/api/v1/claims.py`, `frontend/src/services/api.ts`, and `backend/tests/test_api_orchestration.py`; current Windows HTTPX ASGI hang documented in Prompt 11 verification.
- **Alternatives Considered:** Leave claims unversioned or label direct service tests as HTTP integration. Rejected because the first breaks the versioned transport contract and the second misstates test coverage.
- **Consequence:** All golden-path claim responses carry an explicit schema version. The verified-plan path remains unavailable while complete validated indoor/AQI/policy inputs are absent; the API safely returns deterministic abstention.
- **Reversibility:** Reversible through a versioned API migration; retain explicit compatibility handling if external consumers have adopted the original bare claim response.

### DEC-030: Windows ASGI Test Opt-In for Restricted Sandbox
- **Date:** 2026-11-25
- **Context:** The four HTTPX ASGI endpoint tests were skipped solely because the runner reported Windows. In the restricted sandbox, `TestClient` and `ASGITransport` hung even against a minimal FastAPI app; outside the sandbox, a minimal TestClient request returned HTTP 200.
- **Decision:** Keep all endpoint tests intact and let Windows runs opt in with `VAYU_RUN_WINDOWS_ASGI_TESTS=1` when executed outside the restricted sandbox. Do not add Trio/httpx2 or alter endpoint behavior to work around the sandbox.
- **Evidence / Source:** `backend/tests/test_api_orchestration.py`; in-sandbox minimal FastAPI `TestClient` and ASGITransport reproductions; unsandboxed minimal TestClient smoke check; unsandboxed endpoint suite result of 11 passed.
- **Alternatives Considered:** Leave a blanket Windows skip, remove the tests, or add an unneeded alternate async backend. Rejected because the skip hid supported Windows executions and the latter options weaken coverage or add dependencies.
- **Consequence:** The default sandbox run remains non-blocking (7 passed, 4 skipped); the same test module can execute all tests in an unrestricted Windows process (11 passed).
- **Reversibility:** Reversible by removing the opt-in once the restricted sandbox no longer exhibits the local event-loop/socketpair hang.

### DEC-031: Correct Browser Persistence Status
- **Date:** 2026-11-25
- **Context:** Architecture documentation stated that household profiles lived in IndexedDB, but inspection found no IndexedDB/localStorage/sessionStorage implementation. The current routine editor only uses React state; the backend does not persist profiles.
- **Decision:** Correct architecture and execution documentation to distinguish the intended browser-local design from current implementation. Do not add persistence in the Prompt 11 review; keep browser persistence, export, and deletion as pending privacy/offline work.
- **Evidence / Source:** Search of `frontend/src` for `indexedDB`, `localStorage`, and `sessionStorage`; review of `RoutineInterpreter.tsx`, backend profile validation, and plan request handling.
- **Alternatives Considered:** Continue claiming IndexedDB exists or add a persistence feature during a backend review. Rejected because the first is inaccurate and the second expands scope without delivering the required export/deletion and privacy controls.
- **Consequence:** Documentation now accurately states that drafts are in memory, profiles are not stored in the browser or backend, and persistence remains pending.
- **Reversibility:** Reversible when browser persistence is implemented with explicit export, deletion, and offline behavior tests.

### DEC-032: Frontend Uses Only the Versioned Backend Golden Path
- **Date:** 2026-11-25
- **Context:** Prompt 12 requires an adult-managed, no-login UI that can safely handle the actual backend's deterministic abstention and must not invent unavailable air-quality or plan data.
- **Decision:** Drive locality/observation/forecast, profile validation, plan, claim, and receipt screens from `/api/v1` contracts. Validate response shape and claim metric/unit pairing at the frontend boundary; display numerical values only after validated claim-ID retrieval. Use generic, editable routine presets with explicit adult confirmation; do not collect or send raw natural-language routine text while provider eligibility remains unapproved.
- **Evidence / Source:** `docs/backend-api.md`, `backend/app/schemas/api.py`, actual `/api/v1` routes, `frontend/src/services/api.ts`, and `frontend/tests/golden-path.test.mjs`.
- **Alternatives Considered:** Show sample AQI/impact values, infer GRAP from AQI, generate a proposed schedule unsupported by the response, or submit free-text routine input to the disabled planner. Rejected because each would create success-shaped or privacy-sensitive unsupported behavior.
- **Consequence:** The interface is complete for observed/forecast context and the validated-abstention flow. National AQI, current GRAP, indoor scenarios, community scenarios, proposed schedule, and live validated claims are explicitly unavailable until backend contracts and evidence support them. Browser persistence remains deferred to Prompt 14.
- **Reversibility:** Reversible when source verification and backend contracts add those capabilities; change the versioned client validators and screens with corresponding tests.

### DEC-033: Serve Only Evidence-Resolved Indoor Action Entries
- **Date:** 2026-11-25
- **Context:** Prompt 13 requested indoor planning and completion receipts, while the production indoor scenario registry is unavailable and the plan API cannot assess current AQI or household applicability.
- **Decision:** Add a read-only `/api/v1/action-library/indoor` endpoint that returns only source-checked indoor entries with complete, source-checked, non-expired evidence references. Preserve action triggers, preconditions, exclusions, and safety flags, and return `current_applicability=not_assessed`. Record adult completion reports in browser memory only with status `User-reported`; do not mint a backend EvidenceReceipt or impact claim.
- **Evidence / Source:** `data/action_library.json` (7 indoor entries), `data/source_registry.json` (all references resolve to source-checked entries), unavailable empty `data/indoor_scenario_registry.json`, `backend/app/services/action_library.py`, and `backend/tests/test_action_library.py`.
- **Alternatives Considered:** Estimate indoor concentrations from outdoor PM2.5, mark completion as Verified, or treat source-checked text as personalized applicability. Rejected because indoor factors are unsupported, reports are not independently verified, and current AQI/household context is unavailable.
- **Consequence:** Reviewed guidance and self-report capture are available without presenting numerical indoor exposure. Browser reports disappear with the page session; persistence and deletion/export controls remain Prompt 14 work.
- **Reversibility:** Reversible when reviewed scenario factors, measurement validation, and a validated applicability service are available; future state persistence must include explicit export and deletion controls.

### DEC-034: Gate Air-Card Sharing by Source Terms and Adult Action
- **Date:** 2026-11-25
- **Context:** Prompt 13 permits sharing only public, non-personal air context with source, timestamp, and provenance.
- **Decision:** Add a source-registry record for Open-Meteo's CC BY 4.0 data licence, after reviewing its official terms. The backend marks only live, non-fixture Open-Meteo current context with PM2.5 and acceptable quality as shareable. The UI requires adult attestation and a deliberate browser share/copy action; it shares coarse locality, PM2.5, provenance, timestamp, attribution, and licence only. No profile or routine fields are included.
- **Evidence / Source:** `src_open_meteo_data_license`, `backend/app/services/air_quality_sharing.py`, and the official [Open-Meteo licence](https://open-meteo.com/en/license) and [terms](https://open-meteo.com/en/terms), reviewed 2026-11-25.
- **Alternatives Considered:** Permit all providers or archived fixtures to be shared, assume all sources have compatible terms, or auto-share on page load. Rejected because explicit source terms and an adult action are required.
- **Consequence:** Other providers, stale/degraded payloads, missing PM2.5, and archived fixtures remain non-shareable. The free API's separate non-commercial service restriction remains distinct from the data CC BY attribution licence.
- **Reversibility:** Reversible by updating the reviewed registry and shareability mapping when provider/source terms change; remove eligibility immediately when a source cannot be verified.

### DEC-035: Keep Proposed Schedule Work as a Prompt 11 Backend Follow-Up
- **Date:** 2026-11-25
- **Context:** Prompt 12's plan response still lacks a proposed timeline, and Prompt 13 must not fabricate one client-side.
- **Decision:** Assign proposed-schedule orchestration, versioned response serialization, and independent validation to a Prompt 11 backend follow-up. Do not claim end-to-end optimizer alternatives until that API response exists and its data gates pass.
- **Evidence / Source:** `backend/app/schemas/api.py` `PlanGenerationResponse`, `backend/app/api/v1/plans.py`, `docs/backend-api.md`, and the current frontend's empty `move_options` request.
- **Alternatives Considered:** Generate a timeline in React or re-label the baseline as a proposed plan. Rejected because policy and optimization logic belong in backend services and the current API has no proposed result.
- **Consequence:** Prompt 13 surfaces the dependency, and transport/household plan alternatives remain unavailable through the guest flow.
- **Reversibility:** Reversible once the backend follow-up returns independently validated alternatives and contract/integration tests pass.

### DEC-036: Preserve Baseline Until Optimizer Inputs Are Fully Supported
- **Date:** 2026-11-25
- **Context:** Prompt 11B requested optimizer-backed proposed schedules, but the live plan path supplies only a model forecast and lacks reviewed indoor factors, complete environment-specific uncertainty inputs, current AQI/policy applicability, and non-empty adult-confirmed move options from the frontend.
- **Decision:** Add an additive nested `schedule_schema_version: "1.0"` response contract that always includes the confirmed baseline and permits a proposed timeline only when marked independently validated and structurally consistent. Until a production planning-data builder can satisfy optimizer and validator requirements, return `proposed: null`, `not_generated`, and deterministic abstention reasons. Do not invent concentration ranges, extrapolate outdoor values indoors/commutes, or issue claims.
- **Evidence / Source:** `backend/app/services/orchestration.py`, `backend/app/services/optimizer.py`, `backend/app/schemas/optimizer.py`, `data/indoor_scenario_registry.json`, `data/optimizer_config.json`, and `backend/tests/test_optimizer.py`.
- **Alternatives Considered:** Feed point forecasts into synthetic low/central/high profiles, use outdoor PM2.5 for indoor/commute intervals, or return a schedule before independent validation. Rejected because these approaches fabricate scientific inputs or make an unvalidated result look safe.
- **Consequence:** The API now communicates the confirmed baseline and machine-readable schedule abstention without breaking existing 1.0 consumers. A genuinely validated proposed household schedule remains unavailable; optimizer orchestration stays blocked until input evidence and validator integration are implemented.
- **Reversibility:** Revisit when reviewed indoor scenario inputs, validated uncertainty ranges, complete AQI/policy coverage, eligible adult-confirmed move options, and a production planning-data builder are available.

### DEC-037: Keep Profile Persistence Device-Local and Allowlisted
- **Date:** 2026-11-25
- **Context:** Prompt 14 requires persistence and export/deletion without login or cloud storage, while never retaining raw natural-language routine descriptions.
- **Decision:** Store only an explicitly adult-confirmed structured household profile in versioned IndexedDB. Validate fields against an allowlist, migrate the supported legacy record envelope, and discard malformed/future-schema records. Keep Action Library completion reports session-only and label them `User-reported`.
- **Evidence / Source:** `frontend/src/services/localData.ts`, `frontend/src/App.tsx`, and `frontend/tests/privacy-offline.test.mjs`.
- **Alternatives Considered:** Persist raw routine prose, place household state in URLs, or add cloud/account persistence. Rejected because these expand sensitive data retention and are outside this phase's scope.
- **Consequence:** The guest flow remains usable in memory if IndexedDB is unavailable. Export includes only structured profile and session reports; clear-profile and delete-all verify removal from relevant stores. Device-local IndexedDB is not encryption against same-origin script or device access.
- **Reversibility:** Schema changes require a version increment and migration/rejection tests; deletion and export controls stay paired with any persistence expansion.

### DEC-038: Cache Only the Application Shell and Validated Public Air Context
- **Date:** 2026-11-25
- **Context:** Offline support must not turn stale observations into current values or make an abstention look like a successful plan.
- **Decision:** The service worker precaches an allowlisted build shell and never intercepts `/api` paths. IndexedDB may retain validated shared locality context and live, non-fixture air observation/forecast context with original timestamps/provenance. Offline cards label values stale, and cached air cards cannot be shared. Plans, abstentions, claims, profiles, and receipts are not cached as API responses.
- **Evidence / Source:** `frontend/public/service-worker.js`, `frontend/src/services/localData.ts`, `frontend/src/components/air/AirQualityPanel.tsx`, and `frontend/tests/privacy-offline.test.mjs`.
- **Alternatives Considered:** Cache arbitrary fetch responses or serve cached measurements with a current label. Rejected because that risks retaining household data and misrepresenting freshness or plan validity.
- **Consequence:** The app shell can open offline; data-dependent planning still follows actual backend contracts. Controlled worker tests and the production build pass; real-browser behavior remains unverified.
- **Reversibility:** Any future cached resource must be explicitly classified, validated and tested for privacy, provenance, freshness, and offline display state.

### DEC-039: Replay Only Pinned Archives and Abstain Without Household Inputs
- **Date:** 2026-11-25
- **Context:** Prompt 15 requested reproducible historical replay through shared provider normalization and downstream validation. Available archives are a gridded Open-Meteo probe capture and a CPCB station snapshot fixture.
- **Decision:** Add a read-only archive adapter over the fixed Open-Meteo fixture and reuse its existing normalizer. Preserve original retrieval timestamp, model/source provenance, station mapping relationship, resolution, units, and non-live archive flags. Expose a versioned replay response that always states `REPLAY / HISTORICAL DATA` and deterministically abstains. Do not invoke exposure/optimizer/claim generation or present a validated plan without the required household, indoor, uncertainty, AQI, and policy inputs.
- **Evidence / Source:** `data/fixtures/delhi_open_meteo_probe_fixture.json`, `data/fixtures/cpcb_delhi_station_fixture.json`, `backend/app/integrations/archive.py`, `backend/app/integrations/open_meteo.py`, `backend/app/services/replay.py`, and `backend/tests/test_historical_replay.py`.
- **Alternatives Considered:** Treat the mapped station name as the source station; fill uncovered hours; derive household concentration from outdoor model values; synthesize uncertainty ranges; or generate claims from a historical forecast. Rejected because the archive does not support those claims.
- **Consequence:** The endpoint supports an explicitly historical model-forecast demonstration with deterministic abstention only. Prompt 11B remains blocked; replay does not provide validated calculations.
- **Reversibility:** Expand only when archives preserve quality-reviewed station identity/records and all downstream services have complete, validated historical inputs.

### DEC-040: Keep the Release Candidate Conditional on Audit Findings
- **Date:** 2026-11-25
- **Context:** Prompt 16B required final regression, browser, dependency, privacy, scientific-integrity, accessibility, performance, and historical replay review. The Windows sandbox blocked event-loop socketpair setup, and package scans exposed outstanding frontend development-tool advisories.
- **Decision:** Preserve the existing HTTPX endpoint tests and run the full suite with the Windows Selector policy outside the restricted sandbox and with its existing opt-in flag. Record the passing result without treating it as live-provider verification. Do not perform an unreviewed Vite major upgrade during the audit. Treat the release candidate as conditional until the Vite/esbuild advisories, registry pytest fixture errors, and real-browser offline/accessibility gaps are resolved.
- **Evidence / Source:** Prompt 16B test run (229 passed); `npm audit` (Vite high and esbuild moderate); `scripts/tests/test_registries.py` (one pass, two undefined-fixture errors); production preview inspection; reports under `docs/quality/`.
- **Alternatives Considered:** Delete/skip HTTPX tests, suppress the dependency audit, or make a broad Vite upgrade during verification. Rejected because these would obscure the release state or introduce unverified changes.
- **Consequence:** Prompt 16 is a **CONDITIONAL PASS** for audit completion, not release approval. Prompt 11B remains blocked, and Prompt 17 has not started.
- **Reversibility:** Reassess when the dependency update is reviewed and tested, registry harness is fixed, and device/browser behavior is verified.

### DEC-041: Ignore `Vary` Only for the Allowlisted Shell Cache
- **Date:** 2026-11-25
- **Context:** Offline reload served the cached HTML shell but failed parser-initiated module and stylesheet requests with `net::ERR_FAILED`. The static host added `Vary: Origin`; install-time `cache.addAll` stored responses fetched without an `Origin` header, while `crossorigin` module/style requests included one. `cache.match(request)` therefore missed the cached assets.
- **Decision:** Match cached requests in the service worker with `cache.match(request, { ignoreVary: true })` and `cache.match('/index.html', { ignoreVary: true })`. Keep the cache restricted to allowlisted same-origin public shell paths and keep `/api` outside service-worker interception. Add a regression assertion that a cached asset with `Vary: Origin` is returned only when `ignoreVary` is used.
- **Evidence / Source:** `frontend/public/service-worker.js`, `frontend/tests/privacy-offline.test.mjs`, and the 35/35 Chromium/Chrome production-preview runs in `docs/quality/browser-and-pwa-report.md`.
- **Alternatives Considered:** Cache arbitrary requests, strip `Origin` from requests, or add provider-specific `Vary` handling. Rejected because the first expands the cache boundary and the others add complexity without changing the fact that these are public, same-origin build assets.
- **Consequence:** Offline shell navigation and its module/style assets now load together. Ignoring `Vary` does not expose private or cross-origin responses because the cache remains path- and origin-allowlisted.
- **Reversibility:** Revisit if the shell cache expands beyond public build assets or if a future host serves different content by `Origin` within the allowlisted paths.

### DEC-042: Close 16C as a Verification Pass, Not a Release Approval
- **Date:** 2026-11-25
- **Context:** Prompt 16B left Vite/esbuild advisories, a broken registry pytest harness, unavailable Python scanning, and unverified browser/offline/accessibility behavior. Prompt 16C verified the installed patched toolchain, repaired test execution, scanned Python packages, exercised the production preview in Chromium and Chrome, and ran axe/keyboard/reflow checks.
- **Decision:** Mark Prompt 16C **PASS** for remediation and verification. Keep overall release readiness **CONDITIONAL PASS** because Prompt 11B's verified planning-data/proposed-schedule path remains blocked, production deployment controls were not exercised, and real-device/install/screen-reader coverage is incomplete. Fix the measured contrast and mobile-overflow defects without claiming WCAG conformance. Do not start Prompt 17.
- **Evidence / Source:** 23 frontend tests, 229 backend tests, 3 registry tests, `npm audit` 0, `pip-audit` clean, 35/35 browser checks in Chromium `156.0.8078.4` and Chrome `158.0.8127.38`, and the axe/keyboard results in `docs/quality/`.
- **Alternatives Considered:** Declare the release ready after the advisory and browser checks, or waive the remaining accessibility/device gaps. Rejected because the validated household plan is still unavailable and the untested production/device surfaces remain release gates.
- **Consequence:** The remaining release blockers are explicit: Prompt 11B inputs, production deployment security, real-device/install/screen-reader acceptance, and re-auditing unpinned Python requirements. The offline cache defect is closed and regression-covered.
- **Reversibility:** Reassess when Prompt 11B is unblocked and the production/device verification gates are completed; reopen if the shell cache scope or deployment host changes.

### DEC-043: Keep the Public Optimizer NO-GO Pending Verified Planning Inputs
- **Date:** 2026-11-26
- **Context:** Prompt 11C assessed whether the deterministic optimizer could be connected to the public plan route using obtainable, normalized, validated environmental and household inputs. Live probes, official GRAP orders, indoor evidence, source URL audits, and code inspection found material gaps.
- **Decision:** Record Prompt 11C as complete but **NO-GO** for public-route optimizer integration. Keep Prompt 11B **BLOCKED**. Do not substitute Open-Meteo modelled grid data for station observations, synthesize indoor factors, infer GRAP from AQI, invent household move options, or expose a proposed schedule without complete validated inputs. Preserve the public route's baseline-preserving abstention. Retain empty/unavailable indoor factors and all seven indoor Action Library entries as `not_assessed`.
- **Evidence / Source:** `docs/data-readiness/feasibility-and-go-no-go.md` and companion reports; `provider-probe-results.json`; `caqm-grap-verification.json`; `backend/app/services/orchestration.py`; `backend/app/services/policy.py`; `backend/app/services/aqi.py`; `frontend/src/App.tsx:253`; `data/indoor_scenario_registry.json`; `data/optimizer_config.json`.
- **Alternatives Considered:** Connect the optimizer using modelled Open-Meteo data; derive indoor factors from the reviewed studies; use the IITM EWS label as a GRAP stage; infer missing movement options; or generate a proposed schedule with an unknown/partial comparison. Rejected because each would create unsupported claims, unsafe policy status, or a plan the deterministic validator cannot defend.
- **Consequence:** Twelve readiness categories remain blocked or conditional; overall data readiness is **BLOCKED**. The evidence package is complete, including the five-locality spatial artifact, but live station access/schema, indoor scenarios, household move-option inputs, National AQI, automated GRAP, Open-Meteo cadence/licence, and source-registry fixes remain prerequisites.
- **Reversibility:** Reassess when authenticated station data with verified mapping, a review-approved indoor configuration, adult-confirmed movement inputs, a verified current-GRAP mechanism, complete optimizer inputs, and source/licence resolutions are available. Do not unblock Prompt 11B by weakening validation or provenance.

### DEC-044: Planning Capability Feasibility — Level 1 Path Forward and Capability Status Separation
- **Date:** 2026-11-27
- **Context:** Prompt 11D.1 investigation assessed whether VAYU can legitimately support three capability levels: Level 1 (constraint-only feasibility scheduling), Level 2 (trip-level exposure scenario comparison), and Level 3 (full 24-hour household exposure comparison). The investigation used current code, Prompt 11C evidence, and governance records.
- **Decision:**
  1. **Do not reopen Prompt 11B** — full validated planner remains BLOCKED (DEC-043 stands).
  2. **Level 1 (Constraint-only feasibility scheduling): IMPLEMENTABLE_AFTER_INPUT_UI** — core swap logic, fixed-commitment preservation, and feasible-window enforcement exist in optimizer; missing adult-confirmed input UI (feasible windows, commute mode, indoor scenario, budget, move options) and a clean architectural separation from the environmental optimizer. Authorize a new `FeasibilityScheduler` service and `POST /api/v1/schedules/feasibility` endpoint returning `FEASIBILITY_ONLY` status, contingent on input UI completion.
  3. **Level 2a (Outdoor time-window comparison with Open-Meteo): EXPLORATORY_ONLY** — hourly modelled output available with explicit provenance; native 60-min cadence unresolved; 45 km grid collapses 5 localities to 2 unique series; non-commercial licence. Authorize an `EXPLORATORY_MODELLED_SCENARIO` endpoint for trip-window comparison, contingent on Open-Meteo commercial licence resolution and explicit labelling.
  4. **Levels 2b (Commute), 2c (Observed station trip), 2d (Indoor/outdoor trip), and Level 3 (Full 24-hour): BLOCKED** — each has independent unmet prerequisites (route/vehicle data, authenticated station data, indoor factors, National AQI, GRAP automation, move options, emission factors, Open-Meteo cadence/licence, source registry fixes). No single prerequisite unblocks Level 3.
  5. **Add `ScheduleResultStatus` enum** with `FEASIBILITY_ONLY`, `EXPLORATORY_MODELLED_SCENARIO`, `VALIDATED_TRIP_COMPARISON`, `VALIDATED_24H_HOUSEHOLD_PLAN` to prevent semantic confusion across API, UI, offline cache, and Air Card sharing.
  6. **Prohibit** any `FEASIBILITY_ONLY` or `EXPLORATORY_MODELLED_SCENARIO` output from entering the numerical claim registry, evidence receipts, shareable Air Card, or offline validated-plan cache.
- **Evidence / Source:** `docs/data-readiness/planning-capability-feasibility-11d1.md`; Prompt 11C evidence catalogue (`provider-probe-results.json`, `caqm-grap-verification.json`, `open-meteo-spatial-grid.json`, eight data-readiness reports); current optimizer (`optimizer.py`), orchestration (`orchestration.py`), exposure (`exposure.py`), frontend request builder (`App.tsx:251-254`), and schemas (`optimizer.py`, `timeline.py`).
- **Alternatives Considered:** Reusing optimizer with a mode flag (Option B) — rejected due to coupling risk; exposing Level 2a as validated — rejected due to unresolved cadence, grid coarseness, licence; unblocking 11B by weakening gates — rejected per DEC-043 and AGENTS.md §6.3/6.5.
- **Consequence:** Level 1 and 2a may proceed as separately labelled, explicitly delimited capabilities after their respective prerequisites; 11B remains BLOCKED; no production code changed by this decision.
- **Reversibility:** Reversible if evidence landscape changes (e.g., indoor factor set validated, station data authenticated, GRAP automated). Each blocker independently reversible. Do not unblock 11B by weakening validation or provenance.

### DEC-045: Canonical Environmental Data Model Adoption
- **Date:** 2026-11-27
- **Status:** PROPOSED — NOT APPROVED
- **Context:** Prompt 11D.2 investigation produced a canonical logical data model for environmental inputs to replace the current provider-specific schemas (`NormalizedObservation`, `NormalizedForecast`) with a unified, provenance-rich model.
- **Decision:** Adopt the following canonical contracts as the authoritative logical data model for all environmental data:
  1. `EnvironmentalSource` — provider/product descriptor with licence, terms, resolution, cadence
  2. `EnvironmentalMeasurement` — single pollutant value with full provenance, quality, spatial/temporal metadata
  3. `SpatialReference` — grid cell, monitoring station, or locality with mapping metadata
  4. `TemporalResolutionMetadata` — provider-returned vs verified native cadence, interpolation approval
  5. `EnvironmentalSeries` — time series with coverage, freshness, transformation lineage, eligibility
  6. `DataQualityAssessment` — 13-dimension structured quality assessment
  7. `ProvenanceRecord` — 6-dimension provenance (measurement origin, temporal context, quality, verification, permitted use, computation eligibility)
  8. `LicenceAndUseRecord` — separate data licence vs API service terms, permitted-use metadata
  9. `ProviderFailure` — typed error taxonomy with categories
  10. `EnvironmentalProfileEligibility` — per-use-case eligibility with reasons
- **Evidence / Source:** `docs/data-readiness/environmental-data-contract-11d2.md`; current provider-specific schemas (`NormalizedObservation`, `NormalizedForecast`, `PlanningData`, `ConcentrationProfile`); 11C probe artefacts.
- **Alternatives Considered:** Extending `NormalizedObservation`/`NormalizedForecast` incrementally — rejected because they conflate provenance, quality, licence, and spatial metadata in single objects; cannot represent multi-dimensional provenance or licence/use separation.
- **Consequence:** All new provider adapters, normalizers, and downstream services must produce/consume canonical contracts. Existing provider-specific schemas become legacy adapters. No production code changed by this decision.
- **Reversibility:** Reversible by maintaining adapter layer; canonical model is additive.

### DEC-046: Provider Adapter Mapping Standardization
- **Date:** 2026-11-27
- **Status:** PROPOSED — NOT APPROVED
- **Context:** Current provider adapters have inconsistent field mappings and undocumented transformations.
- **Decision:** Standardize all provider adapter mappings per `provider-adapter-mapping-11d2.md`. Every provider adapter must classify each output field as:
  - **Direct** — field exists in provider payload with correct semantics
  - **Normalized** — provider-specific → canonical transformation required
  - **Derived** — computed from multiple fields or external reference
  - **Unavailable** — not provided by provider / blocked by auth
  - **Unknown** — not observed in probes; must not be assumed
- **Evidence / Source:** `docs/data-readiness/provider-adapter-mapping-11d2.md`; current adapter code (`open_meteo.py`, `cpcb.py`, `openaq.py`); 11C probe JSON artefacts.
- **Alternatives Considered:** Ad-hoc mapping per adapter — rejected due to inconsistency and auditability gaps.
- **Consequence:** All provider adapters must implement mapping matrices; unmapped fields must be explicitly marked `Unavailable` or `Unknown`. No production code changed by this decision.
- **Reversibility:** Reversible by reverting mapping matrices.

### DEC-047: Data Quality & Freshness Policy Adoption
- **Date:** 2026-11-27
- **Status:** PROPOSED — NOT APPROVED
- **Context:** Current quality checks are embedded in adapters/validators with no unified policy.
- **Decision:** Adopt the data quality, freshness, and coverage policy per `data-quality-freshness-policy-11d2.md`:
  1. **13 Quality Dimensions** — schema, pollutant, unit, numeric, timestamp, duplicates, temporal coverage, staleness, spatial resolution, source reliability, licence, provenance completeness, model cadence certainty
  2. **Freshness by Source Type** — station obs ≤3h (proposed, not exercised); modelled current ≤3h (implemented adapter limit); forecast until first interval historical; fixture historical/non-live; policy/order has no approved TTL and requires manual verification
  3. **Coverage Reporting** — every series reports expected/present/missing/duplicate/invalid intervals and coverage ratio
  4. **Fail-Closed Rules** — per-source adapter failures, service hierarchy, downstream service gates
  5. **Use-Case Eligibility Matrix** — 12 use cases with explicit dimension thresholds
- **Evidence / Source:** `docs/data-readiness/data-quality-freshness-policy-11d2.md`; current adapter validation logic; DEC-013 thresholds; 11C probe results.
- **Alternatives Considered:** Ad-hoc validation per service — rejected due to inconsistency and missing coverage/freshness tracking.
- **Consequence:** All provider adapters, service layer, and downstream services must enforce policy. Unapproved thresholds marked OWNER/ENGINEERING DECISION REQUIRED require explicit approval before implementation.
- **Reversibility:** Reversible by reverting policy; thresholds versioned.

### DEC-048: Licence & Cache Boundary Architecture
- **Date:** 2026-11-27
- **Status:** PROPOSED — NOT APPROVED
- **Context:** Data licences and API service terms are conflated in `source_registry.json`; caching boundaries are implicit.
- **Decision:** Adopt licence/cache architecture per `licensing-and-cache-boundaries-11d2.md`:
  1. **LicenceAndUseRecord** — separate `data_licence` from `api_service_terms` per source
  2. **Per-Source Decisions** — Open-Meteo: CC BY 4.0 + non-commercial API (conditional); data.gov.in: blocked; OpenAQ: blocked; CAQM: conditional; etc.
  3. **Cache Eligibility Matrix** — Service Worker: shell only; IndexedDB: public context + adult profiles; Backend: modelled context only; Plan/claims never cached
  4. **Shareability Rules** — Air Card only for live Open-Meteo PM2.5 with approved licence row, adult attestation, explicit action
  5. **Licence Decision Register** — 16-source register plus 10 unresolved licence decisions with owner and evidence needed
- **Evidence / Source:** `docs/data-readiness/licensing-and-cache-boundaries-11d2.md`; current `source_registry.json`, `localData.ts`, `service-worker.js`, `air_quality_sharing.py`.
- **Alternatives Considered:** Conflating data licence and API terms — rejected per legal risk; caching plan responses — rejected per privacy/abstention integrity.
- **Consequence:** All caching layers and shareability gates must enforce matrix. Source registry corrections (D-016, D-017, D-018 and D-022–D-024) must be reviewed before application. No production code changed.
- **Reversibility:** Reversible by reverting matrix; decisions versioned.

### DEC-049: Source Registry Corrections
- **Date:** 2026-11-27
- **Status:** PROPOSED — NOT APPROVED
- **Context:** `data/source_registry.json` v1.0.1 has 16 sources with documented URL defects.
- **Decision:** Apply the following corrections after review (do not silently overwrite):
  1. `src_cpcb_aqi_2015` → `https://airquality.cpcb.gov.in/ccr_docs/How_AQI_Calculated.pdf` (200)
  2. `src_cpcb_aqi_about` → same CPCB cert problem; capture accessible copy
  3. `src_cpcb_aqi_completeness` → `https://airquality.cpcb.gov.in/ccr_docs/How_AQI_Calculated.pdf` (200)
  4. `src_cpcb_standards_2009` → obtain verified official copy
  5. `src_delhi_gazette_2026` → obtain accessible official notification copy
  6. `src_cdc_co_hazards_2022` → replace with `https://www.cdc.gov/carbon-monoxide/about/`
  7. `src_caqm_advisory18_2026` → replace with correct official PDF
  8. `src_caqm_grap_2026` → mark as SPA/navigation source; use official order PDFs
- **Evidence / Source:** `docs/data-readiness/source-and-licence-register.md` defect register; 11C probe results.
- **Alternatives Considered:** Silently overwrite registry — rejected per auditability; leave defects — rejected per data integrity.
- **Consequence:** Corrections to be applied after review; the registry remains unchanged in 11D.2. No production code changed.
- **Reversibility:** Reversible by reverting registry version.

### DEC-050: Status Semantics Extension
- **Date:** 2026-11-27
- **Status:** PROPOSED — NOT APPROVED
- **Context:** Current `OptimizerResultStatus` has only `RANKED`, `NO_FEASIBLE_ALTERNATIVE`, `UNAVAILABLE` — insufficient for multi-capability product.
- **Decision:** Extend status semantics with new `ScheduleResultStatus` enum:
  - `VALIDATED_24H_HOUSEHOLD_PLAN` — Level 3 full validated plan
  - `VALIDATED_TRIP_COMPARISON` — Level 2 validated trip comparison
  - `EXPLORATORY_MODELLED_SCENARIO` — Level 2a Open-Meteo exploratory
  - `FEASIBILITY_ONLY` — Level 1 constraint-only scheduling
  - `ABSTAINED` — Gates failed, reasons given
  - `UNAVAILABLE` — Provider/data missing
- **Evidence / Source:** `docs/data-readiness/planning-capability-feasibility-11d1.md`; DEC-044; current `OptimizerResultStatus` enum.
- **Alternatives Considered:** Overloading `OptimizerResultStatus` — rejected due to semantic confusion between optimizer-internal and plan-level status.
- **Consequence:** All plan/schedule responses must use `ScheduleResultStatus`. `FEASIBILITY_ONLY` and `EXPLORATORY_MODELLED_SCENARIO` outputs prohibited from claim registry, receipts, Air Card, offline cache. No production code changed.
- **Reversibility:** Reversible by reverting enum; schema versioned.

### DEC-051: Output Gating for Non-Validated Results
- **Date:** 2026-11-27
- **Status:** PROPOSED — NOT APPROVED
- **Context:** Non-validated results (feasibility-only, exploratory) must not enter validated-data pathways.
- **Decision:** Prohibit any `FEASIBILITY_ONLY` or `EXPLORATORY_MODELLED_SCENARIO` output from entering:
  1. Numerical claim registry (`ClaimRegistry`)
  2. Evidence receipts (`EvidenceReceipt`)
  3. Shareable Air Card (`air_quality_sharing.py`)
  4. Offline validated-plan cache (IndexedDB)
  5. Numerical claim rendering in UI
- **Evidence / Source:** DEC-044, `docs/data-readiness/planning-capability-feasibility-11d1.md`; current claim registry (`claims.py`), Air Card sharing (`air_quality_sharing.py`), `localData.ts`.
- **Alternatives Considered:** Allowing exploratory results in claim registry with flag — rejected due to risk of semantic confusion and accidental rendering.
- **Consequence:** Validators and renderers must check `ScheduleResultStatus` before admitting outputs. No production code changed.
- **Reversibility:** Reversible by removing gating; status enum versioned.


---

### DEC-052: Deadline-Day Scope Freeze and Honest Submission Invariants
- **Date:** 2026-11-29
- **Status:** APPROVED / ACTIVE (Scope Freeze)
- **Context:** Today is 29 November 2026, the final submission day for Hack2skill PromptWars Challenge 06. The repository requires a definitive freeze on truthful scope, explicit prohibition of unsupported claims, and clear identification of submission blockers without attempting last-minute implementation or feature additions.
- **Decision:**
  1. Freeze the product scope to verified, implemented capabilities only. Prompt 11B remains **BLOCKED**; Prompts 11D.2 through 11D.6 are **NOT AUTHORIZED** for execution today; Prompt 11B will not be reopened.
  2. The demonstrable golden path is frozen to: (a) Locality selection across 5 Delhi zones; (b) Open-Meteo modelled current conditions and hourly forecast with ~45 km grid and provenance labels; (c) Editable 24-hour adult-confirmed baseline routine; (d) Deterministic plan request returning explicit abstention (`proposed: null`); (e) Source-checked indoor action catalog inspection with `not_assessed` applicability; (f) Session-only `User-reported` action logging; (g) Explicitly labelled historical replay forecast demonstration with abstention; and (h) Offline application shell with stale-labelled cached air context.
  3. Strictly prohibit claims of: proposed schedule optimization, household exposure reduction percentages, runtime LLM personalized planning, live monitoring-station observations, current National AQI, current GRAP stage, validated indoor estimates, expert-reviewed actions, or street-level precision.
  4. Portal requirements remain unverified by direct portal inspection (browser subagent failed connection to Chrome DevTools); owner must manually verify official submission fields on the Hack2skill portal dashboard.
  5. Require explicit owner approval for all release actions: Git repository initialization, README creation, public cloud deployment, demo video recording, LinkedIn post publication, and final portal submission.
- **Evidence / Source:** `docs/submission/deadline-requirements-and-scope-freeze.md`, `AGENTS.md` Sections 1 & 6, `IDEATION.md`, DEC-043, DEC-044.
- **Alternatives Considered:** Fabricating mock proposed schedules or rushing unverified environmental inputs to claim a working planner. Strictly rejected per `AGENTS.md` rules against dummy functionality, fabricated claims, and hallucinated scientific outputs.
- **Consequence:** Preserves absolute scientific, security, and engineering integrity on submission day. Eliminates risk of disqualification or technical review failure.
- **Reversibility:** Irreversible for the 29 November 2026 Hack2skill Challenge 06 submission scope.


---

### DEC-053: Submission Documentation, Repository Hygiene and Assets Sign-Off
- **Date:** 2026-11-29
- **Status:** APPROVED / ACTIVE
- **Context:** Prompt 17B requires preparing the current, truthful VAYU implementation for public review without performing new feature development, ensuring repository hygiene, drafting submission assets, and verifying that documentation adheres strictly to the IDEATION order and honest scope.
- **Decision:**
  1. Author and verify `README.md` following the exact 9-part IDEATION structure: Problem vertical, Solution approach, How the application works, Architecture, Data sources & limitations, Impact methodology, Setup & deployment, Testing evidence, Security & privacy.
  2. Author and verify `SECURITY.md` establishing vulnerability reporting, child privacy guarantees, secrets handling, model isolation, and provenance tracking.
  3. Author and approve submission draft assets in `docs/submission/submission-assets.md` (short/medium project descriptions, architecture summary, limitations statement, testing evidence, AI usage disclosure, and LinkedIn post draft).
  4. Verify repository hygiene: 0 secrets, 0 files > 1 MB, 1.72 MB total footprint (well below 8 MB/10 MB limits).
  5. Require all release actions (Git init, GitHub remote, cloud deployment, video recording, LinkedIn publishing, Hack2skill submission) to remain strictly subject to explicit owner execution and approval.
- **Evidence / Source:** `README.md`, `SECURITY.md`, `docs/submission/submission-assets.md`, `docs/submission/submission-package-review.md`, Prompt 16C verification logs.
- **Alternatives Considered:** Claiming partial implementation of proposed schedules or omitting limitations from README. Strictly rejected per `AGENTS.md` Sections 1 & 8.
- **Consequence:** The repository is fully prepared for immediate public release upon owner authorization.
- **Reversibility:** Irreversible for Prompt 17B documentation baseline.

---

### DEC-054: Vercel Backend Service Root and Deployment Import Correction
- **Date:** 2026-11-29
- **Status:** APPROVED / ACTIVE (release-blocking remediation)
- **Context:** The public Vercel deployment returned HTTP 500 for `/api/v1/localities` and `/api/v1/health`. The backend service root was `backend`, so Vercel bundled only that directory. `backend/main.py` imports `backend.app.main`, but the parent `backend` package was absent from the bundle (`ModuleNotFoundError: No module named 'backend'`). `backend/app/services/claims.py` also reads repository-root `data/claims_config.json` at import time, so the data directory had to be inside the bundle as well.
- **Decision:**
  1. Set the backend service `root` to `.` and the explicit `entrypoint` to `backend.main:app`.
  2. Install dependencies explicitly with `python -m pip install -r backend/requirements.txt` so the repository-root `pyproject.toml` (pytest-only) cannot cause Vercel's uv-based installer to skip runtime dependencies.
  3. Keep `backend/main.py`, all API contracts, provider adapters, calculation code, and data files unchanged.
  4. Replace the routine privacy microcopy with the approved wording; no persistence or external-model behavior was added.
- **Evidence / Source:** Vercel `FUNCTION_INVOCATION_FAILED` response; local reproduction of `ModuleNotFoundError: No module named 'backend'`; import-time `FileNotFoundError` for `data/claims_config.json`; Vercel Services config reference; local HTTP checks in a temporary root-`.` bundle; `npm test`, `npm run type-check`, `npm run build`, and backend `pytest`.
- **Alternatives Considered:** (a) Keeping `root: "backend"` and adding a `sys.modules` import shim; rejected because the import-time data read would still fail and the data directory would remain outside the bundle. (b) Copying or moving `data/` into `backend/`; rejected because it duplicates or relocates versioned data and requires path changes across services, tests, and replay adapters. (c) Relying on Vercel auto-detection of `backend/main.py`; rejected because it did not resolve the parent-package import and is not explicit.
- **Consequence:** The backend bundle now contains the repository root, so `backend/` and `data/` resolve identically to local development. Production remains unverified until the owner redeploys. Prompt 11B remains **BLOCKED**; no scientific scope or claim boundary changed.
- **Reversibility:** Reversible by restoring the previous `vercel.json` service root; the application code is unchanged.

### DEC-055: CQ-01 Claim Issuance and Independent Validation Ownership
- **Date:** 2026-11-29
- **Status:** IMPLEMENTED / ACTIVE
- **Context:** F-01 in the Code Quality Forensic Audit found bidirectional service coupling: the issuer delegated validation to the validator, while the validator imported private issuance helpers for expected metrics, source/policy data, receipt construction, and abstention behavior.
- **Decision:** Make `claim_pipeline.py` the coordinator. Keep artifact creation in `claims.py` and independent verification in `claim_validator.py`. Move deterministic identity and bounded lookup state to `claim_registry.py`, read-only versioned resource loading to `claim_resources.py`, and deterministic abstention context/rules to `abstention.py`. Keep numerical expectation, receipt reconstruction, and evidence verification implemented independently in the validator. Promote claim/receipt lookup entries only after successful validation.
- **Evidence / Source:** CQ-01 changes and regression tests; backend claim, optimizer, orchestration, registry, and full Windows Selector/ASGI suites; frontend tests, type-check, and production build; `docs/architecture.md` and `docs/EXECUTION_STATE.md`.
- **Alternatives Considered:** (a) Leave validation calculations in a shared helper; rejected because shared issuer/verifier calculation code weakens independent verification. (b) Let the issuer call the validator; rejected because issuance then owns orchestration and retains reverse coupling. (c) Introduce persistent storage or external services; rejected as unnecessary for the current process-local contract.
- **Consequence:** Issuer has no validator dependency; validator has no issuer-private dependency. Claim IDs, schema versioning, provenance, receipts, fixture restrictions, deterministic abstention, unsupported numerical prose checks, fail-closed behavior, and API contracts remain enforced. Prompt 11B remains **BLOCKED** and the public plan route is unchanged. CQ-02 completion is recorded separately in DEC-056. This decision makes no claim about evaluation-score impact.
- **Reversibility:** Reversible by restoring the former service layout, though the one-way ownership boundaries should remain the architectural invariant.

### DEC-056: CQ-02 Targeted Quality Remediation F-04 through F-09
- **Date:** 2026-11-29
- **Status:** IMPLEMENTED / ACTIVE
- **Context:** The forensic audit identified missing service boundary types (F-04), overly broad CORS JSON exception handling (F-05), test modules importing builders from another test module (F-06), and provenance/tree/test-runner documentation drift (F-07–F-09).
- **Decision:** Annotate service contracts with concrete schema/domain types, define the locality record at its provider-service boundary, catch only `json.JSONDecodeError` before preserving the comma-separated CORS format, place shared deterministic optimizer builders in `backend/tests/support/optimizer_fixtures.py`, and correct the README and architecture inventory to match current provenance, source layout, dependency manifest, and Node test runner.
- **Evidence / Source:** CQ-02 regression coverage and backend/frontend verification; `README.md`, `docs/architecture.md`, `docs/EXECUTION_STATE.md`, and `docs/quality/code-quality-remediation-plan.md`.
- **Alternatives Considered:** (a) Broaden type annotations to `Any` or generic mappings; rejected because that would not clarify the service contracts. (b) Catch all parser failures and fall back; rejected because non-JSON errors should not be hidden. (c) Keep builders in the optimizer test module; rejected because other test suites then depend on that test module's implementation.
- **Consequence:** Existing runtime CORS formats, route payloads, and synthetic fixture semantics are preserved. No dependency or frontend runtime change was made. Prompt 11B remains **BLOCKED**; F-02, F-03, and F-10 remain outside CQ-02. No evaluation-score outcome is implied.
- **Reversibility:** Reversible by restoring previous hints, parser logic, test imports, and documentation wording; service behavior remains covered by regression tests.

### DEC-057: CQ-03 Runtime and Development Dependency Locks; Release Verification
- **Date:** 2026-11-29
- **Status:** IMPLEMENTED / ACTIVE — release remains conditional
- **Context:** F-10 identified test tooling in the deployment requirements and unpinned Python dependency resolution. The actual Vercel install command was confirmed to use `backend/requirements.txt`.
- **Decision:** Keep reviewed direct dependency ranges in `requirements.in` and `requirements-dev.in`; generate universal Python 3.12 lockfiles with transitive pins and artifact hashes. Keep pytest tools only in the development lock. Preserve the Vercel install command against the runtime-only lock, and retain the frontend npm lockfile.
- **Evidence / Source:** `backend/tests/test_quality_remediation.py`; clean runtime installation and `pip check`; compatible 30-package development environment; Python lock advisory scans; frontend `npm audit`; 239 backend tests, 3 registry checks, 23 frontend tests, TypeScript check, production build, and read-only public smoke checks in `docs/quality/release-readiness.md` and `docs/EXECUTION_STATE.md`.
- **Alternatives Considered:** (a) Keep pytest in the production install; rejected because it increases deployment scope without runtime need. (b) Use only unpinned ranges; rejected because repeatable releases require a resolved lock. (c) Replace the existing Vercel install path; rejected because it is the confirmed deployment contract.
- **Consequence:** Runtime and developer dependency ownership is explicit, with tested runtime installation and clean advisory results. CQ-03 code and lock changes remain local. The public deployment health route reports `environment=development`; Prompt 11B remains **BLOCKED**, so release is not approved. No claim is made about evaluation scores.
- **Reversibility:** Reversible by restoring a combined requirements file and its prior Vercel install path; this would restore test tooling to production resolution and unpinned runtime dependencies.
