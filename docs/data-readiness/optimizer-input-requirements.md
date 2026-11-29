# Optimizer Input Requirements — Prompt 11C

**Date:** 2026-11-26 (IST)  
**Scope:** What the deterministic optimizer requires, what the current data can supply, and why the public route cannot yet produce a validated comparison  
**Status:** Optimizer implementation exists; **public-route readiness is BLOCKED**

## Status summary

| Requirement | Current supply | Status |
| --- | --- | --- |
| Complete 24-hour planning data at 60-minute resolution | Open-Meteo returns 72 hourly intervals; a 24-slot window can be constructed | **CONDITIONAL** |
| Verified native 60-minute resolution | CAMS Global native cadence unresolved | **BLOCKED** |
| Per-slot outdoor low/central/high profiles | Only a single PM2.5 series; no documented uncertainty range | **BLOCKED** for validated impact |
| Per-slot indoor profiles | No reviewed indoor scenario/factor; registry empty | **BLOCKED** |
| Commute profiles | No delivered commute concentration model/factor | **BLOCKED** |
| National AQI for outdoor exertion | No authenticated multi-pollutant station series | **BLOCKED** |
| Policy decisions | NCDC advisory rules active; GRAP rows unverified/skipped | **CONDITIONAL** |
| Adult-confirmed move options | Frontend sends `[]`; no UI to collect them | **BLOCKED** |
| Budget | Frontend sends `0` | **BLOCKED** for positive-cost moves |
| Sustainability/emission factors | `emission_factors` is empty | **CONDITIONAL** / CO₂e unavailable |
| Public route wiring | `/plans` does not build a complete `PlanningData` or call the optimizer | **BLOCKED** |

## `PlanningData` contract

The optimizer accepts a versioned `PlanningData` object with:

| Field | Requirement |
| --- | --- |
| `provider` | Non-empty provider identity |
| `source_identity` | Non-empty provider product/source identity |
| `locality_id` | Must match the confirmed coarse profile locality |
| `source_ids` | Exactly one source ID in the current schema |
| `spatial_resolution` | Non-empty, disclosed resolution |
| `temporal_resolution_minutes` | Strict integer `60` |
| `retrieval_timestamp` | Timezone-aware |
| `freshness_state` | `fresh`, `stale`, or `unknown`; only `fresh` passes |
| `data_quality_status` | `valid`, `invalid`, or `degraded`; only `valid` passes |
| `is_live` | Explicit |
| `is_fixture` | Explicit; non-live data must be a fixture/archive |
| `national_aqi` | Optional; required when discretionary outdoor exertion is present |
| `slots` | 1–24 slots; a full-day plan must have one at every local hour |

The validator requires chronological slots at minutes `0, 60, 120 … 1380`. The optimizer expects all environments used by the schedule to have a concentration profile in each relevant slot.

## `ConcentrationProfile` contract

Each profile requires:

- pollutant `PM2.5` only;
- `low <= central <= high`, all non-negative, maximum `1,500 µg/m³`;
- unit `µg/m³` or `mg/m³`;
- one or more unique `source_ids`, all subsets of `PlanningData.source_ids`;
- provenance: `observed`, `forecast`, `modelled`, `user_reported`, or `scenario_assumption`;
- timezone-aware support start/end for measured, forecast or modelled data;
- `temporal_support_minutes`;
- an `assumption_id` for scenario assumptions.

Live optimizer inputs reject:

- scenario-assumption concentrations without a fixture;
- user-reported indoor concentrations for quantitative impact;
- modelled/scenario-assumption indoor concentrations without reviewed evidence;
- future values labelled `observed`;
- units or resolution incompatible with the 60-minute model.

The current schema permits only **one** `PlanningData.source_ids` entry. Mixing station, forecast, model and fixture sources in one plan therefore requires a deliberate schema change or a single composite source identity. Do not blend provenances silently.

## What current data can supply

### Outdoor

Open-Meteo can provide 72 hourly PM2.5/PM10 model values. A complete 24-slot series can be constructed with:

- `provider = "open-meteo"`;
- a disclosed `source_identity`;
- `spatial_resolution = "~45 km CAMS Global grid"`;
- `provenance = modelled` for current/historical values and `forecast` for future values;
- `national_aqi = null`.

However:

- the series is not a station observation;
- native 60-minute cadence is unresolved;
- only two unique spatial series emerged from five locality requests;
- the probe did not establish a defensible low/central/high range;
- the Open-Meteo licence/attribution and commercial-use limits must be carried.

A “low/central/high” band cannot be invented by applying arbitrary percentages to the central model value. It needs a documented uncertainty derivation or a reviewed scenario.

### Indoor

There is no reviewed indoor factor. `data/indoor_scenario_registry.json` is empty/unavailable. A live plan cannot use modelled or scenario-assumption indoor concentrations; it would be rejected by the optimizer before a quantitative claim.

### Commute

There is no delivered commute concentration model or factor. The `commute` environment needs its own profile; the optimizer cannot use the outdoor profile as an unlabelled substitute.

### National AQI

If the baseline schedule includes discretionary outdoor exertion, the optimizer requires a complete CPCB National AQI:

- at least three pollutant sub-indices;
- PM2.5 or PM10 included;
- at least 16 valid hours per sub-index;
- matching 8-hour/24-hour averaging periods and units;
- one consistent source, station and time window;
- a three-hour freshness window;
- methodology source/version matching the verified service;
- overall AQI equal to the worst sub-index.

No authenticated multi-pollutant station series is available. Open-Meteo PM2.5/PM10 alone cannot satisfy this gate.

### Policy

`policy_rules_from_registry` loads only `official_source_checked` rows with `aqi_categories`. The three NCDC advisory rows pass. GRAP rows are unverified and skipped. The evaluator can therefore apply advisory constraints when the AQI category is available, but it cannot activate a current GRAP restriction.

For a plan with outdoor exertion and an AQI of 201 or worse, the NCDC advisory can block a candidate unless a fixed/essential commitment or an eligible alternative applies.

### Move options

`OptimizerRequest.move_options` is a list of `ScheduleMoveOption` entries. Each entry needs:

- `interval_id` referencing an adjustable baseline interval;
- `cost_inr >= 0`;
- `cost_evidence_id` beginning `adult-confirmed:` if cost is positive;
- `practical_feasibility` in `[0, 1]`;
- optional source-checked action IDs with `eligibility_confirmed=true`;
- optional vehicle-km/emission fields with adult-confirmed evidence.

The optimizer only creates candidates from supplied move options. With an empty list, no alternative can be generated. The public frontend sends `[]`, so the optimizer would have nothing to rank even if all other inputs were present.

### Feasible windows and swaps

The current optimizer is a **swap** optimizer, not a free scheduler:

- the moving interval must be adjustable and have a feasible window;
- a destination interval must start inside that window;
- the destination must have the same duration and be adjustable;
- the destination's own feasible window must contain the moving interval's original start/end;
- swapping must preserve all baseline interval IDs and all fixed commitments.

This is a significant household-input requirement. A single “moveable” flag is insufficient.

### Budget and scoring

`data/optimizer_config.json` version `1.0.0` uses:

- 60-minute resolution;
- 180-minute maximum retrieval age;
- weights: exposure benefit `0.55`, feasibility `0.25`, sustainability `0.10`, cost suitability `0.10`;
- supported actions: `act_out_001`, `act_in_001`, `act_in_005`;
- empty emission factors.

A budget of `0` rejects any positive-cost move. A zero-cost move can still be considered. Sustainability scoring needs explicit avoided and baseline vehicle-km; CO₂e is unavailable without a reviewed emission factor.

## What the public route does today

`backend/app/services/orchestration.py`:

1. validates the profile;
2. fetches a 24-hour provider forecast;
3. evaluates abstention gates;
4. returns the baseline schedule with `proposed: null`, `status: not_generated`, `validation_status: not_attempted`, and `feasibility_status: not_evaluated`.

It does **not** currently construct a complete `PlanningData`, a National AQI, indoor/commute profiles, or an `OptimizerRequest`, and it does not call `optimize_routine`. Even when the forecast is fresh, indoor unavailability and unverified policy cause abstention.

**The public route’s optimizer readiness is BLOCKED.** This is a fail-closed behavior, not a disguised plan.

## Minimum conditions for a Level 1 feasibility-only plan

A Level 1 output could, in principle, be produced before validated exposure:

- a complete 24-slot outdoor context with explicit provenance;
- adult-confirmed fixed/adjustable status and feasible windows on both sides of a swap;
- a non-empty move-option list with cost/feasibility evidence;
- a budget;
- an explicit declaration that indoor/commute exposure and health impacts are not quantified;
- no numerical exposure claim beyond feasible schedule change;
- no GRAP claim from AQI.

The current public route does not meet these conditions because it has no move options and no wiring to the optimizer.

## Conditions for a Level 2 validated comparison

In addition to Level 1:

- reviewed indoor and commute concentration profiles;
- defensible low/central/high ranges with assumption IDs;
- a complete National AQI when outdoor exertion is present;
- verified policy applicability;
- a validated 24-hour concentration-time comparison with trip and full-day results separate;
- claim issuance and validation;
- source/version/retrieval provenance on every value.

These are not met.

## Decision

- **Optimizer engine implementation:** present and unit-testable.
- **Optimizer public-route readiness:** **BLOCKED**.
- **Validated household exposure comparison:** **BLOCKED**.
- **Level 1 feasibility demonstration:** not currently available; would require the move-option and wiring work above.

## Required follow-up

1. Build `PlanningData` with 24 chronological slots, one source identity, explicit provenance and freshness.
2. Decide how low/central/high uncertainty is derived; do not fabricate a percentage band.
3. Add reviewed indoor and commute profiles or explicitly exclude those environments.
4. Obtain a complete National AQI or avoid discretionary outdoor exertion in the demo.
5. Add adult-confirmed move options, feasible windows and budget to the frontend.
6. Wire the public orchestration to the optimizer only after all gates pass.
7. Keep the no-feasible-alternative and abstention paths explicit.
8. Add end-to-end tests for fresh, stale, fixture, missing AQI, empty move options and unsafe combustion.
