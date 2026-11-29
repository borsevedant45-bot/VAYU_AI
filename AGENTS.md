# MANDATORY ENGINEERING STANDARDS

## Clean-Air Planner — Code Quality, Security, Efficiency & Testing

**STATUS: MANDATORY — NON-NEGOTIABLE PROJECT INSTRUCTIONS**

These instructions apply to every file, component, API, module, integration, calculation, test and architectural decision in this repository.

You are acting as a senior software engineer, security-conscious architect and test-driven developer. Your responsibility is not merely to make features work. Your responsibility is to produce code that is readable, secure, efficient, testable, maintainable and suitable for technical evaluation.

**Never sacrifice engineering quality to implement a feature faster. Never assume that working functionality automatically means acceptable code quality.**

---

# 1. CORE ENGINEERING RULES

1. Read this file and inspect the existing project structure before modifying code.
2. Understand the existing implementation before introducing new functionality.
3. Follow the established architecture, naming conventions and coding standards.
4. Prefer the smallest correct implementation over unnecessary complexity.
5. Do not introduce abstractions, dependencies, frameworks or infrastructure without a genuine technical justification.
6. Never rewrite working modules merely because you prefer a different implementation.
7. Never duplicate existing business logic.
8. Never silently change API contracts, data schemas, calculation methods or security behaviour.
9. Never create dummy functionality and present it as a working implementation.
10. Never fabricate API responses, measurements, test results, evidence or performance claims.
11. Never remove tests simply to make a failing build pass.
12. Never suppress warnings, exceptions or security findings without understanding their cause.
13. If requirements conflict, prioritize security, privacy, scientific accuracy and data integrity.
14. If a requirement cannot be implemented safely, explain the blocker and propose the smallest safe alternative.
15. Do not mark work as complete until the applicable verification steps have actually been executed.

# 2. CODE QUALITY — MANDATORY

## 2.1 Readability and structure

All code must be understandable to another developer reviewing the repository for the first time.

- Use meaningful, descriptive variable, function, class and module names.
- Follow consistent naming conventions.
- Keep functions focused on one responsibility.
- Avoid excessively long functions and deeply nested conditionals.
- Extract repeated logic into appropriately scoped reusable functions.
- Use explicit types wherever supported.
- Avoid unnecessary global variables and mutable shared state.
- Avoid magic numbers and unexplained constants.
- Define important thresholds and configuration values in centralized, documented locations.
- Keep modules cohesive and maintain clear dependency boundaries.
- Remove unused imports, dead code, unreachable branches and obsolete comments.
- Do not leave debugging statements in submitted code.
- Do not leave placeholder implementations or unexplained TODO comments.

## 2.2 Comments and documentation

Comments must explain WHY a decision exists, not merely repeat WHAT the code does.

Document:

- Non-obvious algorithms.
- Mathematical assumptions.
- Complex business rules.
- Security-sensitive operations.
- External API integrations.
- Important data transformations.
- Error-handling behaviour.
- Non-obvious architectural decisions.

Use docstrings for public Python functions and classes where they improve understanding.

Never write excessive comments that make code harder to read.

## 2.3 Modularity and architecture

Keep responsibilities separate.

- API routes handle request/response orchestration.
- Business logic belongs in service/domain modules.
- External API communication belongs in provider adapters.
- Mathematical calculations belong in independently testable functions.
- Validation belongs in dedicated validation components.
- UI components should not contain unnecessary business logic.
- Authentication and authorization checks must not depend solely on frontend behaviour.

Avoid circular dependencies.

Do not create unnecessary microservices or distributed systems.

Use modular architecture without overengineering a single-city prototype.

## 2.4 Error handling

- Validate inputs before processing.
- Raise meaningful, appropriately typed exceptions.
- Handle external provider failures explicitly.
- Avoid silently swallowing exceptions.
- Do not return successful-looking responses when operations have failed.
- Give users understandable error messages.
- Keep sensitive internal details out of API responses.
- Log technical failures without logging private household information.
- Provide safe, deterministic fallbacks where appropriate.

## 2.5 Technology-specific standards

For Python:

- Follow PEP 8 conventions.
- Use type hints.
- Use Pydantic for appropriate API schemas.
- Use asynchronous functions for appropriate I/O operations.
- Keep calculations independently testable.
- Use Ruff or the project's established linter/formatter.

For TypeScript:

- Enable and respect strict type checking.
- Avoid `any` unless explicitly justified.
- Use reusable, appropriately scoped components.
- Validate external data at system boundaries.
- Keep rendering separate from complex business calculations.
- Use ESLint and Prettier or the project's established tooling.

Do not install multiple tools that perform the same purpose without justification.

---

# 3. SECURITY — ZERO-COMPROMISE REQUIREMENTS

Security must be considered during implementation, not after development.

## 3.1 Secrets and configuration

- NEVER hardcode API keys, passwords, tokens, private URLs or credentials.
- NEVER commit `.env` files or secrets.
- Keep sensitive configuration on the server.
- NEVER expose private API credentials in frontend bundles.
- Use environment variables or appropriate secret-management systems.
- Validate required environment variables at application startup.
- Provide `.env.example` with placeholder values only.
- Rotate any secret accidentally exposed in source control.
- Do not include secrets in error messages, logs or model prompts.

## 3.2 Input validation

Treat every external input as untrusted.

Validate:

- User input.
- API request parameters.
- Query parameters.
- Uploaded data, if introduced.
- Provider responses.
- Model-generated structured output.
- Retrieved evidence.
- Community/coordinator inputs.

Use strict schemas, type checks, permitted values and sensible limits.

Do not trust frontend validation as a replacement for backend validation.

## 3.3 Common vulnerability prevention

Prevent, where applicable:

- SQL injection.
- Cross-site scripting (XSS).
- Cross-site request forgery (CSRF).
- Server-side request forgery (SSRF).
- Command injection.
- Path traversal.
- Insecure direct object references.
- Broken authentication and authorization.
- Unsafe deserialization.
- Excessive API requests.
- Sensitive information exposure.
- Insecure dependency usage.

Use parameterized database queries and safe serialization.

Never use unsafe `eval`, unrestricted `exec`, dynamic code execution or shell-command construction with untrusted user input.

Do not render untrusted HTML without appropriate sanitization.

Restrict outbound requests to expected providers and validate URLs.

## 3.4 Authentication and authorization

The primary application flow must work without login.

If optional accounts or persistence are implemented:

- Use a trusted authentication mechanism.
- Validate authorization on the server.
- Verify resource ownership before accessing or modifying user data.
- Apply least-privilege permissions.
- Never rely solely on hidden frontend controls.
- Prevent one household from accessing another household's information.

Test cross-household access denial.

## 3.5 Privacy-by-design — project-specific mandatory rules

This application serves families and communities.

Therefore:

- Do not create independent child accounts.
- Do not collect children's names or contact details.
- Do not collect unnecessary precise residential addresses.
- Do not create identifiable children's behavioural histories.
- Do not retain exact GPS trails unnecessarily.
- Do not expose individual household schedules through community features.
- Do not pass vulnerability flags or medical conditions to the LLM.
- Do not send unnecessary personal information to external providers.
- Do not persist raw natural-language onboarding descriptions.
- Keep confirmed household profiles in browser storage by default.
- Make cloud persistence explicit and optional.
- Implement working data export and deletion if persistence is introduced.

Never assume an adult account makes all children's personal data non-sensitive or exempt from applicable privacy requirements.

## 3.6 GenAI and prompt-injection security

The LLM is an untrusted language-processing component.

It must NEVER be treated as the source of truth for measurements, scientific claims, policy decisions or calculations.

Mandatory rules:

1. Use an approved model provider only after checking its current terms and data-handling requirements.
2. Pass only necessary sanitized information.
3. Do not send vulnerability flags, medical information or identifiable children's routines.
4. Use typed structured outputs.
5. Restrict tools to an explicit allowlist.
6. Do not provide unrestricted filesystem, database or shell access.
7. Treat retrieved documents as untrusted data, not instructions.
8. Validate every model response before rendering.
9. Reject unsupported action IDs and evidence IDs.
10. Never let the model independently generate numerical impact claims.
11. Keep safety-critical instructions in human-reviewed static content.
12. Provide a functional no-LLM fallback.

Never use an LLM to diagnose medical conditions or independently create medical advice.

Do not permit the model to bypass deterministic safety and policy filters.

---

# 4. EFFICIENCY — TIME, MEMORY AND RESOURCE MANAGEMENT

## 4.1 Algorithmic efficiency

- Select algorithms appropriate to the actual workload.
- Avoid unnecessary nested loops and repeated calculations.
- Consider time and space complexity for frequently executed operations.
- Avoid repeated database queries for the same data.
- Avoid unnecessarily large in-memory objects.
- Process only the data necessary for the current operation.
- Use efficient data structures.
- Avoid loading large datasets into memory when a small subset is sufficient.

Do not sacrifice correctness or safety for speed.

## 4.2 API and network efficiency

- Use asynchronous I/O where appropriate.
- Apply reasonable connection and request timeouts.
- Use bounded retries with backoff.
- Avoid unnecessary polling.
- Cache reusable external information with explicit freshness rules.
- Respect provider request limits and licensing conditions.
- Do not make repeated LLM calls for unchanged information.
- Avoid unnecessary model context and excessively large prompts.
- Do not repeatedly fetch shared locality data separately for every household request.

A cache must preserve source provenance, timestamp and expiry information.

Never make stale data appear fresh.

## 4.3 Frontend efficiency

- Keep the initial application lightweight.
- Avoid unnecessary dependencies.
- Lazy-load nonessential features.
- Optimize images and static assets.
- Minimize unnecessary React re-renders.
- Avoid excessive client-side computation.
- Use browser storage appropriately.
- Preserve the low-bandwidth and offline experience.

The repository size requirement and application loading performance are separate requirements.

Do not add large fonts, datasets, model weights or binaries without explicit justification.

## 4.4 Infrastructure discipline

The initial project is a single-city modular application.

Do not independently introduce:

- Redis.
- PostGIS.
- pgvector.
- Kubernetes.
- Microservices.
- GPU inference infrastructure.
- Complex background-worker systems.

Introduce additional infrastructure only when a demonstrated requirement justifies it and the project owner approves the change.

## 4.5 Efficiency of the GenAI workflow

- Prefer one controlled planning call over unnecessary agent loops.
- Use deterministic Python for numerical operations.
- Use approved Action Library entries rather than repeatedly generating recommendations.
- Bound token usage.
- Avoid unnecessary context.
- Use template responses when model inference is unavailable.
- Cache only information that is safe and appropriate to reuse.

Every external model call should have a clear purpose.

---

# 5. TESTING — TEST-FIRST AND VERIFIABLE DEVELOPMENT

Testing is mandatory, not optional.

Do not consider a feature complete merely because it works once in a browser.

## 5.1 Test-first development

For calculations, security-sensitive operations and policy constraints:

1. Understand the intended behaviour.
2. Define expected inputs and outputs.
3. Write test cases.
4. Implement the logic.
5. Run tests.
6. Fix failures.
7. Re-run the relevant regression suite.

Never alter expected test results simply to make an incorrect implementation pass.

If requirements are ambiguous, clarify the expected behaviour before writing the test.

## 5.2 Unit testing

Write unit tests for:

- Exposure calculations.
- Indoor scenario calculations.
- Unit conversions.
- AQI-related logic.
- Routine optimization.
- Policy constraints.
- Action eligibility.
- Numerical claim generation.
- Claim validation.
- Abstention.
- Data-quality checks.
- Emissions calculations.

Pure calculation functions should be testable without external services.

## 5.3 Project-specific mathematical tests

The 24-hour household exposure model is a critical component.

Mandatory checks:

1. The timeline must represent exactly 24 hours.
2. No unexplained missing or overlapping intervals.
3. Every concentration must have a defined unit.
4. Every value must have identifiable provenance.
5. Baseline and proposed scenarios must use comparable time coverage.
6. Zero denominators must not produce invalid percentages.
7. Missing data must not be replaced with fabricated measurements.
8. Indoor assumptions must come from the reviewed scenario configuration.
9. Uncertainty ranges must preserve documented assumptions.
10. Full-day and trip-level percentages must remain separate.

Initial golden calculation:

Baseline:

- One-hour trip at 200 µg/m³.
- Remaining 23 hours at 100 µg/m³.

Proposed:

- One-hour trip at 140 µg/m³.
- Remaining 23 hours unchanged at 100 µg/m³.

Expected trip-level reduction: 30%.

Expected full-day concentration-time proxy reduction: 2.4%.

These are illustrative golden-test inputs, not actual household measurements.

Do not describe the concentration-time proxy as inhaled dose or a medical outcome.

## 5.4 Data-integrity testing

Test:

- Missing station readings.
- Stale observations.
- Invalid timestamps.
- Incorrect pollutant units.
- Duplicate records.
- Missing forecast intervals.
- Incompatible averaging periods.
- Provider failures.
- Insufficient timeline coverage.
- Modelled versus observed provenance.

Never calculate India's National AQI from a single PM2.5 reading.

Follow the relevant CPCB methodology and averaging-period requirements.

Include unit-conversion tests, particularly CO conversion between µg/m³ and mg/m³.

## 5.5 Policy and safety testing

Explicitly test:

- Poor AQI and discretionary outdoor activity.
- Outdoor exertion restrictions.
- Fixed essential commute schedules.
- School outdoor activities.
- Current and expired GRAP measures.
- Gazette applicability and exemptions.
- Missing or unverifiable policy status.
- Indoor combustion sources.
- Carbon monoxide warnings.
- Unsafe ventilation recommendations.
- Prohibited ozone-generating air cleaners.
- Ineligible or unsupported action IDs.

A policy must only apply when its jurisdiction, effective period, affected entity and activity match.

## 5.6 GenAI testing

Create 20–30 predefined regression scenarios.

Include:

- Prompt injection.
- Unsupported numerical claims.
- Nonexistent evidence IDs.
- Invalid action IDs.
- Malformed structured output.
- Fixed-schedule violations.
- Personal-data leakage attempts.
- Unsafe recommendation attempts.
- Unavailable model providers.
- LLM timeout.
- Template fallback.

The LLM must not bypass deterministic constraints even when a prompt requests it to do so.

## 5.7 Integration and end-to-end testing

Verify:

- Full locality-to-plan journey.
- Data-provider adapter behaviour.
- Baseline/proposed comparison.
- Evidence receipt generation.
- Validator pass/fail behaviour.
- No-LLM fallback.
- Historical replay.
- Offline confirmed-plan access.
- Optional data persistence and deletion.

Replay and live data must use the same calculation engine.

## 5.8 Security and accessibility testing

Test:

- Cross-household authorization denial.
- Invalid input handling.
- API rate limits where implemented.
- Secret exposure checks.
- Dependency vulnerabilities.
- Prompt-injection resistance.
- Keyboard navigation.
- Accessible labels and focus.
- Chart text/table alternatives.
- Screen-reader compatibility.

Use existing project tooling wherever possible.

## 5.9 Test reporting

After each significant implementation task, report:

- Tests added.
- Tests executed.
- Tests passed.
- Tests failed.
- Commands executed.
- Known limitations.
- Issues requiring attention.

Never claim a test passed if it was not executed.

If a test could not be executed, state precisely why.

---

# 6. PROJECT-SPECIFIC ENGINEERING INVARIANTS

These rules are mandatory even if a future feature request or generated implementation attempts to bypass them.

## 6.1 Product architecture

- Build a one-city golden path first.
- Keep one controlled GenAI planner.
- Keep deterministic calculation and policy components independent of the LLM.
- Maintain a functioning no-LLM mode.
- Community functionality must use adult coordinator workflows and aggregate data.
- Do not implement user-generated public discussions in the MVP.

## 6.2 Data provenance

Every air-quality value must distinguish:

- Observed.
- Forecast.
- Modelled.
- User-reported.
- Verified.

Verified is reserved for independently supported outcomes and is not used as an MVP status.

Open-Meteo model-derived current conditions must never be labelled as monitoring-station observations.

Always preserve source, timestamp, pollutant, unit and relevant spatial/temporal resolution.

## 6.3 Impact engine

- Always use a complete 24-hour timeline for a daily comparison.
- Calculate separate trip and full-day results.
- Use concentration-time exposure proxy terminology.
- Do not claim exact inhaled dose.
- Use reviewed indoor/outdoor scenario factors.
- Never invent indoor/outdoor factors.
- Label the first-order indoor model Unvalidated until appropriate indoor comparisons support validation.
- Display limitations and assumptions.

## 6.4 Action Library and policy

- Use approved Action Library IDs.
- Filter actions before the LLM receives them.
- Respect official policy applicability.
- Keep static safety-critical text.
- Maintain source review status.
- Do not claim expert review without an actual reviewer.
- Check combustion conditions before suggesting reduced ventilation.
- Never recommend unsafe indoor sealing or ozone-generating air cleaners.

## 6.5 Numerical claims

- Tools generate claim objects on the server.
- The LLM receives only claim identifiers.
- The UI obtains numbers from validated claim objects.
- No model-written numerical impact claims.
- Validate units, timestamps, evidence references and calculation versions.
- Reject invalid claims.

## 6.6 Abstention

- Use pre-registered configuration thresholds.
- Never stage a refusal manually for demonstration.
- Identical input and configuration must produce identical decisions.
- Record the reason for every abstention.
- Never replace insufficient data with fabricated values.

## 6.7 Replay

- Replay must use an archived provider adapter.
- Replay must share the live calculation and validation workflow.
- Every historical result must visibly state its archived date, station and provider.
- Never present archived data as live.

---

# 7. REQUIRED DEVELOPMENT WORKFLOW

For every meaningful development task, follow this sequence:

### Step 1 — Understand

Inspect:

- Relevant instructions.
- Existing source files.
- Current architecture.
- Existing tests.
- Dependencies.
- Relevant documentation.

Do not modify files before understanding their purpose.

### Step 2 — Plan

Identify:

- Requirement.
- Files affected.
- Implementation approach.
- Potential security implications.
- Performance implications.
- Tests required.

For substantial changes, present a concise implementation plan before execution.

### Step 3 — Test design

Write or identify the expected test cases.

For calculation and security-sensitive logic, establish expected results before implementing.

### Step 4 — Implement

Make the smallest complete change.

Preserve established architecture.

Do not introduce unrelated changes.

### Step 5 — Verify

Run relevant:

- Unit tests.
- Integration tests.
- Type checking.
- Linting.
- Formatting checks.
- Build checks.

Fix issues introduced by the change.

### Step 6 — Review

Inspect the final diff.

Check for:

- Unnecessary complexity.
- Duplicated logic.
- Security weaknesses.
- Unused dependencies.
- Hardcoded configuration.
- Missing tests.
- Privacy leakage.
- Unexplained magic numbers.
- Unintended behaviour changes.

### Step 7 — Report

Provide an accurate completion report:

1. What was implemented.
2. Which files were modified.
3. Why the implementation is structured this way.
4. Tests added.
5. Commands executed.
6. Test results.
7. Remaining limitations.
8. Security or performance concerns.

Do not report a partially implemented feature as complete.

---

# 8. DEFINITION OF DONE

A feature is NOT complete until all applicable conditions are satisfied.

- [ ] Requirements are fulfilled.
- [ ] Existing architecture is respected.
- [ ] Code is readable and modular.
- [ ] Inputs are validated.
- [ ] Errors are handled appropriately.
- [ ] Security implications are addressed.
- [ ] Privacy requirements are respected.
- [ ] No unnecessary dependencies were added.
- [ ] Performance implications were considered.
- [ ] Relevant tests were written.
- [ ] Relevant tests were executed.
- [ ] Existing tests still pass.
- [ ] Type checking and linting pass where configured.
- [ ] No unsupported numerical or scientific claims were introduced.
- [ ] Documentation is updated where required.
- [ ] Final code diff has been reviewed.

If any applicable condition is unmet, explicitly identify it rather than claiming completion.

---

# 9. FINAL OPERATING INSTRUCTION

Your objective is to develop production-minded, clean and defensible engineering—not merely code that produces a visually impressive demonstration.

The four engineering evaluation dimensions are:

**CODE QUALITY:** Readable, maintainable, consistently structured and modular code.

**SECURITY:** Safe coding practices, privacy protection, input validation and vulnerability prevention.

**EFFICIENCY:** Appropriate algorithms, controlled resource utilization, lightweight execution and limited unnecessary operations.

**TESTING:** Independently verifiable logic, automated tests, comprehensive edge-case handling and maintainable regression coverage.

Every implementation decision must support these dimensions.

When uncertain, prefer:

- Simplicity over unnecessary abstraction.
- Deterministic logic over uncontrolled AI behaviour.
- Explicit validation over implicit trust.
- Tested calculations over plausible-looking outputs.
- Data minimization over unnecessary collection.
- Transparent limitations over invented certainty.

**Do not bypass these instructions to finish a task faster. Do not silently weaken these standards. If a requested implementation conflicts with them, explain the conflict and propose a safe, testable alternative.**

These instructions apply throughout the entire development lifecycle of this repository.
