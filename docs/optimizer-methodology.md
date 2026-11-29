# Deterministic Routine Optimizer

**Method version:** 1.0.0  
**Scoring configuration:** `data/optimizer_config.json`, version 1.0.0  
**Status:** Implemented with explicit eligibility gates; live full-day use is currently unavailable for ordinary provider-only inputs.

## Scope and inputs

The optimizer accepts an adult-confirmed 24-hour `HouseholdProfile`, typed proposed move options, and one provider/locality planning-data object. The provider data must be marked fresh and valid, match the confirmed coarse locality, retain one provider source identity, use the verified 60-minute resolution, and have a retrieval time within the configured 180-minute window. Planning data and the profile use an injected `as_of` value so replay does not depend on the host clock.

The search strategy is intentionally narrow: it considers swaps between two non-fixed activities of equal duration where each activity's adult-confirmed feasible window contains the other's proposed time. Candidate boundaries must align to provider hourly resolution. It does not interpolate pollutant values, split activities, change commute modes, shift fixed work or commute commitments, or relax a constraint to produce a result. Every candidate is checked by the timeline fixed-commitment validator.

## Hard constraints and abstention

Before ranking, the service checks adult confirmation, source locality, freshness, data quality, temporal/spatial provenance, complete local-day timeline and concentration support, complete CPCB National AQI when discretionary outdoor exercise is present, and verified policy applicability from the canonical policy registry. Poor-or-worse NCDC outdoor-exertion guidance excludes an outdoor exercise candidate. The registry loader excludes unverified legacy orders. Indoor actions additionally require their typed eligibility evidence and combustion/purifier preconditions. Cost above the adult-confirmed budget rejects a candidate.

Exposure comparisons are built through the Prompt 07 engine using compatible PM2.5 concentrations and provenance; AQI scores are not used as concentrations. Low, central and high estimates are passed through. Ranking uses the low-scenario full-day reduction as a conservative benefit input. If that low estimate is not positive, the candidate is ineligible. Missing, stale, invalid, incompatible, indoor-modelled-without-reviewed-evidence, or otherwise incomplete inputs yield a typed unavailable/no-feasible result with reasons rather than an estimated zero or fabricated measurement.

## Score and deterministic ordering

Only alternatives that survive all hard constraints are scored. The normalized score is:

`Score = 0.55 × B + 0.25 × F + 0.10 × S + 0.10 × C`

where `B = max(0, conservative low-scenario full-day reduction / 100)`, `F` is adult-confirmed practical feasibility in `[0,1]`, `S` is the evidence-backed avoided vehicle-kilometre fraction capped at 1 (0 if unsupported), and `C = max(0, 1 - incremental cost / confirmed budget)` (1 for zero cost). Configuration validation and the tests ensure the weights total 1. Confidence is not a preference weight: freshness and validity are eligibility gates and uncertainty enters the conservative benefit. Results sort by score descending, conservative benefit descending, feasibility descending, then stable candidate ID ascending. Same input, registry/configuration versions, and injected `as_of` produce the same ordering.

## Transport and emission claims

Transport effects are distinct from exposure comparisons. A vehicle-kilometre change requires typed route evidence and a supported transport action; no such alternatives are currently registered. CO₂e is emitted only if a versioned applicable emission factor and source eligibility are present. `emission_factors` is currently empty, so the service returns no CO₂e value. It never claims that one household changes citywide pollution.

## Current applicability limits

- CPCB station observations and OpenAQ station/sensor mapping remain unavailable. The verified Open-Meteo product supplies model-derived hourly outdoor forecast context, not monitoring-station observations.
- The reviewed indoor factor registry is empty. This optimizer cannot infer a full 24-hour household concentration profile from outdoor forecast values alone. Live indoor scenario assumptions and unsupported modeled indoor concentrations are rejected. A complete live result would require traceable compatible indoor concentration inputs from a supported source.
- Level 2 household-adjusted indoor modeling remains unavailable and unvalidated.
- No transport mode/route action rules or eligible emission factors are registered, so no mode-switch or CO₂e recommendation is produced.
- AQI/policy contract tests use provenance-labelled fixtures. They are not live AQI or policy-status observations.

## Verification artifacts

`backend/tests/test_optimizer.py` uses clearly marked fixture data for contract and deterministic replay tests. Fixture outcomes carry `is_fixture=true` and must not be displayed as live. No live provider probe or live optimizer result was produced for this phase.
