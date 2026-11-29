# VAYU — Submission Assets & Form Drafts

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Hackathon:** Hack2skill PromptWars Virtual Challenge 06 (Urban Air Quality Assistant)  
**Date:** 2026-11-29  
**Status:** DRAFT FOR OWNER REVIEW (Do not submit or publish without owner approval)  

---

> [!IMPORTANT]
> **Owner Review Notice:**  
> All text below adheres strictly to the truthful scope established in [docs/submission/deadline-requirements-and-scope-freeze.md](deadline-requirements-and-scope-freeze.md) and DEC-052. No speculative metrics, hallucinated AI capabilities, or unverified claims are included. The owner should review, copy, and adapt these drafts when completing the Hack2skill portal form and publishing the build-in-public social update.

---

## 1. Concise Project Description (for Portal Form / Elevator Pitch)

### Short Description (< 300 characters / 50 words)
> **VAYU (Counterfactual Clean-Air Planner)** is an evidence-grounded urban air decision intelligence prototype for Delhi. It models complete 24-hour baseline routines, transparently labels data provenance, and deterministically abstains from speculative health claims when environmental inputs are unverified.

### Medium Description (< 1,000 characters / ~150 words)
> Most air quality tools display passive outdoor AQI readings that fail to reflect personal exposure across home, work, and transit environments. **VAYU** is an architectural prototype for an adult-managed household clean-air assistant in Delhi/NCR. 
> 
> Rather than hallucinating personalized advice, VAYU introduces scientific discipline:
> 1. **Complete 24-Hour Timeline Domain:** Enforces a 1,440-minute contiguous daily schedule representation with zero gaps or overlaps.
> 2. **Truthful Data Provenance:** Every metric is explicitly labelled as `Observed`, `Forecast`, `Modelled`, `User-reported`, or `Verified`.
> 3. **Fail-Closed Deterministic Abstention:** When monitoring stations are unreachable or indoor factors are unverified, VAYU safely preserves the user's baseline and explains why, rather than generating unvalidated schedule shifts.
> 4. **Local-First Privacy:** Operates without accounts; adult-confirmed profiles remain in local browser storage, and the backend persists no personal data.

---

## 2. Technical Architecture Summary

### Summary for Submission Technical Field
> VAYU is architected as a lean, single-service modular system designed for scientific repeatability and zero infrastructure bloat:
> 
> - **Backend (Python 3.12 + FastAPI):** Built around strict domain boundaries. Calculations (concentration-time exposure proxy $\sum C_i \cdot \Delta t_i$, timeline normalization, CPCB AQI breakpoints, policy precedence filtering, and swap optimization) are pure, deterministic Python functions. External air telemetry is normalized through dedicated provider adapters with bounded TTL caching. Request and response contracts are strictly validated using Pydantic v2.
> - **Frontend (React 18 + TypeScript + Vite PWA):** A responsive, accessible environmental intelligence interface adhering to WCAG 2.1 A/AA standards. Implements client-side contract validation, runtime error boundaries, a service worker for offline application shell precaching, and versioned IndexedDB for local household profile persistence and stale offline air context presentation.
> - **Trust & Claim Boundary:** Language models are strictly prohibited from generating numerical values. Numerical impact claims are minted solely by server-side deterministic algorithms into typed claim objects and verified by an independent server-side validator before rendering.
> - **Infrastructure Discipline:** No microservices, distributed caches (Redis), spatial databases (PostGIS), or vector stores were introduced, preserving sub-second build times and a 1.72 MB repository footprint.

---

## 3. Data Sources & Limitations Statement

### Official Disclosure Statement
> VAYU operates under strict data provenance invariants. The current prototype relies on the following verified and characterized sources:
> 
> 1. **Open-Meteo Air Quality API (Verified Active):** Provides modelled current conditions and 24-hour hourly forecasts based on the CAMS Global atmospheric model (~45 km spatial grid). Data is used under CC BY 4.0 with attribution; free API access is non-commercial. Due to the ~45 km grid scale, localized street-level variations cannot be resolved (4 of 5 Delhi pilot zones share identical values).
> 2. **CPCB / CAAQMS (Disabled Live, Authentic Fixtures):** Real-time data.gov.in access requires API authentication and an authenticated schema that is not currently verifiable. CPCB live retrieval is disabled (`AUTH_REQUIRED`), and an authentic reference fixture is used for offline schema verification.
> 3. **National AQI & Current GRAP (Explicitly Unavailable):** National AQI is not displayed because CPCB multi-pollutant 24-hour station averages are unavailable. CAQM GRAP stage is not displayed because no automated current-stage API exists; GRAP stage numbers are never inferred from AQI.
> 4. **Indoor Air Factors (Empty Registry / Unvalidated Model):** Published Indian residential studies show wide variations ($F_{I/O} \approx 0.4\text{ to }2.7$). Because generalized indoor factors cannot be scientifically defended for individual Delhi homes, the indoor scenario registry is empty (`status: unavailable`) and the indoor differential model remains labelled `Unvalidated`.
> 5. **Action Library (Source-Checked):** Contains 22 curated actions (7 indoor) mapped to official sources (MoHFW/NCDC, CDC, EPA). All entries are labelled `source-checked` (not expert-reviewed) and their real-time applicability is labelled `not_assessed`.
> 6. **User-Reported Actions:** Action completions checked by users are session-only and labelled `User-reported`. They do not establish measured pollution reductions or health outcomes.

---

## 4. Testing & Quality Evidence Summary

### Evidence Statement (Based on Prompt 16C Verified Audit)
> VAYU's implementation was verified through rigorous test-driven audits across backend, frontend, security, accessibility, and scientific logic:
> 
> - **Backend Regression Suite:** **229 tests passed in 2.33s** (0 failures, 0 skips outside sandbox). Comprehensive coverage of 1,440-minute timeline domain invariants, midnight crossing decomposition, CPCB AQI breakpoint interpolation, policy engine hierarchy, golden exposure calculations, deterministic optimizer constraints, server-minted claim verification, API fail-closed abstention, and historical replay.
> - **Frontend Regression Suite:** **23 tests passed in 1.48s** (0 failures, 0 skips); TypeScript type checking passed with **0 errors**. Tests verify API contract validation, error boundary mappings, claim lookup gates, IndexedDB schema migration/rejection, export/deletion controls, and service worker shell precaching.
> - **Evidence Registry Integrity:** **3 automated tests passed** with `-W error` verifying 16 evidence sources, 8 policy rows, and 22 Action Library interventions against schema requirements and primary citations.
> - **Security Audits:** `npm audit --audit-level=low` reported **0 vulnerabilities** across 72 packages (`vite@7.3.8`, `esbuild@0.28.2`). Isolated `pip-audit` reported **0 vulnerabilities** across installed backend packages.
> - **Accessibility & PWA Verification:** `axe-core 4.11.0` automated scan reported **0 WCAG 2.1 A/AA violations** across desktop (`1440x900`) and mobile (`390x844`) viewports. Production preview verified 35/35 PWA lifecycle checks in Chromium and Chrome, including offline reload, reconnect recovery, and stale data presentation.

---

## 5. AI Usage Disclosure Draft

### Hackathon AI Tooling & Runtime Disclosure
> **1. Development-Time AI Usage:**
> - **Tool:** **Google Antigravity** (IDE and AI-assisted engineering agent).
> - **Role:** Used as an intelligent pair programmer for codebase reconnaissance, test design, scaffolding, type checking, refactoring, and documentation alignment. All generated code was subjected to strict test gates and human/agent code review in accordance with `AGENTS.md`.
> 
> **2. Runtime GenAI Architecture & Intentional Disablement:**
> - **Architecture:** The backend incorporates a typed, provider-independent `ModelGateway` interface intended for natural-language schedule parsing and contextual explanations.
> - **Safety Decision:** Google Gemini API terms (effective March 23, 2026) prohibit use in client applications directed towards or likely to be accessed by minors, and prohibit clinical practice or medical advice. Because VAYU serves households with school-going children, **the runtime LLM connection was intentionally code-locked to `disabled`**.
> - **Current Behavior:** The application operates deterministically in full **No-LLM template mode**. General natural language parsing and runtime model generation are inactive; routine construction uses adult-confirmed structured presets.
> - **Scientific Invariant:** Under no circumstances is an AI model permitted to calculate or alter numerical exposure values, AQI categories, or safety constraints. All numbers are minted by server-side deterministic Python modules.

---

## 6. LinkedIn "Build-in-Public" Post Draft

*(Draft for owner review. Do not publish until repository and deployment links are confirmed.)*

```markdown
🌍 Building trustworthy environmental intelligence: Why our clean-air assistant knows how to say "I don't know."

During winter in Delhi NCR, severe smog episodes push PM2.5 levels beyond hazardous thresholds. Most air quality apps display a single outdoor AQI reading and offer generic advice like "stay indoors"—ignoring the fact that families commute, work, and spend 90% of their time in micro-environments where exposure varies drastically.

For Hack2skill PromptWars Challenge 06, we built VAYU (Counterfactual Clean-Air Planner), an evidence-grounded decision intelligence prototype designed with one core principle:
👉 Scientific honesty over hallucinated precision.

Key engineering highlights:
⏱️ Complete 24-Hour Timeline Domain: Human exposure doesn't happen in isolated trips; VAYU models contiguous, gapless 1,440-minute daily routines with strict mathematical invariants.
🏷️ Truthful Data Provenance: Every single value is explicitly tagged as Observed, Forecast, Modelled, User-reported, or Verified.
🛑 Deterministic Abstention: If indoor sensors are uncalibrated or station data is unreachable, VAYU deterministically preserves the baseline and explains why—it never invents fake schedules or fabricated health outcomes.
🔒 Privacy-by-Design: Zero child data, no precise GPS tracking, and no cloud profile storage. Everything runs locally in browser storage.
🛡️ AI Safety: Developed using Google Antigravity. To honor strict minor-safety and medical use terms, runtime LLM calls are code-locked off, running 100% on deterministic Python.

229 backend tests, 23 frontend tests, 0 npm/pip vulnerabilities, and 0 WCAG accessibility violations.

Check out our open-source codebase and live prototype:
🔗 GitHub: [INSERT_GITHUB_REPO_URL]
🌐 Live Preview: [INSERT_DEPLOYMENT_URL]

#PromptWars #Hack2skill #GenAI #GoogleAntigravity #BuildInPublic #CleanAir #DataIntegrity #DelhiSmog
```

---

*Draft prepared by the Documentation and Repository-Release Engineer on 2026-11-29. Review and customize before final submission.*
