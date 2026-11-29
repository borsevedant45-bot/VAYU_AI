import assert from 'node:assert/strict';
import { after, before, test } from 'node:test';
import fs from 'node:fs';
import vm from 'node:vm';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

let vite;
let localData;
let AirQualityPanel;
let OfflineStatus;
let fakeFactory;

before(async () => {
  // SSR module loading only: disable HMR so parallel test files do not contend for the HMR port.
  vite = await createServer({ server: { middlewareMode: true, hmr: false }, appType: 'custom' });
  localData = await vite.ssrLoadModule('/src/services/localData.ts');
  ({ AirQualityPanel } = await vite.ssrLoadModule('/src/components/air/AirQualityPanel.tsx'));
  ({ OfflineStatus } = await vite.ssrLoadModule('/src/components/layout/OfflineStatus.tsx'));
});

after(async () => { await vite?.close(); });

const locality = {
  schema_version: '1.0', locality_id: 'loc_delhi_central', name: 'Central Delhi', zone: 'Central',
  station: { station_id: 'site_0145', station_name: 'Central station',
    coordinates: { latitude: 28.6, longitude: 77.2 }, access_status: 'unavailable_until_verified' },
};

const profile = {
  profile_id: 'guest-session', locality_id: locality.locality_id, station_id: locality.station.station_id,
  persona_preset: 'workday', baseline_schedule: {
    timeline_id: 'guest-baseline', date: '2026-11-25', timezone: 'Asia/Kolkata',
    intervals: [{ interval_id: 'activity-1', start_minute: 0, end_minute: 1440,
      environment: 'indoor', activity_category: 'home_routine', title: 'Home routine', is_fixed: false }],
  }, has_indoor_purifier: false, has_combustion_cooking: false, has_combustion_heating: false,
  smoking_in_home: false, incense_or_coils_used: false,
};

const observation = {
  schema_version: '1.0', status: 'available', shareability: { shareable: false, reason: 'not_live' },
  observation: {
    provider: 'Open-Meteo', source_identity: 'Open-Meteo Air Quality API / CAMS Global',
    station_id: null, station_name: null, locality_id: locality.locality_id, coordinates: null,
    observation_timestamp: '2026-11-25T08:00:00+05:30', retrieval_timestamp: '2026-11-25T03:00:00Z',
    readings: { 'PM2.5': { pollutant: 'PM2.5', value: 42, unit: 'µg/m³', averaging_period: '1h', sub_index: null, status: null } },
    provenance: 'Modelled', spatial_resolution: 'CAMS Global model grid',
    data_quality_status: 'valid', is_live: true, is_archived_fixture: false,
  },
};

class FakeRequest {}

class FakeTransaction {
  constructor(database, stores) {
    this.database = database;
    this.stores = stores;
    this.pending = 0;
    this.completionQueued = false;
  }

  objectStore(name) {
    assert.ok(this.stores.includes(name));
    const rows = this.database.stores.get(name);
    const request = (action) => {
      const result = new FakeRequest();
      this.pending += 1;
      setTimeout(() => {
        try {
          result.result = action();
          result.onsuccess?.({ target: result });
        } catch (error) {
          result.error = error;
          result.onerror?.({ target: result });
        } finally {
          this.pending -= 1;
          if (this.pending === 0 && !this.completionQueued) {
            this.completionQueued = true;
            setTimeout(() => this.oncomplete?.(), 0);
          }
        }
      }, 0);
      return result;
    };
    return {
      get: (key) => request(() => rows.get(key)),
      put: (record) => request(() => { rows.set(record.key, structuredClone(record)); return record.key; }),
      delete: (key) => request(() => rows.delete(key)),
      clear: () => request(() => rows.clear()),
    };
  }
}

class FakeDatabase {
  constructor() { this.stores = new Map(); }
  get objectStoreNames() { return { contains: (name) => this.stores.has(name) }; }
  createObjectStore(name) { this.stores.set(name, new Map()); return {}; }
  transaction(names) { return new FakeTransaction(this, Array.isArray(names) ? names : [names]); }
  close() {}
}

class FakeIndexedDbFactory {
  databases = new Map();
  open(name) {
    const request = new FakeRequest();
    setTimeout(() => {
      let database = this.databases.get(name);
      const oldVersion = database ? 1 : 0;
      if (!database) {
        database = new FakeDatabase();
        this.databases.set(name, database);
        request.result = database;
        request.transaction = {};
        request.onupgradeneeded?.({ oldVersion, newVersion: 1, target: request });
      }
      request.result = database;
      request.onsuccess?.({ target: request });
    }, 0);
    return request;
  }
  seed(databaseName, storeName, key, value) {
    const database = this.databases.get(databaseName) ?? new FakeDatabase();
    this.databases.set(databaseName, database);
    if (!database.stores.has(storeName)) database.stores.set(storeName, new Map());
    database.stores.get(storeName).set(key, structuredClone(value));
  }
}

before(() => { fakeFactory = new FakeIndexedDbFactory(); });

test('confirmed profile survives a new store instance and retains only the structured profile', async () => {
  const firstPage = localData.createLocalDataStore(fakeFactory);
  await firstPage.saveConfirmedProfile(profile, '2026-11-25T03:10:00Z');

  const reloadedPage = localData.createLocalDataStore(fakeFactory);
  const saved = await reloadedPage.getConfirmedProfile();
  assert.equal(saved.profile.locality_id, locality.locality_id);
  assert.equal(saved.adult_confirmed, true);
  assert.equal(saved.schema_version, localData.PROFILE_SCHEMA_VERSION);
  assert.equal(JSON.stringify(saved).includes('raw_text'), false);
});

test('profile migration accepts the supported legacy envelope and rejects incompatible or malformed data', () => {
  const migrated = localData.migrateStoredProfile({ schema_version: 0, profile, adult_confirmed: true });
  assert.equal(migrated.schema_version, localData.PROFILE_SCHEMA_VERSION);
  assert.equal(migrated.profile.locality_id, locality.locality_id);
  assert.equal(localData.migrateStoredProfile({ schema_version: 99, profile, adult_confirmed: true }), null);
  assert.equal(localData.migrateStoredProfile({ schema_version: 0, profile: { ...profile, raw_text: 'private routine' }, adult_confirmed: true }), null);
});

test('corrupt saved profiles are discarded and do not prevent the guest flow', async () => {
  fakeFactory.seed('vayu-local-data', 'householdProfiles', 'confirmed', {
    key: 'confirmed', schema_version: 99, adult_confirmed: true, profile,
  });
  const store = localData.createLocalDataStore(fakeFactory);
  assert.equal(await store.getConfirmedProfile(), null);
  assert.equal(fakeFactory.databases.get('vayu-local-data').stores.get('householdProfiles').has('confirmed'), false);
});

test('data export includes saved structured data and session-only receipts without raw text', () => {
  const exported = JSON.parse(localData.createDataExport(profile, [
    { action_id: 'act_in_004', completion_status: 'User-reported', reported_at: '2026-11-25T03:00:00Z' },
  ], '2026-11-25T03:10:00Z'));
  assert.equal(exported.export_schema_version, '1.0');
  assert.equal(exported.household_profile.locality_id, locality.locality_id);
  assert.equal(exported.action_receipts[0].completion_status, 'User-reported');
  assert.equal(JSON.stringify(exported).includes('raw_text'), false);
});

test('delete my data removes profile, locality cache, and air context records', async () => {
  const store = localData.createLocalDataStore(fakeFactory);
  await store.saveConfirmedProfile(profile);
  await store.saveLocalities([locality]);
  assert.equal(await store.saveObservation(locality.locality_id, observation), true);
  await store.clearAllLocalData();
  assert.equal(await store.getConfirmedProfile(), null);
  assert.equal(await store.getLocalities(), null);
  assert.equal(await store.getOfflineAirContext(locality.locality_id), null);
  const db = fakeFactory.databases.get('vayu-local-data');
  assert.equal(db.stores.get('householdProfiles').size, 0);
  assert.equal(db.stores.get('publicContext').size, 0);
});

test('clear household profile removes only the profile record', async () => {
  const store = localData.createLocalDataStore(fakeFactory);
  await store.saveConfirmedProfile(profile);
  await store.saveLocalities([locality]);
  await store.clearConfirmedProfile();
  assert.equal(await store.getConfirmedProfile(), null);
  assert.equal((await store.getLocalities())?.[0].locality_id, locality.locality_id);
});

test('fixtures and malformed air contexts are never persisted as offline current data', async () => {
  const store = localData.createLocalDataStore(fakeFactory);
  assert.equal(await store.saveObservation(locality.locality_id, {
    ...observation, observation: { ...observation.observation, is_live: false, is_archived_fixture: true },
  }), false);
  assert.equal(await store.saveObservation(locality.locality_id, {
    ...observation, observation: { ...observation.observation, data_quality_status: 'unknown' },
  }), false);
  assert.equal(await store.saveObservation(locality.locality_id, { ...observation, observation: { readings: {} } }), false);
  assert.equal(await store.getOfflineAirContext(locality.locality_id), null);
});

test('validated live provider quality labels are cached for explicitly stale offline use', async () => {
  const store = localData.createLocalDataStore(fakeFactory);
  const liveObservation = {
    ...observation,
    observation: {
      ...observation.observation,
      data_quality_status: 'live provider payload validated; modelled current',
    },
  };
  const forecast = {
    schema_version: '1.0', status: 'available', forecast: {
      provider: 'Open-Meteo', source_identity: 'Open-Meteo Air Quality API / CAMS Global',
      coordinates: { latitude: 28.6, longitude: 77.2 }, retrieval_timestamp: '2026-11-25T03:00:00Z',
      spatial_resolution: 'CAMS Global model grid',
      intervals: [{ timestamp: '2026-11-25T08:00:00+05:30', readings: observation.observation.readings, provenance: 'Forecast' }],
      data_quality_status: 'live provider payload validated; model forecast', is_live: true, is_archived_fixture: false,
    },
  };

  assert.equal(await store.saveObservation(locality.locality_id, liveObservation, '2026-11-25T03:10:00Z'), true);
  assert.equal(await store.saveForecast(locality.locality_id, forecast, '2026-11-25T03:11:00Z'), true);
  const cached = await store.getOfflineAirContext(locality.locality_id);
  assert.equal(cached.observation.observation.data_quality_status, 'live provider payload validated; modelled current');
  assert.equal(cached.forecast.forecast.data_quality_status, 'live provider payload validated; model forecast');
  assert.equal(cached.cached_at, '2026-11-25T03:11:00Z');
});

test('cached air values render only with an explicit stale offline label and original provenance time', () => {
  const forecast = { status: 'unavailable', message: 'No forecast connection.' };
  const markup = renderToStaticMarkup(React.createElement(AirQualityPanel, {
    localities: [locality], selectedLocalityId: locality.locality_id, onLocalityChange() {},
    observation: { status: 'cached', data: observation, cachedAt: '2026-11-25T03:10:00Z' }, forecast,
  }));
  assert.match(markup, /Cached observation · stale/);
  assert.match(markup, /Last cached at/);
  assert.match(markup, /Modelled at/);
  assert.doesNotMatch(markup, /Shareable air card/);
});

test('offline status includes the last cache time and does not call it current', () => {
  const markup = renderToStaticMarkup(React.createElement(OfflineStatus, {
    online: false, lastAirUpdate: '2026-11-25T03:10:00Z',
  }));
  assert.match(markup, /Offline\./);
  assert.match(markup, /Last cached/);
  assert.doesNotMatch(markup, /Air context last updated/);
});

test('service worker never intercepts API responses and falls back to the cached shell offline', async () => {
  const source = fs.readFileSync(new URL('../public/service-worker.js', import.meta.url), 'utf8');
  const handlers = {};
  let precachedAssets = [];
  const cachedShell = new Response('<main>VAYU offline shell</main>', { status: 200 });
  const cachedAsset = new Response('console.log("cached shell asset");', {
    status: 200, headers: { 'Content-Type': 'text/javascript', Vary: 'Origin' },
  });
  const cache = {
    addAll: async (assets) => { precachedAssets = assets; },
    keys: async () => [],
    delete: async () => true,
    match: async (request, options = {}) => {
      const url = typeof request === 'string' ? request : request.url;
      if (url.endsWith('/') || url.endsWith('/index.html')) return cachedShell;
      if (url.endsWith('/assets/app.js') && options.ignoreVary === true) return cachedAsset;
      return undefined;
    },
  };
  const scope = {
    location: { origin: 'https://vayu.test' },
    addEventListener: (name, handler) => { handlers[name] = handler; },
    skipWaiting: async () => {},
    clients: { claim: async () => {} },
    caches: { open: async () => cache, keys: async () => ['vayu-shell-v1'], delete: async () => true, match: async () => undefined },
  };
  vm.runInNewContext(source, {
    self: scope, caches: scope.caches, URL, Request, Response,
    fetch: async (url) => {
      if (url === '/precache-manifest.json') return new Response(JSON.stringify({
        schema_version: 1,
        assets: ['/', '/index.html', '/assets/app.js', '/api/v1/plans', 'https://other.test/private'],
      }), { status: 200 });
      throw new Error('offline');
    },
  });

  let installFinished;
  handlers.install({ waitUntil: (promise) => { installFinished = promise; } });
  await installFinished;
  assert.deepEqual(Array.from(precachedAssets), ['/', '/index.html', '/assets/app.js']);

  let apiHandled = false;
  handlers.fetch({
    request: new Request('https://vayu.test/api/v1/plans', { method: 'GET' }),
    respondWith() { apiHandled = true; },
  });
  assert.equal(apiHandled, false);

  let assetResponse;
  handlers.fetch({
    request: {
      method: 'GET', url: 'https://vayu.test/assets/app.js', mode: 'cors',
      headers: new Headers({ origin: 'https://vayu.test' }),
    },
    respondWith(promise) { assetResponse = promise; },
  });
  assert.match(await (await assetResponse).text(), /cached shell asset/);

  let shellResponse;
  handlers.fetch({
    request: { method: 'GET', url: 'https://vayu.test/unknown-route', mode: 'navigate' },
    respondWith(promise) { shellResponse = promise; },
  });
  assert.match(await (await shellResponse).text(), /VAYU offline shell/);
});
