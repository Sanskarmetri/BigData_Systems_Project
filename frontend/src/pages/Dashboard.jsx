import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getOverview } from '../api/client.js';
import StatCard from '../components/StatCard.jsx';
import { Loading, ErrorBox } from '../components/Loader.jsx';

const ROUTES = {
  hive: '/hive',
  kafka: '/kafka',
  flink: '/flink',
  mongo: '/mongo',
  analytics: '/analytics',
};

const TECH = {
  hive: 'Apache HiveQL · DuckDB engine',
  kafka: 'Apache Kafka topic streaming',
  flink: 'Apache Flink windowed stream job',
  mongo: 'MongoDB CRUD + aggregations',
  analytics: 'MapReduce-style log analytics',
};

export default function Dashboard() {
  const [overview, setOverview] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    getOverview()
      .then(setOverview)
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <ErrorBox message={error} />;
  if (!overview) return <Loading what="the pipeline overview" />;

  const { summary, activities } = overview;

  return (
    <div>
      <div className="page-head">
        <h1 className="page-title">Big Data Systems — Pipeline Overview</h1>
        <p className="page-sub">
          Five independent big-data activities run on this MacBook and feed a single
          dashboard. Each activity page states honestly whether a <strong>real</strong> service
          or a clearly-labelled <strong>simulation</strong> produced the numbers shown.
        </p>
      </div>

      <div className="grid cols-4">
        <StatCard label="Activities" value={summary.total} sub="independent pipelines" tone="accent" />
        <StatCard label="Executed" value={`${summary.ready}/${summary.total}`} sub="results available" tone="good" />
        <StatCard label="Real services" value={summary.real} sub="live engine behind the run" tone="good" />
        <StatCard label="Simulated" value={summary.simulated} sub="labelled local emulation" tone="warn" />
      </div>

      <div className="grid cols-2">
        {activities.map((act) => {
          const isReal = !String(act.mode).toUpperCase().includes('SIMULAT');
          const notRun = act.status === 'not_run';
          return (
            <div className="card" key={act.key}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, alignItems: 'flex-start' }}>
                <div>
                  <div className="stat-label">{TECH[act.key] || act.activity}</div>
                  <div style={{ fontSize: 17, fontWeight: 700, marginTop: 6 }}>{act.activity}</div>
                </div>
                <span className={`badge ${notRun ? 'info' : isReal ? 'real' : 'sim'}`}>
                  {notRun ? 'not run' : act.mode}
                </span>
              </div>
              <div className="muted small" style={{ marginTop: 10, minHeight: 34, lineHeight: 1.5 }}>
                {notRun ? act.mode_detail : act.headline}
              </div>
              <div style={{ marginTop: 10, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span className="muted small">{act.mode_detail.slice(0, 90)}…</span>
                <Link to={ROUTES[act.key] || '/'}>Open →</Link>
              </div>
            </div>
          );
        })}
      </div>

      <div className="card">
        <h3>Run provenance</h3>
        <p className="muted small" style={{ margin: 0 }}>
          Results generated at <span className="mono">{overview.generated_at}</span> ·
          API: FastAPI on <span className="mono">127.0.0.1:8000</span> ·
          Frontend: React + Vite on <span className="mono">localhost:5173</span>
        </p>
      </div>
    </div>
  );
}
