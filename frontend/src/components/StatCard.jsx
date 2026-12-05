import Icon from './Icon.jsx';

export default function StatCard({ label, value, sub, tone = '', icon = 'activity', hint }) {
  return (
    <div className={`stat${tone ? ` stat-${tone}` : ''}`}>
      <div className="stat-top">
        <span className="stat-label">{label}</span>
        <span className={`stat-icon tone-${tone || 'default'}`} aria-hidden="true">
          <Icon name={icon} size={17} />
        </span>
      </div>
      <div className={`stat-value ${tone}`} title={hint || undefined}>{value}</div>
      {sub ? <div className="stat-sub">{sub}</div> : null}
    </div>
  );
}
