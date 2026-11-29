interface PrivacyControlsProps {
  canSave: boolean;
  hasExportData: boolean;
  hasSavedProfile: boolean;
  hasUnsavedChanges: boolean;
  actionReceiptCount: number;
  savedAt: string | null;
  busy: boolean;
  message: string | null;
  onSave: () => void;
  onDownload: () => void;
  onClearProfile: () => void;
  onDeleteAll: () => void;
  onClearActionReceipts: () => void;
}

function savedTime(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'time unavailable'
    : new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(date);
}

export function PrivacyControls(props: PrivacyControlsProps) {
  return (
    <section className="section-block privacy-section" aria-labelledby="privacy-heading">
      <div className="section-intro">
        <p className="eyebrow">ON THIS DEVICE</p>
        <h2 id="privacy-heading">Your data and privacy</h2>
        <p>A confirmed structured routine can stay in this browser only. VAYU does not upload it for storage. Planning requests still go to the backend only after adult confirmation.</p>
      </div>
      <div className="privacy-card">
        <p className="privacy-saved-state">
          {props.hasSavedProfile
            ? `${props.hasUnsavedChanges ? 'The current routine has changes that are not saved. ' : ''}A confirmed routine is saved on this device${props.savedAt ? ` · ${savedTime(props.savedAt)}` : ''}. Review it before planning.`
            : 'No household routine is saved on this device.'}
        </p>
        <div className="privacy-actions" aria-label="Local data controls">
          <button className="button button-primary" type="button" disabled={!props.canSave || props.busy} onClick={props.onSave}>
            Save confirmed routine on this device
          </button>
          <button className="button button-quiet" type="button" disabled={!props.hasExportData || props.busy} onClick={props.onDownload}>
            Download my data
          </button>
          <button className="button button-quiet" type="button" disabled={!props.hasSavedProfile || props.busy} onClick={props.onClearProfile}>
            Clear saved household profile
          </button>
          <button className="button button-danger" type="button" disabled={props.busy} onClick={props.onDeleteAll}>
            Delete my data from this device
          </button>
          {props.actionReceiptCount > 0 && (
            <button className="button button-quiet" type="button" disabled={props.busy} onClick={props.onClearActionReceipts}>
              Clear session action receipts ({props.actionReceiptCount})
            </button>
          )}
        </div>
        <p className="microcopy">Action receipts are temporary User-reported session notes and are not independently verified. Cached air context is public context, labelled stale while offline.</p>
        {props.message && <p className="privacy-feedback" role="status" aria-live="polite">{props.message}</p>}
      </div>
    </section>
  );
}
