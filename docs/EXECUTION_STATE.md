# VAYU — Execution State & Control Plane

**Project:** Counterfactual Clean-Air Planner  
**Internal Codename:** VAYU  
**Judges-Facing Category:** Counterfactual Clean-Air Planner  
**Initial Pilot Geography:** Delhi / Delhi NCR  
**Last Updated:** 2026-11-29  
**Current Phase:** CQ-03 — full regression, dependency and release verification (complete, 2026-11-29).
**Phase Status:** CQ-01 (F-01), CQ-02 (F-04–F-09), and CQ-03 (F-10) are recorded complete. F-02 and F-03 remain outside scope. Prompt 11B remains **BLOCKED** (DEC-043); no optimizer connection to the public plan route.
**Next Phase:** No subsequent quality item is started by this record. Any future work requires a separate request.
**Deployment Status:** The existing public Vercel homepage, health, readiness, and locality endpoints returned HTTP 200 during CQ-03. The health response reported `environment=development`. CQ-03 dependency changes remain local and were not deployed. Release disposition remains **CONDITIONAL — not approved**.

## CQ-01. Claim Pipeline Architecture Refactor (2026-11-29)

- **Status:** COMPLETE — F-01 addressed; Prompt 11B remains **BLOCKED** and the public plan route remains disconnected from the optimizer.
- **Ownership:** `claims.py` issues claim artifacts; `claim_validator.py` independently checks metrics, receipt inputs, policy references, source references, evidence receipts, fixture restrictions, and numerical prose; `claim_pipeline.py` sequences issuance, validation, and post-validation publication.
- **Neutral dependencies:** `claim_registry.py` owns deterministic claim/receipt identifiers and bounded lookup registration; `claim_resources.py` exposes read-only versioned JSON access; `abstention.py` provides shared deterministic abstention rules. The validator contains independent expected-value and receipt reconstruction logic rather than calling issuer helpers.
- **Changed call sites:** API claim lookup, planner, orchestration, replay, and tests now import these owners directly. API payload schemas and behavior are unchanged.
- **Regression coverage added:** dependency-direction architecture assertion, independent metric verification, mismatch rejection, missing-provenance fail-closed behavior, and validator-exception fallback. Existing tests for tampering, units, evidence references, fixtures, unsupported numerical prose, and deterministic abstention remain.
- **Verification:** `\.venv\Scripts\python.exe -m pytest -q backend/tests/test_claims.py backend/tests/test_optimizer.py backend/tests/test_api_orchestration.py` — 56 passed, 5 skipped. `\.venv\Scripts\python.exe -m pytest -q scripts/tests -W error` — 3 passed. Full Windows Selector/ASGI suite — 234 passed using `\.venv\Scripts\python.exe -c "import asyncio, os, pytest; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); os.environ['VAYU_RUN_WINDOWS_ASGI_TESTS']='1'; raise SystemExit(pytest.main(['-q','backend/tests']))"`. `npm --prefix frontend test` — 23 passed; `npm --prefix frontend run type-check` — passed; `npm --prefix frontend run build` — passed. The frontend test runner printed a WebSocket port 24678-in-use warning, but exited successfully.
- **Limitations:** The process-local registry remains bounded and non-persistent. CQ-01 did not unblock live validated claim generation, change calculation policy, or enable an LLM; CQ-02 is recorded separately below.

## CQ-02. Targeted Quality Remediation F-04 through F-09 (2026-11-29)

- **Status:** IMPLEMENTED — service typing, CORS parser exception scope, shared test fixture ownership, and audit-related documentation corrected.
- **F-04:** Added resolvable domain types to orchestration and optimizer boundaries; the locality record is a `TypedDict` shared from the provider service contract.
- **F-05:** CORS settings accept JSON-list and comma-separated formats as before. JSON parsing now falls back only on `JSONDecodeError`; unexpected exceptions propagate to configuration validation instead of being silently reinterpreted.
- **F-06:** Moved deterministic optimizer request/AQI/timeline builders to `backend/tests/support/optimizer_fixtures.py`; optimizer, planner, and claims tests consume the neutral module. Fixture values and existing assertions were retained.
- **F-07–F-09:** README now distinguishes the Open-Meteo `Forecast` product from `Observed` and `Verified`, identifies the frontend's built-in Node test runner, and the architecture inventory now reflects actual folders, test support, dependency manifests, and unpinned Python `>=` requirements.
- **Test-first evidence:** New targeted checks initially failed for swallowed parser exceptions, missing service annotations, and cross-test-module imports; the JSON/CSV compatibility test passed before implementation.
- **Verification:** `\.venv\Scripts\python.exe -m pytest -q backend/tests/test_quality_remediation.py backend/tests/test_optimizer.py backend/tests/test_claims.py backend/tests/test_planner.py` — 110 passed. Full documented Windows Selector/ASGI suite — 238 passed using `\.venv\Scripts\python.exe -c "import asyncio, os, pytest; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); os.environ['VAYU_RUN_WINDOWS_ASGI_TESTS']='1'; raise SystemExit(pytest.main(['-q','backend/tests']))"`. Registry checks: `\.venv\Scripts\python.exe -m pytest -q scripts/tests -W error` — 3 passed. `npm --prefix frontend test` — 23 passed; `npm --prefix frontend run type-check` — passed; `npm --prefix frontend run build` — passed. `git diff --check` — passed. Frontend tests emit a WebSocket port 24678-in-use warning, but exit successfully.
- **Scope limit:** No frontend implementation, dependency change, API contract change, or optimizer route connection was made. Prompt 11B remains **BLOCKED**; F-02, F-03, and F-10 remain unaddressed.

## CQ-03. Full Regression, Dependency and Release Verification (2026-11-29)

- **Status:** F-10 dependency ownership is resolved; local verification passed. Overall release remains **CONDITIONAL — not approved**.
- **Dependency ownership:** `backend/requirements.in` contains runtime ranges and `backend/requirements.txt` is the universal Python 3.12 pinned/hash runtime lock used by Vercel. Development/test ranges are in `backend/requirements-dev.in`; the pinned/hash developer lock is `backend/requirements-dev.txt`. Frontend remains pinned by `frontend/package-lock.json`. `vercel.json` still installs only the runtime lock.
- **Dependency validation:** A clean Python 3.12 runtime environment installed `backend/requirements.txt`, passed `pip check`, and imported `backend.main:app`. The clean development lock contained 30 compatible packages. `pip-audit` found no known vulnerabilities in either Python lock; `npm --prefix frontend audit --audit-level=low` reported 0 vulnerabilities.
- **Backend regression:** In the documented Windows Selector/ASGI configuration, `C:\Users\VEDANT\AppData\Local\Temp\vayu-cq3-dev-locked\Scripts\python.exe -c "import asyncio, os, pytest; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); os.environ['VAYU_RUN_WINDOWS_ASGI_TESTS']='1'; raise SystemExit(pytest.main(['-q','backend/tests']))"` — **239 passed, 0 failed, 0 skipped**.
- **Registry:** `C:\Users\VEDANT\AppData\Local\Temp\vayu-cq3-dev-locked\Scripts\python.exe -m pytest -q scripts/tests -W error` — **3 passed, 0 warnings**.
- **Frontend:** `npm --prefix frontend test` — **23 passed, 0 failed, 0 skipped**; `npm --prefix frontend run type-check` — passed with 0 TypeScript errors; `npm --prefix frontend run build` — passed (1,585 modules; JS 215.34 kB / 66.42 kB gzip, CSS 15.95 kB / 4.49 kB gzip). The test runner reported port 24678 already in use; it did not fail the suite.
- **Public smoke:** Read-only requests to `/`, `/api/v1/health`, `/api/v1/ready`, and `/api/v1/localities` returned HTTP 200. Health reports `environment=development`; the local CQ-03 lockfiles have not been deployed. No deployment or submission was performed.
- **Remaining release gates:** Prompt 11B remains **BLOCKED**. Vercel production environment configuration must be checked because the health response says `development`; the CQ-03 changes need a separately authorized deployment and post-deployment smoke test. This verification does not assess competition scoring or promise any rubric result.

---

## 1. Global Execution Contract & Invariants

This execution plane strictly enforces the non-negotiable principles established in [AGENTS.md](file:///c:/Users/VEDANT/OneDrive/Desktop/aarya%20project/VAYU_AI/AGENTS.md), [IDEATION.md](file:///c:/Users/VEDANT/OneDrive/Desktop/aarya%20project/VAYU_AI/IDEATION.md), and [VAYU_EXECUTION_MASTER_PROMPTS.md](file:///c:/Users/VEDANT/OneDrive/Desktop/aarya%20project/VAYU_AI/VAYU_EXECUTION_MASTER_PROMPTS.md):

1. **Source of Truth Hierarchy:**
   - `AGENTS.md` governs all engineering standards (Code Quality, Security, Efficiency, Testing).
   - `IDEATION.md` governs product requirements, scientific invariants, safety rules, and architecture.
   - `VAYU_EXECUTION_MASTER_PROMPTS.md` governs the phase-by-phase implementation sequence and acceptance gates.
   - Live external provider terms, legislation, and verified measurements govern factual claims over static assertions.
2. **Anti-Hallucination & Provenance:**
   - Five mandatory provenance labels: `Observed`, `Forecast`, `Modelled`, `User-reported`, `Verified` (`Verified` is reserved for independently supported outcomes; never used as a proxy for successful API responses).
   - Open-Meteo model-derived current conditions must never be labelled as monitoring-station observations.
   - National AQI must never be calculated from PM2.5 alone; CPCB multi-pollutant and averaging-period rules must be respected.
   - Exposure metric is strictly the concentration-time proxy ($\mu g \cdot h / m^3$). It must never be termed inhaled dose, personal dose, or medical risk.
   - No model-written numerical impact claims. All numbers are server-minted in typed claim objects; LLMs receive only claim references (`{{claim:...}}`).
3. **Data Quality & Abstention:**
   - The system must deterministically abstain when observations are stale, stations are unmapped/too distant, forecast horizons are missing, or indoor scenarios are uncalibrated. No fabricated defaults.
4. **Privacy-by-Design & Child Safety:**
   - The primary golden path is guest-accessible. Adult-confirmed structured profiles may be stored in versioned browser IndexedDB only; raw natural-language descriptions are never stored. Backend profiles are not persisted.
   - Strictly adult-managed. No child accounts, no collection of children's names, exact addresses, or identifiable routines.
   - Vulnerability flags and medical conditions are never sent to external LLMs.
   - Raw natural-language onboarding text is never persisted.
5. **Architectural Discipline:**
   - Single modular FastAPI backend and lightweight React + TypeScript Vite frontend.
   - No unnecessary distributed infrastructure (no Redis, PostGIS, pgvector, Kubernetes, or microservices).
   - Fully functional no-LLM mode is mandatory.

---

## 2. Phase-by-Phase Progress Tracker

| Phase | Phase Title | Status | Gate Outcome | Primary Output / Deliverables |
| :---: | :--- | :---: | :---: | :--- |
| **00** | Repository Reconnaissance & Control Plane | **PASSED** | PASS | `docs/EXECUTION_STATE.md`, `docs/DECISION_LOG.md`, `docs/OPEN_QUESTIONS.md`, `docs/REQUIREMENTS_TRACEABILITY.md` |
| **01** | Delhi Data Feasibility & Provider Spike | **PASSED** | PASS | `docs/data-sources.md`, `docs/probe_results.json`, `data/fixtures/delhi_open_meteo_probe_fixture.json`, `data/fixtures/cpcb_delhi_station_fixture.json`, probe test suite |
| **02** | Evidence Registry & Action Library v1 | **PASSED** | PASS | `data/source_registry.json` (15 sources), `data/policy_registry.json` (8 policies), `data/action_library.json` (22 actions), `docs/evidence-methodology.md`, `scripts/tests/test_registries.py` |
| **03** | Minimal Scaffold & API Contracts | **PASSED** | PASS | `backend/` FastAPI modular app, `frontend/` React+TS Vite shell, `pyproject.toml`, `.env.example`, `.gitignore`, `docs/architecture.md`, smoke tests |
| **04** | 24-Hour Timeline Domain & Validation | **PASSED** | PASS | `backend/app/schemas/timeline.py`, `backend/app/services/timeline.py`, `frontend/src/types/timeline.ts`, `backend/tests/test_timeline.py` (17 tests passing), `docs/impact-methodology.md` |
| **05** | Air-Quality Provider Adapters & Caching | **CONDITIONAL PASS** | Provider adapter contract and model-derived Open-Meteo context implemented; explicit CPCB/OpenAQ unavailability; live station schema/mapping remains unverified | Typed provider interface, normalized provenance fields, Open-Meteo `Modelled` current-conditions and `Forecast` product, archived CPCB fixture loader, explicit unavailable CPCB/OpenAQ adapters, bounded cache, fixture/unit tests |
| **06** | National AQI & Policy Engine | **CONDITIONAL PASS** | Contract/registry checks pass; pre-existing async smoke/provider regression tests did not complete in this environment. CPCB completeness; typed partial/unavailable; policies gated by source/date/jurisdiction/entity/activity; GRAP status never inferred | `backend/app/schemas/aqi.py`, `backend/app/services/aqi.py`, `backend/app/schemas/policy.py`, `backend/app/services/policy.py`, test suite, source-linked docs/registries |
| **07** | 24-Hour Exposure Engine & Golden Math | **CONDITIONAL PASS** | PASS | Pure exposure proxy, golden tests, indoor estimation abstention; factors unavailable |
| **08** | Routine Optimizer & Sustainable Options | **CONDITIONAL PASS** | PASS | Constraint-first deterministic optimizer, versioned score, fixture replay tests; live indoor and transport/emission evidence unavailable |
| **09** | Claims, Evidence Receipts & Validator | **CONDITIONAL PASS** | PASS | Server-issued claim registry, source-linked receipts, independent validator, abstention reasons; fixture values withheld |
| **10** | ModelGateway & No-LLM Mode | **CONDITIONAL PASS** | NO-GO for external provider; local template/draft path passes | Replaceable ModelGateway contract, strict planner schemas, ephemeral routine parser, external calls code-locked off, dated provider review |
| **11** | Backend Golden Path Orchestration | **PASSED** | PASS | Versioned FastAPI guest path, safe deterministic abstention, claims/receipt boundary, HTTPX endpoint tests pass outside restricted sandbox |
| **11B** | Proposed Schedule Orchestration | **BLOCKED** | Contract and fail-closed baseline response implemented; optimizer cannot be safely fed live planning data | ProposedScheduleResult response schema, baseline-preserving abstention; optimizer/data-builder integration remains blocked by indoor/policy/AQI/uncertainty inputs |
| **11C** | Optimizer Data Readiness Investigation | **NO-GO** | All 12 readiness categories assessed; live observation, indoor, move-option, National AQI, spatial and public-route gates remain blocked; forecast and manual GRAP only conditional | Eight `docs/data-readiness/*.md` reports, probe results JSON, official CAQM GRAP verification JSON; no production changes |
| **11D.1** | Planning Capability Feasibility — Architecture & Readiness Decisions | **PASS (Investigation)** | Level 1 IMPLEMENTABLE_AFTER_INPUT_UI; Level 2a EXPLORATORY_ONLY; Levels 2b/2c/2d/3 BLOCKED; explicit capability definitions and status semantics established | `docs/data-readiness/planning-capability-feasibility-11d1.md`; governance updates; no production changes |
| **11D.2** | Environmental Data Architecture & Canonical Contract Design | **PASS (Architecture Spec)** | Canonical contracts, provider mappings, quality/freshness policy, licensing/cache boundaries defined; 6 deliverables produced; discrepancies recorded | `docs/data-readiness/environmental-data-architecture-11d2.md`, `environmental-data-contract-11d2.md`, `provider-adapter-mapping-11d2.md`, `data-quality-freshness-policy-11d2.md`, `licensing-and-cache-boundaries-11d2.md`, `11d2-discrepancy-and-decision-register.md`; governance updates |
| **12** | Frontend Golden Path (PWA) | **CONDITIONAL PASS** | PASS for controlled fixture/UI behavior; live claim path is gated by backend data readiness | Responsive guest journey, provenance-aware locality cards, editable 24-hour baseline, deterministic plan/abstention, validated-claim lookup and evidence receipt rendering |
| **13** | Indoor Planner & Coordinator Mode | **CONDITIONAL PASS** | Reviewed indoor actions and temporary self-reports pass; indoor estimates/coordinator scenarios remain unavailable; air-card sharing is source-gated | Evidence-filtered indoor Action Library API, session-only User-reported action records, explicitly gated non-personal air card, visible coordinator and transport dependency states |
| **14** | Privacy, Persistence & Offline Safeguards | **CONDITIONAL PASS** | Device-local persistence, export/deletion and shell caching pass controlled tests; 16C verified production-preview offline/IndexedDB flows; real-device quota and eviction remain | Versioned IndexedDB profile store, export/delete controls, explicit stale air cache, installable PWA shell |
| **15** | Historical Replay Pipeline | **CONDITIONAL PASS** | Historical model forecast is normalized and coverage-checked, then deterministically abstains; no validated calculations are available | Read-only `ArchivedAirQualityProvider`, versioned `/api/v1/replay`, replay integrity tests, explicit REPLAY / HISTORICAL DATA response |
| **16** | Release-Candidate Integrity Audit | **PASS** for 16C remediation/verification; overall release **CONDITIONAL PASS** | Dependency advisories closed, registry harness repaired, offline defect fixed and regression-covered, browser/accessibility checks passed; validated household plan, production deployment and device/screen-reader gates remain open | `docs/quality/` audit reports; security/privacy docs; updated execution record |
| **17** | Deployment & Final Submission Readiness | PENDING | — | Public HTTPS deployment, README, video script, submission audit |

### Phase 12 Verification Record (2026-11-25)

- **Implemented:** responsive locality/air context, generic editable routine presets with adult confirmation, baseline timeline, plan/impact/receipt view, typed API client with runtime contract validation, safe claim lookup, and explicit unavailable/stale/partial states.
- **Privacy:** raw natural-language routines are not collected or sent. Household profile requests are memory-only in the browser and sent to the guest backend only after adult confirmation. The backend does not persist profiles; this phase adds no browser persistence.
- **Known backend contract limits:** the current API has no proposed-timeline response, indoor-scenario route, aggregate coordinator route, complete National AQI result, or verifiable current GRAP status. The UI states those limits and does not infer missing values.
- **Commands executed:** `npm run type-check` (pass); `npm test` (9 passed, 0 failed, 0 skipped); `npm run build` (pass; Vite production bundle generated).
- **Test scope:** controlled fixture/API-client checks cover valid locality/observation, malformed response, absent pollutant reading, stale provider error, valid abstention, invalid claim values/units/provenance, loading/error presentation, and HTML escaping. These are not live-provider tests.
- **Not run:** live-provider verification, browser/device manual testing, automated browser accessibility audit, and real backend/frontend HTTP end-to-end execution. No frontend test was skipped by the test command.
- **Source review:** no Git metadata is available in the workspace, so changes were reviewed from the file inventory and source; no history was created.
- **Completion assessment:** Prompt 12 is conditionally complete for the available actual backend and safe abstention path. The broader completion gate requiring a validated live plan and a full interactive schedule alternative cannot be demonstrated until source/data and backend capabilities are available. Prompt 13 has since been executed; its status and dependency report follow.

---

## 3. Phase 03 Deliverables & Verification Audit

### 3.1 Backend Scaffold (`backend/`)
- **FastAPI Core (`backend/app/main.py`):** Application factory pattern, lifespan handler, CORS middleware with strict origin allowlist, centralized error handlers.
- **Configuration (`backend/app/core/config.py`):** Pydantic Settings class with startup validation for environment variables, port, host, CORS origins, and provider settings.
- **Logging (`backend/app/core/logging.py`):** Structured logger configured to exclude sensitive user inputs, raw prompts, and private health flags.
- **Error Handling (`backend/app/core/errors.py`):** Custom exception hierarchy (`VayuException`, `ResourceNotFoundException`, `ProviderUnavailableException`, `AbstentionException`) returning consistent, safe JSON error objects (`{"error": {"code": "...", "message": "..."}}`) with zero internal stack trace leakage.
- **Common Schemas (`backend/app/schemas/common.py`):** Typed enums: `ProvenanceLabel` (`Observed`, `Forecast`, `Modelled`, `User-reported`, `Verified`), `PollutantType`, `StandardUnit`, and `GeoCoordinates`.
- **Health & Readiness Endpoints (`backend/app/api/v1/health.py`):**
  - `GET /api/v1/health`: Returns service status, version, and server timestamp.
  - `GET /api/v1/ready`: Verifies configuration and presence of all three versioned data registries (`source_registry`, `policy_registry`, `action_library`).
- **Dependencies (`backend/requirements.txt`):** Pinned `fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `httpx`, `pytest`, `pytest-asyncio`.

### 3.2 Frontend Scaffold (`frontend/`)
- **Vite + React + TypeScript:** Clean configuration (`vite.config.ts`, `tsconfig.json` with strict mode, `tsconfig.node.json`).
- **Development Proxy:** Configured to forward `/api` requests to backend on port 8000.
- **Design System (`frontend/src/index.css`):** Calm environmental intelligence visual language (Deep Teal `#0d4d4d`, Soft Blue `#3b7b88`, Off-White `#f8fafc`, accessible typography, responsive card components, and `prefers-reduced-motion` compliance).
- **Client Boundary (`frontend/src/services/api.ts`):** Centralized fetch wrapper returning typed promises and mapping HTTP errors to typed `ApiErrorResponse` instances.
- **Shared Types (`frontend/src/types/api.ts`):** TypeScript type definitions directly reflecting backend schemas.
- **Accessible Components:**
  - `Header.tsx`: Navigation header with pilot status indicator.
  - `StatusBadge.tsx`: Accessible data provenance badge combining color, border, and text labels (non-color-only indicator).
  - `App.tsx`: System readiness dashboard displaying backend connection, registry status, and pilot parameters.

### 3.3 Documentation & Repository Discipline
- [docs/architecture.md](file:///c:/Users/VEDANT/OneDrive/Desktop/aarya%20project/VAYU_AI/docs/architecture.md) — Comprehensive technical architecture specification.
- [.gitignore](file:///c:/Users/VEDANT/OneDrive/Desktop/aarya%20project/VAYU_AI/.gitignore) — Comprehensive rules ignoring `.venv`, `node_modules`, `dist`, `.env`, build artifacts, and caches.
- [.env.example](file:///c:/Users/VEDANT/OneDrive/Desktop/aarya%20project/VAYU_AI/.env.example) — Documented template with placeholder variables.
- [pyproject.toml](file:///c:/Users/VEDANT/OneDrive/Desktop/aarya%20project/VAYU_AI/pyproject.toml) — Pytest configuration with `pythonpath = ["."]`.

### 3.4 Phase 04 Deliverables (`backend/app/schemas/timeline.py`, `services/timeline.py`, `frontend/src/types/timeline.ts`)
- **Pydantic Schemas (`backend/app/schemas/timeline.py`):**
  - `EnvironmentType`: `indoor`, `outdoor`, `commute`.
  - `ActivityCategory`: `sleep`, `home_routine`, `work_study`, `exercise_leisure`, `commute`, `essential_errands`.
  - `CommuteMode`: `walk`, `bicycle`, `two_wheeler`, `auto_rickshaw`, `bus`, `metro`, `car_ac`, `car_non_ac`.
  - `TimeWindow`: Window constraints with `end_minute > start_minute` invariant.
  - `ActivityInterval`: Interval model with strict positive duration validator (`end_minute > start_minute`), bounds $[0, 1440]$, and computed `duration_minutes`.
  - `DailyTimeline`: Strict 24-hour full day validator enforcing:
    - Exactly 1,440 total minutes ($\sum \Delta t_i = 1440$).
    - Starts at minute 0 and ends at minute 1,440.
    - Zero gaps and zero overlaps across all adjacent intervals.
    - Strictly sorted in chronological order.
    - ISO 8601 calendar date format validation.
  - `HouseholdProfile`: Anonymous profile capturing coarse locality ID (`loc_delhi_central`), dwelling scenarios (`has_indoor_purifier`, combustion cooking/heating flags), and adult-confirmed baseline schedule. Privacy-by-design: zero child identity fields, zero precise addresses, zero GPS trails.
- **Timeline Services (`backend/app/services/timeline.py`):**
  - `time_str_to_minutes(time_str)` & `minutes_to_time_str(minutes)`: Accurate conversion between `HH:MM` and integer minutes from midnight $[0, 1440]$.
  - `split_midnight_interval()`: Decomposes wrap-around intervals crossing midnight into two contiguous segments: $[start, 1440]$ and $[0, end]$.
  - `normalize_schedule_from_raw_intervals()`: Ingests raw intervals, handles midnight splits, sorts chronologically, and validates a complete 1,440-minute `DailyTimeline`.
  - `validate_proposed_schedule_preserves_fixed()`: Deterministically verifies that all baseline activities with `is_fixed = True` remain identical in start, end, and activity category within the proposed counterfactual timeline.
- **Frontend TypeScript Contracts (`frontend/src/types/timeline.ts`):** 100% type mirror matching backend schemas, exported via `frontend/src/types/api.ts`.
- **Methodology Documentation (`docs/impact-methodology.md`):** Complete mathematical specification of 24-hour timeline invariants, minute-from-midnight indexing, exposure proxy definition, and golden test cases.

### 3.5 Phase 05 Deliverables (Air-Quality Provider Adapters & Safe Locality Caching)

#### Backend Air Quality Schemas (`backend/app/schemas/air_quality.py`)
- `PollutantReading`: typed pollutant, value, unit, averaging period, sub-index, status.
- `NormalizedObservation`: provider and source identity, station identity, coordinates, timezone-aware timestamps, readings, provenance, spatial resolution, quality status, `is_live`, and `is_archived_fixture`.
- `NormalizedForecast`: provider and product identity, coordinates, retrieval timestamp, spatial resolution, and unique chronological hourly intervals.
- `ProviderResponse[T]`: generic typed response with success/error state and provider identity.
- `ProviderUnavailableReason`: enum (`AUTH_REQUIRED`, `RATE_LIMITED`, `TIMEOUT`, `STATION_NOT_FOUND`, `NETWORK_ERROR`, `MALFORMED_PAYLOAD`, `STALE_OBSERVATION`, `PROVIDER_ERROR`).
- `POLLUTANT_VALIDATION_RANGES`: physical plausibility range checks per pollutant.
- **Validators**: range check, unit check, Open-Meteo-never-Observed invariant, ISO 8601 timestamp validation.

#### Provider Interface (`backend/app/integrations/base.py`, 53 lines)
- `BaseAirQualityProvider` ABC with `get_current_observation`, `get_hourly_forecast`, `health_check`.

#### Provider Adapters
- **Open-Meteo** (`backend/app/integrations/open_meteo.py`): Verified Air Quality API product only; modelled current and hourly forecast; unit/timestamp/array validation; bounded retries; parsed fixtures default to `is_live=False` and only network fetches mark data live.
- **CPCB** (`backend/app/integrations/cpcb.py`): Strictly validated archived reference-fixture loader. Live data.gov.in access returns `AUTH_REQUIRED` without credentials and `PROVIDER_ERROR` with credentials until a successful live record schema is captured and reviewed. No endpoint scraping or unverified normalization.
- **OpenAQ** (`backend/app/integrations/openaq.py`): Explicit unavailable adapter. Prompt 01 verified auth is required but did not record a measurements payload or station/sensor mapping; arbitrary location selection is disabled.

#### Safe Cache (`backend/app/integrations/cache.py`, 112 lines)
- `SafeAirQualityCache`: thread-safe, bounded, TTL-based in-memory cache with provider/source/retrieval/resolution/provenance/freshness metadata. Only modelled context is cached after station and explicitly permitted fixture precedence checks. Forecast entries expire before their first interval becomes historical.

#### Unified Service (`backend/app/integrations/service.py`, 249 lines)
- `AirQualityService`: retains provider identity through CPCB → OpenAQ → explicitly permitted archived fixture → Open-Meteo modelled context fallback. Current fallback depends on explicit provider responses.
- `DELHI_LOCALITIES`: 5 Delhi zones mapped to CAAQMS stations.

#### Frontend Types (`frontend/src/types/air_quality.ts`, 74 lines)
- TypeScript mirrors of all backend air quality schemas, exported via `api.ts`.

#### Test Suite (`backend/tests/test_air_quality_integrations.py`)
- Provider normalization and invariants: units, ranges, timezone-aware timestamps, provenance, source identity, and fixture/live state.
- Cache TTL/freshness and bounded-eviction tests.
- Open-Meteo future-interval, malformed payload, units, stale, timeout, and rate-limit contract tests.
- CPCB fixture validation: archive metadata, required fields, duplicates, unsupported units, and station-not-found.
- Service fallback provenance, fixture fallback, and unknown-locality abstention tests.

#### Live Probe Suite (`scripts/probes/verify_live_providers.py`)
- 5 probes: Open-Meteo forecast, Open-Meteo current, CPCB unauthenticated, OpenAQ unauthenticated, CPCB fixture.

---

## 4. Verification Commands & Actual Results

The results below were recorded during the original Prompt 05 execution and are historical. They are not evidence that current live station retrieval works. The present adapter changes are verified separately below.

| # | Command Executed | Exit Code | Result |
| :- | :--- | :-: | :--- |
| 1 | `uv venv .venv --python 3.12; uv pip install -r backend/requirements.txt` | 0 | Virtual environment created and 30 packages installed in 5.7s. |
| 2 | `.venv\Scripts\pytest -v backend/tests/` | 0 | **35 passed in 1.34s**: 3 health/readiness, 17 timeline, 15 air quality integration tests. |
| 3 | `python scripts/tests/test_registries.py` | 0 | **All 12 sources, 7 policies, and 22 actions passed 100% (historical Prompt 02 check)**. |
| 4 | `npm --prefix frontend run type-check; npm --prefix frontend run build` | 0 | TypeScript check **0 errors**; production bundle built in 1.33s (`dist/index.html` 0.61 kB, JS 153.78 kB). |
| 5 | `.venv\Scripts\python scripts/probes/verify_live_providers.py` | 0 | Historical probe: Open-Meteo forecast/current returned HTTP 200; CPCB/OpenAQ unauthenticated paths returned expected auth states; CPCB fixture loaded. Not a current re-probe. |

### Prompt 05 adapter review update (2026-11-24)

- Open-Meteo recorded fixtures parse as non-live; actual network fetches alone set `is_live=true`. Current responses older than three hours are rejected as `STALE_OBSERVATION`; forecast timestamps must be timezone-aware, unique and chronological, and pollutant arrays/units must validate.
- CPCB live retrieval is explicitly unavailable until a successful data.gov.in response schema is recorded; a configured credential is never treated as sufficient evidence. The archived fixture remains non-live.
- OpenAQ live retrieval is explicitly unavailable until the measurements payload and exact station/sensor mapping are verified. It no longer selects the first Delhi location.
- Added normalized `source_identity` and `data_quality_status`; mirrored these fields in the frontend contract.
- Current verification (executed after the changes): `.venv\Scripts\python -m pytest backend/tests/ -q` — **46 passed**; `.venv\Scripts\python -m compileall -q backend/app backend/tests` — passed; `npm --prefix frontend run type-check` — passed.
- Current live adapter probe: `.venv\Scripts\python scripts/probes/verify_live_providers.py` — Open-Meteo hourly forecast returned 24 future intervals (first at `2026-11-24T10:00:00+05:30`, PM2.5 `66.6 µg/m³`); modelled current context returned at `09:30+05:30` (PM2.5 `71.0 µg/m³`). CPCB and OpenAQ returned explicit `AUTH_REQUIRED`; the CPCB archived fixture loaded with `is_live=false` and `is_archived_fixture=true`. No live CPCB or OpenAQ observation response was obtained or claimed.
- A separate direct public Open-Meteo request returned HTTP 200 with an hourly JSON payload. This was a live request, not a fixture test.

---

## 5. Prompt 06 Verification & Remaining Boundaries

- CPCB method and completeness references are separately recorded and linked from the AQI result. Input averages must use CPCB periods, minimum 16 valid hours, one provider/station/window, and at least three pollutant sub-indices including PM2.5 or PM10 for an overall value.
- The policy registry marks legacy CAQM/Delhi records unverified. Only official-source-checked NCDC recommendations enter the rule loader.
- GRAP has three retrieval states; confirmed stages require a CAQM source URL and source reference, and stages are never inferred from AQI.
- Known source ambiguity: CPCB's printed concentration bands have rounded gaps/overlaps and its open-ended Severe band does not state a sub-500 slope. Uncovered breakpoint gaps and the open-ended Severe numeric sub-index return unavailable. The edge handling is described in `docs/data-sources.md`; source clarification remains open.
- No live station observation or live AQI calculation was performed for Prompt 06. AQI contract tests use labelled test inputs only. Prompt 05 live provider probes remain documented separately in `docs/data-sources.md`.
- Verification executed: `.venv\Scripts\python -m pytest backend/tests/test_aqi_policy.py backend/tests/test_timeline.py -q` — 47 passed; `.venv\Scripts\python scripts/tests/test_registries.py` — 14 sources, 8 policies, 22 actions passed; `.venv\Scripts\python -m compileall -q backend/app backend/tests scripts/tests` — passed.
- Existing async suites could not be verified: `test_health.py -vv -s` stayed at `test_health_check_endpoint`; `test_air_quality_integrations.py -vv -x` stayed at its first mocked 429 test. Both were interrupted after waiting; no assertion result was produced.
- Phase 06 did not build the AQI/policy UI or exposure engine; Prompt 07 exposure work is recorded separately below.

## 6. Prompt 07 Verification & Remaining Boundaries

- The pure exposure engine computes `Σ(Cᵢ × interval-hours)` in `µg·h/m³`, requires exact 24-hour contiguous coverage, compatible timestamps/support, explicit units, source provenance or registered assumption IDs, and retains calculation version and source references.
- Trip and full-day reductions are separate; percentages are withheld for incomplete/incompatible coverage, zero or uncertainty-crossing-zero denominators, or unequal trip durations. Low/central/high values are labelled scenario ranges, not confidence intervals.
- The production indoor scenario registry is intentionally empty/unavailable. Existing factor ranges were suspended after correcting two bibliographic records and finding the source populations do not substantiate those exact scenario-specific factors. Level 2 remains unavailable and unvalidated.
- Tests executed: `.venv\Scripts\\python -m pytest backend/tests/test_exposure.py -q` — **18 passed**; `.venv\Scripts\\python -m pytest backend/tests/test_timeline.py backend/tests/test_aqi_policy.py -q` — **47 passed**; combined `.venv\Scripts\\python -m pytest backend/tests/test_exposure.py backend/tests/test_timeline.py backend/tests/test_aqi_policy.py -q` — **65 passed**; `.venv\Scripts\\python -m compileall -q backend/app backend/tests` — passed; `scripts\\tests\\test_registries.py` — **15 sources, 8 policies, 22 actions passed**.
- Fixture-only test values are clearly tagged and no live measurements or live probes were used in this phase.
- Prompt 08 was implemented and verified as recorded in Section 8 below. Prompt 09 has not started.

## 8. Prompt 08 Verification & Remaining Boundaries

- Added the provider-independent optimizer contracts, deterministic hourly equal-duration swap search, fixed-schedule preservation, canonical policy/AQI/data/freshness/affordability/action gates, Prompt 07 exposure comparisons, conservative low-scenario benefit, versioned score, deterministic ordering, and structured rejection/claim-input records.
- Search is limited to 24 provider-aligned start hours per eligible activity option; each candidate evaluates the daily policy/exposure inputs over at most 24 intervals. Registry and action lookups are indexed once per request. Sorting is `O(C log C)` for `C` survivors; candidate evaluation is linear in the fixed 24-hour timeline plus applicable policy rules.
- The v1 score weights are benefit 0.55, feasibility 0.25, sustainability 0.10, and cost suitability 0.10. Confidence is an eligibility/freshness gate and conservative low-scenario benefit, not a preference weight. Tie-break: score, conservative benefit, feasibility descending, then candidate ID ascending.
- Live indoor factor registry is empty, so provider-only outdoor forecasts cannot establish a complete live household exposure comparison. There are no typed transport alternatives or eligible emission factors; optimizer does not emit vehicle-kilometre/CO₂e claims. Fixture results are explicitly marked and no live optimizer probe was performed.
- Tests executed: `.venv\Scripts\\python -m pytest backend/tests/test_optimizer.py backend/tests/test_exposure.py backend/tests/test_timeline.py backend/tests/test_aqi_policy.py -q` — **79 passed**; `.venv\Scripts\\python -m compileall -q backend/app backend/tests scripts/tests` — **passed**; `.venv\Scripts\\python scripts\\tests\\test_registries.py` — **15 sources, 8 policies, and 22 actions passed**.
- Prompt 09 was implemented and verified as recorded in Section 9 below. Prompt 10 has not started.

## 9. Prompt 09 Verification & Trust-Boundary Limits

- Added strict claim, receipt, planner-draft, validation-report, and abstention contracts; a bounded 512-entry process-local claim registry; deterministic claim IDs; provider/action/source/policy linked receipts; independent rechecks; a validated-only `GET /api/v1/claims/{claim_id}` endpoint; and a frontend component that retrieves and renders only finite, validated, non-fixture claim values.
- Claim issuance runs the deterministic optimizer internally. No HTTP endpoint accepts claim objects or model-written values. No ModelGateway/plan endpoint exists; generated prose handling is available as a pure validator path for later orchestration.
- Validator checks: response schema; backend claim ID and unchanged payload; re-derived numeric value; metric/unit; method version; baseline/proposed ID; source IDs/status/expiry; provenance; timestamps; averaging periods; 1,440-minute comparability; fixed commitments; verified policy applicability; action/evidence registry status; combustion/purifier preconditions; provider freshness/data quality; receipt sources, inputs, policy/actions/claims/assumptions/limitations; model action/claim references; and unsupported numeric prose. Any failure suppresses generated prose and all numerical claims, returns a deterministic template, and logs only error codes/types.
- Abstention reason codes: `STATION_UNAVAILABLE`, `OBSERVATION_UNAVAILABLE`, `STALE_OBSERVATION`, `FORECAST_MISSING`, `FORECAST_STALE`, `INSUFFICIENT_COVERAGE`, `INDOOR_SCENARIO_UNCERTAIN`, `INCOMPATIBLE_UNITS`, `INVALID_PROVENANCE`, `INVALID_POLICY_STATUS`, `DATA_QUALITY_FAILURE`, `NO_FEASIBLE_ALTERNATIVE`, and `UNAVAILABLE_RESULT`. Coverage uses the exposure method's exact 1,440-minute requirement; data retrieval freshness reuses the versioned optimizer limit. Unresolved station-distance and observation-age thresholds remain null and disabled.
- Tests executed: `.venv\Scripts\\python -m pytest backend/tests/test_claims.py backend/tests/test_optimizer.py backend/tests/test_exposure.py backend/tests/test_timeline.py backend/tests/test_aqi_policy.py -q` — **106 passed**; `.venv\Scripts\\python -m compileall -q backend/app backend/tests scripts/tests` — **passed**; `npm --prefix frontend run type-check` — **passed**; `npm --prefix frontend run build` — **passed**; `.venv\Scripts\\python scripts\\tests\\test_registries.py` — **15 sources, 8 policies, and 22 actions passed**. No live claims were produced; contract tests use synthetic fixture data and verify it is withheld from display.
- The claim registry is process-local and bounded; restart/eviction requires re-issuance and validation. CPCB/OpenAQ station observations and reviewed indoor concentration factors remain unavailable, so live full-day household claims are not currently established. See `docs/claim-integrity.md`.
- The direct claim-handler unit test passes. HTTP-level TestClient/ASGI request verification hung in this environment, matching the previously recorded async API test harness issue; no HTTP integration pass is claimed.
- Prompt 10 (ModelGateway and no-LLM mode) has not started.

## 10. Next Phase Action Plan

## 10. Prompt 10 Provider Gate & Planner Verification

- Re-read `AGENTS.md`, `IDEATION.md`, the Global Execution Contract, Prompt 09 claims/validator, optimizer/action contracts, configuration and current provider evidence before implementation.
- Official terms reviewed live on 2026-11-24. Gemini API is rejected for the family-facing product under its current under-18 client restriction. OpenAI API is **not approved** because project organization, exact model, data-control approval/configuration, regional processing, and formal use-case/minor-safety review are not established. Exact selected runtime provider/model: `none` / `none`. See `docs/ai-provider-review.md` and DEC-027.
- Added `ModelGateway` protocol, explicit disabled adapter, strict typed model inputs (IDs and normalized facts only), bounded model input/output schemas, generic routine grammar endpoint, planner service that uses deterministic artifacts and Prompt 09 validator before any draft, and deterministic fallback. No provider adapter, API credential, model call, or external transmission was enabled.
- The routine parser accepts only generic label/time fragments, discards unmatched text, rejects overlap, returns editable segments needing adult confirmation, and does not save raw text. The frontend form keeps text in component memory and clears it after success. It does not create a full 24-hour profile by itself.
- Model responsibilities/limits are represented in the API contract: no tool calls, no numerical values, no free-text evidence, no policy/safety decisions, and only deterministic action/evidence/claim references are eligible. Prompt 09 validation remains the final guard for generated prose.
- Regression fixtures are recorded/in-process tests and are not provider responses or live data. The production service stays template-only even if environment settings or a caller claim approval; the eligibility constant is false. Any future gateway must bound token/input/output sizes, enforce the supplied transport deadline, use no retries for non-idempotent completion, and receive a separately reviewed provider approval.
- Limitations at Prompt 10 close: there was no optimizer/provider orchestration endpoint or complete baseline-to-claim UI golden path; current live station and reviewed indoor inputs also did not establish household exposure claims. Prompt 11 adds the backend API boundary; the frontend golden path and live claim generation remain unavailable.
- Tests executed for this phase: `.venv\Scripts\python -m pytest backend/tests/test_planner.py -q` — **59 passed**; combined planner/claims/optimizer/exposure/timeline/AQI-policy suite — **165 passed**; Python compile check — **passed**; frontend type-check/build — **passed**; registry validation — **15 sources, 8 policies, 22 actions passed**.
- HTTP TestClient/ASGI requests remain unverified because event-loop/socketpair initialization hangs in this Windows sandbox. Direct handler/service unit tests are used; no HTTP integration pass is claimed.

### Prompt 10 final verification

| Check | Result |
| :- | :- |
| `.venv\Scripts\python -m pytest backend/tests/test_planner.py -q` | **59 passed** |
| `.venv\Scripts\python -m pytest backend/tests/test_planner.py backend/tests/test_claims.py backend/tests/test_optimizer.py backend/tests/test_exposure.py backend/tests/test_timeline.py backend/tests/test_aqi_policy.py -q` | **165 passed** |
| `.venv\Scripts\python -m compileall -q backend/app backend/tests scripts/tests` | Passed |
| `npm --prefix frontend run type-check` | Passed |
| `npm --prefix frontend run build` | Passed (Vite production bundle built) |
| `.venv\Scripts\python scripts\tests\test_registries.py` | Passed: 15 sources, 8 policies, 22 actions |

## 11. Prompt 11 — Backend API orchestration

- Added versioned Pydantic API contracts and endpoints for coarse locality/station context, current observation context, hourly forecast context, in-memory full-day profile validation, plan requests, validated claims, and validated evidence receipt lookup. The plan request cannot submit measurements, AQI results, optimizer results, claims, or receipts.
- Kept routes thin. Provider calls use `AirQualityService`; profile validation and plan abstention are in `services/orchestration.py`; existing domain modules remain authoritative for policy, exposure, optimization, claims, and validation.
- The plan path retrieves the provider forecast (`Forecast` provenance) and invokes the configured deterministic abstention service. It does not synthesize `PlanningData` because indoor scenario factors are unavailable; outdoor forecasts cannot represent indoor concentration. Outdoor-exertion requests additionally report unavailable National AQI. No incomplete optimizer input, unsupported numeric claim, or fixture claim reaches the response. The external planner remains disabled and no LLM calls occur.
- Added a read-only receipt lookup backed by a bounded process-local registry that accepts only independently validated receipts. Household profiles are not persisted. Added a process-local per-address limit of six plan requests per minute, capped at 2,048 tracked addresses. This is an accidental-burst guard for the single-process MVP, not a distributed abuse control.
- Fixture HTTPX ASGI tests cover locality context, provider timeout, forecast-to-abstention behavior, and invalid profile schema. They are marked skipped on this Windows sandbox after reproducing the host-level asyncio socketpair hang; test collection succeeds. A direct orchestration service test uses a controlled fixture and passes. This is not a live provider probe.
- Tests executed: `.venv\Scripts\python.exe -m pytest backend/tests/test_claims.py backend/tests/test_optimizer.py -q` — **41 passed**; direct API orchestration fixture test — **1 passed**; focused Python compile check — **passed**. HTTPX endpoint tests have not executed successfully; they are skipped on this host. Full project suite, frontend build/type-check, and live provider probes were not run in this phase.
- API route contracts are documented in `docs/backend-api.md`; source behavior and readiness are updated in `docs/data-sources.md`; architecture and DEC-028 record the integration boundary and abstention decision.
- Remaining limitation: current source readiness supports locality/context retrieval and explicit abstention, not a validated household plan with numerical impact claims or receipts. The optimizer and claim pipeline are not called until a source-backed planning-data builder can cover every scheduled environment and hour and satisfy AQI/policy gates.

### Prompt 11 final verification

| Check | Result |
| :- | :- |
| `.venv\Scripts\python.exe -m pytest backend/tests/test_claims.py backend/tests/test_optimizer.py -q` | **41 passed** |
| `.venv\Scripts\python.exe -m pytest backend/tests/test_api_orchestration.py::test_orchestration_service_uses_explicit_fixture_abstention -q` | **1 passed** (controlled fixture, service path) |
| `.venv\Scripts\python.exe -m pytest backend/tests/test_api_orchestration.py --collect-only -vv` | **5 collected** |
| HTTPX ASGI endpoint tests | **Skipped on Windows**; asyncio self-pipe uses fallback socketpair `accept()` and hangs in this host sandbox |
| `.venv\Scripts\python.exe -m compileall -q backend/app/api backend/app/schemas/api.py backend/app/services/orchestration.py backend/app/core/rate_limit.py backend/tests/test_api_orchestration.py` | Passed |
| Live provider probes | Not run |

**Prompt 11 follow-up (2026-11-25):**

- Claim lookup and the supporting planner status/routine contracts now use `schema_version: "1.0"`; the frontend checks those versions before consuming results.
- Added controlled-fixture checks for provider outage, stale forecast, incomplete timeline rejection, OpenAPI route/schema coverage, and the deterministic no-LLM abstention path.
- Verification executed: `.venv\Scripts\python.exe -m pytest backend/tests/test_api_orchestration.py backend/tests/test_claims.py backend/tests/test_optimizer.py backend/tests/test_aqi_policy.py -q` — **76 passed, 4 skipped**. The four skips are HTTPX ASGI endpoint tests skipped due to the documented Windows sandbox hang.
- Broader regression verification: `.venv\Scripts\python.exe -m pytest backend/tests/test_api_orchestration.py backend/tests/test_planner.py backend/tests/test_claims.py backend/tests/test_optimizer.py backend/tests/test_exposure.py backend/tests/test_timeline.py backend/tests/test_aqi_policy.py -q` — **172 passed, 4 skipped** (same HTTPX ASGI skips).
- Focused API tests: `.venv\Scripts\python.exe -m pytest backend/tests/test_api_orchestration.py::test_provider_outage_is_unavailable_without_success_shaped_context backend/tests/test_api_orchestration.py::test_stale_fixture_forecast_abstains_and_never_mints_claims backend/tests/test_api_orchestration.py::test_incomplete_timeline_is_rejected_at_versioned_request_boundary backend/tests/test_api_orchestration.py::test_openapi_exposes_versioned_golden_path_contracts backend/tests/test_api_orchestration.py::test_orchestration_service_uses_explicit_fixture_abstention -q` — **5 passed**.
- `.venv\Scripts\python.exe -m compileall -q backend/app backend/tests scripts/tests` passed; `npm --prefix frontend run type-check` passed; `npm --prefix frontend run build` passed; `.venv\Scripts\python.exe scripts\tests\test_registries.py` passed for 15 sources, 8 policies, and 22 actions.
- Existing domain regression coverage in the executed suite includes unknown Action Library IDs, validator rejection, expired source/policy handling, and fixture-only claim suppression. These are service/domain tests; no end-to-end HTTP plan test passed on this host.
- No live provider probe was run. No claim or receipt was minted in the API fixture path. The validated-plan path remains unavailable until complete, provenance-compatible environment inputs and required AQI/policy evidence exist; current result is deterministic abstention.

### Prompt 11 conditional-pass review (2026-11-25)

- Reproduced the transport hang inside the restricted Windows sandbox with both `TestClient` and `httpx.ASGITransport`, including a minimal FastAPI app with no VAYU routes. Setting `WindowsSelectorEventLoopPolicy` did not resolve it. This isolates the hang to the sandbox's local event-loop/socketpair behavior, not VAYU endpoint code.
- Outside the sandbox, the minimal TestClient smoke check returned HTTP 200. With `VAYU_RUN_WINDOWS_ASGI_TESTS=1`, the existing HTTPX endpoint suite ran without removing tests: **11 passed**. The opt-in is documented in `backend/tests/test_api_orchestration.py`; the ordinary restricted-sandbox run reports **7 passed, 4 skipped**.
- `trio` and `httpx2` are not installed. The default asyncio ASGI transport is sufficient outside the sandbox; no extra dependency was added. Starlette emitted an httpx deprecation warning during TestClient import, but it did not affect test results.
- Exact review commands/results: sandbox `.venv\Scripts\python.exe -m pytest backend/tests/test_api_orchestration.py -q` — **7 passed, 4 skipped**; outside sandbox `$env:VAYU_RUN_WINDOWS_ASGI_TESTS='1'; .\.venv\Scripts\python.exe -m pytest backend/tests/test_api_orchestration.py -q` — **11 passed**; `.venv\Scripts\python.exe -m pytest backend/tests/test_claims.py backend/tests/test_optimizer.py backend/tests/test_aqi_policy.py -q` — **71 passed**; `npm --prefix frontend run type-check` and `npm --prefix frontend run build` — passed.
- `rg` found no `indexedDB`, `localStorage`, or `sessionStorage` use under `frontend/src`. The current routine parser keeps draft state in React memory and calls the deterministic backend parser; no confirmed household profile is saved to browser storage or persisted server-side. The architecture's earlier IndexedDB claim was corrected. Browser persistence remains a separate pending privacy/offline phase.
- Git metadata is absent at the workspace root and every parent directory checked. `git status` fails with “not a git repository.” No repository was initialized and no history was changed. A documented Prompt 11 source inventory and manual review are recorded below and in `docs/OPEN_QUESTIONS.md`; it is not a Git diff.
- Prompt 11 is safe to mark **PASS**: its completion gate permits deterministic abstention when verified household inputs are unavailable, and the HTTP endpoints now pass outside the sandbox. This does not establish live CPCB/OpenAQ data or a validated numerical household plan.
- Prompt 12 is implemented with a conditional pass; its current verification and limitations are recorded in the Phase 12 Verification Record above.

#### Manual Prompt 11 source inventory (not Git-diff verified)

- API contract/orchestration: `backend/app/api/v1/{context,plans,claims,router}.py`, `backend/app/schemas/api.py`, `backend/app/services/orchestration.py`, and `backend/app/core/rate_limit.py`.
- Provider/data boundary reviewed: `backend/app/integrations/service.py`, `backend/app/integrations/cache.py`, AQI/policy/exposure/optimizer/claims/validator/planner services and their schemas.
- Verification: `backend/tests/test_api_orchestration.py`, `backend/tests/test_claims.py`, `backend/tests/test_optimizer.py`, `backend/tests/test_aqi_policy.py`, and `backend/tests/test_planner.py`.
- Contracts/docs: `docs/backend-api.md`, `docs/data-sources.md`, `docs/architecture.md`, `docs/DECISION_LOG.md`, `docs/EXECUTION_STATE.md`, and `docs/OPEN_QUESTIONS.md`.
- Reviewed behavior: routes delegate to services; plan errors return unavailable/abstention without claims; provider cache retains provenance/TTL; plan requests are rate-limited in-process; claim/receipt reads expose validated registry entries only. No indoor-scenario or coordinator service is mounted.

#### Manual Prompt 12 source inventory (not Git-diff verified)

- Journey/components: `frontend/src/App.tsx`, `components/air/AirQualityPanel.tsx`, `components/planner/RoutineEditor.tsx`, `components/planner/PlanReview.tsx`, `components/layout/{Header,DataNotice,StatusBadge}.tsx`, `components/claims/ClaimValue.tsx`.
- Boundary/types/tests: `frontend/src/services/api.ts`, `frontend/src/types/{golden_path,timeline,air_quality}.ts`, `frontend/tests/golden-path.test.mjs`, `frontend/package.json`, `frontend/src/index.css`.
- Reviewed behavior: context requests are cancelled on locality change; profile data remains transient and is sent only after adult confirmation; runtime validators reject malformed plan/claim responses; claim values load from validated claim IDs; React escapes API strings; missing AQI/GRAP and missing alternate timeline are disclosed.
- **At Phase 12 close:** `PROMPT 14` was the planned next phase. The later Prompt 14 verification record below supersedes this historical status.

## Phase 13 Verification Record (2026-11-25)

### Dependency audit findings

- **Action Library:** 22 entries are `source-checked`; all evidence IDs resolve to `source-checked` source rows. Seven entries are indoor. This status is source checking, not expert review or applicability verification. The new read-only API returns only indoor entries with complete evidence metadata and labels current applicability `not_assessed`.
- **Indoor model:** `estimate_level1_indoor` exists as a guarded pure helper, but `data/indoor_scenario_registry.json` is version 2.0.0, status `unavailable`, and contains no scenarios. There is no production indoor planner route or planning-data builder. No indoor concentration or exposure number is generated. The household-adjusted model remains Unvalidated.
- **Action receipts:** No backend endpoint records completion. The UI provides temporary browser-memory reports for Action IDs returned by the filtered catalog. Each completion is explicitly `User-reported`; it is not a backend evidence receipt, is never `Verified`, and has no pollution-reduction or health-outcome claim.
- **Coordinator:** No aggregate coordinator service or API contract exists. School/community Action Library rows are not a coordinator service. No student or household data is collected by the unavailable state.
- **Optimizer and transport:** A deterministic optimizer module exists, but the public plan orchestration does not call it and the frontend sends an empty move-option list. Its supported action rules do not establish a valid transport alternative endpoint. No transport alternative is displayed.
- **Emission factors:** `data/optimizer_config.json` has an empty `emission_factors` object. No avoided vehicle-kilometre or CO₂e result is shown or calculated.
- **Air card:** A new shareability field permits sharing only live, non-fixture context whose provider, source identity, and provenance match Open-Meteo/CAMS modelled current data, with PM2.5, valid quality state, and a source-registry CC BY attribution record. The UI requires adult confirmation and an explicit share/copy action; only coarse locality and air-source fields are included.
- **Proposed schedule dependency:** The `/plans` response still has no proposed timeline. The UI does not synthesize one. Assign the missing response/optimizer orchestration to a **Prompt 11 backend follow-up** before claiming the end-to-end planning journey produces alternatives. This follow-up was not started in Prompt 13.

### Prompt 13 feature outcomes

| Feature | Status | Implemented behavior / blocker |
| --- | --- | --- |
| Indoor planner | **CONDITIONAL PASS** | Displays reviewed, evidence-resolved indoor library entries and safety conditions. Indoor PM2.5/exposure calculation is unavailable because the registry has no reviewed factors or measurement validation. |
| Action receipts | **PASS** | In-memory adult self-reports reference only API-returned indoor Action IDs; status is `User-reported`; removal/clear controls work; no effect claim or cloud persistence. |
| Coordinator mode | **DEFERRED** | No service, aggregate contract, or verified evidence. The UI says so; no seeded scenario is presented as real. |
| Sustainable alternatives | **BLOCKED** | No optimizer-generated alternatives are exposed by the API; emission-factor registry is empty. Avoided km and CO₂e stay absent and distinct from household exposure metrics. |
| Today’s Air Card | **CONDITIONAL PASS** | Shareable only when the backend source/quality gate passes; adult attestation and explicit browser share/copy action required; no routine/profile fields included. |
| Proposed schedule | **BLOCKED — cross-phase dependency** | Missing from the backend response; assigned to the Prompt 11 backend follow-up, not a frontend fabrication. |

### Verification executed

- `.venv\Scripts\python.exe -m pytest backend/tests/test_action_library.py -q` — **6 passed**.
- `.venv\Scripts\python.exe -m pytest backend/tests/test_api_orchestration.py -q` — **7 passed, 5 skipped**. The 5 HTTPX ASGI cases are skipped in the restricted Windows sandbox because its event-loop/socketpair initialization hangs; service and OpenAPI contract tests ran. No tests were removed or weakened.
- `.venv\Scripts\python.exe scripts/tests/test_registries.py` — **16 sources, 8 policies, 22 actions passed**.
- `npm run type-check` — passed; `npm test -- --run` — **12 passed, 0 failed, 0 skipped**; `npm run build` — passed.
- Registry/API/UI tests use controlled data. No live air-provider response or real household action outcome was verified in this phase.
- Source review was manual because workspace Git metadata remains unavailable; history was not initialized. Prompt 14 had not started at this Phase 13 checkpoint.

**At Phase 13 close:** Prompt 14 was next and had not started at that checkpoint. See the Prompt 14 addendum record below.

## Prompt 11B Verification Record (2026-11-25)

- **Contract:** `/plans` now includes an additive `schedule` object with its own `schedule_schema_version: "1.0"`, baseline timeline, optional proposed timeline, explicit feasibility/validation statuses, activity diff and per-activity reasons, abstention reason codes, constraint references, and linked `PlanDataContext` provenance. The profile and existing outer `schema_version: "1.0"` are unchanged. Old 1.0 consumers may ignore the additive field; the current endpoint always emits it.
- **Current behavior:** all current provider-backed plan results preserve the confirmed baseline and return `proposed: null`, `status: not_generated`, and `validation_status: not_attempted` with deterministic reason codes. This response is not presented as a validated alternative.
- **Optimizer audit:** `optimize_routine` requires complete 24-hour environment-specific low/central/high PM2.5 profiles, fresh and provenance-resolved hourly data, and applicable policy/AQI inputs. The live provider path returns a point forecast only; the indoor scenario registry has no factors; CPCB National AQI and current policy applicability are unavailable. There is no reviewed basis to fill the optimizer's required indoor/commute profiles or uncertainty ranges. The current frontend also sends `move_options: []`. The public orchestration therefore does not call it or mint claims.
- **Validator contract:** the new response model rejects a proposed schedule unless independently marked validated, rejects a diff that does not match the timelines, and rejects changes to fixed activities, durations, or feasible windows. The existing independent claim validator now also rechecks activity identity, duration, category/environment, and adult-confirmed windows in addition to fixed commitments and applicable policy. Existing `run_claim_pipeline` remains unconnected to the public route because no production planning-data builder can meet its inputs.
- **Frontend compatibility:** the existing frontend plan parser ignores unknown response fields and continues rendering the confirmed baseline and abstention safely. It does not display the new schedule object yet; rendering the backend schedule contract is a focused frontend follow-up once validated alternatives can exist.
- **Completion assessment:** the API contract and fail-closed orchestration are implemented, but a validated proposed household schedule is **not yet genuinely possible** from the current provider/evidence coverage. Prompt 11B remains blocked; do not claim optimizer integration complete and do not start Prompt 14.
- **Tests:** `.venv\Scripts\python.exe -m pytest backend/tests/test_api_orchestration.py backend/tests/test_optimizer.py backend/tests/test_claims.py -q` — **51 passed, 5 skipped** (the skipped HTTPX ASGI tests are environment-gated on Windows). `npm run type-check` passed; `npm test -- --run` — **12 passed, 0 failed, 0 skipped**. The full backend run was attempted but interrupted after hanging in the provider adapter's `test_open_meteo_maps_rate_limit_and_malformed_json[429-{}-RATE_LIMITED]`; a backend run excluding that file then hung at `backend/tests/test_health.py::test_health_check_endpoint`. Neither interrupted full-suite run is reported as a pass.

## Prompt 14 Addendum Verification Record (2026-11-25)

- **Manually reviewed implementation inventory:** `frontend/src/services/localData.ts`, `frontend/src/services/api.ts`, `frontend/src/App.tsx`, `frontend/src/components/privacy/PrivacyControls.tsx`, `frontend/src/components/layout/OfflineStatus.tsx`, `frontend/src/components/air/AirQualityPanel.tsx`, `frontend/public/service-worker.js`, `frontend/public/manifest.webmanifest`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/env.d.ts`, `frontend/src/index.css`, `frontend/tests/privacy-offline.test.mjs`, and the four updated docs. `git status --short` returned “not a git repository”; no Git history was initialized or overwritten. The production `dist/` output includes the worker, manifest and validated shell precache manifest.
- **IndexedDB:** Versioned profile schema v1 stores the allowlisted adult-confirmed structured household profile only; the v0 record envelope migrates, while malformed and future-version records are discarded. Natural-language routine text is not present in the profile contract.
- **Export/deletion:** Download produces structured profile/session receipt export; clear-profile and delete-all remove IndexedDB records, and delete-all also clears temporary `User-reported` session receipts. Tests verify the stores are empty after deletion.
- **Offline/PWA:** The worker caches a Vite-generated allowlisted shell manifest and navigation fallback. API paths are excluded from worker interception and runtime caching. Public locality/live validated non-fixture air context may be cached in IndexedDB; offline rendering says cached/stale, preserves original timestamps/provenance and disallows share. No plan, abstention, claim, profile or receipt API response is cached.
- **Verification:** from `frontend/`, `npm test` — **22 passed, 0 failed, 0 skipped**; the runner printed a non-fatal Vite `The build was canceled` optimizer message after test completion, with exit code 0. `npm run type-check` — pass. `npm run build` — pass; emitted an asset precache manifest and production bundle. Persistence and worker tests use controlled fake IndexedDB/cache/fetch fixtures; no live provider was used.
- **Not verified:** real browser/device IndexedDB behavior, service-worker install and offline navigation, install prompt behavior, reconnection in a browser, and a live-provider request. No backend tests ran because backend code/contracts were not changed.
- **Security/limitations:** browser data remains subject to same-origin script access, browser eviction and device-profile access; IndexedDB deletion is record deletion, not forensic media erasure. Storage failure leaves the no-login session usable with a warning. No successful plan is asserted; Prompt 11B remains **BLOCKED**, and Prompt 15 was not started.
- **Assessment:** Prompt 14 is **CONDITIONAL PASS** for implementation and controlled verification. Real-browser verification remains a gate before treating the PWA behavior as fully verified.

## 13. Prompt 15 historical replay — conditional demonstration only

`POST /api/v1/replay` accepts a versioned locality, mapped station reference, and historical date. The route reads only the fixed, size-limited `data/fixtures/delhi_open_meteo_probe_fixture.json`; caller-controlled paths are not exposed. `ArchivedAirQualityProvider` validates archive metadata and then calls the existing Open-Meteo forecast parser. The original capture/retrieval timestamp, source identity, model family, locality-mapped station reference, gridded spatial resolution, hourly pollutant values/units, and archived/non-live flags are retained. The response is always labelled `REPLAY / HISTORICAL DATA` and always abstains.

Archive reviewed and used: `data/fixtures/delhi_open_meteo_probe_fixture.json` (49,727 bytes) contains five Delhi locality records, retrieved on 2026-11-24, sourced from the Open-Meteo Air Quality API and attributed in the capture to CAMS Global / ECMWF model output. For `loc_delhi_central`, mapped reference station is Mandir Marg (`site_0145`), but approximately 45 km grid output is not a station observation. The archive supports 15 aligned hourly intervals for local date 2026-11-24 after the original retrieval time, and 24 aligned intervals for 2026-11-25. The CPCB file `data/fixtures/cpcb_delhi_station_fixture.json` (5,389 bytes) was inspected but not used: it contains three station snapshots at 2026-11-23 16:00 +05:30 with aggregate averaging periods and no qualifying hourly completeness counts.

The replay service checks interval coverage without filling gaps. Even its complete 24-hour model forecast lacks station-based CPCB AQI inputs, policy applicability, indoor environment measurements/reviewed factors, a household baseline/movement constraint set, low/central/high scenarios, and production `PlanningData`. Therefore AQI and policy are reported unavailable, and exposure, optimizer, claim generation, and independent plan validation are explicitly unavailable/not run. The response contract forbids claims, receipts, or a validated plan. Prompt 11B remains BLOCKED; this is an explicitly labelled historical forecast demonstration with deterministic abstention, not a validated historical calculation or plan.

Verification executed on 2026-11-25:

- `.venv\Scripts\python.exe -m pytest backend/tests/test_historical_replay.py -q` — 14 passed.
- `.venv\Scripts\python.exe -m pytest backend/tests/test_exposure.py backend/tests/test_aqi_policy.py backend/tests/test_claims.py backend/tests/test_optimizer.py -q` — 90 passed, including shared exposure golden calculations and policy expiry behavior.
- `.venv\Scripts\python.exe -m pytest backend/tests/test_air_quality_integrations.py -k "test_open_meteo_parse_recorded_fixture or test_cpcb_load_authentic_fixture" -q` — 2 passed, 24 deselected.
- `.venv\Scripts\python.exe scripts/tests/test_registries.py` — source, policy, and action registry integrity passed.
- `.venv\Scripts\python.exe -m compileall -q backend/app backend/tests` — passed.
- OpenAPI inspection via `.venv\Scripts\python.exe -c "from backend.app.main import create_app; s=create_app().openapi(); p=s['paths']['/api/v1/replay']; assert 'post' in p; print('POST /api/v1/replay:', p['post']['operationId']); print('schema:', p['post']['requestBody']['content']['application/json']['schema'])"` — passed; `POST /api/v1/replay` and `HistoricalReplayRequest` are present.
- Ruff was not available in `.venv\Scripts` and no Ruff configuration was found in `pyproject.toml`; no lint result is claimed.

These are controlled fixture/unit and schema checks, not HTTPX endpoint execution or live-provider verification. HTTPX/browser live replay was not run; no internet provider was contacted. Full production event-loop request behavior remains unverified in this Windows sandbox. No archive was created or altered, and Prompt 16 was not started.

## 14. Prompt 16 release-candidate audit (2026-11-25)

- **Assessment:** CONDITIONAL PASS for audit completion; not a release approval. Prompt 11B remains **BLOCKED** and Prompt 17 has not started. The product currently exposes a confirmed baseline and deterministic abstention, not a validated proposed household plan.
- **Frontend verification:** `cd frontend; npm test` — 23 passed, 0 failed, 0 skipped; `npm run type-check` — passed; `npm run build` — passed. The production bundle is 215.98 kB JavaScript (66.12 kB gzip) and 15.94 kB CSS (4.49 kB gzip). Preview was inspected in an isolated in-app browser at 1270×718: semantic navigation, current modelled PM2.5, forecast distinction, source/timestamps/resolution, unavailable AQI/GRAP, adult confirmation gates, baseline routine, indoor unavailability, and community/transport blockers were visible. This was not a full browser offline, install, keyboard, mobile viewport, screen-reader, or IndexedDB exercise.
- **Backend verification:** an initial Windows sandbox run hung while asyncio Selector loop attempted to create its socketpair. `faulthandler` identified the block at `socket.accept` during `_make_self_pipe`, before the HTTPX ASGI test invoked the endpoint. The unchanged suite was then run outside the restricted sandbox using `WindowsSelectorEventLoopPolicy` and `VAYU_RUN_WINDOWS_ASGI_TESTS=1`: `.venv\\Scripts\\python.exe -c "import asyncio, os, pytest; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); os.environ['VAYU_RUN_WINDOWS_ASGI_TESTS']='1'; raise SystemExit(pytest.main(['-q','backend/tests']))"` — **229 passed, 0 failed, 0 skipped in 1.71 s**. Endpoint tests were not deleted or weakened. This verifies the tests under the alternate supported environment, not live external providers.
- **Registry verification:** `.venv\\Scripts\\python.exe -m pytest -q scripts/tests` — **1 passed, 2 errors**. Two existing test functions request an undefined `valid_source_ids` fixture; the one passing function also returns a value and triggers `PytestReturnNotNoneWarning`. This suite is not passing and requires test-harness maintenance. The prior Prompt 15 direct script registry check passed, but it does not correct this pytest suite failure.
- **Security dependency audit:** `npm audit --audit-level=low` — **failed with 2 advisories** in frontend build/development dependencies: Vite (high; advisory GHSA-587h-7wmj-h5pm, affected range <=6.4.3) and transitive esbuild (moderate; GHSA-67mh-4wv8-2f99, affected range <=0.24.2). The audit reports a fix requiring Vite 8.3.8, a major upgrade. No dependency files were changed during this audit. `pip-audit` is not installed and the project virtual environment has no `pip` module, so Python dependency vulnerability scanning was unavailable. `pip check` was not run successfully for the same missing module.
- **Source/data integrity:** production preview shows live-provider modelled current context and hourly forecast separately; it does not label the CAMS grid as Mandir Marg observation. AQI and GRAP are shown unavailable, the proposed plan is not success-shaped, and indoor/coordinator/transport outputs state their service/evidence gaps. The 49,727-byte Open-Meteo archive and 5,389-byte CPCB fixture were inspected by provenance records; replay remains abstention-only. No live-provider response was independently validated in this phase.
- **PWA/privacy:** controlled tests cover profile migration/reload/export/deletion, corrupt records, stale cache labels, cache eligibility, API bypass and shell fallback. The earlier cache defect for actual validated provider quality strings is fixed and has a regression test. Browser preview showed the online/last-air-update status. Real-device IndexedDB and service-worker offline/reconnection behavior remain unverified.
- **Security review:** no root `.env` file is present; `.env.example` is present. Code review found allowlisted same-origin shell paths, `/api` service-worker bypass, profile field allowlisting, no raw routine persistence, no untrusted HTML injection, strict request/response schemas and a CORS origin allowlist. The npm advisory finding is the principal release blocker. Audit scanner coverage and production deployment controls are incomplete.
- **Reports:** detailed test, security, scientific-integrity, browser/PWA, accessibility, performance, and readiness reports are in `docs/quality/`; privacy and threat-model documentation were added at `docs/privacy.md` and `docs/threat-model.md`.
- **Git:** Git metadata is not available in this workspace. No repository was initialized and no history was altered. This review used a file inventory, targeted source inspection, and test/build outputs.
- **Disposition:** Prompt 16 review artifacts and supported verification are complete with a **CONDITIONAL PASS**. Do not call this release-ready: remediate/accept the Vite/esbuild advisories through a reviewed upgrade, repair the registry pytest harness, and complete browser offline/accessibility verification. Prompt 11B remains BLOCKED; no Prompt 17 work was started.

## 15. Prompt 16C remediation verification (2026-11-25)

- **Assessment:** Prompt 16C is **PASS** for its remediation and verification scope. Overall release readiness remains **CONDITIONAL PASS — not approved for release**. Prompt 11B remains **BLOCKED**; Prompt 17 was not started.
- **Dependency state:** the working tree already contained `vite@7.3.8`, transitive `esbuild@0.28.2`, and `@vitejs/plugin-react@4.7.0` when 16C began. `npm ci` installed 72 packages with 0 vulnerabilities; `npm audit --audit-level=low` reported **0 vulnerabilities**. `npm outdated` still lists Vite `8.3.8` as the latest major. No dependency files were changed in 16C.
- **Registry harness:** `.venv\Scripts\python.exe -m pytest -q scripts/tests -W error` -> **3 passed, 0 warnings**. The `valid_source_ids` fixture was already present in the working tree; no assertions were removed or weakened.
- **Backend regression:** the documented Windows Selector/ASGI opt-in command -> **229 passed in 2.33 s**, 0 failed, 0 skipped.
- **Python dependency scan:** isolated `pip-audit 2.10.1` in `C:\Users\VEDANT\AppData\Local\Temp\opencode\vayu-audit-venv` -> no known vulnerabilities across 30 installed packages and no known vulnerabilities for `backend/requirements.txt`. The requirements file remains unpinned.
- **Frontend regression:** `npm test` -> **23 passed, 0 failed, 0 skipped**; `npm run type-check` -> passed; `npm run build` -> passed with Vite `7.3.8`, emitting `dist/assets/index-BvcEY8Qb.css` (15.95 kB) and `dist/assets/index-CJynsDaa.js` (215.26 kB). Both frontend test files now set `hmr: false` to avoid the duplicate Vite HMR port warning.
- **Browser/PWA:** a production-preview Playwright flow passed **35/35** checks in bundled Chromium `156.0.8078.4` and Chrome channel `158.0.8127.38`. It covered service-worker activation/control, shell cache contents, `/api` exclusion, IndexedDB schema/migration/rejection, profile save/retrieve, export, offline reload with stale labels and original timestamps, plan gating, reconnect, stale-cache cleanup, and delete/cancel behavior.
- **Offline defect found and fixed:** static responses carried `Vary: Origin`; install-time `cache.addAll` had no `Origin`, while module/style requests did, so `cache.match(request)` missed the cached assets and parser subresources failed with `net::ERR_FAILED`. `frontend/public/service-worker.js` now uses `cache.match(request, { ignoreVary: true })` for the allowlisted same-origin shell cache. `frontend/tests/privacy-offline.test.mjs` now requires that option for a cached asset with `Vary: Origin`. `/api` bypass and cache restrictions are unchanged.
- **Accessibility:** axe-core `4.11.0` WCAG 2.0/2.1 A/AA scans reported no violations at `1440x900` and `390x844`. Two incomplete color-contrast groups were manually reviewed (declared color pairs meet 4.5:1). Keyboard traversal reached 38 unique stops across 45 Tab presses with visible focus; `act_in_001` Hindi text rendered under `lang="hi"` without replacement characters; reduced-motion durations were `0.01ms` and scroll behavior `auto`; mobile horizontal overflow was fixed by containing the absolutely positioned screen-reader table label. Section eyebrow `--blue` changed `#547b91` -> `#4c7288`; welcome gradient endpoint `#7096a5` -> `#356f77`; welcome eyebrow `#c4e1dd` -> `#d8efeb`.
- **Files changed for 16C:** `frontend/public/service-worker.js`, `frontend/tests/privacy-offline.test.mjs`, `frontend/tests/golden-path.test.mjs`, `frontend/src/index.css`, and the 16C sections of `docs/quality/{test-report,security-assessment,browser-and-pwa-report,accessibility-report,release-readiness}.md`, `docs/EXECUTION_STATE.md`, `docs/DECISION_LOG.md`, and `docs/OPEN_QUESTIONS.md`.
- **Remaining limits:** no live-provider accuracy verification, install-prompt/real-device/quota/screen-reader test, cross-browser coverage beyond Chromium/Chrome, or production deployment security review. No optimizer-generated proposed schedule, claim, or validated household plan was produced. Prompt 11B remains blocked by missing verified planning inputs, not by a test failure.

## 16. Prompt 11C data-readiness investigation (2026-11-26)

- **Assessment:** Prompt 11C is complete as an investigation, with **NO-GO** for connecting the deterministic optimizer to the public plan route. The required evidence package contains eight reports plus two JSON artifacts. No production code, configuration, provider adapter, optimizer, policy, or frontend behavior was changed.
- **Live evidence:** ten bounded probes ran at 2026-11-26T02:18Z (07:48 IST). Open-Meteo forecast/current, spatial, and history returned 200; data.gov.in returned **400** keyless; OpenAQ v3 returned 401; OpenAQ v2 returned 410; CPCB portal returned 200 but its internal query returned 401; CAQM home returned 200; DPCC home returned 200. The Open-Meteo current PM2.5 was 163 µg/m³ at 07:30 IST (18 minutes old); history returned 576 non-null PM2.5/PM10 values. Five localities yielded only two unique PM2.5 series.
- **Official GRAP evidence:** the CAQM order-list endpoint returned 94 records. Latest order 2026-11-17 (document 32223) keeps Stage I + Stage II invoked and revokes Stage III; Stage I document 21668, Stage II document 25831, Stage III document 27974. No later listed order was found. No current-stage API exists; the result is manual/time-sensitive.
- **Readiness result:** outdoor observation BLOCKED; outdoor forecast CONDITIONAL; temporal profile completeness CONDITIONAL; spatial suitability BLOCKED; indoor evidence BLOCKED; indoor scenario configuration BLOCKED; National AQI BLOCKED; current GRAP CONDITIONAL; household move options BLOCKED; exposure uncertainty BLOCKED; claim issuance/validation CONDITIONAL; optimizer public-route readiness BLOCKED. Overall BLOCKED. Level 1 is NO-GO now / CONDITIONAL for a future prototype; Levels 2 and 3 are NO-GO.
- **Code findings:** `backend/app/services/aqi.py` requires at least three valid subindices and at least one of PM2.5/PM10, not both; the prior "both required" assumption was incorrect. `backend/app/services/policy.py` skips unverified GRAP rows and rows without `aqi_categories`; the registry GRAP rows remain unverified. `backend/app/services/orchestration.py` does not call the optimizer and returns a baseline-preserving abstention. `data/indoor_scenario_registry.json` remains unavailable with no factors. All seven indoor Action Library entries are `not_assessed`.
- **Household/optimizer gap:** the frontend sends empty move options and budget 0 and has no feasible-window/commute-mode controls. The optimizer requires one source identity, 60-minute slots, fresh/valid/live data, complete concentration support, and swap destinations whose feasible windows contain the source's original interval; the public route does not supply this contract.
- **Indoor evidence:** no low/central/high household factor set is defensible. The review includes Kulshreshtha & Khare 2011, Massey et al. 2012, Goyal & Khare 2011, Mönkkönen et al. 2005, Vyas et al. 2016, Chen & Zhao 2011, and Agarwal et al. 2025; Yadav & Ghosh 2022 remains DOI-unresolved, and its abstract reports particulate I/O roughly 0.8–1.6. The unverified 2026 abstract was excluded.
- **Source/licence findings:** source registry v1.0.1 has TLS/dead-URL/SPA defects in CPCB, DPCC, CDC, and CAQM entries. Working replacements are documented in `source-and-licence-register.md`. Open-Meteo data is CC BY 4.0 with attribution; the free API is non-commercial. CAQM's API is undocumented. The CAQM bundle contains an unrelated embedded third-party credential that must not be reproduced.
- **Documentation correction:** data.gov.in keyless access returned HTTP 400 on 2026-11-26; earlier docs recorded 403. `docs/data-sources.md` and `docs/OPEN_QUESTIONS.md` now retain the historical 403 and record the 400 recheck.
- **Spatial artifact:** `scripts/probes/probe_open_meteo_spatial.py` re-ran the five-locality check at 2026-11-26 and wrote `docs/data-readiness/open-meteo-spatial-grid.json`; all five localities are recorded, with **2 unique series** (central/east/west/north identical, south Delhi different). The earlier truncated preview limitation is closed.
- **Verification executed:** `.venv\Scripts\python.exe -m json.tool` on `provider-probe-results.json`, `caqm-grap-verification.json`, and `open-meteo-spatial-grid.json` -> all valid JSON; `.venv\Scripts\python.exe -m pytest -q scripts/tests -W error` -> **3 passed**; all eight required Markdown reports present. No production tests were required because no production code changed.
- **Remaining limits:** live CPCB/OpenAQ/data.gov.in schema, station mapping, indoor factors, household move options, automated GRAP, and Open-Meteo commercial terms remain unresolved. Prompt 11B remains BLOCKED; Prompt 17 has not started.


## 17. Deadline-Day Scope Freeze (2026-11-29)

**Last Updated:** 2026-11-29
**Current Phase Status:** Scope frozen for submission. 11D.2 architecture specification was the last completed investigation phase. 11B remains **BLOCKED** (DEC-043). 11D.3–11D.6 NOT STARTED and NOT AUTHORIZED for execution today.

- **Assessment:** Deadline-day release coordination completed as an investigation and documentation exercise. No production code, configuration, or repository state was changed. See `docs/submission/deadline-requirements-and-scope-freeze.md` for the full scope-freeze document.
- **Portal verification:** the Hack2skill participant portal was NOT directly accessed; browser automation failed to connect. Assembled requirements from public announcements suggest a 2026-11-29 23:59 IST deadline. Owner must verify all submission fields from their authenticated dashboard.
- **Repository state:** no `.git` directory exists; Git has not been initialized. No README.md exists. No public deployment exists. No video demo or LinkedIn post exists. Working tree is 1.72 MB excluding `.venv`/`node_modules`/`dist`/`__pycache__`. No `.env` files, secrets, credentials, or database files found (`.env.example` only). Frontend production build (`dist/`) exists from prior work.
- **Scope freeze:** all prior phase statuses preserved. Prompt 11B remains BLOCKED. No new features, no Prompt 11D.2–11D.6 execution, no Prompt 11B reopening. The truthful demo golden path is: locality selection → modelled air context → editable baseline → deterministic abstention → optional indoor actions/replay/offline.
- **Submission blockers (ranked):** (1) No Git repository, (2) No README, (3) No public deployment, (4) Portal requirements unverified, (5) No video demo, (6) No LinkedIn post, (7) No AI/GenAI disclosure prepared.
- **Owner actions required before submission:** Git init and remote setup, README creation, deployment platform choice and execution, portal field verification, video recording, LinkedIn posting. All require explicit owner approval.
- **Prohibited claims:** no proposed schedule, no exposure comparison, no runtime AI, no street-level air quality, no current National AQI, no current GRAP, no validated indoor estimates, no expert-reviewed actions. See `docs/submission/deadline-requirements-and-scope-freeze.md` §3 for the full list.
- **Decision:** DEC-052 records the scope freeze. No implementation or submission action was taken.


## 18. Prompt 17B Submission Package Review & Documentation Completion (2026-11-29)

**Date:** 2026-11-29  
**Status:** **CONDITIONAL PASS — SUBMISSION ASSETS READY, OWNER ACTIONS PENDING**  

- **Documentation Delivered:**
  - `README.md` created in strict conformance with the 9-part `IDEATION.md` order. Accurately documents problem vertical, counterfactual logic, implemented flow, architecture, data limitations, golden math, setup, testing evidence, and security/privacy. Prompt 11B is transparently disclosed as BLOCKED.
  - `SECURITY.md` created establishing vulnerability disclosure, child safety invariants, secrets isolation, runtime model disablement, and provenance integrity.
  - `docs/architecture.md` and `docs/threat-model.md` updated and aligned with Prompt 16C verification results and Prompt 17A scope freeze.
  - `docs/submission/submission-assets.md` created with form-ready short/medium project descriptions, technical architecture summary, data limitations statement, testing evidence summary, AI usage disclosure (Antigravity development vs. disabled runtime LLM), and LinkedIn post draft.
  - `docs/submission/submission-package-review.md` created containing the comprehensive audit table across all 20 submission requirements.
- **Repository Hygiene Verified:**
  - Zero `.env` files or secrets present.
  - Zero files exceed 1 MB.
  - Total tracked-equivalent footprint is **1.72 MB** (1,799,634 bytes across 165 files), well within any < 10 MB or < 8 MB competition limits.
- **Verification Commands Executed:**
  - Frontend Node.js built-in test runner: **23 passed, 0 failed, 0 skipped** in 1.34s (`npm test`).
  - Frontend TypeScript: **0 errors** (`npm run type-check`).
  - Frontend Vite Build: **Passed in 1.24s** (`npm run build`).
  - Frontend Security: **found 0 vulnerabilities** (`npm audit --audit-level=low`).
  - Backend Pytest: **229 passed, 0 failed, 0 skipped** in 1.96s (`pytest backend/tests/`).
  - Registry Integrity: **3 passed, 0 warnings** in 0.01s (`pytest scripts/tests/ -W error`).
- **Remaining Owner Actions:**
  1. Manually check Hack2skill portal dashboard for live timer and required fields.
  2. Authorize `git init`, stage, commit, and push to GitHub.
  3. Deploy frontend/backend to public cloud hosting.
  4. Record 2-3 minute demo video following the honest golden path.
  5. Publish LinkedIn post and complete portal form submission.

## 19. Deployment 500 Remediation & Privacy Microcopy (2026-11-29)

**Status:** LOCAL FIX VERIFIED -- PRODUCTION REDEPLOY PENDING

- **Reported failure:** `GET https://vayuai-self.vercel.app/api/v1/localities` returned HTTP 500 with `X-Vercel-Error: FUNCTION_INVOCATION_FAILED`; the frontend displayed "Locality service unavailable -- A server error has occurred." `/api/v1/health` failed identically.
- **Root cause:** The Vercel `backend` service used `root: "backend"`, so only `backend/` was bundled. `backend/main.py` imported `backend.app.main`, but the parent `backend` package did not exist in the bundle (`ModuleNotFoundError: No module named 'backend'`). In addition, `backend/app/services/claims.py` loads `data/claims_config.json` at import time, and the repository-root `data/` directory was outside the service root, so the app could not initialize even after the import path was corrected.
- **Fix:** The backend service now uses `root: "."`, an explicit `entrypoint: "backend.main:app"`, and `installCommand: "python -m pip install -r backend/requirements.txt"`. This keeps the repository root as the bundle base, so `backend/`, `data/`, and the existing absolute imports resolve exactly as they do locally. No application logic, API contract, provider behavior, or data file was changed.
- **Privacy microcopy:** `frontend/src/components/planner/RoutineEditor.tsx` now states: "Your confirmed schedule is sent only to the VAYU backend for validation and evidence checks. It is not sent to an external AI model or saved as a household profile by the backend." Backend review confirmed no household-profile persistence, no external AI-model call, and no routine content in logs.
- **Verification executed (local, Vercel-root simulation):**
  - Backend: `.venv\Scripts\python.exe -m pytest -q` -- **224 passed, 5 skipped**.
  - Frontend: `npm test` -- **23 passed**; `npm run type-check` -- passed; `npm run build` -- passed.
  - Deployment-layout HTTP check (temporary copy containing only `backend/` and `data/`, served with `uvicorn backend.main:app`): `GET /api/v1/localities` -- **200** (5 localities); `GET /api/v1/health` -- **200**; `GET /api/v1/air-quality/loc_delhi_central/observation` -- **200** with `provenance: Modelled`, `spatial_resolution: ~45 km grid (CAMS Global)`, original provider timestamp, and shareability terms; `GET .../forecast?hours=3` -- **200** with `provenance: Forecast`; invalid locality -- **404** `LOCALITY_NOT_FOUND`.
  - `vercel.json` parsed as valid JSON.
- **Remaining limitation:** Production verification is pending. No Vercel CLI, token, or linked project is available in this environment; the owner must push the configuration change (or redeploy through the Vercel dashboard) and re-check the live endpoints. Until then, the deployed site should not be described as fixed.
- **Safeguards preserved:** Prompt 11B remains **BLOCKED** (DEC-043); no proposed schedule, exposure percentage, AQI, GRAP stage, indoor estimate, or fabricated provider value was introduced. Air-context continues to distinguish Modelled current conditions from Forecast intervals and to expose missing-data/abstention behavior.
