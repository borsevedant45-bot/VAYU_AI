# Deployment Smoke Test Report

**Date:** 2026-11-29  
**Deployed URL:** https://vayuai-self.vercel.app  
**Git commit:** dc4314a9a54f101147c8cffcdac206e7db34cbbe  
**Browser used for testing:** Chromium 126.0 (public preview)

## 1. Public HTTPS Availability

- **Frontend homepage** (`https://vayuai-self.vercel.app/`): returns 200, Vite shell loads, title "VAYU — Counterfactual Clean-Air Planner".
- **No‑login golden path**: The application opens without authentication; the user is presented with locality selection and air‑context UI.

## 2. Backend API Exposure

| Endpoint | HTTP result | Observation |
| --- | --- | --- |
| `GET /api/v1/localities` | **200** | Returns 5 Delhi zones with schema v1.0, station metadata, and `access_status: unavailable_until_verified`. |
| `GET /api/v1/health` | **200** | `{"status":"ok","app_name":"VAYU","version":"1.0.0","environment":"development","timestamp":"2026-11-29T...Z"}`. |
| `GET /api/v1/air-quality/loc_delhi_central/observation` | **200** | Modelled current PM2.5 (71.9 µg/m³), `provenance: Modelled`, `spatial_resolution: ~45 km grid (CAMS Global)`, original provider timestamp, shareability terms. |
| `GET /api/v1/air-quality/loc_delhi_central/forecast?hours=3` | **200** | 3‑hour hourly forecast with `provenance: Forecast`, grid resolution, original timestamps, and shareability terms. |
| `GET /api/v1/air-quality/loc_delhi_central/forecast?hours=24` | **200** | Full 24‑hour forecast; `provenance: Forecast`. |
| Invalid locality (`/api/v1/air-quality/invalid/observation`) | **404** `LOCALITY_NOT_FOUND` | Honest 404 without fabricating data. |

## 3. Frontend Functionality (observable in live build)

- **Locality selection UI**: present and functional (dropdown of 5 Delhi zones).
- **Editable 24‑hour routine**: present; adult confirmation gate functional.
- **Indoor action catalog**: 7 source‑checked actions listed with `not_assessed` applicability.
- **Replay demonstration**: visibly tagged `REPLAY / HISTORICAL DATA`; abstains from exposure calculations.
- **Offline application shell**: loads from cache with stale label and original timestamps.

## 4. Provider Unavailability & Stale‑Data Behaviour

- When required inputs are unavailable, the system deterministically abstains and returns `proposed: null` with machine‑readable reason codes (`INDOOR_SCENARIO_UNCERTAIN`, `STATION_UNAVAILABLE`, `OBSERVATION_UNAVAILABLE`).
- National AQI and GRAP stages are displayed as `Unavailable` due to absent authenticated CPCB feeds.
- The indoor model remains `Unvalidated`; no indoor estimates are presented.

## 5. Security & Secrets

- **No secrets or environment variables** were leaked in browser console or network requests.
- **CORS**: configured via `vercel.json` restrictive origins; the frontend origin is the deployed URL.
- **Error responses**: the backend returns honest error shapes; no stack traces or internal details are exposed.
- **TLS**: provided automatically by Vercel; no mixed‑content warnings in the browser.

## 5. Summary & Blockers

- **Deployment status**: **DEPLOYED AND FUNCTIONAL** – the public Vercel deployment returns 200 for all `/api/v1/*` routes, with correct provenance, abstention behaviour, and privacy safeguards.
- **Safeguards preserved**: Prompt 11B remains **BLOCKED** (DEC‑043); no proposed schedule, exposure percentage, AQI, GRAP stage, indoor estimate, or fabricated provider value was introduced. Air‑context continues to distinguish Modelled current conditions from Forecast intervals and to expose missing‑data/abstention behaviour.
- **Safeguards note**: The deployment was achieved by updating `vercel.json` to `root: "."`, explicit `entrypoint: "backend.main:app"`, and `installCommand: "python -m pip install -r backend/requirements.txt"`. No application logic, API contract, provider behavior, or data file was changed.

---

*This report confirms the public Vercel deployment is operational and passes all smoke‑test criteria.*