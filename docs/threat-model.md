# VAYU Threat Model

**Reviewed:** 2026-11-25  
**Scope:** Guest React/Vite client, FastAPI API, provider adapters, local browser storage, fixed replay archive, optional planner boundary.

## Assets and trust boundaries

| Asset / boundary | Threat | Existing control | Residual risk |
| --- | --- | --- | --- |
| Adult-confirmed household schedule in browser | Local disclosure, XSS, malicious extension, shared device | Allowlisted versioned IndexedDB schema; explicit save/export/delete; no raw routine text; React text rendering; no URL profile fields | Browser storage is not encrypted and is readable by same-origin script/device users |
| Household profile sent to backend after confirmation | Unauthorized retention or log disclosure | Guest API; request schemas; no backend profile store; privacy-aware logging | Request exists transiently in process/network; production TLS, access logs, retention and deployment controls are not audited here |
| Provider air-quality payloads | Malformed values, stale or wrong-source data, cache poisoning | Provider adapters normalize/validate; provenance and timestamps retained; stale/quality gates; frontend boundary validation | Live source terms/data were not independently reviewed in this audit |
| API error boundary | Stack trace or secret leakage | Typed errors and safe response handlers; provider/model details suppressed | Production gateway/server logging configuration was not reviewed |
| Service worker/cache | Sensitive API/profile response persisted or stale air shown as current | Same-origin shell allowlist; `/api` bypass; no runtime API cache; validated public air IndexedDB records render stale | Browser service-worker lifecycle/offline behavior not fully exercised on device |
| Historical archive | Path traversal, oversized/malformed archive, station misattribution | Fixed server-controlled path; 128,000-byte bound; duplicate JSON field rejection; station/provenance checks; shared parser; archived label | Fixture itself is a model grid and not station data; archive review does not establish broader source authorization |
| Planner/model boundary | Prompt injection, unsupported actions/numbers, private data leakage | External model gateway remains disabled; structured schema and deterministic no-LLM path; claims are server-side and validated | Model/provider terms and runtime are not applicable until activation; re-review required before any enablement |
| Development toolchain | Exposed dev server or vulnerable dependency behavior | Vite used for local development/build; production output contains built assets | Prompt 16C verified `npm audit` returned 0 vulnerabilities (`vite@7.3.8`, `esbuild@0.28.2`); dev server should remain bound to localhost |

## Security review observations

- CORS uses an explicit origin list in application configuration.
- Request and response contracts are Pydantic/TypeScript validated; route handlers orchestrate services rather than calculate outcomes.
- No untrusted HTML injection was found in the reviewed frontend. Provider and user strings are rendered as text.
- No root `.env` file is present; `.env.example` contains configuration placeholders. This review did not run a dedicated secret-scanning product.
- The historical API does not accept a caller-supplied file path.
- No cloud persistence or authentication was introduced.

## Required release actions

Prompt 16C completed the Vite/esbuild advisory remediation (`vite@7.3.8`, `esbuild@0.28.2`) and isolated Python `pip-audit` scan (0 vulnerabilities). Before any future public cloud deployment, assess production TLS, reverse-proxy request limits, CORS origin configuration, security headers, observability/log retention, and backup/deletion behavior. Keep Prompt 11B blocked until data and plan-validation prerequisites are met.
