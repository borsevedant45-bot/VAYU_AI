import type { HealthResponse, ReadinessResponse } from '../types/api';
import type { IndoorActionLibraryItem, IndoorActionLibraryResponse } from '../types/actions';
import type {
  AirQualityShareability,
  EvidenceReceipt,
  ForecastContext,
  LocalityContext,
  NumericalClaim,
  ObservationContext,
  PlanGenerationRequest,
  PlanResponse,
  ProfileValidationRequest,
  ProfileValidationResponse,
} from '../types/golden_path';

const API_BASE_URL = import.meta.env?.VITE_API_BASE_URL || '/api/v1';
const REQUEST_TIMEOUT_MS = 12_000;
const PROVENANCE = new Set(['Observed', 'Forecast', 'Modelled', 'User-reported', 'Verified']);
const UNITS = new Set(['µg/m³', 'mg/m³', 'AQI', 'percent', 'µg·h/m³', 'vehicle_km', 'kg_CO2e']);
const CLAIM_UNITS = new Set(['percent', 'µg·h/m³', 'vehicle_km', 'kg_CO2e']);
const CLAIM_METRICS = new Set([
  'trip_reduction_low', 'trip_reduction_central', 'trip_reduction_high',
  'daily_reduction_low', 'daily_reduction_central', 'daily_reduction_high',
  'baseline_total_low', 'baseline_total_central', 'baseline_total_high',
  'proposed_total_low', 'proposed_total_central', 'proposed_total_high',
  'avoided_vehicle_km', 'co2e_kg',
]);
const CLAIM_PROVENANCE = new Set(['observed', 'forecast', 'modelled', 'user_reported', 'scenario_assumption']);
const POLLUTANTS = new Set(['PM2.5', 'PM10', 'NO2', 'SO2', 'CO', 'O3', 'NH3', 'Pb']);
const CLAIM_UNIT_BY_METRIC: Record<string, string> = {
  trip_reduction_low: 'percent', trip_reduction_central: 'percent', trip_reduction_high: 'percent',
  daily_reduction_low: 'percent', daily_reduction_central: 'percent', daily_reduction_high: 'percent',
  baseline_total_low: 'µg·h/m³', baseline_total_central: 'µg·h/m³', baseline_total_high: 'µg·h/m³',
  proposed_total_low: 'µg·h/m³', proposed_total_central: 'µg·h/m³', proposed_total_high: 'µg·h/m³',
  avoided_vehicle_km: 'vehicle_km', co2e_kg: 'kg_CO2e',
};

export class ApiErrorResponse extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly details?: unknown,
  ) {
    super(message);
    this.name = 'ApiErrorResponse';
  }
}

type UnknownRecord = Record<string, unknown>;

function isRecord(value: unknown): value is UnknownRecord {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isString(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0;
}

function isIsoTimestamp(value: unknown): value is string {
  return typeof value === 'string'
    && /(?:Z|[+-]\d{2}:\d{2})$/i.test(value)
    && !Number.isNaN(Date.parse(value));
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every(isString);
}

function isReading(value: unknown): value is UnknownRecord {
  return isRecord(value)
    && isString(value.pollutant)
    && isFiniteNumber(value.value)
    && typeof value.unit === 'string'
    && UNITS.has(value.unit)
    && (value.averaging_period === undefined || value.averaging_period === null || typeof value.averaging_period === 'string')
    && (value.sub_index === undefined || value.sub_index === null || isFiniteNumber(value.sub_index))
    && (value.status === undefined || value.status === null || typeof value.status === 'string');
}

function isReadings(value: unknown): boolean {
  return isRecord(value) && Object.entries(value).every(([pollutant, reading]) =>
    POLLUTANTS.has(pollutant) && isReading(reading) && reading.pollutant === pollutant);
}

function isCoordinates(value: unknown): boolean {
  return isRecord(value)
    && isFiniteNumber(value.latitude) && value.latitude >= -90 && value.latitude <= 90
    && isFiniteNumber(value.longitude) && value.longitude >= -180 && value.longitude <= 180;
}

function isSafeHttpsUrl(value: unknown): value is string {
  if (typeof value !== 'string') return false;
  try {
    const url = new URL(value);
    return url.protocol === 'https:' && url.hostname.length > 0 && !url.username && !url.password;
  } catch {
    return false;
  }
}

function isShareability(value: unknown): value is AirQualityShareability {
  if (!isRecord(value) || typeof value.shareable !== 'boolean') return false;
  const allowedReasons = ['approved_source_terms', 'not_live', 'archived_fixture', 'stale_or_degraded', 'source_not_approved', 'pm25_unavailable'];
  if (typeof value.reason !== 'string' || !allowedReasons.includes(value.reason)) return false;
  if (!value.shareable) return value.source_id == null && value.attribution == null && value.licence_url == null;
  return value.reason === 'approved_source_terms'
    && value.source_id === 'src_open_meteo_data_license'
    && isString(value.attribution)
    && isSafeHttpsUrl(value.licence_url);
}

export function isObservationContext(value: unknown): value is ObservationContext {
  return isRecord(value) && value.schema_version === '1.0' && value.status === 'available'
    && isNormalizedObservation(value.observation) && isShareability(value.shareability);
}

export function isForecastContext(value: unknown): value is ForecastContext {
  return isRecord(value) && value.schema_version === '1.0' && value.status === 'available'
    && isNormalizedForecast(value.forecast);
}

function isIndoorActionLibraryItem(value: unknown): value is IndoorActionLibraryItem {
  return isRecord(value)
    && typeof value.action_id === 'string' && /^act_in_\d{3}$/.test(value.action_id)
    && value.category === 'indoor'
    && isString(value.trigger)
    && isStringArray(value.preconditions)
    && isStringArray(value.exclusions)
    && isStringArray(value.safety_flags)
    && Array.isArray(value.evidence) && value.evidence.length > 0
    && value.evidence.every((source) => isRecord(source)
      && isString(source.source_id) && isString(source.title) && isString(source.publisher)
      && isSafeHttpsUrl(source.url) && isString(source.licence_terms) && source.review_status === 'source-checked')
    && isString(value.english_text) && isString(value.hindi_text)
    && value.review_status === 'source-checked'
    && typeof value.review_date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value.review_date)
    && value.current_applicability === 'not_assessed';
}

function isIndoorActionLibrary(value: unknown): value is IndoorActionLibraryResponse {
  return isRecord(value) && value.schema_version === '1.0' && isString(value.library_version)
    && Array.isArray(value.actions) && value.actions.every(isIndoorActionLibraryItem)
    && new Set(value.actions.map((item) => item.action_id)).size === value.actions.length;
}

export function isLocalityContext(value: unknown): value is LocalityContext {
  if (!isRecord(value) || value.schema_version !== '1.0' || !isRecord(value.station)) return false;
  return isString(value.locality_id)
    && isString(value.name)
    && isString(value.zone)
    && isString(value.station.station_id)
    && isString(value.station.station_name)
    && isCoordinates(value.station.coordinates)
    && value.station.access_status === 'unavailable_until_verified';
}

export function isNormalizedObservation(value: unknown): boolean {
  return isRecord(value)
    && isString(value.provider)
    && isString(value.source_identity)
    && (value.station_id === undefined || value.station_id === null || isString(value.station_id))
    && (value.station_name === undefined || value.station_name === null || isString(value.station_name))
    && (value.locality_id === undefined || value.locality_id === null || isString(value.locality_id))
    && (value.coordinates === undefined || value.coordinates === null || isCoordinates(value.coordinates))
    && isIsoTimestamp(value.observation_timestamp)
    && isIsoTimestamp(value.retrieval_timestamp)
    && isReadings(value.readings)
    && typeof value.provenance === 'string'
    && PROVENANCE.has(value.provenance)
    && isString(value.spatial_resolution)
    && isString(value.data_quality_status)
    && typeof value.is_live === 'boolean'
    && typeof value.is_archived_fixture === 'boolean';
}

export function isNormalizedForecast(value: unknown): boolean {
  return isRecord(value)
    && isString(value.provider)
    && isString(value.source_identity)
    && isCoordinates(value.coordinates)
    && isIsoTimestamp(value.retrieval_timestamp)
    && isString(value.spatial_resolution)
    && Array.isArray(value.intervals)
    && value.intervals.every((interval) => isRecord(interval)
      && isIsoTimestamp(interval.timestamp)
      && isReadings(interval.readings)
      && interval.provenance === 'Forecast')
    && isString(value.data_quality_status)
    && typeof value.is_live === 'boolean'
    && typeof value.is_archived_fixture === 'boolean';
}

export function isValidatedNumericalClaim(value: unknown): value is NumericalClaim {
  if (!isRecord(value)) return false;
  return typeof value.claim_id === 'string'
    && /^clm_[a-f0-9]{24}$/.test(value.claim_id)
    && typeof value.metric === 'string' && CLAIM_METRICS.has(value.metric)
    && isFiniteNumber(value.value)
    && typeof value.unit === 'string' && CLAIM_UNITS.has(value.unit)
    && CLAIM_UNIT_BY_METRIC[value.metric] === value.unit
    && isString(value.calculation_method)
    && isString(value.calculation_version)
    && isString(value.baseline_id)
    && isString(value.proposed_id)
    && isStringArray(value.source_ids) && value.source_ids.length > 0
    && !value.source_ids.some((sourceId) => sourceId.startsWith('fixture:'))
    && Array.isArray(value.provenance) && value.provenance.length > 0
    && value.provenance.every((label) => typeof label === 'string' && CLAIM_PROVENANCE.has(label))
    && Array.isArray(value.source_timestamps) && value.source_timestamps.every(isIsoTimestamp)
    && isIsoTimestamp(value.retrieval_timestamp)
    && isIsoTimestamp(value.calculated_at)
    && Array.isArray(value.averaging_periods_minutes)
    && value.averaging_periods_minutes.length > 0
    && value.averaging_periods_minutes.every((period) => Number.isInteger(period) && Number(period) > 0)
    && Array.isArray(value.assumption_ids) && value.assumption_ids.every((id) => typeof id === 'string')
    && value.status === 'available'
    && value.validation_status === 'validated'
    && value.is_fixture === false;
}

function isDateOrNull(value: unknown): boolean {
  return value === null || (typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value)
    && !Number.isNaN(Date.parse(`${value}T00:00:00Z`)));
}

function isReceiptInput(value: unknown): boolean {
  return isRecord(value)
    && Number.isInteger(value.start_minute) && Number(value.start_minute) >= 0 && Number(value.start_minute) < 1440
    && ['indoor', 'outdoor', 'commute'].includes(String(value.environment))
    && value.pollutant === 'PM2.5'
    && isFiniteNumber(value.low) && value.low >= 0
    && isFiniteNumber(value.central) && value.central >= value.low
    && isFiniteNumber(value.high) && value.high >= value.central
    && ['µg/m³', 'mg/m³'].includes(String(value.unit))
    && typeof value.provenance === 'string' && CLAIM_PROVENANCE.has(value.provenance)
    && isStringArray(value.source_ids) && value.source_ids.length > 0
    && (value.support_start === null || value.support_start === undefined || isIsoTimestamp(value.support_start))
    && (value.support_end === null || value.support_end === undefined || isIsoTimestamp(value.support_end))
    && Number.isInteger(value.temporal_support_minutes) && Number(value.temporal_support_minutes) > 0;
}

function isEvidenceReceipt(value: unknown): value is EvidenceReceipt {
  return isRecord(value)
    && typeof value.receipt_id === 'string' && /^rcpt_[a-f0-9]{24}$/.test(value.receipt_id)
    && isString(value.recommendation_id)
    && Array.isArray(value.action_ids) && value.action_ids.every(isString)
    && (value.selected_action_id === null || isString(value.selected_action_id))
    && isString(value.reason)
    && isString(value.provider)
    && isString(value.source_identity)
    && isString(value.locality_id)
    && isString(value.spatial_resolution)
    && Number.isInteger(value.temporal_resolution_minutes) && Number(value.temporal_resolution_minutes) > 0
    && isIsoTimestamp(value.retrieved_at)
    && ['fresh', 'stale', 'unknown'].includes(String(value.freshness_state))
    && ['valid', 'degraded', 'invalid'].includes(String(value.data_quality_status))
    && isStringArray(value.evidence_ids) && value.evidence_ids.length > 0
    && Array.isArray(value.sources) && value.sources.every((source) => isRecord(source)
      && isString(source.source_id) && isString(source.title) && isString(source.publisher)
      && ['source-checked', 'expert-reviewed', 'fixture-only', 'user-reported'].includes(String(source.source_status))
      && isDateOrNull(source.publication_date) && isDateOrNull(source.access_review_date) && isDateOrNull(source.expires_on)
      && isString(source.source_version))
    && value.sources.length > 0
    && isString(value.source_registry_version)
    && isString(value.policy_registry_version)
    && Array.isArray(value.relevant_inputs) && value.relevant_inputs.length > 0 && value.relevant_inputs.every(isReceiptInput)
    && Array.isArray(value.policy_references) && value.policy_references.every((reference) => isRecord(reference)
      && isString(reference.policy_id) && isString(reference.source_id)
      && reference.verification_status === 'official_source_checked'
      && ['applies', 'not_applicable'].includes(String(reference.decision)) && isString(reference.reason))
    && isStringArray(value.impact_claim_ids)
    && isStringArray(value.assumptions)
    && isStringArray(value.limitations)
    && value.validation_status === 'validated';
}

function isAbstention(value: unknown): boolean {
  return isRecord(value)
    && isString(value.configuration_version)
    && isStringArray(value.reason_codes)
    && Array.isArray(value.reasons) && value.reasons.every((reason) => typeof reason === 'string')
    && typeof value.abstained === 'boolean';
}

export function isPlanResponse(value: unknown): value is PlanResponse {
  if (!isRecord(value) || value.schema_version !== '1.0') return false;
  if (!['validated', 'abstained', 'unavailable', 'rejected'].includes(String(value.status))) return false;
  if (!isString(value.explanation) || !isRecord(value.data_context)) return false;
  const context = value.data_context;
  const validContext = isString(context.locality_id)
    && ['fresh', 'stale', 'unknown', 'unavailable'].includes(String(context.freshness_state))
    && isString(context.data_quality_status)
    && typeof context.is_live === 'boolean'
    && typeof context.is_fixture === 'boolean'
    && (context.provider === undefined || context.provider === null || isString(context.provider))
    && (context.source_identity === undefined || context.source_identity === null || isString(context.source_identity))
    && (context.spatial_resolution === undefined || context.spatial_resolution === null || isString(context.spatial_resolution))
    && (context.temporal_resolution_minutes === undefined || context.temporal_resolution_minutes === null
      || (Number.isInteger(context.temporal_resolution_minutes) && Number(context.temporal_resolution_minutes) > 0))
    && (context.retrieval_timestamp === undefined || context.retrieval_timestamp === null || isIsoTimestamp(context.retrieval_timestamp));
  if (!validContext || !Array.isArray(value.claims) || !Array.isArray(value.receipts)) return false;
  if (value.abstention !== null && !isAbstention(value.abstention)) return false;
  if (value.external_model_used !== false) return false;
  if (value.status === 'validated') {
    return value.abstention === null
      && value.claims.length > 0 && value.claims.every(isValidatedNumericalClaim)
      && value.receipts.length > 0 && value.receipts.every(isEvidenceReceipt);
  }
  return value.claims.length === 0 && value.receipts.length === 0
    && (value.status === 'rejected' || isAbstention(value.abstention));
}

async function request<T>(endpoint: string, validate: (value: unknown) => value is T, options?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timeoutId = globalThis.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  const externalSignal = options?.signal;
  const forwardAbort = () => controller.abort(externalSignal?.reason);
  externalSignal?.addEventListener('abort', forwardAbort, { once: true });

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      signal: controller.signal,
      headers: {
        Accept: 'application/json',
        ...(options?.body ? { 'Content-Type': 'application/json' } : {}),
        ...options?.headers,
      },
    });
  } catch (error: unknown) {
    const message = error instanceof Error && error.name === 'AbortError'
      ? 'The request took too long. Try again.'
      : 'The VAYU service could not be reached. Try again when the connection is available.';
    throw new ApiErrorResponse(0, error instanceof Error && error.name === 'AbortError' ? 'REQUEST_TIMEOUT' : 'NETWORK_ERROR', message);
  } finally {
    globalThis.clearTimeout(timeoutId);
    externalSignal?.removeEventListener('abort', forwardAbort);
  }

  if (!response.ok) {
    let code = 'HTTP_ERROR';
    let message = `The request could not be completed (${response.status}).`;
    let details: unknown;
    try {
      const body: unknown = await response.json();
      if (isRecord(body) && isRecord(body.detail)) {
        if (isString(body.detail.code)) code = body.detail.code;
        if (isString(body.detail.message)) message = body.detail.message;
        details = body.detail.provider_reason;
      } else if (isRecord(body) && isRecord(body.error)) {
        if (isString(body.error.code)) code = body.error.code;
        if (isString(body.error.message)) message = body.error.message;
        details = body.error.details;
      }
    } catch {
      // The fixed status message is safe when an error body is not JSON.
    }
    throw new ApiErrorResponse(response.status, code, message, details);
  }

  let body: unknown;
  try {
    body = await response.json();
  } catch {
    throw new ApiErrorResponse(response.status, 'MALFORMED_RESPONSE', 'The service returned an unreadable response.');
  }
  if (!validate(body)) {
    throw new ApiErrorResponse(response.status, 'INVALID_RESPONSE', 'The service returned data that did not match its contract.');
  }
  return body;
}

function isProfileValidation(value: unknown): value is ProfileValidationResponse {
  return isRecord(value)
    && value.schema_version === '1.0'
    && value.valid === true
    && isString(value.locality_id)
    && isString(value.timeline_date)
    && isString(value.timeline_timezone)
    && value.coverage_minutes === 1440
    && Number.isInteger(value.interval_count) && Number(value.interval_count) > 0
    && value.adult_confirmation_required_for_planning === true;
}

export const api = {
  getHealth: (): Promise<HealthResponse> => request('/health', (value): value is HealthResponse => isRecord(value)
    && isString(value.status) && isString(value.app_name) && isString(value.version)
    && isString(value.environment) && isIsoTimestamp(value.timestamp)),
  getReadiness: (): Promise<ReadinessResponse> => request('/ready', (value): value is ReadinessResponse => isRecord(value)
    && isString(value.status) && isRecord(value.checks) && isIsoTimestamp(value.timestamp)),
  getLocalities(): Promise<LocalityContext[]> {
    return request('/localities', (value): value is LocalityContext[] => Array.isArray(value) && value.every(isLocalityContext));
  },
  getObservation(localityId: string, signal?: AbortSignal): Promise<ObservationContext> {
    return request(`/air-quality/${encodeURIComponent(localityId)}/observation`, isObservationContext, { signal });
  },
  getForecast(localityId: string, signal?: AbortSignal): Promise<ForecastContext> {
    return request(`/air-quality/${encodeURIComponent(localityId)}/forecast?hours=24`, isForecastContext, { signal });
  },
  getIndoorActionLibrary(signal?: AbortSignal): Promise<IndoorActionLibraryResponse> {
    return request('/action-library/indoor', isIndoorActionLibrary, { signal });
  },
  validateProfile(payload: ProfileValidationRequest): Promise<ProfileValidationResponse> {
    return request('/profiles/validate', isProfileValidation, { method: 'POST', body: JSON.stringify(payload) });
  },
  generatePlan(payload: PlanGenerationRequest): Promise<PlanResponse> {
    return request('/plans', isPlanResponse, { method: 'POST', body: JSON.stringify(payload) });
  },
  getValidatedClaim(claimId: string): Promise<NumericalClaim> {
    if (!/^clm_[a-f0-9]{24}$/.test(claimId)) {
      return Promise.reject(new ApiErrorResponse(0, 'INVALID_CLAIM_ID', 'This claim reference is invalid.'));
    }
    return request(`/claims/${encodeURIComponent(claimId)}`, (value): value is { schema_version: '1.0'; claim: NumericalClaim } =>
      isRecord(value) && value.schema_version === '1.0' && isValidatedNumericalClaim(value.claim))
      .then((result) => {
        if (result.claim.claim_id !== claimId) {
          throw new ApiErrorResponse(200, 'CLAIM_ID_MISMATCH', 'The service returned a different claim reference.');
        }
        return result.claim;
      });
  },
  getValidatedReceipt(receiptId: string): Promise<EvidenceReceipt> {
    if (!/^rcpt_[a-f0-9]{24}$/.test(receiptId)) {
      return Promise.reject(new ApiErrorResponse(0, 'INVALID_RECEIPT_ID', 'This receipt reference is invalid.'));
    }
    return request(`/receipts/${encodeURIComponent(receiptId)}`, (value): value is { schema_version: '1.0'; receipt: EvidenceReceipt } =>
      isRecord(value) && value.schema_version === '1.0' && isEvidenceReceipt(value.receipt))
      .then((result) => {
        if (result.receipt.receipt_id !== receiptId) {
          throw new ApiErrorResponse(200, 'RECEIPT_ID_MISMATCH', 'The service returned a different evidence reference.');
        }
        return result.receipt;
      });
  },
};
