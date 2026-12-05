import { useEffect, useState } from 'react';
import { getActivity, getChart } from '../api/client.js';
import StatCard from '../components/StatCard.jsx';
import ModeBanner from '../components/ModeBanner.jsx';
import DataTable from '../components/DataTable.jsx';
import SectionCard from '../components/SectionCard.jsx';
import PageHeader from '../components/PageHeader.jsx';
import NotRun from '../components/NotRun.jsx';
import { Loading, ErrorBox } from '../components/Loader.jsx';
import { WindowSpeedLine, SegmentSpeedBar, CongestionBar } from '../charts/TrafficCharts.jsx';

export default function KafkaTraffic() {
  const [doc, setDoc] = useState(null);
  const [windows, setWindows] = useState([]);
  const [segments, setSegments] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([
      getActivity('kafka'),
      getChart('kafka', 'windows'),
      getChart('kafka', 'segments'),
    ])
      .then(([d, w, s]) => {
        setDoc(d);
        setWindows(w);
        setSegments(s);
      })
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <ErrorBox message={error} />;
  if (!doc) return <Loading what="stream results" />;
  if (doc.status === 'not_run') {
    return (
      <NotRun
        eyebrow="Activity 02 · Real-time messaging"
        title="Kafka traffic stream"
        subtitle="A real Apache Kafka broker with an independent producer and consumer."
        message={doc.message}
        command="docker compose up -d kafka && ./run_activity.sh 2"
      />
    );
  }

  const p = doc.producer || {};
  const c = doc.consumer || {};
  const overall = doc.overall || {};

  return (
    <div>
      <PageHeader
        eyebrow="Activity 02 · Real-time messaging"
        title="Kafka traffic stream"
        subtitle={<>A producer publishes vehicle telemetry to the topic <span className="mono">{doc.topic}</span>; an independent consumer performs tumbling-window aggregation (60 s) and per-segment congestion analysis.</>}
      />

      <ModeBanner mode={doc.mode} detail={doc.mode_detail} />

      <div className="grid cols-4">
        <StatCard label="Events published" value={(p.events_published ?? 0).toLocaleString()} sub={`@ ${(p.throughput_events_per_sec ?? 0).toLocaleString()} events/s`} tone="accent" />
        <StatCard label="Events consumed" value={(c.events_consumed ?? 0).toLocaleString()} sub={`@ ${(c.throughput_events_per_sec ?? 0).toLocaleString()} events/s`} tone="good" />
        <StatCard label="Time windows" value={windows.length} sub={`${c.window_seconds ?? 60} s tumbling`} />
        <StatCard label="Incidents" value={(doc.incidents || []).length} sub={`avg speed ${overall.avg_speed_kmh ?? '–'} km/h`} tone="warn" />
      </div>

      <div className="card">
        <h3>Broker</h3>
        <p className="muted small" style={{ margin: 0, lineHeight: 1.6 }}>
          <span className={`badge ${doc.mode === 'REAL_KAFKA' ? 'real' : 'sim'}`}>{doc.mode}</span>{' '}
          <span className="mono">{doc.broker}</span><br />
          Topic <span className="mono">{doc.topic}</span> ·
          heavy-congestion share {(Number(overall.congested_share || 0) * 100).toFixed(1)}% ·
          source: <span className="mono">traffic_simulator.py → producer.py → consumer.py</span>
        </p>
      </div>

      <div className="card">
        <h3>Average speed per window</h3>
        <WindowSpeedLine data={windows} />
      </div>

      <div className="grid cols-2">
        <SectionCard title="Segment health (avg speed, slowest first)">
          <SegmentSpeedBar data={segments} />
        </SectionCard>
        <SectionCard title="Congestion &amp; incidents per window">
          <CongestionBar data={windows} />
        </SectionCard>
      </div>

      <SectionCard title="Road-segment aggregates">
        <DataTable
          columns={[
            { key: 'road_segment', label: 'Segment' },
            { key: 'events', label: 'Events', numeric: true },
            { key: 'avg_speed_kmh', label: 'Avg km/h', numeric: true },
            { key: 'min_speed_kmh', label: 'Min km/h', numeric: true },
            { key: 'congestion_ratio', label: 'Congested share', numeric: true, format: (v) => `${(Number(v) * 100).toFixed(1)}%` },
            { key: 'incidents', label: 'Incidents', numeric: true },
          ]}
          rows={segments}
          keyPrefix="seg"
        />
      </SectionCard>

      <SectionCard title={`Detected incidents (top ${(doc.incidents || []).length})`}>
        <DataTable
          columns={[
            { key: 'ts', label: 'Timestamp (UTC)', mono: true },
            { key: 'road_segment', label: 'Segment' },
            { key: 'speed_kmh', label: 'Speed km/h', numeric: true },
            { key: 'weather', label: 'Weather' },
            { key: 'severity', label: 'Severity', format: (v) => <span className={`badge ${v === 'critical' ? 'crit' : 'warn'}`}>{v}</span> },
          ]}
          rows={doc.incidents || []}
          keyPrefix="inc"
          empty="No incidents detected."
        />
      </SectionCard>
    </div>
  );
}
