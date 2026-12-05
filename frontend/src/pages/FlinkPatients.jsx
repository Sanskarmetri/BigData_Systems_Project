import { useEffect, useMemo, useState } from 'react';
import { getActivity, getChart, getFlinkAlerts } from '../api/client.js';
import StatCard from '../components/StatCard.jsx';
import ModeBanner from '../components/ModeBanner.jsx';
import DataTable from '../components/DataTable.jsx';
import SectionCard from '../components/SectionCard.jsx';
import PageHeader from '../components/PageHeader.jsx';
import NotRun from '../components/NotRun.jsx';
import { Loading, ErrorBox } from '../components/Loader.jsx';
import { AlertsByTypeBar, SeverityPie, PatientVitalsLine } from '../charts/PatientCharts.jsx';

export default function FlinkPatients() {
  const [doc, setDoc] = useState(null);
  const [byType, setByType] = useState([]);
  const [bySeverity, setBySeverity] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [error, setError] = useState(null);
  const [patient, setPatient] = useState('');
  const [severity, setSeverity] = useState('all');

  useEffect(() => {
    Promise.all([
      getActivity('flink'),
      getChart('flink', 'alerts_by_type'),
      getChart('flink', 'alerts_by_severity'),
      getFlinkAlerts(),
    ])
      .then(([d, t, s, a]) => {
        setDoc(d);
        setByType(t);
        setBySeverity(s);
        setAlerts(a);
        const patients = [...new Set((d.window_stats || []).map((w) => w.patient_id))].sort();
        if (patients.length) setPatient(patients[0]);
      })
      .catch((err) => setError(err.message));
  }, []);

  const patientWindows = useMemo(
    () => (doc?.window_stats || []).filter((w) => w.patient_id === patient),
    [doc, patient]
  );

  const filteredAlerts = useMemo(
    () => (severity === 'all' ? alerts : alerts.filter((a) => a.severity === severity)),
    [alerts, severity]
  );

  if (error) return <ErrorBox message={error} />;
  if (!doc) return <Loading what="Flink job results" />;
  if (doc.status === 'not_run') {
    return (
      <NotRun
        eyebrow="Activity 03 · Stream processing"
        title="Flink patient monitoring"
        subtitle="Keyed event-time windows, watermarks and clinical alert rules."
        message={doc.message}
        command="./run_activity.sh 3"
      />
    );
  }

  const stream = doc.stream || {};
  const patients = [...new Set((doc.window_stats || []).map((w) => w.patient_id))].sort();

  return (
    <div>
      <PageHeader
        eyebrow="Activity 03 · Stream processing"
        title="Flink patient monitoring"
        subtitle={<>Streaming vital signs processed by a keyed, event-time windowed job: <span className="mono">{doc.job_name}</span> — {doc.window?.type} {doc.window?.size_sec} s windows fire when the watermark passes the window end, then clinical alert rules evaluate each closed window.</>}
      />

      <ModeBanner mode={doc.mode} detail={doc.mode_detail} />

      <div className="grid cols-4">
        <StatCard label="Events processed" value={(stream.events_processed ?? 0).toLocaleString()} sub={`${stream.keyed_streams ?? 0} keyed patient streams`} tone="accent" />
        <StatCard label="Windows fired" value={(stream.windows_fired ?? 0).toLocaleString()} sub={`${doc.window?.size_sec ?? 60} s tumbling, event time`} tone="good" />
        <StatCard label="Alerts" value={(doc.alerts || []).length} sub={`${(doc.episodes || []).length} clinical episodes`} tone="warn" />
        <StatCard label="Throughput" value={`${(doc.timings?.events_per_sec ?? 0).toLocaleString()}/s`} sub={`${doc.timings?.wall_time_ms ?? 0} ms wall time`} />
      </div>

      <div className="grid cols-2">
        <SectionCard title="Alert windows by type">
          <AlertsByTypeBar data={byType} />
        </SectionCard>
        <SectionCard title="Alerts by severity">
          <SeverityPie data={bySeverity} />
        </SectionCard>
      </div>

      <SectionCard
        title="Windowed vitals per patient"
        extra={
          <select className="selector" value={patient} onChange={(e) => setPatient(e.target.value)}>
            {patients.map((p) => (
              <option key={p} value={p}>{p}</option>
            ))}
          </select>
        }
      >
        <PatientVitalsLine data={patientWindows} />
      </SectionCard>

      <SectionCard title={`Clinical episodes (${(doc.episodes || []).length})`}>
        <DataTable
          columns={[
            { key: 'patient_id', label: 'Patient' },
            { key: 'type', label: 'Alert type' },
            { key: 'severity', label: 'Severity', format: (v) => <span className={`badge ${v === 'critical' ? 'crit' : 'warn'}`}>{v}</span> },
            { key: 'windows', label: 'Windows', numeric: true },
            { key: 'start', label: 'Start', mono: true },
            { key: 'end', label: 'End', mono: true },
            { key: 'peak_value', label: 'Peak value', numeric: true },
          ]}
          rows={doc.episodes || []}
          keyPrefix="ep"
          empty="No clinical episodes detected."
        />
      </SectionCard>

      <SectionCard
        title={`Alerts (${filteredAlerts.length})`}
        extra={
          <select className="selector" value={severity} onChange={(e) => setSeverity(e.target.value)}>
            <option value="all">all severities</option>
            <option value="critical">critical only</option>
            <option value="warning">warning only</option>
          </select>
        }
      >
        <DataTable
          columns={[
            { key: 'window_start', label: 'Window start (UTC)', mono: true },
            { key: 'patient_id', label: 'Patient' },
            { key: 'ward', label: 'Ward' },
            { key: 'type', label: 'Type' },
            { key: 'metric', label: 'Metric' },
            { key: 'value', label: 'Value', numeric: true },
            { key: 'threshold', label: 'Threshold', numeric: true },
            { key: 'severity', label: 'Severity', format: (v) => <span className={`badge ${v === 'critical' ? 'crit' : 'warn'}`}>{v}</span> },
          ]}
          rows={filteredAlerts.slice(0, 120)}
          keyPrefix="al"
          empty="No alerts match this filter."
        />
        {filteredAlerts.length > 120 && (
          <div className="muted small" style={{ marginTop: 8 }}>
            Showing 120 of {filteredAlerts.length} alerts (full list in
            results/alerts.json).
          </div>
        )}
      </SectionCard>
    </div>
  );
}
