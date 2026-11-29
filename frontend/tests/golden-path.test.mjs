import assert from 'node:assert/strict';
import { after, before, test } from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

let vite;
let api;
let validators;
let ApiErrorResponse;
let AirQualityPanel;
let createAirCardText;
let DataNotice;
let PlanReview;
let RoutineEditor;
let createPresetActivities;
let IndoorActionPanel;

before(async () => {
  // SSR module loading only: disable HMR so parallel test files do not contend for the HMR port.
  vite = await createServer({ server: { middlewareMode: true, hmr: false }, appType: 'custom' });
  ({ api, ApiErrorResponse } = await vite.ssrLoadModule('/src/services/api.ts'));
  validators = await vite.ssrLoadModule('/src/services/api.ts');
  ({ AirQualityPanel, createAirCardText } = await vite.ssrLoadModule('/src/components/air/AirQualityPanel.tsx'));
  ({ DataNotice } = await vite.ssrLoadModule('/src/components/layout/DataNotice.tsx'));
  ({ PlanReview } = await vite.ssrLoadModule('/src/components/planner/PlanReview.tsx'));
  ({ RoutineEditor, createPresetActivities } = await vite.ssrLoadModule('/src/components/planner/RoutineEditor.tsx'));
  ({ IndoorActionPanel } = await vite.ssrLoadModule('/src/components/planner/IndoorActionPanel.tsx'));
});

after(async () => { await vite?.close(); });

const locality = {
  schema_version: '1.0', locality_id: 'loc_delhi_central', name: 'Central Delhi', zone: 'Central',
  station: { station_id: 'station-central', station_name: 'Central station', coordinates: { latitude: 28.6, longitude: 77.2 }, access_status: 'unavailable_until_verified' },
};

const observation = {
  provider: 'Controlled test provider', source_identity: 'fixture dataset', station_id: null,
  station_name: null, locality_id: locality.locality_id, coordinates: null,
  observation_timestamp: '2026-11-25T08:00:00+05:30', retrieval_timestamp: '2026-11-25T03:00:00Z',
  readings: { 'PM2.5': { pollutant: 'PM2.5', value: 42, unit: 'µg/m³', averaging_period: '1h', sub_index: null, status: null } },
  provenance: 'Observed', spatial_resolution: 'monitoring station', data_quality_status: 'valid', is_live: false, is_archived_fixture: true,
};
const unshareableFixture = { shareable: false, reason: 'not_live' };
const indoorAction = {
  action_id: 'act_in_004', category: 'indoor', trigger: 'AQI >= 101',
  preconditions: ['Household uses incense or coils.'], exclusions: [], safety_flags: ['indoor_source_reduction'],
  evidence: [{ source_id: 'src_massey_2012', title: 'Residential indoor and outdoor PM study', publisher: 'Journal',
    url: 'https://example.org/source', licence_terms: 'Academic reference', review_status: 'source-checked' }],
  english_text: 'Avoid burning incense and coils indoors.', hindi_text: 'घर के अंदर अगरबत्ती न जलाएं।',
  review_status: 'source-checked', review_date: '2026-11-24', current_applicability: 'not_assessed',
};

const forecast = {
  provider: 'Controlled forecast provider', source_identity: 'forecast product', coordinates: { latitude: 28.6, longitude: 77.2 },
  retrieval_timestamp: '2026-11-25T03:00:00Z', spatial_resolution: '11 km grid', intervals: [{
    timestamp: '2026-11-25T04:00:00Z', readings: observation.readings, provenance: 'Forecast',
  }], data_quality_status: 'valid', is_live: false, is_archived_fixture: true,
};

const validatedClaim = {
  claim_id: 'clm_0123456789abcdef01234567', metric: 'trip_reduction_central', value: 12.5, unit: 'percent',
  calculation_method: 'deterministic scenario comparison', calculation_version: 'v1', baseline_id: 'baseline-1', proposed_id: 'proposed-1',
  source_ids: ['source-1'], provenance: ['observed'], source_timestamps: ['2026-11-25T03:00:00Z'],
  retrieval_timestamp: '2026-11-25T03:00:00Z', calculated_at: '2026-11-25T03:01:00Z', averaging_periods_minutes: [60],
  assumption_ids: [], status: 'available', validation_status: 'validated', is_fixture: false,
};

const abstention = {
  configuration_version: 'policy-v1', reason_codes: ['DATA_UNAVAILABLE'],
  reasons: ['Required data is unavailable.'], abstained: true,
};

const plan = {
  schema_version: '1.0', status: 'abstained', explanation: 'A deterministic abstention.', abstention,
  data_context: { locality_id: locality.locality_id, provider: null, source_identity: null, spatial_resolution: null,
    temporal_resolution_minutes: null, retrieval_timestamp: null, freshness_state: 'unavailable', data_quality_status: 'unavailable',
    provenance: null, is_live: false, is_fixture: false },
  claims: [], receipts: [], external_model_used: false,
};

function mockJson(body, status = 200) {
  globalThis.fetch = async () => new Response(JSON.stringify(body), {
    status, headers: { 'Content-Type': 'application/json' },
  });
}

test('accepts locality and normalized observation contracts', async () => {
  mockJson([locality]);
  assert.deepEqual(await api.getLocalities(), [locality]);
  mockJson({ schema_version: '1.0', status: 'available', observation, shareability: unshareableFixture });
  assert.equal((await api.getObservation(locality.locality_id)).observation.readings['PM2.5'].value, 42);
  mockJson({ schema_version: '1.0', status: 'available', forecast });
  assert.equal((await api.getForecast(locality.locality_id)).forecast.intervals[0].provenance, 'Forecast');
  mockJson({ schema_version: '1.0', library_version: '1.0.0', actions: [indoorAction] });
  assert.equal((await api.getIndoorActionLibrary()).actions[0].action_id, 'act_in_004');
});

test('rejects unsafe or unsupported action-library response entries', async () => {
  mockJson({ schema_version: '1.0', library_version: '1.0.0', actions: [{ ...indoorAction, action_id: 'act_out_001' }] });
  await assert.rejects(api.getIndoorActionLibrary(), (error) => error.code === 'INVALID_RESPONSE');
  mockJson({ schema_version: '1.0', library_version: '1.0.0', actions: [{
    ...indoorAction, evidence: [{ ...indoorAction.evidence[0], url: 'javascript:alert(1)' }],
  }] });
  await assert.rejects(api.getIndoorActionLibrary(), (error) => error.code === 'INVALID_RESPONSE');
});

test('rejects malformed and missing external data at the API boundary', async () => {
  mockJson({ locality_id: locality.locality_id });
  await assert.rejects(api.getLocalities(), (error) => error instanceof ApiErrorResponse && error.code === 'INVALID_RESPONSE');
  mockJson({ schema_version: '1.0', status: 'available', observation: { ...observation, readings: {} }, shareability: unshareableFixture });
  assert.equal((await api.getObservation(locality.locality_id)).observation.readings['PM2.5'], undefined);
  mockJson({ schema_version: '1.0', status: 'available', observation: { ...observation, readings: { PM2_5: observation.readings['PM2.5'] } }, shareability: unshareableFixture });
  await assert.rejects(api.getObservation(locality.locality_id), (error) => error.code === 'INVALID_RESPONSE');
  mockJson({ schema_version: '1.0', status: 'available', observation,
    shareability: { shareable: true, reason: 'approved_source_terms', source_id: 'src_open_meteo_data_license',
      attribution: 'Open-Meteo', licence_url: 'javascript:alert(1)' } });
  await assert.rejects(api.getObservation(locality.locality_id), (error) => error.code === 'INVALID_RESPONSE');
});

test('maps stale provider errors without turning them into measurements', async () => {
  mockJson({ detail: { code: 'STALE_OBSERVATION', message: 'Observation is stale.' } }, 503);
  await assert.rejects(api.getObservation(locality.locality_id), (error) => error.code === 'STALE_OBSERVATION' && error.status === 503);
  const markup = renderToStaticMarkup(React.createElement(AirQualityPanel, {
    localities: [locality], selectedLocalityId: locality.locality_id, onLocalityChange() {},
    observation: { status: 'stale', message: 'Observation is stale.' },
    forecast: { status: 'unavailable', message: 'Forecast not configured.' },
  }));
  assert.match(markup, /Current context is stale/);
  assert.match(markup, /Forecast unavailable/);
});

test('keeps observed and modelled timestamps distinct in the air panel', () => {
  const renderAir = (provenance) => renderToStaticMarkup(React.createElement(AirQualityPanel, {
    localities: [locality], selectedLocalityId: locality.locality_id, onLocalityChange() {},
    observation: { status: 'available', data: { schema_version: '1.0', status: 'available', observation: { ...observation, provenance }, shareability: unshareableFixture } },
    forecast: { status: 'loading' },
  }));
  assert.match(renderAir('Observed'), /Observed at/);
  assert.match(renderAir('Modelled'), /Modelled at/);
});

test('air-card content requires a shareable live context and excludes household profile data', () => {
  const context = {
    schema_version: '1.0', status: 'available', observation: {
      ...observation, is_live: true, is_archived_fixture: false,
      data_quality_status: 'live provider payload validated; modelled current',
    },
    shareability: {
      shareable: true, reason: 'approved_source_terms', source_id: 'src_open_meteo_data_license',
      attribution: 'Data: Open-Meteo Air Quality API / CAMS Global', licence_url: 'https://open-meteo.com/en/license',
    },
  };
  const card = createAirCardText(locality, context);
  assert.match(card, /PM2\.5: 42 µg\/m³/);
  assert.match(card, /Provenance: Observed/);
  assert.match(card, /Source: fixture dataset/);
  assert.doesNotMatch(card, /profile_id|activity-\d+/i);
  assert.equal(createAirCardText(locality, { ...context, shareability: unshareableFixture }), null);
});

test('accepts deterministic abstention and rejects a success-shaped unsupported plan', async () => {
  mockJson(plan);
  assert.equal((await api.generatePlan({})).status, 'abstained');
  mockJson({ ...plan, status: 'validated', abstention: null, claims: [], receipts: [] });
  await assert.rejects(api.generatePlan({}), (error) => error.code === 'INVALID_RESPONSE');
});

test('rejects claims with invalid units, fixture provenance or non-finite values', () => {
  assert.equal(validators.isValidatedNumericalClaim(validatedClaim), true);
  assert.equal(validators.isValidatedNumericalClaim({ ...validatedClaim, unit: 'µg·h/m³' }), false);
  assert.equal(validators.isValidatedNumericalClaim({ ...validatedClaim, source_ids: ['fixture:local'] }), false);
  assert.equal(validators.isValidatedNumericalClaim({ ...validatedClaim, value: Number.NaN }), false);
});

test('retrieves only a validated claim envelope and rejects malformed claims', async () => {
  mockJson({ schema_version: '1.0', claim: validatedClaim });
  assert.equal((await api.getValidatedClaim(validatedClaim.claim_id)).value, 12.5);
  mockJson({ schema_version: '1.0', claim: { ...validatedClaim, claim_id: 'clm_1123456789abcdef01234567' } });
  await assert.rejects(api.getValidatedClaim(validatedClaim.claim_id), (error) => error.code === 'CLAIM_ID_MISMATCH');
  mockJson({ schema_version: '1.0', claim: { ...validatedClaim, validation_status: 'rejected' } });
  await assert.rejects(api.getValidatedClaim(validatedClaim.claim_id), (error) => error.code === 'INVALID_RESPONSE');
});

test('renders loading/error states as text and escapes hostile API strings', () => {
  const loading = renderToStaticMarkup(React.createElement(DataNotice, { kind: 'loading', title: 'Loading context' }));
  const error = renderToStaticMarkup(React.createElement(DataNotice, { kind: 'error', title: 'Request failed', children: '<script>alert(1)</script>' }));
  assert.match(loading, /Loading context/);
  assert.match(error, /role="alert"/);
  assert.match(error, /&lt;script&gt;alert\(1\)&lt;\/script&gt;/);
  assert.doesNotMatch(error, /<script>/);
  const hostilePlan = { ...plan, explanation: '<img src=x onerror=alert(1)>' };
  const safeMarkup = renderToStaticMarkup(React.createElement(PlanReview, { plan: hostilePlan, profile: null, loading: false, error: null }));
  assert.match(safeMarkup, /&lt;img src=x onerror=alert\(1\)&gt;/);
  assert.doesNotMatch(safeMarkup, /<img/);
});

test('routine editor exposes semantic labels and a confirmation gate', () => {
  const activities = createPresetActivities('workday');
  const markup = renderToStaticMarkup(React.createElement(RoutineEditor, {
    activities, selectedPreset: 'workday', canRequest: true, adultConfirmed: false,
    submitting: false, feedback: null, onPresetChange() {}, onActivitiesChange() {},
    onAdultConfirmedChange() {}, onSubmit() {},
  }));
  assert.match(markup, /<h2[^>]*id="routine-heading"/);
  assert.match(markup, /<caption>Editable activities in the 24-hour routine<\/caption>/);
  assert.match(markup, /Start time for block 1/);
  assert.match(markup, /I am an adult and have reviewed these times/);
  assert.match(markup, /<button[^>]*disabled=""/);
});

test('indoor action screen labels applicability and session reports safely', () => {
  const loadingMarkup = renderToStaticMarkup(React.createElement(IndoorActionPanel, {
    catalog: { status: 'available', data: { schema_version: '1.0', library_version: '1.0.0', actions: [indoorAction] } },
    reports: [{ action_id: indoorAction.action_id, completion_status: 'User-reported', reported_at: '2026-11-25T03:00:00Z' }],
    onReport() {}, onRemoveReport() {}, onClearReports() {},
  }));
  assert.match(loadingMarkup, /Indoor concentration estimates are unavailable/);
  assert.match(loadingMarkup, /Unvalidated/);
  assert.match(loadingMarkup, /Current applicability has not been assessed/);
  assert.match(loadingMarkup, /Completion status: User-reported/);
  assert.match(loadingMarkup, /not independently verified/);
  assert.doesNotMatch(loadingMarkup, /\d+(?:\.\d+)?\s*µg\/m³/);
});
