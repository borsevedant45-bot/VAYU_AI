# Prompt 16B Scientific Integrity Audit

**Date:** 2026-11-25

## Observed application behavior

The production preview displayed model-derived current PM2.5 distinctly as **Modelled**, a separate **Forecast** interval, the provider/source, model/retrieval timestamps, approximately 45 km CAMS grid resolution, and quality labels. It did not describe those values as Mandir Marg station measurements. India National AQI and current GRAP were explicitly unavailable/unverified. The plan section required a confirmed routine and did not show a generated alternative. Indoor estimates and coordinator/transport services were visibly unavailable.

The displayed live provider values are a preview observation only; they were not independently compared with an authoritative monitor or verified against current CPCB policy during this audit. They are not reproduced as claims in this report.

## Historical evidence inspected

- `data/fixtures/delhi_open_meteo_probe_fixture.json`: **49,727 bytes**, five Delhi locality records, Open-Meteo Air Quality API/CAMS Global / ECMWF model provenance, capture retrieved 2026-11-24. For central Delhi, Mandir Marg (`site_0145`) is only a mapped station reference; about 45 km gridded output is not a station observation. The stored replay records support 15 aligned intervals for 2026-11-24 after original retrieval and 24 hourly intervals for 2026-11-25.
- `data/fixtures/cpcb_delhi_station_fixture.json`: **5,389 bytes**, three snapshots at 2026-11-23 16:00 +05:30 with aggregate averaging periods; not sufficient for hourly completeness and not used to complete the replay.

Replay reuses the Open-Meteo normalizer and is explicitly `REPLAY / HISTORICAL DATA`. It always deterministically abstains. No household environment profile, reviewed indoor factor, validated lower/central/upper scenario, complete AQI/policy decision or proposed schedule exists in these archives. The replay cannot support validated exposure calculations, claims, receipts or a household plan.

The action library evidence status is source-checked, not expert-reviewed or a claim of current applicability. Indoor concentration registry is empty/unavailable; model status remains Unvalidated. No CO2e/vehicle-kilometre claim is supported by an emission factor.

## Integrity conclusion

No unsupported numerical impact claim or validated plan was observed in the reviewed UI or historical response contract. Prompt 11B remains **BLOCKED**. This is a code/fixture review, not a live scientific validation study or external source-policy re-review.
