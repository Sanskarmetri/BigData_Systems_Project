import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getOverview } from '../api/client.js';
import StatCard from '../components/StatCard.jsx';
import Icon from '../components/Icon.jsx';
import { Loading, ErrorBox } from '../components/Loader.jsx';

const ROUTES = {
  hive: '/hive',
  kafka: '/kafka',
  flink: '/flink',
  mongo: '/mongo',
  analytics: '/analytics',
};

const META = {
  hive: { icon: 'database', label: 'Hive / HiveQL', tech: 'Batch SQL analytics' },
  kafka: { icon: 'stream', label: 'Apache Kafka', tech: 'Real-time messaging' },
  flink: { icon: 'activity', label: 'Flink semantics', tech: 'Stream processing' },
  mongo: { icon: 'layers', label: 'MongoDB', tech: 'Document database' },
  analytics: { icon: 'cloud', label: 'MapReduce', tech: 'Distributed log analysis' },
};

const PIPELINE = [
  { icon: 'database', title: 'Sources', text: 'Deterministic datasets' },
  { icon: 'activity', title: 'Activities', text: 'Five processing models' },
  { icon: 'shield', title: 'Evidence', text: 'JSON, CSV and transcripts' },
  { icon: 'stream', title: 'FastAPI', text: 'Read-only result API' },
  { icon: 'grid', title: 'Dashboard', text: 'React + Recharts' },
];

function formatDate(value) {
  if (!value) return 'Unknown';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function Dashboard() {
  const [overview, setOverview] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    setError(null);
    getOverview()
      .then(setOverview)
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => { load(); }, [load]);

  if (error) return <ErrorBox message={error} onRetry={load} />;
  if (!overview) return <Loading what="the pipeline overview" />;

  const { summary, activities } = overview;

  return (
    <div className="page">
      <section className="hero">
        <div className="hero-copy">
          <div className="eyebrow">Big Data Systems · CI52 · 2026–2027</div>
          <h1 className="hero-title">Five pipelines. One evidence-backed dashboard.</h1>
          <p className="hero-sub">
            A reproducible tour of batch analytics, real-time messaging, event-time
            stream processing, document databases and distributed log analysis.
            Every number is read from a stored execution result — never invented.
          </p>
          <div className="hero-actions">
            <Link className="button button-primary" to="/hive">
              Explore the pipelines
              <Icon name="arrow" size={16} />
            </Link>
            <a
              className="button button-secondary"
              href="https://github.com/Sanskarmetri/BigData_Systems_Project/blob/main/documentation/architecture.md"
              target="_blank"
              rel="noreferrer"
            >
              Read the architecture
              <Icon name="external" size={15} />
            </a>
          </div>
        </div>

        <aside className="hero-panel" aria-label="Evidence snapshot">
          <div className="hero-panel-head">
            <span>Evidence snapshot</span>
            <span className="badge info">Read-only</span>
          </div>
          <div className="snapshot-count">
            <strong>{summary.ready}<span>/{summary.total}</span></strong>
            <span>activities ready</span>
          </div>
          <div className="snapshot-track" aria-hidden="true">
            {activities.map((act) => (
              <span
                key={act.key}
                className={act.status === 'not_run' ? 'empty' : ''}
                title={`${act.activity}: ${act.status}`}
              />
            ))}
          </div>
          <dl className="snapshot-list">
            <div><dt>Real services</dt><dd>{summary.real}</dd></div>
            <div><dt>Simulated</dt><dd>{summary.simulated}</dd></div>
            <div><dt>Evidence as of</dt><dd>{formatDate(overview.data_as_of)}</dd></div>
          </dl>
        </aside>
      </section>

      <div className="grid cols-4 kpi-grid">
        <StatCard label="Pipelines" value={summary.total} sub="independent activities" tone="accent" icon="grid" />
        <StatCard label="Ready" value={`${summary.ready}/${summary.total}`} sub="stored result files" tone="good" icon="check" />
        <StatCard label="Real services" value={summary.real} sub="Kafka and MongoDB" tone="accent" icon="stream" />
        <StatCard label="Simulated" value={summary.simulated} sub="clearly labelled models" tone="warn" icon="info" />
      </div>

      <div className="section-heading">
        <div>
          <div className="eyebrow">Activity workspace</div>
          <h2>Explore each processing model</h2>
        </div>
        <span className="section-note">Choose a pipeline to inspect its charts, aggregates and stored evidence.</span>
      </div>

      <div className="activity-grid">
        {activities.map((act, index) => {
          const isReal = !String(act.mode).toUpperCase().includes('SIMULAT');
          const notRun = act.status === 'not_run';
          const meta = META[act.key] || { icon: 'grid', label: act.key, tech: '' };
          return (
            <article className={`activity-card${notRun ? ' not-run' : ''}`} key={act.key}>
              <div className="activity-card-top">
                <span className="activity-index">{String(index + 1).padStart(2, '0')}</span>
                <span className="activity-icon" aria-hidden="true"><Icon name={meta.icon} size={20} /></span>
                <span className={`badge ${notRun ? 'info' : isReal ? 'real' : 'sim'}`}>
                  {notRun ? 'not run' : act.mode}
                </span>
              </div>
              <div className="activity-tech">{meta.label} · {meta.tech}</div>
              <h3>{act.activity}</h3>
              <p className="activity-headline">
                {notRun ? act.mode_detail : (act.headline || act.mode_detail)}
              </p>
              <div className="activity-foot">
                <span className="activity-mode" title={act.mode_detail}>
                  {notRun ? 'Run the activity to populate this page.' : act.mode_detail}
                </span>
                <Link to={ROUTES[act.key] || '/'} className="text-link">
                  Open
                  <Icon name="arrow" size={14} />
                </Link>
              </div>
            </article>
          );
        })}
      </div>

      <section className="pipeline-panel" aria-label="Dashboard data flow">
        <div className="pipeline-head">
          <div>
            <div className="eyebrow">Data path</div>
            <h2>From deterministic inputs to a read-only view</h2>
          </div>
          <span className="section-note">The dashboard never recomputes a metric.</span>
        </div>
        <ol className="pipeline-flow">
          {PIPELINE.map((step, i) => (
            <li key={step.title}>
              <span className="pipeline-node" aria-hidden="true"><Icon name={step.icon} size={18} /></span>
              <span className="pipeline-copy">
                <strong>{step.title}</strong>
                <span>{step.text}</span>
              </span>
              {i < PIPELINE.length - 1 ? <span className="pipeline-arrow" aria-hidden="true">→</span> : null}
            </li>
          ))}
        </ol>
      </section>

      <div className="grid cols-2 provenance-grid">
        <section className="card provenance-card">
          <div className="provenance-icon" aria-hidden="true"><Icon name="shield" size={20} /></div>
          <div>
            <h3>Stored evidence, not live processing</h3>
            <p>
              Activity pages read the latest successful run from <span className="mono">Activity_*/results/</span>.
              A missing run returns an explicit <span className="mono">not_run</span> response.
            </p>
            <dl className="meta-list">
              <div><dt>Data as of</dt><dd>{formatDate(overview.data_as_of)}</dd></div>
              <div><dt>API loaded</dt><dd>{formatDate(overview.loaded_at || overview.generated_at)}</dd></div>
            </dl>
          </div>
        </section>
        <section className="card provenance-card">
          <div className="provenance-icon" aria-hidden="true"><Icon name="info" size={20} /></div>
          <div>
            <h3>Honest execution labels</h3>
            <p>
              Kafka and MongoDB ran against real Docker services. Hive, Flink and
              MapReduce are labelled simulations of their programming models.
            </p>
            <div className="legend-inline">
              <span><span className="legend-dot real" /> Real service</span>
              <span><span className="legend-dot sim" /> Simulation</span>
              <span><span className="legend-dot empty" /> Not run</span>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
