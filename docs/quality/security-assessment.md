# Prompt 16C Security Assessment

**Date:** 2026-11-25  
**Disposition:** PASS for dependency-advisory closure and the reviewed code scope. Release remains conditional on production deployment controls and the blocked planning prerequisite.

## 16C dependency audit

| Check | Result |
| --- | --- |
| `npm ci` | 72 packages installed; 0 vulnerabilities |
| `npm audit --audit-level=low` | **0 vulnerabilities** |
| Installed frontend toolchain | `vite@7.3.8`, transitive `esbuild@0.28.2`, `@vitejs/plugin-react@4.7.0` |
| `pip_audit --path ".venv\Lib\site-packages" --format json` | No known vulnerabilities across 30 installed packages |
| `pip_audit -r backend\requirements.txt --format json` | No known vulnerabilities |

The working tree already contained the Vite `7.3.8` / esbuild `0.28.2` upgrade when 16C began; the 16B report had recorded Vite `^5.4.11`. This review verified the installed versions, lockfile install, build, tests, and audit result rather than performing another major upgrade. Vite `7.3.8` is outside the advisory range `<=6.4.3`; esbuild `0.28.2` is outside `<=0.24.2`. `npm outdated` still lists Vite `8.3.8` as the latest major, which is a maintenance consideration, not an open advisory.

`npm ci` emitted `npm warn allow-scripts esbuild@0.28.2 (postinstall: node install.js)`. The production build and all frontend tests succeeded, so the warning did not prevent the required esbuild binary from working. No dependency was added or removed during 16C.

## 16C reviewed changes

- The service worker now matches cached shell requests with `{ ignoreVary: true }`. Static hosts can add `Vary: Origin`; the install-time precache fetch has no `Origin`, while module and stylesheet requests do. Without this option, offline parser subresources fail even though the shell navigation is served. The cache remains restricted to allowlisted same-origin shell paths, and `/api` interception/caching remains disabled.
- The cache contains only public build assets (`/`, `/index.html`, `/favicon.svg`, `/manifest.webmanifest`, `/assets/*`). Ignoring `Vary` on these public, same-origin assets does not create a cross-origin or private-response cache path.
- No secrets, `.env` file, credential, or private endpoint was introduced. The API bypass, CORS allowlist, strict schemas, and React text rendering remain unchanged.
- `backend/requirements.txt` remains unpinned. The clean `pip-audit` result applies to the resolved versions installed in the project virtual environment and to the manifest resolution at scan time; future installs must be re-audited.

## 16C open security work

Production TLS, response headers, reverse-proxy behavior, distributed rate limiting, log retention, and deployment secret management were not exercised. This is not a penetration test or a production deployment review. Prompt 11B remains blocked, so no validated household plan or numerical claim path was introduced.

## 16B historical report

### Prompt 16B Security Assessment

**Date:** 2026-11-25  
**Disposition:** Conditional; dependency remediation and deployment checks remain open.

## Dependency audit

`npm audit --audit-level=low` exited 1 and reported two advisories:

- **High — Vite**: GHSA-587h-7wmj-h5pm, affected range `<=6.4.3`, concerning `launch-editor` path checking on Windows. The project declares Vite `^5.4.11`.
- **Moderate — esbuild**: GHSA-67mh-4wv8-2f99, affected range `<=0.24.2`, used transitively by Vite and related to development-server cross-origin requests.

The audit indicates a fix through Vite 8.3.8, which is a major-version upgrade. No dependency files were changed. Treat the vulnerable development server as unsuitable for exposure to untrusted networks until a reviewed update is tested. These advisories do not mean the generated static assets execute Vite's development server code, but they remain a toolchain and release-process risk.

Python scanner status: `pip-audit` is unavailable (`No module named pip_audit`) and `.venv\Scripts\python.exe -m pip check` cannot run because the environment has no `pip` module. No Python CVE scan is claimed.

## Manual source review

- CORS is configured with explicit origins.
- Provider responses and API request/response contracts are validated at boundaries.
- Frontend rendering uses React text nodes; no `dangerouslySetInnerHTML` or dynamic evaluation path was found in the targeted source search.
- No root `.env` file exists; `.env.example` is present. No dedicated secret scanner was run.
- Service worker restricts cache to same-origin shell paths and bypasses `/api`; it does not cache arbitrary responses.
- IndexedDB schema is strict and adult-confirmed; malformed/future-schema records are removed. Browser storage remains readable by same-origin script and device-profile users.
- Archive loading has a fixed path, 128 KB size cap, duplicate-key rejection and source/station metadata checks.
- External LLM calls remain disabled; no model-provided measurements or impact numbers are trusted.

## Open security work

Review the Vite upgrade and rerun all frontend checks plus `npm audit`; scan Python dependencies in a supported environment; assess production TLS, headers, proxy/rate-limit configuration, CORS, logs and retention. This assessment is not a penetration test or deployment review.
