# Provider Adapter Mapping — Prompt 11D.2

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Date:** 2026-11-27 (IST)  
**Phase:** 11D.2 — Architecture and Readiness Decisions  
**Status:** PROPOSED — NOT IMPLEMENTED  
**Scope:** Field-level mapping from observed provider payloads to the canonical contracts in `environmental-data-contract-11d2.md`. No production adapter was changed.

---

## 1. Mapping Vocabulary

| Classification | Meaning |
|----------------|---------|
| **Direct** | Provider field exists with the required semantics; no transformation beyond validation |
| **Normalized** | Provider-specific representation must be converted to a canonical representation |
| **Derived** | Computed from provider fields, request context or an approved rule |
| **Unavailable** | Provider does not supply the field, or access is blocked |
| **Unknown** | Not observed in a verified payload; must not be assumed |

**Rule:** A field is not `Direct` merely because a similarly named key exists. It is `Direct` only when the semantics, unit and timestamp convention are verified.

---

## 2. Open-Meteo Air Quality API

**Endpoint family:** `https://air-quality-api.open-meteo.com/v1/air-quality`  
**Adapter:** `backend/app/integrations/open_meteo.py` (live, implemented)  
**Evidence:** `provider-probe-results.json` (`open_meteo_forecast`, `open_meteo_current`, `open_meteo_historical`); `open-meteo-spatial-grid.json`.

### 2.1 Current Conditions

Verified example: PM2.5 `163.0` at `2026-11-26T07:30+05:30`, interval `3600s`, retrieval `2026-11-26T02:18:10.193354+00:00`, age 18 minutes.

| Canonical field | Provider path | Classification | Transformation | Notes |
|-----------------|---------------|----------------|----------------|-------|
| `record_id` | — | Derived | `meas_om_{date}_{time}_{pollutant}_{locality}` | Deterministic identifier |
| `pollutant` | `current.pm2_5`, `current.pm10`, `current.co`, `current.no2`, `current.o3`, `current.so2` | Direct | Key → `PollutantType` | Verified keys |
| `value` | `current.<pollutant>` | Direct | Finite numeric validation; range check | No rounding beyond provider precision |
| `canonical_unit` | `current_units.<pollutant>` | Normalized | PM/NO2/O3/SO2 → `µg/m³`; CO → `mg/m³` | CO conversion conditional |
| `original_provider_value` | `current.<pollutant>` | Direct | Retained before conversion | Required for traceability |
| `original_provider_unit` | `current_units.<pollutant>` | Direct | Retained as supplied | Do not overwrite |
| `averaging_period` | `current.interval` | Derived | `3600` seconds → `1h` | The provider current value is hourly-valid |
| `interval_duration_minutes` | `current.interval` | Derived | Seconds ÷ 60 | `3600` → `60` |
| `interval_convention` | — | Derived | `start_labeled` | Provider timestamp marks interval start |
| `interval_start` | `current.time` | Normalized | Add `+05:30`; retain local wall time | `2026-11-26T07:30` → `2026-11-26T07:30+05:30` |
| `interval_end` | — | Derived | `interval_start + 60 min` | `08:30+05:30` |
| `original_provider_timestamp` | `current.time` | Direct | Raw string | Preserve exactly |
| `normalized_timestamp_utc` | `current.time` | Normalized | Convert `+05:30` to UTC | `02:00:00Z` |
| `local_timezone` | Request parameter | Derived | `Asia/Kolkata` | No per-record timezone from provider |
| `value_classification` | — | Derived | `model_derived_current` | Never `observed` |
| `record_context` | — | Derived | `live` for a direct fetch; `cached` for a cache hit | Preserve on cache |
| `is_live` | — | Derived | `true` only for a live provider fetch | Cached live data retains capture flag |
| `source_id` | — | Derived | `src_open_meteo_aq_v1` | Registry |
| `provider_record_ref` | — | Derived | `open-meteo:current:{pollutant}:{time}` | Traceability |
| `spatial_ref_id` | Response `latitude`, `longitude` | Derived | `spat_om_grid_{lat}_{lon}` | Provider grid centroid |
| `quality_assessment_id` | — | Derived | `dq_{record_id}` | Assessment constructed after validation |
| `retrieval_timestamp_utc` | — | Derived | Adapter UTC clock | Not provider valid time |
| `transformation_lineage` | — | Derived | Timestamp, unit, range steps | No CO step unless conversion occurred |
| `validity_status` | — | Derived | `valid` if all hard checks pass | Record-level only |
| `provenance` | — | Derived | `ProvenanceRecord` | Origin, context, verification, use |

**Current-condition unavailable fields:**

| Canonical field | Status | Reason |
|-----------------|--------|--------|
| `forecast_issue_time_utc` | Unavailable | Not returned for current conditions |
| `verified_native_cadence_minutes` | Unknown | Provider cadence conflict unresolved |
| `monitoring_station` | Unavailable | Model grid, not a station |
| `provider_record_ref` as official station ID | Unavailable | No station identity |

### 2.2 Hourly Forecast

Verified example: PM2.5 `154.1` at `2026-11-26T08:00+05:30`; 72 intervals from `2026-11-25T00:00` to `2026-11-27T23:00` IST.

| Canonical field | Provider path | Classification | Transformation | Notes |
|-----------------|---------------|----------------|----------------|-------|
| `record_id` | — | Derived | `meas_om_{date}_{time}_{pollutant}_{locality}` | Deterministic |
| `pollutant` | `hourly.pm2_5`, `hourly.pm10`, `hourly.co`, `hourly.no2`, `hourly.o3`, `hourly.so2` arrays | Direct | Array key → `PollutantType` | Null entries skipped, not zero-filled |
| `value` | `hourly.<pollutant>[i]` | Direct | Finite numeric and range validation | Null remains missing |
| `canonical_unit` | `hourly_units.<pollutant>` | Normalized | PM/NO2/O3/SO2 → `µg/m³`; CO → `mg/m³` | CO conversion conditional |
| `original_provider_value` | `hourly.<pollutant>[i]` | Direct | Retained | — |
| `original_provider_unit` | `hourly_units.<pollutant>` | Direct | Retained | — |
| `averaging_period` | Array step | Derived | `1h` | Provider hourly array |
| `interval_duration_minutes` | Array step | Derived | `60` | — |
| `interval_convention` | — | Derived | `start_labeled` | Provider timestamp marks interval start |
| `interval_start` | `hourly.time[i]` | Normalized | Add `+05:30` | — |
| `interval_end` | — | Derived | `interval_start + 60 min` | — |
| `original_provider_timestamp` | `hourly.time[i]` | Direct | Raw string | — |
| `normalized_timestamp_utc` | `hourly.time[i]` | Normalized | Convert `+05:30` to UTC | — |
| `local_timezone` | Request parameter | Derived | `Asia/Kolkata` | — |
| `value_classification` | — | Derived | `forecast` | Never `observed` |
| `record_context` | — | Derived | `live` or `cached` | — |
| `is_live` | — | Derived | Live fetch flag | — |
| `source_id` | — | Derived | `src_open_meteo_aq_v1` | — |
| `provider_record_ref` | — | Derived | `open-meteo:forecast:{pollutant}:{time}` | — |
| `spatial_ref_id` | Response `latitude`, `longitude` | Derived | Grid centroid identifier | — |
| `quality_assessment_id` | — | Derived | `dq_{record_id}` | — |
| `retrieval_timestamp_utc` | — | Derived | Adapter UTC clock | — |
| `transformation_lineage` | — | Derived | Timestamp, unit, coverage steps | — |
| `validity_status` | — | Derived | `valid` if all hard checks pass | — |
| `provenance` | — | Derived | `ProvenanceRecord` | — |

**Forecast unavailable fields:**

| Canonical field | Status | Reason |
|-----------------|--------|--------|
| `forecast_issue_time_utc` | Unavailable | Not present in the captured payload |
| `verified_native_cadence_minutes` | Unknown | 3-hourly documentation vs hourly API conflict |
| `monitoring_station` | Unavailable | Model grid |
| `hourly completeness count` | Unavailable | The array is not a station completeness report |

### 2.3 Historical / Archive and Replay

**Adapter:** `backend/app/integrations/archive.py` loads `data/fixtures/delhi_open_meteo_probe_fixture.json` and reuses the forecast parser. The fixture was retrieved at `2026-11-24T03:01:20.167972+00:00`.

| Canonical field | Value / classification | Notes |
|-----------------|------------------------|-------|
| `value_classification` | `forecast` | Underlying origin is a model forecast |
| `record_context` | `replay` | Delivery context, not a new origin |
| `is_live` | `false` | Archived fixture |
| `temporal_context` | `replay` | Not `current` |
| `source_id` | `src_open_meteo_aq_v1` | Same provider/model family |
| `retrieval_timestamp_utc` | `2026-11-24T03:01:20Z` | Archive capture time |
| `verified_native_cadence_minutes` | `null` / `unresolved` | Conflict remains |
| `monitoring_station` | `null` | Grid output; the mapped reference station is not the source |

**Verified replay example:** PM2.5 `71.0` at `2026-11-24T09:00+05:30` (`03:30Z`). It is **not** at `07:00`, and the archive retrieval is **not** `2026-11-26T02:18:10Z`.

**Rule:** Replay must retain the original capture time, model family, grid resolution and non-live flag. It must not be presented as live or as an observed station record.

### 2.4 Spatial Mapping

| Canonical field | Provider path | Classification | Notes |
|-----------------|---------------|----------------|-------|
| `grid_cell.centroid` | Response `latitude`, `longitude` | Direct | Example central: `28.599998`, `77.20001` |
| `grid_cell.resolution_km` | Provider/model documentation | Derived | Approximately 45 km for CAMS Global |
| `grid_cell.crs` | — | Derived | `EPSG:4326` |
| `grid_cell.grid_system` | — | Derived | CAMS Global |
| `locality.locality_id` | Request parameter | Direct | Coarse locality only |
| `mapping.method` | — | Derived | `provider_grid_cell` |
| `mapping.distance_km` | — | Unknown | Not computed in the captured probe; do not fabricate zero |
| `mapping.mapping_confidence` | — | Derived | `provider_grid_cell` |
| `mapping.mapping_status` | — | Derived | `grid_cell_assigned_by_provider` |
| `distance_uncertainty_km` | — | Unknown | Not established |

**Spatial finding:** five localities produced two unique PM2.5 series. Central, east, west and north shared fingerprint `9d1d1e91a131deed`; south was `b227730344005487`. The provider response coordinates can be identical while the returned series differ; neither fact establishes locality-level differentiation.

---

## 3. CPCB Archived Fixture (Non-Live)

**File:** `data/fixtures/cpcb_delhi_station_fixture.json`  
**Adapter:** `backend/app/integrations/cpcb.py` (`load_archived_fixture`)  
**Status:** CONDITIONAL — archived reference only.

### 3.1 Fixture Content

| Station | Station ID | PM2.5 (µg/m³) | PM10 (µg/m³) | Observation timestamp |
|---------|------------|---------------|--------------|-----------------------|
| Anand Vihar | `site_0142` | `242.0` | `386.0` | `2026-11-23T16:00:00+05:30` |
| Mandir Marg | `site_0145` | `184.0` | `268.0` | `2026-11-23T16:00:00+05:30` |
| R K Puram | `site_0148` | `196.0` | `294.0` | `2026-11-23T16:00:00+05:30` |

**Fixture metadata:** `created_at_utc` `2026-11-24T03:00:00Z`; averaging period 24 hours; no hourly completeness count. **No `247.0` value exists in this fixture.**

### 3.2 Field Mapping

| Canonical field | Fixture path | Classification | Transformation | Notes |
|-----------------|--------------|----------------|----------------|-------|
| `record_id` | — | Derived | `meas_cpcb_fixture_{date}_{time}_{pollutant}_{station}` | Deterministic |
| `pollutant` | `stations[].pollutants[]` | Direct | Map to `PollutantType` | PM2.5/PM10 present |
| `value` | `stations[].pollutants[].value` | Direct | Numeric/range validation | `184.0`, `242.0`, `196.0` |
| `canonical_unit` | `stations[].pollutants[].unit` | Normalized | Must be `µg/m³` | Reject unsupported units |
| `original_provider_value` | Same as `value` | Direct | Retained | — |
| `original_provider_unit` | Same as unit | Direct | Retained | — |
| `averaging_period` | `averaging_period` | Direct | `24h` | Aggregate, not hourly |
| `interval_duration_minutes` | — | Derived | `1440` | 24 hours |
| `interval_convention` | — | Derived | `end_labeled` | Timestamp marks interval end |
| `interval_start` | — | Derived | `2026-11-22T16:00+05:30` | 24 hours before end |
| `interval_end` | Observation timestamp | Direct | `2026-11-23T16:00+05:30` | — |
| `original_provider_timestamp` | Observation timestamp | Direct | Preserve offset | — |
| `normalized_timestamp_utc` | Observation timestamp | Normalized | `2026-11-23T10:30:00Z` | — |
| `local_timezone` | — | Derived | `Asia/Kolkata` | — |
| `value_classification` | — | Derived | `observed` | Fixture is a station record |
| `record_context` | — | Derived | `archived_fixture` | Not live |
| `is_live` | — | Derived | `false` | Required |
| `source_id` | — | Derived | `src_cpcb_fixture_local` | Not registered in `source_registry.json` |
| `provider_record_ref` | — | Derived | `cpcb:fixture:{station_id}:{timestamp}` | — |
| `spatial_ref_id` | Station coordinates | Derived | `spat_cpcb_station_{station_id}` | Station point |
| `quality_assessment_id` | — | Derived | `dq_{record_id}` | — |
| `retrieval_timestamp_utc` | `created_at_utc` | Direct | `2026-11-24T03:00:00Z` | Fixture creation time |
| `transformation_lineage` | — | Derived | Archive load and interval derivation | — |
| `validity_status` | — | Derived | `valid` for schema/unit/range | Single aggregate |
| `provenance` | — | Derived | Origin `observed`, context `archived_fixture` | Not live |

**Unavailable or ineligible for this fixture:**

| Capability | Status | Reason |
|------------|--------|--------|
| Live station observation | Unavailable | Fixture only |
| National AQI | Ineligible | No hourly completeness; only one 24-hour aggregate per station |
| Hourly trip comparison | Ineligible | 24-hour aggregate |
| Current GRAP determination | Ineligible | No policy status in fixture |
| Licence reuse | Unresolved | No licence record captured for the fixture |

---

## 4. data.gov.in CAAQMS (Live)

**Endpoint:** `https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69`  
**Adapter:** `backend/app/integrations/cpcb.py` (live path)  
**Status:** BLOCKED — no verified live schema.

### 4.1 Access Results

| Probe | Result | Interpretation |
|-------|--------|----------------|
| Keyless request | HTTP 400 — missing authorization | Cannot retrieve records |
| Authenticated request | Not captured | A key alone is not evidence of schema validity |
| Adapter without key | `AUTH_REQUIRED` | Correct fail-closed behaviour |
| Adapter with key | `PROVIDER_ERROR` until a live record schema is captured and reviewed | Correct fail-closed behaviour |

### 4.2 Field Mapping

| Canonical field | Status | Reason |
|-----------------|--------|--------|
| All measurement fields | Unavailable | No verified authenticated payload |
| `station_id` / `station_name` | Unknown | Field names not verified |
| `pollutant` / `value` / `unit` | Unknown | Schema not captured |
| `observation_timestamp` | Unknown | Format/timezone not verified |
| `averaging_period` | Unknown | Not verified |
| `source_id` | Derived | `src_data_gov_in_caaqms` |
| `value_classification` | Proposed | `observed` only after a verified station record |
| `record_context` | Proposed | `live` only after a verified live retrieval |
| `quality_assessment_id` | Unavailable | Cannot assess an uncaptured payload |
| `provenance` | Unavailable | Cannot construct without a verified record |

**Rule:** Do not invent field names from the catalogue. A successful HTTP status is not a verified schema.

---

## 5. CPCB CCR Portal (Web)

**Endpoint:** `https://airquality.cpcb.gov.in/AQI_India/`  
**Status:** BLOCKED for structured data.

| Capability | Result | Mapping consequence |
|------------|--------|---------------------|
| Portal shell | HTTP 200 (Angular SPA) | No structured payload |
| Internal query API | HTTP 401 (session/token gated) | No live station records |
| Station observations | Unavailable | Cannot map |
| National AQI | Unavailable | No multi-pollutant series |
| AQI method PDF | HTTP 200 | Static reference only |

**Note:** The portal shell is not an API. Browser automation of a session-gated internal endpoint is out of scope and would not establish a reviewed schema.

---

## 6. OpenAQ v3

**Endpoint:** `https://api.openaq.org/v3/locations?bbox=...`  
**Adapter:** `backend/app/integrations/openaq.py`  
**Status:** BLOCKED.

| Canonical field | Status | Reason |
|-----------------|--------|--------|
| `station_id` / `sensor_id` | Unknown | No authenticated mapping captured |
| `pollutant` / `value` / `unit` | Unknown | No measurement payload captured |
| `observation_timestamp` | Unknown | No payload captured |
| `averaging_period` | Unknown | Not verified |
| Per-station licence | Unknown | Not captured |
| `source_id` | Derived | `src_openaq_v3` |
| `value_classification` | Proposed | `observed` only after verified mapping |
| `record_context` | Proposed | `live` only after a verified retrieval |

**Access:** keyless HTTP 401. A configured key is not sufficient without station/sensor mapping and licence review.

---

## 7. OpenAQ v2 (Retired)

**Endpoint:** `https://api.openaq.org/v2/locations?city=Delhi`  
**Status:** Retired — HTTP 410 Gone.

| Canonical field | Status | Reason |
|-----------------|--------|--------|
| All fields | Unavailable | Endpoint retired |

Do not build a fallback around v2.

---

## 8. CAQM Portal and Orders

**Portal:** `https://caqm.nic.in/`  
**Order-list endpoint:** `https://caqm.nic.in/website/api/Home/Getlatestdocumentpolicy?category=10&subcategory=18` (undocumented)  
**Evidence:** `caqm-grap-verification.json` — 94 orders; latest `2026-11-17` (document `32223`).

### 8.1 Order Mapping

| Canonical field | Provider path | Classification | Notes |
|-----------------|---------------|----------------|-------|
| `policy_order_id` | `document_id` | Direct | Example `32223` |
| `publish_date` | `publish_date` | Direct | `2026-11-17` |
| `title` | `title` | Direct | Official order title |
| `pdf_url` | `pdf_url` | Direct | Official PDF |
| `stage_orders` | Array of stage objects | Direct | Stage I/II/III document IDs |
| `source_id` | — | Derived | `src_caqm_grap_orders` |
| `source_type` | — | Derived | `official_policy` |
| `record_context` | — | Derived | `static_reference` or `live` depending on retrieval |
| `retrieval_method` | — | Derived | `read-only official order-list query` |

### 8.2 Latest Order Content

| Item | Verified value |
|------|----------------|
| Latest publish date | `2026-11-17` |
| Document ID | `32223` |
| Stage I | Continuing |
| Stage II | Continuing |
| Stage III | Revoked |
| Stage IV | Not indicated as invoked in the captured latest order |

**Unavailable:**

- documented current-stage API;
- machine-readable effective period and jurisdiction fields;
- SLA, schema stability and rate limits;
- automated determination of the current stage from the order list.

**Rule:** The latest order is a dated official document, not a live “current stage” endpoint. Manual verification is required, and GRAP must not be inferred from AQI.

---

## 9. DPCC Portal

**Endpoint:** `https://dpcc.delhigovt.nic.in/`  
**Status:** BLOCKED for structured policy data.

| Capability | Result | Mapping consequence |
|------------|--------|---------------------|
| Portal shell | HTTP 200 | No structured data |
| Structured GRAP endpoint | Not found | No mapping |
| Gazette PDF | TLS certificate chain failure in probe | Unverified |
| Policy document fields | Unavailable | Cannot map |

---

## 10. Static and Advisory Sources

| Source | Access | Mapping | Status |
|--------|--------|---------|--------|
| NCDC advisory PDF | HTTP 200 | 3 policy rows `official_source_checked`; policy fields mapped in `policy_registry.json` | CONDITIONAL — advisory scope |
| CPCB AQI method PDF | HTTP 200 | Method reference; not a measurement source | CONDITIONAL — method only |
| WHO guidelines | Document | Guideline values; licence CC BY-NC-SA 3.0 IGO | CONDITIONAL — non-commercial, share-alike |
| Peer-reviewed articles | Publisher access | Evidence references only | CONDITIONAL — citation only |

These are not measurement providers and do not supply station concentrations.

---

## 11. Mapping Summary

| Provider | Current | Forecast | Historical / replay | Spatial | Station observation | Policy | Licence status |
|----------|---------|----------|---------------------|---------|---------------------|--------|----------------|
| Open-Meteo | Direct/Normalized | Direct/Normalized | Direct/Normalized, replay-labelled | Grid only, ~45 km | Unavailable — model only | Not applicable | CONDITIONAL — non-commercial API |
| CPCB fixture | Not applicable | Not applicable | Archived snapshot only | Station point | Fixture only | Not applicable | UNRESOLVED |
| data.gov.in CAAQMS | BLOCKED — 400 keyless | Not applicable | BLOCKED | Unknown | BLOCKED — schema unverified | Not applicable | UNRESOLVED |
| CPCB CCR portal | BLOCKED — 401 internal | Not applicable | Not applicable | Unknown | BLOCKED | Static PDF only | UNRESOLVED |
| OpenAQ v3 | BLOCKED — 401 | Not applicable | BLOCKED | Unknown | BLOCKED — mapping unverified | Not applicable | UNRESOLVED |
| OpenAQ v2 | Retired — 410 | Retired | Retired | Retired | Retired | Retired | Retired |
| CAQM | Not applicable | Not applicable | Order archive only | Not applicable | Not applicable | Order list, manual | CONDITIONAL — public orders, undocumented API |
| DPCC | Not applicable | Not applicable | Not applicable | Not applicable | Not applicable | Shell only; PDF TLS failure | BLOCKED |
| NCDC | Not applicable | Not applicable | Not applicable | Not applicable | Not applicable | 3 advisory rows active | CONDITIONAL |
| CPCB AQI method | Not applicable | Not applicable | Not applicable | Not applicable | Not applicable | Method reference | CONDITIONAL |

---

## 12. Typed Failures by Provider

| Provider | Condition | Error code | Retryable | Notes |
|----------|-----------|------------|-----------|-------|
| Open-Meteo | HTTP 429 | `RATE_LIMITED` | Yes, bounded | Respect provider limits |
| Open-Meteo | Timeout | `TIMEOUT` | Yes, bounded | No unbounded retries |
| Open-Meteo | 5xx | `PROVIDER_ERROR` | Yes, bounded | Then fail closed |
| Open-Meteo | Malformed JSON / duplicate key | `MALFORMED_PAYLOAD` | No | Duplicate keys rejected |
| Open-Meteo | Unit/range/timestamp failure | `MALFORMED_PAYLOAD` | No | No coercion |
| Open-Meteo | Current older than 3 hours | `STALE_OBSERVATION` | No | `MAX_CURRENT_AGE_SECONDS=10800` |
| Open-Meteo | No future forecast intervals | `STALE_OBSERVATION` | No | Forecast cannot be used |
| data.gov.in | Keyless 400 | `AUTH_REQUIRED` | No | Missing authorization |
| data.gov.in | 401/403 | `AUTH_REQUIRED` | No | Credentials rejected |
| data.gov.in | Key present but schema unverified | `SCHEMA_UNAVAILABLE` | No | Key alone insufficient |
| data.gov.in | 429 | `RATE_LIMITED` | Yes, bounded | — |
| CPCB CCR | Internal 401 | `AUTH_REQUIRED` | No | Session/token gated |
| CPCB fixture | Missing/unsupported station | `STATION_NOT_FOUND` | No | Fixture lookup |
| CPCB fixture | Unsupported unit | `UNSUPPORTED_UNIT` | No | No conversion by guesswork |
| CPCB fixture | Duplicate station/pollutant | `DUPLICATE_RECORD` | No | Reject series |
| OpenAQ v3 | 401 | `AUTH_REQUIRED` | No | API key required |
| OpenAQ v3 | No mapping | `SCHEMA_UNAVAILABLE` | No | Station/sensor mapping unverified |
| OpenAQ v2 | 410 | `PROVIDER_ERROR` | No | Retired |
| CAQM | Non-JSON/SPA response | `MALFORMED_PAYLOAD` | No | No HTML scraping |
| CAQM | Order list unavailable | `PROVIDER_ERROR` | Yes, bounded | Manual verification fallback |
| DPCC | TLS failure | `NETWORK_ERROR` | Yes, bounded | Do not bypass certificate validation |
| Any | Licence unresolved for requested use | `LICENCE_BLOCKED` | No | Do not use |
| Any | Coverage below use requirement | `COVERAGE_INSUFFICIENT` | No | Do not fill gaps |
| Any | Cadence unresolved for validated use | `CADENCE_UNRESOLVED` | No | Exploratory/display only |

---

## 13. Transformation Rules

| Rule | Provider | Implementation | Constraint |
|------|----------|----------------|------------|
| CO µg/m³ → mg/m³ | Open-Meteo | Divide by 1000; retain original value/unit; record lineage | Only when provider unit is µg/m³; conditional, not unconditional |
| Timestamp offset | Open-Meteo | Add `+05:30` to local wall time; retain raw timestamp | Do not assume UTC |
| Duplicate JSON key rejection | All JSON providers | Reject duplicate keys before parsing | Prevent silent overwrite |
| Unit validation | All | Enforce canonical units per pollutant | Reject unsupported units |
| Range validation | All | Apply `POLLUTANT_VALIDATION_RANGES` | Reject out-of-range values |
| Duplicate interval rejection | All series | Reject duplicate timestamps | Do not choose one silently |
| No interpolation | All | Preserve missing intervals | No gap filling |
| No zero-fill | All | Null remains missing | Null is not zero |
| Replay labelling | Open-Meteo archive | `record_context=replay`, `is_live=false` | Never present as live |
| Grid disclosure | Open-Meteo | Retain ~45 km resolution and provider centroid | Never claim station precision |

---

## 14. Mapping Status

| Check | Result |
|-------|--------|
| Every canonical field mapped or explicitly unavailable/unknown | Yes |
| CPCB fixture separated from data.gov.in live | Yes |
| Open-Meteo archive/replay separated from live | Yes |
| CO conversion conditional, not unconditional | Yes |
| Actual fixture values used (`184.0`, `242.0`, `196.0`) | Yes |
| Replay example corrected (`71.0` at `09:00`; retrieval `2026-11-24T03:01:20Z`) | Yes |
| Typed failures specified per provider | Yes |
| No fabricated field names for blocked providers | Yes |
| Production adapter changed | No |
| Live probe run for this document | No |

---

**END OF PROVIDER ADAPTER MAPPING**  
*All mappings are based on captured 11C artefacts and current adapter code. Classifications: Direct, Normalized, Derived, Unavailable, Unknown. No production code was changed.*
