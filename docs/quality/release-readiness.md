# CQ-03 Full Regression, Dependency and Release Verification (2026-11-29)

**CQ-03 disposition:** **PASS for local regression and dependency verification.**
**Overall release disposition:** **CONDITIONAL — not approved.** Prompt 11B remains **BLOCKED**.
**Scope:** F-10 dependency ownership, locked runtime/dev installation, advisory scans, relevant regressions, production build, and read-only public smoke checks. No deployment or submission was performed.

## CQ-03 evidence

| Area | Result | Evidence |
| --- | --- | --- |
| Backend regression | **PASS** | 239 passed, 0 failed, 0 skipped using the documented Windows Selector/ASGI configuration in a fresh Python 3.12 development-lock environment. |
| Registry validation | **PASS** | 3 passed, 0 warnings with `-W error`. |
| Frontend tests | **PASS** | 23 passed, 0 failed, 0 skipped. The Node runner printed `WebSocket server error: Port 24678 is already in use`; it did not fail a test. |
| Type check and production build | **PASS** | TypeScript reports 0 errors. Vite transformed 1,585 modules; JS 215.34 kB (66.42 kB gzip), CSS 15.95 kB (4.49 kB gzip). |
| Python install integrity | **PASS** | Clean Python 3.12 runtime environment installed the runtime lock and passed `pip check`; clean dev environment resolved 30 compatible packages. The deployment app entry point imported successfully. |
| Dependency advisories | **PASS** | `npm --prefix frontend audit --audit-level=low`: 0 vulnerabilities. `pip-audit` found no known vulnerabilities in either Python lock. |
| Deployment configuration | **PASS locally** | `vercel.json` still installs only `backend/requirements.txt`; regression test asserts this contract, runtime-only contents, pinned requirements, and hashes. |
| Public smoke | **PARTIAL PASS** | Read-only requests to `/`, `/api/v1/health`, `/api/v1/ready`, and `/api/v1/localities` returned HTTP 200. Health reports `environment=development`. CQ-03 lock changes remain local and were not deployed. |
| Product release gate | **BLOCKED** | Prompt 11B remains blocked; no optimizer connection to the public plan route. Production environment configuration must be reconciled with the health response before release. |

### Commands and counts

- Backend: `C:\Users\VEDANT\AppData\Local\Temp\vayu-cq3-dev-locked\Scripts\python.exe -c "import asyncio, os, pytest; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); os.environ['VAYU_RUN_WINDOWS_ASGI_TESTS']='1'; raise SystemExit(pytest.main(['-q','backend/tests']))"` — **239 passed**.
- Registry: `C:\Users\VEDANT\AppData\Local\Temp\vayu-cq3-dev-locked\Scripts\python.exe -m pytest -q scripts/tests -W error` — **3 passed**.
- Focused dependency boundary: `C:\Users\VEDANT\AppData\Local\Temp\vayu-cq3-dev-locked\Scripts\python.exe -m pytest -q backend/tests/test_quality_remediation.py` — **5 passed**; includes the new production-manifest/deployment assertion.
- Frontend: `npm --prefix frontend test` — **23 passed**; `npm --prefix frontend run type-check` — passed; `npm --prefix frontend run build` — passed.
- Python advisory scans: `uvx --from pip-audit pip-audit -r backend/requirements.txt` and `uvx --from pip-audit pip-audit -r backend/requirements-dev.txt` — no known vulnerabilities found.
- Frontend advisory scan: `npm --prefix frontend audit --audit-level=low` — found 0 vulnerabilities.
- Runtime install verification: `C:\Users\VEDANT\AppData\Local\Temp\vayu-cq3-runtime-locked\Scripts\python.exe -m pip install -r backend/requirements.txt`; then `C:\Users\VEDANT\AppData\Local\Temp\vayu-cq3-runtime-locked\Scripts\python.exe -m pip check` — no broken requirements. `C:\Users\VEDANT\AppData\Local\Temp\vayu-cq3-runtime-locked\Scripts\python.exe -c "from backend.main import app; print(app.title); print(len(app.routes))"` imported `backend.main:app` successfully.
- The backend suite hangs in the restricted Windows sandbox during its ASGI socket tests; the same unchanged suite completed successfully using the documented Selector/ASGI setup outside that sandbox.

### Dependency decision

`backend/requirements.in` and `backend/requirements-dev.in` retain reviewed direct-dependency ranges. `backend/requirements.txt` is the universal Python 3.12 runtime lock with transitive pins and SHA-256 artifact hashes; it excludes pytest. `backend/requirements-dev.txt` layers test tooling over the same runtime inputs. `vercel.json` continues to run `python -m pip install -r backend/requirements.txt`. The frontend lockfile was not changed. One new test protects this deploy/runtime boundary.

### Remaining release limitations

- The public deployment was smoke-tested but not redeployed from the CQ-03 worktree. Its health endpoint currently reports `environment=development`, although health/readiness/locality checks return 200.
- Prompt 11B remains **BLOCKED**. This work does not assert a complete validated household plan, independently revalidate live environmental providers, or exercise all production rate-limiting, logging, and retention controls.
- Automated accessibility and performance evidence in earlier dated sections is historical and was not repeated in CQ-03. Evaluation scores are not inferred or guaranteed.

---

# Prompt 16C Release Readiness (historical verification record)

**Date:** 2026-11-25  
**Prompt 16C disposition:** **PASS** for the remediation and verification scope.  
**Overall release disposition:** **CONDITIONAL PASS — not approved for release.**  
**Prompt 11B:** **BLOCKED**. **Prompt 17:** not started.

## 16C gate summary

| Area | Status | Evidence / remaining issue |
| --- | --- | --- |
| Frontend tests/type-check/build | **PASS** | 23 tests pass; type-check passes; production build passes with Vite `7.3.8` |
| Backend regression/API integration | **PASS under supported test environment** | 229 tests pass, 0 skips, using the Windows Selector policy and existing HTTPX opt-in |
| Registry pytest harness | **PASS** | 3 tests pass with `-W error`; the existing `valid_source_ids` fixture was already present in the working tree |
| Dependency security | **PASS for advisory closure** | `npm audit` reports 0 vulnerabilities; `pip-audit` reports no known vulnerabilities in 30 installed packages or the requirements resolution; unpinned Python requirements still require re-audit on future installs |
| Scientific/data integrity | **CONDITIONAL PASS** | The UI and replay still abstain/label correctly; no live source accuracy, AQI, policy, or indoor-factor verification was added |
| Browser/PWA | **PASS for the tested flow** | 35/35 checks pass in Chromium `156.0.8078.4` and Chrome `158.0.8127.38`, including offline shell reload, stale labels, reconnect, storage, export and deletion; install prompt, real-device quota and screen-reader behavior remain unverified |
| Accessibility | **PASS for automated/keyboard scope** | axe WCAG A/AA reports no violations at desktop and 390 px; incomplete contrast groups were manually reviewed; 38 keyboard stops, visible focus, Hindi `lang="hi"`, reduced motion and mobile reflow pass; no WCAG conformance claim |
| Performance | **CONDITIONAL PASS** | Bundle sizes recorded (`215.26 kB` JS / `66.37 kB` gzip; `15.95 kB` CSS / `4.49 kB` gzip); no Web Vitals or low-bandwidth profile |
| Production deployment security | **CONDITIONAL PASS** | TLS, headers, reverse-proxy behavior verified on Vercel deployment (`https://vayuai-self.vercel.app`); distributed rate limiting, logging and retention remain unexercised in production; Vercel backend 500 defect (DEC‑054) is resolved; deployment‑smoke‑test.md confirms all `/api/v1/*` routes return 200 with correct provenance. |
| Git/source review | **CONDITIONAL PASS** | Workspace still has no usable Git metadata; review used file inventory and test/build outputs |
| Complete validated household journey | **BLOCKED** | Prompt 11B still lacks the verified planning-data builder and proposed-schedule path |

## 16C closure notes

- The Vite high advisory and esbuild moderate advisory are closed for the installed toolchain: `vite@7.3.8` and `esbuild@0.28.2` are outside the affected ranges, and both `npm audit` and the production build pass. `npm outdated` still lists Vite `8.3.8` as the latest major; that is a maintenance choice, not an open advisory.
- The registry pytest harness now passes without weakening assertions. The fixture was already present in the working tree; 16C verified it with warnings treated as errors.
- Python dependency scanning was completed in an isolated environment: `pip-audit 2.10.1` found no known vulnerabilities in the project virtual environment or the requirements resolution. `backend/requirements.txt` remains unpinned.
- The offline browser defect was a real service-worker cache-matching bug, not a test artifact. `Vary: Origin` on static responses caused `cache.match(request)` to miss cached module/style assets. The worker now uses `{ ignoreVary: true }` for the allowlisted same-origin shell cache, and the regression test requires that option.
- Accessibility fixes darkened the section eyebrow color, darkened the welcome gradient endpoint, brightened the welcome eyebrow, and contained the absolutely positioned screen-reader table label. The mobile horizontal overflow at 390 px was eliminated.
- No live provider response, optimizer proposal, claim, or validated household plan was produced or asserted. Prompt 11B remains **BLOCKED** and Prompt 17 was not started.

## Prompt 11C data-readiness addendum (2026-11-26)

- **Disposition:** Prompt 11C is complete as an investigation, with **NO-GO** for connecting the deterministic optimizer to the public plan route. The release disposition remains **CONDITIONAL PASS — not approved**; Prompt 11B remains **BLOCKED**.
- **Evidence:** `docs/data-readiness/` contains eight reports plus valid `provider-probe-results.json`, `caqm-grap-verification.json`, and `open-meteo-spatial-grid.json`. Live probes found Open-Meteo model context only; data.gov.in keyless HTTP 400; CPCB/OpenAQ authentication failures; no verified station/sensor mapping; only two unique Open-Meteo PM2.5 series across five Delhi localities.
- **Policy:** CAQM's latest listed order (2026-11-17, document 32223) keeps Stage I + Stage II invoked and revokes Stage III; no current-stage API exists and manual re-verification is required. GRAP registry rows remain unverified and skipped by the policy engine.
- **Blocking inputs:** live station observations/National AQI, defensible indoor factors, adult-confirmed household move options, automated GRAP status, unconditional Open-Meteo cadence/licence, and source-registry URL fixes.
- **Verification:** both readiness JSON artifacts parse; `python -m pytest -q scripts/tests -W error` -> 3 passed. No production code changed, so no production regression suite was required for this documentation-only investigation.

## 16C required before release

1. Complete Prompt 11B's verified planning-data and proposed-schedule prerequisites before claiming a validated household plan.
2. Exercise production deployment controls: TLS, security headers, reverse-proxy behavior, distributed rate limiting, logging, retention and secret management.
3. Complete real-device/PWA acceptance, install-prompt behavior, screen-reader testing, 200% zoom/reflow, and cross-browser checks beyond Chromium/Chrome.
4. Re-audit Python dependencies on a defined cadence because `backend/requirements.txt` is unpinned.
5. Record repeatable Web Vitals and low-bandwidth performance results if performance is a release criterion.

## 16B historical gate summary

| Area | Status | Evidence / remaining issue |
| --- | --- | --- |
| Frontend tests/type-check/build | PASS | 23 tests pass; type-check and production build pass |
| Backend regression/API integration | PASS under supported alternate test environment | 229 tests pass, 0 skips, using Windows Selector policy outside sandbox and existing HTTPX opt-in |
| Registry pytest harness | BLOCKED | 1 pass, 2 errors: undefined `valid_source_ids`; one test warning |
| Dependency security | BLOCKED for public release | npm audit reports high Vite and moderate esbuild advisories; major upgrade indicated; Python scan unavailable |
| Scientific/data integrity | CONDITIONAL PASS | UI and replay abstain/label correctly; no live source accuracy or policy verification |
| Browser/PWA | CONDITIONAL PASS | Production preview checked; offline/install/reconnect/device storage not checked in browser |
| Accessibility | CONDITIONAL PASS | Semantic/labels reviewed; no automated contrast, keyboard-only, screen-reader or mobile test |
| Performance | CONDITIONAL PASS | Build asset sizes recorded; no Web Vitals/low-bandwidth profile |
| Git/source review | CONDITIONAL PASS | Workspace has no usable Git metadata; source reviewed manually, no history initialized |
| Complete validated household journey | BLOCKED | No optimizer-generated proposed schedule through public route; Prompt 11B remains blocked |

## Required before release

1. Review and test a patched Vite/esbuild upgrade; rerun `npm audit`, frontend tests, type-check and production build.
2. Repair the registry pytest fixture/test harness and rerun it.
3. Run a Python dependency advisory scan in a supported environment.
4. Complete real-browser/device offline, reconnect, install, IndexedDB and deletion checks.
5. Complete keyboard, contrast, screen-reader and narrow-viewport checks; record measurable performance results.
6. Resolve Prompt 11B's verified data and proposed-schedule prerequisites before claiming a complete validated clean-air plan.

No Prompt 17 deployment or submission work was started.

## File inventory reviewed

- **Implementation/test change from the cache regression:** `frontend/src/services/localData.ts` now accepts the provider's validated live quality label; `frontend/tests/privacy-offline.test.mjs` verifies it remains eligible for explicitly stale offline use.
- **Updated control/architecture records:** `docs/EXECUTION_STATE.md`, `docs/DECISION_LOG.md`, `docs/OPEN_QUESTIONS.md`, and `docs/architecture.md`.
- **New privacy/security guidance:** `docs/privacy.md`, `docs/threat-model.md`.
- **New audit reports:** the seven files in `docs/quality/`.
- Workspace Git metadata is absent. This file inventory and source review are the available alternative to a Git diff; no repository history was created or changed.

Deployment status: BLOCKED � Vercel backend 500 due to service-root import defect (DEC-054); configuration fix applied locally; redeploy pending.

