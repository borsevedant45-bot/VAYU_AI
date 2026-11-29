# Environmental Data Canonical Contracts — Prompt 11D.2

**Project:** Counterfactual Clean-Air Planner (VAYU)  
**Date:** 2026-11-27 (IST)  
**Phase:** 11D.2 — Architecture and Readiness Decisions  
**Status:** PROPOSED — NOT IMPLEMENTED  
**Scope:** Logical contracts only. No production schema, adapter, registry, configuration, dependency or test was changed by this document.

These contracts define the target canonical model. Current code uses provider-specific `NormalizedObservation` and `NormalizedForecast` schemas. Until DEC-045 is approved and implemented, the current schemas remain authoritative.

**Status vocabulary used in this document:** `PASS`, `CONDITIONAL`, `BLOCKED`, `UNAVAILABLE`, `UNKNOWN`, `PROPOSED`. The 11D.1 classification `EXPLORATORY_ONLY` is retained only as a capability classification, not as a 11D.2 readiness status.

---

## 1. EnvironmentalSource

**Purpose:** Describes a provider, product, endpoint family or dataset. It is not a measurement.

```json
{
  "source_id": "src_open_meteo_aq_v1",
  "provider": "Open-Meteo",
  "product": "Air Quality API / CAMS Global",
  "source_type": "forecast_model",
  "dataset_identifier": "cams_global",
  "dataset_version": null,
  "endpoint_family": "https://air-quality-api.open-meteo.com/v1/air-quality",
  "licence_ref": "lic_open_meteo_data_cc_by_4",
  "service_terms_ref": "lic_open_meteo_api_non_commercial",
  "attribution_requirements": [
    "CC BY 4.0 attribution",
    "Licence link: https://open-meteo.com/en/license",
    "Notice of modifications"
  ],
  "permitted_use_status": "conditional",
  "geographic_coverage": "Global",
  "pollutant_coverage": ["PM2.5", "PM10", "CO", "NO2", "O3", "SO2"],
  "known_resolution_km": 45,
  "known_temporal_cadence": {
    "reported_native": "3-hourly documentation claim, interpolated to hourly output",
    "api_output_cadence": "hourly",
    "cadence_certainty": "unresolved",
    "evidence_ref": "docs/data-readiness/source-and-licence-register.md; provider-probe-results.json"
  },
  "verification_date": "2026-11-26",
  "reviewer": "Data Integration Engineer",
  "review_status": "source_checked",
  "registry_status": "registered",
  "notes": "Current conditions are model-derived, not station observations. Five Delhi localities returned two unique PM2.5 series."
}
```

### 1.1 Field Table

| Field | Type | Required | Nullable | Allowed Values | Units/Format | Source | Availability |
|-------|------|----------|----------|----------------|--------------|--------|--------------|
| `source_id` | string | Yes | No | `^src_[a-z0-9_]+$` | — | Registry / fixture metadata | Current |
| `provider` | string | Yes | No | — | — | Provider | Current |
| `product` | string | Yes | No | — | — | Provider | Current |
| `source_type` | string | Yes | No | `monitoring_network`, `forecast_model`, `official_policy`, `research_source`, `archive_fixture`, `static_reference` | — | Classification | Current |
| `dataset_identifier` | string | No | Yes | — | — | Provider | Partial |
| `dataset_version` | string | No | Yes | — | — | Provider | Unknown |
| `endpoint_family` | string | No | Yes | URL pattern | — | Provider | Current |
| `licence_ref` | string | No | Yes | `^lic_[a-z0-9_]+$` | — | Licence register | Partial |
| `service_terms_ref` | string | No | Yes | `^lic_[a-z0-9_]+$` | — | Licence register | Partial |
| `attribution_requirements` | string[] | Yes | No | — | — | Licence | Partial |
| `permitted_use_status` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` | — | Licence analysis | Current |
| `geographic_coverage` | string | Yes | No | — | — | Provider | Current |
| `pollutant_coverage` | string[] | Yes | No | `PollutantType` values | — | Provider | Current |
| `known_resolution_km` | number | No | Yes | `>0` | km | Provider | Current |
| `known_temporal_cadence` | object | Yes | No | See §1.2 | — | Provider | Partial |
| `verification_date` | string | Yes | No | ISO 8601 date | `YYYY-MM-DD` | Registry | Current |
| `reviewer` | string | Yes | No | Role or named reviewer | — | Registry | Current |
| `review_status` | string | Yes | No | `unreviewed`, `source_checked`, `expert_reviewed` | — | Registry | Current |
| `registry_status` | string | Yes | No | `registered`, `fixture_local`, `not_registered` | — | Registry | Current |
| `notes` | string | No | Yes | — | — | Reviewer | Current |

### 1.2 `known_temporal_cadence` Object

| Sub-field | Type | Required | Nullable | Allowed Values | Description |
|-----------|------|----------|----------|----------------|-------------|
| `reported_native` | string | Yes | No | — | Provider documentation claim, quoted without endorsement |
| `api_output_cadence` | string | Yes | No | — | Observed API output interval |
| `cadence_certainty` | string | Yes | No | `verified`, `unresolved`, `conflicted`, `unknown` | Whether native cadence is independently established |
| `evidence_ref` | string | No | Yes | — | Evidence location |

**Rule:** `api_output_cadence = "hourly"` must not be treated as proof that the native model cadence is hourly. For Open-Meteo, `cadence_certainty` remains `unresolved`.

---

## 2. EnvironmentalMeasurement

**Purpose:** One pollutant value for one defined valid-time interval. It is not a plan, a series or an AQI result.

```json
{
  "record_id": "meas_om_20261126_0730_pm25_loc_central",
  "pollutant": "PM2.5",
  "value": 163.0,
  "canonical_unit": "µg/m³",
  "original_provider_value": 163.0,
  "original_provider_unit": "µg/m³",
  "averaging_period": "1h",
  "interval_duration_minutes": 60,
  "interval_convention": "start_labeled",
  "interval_start": "2026-11-26T07:30:00+05:30",
  "interval_end": "2026-11-26T08:30:00+05:30",
  "original_provider_timestamp": "2026-11-26T07:30",
  "normalized_timestamp_utc": "2026-11-26T02:00:00Z",
  "local_timezone": "Asia/Kolkata",
  "value_classification": "model_derived_current",
  "record_context": "live",
  "is_live": true,
  "source_id": "src_open_meteo_aq_v1",
  "provider_record_ref": "open-meteo:current:pm2_5:2026-11-26T07:30",
  "spatial_ref_id": "spat_om_grid_28.599998_77.20001",
  "quality_assessment_id": "dq_om_20261126_0730_pm25_loc_central",
  "retrieval_timestamp_utc": "2026-11-26T02:18:10Z",
  "transformation_lineage": [
    {
      "step": "timestamp_normalization",
      "description": "Added +05:30 offset to provider local wall time and derived the UTC instant",
      "approved_by": "DEC-045 (proposed)",
      "timestamp_utc": "2026-11-26T02:18:10Z"
    },
    {
      "step": "unit_validation",
      "description": "Validated provider unit µg/m³; no conversion applied",
      "approved_by": "DEC-045 (proposed)",
      "timestamp_utc": "2026-11-26T02:18:10Z"
    }
  ],
  "validity_status": "valid",
  "provenance": {
    "provenance_id": "prov_om_20261126_0730_pm25_loc_central",
    "measurement_origin": "model_derived_current",
    "temporal_context": "current",
    "quality": {
      "raw_provider_label": "model-derived current conditions",
      "normalized_assessment": "schema and units valid; modelled current; cadence unresolved"
    },
    "verification": {
      "status": "source_checked",
      "reviewer": "Data Integration Engineer",
      "reviewed_at_utc": "2026-11-26T02:18:10Z",
      "evidence_ref": "provider-probe-results.json"
    },
    "permitted_use": {
      "status": "conditional",
      "licence_ref": "lic_open_meteo_data_cc_by_4",
      "checked_at_utc": "2026-11-26T02:18:10Z"
    },
    "record_context": "live",
    "is_live": true
  }
}
```

### 2.1 Field Table

| Field | Type | Required | Nullable | Allowed Values | Units/Format | Source | Availability |
|-------|------|----------|----------|----------------|--------------|--------|--------------|
| `record_id` | string | Yes | No | `^meas_[a-z0-9_]+$` | — | Generated | Proposed |
| `pollutant` | string | Yes | No | `PollutantType` enum | — | Provider | Current |
| `value` | number | Yes | No | Finite; `0 ≤ value ≤ pollutant max` | Canonical unit | Provider | Current |
| `canonical_unit` | string | Yes | No | `µg/m³`, `mg/m³` | — | Normalizer | Current |
| `original_provider_value` | number | Yes | No | Finite | Original unit | Provider | Current |
| `original_provider_unit` | string | Yes | No | Provider unit string | — | Provider | Current |
| `averaging_period` | string | Yes | No | `instantaneous`, `1h`, `8h`, `24h`, `unknown` | — | Provider / method | Current |
| `interval_duration_minutes` | integer | Yes | No | `>0` | minutes | Provider / derived | Current |
| `interval_convention` | string | Yes | No | `start_labeled`, `end_labeled`, `unknown` | — | Provider semantics | Proposed |
| `interval_start` | string | Yes | No | ISO 8601 with offset | — | Derived | Current |
| `interval_end` | string | Yes | No | ISO 8601 with offset | — | Derived | Current |
| `original_provider_timestamp` | string | Yes | No | Raw provider string | — | Provider | Current |
| `normalized_timestamp_utc` | string | Yes | No | ISO 8601 UTC | — | Normalizer | Current |
| `local_timezone` | string | Yes | No | IANA timezone | — | Config | Current |
| `value_classification` | string | Yes | No | `observed`, `forecast`, `model_derived_current`, `user_reported`, `scenario_assumption` | — | Normalizer | Proposed |
| `record_context` | string | Yes | No | `live`, `cached`, `archived_fixture`, `replay`, `static_reference` | — | Adapter | Proposed |
| `is_live` | boolean | Yes | No | `true` only for live provider retrieval | — | Adapter | Current |
| `source_id` | string | Yes | No | `^src_[a-z0-9_]+$` | — | Registry | Current |
| `provider_record_ref` | string | No | Yes | — | — | Provider | Current |
| `spatial_ref_id` | string | Yes | No | `^spat_[a-z0-9_]+$` | — | Spatial registry | Proposed |
| `quality_assessment_id` | string | Yes | No | `^dq_[a-z0-9_]+$` | — | QA service | Proposed |
| `retrieval_timestamp_utc` | string | Yes | No | ISO 8601 UTC | — | Adapter | Current |
| `transformation_lineage` | object[] | Yes | No | Ordered steps; see §2.2 | — | Normalizer | Partial |
| `validity_status` | string | Yes | No | `valid`, `invalid`, `unknown` | — | QA gate | Proposed |
| `provenance` | object | Yes | No | `ProvenanceRecord` | — | Normalizer | Proposed |

### 2.2 `transformation_lineage` Item

| Sub-field | Type | Required | Nullable | Description |
|-----------|------|----------|----------|-------------|
| `step` | string | Yes | No | Stable transformation identifier |
| `description` | string | Yes | No | What changed and why |
| `approved_by` | string | Yes | No | Decision or policy reference |
| `timestamp_utc` | string | Yes | No | When the transformation ran |

**Rules:**

1. `validity_status` is record-level only. It must not encode per-use eligibility.
2. A valid record is not automatically eligible for display, AQI, exposure, optimization or sharing. Eligibility is expressed by `EnvironmentalProfileEligibility`.
3. `original_provider_value` and `original_provider_unit` are retained even when a conversion occurs.
4. Null means unavailable or unknown. Null must never be rendered as zero.
5. CO is stored canonically in `mg/m³`; other pollutants in `µg/m³`. A conversion records `original_provider_value`, `original_provider_unit`, and a lineage step.

---

## 3. SpatialReference

**Purpose:** Defines the spatial meaning of a measurement or series. A provider grid cell is not a locality observation and is not a monitoring station.

```json
{
  "spatial_ref_id": "spat_om_grid_28.599998_77.20001",
  "spatial_type": "grid_cell",
  "grid_cell": {
    "centroid": {"latitude": 28.599998, "longitude": 77.20001},
    "resolution_km": 45,
    "crs": "EPSG:4326",
    "grid_system": "CAMS Global",
    "resolution_status": "documented_approximate"
  },
  "monitoring_station": null,
  "locality": {
    "locality_id": "loc_delhi_central",
    "name": "Central Delhi",
    "zone": "central"
  },
  "mapping": {
    "method": "provider_grid_cell",
    "requested_locality_id": "loc_delhi_central",
    "requested_coordinates": {"latitude": 28.63, "longitude": 77.20},
    "distance_km": null,
    "mapping_confidence": "provider_grid_cell",
    "mapping_status": "grid_cell_assigned_by_provider"
  },
  "distance_uncertainty_km": null,
  "native_resolution_km": 45
}
```

### 3.1 Field Table

| Field | Type | Required | Nullable | Allowed Values | Units/Format | Source | Availability |
|-------|------|----------|----------|----------------|--------------|--------|--------------|
| `spatial_ref_id` | string | Yes | No | `^spat_[a-z0-9_]+$` | — | Generated | Proposed |
| `spatial_type` | string | Yes | No | `grid_cell`, `monitoring_station`, `locality_polygon`, `unknown` | — | Provider / registry | Current |
| `grid_cell` | object | Conditional | Yes | Required when `spatial_type=grid_cell` | — | Provider | Current |
| `monitoring_station` | object | Conditional | Yes | Required when `spatial_type=monitoring_station` | — | Registry | Current |
| `locality` | object | No | Yes | Coarse locality only | — | Registry | Current |
| `mapping` | object | Yes | No | See §3.2 | — | Mapping service | Proposed |
| `distance_uncertainty_km` | number | No | Yes | `≥0` | km | Mapping service | Unknown |
| `native_resolution_km` | number | No | Yes | `>0` | km | Provider | Current |

### 3.2 `mapping` Object

| Sub-field | Type | Required | Nullable | Allowed Values | Description |
|-----------|------|----------|----------|----------------|-------------|
| `method` | string | Yes | No | `provider_grid_cell`, `nearest_grid_cell`, `nearest_station`, `assigned_by_agency`, `interpolated`, `unknown` | How spatial context was assigned |
| `requested_locality_id` | string | No | Yes | `^loc_[a-z0-9_]+$` | Requested coarse locality |
| `requested_coordinates` | object | No | Yes | `{latitude, longitude}` | Coarse request centroid, never a household address |
| `distance_km` | number | No | Yes | `≥0` | Distance from request to mapped spatial unit |
| `mapping_confidence` | string | Yes | No | `provider_grid_cell`, `exact_station`, `nearest_station`, `adjacent_grid_cell`, `interpolated`, `unknown` | Confidence label |
| `mapping_status` | string | Yes | No | `resolved`, `grid_cell_assigned_by_provider`, `unverified`, `failed` | Mapping outcome |

**Rules:**

1. The provider-returned grid centroid must be preserved. Do not replace it with the requested locality centroid.
2. `distance_km` may be null when it was not computed. Do not fabricate zero.
3. A grid-cell record must never be labelled as a station observation or locality measurement.
4. No exact household address or GPS trail may appear in this object.

### 3.3 `monitoring_station` Object

| Sub-field | Type | Required | Nullable | Description |
|-----------|------|----------|----------|-------------|
| `station_id` | string | Yes | No | Official station identifier |
| `station_name` | string | Yes | No | Official station name |
| `coordinates` | object | Yes | No | `{latitude, longitude}` |
| `agency` | string | Yes | No | Operating agency |
| `distance_to_locality_km` | number | No | Yes | Coarse locality-centroid distance |

---

## 4. TemporalResolutionMetadata

**Purpose:** Separates provider-returned cadence from independently verified native cadence, and records whether any interpolation was applied.

```json
{
  "provider_returned_cadence_minutes": 60,
  "verified_native_cadence_minutes": null,
  "cadence_certainty": "unresolved",
  "requested_cadence_minutes": 60,
  "interval_aggregation": "none",
  "interpolation_applied_by_vayu": false,
  "interpolation_approved": false,
  "pollutant_averaging_period": "1h",
  "interval_convention": "start_labeled",
  "retrieval_time_utc": "2026-11-26T02:18:10Z",
  "valid_time_start": "2026-11-26T07:30:00+05:30",
  "valid_time_end": "2026-11-26T08:30:00+05:30",
  "forecast_issue_time_utc": null,
  "timezone_conversion": "Asia/Kolkata (+05:30) to UTC",
  "cadence_evidence_ref": "source-and-licence-register.md"
}
```

### 4.1 Field Table

| Field | Type | Required | Nullable | Allowed Values | Units/Format | Source | Availability |
|-------|------|----------|----------|----------------|--------------|--------|--------------|
| `provider_returned_cadence_minutes` | integer | Yes | No | `>0` | minutes | Provider payload | Current |
| `verified_native_cadence_minutes` | integer | No | Yes | `>0` | minutes | Independent evidence | Unknown |
| `cadence_certainty` | string | Yes | No | `verified`, `unresolved`, `conflicted`, `unknown` | — | Review | Current |
| `requested_cadence_minutes` | integer | Yes | No | `>0` | minutes | Client request | Current |
| `interval_aggregation` | string | Yes | No | `none`, `averaged`, `interpolated`, `unknown` | — | Provider / normalizer | Current |
| `interpolation_applied_by_vayu` | boolean | Yes | No | — | — | Normalizer | Current |
| `interpolation_approved` | boolean | Yes | No | — | — | Review | Proposed |
| `pollutant_averaging_period` | string | Yes | No | `instantaneous`, `1h`, `8h`, `24h`, `unknown` | — | Provider / method | Current |
| `interval_convention` | string | Yes | No | `start_labeled`, `end_labeled`, `unknown` | — | Provider semantics | Proposed |
| `retrieval_time_utc` | string | Yes | No | ISO 8601 UTC | — | Adapter | Current |
| `valid_time_start` | string | Yes | No | ISO 8601 with offset | — | Derived | Current |
| `valid_time_end` | string | Yes | No | ISO 8601 with offset | — | Derived | Current |
| `forecast_issue_time_utc` | string | No | Yes | ISO 8601 UTC | — | Provider | Unknown |
| `timezone_conversion` | string | Yes | No | — | — | Normalizer | Current |
| `cadence_evidence_ref` | string | No | Yes | — | — | Review | Current |

**Rules:**

1. `verified_native_cadence_minutes` stays null until an authoritative source is recorded. Do not copy `provider_returned_cadence_minutes` into it.
2. `interpolation_applied_by_vayu` is `false` unless VAYU itself interpolated. Provider-side interpolation is described in `interval_aggregation` and `notes`, not attributed to VAYU.
3. A series with `cadence_certainty != verified` is ineligible for validated calculation, National AQI and optimizer input.

---

## 5. EnvironmentalSeries

**Purpose:** A time series of measurements for one pollutant, one source and one spatial scope. It carries coverage, freshness, lineage and per-use eligibility.

```json
{
  "series_id": "series_om_20261125_20261127_loc_central_pm25",
  "source_id": "src_open_meteo_aq_v1",
  "pollutant": "PM2.5",
  "canonical_unit": "µg/m³",
  "record_context": "live",
  "is_live": true,
  "expected_intervals": {
    "start": "2026-11-25T00:00:00+05:30",
    "end": "2026-11-27T23:00:00+05:30",
    "interval_count": 72,
    "interval_minutes": 60
  },
  "actual_intervals": {
    "present": 72,
    "missing": 0,
    "duplicate": 0,
    "invalid": 0,
    "coverage_ratio": 1.0
  },
  "temporal_coverage": {
    "start": "2026-11-25T00:00:00+05:30",
    "end": "2026-11-27T23:00:00+05:30",
    "coverage_ratio": 1.0
  },
  "spatial_scope": {
    "spatial_ref_id": "spat_om_grid_28.599998_77.20001",
    "spatial_type": "grid_cell",
    "native_resolution_km": 45
  },
  "temporal_metadata": {
    "provider_returned_cadence_minutes": 60,
    "verified_native_cadence_minutes": null,
    "cadence_certainty": "unresolved",
    "interval_aggregation": "none",
    "interpolation_applied_by_vayu": false,
    "interpolation_approved": false
  },
  "freshness": {
    "retrieval_time_utc": "2026-11-26T02:18:10Z",
    "last_successful_refresh_utc": "2026-11-26T02:18:10Z",
    "cache_write_time_utc": null,
    "age_seconds": null,
    "max_age_seconds": null,
    "state": "future_forecast"
  },
  "transformation_lineage": [
    {
      "step": "timestamp_normalization",
      "description": "Provider local timestamps normalized to Asia/Kolkata and UTC",
      "approved_by": "DEC-045 (proposed)",
      "timestamp_utc": "2026-11-26T02:18:10Z"
    },
    {
      "step": "coverage_validation",
      "description": "72 expected hourly intervals; 72 present; no duplicates or invalid values",
      "approved_by": "DEC-047 (proposed)",
      "timestamp_utc": "2026-11-26T02:18:10Z"
    }
  ],
  "eligibility_ref": "elig_series_om_20261125_20261127_loc_central_pm25"
}
```

### 5.1 Field Table

| Field | Type | Required | Nullable | Allowed Values | Units/Format | Source | Availability |
|-------|------|----------|----------|----------------|--------------|--------|--------------|
| `series_id` | string | Yes | No | `^series_[a-z0-9_]+$` | — | Generated | Proposed |
| `source_id` | string | Yes | No | `^src_[a-z0-9_]+$` | — | Registry | Current |
| `pollutant` | string | Yes | No | Single `PollutantType` | — | Provider | Current |
| `canonical_unit` | string | Yes | No | `µg/m³`, `mg/m³` | — | Normalizer | Current |
| `record_context` | string | Yes | No | `live`, `cached`, `archived_fixture`, `replay`, `static_reference` | — | Adapter | Proposed |
| `is_live` | boolean | Yes | No | — | — | Adapter | Current |
| `expected_intervals` | object | Yes | No | `{start,end,interval_count,interval_minutes}` | — | Derived | Current |
| `actual_intervals` | object | Yes | No | `{present,missing,duplicate,invalid,coverage_ratio}` | — | Validator | Proposed |
| `temporal_coverage` | object | Yes | No | `{start,end,coverage_ratio}` | — | Validator | Proposed |
| `spatial_scope` | object | Yes | No | `{spatial_ref_id,spatial_type,native_resolution_km}` | — | Spatial registry | Proposed |
| `temporal_metadata` | object | Yes | No | See §4 | — | Provider / review | Proposed |
| `freshness` | object | Yes | No | See §5.2 | — | Cache / adapter | Proposed |
| `transformation_lineage` | object[] | Yes | No | Ordered steps | — | Normalizer | Partial |
| `eligibility_ref` | string | Yes | No | `^elig_[a-z0-9_]+$` | — | Eligibility service | Proposed |

### 5.2 `freshness` Object

| Sub-field | Type | Required | Nullable | Allowed Values | Description |
|-----------|------|----------|----------|----------------|-------------|
| `retrieval_time_utc` | string | Yes | No | ISO 8601 UTC | When the provider payload was fetched |
| `last_successful_refresh_utc` | string | No | Yes | ISO 8601 UTC | Most recent successful refresh |
| `cache_write_time_utc` | string | No | Yes | ISO 8601 UTC | When cached; null if never cached |
| `age_seconds` | number | No | Yes | `≥0` | Data age at assessment; null when not applicable |
| `max_age_seconds` | number | No | Yes | `>0` | Applicable threshold; null when unapproved |
| `state` | string | Yes | No | `fresh`, `stale`, `future_forecast`, `historical`, `unknown` | Freshness state |

**Rules:**

1. `age_seconds` is computed from the correct reference: current/modelled current from `normalized_timestamp_utc`; forecast from the first future interval; historical from the archive retrieval context. Never reuse one age for all cases.
2. Missing intervals remain missing. `coverage_ratio` is `present / expected`; it is not silently raised to 1.0.
3. A series must not mix sources. `source_id` is singular. Source fallback creates a new series.
4. A series must not mix value classifications. Observed and forecast values are separate series.

---

## 6. DataQualityAssessment

**Purpose:** A structured assessment of 13 dimensions. It does not decide downstream eligibility; it supplies evidence to `EnvironmentalProfileEligibility`.

```json
{
  "assessment_id": "dq_om_20261126_0730_pm25_loc_central",
  "assessment_version": "1.0.0",
  "assessed_at_utc": "2026-11-26T02:18:10Z",
  "schema_valid": true,
  "pollutant_identity_valid": true,
  "unit_valid": true,
  "numeric_valid": true,
  "timestamp_valid": true,
  "duplicate_free": true,
  "temporal_coverage": {
    "expected_intervals": 1,
    "present_intervals": 1,
    "missing_intervals": 0,
    "duplicate_intervals": 0,
    "invalid_intervals": 0,
    "coverage_ratio": 1.0
  },
  "staleness": {
    "age_seconds": 1080,
    "max_age_seconds": 10800,
    "state": "fresh"
  },
  "spatial_suitability": {
    "spatial_type": "grid_cell",
    "native_resolution_km": 45,
    "requested_use": "display_city_scale",
    "suitability": "conditional"
  },
  "source_reliability": "source_checked",
  "licence_eligibility": "conditional",
  "provenance_complete": true,
  "cadence_certainty": "unresolved",
  "failed_dimensions": [],
  "notes": "Modelled current conditions; not a station observation. Native cadence unresolved."
}
```

### 6.1 Field Table

| Field | Type | Required | Nullable | Allowed Values | Units/Format | Source | Availability |
|-------|------|----------|----------|----------------|--------------|--------|--------------|
| `assessment_id` | string | Yes | No | `^dq_[a-z0-9_]+$` | — | Generated | Proposed |
| `assessment_version` | string | Yes | No | Semantic version | — | Policy | Proposed |
| `assessed_at_utc` | string | Yes | No | ISO 8601 UTC | — | QA service | Proposed |
| `schema_valid` | boolean | Yes | No | — | — | Validator | Current |
| `pollutant_identity_valid` | boolean | Yes | No | — | — | Validator | Current |
| `unit_valid` | boolean | Yes | No | — | — | Validator | Current |
| `numeric_valid` | boolean | Yes | No | — | — | Validator | Current |
| `timestamp_valid` | boolean | Yes | No | — | — | Validator | Current |
| `duplicate_free` | boolean | Yes | No | — | — | Validator | Current |
| `temporal_coverage` | object | Yes | No | See §6.2 | — | Validator | Proposed |
| `staleness` | object | Yes | No | See §6.3 | — | QA service | Proposed |
| `spatial_suitability` | object | Yes | No | See §6.4 | — | QA service | Proposed |
| `source_reliability` | string | Yes | No | `unreviewed`, `source_checked`, `expert_reviewed`, `measurement_validated` | — | Registry | Current |
| `licence_eligibility` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` | — | Licence review | Current |
| `provenance_complete` | boolean | Yes | No | — | — | Validator | Proposed |
| `cadence_certainty` | string | Yes | No | `verified`, `unresolved`, `conflicted`, `unknown` | — | Review | Current |
| `failed_dimensions` | string[] | Yes | No | Dimension names | — | QA service | Proposed |
| `notes` | string | No | Yes | — | — | QA service | Current |

### 6.2 `temporal_coverage` Object

| Sub-field | Type | Required | Nullable | Description |
|-----------|------|----------|----------|-------------|
| `expected_intervals` | integer | Yes | No | Expected count for the requested window |
| `present_intervals` | integer | Yes | No | Count of valid present intervals |
| `missing_intervals` | integer | Yes | No | Expected but absent |
| `duplicate_intervals` | integer | Yes | No | Duplicate timestamps |
| `invalid_intervals` | integer | Yes | No | Failed validation |
| `coverage_ratio` | number | Yes | No | `present / expected`, `0.0–1.0` |

### 6.3 `staleness` Object

| Sub-field | Type | Required | Nullable | Description |
|-----------|------|----------|----------|-------------|
| `age_seconds` | number | No | Yes | Age at assessment; null when not applicable |
| `max_age_seconds` | number | No | Yes | Applicable approved threshold; null when unapproved |
| `state` | string | Yes | No | `fresh`, `stale`, `future_forecast`, `historical`, `unknown` |

### 6.4 `spatial_suitability` Object

| Sub-field | Type | Required | Nullable | Description |
|-----------|------|----------|----------|-------------|
| `spatial_type` | string | Yes | No | `grid_cell`, `monitoring_station`, `locality_polygon`, `unknown` |
| `native_resolution_km` | number | No | Yes | Native resolution |
| `requested_use` | string | Yes | No | Use case being assessed |
| `suitability` | string | Yes | No | `suitable`, `conditional`, `unsuitable`, `unknown` |

**Rules:**

1. The 13 dimensions are: schema validity, pollutant identity, unit validity, numeric validity, timestamp validity, duplicate handling, temporal coverage, staleness, spatial suitability, source reliability, licence eligibility, provenance completeness, model cadence certainty.
2. `source_reliability` is about source review, not data accuracy. `source_checked` is not `expert_reviewed` and is not `measurement_validated`.
3. `licence_eligibility` is a legal/use assessment, independent of technical validity.
4. A failed hard dimension sets `failed_dimensions` and prevents calculation eligibility. It does not justify deleting the record.
5. No single overall score may be used to bypass per-use eligibility.

---

## 7. ProvenanceRecord

**Purpose:** Records origin, temporal context, quality label, verification, permitted use and computation eligibility. It is multi-dimensional and must not be flattened into a single label.

```json
{
  "provenance_id": "prov_om_20261126_0730_pm25_loc_central",
  "measurement_origin": "model_derived_current",
  "temporal_context": "current",
  "quality": {
    "raw_provider_label": "model-derived current conditions",
    "normalized_assessment": "schema and units valid; modelled current; cadence unresolved"
  },
  "verification": {
    "status": "source_checked",
    "reviewer": "Data Integration Engineer",
    "reviewed_at_utc": "2026-11-26T02:18:10Z",
    "evidence_ref": "provider-probe-results.json"
  },
  "permitted_use": {
    "status": "conditional",
    "licence_ref": "lic_open_meteo_data_cc_by_4",
    "checked_at_utc": "2026-11-26T02:18:10Z"
  },
  "computation_eligibility": {
    "display_city_scale": "eligible",
    "forecast_time_window_exploratory": "ineligible",
    "forecast_time_window_validated": "ineligible",
    "historical_replay": "ineligible",
    "national_aqi": "ineligible",
    "trip_level_validated": "ineligible",
    "full_day_household": "ineligible",
    "grap_policy_decision": "ineligible",
    "optimizer_input": "ineligible",
    "co2e_emissions": "ineligible"
  },
  "record_context": "live",
  "is_live": true
}
```

### 7.1 Field Table

| Field | Type | Required | Nullable | Allowed Values | Description |
|-------|------|----------|----------|----------------|-------------|
| `provenance_id` | string | Yes | No | `^prov_[a-z0-9_]+$` | Stable identifier |
| `measurement_origin` | string | Yes | No | `observed`, `forecast`, `model_derived_current`, `user_reported`, `scenario_assumption` | What produced the value |
| `temporal_context` | string | Yes | No | `current`, `future_forecast`, `historical_forecast`, `historical_observed`, `mixed`, `replay`, `static_reference` | When the value applies |
| `quality.raw_provider_label` | string | Yes | No | — | Provider label, quoted |
| `quality.normalized_assessment` | string | Yes | No | — | VAYU assessment, not a provider claim |
| `verification.status` | string | Yes | No | `unreviewed`, `source_checked`, `expert_reviewed`, `measurement_validated`, `verified_outcome` | Independent verification level |
| `verification.reviewer` | string | No | Yes | — | Reviewer role or name |
| `verification.reviewed_at_utc` | string | No | Yes | ISO 8601 UTC | Review date |
| `verification.evidence_ref` | string | No | Yes | — | Evidence location |
| `permitted_use.status` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` | Licence/use conclusion |
| `permitted_use.licence_ref` | string | No | Yes | `^lic_[a-z0-9_]+$` | Licence record |
| `permitted_use.checked_at_utc` | string | No | Yes | ISO 8601 UTC | Check date |
| `computation_eligibility` | object | Yes | No | Use-case → `eligible`, `ineligible`, `unknown` | Per-use eligibility |
| `record_context` | string | Yes | No | `live`, `cached`, `archived_fixture`, `replay`, `static_reference` | Delivery context |
| `is_live` | boolean | Yes | No | — | Live provider retrieval flag |

**Verification vocabulary:**

| Value | Meaning | Permitted in MVP? |
|-------|---------|-------------------|
| `unreviewed` | No source review recorded | Yes, with disclosure |
| `source_checked` | Source exists, URL/date/jurisdiction checked | Yes |
| `expert_reviewed` | Named expert reviewed the source | No — no reviewer recorded |
| `measurement_validated` | Independent measurement comparison | No |
| `verified_outcome` | Independently supported outcome | No — reserved |

---

## 8. LicenceAndUseRecord

**Purpose:** Separates the data licence from the API service terms and records the decision, evidence and owner.

```json
{
  "licence_id": "lic_open_meteo_data_cc_by_4",
  "source_id": "src_open_meteo_aq_v1",
  "data_licence": {
    "identifier": "CC-BY-4.0",
    "name": "Creative Commons Attribution 4.0 International",
    "url": "https://creativecommons.org/licenses/by/4.0/",
    "attribution_required": true,
    "attribution_text": "Data: Open-Meteo (CC BY 4.0)",
    "modification_notice_required": true,
    "share_alike": false,
    "redistribution": "allowed_with_attribution",
    "caching": "allowed_with_attribution",
    "commercial_use": "allowed_with_attribution"
  },
  "api_service_terms": {
    "url": "https://open-meteo.com/en/terms",
    "free_tier": true,
    "free_tier_non_commercial": true,
    "commercial_use": "unresolved",
    "self_hosting": "unresolved",
    "redistribution": "conditional",
    "caching": "conditional",
    "rate_limits": "not captured",
    "attribution_placement": "UI and shared Air Card"
  },
  "commercial_use_permission": "unresolved",
  "self_hosting_permission": "unresolved",
  "redistribution_permission": "conditional",
  "caching_storage_permissions": "conditional",
  "required_attribution_text": "Data: Open-Meteo (CC BY 4.0); Model: CAMS/ECMWF",
  "attribution_link": "https://open-meteo.com/en/license",
  "review": {
    "reviewed_at": "2026-11-26",
    "reviewer": "Data Integration Engineer",
    "evidence_ref": "docs/data-readiness/source-and-licence-register.md; provider-probe-results.json",
    "next_review_date": "2026-12-26",
    "decision_status": "conditional"
  },
  "responsible_owner": "Legal/Compliance"
}
```

### 8.1 Field Table

| Field | Type | Required | Nullable | Allowed Values | Description |
|-------|------|----------|----------|----------------|-------------|
| `licence_id` | string | Yes | No | `^lic_[a-z0-9_]+$` | Stable identifier |
| `source_id` | string | Yes | No | `^src_[a-z0-9_]+$` | Source reference |
| `data_licence` | object | Yes | No | See §8.2 | Data copyright licence |
| `api_service_terms` | object | Yes | No | See §8.3 | API access terms |
| `commercial_use_permission` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` | Overall commercial conclusion |
| `self_hosting_permission` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` | Overall self-hosting conclusion |
| `redistribution_permission` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` | Overall redistribution conclusion |
| `caching_storage_permissions` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` | Overall caching conclusion |
| `required_attribution_text` | string | Yes | No | — | Exact UI/share text |
| `attribution_link` | string | No | Yes | URL | Licence link |
| `review` | object | Yes | No | See §8.4 | Review metadata |
| `responsible_owner` | string | Yes | No | Role | Accountable owner |

### 8.2 `data_licence` Object

| Sub-field | Type | Required | Nullable | Allowed Values |
|-----------|------|----------|----------|----------------|
| `identifier` | string | Yes | No | SPDX identifier or `unknown` |
| `name` | string | Yes | No | — |
| `url` | string | No | Yes | URL |
| `attribution_required` | boolean | Yes | No | — |
| `attribution_text` | string | No | Yes | — |
| `modification_notice_required` | boolean | Yes | No | — |
| `share_alike` | boolean | Yes | No | — |
| `redistribution` | string | Yes | No | `allowed`, `allowed_with_attribution`, `conditional`, `blocked`, `unresolved` |
| `caching` | string | Yes | No | `allowed`, `allowed_with_attribution`, `conditional`, `blocked`, `unresolved` |
| `commercial_use` | string | Yes | No | `allowed`, `allowed_with_attribution`, `conditional`, `blocked`, `unresolved` |

### 8.3 `api_service_terms` Object

| Sub-field | Type | Required | Nullable | Allowed Values |
|-----------|------|----------|----------|----------------|
| `url` | string | No | Yes | URL |
| `free_tier` | boolean | Yes | No | — |
| `free_tier_non_commercial` | boolean | Yes | No | — |
| `commercial_use` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` |
| `self_hosting` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` |
| `redistribution` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` |
| `caching` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` |
| `rate_limits` | string | Yes | No | Captured text or `not captured` |
| `attribution_placement` | string | No | Yes | — |

### 8.4 `review` Object

| Sub-field | Type | Required | Nullable | Description |
|-----------|------|----------|----------|-------------|
| `reviewed_at` | string | Yes | No | ISO 8601 date |
| `reviewer` | string | Yes | No | Role or name |
| `evidence_ref` | string | Yes | No | Evidence location |
| `next_review_date` | string | No | Yes | ISO 8601 date |
| `decision_status` | string | Yes | No | `allowed`, `conditional`, `blocked`, `unresolved` |

**Rules:**

1. The data licence and API service terms must not be merged into one field.
2. A permissive data licence does not override restrictive API terms.
3. Unresolved commercial or self-hosting terms remain `unresolved`; they are not treated as permitted.
4. No secret, API key or credential may appear in this record.

---

## 9. ProviderFailure

**Purpose:** A typed, sanitized provider failure. It must not expose credentials, raw provider payloads or household data.

```json
{
  "failure_id": "fail_20261126_021810_cpcb_live",
  "source_id": "src_cpcb_ccr",
  "error_code": "AUTH_REQUIRED",
  "category": "authentication",
  "retryable": false,
  "http_status": 401,
  "provider_message_sanitized": "Authentication required",
  "user_message": "Live station data is unavailable without authenticated access.",
  "occurred_at_utc": "2026-11-26T02:18:10Z",
  "retrieval_attempt_id": "probe_20261126_021810_cpcb_internal",
  "details": {
    "endpoint_family": "cpcb_ccr_internal_query",
    "station_id": null
  }
}
```

### 9.1 Field Table

| Field | Type | Required | Nullable | Allowed Values | Description |
|-------|------|----------|----------|----------------|-------------|
| `failure_id` | string | Yes | No | `^fail_[a-z0-9_]+$` | Stable identifier |
| `source_id` | string | Yes | No | `^src_[a-z0-9_]+$` | Source reference |
| `error_code` | string | Yes | No | See §9.2 | Typed code |
| `category` | string | Yes | No | See §9.2 | Coarse category |
| `retryable` | boolean | Yes | No | — | Whether a bounded retry is allowed |
| `http_status` | integer | No | Yes | `100–599` | HTTP status if available |
| `provider_message_sanitized` | string | No | Yes | — | Sanitized provider message |
| `user_message` | string | Yes | No | — | Safe user-facing message |
| `occurred_at_utc` | string | Yes | No | ISO 8601 UTC | Failure time |
| `retrieval_attempt_id` | string | Yes | No | — | Attempt reference |
| `details` | object | No | Yes | Non-sensitive fields only | Context |

### 9.2 Error Codes

| Code | Category | Retryable | Description |
|------|----------|-----------|-------------|
| `AUTH_REQUIRED` | authentication | No | Credentials required or rejected |
| `RATE_LIMITED` | rate_limit | Yes, bounded | Provider rate limit exceeded |
| `TIMEOUT` | network | Yes, bounded | Request timed out |
| `STATION_NOT_FOUND` | not_found | No | Station or locality not found |
| `NETWORK_ERROR` | network | Yes, bounded | Connectivity failure |
| `MALFORMED_PAYLOAD` | validation | No | Schema, unit, timestamp or duplicate-key failure |
| `STALE_OBSERVATION` | freshness | No | Data exceeds the approved maximum age |
| `PROVIDER_ERROR` | provider | No | Provider error response |
| `SCHEMA_UNAVAILABLE` | schema | No | Live schema not verified |
| `LICENCE_BLOCKED` | licence | No | Licence terms prevent use |
| `UNSUPPORTED_UNIT` | validation | No | Unit cannot be normalized |
| `DUPLICATE_RECORD` | validation | No | Duplicate record detected |
| `COVERAGE_INSUFFICIENT` | coverage | No | Coverage below the applicable requirement |
| `CADENCE_UNRESOLVED` | cadence | No | Native cadence unresolved for a use that requires it |
| `UNKNOWN` | unknown | No | Unclassified failure; must be investigated |

**Rules:**

1. Raw provider messages must be sanitized before storage or display.
2. HTTP 401/403 maps to `AUTH_REQUIRED`; 429 to `RATE_LIMITED`; 404 to `STATION_NOT_FOUND`; 5xx to `PROVIDER_ERROR`.
3. A configured credential alone does not establish schema validity; `SCHEMA_UNAVAILABLE` remains until a payload is captured and reviewed.
4. Failures must not be converted into successful-looking empty data.

---

## 10. EnvironmentalProfileEligibility

**Purpose:** States, per use case, whether a series may be used. There is no single overall eligibility field.

```json
{
  "eligibility_id": "elig_series_om_20261125_20261127_loc_central_pm25",
  "series_id": "series_om_20261125_20261127_loc_central_pm25",
  "technical_available": true,
  "evidence_ready": true,
  "licence_ready": false,
  "provenance_ready": true,
  "use_cases": {
    "display_city_scale": {
      "status": "eligible",
      "reasons": ["Model-derived hourly series; ~45 km grid; disclosure required"]
    },
    "forecast_time_window_exploratory": {
      "status": "eligible",
      "reasons": ["Exploratory only; must be labelled EXPLORATORY_MODELLED_SCENARIO"]
    },
    "forecast_time_window_validated": {
      "status": "ineligible",
      "reasons": ["Native cadence unresolved", "Model grid is not a station observation"]
    },
    "historical_replay": {
      "status": "ineligible",
      "reasons": ["This is a live forecast series, not an archived replay series"]
    },
    "national_aqi": {
      "status": "ineligible",
      "reasons": ["Requires station observations, multi-pollutant inputs and 16 valid hourly values per pollutant"]
    },
    "trip_level_validated": {
      "status": "ineligible",
      "reasons": ["No station observation; no validated commute/route model"]
    },
    "full_day_household": {
      "status": "ineligible",
      "reasons": ["Indoor factors unavailable", "National AQI unavailable", "Household move options empty"]
    },
    "grap_policy_decision": {
      "status": "ineligible",
      "reasons": ["AQI and verified current GRAP stage unavailable; GRAP must not be inferred from AQI"]
    },
    "optimizer_input": {
      "status": "ineligible",
      "reasons": ["Indoor/commute profiles and uncertainty ranges unavailable"]
    },
    "co2e_emissions": {
      "status": "ineligible",
      "reasons": ["Emission factors registry is empty"]
    }
  },
  "evaluated_at_utc": "2026-11-26T02:18:10Z",
  "policy_version": "11d2-1.0.0"
}
```

### 10.1 Field Table

| Field | Type | Required | Nullable | Allowed Values | Description |
|-------|------|----------|----------|----------------|-------------|
| `eligibility_id` | string | Yes | No | `^elig_[a-z0-9_]+$` | Stable identifier |
| `series_id` | string | Yes | No | `^series_[a-z0-9_]+$` | Series reference |
| `technical_available` | boolean | Yes | No | — | Data can be retrieved and parsed |
| `evidence_ready` | boolean | Yes | No | — | Evidence package sufficient for at least one use |
| `licence_ready` | boolean | Yes | No | — | Licence permits at least one use |
| `provenance_ready` | boolean | Yes | No | — | Provenance record complete |
| `use_cases` | object | Yes | No | See §10.2 | Per-use decisions |
| `evaluated_at_utc` | string | Yes | No | ISO 8601 UTC | Evaluation time |
| `policy_version` | string | Yes | No | Semantic version | Policy version |

### 10.2 Use-Case Keys and Values

| Use-case key | Values |
|--------------|--------|
| `display_city_scale` | `eligible`, `ineligible`, `unknown` |
| `forecast_time_window_exploratory` | `eligible`, `ineligible`, `unknown` |
| `forecast_time_window_validated` | `eligible`, `ineligible`, `unknown` |
| `historical_replay` | `eligible`, `ineligible`, `unknown` |
| `national_aqi` | `eligible`, `ineligible`, `unknown` |
| `trip_level_validated` | `eligible`, `ineligible`, `unknown` |
| `full_day_household` | `eligible`, `ineligible`, `unknown` |
| `grap_policy_decision` | `eligible`, `ineligible`, `unknown` |
| `optimizer_input` | `eligible`, `ineligible`, `unknown` |
| `co2e_emissions` | `eligible`, `ineligible`, `unknown` |

Each use-case value is an object: `{ "status": "...", "reasons": ["..."] }`.

**Rules:**

1. Eligibility is per use case. A record may be eligible for display and ineligible for AQI.
2. `technical_available` does not imply any use-case eligibility.
3. A use case with a missing prerequisite is `ineligible`, not `eligible` with a warning.
4. `EXPLORATORY_ONLY` is a 11D.1 capability classification; the corresponding 11D.2 status remains `eligible` only for the explicitly exploratory use case.
5. No overall `eligible` boolean is permitted.

---

## 11. Worked Examples (Evidence-Based)

These examples are illustrative records derived from captured artefacts. They are not live measurements and do not establish a validated plan.

### 11.1 Live Open-Meteo Model-Derived Current Condition

Evidence: `provider-probe-results.json` (`open_meteo_current`), retrieved `2026-11-26T02:18:10.193354+00:00`; PM2.5 `163.0` at `2026-11-26T07:30+05:30`; interval `3600s`; age 18 minutes.

```json
{
  "record_id": "meas_om_20261126_0730_pm25_loc_central",
  "pollutant": "PM2.5",
  "value": 163.0,
  "canonical_unit": "µg/m³",
  "original_provider_value": 163.0,
  "original_provider_unit": "µg/m³",
  "averaging_period": "1h",
  "interval_duration_minutes": 60,
  "interval_convention": "start_labeled",
  "interval_start": "2026-11-26T07:30:00+05:30",
  "interval_end": "2026-11-26T08:30:00+05:30",
  "original_provider_timestamp": "2026-11-26T07:30",
  "normalized_timestamp_utc": "2026-11-26T02:00:00Z",
  "local_timezone": "Asia/Kolkata",
  "value_classification": "model_derived_current",
  "record_context": "live",
  "is_live": true,
  "source_id": "src_open_meteo_aq_v1",
  "provider_record_ref": "open-meteo:current:pm2_5:2026-11-26T07:30",
  "spatial_ref_id": "spat_om_grid_28.599998_77.20001",
  "quality_assessment_id": "dq_om_20261126_0730_pm25_loc_central",
  "retrieval_timestamp_utc": "2026-11-26T02:18:10Z",
  "transformation_lineage": [
    {
      "step": "timestamp_normalization",
      "description": "Added +05:30 offset to provider local wall time and derived the UTC instant",
      "approved_by": "DEC-045 (proposed)",
      "timestamp_utc": "2026-11-26T02:18:10Z"
    }
  ],
  "validity_status": "valid",
  "provenance": {
    "provenance_id": "prov_om_20261126_0730_pm25_loc_central",
    "measurement_origin": "model_derived_current",
    "temporal_context": "current",
    "quality": {
      "raw_provider_label": "model-derived current conditions",
      "normalized_assessment": "schema and units valid; modelled current; cadence unresolved"
    },
    "verification": {
      "status": "source_checked",
      "reviewer": "Data Integration Engineer",
      "reviewed_at_utc": "2026-11-26T02:18:10Z",
      "evidence_ref": "provider-probe-results.json"
    },
    "permitted_use": {
      "status": "conditional",
      "licence_ref": "lic_open_meteo_data_cc_by_4",
      "checked_at_utc": "2026-11-26T02:18:10Z"
    },
    "record_context": "live",
    "is_live": true
  }
}
```

### 11.2 Live Open-Meteo Forecast Interval

Evidence: `provider-probe-results.json` (`open_meteo_forecast`); PM2.5 `154.1` at `2026-11-26T08:00+05:30`; retrieval `2026-11-26T02:18:10Z`.

```json
{
  "record_id": "meas_om_20261126_0800_pm25_loc_central",
  "pollutant": "PM2.5",
  "value": 154.1,
  "canonical_unit": "µg/m³",
  "original_provider_value": 154.1,
  "original_provider_unit": "µg/m³",
  "averaging_period": "1h",
  "interval_duration_minutes": 60,
  "interval_convention": "start_labeled",
  "interval_start": "2026-11-26T08:00:00+05:30",
  "interval_end": "2026-11-26T09:00:00+05:30",
  "original_provider_timestamp": "2026-11-26T08:00",
  "normalized_timestamp_utc": "2026-11-26T02:30:00Z",
  "local_timezone": "Asia/Kolkata",
  "value_classification": "forecast",
  "record_context": "live",
  "is_live": true,
  "source_id": "src_open_meteo_aq_v1",
  "provider_record_ref": "open-meteo:forecast:pm2_5:2026-11-26T08:00",
  "spatial_ref_id": "spat_om_grid_28.599998_77.20001",
  "quality_assessment_id": "dq_om_20261126_0800_pm25_loc_central",
  "retrieval_timestamp_utc": "2026-11-26T02:18:10Z",
  "transformation_lineage": [
    {
      "step": "timestamp_normalization",
      "description": "Added +05:30 offset to provider local wall time and derived the UTC instant",
      "approved_by": "DEC-045 (proposed)",
      "timestamp_utc": "2026-11-26T02:18:10Z"
    }
  ],
  "validity_status": "valid",
  "provenance": {
    "provenance_id": "prov_om_20261126_0800_pm25_loc_central",
    "measurement_origin": "forecast",
    "temporal_context": "future_forecast",
    "quality": {
      "raw_provider_label": "hourly model forecast",
      "normalized_assessment": "schema and units valid; future forecast; cadence unresolved"
    },
    "verification": {
      "status": "source_checked",
      "reviewer": "Data Integration Engineer",
      "reviewed_at_utc": "2026-11-26T02:18:10Z",
      "evidence_ref": "provider-probe-results.json"
    },
    "permitted_use": {
      "status": "conditional",
      "licence_ref": "lic_open_meteo_data_cc_by_4",
      "checked_at_utc": "2026-11-26T02:18:10Z"
    },
    "record_context": "live",
    "is_live": true
  }
}
```

### 11.3 CPCB Archived Fixture Snapshot (Non-Live)

Evidence: `data/fixtures/cpcb_delhi_station_fixture.json`; Mandir Marg (`site_0145`) PM2.5 `184.0` µg/m³; observation timestamp `2026-11-23T16:00:00+05:30`; averaging period 24 hours; fixture `created_at_utc` `2026-11-24T03:00:00Z`.

```json
{
  "record_id": "meas_cpcb_fixture_20261123_1600_pm25_site_0145",
  "pollutant": "PM2.5",
  "value": 184.0,
  "canonical_unit": "µg/m³",
  "original_provider_value": 184.0,
  "original_provider_unit": "µg/m³",
  "averaging_period": "24h",
  "interval_duration_minutes": 1440,
  "interval_convention": "end_labeled",
  "interval_start": "2026-11-22T16:00:00+05:30",
  "interval_end": "2026-11-23T16:00:00+05:30",
  "original_provider_timestamp": "2026-11-23T16:00:00+05:30",
  "normalized_timestamp_utc": "2026-11-23T10:30:00Z",
  "local_timezone": "Asia/Kolkata",
  "value_classification": "observed",
  "record_context": "archived_fixture",
  "is_live": false,
  "source_id": "src_cpcb_fixture_local",
  "provider_record_ref": "cpcb:fixture:site_0145:2026-11-23T16:00:00+05:30",
  "spatial_ref_id": "spat_cpcb_station_site_0145",
  "quality_assessment_id": "dq_cpcb_fixture_20261123_1600_pm25_site_0145",
  "retrieval_timestamp_utc": "2026-11-24T03:00:00Z",
  "transformation_lineage": [
    {
      "step": "archive_load",
      "description": "Loaded archived fixture with is_live=false and is_archived_fixture=true",
      "approved_by": "DEC-043",
      "timestamp_utc": "2026-11-24T03:00:00Z"
    },
    {
      "step": "interval_derivation",
      "description": "Derived a 24-hour end-labeled averaging interval from the provider timestamp",
      "approved_by": "DEC-045 (proposed)",
      "timestamp_utc": "2026-11-24T03:00:00Z"
    }
  ],
  "validity_status": "valid",
  "provenance": {
    "provenance_id": "prov_cpcb_fixture_20261123_1600_pm25_site_0145",
    "measurement_origin": "observed",
    "temporal_context": "historical_observed",
    "quality": {
      "raw_provider_label": "archived reference fixture",
      "normalized_assessment": "schema valid; 24-hour aggregate; single snapshot; no hourly completeness count"
    },
    "verification": {
      "status": "source_checked",
      "reviewer": "Data Integration Engineer",
      "reviewed_at_utc": "2026-11-24T03:00:00Z",
      "evidence_ref": "data/fixtures/cpcb_delhi_station_fixture.json"
    },
    "permitted_use": {
      "status": "unresolved",
      "licence_ref": null,
      "checked_at_utc": null
    },
    "record_context": "archived_fixture",
    "is_live": false
  }
}
```

**Important:** This fixture does not contain `247.0`. The correct Mandir Marg PM2.5 value is `184.0`. The fixture has three station snapshots and no hourly completeness counts; it is not a live observation and cannot support a National AQI calculation.

### 11.4 Historical Replay Record (Forecast Origin)

Evidence: `data/fixtures/delhi_open_meteo_probe_fixture.json`; PM2.5 `71.0` at `2026-11-24T09:00+05:30`; archive retrieval `2026-11-24T03:01:20.167972+00:00`.

```json
{
  "record_id": "meas_om_replay_20261124_0900_pm25_loc_central",
  "pollutant": "PM2.5",
  "value": 71.0,
  "canonical_unit": "µg/m³",
  "original_provider_value": 71.0,
  "original_provider_unit": "µg/m³",
  "averaging_period": "1h",
  "interval_duration_minutes": 60,
  "interval_convention": "start_labeled",
  "interval_start": "2026-11-24T09:00:00+05:30",
  "interval_end": "2026-11-24T10:00:00+05:30",
  "original_provider_timestamp": "2026-11-24T09:00",
  "normalized_timestamp_utc": "2026-11-24T03:30:00Z",
  "local_timezone": "Asia/Kolkata",
  "value_classification": "forecast",
  "record_context": "replay",
  "is_live": false,
  "source_id": "src_open_meteo_aq_v1",
  "provider_record_ref": "open-meteo:archive:pm2_5:2026-11-24T09:00",
  "spatial_ref_id": "spat_om_grid_28.599998_77.20001",
  "quality_assessment_id": "dq_om_replay_20261124_0900_pm25_loc_central",
  "retrieval_timestamp_utc": "2026-11-24T03:01:20Z",
  "transformation_lineage": [
    {
      "step": "archive_load",
      "description": "Loaded archived Open-Meteo forecast fixture; record_context=replay",
      "approved_by": "DEC-039",
      "timestamp_utc": "2026-11-24T03:01:20Z"
    }
  ],
  "validity_status": "valid",
  "provenance": {
    "provenance_id": "prov_om_replay_20261124_0900_pm25_loc_central",
    "measurement_origin": "forecast",
    "temporal_context": "replay",
    "quality": {
      "raw_provider_label": "archived Open-Meteo hourly forecast",
      "normalized_assessment": "schema and units valid; historical replay; not live"
    },
    "verification": {
      "status": "source_checked",
      "reviewer": "Data Integration Engineer",
      "reviewed_at_utc": "2026-11-24T03:01:20Z",
      "evidence_ref": "data/fixtures/delhi_open_meteo_probe_fixture.json"
    },
    "permitted_use": {
      "status": "conditional",
      "licence_ref": "lic_open_meteo_data_cc_by_4",
      "checked_at_utc": "2026-11-24T03:01:20Z"
    },
    "record_context": "replay",
    "is_live": false
  }
}
```

**Important:** `71.0` is at `09:00`, not `07:00`. The archive retrieval time is `2026-11-24T03:01:20Z`, not `2026-11-26T02:18:10Z`. Replay is a delivery context, not a new origin; the underlying value remains a model forecast.

### 11.5 EnvironmentalSeries for the Open-Meteo Forecast Window

Evidence: 72 hourly intervals from `2026-11-25T00:00` through `2026-11-27T23:00` IST; 72 present; 0 missing; 0 duplicate; 0 invalid.

```json
{
  "series_id": "series_om_20261125_20261127_loc_central_pm25",
  "source_id": "src_open_meteo_aq_v1",
  "pollutant": "PM2.5",
  "canonical_unit": "µg/m³",
  "record_context": "live",
  "is_live": true,
  "expected_intervals": {
    "start": "2026-11-25T00:00:00+05:30",
    "end": "2026-11-27T23:00:00+05:30",
    "interval_count": 72,
    "interval_minutes": 60
  },
  "actual_intervals": {
    "present": 72,
    "missing": 0,
    "duplicate": 0,
    "invalid": 0,
    "coverage_ratio": 1.0
  },
  "temporal_coverage": {
    "start": "2026-11-25T00:00:00+05:30",
    "end": "2026-11-27T23:00:00+05:30",
    "coverage_ratio": 1.0
  },
  "spatial_scope": {
    "spatial_ref_id": "spat_om_grid_28.599998_77.20001",
    "spatial_type": "grid_cell",
    "native_resolution_km": 45
  },
  "temporal_metadata": {
    "provider_returned_cadence_minutes": 60,
    "verified_native_cadence_minutes": null,
    "cadence_certainty": "unresolved",
    "interval_aggregation": "none",
    "interpolation_applied_by_vayu": false,
    "interpolation_approved": false
  },
  "freshness": {
    "retrieval_time_utc": "2026-11-26T02:18:10Z",
    "last_successful_refresh_utc": "2026-11-26T02:18:10Z",
    "cache_write_time_utc": null,
    "age_seconds": null,
    "max_age_seconds": null,
    "state": "future_forecast"
  },
  "transformation_lineage": [
    {
      "step": "timestamp_normalization",
      "description": "Provider local timestamps normalized to Asia/Kolkata and UTC",
      "approved_by": "DEC-045 (proposed)",
      "timestamp_utc": "2026-11-26T02:18:10Z"
    },
    {
      "step": "coverage_validation",
      "description": "72 expected hourly intervals; 72 present; no duplicates or invalid values",
      "approved_by": "DEC-047 (proposed)",
      "timestamp_utc": "2026-11-26T02:18:10Z"
    }
  ],
  "eligibility_ref": "elig_series_om_20261125_20261127_loc_central_pm25"
}
```

### 11.6 Licence Record for Open-Meteo

```json
{
  "licence_id": "lic_open_meteo_data_cc_by_4",
  "source_id": "src_open_meteo_aq_v1",
  "data_licence": {
    "identifier": "CC-BY-4.0",
    "name": "Creative Commons Attribution 4.0 International",
    "url": "https://creativecommons.org/licenses/by/4.0/",
    "attribution_required": true,
    "attribution_text": "Data: Open-Meteo (CC BY 4.0)",
    "modification_notice_required": true,
    "share_alike": false,
    "redistribution": "allowed_with_attribution",
    "caching": "allowed_with_attribution",
    "commercial_use": "allowed_with_attribution"
  },
  "api_service_terms": {
    "url": "https://open-meteo.com/en/terms",
    "free_tier": true,
    "free_tier_non_commercial": true,
    "commercial_use": "unresolved",
    "self_hosting": "unresolved",
    "redistribution": "conditional",
    "caching": "conditional",
    "rate_limits": "not captured",
    "attribution_placement": "UI and shared Air Card"
  },
  "commercial_use_permission": "unresolved",
  "self_hosting_permission": "unresolved",
  "redistribution_permission": "conditional",
  "caching_storage_permissions": "conditional",
  "required_attribution_text": "Data: Open-Meteo (CC BY 4.0); Model: CAMS/ECMWF",
  "attribution_link": "https://open-meteo.com/en/license",
  "review": {
    "reviewed_at": "2026-11-26",
    "reviewer": "Data Integration Engineer",
    "evidence_ref": "docs/data-readiness/source-and-licence-register.md; provider-probe-results.json",
    "next_review_date": "2026-12-26",
    "decision_status": "conditional"
  },
  "responsible_owner": "Legal/Compliance"
}
```

### 11.7 Per-Use Eligibility for the Forecast Series

```json
{
  "eligibility_id": "elig_series_om_20261125_20261127_loc_central_pm25",
  "series_id": "series_om_20261125_20261127_loc_central_pm25",
  "technical_available": true,
  "evidence_ready": true,
  "licence_ready": false,
  "provenance_ready": true,
  "use_cases": {
    "display_city_scale": {
      "status": "eligible",
      "reasons": ["Model-derived hourly series; ~45 km grid; disclosure required"]
    },
    "forecast_time_window_exploratory": {
      "status": "eligible",
      "reasons": ["Exploratory only; must be labelled EXPLORATORY_MODELLED_SCENARIO"]
    },
    "forecast_time_window_validated": {
      "status": "ineligible",
      "reasons": ["Native cadence unresolved", "Model grid is not a station observation"]
    },
    "historical_replay": {
      "status": "ineligible",
      "reasons": ["This is a live forecast series, not an archived replay series"]
    },
    "national_aqi": {
      "status": "ineligible",
      "reasons": ["Requires station observations, multi-pollutant inputs and 16 valid hourly values per pollutant"]
    },
    "trip_level_validated": {
      "status": "ineligible",
      "reasons": ["No station observation; no validated commute/route model"]
    },
    "full_day_household": {
      "status": "ineligible",
      "reasons": ["Indoor factors unavailable", "National AQI unavailable", "Household move options empty"]
    },
    "grap_policy_decision": {
      "status": "ineligible",
      "reasons": ["AQI and verified current GRAP stage unavailable; GRAP must not be inferred from AQI"]
    },
    "optimizer_input": {
      "status": "ineligible",
      "reasons": ["Indoor/commute profiles and uncertainty ranges unavailable"]
    },
    "co2e_emissions": {
      "status": "ineligible",
      "reasons": ["Emission factors registry is empty"]
    }
  },
  "evaluated_at_utc": "2026-11-26T02:18:10Z",
  "policy_version": "11d2-1.0.0"
}
```

### 11.8 Typed Provider Failure

```json
{
  "failure_id": "fail_20261126_021810_cpcb_live",
  "source_id": "src_cpcb_ccr",
  "error_code": "AUTH_REQUIRED",
  "category": "authentication",
  "retryable": false,
  "http_status": 401,
  "provider_message_sanitized": "Authentication required",
  "user_message": "Live station data is unavailable without authenticated access.",
  "occurred_at_utc": "2026-11-26T02:18:10Z",
  "retrieval_attempt_id": "probe_20261126_021810_cpcb_internal",
  "details": {
    "endpoint_family": "cpcb_ccr_internal_query",
    "station_id": null
  }
}
```

---

## 12. Contract Invariants (Binding)

1. **Every numeric concentration** has a pollutant, canonical unit, valid-time interval, source, provenance classification, spatial context and quality assessment.
2. **Original provider timestamp and unit** remain traceable after normalization.
3. **`observed` requires** a traceable monitoring source and station record. Model forecasts and model-derived current conditions cannot satisfy it.
4. **Archive/replay is a delivery context**, not a new measurement origin. Underlying provenance remains forecast or observed as applicable.
5. **No unknown spatial resolution** is promoted to locality precision. A grid cell is not a station and not a locality measurement.
6. **No source fallback** changes provenance classification; fallback creates a new series and a new eligibility decision.
7. **Missing data remains missing** and is visible in coverage metadata. No interpolation, zero-fill or deletion to make a series look complete.
8. **A series is eligible only for the explicitly named downstream use.** There is no overall eligibility flag.
9. **Licence eligibility is independent** of technical availability and of source-review status.
10. **A valid record is not automatically eligible** for AQI, exposure comparison, optimization, sharing or public display.

---

**END OF CONTRACT SPECIFICATION**  
*All schemas are PROPOSED — NOT IMPLEMENTED. No production code, registry, configuration or test was changed.*  
*Evidence precedence: (1) current code and structured artefacts; (2) 11C probe JSON; (3) 11C reports; (4) governance; (5) IDEATION.md, subject to 11C/11D.1 corrections.*
