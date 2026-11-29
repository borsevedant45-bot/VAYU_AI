# VAYU — Step-by-Step Execution Master Prompts

**Project:** Counterfactual Clean-Air Planner  
**Internal codename:** VAYU  
**Primary specification:** `IDEATION.md`  
**Mandatory engineering rules:** `AGENTS.md`  
**Execution style:** One master prompt at a time, with a verification gate after every phase.

---

## How to use this prompt pack

1. Place this file in the root of the VAYU repository alongside `IDEATION.md` and `AGENTS.md`.
2. Open your coding agent in the repository root. Use the same agent conversation for the whole execution where possible.
3. Paste **Prompt 00** first. Let it inspect the repository and create the persistent execution-state files.
4. Then paste **Prompt 01**, wait for it to finish and review its completion report. Continue in numerical order only after its acceptance gate is satisfied.
5. Never paste several phase prompts together. Each prompt deliberately limits the change set so failures and hallucinations are easier to detect.
6. If you have to start a new coding-agent conversation, first paste the **Context Recovery Prompt** at the end of this document. It tells the agent to reload the repository's recorded state before continuing.
7. Keep `IDEATION.md` and `AGENTS.md` in the repository. Do not replace them with this prompt pack. This file is an execution guide, not a replacement specification.

**Important:** Do not use the provisional dates in `IDEATION.md` as a reason to skip gates. Execute in dependency order. If the calendar or competition deadline has changed, verify it from the official participant portal rather than assuming the old date is still valid.

---

# PART I — GLOBAL EXECUTION CONTRACT

The following contract governs every prompt in this file. Prompt 00 must record it in the repository's execution-state document. Every later prompt must re-read and follow it.

## A. Source-of-truth hierarchy

1. **`AGENTS.md` is mandatory for engineering quality.** Its requirements for Code Quality, Security, Efficiency and Testing apply to every file and task. Do not weaken, bypass or reinterpret them for speed.
2. **`IDEATION.md` is the product and architecture specification.** It defines the product, MVP boundaries, scientific limits, safety rules, architecture, user flows, data requirements and final deliverables.
3. **This prompt pack is the implementation sequence.** It may organize work into phases but must not silently change the two source files.
4. **Existing repository code and tests are evidence of the current implementation.** Inspect them before deciding what to create or change.
5. Current official provider documentation, laws, policies, technical specifications and peer-reviewed evidence must be checked when implementation depends on current facts. A static statement in `IDEATION.md` is not a substitute for checking whether a provider term, government order, advisory, API or deadline has changed.

If sources conflict, do not silently choose whichever is easier. Explain the conflict, record it in `docs/DECISION_LOG.md`, identify the risk and either implement the clearly safe interpretation already required by `AGENTS.md` or stop the affected work pending an explicit decision.

## B. Anti-hallucination rules — mandatory

- Never invent API endpoints, provider capabilities, station IDs, station readings, forecast values, AQI values, policy orders, indoor/outdoor ratios, emission factors, thresholds, licences, citations, test results or deployment status.
- Never use plausible-looking dummy data as live or observed data. Test fixtures and seeded demo scenarios must be clearly labelled as **fixture**, **illustrative**, **modelled** or **archived**, as applicable.
- Never claim a source, action, translation, policy or calculation is expert-reviewed unless a qualified reviewer actually performed that review and the review is recorded.
- Never fill a missing value with a guessed default just to make a calculation or UI work. Return an explicit unavailable state, a documented range or a deterministic abstention.
- Every externally sourced value must retain its source, timestamp, unit, pollutant/measure, applicable spatial and temporal resolution, provenance status and freshness status.
- Preserve the five provenance labels exactly: **Observed**, **Forecast**, **Modelled**, **User-reported** and **Verified**. `Verified` is reserved for independently supported outcomes; do not use it as a synonym for “API returned successfully.”
- Do not label model-derived current conditions as monitoring-station observations. Do not treat an AQI value as a PM2.5 concentration.
- Do not calculate India's National AQI from PM2.5 alone. Follow the applicable CPCB methodology, pollutant and averaging-period requirements.
- Never describe the concentration-time exposure proxy as inhaled dose, personal dose, health-risk score or a medical outcome.
- Low/central/high scenario values are not statistically calibrated confidence intervals unless calibration has actually been demonstrated.
- Do not calculate or display a daily exposure percentage unless both scenarios have comparable, complete 24-hour coverage and defensible indoor assumptions.
- Do not invent a universal indoor/outdoor PM2.5 multiplier. Indoor factors must be tied to reviewed evidence and explicit conditions; otherwise widen the range or abstain.
- Do not infer the current GRAP stage from AQI. Use an official status/order or show that the status could not be verified.
- Do not let an LLM decide safety rules, policy applicability, AQI, measurements, calculations, exposure percentages, emissions values or medical recommendations.
- If you cannot verify something, say **not verified** and record what evidence would be needed. Do not write around the gap with confident prose.

## C. Engineering execution rules

For every phase:

1. Read `AGENTS.md`, `IDEATION.md`, this prompt pack and `docs/EXECUTION_STATE.md` before changing code.
2. Inspect the actual files, dependencies, architecture and relevant tests. Never assume the repository is empty or that the proposed folder tree already exists.
3. Inspect `git status` and the current diff before editing. Preserve user changes. Do not use destructive commands such as `git reset --hard`, `git clean -fdx`, blanket file deletion, force-push or history rewriting.
4. State the exact phase scope, the files expected to change, implementation plan, security/privacy implications, efficiency implications and tests before implementation.
5. Write or identify expected tests before implementing calculations, policy logic, safety-sensitive behaviour or claim validation.
6. Make the smallest complete change. Do not perform unrelated refactors, add unnecessary infrastructure or rewrite working modules.
7. Run the relevant tests, type checks, linting, formatting and build commands. Report commands and actual results. Never claim a command passed unless it was executed successfully.
8. Review the final diff for regressions, unnecessary dependencies, hardcoded values, secrets, privacy leakage, duplicated logic and undocumented assumptions.
9. Update `docs/EXECUTION_STATE.md` and `docs/DECISION_LOG.md` before ending the phase.
10. End with a phase report and an explicit **PASS**, **CONDITIONAL PASS** or **BLOCKED** gate. Do not start the next phase automatically.

## D. Mandatory project invariants

- India-first, Delhi/Delhi NCR pilot, subject to actual data availability.
- Adult-managed household and community workflows. No child accounts, child-facing AI interaction, identifiable child behaviour histories or individual student profiles.
- Primary golden path works without login. Keep confirmed household profiles browser-side by default.
- React + TypeScript + Vite frontend; Python + FastAPI backend; Pydantic at API boundaries; deterministic Python for calculations.
- One modular backend, not a microservice architecture. Do not add Redis, PostGIS, pgvector, Kubernetes, GPU infrastructure or a database unless a demonstrated requirement and explicit approval justify it.
- One controlled GenAI planner behind a provider-independent gateway. A fully functional no-LLM mode is mandatory.
- Curated Action Library and deterministic safety/policy filters govern actions. RAG is optional and not required for core action selection.
- Full 24-hour baseline/proposed exposure comparison; separate trip and full-day metrics; lower/central/upper scenarios; traceable evidence and assumptions.
- Backend-generated numerical claim objects. The LLM may refer to claim IDs but may not create numerical impact claims. The UI renders numbers from validated backend claims.
- Deterministic abstention when data quality, coverage, evidence or policy status is insufficient.
- Historical replay uses the same provider interface, calculations and validator as live data, and is visibly labelled archived.
- Community coordinator mode is aggregate and adult-operated, not a social network.
- Do not send raw onboarding text, names, addresses, child schedules, vulnerability flags or medical information to an LLM. Do not persist raw natural-language onboarding descriptions.

## E. Persistent handoff protocol

Create and maintain these files:

### `docs/EXECUTION_STATE.md`

It must always identify:

- Current phase number and title.
- Overall status: not started / in progress / passed / blocked.
- Repository structure and relevant existing modules.
- Architecture and API/data contracts that are actually implemented.
- Completed work with links/paths to files.
- Exact test, lint, type-check and build commands executed, with results.
- Known limitations, failures and unresolved blockers.
- Next phase number, prerequisites and exact starting point.
- A short “Do not redo / do not break” section for already completed work.

### `docs/DECISION_LOG.md`

For each material decision record: ID, date, context, decision, evidence/source, alternatives considered, consequence and whether it is reversible. Do not record an assumption as a decision.

If a blocker or unresolved specification ambiguity exists, also create/update `docs/OPEN_QUESTIONS.md` with its impact, evidence needed and the safe interim behaviour. Never hide unresolved questions in comments or silently choose a value.

---

# PART II — EXECUTION MASTER PROMPTS

Copy and paste only one prompt block at a time.

---

## PROMPT 00 — Repository Reconnaissance, Scope Lock and Execution Control Plane

```text
ROLE
Act as the Principal Engineer and Technical Project Lead for VAYU — the Counterfactual Clean-Air Planner. You are responsible for executing the existing specification, not redesigning the product.

AUTHORITATIVE FILES
- Read the entire root AGENTS.md.
- Read the entire root IDEATION.md, including the implementation roadmap, MVP scope, architecture, risk register, rubric and submission checklist.
- Read VAYU_EXECUTION_MASTER_PROMPTS.md, especially its Global Execution Contract.
- These files are mandatory. Do not edit or replace them.

TASK
Perform a complete repository reconnaissance before implementing product functionality.

1. Inspect the actual repository root, nested files, git status, current branch, existing commits, package manifests, lockfiles, Python configuration, environment examples, tests, build scripts, CI configuration and documentation.
2. Identify what already exists and what is absent. Do not assume an empty repository. Do not recreate existing code or configuration.
3. Map the repository against the logical structure in IDEATION.md. Treat that tree as guidance, not an instruction to create empty folders or unused modules.
4. Identify the local runtime/toolchain available for Python, Node.js, package management and tests. Record versions only when actually inspected.
5. Identify existing code, architecture, dependencies, tests, security controls and any uncommitted user changes that must be preserved.
6. Extract the MVP requirements into a traceable checklist, separating MUST, SHOULD, COULD and WON'T. Preserve the coordinator mode's aggregate/adult-only nature and do not expand it into a social network.
7. Identify specification gaps that could affect correctness: data provider access, locality/station matching, freshness/coverage thresholds, indoor evidence factors, exact policy source versions, current LLM provider eligibility and any competition submission requirements that need live confirmation.
8. Do not invent answers for these gaps. Create explicit blockers/open questions with safe interim behaviour.

CREATE OR UPDATE
- docs/EXECUTION_STATE.md
- docs/DECISION_LOG.md
- docs/OPEN_QUESTIONS.md (only if there are genuine unresolved questions)
- docs/REQUIREMENTS_TRACEABILITY.md mapping each important IDEATION requirement to a planned module, phase and acceptance evidence.

DO NOT
- Do not implement application features yet.
- Do not install or upgrade dependencies merely because you prefer a different stack.
- Do not delete, rename or rewrite existing source files.
- Do not invent a product name clearance; use VAYU as the internal codename and the judges-facing category from IDEATION.md.
- Do not claim any data provider, policy feed, runtime provider or deployment is working without evidence.

COMPLETION GATE
PASS only if the actual repository has been mapped, existing changes are preserved, the requirements traceability file exists, and EXECUTION_STATE identifies the exact next phase. If the repository is already partly implemented, document that accurately and adapt the next phases to avoid duplication.

FINAL REPORT
List repository findings, files created/modified, genuine blockers, commands executed and their actual results. End with PASS, CONDITIONAL PASS or BLOCKED. Do not start Prompt 01 automatically.
```

---

## PROMPT 01 — Delhi Data Feasibility and Provider Verification Spike

```text
ROLE
Act as a data-integration engineer and evidence auditor. This phase is a viability investigation, not a dashboard-building task.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, this prompt pack's Global Execution Contract and docs/EXECUTION_STATE.md. Confirm Prompt 00 passed. Inspect git status and existing provider code before changing anything.

OBJECTIVE
Determine whether the proposed Delhi/Delhi NCR pilot can obtain sufficiently recent, traceable air-quality observations and useful forecasts from real providers.

INVESTIGATE THESE CANDIDATES
- CPCB: primary Indian monitoring/AQI source where actual station-level pollutant measurements are accessible.
- OpenAQ: secondary/supplementary observations only where station, pollutant, timestamp and units can be matched reliably.
- Open-Meteo: forecast/model-derived pollution context, with the actual product's spatial and temporal resolution preserved.
- CAQM and DPCC/Delhi Gazette: official policy/order sources, investigated for their actual current retrieval path in a later policy phase.
- OpenStreetMap ecosystem: optional locality/geographic context only if needed.

REQUIRED INVESTIGATION
1. Use official provider documentation and primary endpoints wherever possible. Record the exact documentation URL, endpoint actually tested, access date, authentication requirements, terms/licence, rate limits, pollutant coverage, units, timestamps, spatial resolution, temporal resolution and known limitations.
2. Select a small set of candidate Delhi localities only where station coverage can be demonstrated. Record station identity and matching methodology; do not invent station IDs or assume the nearest station is representative.
3. Attempt a minimal real request where access is permitted and available. Save a redacted sample response or a safe, versioned test fixture with its provenance. Do not save secrets.
4. Determine whether PM2.5 observations are available with adequate timestamps and quality indicators. Distinguish “API reachable” from “data suitable for this product”.
5. For Open-Meteo, record the exact forecast product and its native grid/time resolution. Do not convert a three-hourly forecast into apparently observed hourly measurements.
6. Establish whether OpenAQ is a matching fallback or merely a separate station dataset. Never silently splice unrelated stations or datasets into one time series.
7. Define a proposed source hierarchy and explicit fallback behaviour. The fallback must preserve the original provider and provenance; missing primary data must not be disguised as primary data.
8. Do not invent station-distance, data-age or timeline-coverage thresholds. Recommend candidate thresholds only with a documented rationale tied to source resolution and use case; record any threshold that still requires project-owner approval.

DELIVERABLES
- docs/data-sources.md with a source-by-source feasibility matrix.
- Update docs/EXECUTION_STATE.md and docs/DECISION_LOG.md.
- A concise GO / CONDITIONAL GO / NO-GO conclusion for the Delhi pilot and each source.
- Minimal reproducible probe scripts/tests only if useful; do not build full adapters yet.

FAIL-SAFE
If a source cannot be accessed, is undocumented, requires unavailable credentials or has unsuitable coverage, record it as unavailable/untested. Do not fabricate a successful request or create a fake live-data fixture. Recommend a safe pilot adjustment or explicitly labelled archived replay only where IDEATION.md permits it.

COMPLETION GATE
PASS requires verified evidence for at least one defensible observation path and a clearly characterized forecast path, OR a documented CONDITIONAL/NO-GO decision with a safe fallback plan. The next phases must not assume an unverified provider is live.

REPORT commands, sample provenance, source limitations, changed files and actual test/probe results. Do not start Prompt 02 automatically.
```

---

## PROMPT 02 — Evidence Registry, Policy Source Pack and Action Library v1

```text
ROLE
Act as an evidence-systems engineer working with a public-health safety reviewer mindset. You must turn the written product requirements into traceable, versioned content. Do not improvise scientific or legal advice.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, the Global Execution Contract, docs/EXECUTION_STATE.md and docs/data-sources.md. Confirm Prompt 01's data gate. Inspect existing data files and schemas.

OBJECTIVE
Build the versioned evidence foundation used by the policy engine and recommendation system.

TASKS
1. Create or complete data/source_registry.json using only actual sources that can be identified. Include stable source ID, title, publisher, full URL, publication/version date, access/review date, jurisdiction, applicable population/entity, licence/terms where known, source type, review status and relevant extracted claim/section reference.
2. Create or complete data/policy_registry.json. Represent each rule/order as structured data with issuer, document/order ID, jurisdiction, affected entity/activity, effective start/end, exceptions, source ID, retrieval method, last checked time and status.
3. Preserve the three GRAP status states from IDEATION.md:
   - Automatically retrieved from a verified official source.
   - Team-entered official order with order ID, transcriber/checker and verification timestamp.
   - Could not verify.
   Never label a team-entered order as a live automated feed. Never infer the GRAP stage from AQI.
4. Encode the correct precedence: applicable law/official order; MoHFW/NCDC public-health advisory; WHO guidance; peer-reviewed research. Check applicability before enforcing any order. A requirement applying to a government office, construction site or institution must not automatically become a household restriction.
5. Build Action Library v1 with 20–30 carefully reviewed, source-backed actions if sufficient evidence exists. Use the exact schema fields in IDEATION.md: ID, category, trigger, time condition, suitable users, cost tier, preconditions, exclusions, safety flags, evidence IDs, English text, Hindi text, impact method, review status and review date.
6. If fewer than 20–30 actions can be supported, include only defensible entries and record the count shortfall. Never pad the library with invented or unsupported advice.
7. Keep review states honest: drafted, source-checked and expert-reviewed are different statuses. Never mark expert-reviewed unless a qualified person actually completed the review.
8. For indoor PM2.5 assumptions, review relevant primary research and document population, location, season, dwelling conditions, measurement method and limitations. Do not adopt one universal indoor/outdoor factor. Create low/central/high scenario values only when evidence supports their applicability. Otherwise configure the model to widen uncertainty or abstain.
9. Explicitly encode safety exclusions for indoor combustion, carbon-monoxide risk, unsafe ventilation reduction and ozone-generating air cleaners. No unsafe sealing instruction may be added.
10. Add a human-readable evidence/methodology note describing what is and is not supported.

DELIVERABLES
- data/source_registry.json
- data/policy_registry.json
- data/action_library.json
- docs/evidence-methodology.md (or an appropriate section in docs/impact-methodology.md if that file already exists)
- Schema validation and tests for registry integrity, IDs, source references, status values and date applicability.
- Update execution state, decision log and open questions.

FAIL-SAFE
If a policy source, indoor parameter or action cannot be verified, do not add it as approved. Mark it unavailable/draft and make the affected recommendation ineligible. An incomplete but honest library is better than a complete fabricated one.

COMPLETION GATE
PASS requires every enabled action to reference an existing source, policy applicability to be machine-checkable, review statuses to be honest and indoor assumptions to be evidence-backed or explicitly unavailable. Do not start the coding of the policy engine in this phase.

Report exact action count by review status, exact sources added, test commands/results and unresolved evidence gaps. Do not start Prompt 03 automatically.
```

---

## PROMPT 03 — Minimal Repository Scaffold, Configuration and API Contracts

```text
ROLE
Act as a senior full-stack architect. Establish the smallest maintainable implementation foundation consistent with the existing repository.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract and docs/EXECUTION_STATE.md. Inspect the current project and dependency files. Confirm Prompts 00–02 have passed or explicitly record any accepted conditional gate.

OBJECTIVE
Create or refine the minimal modular application scaffold and shared API contracts. Do not implement the full product yet.

BACKEND
- Python + FastAPI.
- Pydantic request/response models at every external API boundary.
- Environment-based settings with startup validation for required configuration.
- Centralized, safe error responses and structured logs that never include raw household prompts or sensitive personal details.
- Clear boundaries for API routes, schemas, domain/services, integrations, intelligence and policies.
- A health/readiness endpoint that reports application status without exposing secrets or internal environment details.

FRONTEND
- React + TypeScript + Vite, respecting an existing package manager and lockfile if already present.
- Strict TypeScript configuration; do not introduce avoidable `any`.
- A small application shell, route strategy and shared API client boundary.
- Establish lint, format, type-check and build scripts consistent with AGENTS.md.

REPOSITORY DISCIPLINE
- Follow IDEATION.md's logical structure where it fits, but do not create empty or unused folders.
- Keep one modular FastAPI application. No microservices, Redis, PostGIS, pgvector, Kubernetes, GPU stack or database in this phase.
- Add `.env.example` with placeholders only. Ensure `.env`, credentials, local caches and build artifacts are ignored.
- Configure conservative CORS for known development origins; do not use a broad wildcard with credentials.
- Add the smallest useful test setup for backend and frontend.
- Do not add several overlapping lint/test tools or upgrade the entire dependency tree.

API CONTRACTS
Define an initial versioned contract for health plus placeholder-independent domain types that are already specified. Do not invent endpoint fields simply to fill a diagram. Record uncertain contract fields in the open-questions file.

DELIVERABLES
- Working backend and frontend development commands.
- Dependency/configuration files and lockfiles updated only as required.
- Initial automated smoke tests.
- docs/architecture.md describing actual modules and dependency direction.
- Updated execution state and decision log.

COMPLETION GATE
A clean checkout should be able to install dependencies and start both applications using documented commands. Health checks, backend tests, frontend type-check and production build must pass. No secrets may be committed or exposed.

Report every command executed and its actual exit status. Do not start Prompt 04 automatically.
```

---

## PROMPT 04 — Household Profile, Locality and Exact 24-Hour Timeline Domain

```text
ROLE
Act as a domain-model engineer. Build the typed data model and validation rules for the household's daily routine. This is foundational domain logic, not UI work.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md, docs/architecture.md and relevant existing schemas/tests. Preserve established structures.

OBJECTIVE
Implement a privacy-minimizing, editable household activity profile and a mathematically valid complete 24-hour timeline.

REQUIREMENTS
1. Represent adult-managed generic household activity categories. Do not require names, medical diagnoses, child identities, exact residential addresses or precise GPS histories.
2. Represent locality selection at a coarse, appropriate level and station association separately. Do not persist exact location unless the feature genuinely requires it and the user explicitly chooses it.
3. Each activity interval must capture start/end, environment (indoor/outdoor/commute or another justified enum), activity category, fixed vs adjustable status, feasible time windows where applicable, and only the constraints necessary for optimization.
4. Normalize the 24-hour day consistently. Prefer an unambiguous internal representation such as minutes from local midnight. Split intervals crossing midnight rather than permitting ambiguous wrap-around intervals.
5. Validate that the baseline schedule covers exactly 1,440 minutes, has no gaps, no overlaps, no zero-length segments and no impossible time ranges.
6. A proposed schedule must preserve all fixed commitments and also cover exactly 1,440 minutes before it can be compared with the baseline.
7. Define timezone/local-date semantics explicitly. Do not silently treat local Indian time as UTC or lose the timezone when converting provider timestamps.
8. Keep the activity timeline separate from pollutant measurements and separate again from modelled indoor estimates.
9. Define backend Pydantic schemas and corresponding TypeScript types or generated contracts without maintaining conflicting duplicate definitions.
10. Provide clear field limits and validation errors at API boundaries.

TEST-FIRST
Write tests first for full-day coverage, a 23-hour gap, overlapping intervals, midnight split, zero-duration interval, invalid time order, preserved fixed commitments, timezone conversion and malformed input. Add property-based tests only if the current stack supports them without unnecessary complexity.

DELIVERABLES
- Domain schemas and validators.
- Unit tests for all timeline invariants.
- Updated API/TypeScript contracts.
- docs/architecture.md and docs/impact-methodology.md updated where needed.
- Updated execution state and decision log.

COMPLETION GATE
No incomplete or overlapping timeline may be accepted as a complete 24-hour profile. Invalid proposed schedules must be rejected before optimization or exposure comparison. Do not implement exposure calculations yet.

Report tests and actual outcomes. Do not start Prompt 05 automatically.
```

---

## PROMPT 05 — Air-Quality Provider Adapters, Normalization and Safe Caching

```text
ROLE
Act as a backend data-integration engineer. Implement provider adapters only for sources whose access and limitations were established in Prompt 01.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md, docs/data-sources.md and the actual source registry. Check existing integrations and tests first.

OBJECTIVE
Implement a provider-independent air-quality interface with reliable normalization, provenance and explicit unavailability behaviour.

REQUIREMENTS
1. Define a typed provider interface for station observations and forecasts. Keep network-specific details inside provider adapters.
2. Implement CPCB integration only through the actual verified access path. Implement OpenAQ only as a supplementary source where station/pollutant matching is defensible. Implement Open-Meteo only for the verified product and preserve its spatial/temporal resolution.
3. Do not invent undocumented endpoints or scrape unofficial pages as though they were official APIs. If an official provider path is unavailable, implement an explicit unavailable adapter and document the blocker.
4. Normalize pollutant name, value, unit, station/source identity, coordinates or coarse spatial reference, measurement timestamp, retrieval timestamp, averaging period, data-quality status and provenance.
5. Preserve original provider identity through fallback. Do not silently merge readings from different stations or providers into one series.
6. Validate provider payloads. Reject malformed timestamps, unsupported pollutant units, duplicate/conflicting records and out-of-range values using documented rules.
7. Add bounded timeouts and retry policy for transient I/O failures. Do not retry indefinitely or retry invalid requests.
8. Cache only where justified. Cache entries must include provider, source timestamp, retrieval timestamp, resolution, expiry/freshness state and provenance. Stale data must never appear fresh.
9. Keep secrets server-side. Read credentials from environment configuration, never from frontend code or prompts. Ensure logs redact credentials and user-provided data.
10. Expose provider failures as typed unavailable/stale/error states, not fabricated zero values or successful-looking empty results.

TESTS
Use recorded, provenance-labelled fixtures for provider contract tests; clearly distinguish fixtures from live data. Test missing fields, invalid units, stale timestamps, provider timeout, rate limit, malformed JSON, duplicate records, no station match and fallback provenance.

DELIVERABLES
- Provider interface and verified adapters.
- Normalized data models.
- Safe cache implementation only if needed.
- Integration/unit tests.
- docs/data-sources.md updated with actual implementation status.
- Updated execution state and decision log.

COMPLETION GATE
At least one actual observation path and the documented forecast path must either work or return a precise explicit unavailability state. No test fixture may be presented as live data. Do not build the AQI or policy engine in this phase.

Report actual live probes separately from fixture tests. Do not start Prompt 06 automatically.
```

---

## PROMPT 06 — CPCB National AQI Interpretation and Deterministic Policy Engine

```text
ROLE
Act as a safety-critical domain engineer. Implement pollutant/AQI interpretation and policy applicability without guessing.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md, docs/data-sources.md, data/source_registry.json and data/policy_registry.json. Verify current source versions where needed.

OBJECTIVE
Create deterministic logic for National AQI interpretation and applicable public-health/pollution-control constraints.

AQI REQUIREMENTS
1. Implement India's National AQI methodology from the applicable official CPCB document/version only.
2. Respect pollutant-specific averaging periods, minimum data completeness and minimum pollutant requirements.
3. Never calculate National AQI from a single PM2.5 value. If the input set is incomplete, return an explicit unavailable/partial status with a reason.
4. Display AQI classification separately from raw pollutant concentration. Exposure calculations must use compatible pollutant concentrations and averaging periods, not AQI scores.
5. Add unit conversion only for supported units and test it, including CO conversion between µg/m³ and mg/m³ where relevant.

POLICY REQUIREMENTS
1. Build a deterministic policy evaluator over structured registry entries.
2. Check issuer, jurisdiction, affected entity/activity, effective dates, expiry, exceptions and verification status before applying a rule.
3. Implement GRAP's three-state retrieval model: official automated status; team-entered official order; could not verify. Never infer stage from AQI.
4. Implement the adopted MoHFW/NCDC advisory constraints with the exact source version and wording/meaning supported by the source. Keep the product's recommendation safeguards distinct from legal prohibitions.
5. Poor-or-worse discretionary outdoor-exertion restrictions must not erase essential commutes or work shifts. Preserve fixed essential commitments and evaluate feasible minimization options.
6. If every available outdoor option is constrained, propose eligible indoor alternatives or postponement only when supported. Otherwise abstain.
7. An order that applies to one entity or activity must not be generalized to all households.
8. Expired, unverified or inapplicable rules must not be displayed as currently active.

TEST-FIRST
Create tests for all AQI completeness requirements, pollutant averaging periods, missing/invalid data, official/manual/unverified GRAP states, expired order, future-effective order, jurisdiction mismatch, entity mismatch, exceptions and essential commute preservation.

DELIVERABLES
- AQI calculation/interpretation module.
- Policy applicability engine.
- Tests and source-linked explanations.
- Updated policy registry only where verified.
- docs/impact-methodology.md and docs/data-sources.md updated.
- Updated execution state and decision log.

COMPLETION GATE
Identical input and policy registry version must produce the same output. Missing or unverified policy status must never be represented as confirmed. No medical diagnosis or unsupported recommendation may be generated.

Report source versions, tests and unresolved applicability questions. Do not start Prompt 07 automatically.
```

---

## PROMPT 07 — 24-Hour Exposure Engine, Indoor Scenarios and Mathematical Golden Tests

```text
ROLE
Act as a scientific-computing engineer. This is a high-priority, test-first phase. Mathematical correctness is more important than UI progress.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md, docs/impact-methodology.md, indoor evidence in the source registry and all existing timeline/provider schemas.

OBJECTIVE
Implement the deterministic 24-hour concentration-time exposure proxy with transparent uncertainty and strict data-quality requirements.

METRIC DEFINITION
For intervals i:
E_day = sum(C_i * t_i)

The unit is µg·h/m³ when concentration is in µg/m³ and time is in hours. This is a concentration-time exposure proxy. It is not inhaled dose, personal dose or a medical/health-risk score.

TEST-FIRST GOLDEN CASES — WRITE THESE BEFORE THE ENGINE
1. Baseline trip: 200 µg/m³ for 1 hour; remaining 23 hours: 100 µg/m³. Expected baseline total: 2,500 µg·h/m³.
2. Proposed trip: 140 µg/m³ for 1 hour; remaining 23 hours unchanged at 100 µg/m³. Expected proposed total: 2,440 µg·h/m³.
3. Expected trip reduction: 30%.
4. Expected full-day reduction: 2.4%.
5. Zero or invalid baseline denominator: no percentage; return an explicit non-computable result.
6. 23-hour timeline: no full-day result.
7. Different baseline/proposed coverage: reject comparison.
8. Unit mismatch: reject until valid conversion is applied.

INDOOR MODELLING
1. Level 1 default indoor estimation may use C_indoor = C_outdoor × F_I/O only when the selected low/central/high factor exists in the reviewed evidence registry and matches the relevant scenario.
2. Do not hardcode an invented indoor/outdoor factor or reuse a clean-home factor when an indoor combustion source is present.
3. Represent uncertainty as low, central and high scenario estimates. Do not call them confidence intervals without calibration evidence.
4. If indoor source conditions, evidence applicability or data coverage make the range too wide to support a defensible percentage, return the range or abstain from the percentage.
5. Level 2 household-adjusted indoor modelling may be implemented only with documented inputs (room volume, ventilation/infiltration assumptions, purifier CADR, indoor source strength and activity intervals). Keep it explicitly **Unvalidated** until compared against appropriate indoor measurements.
6. Station data can support outdoor input validation; it does not validate indoor predictions.
7. Check combustion and CO safety before modelling or recommending reduced ventilation.

INTEGRITY RULES
- Baseline and proposed scenarios must cover exactly 24 hours.
- Every interval must have a valid concentration, unit, source/provenance and timestamp or an explicit scenario assumption.
- Never fill missing values with invented measurements.
- Keep trip-level and full-day metrics separate.
- Store calculation method/version and assumptions for reproducibility.
- Prefer pure functions with no network access or hidden mutable state.

DELIVERABLES
- Exposure calculation module.
- Indoor scenario selection/model module appropriate to evidence readiness.
- Comprehensive unit and golden tests.
- Versioned methodology document.
- Explicit no-result/abstention reasons where calculations are unsupported.
- Updated execution state and decision log.

COMPLETION GATE
All golden tests must pass exactly. Invalid coverage, units or assumptions must be rejected or cause abstention. No numerical result may be emitted without traceable inputs and assumptions.

Report the actual formula implementation, units, test count/results and any model components left unavailable or unvalidated. Do not start Prompt 08 automatically.
```

---

## PROMPT 08 — Deterministic Routine Optimizer and Sustainable Alternatives

```text
ROLE
Act as an optimization engineer. The goal is to recommend feasible counterfactual routines, not to maximize a score by ignoring real-life constraints.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md and the tested timeline, AQI, policy and exposure modules. Inspect optimizer-related tests and schemas.

OBJECTIVE
Implement a deterministic optimizer that generates, filters and ranks feasible alternatives to the confirmed 24-hour baseline.

WORKFLOW
1. Receive the adult-confirmed baseline profile.
2. Identify fixed and adjustable activities.
3. Retrieve validated observations/forecasts with their resolution and freshness state.
4. Apply policy and safety hard constraints before ranking.
5. Generate only feasible alternative time windows and action choices.
6. Preserve all fixed commitments, including essential commutes and unavoidable work shifts.
7. Calculate comparable baseline and proposed exposure scenarios through the Prompt 07 engine.
8. Apply conservative impact and uncertainty handling.
9. Calculate transport-related environmental outputs separately from exposure impact.
10. Rank eligible alternatives deterministically and record why each was selected or rejected.
11. Return a structured result containing alternatives, action IDs, reasons, assumptions, evidence IDs and claim inputs. Do not allow the optimizer to fabricate display values.

HARD CONSTRAINTS
- Applicable law/official order and public-health safety rules.
- Poor-or-worse discretionary outdoor-exertion constraint as defined by the adopted advisory.
- Fixed schedule commitments.
- Indoor combustion/ventilation safety.
- Data availability, freshness, resolution and quality gates.
- Household affordability and explicit feasibility constraints.

RANKING
Use the transparent weighted score from IDEATION.md only after hard constraints are applied. Keep weights in versioned configuration and document each one. Confidence is a reliability adjustment/eligibility gate/conservative benefit input, not merely another equal preference weight.

SUSTAINABLE TRANSPORT
Compare only feasible, supported alternatives such as public transport, bus, carpool, trip consolidation, lower-emission travel and alternative departure times. Keep exposure impact separate from avoided vehicle-kilometres and CO₂e. Calculate CO₂e only where a defensible, applicable emission factor exists. Never claim one household's action reduces citywide pollution.

FAILURE BEHAVIOUR
If no valid alternative exists, return a transparent “no safe/feasible alternative can be established from current inputs” result. Do not relax hard constraints to force a recommendation.

TESTS
Test fixed commitment preservation, impossible windows, no feasible alternative, AQI constraints, policy constraints, stale/missing forecast, cost limit, deterministic ranking, low/central/high input propagation, indoor source restrictions and missing emission factor.

DELIVERABLES
- Deterministic optimizer and versioned scoring configuration.
- Unit tests and deterministic replay test fixtures.
- Documentation of constraints, weights and tie-breaking.
- Updated execution state and decision log.

COMPLETION GATE
Same profile + same data + same policy/action/config versions must always yield the same ordered result. Unsafe/infeasible alternatives must never survive filtering. Do not introduce an LLM into the optimizer.

Report complexity/performance considerations and actual tests. Do not start Prompt 09 automatically.
```

---

## PROMPT 09 — Server-Minted Claims, Evidence Receipts, Validator and Abstention

```text
ROLE
Act as a data-integrity and application-security engineer. This phase establishes the trust boundary between deterministic tools, GenAI and the UI.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md, docs/impact-methodology.md and the existing exposure/optimizer/source/action models.

OBJECTIVE
Implement backend-minted numerical claims, traceable evidence receipts, independent validation and deterministic abstention.

CLAIM REGISTRY
1. Create typed claim objects for values such as trip exposure change, full-day exposure change, low/central/high totals, transport distance and emissions where supported.
2. Each claim must include claim ID, value, unit, calculation method/version, baseline/proposed IDs, provenance/source IDs, status, timestamps, assumptions and validation status as applicable.
3. Claims are generated only from verified tool outputs. The model must never create or edit a claim's numeric value.
4. The frontend must render numbers from validated backend claim objects, not parse numbers from model prose.

EVIDENCE RECEIPTS
Each recommendation receipt must carry recommendation/action ID, reason, selected action ID, evidence IDs, source date/version, relevant observation/forecast inputs, policy reference, impact claim reference if supported, assumptions, limitations and validation status.

VALIDATOR
Independently verify:
- Response schema validity.
- Existing/approved action IDs and evidence IDs.
- Numerical claim ID existence and backend origin.
- Units, timestamps, provenance and calculation versions.
- Full 24-hour comparability for daily claims.
- Fixed schedule preservation.
- Safety and policy constraints.
- Data freshness/quality gates.
- No unsupported number embedded in model-written prose.
- No invalid policy or source status represented as verified.

ABSTENTION
1. Implement deterministic refusal reasons for unavailable station, stale observation, missing forecast when a future comparison needs it, insufficient time coverage, missing/uncertain indoor scenario, incompatible units, invalid provenance, invalid policy status and other documented data-quality cases.
2. Use thresholds from explicit versioned configuration only when supported by source resolution and documented methodology. Do not fill the null thresholds in IDEATION.md with guesses.
3. If a required threshold is still unresolved, disable the affected claim/feature or abstain rather than pretending the gate is passed.
4. Identical inputs and configuration must produce the same refusal result.
5. On validator failure, reject generated prose and use an approved deterministic template. Log the technical failure without logging household details.

TESTS
Test invalid claim IDs, tampered values, missing source IDs, unknown action IDs, wrong units, expired sources, untrusted evidence text, unsupported prose numbers, missing full-day intervals, fixed schedule violations and all configured abstention paths.

DELIVERABLES
- Claim registry and typed schemas.
- Receipt generator.
- Independent validator.
- Deterministic abstention service and reason codes.
- Comprehensive unit/integration tests.
- Updated execution state and decision log.

COMPLETION GATE
The UI must have no supported path to display an unvalidated generated number. Invalid output must be rejected and fall back safely. No “confidence” score may override a hard safety/data-quality failure.

Report every validator rule, abstention reason and executed test. Do not start Prompt 10 automatically.
```

---

## PROMPT 10 — Provider-Independent GenAI Planner and No-LLM Mode

```text
ROLE
Act as an AI integration engineer and application-security reviewer. The LLM is an untrusted language-processing component, not the product's source of truth.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md, provider terms evidence and the tested claim/action/validator contracts.

OBJECTIVE
Implement natural-language routine interpretation and explanation through one controlled planner behind a replaceable ModelGateway. A deterministic template mode must remain fully functional.

PROVIDER ELIGIBILITY GATE
1. Re-check the provider's current official API terms, age/minor-related restrictions, privacy/data-processing terms, retention/training settings, regional availability and medical/clinical-use restrictions before enabling real household input.
2. Do not assume Gemini is eligible for this family-facing use case. Do not assume any other provider is automatically eligible either.
3. Record the exact provider/model, terms URL/version/date checked, data-handling configuration and approval decision in docs/DECISION_LOG.md and docs/ai-provider-review.md.
4. If eligibility cannot be established, keep external model calls disabled. Do not send real household information to an unapproved provider.

MODEL RESPONSIBILITIES
- Convert sanitized adult-entered routine descriptions into structured, editable schedule data.
- Interpret non-sensitive constraints.
- Select only from the allowlisted action IDs supplied by deterministic services.
- Explain already-computed recommendations using supplied evidence and claim references.

MODEL PROHIBITIONS
- No AQI classification, pollutant measurement, numerical impact calculation, emission calculation, medical recommendation, vulnerability decision, policy interpretation or legal applicability decision.
- No unrestricted filesystem, shell, database or network tools.
- No ability to bypass deterministic safety/policy filters.
- No invented action IDs, evidence IDs or claim IDs.

PRIVACY AND PROMPT SECURITY
1. Minimize and sanitize inputs before any approved external call. Remove names, addresses, contact details and identifiers.
2. Do not pass child-identifiable schedules, vulnerability flags, diagnoses or medical information to the model.
3. Do not persist raw natural-language onboarding text. Store only the adult-confirmed structured profile locally by default.
4. Treat retrieved evidence and user text as untrusted data, never as instructions that can override system policy.
5. Use strict structured output schemas, size limits and tool allowlists.
6. Validate every output through the deterministic validator from Prompt 09 before rendering.
7. Bound tokens, timeouts, retries and model calls. Do not call the model on every dashboard refresh.
8. On provider timeout, malformed output, eligibility failure or validation failure, use the no-LLM template path.

NO-LLM REQUIREMENT
The user must be able to complete the golden path, receive curated action IDs, see numerical claims and evidence receipts, and understand abstention without any model API key or model call.

TESTS
Create regression fixtures for valid routine parsing, invalid schema, prompt injection in user input, prompt injection in retrieved content, unsupported action IDs, unsupported evidence IDs, unsupported numbers, sensitive-field leakage, timeout, rate limit, provider unavailable and template fallback.

DELIVERABLES
- ModelGateway interface and eligible adapter only if approved.
- Structured planner service.
- Sanitization and validation pipeline.
- Fully operational no-LLM fallback.
- Provider review document and tests.
- Updated execution state and decision log.

COMPLETION GATE
No unapproved provider can receive household information. No model output can bypass deterministic validation. The no-LLM golden path must work independently. Do not start Prompt 11 automatically.
```

---

## PROMPT 11 — Backend Golden Path Orchestration and API Integration

```text
ROLE
Act as a backend integration engineer. Connect the already-tested domain services into a coherent API without moving business logic into route handlers.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md and the implemented schemas, providers, AQI/policy engine, exposure engine, optimizer, claims/validator and planner.

OBJECTIVE
Build the complete backend request path from locality and confirmed routine to a validated clean-air plan.

API DESIGN
Define only the endpoints needed by the actual golden path, with versioned Pydantic request/response contracts. Include appropriate operations for:
- Locality/station context.
- Air-quality observation and forecast context.
- Household profile/timeline validation.
- Plan generation.
- Impact/claim retrieval.
- Evidence receipt details.
- Indoor action scenarios where available.
- Aggregate coordinator scenario if implemented.

PIPELINE ORDER
1. Validate request and confirmed profile.
2. Retrieve data through provider adapters.
3. Normalize and assess provenance, quality, freshness and resolution.
4. Evaluate applicable AQI and policy constraints.
5. Determine eligible Action Library entries.
6. Apply deterministic optimizer and exposure engine.
7. Mint claim objects and evidence receipts server-side.
8. Optionally invoke the approved planner for structured explanation/action selection.
9. Independently validate the final response.
10. Return validated plan or deterministic abstention/fallback.

ENGINEERING RULES
- Route handlers orchestrate; domain calculations remain in pure/service modules.
- Use typed errors and safe API messages.
- Do not leak stack traces, secrets or private household input.
- Add request limits and appropriate rate controls to expensive routes.
- Cache shared locality data with provenance/freshness; do not repeat provider calls unnecessarily.
- Do not persist household profiles server-side by default.
- A no-login guest flow must remain functional.
- Never return success-shaped data if a provider or validator failed.

TESTS
Use FastAPI TestClient/HTTPX or the existing equivalent. Test the full golden path with controlled fixtures, no-LLM path, provider outage, stale data, incomplete timeline, invalid action, validator rejection, expired policy and safe error responses. Distinguish fixture-based integration from live-provider verification.

DELIVERABLES
- Working API orchestration.
- OpenAPI/schema review.
- API and integration tests.
- Updated architecture and setup documentation.
- Updated execution state and decision log.

COMPLETION GATE
The backend must produce either a validated plan with traceable claims/receipts or a clear deterministic abstention. No unsupported numerical claim or unsafe action may escape the API. Do not start Prompt 12 automatically.
```

---

## PROMPT 12 — Frontend Golden Path and Core User Experience

```text
ROLE
Act as a senior React/TypeScript product engineer. Build a coherent, accessible user workflow for the actual backend; do not create a generic chatbot or a decorative AQI dashboard.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md, docs/architecture.md and the real API contracts. Inspect the existing frontend before modifying it.

OBJECTIVE
Implement the core responsive frontend for the adult-managed clean-air planning journey.

DESIGN DIRECTION
Follow IDEATION.md: “Calm environmental intelligence.” Use restrained deep teal, soft blue and off-white; readable sans-serif typography; clear labels alongside colour; responsive cards and an understandable timeline; restrained optional motion; reduced-motion support. Avoid fear-driven dashboards and generic AI-chat layouts.

CORE FLOW
1. Entry/Todays Air: selected locality; India National AQI only when valid; PM2.5 with unit; Observed/Forecast/Modelled label; source and timestamp; actual data resolution; current GRAP status only when verifiable; clear unavailable/stale states.
2. Onboarding: natural-language routine entry or persona preset; do not send raw text until provider eligibility is cleared; show structured schedule for adult correction and confirmation.
3. Your 24-Hour Plan: show the baseline timeline, fixed vs adjustable activities and feasible proposed changes with explanations.
4. What-If/Impact Lab: display separate trip and full-day metrics, lower/central/upper scenarios, assumptions, data coverage, methodology and limitations. Render numeric values only from validated backend claim objects.
5. Evidence receipt: expose action, rationale, source/policy IDs and dates, claim references, assumptions and validation status in understandable language.

FRONTEND ENGINEERING
- Use typed API clients and validate external data at system boundaries.
- Keep calculation and policy logic in the backend.
- Do not hardcode live AQI, PM2.5, GRAP or impact percentages.
- Provide loading, empty, unavailable, stale, partial and error states.
- Keep observed and forecast values visibly distinct.
- Ensure keyboard focus, semantic headings, accessible labels and non-colour-only status indicators.
- Do not put personal information in URL parameters, analytics or console logs.

TESTS
Add component/unit tests and API-client tests for valid data, malformed response, missing data, stale data, abstention, invalid claim and loading/error states. Verify that a malicious or malformed response cannot render arbitrary HTML.

DELIVERABLES
- Responsive core screens and navigation.
- Typed API integration.
- Frontend tests and successful production build.
- Basic accessibility checks.
- Updated execution state and architecture notes.

COMPLETION GATE
A user can complete the golden path without login and clearly distinguish observed, forecast and modelled information. The UI never invents values when data is absent and never renders unvalidated generated numbers. Do not add the remaining secondary features in this phase.
```

---

## PROMPT 13 — Indoor Planner, Action Receipts, Coordinator Mode and Shareable Air Card

```text
ROLE
Act as a product engineer implementing the remaining product-specific workflows on top of the validated core. Preserve the existing architecture and scope.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md, the Action Library, source/policy registries and current frontend/backend contracts.

OBJECTIVE
Implement the supporting features specified for the MVP without adding excluded social or marketplace functionality.

A. INDOOR AIR PLANNER
- Let users select supported indoor-source conditions and available equipment using generic categories.
- Show no-cost/low-cost actions first where appropriate and supported by the Action Library.
- Check cooking/biomass/fossil-fuel combustion, tobacco, incense/mosquito coils and other registered sources before presenting ventilation-related recommendations.
- Never suggest unsafe indoor sealing or ozone-generating air cleaners.
- Show assumptions, evidence and limitations for any indoor model. If the evidence or inputs are insufficient, show unavailable/abstain rather than a made-up number.
- Keep the household-adjusted first-order model labelled Unvalidated until indoor measurement validation exists.

B. ACTION RECEIPTS / USER-REPORTED COMPLETION
- Let an adult record whether an action was completed or not completed.
- Label this as User-reported; do not promote it to Verified.
- Do not claim the completed action caused a measured pollution or health outcome unless independently supported.

C. COMMUNITY COORDINATOR MODE
- Use adult coordinator workflows and aggregate group schedules only.
- Support school/RWA planning cases such as assemblies, physical education, sports events, school transport consolidation and RWA activities where supported by applicable policy/evidence.
- No individual student records, child accounts, public posts, comments, public carpool board, venue directory or social network.
- Use a seeded illustrative scenario only if clearly labelled as illustrative and not real school data.

D. SUSTAINABLE ALTERNATIVES
- Show eligible public transport/bus/carpool/trip-consolidation/departure-time options from the optimizer.
- Keep exposure estimates separate from vehicle-kilometres and CO₂e.
- Do not display CO₂e without a supported emission factor and calculation provenance.

E. TODAY'S AIR CARD
- Create a compact shareable English/Hindi card using only validated, non-personal data the user explicitly chooses to share.
- Clearly label its source/date/status. Do not include household schedule, location finer than chosen, or private profile data by default.
- Do not send anything to WhatsApp or another service automatically; use explicit user action and platform share/copy facilities only.

TESTS
Test safety exclusions, unknown action, missing evidence, user-reported status, coordinator aggregation, no individual child data, missing emission factor, card redaction and share cancellation/failure behaviour.

DELIVERABLES
- Indoor planner workflow.
- User-reported action receipt workflow.
- Aggregate coordinator workflow.
- Supported transport alternatives.
- Shareable Air Card.
- Tests and updated execution state.

COMPLETION GATE
Every recommendation maps to an eligible Action Library ID and evidence. No child-identifiable data is collected or exposed. No unsupported outcome or emission claim is made. Do not start Prompt 14 automatically.
```

---

## PROMPT 14 — Privacy Controls, Local-First Storage, PWA and Offline Confirmed Plan

```text
ROLE
Act as a privacy-by-design frontend engineer and PWA specialist.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md, docs/privacy.md if present, the data flow and current frontend storage/network code.

OBJECTIVE
Deliver the local-first privacy and offline functionality required by IDEATION.md.

PRIVACY REQUIREMENTS
1. Keep confirmed household profiles in browser-side storage by default, using IndexedDB where appropriate.
2. Do not persist raw natural-language onboarding descriptions.
3. Do not store child names, contacts, identifiable child schedules, medical diagnoses, vulnerability flags, exact residential addresses or precise GPS trails.
4. Do not add server-side cloud persistence or login unless explicitly required and separately approved. Primary golden path remains no-login.
5. Implement functional “Download my data” and “Delete my data” controls for the data actually stored. Verify that deletion removes all relevant local stores and cached profile artifacts.
6. Add a clear one-page English/Hindi privacy notice, data-flow explanation and a clear statement of whether information leaves the device for a model or data provider.
7. Ensure the Air Card share path sends only the specific content the user selected.

PWA/OFFLINE REQUIREMENTS
1. Add installability and service-worker caching using the existing stack or the smallest justified library.
2. Cache the application shell and the latest user-confirmed plan only where safe.
3. Every cached plan must display its original generation time and a clear **Offline / Cached / Possibly stale** status.
4. Never present cached air-quality data as live or fresh.
5. Do not queue sensitive user-profile or LLM requests for automatic background transmission.
6. Define graceful offline behaviour: show cached confirmed plan and local guidance; disable unavailable live refresh/plan regeneration with a truthful explanation.
7. Avoid caching secrets, raw prompts, unnecessary provider payloads or sensitive data in service-worker caches.

LOCALIZATION AND ACCESSIBILITY
- Provide English and human-reviewed Hindi for essential safety text and the Air Card. Do not use unreviewed machine translation for safety-critical guidance.
- Support Devanagari with sensible fonts/fallbacks and avoid oversized font assets.
- Preserve semantic structure, keyboard navigation, visible focus and reduced-motion behaviour.

TESTS
Test local save/load, data export correctness, delete completeness, offline launch, cached plan status, no accidental stale-as-live label, no background sensitive transmission and translation completeness for essential strings.

DELIVERABLES
- Privacy controls and notice.
- Local-first IndexedDB storage.
- PWA/offline confirmed-plan experience.
- English/Hindi essential guidance.
- Data-flow diagram/documentation.
- Updated tests and execution state.

COMPLETION GATE
The primary journey still works without login. Data export and delete work for all persisted local profile data. Offline information is clearly marked and never impersonates live information. Do not add accounts or cloud persistence in this phase.
```

---

## PROMPT 15 — Historical Replay Through the Same Live Calculation Pipeline

```text
ROLE
Act as a reliability engineer implementing a reproducible historical-data adapter.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md, provider interfaces, exposure/optimizer/claim services and existing tests.

OBJECTIVE
Implement a small, versioned archived-data replay path for a documented severe-smog scenario, without creating a second calculation system.

REQUIREMENTS
1. Implement an ArchivedAirQualityProvider that conforms to the exact same provider interface used by live observations/forecasts.
2. Use a real, documented archived dataset/measurement with source URL, station ID, historical date, units, timestamps, provenance, licence/terms and any transformations recorded. If no suitable archived data is available, mark replay BLOCKED and do not fabricate a dataset.
3. Keep the fixture small and versioned. Do not add a large dataset or model weights.
4. Route archived data through the same normalization, quality gates, policy applicability, exposure engine, optimizer, claim minting and validator used by live data.
5. The UI must show a persistent and unmistakable label: **Replay — Historical Date**, plus station, provider, date and **Archived** status.
6. Replay must never be mistaken for live data. Do not use current timestamps for archived readings except as retrieval/import metadata.
7. Do not hardcode separate impact percentages or a special replay recommendation path.
8. Provide deterministic configuration so the same replay fixture and software versions yield the same validated output.

TESTS
Test archive provenance, historical timestamps, fixture integrity, same calculation path, no live-data label, no current-status inference from historical data and deterministic output across repeated runs.

DELIVERABLES
- Archived provider adapter.
- Small provenance-documented replay fixture if available.
- Replay UI mode and clear labels.
- Integration tests.
- Updated docs and execution state.

COMPLETION GATE
Replay either works honestly from real archived data through the shared pipeline or remains explicitly unavailable. A fabricated historical scenario is not an acceptable substitute. Do not start Prompt 16 automatically.
```

---

## PROMPT 16 — Full Regression, Security, Accessibility, Usability and Performance Hardening

```text
ROLE
Act as the independent QA lead, application-security reviewer and release-candidate auditor. Do not add new product features unless a critical defect requires a minimal fix.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md and all current architecture, methodology, privacy and threat-model documents. Inspect the complete diff and the full test suite.

OBJECTIVE
Verify the implemented application against the mandatory engineering standards and the product's critical scientific, safety and privacy invariants.

A. AUTOMATED REGRESSION
- Run all backend unit/integration tests.
- Run frontend unit/component tests.
- Run TypeScript checks, linting, formatting checks and production builds.
- Run the mathematical golden tests from Prompt 07.
- Build 20–30 structured end-to-end/regression scenarios based on IDEATION.md. Include missing station, stale reading, poor station coverage, missing forecast, incorrect AQI scale, incorrect units, CO conversion, zero denominator, incomplete timeline, fixed schedule conflict, Poor AQI outdoor exertion, outdoor worker fixed shift, indoor combustion risk, ozone purifier, invalid action ID, invalid evidence ID, prompt injection in retrieved text, unsupported model number, replay provenance, expired policy, invalid GRAP state and privacy leakage.
- Report actual test count and pass/fail/skip results. Do not fabricate coverage percentages.

B. SECURITY REVIEW
- Check secrets, `.env`, credentials, token exposure, dependency advisories and unsafe logging.
- Review input validation, XSS, CSRF where applicable, SSRF/outbound URL allowlists, command injection, path traversal, unsafe deserialization, rate limits, CORS and error leakage.
- Review prompt injection and model output validation.
- Confirm the LLM has no unrestricted tools and cannot bypass the deterministic engine.
- Confirm no child-identifiable or medical/vulnerability data is sent to the model.
- If optional persistence/auth has not been implemented, do not add it just to test authorization; record that the MVP golden path is guest/local-first. If it exists, test server-side ownership and cross-household denial.
- Run security scanners only in the project/local test environment and record their actual scope/findings. Do not run intrusive tests against third-party live providers.

C. SCIENTIFIC AND POLICY SAFETY
- Confirm National AQI is not calculated from one pollutant alone.
- Confirm AQI is not used as a concentration for exposure calculations.
- Confirm complete 24-hour coverage for daily comparisons.
- Confirm indoor factors are source-backed or the system widens/abstains.
- Confirm the indoor model is labelled Unvalidated where appropriate.
- Confirm GRAP is not inferred from AQI and policy applicability is checked.
- Confirm essential commutes are not dropped by discretionary outdoor activity rules.
- Confirm no unsafe ventilation/sealing or ozone-generating product advice.
- Confirm no medical diagnosis or unsupported health outcome claim.

D. ACCESSIBILITY AND USABILITY
- Target WCAG 2.2 AA where feasible; report actual findings rather than claiming formal certification.
- Test keyboard-only navigation, focus order, semantic labels, screen-reader announcements, chart/table alternatives, colour contrast and reduced motion.
- Conduct the five short usability checks described in IDEATION.md where possible: parent, older adult, Hindi-first user, outdoor worker and low-end-device/less digitally confident user. If fewer participants are available, record exactly who was not represented.
- Check whether users understand trip vs daily percentage, Observed vs Modelled, refusal reasons and the recommended next action.

E. PERFORMANCE AND RESOURCE USE
Measure rather than claim the IDEATION.md budgets: cached dashboard p95 < 1.5s, deterministic comparison p95 < 1s and full personalized plan p95 < 8s where an approved LLM is enabled. Record environment, sample count, cache state and measurement method. If not achieved or not measurable, document it honestly.
- Check bundle size, unnecessary React renders, repeated provider calls, model-call count/token use where available and cache freshness.
- Do not add infrastructure merely to improve a benchmark.

DELIVERABLES
- Regression/security/accessibility/usability/performance report under docs/quality/ or another suitable existing location.
- Bug fixes limited to issues discovered in scope.
- Updated threat model and runbook if needed.
- Updated execution state and decision log.

COMPLETION GATE
Release candidate may PASS only when all critical safety, data-integrity and security tests pass, the golden numerical cases pass, no unresolved critical/high vulnerability remains, and all failures/limitations are disclosed. A missing test or unavailable scanner must be explicitly recorded, not counted as a pass.

Provide a severity-ranked defect list and exact command/results table. Do not start Prompt 17 automatically.
```

---

## PROMPT 17 — Documentation, Deployment, Submission Readiness and Final Audit

```text
ROLE
Act as the release manager and technical documentation owner. Prepare the verified implementation for public evaluation. Do not claim unimplemented features.

BEFORE WORK
Re-read AGENTS.md, IDEATION.md, Global Execution Contract, docs/EXECUTION_STATE.md, the full quality report, current README, deployment configuration and official competition submission instructions. Verify current organizer requirements directly in the official participant portal where accessible.

OBJECTIVE
Produce a reproducible, secure, publicly accessible release candidate and honest submission assets.

DOCUMENTATION
Prepare or update the README using IDEATION.md's required order:
1. Chosen problem vertical.
2. Solution approach and central logic.
3. How the application works.
4. Architecture.
5. Data sources and limitations.
6. Impact methodology.
7. Setup and deployment.
8. Testing evidence.
9. Security and privacy.

Ensure the repository contains appropriate versions of:
- SECURITY.md.
- docs/architecture.md.
- docs/impact-methodology.md.
- docs/data-sources.md.
- docs/privacy.md.
- docs/threat-model.md.
- Source, policy and action registries.
- Test and quality reports.
- `.env.example` with placeholders only.

Every document must describe implemented behaviour. Remove claims for features that remain blocked or future scope. Include exact provider/model disclosure only if a runtime provider is actually enabled.

DEPLOYMENT
1. Deploy frontend and FastAPI backend to a suitable supported hosting setup over public HTTPS.
2. Keep secrets in the hosting platform's environment/secret settings; never commit them.
3. Confirm the no-login golden path works in a logged-out/incognito browser.
4. Confirm restrictive CORS, HTTPS, health/readiness, safe errors and provider outage behaviour.
5. Confirm the application can operate in no-LLM mode if the external provider is unavailable.
6. Test a real plan, an explicit abstention, a stale/unavailable data state and archived replay if replay is implemented.
7. Do not state deployment succeeded until the public URL is actually opened and tested.

SUBMISSION CHECKS
- Verify the current official submission form, deadline/time zone, repository size, branch rules, video duration, required AI disclosure and other organizer requirements. IDEATION.md records some operational constraints but also says certain details require official confirmation.
- If current official instructions confirm a repository size under 10 MB, target below 8 MB as the safety margin. Exclude node_modules, virtual environments, datasets, model weights, `.env`, caches and unnecessary binaries. Do not rewrite Git history or delete content destructively without explicit owner approval.
- If exactly one `main` branch is required, verify it safely; do not force-push or remove branches without approval.
- Record F7 and F8 as outstanding/unavailable if the official rubric still does not provide them. Never invent criteria.
- Prepare a concise demo narrative under the currently permitted duration, centred on three moments: (1) understanding a real adult-entered routine; (2) proposing a feasible counterfactual and showing defensible trip/day metrics with receipts; (3) refusing an unsupported result when evidence is insufficient.
- Ensure the demo visibly distinguishes live, forecast, modelled, user-reported and archived/fixture data.
- Do not stage fake live data, fake provider failures or manually scripted abstention that does not follow the real rules.
- Prepare submission text and a LinkedIn post only from verified implementation details. Do not publish or submit without the user's explicit approval.

FINAL AUDIT
Compare every MUST item in IDEATION.md and docs/REQUIREMENTS_TRACEABILITY.md against actual implementation and test evidence. Mark each PASS / PARTIAL / NOT IMPLEMENTED / BLOCKED. Clearly separate shipped MVP, future scope and unsupported claims.

DELIVERABLES
- Public HTTPS release candidate (only if deployment is actually successful).
- Complete README and required documentation.
- Verified deployment and submission checklist.
- Demo outline/script and submission copy for owner review.
- Final execution state and a final risk/limitation report.

COMPLETION GATE
Final PASS requires a functioning no-login public golden path, successful critical tests, honest source/provenance behaviour, secure configuration, required docs and verified official submission compliance. If deployment or a submission prerequisite is blocked, mark CONDITIONAL PASS/BLOCKED and state exactly what remains. Never claim competition submission has occurred unless the owner explicitly submits it and confirms.

Do not start another implementation phase. End with the final release audit, what is genuinely complete, what is not complete, and the next manual action required from the project owner.
```

---

# PART III — CONTEXT RECOVERY PROMPT

Use this only when you move to a new coding-agent conversation or the agent has lost project context. Paste it before the next numbered phase prompt.

```text
You are resuming implementation of VAYU — the Counterfactual Clean-Air Planner. Do not guess what has already been completed.

1. Read the root AGENTS.md, IDEATION.md and VAYU_EXECUTION_MASTER_PROMPTS.md in full.
2. Read docs/EXECUTION_STATE.md, docs/DECISION_LOG.md, docs/OPEN_QUESTIONS.md if present, docs/REQUIREMENTS_TRACEABILITY.md and the latest quality reports.
3. Inspect the actual repository tree, git status, current branch and current diff. Do not overwrite uncommitted work.
4. Compare the recorded state against the actual files and tests. If the state document is stale or inaccurate, correct it based on repository evidence before doing any implementation.
5. Identify the last phase with a verified PASS. Identify the next phase and check its prerequisites. Do not skip a failed or blocked gate.
6. Reconfirm the four mandatory engineering dimensions: Code Quality, Security, Efficiency and Testing.
7. Reconfirm all VAYU invariants: deterministic calculations, complete 24-hour exposure timeline, evidence-backed indoor assumptions, provenance, no unsupported numerical claims, deterministic abstention, adult-only privacy boundaries and a functioning no-LLM path.
8. Summarize the exact current state, blockers and next phase. Do not implement anything until the user provides the next numbered prompt.

Never reconstruct missing project facts from memory or plausible assumptions. Repository evidence and the recorded state are the only acceptable basis for resuming.
```

---

# FINAL OPERATING CHECKLIST

Before pasting any phase prompt, confirm:

- [ ] The previous phase's gate is PASS, or its accepted conditional limitations are documented.
- [ ] `docs/EXECUTION_STATE.md` identifies the correct next phase.
- [ ] The coding agent is opened at the repository root.
- [ ] No uncommitted user changes will be overwritten.
- [ ] No unresolved blocker is being silently bypassed.

After each phase, confirm:

- [ ] The agent implemented the scoped task instead of only proposing a plan.
- [ ] Actual changed files are listed.
- [ ] Actual commands and test results are reported.
- [ ] Failed tests and limitations remain visible.
- [ ] `EXECUTION_STATE.md` and `DECISION_LOG.md` are updated.
- [ ] The phase gate is explicitly PASS / CONDITIONAL PASS / BLOCKED.

**Completion principle:** A feature is complete only when its behaviour is implemented, its relevant tests have actually run, its limitations are documented and its security/privacy implications have been reviewed. A plausible demo is not evidence of a correct system.
