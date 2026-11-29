# Backend API orchestration

The API is mounted under `/api/v1`; golden-path requests require and responses include `schema_version: "1.0"`. Route handlers only validate transport contracts and delegate to services. Confirmed household profiles are processed in memory and are not stored server-side.

## Endpoints

| Method and path | Purpose | Failure behavior |
| --- | --- | --- |
| `GET /localities` | Coarse locality and mapped station context | Unknown/unsupported records are not synthesized |
| `GET /localities/{locality_id}` | One locality and station mapping | `404 LOCALITY_NOT_FOUND` |
| `GET /air-quality/{locality_id}/observation` | Normalized current context with provider provenance | `503 OBSERVATION_UNAVAILABLE` with typed provider reason |
| `GET /action-library/indoor` | Source-checked indoor Action Library entries with resolved source metadata | Invalid/missing evidence rows are withheld; registry failure returns `503 ACTION_LIBRARY_UNAVAILABLE` |
| `GET /air-quality/{locality_id}/forecast?hours=24` | Forecast product, source, model-grid and hourly resolution | `503 FORECAST_UNAVAILABLE`; hours are bounded to 1–48 |
| `POST /profiles/validate` | Validate locality, timezone and the domain schema's complete 1,440-minute timeline | `404` or `422`; no profile persistence |
| `POST /plans` | Provider-backed plan request from adult-confirmed profile and move options | Baseline plus validated plan or deterministic schedule abstention; 6 requests per minute per client address, process-local |
| `GET /claims/{claim_id}` | Read a backend-minted validated non-fixture claim in a schema-versioned envelope | Unknown, fixture and evicted IDs return `404` |
| `GET /receipts/{receipt_id}` | Read a receipt registered after independent plan validation | Unknown, unvalidated and evicted IDs return `404` |
| `GET /planner/status`, `POST /planner/routine` | Versioned template-only planner status and non-persisted routine parsing | External model is disabled |

The indoor Action Library route is read-only guidance, not an indoor-scenario calculation service. It includes registry triggers, preconditions, exclusions, safety flags, and source references; `current_applicability` is always `not_assessed`. No indoor PM2.5 or exposure estimate is returned. Coordinator aggregate and indoor scenario endpoints are not exposed because neither service is implemented with verified inputs.

The observation envelope includes a `shareability` gate. Only live, non-fixture Open-Meteo current data with PM2.5, a valid quality state, and the reviewed `src_open_meteo_data_license` source row is eligible. This field describes source-term eligibility; the API does not share anything. Sharing requires an explicit adult action in the UI and includes only coarse locality and air context with required attribution. Archived fixtures, unknown sources, stale/degraded data, and missing PM2.5 are not shareable.

Action completion reports are not written to the backend. The frontend holds temporary adult self-reports in memory and labels them `User-reported`; they are not independently validated EvidenceReceipt records and are not proof of a pollution or health effect.

## Plan orchestration and current result

`POST /plans` rejects an unknown locality, a mismatched optional station ID, unsupported timezone, or a profile that fails the typed full-day domain schema before provider retrieval. Extra fields in the profile/timeline hierarchy are rejected. It requests the verified hourly forecast through `AirQualityService`; it does not accept client-supplied observations, forecast values, National AQI, optimizer output, claims, or receipts. Provider exception messages are suppressed at the API boundary.

Every golden-path success response, including claim and receipt lookups, carries `schema_version: "1.0"`. Claim lookup returns `{ "schema_version": "1.0", "claim": ... }`; the frontend checks the envelope before validating the claim fields. FastAPI's generated OpenAPI document is covered by a contract test for the required route and schema names.

Request schemas require the version field instead of silently defaulting it. The plan response schema rejects `validated` status without validated non-fixture claims and receipts, rejects claim/receipt payloads on non-validated outcomes, and requires an abstention record for `abstained` or `unavailable` outcomes.

Plan responses now include the additive `schedule` object (`schedule_schema_version: "1.0"`). It preserves the confirmed `baseline`, and returns `proposed: null` with `status: "not_generated"`, `feasibility_status: "not_evaluated"`, and `validation_status: "not_attempted"` whenever optimizer inputs are not supported. A non-null proposal is schema-accepted only with feasible and validated statuses, a consistent complete activity diff, per-activity reasons, unchanged fixed commitments, constraint references, and linked `data_provenance`. The overall `status: "validated"` response additionally requires that proposal, validated non-fixture numerical claims, and validated receipts. The endpoint currently cannot emit that successful state because the production planning-data builder is blocked by missing reviewed indoor factors, National AQI/policy inputs, and environment-specific uncertainty profiles.

The route passes explicit forecast freshness, provenance, quality, indoor evidence, AQI need, coverage, and policy state into the existing deterministic abstention service. The version 2.0.0 indoor scenario registry is `unavailable`, so Open-Meteo outdoor grid values cannot support household indoor intervals. A complete CPCB National AQI input is also unavailable for outdoor-exertion policy gates. The route therefore returns `abstained` or `unavailable` with typed reason codes, a preserved baseline, and no numerical claims or receipts. It does not call the optimizer or mint claims without a complete supported planning input. No fixture is returned as live; fixture context carries `is_fixture: true`. The schedule field is an explicit fail-closed contract, not evidence that optimizer-backed alternatives are available.

The no-model response path is the only enabled path. `external_model_used` is always false. Plan plumbing may call the existing optimizer, claim issuer, and independent validator only after a planning-data builder can prove compatible concentrations for every scheduled environment and hour, suitable uncertainty support, verified policy/AQI requirements, source identity, and validated adult-confirmed move options. The current frontend sends an empty move-option list. The claim and receipt registries are bounded and process-local; restart or eviction makes IDs unavailable.

The current TypeScript `isPlanResponse` validator accepts the additive schedule field by ignoring unknown response properties, so existing clients remain compatible. It does not parse or render `schedule`; frontend rendering should be added only when the backend can return validated proposals.

## Limits, errors, and OpenAPI

FastAPI publishes the versioned Pydantic contracts through `/openapi.json` and `/docs` outside production. Request validation is strict for the profile/timeline hierarchy. The plan endpoint has a bounded in-process limiter (6/minute/client, 2,048 tracked keys); this protects a single-process deployment from accidental provider-call bursts and is not a distributed abuse-control boundary. No request body or household schedule is logged. Unexpected errors return a generic 500 and log only method, path, and error type.

The API tests use a controlled provider test double marked fixture-only; they do not make live provider probes. HTTPX ASGI requests currently hang in this Windows test environment (including the previously recorded TestClient/ASGI harness issue), so HTTP-level tests are present but cannot be reported as executed successfully until that harness issue is resolved. Domain/service tests remain independently executable.
