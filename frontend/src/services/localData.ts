import { isForecastContext, isLocalityContext, isObservationContext } from './api';
import type { LocalityContext, ObservationContext, ForecastContext } from '../types/golden_path';
import type { SessionActionReport } from '../types/actions';
import type { ActivityInterval, HouseholdProfile } from '../types/timeline';

export const PROFILE_SCHEMA_VERSION = 1 as const;
const DATABASE_NAME = 'vayu-local-data';
const DATABASE_VERSION = 1;
const PROFILE_STORE = 'householdProfiles';
const PUBLIC_CONTEXT_STORE = 'publicContext';
const PROFILE_KEY = 'confirmed';
const LOCALITIES_KEY = 'localities';

export interface SavedHouseholdProfile {
  key: typeof PROFILE_KEY;
  schema_version: typeof PROFILE_SCHEMA_VERSION;
  adult_confirmed: true;
  saved_at: string;
  profile: HouseholdProfile;
}

interface StoredLocalities {
  key: typeof LOCALITIES_KEY;
  schema_version: 1;
  saved_at: string;
  localities: LocalityContext[];
}

interface StoredAirContext<T extends ObservationContext | ForecastContext> {
  key: string;
  schema_version: 1;
  kind: 'observation' | 'forecast';
  locality_id: string;
  saved_at: string;
  data: T;
}

export interface OfflineAirContext {
  schema_version: '1.0';
  locality_id: string;
  cached_at: string;
  observation: ObservationContext | null;
  observation_cached_at: string | null;
  forecast: ForecastContext | null;
  forecast_cached_at: string | null;
}

export class LocalDataError extends Error {
  constructor(message = 'Device storage is unavailable. Your routine remains usable for this session.') {
    super(message);
    this.name = 'LocalDataError';
  }
}

type UnknownRecord = Record<string, unknown>;

function isRecord(value: unknown): value is UnknownRecord {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function hasOnlyKeys(value: UnknownRecord, allowed: readonly string[]): boolean {
  return Object.keys(value).every((key) => allowed.includes(key));
}

function isString(value: unknown, maximum = 100): value is string {
  return typeof value === 'string' && value.trim().length > 0 && value.length <= maximum;
}

function isMinute(value: unknown, maximum: number): value is number {
  return Number.isInteger(value) && Number(value) >= 0 && Number(value) <= maximum;
}

function isTimestamp(value: unknown): value is string {
  return typeof value === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/i.test(value)
    && !Number.isNaN(Date.parse(value));
}

const ENVIRONMENTS = new Set(['indoor', 'outdoor', 'commute']);
const CATEGORIES = new Set(['sleep', 'home_routine', 'work_study', 'exercise_leisure', 'commute', 'essential_errands']);
const COMMUTE_MODES = new Set(['walk', 'bicycle', 'two_wheeler', 'auto_rickshaw', 'bus', 'metro', 'car_ac', 'car_non_ac']);
const PRESETS = new Set(['workday', 'home', 'school-household']);

function isTimeWindow(value: unknown): boolean {
  if (!isRecord(value) || !hasOnlyKeys(value, ['start_minute', 'end_minute'])) return false;
  return isMinute(value.start_minute, 1439) && isMinute(value.end_minute, 1440)
    && value.end_minute > value.start_minute;
}

function isActivity(value: unknown): value is ActivityInterval {
  if (!isRecord(value) || !hasOnlyKeys(value, [
    'interval_id', 'start_minute', 'end_minute', 'environment', 'activity_category', 'title', 'is_fixed',
    'feasible_window', 'commute_mode', 'indoor_scenario_id',
  ])) return false;
  if (!isString(value.interval_id, 64) || !isMinute(value.start_minute, 1439)
    || !isMinute(value.end_minute, 1440) || value.end_minute <= value.start_minute
    || typeof value.environment !== 'string' || !ENVIRONMENTS.has(value.environment)
    || typeof value.activity_category !== 'string' || !CATEGORIES.has(value.activity_category)
    || !isString(value.title) || typeof value.is_fixed !== 'boolean') return false;
  if (value.feasible_window != null && !isTimeWindow(value.feasible_window)) return false;
  if (value.commute_mode != null
    && (typeof value.commute_mode !== 'string' || !COMMUTE_MODES.has(value.commute_mode))) return false;
  if (value.indoor_scenario_id != null && !isString(value.indoor_scenario_id, 64)) return false;
  return true;
}

export function isStructuredHouseholdProfile(value: unknown): value is HouseholdProfile {
  if (!isRecord(value) || !hasOnlyKeys(value, [
    'profile_id', 'locality_id', 'station_id', 'persona_preset', 'baseline_schedule',
    'has_indoor_purifier', 'has_combustion_cooking', 'has_combustion_heating',
    'smoking_in_home', 'incense_or_coils_used',
  ])) return false;
  if (value.profile_id !== 'guest-session'
    || typeof value.locality_id !== 'string' || !/^loc_[a-z0-9_]{1,58}$/.test(value.locality_id)
    || (value.station_id != null && !isString(value.station_id, 64))
    || (value.persona_preset != null
      && (typeof value.persona_preset !== 'string' || !PRESETS.has(value.persona_preset)))
    || typeof value.has_indoor_purifier !== 'boolean'
    || typeof value.has_combustion_cooking !== 'boolean'
    || typeof value.has_combustion_heating !== 'boolean'
    || typeof value.smoking_in_home !== 'boolean'
    || typeof value.incense_or_coils_used !== 'boolean') return false;

  const timeline = value.baseline_schedule;
  if (!isRecord(timeline) || !hasOnlyKeys(timeline, ['timeline_id', 'date', 'timezone', 'intervals'])
    || !isString(timeline.timeline_id, 64) || typeof timeline.date !== 'string'
    || !/^\d{4}-\d{2}-\d{2}$/.test(timeline.date)
    || Number.isNaN(Date.parse(`${timeline.date}T00:00:00Z`))
    || (timeline.timezone !== 'Asia/Kolkata' && timeline.timezone !== 'UTC')
    || !Array.isArray(timeline.intervals) || timeline.intervals.length < 1 || timeline.intervals.length > 64
    || !timeline.intervals.every(isActivity)) return false;
  const intervals = timeline.intervals as ActivityInterval[];
  if (new Set(intervals.map((item) => item.interval_id)).size !== intervals.length) return false;
  if (intervals[0].start_minute !== 0 || intervals[intervals.length - 1].end_minute !== 1440) return false;
  return intervals.every((item, index) => index === 0 || intervals[index - 1].end_minute === item.start_minute);
}

export function migrateStoredProfile(value: unknown, now = new Date().toISOString()): SavedHouseholdProfile | null {
  if (!isRecord(value)) return null;
  if (value.schema_version === 0) {
    const legacyProfile = value.profile ?? value;
    if (value.adult_confirmed !== true || !isStructuredHouseholdProfile(legacyProfile)) return null;
    return {
      key: PROFILE_KEY, schema_version: PROFILE_SCHEMA_VERSION, adult_confirmed: true,
      saved_at: isTimestamp(value.saved_at) ? value.saved_at : now,
      profile: legacyProfile,
    };
  }
  if (value.schema_version !== PROFILE_SCHEMA_VERSION || value.key !== PROFILE_KEY
    || value.adult_confirmed !== true || !isTimestamp(value.saved_at)
    || !isStructuredHouseholdProfile(value.profile)) return null;
  if (!hasOnlyKeys(value, ['key', 'schema_version', 'adult_confirmed', 'saved_at', 'profile'])) return null;
  return value as unknown as SavedHouseholdProfile;
}

function isStoredAirContext(value: unknown, kind: 'observation' | 'forecast', localityId: string): boolean {
  if (!isRecord(value) || value.schema_version !== 1 || value.kind !== kind || value.locality_id !== localityId
    || value.key !== `${kind}:${localityId}` || !isTimestamp(value.saved_at)) return false;
  if (kind === 'observation') {
    return isObservationContext(value.data) && isCacheableQuality(value.data.observation.data_quality_status)
      && value.data.observation.is_live && !value.data.observation.is_archived_fixture;
  }
  return isForecastContext(value.data) && isCacheableQuality(value.data.forecast.data_quality_status)
    && value.data.forecast.is_live && !value.data.forecast.is_archived_fixture;
}

function isCacheableQuality(status: string): boolean {
  const normalized = status.trim().toLowerCase();
  return normalized === 'valid' || normalized.startsWith('live provider payload validated;');
}

function requestValue<T>(request: IDBRequest<T>, transaction: IDBTransaction): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    let result: T;
    let requestFinished = false;
    request.onsuccess = () => { result = request.result; requestFinished = true; };
    request.onerror = () => reject(new LocalDataError());
    transaction.oncomplete = () => requestFinished ? resolve(result) : reject(new LocalDataError());
    transaction.onerror = () => reject(new LocalDataError());
    transaction.onabort = () => reject(new LocalDataError());
  });
}

function transactionFinished(transaction: IDBTransaction): Promise<void> {
  return new Promise<void>((resolve, reject) => {
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => reject(new LocalDataError());
    transaction.onabort = () => reject(new LocalDataError());
  });
}

export function createLocalDataStore(factory: IDBFactory | undefined = globalThis.indexedDB) {
  let databasePromise: Promise<IDBDatabase> | null = null;

  function database(): Promise<IDBDatabase> {
    if (!factory || typeof factory.open !== 'function') return Promise.reject(new LocalDataError());
    if (!databasePromise) {
      databasePromise = new Promise<IDBDatabase>((resolve, reject) => {
        const request = factory.open(DATABASE_NAME, DATABASE_VERSION);
        request.onupgradeneeded = () => {
          const db = request.result;
          if (!db.objectStoreNames.contains(PROFILE_STORE)) db.createObjectStore(PROFILE_STORE, { keyPath: 'key' });
          if (!db.objectStoreNames.contains(PUBLIC_CONTEXT_STORE)) db.createObjectStore(PUBLIC_CONTEXT_STORE, { keyPath: 'key' });
        };
        request.onsuccess = () => {
          request.result.onversionchange = () => request.result.close();
          resolve(request.result);
        };
        request.onerror = () => reject(new LocalDataError());
        request.onblocked = () => reject(new LocalDataError());
      });
    }
    return databasePromise;
  }

  async function read(storeName: string, key: string): Promise<unknown> {
    const db = await database();
    const transaction = db.transaction(storeName, 'readonly');
    return requestValue(transaction.objectStore(storeName).get(key), transaction);
  }

  async function write<T extends { key: string }>(storeName: string, value: T): Promise<void> {
    const db = await database();
    const transaction = db.transaction(storeName, 'readwrite');
    await requestValue(transaction.objectStore(storeName).put(value), transaction);
  }

  async function remove(storeName: string, key: string): Promise<void> {
    const db = await database();
    const transaction = db.transaction(storeName, 'readwrite');
    await requestValue(transaction.objectStore(storeName).delete(key), transaction);
  }

  async function cacheAir<T extends ObservationContext | ForecastContext>(
    kind: 'observation' | 'forecast', localityId: string, data: T, savedAt: string,
  ): Promise<boolean> {
    const record: StoredAirContext<T> = {
      key: `${kind}:${localityId}`, schema_version: 1, kind, locality_id: localityId, saved_at: savedAt, data,
    };
    if (!isStoredAirContext(record, kind, localityId)) return false;
    await write(PUBLIC_CONTEXT_STORE, record);
    return true;
  }

  return {
    async getConfirmedProfile(): Promise<SavedHouseholdProfile | null> {
      const raw = await read(PROFILE_STORE, PROFILE_KEY);
      if (raw == null) return null;
      const migrated = migrateStoredProfile(raw);
      if (!migrated) {
        await remove(PROFILE_STORE, PROFILE_KEY);
        return null;
      }
      if (!isRecord(raw) || raw.schema_version !== PROFILE_SCHEMA_VERSION) await write(PROFILE_STORE, migrated);
      return migrated;
    },

    async saveConfirmedProfile(profile: HouseholdProfile, savedAt = new Date().toISOString()): Promise<void> {
      if (!isStructuredHouseholdProfile(profile) || !isTimestamp(savedAt)) {
        throw new LocalDataError('This routine cannot be saved because its structured profile is invalid.');
      }
      await write(PROFILE_STORE, {
        key: PROFILE_KEY, schema_version: PROFILE_SCHEMA_VERSION, adult_confirmed: true, saved_at: savedAt, profile,
      });
    },

    async clearConfirmedProfile(): Promise<void> {
      await remove(PROFILE_STORE, PROFILE_KEY);
    },

    async saveLocalities(localities: LocalityContext[], savedAt = new Date().toISOString()): Promise<void> {
      if (!Array.isArray(localities) || localities.length > 100 || !localities.every(isLocalityContext)
        || !isTimestamp(savedAt)) return;
      await write(PUBLIC_CONTEXT_STORE, {
        key: LOCALITIES_KEY, schema_version: 1, saved_at: savedAt, localities,
      } satisfies StoredLocalities & { key: string });
    },

    async getLocalities(): Promise<LocalityContext[] | null> {
      const raw = await read(PUBLIC_CONTEXT_STORE, LOCALITIES_KEY);
      if (raw == null) return null;
      if (!isRecord(raw) || raw.key !== LOCALITIES_KEY || raw.schema_version !== 1
        || !isTimestamp(raw.saved_at) || !Array.isArray(raw.localities)
        || !raw.localities.every(isLocalityContext)) {
        await remove(PUBLIC_CONTEXT_STORE, LOCALITIES_KEY);
        return null;
      }
      return raw.localities;
    },

    async saveObservation(localityId: string, data: ObservationContext, savedAt = new Date().toISOString()): Promise<boolean> {
      if (!/^loc_[a-z0-9_]{1,58}$/.test(localityId) || !isTimestamp(savedAt)) return false;
      return cacheAir('observation', localityId, data, savedAt);
    },

    async saveForecast(localityId: string, data: ForecastContext, savedAt = new Date().toISOString()): Promise<boolean> {
      if (!/^loc_[a-z0-9_]{1,58}$/.test(localityId) || !isTimestamp(savedAt)) return false;
      return cacheAir('forecast', localityId, data, savedAt);
    },

    async getOfflineAirContext(localityId: string): Promise<OfflineAirContext | null> {
      if (!/^loc_[a-z0-9_]{1,58}$/.test(localityId)) return null;
      const [observationRaw, forecastRaw] = await Promise.all([
        read(PUBLIC_CONTEXT_STORE, `observation:${localityId}`),
        read(PUBLIC_CONTEXT_STORE, `forecast:${localityId}`),
      ]);
      const observationValid = isStoredAirContext(observationRaw, 'observation', localityId);
      const forecastValid = isStoredAirContext(forecastRaw, 'forecast', localityId);
      if (observationRaw != null && !observationValid) await remove(PUBLIC_CONTEXT_STORE, `observation:${localityId}`);
      if (forecastRaw != null && !forecastValid) await remove(PUBLIC_CONTEXT_STORE, `forecast:${localityId}`);
      if (!observationValid && !forecastValid) return null;
      const cachedTimes = [
        observationValid ? (observationRaw as StoredAirContext<ObservationContext>).saved_at : null,
        forecastValid ? (forecastRaw as StoredAirContext<ForecastContext>).saved_at : null,
      ].filter((value): value is string => value !== null).sort();
      return {
        schema_version: '1.0', locality_id: localityId, cached_at: cachedTimes[cachedTimes.length - 1],
        observation: observationValid ? (observationRaw as StoredAirContext<ObservationContext>).data : null,
        observation_cached_at: observationValid ? (observationRaw as StoredAirContext<ObservationContext>).saved_at : null,
        forecast: forecastValid ? (forecastRaw as StoredAirContext<ForecastContext>).data : null,
        forecast_cached_at: forecastValid ? (forecastRaw as StoredAirContext<ForecastContext>).saved_at : null,
      };
    },

    async clearAllLocalData(): Promise<void> {
      const db = await database();
      const transaction = db.transaction([PROFILE_STORE, PUBLIC_CONTEXT_STORE], 'readwrite');
      const done = transactionFinished(transaction);
      transaction.objectStore(PROFILE_STORE).clear();
      transaction.objectStore(PUBLIC_CONTEXT_STORE).clear();
      await done;
    },
  };
}

export function createDataExport(
  profile: HouseholdProfile | null,
  actionReports: SessionActionReport[],
  exportedAt = new Date().toISOString(),
): string {
  const safeProfile = profile && isStructuredHouseholdProfile(profile) ? profile : null;
  const safeReports = actionReports.filter((item) => isRecord(item)
    && /^act_in_[0-9]{3}$/.test(String(item.action_id))
    && item.completion_status === 'User-reported' && isTimestamp(item.reported_at))
    .map((item) => ({
      action_id: item.action_id,
      completion_status: 'User-reported' as const,
      reported_at: item.reported_at,
    }));
  return JSON.stringify({
    export_schema_version: '1.0', exported_at: isTimestamp(exportedAt) ? exportedAt : new Date().toISOString(),
    household_profile: safeProfile,
    action_receipts: safeReports,
    note: 'Action receipt records are User-reported and are not independently verified outcomes.',
  }, null, 2);
}
