import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  Legend, ResponsiveContainer, PieChart, Pie, Cell, ReferenceLine,
} from 'recharts';
import { COLORS, tooltipStyle } from './SalesCharts.jsx';
import { Empty } from '../components/Loader.jsx';

/** Alert windows grouped by clinical alert type. */
export function AlertsByTypeBar({ data }) {
  if (!data?.length) return <Empty title="No alerts" message="No clinical alert windows were detected." />;
  return (
    <div className="chart-box" role="img" aria-label="Alert windows by clinical type">
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 12, left: 4, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis dataKey="type" stroke="#8b98ad" fontSize={12} />
          <YAxis stroke="#8b98ad" fontSize={12} allowDecimals={false} />
          <Tooltip contentStyle={tooltipStyle} />
          <Bar dataKey="count" name="Alert windows" radius={[6, 6, 0, 0]}>
            {data.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

/** Alerts split by severity (warning / critical). */
export function SeverityPie({ data }) {
  if (!data?.length) return <Empty title="No severity data" message="No alert severity breakdown is available." />;
  return (
    <div className="chart-box" role="img" aria-label="Alerts by severity">
      <ResponsiveContainer>
        <PieChart>
          <Pie data={data} dataKey="count" nameKey="severity" outerRadius={105}
               label={(e) => `${e.severity}`}>
            <Cell fill="#ffb454" />
            <Cell fill="#ff6b6b" />
          </Pie>
          <Tooltip contentStyle={tooltipStyle} />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

/**
 * Per-patient windowed vitals: average heart rate + minimum SpO2 per
 * 60-second window (produced by the keyed windowed Flink job).
 */
export function PatientVitalsLine({ data }) {
  if (!data?.length) return <Empty title="No patient windows" message="Select a patient with windowed vitals." />;
  const rows = (data || []).map((w) => ({
    ...w,
    label: String(w.window_start).slice(11, 16),
  }));
  return (
    <div className="chart-box tall" role="img" aria-label="Windowed heart rate and oxygen saturation for the selected patient">
      <ResponsiveContainer>
        <LineChart data={rows} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis dataKey="label" stroke="#8b98ad" fontSize={11} interval={9} />
          <YAxis yAxisId="left" stroke="#8b98ad" fontSize={12} domain={['auto', 'auto']} />
          <YAxis yAxisId="right" orientation="right" stroke="#8b98ad" fontSize={12} domain={[70, 100]} />
          <Tooltip contentStyle={tooltipStyle} />
          <Legend />
          <ReferenceLine yAxisId="left" y={120} stroke="#ff6b6b" strokeDasharray="4 4" />
          <Line yAxisId="left" type="monotone" dataKey="avg_heart_rate" name="Avg HR (bpm)"
                stroke="#4f9dff" strokeWidth={2} dot={false} />
          <Line yAxisId="left" type="monotone" dataKey="max_heart_rate" name="Max HR"
                stroke="#a78bfa" strokeWidth={1.4} dot={false} />
          <Line yAxisId="right" type="monotone" dataKey="min_spo2" name="Min SpO₂ (%)"
                stroke="#37d39b" strokeWidth={1.8} dot={false} />
        </LineChart>
      </ResponsiveContainer>
      <div className="legend-inline">dashed red line = tachycardia threshold (120 bpm)</div>
    </div>
  );
}
