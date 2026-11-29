# VAYU — System Architecture & Technical Specification

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Judges-Facing Category:** Counterfactual Clean-Air Planner  
**Architecture Style:** Single-Service Modular Backend + Lightweight React/TS PWA  
**Document Version:** 1.1.0  
**Status:** Implemented architecture with Prompt 14 conditional-pass verification; 11D.2 architecture specification complete, validated household planning remains BLOCKED  
**Last Updated:** 2026-11-29

---

## Prompt 11D.2 Architecture Addendum (2026-11-27)

This addendum records the canonical environmental data architecture and contracts specified in Prompt 11D.2. It does not change the implemented architecture but documents the target canonical model for future implementation phases. The addendum is **PROPOSED — NOT IMPLEMENTED**; validated household planning remains **BLOCKED**.

### 11D.2 Canonical Environmental Data Model

The following canonical contracts are proposed (DEC-045) to replace the current provider-specific schemas (`NormalizedObservation`, `NormalizedForecast`, `PlanningData`) with a unified, provenance-rich model:

1. **EnvironmentalSource** — Provider/product descriptor with licence, terms, resolution, cadence
2. **EnvironmentalMeasurement** — Single pollutant value with full provenance, quality, spatial/temporal metadata
3. **SpatialReference** — Grid cell, monitoring station, or locality with mapping metadata
4. **TemporalResolutionMetadata** — Provider-returned vs verified native cadence, interpolation approval
5. **EnvironmentalSeries** — Time series with coverage, freshness, transformation lineage, eligibility
6. **DataQualityAssessment** — 13-dimension structured quality assessment
7. **ProvenanceRecord** — 6-dimension provenance (measurement origin, temporal context, quality, verification, permitted use, computation eligibility)
8. **LicenceAndUseRecord** — Separate data licence vs API service terms, permitted-use metadata
9. **ProviderFailure** — Typed error taxonomy
10. **EnvironmentalProfileEligibility** — Per-use-case eligibility with reasons

### Provider Adapter Mapping Standardization (DEC-046)

All provider adapters must classify each output field as: **Direct**, **Normalized**, **Derived**, **Unavailable**, or **Unknown**. Mapping matrices documented in `provider-adapter-mapping-11d2.md`.

### Data Quality & Freshness Policy (DEC-047)

- **13 Quality Dimensions** — schema, pollutant, unit, numeric, timestamp, duplicates, temporal coverage, staleness, spatial resolution, source reliability, licence, provenance completeness, model cadence certainty
- **Freshness by Source Type** — station obs ≤3h (proposed, not exercised); modelled current ≤3h (implemented adapter limit); forecast until first interval historical; fixture historical/non-live; policy/order has no approved TTL and requires manual verification
- **Coverage Reporting** — every series reports expected/present/missing/duplicate/invalid intervals and coverage ratio
- **Fail-Closed Rules** — per-source adapter failures, service hierarchy, downstream service gates
- **Use-Case Eligibility Matrix** — 12 use cases with explicit dimension thresholds

### Licence & Cache Boundary Architecture (DEC-048)

- **LicenceAndUseRecord** — Separate `data_licence` from `api_service_terms` per source
- **Per-Source Decisions** — Open-Meteo: CC BY 4.0 + non-commercial API (conditional); data.gov.in: blocked; OpenAQ: blocked; CAQM: conditional; etc.
- **Cache Eligibility Matrix** — Service Worker: shell only; IndexedDB: public context + adult profiles; Backend: modelled context only; Plan/claims never cached
- **Shareability Rules** — Air Card only for live Open-Meteo PM2.5 with approved licence row, adult attestation, explicit action

### Source Registry Corrections (DEC-049)

8 documented URL defects with working replacements (CPCB TLS, CDC 404, CAQM SPA, Delhi Gazette TLS). Corrections require review before apply.

### Status Semantics Extension (DEC-050)

New `ScheduleResultStatus` enum: `FEASIBILITY_ONLY`, `EXPLORATORY_MODELLED_SCENARIO`, `VALIDATED_TRIP_COMPARISON`, `VALIDATED_24H_HOUSEHOLD_PLAN`, `ABSTAINED`, `UNAVAILABLE`.

### Output Gating for Non-Validated Results (DEC-051)

`FEASIBILITY_ONLY` and `EXPLORATORY_MODELLED_SCENARIO` outputs prohibited from claim registry, evidence receipts, Air Card, offline cache.

### Discrepancy Register

27 open evidence/capability discrepancies, 8 corrections made in the 11D.2 drafts, 5 governance defects and 10 owner decisions recorded in `11d2-discrepancy-and-decision-register.md`. DEC-045–DEC-051 are proposed and not approved.

---

## 1. Architectural Philosophy & Constraints

VAYU is engineered as a production-minded decision intelligence system rather than an exploratory chat demonstration. In strict compliance with [AGENTS.md](file:///c:/Users/VEDANT/OneDrive/Desktop/aarya%20project/VAYU_AI/AGENTS.md) and [IDEATION.md](file:///c:/Users/VEDANT/OneDrive/Desktop/aarya%20project/VAYU_AI/IDEATION.md), the architecture satisfies the following core constraints:

1. **Infrastructure Discipline:** No microservices, Redis, PostGIS, pgvector, Kubernetes, or GPU inference clusters. The single-city Delhi pilot runs as a single modular FastAPI backend service and a lightweight static React + TypeScript frontend.
2. **Deterministic Primacy:** All calculations (exposure proxy, timeline normalization, CPCB AQI, candidate ranking, emissions, claim minting) are written in pure, deterministic Python. The LLM is an untrusted natural-language interpretation and explanation component, never the source of truth for math, safety, or legal policy.
3. **Provider-Independent Intelligence:** The system operates behind a strict `ModelGateway` interface. A fully functional **No-LLM template mode** operates without API keys or internet connection.
4. **Local-First Privacy:** The primary golden path works without login. Adult-confirmed structured profiles may be saved in versioned browser IndexedDB; raw routine prose is never persisted. The backend does not persist household profiles. The current frontend provides export and record deletion controls.
5. **Truthful Data Provenance:** Every metric displays its origin: `Observed` (stations), `Forecast` (future projections), `Modelled` (atmospheric models/indoor estimates), `User-reported` (user action checkmarks), or `Verified` (independently supported outcomes).

---

## 2. High-Level System Architecture

```mermaid
flowchart TD
    subgraph Client["Frontend: React + TypeScript (Vite PWA)"]
        UI["Calm Environmental UI<br>(Today's Air, 24h Plan, Impact Lab, Indoor Air, Coordinator)"]
        LocalStore["Browser IndexedDB<br>(versioned profile, public context cache)"]
        ApiClient["Shared API Client Boundary<br>(Typed Fetcher, Error Normalization)"]
        UI <--> LocalStore
        UI --> ApiClient
    end

    subgraph Backend["Backend: Python + FastAPI Service"]
        direction TB
        Main["FastAPI App Factory<br>(Lifespan, Strict CORS, Centralized Error Handlers)"]
        ApiRouter["API Routing Layer (/api/v1)<br>(Request/Response Validation via Pydantic v2)"]
        
        subgraph CoreEngine["Deterministic Domain & Intelligence"]
            TimelineSvc["24-Hour Timeline Domain<br>(1,440-minute normalization, gap/overlap validation)"]
            ExposureSvc["Deterministic Exposure Engine<br>(Concentration-time proxy; indoor registry unavailable)"]
            PolicySvc["Deterministic Policy Engine<br>(3-state GRAP, 4-tier precedence, entity applicability)"]
            OptimizerSvc["Constrained Routine Optimizer<br>(Hard safety filters, deterministic ranking)"]
            ClaimSvc["Claim Registry & Independent Validator<br>(Server-minted claims, evidence receipts, abstention)"]
        end

        subgraph IntegrationLayer["Provider Adapters & Gateway"]
            OpenMeteoAdapter["Open-Meteo Adapter<br>(CAMS Global hourly forecasts & modelled context)"]
            CpcbAdapter["CPCB / CAAQMS Adapter<br>(Station observations & authentic reference fixtures)"]
            ModelGateway["Provider-Independent ModelGateway<br>(Structured routine parser, template fallback)"]
        end

        Main --> ApiRouter
        ApiRouter --> CoreEngine
        CoreEngine --> IntegrationLayer
    end

    subgraph Registries["Versioned JSON Registries"]
        SourceReg["source_registry.json (16 traceable sources)"]
        PolicyReg["policy_registry.json (8 machine-checkable policies)"]
        ActionLib["action_library.json (22 curated interventions)"]
    end

    ApiClient -->|HTTP / JSON| ApiRouter
    CoreEngine --> Registries
    PolicySvc --> PolicyReg
    ClaimSvc --> ActionLib
    ClaimSvc --> SourceReg
```

---

## 3. Directory Structure & Module Responsibilities

The following is a selected inventory of paths that exist in this repository. Wildcards indicate the listed matching files, and descriptions identify responsibilities rather than separate packages.

```
VAYU_AI/
├── backend/
│   ├── app/
│   │   ├── api/v1/*.py                # Versioned HTTP route modules
│   │   ├── core/*.py                  # Settings, logging, errors, and rate limits
│   │   ├── integrations/*.py          # Provider adapters, cache, and archive
│   │   ├── schemas/*.py               # Pydantic API and domain contracts
│   │   ├── services/*.py              # Orchestration, AQI, exposure, policy,
│   │   │                              # optimizer, claim pipeline, replay, actions
│   │   ├── main.py                     # FastAPI application factory
│   │   └── __init__.py
│   ├── tests/
│   │   ├── support/optimizer_fixtures.py # Shared deterministic test builders
│   │   ├── test_*.py                  # Backend unit and integration suites
│   │   └── __init__.py
│   ├── main.py                        # Deployment entry point
│   ├── requirements.in                # Runtime dependency source ranges
│   ├── requirements.txt               # Python 3.12 universal pinned/hash lock; Vercel runtime
│   ├── requirements-dev.in            # Runtime plus test-tool source ranges
│   └── requirements-dev.txt           # Python 3.12 universal pinned/hash dev lock
├── frontend/
│   ├── src/                           # React UI, API client, types, components
│   ├── public/                        # Static assets and service worker
│   ├── tests/*.test.mjs               # Node.js built-in test runner suites
│   ├── package.json
│   └── package-lock.json
├── data/                              # Versioned provider, claim, policy,
│                                      # action, optimizer, and replay resources
├── docs/                              # Architecture, evidence, decisions, state
├── scripts/probes/                    # Explicit external-provider probes
├── scripts/tests/test_registries.py   # Data registry validation
├── pyproject.toml                     # Pytest configuration only
├── README.md
├── AGENTS.md
├── IDEATION.md
└── vercel.json
```

The repository does not contain `backend/app/intelligence/`, `backend/app/policies/`, `backend/tests/conftest.py`, or root `VAYU_EXECUTION_MASTER_PROMPTS.md`. Optimizer and policy implementation resides under `backend/app/services/`. `backend/requirements.in` and `backend/requirements-dev.in` hold reviewed direct-dependency ranges; their generated Python 3.12 universal lockfiles pin transitive versions and include hashes. Vercel installs only `backend/requirements.txt`; development setup uses `backend/requirements-dev.txt`. Frontend resolved versions are recorded in `frontend/package-lock.json`.

Any future target architecture beyond the modules listed above is **proposed**, not a description of implemented directories or packages.

---

## 4. Module Boundaries & Dependency Invariants

The diagram below is a proposed logical layering, not a set of implemented package or directory names. In the current modular monolith, optimizer, policy, and claim logic live under `backend/app/services/`; provider adapters live under `backend/app/integrations/`.

$$\text{API Routes} \longrightarrow \text{Domain Services} \longrightarrow \text{Provider Integrations}$$

Shared schemas and core configuration are dependencies at the service and integration boundaries, not another sequential runtime layer.

- **No Reverse Dependencies:** Low-level integrations or calculation functions never import API routers or web frameworks.
- **Pure Calculation Functions:** Mathematical formulas ($E_{day} = \sum C_i \times t_i$, trip reduction, Haversine distance) are pure Python functions with zero I/O side effects, enabling 100% offline unit testability.
- **Pydantic at Boundaries:** All data entering or exiting the backend via HTTP is parsed and validated by Pydantic models. Internal dictionaries or raw JSON are prohibited at API boundaries.
- **Strict TypeScript:** Frontend code enforces strict compiler flags (`noImplicitAny`, `strict: true`). Unvalidated API payloads are handled exclusively at the `services/api.ts` client boundary.

### Claim pipeline ownership (CQ-01)

Claim artifacts follow a one-way service dependency. `claim_pipeline.py` coordinates deterministic issuance in `claims.py`, then calls the independent checks in `claim_validator.py`; only after validation does it promote claims and receipts in `claim_registry.py` for API lookup.

```text
claim_pipeline ──► claims (issuer)
       │                │
       ├──────────────► claim_validator (independent verifier)
       │
       └──────────────► claim_registry ◄──── claims / claim_validator
                             ▲
                    API claim lookups

claims ──► claim_resources, abstention
claim_validator ──► claim_resources, abstention
```

- `claims.py` creates claim and receipt artifacts from optimizer results. It does not import or call the validator.
- `claim_validator.py` does not import issuer-private helpers. It independently reconstructs expected metric values, receipt inputs, policy references, and provenance/source checks before returning output.
- `claim_registry.py` owns deterministic IDs and bounded process-local lookup state. It provides no numerical calculation or validation logic; validated entries can be promoted only when the returned claim matches the exact canonical claim previously issued.
- `claim_resources.py` provides read-only access to versioned JSON resources. `abstention.py` owns the deterministic abstention context and rules used by issuance, validation, orchestration, and replay.
- Shared code is limited to neutral resource/configuration access, registry identity/storage, and deterministic abstention. The validator keeps its own verification calculations to preserve the trust boundary.
- The public plan route remains disconnected from optimizer-backed plan generation. Prompt 11B remains **BLOCKED**; CQ-01 changes only service ownership and orchestration.

---

## 5. Security & Privacy Architecture

In compliance with `AGENTS.md` Section 3 and `IDEATION.md` Section 5:

1. **No Committed Secrets:** Provider credentials (`DATA_GOV_IN_API_KEY`, `OPENAQ_API_KEY`) are read strictly from environment variables via Pydantic Settings. No LLM credential is configured because external model calls are not approved or enabled. Committed `.env` files are blocked by `.gitignore`.
2. **Safe Error Handling:** Centralized exception handlers catch unexpected internal exceptions and return generic, user-friendly responses (`{"error": {"code": "INTERNAL_SERVER_ERROR", "message": "..."}}`). Database details, environment paths, and stack traces are never exposed in API responses.
3. **Structured Log Sanitization:** The logger (`backend/app/core/logging.py`) writes structured log messages while strictly excluding user prompt text, household schedules, personal names, and health vulnerability details.
4. **CORS Allowlist:** Cross-Origin Resource Sharing is restricted to known development origins (`http://localhost:5173`, `http://127.0.0.1:5173`, `http://localhost:3000`). Wildcard origins (`*`) with credentials are prohibited.
5. **Prompt Injection Resistance:** The `ModelGateway` treats external text as untrusted data. Numerical impact claims are minted solely by server-side deterministic Python; the LLM receives only placeholder tokens (`{{claim:claim_id}}`).

---

## 6. Runtime & Development Commands

### Backend Commands (Python 3.12 via `uv`):
- **Activate Virtual Environment:** `.venv\Scripts\activate`
- **Install Development Dependencies:** `uv pip sync backend/requirements-dev.txt`
- **Install Runtime Dependencies (deployment):** `python -m pip install -r backend/requirements.txt`
- **Run Development Server:** `.venv\Scripts\uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000`
- **Run Backend Smoke Tests:** `.venv\Scripts\pytest -v backend/tests/`
- **Run Evidence Registry Tests:** `python scripts/tests/test_registries.py`
- **Inspect Versioned API Contracts:** Run the backend and open `http://127.0.0.1:8000/docs`; see [`backend-api.md`](backend-api.md) for routes, limits, safe failure behavior, and current data gates.

### Frontend Commands (Node.js v24 / `npm`):
- **Install Dependencies:** `cd frontend && npm ci`
- **Run Development Server:** `cd frontend && npm run dev` (Runs on `http://127.0.0.1:5173`)
- **Run TypeScript Type-Check:** `cd frontend && npm run type-check`
- **Run Frontend Contract/Render Tests:** `cd frontend && npm test`
- **Execute Production Build:** `cd frontend && npm run build` (Outputs optimized bundle to `frontend/dist/`)

---

## 7. 24-Hour Timeline Domain & Normalization Engine

In compliance with `AGENTS.md` Section 5.3 and `IDEATION.md` Section 2.4, the timeline domain enforces strict mathematical invariants:

1. **Minute-From-Midnight Arithmetic:** All timestamps are internally converted to integer minutes from local midnight $[0, 1440]$, eliminating ambiguous time strings, DST drift, and timezone confusion.
2. **Contiguity Invariants:**
   - $\text{start}_1 = 0$ (must start at midnight minute 0).
   - $\text{end}_N = 1440$ (must end at midnight minute 1,440).
   - $\forall i \in [1, N-1], \quad \text{start}_{i+1} = \text{end}_i$ (strictly zero gaps and zero overlaps).
   - $\forall i, \quad \text{end}_i > \text{start}_i$ (strictly positive durations).
   - $\sum_{i=1}^N (\text{end}_i - \text{start}_i) = 1440$ minutes (exact 24-hour coverage).
3. **Midnight-Crossing Decomposition:** Any user-defined activity crossing calendar midnight (e.g., night sleep from 22:30 to 06:30) is deterministically decomposed by `split_midnight_interval()` into:
   - Part 1: $[1350, 1440]$ (`sleep_part1`)
   - Part 2: $[0, 390]$ (`sleep_part2`)
   This guarantees that every daily timeline remains self-contained within single calendar boundaries.
4. **Fixed-Commitment Preservation:** In counterfactual optimization, any activity flagged with `is_fixed = True` (e.g. school schedule, mandatory office hours, fixed public transit commute) is verified by `validate_proposed_schedule_preserves_fixed()` to ensure identical start time, end time, and activity category between baseline and proposed timelines.
5. **Privacy Minimization:** Household profiles capture coarse locality IDs (`loc_delhi_central`), dwelling scenarios (`has_indoor_purifier`, combustion flags), and anonymous activity categories. No children's names, exact addresses, or GPS trails are stored.

## 8. Backend API orchestration

`backend/app/api/v1/context.py`, `plans.py`, and `claims.py` expose the guest flow with versioned Pydantic response envelopes. Routes validate HTTP contracts and delegate to `services/orchestration.py`; provider access stays in `AirQualityService`, while AQI, policy, optimizer, exposure, and claim validation stay in their existing services. A plan request never accepts client measurements or calculated claims. With CPCB station access unavailable and the reviewed indoor scenario registry empty, the plan service uses the deterministic abstention engine before calling optimizer/claim issuance. Details, endpoint contracts, and verification limits are in [`backend-api.md`](backend-api.md).

## 9. Frontend guest golden path (Prompt 12)

`frontend/src/App.tsx` coordinates the guest journey while domain calculations stay server-side. `components/air/AirQualityPanel.tsx` displays locality, normalized current observation and forecast with provenance, source, timestamp, spatial/temporal resolution, and explicit partial/stale/unavailable states. It withholds National AQI and GRAP claims because the current API cannot verify them. `components/planner/RoutineEditor.tsx` offers generic editable persona presets, a readable 24-hour timeline, fixed/adjustable controls, and adult confirmation; no raw routine prose is collected or transmitted. The profile is kept in React memory and sent to `/profiles/validate` then `/plans` only after confirmation.

`components/planner/PlanReview.tsx` renders the confirmed baseline, deterministic plan status/abstention, traceable receipt fields, and impact values only via claim IDs retrieved from `/claims/{claim_id}`. `services/api.ts` validates versioned response envelopes, provenance, pollutant/unit consistency, claim metric/unit pairings, timestamps, identifiers, fixture exclusion, and plan status consistency before components consume responses. React text rendering is used for all provider strings; untrusted HTML is never injected. Claim and receipt routes are accessed only for IDs from a validated plan response.

The current backend has no proposed-schedule result from the public route, no indoor-scenario or aggregate coordinator route, no complete National AQI result, and no current GRAP endpoint. The frontend presents these as explicit unavailable capabilities. The 24-hour timeline is therefore a confirmed baseline, not a generated counterfactual schedule. Current plan inputs deterministically abstain; claim UI is implemented for future validated responses but no live numeric claims are available to verify.

Frontend verification uses Node's built-in test runner and Vite SSR module loading: `cd frontend && npm test`. Tests use controlled fixtures for API contract validation, absent readings, stale/error/loading states, abstention, invalid claims, and HTML escaping. `npm run type-check` and `npm run build` cover static types and production bundling. These do not constitute live-provider, browser-device, or manual accessibility verification.

## 12. Prompt 14 browser persistence and offline shell

`frontend/src/services/localData.ts` owns the browser data boundary. IndexedDB database `vayu-local-data` has separate `householdProfiles` and `publicContext` stores. The only household record is a strict allowlisted `HouseholdProfile` envelope with record schema version 1 and adult confirmation. A supported schema-version-0 envelope migrates on read; malformed, extra-field, and future-version records are discarded instead of being interpreted. Saving is explicit after adult confirmation. Raw natural-language text, account identifiers, exact addresses, and action receipts are not stored. Action completion reports remain session-only and carry the `User-reported` label.

The public-context store may contain a shared locality list and individually validated live, non-fixture observation/forecast records. Record metadata retains the local cache timestamp while the normalized provider payload retains original retrieval/observation/forecast timestamps, source identity, resolution and provenance. Reads revalidate records; corrupt entries are deleted. Cached observation/forecast values render only as explicitly stale offline context. Cached values cannot be shared. No plan, abstention, impact claim, receipt or household API response is cached.

`frontend/public/service-worker.js` consumes the build-generated `precache-manifest.json` and filters entries to the same-origin shell paths (`/`, `/index.html`, favicon, manifest, and `/assets/*`). Its fetch handler bypasses `/api` and all unapproved paths; it provides the cached app shell for offline navigation and does no runtime response caching. The web manifest provides install metadata. `OfflineStatus` reports connectivity and the last local air-context update, and offers installation only when the browser exposes its install prompt.

`PrivacyControls` exposes explicit save, JSON export, clear-profile, delete-all, and session-receipt clearing. Delete-all clears and then reads back both IndexedDB stores to verify removal, and clears temporary receipts in React state. Browser storage remains accessible to same-origin script/device users and may be evicted; it is not encrypted or a cloud backup. If storage is unavailable, the no-login session continues and the interface reports the limitation.

The local-data cache accepts only records whose status is `valid` or whose normalized quality label starts with `live provider payload validated;`, and still requires a live, non-archived observation/forecast with a valid versioned response. This explicit allowlist covers the provider's current normalized quality labels without accepting arbitrary degraded/error statuses. A cached value is rendered as stale offline context with original provenance timestamps. The latest regression test covers both the allowlisted provider labels and stale rendering.

Prompt 14 automated checks use controlled fake IndexedDB and service-worker cache/fetch fixtures (`frontend/tests/privacy-offline.test.mjs`). They verify migration/rejection, profile reload, export/deletion, fixture exclusion, stale rendering, cached shell fallback and API bypass. Production type-check and build pass. Real-browser/device verification of IndexedDB edge behavior, service-worker registration/install, offline reload and reconnection is still outstanding. Prompt 11B remains blocked, so offline support does not provide a validated household plan; Prompt 15 was not started.

## 10. Prompt 13 evidence-gated indoor actions, reports, and sharing

`backend/app/services/action_library.py` loads the actual Action Library and source registry, and returns only indoor entries with `source-checked` status, past review dates, and complete non-expired evidence references that are themselves `source-checked`. `GET /api/v1/action-library/indoor` serializes those items through strict Pydantic contracts. It preserves triggers, preconditions, exclusions, safety flags, source metadata, and sets `current_applicability` to `not_assessed`; it does not decide AQI or household suitability.

`frontend/src/components/planner/IndoorActionPanel.tsx` shows those entries and their safety notes. Adults can temporarily record a completion against one of the returned IDs. Those records live only in React memory, are labeled `User-reported`, and are neither backend EvidenceReceipts nor verified environmental/health outcomes. No indoor concentration is calculated: the scenario registry remains unavailable, so the household-adjusted model stays Unvalidated.

`backend/app/services/air_quality_sharing.py` checks the normalized observation against the reviewed `src_open_meteo_data_license` row. Only live, non-fixture context whose provider, source identity, and provenance match Open-Meteo/CAMS modelled current data, with PM2.5 and non-degraded quality, receives a shareability grant. The frontend share text contains coarse locality, PM2.5 with unit, provenance, timestamp, source attribution and licence link; adult attestation and an explicit native-share/copy button are required. No schedule/profile data enters this flow. The public-source attribution terms are recorded in `docs/data-sources.md` and the source registry.

The coordinator service and aggregate contract remain absent. The optimizer remains a domain module without a public plan response that returns alternatives; the API currently abstains before optimizer execution and has no proposed timeline. The optimizer's emission factor map is empty. Therefore the UI shows explicit unavailability for coordinator scenarios, transport alternatives, avoided vehicle-kilometres, and CO₂e. A proposed schedule requires a **Prompt 11 backend follow-up** to define and return validated optimizer alternatives; this dependency must be resolved before the complete planning flow is claimed.

Prompt 13 verification: `backend/tests/test_action_library.py` covers registry filtering, evidence resolution, malformed data, route serialization, and shareability; API/OpenAPI coverage is in `backend/tests/test_api_orchestration.py`. Frontend contract/render tests cover action catalog validation, untrusted URLs, user-reported status, no indoor numeric output, share gating, and exclusion of profile data. The browser-only report state is intentionally not stored until the later privacy/persistence phase.

## 11. Prompt 11B proposed-schedule contract and fail-closed result

`POST /api/v1/plans` adds a versioned `schedule` result while retaining the `1.0` request and response envelope. The nested contract returns the user-confirmed baseline, an optional proposed timeline, a precise activity diff, feasibility/validation state, reason codes, constraint references, and the existing provider `PlanDataContext` as provenance. The current orchestration always preserves the baseline and sets `proposed` to null because its live forecast does not provide a complete, uncertainty-supported set of concentrations across indoor, outdoor, and commute environments. The reviewed indoor registry is empty, current National AQI/policy applicability is not available, and the current frontend submits an empty move-option list. It must not call the optimizer or issue impact claims in that state.

The strict response schema prevents an unvalidated proposal from appearing, cross-checks activity diffs against both complete timeline schemas, and disallows changes to fixed activities, durations, categories, environments, or adult-confirmed feasible windows. The claim validator independently rechecks those feasibility rules plus fixed commitments and policy constraints. The existing optimizer and claim/receipt validation services remain reusable, but the route is not yet connected to them: there is no defensible production `PlanningData` builder. Consequently Prompt 11B is blocked at the data dependency, not complete merely because the response contract exists. The current frontend safely ignores this additive response field and continues to show the baseline/abstention; it does not render the new contract.


## 13. Prompt 15 historical replay

`backend/app/integrations/archive.py` implements a read-only archive-backed `BaseAirQualityProvider` over the fixed Open-Meteo probe capture. Archive size is bounded, duplicate JSON keys are rejected, metadata and station mapping are checked, and no caller-controlled archive path is accepted over HTTP. The adapter invokes `OpenMeteoAirQualityAdapter.parse_forecast_response`, then preserves original retrieval time, model/source identity, unit, temporal resolution, spatial resolution, and archived/non-live status. `POST /api/v1/replay` uses versioned Pydantic contracts and returns an explicit historical label and deterministic abstention. OpenAPI schema generation includes the route and `HistoricalReplayRequest`.

The endpoint checks that the selected date has the expected 24 aligned hourly intervals; absent or misaligned intervals are not synthesized. The existing archive provides forecast-grid data, not observations from its locality-mapped station. A full day of this outdoor forecast still does not supply the 24-hour household environment profiles, reviewed indoor assumptions, uncertainty ranges, household timeline constraints, National AQI completeness, or policy inputs required for a validated plan. Consequently AQI and policy are unavailable and exposure, optimizer, claims, and independent plan validation are not run. The response schema rejects any claims, receipts, or successful-plan status. This is a historical forecast demonstration only, not an actual validated historical calculation.

## 14. Prompt 16B & 16C release-candidate verification

Prompt 16C achieved **PASS** for remediation and verification scope, while overall release readiness remains **CONDITIONAL PASS** (not an approval for unblocked production release):
- `npm audit` returned **0 vulnerabilities** (`vite@7.3.8`, `esbuild@0.28.2`).
- Python `pip-audit` returned **0 vulnerabilities**.
- Registry test harness passed 3/3 (`-W error`).
- Backend regression suite passed **229/229** outside the Windows sandbox.
- Production preview PWA verification passed **35/35** checks in Chromium and Chrome.
- WCAG 2.1 A/AA automated accessibility checks passed with 0 violations.
- Prompt 11B remains **BLOCKED**; the proposed schedule orchestration path cannot be safely invoked without verified indoor factors, live station observations, and adult move-option inputs.

## 15. Prompt 17A Scope Freeze (2026-11-29)

On 2026-11-29 (submission deadline day), the truthful project scope was frozen per DEC-052. VAYU's public submission is governed by honest architecture:
- Implemented baseline routine confirmation and deterministic fail-closed abstention (`proposed: null`).
- Open-Meteo modelled and forecast context with explicit provenance and ~45 km grid-scale disclosure.
- Source-checked Action Library entries with unassessed applicability (`not_assessed`) and session-only `User-reported` action logging.
- Read-only historical replay forecast demonstration with explicit abstention.
- No runtime LLM inference is active. Antigravity was used solely as a development-time tool.
- All submission actions (Git init, deployment, video, social posting) require explicit owner authorization.

