import Icon from './Icon.jsx';

export function Loading({ what = 'results' }) {
  return (
    <div className="loading" role="status" aria-live="polite">
      <span className="sr-only">Loading {what}</span>
      <div className="skeleton skeleton-title" aria-hidden="true" />
      <div className="skeleton-row" aria-hidden="true">
        <div className="skeleton skeleton-card" />
        <div className="skeleton skeleton-card" />
        <div className="skeleton skeleton-card" />
        <div className="skeleton skeleton-card" />
      </div>
      <div className="skeleton skeleton-chart" aria-hidden="true" />
    </div>
  );
}

export function ErrorBox({ message, onRetry }) {
  return (
    <div className="error-box" role="alert">
      <span className="error-icon" aria-hidden="true"><Icon name="alert" size={20} /></span>
      <div>
        <strong>Could not load data.</strong> {message}
        <div className="small error-help">
          Confirm the API is reachable and each activity has produced its result files.
          For local development, start the backend on <span className="mono">127.0.0.1:8000</span>.
        </div>
        {onRetry ? (
          <button type="button" className="button button-secondary button-small" onClick={onRetry}>
            <Icon name="refresh" size={14} />
            Retry
          </button>
        ) : null}
      </div>
    </div>
  );
}

export function Empty({ message = 'No rows.', title = 'Nothing to show yet' }) {
  return (
    <div className="empty" role="status">
      <span className="empty-icon" aria-hidden="true"><Icon name="info" size={20} /></span>
      <strong>{title}</strong>
      <span>{message}</span>
    </div>
  );
}
