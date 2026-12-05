import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, Cell,
} from 'recharts';
import { COLORS, tooltipStyle } from './SalesCharts.jsx';
import { Empty } from '../components/Loader.jsx';

const speed = (v) => `${Number(v).toFixed(1)} km/h`;

/** Average speed per 60-second tumbling window (the consumer's output). */
export function WindowSpeedLine({ data }) {
  if (!data?.length) return <Empty title="No windows" message="The consumer did not emit window aggregates." />;
  const rows = (data || []).map((w) => ({
    ...w,
    label: String(w.window_start).slice(11, 19),
  }));
  return (
    <div className="chart-box tall" role="img" aria-label="Average and minimum speed per 60-second window">
      <ResponsiveContainer>
        <LineChart data={rows} margin={{ top: 8, right: 12, left: 4, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis dataKey="label" stroke="#8b98ad" fontSize={11} interval={9} />
          <YAxis stroke="#8b98ad" fontSize={12} />
          <Tooltip formatter={(v) => speed(v)} contentStyle={tooltipStyle} />
          <Legend />
          <Line type="monotone" dataKey="avg_speed_kmh" name="Avg speed" stroke="#4f9dff" strokeWidth={2} dot={false} />
          <Line type="monotone" dataKey="min_speed_kmh" name="Min speed" stroke="#ffb454" strokeWidth={1.6} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

/** Average speed per road segment (slowest first - as returned by the API). */
export function SegmentSpeedBar({ data }) {
  if (!data?.length) return <Empty title="No segments" message="No road-segment aggregates are available." />;
  return (
    <div className="chart-box" role="img" aria-label="Average speed by road segment">
      <ResponsiveContainer>
        <BarChart data={data} layout="vertical" margin={{ top: 8, right: 16, left: 24, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis type="number" stroke="#8b98ad" fontSize={12} />
          <YAxis type="category" dataKey="road_segment" stroke="#8b98ad" fontSize={11} width={92} />
          <Tooltip formatter={(v) => speed(v)} contentStyle={tooltipStyle} />
          <Bar dataKey="avg_speed_kmh" name="Avg speed" radius={[0, 6, 6, 0]}>
            {data.map((_, i) => (
              <Cell key={i} fill={i < 3 ? '#ff6b6b' : i < 6 ? '#ffb454' : '#37d39b'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

/** Congestion events (heavy traffic + incidents) per window. */
export function CongestionBar({ data }) {
  if (!data?.length) return <Empty title="No congestion data" message="No window-level congestion events are available." />;
  const rows = (data || []).map((w) => ({
    label: String(w.window_start).slice(11, 19),
    heavy: w.heavy_congestion_events,
    incidents: w.incidents,
  }));
  return (
    <div className="chart-box" role="img" aria-label="Congestion events and incidents per window">
      <ResponsiveContainer>
        <BarChart data={rows} margin={{ top: 8, right: 12, left: 4, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis dataKey="label" stroke="#8b98ad" fontSize={11} interval={9} />
          <YAxis stroke="#8b98ad" fontSize={12} />
          <Tooltip contentStyle={tooltipStyle} />
          <Legend />
          <Bar dataKey="heavy" name="Heavy congestion" stackId="a" fill="#ffb454" />
          <Bar dataKey="incidents" name="Incidents" stackId="a" fill="#ff6b6b" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
