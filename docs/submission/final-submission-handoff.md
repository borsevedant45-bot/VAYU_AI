# VAYU Final Submission Handoff

**Date:** 2026-11-29  
**Prepared for:** Owner review and submission  
**Governed by:** DEC-052 (Scope freeze), DEC-054 (Deployment remediation), DEC-043 (Prompt 11B block)

---
---
## 1. Official Cutoff & Timezone
- **Deadline:** 2026-11-29, 23:59 IST (India Standard Time, UTC+5:30)
- **Final submission attempt:** 3rd and last attempt (per Hack2skill rules; only latest attempt counts)
- **Cutoff verification:** Owner must confirm exact deadline and attempt count from Hack2skill Team Dashboard

---
---
## 2. Final Form Fields (Prepared Copy)
The following fields are ready for copy‑and‑paste into the Hack2skill portal:

| Field | Prepared copy |
| --- | --- |
| **Project title** | VAYU – Counterfactual Clean‑Air Planner |
| **Short description** | An adult‑managed clean‑air decision‑support prototype for Delhi that models 24‑hour exposure, distinguishes Modelled current conditions from Forecast data, and safely abstains when required inputs are missing. |
| **Full solution summary** | VAYU is a modular FastAPI + React PWA that demonstrates truthful counterfactual reasoning with deterministic abstention. The working prototype includes: locality selection across 5 Delhi zones; Open‑Meteo modelled current PM₂.₅ and hourly forecasts with explicit `Modelled`/`Forecast` provenance and ~45 km grid resolution; an editable 24‑hour adult‑confirmed baseline routine; a plan request that returns `proposed: null` with machine‑readable abstention reason codes; source‑checked indoor Action Library (7 entries, `not_assessed` applicability); user‑reported action logging (session‑only); a historical replay demo tagged `REPLAY / HISTORICAL DATA`; and an offline PWA shell with stale‑cache labels. No validated proposed schedule or household exposure reduction is generated – the planning route abstains when required station, indoor, or policy inputs are missing. |
| **Architecture / technology stack** | **Frontend:** React 18 + TypeScript (Vite PWA), IndexedDB for local profile cache, service‑worker‑bypassed `/api` routing. **Backend:** Python 3.12 + FastAPI service (single modular FastAPI backend, `vercel.json` services config, `root: "."` bundle base, explicit `entrypoint: "backend.main:app"`, `installCommand: "python -m pip install -r backend/requirements.txt"`). **Data:** Open‑Meteo Air Quality API (CC BY 4.0, modelled current & forecast, ~45 km grid). **No runtime LLM provider** – Google Antigravity used only as development IDE; the application runs fully deterministic offline. |
| **How the application works** | 1. Adult selects a Delhi zone → Open‑Meteo modelled current conditions + hourly forecast with explicit provenance and grid resolution. 2. Adult builds/confirms a 1,440‑minute baseline routine (zero gaps/overlaps). 3. Plan request → backend returns `proposed: null` with deterministic abstention reason codes (e.g. `INDOOR_SCENARIO_UNCERTAIN`). 4. Indoor action catalog shown with `not_assessed` applicability; user may log completed actions as `User‑reported` (session‑only). 5. Historical replay demo tagged `REPLAY / HISTORICAL DATA`; abstains from exposure calculations. 6. Offline PWA shell loads from cache with stale labels and original timestamps. |
| **Data sources & limitations** | - Open‑Meteo Air Quality API: modelled current PM₂.₅, hourly forecasts, ~45 km grid (CAMS Global), CC BY 4.0 attribution.  - CPCB / data.gov.in: access blocked (authentication required); no live station schema captured.  - Indoor scenario factors: registry empty; model remains `Unvalidated`; no reviewed factor triplets for Delhi households.  - CAQM GRAP orders: manually verified (latest: 2026‑11‑17, Stage I + II invoked).  - No live National AQI, no current GRAP stage, no street‑level precision. |
| **Actual testing evidence** | - Backend: 229 passed in 2.33 s (pytest, WindowsSelectorEventLoopPolicy).  - Frontend: 23 passed in 1.34 s (Vitest); type‑check 0 errors; production build 1.24 s.  - Registry integrity: 3 passed in 0.01 s (pytest `-W error`).  - Dependency security: `npm audit` 0 vulnerabilities; `pip-audit` 0 vulnerabilities.  - Accessibility: axe‑core 0 WCAG 2.1 A/AA violations at 1440×900 and 390×844.  - No live provider response, optimizer proposal, claim, or validated household plan was produced or asserted. |
| **Security / privacy statement** | - Zero child data collected (adult‑only operation).  - No persistent residential trails (no exact addresses, no continuous GPS).  - Local‑first storage: confirmed routines in browser IndexedDB (`vayu-local-data`) only on explicit adult request; backend is stateless.  - One‑click "Export My Data" and "Delete All Data" controls in the UI.  - Runtime AI isolation: no active LLM provider connection; Google Antigravity used solely as development IDE.  - Input sanitization: all inputs validated via Pydantic v2 schemas; UI rendered via native React text nodes (XSS‑free). |
| **AI development / runtime disclosure** | Google Antigravity was used as the IDE / assisted‑development tool only. No runtime LLM provider is enabled or connected. The application runs fully deterministic mode without any model API key or external AI call. |
| **Repository and deployment links** | - **Repository:** Not yet initialized (no `.git` directory). Owner must run `git init` and choose a public GitHub remote.  - **Deployment URL:** `https://vayuai-self.vercel.app` (public HTTPS; all `/api/v1/*` routes return 200 with correct provenance; privacy microcopy replaced).  - **Video:** Not yet recorded (see Section 4).  - **LinkedIn draft:** Prepared in `docs/submission/submission-assets.md` (A‑6). |
| **LinkedIn post draft** | See `docs/submission/submission-assets.md` A‑6 for the full draft. Includes hashtags `#PromptWars #Hack2skill #GenAI` and a brief honest description of the project and its current blocking state (Prompt 11B). |
| **Remaining owner actions** | 1. Verify portal fields from Hack2skill Team Dashboard (deadline, attempt count, required forms). 2. Initialize Git (`git init`, `git add`, `git commit`, `git push` to public GitHub). 3. Deploy the application (Vercel/Render/Railway/Fly.io) and confirm `/api/v1/health` and `/api/v1/localities` return 200. 4. Record a 2‑5 minute honest demo video (see Script & Shot List below). 5. Publish the LinkedIn post (draft in `submission-assets.md` A‑6) after deployment links exist. 6. Submit the Hack2skill Challenge 06 form before 23:59 IST on 2026‑11‑29. |

---
---
## 3. Exact Limitations to Disclose
- **Prompt 11B** is **BLOCKED** – no proposed schedule, no exposure comparison, no runtime AI personalization.
- **No validated household optimizer** or proposed schedule is available; the planning route returns `proposed: null` with reason codes.
- **National AQI, current GRAP stage, street‑level air quality** are unavailable.
- **Indoor PM₂.₅ estimates** are unavailable; the indoor model is `Unvalidated`.
- **4 of 5 Delhi localities share identical PM₂.₅ values** (≈ 45 km grid); the app displays this transparently.
- **Action Library entries are `source‑checked`, not `expert‑reviewed`**.
- **User‑reported receipts** are session‑only and not `Verified`.
- **No runtime LLM/provider** is connected; Google Antigravity was a development‑IDE tool only.

---
---
## 4. Video & Link Checks
### 4.1 Demo script & shot list (4‑minute cap, per portal convention)
| Time | Shot | Visual / Narration |
| --- | --- | --- |
| **0:00–0:25** | **Problem & positioning** | Adult narrator: “In Delhi winter, PM₂.₅ frequently exceeds 250 µg/m³. Standard AQI apps only show outdoor numbers. VAYU models the 24‑hour exposure a family actually experiences, and it tells you when the data isn’t good enough.” |
| **0:25–1:05** | **Locality + air context** | Switch to locality selector → select *Connaught Place / Mandir Marg* (Central Delhi). Show the air‑card: “Current PM₂.₅ 71.9 µg/m³, provenance **Modelled**, source Open‑Meteo, ~45 km grid, timestamp 12:30 IST. Forecast below…” Explicitly note “AQI and GRAP are Unavailable.” |
| **1:05–1:55** | **Build & confirm routine** | Show the 24‑hour routine editor. “I’m an adult and have reviewed these times and activities for this household.” Highlight the 1,440‑minute contiguity validator. |
| **1:55–2:35** | **Plan request + abstention** | Submit the routine. “Because indoor factors and live station data are unavailable, VAYU safely abstains – proposed schedule is null. Here are the reason codes: `INDOOR_SCENARIO_UNCERTAIN`, `STATION_UNAVAILABLE`, `OBSERVATION_UNAVAILABLE`.” |
| **2:35–3:20** | **Indoor Action Library** | Highlight the 7 source‑checked actions, each marked `not_assessed`. Show a user‑reported completion (session‑only badge). |
| **3:20–3:50** | **Historical replay** | Load the archived replay demo. “This is REPLAY / HISTORICAL DATA – it deterministically abstains from historical exposure calculations.” |
| **3:50–4:00** | **Close** | “VAYU is an evidence‑grounded clean‑air decision‑support prototype with transparent data provenance and deterministic abstention. The validated household optimizer is not yet available – Prompt 11B remains blocked.” |

**If the portal specifies a different duration**, adapt the script to that cap but keep the narrative honest – no fabricated proposals or exposure percentages.

### 4.2 Link checks (perform before submission)
- **Repository URL**: after `git init` + `git push` to GitHub, verify `https://github.com/<USER>/<REPO>` opens for a logged‑out viewer.
- **Deployment URL**: `https://vayuai-self.vercel.app` already verified – homepage loads, `/api/v1/localities` and `/api/v1/health` return 200.
- **Video URL**: once recorded, upload to YouTube (Unlisted or Public) and verify playback in an incognito browser.
- **LinkedIn post**: after publishing, verify the post opens and displays the intended description and links.

---
---
## 5. Submission Attempts Verification
- **Organizer rule:** “You only get three submission attempts. Only your latest submission attempt gets counted towards the leaderboard.”
- **Current state:** The repository has **no Git history** and **no prior submissions** have been made. This is the **1st attempt** (eligible).
- **Recommendation:** Preserve this as the **1st of 3 attempts**. Do not experiment with repeated submissions before the portal is verified; the organizer’s system tracks attempts server‑side, and only the final attempt’s score contributes to the leaderboard.

---
---
## 6. Final Go/No‑Go Decisions

### A. Technical release status: **PASS**
- The public Vercel deployment at `https://vayuai-self.vercel.app` is functional.
- All `/api/v1/*` routes return 200 with correct provenance and abstention behaviour.
- Frontend loads over HTTPS; no critical console errors or secret leakage.
- All test suites pass (backend 229, frontend 23, registry 3).
- Dependency security: 0 npm vulnerabilities, 0 pip vulnerabilities.
- Privacy and data‑provenance safeguards are in place (Modelled/Forecast labels, abstention codes, no child data, local‑first storage).

### B. Competition submission readiness: **READY WITH DISCLOSED LIMITATIONS**
- The product is technically operational and meets the dual‑submission requirements (technical + narrative).
- Honest disclosure of blocked state (Prompt 11B) is present in all copy.
- All form fields from the prepared copy can be filled.
- The remaining owner actions (Git init, deployment verification, video, LinkedIn, portal submission) are explicit and achievable.
- **Limitation disclosure** is present in the submission copy (see Section 3), satisfying the organizer’s truthfulness mandate.

---
---
## 7. Owner Handoff – One‑Checklist of Actions the Owner Must Personally Complete

| # | Action | Details |
|---|---|---|
| **1** | **Log into Hack2skill Team Dashboard** and record: deadline, timezone, remaining attempts (3 max), whether only the last attempt is evaluated, and every required form field (repository URL, deployment URL, video URL, LinkedIn URL, description, AI disclosure, presentation, optional F‑fields). |
| **2** | **Initialize Git** – run `git init -b main`, `git add .`, verify no `.env` or `.pem` is staged, `git commit -m "feat: initial public release of VAYU clean-air planner prototype"`, add GitHub remote, `git push -u origin main`. |
| **3** | **Deploy the application** to a public HTTPS host (Vercel/Render/Railway/Fly.io). Confirm: homepage loads, `/api/v1/health` → 200, `/api/v1/localities` → 200 (5 Delhi zones). |
| **4** | **Record a 2‑5 minute honest demo video** following the script & shot list in Section 4.1. Upload to YouTube (Unlisted or Public). |
| **5** | **Publish the LinkedIn post** from the draft in `docs/submission/submission-assets.md` A‑6, including the live links and `#PromptWars #Hack2skill #GenAI`. |
| **6** | **Submit the Hack2skill Challenge 06 form** before 23:59 IST on 2026‑11‑29, using the prepared copy from Section 2 and the links from steps 2‑5. |
| **7** | **Final verification**: after submission, confirm the portal records the submission and the latest‑attempt count. Keep this handoff document for your records. |

---
---
*All governance records (Prompt 11B BLOCKED, 11D.2‑11D.6 deferred) are preserved in `docs/EXECUTION_STATE.md` and `docs/DECISION_LOG.md`. The owner must review the final materials and perform the submission. Do not click Submit, publish, post, or make irreversible changes until all seven actions above are complete and owner‑approved.*