import { useState } from 'react';
import type { IndoorActionLibraryItem, IndoorActionLibraryResponse, SessionActionReport } from '../../types/actions';
import type { RemoteState } from '../air/AirQualityPanel';
import { DataNotice } from '../layout/DataNotice';

interface IndoorActionPanelProps {
  catalog: RemoteState<IndoorActionLibraryResponse>;
  reports: SessionActionReport[];
  onReport: (action: IndoorActionLibraryItem) => void;
  onRemoveReport: (actionId: string) => void;
  onClearReports: () => void;
}

function formatDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? 'Report time unavailable'
    : new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(date);
}

function IndoorActionCard({
  action,
  report,
  onReport,
  onRemoveReport,
}: {
  action: IndoorActionLibraryItem;
  report?: SessionActionReport;
  onReport: () => void;
  onRemoveReport: () => void;
}) {
  const [conditionsConfirmed, setConditionsConfirmed] = useState(false);
  const safetyWarning = action.safety_flags.some((flag) => /combustion|carbon_monoxide|ozone/i.test(flag));

  return (
    <article className="indoor-action-card">
      <div className="action-card-topline">
        <span className="status-pill status-neutral">Source-checked library entry</span>
        <code>{action.action_id}</code>
      </div>
      <p className="action-copy">{action.english_text}</p>
      <p className="action-trigger"><strong>Library trigger:</strong> {action.trigger}</p>
      <p className="action-applicability">Current applicability has not been assessed. The app has no complete National AQI or indoor-scenario result.</p>

      {safetyWarning && (
        <DataNotice kind="partial" title="Read the safety conditions before acting.">
          This entry has a combustion, carbon-monoxide, or air-cleaner safety flag. Follow its listed precautions and never reduce necessary ventilation while unvented combustion is active.
        </DataNotice>
      )}

      <details className="action-details">
        <summary>Preconditions, exclusions and evidence</summary>
        <div>
          <h4>Preconditions</h4>
          {action.preconditions.length ? <ul>{action.preconditions.map((item, index) => <li key={`${index}-${item}`}>{item}</li>)}</ul> : <p>None listed.</p>}
          <h4>Exclusions</h4>
          {action.exclusions.length ? <ul>{action.exclusions.map((item, index) => <li key={`${index}-${item}`}>{item}</li>)}</ul> : <p>None listed.</p>}
          <h4>Safety flags</h4>
          {action.safety_flags.length ? <ul>{action.safety_flags.map((item) => <li key={item}>{item.replaceAll('_', ' ')}</li>)}</ul> : <p>None listed.</p>}
          <h4>Evidence references</h4>
          <ul className="action-evidence-list">
            {action.evidence.map((source) => (
              <li key={source.source_id}>
                <strong>{source.title}</strong> · {source.publisher} · {source.source_id}
                <div><a href={source.url} target="_blank" rel="noopener noreferrer">Open source</a> · {source.licence_terms}</div>
                <span className="microcopy">Registry review: source-checked</span>
              </li>
            ))}
          </ul>
          <details className="language-detail"><summary>हिन्दी निर्देश</summary><p lang="hi">{action.hindi_text}</p></details>
        </div>
      </details>

      {report ? (
        <div className="action-report-box">
          <p><strong>Completion status: User-reported</strong></p>
          <p>Reported {formatDate(report.reported_at)}. This temporary report is not independently verified and does not establish a pollution or health effect.</p>
          <button className="button button-quiet button-small" type="button" onClick={onRemoveReport}>Remove session report</button>
        </div>
      ) : (
        <div className="action-report-controls">
          <label className="adult-confirm action-confirmation">
            <input type="checkbox" checked={conditionsConfirmed} onChange={(event) => setConditionsConfirmed(event.target.checked)} />
            <span>I am an adult and checked that these conditions and safety notes fit this action.</span>
          </label>
          <button className="button button-quiet" type="button" disabled={!conditionsConfirmed} onClick={onReport}>
            I report this action as completed
          </button>
        </div>
      )}
    </article>
  );
}

export function IndoorActionPanel({ catalog, reports, onReport, onRemoveReport, onClearReports }: IndoorActionPanelProps) {
  const reportedByAction = new Map(reports.map((report) => [report.action_id, report]));

  return (
    <section className="section-block" id="indoor-actions" aria-labelledby="indoor-actions-heading">
      <div className="section-intro">
        <p className="eyebrow">04 · REVIEWED HOUSEHOLD ACTIONS</p>
        <h2 id="indoor-actions-heading">Indoor action library</h2>
        <p>Source-checked library entries are shown with their triggers, conditions, exclusions and evidence. They are not personalized recommendations.</p>
      </div>

      <DataNotice kind="unavailable" title="Indoor concentration estimates are unavailable.">
        The indoor scenario registry has no reviewed factors. The household-adjusted indoor model is Unvalidated; no indoor PM2.5 or exposure estimate is calculated here.
      </DataNotice>

      {catalog.status === 'loading' && <DataNotice kind="loading" title="Loading reviewed indoor actions" />}
      {catalog.status === 'error' && <DataNotice kind="error" title="The action library could not be loaded">{catalog.message}</DataNotice>}
      {catalog.status === 'stale' && <DataNotice kind="stale" title="Action library freshness is unknown">{catalog.message}</DataNotice>}
      {catalog.status === 'unavailable' && <DataNotice kind="unavailable" title="Reviewed actions are unavailable">{catalog.message}</DataNotice>}
      {catalog.status === 'available' && (catalog.data.actions.length === 0
        ? <DataNotice kind="unavailable" title="No eligible source-checked indoor actions are available." />
        : <div className="indoor-action-grid">
          {catalog.data.actions.map((action) => (
            <IndoorActionCard
              key={action.action_id}
              action={action}
              report={reportedByAction.get(action.action_id)}
              onReport={() => onReport(action)}
              onRemoveReport={() => onRemoveReport(action.action_id)}
            />
          ))}
        </div>)}

      <section className="session-reports" aria-labelledby="session-reports-heading">
        <div className="card-heading-row"><div><h3 id="session-reports-heading">Session action reports</h3><p className="microcopy">Temporary browser-session records. Refreshing or leaving this page clears them.</p></div>
          {reports.length > 0 && <button className="button button-quiet button-small" type="button" onClick={onClearReports}>Clear session reports</button>}
        </div>
        {reports.length === 0
          ? <p className="microcopy">No user-reported actions recorded in this session.</p>
          : <p className="microcopy">{reports.length} action report{reports.length === 1 ? '' : 's'} · all completion statuses are User-reported, never Verified.</p>}
      </section>
    </section>
  );
}
