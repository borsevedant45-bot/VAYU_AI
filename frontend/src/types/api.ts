/**
 * VAYU Shared API Types matching Backend Schemas
 */

export type ProvenanceLabel =
  | 'Observed'
  | 'Forecast'
  | 'Modelled'
  | 'User-reported'
  | 'Verified';

export type StandardUnit =
  | 'µg/m³'
  | 'mg/m³'
  | 'AQI'
  | 'percent'
  | 'µg·h/m³'
  | 'vehicle_km'
  | 'kg_CO2e';

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  environment: string;
  timestamp: string;
}

export interface ReadinessResponse {
  status: string;
  checks: Record<string, string>;
  timestamp: string;
}

export interface GeoCoordinates {
  latitude: number;
  longitude: number;
}

export interface ApiError {
  error: {
    code: string;
    message: string;
    details?: unknown;
  };
}

export type ClaimValidationStatus = 'pending' | 'validated' | 'fixture_only' | 'abstained' | 'rejected';

export type ClaimMetric =
  | 'trip_reduction_low'
  | 'trip_reduction_central'
  | 'trip_reduction_high'
  | 'daily_reduction_low'
  | 'daily_reduction_central'
  | 'daily_reduction_high'
  | 'baseline_total_low'
  | 'baseline_total_central'
  | 'baseline_total_high'
  | 'proposed_total_low'
  | 'proposed_total_central'
  | 'proposed_total_high'
  | 'avoided_vehicle_km'
  | 'co2e_kg';

export type ClaimUnit = 'percent' | 'µg·h/m³' | 'vehicle_km' | 'kg_CO2e';

export interface NumericalClaim {
  claim_id: string;
  metric: ClaimMetric;
  value: number;
  unit: ClaimUnit;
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

export * from './timeline';
export * from './air_quality';
export * from './planner';

