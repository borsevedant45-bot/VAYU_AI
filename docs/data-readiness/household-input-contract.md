# Household Input Contract — Prompt 11C

**Date:** 2026-11-26 (IST)  
**Scope:** Minimum adult-confirmed household inputs needed before the deterministic optimizer can be exposed through the public plan route  
**Status:** **BLOCKED** — the public route accepts the fields but supplies no usable move options, budget or indoor scenario

## Current state

- `frontend/src/App.tsx:253` sends `move_options: []`, `household_budget_inr: 0`, `jurisdiction: 'IN-DL'`, and `entity: 'household'`.
- `frontend/src/types/golden_path.ts:150` types `move_options` as the empty tuple `[]`, not as a populated list.
- `RoutineEditor.tsx` lets an adult edit category, environment, start/end, fixed status and split blocks. It does not collect:
  - a feasible alternative window;
  - a commute mode;
  - an indoor scenario ID;
  - a budget;
  - a move option;
  - an adult confirmation timestamp.
- `ActivityInterval` already has optional `feasible_window`, `commute_mode` and `indoor_scenario_id` fields, but the editor never sets them.
- `localData.ts` allowlists those optional fields and validates their types, so stored profiles can preserve them — they are simply never created.
- The backend `PlanGenerationRequest` already accepts `move_options: list[ScheduleMoveOption]` and a non-negative budget. The public route currently uses neither to build an optimizer request; indoor/policy gates make it abstain.

## Required distinction

The household must provide **preferences and commitments**, not numerical exposure claims.

| Input | Who supplies it | Nature |
| --- | --- | --- |
| Baseline activities and times | Adult household member | Adult-confirmed routine |
| Fixed vs adjustable | Adult | Commitment |
| Feasible move window | Adult | Practical constraint, not a pollution calculation |
| Commute mode | Adult | Travel context |
| Indoor purifier/combustion flags | Adult | Safety and applicability |
| Budget | Adult | Household constraint |
| Candidate move/cost/feasibility | Adult | Explicit choice |
| Outdoor concentration | Provider | Model/forecast/observation provenance |
| Indoor concentration factor | Reviewed registry | Scientific assumption; currently unavailable |
| Policy status | Official order/registry | Legal/administrative source |
| Impact number | Deterministic server calculation | Validated claim only |

## Minimum proposed contract

This is a document-only target. It must not be added to production without a schema version decision, tests and a privacy review.

```json
{
  "schema_version": "1.0",
  "profile": {
    "profile_id": "guest-session",
    "locality_id": "loc_delhi_central",
    "station_id": null,
    "persona_preset": "workday",
    "baseline_schedule": {
      "timeline_id": "guest-baseline",
      "date": "2026-11-26",
      "timezone": "Asia/Kolkata",
      "intervals": [
        {
          "interval_id": "activity-3",
          "start_minute": 480,
          "end_minute": 540,
          "environment": "commute",
          "activity_category": "commute",
          "title": "Commute",
          "is_fixed": false,
          "feasible_window": { "start_minute": 420, "end_minute": 600 },
          "commute_mode": "bus",
          "indoor_scenario_id": null
        }
      ]
    },
    "has_indoor_purifier": false,
    "has_combustion_cooking": false,
    "has_combustion_heating": false,
    "smoking_in_home": false,
    "incense_or_coils_used": false
  },
  "profile_confirmed_by_adult": true,
  "adult_confirmed_at": "2026-11-26T08:00:00+05:30",
  "move_options": [
    {
      "interval_id": "activity-3",
      "cost_inr": 40,
      "cost_evidence_id": "adult-confirmed:cost:activity-3",
      "practical_feasibility": 0.8,
      "action_ids": ["act_out_001"],
      "eligibility_confirmed": true,
      "avoided_vehicle_km": null,
      "vehicle_km_evidence_id": null,
      "baseline_vehicle_km": null,
      "baseline_vehicle_km_evidence_id": null,
      "emission_factor_id": null
    }
  ],
  "household_budget_inr": 500,
  "jurisdiction": "IN-DL",
  "entity": "household"
}
```

`adult_confirmed_at` is proposed; it is not in the current request schema. The existing `profile_confirmed_by_adult: true` is a boolean, not a timestamp.

## Semantics

### Baseline schedule

- Exactly 1,440 minutes covering the local day.
- At least one interval; at most 64 in the current validation model.
- Sorted, contiguous, positive duration, no gaps or overlaps.
- `start_minute` in `[0, 1439]`; `end_minute` in `[1, 1440]`.
- Boundaries must align to the optimizer's verified hourly resolution before a quantitative plan.
- `title` must remain a generic category label; no names, addresses, school names or free-text locations.
- One adult explicitly confirms the routine.

### Fixed and adjustable activities

- A fixed interval has `is_fixed: true` and must **not** have a feasible window.
- An adjustable interval may have a feasible window.
- The first version supports **one** feasible window per interval. Multiple alternatives would require a schema extension and validation.
- A feasible window must be inside the day and aligned to 60-minute boundaries for optimizer use.

### Feasible-window behavior

The optimizer does not search arbitrary gaps. It enumerates candidate swaps where:

1. the moving interval is adjustable and has a feasible window;
2. the move option names that interval;
3. a destination interval starts inside the moving interval's feasible window;
4. the destination has the **same duration**, is adjustable, and is hour-aligned;
5. the destination's own feasible window contains the moving interval's **original** start and end;
6. swapping preserves all interval IDs and fixed commitments.

This means a household must provide enough feasible-window information for **both** sides of a swap. A single “I could move this” checkbox is insufficient.

### Commute mode

- Required when `environment` is `commute` for a transport-aware plan.
- Permitted values: `walk`, `bicycle`, `two_wheeler`, `auto_rickshaw`, `bus`, `metro`, `car_ac`, `car_non_ac`.
- No free-text route, address, origin/destination coordinates, or child transport details.
- Vehicle-kilometre values may be supplied only as adult-confirmed approximations with evidence IDs; they are not measured GPS trails.

### Indoor scenario

- `indoor_scenario_id` may reference only a reviewed scenario in `data/indoor_scenario_registry.json`.
- That registry is currently empty, so no indoor scenario ID is valid.
- A user must not type an arbitrary factor or scenario name.
- Indoor combustion, smoking, incense and purifier flags must be captured before any ventilation or purifier action is evaluated.

### Move options and budget

- `move_options` must reference existing baseline interval IDs.
- Each option must contain a non-negative cost and a practical-feasibility score in `[0, 1]`.
- Positive cost requires an adult-confirmed evidence ID in the `adult-confirmed:` namespace.
- Action IDs must exist in the source-checked Action Library and satisfy their eligibility rules.
- `eligibility_confirmed` must be true before action IDs are evaluated.
- `household_budget_inr` must be non-negative. Zero means no positive-cost move is permitted.
- Vehicle-km and emission-factor fields are optional and must remain traceable; current emission factors are empty.

## Validation requirements

The server must reject or abstain, not silently repair, when:

- the timeline is incomplete, gapped, overlapping, unsorted or longer than 64 intervals;
- a fixed interval has a feasible window;
- a window is outside the day or not positive-duration;
- a move option references an unknown interval;
- the interval is fixed;
- a destination is missing, fixed, a different duration, or not supported by both windows;
- the budget is negative or a positive-cost option has no evidence;
- an action ID is unknown, unverified, ineligible or unsafe for the household;
- an indoor scenario is missing, unreviewed or unavailable;
- an adult confirmation is absent;
- a child identifier, name, contact detail, address, GPS coordinate or free-text location appears;
- data are stale, invalid, non-live without a fixture label, or from a mismatched locality.

## Privacy and persistence

- Do not create child accounts.
- Do not request children's names, contacts, school names or precise home addresses.
- Do not request GPS trails.
- Do not persist the raw routine on the backend.
- Keep the confirmed profile in browser storage by default.
- Provide clear/delete and export paths for stored profiles.
- Send only the minimum fields required for validation and planning.
- Never send household data to the LLM.

## Integration path

A future implementation would need, at minimum:

1. a schema version decision (`1.0` extension vs. a new version);
2. `RoutineEditor` controls for feasible windows, commute mode, indoor flags and budget;
3. `move_options` construction from adult choices, not automatic generation;
4. frontend type updates from `[]` to a populated option type;
5. a public-route orchestration path that actually builds `PlanningData`, policy context and an `OptimizerRequest`;
6. server validation and abstention tests;
7. cross-household and privacy tests;
8. accessibility tests for every new control.

Passing `move_options` through the API is not enough: the optimistic path must not fabricate destinations, costs, feasibility or indoor scenarios.

## Decision

**Household move options: BLOCKED.** The public path currently cannot collect or transmit a complete, adult-confirmed movement request, and the optimizer would still lack reviewed indoor factors and a complete National AQI. A feasibility-only Level 1 path is technically conceivable, but it is not implemented and must not be presented as available.

## Open questions

- Should the contract allow more than one feasible window per activity?
- Should feasible windows be expressed as explicit start/end alternatives instead of a single range?
- Should cost evidence be a household-entered amount, a fare-table source, or both?
- How should the UI explain that a swap also requires the destination interval's window?
- Should the adult confirmation timestamp be stored locally, server-side, or not retained?
