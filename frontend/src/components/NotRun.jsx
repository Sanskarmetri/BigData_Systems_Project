import Icon from './Icon.jsx';
import PageHeader from './PageHeader.jsx';

export default function NotRun({ eyebrow, title, subtitle, message, command }) {
  return (
    <div className="page">
      <PageHeader eyebrow={eyebrow} title={title} subtitle={subtitle} />
      <div className="card empty-page">
        <span className="empty-icon" aria-hidden="true"><Icon name="info" size={22} /></span>
        <h2>This activity has not been run yet</h2>
        <p className="muted">{message}</p>
        {command ? <pre className="code">{command}</pre> : null}
        <p className="small muted">
          The dashboard only displays stored evidence. It never fabricates a result.
        </p>
      </div>
    </div>
  );
}
