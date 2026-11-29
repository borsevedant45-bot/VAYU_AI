import type { ReactNode } from 'react';

export type NoticeKind = 'loading' | 'error' | 'unavailable' | 'stale' | 'partial' | 'info';

interface DataNoticeProps {
  kind: NoticeKind;
  title: string;
  children?: ReactNode;
}

export function DataNotice({ kind, title, children }: DataNoticeProps) {
  return (
    <div className={`data-notice notice-${kind}`} role={kind === 'error' ? 'alert' : 'status'} aria-live="polite">
      {kind === 'loading' && <span className="loading-mark" aria-hidden="true" />}
      <div>
        <h3>{title}</h3>
        {children && <div className="notice-detail">{children}</div>}
      </div>
    </div>
  );
}
