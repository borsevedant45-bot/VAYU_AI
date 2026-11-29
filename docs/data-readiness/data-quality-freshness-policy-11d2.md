# Data Quality, Freshness & Coverage Policy — Prompt 11D.2

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Date:** 2026-11-27 (IST)  
**Phase:** 11D.2 — Architecture and Readiness Decisions  
**Status:** PROPOSED — NOT IMPLEMENTED  
**Scope:** Logical policy for quality dimensions, freshness, coverage, fail-closed behaviour and per-use eligibility. No production code, registry or configuration was changed.

**Status vocabulary:** `PASS`, `CONDITIONAL`, `BLOCKED`, `UNAVAILABLE`, `UNKNOWN`, `PROPOSED`. `EXPLORATORY_ONLY` is a 11D.1 classification, not a 11D.2 status.

---

## 1. Quality Dimensions

### 1.1 The 13 Dimensions

| # | Dimension | Definition | Type | Current enforcement |
|---|-----------|------------|------|---------------------|
| 1 | Schema validity | Payload matches the expected structure; no duplicate JSON keys | Hard | Adapters reject malformed payloads and duplicate keys |
| 2 | Pollutant identity | Pollutant is a recognised `PollutantType` | Hard | Schema enum and adapter key mapping |
| 3 | Unit validity | Unit matches the canonical unit for the pollutant | Hard | `PollutantReading` validator; CO must be `mg/m³`, others `µg/m³` |
| 4 | Numeric validity | Value is finite, non-negative and within the pollutant range | Hard | `POLLUTANT_VALIDATION_RANGES` |
| 5 | Timestamp validity | Timestamp is ISO 8601, timezone-aware and parseable | Hard | `NormalizedObservation` / `NormalizedForecast` validators |
| 6 | Duplicate handling | No duplicate station/pollutant/timestamp records | Hard | Fixture loader rejects duplicates; forecast timestamps must be unique |
| 7 | Temporal coverage | Present/expected interval ratio and explicit missing counts | Hard for calculation; soft for display | Partial — coverage exists in replay; not yet a canonical series field |
| 8 | Staleness / freshness | Age relative to the applicable reference time | Hard per use case | Modelled current 3-hour adapter gate; no station or policy freshness gate |
| 9 | Spatial suitability | Native spatial unit and resolution are appropriate for the use | Hard per use case | Grid resolution disclosed; no canonical suitability gate |
| 10 | Source reliability | Review status of the source | Hard per use case | Registry `source_checked`; no `expert_reviewed` reviewer recorded |
| 11 | Licence / use eligibility | Whether the licence and service terms permit the use | Hard | Source-gated Air Card; no general eligibility service |
| 12 | Provenance completeness | Required origin, context, source, interval and verification fields are present | Hard | Partial — provenance is a single enum in current schemas |
| 13 | Model cadence certainty | Native cadence is verified, unresolved, conflicted or unknown | Hard for validated calculation | No explicit field; conflict documented |

### 1.2 Pollutant Validation Ranges

These are implemented plausibility bounds, not health thresholds.

| Pollutant | Minimum | Maximum | Canonical unit |
|-----------|---------|---------|----------------|
| PM2.5 | `0.0` | `1500.0` | `µg/m³` |
| PM10 | `0.0` | `3000.0` | `µg/m³` |
| NO2 | `0.0` | `1000.0` | `µg/m³` |
| SO2 | `0.0` | `1000.0` | `µg/m³` |
| CO | `0.0` | `100.0` | `mg/m³` |
| O3 | `0.0` | `1000.0` | `µg/m³` |
| NH3 | `0.0` | `1000.0` | `µg/m³` |
| Pb | `0.0` | `100.0` | `µg/m³` |

**Rule:** A value inside these bounds is not automatically accurate. Range validation rejects spikes and corrupt bytes; it does not validate calibration or station siting.

### 1.3 Hard and Soft Failures

| Failure | Effect |
|---------|--------|
| Schema, pollutant, unit, numeric, timestamp or duplicate failure | Reject the record or series; do not coerce |
| Provenance incomplete | Reject from calculation; may remain visible as unavailable |
| Licence blocked or unresolved for the requested use | Do not display, share, calculate or redistribute |
| Coverage below a calculation requirement | Abstain; do not fill gaps |
| Staleness beyond the applicable limit | Abstain or label stale; never present as fresh |
| Cadence unresolved for validated use | Exploratory/display only; not validated calculation |

---

## 2. Freshness Policy

### 2.1 Time Concepts

| Concept | Definition | Source |
|---------|------------|--------|
| Valid time | The interval the value represents | Provider payload |
| Provider issue/run time | When a forecast/model was generated | Provider metadata, if present |
| Retrieval time | When VAYU fetched the payload | Adapter clock |
| Cache write time | When the entry was stored | `CacheEntry` |
| Last successful refresh | Most recent successful fetch | Cache metadata |
| Archive capture time | When the replay fixture was captured | Fixture metadata |

### 2.2 Freshness by Source Type

| Source type | Valid-time reference | Implemented maximum age | Implemented cache TTL | Status |
|-------------|----------------------|--------------------------|------------------------|--------|
| Station observation | Observation timestamp | `3 h` — proposed DEC-013 threshold; not exercised because live station data is unavailable | No station cache | BLOCKED for live data |
| Modelled current (Open-Meteo) | `normalized_timestamp_utc` | `10,800 s` (`3 h`) in `OpenMeteoAirQualityAdapter.MAX_CURRENT_AGE_SECONDS` | `max(1, min(1800, 10800 - age))` seconds | CONDITIONAL |
| Forecast (Open-Meteo) | First future interval | Future intervals only; no future intervals → `STALE_OBSERVATION` | `min(3600, seconds until first interval)` | CONDITIONAL |
| Archived CPCB fixture | Observation timestamp | Not applicable — historical | Not cached as live | CONDITIONAL — display only |
| Replay archive | Archive capture time | Not applicable — historical | Not cached as live | CONDITIONAL — replay only |
| Policy / GRAP order | Order publish date | No approved maximum age | No policy cache implemented | CONDITIONAL — manual verification |
| Static method / advisory | Publication date | Not applicable | Not cached as live data | CONDITIONAL |

**Important:** The `3 h` station threshold is a proposed DEC-013 value, not an approved or exercised live-station gate. The `3 h` modelled-current limit is an implemented adapter constant. These are different controls.

**No invented thresholds:** There is no implemented 10-minute station TTL, no 24-hour policy cache TTL, and no 5-minute retrieval-freshness gate. Those values must not be presented as current behaviour.

### 2.3 Freshness States

| State | Meaning |
|-------|---------|
| `fresh` | Within the applicable maximum age and not expired in cache |
| `stale` | Older than the applicable maximum age, or cached beyond the intended freshness window |
| `future_forecast` | Valid time is in the future relative to retrieval |
| `historical` | Valid time is in the past and the record is archive/replay context |
| `unknown` | The reference time or threshold is unavailable |

A stale record must be labelled stale. It must not be relabelled fresh because it was just read from cache.

### 2.4 Cache Invariants

1. `SafeAirQualityCache.get()` evicts expired entries; expired data is not returned.
2. `CacheEntry` preserves `source_timestamp`, `retrieval_timestamp`, provider, spatial resolution and provenance separately.
3. Cache keys are provenance-specific: `obs:modelled:{locality_id}` and `forecast:{locality_id}:{hours}`.
4. Station observations are checked before the modelled cache, so cached model output cannot mask a newly available station observation.
5. Archived fixtures are not written into the live cache.
6. Forecast cache TTL ends when the first cached interval becomes historical.
7. No plan, abstention, claim or receipt is cached.
8. A cache hit does not convert a model-derived value into an observation.

---

## 3. Coverage and Gaps

### 3.1 Required Coverage Metadata

Every `EnvironmentalSeries` reports:

| Field | Definition |
|-------|------------|
| `expected_intervals.start` | First expected interval start |
| `expected_intervals.end` | Last expected interval start/end, per convention |
| `expected_intervals.interval_count` | Expected count |
| `expected_intervals.interval_minutes` | Interval length |
| `actual_intervals.present` | Valid present intervals |
| `actual_intervals.missing` | Expected but absent |
| `actual_intervals.duplicate` | Duplicate timestamps |
| `actual_intervals.invalid` | Failed validation |
| `actual_intervals.coverage_ratio` | `present / expected` |
| `temporal_coverage.coverage_ratio` | Overall coverage for the requested window |

### 3.2 Gap Classification

| Gap | Detection | Reporting | Handling |
|-----|-----------|-----------|----------|
| Missing interval | Expected timestamp absent | `missing` count | Keep missing; no fill |
| Duplicate interval | Same timestamp twice | `duplicate` count | Reject the series |
| Invalid interval | Unit/range/timestamp failure | `invalid` count | Exclude the interval; report |
| Partial window | `coverage_ratio < 1.0` | Ratio | Ineligible for uses requiring completeness |
| Incompatible averaging | Averaging period differs from use requirement | Metadata | Ineligible; do not relabel |
| Mixed provenance | Observed and forecast in one series | Series validation | Split into separate series |
| Mixed source | More than one `source_id` | Series validation | Split; no silent fallback |

### 3.3 Gap Rules

1. Missing data remains missing.
2. No interpolation, extrapolation, zero-fill or nearest-neighbour substitution.
3. No deletion of inconvenient intervals to raise coverage.
4. No replacement of a failed interval with a different provider without creating a new series and provenance record.
5. Coverage is computed against the requested window, not against the intervals the provider happened to return.
6. A complete array is not proof of completeness if timestamps are duplicated, irregular or mislabeled.

### 3.4 Use-Specific Coverage Requirements

| Use | Requirement | Status |
|-----|-------------|--------|
| City-scale modelled display | Coverage threshold not approved; 0.9 is only a proposal | CONDITIONAL |
| Exploratory forecast window | Complete future intervals for the displayed window; no extrapolation | CONDITIONAL |
| Validated trip comparison | 100% of the trip window; station-grade data; verified cadence | BLOCKED |
| Full-day household exposure | Exactly 1,440 minutes; complete environment-specific profiles | BLOCKED |
| National AQI | At least 16 valid hourly values per pollutant; at least 3 pollutants; at least one of PM2.5/PM10 | BLOCKED — no live data |
| Optimizer input | Complete 1,440-minute `PlanningData` with low/central/high profiles | BLOCKED |
| Historical replay | Archive coverage reported; no gap fill; deterministic abstention | CONDITIONAL |
| CO₂e / emissions | Route/vehicle activity and registered emission factors | BLOCKED |

**National AQI clarification:** The implementation requires at least three valid sub-indices and **at least one** of PM2.5 or PM10. It does **not** require both PM2.5 and PM10. The earlier “both required” claim was incorrect.

---

## 4. Use-Case Eligibility Matrix

The matrix records current status, not an aspiration. A missing prerequisite produces `BLOCKED` or `UNAVAILABLE`, not `PASS`.

| Use case | Required data | Required quality | Required licence | Current evidence | Status |
|----------|---------------|------------------|------------------|------------------|--------|
| Display modelled city-scale context | Open-Meteo current/forecast, coarse locality | Schema/unit/timestamp valid; ~45 km disclosure; cadence unresolved acceptable with label | Non-commercial API conditional | Live probe 200; current `163.0`; forecast `154.1` | CONDITIONAL |
| Exploratory forecast time-window | Open-Meteo hourly forecast for the window | Complete displayed future intervals; label `EXPLORATORY_MODELLED_SCENARIO`; no station claim | Conditional | 72 intervals captured | CONDITIONAL |
| Historical replay | Open-Meteo archive fixture | Archive metadata, coverage, replay label | Conditional | Fixture captured; 71.0 at 09:00 | CONDITIONAL |
| Validated trip comparison | Station-grade observations, route/vehicle evidence, verified cadence | 100% trip coverage; verified cadence; station spatial suitability | Allowed for calculation | None | BLOCKED |
| Full-day household exposure | Station data + indoor factors + commute + AQI + policy + move options | Complete 1,440 minutes; reviewed factors; uncertainty ranges | Allowed for calculation | Indoor registry empty; move options empty | BLOCKED |
| National AQI | Multi-pollutant station series | ≥16 valid hours per pollutant; ≥3 pollutants; ≥1 PM | Allowed | No live station series | BLOCKED |
| Optimizer environmental inputs | Complete `PlanningData` | Fresh, valid, live, one source, 60-minute slots, complete support | Allowed | Public route does not build it | BLOCKED |
| CO₂e / emissions | Vehicle-km and registered factors | Reviewed factors; route evidence | Allowed | `emission_factors={}` | BLOCKED |
| Indoor concentration scenario | Reviewed indoor factor set and household inputs | Source-checked/expert-reviewed; measurement validation | Allowed | Registry `unavailable` | UNAVAILABLE |
| Manual current GRAP verification | Latest official CAQM order | Date, document ID, stage content verified by a human | Public order | 94 orders; latest 2026-11-17 | CONDITIONAL |
| Automated current GRAP stage | Documented current-stage API | Stable schema, effective period, jurisdiction | Public order | No current-stage API | BLOCKED |
| Air Card sharing | Live Open-Meteo PM2.5, non-fixture | Quality-valid; approved licence row; adult attestation | Conditional | Implemented gate | CONDITIONAL |

**Level 1 note:** Constraint-only feasibility scheduling is outside 11D.2's environmental-data scope. Its 11D.1 status remains `IMPLEMENTABLE_AFTER_INPUT_UI`; it is not implemented.

---

## 5. Threshold Register

No threshold below is approved merely because it appears in code. `IMPLEMENTED` means the current code uses it; `PROPOSED` means owner/engineering approval is outstanding; `LOCKED` means a project invariant fixes it.

| Threshold | Current value | State | Evidence / decision needed |
|-----------|---------------|-------|----------------------------|
| Maximum station distance | `10 km` | PROPOSED | DEC-013; owner sign-off not recorded |
| Maximum station observation age | `3 h` | PROPOSED | DEC-013; not exercised against live station data |
| Modelled current maximum age | `10,800 s` | IMPLEMENTED | `open_meteo.py`; owner confirmation not recorded |
| Modelled current cache TTL | `max(1, min(1800, 10800 - age))` | IMPLEMENTED | `service.py` |
| Forecast cache TTL | `min(3600, until first interval)` | IMPLEMENTED | `service.py` |
| Calculation timeline | `1,440 minutes` | LOCKED | AGENTS.md §5.3 / timeline invariant |
| Minimum AQI hourly values | `16` per pollutant | IMPLEMENTED | `aqi.py`; CPCB method |
| Minimum AQI pollutants | `3` sub-indices | IMPLEMENTED | `aqi.py` |
| Required PM for AQI | At least one of PM2.5/PM10 | IMPLEMENTED | `aqi.py`; earlier “both” claim corrected |
| Minimum display coverage | `0.9` | PROPOSED | Not approved; do not present as current |
| Minimum calculation coverage | `1.0` for the required window | LOCKED | AGENTS.md §5.3 |
| Minimum source reliability for calculation | `source_checked` | PROPOSED | No expert reviewer recorded |
| Minimum licence status for display | `conditional` | PROPOSED | Licence review |
| Minimum licence status for calculation | `allowed` | PROPOSED | Licence review |
| Cadence certainty for validated calculation | `verified` | PROPOSED | Cadence conflict unresolved |
| Policy/order maximum age | No value | UNKNOWN | No approved threshold; manual verification required |
| Station cache TTL | No station cache | N/A | No live station data |
| Policy cache TTL | No policy cache | N/A | Do not invent 24 hours |

---

## 6. Fail-Closed Rules

### 6.1 Adapter Level

| Condition | Response |
|-----------|----------|
| HTTP 401/403 | `AUTH_REQUIRED`; no retry without corrected credentials |
| HTTP 429 | `RATE_LIMITED`; bounded retry only |
| HTTP 404 | `STATION_NOT_FOUND` |
| HTTP 410 | `PROVIDER_ERROR` (retired endpoint) |
| HTTP 5xx | Bounded retry, then `PROVIDER_ERROR` |
| Timeout | `TIMEOUT`; bounded retry |
| Network/TLS failure | `NETWORK_ERROR`; do not bypass certificate validation |
| Malformed JSON / duplicate key | `MALFORMED_PAYLOAD`; no partial parse |
| Invalid unit/range/timestamp | `MALFORMED_PAYLOAD` |
| Current older than 3 hours | `STALE_OBSERVATION` |
| No future forecast intervals | `STALE_OBSERVATION` |
| Key present but schema unverified | `SCHEMA_UNAVAILABLE` |
| Licence unresolved for requested use | `LICENCE_BLOCKED` |
| Coverage below requirement | `COVERAGE_INSUFFICIENT` |
| Cadence unresolved for validated use | `CADENCE_UNRESOLVED` |

### 6.2 Service Level

| Condition | Response |
|-----------|----------|
| CPCB live succeeds | Return observed station data with provenance |
| CPCB fails, OpenAQ succeeds | Return OpenAQ observed data with its own provenance |
| Both fail, fixture explicitly permitted | Return archived fixture, labelled non-live |
| Both fail, modelled fallback permitted | Return Open-Meteo model-derived data, labelled `Modelled` |
| All fail | Deterministic abstention with typed reasons |
| Cached modelled data stale | Evict; refetch or abstain |
| Cache hit from a different source | Reject; cache key and provenance must match |

### 6.3 Downstream Level

| Service | Fail condition | Response |
|---------|----------------|----------|
| Exposure engine | Incomplete coverage, invalid unit, gap/overlap, incompatible provenance | `UNAVAILABLE` / `NON_COMPUTABLE` with reasons |
| AQI service | <3 pollutants, <16 valid hours, no PM, open-ended Severe | `PARTIAL` / `UNAVAILABLE` with reasons |
| Policy service | GRAP row unverified, date/jurisdiction/entity/activity mismatch | Skip; do not infer a stage |
| Optimizer | Any gate fails: data, AQI, policy, indoor, action, budget, feasibility | `UNAVAILABLE` / `NO_FEASIBLE_ALTERNATIVE` |
| Claim validator | Any check fails | Reject; template fallback |
| Replay | Missing archive intervals or household inputs | Deterministic abstention |
| Air Card | Non-live, fixture, non-Open-Meteo, missing PM2.5, unapproved licence, no adult attestation | Do not share |

### 6.4 Known Code-Level Discrepancy

`backend/app/services/orchestration.py` compares `forecast.data_quality_status` to `"valid"`. The live Open-Meteo forecast sets `"live provider payload validated; model forecast"`. The plan path can therefore classify a live forecast as invalid. The plan still abstains for other reasons, so this is currently masked. It is recorded as D-026 and must be fixed in an implementation phase, not in this documentation phase.

---

## 7. Verification and Limitations

| Check | Result |
|-------|--------|
| All 13 dimensions defined | Yes |
| Freshness values traced to code | Yes |
| No invented station/policy TTL | Yes |
| National AQI PM rule corrected | Yes — at least one of PM2.5/PM10 |
| Coverage rules preserve missing data | Yes |
| Blocked uses marked BLOCKED/UNAVAILABLE | Yes |
| Threshold approval state explicit | Yes |
| Production code changed | No |
| Registries or configuration changed | No |
| Live probe run for this document | No |

**Limitations:** The policy is not implemented. The current code has partial quality enforcement, no canonical series coverage object, no station freshness gate, no policy freshness gate and no per-use eligibility service. Until DEC-045 to DEC-051 are approved and implemented, current code behaviour remains authoritative.

---

**END OF POLICY SPECIFICATION**  
*All thresholds marked PROPOSED require explicit approval before implementation. No production code, registry or configuration was changed.*
