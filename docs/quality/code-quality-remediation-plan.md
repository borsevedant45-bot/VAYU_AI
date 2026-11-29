# VAYU Code Quality Remediation Plan

**Prepared:** 2026-11-29  
**Related audit:** [Code Quality Forensic Audit](code-quality-forensic-audit.md)  
**Status:** CQ-01 (F-01), CQ-02 (F-04 through F-09), and CQ-03 (F-10 plus full regression/release verification) implemented on 2026-11-29. F-02 and F-03 remain proposed and are outside those completed scopes.

## Objective

Improve code ownership, documentation accuracy, and change safety while preserving the current product scope and all existing security, privacy, provenance, abstention, accessibility, performance, test, and API safeguards. This plan does not predict a score increase and does not authorize implementation by itself.

## Priority sequence

| Priority | Audit IDs | Work | Scope | Effort | Main safeguard | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | F-07, F-08, F-09 | Correct provenance wording, actual source tree/dependency description, and test-runner name | Documentation only | About 2 hours | Keep `Verified`, `Forecast`, and `Modelled` distinct; mark proposed architecture as proposed | Complete (CQ-02) |
| 2 | F-01 | Remove claims/validator cross-dependency | Backend services and focused regression tests | 0.5–1.5 days | Retain independent recomputation, fail-closed output, claim IDs, and receipt validation | Complete (CQ-01) |
| 3 | F-06 | Move shared builders to a neutral test-support module | Backend tests only | Less than half a day | Preserve fixture values and test assertions; run the documented Windows ASGI configuration | Complete (CQ-02) |
| 4 | F-04, F-05 | Add precise service boundary annotations and narrow the CORS JSON parsing exception | Backend code and focused checks | 0.5–1 day | Preserve currently supported CORS formats and response behavior | Complete (CQ-02) |
| 5 | F-02, F-03 | Extract cohesive frontend workflow ownership and optionally group contract validators | Frontend source and regression tests | 1–5 days, staged | Preserve local deletion guards, request cancellation, adult confirmation, and runtime boundary validation | Not started |
| 6 | F-10 | Clarify runtime/dev dependency ownership and reproducibility | Requirements/deployment config | 0.5–1 day after deployment-path review | Avoid deployment install breakage; rerun dependency audits and full relevant suites | Complete (CQ-03) |

## Acceptance criteria by work item

### Documentation corrections

- README refers to the returned data as provider/model forecast context, not verified measurements.
- Architecture inventory matches real paths and labels logical or proposed components clearly.
- Python dependency pinning status is accurate.
- Frontend tests are identified as using Node's built-in test runner.
- No setup command, test count, or verification result is changed unless it is re-executed.

### Claim pipeline boundary

- Claim issuance does not need to import or delegate through its validator module.
- The validator does not depend on private symbols from the issuing service.
- Independent validation remains independently implemented where independence is part of the trust model.
- Tests continue to reject tampered claims, invalid evidence, unsupported prose numbers, and fixture-only claim display.
- Prompt 11B remains blocked until its separately documented data prerequisites are resolved; no route is connected to the optimizer as part of this refactor.

### Test support ownership

- Shared builders are in a neutral helper or pytest fixture module, not a feature test module.
- Existing tests retain their assertions and deterministic input semantics.
- The supported Windows Selector/ASGI execution procedure is followed for backend API coverage.

### Python service quality

- Public orchestration functions express their schema/domain input types and return types.
- CORS parsing handles the supported JSON-list and comma-separated forms deliberately.
- Invalid CORS configuration does not silently widen the allowlist.

### Frontend boundaries and ownership

- Extracted hooks/components have explicit inputs and outputs and do not introduce competing copies of business rules.
- Request cancellation and stale-response/delete guards continue to work.
- The API client still validates unknown JSON before exposing typed data to UI components.
- Contract tests cover malformed payloads and the actual backend response shape.

### Dependency organization

- Confirmed `vercel.json` installs `backend/requirements.txt` before separating test tools.
- Runtime and development inputs now have separate universal Python 3.12 hash locks; pytest is excluded from the runtime lock.
- The runtime lock was installed into a clean environment, `pip check` passed, and Python/npm advisory scans were rerun.
- The Windows Selector/ASGI backend suite and the frontend test/type-check/build workflow passed; exact CQ-03 evidence is in [`release-readiness.md`](release-readiness.md).

## Verification record and remaining work

The forensic audit itself was read-only. CQ-01 through CQ-03 verification was subsequently executed and is recorded in `docs/quality/release-readiness.md` and `docs/EXECUTION_STATE.md`. Findings F-02 and F-03 remain outside completed scopes. Any future implementation should report actual commands/results, including applicable checks from the existing project workflow:

- Backend pytest suite, including the documented Windows Selector and ASGI opt-in when endpoint tests require it.
- Registry suite with warnings treated as errors.
- Frontend Node test suite, strict TypeScript check, and production build.
- Dependency audits if manifests or lockfiles change.
- Relevant browser/accessibility checks if component behavior, focus order, or layout changes.
- Final diff review to confirm that Prompt 11B remains blocked and no unsupported optimizer implementation or API contract change was introduced.

## Explicit non-goals

- No optimizer implementation or Prompt 11B unblock.
- No API contract, calculation, policy, provenance, or data-retention change.
- No LLM provider activation or external data transmission.
- No dependency upgrade solely to improve a perceived evaluator score.
- No broad formatting rewrite or line-count-based refactor.
- No claim that remediation guarantees a higher Code Quality score.
