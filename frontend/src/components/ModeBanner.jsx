import Icon from './Icon.jsx';

/**
 * Honest-mode banner: shows whether an activity ran against a REAL service or
 * a clearly-labelled SIMULATION. This disclosure is a project requirement.
 */
export default function ModeBanner({ mode, detail }) {
  const isReal = mode && !String(mode).toUpperCase().includes('SIMULAT');
  const label = isReal ? `Real service · ${mode}` : `Simulation · ${mode || 'UNKNOWN'}`;

  return (
    <div className={`mode-banner${isReal ? ' real' : ''}`}>
      <span className="mode-icon" aria-hidden="true">
        <Icon name={isReal ? 'check' : 'info'} size={18} />
      </span>
      <div className="mode-copy">
        <span className={`badge ${isReal ? 'real' : 'sim'}`}>{label}</span>
        <div className="mode-detail">{detail}</div>
      </div>
      <span className="mode-source">
        <Icon name="shield" size={13} />
        stored result
      </span>
    </div>
  );
}
