# Security & Privacy Policy — VAYU

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Document:** Security Policy, Vulnerability Disclosure & Privacy Standards  
**Last Updated:** 2026-11-29  
**Status:** Active Security Policy  

---

## 1. Security Philosophy & Standards

Security and user privacy are foundational requirements in VAYU, not post-development considerations. In accordance with [AGENTS.md](AGENTS.md) and [IDEATION.md](IDEATION.md), VAYU enforces zero-compromise engineering controls across all components.

VAYU operates as an environmental decision intelligence system serving families and community coordinators in Delhi. Protecting household routines, respecting statutory child privacy standards (e.g., India's Digital Personal Data Protection Act 2023 principles), and preventing hallucinated scientific claims are non-negotiable architectural invariants.

---

## 2. Reporting a Vulnerability

We take the security of VAYU seriously. If you discover a security vulnerability or privacy flaw:

1. **Do not disclose the vulnerability publicly** (e.g., in public issue trackers, forums, or social media).
2. **Contact the project maintainers** directly via the repository owner's registered communication channels or submission contact email.
3. Include detailed reproduction steps, proof of concept, and impacted components.
4. Maintainers will review the report and respond with an assessment and remediation plan.

---

## 3. Core Security & Privacy Controls

### 3.1 Secrets & Credential Management
- **Zero Secrets in Code:** API keys, database credentials, authentication tokens, and private keys are never committed to the repository.
- **Environment Isolation:** Application configuration is managed exclusively through environment variables validated at startup via Pydantic v2 `BaseSettings`.
- **Safe Templates Only:** The repository contains only `.env.example` with non-functional placeholders. `.env` and all secret extensions (`*.pem`, `*.key`, `*.cert`) are strictly ignored in `.gitignore`.

### 3.2 Child Safety & Privacy-by-Design
- **Zero Child Identifiers:** The application is strictly adult-operated. VAYU never collects children's names, dates of birth, school locations, or contact information.
- **No Identifiable Routine Tracking:** VAYU does not build persistent behavioural profiles or track individual children across time.
- **No Continuous Geolocation:** The system uses coarse urban zones (e.g., Central Delhi, East Delhi) rather than precise residential addresses or continuous GPS breadcrumbs.
- **Stateless Backend:** The FastAPI backend does not persist household profiles or routine data in any database. Request payloads exist only transiently in process memory during plan evaluation.
- **Local-First Browser Persistence:** Adult-confirmed schedules may be saved locally in the user's browser `IndexedDB` (`vayu-local-data`). Users retain complete ownership with dedicated "Export My Data" (JSON download) and "Delete All Data" (IndexedDB clearance) controls.

### 3.3 Runtime AI Safety & Model Isolation
- **No Active Runtime Model Connection:** In strict compliance with age-restriction safeguards (e.g., Google Gemini terms regarding under-18 clients), runtime LLM connections are code-locked to `disabled`. The application operates deterministically in full **No-LLM template mode**.
- **Server-Minted Numerical Claims:** Language models are strictly prohibited from generating numerical values, percentages, or concentrations. All mathematical claims are computed in deterministic Python, registered in a server-side claim registry, and verified by an independent validator before display.
- **Anti-Prompt-Injection Architecture:** The Model Gateway contract accepts only typed, structured identifiers (`action_id`, `claim_id`) and rejects any untrusted raw instructions or model-written calculations.

### 3.4 Data Integrity & Anti-Hallucination
- **Provenance Labels:** Every concentration value, forecast, and action carries an explicit provenance tag (`Observed`, `Forecast`, `Modelled`, `User-reported`, or `Verified`). Open-Meteo model-derived data is never labelled as a physical station observation.
- **Fail-Closed Deterministic Abstention:** If monitoring stations are unreachable, indoor factors are unverified, or timeline coverage is incomplete, VAYU deterministically refuses to calculate speculative numbers and returns an explicit `proposed: null` response with machine-readable abstention reasons.
- **Prohibition of Fabricated Outcomes:** User-reported action completions are tracked in browser session memory only and are explicitly tagged `User-reported`. They are never presented as verified pollution reductions or health outcomes.

### 3.5 Common Web Vulnerability Mitigation
- **Cross-Site Scripting (XSS):** The React frontend strictly renders user and API strings as text nodes. No `dangerouslySetInnerHTML` or dynamic DOM evaluations exist.
- **CORS Protection:** Cross-Origin Resource Sharing is locked down to explicit, verified development origins (`http://localhost:5173`, `http://127.0.0.1:5173`).
- **Input Validation:** Every HTTP request and external provider response is validated at the system boundary using strict Pydantic v2 schemas with type checks and range limits.
- **Safe Error Handling:** Centralized exception handlers catch internal errors, redact stack traces and file paths, and return generic, typed JSON error envelopes (`INTERNAL_SERVER_ERROR`).

---

## 4. Dependency & Toolchain Security

- **Regular Audits:** All frontend and backend dependencies are audited against known Common Vulnerabilities and Exposures (CVEs).
- **Vulnerability Status:**
  - `npm audit --audit-level=low`: **0 vulnerabilities** across 72 packages (`vite@7.3.8`, `esbuild@0.28.2`).
  - `pip-audit`: **0 vulnerabilities** across installed Python packages.
- **Service Worker Security:** The service worker precaches only an allowlisted set of same-origin static assets (`/`, `/index.html`, `/assets/*`) and strictly bypasses `/api/` routes to prevent caching private or stale API payloads.

---

## 5. Scope & Current Limitations

- **Production Deployment Controls:** Production TLS termination, HTTP Strict Transport Security (HSTS), reverse-proxy rate limiting, and server logging infrastructure must be evaluated on the target hosting provider during production rollout.
- **Browser-Side Encryption:** Data stored in browser `IndexedDB` is readable by same-origin scripts or local users with access to an unlocked device profile. Users are advised not to store sensitive profiles on shared, untrusted computers.

---

*For detailed architectural threat models and privacy flows, refer to [docs/threat-model.md](docs/threat-model.md) and [docs/privacy.md](docs/privacy.md).*
