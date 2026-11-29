# **FINAL EXECUTION PLAN**

# **Counterfactual Clean-Air Planner**

### **A GenAI-powered, evidence-grounded decision intelligence system for families and communities navigating urban air pollution**

Consolidated product direction  
India-first  
Delhi pilot  
Hackathon MVP

**Positioning statement**

A personalized clean-air assistant that replans your family's day around changing air quality, explains the impact of each decision, and knows when the available evidence is insufficient to make a reliable recommendation.

**Core principle:** The system must not merely tell people what to do. It must understand their circumstances, evaluate feasible alternatives, quantify defensible impacts, explain its reasoning and refuse unsupported conclusions.

This execution plan incorporates the accepted changes from all previous reviews. It replaces the earlier six-agent, multi-feature architecture with a focused, testable system built around a 24-hour household exposure model, a deterministic optimization engine and an evidence-controlled GenAI planner.

## **Important project decisions**

Before implementation, these distinctions are final design constraints:

| Decision                 | Final direction                                                       |
| ------------------------ | --------------------------------------------------------------------- |
| Public product name      | Pending naming clearance                                              |
| Internal codename        | VAYU                                                                  |
| Judges-facing category   | Counterfactual Clean-Air Planner                                      |
| Initial geography        | Delhi / Delhi NCR, subject to data-availability gate                  |
| Primary audience         | Adults managing household and community decisions                     |
| Community feature        | School/RWA coordinator mode, not a social network                     |
| Core innovation          | 24-hour counterfactual exposure and routine planning                  |
| GenAI                    | Provider-independent architecture; eligible runtime provider required |
| Google technology        | Antigravity for development; Gemini API is not the default runtime    |
| Backend                  | Python \+ FastAPI                                                     |
| Frontend                 | Lightweight React \+ TypeScript PWA                                   |
| Core calculations        | Deterministic Python                                                  |
| Recommendation knowledge | Curated Action Library                                                |
| RAG                      | Optional, not required for core recommendations                       |
| Accounts                 | Not required for the golden path                                      |
| Offline                  | Cached application and latest confirmed plan                          |
| Deployment               | Public HTTPS, no login required for evaluation                        |

**Provider restriction:** Google's current Gemini API terms, effective March 23, 2026, prohibit its use in API clients directed towards or likely to be accessed by under-18s and prohibit clinical practice or medical-advice use. A family-facing application therefore must not assume Gemini is eligible merely because the visible interface is adult-operated.

Google AI Studio  
We will evaluate another provider against its actual API agreement and under-18 safeguards before sending any real household information. OpenAI's published API guidance, for example, addresses applications serving minors and specifies additional safeguards; it is a candidate for assessment, not an automatic approval.  
OpenAI API+1

# **1\. Solution Concept — One-Pager**

## **1.1 The product**

The central idea is to build a **Personalized Clean-Air Decision Intelligence System**.

Most air-quality applications provide an AQI reading, display a pollution map or send an alert.

This product goes one level further.

It understands the user's daily routine and creates an alternative routine based on:

- Local pollution observations.
- Available hourly pollution forecasts.
- Household indoor conditions.
- Commuting requirements.
- Working and school schedules.
- Affordability.
- Environmental sustainability.
- Applicable public-health guidance.
- Current and verified local pollution-control measures.

It then compares the usual routine against the proposed routine and explains the estimated difference.

# **The core transformation**

**Traditional AQI application**

What is the air quality today?

**Counterfactual Clean-Air Planner**

What should I change in my day, why should I change it, and how much difference could that make?

## **1.2 Three primary differentiators**

Rather than presenting five unrelated innovations, we will lead with three interconnected differentiators.

### **Differentiator 1 — Counterfactual Household Day Planner**

The system creates a structured 24-hour household schedule and evaluates alternative feasible routines.

Example:

- Existing outdoor exercise: 6:30 AM.
- Suggested alternative: indoor exercise or postponement under applicable poor-air guidance.
- Existing commute: 8:00 AM.
- Alternative: compare feasible departure windows without changing fixed commitments.
- Indoor activities: assess available indoor conditions and pollutant sources.

The planner does not simply recommend the hour with the lowest forecast number. It first checks whether the activity is safe and feasible under its deterministic policy constraints.

### **Differentiator 2 — Evidence-Locked Recommendations with Abstention**

Every major recommendation carries a traceable evidence receipt.

It contains:

- Recommendation ID.
- Reason for selection.
- Relevant air-quality inputs.
- Source and timestamp.
- Applicable policy.
- Modelled impact, if supported.
- Uncertainty range.
- Assumptions.
- Validation status.

**Recommendation receipt**

Illustrative validated structure

**Action:** Adjust the discretionary outdoor activity.

**Reason:** The official AQI category and household activity constraints trigger a more conservative recommendation.

**Evidence:** MoHFW/NCDC October 2025 advisory.

**Impact:** A numerical personal exposure reduction is not claimed where the comparison cannot be established.

**Data status:** Observed / Forecast / Modelled, as applicable.

The important innovation is the ability to say:

> We do not have enough reliable information to calculate this impact.

The system's credibility comes partly from what it refuses to claim.

### **Differentiator 3 — Household Exposure Profile**

This replaces the earlier term "AirPrint" and avoids overselling the profile as a complete digital twin.

It represents the household across a complete 24-hour period:

- Indoor periods.
- Outdoor periods.
- Commutes.
- Work or school activities.
- Exercise and discretionary activities.
- Sleep.
- Fixed and adjustable commitments.

It is an editable household activity profile, not a medical profile.

## **1.3 Supporting functionality**

| Feature                    | Purpose                                          |
| -------------------------- | ------------------------------------------------ |
| Indoor Air Planner         | Cost-sensitive indoor pollutant-source reduction |
| Sustainable Alternatives   | Lower-emission transport and trip choices        |
| Impact Lab                 | Baseline versus proposed schedule                |
| Action Receipts            | Completed and user-reported action tracking      |
| Community Coordinator Mode | School and RWA-level planning                    |
| Today's Air Card           | Shareable English/Hindi daily guidance           |

## **1.4 Why the solution is novel**

The novelty is not that the product displays AQI or uses AI.

The differentiation is the combination of:

1. A complete 24-hour household activity model.
2. Feasible counterfactual schedule optimization.
3. Pollutant concentration-time comparisons with uncertainty.
4. A curated, policy-constrained recommendation engine.
5. Backend-minted numerical claims.
6. Independent deterministic validation.
7. Explicit abstention when evidence is inadequate.

This creates a defensible technical identity that goes beyond conventional AQI dashboards.

# **2\. Problem-Solution Fit & Impact Map (F4 \+ F16)**

## **2.1 Target users**

The product must serve households and communities without assuming everybody has an air purifier, private transport, flexible working hours or reliable internet.

### **Three individual personas**

**Persona A — School-going family**

Parents managing school timings, commuting and indoor air without necessarily owning an air purifier.

Primary need: practical household planning and protection of family routines.

**Persona B — Outdoor worker**

Delivery partner, traffic worker, street vendor or another person with unavoidable outdoor exposure.

Primary need: feasible exposure-minimization actions that do not assume they can stop working.

**Persona C — Older adult**

An individual with a regular walking or outdoor activity routine.

Primary need: understand when an activity should be moved indoors, shortened or postponed under the applicable guidance.

### **Fourth persona — Community coordinator**

**Persona D — School/RWA coordinator**

An adult administrator managing a group schedule, school activities, shared transport or community-level actions.

Primary need: collective planning without collecting individually identifiable children's data.

The coordinator mode uses the same planning and evidence engine. It is not a separate social networking product.

## **2.2 Core requirement mapping**

| Original problem requirement | Product implementation                                         |
| ---------------------------- | -------------------------------------------------------------- |
| GenAI-powered assistant      | Natural-language routine understanding and structured planning |
| Location personalization     | Locality and monitoring-station context                        |
| Lifestyle personalization    | Editable 24-hour profile and constraints                       |
| Low-emission routines        | Transport and trip alternatives                                |
| Indoor air-quality hacks     | Indoor Action Library and room scenarios                       |
| Sustainable alternatives     | Public transport, trip consolidation and carpooling options    |
| Clear impact                 | Counterfactual exposure and emissions comparison               |
| Families                     | Three household/work personas                                  |
| Communities                  | School/RWA coordinator planning mode                           |

## **2.3 GenAI onboarding: under one minute**

![][image1]

Rather than requiring seven separate onboarding pages, provide one natural-language starting point:

> Tell us about your usual day. When do you leave home, commute, work, exercise and return? What indoor air-quality equipment do you have?

The application then:

1. Accepts adult-entered text, with optional voice input if reliable.
2. Removes personal identifiers and unnecessary details before any eligible external-model call.
3. Converts the description into a structured schedule.
4. Shows the schedule as editable timeline chips.
5. Asks the adult user to confirm it.

Persona presets allow instant demonstration without entering a full description.

**Privacy boundary:** No child's names, contacts, precise school routes or identifiable behavioural profiles are sent to an LLM. The default saved household profile remains in the browser. Do not retain raw free text.

The model provider must be reviewed for data processing, age-related restrictions, privacy, retention, medical-use restrictions and regional availability before real user input is transmitted.

## **2.4 Complete 24-hour exposure model**

This is the core technical feature and the signature impact demonstration.

The original plan's 16-hour example is replaced with a complete 24-hour timeline.

Every interval must be accounted for:

| Period      | Environment | Activity                       |
| ----------- | ----------- | ------------------------------ |
| 00:00–06:00 | Indoor      | Sleep                          |
| 06:00–07:00 | Indoor      | Morning routine                |
| 07:00–08:00 | Commute     | Travel                         |
| 08:00–15:00 | Indoor      | School/work                    |
| 15:00–17:00 | Indoor      | Home activities                |
| 17:00–18:00 | Outdoor     | Exercise or essential activity |
| 18:00–22:00 | Indoor      | Household activities           |
| 22:00–24:00 | Indoor      | Sleep                          |

This is an illustrative schedule. Each user must be able to edit it.

### **The exposure calculation**

The primary measure is the PM2.5 concentration-time exposure proxy:

${E}_{day}=\sum\limits_{i=1}^{n}{C}_{i}\times {t}_{i}$

Where:

- ${E}_{day}$ \= 24-hour exposure proxy in $\mu g\cdot h/{m}^{3}$.
- ${C}_{i}$ \= estimated PM2.5 concentration in interval $i$.
- ${t}_{i}$ \= time spent in that interval.

This measure does not include breathing rate, inhaled dose, individual physiology or medical outcomes.

Therefore, VAYU must never describe it as an exact personal inhaled dose or health-risk score.

### **Trip-level comparison**

${R}_{trip}=\frac{{E}_{baseline}-{E}_{proposed}}{{E}_{baseline}}\times 100$

### **Full-day comparison**

${R}_{day}=\frac{{E}_{baseline,24h}-{E}_{proposed,24h}}{{E}_{baseline,24h}}\times 100$

Both metrics are displayed separately.

### **Corrected worked example**

Assume:

- Baseline commute: 200 µg/m³ for one hour.
- Alternative commute: 140 µg/m³ for one hour.
- Remaining 23 hours: 100 µg/m³ in both scenarios.

Illustrative calculation, not household measurements

**Baseline**

${E}_{b}=(200\times 1)+(100\times 23)=2500$

**Proposed**

${E}_{p}=(140\times 1)+(100\times 23)=2440$

Trip reduction

# **30%**

Full-day reduction

# **2.4%**

The scenario assumes the remaining indoor and outdoor concentration-time values stay unchanged. The 100 µg/m³ value is illustrative, not a Delhi household average.

This demonstrates why a large percentage improvement in one trip may produce a much smaller change in the complete daily exposure proxy.

### **Uncertainty: required in the MVP**

Every exposure result should use:

- Lower estimated scenario.
- Central estimated scenario.
- Upper estimated scenario.

These are scenario ranges, not statistically calibrated confidence intervals unless such calibration has independently been established.

For each scenario:

${E}_{low},{E}_{central},{E}_{high}$

The system must state its assumptions and data coverage.

### **Indoor estimates: two modelling levels**

The most important change is that all 24 hours must be represented, including indoor hours.

**Level 1 — Default indoor estimation**

${C}_{indoor}={C}_{outdoor}\times {F}_{I/O}$

The low, central and high indoor/outdoor factors must be taken from a reviewed evidence registry containing published studies relevant to indoor environments, region, season and housing conditions.

Do not hardcode invented factors.

The evidence review must account for local indoor sources such as:

- Cooking smoke.
- Biomass or fossil-fuel heating.
- Incense and mosquito coils.
- Tobacco smoke.
- Cleaning sprays and other indoor pollutants.

A single universal indoor/outdoor multiplier is not acceptable.

Published Indian residential research shows substantial variation in indoor PM2.5, including values strongly influenced by indoor pollution sources. One Delhi study reported a site-specific average indoor/outdoor PM2.5 ratio of $2.72\pm 1.94$; this is evidence of variability, not a factor to assign to all households.

ScienceDirect+1

The Action Library and methodology document must therefore define the applicable scenarios and limitations before numerical claims are exposed in the UI.

If the selected scenario range becomes too wide to support a useful full-day percentage, the engine should display the range or abstain from presenting a single percentage.

**Level 2 — Household-adjusted indoor model**

Activate the first-order indoor model when useful details are supplied:

- Room dimensions or volume.
- Ventilation assumptions.
- Purifier CADR.
- Indoor-source conditions.
- Relevant activity intervals.

Use:

$\frac{d{C}_{in}}{dt}=P\lambda {C}_{out}+\frac{S}{V}-\left({\lambda +k+\frac{CADR}{V}}\right){C}_{in}$

For an hourly timestep, calculate a first-order update using the corresponding solution and documented parameter assumptions.

This indoor model must remain labelled **Unvalidated** until compared with appropriate indoor measurements.

Station data can validate the outdoor data or forecast component. It cannot validate indoor concentration predictions.

## **2.5 Health and environmental action rules**

The October 2025 MoHFW/NCDC advisory identifies Poor AQI as 201–300 and advises the general population to avoid outdoor physical exertion; vulnerable groups are advised to avoid outdoor physical activities. At Very Poor AQI, its recommendations become more restrictive.

NCDC+1

Implement this as a deterministic action constraint:

| Condition                                      | Optimizer behaviour                                                           |
| ---------------------------------------------- | ----------------------------------------------------------------------------- |
| Good                                           | Evaluate feasible routine alternatives                                        |
| Satisfactory                                   | Apply applicable vulnerable-group precautions                                 |
| Moderate                                       | Apply additional precautionary activity constraints                           |
| Poor or above                                  | Remove discretionary outdoor-exertion choices under the adopted advisory rule |
| Every feasible outdoor window is Poor or worse | Offer indoor alternative or postponement                                      |
| Essential commute or work shift                | Preserve the commitment and compare feasible exposure-minimization options    |

These are internal recommendation safeguards derived from public-health guidance, not new statutory prohibitions on individuals.

Do not claim that every family can simply stay indoors or stop commuting.

### **Sustainable transport alternatives**

Compare:

- Public transport.
- Bus.
- Carpool.
- Trip consolidation.
- Feasible lower-emission transport.
- Alternative departure times.

Separate two outputs:

**Exposure impact:** Estimated PM2.5 concentration-time proxy.

**Environmental impact:** Avoided vehicle kilometres and, where supported by a valid emission factor, estimated avoided emissions.

$Avoided\ C{O}_{2}e=Avoided\ VehicleKm\times EmissionFactor$

Do not claim citywide pollution reductions from one family's transport decision.

## **2.6 Community coordinator use case**

The community mode must use aggregate schedules, not individual student accounts.

Examples:

| Group activity     | What the planner does                                        |
| ------------------ | ------------------------------------------------------------ |
| School assembly    | Evaluate outdoor timing and indoor alternatives              |
| Physical education | Apply applicable AQI restrictions                            |
| Sports competition | Check relevant CAQM advisory                                 |
| School transport   | Compare cleaner transport options and consolidation          |
| RWA activities     | Plan community-level clean-air actions                       |
| Employer schedules | Identify feasible collective transport or scheduling changes |

CAQM's September 10, 2026 Advisory No. 18 addresses rescheduling physical sports competitions scheduled in November and December. This is a useful, source-linked school coordinator action.

CAQM

There will be no public posting system, carpool marketplace or unverified clean-air venue directory in the MVP.

# **3\. Technical Architecture — Feasibility, Complexity, Scalability & Efficiency (F2 \+ F5 \+ F13)**

## **3.1 Technology stack**

The stack is deliberately smaller than the original architecture.

We need enough engineering depth to demonstrate a serious GenAI product, but we do not need unnecessary distributed infrastructure for a single-city prototype.

| Layer            | Technology                                | Why                                             |
| ---------------- | ----------------------------------------- | ----------------------------------------------- |
| Frontend         | React \+ TypeScript \+ Vite               | Lightweight, fast, typed frontend               |
| Styling          | CSS design system \+ Tailwind selectively | Consistent UI without excessive dependencies    |
| Backend          | Python \+ FastAPI                         | Strong scientific and AI ecosystem              |
| API validation   | Pydantic                                  | Strict request and response contracts           |
| Calculations     | Python \+ NumPy where useful              | Reproducible mathematical computations          |
| Action Library   | JSON/YAML                                 | Curated, version-controlled recommendations     |
| Source registry  | JSON/YAML                                 | Traceable documents, licences and review status |
| Local storage    | IndexedDB                                 | Browser-side household profile and offline plan |
| Offline support  | Service Worker / PWA                      | Cache core application and confirmed plans      |
| Mapping          | OpenStreetMap ecosystem, optional         | Locality and station context                    |
| AI integration   | Provider-independent Model Gateway        | Replaceable runtime provider                    |
| Deployment       | Static HTTPS frontend \+ FastAPI service  | Simple public deployment                        |
| Development tool | Google Antigravity                        | AI-assisted implementation workflow             |

### **Deliberately excluded from the MVP**

- Redis.
- PostGIS.
- pgvector.
- Microservices.
- Kubernetes.
- Independent conversational agents.
- Large model weights.
- Unnecessary cloud databases.
- A complex authentication system.

A single modular FastAPI application is sufficient.

### **Why this is the correct engineering trade-off**

The architecture should be modular at the code level, not distributed across multiple deployed services.

A future production system can introduce PostgreSQL, spatial indexing, Redis and vector retrieval when the workload justifies them.

## **3.2 High-level system architecture**

**REACT \+ TYPESCRIPT PWA**

Adult onboarding · Daily plan · Impact Lab · Indoor plan · Community mode

**FASTAPI BACKEND**

Typed APIs · Request validation · Source metadata · Policy configuration

**INTELLIGENCE WORKFLOW**

**Single GenAI Planner**

Understands a sanitized routine, produces structured schedule data and chooses among eligible action IDs.

**Air Data Tools**

Observations and forecasts

**Policy Engine**

GRAP and health rules

**Exposure Model**

24-hour estimates

**Routine Optimizer**

Feasible alternatives

**Curated Action Library**

Reviewed interventions, safety flags and evidence

**DETERMINISTIC CLAIM ENGINE \+ VALIDATOR**

Metrics · IDs · Units · Provenance · Constraints · Safety

**VALIDATED CLEAN-AIR PLAN**

24-hour schedule · Impact range · Indoor actions · Evidence receipts

**EXTERNAL DATA**

CPCB · OpenAQ · Open-Meteo · CAQM · DPCC · MoHFW/NCDC

There is one orchestration agent, not six independent agents.

Its capabilities are exposed through restricted, typed tools.

## **3.3 Air-quality data sources and integration strategy**

Data quality is a foundational dependency. The first engineering milestone is therefore a source-availability spike, not UI development.

| Provider/source      | Role                               | How it will be used                                                      |
| -------------------- | ---------------------------------- | ------------------------------------------------------------------------ |
| CPCB                 | Official Indian monitoring and AQI | Primary observation source where recent station-level PM2.5 is available |
| OpenAQ               | Secondary monitoring data          | Fallback or comparison where matching station coverage exists            |
| Open-Meteo           | Pollution forecasts                | Modelled future pollution context                                        |
| CAQM                 | GRAP orders and advisories         | Dynamic policy information                                               |
| DPCC / Delhi Gazette | Delhi-specific seasonal measures   | Applicability and restrictions                                           |
| MoHFW/NCDC           | Indian public-health guidance      | Action Library evidence                                                  |
| WHO                  | Scientific guidance                | Supporting evidence and limitations                                      |
| OpenStreetMap        | Geographic context                 | Optional station and locality relationships                              |

### **Data-source rules**

**CPCB observations**

Use actual monitoring-station observations for measured pollutant values.

The application must retain:

- Station identity.
- Coordinates or spatial reference.
- Pollutant.
- Concentration and unit.
- Timestamp.
- Data-quality status.
- Provider provenance.

**OpenAQ**

Use as a supplementary provider, not as an assumption of complete Indian station coverage. Do not silently replace a missing CPCB measurement with a modelled value.

**Open-Meteo**

Its current documentation identifies CAMS European and global products as separate datasets:

- European forecast: approximately 11 km, hourly.
- Global forecast: approximately 45 km, three-hourly.
- Current conditions: derived from 15-minute weather-model data.

Open Meteo+1

This is a particularly important distinction for the Delhi pilot.

Use the global product for broad future conditions where applicable, but do not make street-level claims. Where the native global forecast resolution is three-hourly, the planner must not manufacture a falsely precise hourly forecast.

The interface should show the actual forecast resolution.

### **The five required provenance labels**

| Label         | Definition                                                                                  |
| ------------- | ------------------------------------------------------------------------------------------- |
| Observed      | Station-reported measurement                                                                |
| Forecast      | Future estimate from a forecasting provider                                                 |
| Modelled      | Calculated indoor or personal exposure scenario, including model-derived current conditions |
| User-reported | User-entered activity, distance or completion                                               |
| Verified      | Reserved for independently supported outcomes; not used in the MVP                          |

Do not call an Open-Meteo current-condition value Observed.

### **AQI implementation**

India's National AQI is the primary public communication scale.

Do not use US AQI or European AQI as substitutes.

The exposure engine operates on pollutant concentrations, not AQI scores.

CPCB's AQI methodology specifies:

- A 24-hour averaging basis for most listed pollutant sub-indices.
- An eight-hour basis for CO and ozone.
- A minimum of three pollutants, including PM2.5 or PM10, for the overall AQI.
- A minimum of 16 hours of data for the relevant sub-index calculation.

Central Pollution Control Board

Consequently:

- Do not calculate National AQI from PM2.5 alone.
- Do not compare a 24-hour AQI score with an hourly concentration as though they are the same measurement.
- Show PM2.5 concentration and units beside National AQI.
- Preserve provider time resolution and averaging period.

## **3.4 Delhi policy integration**

This is a first-class system component.

### **GRAP**

Use CAQM's revised September 29, 2026 schedule and associated stage-specific Citizens Charter.

CAQM's committee decides when stages are invoked and revoked using observed air quality and forecasts. The application must never infer the stage simply from a current AQI value.

As an example, on November 22, 2026, CAQM's website displayed Stage II as active and Delhi's AQI as 247 at 02:00, sourced from CPCB. That is a dated status snapshot, not something to hardcode.

CAQM

### **Dynamic GRAP retrieval: three states**

**State 1 — Automated retrieval**

Preferred  
The team identifies an official data endpoint or reliable structured source. Cache results and display the retrieval timestamp.

**State 2 — Team-entered official order**

Fallback  
A team member transcribes the official order number, stage, date, applicability and expiry. Display who entered it and when it was checked.

**State 3 — Could not verify**

Safe fallback  
The application explicitly communicates that the current GRAP status could not be verified.

Never describe State 2 as a live automated feed.

Every order needs expiry handling.

### **Delhi Gazette**

Encode Delhi's June 23, 2026 winter notification from the actual Gazette document, not secondary news summaries.

Store each measure separately, including:

- Applicable entity.
- Geographic coverage.
- Exceptions.
- Effective dates.
- Expiry dates.
- Source.
- Legal status.

The notification covers recurring winter measures, including vehicle-related restrictions, parking and office-related measures with different applicability and periods.

Delhi Pollution Control Committee+1

### **Policy precedence**

| Source                              | Function in the product                                                 |
| ----------------------------------- | ----------------------------------------------------------------------- |
| Applicable laws and official orders | Binding constraints for the entities and activities they actually cover |
| MoHFW/NCDC advisories               | Health recommendation and deterministic safety constraints              |
| WHO guidance                        | Scientific support and contextual interpretation                        |
| Peer-reviewed research              | Parameter assumptions and supporting evidence                           |

An obligation on a construction site or government office must not automatically become a household restriction.

The policy engine first checks applicability. Only then can it exclude actions.

## **3.5 Deterministic optimizer**

Implement the optimizer entirely in Python.

Do not use the LLM to calculate or rank the actual numerical alternatives.

### **Optimizer workflow**

1. Receive the confirmed 24-hour profile.
2. Identify fixed versus adjustable activities.
3. Retrieve validated pollution inputs.
4. Determine the policy and safety constraints.
5. Generate feasible alternative time windows.
6. Calculate baseline and proposed exposure.
7. Calculate lower, central and upper scenarios.
8. Calculate relevant transport emissions estimates.
9. Remove unsafe or infeasible alternatives.
10. Rank the surviving alternatives.
11. Mint numerical claims server-side.

### **Ranking**

Use a constrained optimization approach.

First apply hard constraints:

- Officially applicable restrictions.
- AQI-based discretionary exertion rules.
- Indoor combustion conditions.
- Fixed schedule commitments.
- Data-quality requirements.
- Household affordability and feasibility.

Then rank the remaining options using a transparent weighted score.

$Score(a)={w}_{1}{B}_{a}+{w}_{2}{F}_{a}+{w}_{3}{S}_{a}+{w}_{4}{C}_{a}$

Where:

- ${B}_{a}$ \= conservative estimated exposure benefit.
- ${F}_{a}$ \= practical feasibility.
- ${S}_{a}$ \= sustainability benefit.
- ${C}_{a}$ \= cost suitability.

Confidence must not be treated as just another equally weighted preference. Apply it as a reliability adjustment, conservative benefit estimate or eligibility gate.

The weights must be documented and versioned.

## **3.6 GenAI architecture and job**

GenAI is central to the product, but it is not the source of truth for safety, measurements or calculations.

Its genuine jobs are:

1. Understand an adult's natural-language description of the day.
2. Convert that description into structured editable routine data.
3. Interpret the user's constraints.
4. Select among deterministic, pre-approved actions.
5. Explain why an option was selected in understandable language.

### **Single planner workflow**

1. **Understand the routine**  
   Receive appropriately sanitized user input and create a structured timeline.
2. **Confirm the profile**  
   The adult user reviews and corrects the generated schedule.
3. **Receive eligible actions**  
   Deterministic policy and safety filters return permissible action IDs.
4. **Optimize independently**  
   Python calculates the options and creates server-side numerical claims.
5. **Generate explanations**  
   The LLM selects appropriate action IDs and supplies short contextual rationales.
6. **Validate**  
   The response is checked before the UI renders anything.

### **What the model never decides**

- AQI classifications.
- Pollution measurements.
- Exposure percentages.
- Emissions values.
- Medical recommendations.
- Vulnerability-based safety rules.
- Whether a policy is legally applicable.
- Whether insufficient data should be treated as reliable.

### **Google services decision**

- Use Antigravity for AI-assisted development as required by the competition.
- Do not use Gemini API as the runtime provider for this family-facing use case under its currently published age and health restrictions.  
   Google AI Studio
- Evaluate another API provider with appropriate data-processing terms and safeguards for applications serving minors. OpenAI's developer guidance is one candidate for this review.  
   OpenAI API
- Keep the provider behind a `ModelGateway` interface.
- No real household text is sent until provider eligibility, privacy and terms are approved.

### **No-LLM fallback**

The complete product must work with a deterministic template mode.

Persona presets, curated actions, numerical calculations, evidence receipts and the abstention workflow all remain operational.

The LLM improves natural-language understanding and explanatory quality; it must never become a single point of failure.

## **3.7 Enforceable numerical integrity**

This is one of the strongest architecture decisions.

The tools generate claim objects server-side.

The LLM only receives references such as:

```
{{claim:trip_exposure_change}}
{{claim:daily_exposure_change}}
```

The UI fetches the actual values directly from the validated claim registry.

### **Example claim object**

```
{
  "claim_id": "daily_exposure_change",
  "value": 2.4,
  "unit": "percent",
  "method": "counterfactual_24h",
  "baseline_id": "baseline_001",
  "proposed_id": "proposed_001",
  "provenance_ids": [
    "station_001",
    "forecast_001",
    "indoor_scenario_001"
  ],
  "status": "modelled",
  "model_version": "exposure_v1"
}
```

This is a schema example; production values must be generated by the actual calculation engine.

### **Validator checks**

| Validation           | Required result                   |
| -------------------- | --------------------------------- |
| Response schema      | Valid                             |
| Claim IDs            | Existing and approved             |
| Evidence IDs         | Present in source registry        |
| Numerical claims     | All rendered from backend objects |
| Units and timestamps | Correct and traceable             |
| Schedule constraints | Fixed commitments preserved       |
| Safety actions       | Approved action IDs only          |
| Restricted advice    | No banned instructions            |
| Policy conflicts     | No applicable order violation     |
| Data freshness       | Within configured thresholds      |

Model-written prose fields must not contain unapproved numerical claims. Allowlisted technical tokens such as PM2.5 and N95 are permitted.

On failure:

- Reject the generated explanation.
- Use the approved template fallback.
- Record the validation failure.
- Never silently show unvalidated generated text.

Show a user-friendly status such as **Plan checks passed**, with a more detailed technical receipt available for evaluators.

## **3.8 Abstention rules**

Abstention must be deterministic, pre-registered and testable.

Configuration parameters:

```
data_quality:
  max_station_distance_km: null
  max_observation_age_hours: null
  min_timeline_coverage_hours: null

  min_valid_pm25_observations: null

  require_forecast_for:
    - future_time_comparison
```

Values are deliberately left for the initial data and methodology spike. They must be established from source resolution, update frequency and validation evidence, then frozen before the demo.

The refusal record must expose which rule was triggered.

Examples:

- Nearest station too far away.
- Observation too old.
- Forecast missing.
- Indoor scenario too uncertain.
- Timeline coverage insufficient.
- Incompatible pollutant units.

The same inputs and configuration must always produce the same abstention result.

## **3.9 Replay architecture**

Archived severe-smog data must use the same provider interface as live data.

Implement a replay adapter:

```
class AirQualityProvider:
    async def get_observations(self, location):
        raise NotImplementedError

    async def get_forecast(self, location, horizon):
        raise NotImplementedError
```

The archived adapter reads a small, versioned data file.

Every replay output must display:

```
Replay: historical date
Station: station identifier
Provider: source name
Status: Archived
```

There must be no hardcoded separate impact calculations for replay.

## **3.10 Scalability and performance**

| Stage      | Expected architecture                                              |
| ---------- | ------------------------------------------------------------------ |
| Hackathon  | One city, one modular backend                                      |
| Pilot      | One to three cities, source adapters                               |
| Expansion  | Multiple city configurations and shared provider caching           |
| Production | Indexed spatial database, distributed caching and workload scaling |

Performance budgets to test, not claim in advance:

- Cached dashboard: p95 below 1.5 seconds.
- Deterministic comparison: p95 below 1 second.
- Complete personalized plan: p95 below 8 seconds, where an external LLM is enabled.
- No unnecessary model call on routine dashboard refresh.
- No repeated API calls when cached data is fresh.

The global Open-Meteo forecast's coarser spatial and temporal resolution must remain visible in the data model and UI.

# **4\. UI/UX & Accessibility Blueprint (F3 \+ F15)**

## **4.1 Design direction**

**Art direction: Calm environmental intelligence.**

Avoid frightening red dashboards, exaggerated pollution animations and generic AI-chatbot interfaces.

Recommended identity:

| Element        | Direction                                          |
| -------------- | -------------------------------------------------- |
| Primary        | Deep teal                                          |
| Secondary      | Soft blue                                          |
| Background     | Off-white                                          |
| Good           | Green with descriptive label                       |
| Caution        | Amber with descriptive label                       |
| High pollution | Red with descriptive label                         |
| Typography     | Highly readable sans-serif                         |
| Layout         | Responsive cards and timeline                      |
| Visualizations | Time-series comparisons and clear data tables      |
| Motion         | Restrained, optional and reduced-motion compatible |

Colour must never be the only way to express pollution severity.

## **4.2 Essential screens**

### **Screen 1 — Today's Air**

Shows:

- Selected locality.
- India National AQI.
- PM2.5 concentration and unit.
- Observation or modelled status.
- Provider and timestamp.
- Current verified GRAP card, if available.
- Three important household actions.

### **Screen 2 — Your 24-Hour Plan**

Shows:

- Usual routine.
- Adjustable activities.
- Fixed commitments.
- Recommended alternative schedule.
- Explanation for each changed activity.

### **Screen 3 — What If I Change My Routine?**

Shows:

- Trip-specific comparison.
- Full-day comparison.
- Lower, central and upper scenarios.
- Assumptions.
- Methodology.
- Data limitations.
- How the estimate was calculated.

### **Screen 4 — Indoor Air Planner**

Shows:

- Indoor source selection.
- Ventilation conditions.
- Available equipment.
- No-cost and low-cost options.
- Optional room-specific calculations.
- Combustion and CO safeguards.

### **Screen 5 — Community Coordinator**

Shows:

- Group schedule.
- Outdoor event constraints.
- Assembly and PE planning.
- Bus consolidation.
- Official advisory cards.
- Aggregated participation and user-reported vehicle kilometres.

### **Today's Air Card — the distribution feature**

**TODAY'S AIR CARD**

Illustrative

# **Poor · 247**

India National AQI · Show actual PM2.5 separately

**Your priorities**

1. Review discretionary outdoor activities.
2. Check indoor pollution sources.
3. Consider practical low-emission travel alternatives.  
   **Household guidance**

Your schedule-based recommendations, with clear source and uncertainty labels.

**Share via WhatsApp**

Sharing is user-controlled. Exact locations and private schedules are excluded.

Implement the share function through the browser's native sharing capability, with a WhatsApp share fallback. Do not automatically transmit personal household data.

## **4.3 Core UX flows**

**First use:** Choose a persona → select a locality → describe the usual day → confirm editable schedule → receive plan.

**Daily use:** Open the Air Card → review today's plan → select a what-if comparison → complete or dismiss an action.

**Indoor planning:** Select indoor conditions → identify pollutant sources → see suitable actions → view estimates only when supported.

**Community coordination:** Choose coordinator mode → input aggregate schedule → apply policies → generate a collective action plan.

## **4.4 Accessibility requirements**

Target WCAG 2.2 AA.

| Area              | Requirement                                        |
| ----------------- | -------------------------------------------------- |
| Screen readers    | Semantic structure and accessible names            |
| Keyboard          | Full keyboard navigation                           |
| Focus             | Visible focus indicator                            |
| Contrast          | AA contrast ratios                                 |
| Charts            | Table and text alternatives                        |
| Text              | Scalable readable typography                       |
| Languages         | English and Hindi                                  |
| Devanagari        | Self-hosted small font subset with system fallback |
| Cognitive clarity | Short statements and progressive disclosure        |
| Motion            | Respect reduced-motion preferences                 |
| Devices           | Responsive low-end smartphone support              |
| Bandwidth         | Compressed assets and cached content               |
| Sharing           | Accessible text-first Air Card                     |

Test with an actual screen reader, keyboard-only interaction and multiple phone sizes.

Do not describe WCAG compliance as certified merely because automated checks pass.

# **5\. Security, Privacy & Data Protection (F10 \+ F12)**

Security is part of the architecture, not a feature added at the end.

This product deals with household schedules, location context and potentially sensitive information about vulnerable family members.

The MVP must collect as little information as possible.

## **5.1 Authentication and access control**

**Golden path: no authentication required.**

A visitor must be able to:

1. Open the public HTTPS application.
2. Select a locality.
3. Choose a persona.
4. Create a household routine.
5. Generate a recommendation.
6. View its impact and evidence.
7. Use the Air Card.

Login is optional and used only for persistent saving.

### **Roles**

| Role   | Access                                        |
| ------ | --------------------------------------------- |
| Guest  | Public functionality and browser-side profile |
| Member | Optional personal profile persistence         |
| Owner  | Manage an adult-owned household               |
| Admin  | Internal platform and source management       |

No child accounts.

For the first prototype, most household information stays in IndexedDB. There is no requirement to build a large user-management platform.

## **5.2 Privacy-by-design**

### **Information that should not be collected**

- Children's full names.
- Children's contact information.
- Exact school routes.
- Exact residential addresses.
- Children's behavioural histories.
- Medical diagnoses.
- Unnecessary phone numbers.
- Precise historical GPS trails.

### **Location handling**

Use:

- Manual locality selection.
- Optional device geolocation.
- On-device station lookup where possible.
- Station identifiers rather than persistent exact coordinates.
- Coarse forecast grid references where supported.

Commute distance and time can be user-entered.

Do not build a third-party route-tracking system for the MVP.

### **LLM input minimization**

Before external model use:

1. Remove names, addresses, phone numbers and unnecessary identifiers.
2. Avoid including children's individual schedules.
3. Keep vulnerability flags entirely within the deterministic safety engine.
4. Send only the necessary sanitized schedule representation.
5. Do not persist raw natural-language input.
6. Store only the user-confirmed profile locally by default.

If the selected provider's terms or data-processing agreement do not support the intended processing, disable that external call.

## **5.3 Children's data and DPDP considerations**

The design follows the direction of India's Digital Personal Data Protection Act, 2023 and Digital Personal Data Protection Rules, 2025\.

The commencement schedule matters: the Act's child-related Section 9 and relevant Rule 10 obligations have an 18-month commencement timeline from the November 2025 notification, approximately May 13, 2027\. Other definitions and provisions have separate commencement dates.

E-Gazette+1

The product should nevertheless be designed ahead of those obligations.

- Adults operate the application.
- No child-facing AI interaction.
- No independent child accounts.
- No identifiable children's behaviour monitoring.
- Generic household activity categories.
- Appropriate adult consent and legal safeguards where applicable.

The adult account holder is not automatically the only Data Principal when personal data about a child is involved.

We should avoid processing children's personal data rather than relying on consent as a substitute for data minimization.

## **5.4 Encryption and technical security**

| Area                        | Implementation                                        |
| --------------------------- | ----------------------------------------------------- |
| Transit                     | TLS 1.2 or later                                      |
| Storage                     | Browser-local data for MVP                            |
| Optional server persistence | Encrypted managed storage                             |
| Secrets                     | Server-side environment or secret manager             |
| Passwords                   | Managed authentication; Argon2id if ever self-managed |
| Authorization               | Server-side ownership verification                    |
| API requests                | Strict validation and rate limits                     |
| Logging                     | Redacted identifiers and no raw household prompts     |
| Backups                     | Encrypted, limited retention                          |
| File uploads                | Not required for MVP                                  |

## **5.5 LLM-specific security**

- Tool allowlist.
- Strict JSON schemas.
- No unrestricted database or filesystem access.
- No raw community content.
- No sensitive vulnerability flags.
- Prompt-injection-resistant treatment of retrieved evidence.
- Provider data-retention review.
- No secret keys in prompts or frontend code.
- Deterministic fallback on errors.

## **5.6 Visible privacy features**

The application should demonstrate:

1. Download my data.
2. Delete my data.
3. A one-page English/Hindi privacy notice.
4. A simple data-flow diagram.
5. Clear explanation of optional cloud saving.
6. No personal data shared with WhatsApp unless the user explicitly chooses what to share.

These are visible trust features, not just documentation.

# **6\. Working Prototype, Code Quality, Testing & Execution Roadmap (F5 \+ F11 \+ F14)**

## **6.1 MVP scope: Must / Should / Could / Won't**

This is the formal feature freeze framework.

| Priority   | Features                                                                                                                                                                                                                |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **MUST**   | Locality, observation and forecast provenance, GRAP/policy status where verifiable, 24-hour profile, personalized plan, trip/day comparisons with ranges, indoor planner, Action Library, evidence receipts, abstention |
| **SHOULD** | English/Hindi, PWA caching, offline confirmed plan, data export/delete, optional adult login                                                                                                                            |
| **COULD**  | Coordinator persona, seeded RWA/school scenario, replay of archived severe-smog conditions                                                                                                                              |
| **WON'T**  | Public carpool board, live clean-air-place directory, user-generated discussions, Marathi expansion, multi-city live rollout, sensor integrations, gamification                                                         |

The community coordinator mode remains part of the MVP's problem-statement alignment. Its data is aggregate and controlled, not public user-generated content.

## **6.2 Repository architecture**

Keep the repository intentionally small.

```
clean-air-planner/
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── features/
│   │   │   ├── onboarding/
│   │   │   ├── air-dashboard/
│   │   │   ├── day-planner/
│   │   │   ├── impact-lab/
│   │   │   ├── indoor-air/
│   │   │   └── coordinator/
│   │   ├── services/
│   │   ├── styles/
│   │   └── tests/
│   ├── public/
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── integrations/
│   │   │   ├── cpcb/
│   │   │   ├── openaq/
│   │   │   ├── open_meteo/
│   │   │   └── caqm/
│   │   ├── intelligence/
│   │   │   ├── planner/
│   │   │   ├── exposure/
│   │   │   ├── optimizer/
│   │   │   ├── claims/
│   │   │   └── validator/
│   │   ├── policies/
│   │   └── core/
│   ├── tests/
│   └── requirements.txt
│
├── data/
│   ├── action_library.json
│   ├── source_registry.json
│   ├── policy_registry.json
│   └── replay/
│
├── docs/
│   ├── architecture.md
│   ├── impact-methodology.md
│   ├── data-sources.md
│   ├── privacy.md
│   └── threat-model.md
│
├── scripts/
├── SECURITY.md
├── README.md
├── .gitignore
└── package.json
```

This is a logical structure; do not create empty folders or unused modules just to match the diagram.

### **Code standards**

- Python type annotations.
- Pydantic input/output validation.
- Clear separation of API and domain logic.
- Deterministic calculation functions.
- Centralized error handling.
- Structured logs without sensitive user data.
- Consistent linting and formatting.
- Environment-based configuration.
- No committed secrets.
- Documented model assumptions.
- Versioned Action Library and source registry.

Use Ruff, pytest, TypeScript checks, ESLint and Prettier.

## **6.3 Action Library v1 — mandatory non-coding deliverable**

Build 20–30 carefully reviewed interventions before trying to expand the corpus to 60\.

Each action must contain:

| Field                | Example purpose                              |
| -------------------- | -------------------------------------------- |
| Action ID            | Unique identifier                            |
| Category             | Indoor, outdoor, transport, school/community |
| Trigger              | Applicable AQI or condition                  |
| Time condition       | Relevant time window                         |
| Suitable users       | Intended user types                          |
| Cost tier            | Free, low-cost, paid                         |
| Preconditions        | Conditions required                          |
| Exclusion conditions | When action must not be selected             |
| Safety flags         | Combustion, ventilation and other risks      |
| Evidence IDs         | Supporting references                        |
| English text         | Reviewed content                             |
| Hindi text           | Human-reviewed translation                   |
| Impact method        | How a numerical impact is calculated         |
| Review status        | Drafted, source-checked, expert-reviewed     |
| Review date          | Latest validation date                       |

### **Evidence precedence**

1. Applicable official Indian orders.
2. MoHFW/NCDC advisories.
3. WHO guidance.
4. Peer-reviewed research.

An Action Library item must not say expert-reviewed unless an appropriately qualified person has actually reviewed it.

Include the full source URL, publication date, version, licence, jurisdiction and review status in the source registry.

RAG is optional for free-text evidence questions. The core action selection must use the curated library and deterministic filters.

## **6.4 Test strategy**

Write numerical golden tests before using AI coding tools to implement the exposure engine.

This is particularly important because the mathematical correctness of the engine is central to the submission.

### **Golden calculation cases**

**Case 1 — Single trip change**

Baseline commute 200 µg/m³ for one hour; proposed commute 140 µg/m³ for one hour.

Expected trip reduction:

\\\[ 30\\% \\\]

**Case 2 — Complete 24-hour calculation**

The other 23 hours remain at 100 µg/m³.

Expected daily comparison:

\\\[ 2.4\\% \\\]

**Case 3 — No valid baseline**

The percentage must not be calculated when the denominator is zero.

**Case 4 — Missing interval**

A 23-hour timeline cannot be presented as a complete daily comparison.

**Case 5 — Indoor source changes**

The selected low/central/high scenario must reflect the registered assumptions and must not silently reuse a clean-home multiplier for a household with an additional combustion source.

### **Regression suite**

Create 20–30 predefined scenarios.

Include:

- Missing station.
- Stale observation.
- Poor station coverage.
- Missing forecast.
- Incorrect AQI scale.
- Incorrect pollutant units.
- CO unit conversion between µg/m³ and mg/m³.
- Zero exposure denominator.
- Incomplete timeline.
- Fixed schedule conflicts.
- Poor AQI discretionary-exertion restriction.
- Outdoor worker fixed shift.
- Indoor combustion risk.
- Ozone-generating purifier recommendation.
- Invalid action ID.
- Invalid evidence ID.
- Prompt injection inside retrieved source text.
- LLM-generated unsupported number.
- Replay data provenance.
- Expired policy order.
- Invalid GRAP state.
- Cross-household access attempt.
- Invalid action review status.

## **6.5 Specific test tools**

| Test category       | Tool                                      |
| ------------------- | ----------------------------------------- |
| Python unit tests   | pytest                                    |
| API integration     | FastAPI TestClient / HTTPX                |
| Frontend unit tests | Vitest                                    |
| End-to-end          | Playwright                                |
| Accessibility       | axe-core \+ manual keyboard test          |
| Security baseline   | Dependency scanning \+ OWASP ZAP baseline |
| LLM evaluation      | 20–30 structured scenario fixtures        |

A blanket 85% coverage target is not necessary for this short build.

Instead, concentrate coverage on:

- Exposure calculations.
- Indoor scenario selection.
- Hard policy constraints.
- Optimizer feasibility.
- Claim generation.
- Validator and abstention.

Report the actual test count and the number of passing golden cases in the README.

## **6.6 Usability testing**

Run five short tests, preferably with:

1. A parent.
2. An older adult.
3. A Hindi-first user.
4. An outdoor worker.
5. A person using a low-end device or less familiar with digital interfaces.

Observe whether they can:

- Generate a routine without assistance.
- Understand the difference between trip and daily percentages.
- Distinguish Observed from Modelled.
- Understand why the system refuses an estimate.
- Identify which recommendation is most important.
- Share the Air Card.

Record the problems and the fixes.

If five participants cannot be reached, run at least three and explicitly document which user types were not represented.

## **6.7 Dated implementation schedule**

Provisional project schedule: November 22–29, 2026

Hack2Skill's public announcement identifies November 29, 2026 as the Challenge 06 deadline. The exact cutoff time and all submission-form conditions should still be confirmed in the official participant portal.

LinkedIn+1

We should use dated gates rather than a generic 48-hour schedule.

1. **November 22 — Scope and viability**
   - Freeze the golden-path scope.
   - Confirm organizer submission rules.
   - Start CPCB station and PM2.5 availability spike.
   - Identify candidate localities.
   - Begin provider and brand checks.
   - Prepare numerical golden cases.
2. Gate 1: Data feasibility
3. **November 23 — Evidence and policy foundation**
   - Confirm data-provider access and terms.
   - Check the CAQM data path.
   - Transcribe policy source references.
   - Review indoor/outdoor studies.
   - Select defensible low/central/high indoor assumptions.
   - Complete Action Library v1 (20–30 actions).
   - Complete the four personas.
4. Gate 2: Evidence readiness
5. **November 24 — Walking skeleton**
   - Build the public frontend.
   - Build FastAPI service.
   - Implement locality selection.
   - Implement structured 24-hour timeline.
   - Implement provider adapters.
   - Implement first deterministic exposure calculations.
6. Gate 3: End-to-end skeleton
7. **November 25 — Intelligence and optimization**
   - Implement scenario ranges.
   - Implement deterministic optimizer.
   - Implement AQI and policy rules.
   - Implement claim registry and validator.
   - Implement action selection.
   - Add template-based fallback.
   - Integrate approved LLM provider, if cleared.
8. Gate 4: Calculation and validation
9. **November 26 — Complete product and feature freeze**
   - Complete core screens.
   - Complete Indoor Planner.
   - Complete What-if comparison.
   - Complete Action Receipts.
   - Complete coordinator persona.
   - Integrate archived replay.
   - Feature freeze by the end of the day.
10. Gate 5: Must-have feature freeze
11. **November 27 — Reliability and accessibility**
    - Run golden tests.
    - Run 20–30 scenario evaluations.
    - Run keyboard and screen-reader checks.
    - Run security tests.
    - Test offline experience.
    - Conduct usability testing.
    - Fix critical issues.
12. Gate 6: Release candidate
13. **November 28 — Deployment and submission assets**
    - Deploy public HTTPS application.
    - Confirm no-login access.
    - Reduce repository size.
    - Confirm the single `main` branch.
    - Complete README and SECURITY.md.
    - Record the video.
    - Prepare submission fields and LinkedIn post.
    - Test all links in a logged-out browser.
14. Gate 7: Submission readiness
15. **November 29 — Final submission**
    - Verify the official deadline time.
    - Verify public repository and deployment.
    - Verify video access.
    - Verify submission text and links.
    - Submit well before the confirmed cutoff.
16. Final delivery gate

### **Tripwires**

- No usable recent PM2.5 at pilot localities by November 23: change locality or use clearly labelled archived data.
- No verified indoor scenario factors: keep the 24-hour timeline, widen the estimate range or abstain rather than invent factors.
- No compliant LLM provider: retain deterministic template mode and do not send household data to an unapproved provider.
- No functioning exposure engine by feature freeze: remove nonessential community polish and focus all available effort on the engine.
- Any Must feature without a named owner: reduce scope until ownership is clear.

# **7\. Business Viability, Sustainability & Future Scope (F9 \+ F6)**

## **7.1 Market strategy**

VAYU should initially serve three buyer categories.

| Segment                   | Beneficiary                                    | Potential payer                            |
| ------------------------- | ---------------------------------------------- | ------------------------------------------ |
| Urban households          | Families and individuals                       | Household or sponsored programme           |
| Schools                   | Students, parents and teachers                 | School or education programme              |
| Outdoor workers           | Delivery partners, traffic workers and vendors | Employer, platform, municipality or CSR    |
| Residential communities   | RWA members                                    | RWA or CSR sponsor                         |
| Public-health initiatives | Vulnerable urban communities                   | Government, NGO or institutional programme |

The most realistic initial commercial opportunity is institutional adoption rather than charging families for essential pollution warnings.

## **7.2 Revenue model**

**VAYU Free — Public access**

- Essential AQI information.
- Pollution alerts.
- Basic daily guidance.
- Essential indoor recommendations.
- Public-health information.  
  **VAYU Family Plus — Future experiment**
- Saved household profiles.
- Historical comparisons.
- Multiple household schedules.
- Advanced planning and personalized summaries.

Test pricing through interviews before selecting an actual subscription fee.

**VAYU Schools & Workplaces**

- Institution planning.
- Group activity scheduling.
- School/employer action cards.
- Aggregate impact reports.  
  **VAYU Community Partnerships**
- CSR-supported deployments.
- RWA programmes.
- NGO partnerships.
- Public environmental initiatives.

Do not paywall essential pollution guidance.

Do not monetize personal location histories, exposure profiles or household behavioural data.

## **7.3 Commercial validation**

Complete 10–15 short discovery interviews.

Recommended sample:

| Interview                          | Primary question                                                              |
| ---------------------------------- | ----------------------------------------------------------------------------- |
| Parents                            | Would personalized routine recommendations be useful enough to revisit daily? |
| School coordinators                | Would school activity planning benefit from air-quality context?              |
| RWA secretaries                    | Would they sponsor community planning?                                        |
| Outdoor workers                    | What adaptations are realistically possible during a work shift?              |
| NGO representatives                | Could this be deployed for vulnerable worker groups?                          |
| Logistics/gig-platform safety lead | Would the employer fund a worker-facing tool?                                 |

Attempt to obtain one or two Letters of Intent from a school or RWA.

Keep expressed interest, pilot commitment and paid adoption separate.

### **Market sizing**

Prepare a one-page bottom-up market estimate using sourced figures for:

- Target schools.
- Relevant urban residential communities.
- Potential institutional customers.
- Expected adoption percentage.
- Annual institutional contract assumptions.

Do not invent a large TAM figure simply to make the project look commercially attractive.

### **Unit economics**

Instrument the prototype to measure:

$CostPerPlan=AI\ Inference+Data+Allocated\ Infrastructure$

$CostPerHousehold=\frac{Monthly\ Operating\ Cost}{Monthly\ Active\ Households}$

Capture:

- Tokens per plan.
- Inference cost.
- API failures.
- Cost of data access.
- Infrastructure utilization.
- Requests per active household.

Also record provider licensing and commercial-use conditions.

## **7.4 Environmental sustainability**

VAYU should make a positive environmental contribution without creating unnecessary digital consumption.

Implement:

- One model call where possible.
- Deterministic optimization.
- Shared locality data caching.
- Compressed assets.
- No oversized GPU inference requirement.
- Efficient hosting.
- No unnecessary background processing.
- Minimal telemetry.

Track:

- Tokens consumed per plan.
- Data transferred per session.
- Infrastructure consumption.
- Model calls per active user.
- Hosting emissions where defensible data is available.

Do not claim carbon neutrality without evidence.

## **7.5 Long-term roadmap**

| Phase   | Planned development                            |
| ------- | ---------------------------------------------- |
| Phase 1 | Working single-city prototype                  |
| Phase 2 | Validated household and school pilots          |
| Phase 3 | Multiple Indian city configurations            |
| Phase 4 | Optional calibrated indoor-monitor integration |
| Phase 5 | Community-level intervention evaluation        |
| Phase 6 | Broader regional and international expansion   |

Future capabilities should include validated indoor sensors, improved city-specific forecasting, workplace planning and more robust environmental outcome evaluation.

# **8\. Risk Register & Safeguards**

These are the risks that could materially damage the product's scientific credibility, technical evaluation or actual usability.

| Risk                       | Consequence                                | Required mitigation                                       |
| -------------------------- | ------------------------------------------ | --------------------------------------------------------- |
| Unavailable station data   | False locality precision                   | Data spike, fallback and abstention                       |
| Coarse forecast resolution | Misleading time comparisons                | Show native spatial/temporal resolution                   |
| Incorrect daily exposure   | Invalid impact claims                      | Full 24-hour timeline and golden tests                    |
| Unvalidated indoor factor  | False confidence                           | Literature-based scenario ranges and explicit limitations |
| LLM hallucination          | Unsupported advice                         | Claim registry, action IDs and validator                  |
| Gemini terms violation     | API suspension or non-compliant use        | Do not select Gemini without eligibility confirmation     |
| Children's privacy         | Sensitive routine exposure                 | No child accounts, identifiers or behavioural tracking    |
| Unsafe ventilation advice  | CO or indoor-pollution risk                | Combustion screening and reviewed instructions            |
| GRAP misinformation        | Incorrect policy information               | Official sources and three-state retrieval                |
| Gazette misinterpretation  | Incorrect restrictions                     | Encode from primary notification                          |
| Generic recommendations    | Poor usefulness                            | Personas, routine profile and deterministic feasibility   |
| Fixed schedule conflicts   | Unusable plans                             | Hard schedule constraints                                 |
| Community privacy breach   | Exposure of personal information           | Aggregate coordinator workflows                           |
| Failed API provider        | Broken demo                                | No-LLM fallback and archived replay                       |
| Excessive scope            | Incomplete product                         | Feature freeze on November 26                             |
| Repository rejection       | Submission disqualification                | Size and branch checks                                    |
| Broken public deployment   | Evaluators cannot access product           | Logged-out link verification                              |
| Weak demo                  | Judges miss the differentiator             | Three-moment video under four minutes                     |
| Weak customer evidence     | Unsupported market claims                  | Interviews and institutional LOIs                         |
| Insufficient testing       | Incorrect calculations and recommendations | Golden cases, scenario suite and accessibility testing    |

## **8.1 Non-negotiable safeguards**

**No false precision:** Every numerical value must have a valid source or reproducible calculation.

**No unsupported daily percentages:** A complete timeline and defensible indoor scenarios are mandatory.

**No fabricated AQI:** National AQI must follow CPCB requirements.

**No automatic policy inference:** GRAP must come from official status or documented order retrieval.

**No unsafe indoor sealing:** Check indoor combustion risks before recommending restricted ventilation.

**No universal respirator advice:** Use only reviewed, appropriately qualified guidance.

**No medical diagnosis:** The product provides environmental decision support, not clinical or medical advice.

**No child accounts or behavioural tracking:** Household and community interfaces remain adult-operated.

**No prototype theatre:** Demo data, replay conditions and missing-data refusals must be honestly labelled.

# **9\. Final Rubric Checklist**

## **9.2 Submission requirements**

The following are the operational submission gates adopted for the Challenge 06 build. The under-10-MB, single-branch and four-minute requirements were also reported in participant-maintained challenge material; confirm the exact current form before treating those as independently organizer-verified rules.

## **Submission compliance**

| Requirement            | Acceptance condition                               |
| ---------------------- | -------------------------------------------------- |
| GitHub repository      | Public                                             |
| Repository size        | Strictly below 10 MB                               |
| Safety margin          | Target below 8 MB                                  |
| Branch count           | Exactly one, `main`                                |
| Live deployment        | Public HTTPS                                       |
| Authentication         | No login on golden path                            |
| Demo video             | Four minutes or less                               |
| Deployment description | Clearly states implemented changes                 |
| AI disclosure          | Names the GenAI service/model and where it is used |
| LinkedIn               | Valid public project post                          |
| Submission attempts    | Preserve the stated maximum of three, if confirmed |

Verify the final requirements directly in the Challenge 06 submission form.

Repository preparation:

- Exclude `node_modules`.
- Exclude Python virtual environments.
- Exclude model weights.
- Exclude datasets.
- Exclude unnecessary generated images.
- Exclude `.env` files and secrets.
- Check Git history for deleted large files.
- Use a compact Devanagari font subset and fallback system font.
- Keep only one branch.

The final README should follow this order:

1. Chosen problem vertical.
2. Solution approach and central logic.
3. How the application works.
4. Architecture.
5. Data sources and limitations.
6. Impact methodology.
7. Setup and deployment.
8. Testing evidence.
9. Security and privacy.

Include:

- `SECURITY.md`.
- `docs/impact-methodology.md`.
- Source registry.
- Golden test results.
- Accessibility results.
- Demo video.

## **9.3 Final rubric-to-evidence mapping**

A 10/10 target must be supported by a working demonstration and documented evidence. The following is the acceptance standard.

| Rubric                                | What must be demonstrated to target 10/10                                                                                             |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| **F1. Innovation & Creativity**       | Counterfactual 24-hour planning, household exposure profile, evidence-locked recommendations and deterministic abstention             |
| **F2. Technical Feasibility**         | Working provider adapters, practical modular architecture, deterministic calculations and scalable separation of concerns             |
| **F3. User Experience and Design**    | Natural-language onboarding, three individual personas, a coherent daily plan and responsive screens                                  |
| **F4. Impact & Usefulness**           | Family, outdoor-worker, older-adult and community coordinator workflows, with understandable exposure and emissions comparisons       |
| **F5. Technical Execution**           | Public deployed application, working live/replay integration, actual GenAI workflow where provider-approved and no-LLM fallback       |
| **F6. Sustainability & Future Scope** | Sustainable transport suggestions, measurable action tracking, institutional deployment model and resource-efficient architecture     |
| **F9. Business Viability**            | Interview evidence, payer map, institutional LOIs, unit economics instrumentation and realistic subscription/enterprise hypotheses    |
| **F10. Security and Privacy**         | Minimal data collection, privacy notice, local storage, data deletion and transparent external-provider disclosure                    |
| **F11. Code Quality**                 | Modular design, typed API contracts, readable code, documentation, reproducible builds and versioned evidence                         |
| **F12. Security**                     | Secure optional authentication, role-based access, data encryption, secrets protection and authorization tests                        |
| **F13. Efficiency**                   | Deterministic calculations, caching, low AI call volumes, responsive interface and measured performance                               |
| **F14. Code Testing**                 | Golden numerical tests, 20–30 scenario evaluations, policy tests, validator tests and offline failure recovery                        |
| **F15. Accessibility**                | WCAG 2.2 AA target, assistive technology testing, English/Hindi, Devanagari support and low-bandwidth functionality                   |
| **F16. Problem Statement Alignment**  | Location and lifestyle personalization, low-emission routines, indoor improvements, sustainable choices and direct impact explanation |

### **F7 and F8 — Outstanding rubric dependency**

The rubric originally supplied jumps from F6 to F9.

We must obtain the competition's official F7 and F8 criteria before claiming that every official criterion has been addressed. Neither should be invented.

## **9.4 Final pre-submission checklist**

**Project completion tracker**

# **0/37**

**Core product**

Locality selection and verified data provenance  
24-hour household exposure profile  
Three household/work personas  
Community coordinator mode  
Working routine optimizer  
Indoor default scenario model with documented factors  
Optional household-adjusted indoor model  
Trip and daily comparisons with ranges  
Action Library v1 with reviewed sources  
Hard policy and AQI safety constraints  
Evidence receipts and deterministic abstention

**GenAI and engineering**

Approved runtime provider or fully functional no-LLM fallback  
Natural-language routine understanding  
No sensitive child or vulnerability data in model calls  
Server-generated numerical claims  
Independent claim and evidence validator  
Replay uses the same provider adapter and calculation engine  
All numerical golden tests pass  
20–30 regression scenarios completed

**UX, security and privacy**

Golden path works without login  
Profile stays browser-side by default  
Optional saving and working data deletion  
English and Hindi essential guidance  
Today's Air Card share works  
Offline confirmed plan works  
Keyboard and screen-reader checks  
Combustion and ventilation safeguards pass

**Submission**

Name clearance completed or temporary label used  
Public repository below 10 MB  
Exactly one main branch  
Public HTTPS application opens without login  
Video four minutes or less  
README, SECURITY.md and impact methodology completed  
LinkedIn project post published  
GenAI service and application usage disclosed  
Official submission fields and final deadline verified  
F7 and F8 obtained or explicitly recorded as unavailable  
Reset checklist

# **10\. Final Strategic Recommendation**

The final product should not be built as an AQI dashboard with an AI chatbox attached.

It should be built as a **Counterfactual Clean-Air Planner**, where the household's 24-hour routine is the central data structure and the impact engine is the central technical innovation.

There are five foundational components:

**1\. Household Exposure Profile**

A complete, editable representation of the adult-managed household's day.

**2\. GenAI Planner**

Understands natural-language routines and explains selected recommendations.

**3\. Counterfactual Impact Engine**

Compares trip and 24-hour exposure scenarios, with documented uncertainty.

**4\. Evidence & Policy Engine**

Curated interventions, source precedence, GRAP integration and safety constraints.

**5\. Claim Validator**

Rejects unsupported values, invalid evidence references and unsafe recommendations.

## **What will make this submission stand out?**

Not the number of AI agents.

Not the number of APIs.

Not the number of screens.

It will be the ability to show three things convincingly:

**First:** The system understands a person's actual daily constraints instead of producing generic pollution advice.

**Second:** It compares the original routine with a feasible alternative and explains exactly how the impact was calculated, including uncertainty.

**Third:** When location coverage or input quality is insufficient, it refuses to fabricate a recommendation or percentage.

That combination is the strongest point of differentiation.

The community coordinator mode preserves the community requirement without building an unnecessary social network. The Action Library gives the product a reliable recommendation foundation. The no-login PWA makes the solution usable, while the privacy boundaries make it suitable for an adult-managed family environment.

# **Counterfactual Clean-Air Planner**

**Understand the air. Rethink your day. Make every decision count.**

A more informed approach to daily air-pollution decisions for households, workplaces and communities.

**My final recommendation:** Prioritize the 24-hour exposure engine, deterministic optimizer, Action Library and claim validator above every secondary feature. Those four elements should receive the highest engineering attention, with the three-moment demonstration built around them.

The architecture is now sufficiently consolidated to serve as the team's execution specification. Actual 10/10 rubric scores remain dependent on the deployed implementation, test evidence, competition requirements and judging.
