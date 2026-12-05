import { useEffect, useState } from 'react';
import { getActivity, getChart, getAnalyticsHourly } from '../api/client.js';
import StatCard from '../components/StatCard.jsx';
import ModeBanner from '../components/ModeBanner.jsx';
import DataTable from '../components/DataTable.jsx';
import SectionCard from '../components/SectionCard.jsx';
import PageHeader from '../components/PageHeader.jsx';
import NotRun from '../components/NotRun.jsx';
import { Loading, ErrorBox } from '../components/Loader.jsx';
import { HourlyArea, StatusPie, TopPagesBar, UserAgentBar } from '../charts/LogCharts.jsx';

export default function CloudAnalytics() {
  const [doc, setDoc] = useState(null);
  const [hourly, setHourly] = useState([]);
  const [status, setStatus] = useState([]);
  const [topPages, setTopPages] = useState([]);
  const [userAgents, setUserAgents] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([
      getActivity('analytics'),
      getAnalyticsHourly(),
      getChart('analytics', 'status'),
      getChart('analytics', 'top_pages'),
      getChart('analytics', 'user_agents'),
    ])
      .then(([d, h, s, p, u]) => {
        setDoc(d);
        setHourly(h);
        setStatus(s);
        setTopPages(p);
        setUserAgents(u);
      })
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <ErrorBox message={error} />;
  if (!doc) return <Loading what="log analytics results" />;
  if (doc.status === 'not_run') {
    return (
      <NotRun
        eyebrow="Activity 05 · Distributed log analysis"
        title="Cloud log analytics"
        subtitle="A local multiprocessing implementation of map, shuffle and reduce."
        message={doc.message}
        command="./run_activity.sh 5"
      />
    );
  }

  const totals = doc.totals || {};
  const mr = doc.mapreduce || {};
  const dataset = doc.dataset || {};

  return (
    <div>
      <PageHeader
        eyebrow="Activity 05 · Distributed log analysis"
        title="Cloud log analytics"
        subtitle={<>Seven days of web-server access logs ({(dataset.rows ?? 0).toLocaleString()} lines) analysed with a MapReduce-style pipeline: map workers emit intermediate key/value pairs, the shuffle groups them, reducers aggregate.</>}
      />

      <ModeBanner mode={doc.mode} detail={doc.mode_detail} />

      <div className="grid cols-4">
        <StatCard label="Requests" value={(totals.requests ?? 0).toLocaleString()} sub={`from ${totals.unique_ips ?? 0} IPs`} tone="accent" />
        <StatCard label="Data served" value={`${totals.gb_served ?? 0} GB`} sub={`${(totals.avg_response_bytes ?? 0).toLocaleString()} B/req`} tone="good" />
        <StatCard label="Error rate" value={`${totals.error_rate_pct ?? 0}%`} sub={`${(totals.errors ?? 0).toLocaleString()} 4xx/5xx`} tone={(totals.error_rate_pct ?? 0) > 5 ? 'warn' : 'good'} />
        <StatCard label="Bot share" value={`${totals.bot_share_pct ?? 0}%`} sub={`${totals.api_share_pct ?? 0}% API traffic`} />
      </div>

      <div className="card">
        <h3>MapReduce execution</h3>
        <div className="kpi-row">
          <span className="kpi"><b>{mr.mappers ?? 1}</b> mapper workers</span>
          <span className="kpi"><b>{(mr.intermediate_records ?? 0).toLocaleString()}</b> intermediate pairs</span>
          <span className="kpi"><b>{mr.reducers ?? 1}</b> reducer</span>
          <span className="kpi">map <b>{mr.map_ms ?? 0} ms</b></span>
          <span className="kpi">shuffle+reduce <b>{mr.shuffle_reduce_ms ?? 0} ms</b></span>
          <span className="kpi">total <b>{mr.wall_time_ms ?? 0} ms</b></span>
        </div>
        <p className="muted small" style={{ margin: '6px 0 0', lineHeight: 1.6 }}>
          Framework: <span className="mono">{mr.framework}</span> — sample intermediate
          pairs saved in <span className="mono">results/mapreduce_intermediate_sample.json</span>
        </p>
      </div>

      <div className="card">
        <h3>Requests &amp; errors per hour</h3>
        <HourlyArea data={hourly} />
      </div>

      <div className="grid cols-2">
        <SectionCard title="HTTP status distribution">
          <StatusPie data={status} />
        </SectionCard>
        <SectionCard title="Top user-agent families">
          <UserAgentBar data={userAgents} />
        </SectionCard>
      </div>

      <SectionCard title="Most requested pages">
        <TopPagesBar data={topPages} />
      </SectionCard>

      <SectionCard title="Top source IPs">
        <DataTable
          columns={[
            { key: 'ip', label: 'IP', mono: true },
            { key: 'requests', label: 'Requests', numeric: true },
            { key: 'errors', label: 'Errors', numeric: true },
            { key: 'error_rate', label: 'Error rate', numeric: true, format: (v) => `${v}%` },
          ]}
          rows={doc.top_ips || []}
          keyPrefix="ip"
        />
      </SectionCard>

      <SectionCard title={`Flagged anomalies (${(doc.anomalies || []).length})`}>
        <DataTable
          columns={[
            { key: 'ip', label: 'IP', mono: true },
            { key: 'failed_requests', label: 'Failed requests', numeric: true },
            { key: 'total_requests', label: 'Total requests', numeric: true },
            { key: 'note', label: 'Assessment' },
          ]}
          rows={doc.anomalies || []}
          keyPrefix="anom"
          empty="No suspicious IPs flagged."
        />
        {doc.error_peak && (
          <p className="muted small" style={{ marginBottom: 0 }}>
            Error peak hour: <span className="mono">{doc.error_peak.hour}</span> with{' '}
            {doc.error_peak.errors} errors / {doc.error_peak.requests} requests
            {doc.error_peak.errors > 0 ? ' (deployment-window 5xx burst)' : ''}.
          </p>
        )}
      </SectionCard>
    </div>
  );
}
