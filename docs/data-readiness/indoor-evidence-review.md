# Indoor Evidence Review — Prompt 11C

**Date:** 2026-11-26 (IST)  
**Scope:** Evidence relevant to household indoor/outdoor PM relationships and indoor scenarios for the Delhi pilot  
**Decision:** Retain `data/indoor_scenario_registry.json` empty; indoor scenario configuration is **BLOCKED**  
**Related:** `docs/evidence-methodology.md`, `docs/impact-methodology.md`, `data/source_registry.json`

## Why this review exists

The deterministic impact engine must not invent indoor concentrations or indoor/outdoor factors. A defensible indoor scenario requires a reviewed source, a defined household setting, a pollutant and particle-size definition, a seasonal and activity context, and a concentration or factor that can be applied without exceeding the evidence.

This review asks whether the available literature supports a **low / central / high** indoor PM2.5 factor set for the Delhi pilot. It does not.

## Evidence summary

| Source | Setting and design | Reported finding relevant to this project | Limits for VAYU | Eligible as a factor? |
| --- | --- | --- | --- | :---: |
| Chen & Zhao (2011), *Atmospheric Environment* 45:275–288, DOI `10.1016/j.atmosenv.2010.09.048` | Review of indoor/outdoor particles; I/O ratio, infiltration factor, penetration factor | I/O is size-dependent and depends on indoor sources, penetration, deposition, and air exchange | Review, not a household-specific Delhi factor; no single multiplier | **No** |
| Massey et al. (2012), *Building and Environment* 47:223–231, DOI `10.1016/j.buildenv.2011.07.018` | Ten homes in Agra (five roadside, five urban), North-Central India; seasonal PM10/PM5/PM2.5/PM1.0 | Shows seasonal indoor/outdoor particulate variation in an Indian residential setting | Agra, not Delhi; source registry marks `indoor_factor_eligible: false`; exact scenario-specific values need extraction | **No** |
| Goyal & Khare (2011; online 2010), *Environmental Monitoring and Assessment* 176(1–4):501–516, DOI `10.1007/s10661-010-1600-7` | Naturally ventilated classrooms in an urban Indian school near traffic | Indoor PM10/PM2.5/PM1.0 modelling in classrooms | School setting, not residences; source registry marks `indoor_factor_eligible: false` | **No** |
| Kulshreshtha & Khare (2011), *Atmospheric Pollution Research* 2(3):337–350, DOI `10.5094/apr.2011.038` | Eight Delhi homes; winter and summer; commercial (Site I) and institutional (Site II) areas; CO, NOx, PM10, PM2.5, PM1.0 | Winter Site I I/O ratios: PM10 `1.43±0.84`, PM2.5 `2.72±1.94`, PM1.0 `3.21±2.39`; CO `2.99±2.19`; biomass cooking and manual cleaning raised indoor RSPM/CO | Small sample; commercial-site winter results; biomass use; not a clean-LPG Delhi household scenario; no low/central/high factor set | **No** |
| Yadav & Ghosh (2022), *Pollution* 8(3):860–874, DOI `10.22059/POLL.2022.335576.1291` (DOI not confirmed in Crossref) | Two-year Delhi residential study across R1, R2, R3 and mixed-cluster sites; PM10/PM2.5/PM1 | Abstract reports I/O ratios highest in January (`~1.6`) and lowest in June (`~0.8`); meteorology, household activity and building design influence PM | Full text and PM2.5-specific annual values need verification; mixed site types; not a Delhi clean-home factor set | **No** |
| Mönkkönen et al. (2005), *Science of the Total Environment* 347(1–3):131–147, DOI `10.1016/j.scitotenv.2004.12.023` | Eleven urban Indian households in 2002; fine particle number and mass; LPG/kerosene cooking; some wood/dung use | Very high indoor number/mass concentrations during cooking (number >300,000 cm⁻³ and mass >1,000 µg/m³ in some cases); poor ventilation; indoor combustion was the main maximum source in most cases | Cities not established as Delhi from the abstract; strong cooking/source effects; no scenario-specific low/central/high factors | **No** |
| Vyas, Srivastav & Spears (2016), *PLoS ONE* 11(12):e0167999, DOI `10.1371/journal.pone.0167999` | Air-purifier experiment in Delhi during winter 2015–2016 | Relevant to purifier action effectiveness and indoor PM intervention design | Not an I/O baseline factor; extraction of purifier-specific results still required | **No** for factor; candidate for action evidence |
| Agarwal, Garg & Bhatia (2025), “Energy and Indoor Air Quality Tradeoffs of Personal Air Cleaners and Natural Ventilation in Urban Households,” ACM BuildSys ’25, DOI `10.1145/3736425.3772359` | Conference paper on personal air cleaners and natural ventilation in urban households | Prior notes report a 47.6% indoor PM reduction with purifier active and windows open, and an indoor/outdoor slope falling from 0.848 to 0.540 | Full text must verify the geography, sample, measurement method and whether the values apply to Delhi; conference paper, not a regulatory factor source | **No** |
| Purported 2026 conference abstract (90 Delhi LPG households; median PM2.5 I/O `0.996`) | Not matched to a verifiable citation in this review | Could be relevant if the source, methods and peer-review status are established | Non-peer-reviewed/unverified citation; values cannot be used | **No** |

## Synthesis

### 1. A single indoor/outdoor ratio is not scientifically supportable

The literature consistently shows that indoor PM2.5 is not a fixed fraction of outdoor PM2.5. It depends on:

- particle size and penetration;
- building envelope and window state;
- air-exchange/ventilation rate;
- indoor combustion and cooking;
- cleaning, occupancy and resuspension;
- deposition and filtration;
- season and outdoor concentration.

Chen & Zhao’s review explains why an I/O ratio is not a universal constant. The Delhi studies show both high winter ratios and substantial indoor source effects.

### 2. Delhi evidence is small, setting-specific and source-heavy

- Kulshreshtha & Khare measured eight homes and reported winter commercial-site PM2.5 I/O `2.72±1.94`, with biomass cooking and cleaning as major indoor sources. That is not a clean-LPG household baseline.
- Yadav & Ghosh report a seasonal range from about `0.8` to `1.6` across Delhi residential setups, but the abstract does not establish a PM2.5-only annual factor or a clean-home scenario.
- Mönkkönen et al. show very high cooking-related indoor concentrations and poor ventilation in 11 urban Indian households. This reinforces the importance of indoor sources, not a single multiplier.

### 3. Agra and classroom studies cannot be promoted to Delhi residential factors

Massey et al. is an Agra residential study, not Delhi. Goyal & Khare is a school-classroom study. The project’s own source registry already marks both as **not eligible** as direct factor sources. That determination should remain unless a new, project-specific review establishes otherwise.

### 4. Purifier evidence is action evidence, not a baseline factor

Vyas et al. and Agarwal et al. can inform an indoor purifier action, but they do not provide a general indoor/outdoor factor for all households. A purifier recommendation also requires:

- a reviewed device/CADR assumption;
- room volume;
- runtime and maintenance assumptions;
- a combustion/CO safety check;
- no recommendation of ozone-generating devices.

### 5. The current first-order model remains unvalidated

`backend/app/services/indoor.py` requires a reviewed registry factor and combustion/CO safety inputs. With the registry empty, the model cannot produce a valid indoor estimate. The first-order indoor model remains **Unvalidated** and must not be presented as measured indoor air quality or inhaled dose.

## Why no low / central / high factors

A factor set would require, at minimum:

1. a source-checked study with a defined Delhi/NCR household setting;
2. a clear PM2.5 measurement method and detection/uncertainty information;
3. separation of indoor sources from outdoor infiltration;
4. seasonal and activity-specific values;
5. a documented basis for selecting low, central and high values;
6. an applicability review for the household scenario;
7. uncertainty bounds that preserve the original assumptions;
8. a validation comparison against independent indoor measurements.

The current evidence does not satisfy these conditions. Selecting `0.6 / 0.8 / 1.0`, or any similar values, would be fabrication.

## Decision

- **Indoor evidence:** **BLOCKED** for a quantitative household factor set.
- **Indoor scenario configuration:** **BLOCKED**.
- **Indoor registry:** keep `status: "unavailable"` and `scenarios: {}`.
- **Indoor modelling:** deterministic code may exist, but it must abstain rather than invent a factor.
- **UI:** do not display a numeric indoor concentration, indoor exposure reduction, or “clean air” claim until a reviewed scenario exists.

## What would change this decision

A future review would need to:

- add eligible sources to `data/source_registry.json` with full bibliographic and applicability fields;
- extract study-level PM2.5, setting, season, activity and ventilation details;
- define a scenario-specific factor range and its uncertainty;
- obtain independent indoor measurements or a validated model comparison;
- document the first-order model’s assumptions and limitations;
- re-run scientific-integrity and policy-safety tests.

Until then, the correct output is an explicit abstention: indoor scenarios are unavailable, and the household plan cannot claim a validated indoor exposure reduction.

## Source-review notes

- `data/source_registry.json` currently includes only Massey et al. and Goyal & Khare among the indoor studies; both are marked not eligible.
- Kulshreshtha & Khare, Yadav & Ghosh, Mönkkönen et al., Vyas et al. and Agarwal et al. are **not registered** as reviewed factor sources. They must not be used in production until reviewed and added.
- The Yadav & Ghosh DOI did not resolve through Crossref during this review; verify the DOI and full text before relying on it.
- The 2026 conference abstract could not be matched to a verifiable citation and is excluded.
- The Agarwal et al. conference paper’s full text and Delhi/NCR applicability still need verification before citing its numeric results.
