# VAYU — Deadline Requirements & Scope Freeze

**Document:** Deadline-Day Release Coordination  
**Date:** 2026-11-29  
**Prepared at:** 09:15 IST (local time at preparation start)  
**Purpose:** Freeze the truthful submission scope, record official requirements, identify submission blockers, and list actions requiring owner approval.

---

## 1. Official Submission Requirements

### 1.1 Portal verification status

> [!WARNING]
> **The participant portal was NOT directly accessed.** The browser automation could not connect to Chrome for a live portal inspection. The requirements below are assembled from public announcements and web search results, **not from the owner's authenticated dashboard**. The owner must verify every field against their actual Hack2skill Team Dashboard → Submissions Tab before submitting.

### 1.2 Assembled requirements (owner-unverified)

| Field | Assembled value | Confidence | Source |
|---|---|---|---|
| **Deadline** | Sunday 29 November 2026, 11:59 PM IST | Medium — public announcement + web references | PromptWars public site, Hack2skill listing |
| **Submission attempts** | Up to 3 | Low — referenced in public materials | Public announcement |
| **Last attempt evaluated** | Likely yes (typical Hack2skill behavior) | Low — not portal-verified | General Hack2skill patterns |
| **Repository URL** | Required — public GitHub | Medium | Web search, participant patterns |
| **Deployment URL** | Required — live public HTTPS | Medium | Web search, participant patterns |
| **Video demo URL** | Required — typically 2–5 min | Medium | Web search, participant patterns |
| **LinkedIn post** | Likely required — #PromptWars #Hack2skill #GenAI | Medium | Web search, participant patterns |
| **AI/GenAI disclosure** | Likely required — tech stack transparency | Low | General Hack2skill patterns |
| **Repository size limit** | Unknown — standard GitHub limits (recommended < 10 GB) | Low | GitHub defaults, not portal-specific |
| **Branch rules** | Unknown — likely `main` branch | Low | Not portal-verified |
| **Video duration** | Unknown — typically 2–5 min for Hack2skill | Low | General patterns |
| **Video format/visibility** | Unknown — typically YouTube unlisted/public | Low | General patterns |
| **F7/F8 rubric fields** | Unknown — not found in available documentation | N/A | Existing gap from OPEN_QUESTIONS.md §5 |
| **Organizer-specific forms** | Unknown | N/A | Not portal-verified |

### 1.3 Critical owner actions for requirement verification

1. **Log into** the Hack2skill participant portal and navigate to Team Dashboard → Submissions Tab for Challenge 06.
2. **Record** the exact deadline, timezone, remaining attempts, and whether only the last attempt is evaluated.
3. **Record** every required submission field: repository URL, deployment URL, video URL, LinkedIn URL, description, AI disclosure, presentation, and any organizer-specific fields.
4. **Record** any stated repository size limit, branch requirement, video duration cap, format, and visibility rule.
5. **Check** whether F7 and F8 rubric criteria are shown anywhere in the portal.

---

## 2. Frozen Implemented-Scope Statement

### 2.1 What VAYU actually is at submission time

VAYU is a **modular, partially implemented prototype** of a Counterfactual Clean-Air Planner for Delhi. It demonstrates honest, provenance-aware architecture and deterministic safety behavior, including explicit abstention when evidence is insufficient.

### 2.2 Working functionality (verified in prior phases)

| Capability | Implementation status | Last verification |
|---|---|---|
| **Delhi locality selection** (5 zones) | Working | Prompt 16C |
| **Open-Meteo modelled current PM2.5** | Working — labelled `Modelled`, ~45 km grid | Prompt 16C |
| **Open-Meteo hourly forecast** | Working — labelled `Forecast`, ~45 km grid | Prompt 16C |
| **Provenance labels on all data** | Working — Observed/Forecast/Modelled/User-reported/Verified | Prompt 16C |
| **Editable 24-hour baseline routine** | Working — adult confirmation, 1,440-min validator | Prompt 16C |
| **Plan request → deterministic abstention** | Working — returns `proposed: null`, reason codes | Prompt 16C |
| **Source-checked indoor Action Library** (7 entries) | Working — `not_assessed` applicability | Prompt 13 |
| **User-reported action completion** (session-only) | Working — explicitly `User-reported`, not `Verified` | Prompt 13 |
| **Historical replay** (archived forecast) | Working — always abstains, labelled `REPLAY / HISTORICAL DATA` | Prompt 15 |
| **IndexedDB profile persistence** | Working — versioned, export/delete controls | Prompt 14/16C |
| **PWA shell caching** (offline app shell) | Working — stale labels, no API cache | Prompt 16C |
| **Air-card sharing** (live Open-Meteo only) | Working — adult attestation, CC BY 4.0 attribution | Prompt 13 |
| **No-LLM template mode** | Working — deterministic, no external AI calls | Prompt 10 |
| **Backend test suite** | 229 passed (outside sandbox) | Prompt 16C |
| **Frontend test suite** | 23 passed | Prompt 16C |
| **Registry test suite** | 3 passed | Prompt 16C |
| **Dependency security** | npm audit: 0 vulnerabilities; pip-audit: clean | Prompt 16C |

### 2.3 Explicitly NOT working / NOT available

| Capability | Status | Reason |
|---|---|---|
| **Proposed schedule / counterfactual plan** | BLOCKED (Prompt 11B) | No verified indoor factors, no live station data, no current AQI/GRAP, no adult move-option inputs |
| **Household exposure comparison** | BLOCKED | Requires proposed schedule + complete 24-hr environmental profiles |
| **Full-day reduction percentage** | BLOCKED | Requires validated baseline vs. proposed comparison |
| **National AQI calculation** | BLOCKED | Requires multi-pollutant 24-hr station observations (CPCB auth blocked) |
| **Current GRAP stage** | BLOCKED | No verified current-stage API; latest manual check: Stage I+II invoked (2026-11-17 order) |
| **Indoor PM2.5 estimates** | BLOCKED | Indoor scenario registry empty/unavailable; no reviewed factors |
| **Indoor model validation** | BLOCKED | No indoor measurements available; model remains `Unvalidated` |
| **Runtime LLM/GenAI** | DISABLED | No approved runtime provider (Gemini rejected for under-18; OpenAI unapproved) |
| **Community coordinator mode** | DEFERRED | No aggregate service or coordinator contract |
| **Transport alternatives / CO₂e** | BLOCKED | No route evidence, emission factors, or typed alternatives |
| **Live CPCB/OpenAQ station observations** | BLOCKED | API authentication required; no verified record schema |
| **Public deployment** | NOT DEPLOYED | No production deployment exists |
| **Git repository** | NOT INITIALIZED | No `.git` directory; no commits, branches, or remotes |
| **README.md** | MISSING | No README exists in repository root |
| **Video demo** | NOT CREATED | No video exists |
| **LinkedIn post** | NOT CREATED | No post exists |

---

## 3. Prohibited / Unsupported Claims

The following claims **MUST NOT** appear in the README, video, demo, LinkedIn post, or any submission material:

1. ~~"VAYU generates a proposed clean-air schedule"~~ — Prompt 11B is BLOCKED; the plan route returns deterministic abstention only.
2. ~~"VAYU calculates household exposure reduction"~~ — No validated baseline vs. proposed comparison exists.
3. ~~"VAYU shows a 30%/2.4% trip/full-day reduction"~~ — These are golden-test fixture values, not live application outputs.
4. ~~"VAYU uses AI/LLM to generate personalized plans"~~ — No runtime model provider is approved or enabled. Google Antigravity was used as a development IDE tool only.
5. ~~"VAYU shows real-time air quality from monitoring stations"~~ — Only Open-Meteo modelled data (~45 km grid) is available; no live station observations.
6. ~~"VAYU displays the current National AQI"~~ — National AQI requires multi-pollutant station data unavailable via current access.
7. ~~"VAYU shows the current GRAP stage"~~ — No automated current-stage source; latest manual verification is 12 days old.
8. ~~"VAYU provides validated indoor air quality estimates"~~ — Indoor scenario registry is empty; model is `Unvalidated`.
9. ~~"Actions are expert-reviewed"~~ — Action Library entries are `source-checked`, not `expert-reviewed`.
10. ~~"Action receipts are verified outcomes"~~ — They are `User-reported`, not `Verified`.
11. ~~"VAYU uses Gemini API"~~ — Gemini API is explicitly rejected for this family-facing application under its current terms.
12. ~~"The app shows locality-specific/street-level air quality"~~ — The ~45 km grid means 4 of 5 Delhi localities share identical PM2.5 values.
13. ~~"Open-Meteo values are station observations"~~ — They are model-derived, labelled `Modelled` or `Forecast`.

---

## 4. Demonstrable Golden Path

The following flow can be honestly demonstrated using the actual running application:

### Step 1: Select a Delhi locality
- Adult selects one of five Delhi zones (Central, East, South, West, North).
- Application displays Open-Meteo modelled current PM2.5 with provenance label (`Modelled`), source, timestamp, and spatial resolution (~45 km grid).

### Step 2: View hourly forecast
- Hourly PM2.5 forecast displayed with `Forecast` provenance label and source attribution.
- Spatial resolution and model origin are visible.
- AQI and GRAP status shown as `Unavailable` with explanation.

### Step 3: Create/edit a 24-hour baseline routine
- Adult uses generic preset or manually builds a schedule.
- 1,440-minute contiguous timeline validated in real time.
- Adult confirms the routine.

### Step 4: Request a plan — receive deterministic abstention
- Application returns a confirmed baseline with explicit `proposed: null`.
- Machine-readable abstention reasons displayed (indoor factors unavailable, AQI unavailable, etc.).
- **This is the honest result.** No proposed schedule is fabricated.

### Step 5 (optional): Inspect indoor Action Library
- Seven source-checked indoor actions displayed with evidence references, safety notes, preconditions.
- Applicability shown as `not_assessed`.
- Adult may record an action as `User-reported` (session-only).

### Step 6 (optional): Historical replay
- Displays archived Open-Meteo model forecast from 2026-11-24/25.
- Explicitly labelled `REPLAY / HISTORICAL DATA`.
- Deterministically abstains — no historical household plan is generated.

### Step 7 (optional): Offline behavior
- App shell loads offline.
- Cached air context shown as `stale` with original timestamps.
- No plan or fresh data is available offline.

> [!IMPORTANT]
> **Remove any demo step that claims a proposed schedule, exposure comparison, validated plan, runtime AI generation, or street-level air quality.** These do not exist in the running build.

---

## 5. Submission Blockers — Ranked by Urgency

### CRITICAL (must resolve before any submission attempt)

| # | Blocker | Action required | Owner needed? |
|---|---|---|---|
| **B1** | **No Git repository** | Initialize Git, make initial commit on `main` branch | YES — owner must approve Git init and choose remote (GitHub public) |
| **B2** | **No README.md** | Create an honest README matching the frozen scope | YES — owner must review for accuracy before commit |
| **B3** | **No public deployment** | Deploy frontend + backend to a public HTTPS URL | YES — owner must choose platform, configure, and approve |
| **B4** | **Portal requirements unverified** | Owner must log into Hack2skill portal and confirm exact fields | YES — only owner has portal access |

### HIGH (required if the portal mandates these fields)

| # | Blocker | Action required | Owner needed? |
|---|---|---|---|
| **B5** | **No video demo** | Record a 2–5 minute honest demo of the golden path above | YES — owner records and publishes |
| **B6** | **No LinkedIn post** | Create a Build-in-Public post with required hashtags | YES — owner's LinkedIn account |
| **B7** | **AI/GenAI disclosure** | Prepare honest disclosure: Antigravity used for development only; no runtime AI provider enabled | YES — owner must write and confirm |

### MEDIUM (required for submission quality but not blocking)

| # | Blocker | Action required | Owner needed? |
|---|---|---|---|
| **B8** | **`.venv` and `node_modules` in tree** | Confirm `.gitignore` excludes them before commit | No — `.gitignore` already has rules |
| **B9** | **No `.pytest_cache` exclusion check** | Verify `.gitignore` covers all build/cache artifacts | No — verify existing rules |
| **B10** | **Unpinned Python requirements** | Consider pinning `backend/requirements.txt` for reproducibility | Owner decision |

---

## 6. Owner Actions Requiring Explicit Approval

The following actions **will not be taken** without the owner's explicit instruction:

| Action | Why approval is needed |
|---|---|
| **Initialize Git** (`git init`, `git add`, `git commit`) | Creates permanent version history; irreversible once pushed |
| **Create a GitHub repository** | Public visibility exposes all code; repository name is permanent |
| **Push to remote** | Makes code publicly accessible |
| **Deploy the application** | Requires platform choice, potential costs, and exposure |
| **Create README.md** | Content must accurately represent the product; owner must verify |
| **Record a video demo** | Represents the project to judges; claims must be honest |
| **Write a LinkedIn post** | Public social media; content is permanent |
| **Write AI/GenAI disclosure** | Accuracy is mandatory; misrepresentation risks disqualification |
| **Submit on Hack2skill portal** | Final and potentially irreversible; only owner can do this |

---

## 7. Repository State Summary

| Property | Current state |
|---|---|
| **Git initialized** | ❌ No `.git` directory |
| **Branches/remotes** | None |
| **Working tree size** (excl. .venv/node_modules/dist/__pycache__) | **1.72 MB** — well under any reasonable limit |
| **Largest file** | `IDEATION.md` (79 KB) |
| **`.env` files** | None (only `.env.example` present) |
| **Secrets/credentials/keys** | None found (only `certifi/cacert.pem` in `.venv`) |
| **Database files** | None |
| **`.venv` present** | Yes — excluded by `.gitignore` |
| **`node_modules` present** | Yes — excluded by `.gitignore` |
| **`frontend/dist` present** | Yes — production build exists |
| **README.md** | ❌ Missing |
| **Public deployment** | ❌ None |

---

## 8. Time Assessment

| Item | Value |
|---|---|
| **Current local time** | 2026-11-29 ~09:15 IST |
| **Assembled deadline** | 2026-11-29 23:59 IST (owner-unverified) |
| **Remaining time (if deadline correct)** | ~14 hours 44 minutes |
| **Critical blockers to resolve** | 4 (Git, README, deployment, portal verification) |
| **High blockers to resolve** | 3 (video, LinkedIn, disclosure) |

> [!CAUTION]
> With 7 blockers and ~14.5 hours remaining, the owner must immediately verify portal requirements and prioritize: **Git init → README → Deploy → Video → LinkedIn → Submit**. Each step requires owner approval and action.

---

## 9. What This Document Does NOT Authorize

- ❌ Reopening Prompt 11B
- ❌ Executing Prompts 11D.2 through 11D.6
- ❌ Adding new product features
- ❌ Enabling any runtime LLM provider
- ❌ Fabricating data, claims, or demo results
- ❌ Initializing Git, pushing, deploying, or submitting without owner approval
- ❌ Describing development-time Antigravity usage as runtime AI functionality

---

*Document prepared by the VAYU deadline-day release coordinator based on repository inspection conducted 2026-11-29. All stated capabilities reflect actual code inspection, not documentation claims. Portal requirements remain owner-unverified.*
