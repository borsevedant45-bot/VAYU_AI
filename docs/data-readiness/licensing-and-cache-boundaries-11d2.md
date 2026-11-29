# Licensing & Cache Boundaries — Prompt 11D.2

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Date:** 2026-11-27 (IST)  
**Phase:** 11D.2 — Architecture and Readiness Decisions  
**Status:** PROPOSED — NOT IMPLEMENTED  
**Scope:** Licence/terms boundaries, attribution, redistribution, cache ownership, retention and offline limits. This is an engineering review, not legal advice. No production code, registry or configuration was changed.

**Status vocabulary:** `PASS`, `CONDITIONAL`, `BLOCKED`, `UNAVAILABLE`, `UNKNOWN`, `PROPOSED`.

---

## 1. Licence vs API Terms

These are separate controls and must not be collapsed into one “licence” flag.

| Control | Governs | Examples |
|---------|---------|----------|
| Data licence | Copying, adapting, displaying, redistributing the data | CC BY 4.0, CC BY-NC-SA 3.0 IGO, statutory gazette |
| API service terms | Access method, keys, rate limits, commercial use, attribution | Open-Meteo free API non-commercial restriction |
| Access authorisation | Whether VAYU may call the provider at all | API key, registration, permission |
| Attribution | Required credit and links | Open-Meteo, WHO, CPCB |
| Redistribution | Whether derived or raw data may be shared | Licence-dependent |
| Privacy / household data | Whether personal context may be stored or shared | Device-local only by default |

**Rule:** A permissive data licence does not grant unlimited API access, and API access does not grant redistribution rights.

---

## 2. Source Licence Register

The current registry has **16 sources** at `data/source_registry.json`, version `1.0.1`. All rows are `source-checked`; none records an `expert_reviewed` reviewer. “Source-checked” means the reference was reviewed, not that legal permission was granted.

| Source ID | Title / category | Registry licence wording | Engineering status | Constraint |
|-----------|------------------|--------------------------|--------------------|------------|
| `src_cpcb_aqi_2015` | CPCB National AQI final report | Government Open Data / Public Information | CONDITIONAL | Attribution/republication conditions not formally captured |
| `src_ncdc_advisory_2025` | NCDC/NPCCHH health advisory | Government Public Health Advisory | CONDITIONAL | Static advisory use; redistribution terms not formally captured |
| `src_caqm_grap_2026` | CAQM GRAP revised schedule | Statutory Order / Public Directive | CONDITIONAL | Public order; current stage must be manually verified |
| `src_caqm_advisory18_2026` | CAQM school-sport advisory | Statutory Directive | CONDITIONAL | Jurisdiction and effective period must match |
| `src_delhi_gazette_2026` | Delhi winter-measures gazette | Official Gazette Notification | CONDITIONAL | Reproduction terms not formally captured |
| `src_who_aqg_2021` | WHO Global Air Quality Guidelines | CC BY-NC-SA 3.0 IGO | CONDITIONAL | Non-commercial; share-alike; attribution required |
| `src_goyal_khare_2010` | Classroom indoor PM study | Academic Copyright / Peer-Reviewed Research | BLOCKED for redistribution | Citation/parameter use only; no text/data republication |
| `src_massey_2012` | Residential indoor/outdoor PM study | Academic Copyright / Peer-Reviewed Research | BLOCKED for redistribution | Citation/parameter use only |
| `src_pant_delhi_2017` | Delhi commuter exposure study | Academic Copyright / Peer-Reviewed Research | BLOCKED for redistribution | Citation/parameter use only |
| `src_epa_ozone_cleaners_2020` | EPA ozone-generator guidance | US Public Domain / Scientific Reference | CONDITIONAL | Attribution good practice; static safety text |
| `src_cpcb_standards_2009` | CPCB NAAQS notification | Statutory Gazette Notification | CONDITIONAL | Official standard; reproduction terms not formally captured |
| `src_cdc_co_hazards_2022` | CDC CO safety guidance | Public Health Guidance | CONDITIONAL | Static safety text; terms not formally captured |
| `src_cpcb_aqi_about` | CPCB “About AQI” | Official CPCB methodology reference | CONDITIONAL | Method citation; no bulk reproduction |
| `src_cpcb_aqi_completeness` | CPCB AQI calculation | Official CPCB methodology reference | CONDITIONAL | Method citation; no bulk reproduction |
| `src_caqm_grap_order_2026_11_17` | CAQM order 2026-11-17 | Official government order | CONDITIONAL | Public order; date-specific |
| `src_open_meteo_data_license` | Open-Meteo data licence | CC BY 4.0 data; free API non-commercial | CONDITIONAL | Attribution; commercial/self-host unresolved |

### 2.1 Missing Registry Rows

The following providers appear in the 11C probe/mapping but have **no source-registry row**:

| Provider | Missing item | Status |
|----------|--------------|--------|
| OpenAQ v3 | Data licence, API terms, attribution | UNKNOWN |
| data.gov.in CPCB live resource | Dataset licence, API terms, attribution | UNKNOWN |
| CPCB CCR live station endpoint | Access permission, terms | UNKNOWN |
| DPCC | Terms, access permission | UNKNOWN |
| Open-Meteo commercial/self-host | Commercial plan terms | UNKNOWN |
| CAQM current-stage API | Existence and terms | UNKNOWN |

No production code or registry row was added in this phase.

---

## 3. Open-Meteo

### 3.1 Data Licence

The registry records **CC BY 4.0** for API data, requiring:

- attribution to Open-Meteo;
- a link to the licence;
- notice of modifications.

CC BY 4.0 permits sharing and adaptation, including commercial reuse, **subject to the data licence**.

### 3.2 Free API Terms

The same registry row records a separate free-API restriction to **non-commercial purposes**. The free API terms are not the same as the data licence.

| Question | Current answer | Status |
|----------|----------------|--------|
| May VAYU display Open-Meteo data with attribution? | Yes, subject to terms | CONDITIONAL |
| May VAYU use the free API for a commercial product? | Not established | UNKNOWN |
| May VAYU redistribute raw Open-Meteo data? | Data licence permits with attribution; API terms may constrain service use | CONDITIONAL |
| May VAYU self-host Open-Meteo? | Not established | UNKNOWN |
| Is a commercial/self-host plan required? | Not established | UNKNOWN |
| Is attribution visible in the UI? | Required by policy; not verified as implemented everywhere | CONDITIONAL |

### 3.3 Required Attribution

At minimum:

> Air-quality data: Open-Meteo.com (CC BY 4.0). Modified/normalized by VAYU.

The exact wording, placement and link must be reviewed before public release. Attribution does not cure the free-API non-commercial restriction.

### 3.4 Derived Values

Normalization (unit conversion, timestamp normalization, averaging) is a modification. The UI must not imply Open-Meteo produced VAYU's derived AQI, exposure or plan values.

---

## 4. Provider-Specific Boundaries

| Provider | Data use | API/access | Redistribution | Current status |
|----------|----------|------------|----------------|----------------|
| Open-Meteo current/forecast | Display and exploratory use with attribution | Free API non-commercial; commercial unresolved | Data licence conditional | CONDITIONAL |
| Open-Meteo archive/replay | Historical display/replay with attribution | Same unresolved terms | Conditional | CONDITIONAL |
| CPCB fixture | Local testing/display only | No live access | Fixture is project-local; not a live feed | CONDITIONAL |
| CPCB data.gov.in | Live station data intended | Key/auth required; terms unresolved | Unresolved | BLOCKED |
| CPCB CCR | Live station data intended | Access permission unresolved | Unresolved | BLOCKED |
| OpenAQ v3 | Live station data intended | API key required; licence/terms missing from registry | Unresolved | BLOCKED |
| CAQM orders | Manual policy verification | Public web endpoint; undocumented | Public order, date-specific | CONDITIONAL |
| CAQM current-stage API | Automated GRAP | No documented API | N/A | BLOCKED |
| DPCC | Delhi-specific live data | Terms/access unresolved | Unresolved | BLOCKED |
| NCDC/CPCB/WHO | Static safety and method references | Public documents | Citation/attribution required; WHO non-commercial | CONDITIONAL |
| Academic papers | Indoor/commuter parameter evidence | Copyright | No republication | BLOCKED for redistribution |
| EPA/CDC | Static safety text | Public guidance | Attribution/citation | CONDITIONAL |

**No provider terms were probed or accepted in this phase.** A future implementation must record the exact terms version and access date.

---

## 5. Use-Case Licence Matrix

A use is permitted only when the data licence, API terms, access authorisation and attribution all allow it.

| Use | Required permission | Current result |
|-----|---------------------|----------------|
| Local development with fixture | Local fixture use | CONDITIONAL |
| Display modelled Open-Meteo context | Data display + API terms + attribution | CONDITIONAL |
| Display exploratory forecast | Same, plus exploratory label | CONDITIONAL |
| Replay archived Open-Meteo fixture | Archive display + attribution | CONDITIONAL |
| Display CPCB fixture values | Fixture use only; non-live label | CONDITIONAL |
| Display live CPCB/data.gov.in | Dataset licence + API access | BLOCKED |
| Display live OpenAQ | Licence + API key | BLOCKED |
| Calculate National AQI from live stations | Station licence + method | BLOCKED — no live data |
| Calculate validated household exposure | Allowed data use + complete inputs | BLOCKED |
| Redistribute raw station data | Explicit redistribution right | BLOCKED/UNKNOWN |
| Commercial deployment using free Open-Meteo API | Commercial API terms | UNKNOWN |
| Include WHO text in a commercial product | Non-commercial/share-alike compliance | CONDITIONAL/BLOCKED |
| Include academic-paper text or tables | Copyright permission | BLOCKED |
| Share an Air Card with Open-Meteo PM2.5 | Conditional display + attribution + adult attestation | CONDITIONAL |

---

## 6. Cache Boundaries

### 6.1 Backend In-Memory Cache

| Property | Current behaviour |
|----------|-------------------|
| Class | `SafeAirQualityCache` |
| Storage | Process memory only; not persisted to disk |
| Maximum entries | `200` |
| Default TTL | `1,800 s` |
| Eviction | Expired entry deleted on read; oldest entry evicted at capacity |
| Data cached | Modelled current observation only, under `obs:modelled:{locality_id}` |
| Forecast cache | `forecast:{locality_id}:{hours}` with TTL `min(3600, until first interval)` |
| Station cache | None |
| Policy cache | None |
| Plan/claim/receipt cache | None |
| Provenance preserved | Provider, source timestamp, retrieval timestamp, spatial resolution, provenance, TTL |
| Stale data returned | No — expired entries are evicted |

**Boundary:** The backend cache must not be used to serve archived fixtures as live data. It is not a licence to retain data beyond provider terms.

### 6.2 Browser IndexedDB

| Property | Current behaviour |
|----------|-------------------|
| Database | `vayu-local-data`, version `1` |
| Stores | `householdProfiles`, `publicContext` |
| Profile key | `confirmed` |
| Localities key | `localities` |
| Air-context keys | `observation:{locality_id}`, `forecast:{locality_id}` |
| Cached air data | Only quality-valid, `is_live=true`, non-archived observation/forecast |
| Plan/claims | Not stored |
| Raw onboarding text | Not stored |
| Retention | Until user clears local data or browser storage is removed |
| Age check on read | No explicit freshness/age gate; `saved_at`/`cached_at` are returned |
| Cross-device sync | None |
| Household scope | Same browser profile/origin |

**Boundary:** IndexedDB is device-local. It must not be described as cloud persistence or as a shared household account. A cached observation remains historical context; the UI must not relabel it fresh.

### 6.3 Service Worker

| Property | Current behaviour |
|----------|-------------------|
| Cache name | `vayu-shell-v1` |
| Scope | Application shell only |
| Allowlist | `/`, `/index.html` and shell assets in `/precache-manifest.json` |
| `/api` requests | Bypassed; never cached |
| `ignoreVary` | Applied only to allowlisted shell assets |
| API data in Cache Storage | None |

**Boundary:** The service worker does not cache air-quality, policy, plan or claim responses. Offline air context comes from IndexedDB, not Cache Storage.

### 6.4 Other Browser Storage

No `localStorage` or `sessionStorage` use was found in `frontend/src` for air-quality data. Any future use must be reviewed for privacy and retention.

---

## 7. Retention and Deletion

| Data | Retention | Deletion |
|------|-----------|----------|
| Backend modelled cache | TTL or process lifetime | TTL eviction / restart |
| IndexedDB household profile | Until user clears | `clearAllLocalData()` clears both stores |
| IndexedDB localities/air context | Until user clears or validation removes invalid records | `clearAllLocalData()` |
| Service worker shell | Until cache version changes | Activation deletes older `vayu-shell-*` caches |
| Server logs | Deployment policy; must not contain household data | Not implemented in this phase |
| Raw onboarding text | Not persisted | N/A |

**Rule:** No cloud persistence, account sync or cross-household access is introduced in 11D.2. Any future persistence requires export/deletion and server-side authorisation tests.

---

## 8. Cache Correctness Invariants

1. Cache entries carry provenance and timestamps; a cache hit must not erase them.
2. Modelled cache entries are never labelled observed.
3. Expired entries are not returned.
4. Forecast cache expires when its first interval becomes historical.
5. Archived fixtures are never cached as live data.
6. No API response is stored in the service worker cache.
7. IndexedDB rejects non-live, archived-fixture or invalid-quality air context.
8. Cached values remain subject to the same licence and attribution requirements as live values.
9. Cache keys are provenance-specific; a station response cannot be served from a modelled key.
10. Clearing local data removes household and public-context stores; it does not claim to delete server logs.

---

## 9. Unresolved Decisions

| ID | Decision needed | Owner | Current state |
|----|-----------------|-------|---------------|
| L-01 | Commercial/self-host Open-Meteo terms | Product/legal | UNKNOWN |
| L-02 | data.gov.in dataset licence and API terms | Data owner | UNKNOWN |
| L-03 | CPCB CCR access permission | Data owner | UNKNOWN |
| L-04 | OpenAQ v3 licence and attribution | Data owner | UNKNOWN |
| L-05 | CAQM current-stage API existence/terms | Policy owner | UNKNOWN |
| L-06 | WHO non-commercial/share-alike use in product | Product/legal | CONDITIONAL |
| L-07 | Attribution placement and exact wording | Product/design | PROPOSED |
| L-08 | IndexedDB maximum age / offline freshness display | Engineering | PROPOSED — no age gate now |
| L-09 | Server log retention and privacy review | Security/privacy | UNKNOWN |
| L-10 | Whether any derived data may be redistributed | Product/legal | UNKNOWN |

These are recorded as proposed decisions, not approved policy.

---

## 10. Verification and Limitations

| Check | Result |
|-------|--------|
| Registry row count and licence wording inspected | Yes — 16 sources |
| Open-Meteo data licence vs API terms separated | Yes |
| Missing provider registry rows identified | Yes |
| Cache TTLs traced to code | Yes |
| IndexedDB cacheability traced to code | Yes |
| Service-worker `/api` bypass verified | Yes |
| No cloud persistence introduced | Yes |
| No production code/registry/config changed | Yes |
| Legal advice obtained | No — this is an engineering review |

**Limitations:** Licence terms are not legal clearance. The free Open-Meteo API's commercial boundary, data.gov.in/CPCB/OpenAQ terms, CAQM current-stage access and attribution placement remain unresolved. No live provider terms were fetched in this phase.

---

**END OF LICENSING & CACHE SPECIFICATION**  
*All unresolved items require owner/legal review before implementation. No production code, registry or configuration was changed.*
