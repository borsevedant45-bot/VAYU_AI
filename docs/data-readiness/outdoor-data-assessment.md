# Outdoor Data Assessment — Prompt 11C

**Date:** 2026-11-26 (IST)  
**Scope:** Outdoor concentrations available for the Delhi pilot and their fitness for the deterministic 24-hour exposure proxy  
**Evidence:** `docs/data-readiness/provider-probe-results.json`, `docs/data-readiness/open-meteo-spatial-grid.json`, `docs/evidence-methodology.md`, live probes

## Status summary

| Dimension | Status | Reason |
| --- | :---: | --- |
| Outdoor observation inputs | **BLOCKED** | No authenticated CPCB/DPCC or OpenAQ station observation is available; the only live values are Open-Meteo model output. |
| Outdoor forecast inputs | **CONDITIONAL** | Open-Meteo returns a usable hourly series and 24-hour coverage, but it is CAMS Global model output at roughly 45 km, with unresolved native cadence and commercial-licence limits. |
| Temporal profile completeness | **CONDITIONAL** | The API returned 72 hourly intervals and the 24-hour planning window is present, but native hourly resolution is not established and quality assurance is unknown. |
| Spatial suitability | **BLOCKED** | Five Delhi locality requests produced only two unique hourly PM2.5 series; locality-level differentiation is not supported. |

## What is actually available

### Live modelled data

The Open-Meteo air-quality API returned 72 hourly intervals covering `2026-11-25T00:00` through `2026-11-27T23:00` IST. At 07:48 IST the current modelled PM2.5 value was `163 µg/m³`, last updated at 07:30 IST (18 minutes old). This is inside the optimizer's 180-minute retrieval-age limit.

Provenance is:

- **Current conditions:** `Modelled`.
- **Future values:** `Forecast`.
- **Not:** a CPCB or DPCC monitoring-station observation.
- **Not:** a verified local measurement.

The model is CAMS Global, approximately `0.4°` (`~45 km`) over Delhi. Open-Meteo's documented `11 km` resolution applies to CAMS Europe, not this domain.

### Historical modelled data

The historical probe returned 576 hourly PM2.5/PM10 values for `2026-11-01` through `2026-11-24`; all returned values were non-null. These are model-history values, not reconstructed station observations and not a substitute for a station record.

### Archived CPCB fixture

`data/fixtures/cpcb_delhi_station_fixture.json` contains three station snapshots with aggregate averaging periods. It is archived/replay evidence only. It must never be presented as a live observation, and it does not establish a current station mapping.

### What is absent

- Authenticated CPCB CAAQMS observations.
- Authenticated OpenAQ measurements and a verified Delhi station/sensor mapping.
- A station-level PM2.5/PM10 series with pollutant units and averaging periods suitable for National AQI calculation.
- Locality-specific outdoor concentration fields.
- A verified native hourly model cadence for CAMS Global.

## Temporal assessment

### Coverage

The 72-hour forecast/current response covers the entire 24-hour planning day plus adjacent days. A complete 24-slot timeline can therefore be populated without fabricating gaps **if** the returned series remains complete at the time of the plan.

Coverage alone is insufficient. The probe did not establish:

- that every returned value is quality-assured;
- that the model's native time step is 60 minutes;
- that interpolation has not introduced artificial hourly detail;
- that the series has station-level accuracy for a Delhi household.

### Cadence conflict

Open-Meteo's air-quality documentation has described CAMS Global as natively `3-hourly` and interpolated to hourly; the `open-meteo/open-data` table has described an hourly cadence and a different availability date. The API emits hourly values, but the underlying native cadence is unresolved.

**Consequence:** the 72-value series may satisfy the optimizer's slot-count requirement without satisfying the scientific requirement for genuinely verified 60-minute resolution. It must not be labelled “verified hourly monitoring data.”

### 24-hour construction

For a future plan, a 24-hour series can be built from the returned intervals with:

- explicit `source`, `provider`, `retrieved_at`, `observed_at`/`valid_at`, `pollutant`, `unit`, `latitude`/`longitude`, `spatial_resolution`, `provenance`, `is_fixture`, and `quality_status`;
- no silent gap filling;
- no blending of model and station provenance in one unlabelled series;
- separate reporting of the trip window and the full-day concentration-time proxy.

This is a **modelled 24-hour context**, not a validated household exposure assessment.

## Spatial assessment

Five Delhi coordinates were requested. The probe received five responses but only **two unique PM2.5 hourly series**; four of five were identical and the south Delhi series differed slightly.

That is evidence of grid-cell coarseness, not evidence of local air quality. It is not scientifically defensible to:

- present the differences as neighbourhood exposure;
- assign a different model series to a household because its coordinates differ;
- claim that moving a trip between two nearby localities changes exposure in the way the model output suggests.

**Consequence:** spatial suitability is **BLOCKED** for a locality-specific plan. A single city-context series with an explicit `~45 km` model-grid disclosure is the maximum supportable use.

## Data-quality and provenance requirements

Every outdoor value used downstream must preserve:

| Field | Required treatment |
| --- | --- |
| Provider | `open-meteo` or the named station provider |
| Source | API endpoint or fixture identifier |
| Provenance | `Observed`, `Forecast`, `Modelled`, `User-reported`, or `Verified` |
| Pollutant | PM2.5 or PM10, with no unspecified “AQI” substitution |
| Unit | `µg/m³` for particulate matter |
| Timestamp | Timezone-aware retrieval and validity times |
| Spatial resolution | `~45 km` for CAMS Global; station metadata where applicable |
| Quality status | Unknown / validated / stale / missing; never silently “good” |
| Fixture flag | Explicit for archived data |
| Freshness | Retrieval age and TTL; stale state must be visible |

Open-Meteo model values must never be labelled `Observed` or `Verified`. The product uses `Verified` only for independently supported outcomes, not for MVP model output.

## AQI implications

The outdoor series contains PM2.5 and PM10, but a National AQI cannot be asserted from PM2.5 alone. The official CPCB method requires the worst sub-index across a minimum of three pollutants, including either PM2.5 or PM10, with minimum 16 hours of data and the prescribed averaging periods. The current Open-Meteo response was not shown to contain the full pollutant set required for a valid National AQI.

Do not:

- calculate National AQI from PM2.5 only;
- label an Open-Meteo model value as a CPCB station AQI;
- infer GRAP from an AQI category without an official order.

## Decision

- **Outdoor observation inputs:** **BLOCKED**.
- **Outdoor forecast inputs:** **CONDITIONAL**, limited to city-scale modelled context with explicit non-station disclosure.
- **Temporal profile completeness:** **CONDITIONAL**, subject to the cadence conflict and quality caveats.
- **Spatial suitability:** **BLOCKED** for locality-level use.

The deterministic engine can construct a 24-hour outdoor context from Open-Meteo for feasibility-style demonstration. It cannot claim a validated household exposure comparison on that basis.

## Required follow-up

1. Resolve the CAMS Global native-cadence conflict with an authoritative source.
2. Re-run `scripts/probes/probe_open_meteo_spatial.py` when the model, coordinate set or planning use changes; the current five-locality artifact is complete.
3. Obtain authenticated CPCB and OpenAQ data and verify station/sensor, units, averaging periods, cadence, and licence.
4. Define a quality-status field and stale-data policy for every outdoor value.
5. Keep model, forecast, station, and fixture provenance visibly separate in the API and UI.
6. Re-run live probes before any release claim.
