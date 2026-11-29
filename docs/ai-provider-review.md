# AI Provider Eligibility Review

**Review date:** 2026-11-24  
**Product context:** Adult-managed family routine planner. The application may be used by or accessed by people under 18; routine data can reveal children’s daily schedules. The planner is environmental decision support and must not diagnose, provide medical advice, or decide vulnerability.  
**Decision:** No external runtime provider/model is approved. Runtime provider and model are both `none`; external calls are disabled in code. This is a deployment go/no-go, not a claim that any provider is generally ineligible for every use.

## Providers reviewed

| Provider / model reviewed | Official terms and version checked | Data handling and region findings | Decision |
|---|---|---|---|
| Google Gemini API / no model selected | Gemini API Additional Terms effective 2026-03-23; checked 2026-11-24. [Current terms](https://ai.google.dev/gemini-api/terms) | The API terms prohibit use in an API client directed to or likely to be accessed by under-18s, and prohibit clinical practice/medical advice. For unpaid service, prompts/responses can be used to improve products and human reviewers may process them; terms say not to submit personal information. Paid service excludes prompts/responses from product improvement but logs them for a limited period for safety and permits transient/cached storage in countries where Google or its agents operate. [Paid/unpaid data terms](https://aistudio.google.com/docs/terms) | **Rejected for this family-facing product** under the current API client restriction. No model, key, endpoint, or data is configured. |
| OpenAI API / no model selected | OpenAI Services Agreement effective 2026-01-01; Service Terms updated 2026-09-29; Usage Policies effective 2026-11-20; API under-18 guidance, data controls, supported-country and residency documentation checked 2026-11-24. API contract/model has not been selected or accepted for a deployment organization. [Services Agreement](https://openai.com/policies/services-agreement/), [Service Terms](https://openai.com/policies/service-terms/revisions/2026-09-29/), [Under-18 guidance](https://developers.openai.com/api/docs/guides/safety-checks/under-18-api-guidance), [data controls](https://developers.openai.com/api/docs/guides/your-data), [Usage Policies](https://openai.com/policies/usage-policies/), [supported countries](https://developers.openai.com/api/docs/supported-countries), [data residency](https://developers.openai.com/api/docs/guides/data-residency) | API data is not used for training by default. Abuse-monitoring logs can retain prompts/responses for up to 30 days by default; Zero Data Retention/Modified Abuse Monitoring requires provider approval and account configuration. The API supports India, but data-residency processing is model/endpoint/project-specific and requires an eligible organization/project; the current residency matrix lists `gpt-6-luna` for India regional processing, but no model or project is selected here. Under-18 guidance requires additional safety/privacy safeguards and requires ZDR before processing personal data of children under 13 or the applicable age of digital consent. The current Usage Policies disallow tailored advice requiring a license without appropriate licensed-professional involvement; whether this product’s environmental recommendations fall within that category has not been formally determined. | **Not approved; review incomplete.** No exact model is selected, no provider agreement or data-processing configuration is recorded for this project’s organization, no ZDR/MAM approval is established, and the required minor-safety/legal applicability review is not complete. |

## Required configuration before reconsideration

An owner must identify a provider and exact model/version, accept the applicable API agreement for the deployment organization, confirm supported region and endpoint processing for that exact model, record retention/training settings and provider approvals, and obtain a documented privacy/legal review for the family-facing/minor-access and environmental-health use. Product safeguards must also be implemented and verified, including age-appropriate content controls, user disclosure, escalation/reporting where required, and no child-identifiable routine, vulnerability, diagnosis, name, address, or contact detail sent to a model.

No runtime credential is read or accepted for LLM use in this phase. `ENABLE_EXTERNAL_LLM` or a provider name in an environment file cannot override the code-level eligibility lock. No provider adapter or live model call was implemented. Review terms again before any later approval because they can change.

## Safe interim implementation

- `DisabledModelGateway` returns an explicit unavailable error and performs no I/O.
- `PlannerService` runs deterministic backend optimization/claim issuance first and uses Prompt 09 validation before rendering. The external branch also remains code-locked even if a caller constructs an approved-looking runtime setting.
- The routine endpoint recognizes only a small grammar of generic activity labels and times. It discards unmatched text, does not log or persist the raw description, and requires adult confirmation. It is not general free-form interpretation and does not produce a complete 24-hour profile.
- The frontend's routine form keeps input only in component memory and clears it after a successful parse. The no-model template and validated claim endpoint remain independent of any API key.
- Recorded gateway outputs are test-only fixtures. They are not live model output and do not enable a provider.

## Actual checks

Official pages above were reviewed live on 2026-11-24. No provider API call, account-level data-control check, model probe, or transmission of household information was performed. Approval remains **NO-GO** for external model calls.
