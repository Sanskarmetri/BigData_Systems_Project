import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, LineChart, Line, PieChart, Pie, Cell,
} from 'recharts';
import { Empty } from '../components/Loader.jsx';

export const COLORS = [
  '#4f9dff', '#37d39b', '#ffb454', '#ff6b6b', '#a78bfa',
  '#5ad1e6', '#f78fb3', '#8bd450', '#ffd166', '#70a1ff',
];

const money = (v) => `€${Number(v).toLocaleString(undefined, { maximumFractionDigits: 0 })}`;
const axisNum = (v) => Number(v).toLocaleString();

export function CategoryBar({ data }) {
  if (!data?.length) return <Empty title="No category data" message="Q1 did not return rows." />;
  return (
    <div className="chart-box" role="img" aria-label="Revenue by product category">
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 12, left: 4, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis dataKey="category" stroke="#8b98ad" fontSize={12} />
          <YAxis stroke="#8b98ad" fontSize={12} tickFormatter={axisNum} />
          <Tooltip formatter={(v) => money(v)} contentStyle={tooltipStyle} />
          <Legend />
          <Bar dataKey="revenue" name="Revenue" fill="#4f9dff" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function MonthlyRevenueLine({ data }) {
  if (!data?.length) return <Empty title="No monthly data" message="Q2 did not return rows." />;
  return (
    <div className="chart-box" role="img" aria-label="Monthly revenue trend">
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 8, right: 12, left: 4, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis dataKey="month" stroke="#8b98ad" fontSize={12} />
          <YAxis stroke="#8b98ad" fontSize={12} tickFormatter={axisNum} />
          <Tooltip formatter={(v) => money(v)} contentStyle={tooltipStyle} />
          <Legend />
          <Line type="monotone" dataKey="revenue" name="Revenue" stroke="#37d39b" strokeWidth={2.4} dot={{ r: 3 }} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function RegionBar({ data }) {
  if (!data?.length) return <Empty title="No regional data" message="Q4 did not return rows." />;
  return (
    <div className="chart-box" role="img" aria-label="Revenue by region">
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 12, left: 4, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis dataKey="region" stroke="#8b98ad" fontSize={12} />
          <YAxis stroke="#8b98ad" fontSize={12} tickFormatter={axisNum} />
          <Tooltip formatter={(v) => money(v)} contentStyle={tooltipStyle} />
          <Bar dataKey="revenue" name="Revenue" radius={[6, 6, 0, 0]}>
            {data.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ChannelPie({ data }) {
  if (!data?.length) return <Empty title="No channel data" message="Q7 did not return rows." />;
  return (
    <div className="chart-box" role="img" aria-label="Revenue share by sales channel">
      <ResponsiveContainer>
        <PieChart>
          <Pie data={data} dataKey="revenue" nameKey="channel"
               label={(e) => e.channel} outerRadius={110}>
            {data.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip formatter={(v) => money(v)} contentStyle={tooltipStyle} />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

export const tooltipStyle = {
  background: '#0f1624',
  border: '1px solid #223149',
  borderRadius: 10,
  color: '#e8eefc',
  fontSize: 12.5,
};
