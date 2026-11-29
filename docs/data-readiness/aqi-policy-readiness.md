# AQI and GRAP Policy Readiness — Prompt 11C

**Date:** 2026-11-26 (IST)  
**Scope:** National AQI availability and current GRAP verification for the Delhi pilot  
**Status:** National AQI **BLOCKED**; current GRAP **CONDITIONAL** (manual official verification only)

## Status summary

| Item | Status | Basis |
| --- | :---: | --- |
| National AQI calculation | **BLOCKED** | No authenticated multi-pollutant station series with 16 valid hours per pollutant; Open-Meteo probe established PM2.5/PM10 only. |
| Current GRAP verification | **CONDITIONAL** | Official CAQM order list confirms Stage I + Stage II and Stage III revocation as of 2026-11-17; no automated current-stage API; manual recheck required. |
| Policy activation from registry | **BLOCKED** for GRAP | GRAP registry rows are `unverified` and lack `aqi_categories`; `policy_rules_from_registry` skips them. |
| NCDC advisory activation | **PASS** for advisory scope | Three NCDC rows are `official_source_checked` and have AQI categories. |
| AQI-derived GRAP inference | **PROHIBITED** | GRAP status must come from a CAQM order, never from an AQI category or EWS label. |

## National AQI

### Official method

The CPCB method captured in `backend/app/services/aqi.py` follows these gates:

- eight pollutants with published concentration breakpoints;
- 24-hour averaging for PM10, PM2.5, NO2, SO2, NH3 and Pb;
- 8-hour averaging for CO and O3;
- at least 16 valid hours per pollutant;
- at least three valid pollutant sub-indices;
- at least one valid PM2.5 or PM10 sub-index;
- the worst valid sub-index determines the overall AQI.

The implementation correctly uses **either** PM2.5 or PM10 for the particulate gate, not both. Individual sub-indices may be available when an overall AQI is not.

### What is available

- Open-Meteo returned PM2.5 and PM10 model series.
- The probe did not establish an authenticated station record, a 16-hour valid-hour count, or the full pollutant set needed for an overall National AQI.
- The archived CPCB fixture is non-live and has aggregate averaging periods; it is not a substitute for current station data.
- No authenticated CPCB or OpenAQ station/sensor mapping is available.

### Consequence

A PM2.5 **sub-index** may be computable from a complete 24-hour series, but it is not an overall National AQI. The UI must not display an “AQI” number as if it were the CPCB National AQI when the input is PM2.5-only or model-derived.

**National AQI readiness: BLOCKED.**

### Data-quality gates that must remain

- Do not average a shorter window and label it a 24-hour AQI.
- Do not treat 8-hour CO/O3 as 24-hour values.
- Do not use a single pollutant to produce an overall AQI.
- Do not use modelled Open-Meteo values as station observations.
- Do not replace missing hours with interpolated values to pass the 16-hour gate.
- Preserve station, pollutant unit, averaging period, window end, valid-hour count, and source for every sub-index.

## GRAP current status

### Official verification

A read-only query to the CAQM website API on 2026-11-26T02:29:53Z (`07:59:53` IST) returned 94 GRAP order records. The latest order is dated **2026-11-17**:

> Revocation of actions under Stage III (“Severe” category, AQI 401–450) of GRAP and intensifying actions under Stage I & II.

The order states that Stage I and Stage II remain invoked under the revised GRAP schedule dated 2026-09-29. The relevant sequence is:

| Stage | Order date | Document | Current effect |
| --- | --- | --- | --- |
| Stage I | 2026-10-21 | 21668 | Invoked; remains in force per 17.11.2026 order |
| Stage II | 2026-11-02 | 25831 | Invoked; remains in force per 17.11.2026 order |
| Stage III | 2026-11-06 | 27974 | Revoked on 2026-11-17 |

No later GRAP order was present in the official list at retrieval time. The team-verified state is therefore **Stage I + Stage II**, with Stage III not in force.

This conclusion is **time-sensitive** and is not a real-time feed. The CAQM endpoint is a document list, not a current-stage status API. Re-query it before any plan displays the stage, and record the order ID and retrieval time.

### Why the EWS label is not the stage

The IITM EWS page displayed `Poor - GRAP 1` at 07:00 IST on 2026-11-26. That is an AQI-category label, not a CAQM order. It does not establish the legal GRAP stage. Do not use it, or any AQI category, to infer that Stage I, II or III is active.

### Policy-engine behavior

`backend/app/services/policy.py`:

- skips every registry row whose `status` or `verification_metadata.verification_status` is not `official_source_checked`;
- skips rows without `applicability.aqi_categories`;
- deliberately does not translate legacy `aqi_range` values into policy activation;
- activates the three NCDC advisory rows when their category, jurisdiction, entity, activity and date gates match;
- returns no GRAP household constraints from the current registry.

`data/policy_registry.json` version `1.1.0` contains eight policies. The GRAP Stage I, Stage II, Stage III-schools, Advisory 18 and Delhi Gazette rows are `unverified`. The NCDC poor-AQI outdoor-exertion, ventilation and school-activity rows are `official_source_checked`.

**Consequence:** the manually verified Stage I + Stage II status is evidence for display/context and future verification. It is **not** an active GRAP policy constraint in the current deterministic evaluator.

### Manual-status gap

`backend/app/services/policy.py::grap_status` can represent:

- an automated official list of stages, if an official CAQM URL and source reference are supplied; or
- a single team-entered official order stage, if verified.

It cannot currently represent a team-entered order that simultaneously confirms two stages, and no production adapter supplies an automated current-stage list. The verification artifact is therefore not wired into the production policy decision. This is a deliberate readiness gap, not a reason to infer stage from AQI.

## Cross-checks and source status

- Official CAQM order PDF for 17.11.2026: `https://caqm.nic.in/FileUploadDomain/WebsiteDocument/GRAP/GRAP%20Orders/b91570de-8cc1-4735-8879-28f2bc1550f2.pdf` (200, application/pdf).
- Official Stage-II order: `https://caqm.nic.in/FileUploadDomain/WebsiteDocument/GRAP/GRAP%20Orders/011a2816-839f-43e5-99df-e5a4019b6bb2.pdf` (200, application/pdf).
- CPCB AQI method PDF: `https://airquality.cpcb.gov.in/ccr_docs/How_AQI_Calculated.pdf` (200, application/pdf).
- Registry URLs on `www.cpcb.nic.in` currently fail verified TLS because of an expired certificate; the working `airquality.cpcb.gov.in` copy must be used for method review.
- `src_caqm_advisory18_2026` points to a URL that returns the Angular shell, not the advisory PDF; the correct official PDF is recorded in `source-and-licence-register.md`.
- `src_delhi_gazette_2026` currently fails the TLS chain; the gazette row remains unverified.

## Decision

- **National AQI:** **BLOCKED** for live or validated household use.
- **Current GRAP:** **CONDITIONAL** — manually verified from official orders as of 2026-11-26; no automated current-stage feed; recheck before use.
- **GRAP policy activation:** **BLOCKED** — registry rows unverified and intentionally skipped.
- **NCDC advisory policy activation:** **PASS** within its advisory scope.

## Required follow-up

1. Obtain authenticated station data with at least three pollutants, including PM2.5 or PM10, and at least 16 valid hours per pollutant.
2. Preserve station, averaging period, units, valid-hour count and window end for every sub-index.
3. Keep National AQI unavailable when the gates fail; expose sub-indices separately.
4. Re-query the CAQM order list before displaying GRAP status and record the official order ID.
5. If GRAP is to become an active constraint, verify the relevant registry row, add explicit `aqi_categories` only where justified, and do not translate `aqi_range` mechanically.
6. Add a production-safe representation for a manually verified multi-stage official order, or continue to treat it as display-only.
7. Keep the EWS label and AQI categories out of the GRAP determination.
8. Re-run policy and AQI tests after any activation change.
