/**
 * Honest-mode banner: shows whether an activity ran against a REAL service or
 * a clearly-labelled SIMULATION. This disclosure is a project requirement.
 */
export default function ModeBanner({ mode, detail }) {
  const isReal = mode && !String(mode).toUpperCase().includes('SIMULAT');
  const label = isReal ? `Mode: ${mode}` : `Mode: ${mode || 'UNKNOWN'} (simulation)`;
  return (
    <div className={`mode-banner${isReal ? ' real' : ''}`}>
      <span className={`badge ${isReal ? 'real' : 'sim'}`}>{label}</span>
      <div className="mode-detail">{detail}</div>
    </div>
  );
}
