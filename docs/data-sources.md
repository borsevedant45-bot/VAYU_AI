# VAYU — Air Quality Data Sources & Provider Feasibility Matrix

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Phase:** Phase 01 — Delhi Data Feasibility and Provider Verification Spike  
**Status:** Completed Investigation (historical Phase 01 record)  
**Last Updated:** 2026-11-27 (Prompt 11D.2 architecture addendum)  
**Auditor:** Data Integration Engineer & Evidence Auditor

---

## Prompt 11D.2 Architecture Addendum (2026-11-27)

This addendum records the canonical environmental data architecture and contracts specified in Prompt 11D.2 that affect provider feasibility assessment. It does not change the historical Phase 01 findings but documents the target canonical model for future feasibility reassessment. The addendum is **PROPOSED — NOT IMPLEMENTED**; live station access remains **BLOCKED**.

### 11D.2 Canonical Environmental Data Model Impact on Provider Assessment

The 11D.2 canonical contracts (`EnvironmentalSource`, `EnvironmentalMeasurement`, `SpatialReference`, `TemporalResolutionMetadata`, `EnvironmentalSeries`, `DataQualityAssessment`, `ProvenanceRecord`, `LicenceAndUseRecord`, `ProviderFailure`, `EnvironmentalProfileEligibility`) refine how provider feasibility is assessed:

1. **EnvironmentalSource** — Provider feasibility now requires explicit `licence_ref`, `service_terms_ref`, `known_temporal_cadence.cadence_certainty`, and `permitted_use_status` fields
2. **EnvironmentalMeasurement** — Provider payloads must supply all canonical fields or be marked `Unavailable`/`Unknown`
3. **SpatialReference** — Provider feasibility requires explicit `spatial_type` (`grid_cell` vs `monitoring_station`), `mapping_status`, and `distance_uncertainty_km`
4. **TemporalResolutionMetadata** — Provider feasibility requires explicit `verified_native_cadence`, `cadence_certainty`, `interpolation_approved`
5. **LicenceAndUseRecord** — Provider feasibility requires separate `data_licence` and `api_service_terms` with explicit `commercial_use_permission`, `caching_storage_permissions`
6. **EnvironmentalProfileEligibility** — Provider feasibility now assessed per use-case (display, exploratory, validated trip, full-day, AQI, optimizer, CO2e, GRAP)

### Provider Mapping Standardization Impact

Per DEC-046, all provider adapters must classify fields as **Direct**, **Normalized**, **Derived**, **Unavailable**, or **Unknown**. This changes feasibility assessment:

| Provider | Previous Assessment | 11D.2 Refined Assessment |
|----------|---------------------|--------------------------|
| Open-Meteo | CONDITIONAL (modelled context) | CONDITIONAL — explicit `cadence_certainty: unresolved`, `licence: conditional` |
| data.gov.in | BLOCKED (key + schema) | BLOCKED — explicit `schema_unavailable`, `licence: unresolved` |
| OpenAQ v3 | BLOCKED (key + mapping) | BLOCKED — explicit `mapping_unverified`, `per_station_licence: unverified` |
| CPCB CCR | BLOCKED (live) / CONDITIONAL (fixture) | BLOCKED (live) — `schema_unavailable`; CONDITIONAL (fixture) — `mapping_status: exact_station` |
| CAQM | CONDITIONAL (manual) | CONDITIONAL — `source_type: official_policy`, `automated_stage_api: false` |

### Data Quality & Freshness Policy Impact (DEC-047)

- **13 Quality Dimensions** now explicitly required for feasibility: schema, pollutant, unit, numeric, timestamp, duplicates, temporal coverage, staleness, spatial resolution, source reliability, licence, provenance completeness, model cadence certainty
- **Freshness by Source Type** explicit: station ≤3h (proposed, not exercised); modelled current ≤3h (implemented adapter limit); forecast until 1st interval historical; fixture historical/non-live; policy/order has no approved TTL and requires manual verification
- **Coverage Reporting** mandatory: every series must report expected/present/missing/duplicate/invalid intervals
- **Fail-Closed Rules** explicit per-source and downstream
- **Use-Case Eligibility Matrix** replaces single "readiness" verdict with per-use-case eligibility

### Licence & Cache Boundary Impact (DEC-048)

- **LicenceAndUseRecord** separates `data_licence` from `api_service_terms` — provider feasibility now requires both
- **Per-Source Decisions** explicit: Open-Meteo conditional (non-commercial); data.gov.in blocked; OpenAQ blocked; CAQM conditional
- **Cache Eligibility Matrix** — SW shell only; IndexedDB public context + adult profiles; Backend modelled only; Plan/claims never cached
- **Shareability Rules** — Air Card only for live Open-Meteo PM2.5 with approved licence row, adult attestation, explicit action

### Source Registry Corrections Impact (DEC-049)

8 documented URL defects with working replacements affect provider feasibility:
- 4 CPCB TLS failures → use `airquality.cpcb.gov.in` alternates
- CDC 404 → use `cdc.gov/carbon-monoxide/about/`
- CAQM advisory SPA → use official PDF
- CAQM GRAP SPA → use official order PDFs
- Delhi Gazette TLS fail → obtain accessible copy

### Status Semantics Extension (DEC-050)

New `ScheduleResultStatus` enum affects how provider data flows into plan results:
- `FEASIBILITY_ONLY` — Level 1 constraint-only
- `EXPLORATORY_MODELLED_SCENARIO` — Level 2a Open-Meteo
- `VALIDATED_TRIP_COMPARISON` — Level 2 validated
- `VALIDATED_24H_HOUSEHOLD_PLAN` — Level 3 full validated

### Output Gating (DEC-051)

`FEASIBILITY_ONLY` and `EXPLORATORY_MODELLED_SCENARIO` outputs prohibited from claim registry, receipts, Air Card, offline cache — affects how provider data can be used in plan responses.

---

**End of 11D.2 Architecture Addendum**  
*This addendum documents the canonical architecture target. Historical Phase 01 findings remain unchanged.*

---

## 1. Executive Summary & Verdict

A comprehensive empirical probe was conducted across primary observation providers (CPCB, data.gov.in, OpenAQ), forecast services (Open-Meteo), policy portals (CAQM, DPCC), and geospatial lookup services (OpenStreetMap/Nominatim).

> **Prompt 11C correction (2026-11-26):** This section preserves the original Phase 01 verdict as a historical record, but it is not the current data-readiness decision. Current findings are in `docs/data-readiness/feasibility-and-go-no-go.md`. Key corrections: data.gov.in now returned HTTP 400 on a keyless 2026-11-26 probe (not 403); Open-Meteo is modelled CAMS Global output, not a station observation, and its native hourly cadence is unresolved; five Delhi localities produced only two unique PM2.5 series; CAQM exposes an undocumented order-list API but no current-stage API, with Stage I + Stage II manually verified from the 2026-11-17 official order; indoor factors remain unavailable. The current overall decision is **NO-GO for a validated household plan**.

### Overall Verdict: **CONDITIONAL GO for provider-spike context; NO-GO for validated household planning**
- **Forecast Path:** **CONDITIONAL** via Open-Meteo Air Quality API — usable modelled CAMS Global context and forecast, not station observation; ~45 km grid, unresolved native cadence, non-commercial free API terms.
- **Observation Path:** **BLOCKED** for live observations (CPCB/data.gov.in/OpenAQ require credentials and verified station/sensor mapping; fixtures are non-live references only).
- **Policy Path:** **CONDITIONAL** — official CAQM orders can be manually verified, but there is no automated current-stage feed and the GRAP registry rows remain unverified/skipped.

---

## 2. Source-by-Source Empirical Feasibility Matrix

| Provider / Source | Role in VAYU | Endpoint Tested | Access Date | Auth Req. | Rate Limits | Pollutant Coverage | Spatial / Temporal Resolution | Latency & Status | Final Source Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Open-Meteo Air Quality API** | Hourly future forecasts & modelled current context | `https://air-quality-api.open-meteo.com/v1/air-quality` | 2026-11-24; rechecked 2026-11-26 | None (Free non-commercial) | 10,000 req/day | PM2.5, PM10, CO, NO2, O3, SO2, EAQI, USAQI | ~45 km grid (CAMS Global); hourly API output, native cadence unresolved | 200 OK (808–896ms; 662ms in 11C) | **CONDITIONAL** (modelled context only) |
| **OpenAQ v3 API** | Supplementary monitoring observations | `https://api.openaq.org/v3/locations` | 2026-11-24; rechecked 2026-11-26 | API Key required (`X-API-Key`) | Free tier: 60 req/min, 2,000 req/hr | PM2.5, PM10, NO2, O3, CO, SO2 (station dependent) | Station coordinates; 1-hour reporting | 401 Unauthorized (560ms; 485ms in 11C) | **BLOCKED** (key + mapping) |
| **OpenAQ v2 API** | Legacy endpoint | `https://api.openaq.org/v2/locations` | 2026-11-24; rechecked 2026-11-26 | Deprecated | Retired | N/A | N/A | 410 Gone (47ms; 79ms in 11C) | **NO-GO** (Retired) |
| **CPCB CCR Portal** | Official Indian monitoring observations | `https://airquality.cpcb.gov.in/AQI_India/` | 2026-11-24; rechecked 2026-11-26 | Session / Web token | Cloudflare / internal limits | National AQI, PM2.5, PM10, NO2, SO2, CO, O3 | Station point coordinates; 1-hour updates | 200 OK (Portal HTML); 401 for direct internal API | **BLOCKED** for live; fixture only |
| **data.gov.in (CPCB Resource)** | Official CAAQMS real-time API | `https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69` | 2026-11-24; rechecked 2026-11-26 | API Key required (`api-key=...`) | Registered developer quotas | PM2.5, PM10, NO2, SO2, CO, O3 | Station-level records across India; 1-hour reporting | **400 Bad Request** without key (2026-11-26; previously recorded 403) | **BLOCKED** (key + schema) |
| **CPCB AQI Bulletins** | Official 4:00 PM National AQI bulletins | `https://cpcb.nic.in/upload/Downloads/` | 2026-11-24 | None (Public PDFs) | Standard HTTP | 24-hour National AQI and prominent pollutants | City-wide and station-wide 24-hour averages | 200 OK for method PDF; registry bulletin URLs need review | **CONDITIONAL** (benchmark/method) |
| **CAQM Portal** | Official GRAP orders and directives | `https://caqm.nic.in` | 2026-11-24; rechecked 2026-11-26 | None (Public Web) | Standard HTTP | Policy stages (GRAP Stage I–IV) | Delhi NCR jurisdiction; Order-level dates | 200 OK; order-list website API returned 94 records | **CONDITIONAL** (manual order verification; no current-stage API) |
| **DPCC Portal** | Delhi-specific seasonal notifications | `https://dpcc.delhi.gov.in` | 2026-11-24; rechecked 2026-11-26 | None (Public Web) | Standard HTTP | Gazette winter action plan measures | NCT of Delhi; Seasonal Gazette notifications | 200 OK homepage; registry PDF issuer certificate fails | **BLOCKED** for structured policy |
| **OpenStreetMap / Nominatim** | Locality lookup & geocoding | `https://nominatim.openstreetmap.org/search` | 2026-11-24 | User-Agent header required | 1 req/sec strict policy | Geographic coordinates, bounding boxes | Sub-locality / Street level | 200 OK | **GO** (With rate-limiting) |

---

## 3. Detailed Provider Technical Profiles

### 3.1 Open-Meteo Air Quality API
- **Documentation URL:** `https://open-meteo.com/en/docs/air-quality-api`
- **Licence & Terms:** Open-Meteo's data licence offers API data under CC BY 4.0; attribution, a licence link, and notice of modifications are required. The free API service terms separately limit free API access to non-commercial purposes. Current terms were rechecked on 2026-11-25 and are recorded as `src_open_meteo_data_license` in the source registry. See [Open-Meteo licence](https://open-meteo.com/en/license) and [terms](https://open-meteo.com/en/terms).
- **Data Products & Spatial Resolution:**
  - `cams_global`: Global atmospheric composition model based on ECMWF IFS, native resolution ~45 km (~0.4° grid). Open-Meteo documentation states 3-hourly native CAMS Global steps interpolated to an hourly API series, while a GitHub provider table indicated hourly; the native 60-minute resolution is therefore unverified. The API output alone does not establish native cadence.
  - `cams_europe`: European high-resolution domain (~11 km grid) — not applicable to India.
  - `current`: Derived from weather models (15-minute intervals) and CAMS assimilation.
- **Empirical Grid Cell Demonstration:**
  In our multi-point probe across Delhi, coordinates spanning Central Delhi (Connaught Place: 28.63, 77.20), East Delhi (Anand Vihar: 28.65, 77.31), West Delhi (Punjabi Bagh: 28.67, 77.12), and North Delhi (Jahangirpuri: 28.73, 77.17) returned **identical** modelled PM2.5 concentrations ($74.0\ \mu g/m^3$) because they all fall within the same ~45 km atmospheric model grid cell. South Delhi (R K Puram: 28.56, 77.18) fell into an adjacent grid cell, returning $71.2\ \mu g/m^3$. The 2026-11-26 recheck again returned only two unique series: the four northern/central/eastern/western points were identical, while South Delhi differed slightly. The complete five-locality result is preserved in `docs/data-readiness/open-meteo-spatial-grid.json`, generated by `scripts/probes/probe_open_meteo_spatial.py`.
- **Mandatory Invariant:** Open-Meteo current conditions MUST be labelled as `Modelled`. They must NEVER be displayed as monitoring-station `Observed` values. Hourly projections MUST be labelled `Forecast`.

### 3.2 OpenAQ (v3 API)
- **Documentation URL:** `https://docs.openaq.org/`
- **Status & Migration:** OpenAQ v2 was permanently retired (HTTP 410 Gone). OpenAQ v3 strictly enforces token-based authentication via the `X-API-Key` HTTP header.
- **Rate Limits & Free Tier:** Free registered accounts at `explore.openaq.org` receive 60 requests/minute and 2,000 requests/hour.
- **Fallback Behaviour:** OpenAQ aggregates station data from partner agencies (including CPCB/DPCC). However, it is an independent aggregator. If OpenAQ is used as a supplementary fallback when primary CPCB feeds are unreachable:
  - It must retain its distinct `OpenAQ` provider identity and source timestamp.
  - Readings from different station IDs or providers must NEVER be spliced into a single continuous time series without explicit provenance markers.
- **Current adapter status:** Credentials and the locations endpoint authentication response were verified, but Prompt 01 did not record a verified measurements payload or an OpenAQ location/sensor ID mapped to the VAYU station IDs. The adapter therefore returns `AUTH_REQUIRED` without a key and an explicit `PROVIDER_ERROR` with a key. It does not query or select an arbitrary Delhi location. Re-enable live retrieval only after a provenance-labelled response fixture and station/pollutant mapping review are recorded.

### 3.3 CPCB (Central Pollution Control Board) & CAAQMS
- **Official Documentation:** Central Pollution Control Board Ambient Air Quality Monitoring Protocol (`https://cpcb.nic.in/air-quality-data/`).
- **Data Access Reality:**
  - Direct web portal (`https://airquality.cpcb.gov.in/AQI_India/`) is an Angular Single Page Application backed by MapmyIndia/Mappls proxies (`/projectworkflow/client/custom/query/`) that enforce session tokens (returning 401 Unauthorized to external programmatic requests).
  - Open Government Data Platform India (`data.gov.in`) publishes resource `3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69` ("Real-time Air Quality Index from various locations"). Programmatic queries require a registered API key (`api-key=...`). The 2026-11-26 Prompt 11C keyless probe returned **HTTP 400 Bad Request** (missing authorization), correcting the earlier 2026-11-24 record of HTTP 403. Neither response is a successful authenticated schema check.
- **Safe Engineering Strategy:**
  - `DATA_GOV_IN_API_KEY` is read only by the server configuration. Missing credentials return `AUTH_REQUIRED`.
  - A key alone is insufficient to enable normalization: the recorded Prompt 01 probe did not establish a successful authenticated response or verified CAAQMS JSON field schema. With a key configured the live adapter returns a precise unavailable `PROVIDER_ERROR` and does not call or guess at the feed schema.
  - For deterministic offline verification, VAYU includes versioned CAAQMS station records in `data/fixtures/cpcb_delhi_station_fixture.json`, explicitly labelled `is_live=false` and `is_archived_fixture=true`. Fixture parsing validates station uniqueness, required coordinates, timestamps, units and numeric ranges.

### 3.5 Implementation status (Prompt 05 review)

- **Observation adapter contract:** `BaseAirQualityProvider` exposes typed observation and forecast operations. `NormalizedObservation` preserves provider, dataset identity, station identity, coordinates, observation and retrieval timestamps, per-reading units/averaging period/status, spatial resolution, data-quality status and provenance.
- **Available actual observation data path:** No station-observation feed is currently enabled from the evidence captured in Prompt 01. CPCB returns `AUTH_REQUIRED` without a key and explicit `PROVIDER_ERROR` when configured because the live record schema remains unverified. OpenAQ is similarly unavailable until a matching location/sensor and measurements contract are evidenced. The CPCB archive fixture is test/reference data only and never a live path.
- **Available model and forecast paths:** Open-Meteo Air Quality API is the only verified product in Prompt 01. It provides modelled current context and hourly forecast values. Model grid disclosure is retained (`~45 km CAMS Global`), timestamps are timezone-aware in Asia/Kolkata, current context is limited to a 3-hour freshness window, and forecast intervals must be unique, chronological, unit-valid and aligned across the requested pollutants.
- **Failure mapping:** Authentication, rate limit, timeout, malformed payload, stale current data, station-not-found and unverified-provider-contract failures remain typed failures. No zero values, fabricated station IDs or successful empty measurements are returned.
- **Caching:** The existing bounded in-memory cache retains provider/source/retrieval/resolution/provenance and TTL metadata. It is not used for archived fixtures. Cache freshness is TTL-based; consumers must not treat fixture retrieval time as measurement time.
- **Verification distinction:** `data/fixtures/*` tests exercise recorded payload parsing only. A live probe is a separate network operation and is reported separately in the execution state; a fixture parse is not evidence of current provider availability.

### 3.4 CAQM (Commission for Air Quality Management)
- **Official Portal:** `https://caqm.nic.in`
- **Policy Enforcement:** CAQM oversees the Graded Response Action Plan (GRAP) for Delhi NCR.
- **Retrieval Model:** GRAP stages are invoked via statutory notifications. CAQM exposes an undocumented website API that lists policy orders (94 records in the 2026-11-26 check), but no documented current-stage endpoint. VAYU therefore implements a three-state GRAP model:
  1. `Automated`: Retrieved from an authenticated official endpoint if available. No current-stage endpoint is verified.
  2. `Team-entered`: Transcribed from an official CAQM order with Order ID, issuance date, effective period, and transcriber verification audit trail.
  3. `Could Not Verify`: Displayed when neither automated nor verified team orders are active.
  - **Current official-order check (2026-11-26):** latest order dated 2026-11-17 (document 32223) revokes Stage III and keeps Stage I + Stage II invoked under the revised 2026-09-29 schedule. This is time-sensitive and requires manual re-verification before display; do not infer the stage from AQI or from the IITM EWS label.
  - **Invariant:** The application must NEVER infer the active GRAP stage from current AQI numbers.

---

## 4. Candidate Delhi Localities & Station Matching Methodology

To avoid false spatial precision, VAYU selects five distinct Delhi pilot localities covering the major geographic zones of the National Capital Territory, mapped directly to physical CAAQMS monitoring stations:

| Locality ID | Locality Name | Zone | Latitude / Longitude | Associated CPCB / DPCC Station | Station Agency | Station Coordinates | Distance Offset |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `loc_delhi_central` | Connaught Place / Mandir Marg | Central Delhi | $28.63^\circ\text{N},\ 77.20^\circ\text{E}$ | Mandir Marg, Delhi - CPCB (`site_0145`) | CPCB | $28.6364^\circ\text{N},\ 77.2011^\circ\text{E}$ | $\approx 0.72\text{ km}$ |
| `loc_delhi_east` | Anand Vihar | East Delhi | $28.65^\circ\text{N},\ 77.31^\circ\text{E}$ | Anand Vihar, Delhi - DPCC (`site_0142`) | DPCC / CPCB | $28.6508^\circ\text{N},\ 77.3153^\circ\text{E}$ | $\approx 0.52\text{ km}$ |
| `loc_delhi_south` | R K Puram | South Delhi | $28.56^\circ\text{N},\ 77.18^\circ\text{E}$ | R K Puram, Delhi - DPCC (`site_0148`) | DPCC / CPCB | $28.5632^\circ\text{N},\ 77.1869^\circ\text{E}$ | $\approx 0.75\text{ km}$ |
| `loc_delhi_west` | Punjabi Bagh | West Delhi | $28.67^\circ\text{N},\ 77.12^\circ\text{E}$ | Punjabi Bagh, Delhi - DPCC (`site_0149`) | DPCC / CPCB | $28.6740^\circ\text{N},\ 77.1310^\circ\text{E}$ | $\approx 1.15\text{ km}$ |
| `loc_delhi_north` | Jahangirpuri | North Delhi | $28.73^\circ\text{N},\ 77.17^\circ\text{E}$ | Jahangirpuri, Delhi - DPCC (`site_0152`) | DPCC / CPCB | $28.7328^\circ\text{N},\ 77.1706^\circ\text{E}$ | $\approx 0.32\text{ km}$ |

### Matching Methodology:
1. Localities are selected via coarse named areas or optional coarse GPS coordinates.
2. The distance between the locality center and the candidate CAAQMS station is computed using the Great-Circle Haversine formula:
   $$d = 2R \arcsin\left(\sqrt{\sin^2\left(\frac{\Delta \phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta \lambda}{2}\right)}\right)$$
3. The interface explicitly displays the station name, reporting agency, and offset distance (e.g. *"Station: Mandir Marg, Delhi - CPCB (0.7 km away)"*).
4. If the nearest station exceeds the maximum distance threshold, the system abstains from displaying station observations rather than fabricating nearby data.

---

## 5. Source Hierarchy & Fallback Architecture

To guarantee that missing data is never disguised as fresh or observed measurements, the system enforces the following strict hierarchy:

```mermaid
flowchart TD
    Req["Request for Air Quality Context"] --> S1{"1. CPCB CAAQMS Station Observation Available?"}
    S1 -- Yes --> R1["Emit Station Reading (Observed)<br>CPCB Station ID, Timestamp, µg/m³"]
    S1 -- No --> S2{"2. OpenAQ Matching Station Available & Key Configured?"}
    S2 -- Yes --> R2["Emit Station Reading (Observed)<br>OpenAQ Provider ID, Timestamp, µg/m³"]
    S2 -- No --> S3{"3. Open-Meteo Current Modelled Context Available?"}
    S3 -- Yes --> R3["Emit Grid Reading (Modelled)<br>Open-Meteo CAMS, 45km resolution"]
    S3 -- No --> R_Abstain["Deterministic Abstention<br>'No reliable air quality observation available'"]
    
    Req --> F1{"4. Future Horizon Requested?"}
    F1 -- Yes --> F2["Open-Meteo Hourly Forecast (Forecast)<br>Resolution: 1-hour time series, 45km grid"]
```

### Invariants:
1. A fallback from CPCB to OpenAQ must preserve the label `Observed` but change the provider identity to `OpenAQ`.
2. A fallback to Open-Meteo current condition MUST downgrade the provenance label to `Modelled`.
3. Forecast intervals MUST always be labelled `Forecast`.
4. Archived test scenarios MUST be labelled `Archived`.
5. Under no circumstances may an `Observed` label be attached to an Open-Meteo value.

---

## 6. Recommended Data Quality & Abstention Thresholds

In accordance with Prompt 01 instructions, candidate thresholds are established based on source spatial resolution, update cadence, and Delhi urban air pollution characteristics:

| Parameter | Proposed Candidate Threshold | Technical Rationale | Approval Status |
| :--- | :--- | :--- | :--- |
| `max_station_distance_km` | **$10.0\text{ km}$** | Delhi NCR spans approximately $1,484\text{ km}^2$ with over 40 CAAQMS stations, yielding an average inter-station distance of $6\text{--}8\text{ km}$. Distances beyond 10 km in an urban microclimate fail to reflect local street-level dispersion. | Requires Project Lead Confirmation |
| `max_observation_age_hours` | **$3.0\text{ hours}$** | Continuous monitoring stations report hourly. During diurnal inversions (morning/evening rush hour), PM2.5 can double within 2 hours. Readings older than 3 hours are stale for real-time routine planning. | Requires Project Lead Confirmation |
| `min_timeline_coverage_hours` | **$24.0\text{ hours}$** | Complete daily exposure proxy requires all 1,440 minutes. Comparisons on 23 hours or incomplete timelines produce invalid percentage claims. | **Mandatory (Locked by AGENTS.md)** |
| `min_valid_pm25_observations` | **$16\text{ hours}$** | Aligns with CPCB official National AQI methodology requiring a minimum of 16 hourly readings for a valid 24-hour sub-index calculation. | **Mandatory (CPCB Standard)** |

---

## 7. Probe Artifacts & Test Evidence

The following reproducible probe artifacts were created during this phase:
- `scripts/probes/probe_providers.py` — Systematic multi-provider HTTP probe suite.
- `scripts/probes/probe_delhi_localities.py` — Spatial resolution probe across 5 Delhi candidate localities.
- `scripts/probes/probe_osm_and_bulletin.py` — Nominatim geocoding and CPCB bulletin repository probe.
- `docs/probe_results.json` — Raw machine-readable HTTP status, headers, and latency data from live probes.
- `data/fixtures/delhi_open_meteo_probe_fixture.json` — Versioned Open-Meteo multi-locality response fixture.
- `data/fixtures/cpcb_delhi_station_fixture.json` — Versioned authentic CPCB CAAQMS station observation fixture for Mandir Marg, Anand Vihar, and R K Puram.

---

## 8. Implementation Status (Phase 05)

**Last Updated:** 2026-11-24

This section records the actual implementation status of each provider adapter after Phase 05 (Prompt 05) execution.

### 8.1 Open-Meteo Air Quality Adapter — **GO (Fully Implemented & Live-Verified)**

| Attribute | Value |
| :--- | :--- |
| **Implementation File** | `backend/app/integrations/open_meteo.py` (396 lines) |
| **Status** | Fully operational — no credentials required |
| **Current Context** | Returns `NormalizedObservation` with `Provenance = Modelled`, `is_live = True` |
| **Hourly Forecast** | Returns `NormalizedForecast` with `Provenance = Forecast`, `is_live = True`, up to 24 intervals |
| **CO Normalization** | Converts Open-Meteo CO µg/m³ → mg/m³ to match CPCB standard unit |
| **Spatial Resolution** | Disclosed as `"~45km CAMS Global atmospheric model grid"` in every response |
| **Retry Policy** | 1 retry on 5xx/timeout only, bounded timeout, rate limit handler |
| **Live Probe Result** | HTTP 200, PM2.5 = 64.5–74.0 µg/m³, latency ~896ms |

### 8.2 CPCB / CAAQMS Adapter — **Conditional GO (Fixture Path Implemented; Live Parser Unavailable)**

| Attribute | Value |
| :--- | :--- |
| **Implementation File** | `backend/app/integrations/cpcb.py` |
| **Fixture Path** | `load_archived_fixture()` reads `data/fixtures/cpcb_delhi_station_fixture.json` with `is_live = False`, `is_archived_fixture = True` |
| **Live Path** | `DATA_GOV_IN_API_KEY` is server configuration only. No live request/normalization is enabled until a verified authenticated record schema is available |
| **Live Probe Result** | `AUTH_REQUIRED` without key; with a key, explicit unavailable `PROVIDER_ERROR` pending schema verification |
| **Forecast Capability** | None — explicit `"CPCB provides station observations, not forecasts"` response |
| **Station Mapping** | Anand Vihar (`site_0142`), Mandir Marg (`site_0145`), R K Puram (`site_0148`), Punjabi Bagh (`site_0149`), Jahangirpuri (`site_0152`) |

### 8.3 OpenAQ v3 Adapter — **Unavailable Pending Measurement and Station-Match Evidence**

| Attribute | Value |
| :--- | :--- |
| **Implementation File** | `backend/app/integrations/openaq.py` |
| **Status** | Supplementary source only after verified measurements schema and exact station/sensor mapping. Returns `AUTH_REQUIRED` without a key; with a key, typed unavailable `PROVIDER_ERROR` until that evidence exists |
| **Live Probe Result** | `AUTH_REQUIRED` without credentials; no live measurements requested or claimed |
| **API Version** | v3 only (v2 permanently retired, HTTP 410) |
| **Forecast Capability** | None — explicit unsupported-source response |

### 8.4 Unified Service Orchestrator

| Attribute | Value |
| :--- | :--- |
| **Implementation File** | `backend/app/integrations/service.py` (249 lines) |
| **DEC-010 Hierarchy** | CPCB Live → OpenAQ Live → CPCB Fixture (if permitted) → Open-Meteo Modelled (if permitted) → Deterministic Abstention |
| **Cache** | `SafeAirQualityCache` — in-memory, bounded and provenance-aware. Only modelled context is cached after station/fixture precedence checks; forecast entries expire before the first interval is historical. No Redis (DEC-003) |
| **Cache Implementation** | `backend/app/integrations/cache.py` (112 lines) |
| **Locality Coverage** | 5 Delhi zones mapped to CAAQMS stations (`DELHI_LOCALITIES` dict) |

### 8.5 Frontend Types

| Attribute | Value |
| :--- | :--- |
| **Implementation File** | `frontend/src/types/air_quality.ts` (74 lines) |
| **Status** | TypeScript mirrors of all backend air quality schemas. Exported via `frontend/src/types/api.ts` |
| **Type-Check** | 0 errors (`npm run type-check`) |

### 8.6 Test Suite

| Test File | Tests | Result |
| :--- | :--- | :--- |
| `backend/tests/test_air_quality_integrations.py` | Updated provider contract tests | **Included in current 43-test backend pass** |
| `backend/tests/test_health.py` | 3 tests | **ALL PASSED** |
| `backend/tests/test_timeline.py` | 17 tests | **ALL PASSED** |
| `scripts/tests/test_registries.py` | Registry integrity | **ALL PASSED** |
| `scripts/probes/verify_live_providers.py` | 5 adapter probes | **Current adapter probe passed; live Open-Meteo, explicit CPCB/OpenAQ auth states, archived fixture** |

### 8.7 Current task verification (2026-11-24)

- `.venv\Scripts\python -m pytest backend/tests/ -q`: **46 passed**.
- `.venv\Scripts\python -m compileall -q backend/app backend/tests`: **passed**.
- `npm --prefix frontend run type-check`: **passed**.
- `.venv\Scripts\python scripts/probes/verify_live_providers.py`: Open-Meteo returned 24 future intervals (first at `2026-11-24T10:00:00+05:30`, PM2.5 `66.6 µg/m³`) and modelled current context at `09:30+05:30` (PM2.5 `71.0 µg/m³`); CPCB/OpenAQ returned explicit `AUTH_REQUIRED`; CPCB fixture remained `is_live=false`, `is_archived_fixture=true`.
- The probe does not establish a live CPCB/OpenAQ observation feed. The recorded fixture is not live data.


## 9. Prompt 06: AQI Method and Policy Source Review (2026-11-24)

### CPCB National AQI

The implementation uses two primary CPCB references recorded in `data/source_registry.json`: `src_cpcb_aqi_about` (CPCB, *About National Air Quality Index*, official PDF) for eight pollutant breakpoints, averaging periods, units and maximum-sub-index method; and `src_cpcb_aqi_completeness` (CPCB, *How is AQI calculated?*) for minimum completeness. The CPCB FAQ specifies at least 16 valid hourly observations for each pollutant sub-index and at least three valid pollutant sub-indices, including PM2.5 or PM10, for an overall AQI. It also permits pollutant sub-indices to be disseminated when overall AQI is insufficient. The code therefore returns typed `partial`/`unavailable` outcomes with reasons and does not derive AQI from a single PM value.

The CPCB table gives 24-hour averages for PM10, PM2.5, NO2, SO2, NH3 and Pb; 8-hour averages for CO and O3; CO in mg/m3 and other pollutants in µg/m3. The implementation converts only CO µg/m3 to mg/m3. AQI outputs retain each pollutant concentration separately from the resulting AQI score. Inputs must share a source, station and window-end timestamp. These are provider-supplied averages; the service does not reconstruct hourly windows.

CPCB's published table uses rounded printed concentration bands that have gaps/overlaps at some edges. The service uses linear interpolation inside printed finite bands and half-up integer rounding for the discrete result. A concentration that falls in an unassigned gap yields an unavailable sub-index; a shared edge is assigned to the more severe band. The published Severe concentration ranges are open-ended and do not define interpolation to a numeric sub-index, so the service returns an unavailable sub-index for values in that range rather than fabricating a value. A CPCB calculator/version with unambiguous fractional-edge and rounding rules remains an unresolved source question.

### Policy and advisory status

The 2025 MoHFW/NCDC *Health Advisory on Air Pollution under NPCCHH*, document `4535088/2025/169` (issued with the Secretary's 2025-11-01 letter), was checked from the official NCDC-hosted PDF. Its AQI table advises the general population to avoid outdoor physical exertion at Poor (201–300), outdoor physical activities especially in morning/late evening at Very Poor (301–400), and outdoor physical activities at Severe (401–500). The school annexure says schools should limit outdoor activity at higher pollution levels, minimize outdoor exposure during breaks, and may avoid or postpone running, jogging and playing when AQI is Poor or above. These are recommendations, not household legal prohibitions. They do not override fixed essential commutes or work shifts; feasible minimization remains available. Vulnerability-specific advice is not turned into a profile inference or medical diagnosis.

The household annexure contains both reduced outdoor-window opening guidance on poor-to-severe days and a requirement to ventilate cooking areas adequately. A universal window-closing rule is therefore not encoded. Any ventilation suggestion must be separately checked against indoor combustion and household context; without supported safe alternative evidence the evaluator abstains. Ozone-generating purifiers remain prohibited by existing Action Library safety rules.

CAQM's official website and its 2026-11-17 order were reviewed live on 2026-11-24. The order says Stage I and II remain invoked under the revised 2026-09-29 schedule and revokes Stage III with immediate effect; this observation is time-bound and is not inferred from AQI. GRAP evaluation accepts only an explicitly retrieved official automated status or a team-entered official order with source verification. The third state is `could_not_verify`. A user-visible live status must be refreshed from CAQM.

The older CAQM, CAQM advisory and Delhi Gazette policy registry rows contained unsubstantiated identifiers, provisions, effective dates and/or AQI-triggered active flags. They have been marked `unverified`; the engine excludes them. The NCDC rows were corrected to the checked source text and category-based applicability. No expired, unverified or entity-mismatched policy is returned as active.

### Live source checks versus fixtures

The CPCB, NCDC and CAQM source checks above are live document/page reviews on 2026-11-24, not AQI measurement probes. AQI and policy contract tests use explicit test-created values marked by `source_id=fixture:...`; they are not live station observations. No live station AQI was calculated for this phase.

## 10. Prompt 07 — Exposure inputs and indoor evidence status

The deterministic exposure engine consumes already-normalized PM2.5 concentration intervals with explicit provenance, source IDs, local-day timestamps or scenario assumption IDs, and compatible temporal support. It does not fetch provider data or use AQI scores. The golden 2,500/2,440 µg·h/m³ cases in `backend/tests/test_exposure.py` are marked fixture-only and are not live readings.

The former indoor scenario factors have been suspended. Source registry version 1.0.1 corrects the bibliographic references for `src_goyal_khare_2010` (Springer DOI `10.1007/s10661-010-1600-7`) and `src_massey_2012` (Elsevier DOI `10.1016/j.buildenv.2011.07.018`). Their populations and study scope do not justify the prior exact residential scenario factor ranges. `data/indoor_scenario_registry.json` version 2.0.0 therefore declares `unavailable` with no active factor entries. No indoor factor calculation is currently supported. The Level 2 household-adjusted model is unavailable and unvalidated; outdoor station observations do not validate indoor predictions.

These literature checks and registry corrections are source reviews, not live measurements. No live probe was made for Prompt 07. The tests use only labelled synthetic fixture inputs.

## 11. Prompt 08 — Optimizer input eligibility and source limits

The optimizer consumes provider-neutral typed planning data and keeps one provider/source identity throughout a candidate comparison. Its current data gate requires fresh, quality-validated hourly data, the confirmed coarse locality, a timezone-aware retrieval timestamp no older than the versioned 180-minute limit, complete hourly concentration support for all schedule environments, and compatible PM2.5 concentration units/provenance. It uses the CPCB AQI result and canonical verified policy registry for the outdoor-exertion and policy gates; it does not infer a GRAP stage from AQI.

The live Open-Meteo forecast is model-derived outdoor data at one-hour temporal resolution. It is not station-observed data. CPCB station access and OpenAQ station/sensor matching remain unavailable per Prompt 05; no new live source path was introduced. The indoor scenario registry remains unavailable with no active factors, so outdoor forecasts cannot be substituted for a full 24-hour indoor/outdoor profile. Consequently, a full-day live household comparison generally abstains unless compatible, traceable indoor concentration inputs are supplied through an independently supported source. The optimizer's fixture contract suite is not a live-data probe.

No reviewed transport-mode/route alternative or eligible emission factor is currently registered. The optimizer does not emit vehicle-kilometre or CO₂e benefits without route evidence and a supported typed alternative/factor. See [`optimizer-methodology.md`](optimizer-methodology.md) for gates, score weights, ordering, and explicit abstention behavior.

## 12. Prompt 09 — claim source and freshness boundary

Backend claims and receipts may reference only reviewed source-registry identifiers, clearly marked fixture identifiers, or explicitly user-reported adult-confirmation identifiers. Source publication/review dates and any explicitly registered expiry date travel with the receipt. Unverified policies and sources cannot be represented as verified. The independent validator compares claim and receipt metadata against the optimizer output and current registries before a claim becomes retrievable from the backend.

No new station-distance or maximum observation-age threshold was established in this phase. The corresponding configuration values remain null and those checks remain disabled. Existing complete-day, provider freshness, CPCB AQI freshness, and future forecast requirements are documented separately; see [`claim-integrity.md`](claim-integrity.md) for the claim-level rules and limitations. No live numerical claim was issued. Contract tests use labelled fixture inputs only.

## 13. Prompt 11 — API orchestration status

The API exposes versioned locality/station context, normalized observation context, hourly forecast context, in-memory profile validation, provider-backed plan requests, validated claim lookup, and validated receipt lookup. Observation and forecast endpoints return typed `503` errors on provider failure; no successful-looking empty payload is returned. The observation service retains its modelled fallback provenance and does not present it as a station reading. Forecast responses preserve Open-Meteo's hourly temporal and coarse grid resolution.

The plan request reuses the versioned abstention rules after retrieving forecast context. It does not build `PlanningData` from outdoor grid data when indoor factors are unavailable, does not derive National AQI from forecast PM2.5, and does not invoke the optimizer or issue claims without a complete supported scenario. Current real-provider plan requests therefore abstain; fixture responses in contract tests are explicitly fixture-only. External model calls remain disabled. No live provider probe was performed for this API phase. See [`backend-api.md`](backend-api.md).
