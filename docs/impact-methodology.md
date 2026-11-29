# VAYU — Impact Methodology & 24-Hour Timeline Domain

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Standard:** Mathematical Integrity, Scientific Accuracy, and Exposure Invariants  
**Methodology Version:** 1.0.0  
**Status:** Living Specification; indoor Level 1/2 estimates unavailable  
**Last Updated:** 2026-11-24  

---

## 1. Mathematical Exposure Formulation

Ambient monitoring-station readings describe outdoor conditions; they are not a household's personal exposure. The proxy below combines only concentration intervals with explicit provenance or scenario assumptions, and indoor values remain unavailable unless the indoor evidence gate is satisfied.

VAYU models daily exposure using the **Concentration-Time Exposure Proxy**:

$$E_{day} = \sum_{i=1}^{N} C_i \times \frac{\Delta t_i}{60} \quad \left[\mu\text{g}\cdot\text{h}/\text{m}^3\right]$$

Where:
- $N$ is the total number of non-overlapping intervals across the complete day.
- $\Delta t_i = \text{end}_i - \text{start}_i$ is the duration of interval $i$ in minutes, satisfying $\sum_{i=1}^N \Delta t_i = 1,440$.
- $C_i$ is the estimated micro-environmental concentration ($\mu\text{g}/\text{m}^3$) during interval $i$.

### Terminology Invariant
> [!IMPORTANT]
> $E_{day}$ is strictly a **concentration-time exposure proxy**. It must **never** be described as biological inhaled dose, personal dose, or a medical health outcome, as it does not measure minute ventilation rates, body mass, or lung deposition.

---

## 2. The 24-Hour Timeline Domain Model

To prevent false precision and baseline/proposed drift, every household routine is governed by strict mathematical domain invariants implemented in `backend/app/schemas/timeline.py` and `backend/app/services/timeline.py`.

### 2.1 Internal Representation: Minutes From Midnight

All intervals are mapped to integer minutes from local midnight $[0, 1440]$:

$$m = 60 \times \text{hour} + \text{minute}, \quad m \in [0, 1440]$$

| Time String | Integer Minute ($m$) | Notes |
| :---: | :---: | :--- |
| `00:00` | $0$ | Day start boundary |
| `06:30` | $390$ | Morning routine |
| `08:00` | $480$ | Morning commute window |
| `12:00` | $720$ | Midday |
| `18:00` | $1080$ | Evening transition |
| `24:00` | $1440$ | Day end boundary |

### 2.2 Domain Invariants (Deterministic Enforcement)

A `DailyTimeline` is rejected with `ValidationError` if any of the following invariants are violated:

1. **Exact 1,440-Minute Coverage:**
   $$\sum_{i=1}^{N} \Delta t_i = 1,440 \text{ minutes}$$
2. **Boundary Anchoring:**
   $$\text{start}_1 = 0 \quad \text{and} \quad \text{end}_N = 1440$$
3. **Zero Gaps (Contiguity):**
   $$\forall i \in [1, N-1], \quad \text{start}_{i+1} = \text{end}_i$$
4. **Zero Overlaps:**
   $$\forall i \in [1, N-1], \quad \text{end}_i \le \text{start}_{i+1}$$
5. **Positive Durations:**
   $$\forall i \in [1, N], \quad \text{end}_i > \text{start}_i$$
6. **Chronological Sorting:**
   $$\forall i \in [1, N-1], \quad \text{start}_i < \text{start}_{i+1}$$

---

## 3. Midnight Crossing Decomposition

Real human routines naturally cross midnight (e.g., sleeping from 22:30 to 06:30). Allowing wrap-around intervals ($start > end$) introduces ambiguities in time series alignment, ordering, and duration sums.

VAYU implements deterministic decomposition in `split_midnight_interval()`:

$$\text{Interval}[t_{start}, t_{end}] \implies 
\begin{cases} 
[\text{Interval}_1[t_{start}, 1440], \text{Interval}_2[0, t_{end}]], & \text{if } t_{start} > t_{end} \\
[\text{Interval}[t_{start}, t_{end}]], & \text{otherwise}
\end{cases}$$

### Example: Sleep Decomposition
- Raw input: Sleep from `22:00` to `06:00` next morning.
- Decomposed parts:
  - `part1`: $[1320, 1440]$ (Duration: 120 min, tagged as `sleep_part1`)
  - `part2`: $[0, 360]$ (Duration: 360 min, tagged as `sleep_part2`)
- In normalized schedule order: `part2` occupies the beginning of the day $[0, 360]$, and `part1` closes the day $[1320, 1440]$.

---

## 4. Counterfactual Invariance & Fixed Commitments

When generating or validating a proposed counterfactual timeline:

1. **Comparable Time Coverage:** The proposed timeline must also cover exactly 1,440 minutes with contiguous non-overlapping intervals.
2. **Fixed Commitment Preservation:**
   Activities marked `is_fixed = True` represent immutable real-world constraints (e.g., fixed school hours, mandatory office shifts, scheduled exam times).
   $$\forall I_{base} \text{ where } I_{base}.\text{is\_fixed} = \text{True}, \quad \exists I_{prop} \text{ such that } I_{prop}.\text{start} = I_{base}.\text{start} \land I_{prop}.\text{end} = I_{base}.\text{end}$$
   If a proposed schedule attempts to shift, shrink, or eliminate a fixed commitment, `validate_proposed_schedule_preserves_fixed()` rejects the proposal immediately with an explicit error.

---

## 5. Golden Mathematical Test Cases

Before deploying exposure calculations (Phase 07), the engine must verify the golden test inputs specified in `AGENTS.md` Section 5.3:

### Golden Test Scenario
- **Baseline:**
  - 1 hour outdoor commute at $200\ \mu\text{g}/\text{m}^3$.
  - 23 hours indoor dwelling at $100\ \mu\text{g}/\text{m}^3$.
  - Total Baseline Exposure:
    $$E_{base} = (200 \times 1) + (100 \times 23) = 200 + 2300 = 2500\ \mu\text{g}\cdot\text{h}/\text{m}^3$$
- **Proposed Counterfactual:**
  - 1 hour commute rescheduled / rerouted to $140\ \mu\text{g}/\text{m}^3$.
  - 23 hours indoor dwelling unchanged at $100\ \mu\text{g}/\text{m}^3$.
  - Total Proposed Exposure:
    $$E_{prop} = (140 \times 1) + (100 \times 23) = 140 + 2300 = 2440\ \mu\text{g}\cdot\text{h}/\text{m}^3$$

### Expected Verifications:
- **Trip-Level Reduction:**
  $$R_{trip} = \frac{200 - 140}{200} = 30.0\%$$
- **Full-Day Exposure Reduction:**
  $$R_{day} = \frac{2500 - 2440}{2500} = \frac{60}{2500} = 2.4\%$$

The UI and API must explicitly present both $R_{trip}$ and $R_{day}$ as separate metrics, never presenting $R_{trip}$ as the overall daily health benefit.

## 7. Deterministic Exposure Engine (version 1.0.0)

`backend/app/services/exposure.py` computes the proxy as **E = Σ(Cᵢ × tᵢ)** where each interval duration is converted to hours. Inputs must be PM2.5 concentrations normalized explicitly to `µg/m³`; outputs are `µg·h/m³`. The result is a concentration-time exposure proxy, not inhaled dose, personal dose, or a medical/health-risk score.

The engine requires exactly 1,440 contiguous minutes, unique chronological intervals, compatible interval temporal support, and traceable source provenance or an explicit scenario-assumption ID. Observed/modelled timestamps must be timezone-aware and match the local interval window. Missing coverage, gaps, overlaps, incompatible units, or mismatched baseline/proposed date/timezone produce explicit no-result states. Supported conversion is an explicit `mg/m³ × 1000` to `µg/m³`; calculation does not silently convert. PM2.5 values are bounded to 0–1,500 `µg/m³` (equivalently 0–1.5 `mg/m³`), matching the existing normalized air-quality schema's rejection limit; this is a data-integrity bound, not a health threshold.

Low, central, and high inputs are propagated independently as scenario ranges; they are not confidence intervals. Trip-level and full-day reductions are separate. Percentages are withheld if baseline uncertainty includes zero, the denominator is zero, trip durations differ, or coverage is incompatible. Every result carries calculation version and provenance references. Golden numerical examples are test fixtures and are tagged `is_fixture`; they are not live observations.

Displayable numerical claims are issued and independently validated by `backend/app/services/claims.py`; they retain the exposure engine version, baseline/proposed IDs, provenance, timestamps, assumptions, and validation state. The UI retrieves claim values by backend claim ID only. See [`claim-integrity.md`](claim-integrity.md) for the registry and validator contract.

## 8. Indoor scenario availability

Level 1 indoor estimation is gated by `data/indoor_scenario_registry.json`. That registry currently has no approved factors. The prior factor table was suspended after bibliographic and scenario-scope review; indoor results therefore return unavailable. Indoor-source/combustion cases require an explicit CO safety check and cannot reuse a clean-home factor. Level 2 household-adjusted modelling remains unavailable and unvalidated because required inputs and an indoor measurement comparison have not been established. Outdoor station data do not validate indoor predictions.


## 6. National AQI Is a Separate Interpretation

The CPCB National AQI service is implemented in `backend/app/services/aqi.py`. It accepts pollutant-specific provider averages with averaging period, valid-hour count, source/station identity, and window timestamp. CPCB requires at least 16 hourly observations for each sub-index and at least three valid pollutant sub-indices, including PM2.5 or PM10, for an overall AQI. The service can return valid pollutant sub-indices while the overall value remains explicitly partial/unavailable.

The AQI score and category are an interpretation of pollutant-specific concentrations. They are not concentrations and must never be passed into the exposure calculation. Exposure calculations continue to require compatible pollutant concentrations and averaging periods with their own provenance. CO conversion is limited to supported µg/m3-to-mg/m3 conversion. Source links and current breakpoint edge limitations are documented in `docs/data-sources.md` and `data/source_registry.json`.

## 7. Policy Applicability and Abstention

`backend/app/services/policy.py` evaluates typed rules against issuer/source verification, jurisdiction, entity, activity, effective dates, expiry, exceptions and AQI category where the advisory itself specifies one. Unverified CAQM/Delhi orders are not active constraints. GRAP status is a distinct three-state retrieval result and is never inferred from AQI.

NCDC guidance is represented as recommendation safeguards, not legal bans. A fixed essential commitment is preserved; the service returns exposure minimization for matching outdoor exertion recommendations rather than deleting or shifting that commitment. Alternative action IDs are returned only when both supported by the rule and marked eligible in context. If every outdoor option is constrained and no eligible alternative is evidenced, the service sets `abstain=true`.
