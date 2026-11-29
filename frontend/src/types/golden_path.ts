import type { NormalizedForecast, NormalizedObservation } from './air_quality';
import type { HouseholdProfile } from './timeline';

export interface StationContext {
  station_id: string;
  station_name: string;
  coordinates: { latitude: number; longitude: number };
  access_status: 'unavailable_until_verified';
}

export interface LocalityContext {
  schema_version: '1.0';
  locality_id: string;
  name: string;
  zone: string;
  station: StationContext;
}

export interface ObservationContext {
  schema_version: '1.0';
  status: 'available';
  observation: NormalizedObservation;
  shareability: AirQualityShareability;
}

export interface AirQualityShareability {
  shareable: boolean;
  reason: 'approved_source_terms' | 'not_live' | 'archived_fixture' | 'stale_or_degraded' | 'source_not_approved' | 'pm25_unavailable';
  source_id?: string | null;
  attribution?: string | null;
  licence_url?: string | null;
}

export interface ForecastContext {
  schema_version: '1.0';
  status: 'available';
  forecast: NormalizedForecast;
}

export interface ProfileValidationResponse {
  schema_version: '1.0';
  valid: true;
  locality_id: string;
  timeline_date: string;
  timeline_timezone: string;
  coverage_minutes: 1440;
  interval_count: number;
  adult_confirmation_required_for_planning: true;
}

export interface AbstentionRecord {
  configuration_version: string;
  reason_codes: string[];
  reasons: string[];
  abstained: boolean;
}

export interface PlanDataContext {
  locality_id: string;
  provider?: string | null;
  source_identity?: string | null;
  spatial_resolution?: string | null;
  temporal_resolution_minutes?: number | null;
  retrieval_timestamp?: string | null;
  freshness_state: 'fresh' | 'stale' | 'unknown' | 'unavailable';
  data_quality_status: string;
  provenance?: string | null;
  is_live: boolean;
  is_fixture: boolean;
}

export interface NumericalClaim {
  claim_id: string;
  metric: string;
  value: number;
  unit: string;
  calculation_method: string;
  calculation_version: string;
  baseline_id: string;
  proposed_id: string;
  source_ids: string[];
  provenance: string[];
  source_timestamps: string[];
  retrieval_timestamp: string;
  calculated_at: string;
  averaging_periods_minutes: number[];
  assumption_ids: string[];
  status: 'available';
  validation_status: 'validated';
  is_fixture: false;
}

export interface EvidenceSource {
  source_id: string;
  title: string;
  publisher: string;
  source_status: string;
  publication_date: string | null;
  access_review_date: string | null;
  expires_on: string | null;
  source_version: string;
}

export interface EvidenceReceipt {
  receipt_id: string;
  recommendation_id: string;
  action_ids: string[];
  selected_action_id: string | null;
  reason: string;
  provider: string;
  source_identity: string;
  locality_id: string;
  spatial_resolution: string;
  temporal_resolution_minutes: number;
  retrieved_at: string;
  freshness_state: 'fresh' | 'stale' | 'unknown';
  data_quality_status: 'valid' | 'degraded' | 'invalid';
  evidence_ids: string[];
  sources: EvidenceSource[];
  source_registry_version: string;
  policy_registry_version: string;
  relevant_inputs: Array<Record<string, unknown>>;
  policy_references: Array<Record<string, unknown>>;
  impact_claim_ids: string[];
  assumptions: string[];
  limitations: string[];
  validation_status: 'validated';
}

export interface PlanResponse {
  schema_version: '1.0';
  status: 'validated' | 'abstained' | 'unavailable' | 'rejected';
  explanation: string;
  abstention: AbstentionRecord | null;
  data_context: PlanDataContext;
  claims: NumericalClaim[];
  receipts: EvidenceReceipt[];
  external_model_used: false;
}

export interface ProfileValidationRequest {
  schema_version: '1.0';
  profile: HouseholdProfile;
}

export interface PlanGenerationRequest {
  schema_version: '1.0';
  profile: HouseholdProfile;
  profile_confirmed_by_adult: true;
  move_options: [];
  household_budget_inr: 0;
  jurisdiction: string;
  entity: 'household';
}
