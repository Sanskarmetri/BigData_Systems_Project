import {
  AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  Legend, ResponsiveContainer, PieChart, Pie, Cell, LabelList,
} from 'recharts';
import { COLORS, tooltipStyle } from './SalesCharts.jsx';
import { Empty } from '../components/Loader.jsx';

const num = (v) => Number(v).toLocaleString();

/** Requests + errors per hour across the 7-day log. */
export function HourlyArea({ data }) {
  if (!data?.length) return <Empty title="No hourly traffic" message="No hourly log aggregates are available." />;
  const rows = (data || []).map((h) => ({
    label: String(h.hour).slice(5),       // "09-24T07"
    requests: h.requests,
    errors: h.errors,
  }));
  return (
    <div className="chart-box tall" role="img" aria-label="Requests and errors per hour">
      <ResponsiveContainer>
        <AreaChart data={rows} margin={{ top: 8, right: 12, left: 4, bottom: 4 }}>
          <defs>
            <linearGradient id="reqFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#4f9dff" stopOpacity={0.55} />
              <stop offset="95%" stopColor="#4f9dff" stopOpacity={0.05} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis dataKey="label" stroke="#8b98ad" fontSize={11} interval={11} />
          <YAxis stroke="#8b98ad" fontSize={12} tickFormatter={num} />
          <Tooltip formatter={num} contentStyle={tooltipStyle} />
          <Legend />
          <Area type="monotone" dataKey="requests" name="Requests" stroke="#4f9dff"
                strokeWidth={2} fill="url(#reqFill)" />
          <Area type="monotone" dataKey="errors" name="4xx/5xx errors" stroke="#ff6b6b"
                strokeWidth={1.6} fillOpacity={0.12} fill="#ff6b6b" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

/** HTTP status distribution (donut by status code). */
export function StatusPie({ data }) {
  if (!data?.length) return <Empty title="No status data" message="No HTTP status distribution is available." />;
  const rows = (data || []).map((d) => ({ ...d, name: String(d.status) }));
  return (
    <div className="chart-box" role="img" aria-label="HTTP status distribution">
      <ResponsiveContainer>
        <PieChart>
          <Pie data={rows} dataKey="count" nameKey="name" innerRadius={58} outerRadius={104}
               label={(e) => e.name}>
            {rows.map((row, i) => {
              const first = String(row.status)[0];
              const color = { '2': '#37d39b', '3': '#4f9dff', '4': '#ffb454', '5': '#ff6b6b' }[first] || COLORS[i % COLORS.length];
              return <Cell key={i} fill={color} />;
            })}
          </Pie>
          <Tooltip contentStyle={tooltipStyle} />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

/** Most requested pages. */
export function TopPagesBar({ data }) {
  if (!data?.length) return <Empty title="No pages" message="No requested-page data is available." />;
  const rows = (data || []).slice(0, 10);
  return (
    <div className="chart-box tall" role="img" aria-label="Most requested pages">
      <ResponsiveContainer>
        <BarChart data={rows} layout="vertical" margin={{ top: 8, right: 20, left: 30, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis type="number" stroke="#8b98ad" fontSize={12} tickFormatter={num} />
          <YAxis type="category" dataKey="url" stroke="#8b98ad" fontSize={10.5} width={150} />
          <Tooltip formatter={num} contentStyle={tooltipStyle} />
          <Bar dataKey="hits" name="Hits" fill="#4f9dff" radius={[0, 6, 6, 0]}>
            <LabelList dataKey="url" position="right" fill="#8b98ad" fontSize={10} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

/** User-agent families seen in the log. */
export function UserAgentBar({ data }) {
  if (!data?.length) return <Empty title="No user agents" message="No user-agent families were parsed." />;
  return (
    <div className="chart-box" role="img" aria-label="Top user-agent families">
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 12, left: 4, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis dataKey="family" stroke="#8b98ad" fontSize={11} angle={-18} textAnchor="end" height={52} />
          <YAxis stroke="#8b98ad" fontSize={12} tickFormatter={num} />
          <Tooltip formatter={num} contentStyle={tooltipStyle} />
          <Bar dataKey="count" name="Requests" radius={[6, 6, 0, 0]}>
            {data.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
