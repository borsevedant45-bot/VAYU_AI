import { useState } from 'react';
import type { NormalizedForecast, NormalizedObservation } from '../../types/air_quality';
import type { LocalityContext, ObservationContext, ForecastContext } from '../../types/golden_path';
import { StatusBadge } from '../layout/StatusBadge';
import { DataNotice } from '../layout/DataNotice';

export type RemoteState<T> =
  | { status: 'loading' }
  | { status: 'error'; message: string; code?: string }
  | { status: 'stale'; message: string }
  | { status: 'unavailable'; message: string }
  | { status: 'cached'; data: T; cachedAt: string }
  | { status: 'available'; data: T };

interface AirQualityPanelProps {
  localities: LocalityContext[];
  selectedLocalityId: string;
  onLocalityChange: (localityId: string) => void;
  observation: RemoteState<ObservationContext>;
  forecast: RemoteState<ForecastContext>;
}

function formatTimestamp(value: string): string {
  const timestamp = new Date(value);
  return Number.isNaN(timestamp.getTime())
    ? 'Timestamp unavailable'
    : new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(timestamp);
}

function readingText(value: number, unit: string): string {
  return `${new Intl.NumberFormat('en-IN', { maximumFractionDigits: 1 }).format(value)} ${unit}`;
}

export function createAirCardText(locality: LocalityContext, context: ObservationContext): string | null {
  const observation = context.observation;
  const pm25 = observation.readings['PM2.5'];
  if (!context.shareability.shareable || !observation.is_live || observation.is_archived_fixture
    || !pm25 || /stale|degraded|invalid/i.test(observation.data_quality_status)) return null;
  return [
    `VAYU air-quality card — ${locality.name} (${locality.zone})`,
    `PM2.5: ${readingText(pm25.value, pm25.unit)}${pm25.averaging_period ? ` · averaging period ${pm25.averaging_period}` : ''}`,
    `Provenance: ${observation.provenance}`,
    `Timestamp: ${formatTimestamp(observation.observation_timestamp)}`,
    `Source: ${observation.source_identity}`,
    context.shareability.attribution ?? '',
    `Licence: ${context.shareability.licence_url ?? ''}`,
    'Value displayed by VAYU with attribution; no household routine or profile is included.',
  ].filter(Boolean).join('\n');
}

function AirCardShare({ locality, context }: { locality: LocalityContext; context: ObservationContext }) {
  const [adultConfirmed, setAdultConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const cardText = createAirCardText(locality, context);
  if (!cardText) return null;
  const shareText = cardText;

  async function shareCard() {
    setBusy(true);
    setFeedback(null);
    try {
      if (typeof navigator.share === 'function') {
        await navigator.share({ title: 'VAYU air-quality card', text: shareText });
        setFeedback('Air card shared. It contains only the selected locality and source context.');
      } else if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(shareText);
        setFeedback('Air card copied. Share it only where you choose.');
      } else {
        setFeedback('Sharing is not available in this browser.');
      }
    } catch (error: unknown) {
      setFeedback(error instanceof Error && error.name === 'AbortError'
        ? 'Sharing was cancelled.'
        : 'The air card could not be shared from this browser.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <aside className="air-card-share" aria-label="Share non-personal air context">
      <p><strong>Shareable air card</strong> · coarse locality, PM2.5, provenance, timestamp and attribution only.</p>
      <label className="adult-confirm">
        <input type="checkbox" checked={adultConfirmed} onChange={(event) => setAdultConfirmed(event.target.checked)} />
        <span>I am an adult and want to share this air context.</span>
      </label>
      <button className="button button-quiet" type="button" disabled={!adultConfirmed || busy} onClick={shareCard}>
        {busy ? 'Preparing share…' : 'Share today’s air card'}
      </button>
      {feedback && <p role="status" className="share-feedback">{feedback}</p>}
    </aside>
  );
}

function ObservationCard({ state, locality }: { state: RemoteState<ObservationContext>; locality?: LocalityContext }) {
  if (state.status === 'loading') return <DataNotice kind="loading" title="Loading current context" />;
  if (state.status === 'error') return <DataNotice kind="error" title="Current context could not be loaded">{state.message}</DataNotice>;
  if (state.status === 'stale') return <DataNotice kind="stale" title="Current context is stale">{state.message}</DataNotice>;
  if (state.status === 'unavailable') return <DataNotice kind="unavailable" title="Current context unavailable">{state.message}</DataNotice>;

  const cached = state.status === 'cached';
  const observation: NormalizedObservation = state.data.observation;
  const pm25 = observation.readings['PM2.5'];
  const stale = /stale/i.test(observation.data_quality_status);
  const content = (
    <>
      {cached && <DataNotice kind="stale" title="Cached observation · stale">
        This saved value is not current. Last cached at {formatTimestamp(state.cachedAt)}; original observation time remains shown below.
      </DataNotice>}
      {stale && <DataNotice kind="stale" title="This observation is marked stale by the provider." />}
      {pm25
        ? <p className="pollutant-reading">{readingText(pm25.value, pm25.unit)}</p>
        : <DataNotice kind="partial" title="PM2.5 is not included in this observation." />}
      {pm25?.averaging_period && <p className="meta-line">Averaging period: {pm25.averaging_period}</p>}
      <dl className="metadata-list">
        <div><dt>Provider</dt><dd>{observation.provider}</dd></div>
        <div><dt>Source</dt><dd>{observation.source_identity}</dd></div>
        <div><dt>{observation.provenance === 'Observed' ? 'Observed at' : 'Modelled at'}</dt><dd>{formatTimestamp(observation.observation_timestamp)}</dd></div>
        <div><dt>Retrieved at</dt><dd>{formatTimestamp(observation.retrieval_timestamp)}</dd></div>
        <div><dt>Spatial resolution</dt><dd>{observation.spatial_resolution}</dd></div>
        <div><dt>Data quality</dt><dd>{observation.data_quality_status}</dd></div>
      </dl>
      {!observation.is_live && <p className="meta-line">This is not a live provider response.</p>}
      {observation.is_archived_fixture && <p className="meta-line">Archived fixture data</p>}
      {!cached && locality && state.data.shareability.shareable && <AirCardShare locality={locality} context={state.data} />}
    </>
  );

  return (
    <article className="air-data-card" aria-labelledby="observation-heading">
      <div className="card-heading-row">
        <h3 id="observation-heading">{cached ? 'Cached observation · stale' : 'Current context'}</h3>
        <StatusBadge label={observation.provenance} />
      </div>
      {content}
    </article>
  );
}

function ForecastCard({ state }: { state: RemoteState<ForecastContext> }) {
  if (state.status === 'loading') return <DataNotice kind="loading" title="Loading hourly forecast" />;
  if (state.status === 'error') return <DataNotice kind="error" title="Forecast could not be loaded">{state.message}</DataNotice>;
  if (state.status === 'stale') return <DataNotice kind="stale" title="Forecast data is stale">{state.message}</DataNotice>;
  if (state.status === 'unavailable') return <DataNotice kind="unavailable" title="Forecast unavailable">{state.message}</DataNotice>;

  const cached = state.status === 'cached';
  const forecast: NormalizedForecast = state.data.forecast;
  const first = forecast.intervals[0];
  const pm25 = first?.readings['PM2.5'];
  const partial = forecast.intervals.length < 24;
  const stale = /stale/i.test(forecast.data_quality_status);
  return (
    <article className="air-data-card" aria-labelledby="forecast-heading">
      {cached && <DataNotice kind="stale" title="Cached forecast · stale">
        This saved forecast is not current. Last cached at {formatTimestamp(state.cachedAt)}; original forecast timestamps remain shown below.
      </DataNotice>}
      <div className="card-heading-row">
        <h3 id="forecast-heading">{cached ? 'Cached forecast · stale' : 'Hourly forecast'}</h3>
        <StatusBadge label="Forecast" />
      </div>
      {stale && <DataNotice kind="stale" title="Forecast data is marked stale." />}
      {partial && <DataNotice kind="partial" title={`Partial coverage: ${forecast.intervals.length} of 24 hourly intervals.`} />}
      {pm25
        ? <p className="pollutant-reading">Next interval PM2.5: {readingText(pm25.value, pm25.unit)}</p>
        : <DataNotice kind="partial" title="The first forecast interval has no PM2.5 reading." />}
      {first && <p className="meta-line">Forecast interval: {formatTimestamp(first.timestamp)}</p>}
      <dl className="metadata-list">
        <div><dt>Provider</dt><dd>{forecast.provider}</dd></div>
        <div><dt>Source</dt><dd>{forecast.source_identity}</dd></div>
        <div><dt>Retrieved at</dt><dd>{formatTimestamp(forecast.retrieval_timestamp)}</dd></div>
        <div><dt>Spatial resolution</dt><dd>{forecast.spatial_resolution}</dd></div>
        <div><dt>Temporal resolution</dt><dd>Hourly intervals</dd></div>
        <div><dt>Data quality</dt><dd>{forecast.data_quality_status}</dd></div>
      </dl>
      {!forecast.is_live && <p className="meta-line">This is not a live provider response.</p>}
      {forecast.is_archived_fixture && <p className="meta-line">Archived fixture data</p>}
    </article>
  );
}

export function AirQualityPanel(props: AirQualityPanelProps) {
  const locality = props.localities.find((item) => item.locality_id === props.selectedLocalityId);
  return (
    <section className="section-block" id="todays-air" aria-labelledby="air-section-title">
      <div className="section-intro">
        <p className="eyebrow">01 · LOCAL CONTEXT</p>
        <h2 id="air-section-title">Today’s air</h2>
        <p>Current and forecast values keep their source and provenance visible.</p>
      </div>

      <div className="locality-bar">
        <label htmlFor="locality-select">Choose a Delhi locality</label>
        <select id="locality-select" value={props.selectedLocalityId} onChange={(event) => props.onLocalityChange(event.target.value)}>
          {props.localities.map((item) => <option key={item.locality_id} value={item.locality_id}>{item.name} · {item.zone}</option>)}
        </select>
      </div>

      {locality && (
        <p className="station-context">
          <strong>Mapped station:</strong> {locality.station.station_name} · station access is not yet verified for direct observations.
        </p>
      )}

      {props.localities.length === 0
        ? <DataNotice kind="unavailable" title="No supported localities are available." />
        : <div className="air-grid">
          <ObservationCard state={props.observation} locality={locality} />
          <ForecastCard state={props.forecast} />
        </div>}

      <div className="context-limits">
        <div><span className="limit-mark" aria-hidden="true">i</span><p><strong>India National AQI:</strong> unavailable. The current API does not provide a complete CPCB multi-pollutant result for this locality.</p></div>
        <div><span className="limit-mark" aria-hidden="true">i</span><p><strong>GRAP:</strong> current status not verified in this view. It is never inferred from AQI.</p></div>
      </div>
    </section>
  );
}
