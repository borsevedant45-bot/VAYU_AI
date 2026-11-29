/**
 * VAYU Air Quality Provider & Domain Types
 * Matching backend/app/schemas/air_quality.py
 */

import { GeoCoordinates, ProvenanceLabel, StandardUnit } from './api';

export type PollutantType =
  | 'PM2.5'
  | 'PM10'
  | 'NO2'
  | 'SO2'
  | 'CO'
  | 'O3'
  | 'NH3'
  | 'Pb';

export type ProviderUnavailableReason =
  | 'AUTH_REQUIRED'
  | 'RATE_LIMITED'
  | 'TIMEOUT'
  | 'STATION_NOT_FOUND'
  | 'NETWORK_ERROR'
  | 'MALFORMED_PAYLOAD'
  | 'STALE_OBSERVATION'
  | 'PROVIDER_ERROR';

export interface PollutantReading {
  pollutant: PollutantType;
  value: number;
  unit: StandardUnit;
  averaging_period?: string | null;
  sub_index?: number | null;
  status?: string | null;
}

export interface NormalizedObservation {
  provider: string;
  source_identity: string;
  station_id?: string | null;
  station_name?: string | null;
  locality_id?: string | null;
  coordinates?: GeoCoordinates | null;
  observation_timestamp: string; // ISO 8601 with timezone
  retrieval_timestamp: string;   // ISO 8601 UTC
  readings: Partial<Record<PollutantType, PollutantReading>>;
  provenance: ProvenanceLabel;
  spatial_resolution: string;
  data_quality_status: string;
  is_live: boolean;
  is_archived_fixture: boolean;
}

export interface HourlyForecastInterval {
  timestamp: string; // ISO 8601
  readings: Partial<Record<PollutantType, PollutantReading>>;
  provenance: ProvenanceLabel; // 'Forecast'
}

export interface NormalizedForecast {
  provider: string;
  source_identity: string;
  coordinates: GeoCoordinates;
  retrieval_timestamp: string;
  spatial_resolution: string;
  intervals: HourlyForecastInterval[];
  data_quality_status: string;
  is_live: boolean;
  is_archived_fixture: boolean;
}

export interface ProviderResponse<T> {
  success: boolean;
  data?: T | null;
  error_code?: ProviderUnavailableReason | null;
  error_message?: string | null;
  provider_identity: string;
  retrieval_timestamp: string;
}
