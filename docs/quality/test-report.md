# Prompt 16C Test Report

**Date:** 2026-11-25  
**Disposition:** PASS for the 16C verification scope. Release readiness remains conditional; see [`release-readiness.md`](release-readiness.md).

## 16C executed

| Command | Result |
| --- | --- |
| `cd frontend; npm ci` | 72 packages installed; 0 vulnerabilities; npm reported an allow-scripts warning for the esbuild postinstall |
| `cd frontend; npm test` | **23 passed, 0 failed, 0 skipped** |
| `cd frontend; npm run type-check` | Passed (`tsc --noEmit`) |
| `cd frontend; npm run build` | Passed with Vite `7.3.8`; `dist/assets/index-BvcEY8Qb.css` 15.95 kB and `dist/assets/index-CJynsDaa.js` 215.26 kB |
| `.venv\Scripts\python.exe -m pytest -q scripts/tests -W error` | **3 passed, 0 warnings** |
| `.venv\Scripts\python.exe -c "import asyncio, os, pytest; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); os.environ['VAYU_RUN_WINDOWS_ASGI_TESTS']='1'; raise SystemExit(pytest.main(['-q','backend/tests']))"` | **229 passed in 2.33 s** |
| `pip_audit --path ".venv\Lib\site-packages" --format json` | No known vulnerabilities across 30 installed packages |
| `pip_audit -r backend\requirements.txt --format json` | No known vulnerabilities |
| Playwright production-preview check, bundled Chromium `156.0.8078.4` | **35 passed, 0 failed** |
| Playwright production-preview check, Chrome channel `158.0.8127.38` | **35 passed, 0 failed** |
| axe-core `4.11.0` WCAG A/AA scan, desktop and 390 px mobile | No violations; two incomplete color-contrast groups were manually reviewed |

The registry fixture `valid_source_ids` was already present in the working tree before this verification. The suite now passes with warnings treated as errors; no assertions were removed or weakened. The frontend suite retains 23 tests; the service-worker test gained an assertion requiring the cached shell asset to match with `ignoreVary: true`.

## 16C changes verified

- `vite@7.3.8`, transitive `esbuild@0.28.2`, and `@vitejs/plugin-react@4.7.0` are installed. `npm audit --audit-level=low` reports **0 vulnerabilities**. The installed Vite line is outside the affected `<=6.4.3` range; `npm outdated` still lists Vite `8.3.8` as the latest available major.
- The two frontend test servers now set `hmr: false`, removing the avoidable `WebSocket server error: Port 24678 is already in use` when both test files create Vite servers.
- The service worker matches allowlisted shell assets with `{ ignoreVary: true }`. This fixes offline module/style requests when a static host adds `Vary: Origin` to install-time cached responses.
- The accessibility CSS changes darken the section eyebrow color, darken the welcome-panel gradient endpoint, brighten the welcome eyebrow, and contain absolutely positioned screen-reader labels inside the routine table's scroll area.
- No live provider response was used by these checks. Browser/API values were controlled Playwright fixtures, and no numerical plan or claim was asserted.

## 16C coverage and limits

The browser checks cover service-worker activation/control, shell caching, API exclusion, IndexedDB profile create/read/migrate/reject, export, offline reload with stale labels, reconnect, stale-cache cleanup, and delete/cancel behavior. They do not verify install-prompt behavior, real-device storage quotas, screen-reader output, or live-provider accuracy. The Python audit reflects the advisory database at scan time; `backend/requirements.txt` remains unpinned, so future installs must be re-audited.

## 16B historical report

### Prompt 16B Test Report

**Date:** 2026-11-25

## Executed

| Command | Result |
| --- | --- |
| `cd frontend; npm test` | **23 passed, 0 failed, 0 skipped** |
| `cd frontend; npm run type-check` | Passed (`tsc --noEmit`) |
| `cd frontend; npm run build` | Passed (`tsc && vite build`) |
| `.venv\Scripts\python.exe -c "import asyncio, os, pytest; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); os.environ['VAYU_RUN_WINDOWS_ASGI_TESTS']='1'; raise SystemExit(pytest.main(['-q','backend/tests']))"` outside the restricted sandbox | **229 passed, 0 failed, 0 skipped, 1.71 seconds** |
| `.venv\Scripts\python.exe -m pytest -q scripts/tests` | **1 passed, 2 errors**, one `PytestReturnNotNoneWarning` |

The backend run included all four Windows-gated HTTPX ASGI endpoint tests (locality context, provider timeout, plan abstention, and incomplete-profile rejection). In the restricted sandbox, a bounded run hung before endpoint execution while the Windows Selector event loop initialized its socketpair. A faulthandler trace identified the blocking call in `socket.accept` during `_make_self_pipe`. The unchanged suite then passed outside that restriction with the documented opt-in configuration. No tests were deleted or weakened.

The registry pytest errors are in the existing harness: `test_policy_registry` and `test_action_library` request `valid_source_ids`, which is not a registered fixture. The one passing `test_source_registry` returns a set, causing a warning. Do not count the previously documented direct script check as a passing pytest run.

## Coverage and limits

Frontend tests cover API boundary validation, malformed/missing/stale data, abstention, invalid claims, safe text rendering, storage migration/corruption/export/deletion, stale offline display, cache eligibility, and worker shell/API-cache rules. Backend tests cover provider adapters, API orchestration, policy/AQI, optimizer/exposure/claims, and historical replay using controlled fixtures.

These results do not establish live-provider accuracy, production deployment behavior, real-device IndexedDB/offline behavior, or a validated household plan. `npm audit` is reported separately in [`security-assessment.md`](security-assessment.md).
