import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from 'recharts';
import { COLORS, tooltipStyle } from './SalesCharts.jsx';
import { Empty } from '../components/Loader.jsx';

const num = (v) => Number(v).toLocaleString();

/**
 * Generic chart for rows shaped {label, value} - exactly what the MongoDB
 * aggregation endpoints return (and several other list endpoints).
 */
export function LabelValueBar({ data, color = '#4f9dff', valueName = 'Value', horizontal = false }) {
  if (!data || data.length === 0) return <Empty title="No aggregation rows" message="This pipeline returned no rows." />;
  if (horizontal) {
    return (
      <div className="chart-box" role="img" aria-label={`${valueName} by category`}>
        <ResponsiveContainer>
          <BarChart data={data} layout="vertical" margin={{ top: 8, right: 16, left: 30, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
            <XAxis type="number" stroke="#8b98ad" fontSize={12} tickFormatter={num} />
            <YAxis type="category" dataKey="label" stroke="#8b98ad" fontSize={11} width={110} />
            <Tooltip formatter={num} contentStyle={tooltipStyle} />
            <Bar dataKey="value" name={valueName} fill={color} radius={[0, 6, 6, 0]}>
              {data.map((_, i) => (
                <Cell key={i} fill={COLORS[i % COLORS.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    );
  }
  return (
    <div className="chart-box" role="img" aria-label={`${valueName} by category`}>
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 12, left: 4, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#263042" />
          <XAxis dataKey="label" stroke="#8b98ad" fontSize={11} angle={-16} textAnchor="end" height={62} />
          <YAxis stroke="#8b98ad" fontSize={12} tickFormatter={num} />
          <Tooltip formatter={num} contentStyle={tooltipStyle} />
          <Bar dataKey="value" name={valueName} radius={[6, 6, 0, 0]}>
            {data.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function LabelValuePie({ data, valueName = 'Value' }) {
  if (!data || data.length === 0) return <Empty title="No aggregation rows" message="This pipeline returned no rows." />;
  return (
    <div className="chart-box" role="img" aria-label={`${valueName} share`}>
      <ResponsiveContainer>
        <PieChart>
          <Pie data={data} dataKey="value" nameKey="label" outerRadius={108}
               label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
               labelLine={false}>
            {data.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip formatter={num} contentStyle={tooltipStyle} />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
