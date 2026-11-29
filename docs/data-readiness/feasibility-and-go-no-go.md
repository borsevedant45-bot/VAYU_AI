# Feasibility and Go/No-Go — Prompt 11C

**Date:** 2026-11-26 (IST)  
**Decision:** **NO-GO** for connecting the deterministic optimizer to the public plan route as a validated household planner  
**Scope:** Delhi pilot; evidence-only assessment; no production behavior changed

## Decision summary

| # | Dimension | Status | Decisive reason |
| :---: | --- | :---: | --- |
| 1 | Outdoor observation inputs | **BLOCKED** | No authenticated CPCB/DPCC or OpenAQ station observation; only Open-Meteo modelled CAMS values. |
| 2 | Outdoor forecast inputs | **CONDITIONAL** | Usable 72-hour modelled series, but ~45 km grid, unresolved native cadence, and non-commercial API terms. |
| 3 | Temporal profile completeness | **CONDITIONAL** | 24-hour coverage exists; native hourly resolution and quality assurance are not established. |
| 4 | Spatial suitability | **BLOCKED** | Five Delhi locality requests produced only two unique PM2.5 series. |
| 5 | Indoor evidence | **BLOCKED** | Delhi/NCR evidence is small, setting-specific and indoor-source-heavy; no defensible factor set. |
| 6 | Indoor scenario configuration | **BLOCKED** | `data/indoor_scenario_registry.json` is unavailable/empty. |
| 7 | National AQI | **BLOCKED** | No authenticated multi-pollutant station series with 16 valid hours per pollutant. |
| 8 | Current GRAP verification | **CONDITIONAL** | Official CAQM order list confirms Stage I + Stage II as of 2026-11-17; no automated current-stage API; manual recheck required. |
| 9 | Household move options | **BLOCKED** | Frontend sends `move_options: []`, budget `0`; no feasible-window/commute/indoor-scenario UI. |
| 10 | Exposure uncertainty | **BLOCKED** | No documented low/central/high derivation for indoor/commute and no validated indoor model. |
| 11 | Claim issuance/validation | **CONDITIONAL** | Claim and validator machinery exists, but no live validated plan can be issued from current inputs. |
| 12 | Optimizer public-route readiness | **BLOCKED** | `/plans` does not build complete `PlanningData`/policy inputs or call the optimizer; it abstains. |
| — | **Overall** | **BLOCKED** | A validated household plan cannot be produced or defended. |

## What is supportable now

The following are safe only with explicit disclosure:

1. **City-scale modelled outdoor context.** Open-Meteo CAMS Global values may be displayed as `Modelled`/`Forecast`, with `~45 km` spatial resolution and the unresolved native-cadence caveat.
2. **Deterministic abstention.** The API may preserve the baseline schedule, return `proposed: null`, `status: not_generated`, and explain that indoor/AQI/policy/optimizer inputs are unavailable.
3. **Official GRAP context.** A manually verified official order may be displayed as “Stage I + Stage II” with the order date/ID and a “recheck required” caveat, not as a live feed or an active household constraint.
4. **NCDC advisory context.** The advisory may be cited as guidance when a valid AQI category is available; it is not a legal prohibition.
5. **Fixture/replay demonstration.** Archived data may be used only with an explicit fixture label and the same calculation/validation engine.

## What is not supportable

Do not claim or display:

- an observed Delhi station measurement from Open-Meteo;
- locality-specific exposure differences from the model grid;
- a National AQI from PM2.5 alone or from modelled values;
- an indoor concentration or indoor exposure reduction without a reviewed factor;
- a validated percent reduction in “inhaled dose” or a health outcome;
- a current GRAP stage inferred from AQI or the IITM EWS label;
- an active GRAP household restriction from the unverified registry;
- a proposed schedule as validated when the public route abstained;
- a personalized plan based on child data, precise addresses, GPS trails or free-text household descriptions;
- a commercial deployment claim under Open-Meteo’s free non-commercial API terms.

## Why the answer is not “yes with caveats”

The blockers are independent and compounding:

- **Observation:** there is no station observation.
- **Spatial:** the model grid cannot distinguish the five localities.
- **Temporal:** the native cadence is unresolved.
- **Indoor:** the indoor factor registry is empty, and the evidence does not support a universal multiplier.
- **AQI:** an overall National AQI cannot be built from the available data.
- **Policy:** GRAP is manually verifiable but not an automated or active policy constraint.
- **Household:** the public route has no move options or budget.
- **Product:** the public route does not call the optimizer.

A caveat cannot cure a missing input. A “feasibility-only” label cannot cure a product that still needs move options and wiring.

## Level-specific decision

| Level | Description | Decision | Reason |
| --- | --- | --- | --- |
| Level 1 | Feasible schedule change, no validated exposure claim | **NO-GO now; CONDITIONAL GO for a future prototype** | Requires move-option UI/contract and public-route wiring; current route does not supply them. |
| Level 2 | Validated 24-hour exposure comparison | **NO-GO** | Indoor/commute factors, AQI, uncertainty and observation inputs are missing. |
| Level 3 | Validated personalized plan with health/impact claims | **NO-GO** | Level 2 plus medical/health claims are unsupported; no validated exposure model. |

A future Level 1 prototype would still need:

- a complete 24-slot outdoor series with provenance;
- adult-confirmed fixed/adjustable windows on both sides of a swap;
- a non-empty move-option list with cost/feasibility evidence;
- an explicit budget;
- a declaration that indoor/commute exposure and health impacts are not quantified;
- no GRAP or AQI claim derived from the model.

## Go/no-go gates

### Data gates

- Authenticated CPCB/DPCC or OpenAQ station data with station mapping.
- At least three pollutants, including PM2.5 or PM10, with 16 valid hours per pollutant for National AQI.
- Resolution of the CAMS Global native cadence.
- A documented spatial suitability decision.
- Reviewed indoor and commute scenarios with uncertainty.
- A defensible low/central/high derivation for every concentration profile.

### Policy gates

- Official current GRAP state from a rechecked official order, or an automated official feed with a fallback.
- Verification of the relevant registry rows before activation.
- No AQI-to-GRAP inference.
- A production-safe representation for multi-stage manual orders, or continued display-only treatment.
- Revalidation before each plan that displays a stage.

### Household/product gates

- Move-option contract implemented with adult confirmation.
- Feasible windows and commute modes collected.
- Budget collected and validated.
- Indoor scenario IDs restricted to reviewed scenarios.
- Public orchestration builds `PlanningData`, policy context and `OptimizerRequest`, then calls the optimizer.
- Abstention, no-feasible-alternative and stale-data paths tested.

### Evidence/claims gates

- Numerical claims generated server-side only.
- Claim objects validated before UI rendering.
- Trip-level and full-day results kept separate.
- Concentration-time proxy language used; no inhaled dose or medical outcome.
- Evidence receipts preserve source, timestamp, unit, provenance and calculation version.

### Legal gates

- Open-Meteo commercial/self-hosted licence decision.
- data.gov.in terms and key.
- OpenAQ per-station licence and attribution.
- Source registry URL corrections and a clean source review.

## Recommendation

1. **Keep the public route abstaining.** Its current fail-closed behavior is correct.
2. **Do not reopen Prompt 11B.** There is no validated planner to expose.
3. **Treat Prompt 11C as a data-acquisition and contract-design phase.** Complete the source/registry corrections, obtain station data/AQI, and decide the indoor evidence position before implementation.
4. **If a demonstration is required,** scope it explicitly as “modelled outdoor context + deterministic abstention,” not as a household exposure plan.
5. **Do not promise a launch date** until the data and household-input gates above are closed.

## Known limitations

- The live probe is a point-in-time snapshot; provider behavior and CAQM orders can change.
- Open-Meteo values are model output, not measurements.
- The CAQM API is undocumented and has no availability guarantee.
- The public route does not call the optimizer, so optimizer behavior is not currently exercised end-to-end.
- The indoor literature review is not a systematic review; it is a bounded evidence screen.
- Some DOI metadata and full-text values remain unverified.
- The source registry is stale and internally inconsistent.
- No cross-household persistence exists because no optional cloud accounts are implemented; this remains a future security test.

## Final statement

**No validated household air-quality plan can be produced from the current data and public route.** The project should continue to abstain, disclose the modelled nature of the available outdoor data, and complete the missing observation, indoor, AQI, policy, household-input and source/licence work before attempting Prompt 11B or claiming a validated household exposure benefit.
