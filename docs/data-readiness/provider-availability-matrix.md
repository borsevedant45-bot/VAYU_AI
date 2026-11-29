# Provider Availability Matrix — Prompt 11C

**Date:** 2026-11-26 (IST)  
**Scope:** Delhi pilot inputs required by the deterministic planner  
**Status:** Investigation only; no production provider or API behavior changed  
**Evidence:** `docs/data-readiness/provider-probe-results.json`, `docs/data-readiness/open-meteo-spatial-grid.json`, `docs/data-readiness/caqm-grap-verification.json`

## Status vocabulary

- **PASS** — source is reachable, usable for the stated scope, and its provenance/terms are sufficiently recorded.
- **CONDITIONAL** — source is reachable or partially usable, but a stated scientific, spatial, temporal, licensing, or manual-verification limit prevents validated household planning.
- **BLOCKED** — the required source, credential, mapping, or schema is absent; no safe production input can be built.

A successful HTTP response is **not** evidence that a provider is suitable for a station observation, a household exposure estimate, or a legal-policy decision.

## Snapshot — 2026-11-26T02:18Z / 07:48 IST

| Provider / input | Endpoint or source | Auth | HTTP | What was actually obtained | Readiness |
| --- | --- | --- | :---: | --- | --- |
| Open-Meteo forecast/current | `https://air-quality-api.open-meteo.com/v1/air-quality` | None | 200 | 72 hourly intervals, `2026-11-25T00:00`–`2026-11-27T23:00`; modelled current 18 minutes old at 07:30 IST | **CONDITIONAL** — modelled CAMS Global grid, not a station |
| Open-Meteo spatial grid | Same API, five Delhi coordinates | None | 200 | 5 responses but only **2 unique** PM2.5 series; 4 of 5 identical; south Delhi differed slightly | **BLOCKED** for locality-specific exposure |
| Open-Meteo historical | `air-quality-api.open-meteo.com` archive/forecast history | None | 200 | 576 hourly PM2.5/PM10 values for `2026-11-01`–`2026-11-24`, all non-null | **CONDITIONAL** — model history, not observations |
| data.gov.in CAAQMS | `https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69` | API key | 400 | Keyless request rejected; no record schema retrieved | **BLOCKED** |
| OpenAQ v3 | `https://api.openaq.org/v3/...` | `X-API-Key` | 401 | No measurements or station/sensor mapping | **BLOCKED** |
| OpenAQ v2 | `https://api.openaq.org/v2/...` | Retired | 410 | Retired endpoint | **NO-GO** |
| CPCB CCR portal | `https://airquality.cpcb.gov.in/` | Session/internal | 200 | Public portal shell only | **CONDITIONAL** for public context |
| CPCB internal query | `/projectworkflow/client/custom/query/` | Session token | 401 | No station observation | **BLOCKED** |
| CPCB archived fixture | `data/fixtures/cpcb_delhi_station_fixture.json` | None | local | Three station snapshots with aggregate averaging periods; non-live | **CONDITIONAL** — fixture/replay only |
| CAQM website | `https://caqm.nic.in/` | None | 200 | Angular site shell; official GRAP orders accessible through discovered website API | **CONDITIONAL** |
| CAQM GRAP order list | `https://caqm.nic.in/website/api/Home/Getlatestdocumentpolicy?category=10&subcategory=18` | None | 200 | 94 order records; latest GRAP order dated `2026-11-17` | **CONDITIONAL** — manual stage verification only |
| DPCC homepage | `https://dpcc.delhigovt.nic.in/` | None | 200 | Public site shell; no structured current-GRAP record obtained | **BLOCKED** for structured policy input |
| NCDC advisory PDF | `https://ncdc.mohfw.gov.in/.../Advisory_2025.pdf` | None | 200 | Official health advisory PDF | **PASS** for advisory scope |
| CPCB AQI method PDF | `https://airquality.cpcb.gov.in/ccr_docs/How_AQI_Calculated.pdf` | None | 200 | Official AQI calculation/completeness PDF | **PASS** for method; live data still blocked |
| Open-Meteo licence | `https://open-meteo.com/en/license` | None | 200 | Data licence and service terms | **PASS** for attribution; commercial use unresolved |

## Provider details

### Open-Meteo

- **Product:** CAMS Global model output for Delhi, roughly `0.4°` (`~45 km`) resolution. The `11 km` marketing resolution applies to CAMS Europe, not Delhi.
- **Provenance:** Current condition is `Modelled`; future values are `Forecast`. Neither is a CPCB/DPCC station observation.
- **Coverage obtained:** 72 hourly intervals, including one past day and two forecast days. The 24-hour planning window is available; no null PM2.5/PM10 values were observed in the probe.
- **Freshness:** Current value at 07:30 IST was retrieved at 07:48 IST, 18 minutes old. This is inside the optimizer's 180-minute maximum retrieval age, but age alone does not make the value scientifically suitable for station-level exposure.
- **Temporal-resolution conflict:** Open-Meteo documentation has said CAMS Global is natively 3-hourly and interpolated to hourly; the `open-meteo/open-data` table has also described an hourly cadence with a different availability date. The API emits hourly values, but **native hourly resolution is not established**. Do not claim verified 60-minute native resolution until the conflict is resolved.
- **Spatial limitation:** Five requested localities collapsed to two unique hourly PM2.5 series. A locality-level exposure claim cannot be derived from this grid. `docs/data-readiness/open-meteo-spatial-grid.json`, produced by `scripts/probes/probe_open_meteo_spatial.py`, records all five localities, their response coordinates, series fingerprints and the unique-series grouping.
- **Licence:** Data are offered under CC BY 4.0 with attribution, a licence link, and notice of modifications. The free API service is separately limited to non-commercial use. Commercial/self-hosted terms remain unresolved.
- **Readiness:** **CONDITIONAL** for city-scale modelled context and feasibility context; **BLOCKED** for station observation and **BLOCKED** for locality-specific validated exposure.

### data.gov.in / CPCB CAAQMS

- The official catalogue resource is `3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69`, "Real time Air Quality Index from various locations", published 2016-08-04 and catalogue-updated 2026-11-25.
- Keyless probe returned **HTTP 400** on 2026-11-26. Earlier repository documentation records 403; that is outdated and must not be copied forward.
- No authenticated response schema, station payload, averaging-period fields, or update cadence was captured. The adapter must continue to return `AUTH_REQUIRED` without a key and must not guess the live schema.
- The catalogue page references NDSAP; the exact Government Open Data Licence terms and attribution requirements still need an official capture.
- **Readiness: BLOCKED.**

### OpenAQ

- v3 requires `X-API-Key`; keyless probe returned 401. v2 returned 410 and is retired.
- Documented limits: 60 requests/minute and 2,000/hour; HTTP 429 on exceedance; source attribution is required.
- The probe did not retrieve a measurement payload or a location/sensor ID mapped to any VAYU station. Per-station licence fields are unverified.
- **Readiness: BLOCKED** until key, payload, measurement units, station/sensor mapping, and licence are verified.

### CPCB

- The public CCR portal is reachable, but its internal query remains session-gated (`401`).
- No live station observation path is enabled. The archived CPCB fixture is a non-live reference and is never a current observation.
- The official AQI method PDF is available at the `airquality.cpcb.gov.in` URL. Some registry URLs on `www.cpcb.nic.in` currently fail verified TLS because the certificate has expired; those URL defects are recorded in `source-and-licence-register.md`.
- **Readiness: BLOCKED** for live observations; **CONDITIONAL** for fixture/replay demonstration.

### CAQM / GRAP

- The CAQM website is an Angular application. The bundle exposes a website API; it is not a documented, stable public data contract.
- `Home/Getlatestdocumentpolicy?category=10&subcategory=18` returns the GRAP order list. `Home/GetAllstagegrapData` returns generic Stage descriptions, not the currently active stage.
- The official order list retrieved on 2026-11-26 shows:
  - latest GRAP order: **2026-11-17**, revoking Stage III and stating Stages I and II remain invoked;
  - Stage I invocation: 2026-10-21;
  - Stage II invocation: 2026-11-02;
  - Stage III invocation: 2026-11-06, revoked 2026-11-17.
- No later GRAP order was present in the list at retrieval time. This supports a **team-verified current state of Stage I + Stage II**, but the endpoint is a document list, not a real-time status feed. Re-query before every use.
- The IITM EWS page displayed `Poor - GRAP 1` at 07:00 IST on 2026-11-26. That label is not a CAQM order and must not be used to infer the official stage.
- The policy registry still marks its GRAP rows `unverified` and supplies no `aqi_categories`; the policy loader skips them. Current GRAP data therefore does not activate household constraints in production.
- **Readiness: CONDITIONAL** for manually verified display/context; **BLOCKED** for automated current-stage retrieval and automated GRAP policy activation.

### DPCC

- Homepage returned 200, but no structured current-GRAP or station-observation contract was obtained.
- Use CAQM for GRAP orders. Do not treat a DPCC web page as a substitute for an order.
- **Readiness: BLOCKED** for structured policy input.

## Cross-cutting constraints

1. **Station observations are unavailable.** The only live atmospheric values obtained are Open-Meteo model values. No CPCB/DPCC/OpenAQ station observation is available for a household plan.
2. **Do not infer policy from AQI.** The current EWS label and AQI category cannot establish the GRAP stage.
3. **Do not upgrade model values to observations.** Open-Meteo current is `Modelled`; future values are `Forecast`.
4. **Do not claim native hourly or locality-level precision.** The CAMS grid and temporal-cadence conflict prevent both.
5. **Do not use cached values as fresh.** Cache records must preserve provider, source, retrieval time, TTL, and stale state.
6. **Licence is part of readiness.** Open-Meteo's free service is non-commercial; data.gov.in terms and OpenAQ per-station licences are not yet fully captured.

## Revalidation requirements

- Re-run the live probes before any release claim.
- Re-query the CAQM order list immediately before a plan that displays GRAP status; record the exact order ID and retrieval time.
- Obtain a data.gov.in key and capture a real authenticated payload before enabling CPCB live retrieval.
- Obtain an OpenAQ key and verify location/sensor/unit/licence mapping before enabling OpenAQ.
- Resolve the Open-Meteo native cadence documentation conflict.
- Re-run `scripts/probes/probe_open_meteo_spatial.py` if the Open-Meteo model, coordinate set or planning use changes; the current five-locality evidence is complete.
- Correct the broken/expired source-registry URLs documented in `source-and-licence-register.md`.

## Bottom line

The only live, machine-readable atmospheric input is **Open-Meteo modelled CAMS data**, usable for city-scale context and feasibility demonstration under disclosure. It is **not** a station observation and cannot support a validated locality-specific household exposure claim. Live CPCB/OpenAQ observations remain blocked. CAQM GRAP status is manually verifiable from official orders but not available as a reliable current-stage API.
