# Environmental Data Architecture — Prompt 11D.2

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Date:** 2026-11-27 (IST)  
**Phase:** 11D.2 — Architecture and Readiness Decisions  
**Document status:** PASS — architecture specification complete  
**Capability status:** Validated household planning remains BLOCKED. See §7.  
**Scope:** Logical architecture and contracts only. No production code, schema, adapter, registry, configuration, dependency or test was changed.

**Evidence precedence:** (1) current executable code and structured artefacts; (2) 11C JSON probe artefacts; (3) 11C data-readiness reports; (4) governance records; (5) `IDEATION.md`, subject to 11C/11D.1 corrections.

---

## 1. Purpose and Boundaries

This document defines how environmental data should move from external providers into VAYU's deterministic planning pipeline without losing provenance, spatial meaning, temporal meaning, licence status or quality status.

It does **not**:

- implement the canonical model;
- connect the optimizer to the public plan route;
- convert modelled Open-Meteo output into station observations;
- create indoor factors, National AQI, GRAP automation or emission factors;
- change any readiness classification from 11C or 11D.1.

The current provider-specific schemas remain authoritative until DEC-045 is approved and implemented.

---

## 2. Verified Evidence Baseline

These facts are taken from the current code and captured artefacts. They constrain the architecture.

| Area | Verified fact | Evidence |
|------|---------------|----------|
| Open-Meteo current | PM2.5 `163.0 µg/m³` at `2026-11-26T07:30+05:30`; retrieval `2026-11-26T02:18:10.193354+00:00`; interval `3600s`; 18 minutes old | `provider-probe-results.json` |
| Open-Meteo forecast | PM2.5 `154.1 µg/m³` at `2026-11-26T08:00+05:30`; 72 hourly intervals from `2026-11-25T00:00` to `2026-11-27T23:00` IST | `provider-probe-results.json` |
| Open-Meteo history | 576 non-null PM2.5/PM10 values for `2026-11-01`–`2026-11-24` | `provider-probe-results.json` |
| Spatial resolution | Five Delhi localities returned **two unique PM2.5 series**; central/east/west/north share fingerprint `9d1d1e91a131deed`; south is `b227730344005487`; CAMS Global is approximately 45 km | `open-meteo-spatial-grid.json`; 11C reports |
| Cadence | Provider documents 3-hourly native output but the API returns hourly values; native cadence is unresolved | `source-and-licence-register.md`; 11C reports |
| Open-Meteo licence | Data CC BY 4.0; free API non-commercial; commercial/self-hosted terms unresolved | `source_registry.json`; `provider-probe-results.json` |
| CPCB live | CCR portal shell HTTP 200; internal query HTTP 401; no authenticated station observation captured | `provider-probe-results.json` |
| data.gov.in | Keyless request HTTP 400; no authenticated schema captured | `provider-probe-results.json` |
| OpenAQ | v3 HTTP 401; v2 HTTP 410 (retired) | `provider-probe-results.json` |
| CPCB fixture | Three station snapshots at `2026-11-23T16:00+05:30`; Anand Vihar PM2.5 `242.0`, Mandir Marg `184.0`, R K Puram `196.0`; fixture created `2026-11-24T03:00:00Z` | `cpcb_delhi_station_fixture.json` |
| CAQM orders | 94 orders returned; latest `2026-11-17` keeps Stage I + Stage II and revokes Stage III; API undocumented | `caqm-grap-verification.json` |
| Policy registry | 8 entries; 5 GRAP rows `unverified` and skipped by `policy.py`; 3 NCDC rows `official_source_checked` | `policy_registry.json`; `policy.py` |
| Action Library | 22 actions; 7 indoor; all `source-checked`; `current_applicability` set to `not_assessed` at API serialization | `action_library.json`; `action_library.py` |
| Indoor scenarios | Registry version `2.0.0`; `status=unavailable`; `scenarios={}` | `indoor_scenario_registry.json` |
| Household inputs | Frontend sends `move_options: []` and `household_budget_inr: 0` | `frontend/src/types/golden_path.ts:150-151` |
| Backend cache | Only modelled context cached; `MAX_CURRENT_AGE_SECONDS=10800`; current TTL `min(1800, remaining age)`; forecast TTL `min(3600, until first interval)`; no station or policy cache | `open_meteo.py`; `service.py`; `cache.py` |
| Service worker | Shell-only allowlist; `/api` bypassed; `ignoreVary` for shell | `service-worker.js`; DEC-041 |
| IndexedDB | `householdProfiles` and `publicContext`; observation/forecast only if live, non-fixture and quality-valid; no plan/claim cache | `localData.ts` |
| Optimizer inputs | Requires complete 24-hour environment-specific low/central/high profiles, fresh/valid/live data and one source identity; public route does not supply them | `optimizer.py`; `orchestration.py` |

---

## 3. Current Architecture (Implemented)

### 3.1 Components

```mermaid
flowchart TD
    subgraph External["External providers and authorities"]
        OM["Open-Meteo Air Quality API<br/>CAMS Global, ~45 km"]
        CPCB["CPCB CCR portal<br/>internal query 401"]
        DGI["data.gov.in CAAQMS<br/>keyless 400"]
        OAQ["OpenAQ v3<br/>401"]
        CAQM["CAQM order list<br/>undocumented API"]
        DPCC["DPCC portal<br/>shell only"]
    end

    subgraph Adapters["Provider adapters"]
        OMA["OpenMeteoAirQualityAdapter<br/>live current + forecast"]
        CPCBA["CpcbAirQualityAdapter<br/>fixture only; live blocked"]
        OAQA["OpenAqAirQualityAdapter<br/>unavailable"]
        ARCH["ArchivedAirQualityProvider<br/>replay fixture"]
    end

    subgraph Service["Normalization and service layer"]
        AQS["AirQualityService<br/>DEC-010 hierarchy"]
        CACHE["SafeAirQualityCache<br/>modelled context only"]
        NORM["Open-Meteo normalizer<br/>timestamp/unit/range checks"]
    end

    subgraph Domain["Deterministic domain"]
        AQI["AQI service<br/>CPCB method"]
        POLICY["Policy service<br/>verified rows only"]
        EXP["Exposure engine<br/>concentration-time proxy"]
        OPT["Optimizer<br/>PlanningData gates"]
        CLAIM["Claims and validator"]
    end

    subgraph Boundary["API and client"]
        API["Versioned FastAPI routes"]
        SW["Service worker<br/>shell cache only"]
        IDB["IndexedDB<br/>public context + profile"]
        UI["React PWA"]
    end

    External --> Adapters
    Adapters --> Service
    Service --> Domain
    Domain --> Boundary
    Service --> Boundary
    Boundary --> SW
    Boundary --> IDB
    Boundary --> UI
```

### 3.2 Implemented Responsibilities

| Component | File | Implemented behaviour | Architecture limitation |
|-----------|------|-----------------------|-------------------------|
| `OpenMeteoAirQualityAdapter` | `backend/app/integrations/open_meteo.py` | Fetches current (provenance `MODELLED`) and hourly forecast (`FORECAST`); validates units, ranges, timestamps and duplicate JSON keys; converts CO µg/m³ to mg/m³; rejects current data older than 3 hours | Model output is not a station observation; native cadence unresolved; no station mapping |
| `CpcbAirQualityAdapter` | `backend/app/integrations/cpcb.py` | Loads the archived fixture with `is_live=False` and `is_archived_fixture=True`; live data.gov.in path returns `AUTH_REQUIRED` or `PROVIDER_ERROR` | No authenticated live schema; fixture has only three snapshots |
| `OpenAqAirQualityAdapter` | `backend/app/integrations/openaq.py` | Returns an explicit auth/provider failure; no live query | No station/sensor mapping; no measurement payload |
| `AirQualityService` | `backend/app/integrations/service.py` | CPCB → OpenAQ → permitted fixture → Open-Meteo modelled fallback; caches modelled context only | Station precedence cannot succeed without live station access; no policy cache |
| `SafeAirQualityCache` | `backend/app/integrations/cache.py` | Bounded TTL cache; preserves provider, timestamps, spatial resolution and provenance; evicts stale entries | Cache entry is not a full canonical quality/eligibility record |
| `AQI service` | `backend/app/services/aqi.py` | CPCB method; 24-hour/8-hour averages; minimum 16 valid hourly values; minimum 3 pollutants; at least one of PM2.5/PM10 | No live multi-pollutant station series; no National AQI output |
| `Policy service` | `backend/app/services/policy.py` | Applies only source-checked, in-date, jurisdiction/entity/activity-matching rows; skips unverified GRAP rows | No verified current GRAP stage |
| `Exposure engine` | `backend/app/services/exposure.py` | Pure concentration-time proxy; exact 24-hour coverage; trip and full-day results separate; no gap filling | Indoor/commute concentrations unavailable |
| `Optimizer` | `backend/app/services/optimizer.py` | Deterministic equal-duration swap search; fixed commitments preserved; freshness/quality/AQI/policy gates | Public route does not supply complete `PlanningData` |
| `Claims and validator` | `backend/app/services/claims.py`; `validator.py` | Server-minted claims; independent recheck; template fallback | No validated plan path is connected |
| `ArchivedAirQualityProvider` | `backend/app/integrations/archive.py` | Reuses the Open-Meteo normalizer; labels replay; deterministic abstention | Replay is a forecast demonstration, not a validated calculation |
| Service worker | `frontend/public/service-worker.js` | Precaches allowlisted shell assets; bypasses `/api`; ignores `Vary` for shell | No plan/claim caching |
| IndexedDB | `frontend/src/services/localData.ts` | Stores adult-confirmed profiles and public context; caches live, non-fixture, quality-valid air context | No validated plan or claim persistence |

### 3.3 Trust Boundaries

| Boundary | Enforcement | Invariant |
|----------|-------------|-----------|
| Provider → adapter | Schema, unit, range, timestamp and duplicate-key validation | Malformed or unverified payloads do not enter the service |
| Adapter → service | Typed `ProviderResponse[T]` with explicit success/failure | Provider identity and provenance survive; no raw payload leakage |
| Service → cache | Provenance, timestamps, spatial resolution and TTL required | Stale data is never presented as fresh |
| Service → downstream | `NormalizedObservation` / `NormalizedForecast` with `ProvenanceLabel` | Open-Meteo is never labelled `Observed` |
| Downstream → API | Pydantic schemas with strict validation | No unsupported numerical claim or fabricated plan |
| API → client | Typed client validation and provenance badges | Provenance and limitations remain visible |
| Client cache | Shell-only service worker; quality-gated IndexedDB | `/api` is not intercepted; plans and claims are not cached |

---

## 4. Target Canonical Architecture

The target model is specified in `environmental-data-contract-11d2.md`. Its purpose is to make five distinctions explicit:

1. **Origin** — observed, forecast, model-derived current, user-reported or scenario assumption.
2. **Delivery context** — live, cached, archived fixture, replay or static reference.
3. **Quality** — 13 structured dimensions, not a free-text status.
4. **Spatial meaning** — provider grid cell, monitoring station or coarse locality, with mapping confidence.
5. **Use eligibility** — per use case, not a single “valid” flag.

### 4.1 Canonical Entities

| Entity | Purpose | Current substitute |
|--------|---------|-------------------|
| `EnvironmentalSource` | Provider/product descriptor with licence, terms, resolution and cadence | `source_registry.json` plus adapter constants |
| `EnvironmentalMeasurement` | One pollutant value with valid-time interval, provenance and quality | `PollutantReading` inside `NormalizedObservation` |
| `SpatialReference` | Grid cell, station or locality with mapping confidence | Coordinates and `spatial_resolution_km` fields |
| `TemporalResolutionMetadata` | Returned vs verified native cadence; interpolation approval | No explicit field |
| `EnvironmentalSeries` | Time series with coverage, freshness and lineage | `NormalizedForecast.intervals`; ad hoc `PlanningData` profiles |
| `DataQualityAssessment` | 13-dimension structured quality assessment | Free-text `data_quality_status` |
| `ProvenanceRecord` | Multi-dimensional origin, context, verification, use | Single `ProvenanceLabel` enum |
| `LicenceAndUseRecord` | Data licence separated from API terms | Conflated `licence_terms` |
| `ProviderFailure` | Typed, sanitized failure taxonomy | `ProviderUnavailableReason` enum |
| `EnvironmentalProfileEligibility` | Per-use eligibility with reasons | Embedded optimizer gates |

### 4.2 Required Data Flow

```text
Provider payload
  → adapter validation and typed failure
  → canonical measurement + spatial reference + temporal metadata
  → quality assessment (13 dimensions)
  → provenance record (origin, context, verification, permitted use)
  → series assembly with explicit coverage and freshness
  → per-use eligibility decision
  → only then: display, replay, AQI, exposure, optimizer or sharing
```

A downstream service must never receive a bare numeric value without the associated source, interval, spatial context, quality and provenance.

### 4.3 Fail-Closed Behaviour

| Condition | Required behaviour |
|-----------|--------------------|
| Authentication failure | Return `AUTH_REQUIRED`; do not treat a configured key as success |
| Unverified schema | Return `SCHEMA_UNAVAILABLE`; do not normalize by guesswork |
| Missing intervals | Keep them missing; report coverage; abstain from calculations requiring completeness |
| Duplicate timestamps | Reject the series; do not choose one silently |
| Unit mismatch | Reject or convert only with an approved rule; record lineage |
| Native cadence unresolved | Mark `cadence_certainty=unresolved`; ineligible for validated calculation |
| Grid-only spatial data | Disclose grid resolution; ineligible for station/AQI/validated claims |
| Licence unresolved | Keep `permitted_use_status=unresolved`; do not display or redistribute as permitted |
| Indoor factors unavailable | Abstain; do not infer indoor concentration from outdoor values |
| Current GRAP unverified | Do not infer a stage from AQI or from an old order |

---

## 5. Current Data Flows

### 5.1 Current Observation

```text
GET /api/v1/air-quality/{locality_id}/observation
  → AirQualityService.get_current_observation
      → CPCB live: 401 → typed failure, skip
      → OpenAQ live: 401 → typed failure, skip
      → archived fixture: only if explicitly permitted
      → modelled cache: return if fresh
      → Open-Meteo current: validate, normalize, cache, return
  → response: provenance Modelled, is_live=true (live path)
```

The successful live path is Open-Meteo model-derived current conditions. It is not a station observation.

### 5.2 Current Forecast

```text
GET /api/v1/air-quality/{locality_id}/forecast?hours=24
  → AirQualityService.get_hourly_forecast
      → cache: return if fresh
      → Open-Meteo hourly: validate, normalize, cache, return
  → response: provenance Forecast, is_live=true
```

Forecast cache TTL ends before the first interval becomes historical.

### 5.3 Current Plan Route

```text
POST /api/v1/plans
  → validate locality and 1,440-minute timeline
  → retrieve 24-hour forecast
  → evaluate deterministic abstention gates
  → return baseline-preserving abstention:
       proposed = null
       status = not_generated
       validation_status = not_attempted
       feasibility_status = not_evaluated
```

The optimizer is not called. The frontend sends empty move options and a zero budget. Indoor factors, National AQI and verified current GRAP are unavailable.

### 5.4 Current Replay

```text
POST /api/v1/replay
  → ArchivedAirQualityProvider loads the fixed Open-Meteo fixture
  → reuses the Open-Meteo normalizer
  → labels REPLAY / HISTORICAL DATA
  → deterministic abstention
```

Replay is a historical forecast demonstration. It is not a validated historical calculation.

---

## 6. Current Implementation Gaps

| Gap | Location | Consequence |
|-----|----------|-------------|
| No canonical `EnvironmentalSource` entity | Not implemented | Source identity is split across registry, adapter constants and response fields |
| No canonical `EnvironmentalMeasurement` / `EnvironmentalSeries` | Not implemented | Provider-specific schemas and optimizer `PlanningData` are the only representations |
| Provenance flattened to one enum | `common.py` | Cannot distinguish origin, delivery context, verification and permitted use independently |
| Quality is free text | `air_quality.py` | Cannot enforce per-dimension gates or coverage consistently |
| No native-cadence field | Forecast schemas | Hourly output can be mistaken for verified hourly native cadence |
| No `record_context` / `is_live` distinction in canonical form | Current schemas have `is_live` and fixture flags | Replay, cache and live data are not consistently distinguishable |
| Licence and API terms conflated | `source_registry.json` | Commercial/self-hosting/caching permissions are ambiguous |
| No per-use eligibility object | Optimizer gates | A record can appear “valid” while being unusable for AQI, exposure or optimization |
| Provider failure taxonomy partial | `ProviderUnavailableReason` | No `SCHEMA_UNAVAILABLE`, `LICENCE_BLOCKED`, `CADENCE_UNRESOLVED` or coverage failure |
| Cache stores minimal metadata | `CacheEntry` | No full quality assessment or eligibility record |
| CAQM/DPCC adapters absent | Not implemented | No automated policy ingestion or current-stage determination |
| Indoor registry empty | `indoor_scenario_registry.json` | Indoor and full-day household comparisons unavailable |
| Emission factors empty | `optimizer_config.json` | No CO₂e or avoided-km calculation |
| Frontend household inputs incomplete | `golden_path.ts` | No feasible windows, commute mode, indoor scenario, move options or budget |
| Public plan route does not call optimizer | `orchestration.py` | No proposed schedule or validated claim path |
| Data-quality string mismatch | `orchestration.py` | Live forecast quality string is compared to `"valid"`; the plan path can mark a live forecast invalid. Currently masked by other abstention reasons. Recorded as D-026; not fixed in 11D.2. |

---

## 7. Capability and Readiness Matrix

**Status vocabulary:** `PASS`, `CONDITIONAL`, `BLOCKED`, `UNAVAILABLE`, `UNKNOWN`, `PROPOSED`.

`EXPLORATORY_ONLY` is a 11D.1 classification, not a 11D.2 status. It is preserved in its own column.

| Capability | 11D.1 classification | Logical schema defined? | Evidence ready? | Licence ready? | Technical available? | Current allowed use | Status |
|------------|----------------------|-------------------------|-----------------|----------------|----------------------|---------------------|--------|
| Open-Meteo modelled city-scale display | Not separately classified | Yes — proposed | Yes | Conditional — non-commercial API | Yes | Display with explicit `Modelled` label and ~45 km disclosure; no station claim | CONDITIONAL |
| Open-Meteo forecast exploratory time-window | `EXPLORATORY_ONLY` | Yes — proposed | Yes | Conditional | Yes | Exploratory display only; label `EXPLORATORY_MODELLED_SCENARIO`; no validated claim | CONDITIONAL |
| Open-Meteo historical replay | Not separately classified | Yes — proposed | Yes | Conditional | Yes | Replay display only; label `REPLAY / HISTORICAL DATA`; abstain from calculations | CONDITIONAL |
| CPCB live station observation | Level 2c — BLOCKED | Yes — proposed | No — 401 internal query | Not captured | No | None | BLOCKED |
| data.gov.in CAAQMS live | Level 2c — BLOCKED | Yes — proposed | No — 400 keyless; schema unverified | Not captured | No | None | BLOCKED |
| OpenAQ v3 live | Level 2c — BLOCKED | Yes — proposed | No — 401 | Not verified | No | None | BLOCKED |
| CPCB archived fixture display | Not separately classified | Yes — proposed | Yes — three snapshots | Unresolved | Yes | Archived reference display only; no live/AQI claim | CONDITIONAL |
| National AQI | Level 2c/3 prerequisite — BLOCKED | Yes — proposed | No — no live multi-pollutant series | Not applicable | Engine only | None | BLOCKED |
| CAQM official-order display | Not separately classified | Yes — proposed | Yes — 94 orders | Public orders; API undocumented | Manual only | Display official order text with date; no automated stage | CONDITIONAL |
| Current GRAP-stage determination (manual) | Not separately classified | Yes — proposed | Yes — latest order | Public order | Manual only | Manual verification with date and document reference | CONDITIONAL |
| Automated current GRAP stage | Not separately classified | Yes — proposed | No — no current-stage API | Not captured | No | None | BLOCKED |
| Indoor concentration scenarios | Level 2d/3 prerequisite — BLOCKED | Yes — proposed | No — registry empty | Not applicable | No | None | UNAVAILABLE |
| Trip-level validated comparison | Level 2c/2d — BLOCKED | Yes — proposed | No | Not applicable | Engine only | None | BLOCKED |
| Full-day household exposure | Level 3 — BLOCKED | Yes — proposed | No | Not applicable | Engine only | None | BLOCKED |
| Optimizer environmental inputs | Level 3 prerequisite — BLOCKED | Yes — proposed | No | Not applicable | Optimizer only | None | BLOCKED |
| CO₂e / emissions | Level 2b/3 prerequisite — BLOCKED | Yes — proposed | No — factors empty | Not applicable | Framework only | None | BLOCKED |

**Note:** Level 1 constraint-only feasibility scheduling is outside the environmental-data scope of 11D.2. Its 11D.1 classification remains `IMPLEMENTABLE_AFTER_INPUT_UI`; it is not implemented and is not a validated environmental capability.

**Overall readiness:** `BLOCKED` for validated household planning. `CONDITIONAL` for explicitly labelled modelled display, exploratory forecast and replay. No row is `PASS` for a validated environmental calculation.

---

## 8. Status Semantics

| Status | Meaning |
|--------|---------|
| `PASS` | The specified capability is implemented and independently verified for its stated scope |
| `CONDITIONAL` | Available only with explicit limitations, labels and gates; not a validated claim |
| `BLOCKED` | A required input, access, evidence or decision is missing |
| `UNAVAILABLE` | The capability is deliberately not offered because the evidence does not exist |
| `UNKNOWN` | Evidence is insufficient to classify; must not be treated as permitted |
| `PROPOSED` | A decision or contract is written but not approved or implemented |

**Non-substitution rules:**

- Modelled data does not substitute for observed station data.
- A grid cell does not substitute for a locality measurement.
- An old GRAP order does not substitute for the current stage.
- A configured API key does not substitute for a verified schema.
- A fixture does not substitute for live data.
- `source_checked` does not mean `expert_reviewed` or `measurement_validated`.

---

## 9. Accepted and Proposed Decisions

### 9.1 Accepted

| Decision | Summary |
|----------|---------|
| DEC-010 | Provider hierarchy and provenance labels |
| DEC-011 | ~45 km CAMS grid disclosure; no locality-precision claim |
| DEC-012 | Five Delhi localities mapped to CAAQMS references |
| DEC-013 | Proposed thresholds: 10 km station distance, 3-hour observation age, 24-hour timeline, 16 valid hours |
| DEC-024 | Indoor factors suspended; registry unavailable |
| DEC-031 / DEC-037 | Browser persistence only for adult-confirmed structured profiles |
| DEC-038 / DEC-041 | Shell-only service worker; `/api` bypass; `ignoreVary` for shell |
| DEC-039 | Replay is read-only and abstains from calculations |
| DEC-042 | 16C PASS for remediation; overall release CONDITIONAL; 11B BLOCKED |
| DEC-043 | 11C NO-GO; 11B BLOCKED; no modelled-for-observed substitution |
| DEC-044 | 11D.1: Level 1 after input UI; Level 2a exploratory; 2b/2c/2d/3 BLOCKED |

### 9.2 Proposed — Not Approved

| Decision | Summary | Status |
|----------|---------|--------|
| DEC-045 | Adopt the canonical environmental data model | PROPOSED |
| DEC-046 | Standardize provider mappings as Direct/Normalized/Derived/Unavailable/Unknown | PROPOSED |
| DEC-047 | Adopt quality, freshness and coverage policy | PROPOSED |
| DEC-048 | Separate data licence from API terms; adopt cache boundaries | PROPOSED |
| DEC-049 | Apply eight source-registry URL corrections after review | PROPOSED |
| DEC-050 | Add `ScheduleResultStatus` semantics | PROPOSED |
| DEC-051 | Gate non-validated outputs from claims, receipts, Air Card and offline cache | PROPOSED |

No proposed decision may be described as approved or implemented.

---

## 10. Architecture Specification Verification

| Check | Result |
|-------|--------|
| Current implementation inspected | Yes — adapters, service, cache, AQI, policy, exposure, optimizer, claims, replay, API, frontend cache |
| Evidence values traced to artefacts | Yes — probe JSON, spatial grid, CAQM orders, fixtures, registries |
| Canonical model specified | Yes — 10 entities with field tables and invariants |
| Per-use eligibility separated from validity | Yes |
| Provenance separated from delivery context | Yes |
| Licence separated from API terms | Yes |
| Spatial precision not overstated | Yes — grid cell and 45 km disclosure retained |
| Blocked capabilities marked BLOCKED | Yes — no PASS for validated AQI, exposure, optimization or indoor planning |
| 11D.1 classifications preserved | Yes — `EXPLORATORY_ONLY` and blocked levels unchanged |
| Production code changed | No |
| Registries or configuration changed | No |
| Live provider probes run | No |
| Prompt 11B reopened | No — remains BLOCKED |
| Prompt 11D.3 started | No |
| Prompt 17 started | No |

**Known limitation:** this is a target architecture, not an implemented data-ingestion pipeline. The current code still uses provider-specific schemas and the public plan route still abstains.

---

**END OF ARCHITECTURE SPECIFICATION**  
*No production code, registry, configuration or dependency was changed. Capability readiness remains BLOCKED for validated household planning.*
