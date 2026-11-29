# VAYU — Open Questions & Specification Gaps

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Status:** Monitored Specification Gaps & Safe Interim Behaviours  
**Last Updated:** 2026-11-29 (CQ-03 dependency and release verification)

Per the Global Execution Contract and `AGENTS.md`, unresolved specification gaps must never be filled with unverified assumptions or hallucinated numbers. Each gap below identifies the exact ambiguity, its technical impact, the evidence required to close it, and the mandatory safe interim behaviour.

## CQ-01 Claim Pipeline Finding F-01 — Resolved (2026-11-29)

- **Resolution:** Claim issuance and independent validation now have separate owners coordinated by `claim_pipeline.py`. The validator performs its own expected metric, receipt-input, policy-reference, and evidence-source checks without importing private issuer helpers.
- **Shared boundary:** Deterministic IDs and bounded lookup registration live in `claim_registry.py`; read-only versioned resource access lives in `claim_resources.py`; deterministic abstention logic lives in `abstention.py`. These modules contain no shared numerical claim verification implementation.
- **Safeguards:** Existing tests and validation behavior for claim tampering, evidence references, units, calculation consistency, provenance, fixture-only claims, unsupported numerical prose, and fail-closed output are retained. Prompt 11B remains **BLOCKED**; this resolution does not authorize optimizer connection to the public plan route.
- **Evidence:** `docs/architecture.md` CQ-01 section, `docs/EXECUTION_STATE.md` CQ-01 record, DEC-055, and `backend/tests/test_claims.py`.

## CQ-02 Code Quality Findings F-04 through F-09 — Resolved (2026-11-29)

- **Resolution:** Added concrete service boundary hints, restricted the CORS parser fallback to malformed JSON, and moved shared optimizer test data builders into neutral test support. README and architecture inventory now reflect runtime provenance, actual source locations, Python dependency pinning status, and the built-in Node test runner.
- **Evidence:** `backend/tests/test_quality_remediation.py`, optimizer/claims/planner regression suites, `README.md`, `docs/architecture.md`, and the CQ-02 execution record.
- **Still open:** F-02, F-03, and F-10 remain outside CQ-02. Prompt 11B remains **BLOCKED** and no optimizer connection to the public plan route is authorized by this remediation.

## CQ-03 Dependency Finding F-10 — Resolved (2026-11-29)

- **Resolution:** Split direct runtime and development/test dependency inputs, generated universal Python 3.12 locks with transitive pins and artifact hashes, and verified the Vercel install command still consumes only the runtime lock. The frontend remains governed by its npm lockfile.
- **Security checks:** `npm --prefix frontend audit --audit-level=low` reported 0 vulnerabilities. `pip-audit` reported no known vulnerabilities for both Python lockfiles. `pip check` passed in fresh runtime and development environments. The earlier report from running `npm audit` at the repository root was not a frontend scan and is not used as project evidence.
- **Remaining release limits:** Public homepage, health, readiness, and locality routes returned HTTP 200, but `/api/v1/health` reported `environment=development`; verify the Vercel production environment setting. CQ-03 changes are local and have not been deployed. Prompt 11B remains **BLOCKED**; production security controls and complete validated household planning remain gated as recorded in `docs/quality/release-readiness.md`.

---

## 1. Data Provider Access & Real-Time Endpoint Feasibility (CPCB & CAQM)
- **Status post Phase 01 Spike:** **INVESTIGATED & CHARACTERIZED**
- **Findings:**
  - CPCB CCR internal proxy API (`/projectworkflow/client/custom/query/`) returns HTTP 401 (token/session gated by MapmyIndia).
  - data.gov.in CAAQMS API (`resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69`) returned HTTP 403 in the original 2026-11-24 probe and **HTTP 400 Bad Request** in the keyless 2026-11-26 recheck (missing authorization). Neither response verified an authenticated record schema.
  - OpenAQ v2 is HTTP 410 (Retired); OpenAQ v3 returns HTTP 401 (enforces `X-API-Key`).
  - Open-Meteo Air Quality API is HTTP 200 OK (Public, no auth required, sub-second latency).
  - CAQM website (`https://caqm.nic.in`) is HTTP 200 OK.
- **Impact:** Live automated CPCB/OpenAQ calls require API credentials in deployment settings.
- **Safe Interim Behaviour:** 
  - Backend adapter accepts `DATA_GOV_IN_API_KEY` and `OPENAQ_API_KEY` via environment variables.
  - When keys are absent, the application gracefully operates using the verified authentic reference fixture (`data/fixtures/cpcb_delhi_station_fixture.json`) clearly labelled as `Archived Reference Fixture`.
  - Open-Meteo provides the live forecast and modelled context.
  - CAQM GRAP implements the three-state model (Automated, Team-entered order, or "Could not verify"). GRAP stage is never inferred from AQI.

---

## 2. Quantitative Data Quality & Abstention Thresholds
- **Status post Phase 01 Spike:** **PARTIALLY IMPLEMENTED — OWNER APPROVAL STILL PENDING**
- **Current thresholds:**
  ```yaml
  data_quality:
    max_station_distance_km: 10.0      # PROPOSED; config remains null/disabled
    max_observation_age_hours: 3.0     # PROPOSED for stations; not exercised
    modelled_current_max_age_hours: 3.0 # IMPLEMENTED adapter limit (10,800 s)
    min_timeline_coverage_hours: 24.0  # LOCKED: 1,440 minutes
    min_valid_pm25_observations: 16    # IMPLEMENTED CPCB AQI rule
    min_aqi_pollutants: 3              # IMPLEMENTED; at least one of PM2.5/PM10
    display_coverage_ratio: 0.9        # PROPOSED only; not implemented
    policy_max_age_hours: null         # UNKNOWN; manual verification required
  ```
- **Impact:** Governs pass/refusal gates in the deterministic abstention engine. Station distance/age checks remain disabled until live station access exists and the owner approves the values.
- **Evidence Needed:** Formal sign-off by Project Owner on the 10 km station distance, 3-hour station age, display coverage and policy freshness. Do not present these proposed values as active station or policy gates.
- **Safe Interim Behaviour:** The engine enforces the 1,440-minute timeline and CPCB AQI completeness rules. The Open-Meteo adapter enforces a 3-hour modelled-current limit. Station distance/age gates remain null/disabled, no policy TTL is invented, and any incomplete or stale input causes deterministic abstention rather than gap filling.

---

## 3. Indoor PM2.5 Scenario Factors (Superseded)

- **Status:** SUPERSEDED — production indoor inputs are unavailable (see Section 7 and DEC-024).
- **Finding:** Previously proposed factor ranges are not supported at the named residential scenario scope and must not be used. `data/indoor_scenario_registry.json` is empty with status `unavailable`.
- **Safe interim behaviour:** Do not infer indoor PM2.5 from an outdoor forecast. The exposure engine accepts explicitly sourced intervals, but there is no production indoor scenario builder/service.

---

## 4. LLM Provider Eligibility for Family-Facing Application
- **Status:** **REVIEWED — NO EXTERNAL PROVIDER APPROVED (2026-11-24)**
- **Gap:** Gemini API is not eligible for this family-facing client under the current under-18 restriction. OpenAI API has not been approved for this deployment: exact model, organization agreement/data-control configuration, regional processing selection, and formal minor-safety/privacy/use-case review are outstanding.
- **Impact:** Raw or structured household routines are not transmitted to any LLM. General free-form routine interpretation and generated explanations remain unavailable.
- **Evidence:** Dated official-source assessment is in `docs/ai-provider-review.md`; model provider is `none`, and runtime calls are code-locked off.
- **Safe Interim Behaviour:** Deterministic template service and bounded generic routine grammar operate without credentials; raw routine text is not persisted. This does not yet constitute the complete UI golden path, which depends on the later orchestration/UI phases.

---

## 5. Official Competition Submission Requirements & Rubric Completeness (F7 & F8)
- **Status:** **ACTIVE GAP (Monitored for Phase 17)**
- **Gap:** Rubric criteria F7 and F8 are missing from the provided hackathon documentation.
- **Impact:** Phase 17 release audit requires complete evaluation criteria.
- **Evidence Needed:** Live verification from the official Hack2Skill Challenge 06 participant portal.
- **Safe Interim Behaviour:** Log F7 and F8 explicitly as "Unavailable from official documentation"; enforce repository size strictly below 8 MB and maintain a single `main` branch.


## 6. CPCB National AQI Breakpoint Edge and Rounding Clarification
- **Status:** OPEN — safe explicit implementation convention in place.
- **Gap:** CPCB's public AQI concentration table prints rounded bands with gaps and overlapping endpoints (for example PM2.5 250 appears at the top of Very Poor and as Severe 250+). It does not state fractional-edge interpolation or rounding precision in the linked FAQ. The Severe pollutant ranges are open-ended but AQI is bounded at 500.
- **Impact:** Exact interpolated integer values near printed edges are not uniquely determined by the public text.
- **Evidence Needed:** CPCB official calculator/methodology version or written clarification specifying treatment of fractional averages, shared edges, sub-index rounding and open-ended Severe breakpoints.
- **Safe Interim Behaviour:** Linear interpolation inside finite printed bands, half-up integer rounding, shared edges assigned to the more severe band, uncovered gaps and open-ended Severe numeric sub-indices unavailable. This convention is disclosed and versioned; it is not attributed to CPCB as an explicit rounding rule.

## 7. Indoor PM2.5 Scenario Factors
- **Status:** OPEN — production Level 1 estimates unavailable.
- **Gap:** The prior low/central/high factors for closed, ventilated, HEPA, and combustion-present residences are not supported by the corrected source records at the named scenario scope. The cited Goyal & Khare study is a classroom study; the corrected Massey residential citation does not establish the prior factor triplets.
- **Impact:** Indoor concentration estimates and indoor-driven exposure comparisons cannot be generated defensibly from outdoor concentrations alone.
- **Evidence Needed:** Primary studies with matching population and indoor-source conditions, extraction of actual interval/averaging scope and limitations, and independent review of registered low/central/high ranges. Level 2 additionally needs household input definitions and appropriate indoor monitor comparison.
- **Safe Interim Behaviour:** `data/indoor_scenario_registry.json` stays empty/unavailable. Do not substitute outdoor station data for indoor values or present previous proposed factors. Keep combustion/CO safety gate before any reduced-ventilation modelling.

## 8. Prompt 11 API dependency and environment review (2026-11-25)

| Area | Implemented now | Missing evidence/access | Deferred or safe behavior |
| --- | --- | --- | --- |
| Indoor concentration inputs | Pure exposure engine and typed concentration profiles exist. | No source-checked low/central/high inputs for registered household scenarios; no indoor measurements to validate a Level 2 model. | Registry remains empty/unavailable; plan API abstains rather than reuse outdoor values. |
| AQI and policy coverage | CPCB AQI calculation and deterministic policy applicability services exist with fixture/domain tests. Source-checked NCDC advisory rows load; unverified CAQM/GRAP rows are excluded. | Live CPCB multi-pollutant readings, verified station mapping/access, AQI edge clarification, and current verified GRAP status are unavailable to the plan API. | AQI aggregation and current GRAP retrieval endpoints are not implemented; no AQI is inferred from PM2.5 or GRAP from registry dates. |
| Indoor-scenario service | No API route or provider-independent planning-data builder exists. | Reviewed scenario evidence and physical indoor-monitor comparisons are missing. | Deliberately unavailable to prevent unsupported household estimates. |
| Community coordinator service | No aggregate scenario endpoint or coordinator service exists. | No validated aggregate input/output contract or coordinator workflow has been implemented. | Deliberately deferred; a later service must remain adult-operated and aggregate-only. |
| Live-provider verification | Open-Meteo adapters and provenance/freshness cache exist. Last recorded live probe (2026-11-24) returned Open-Meteo forecast/modelled context. | The probe is historical, not verification for this review. CPCB/OpenAQ require external credentials and verified response/station mappings; no current live station observation was obtained. | No live probe was run for Prompt 11. Archived fixtures remain fixture-only. |

### HTTP integration, persistence, and source-control findings

- The four ASGI tests skip by default in the restricted Windows sandbox. Both `TestClient` and `httpx.ASGITransport` hang there against a minimal FastAPI app, including with `WindowsSelectorEventLoopPolicy`; this is an environment limitation, not VAYU-route-specific. Outside the sandbox, the HTTPX endpoint suite ran with `VAYU_RUN_WINDOWS_ASGI_TESTS=1`: **11 passed**. `trio` is not installed and was not added.
- No `.git` directory or file exists at the workspace root or in checked ancestors. Git status/diff are unavailable; history was not initialized or modified. See `docs/EXECUTION_STATE.md` for the manually reviewed Prompt 11 inventory.
- The frontend now has versioned IndexedDB (`vayu-local-data`, version 1) for the adult-confirmed household profile and public context, with export/deletion controls. It does not use localStorage or sessionStorage for air-quality data. Raw routine text is not persisted. See the Prompt 14 record for cacheability and offline limits.

## 9. Prompt 12 frontend integration gaps (2026-11-25)

- **Live air verification:** frontend API integration tests use controlled fixtures only. No current live-provider observation or station access was verified. The interface preserves provenance and labels non-live/fixture data; a production AQI value stays unavailable until a complete CPCB result is exposed.
- **Plan output:** the current `/plans` contract has no proposed schedule or selected action narrative. The interface displays the confirmed 24-hour baseline and the plan service's deterministic abstention; it does not invent schedule changes. A validated numerical claim UI path is implemented but no live claims are currently available.
- **Policy and secondary services:** `/api/v1` does not expose a current GRAP status, indoor scenario, or aggregate coordinator scenario. The UI says unavailable; those services remain evidence/contract dependencies rather than fabricated endpoints.
- **Accessibility/manual UI verification:** semantic labels, keyboard focus styling, text status labels, responsive layouts, and reduced-motion CSS are implemented. This run verified compilation/build and server-rendered component states, but did not run a browser accessibility scanner or manual screen-reader/device review.
- **Persistence:** household data is held in React memory for the current page session only. IndexedDB, export, deletion, and offline confirmed-plan support remain separate Prompt 14 work; no cloud storage or authentication was introduced.
- **Prompt 12 verification:** `npm --prefix frontend run type-check` passed; `npm --prefix frontend test` passed 9/9 with no skips; `npm --prefix frontend run build` passed. Tests use controlled fixtures and do not establish live-provider behavior.

## 10. Prompt 13 feature dependencies (2026-11-25)

- **Indoor calculations:** the UI now exposes seven source-checked indoor Action Library entries with their valid evidence references, safety notes, and unassessed triggers. `data/indoor_scenario_registry.json` remains unavailable and empty; there is no production scenario builder or route. Do not calculate indoor PM2.5 or exposure. Keep the household-adjusted model labeled Unvalidated pending supported factors and indoor-measurement validation.
- **Action reports:** browser-session report records reference only indoor IDs returned by `GET /api/v1/action-library/indoor`. They are explicitly `User-reported`, temporary, and not backend EvidenceReceipts. They do not imply a measured pollution reduction or health improvement. IndexedDB/export/delete are still Prompt 14 dependencies.
- **Coordinator mode:** no community coordinator service or aggregate contract exists. School/community Action Library entries do not establish such a service. The mode remains deferred; no individual student information is collected and no seeded school scenario is shown as real.
- **Transport and emissions:** the optimizer exists as a pure/domain service but the public plan orchestration does not invoke it or return proposed schedules. `move_options` from the current UI is empty. There is no API-provided transport alternative; `optimizer_config.json` has no emission factors. Do not show avoided vehicle-kilometres or CO₂e.
- **Air-card sharing:** shareability is returned only for live, non-fixture context whose provider, source identity, and provenance match Open-Meteo/CAMS modelled current data, with PM2.5 and an approved source-registry licence row. The user must confirm adult status and explicitly invoke browser share/copy. The shared text omits all routine/profile fields. Live data itself was not verified in the Prompt 13 test run.
- **Proposed schedule cross-phase dependency:** Prompt 12's backend response still lacks a proposed timeline. Assign schedule generation/serialization and independent validation to a **Prompt 11 backend follow-up** before the product claims end-to-end schedule optimization. Do not patch this with a client-generated timeline.
- **Prompt 13 verification:** `backend/tests/test_action_library.py` — 6 passed; `backend/tests/test_api_orchestration.py` — 7 passed, 5 HTTPX ASGI cases skipped due the restricted Windows event-loop/socketpair hang; registry checks passed (16 sources, 8 policies, 22 actions); frontend type-check and build passed; frontend tests passed 12/12. All provider/API fixtures were controlled, not live.

## 11. Prompt 11B proposed schedule dependency (2026-11-25)

- **Contract delivered, optimizer path blocked:** `/plans` now emits the confirmed baseline and an additive `schedule_schema_version: "1.0"` result. Current responses explicitly return `proposed: null`, `not_generated`, `not_evaluated`, and `not_attempted`, with machine-readable abstention reasons. Strict response validation rejects an unvalidated proposal, inconsistent activity diff, missing per-activity reasons, or fixed-commitment change.
- **Why the optimizer is not called:** the live adapter provides point forecast values, while `PlanningData` requires a complete 24-hour set of environment-specific low/central/high concentration profiles with provenance. Indoor factors are absent; commute factors are unsupported; current CPCB AQI and policy applicability are not available. There is no defensible builder for the required optimizer input, and the numerical claim pipeline must not be bypassed. The current frontend contract sends an empty `move_options` array, so it also does not supply adult-confirmed candidate options.
- **Required next implementation:** complete indoor scenario evidence/measurement validation, define supported uncertainty inputs for each environment, provide current AQI and applicable policy decisions, define server-validated eligible move options, then build provider-to-`PlanningData` mapping and connect `optimize_routine` → claim issuance → independent validation. Add controlled full-path tests before allowing a proposal in the public response.
- **Frontend:** existing `isPlanResponse` ignores the additive field and remains compatible; it does not render proposed schedule data. Add rendering only after the backend can return validated alternatives.
- **Completion:** a validated proposed household schedule is not genuinely possible with current verified data. Prompt 11B remains blocked despite the response-contract improvement; Prompt 14 status is recorded in the current execution state.

## 12. Prompt 14 privacy and offline verification follow-ups (2026-11-25)

- **Browser verification:** IndexedDB persistence/migration/deletion and worker shell/API rules pass controlled Node fixtures, but real-browser tests have not yet exercised IndexedDB quota or blocked upgrades, service-worker registration/install, offline navigation/reload, install prompts, or reconnection recovery. These remain verification work before treating offline behavior as fully device-verified.
- **Data retention/security:** structured profiles and public air/locality context are stored in the browser's IndexedDB. Same-origin scripts and anyone with access to the browser profile may access them; storage is not encrypted. Browser eviction is possible. Delete removes relevant application records but is not forensic erasure of storage media.
- **Current air data:** offline cached air context is deliberately displayed as stale, with original source timestamps and provenance. If there is no cached context, the UI states unavailable. No stale value is labeled current and cached context is not shareable.
- **Planning:** Prompt 11B remains **BLOCKED** because no verified optimizer `PlanningData` builder or proposed schedule response is connected to the public route. Offline mode does not cache or present a plan, abstention, claim, or receipt response as success. The complete planning journey is therefore not complete.
- **Scope at the Prompt 14 checkpoint:** Prompt 15 had not started at that time. The subsequent Prompt 15 work and verification are recorded in section 13. Cloud storage and authentication were not introduced.
- **Verification:** the focused orchestration/optimizer/claim suite completed with 51 passed and 5 Windows ASGI skips; frontend type-check and 12 contract/render tests passed. Full backend-suite attempts were interrupted because the provider-adapter rate-limit test and, when that module was excluded, the health-route test hung in this Windows environment. The full suite is therefore not verified as passing.

## 13. Prompt 15 historical replay limitations (2026-11-25)

- **Archive evidence:** the Open-Meteo archive has five locality records. The central Delhi record maps Mandir Marg (`site_0145`) as locality context, while the values are CAMS/ECMWF model-grid output at about 45 km resolution, not measurements from that station. Local date 2026-11-24 has 15 post-retrieval hourly intervals; 2026-11-25 has 24. The CPCB fixture has three station snapshots with aggregate averaging periods but no hourly completeness counts, so it was not used for household replay.
- **Historical calculations:** no archive contains complete, environment-specific household concentrations, reviewed indoor assumptions, low/central/high uncertainty inputs, adult-confirmed schedule/movement constraints, qualifying CPCB National AQI inputs, or all relevant historical policy applicability. The replay path must abstain; it produces no exposure result, proposed schedule, claim, receipt, or validated plan.
- **Shared pipeline limit:** archive parsing reuses the Open-Meteo normalizer and replay uses the deterministic abstention service. AQI/policy/exposure/optimizer/claims/independent-plan-validation are recorded unavailable/not run where their prerequisites are absent. Do not describe this as a full historical calculation pipeline.
- **Operational verification:** replay fixture and shared-engine tests pass. OpenAPI schema inspection passes. No live-provider or HTTPX endpoint request was executed; Windows event-loop restrictions remain a limitation for ASGI endpoint testing.
- **Next dependencies:** retain Prompt 11B as BLOCKED until a production `PlanningData` builder can satisfy profile, AQI/policy, indoor, uncertainty, optimizer, claim, and independent-validator inputs. Prompt 16/16C have since completed; see section 15.

## 14. Prompt 16B release-candidate follow-ups (2026-11-25)

- **High — frontend development dependencies:** `npm audit` reports one high Vite advisory (GHSA-587h-7wmj-h5pm) and one moderate transitive esbuild advisory (GHSA-67mh-4wv8-2f99). Audit indicates a Vite 8.3.8 fix requiring a major upgrade. Review compatibility, update deliberately, then rerun frontend tests/type-check/build/audit before release.
- **Medium — registry test harness:** `python -m pytest -q scripts/tests` currently yields 1 pass and 2 setup errors because `valid_source_ids` is undefined; the passing test returns a value and emits a warning. Repair the fixture/test contract without weakening registry assertions.
- **Medium — browser PWA verification:** production preview was visually/accessibility-tree inspected in a separate in-app browser. Device/browser IndexedDB, offline shell reload, reconnect recovery, install prompt, stale cached air, and mobile viewport behavior remain not verified. Do not resume the interrupted Windows Chrome automation session from the prior audit.
- **Medium — accessibility/performance depth:** semantic labels and a desktop preview were checked, and bundle sizes recorded. Keyboard traversal, screen-reader behavior, WCAG contrast automation, mobile viewport checks, and repeatable load/low-bandwidth performance measurement remain unverified.
- **Low — Python package vulnerability scan:** `pip-audit` is unavailable and this virtual environment lacks `pip`; no Python advisory scan result is available. Use an approved environment/tool before release and record the actual scanner output.
- **Status:** Prompt 16 is CONDITIONAL PASS for its review artifacts and verified suites, not a release sign-off. Prompt 11B remains BLOCKED; Prompt 17 is not started.

## 15. Prompt 16C closure and remaining release gates (2026-11-25)

- **Closed — dependency advisories:** `vite@7.3.8` and transitive `esbuild@0.28.2` are outside the 16B advisory ranges; `npm audit` reports 0 vulnerabilities. `pip-audit` found no known vulnerabilities in the project virtual environment or the requirements resolution. No further dependency change was required in 16C.
- **Closed — registry pytest harness:** `scripts/tests` now passes 3/3 with `-W error`. The `valid_source_ids` fixture was already present in the working tree; this closure verifies the harness rather than adding a new fixture.
- **Closed — browser offline defect:** the service worker now ignores `Vary` for the allowlisted public shell cache, fixing offline module/style requests under hosts that add `Vary: Origin`. The regression test requires `ignoreVary: true`; `/api` remains outside the cache.
- **Closed — measured accessibility defects:** section eyebrow contrast, welcome-panel gradient/eyebrow contrast, and the 390 px routine-table overflow were fixed. axe reports no WCAG A/AA violations at desktop or mobile; incomplete contrast groups were manually reviewed.
- **Open — release classification:** Prompt 16C is PASS for its remediation/verification scope, but overall release readiness remains CONDITIONAL PASS and is not a release approval.
- **Open — validated household plan:** Prompt 11B remains BLOCKED. A proposed schedule still requires verified environment-specific low/central/high concentrations, reviewed indoor factors, current AQI/policy applicability, adult-confirmed move options, and a production planning-data builder. Do not fabricate these inputs.
- **Open — production deployment security:** TLS, security headers, reverse-proxy behavior, distributed rate limiting, log retention, and secret management were not exercised.
- **Open — device/accessibility depth:** install-prompt acceptance, real-device IndexedDB quota/eviction, Safari/Firefox, screen-reader output, forced-colors, and 200% zoom/reflow remain unverified. No WCAG conformance claim is made.
- **Open — Python dependency freshness:** `backend/requirements.txt` remains unpinned; re-audit on a defined cadence and before release.
- **Open — performance:** bundle sizes are recorded, but repeatable Web Vitals and low-bandwidth measurements are not.
- **Status:** Prompt 17 has not started and must not start until the release gates above are explicitly resolved or accepted.

## 16. Prompt 11C data-readiness findings (2026-11-26)

- **Decision:** Prompt 11C is complete as an investigation, with **NO-GO** for connecting the optimizer to the public plan route. Prompt 11B remains BLOCKED. No production code or configuration was changed.
- **Open �?" live station observations:** CPCB/data.gov.in require credentials and a verified record schema; the 2026-11-26 keyless data.gov.in probe returned HTTP 400. CPCB's internal query returned HTTP 401. OpenAQ v3 returned HTTP 401. No verified Delhi station/sensor mapping or live observation was obtained. Fixtures remain non-live references.
- **Open �?" National AQI:** the CPCB method requires 24-hour averages (8-hour CO/O3), at least three pollutants including either PM2.5 or PM10, and at least 16 valid hours. No authenticated multi-pollutant station series was available. `backend/app/services/aqi.py` uses at least one PM pollutant, not both; the earlier assumption that both were mandatory was incorrect.
- **Open �?" GRAP currency:** CAQM's undocumented order-list API returned 94 orders. The latest, dated 2026-11-17 (document 32223), keeps Stage I + Stage II invoked and revokes Stage III. There is no verified current-stage API. The registry's GRAP rows remain `unverified` and are skipped by `policy.py`; current status requires manual re-verification and cannot be represented as the existing two-stage `grap_status`.
- **Open �?" indoor factors:** no defensible low/central/high factor set is available. `data/indoor_scenario_registry.json` remains empty/unavailable. The reviewed Indian studies do not support a Delhi household factor set; the Yadav & Ghosh 2022 DOI is unresolved and its abstract reports particulate I/O roughly 0.8–1.6, not the earlier unverified annual claims.
- **Open �?" household movement inputs:** the frontend sends `move_options: []` and budget 0, and has no adult-confirmed feasible-window, commute-mode, indoor-scenario, or move-option controls. A future contract requires one feasible window per interval, same-duration destination intervals, a destination window containing the source's original start/end, and no child/name/address/GPS/free-text collection.
- **Open �?" Open-Meteo resolution and licence:** five Delhi localities produced only two unique PM2.5 series; CAMS Global is about 45 km, not 11 km. Native cadence is unresolved (3-hourly documentation versus hourly provider table). Data is CC BY 4.0 with attribution; the free API is non-commercial, and commercial/self-hosted terms are unresolved.
- **Open �?" source registry:** several URLs fail TLS or are dead/SPAs. `docs/data-readiness/source-and-licence-register.md` records working replacements for the CPCB AQI method, CDC CO page, CAQM Advisory 18, and CAQM GRAP orders. Registry corrections require review; do not silently overwrite source records.
- **Open �?" public-route readiness:** `backend/app/services/orchestration.py` still does not call `optimize_routine`; it returns a baseline-preserving abstention (`proposed: null`, `status: not_generated`, `validation_status: not_attempted`, `feasibility_status: not_evaluated`). Optimizer inputs require exactly one source identity, 60-minute slots, fresh/valid/live flags, and complete concentration support.
- **Evidence:** `docs/data-readiness/feasibility-and-go-no-go.md` records the 12 category statuses; `provider-probe-results.json` and `caqm-grap-verification.json` hold the probe/order evidence; `open-meteo-spatial-grid.json` records all five localities and the 2-unique-series result.

## 17. Prompt 11D.1 planning capability feasibility (2026-11-27)

- **Decision:** Prompt 11D.1 investigation complete. Three capability levels evaluated with explicit statuses:
  - **Level 1 — Constraint-only feasibility scheduling:** **IMPLEMENTABLE_AFTER_INPUT_UI** — core swap logic, fixed-commitment preservation, feasible-window enforcement exist in optimizer; missing adult-confirmed input UI (feasible windows, commute mode, indoor scenario, budget, move options) and clean scheduler separation from environmental optimizer.
  - **Level 2a — Outdoor time-window comparison (Open-Meteo):** **EXPLORATORY_ONLY** — hourly modelled output available with explicit provenance; native 60-min cadence unresolved; 45 km grid collapses 5 localities to 2 unique PM2.5 series; non-commercial licence; commercial terms unresolved. Must be labelled `EXPLORATORY_MODELLED_SCENARIO`.
  - **Level 2b (Commute mode/route):** **BLOCKED** — no route evidence, in-vehicle concentration models, cabin filtration factors, or emission factors registered.
  - **Level 2c (Observed station trip):** **BLOCKED** — no authenticated CPCB/data.gov.in/OpenAQ station observations; keyless probes 400/401/410; no verified station/sensor mapping.
  - **Level 2d (Indoor/outdoor trip):** **BLOCKED** — no reviewed indoor factor set; `indoor_scenario_registry.json` empty/unavailable; no indoor measurement validation.
  - **Level 3 — Full 24-hour household comparison:** **BLOCKED** — 11/15 requirements blocked; 8 independent blockers (indoor factors, station data, National AQI, GRAP automation, move options, emission factors, Open-Meteo cadence/licence, source registry defects).
- **Open — Level 1 input UI:** `RoutineEditor` must collect `feasible_window`, `commute_mode`, `indoor_scenario_id`, budget, and `move_options`; `FeasibilityScheduler` service and `POST /api/v1/schedules/feasibility` endpoint required.
- **Open — Level 2a licence resolution:** Open-Meteo commercial/self-hosted terms unresolved; attribution string and placement undefined.
- **Open — Scheduler separation:** New `FeasibilityScheduler` service recommended (Option A) to avoid coupling risk vs. mode flag in optimizer (Option B).
- **Open — Status semantics:** `ScheduleResultStatus` enum needs `FEASIBILITY_ONLY`, `EXPLORATORY_MODELLED_SCENARIO`, `VALIDATED_TRIP_COMPARISON`, `VALIDATED_24H_HOUSEHOLD_PLAN` to prevent semantic confusion across API, UI, offline cache, Air Card.
- **Open — Output gating:** `FEASIBILITY_ONLY` and `EXPLORATORY_MODELLED_SCENARIO` outputs must never enter claim registry, evidence receipts, Air Card, or offline validated-plan cache.
- **Open — Level 2b/2c/2d/3 blockers:** Each has independent prerequisites (route/vehicle data, authenticated station data, indoor factors, National AQI, GRAP automation, move options, emission factors, Open-Meteo cadence/licence, source registry fixes). No single prerequisite unblocks Level 3.
- **Evidence:** `docs/data-readiness/planning-capability-feasibility-11d1.md`; Prompt 11C evidence catalogue; current optimizer/orchestration/exposure code; frontend request builder (`App.tsx:251-254`); schemas (`optimizer.py`, `timeline.py`).
- **Decision record:** DEC-044 (accepted/current; see `docs/DECISION_LOG.md`) records Level 1/2a authorization, 2b/2c/2d/3 BLOCKED status, status semantics, and output gating.

## 18. Prompt 11D.2 Environmental Data Architecture & Canonical Contract Design (2026-11-27)

- **Decision:** Prompt 11D.2 investigation complete as an architecture specification (PASS), not implementation. Canonical environmental data model, provider adapter mappings, quality/freshness policy, licensing/cache boundaries specified in 6 deliverables. No production code, registry or configuration changed; validated household planning remains BLOCKED.
- **Open — Canonical model adoption:** `EnvironmentalSource`, `EnvironmentalMeasurement`, `SpatialReference`, `TemporalResolutionMetadata`, `EnvironmentalSeries`, `DataQualityAssessment`, `ProvenanceRecord`, `LicenceAndUseRecord`, `ProviderFailure`, `EnvironmentalProfileEligibility` proposed as canonical contracts (DEC-045).
- **Open — Provider mapping standardization:** All provider adapters must classify fields as Direct/Normalized/Derived/Unavailable/Unknown per `provider-adapter-mapping-11d2.md` (DEC-046).
- **Open — Quality/freshness policy:** 13 quality dimensions, freshness by source type, coverage reporting, fail-closed rules, 12-use-case eligibility matrix (DEC-047, proposed). Station 10 km/3 h thresholds are proposed and not active; the modelled-current 3-hour limit is implemented; policy/order has no approved TTL and requires manual verification. Thresholds marked OWNER/ENGINEERING DECISION REQUIRED.
- **Open — Licence/cache architecture:** `LicenceAndUseRecord` separates data licence from API terms; cache eligibility matrix (SW shell only, IndexedDB public context, backend modelled only); Air Card shareability rules (DEC-048).
- **Open — Source registry corrections:** 8 documented URL defects (CPCB TLS, CDC 404, CAQM SPA, Delhi Gazette TLS) with working replacements; corrections require review before apply (DEC-049).
- **Open — Status semantics extension:** `ScheduleResultStatus` enum with `FEASIBILITY_ONLY`, `EXPLORATORY_MODELLED_SCENARIO`, `VALIDATED_TRIP_COMPARISON`, `VALIDATED_24H_HOUSEHOLD_PLAN` (DEC-050).
- **Open — Output gating:** `FEASIBILITY_ONLY` and `EXPLORATORY_MODELLED_SCENARIO` outputs prohibited from claim registry, evidence receipts, Air Card, offline cache (DEC-051).
- **Open — Discrepancies recorded:** 27 open evidence/capability discrepancies (D-001–D-032), 8 corrections made in the drafts (R-001–R-008), 5 governance defects and 10 owner decisions (O-01–O-10) recorded in `11d2-discrepancy-and-decision-register.md`.
- **Open — Owner decisions required:** O-01 approve 13 dimensions; O-02 station distance/age; O-03 policy freshness; O-04 display coverage; O-05 Open-Meteo commercial terms; O-06 data.gov.in/CPCB/OpenAQ/DPCC access and licence; O-07 indoor factors/reviewer; O-08 expert reviewer; O-09 IndexedDB offline age display; O-10 governance ordering/approval states.
- **Evidence:** `docs/data-readiness/environmental-data-architecture-11d2.md`, `environmental-data-contract-11d2.md`, `provider-adapter-mapping-11d2.md`, `data-quality-freshness-policy-11d2.md`, `licensing-and-cache-boundaries-11d2.md`, `11d2-discrepancy-and-decision-register.md`; 11C evidence catalogue; current code/registries.
- **Decision record:** Proposed DEC-045 through DEC-051 (see `docs/DECISION_LOG.md`) record canonical model adoption, mapping standardization, quality policy, licence/cache architecture, source corrections, status semantics, output gating.


## 19. Deadline-Day Portal Requirements and Scope Freeze (2026-11-29)

- **Status:** **ACTIVE DEADLINE-DAY GAPS — OWNER VERIFICATION MANDATORY**
- **Findings & Ambiguities:**
  - **Portal Requirements Unverified:** Direct automated access to the Hack2skill participant portal failed due to browser connection limits. The exact submission form fields, character limits, branch/repository rules, video duration caps, and rubric elements (including whether F7/F8 are supplied) remain **owner-unverified**.
  - **Submission Deadline:** Public announcements reference Sunday 29 November 2026 at 11:59 PM IST and up to 3 submission attempts (with typically the last attempt evaluated). This must be verified by the owner on their live dashboard.
  - **Release State Deficiencies:** The repository currently has no Git repository initialized (`.git` is absent), no root `README.md`, no public cloud deployment, no demo video, no LinkedIn post, and no prepared AI disclosure statement.
  - **Capability Freeze:** Prompt 11B remains **BLOCKED**; proposed schedule generation and household exposure reduction calculations are withheld per DEC-043/DEC-052. All secondary features (coordinator mode, transport/CO2e, indoor numerical estimates) are unavailable/deferred.
- **Safe Interim Behaviour:**
  - Freeze scope strictly to existing, tested capabilities. Do not reopen Prompt 11B or execute Prompts 11D.2 through 11D.6.
  - Owner must manually log in to Hack2skill to verify all submission fields before proceeding.
  - Do not initialize Git, push code, deploy, or submit without explicit owner approval.
  - Golden path demo must exclusively feature: locality selection, modelled/forecast air data with ~45 km grid attribution, 1,440-minute baseline routine, deterministic abstention response (`proposed: null`), source-checked indoor actions (`not_assessed`), session-only user-reported action logging, explicitly labelled historical replay forecast demonstration (abstaining), and offline stale air context.
- **Evidence:** `docs/submission/deadline-requirements-and-scope-freeze.md`, DEC-052.


## 20. Remaining Owner Release Actions & Submission Checklist (2026-11-29)

- **Status:** **ACTIONABLE BY OWNER PRIOR TO DEADLINE (11:59 PM IST)**
- **Open Action Items for Project Owner:**
  1. **Hack2skill Dashboard Inspection:** Verify official form inputs, remaining attempt count, and whether any specific rubric items (F7/F8) are disclosed on the live portal.
  2. **Git Repository Initialization:** Authorize and execute `git init -b main`, stage files (verifying `.gitignore` exclusions), commit, and push to an empty public GitHub repository.
  3. **Public Deployment:** Deploy frontend to Vercel/Netlify and backend to Render/Railway/Fly.io. Confirm public HTTPS endpoints are responsive.
  4. **Video Walkthrough Recording:** Record a 2–3 minute video demonstrating the honest golden path (locality selection, atmospheric context with provenance, 1,440-minute baseline routine confirmation, and fail-closed deterministic plan abstention).
  5. **LinkedIn Build-in-Public Post:** Copy the approved draft from `docs/submission/submission-assets.md` §6, populate live GitHub and deployment URLs, and publish with the required event hashtags (`#PromptWars`, `#Hack2skill`, `#GenAI`).
  6. **Portal Form Submission:** Copy the elevator pitch, architecture summary, data limitations, and AI tooling disclosure into the Hack2skill Challenge 06 submission form and submit before 11:59 PM IST.
- **Evidence:** `docs/submission/submission-package-review.md`, DEC-053.
