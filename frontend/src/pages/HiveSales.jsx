import { useEffect, useState } from 'react';
import { getActivity, getChart, getHiveQueries } from '../api/client.js';
import StatCard from '../components/StatCard.jsx';
import ModeBanner from '../components/ModeBanner.jsx';
import DataTable from '../components/DataTable.jsx';
import SectionCard from '../components/SectionCard.jsx';
import PageHeader from '../components/PageHeader.jsx';
import NotRun from '../components/NotRun.jsx';
import { Loading, ErrorBox } from '../components/Loader.jsx';
import { CategoryBar, MonthlyRevenueLine, RegionBar, ChannelPie } from '../charts/SalesCharts.jsx';

function toRows(columns, rows) {
  return (rows || []).map((row) =>
    Object.fromEntries((columns || []).map((col, i) => [col, row[i]]))
  );
}

export default function HiveSales() {
  const [doc, setDoc] = useState(null);
  const [queries, setQueries] = useState([]);
  const [charts, setCharts] = useState({ category: [], monthly: [], region: [], channel: [] });
  const [error, setError] = useState(null);
  const [openId, setOpenId] = useState(null);

  useEffect(() => {
    Promise.all([
      getActivity('hive'),
      getHiveQueries(),
      getChart('hive', 'category'),
      getChart('hive', 'monthly'),
      getChart('hive', 'region'),
      getChart('hive', 'channel'),
    ])
      .then(([d, q, category, monthly, region, channel]) => {
        setDoc(d);
        setQueries(q);
        setCharts({ category, monthly, region, channel });
      })
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <ErrorBox message={error} />;
  if (!doc) return <Loading what="Hive results" />;
  if (doc.status === 'not_run') {
    return (
      <NotRun
        eyebrow="Activity 01 · Batch analytics"
        title="Hive sales analysis"
        subtitle="HiveQL over a retail star schema, with a clearly labelled DuckDB execution layer."
        message={doc.message}
        command="./run_activity.sh 1"
      />
    );
  }

  const analytical = queries.filter((q) => q.kind !== 'ddl');
  const timings = doc.timings || {};

  return (
    <div>
      <PageHeader
        eyebrow="Activity 01 · Batch analytics"
        title="Hive sales analysis"
        subtitle={<>Analytical queries written in HiveQL (<span className="mono">{doc.source_file}</span>) over an external table loaded from CSV — revenue trends, top products, star-schema join and window-function ranking.</>}
      ></PageHeader>

      <ModeBanner mode={doc.mode} detail={doc.mode_detail} />

      <div className="grid cols-4">
        <StatCard label="HiveQL queries" value={doc.totals?.queries_executed ?? analytical.length} sub={`${doc.totals?.ddl_tables ?? 0} external tables`} tone="accent" />
        <StatCard label="Result rows" value={doc.totals?.result_rows ?? 0} sub="across all queries" tone="good" />
        <StatCard label="Query time" value={`${(timings.total_queries_ms ?? 0).toFixed(1)} ms`} sub={`slowest ${(timings.slowest_query_ms ?? 0).toFixed(1)} ms`} />
        <StatCard label="Failed" value={doc.totals?.queries_failed ?? 0} sub="statements that errored" tone={doc.totals?.queries_failed ? 'danger' : 'good'} />
      </div>

      <div className="card">
        <h3>Execution engine</h3>
        <p className="muted small" style={{ margin: 0, lineHeight: 1.6 }}>
          <span className="badge info">{doc.engine}</span><br />
          Script: <span className="mono">{doc.source_file}</span><br />
          Dataset:{' '}
          {Object.entries(doc.dataset || {}).map(([name, info]) => (
            <span key={name} className="mono">
              {name} ({info.rows} rows){' '}
            </span>
          ))}
        </p>
      </div>

      <div className="grid cols-2">
        <SectionCard title="Revenue by category (Q1)">
          <CategoryBar data={charts.category} />
        </SectionCard>
        <SectionCard title="Monthly revenue trend (Q2)">
          <MonthlyRevenueLine data={charts.monthly} />
        </SectionCard>
        <SectionCard title="Revenue by region (Q4)">
          <RegionBar data={charts.region} />
        </SectionCard>
        <SectionCard title="Revenue share by channel (Q7 · INSERT OVERWRITE DIRECTORY)">
          <ChannelPie data={charts.channel} />
        </SectionCard>
      </div>

      <SectionCard title={`Query results (${analytical.length} statements)`}>
        {analytical.map((q) => {
          const isOpen = openId === q.id;
          const rows = toRows(q.columns, q.rows);
          return (
            <div className="query-item" key={q.id}>
              <button
                type="button"
                className="query-head"
                onClick={() => setOpenId(isOpen ? null : q.id)}
                aria-expanded={isOpen}
                aria-controls={`query-body-${q.id}`}
              >
                <span className="query-id">{q.id}</span>
                <span className="query-title">{q.title}</span>
                <span className="muted small">{q.row_count} rows</span>
                <span className="badge info">{q.execution_time_ms.toFixed(2)} ms</span>
                <span className="muted" aria-hidden="true">{isOpen ? '▾' : '▸'}</span>
              </button>
              {isOpen && (
                <div className="query-body" id={`query-body-${q.id}`}>
                  <pre className="code">{q.sql}</pre>
                  {q.duckdb_sql && q.duckdb_sql !== q.sql && (
                    <>
                      <div className="muted small" style={{ marginTop: 8 }}>
                        Translated statement executed on the embedded engine:
                      </div>
                      <pre className="code">{q.duckdb_sql}</pre>
                    </>
                  )}
                  <div style={{ marginTop: 12 }}>
                    <DataTable
                      columns={(q.columns || []).map((c) => ({
                        key: c,
                        label: c,
                        numeric: rows.length > 0 && typeof rows[0][c] === 'number',
                      }))}
                      rows={rows}
                      keyPrefix={q.id}
                      empty="No rows returned."
                    />
                  </div>
                  {q.output_file && (
                    <div className="muted small" style={{ marginTop: 8 }}>
                      Saved to <span className="mono">{q.output_file}</span>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </SectionCard>
    </div>
  );
}
