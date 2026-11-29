import type { EvidenceReceipt, NumericalClaim, PlanResponse } from '../../types/golden_path';
import type { HouseholdProfile } from '../../types/timeline';
import { ClaimValue } from '../claims/ClaimValue';
import { DataNotice } from '../layout/DataNotice';

interface PlanReviewProps {
  plan: PlanResponse | null;
  profile: HouseholdProfile | null;
  loading: boolean;
  error: string | null;
}

const TRIP_METRICS = ['trip_reduction_low', 'trip_reduction_central', 'trip_reduction_high'];
const DAILY_METRICS = ['daily_reduction_low', 'daily_reduction_central', 'daily_reduction_high'];
const SCENARIO_LABELS = ['Lower scenario', 'Central scenario', 'Upper scenario'];

function getClaim(claims: NumericalClaim[], metric: string): NumericalClaim | undefined {
  return claims.find((claim) => claim.metric === metric);
}

function formatDate(value: string | null): string {
  if (!value) return 'Not provided';
  const date = new Date(`${value}T00:00:00`);
  return Number.isNaN(date.getTime()) ? 'Date unavailable' : new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium' }).format(date);
}

function SafeDetail({ label, value }: { label: string; value: unknown }) {
  if (typeof value !== 'string' || value.trim() === '') return null;
  return <div><dt>{label}</dt><dd>{value}</dd></div>;
}

function EvidenceReceiptCard({ receipt }: { receipt: EvidenceReceipt }) {
  return (
    <details className="receipt-card">
      <summary>Evidence receipt · {receipt.receipt_id}</summary>
      <div className="receipt-body">
        <p>{receipt.reason}</p>
        <dl className="metadata-list">
          <div><dt>Validation</dt><dd>{receipt.validation_status}</dd></div>
          <div><dt>Recommendation</dt><dd>{receipt.recommendation_id}</dd></div>
          <div><dt>Selected action</dt><dd>{receipt.selected_action_id ?? 'No action selected'}</dd></div>
          <div><dt>Action Library IDs</dt><dd>{receipt.action_ids.length ? receipt.action_ids.join(', ') : 'No action selected'}</dd></div>
          <div><dt>Evidence IDs</dt><dd>{receipt.evidence_ids.join(', ')}</dd></div>
          <div><dt>Claim references</dt><dd>{receipt.impact_claim_ids.length ? receipt.impact_claim_ids.join(', ') : 'No impact claims'}</dd></div>
          <div><dt>Source registry version</dt><dd>{receipt.source_registry_version}</dd></div>
          <div><dt>Policy registry version</dt><dd>{receipt.policy_registry_version}</dd></div>
          <div><dt>Provider/source</dt><dd>{receipt.provider} · {receipt.source_identity}</dd></div>
          <div><dt>Retrieved</dt><dd>{new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(receipt.retrieved_at))}</dd></div>
        </dl>

        <h4>Data coverage</h4>
        {receipt.relevant_inputs.length === 0 ? <p>No interval inputs were attached.</p> : (
          <ul className="coverage-list">
            {receipt.relevant_inputs.map((input, index) => {
              const environment = typeof input.environment === 'string' ? input.environment : 'environment not specified';
              const provenance = typeof input.provenance === 'string' ? input.provenance : 'provenance unavailable';
              const pollutant = typeof input.pollutant === 'string' ? input.pollutant : 'pollutant not specified';
              const sourceIds = Array.isArray(input.source_ids) ? input.source_ids.filter((id): id is string => typeof id === 'string') : [];
              return <li key={`${index}-${String(input.start_minute)}`}>
                <strong>{typeof input.start_minute === 'number' ? minuteLabel(input.start_minute) : 'Interval time unavailable'}</strong>
                {' · '}{environment} · {pollutant} · {provenance}
                {typeof input.temporal_support_minutes === 'number' && <> · {input.temporal_support_minutes} minutes represented</>}
                {sourceIds.length > 0 && <span className="coverage-sources"> · Sources: {sourceIds.join(', ')}</span>}
              </li>;
            })}
          </ul>
        )}

        <h4>Sources</h4>
        {receipt.sources.length === 0 ? <p>No sources attached.</p> : (
          <ul className="receipt-list">
            {receipt.sources.map((source) => (
              <li key={source.source_id}>
                <strong>{source.title}</strong> · {source.publisher}
                <dl className="metadata-list compact-list">
                  <SafeDetail label="Source ID" value={source.source_id} />
                  <SafeDetail label="Status" value={source.source_status} />
                  <SafeDetail label="Publication date" value={formatDate(source.publication_date)} />
                  <SafeDetail label="Access reviewed" value={formatDate(source.access_review_date)} />
                  <SafeDetail label="Expires" value={formatDate(source.expires_on)} />
                  <SafeDetail label="Version" value={source.source_version} />
                </dl>
              </li>
            ))}
          </ul>
        )}

        <h4>Policy references</h4>
        {receipt.policy_references.length === 0
          ? <p>No applicable policy references were attached.</p>
          : <ul className="receipt-list">{receipt.policy_references.map((reference, index) => {
            const policyId = typeof reference.policy_id === 'string' ? reference.policy_id : `Policy reference ${index + 1}`;
            return <li key={`${policyId}-${index}`}>
              <strong>{policyId}</strong>
              <dl className="metadata-list compact-list">
                <SafeDetail label="Source ID" value={reference.source_id} />
                <SafeDetail label="Decision" value={reference.decision} />
                <SafeDetail label="Verification" value={reference.verification_status} />
                <SafeDetail label="Rationale" value={reference.reason} />
              </dl>
            </li>;
          })}</ul>}

        {receipt.assumptions.length > 0 && <><h4>Assumptions</h4><ul>{receipt.assumptions.map((item, index) => <li key={`${index}-${item}`}>{item}</li>)}</ul></>}
        {receipt.limitations.length > 0 && <><h4>Limitations</h4><ul>{receipt.limitations.map((item, index) => <li key={`${index}-${item}`}>{item}</li>)}</ul></>}
      </div>
    </details>
  );
}

function MetricGroup({ title, claims, metrics }: { title: string; claims: NumericalClaim[]; metrics: string[] }) {
  const rows = metrics.map((metric, index) => ({ claim: getClaim(claims, metric), label: SCENARIO_LABELS[index] }));
  if (rows.every((row) => !row.claim)) return <DataNotice kind="unavailable" title={`${title} unavailable`} />;
  return (
    <article className="metric-card">
      <h4>{title}</h4>
      <p className="microcopy">Concentration-time exposure proxy · separate from a full-day estimate</p>
      <dl className="metric-list">
        {rows.map(({ claim, label }) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{claim ? <ClaimValue claimId={claim.claim_id} label={label} /> : 'Not provided'}</dd>
          </div>
        ))}
      </dl>
      {rows.find((row) => row.claim)?.claim && (
        <p className="method-line">
          {rows.find((row) => row.claim)?.claim?.calculation_method} · {rows.find((row) => row.claim)?.claim?.calculation_version}
        </p>
      )}
    </article>
  );
}

export function PlanReview({ plan, profile, loading, error }: PlanReviewProps) {
  const claims = plan?.claims ?? [];
  return (
    <section className="section-block" id="plan-and-impact" aria-labelledby="plan-heading">
      <div className="section-intro">
        <p className="eyebrow">03 · PLAN, IMPACT & EVIDENCE</p>
        <h2 id="plan-heading">Your plan and what-if review</h2>
        <p>Recommendations and impact numbers appear only when the backend validates their claims and evidence.</p>
      </div>

      {profile && (
        <article className="routine-summary" aria-labelledby="baseline-heading">
          <div className="card-heading-row">
            <div><p className="eyebrow">CONFIRMED BASELINE</p><h3 id="baseline-heading">Your 24-hour day</h3></div>
            <span className="status-pill status-neutral">24-hour profile</span>
          </div>
          <div className="baseline-timeline">
            {profile.baseline_schedule.intervals.map((activity) => {
              const width = ((activity.end_minute - activity.start_minute) / 1440) * 100;
              return <div
                key={activity.interval_id}
                className={`timeline-segment environment-${activity.environment} ${activity.is_fixed ? 'segment-fixed' : 'segment-adjustable'}`}
                style={{ width: `${width}%` }}
                title={`${activity.title}: ${activity.start_minute}–${activity.end_minute}`}
              />;
            })}
          </div>
          <ul className="baseline-list">
            {profile.baseline_schedule.intervals.map((activity) => (
              <li key={activity.interval_id}>
                <span className={`activity-mark environment-${activity.environment}`} aria-hidden="true" />
                <span>{activity.title}</span>
                <span>{minuteLabel(activity.start_minute)}–{minuteLabel(activity.end_minute)}</span>
                <span className="commitment-text">{activity.is_fixed ? 'Fixed commitment' : 'Adjustable'}</span>
              </li>
            ))}
          </ul>
          <p className="microcopy">The current plan API does not return a proposed timeline. No schedule change is implied unless an explicit validated alternative is returned.</p>
        </article>
      )}

      {loading && <DataNotice kind="loading" title="Validating routine and requesting plan" />}
      {error && <DataNotice kind="error" title="Plan request could not be completed">{error}</DataNotice>}
      {!loading && !error && !plan && <DataNotice kind="info" title="Confirm your reviewed routine to request a plan." />}

      {plan && (
        <article className="plan-result" aria-labelledby="plan-result-heading">
          <div className="card-heading-row">
            <h3 id="plan-result-heading">Assessment result</h3>
            <span className={`status-pill status-${plan.status}`}>{statusLabel(plan.status)}</span>
          </div>
          <p className="plan-explanation">{plan.explanation}</p>
          <dl className="metadata-list plan-context">
            <div><dt>Data status</dt><dd>{plan.data_context.freshness_state} · {plan.data_context.data_quality_status}</dd></div>
            {plan.data_context.provenance && <div><dt>Provenance</dt><dd>{plan.data_context.provenance}</dd></div>}
            {plan.data_context.provider && <div><dt>Provider</dt><dd>{plan.data_context.provider}</dd></div>}
            {plan.data_context.source_identity && <div><dt>Source</dt><dd>{plan.data_context.source_identity}</dd></div>}
            {plan.data_context.spatial_resolution && <div><dt>Spatial resolution</dt><dd>{plan.data_context.spatial_resolution}</dd></div>}
            {plan.data_context.retrieval_timestamp && <div><dt>Retrieved</dt><dd>{new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(plan.data_context.retrieval_timestamp))}</dd></div>}
            <div><dt>External model</dt><dd>{plan.external_model_used ? 'Used' : 'Not used'}</dd></div>
          </dl>

          {plan.abstention && (
            <div className="abstention-box">
              <h4>Why the planner stopped</h4>
              <ul>{plan.abstention.reasons.map((reason, index) => <li key={`${index}-${reason}`}>{reason}</li>)}</ul>
              <p className="microcopy">No impact estimate or action was produced because one or more required inputs could not be verified.</p>
            </div>
          )}

          {plan.status === 'validated' && (
            <div className="impact-lab">
              <div className="impact-heading"><div><p className="eyebrow">WHAT-IF / IMPACT LAB</p><h3>Validated impact claims</h3></div><span className="status-pill status-validated">Claims validated</span></div>
              <p className="microcopy">Values below are read from validated backend claim IDs. The concentration-time proxy is not inhaled dose or a medical outcome.</p>
              <div className="metric-grid">
                <MetricGroup title="Trip-level reduction" claims={claims} metrics={TRIP_METRICS} />
                <MetricGroup title="Full-day reduction" claims={claims} metrics={DAILY_METRICS} />
              </div>
              {plan.receipts.some((receipt) => receipt.relevant_inputs.length > 0) && (
                <p className="microcopy">Input coverage is itemized in the attached evidence receipts; no missing interval is filled by the interface.</p>
              )}
            </div>
          )}

          <section className="receipts-section" aria-labelledby="receipts-heading">
            <h3 id="receipts-heading">Evidence receipts</h3>
            {plan.receipts.length === 0
              ? <DataNotice kind="unavailable" title="No validated receipt is available for this result." />
              : <div className="receipt-list">{plan.receipts.map((receipt) => <EvidenceReceiptCard key={receipt.receipt_id} receipt={receipt} />)}</div>}
          </section>
        </article>
      )}
    </section>
  );
}

function minuteLabel(value: number): string {
  const hour = value === 1440 ? 24 : Math.floor(value / 60);
  const minute = value === 1440 ? 0 : value % 60;
  return `${hour.toString().padStart(2, '0')}:${minute.toString().padStart(2, '0')}`;
}

function statusLabel(status: PlanResponse['status']): string {
  switch (status) {
    case 'validated': return 'Validated plan';
    case 'abstained': return 'Abstained';
    case 'unavailable': return 'Unavailable';
    case 'rejected': return 'Response rejected';
  }
}
