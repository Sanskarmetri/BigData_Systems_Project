/**
 * Generic data table.
 * columns: [{ key, label, numeric?, format?(value, row)? }]
 */
export default function DataTable({ columns, rows, keyPrefix = 'row', empty = 'No rows.' }) {
  if (!rows || rows.length === 0) {
    return <div className="empty">{empty}</div>;
  }
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            {columns.map((col) => (
              <th key={col.key} className={col.numeric ? 'num' : ''}>
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, idx) => (
            <tr key={`${keyPrefix}-${idx}`}>
              {columns.map((col) => (
                <td key={col.key} className={col.numeric ? 'num' : col.mono ? 'mono' : ''}>
                  {col.format ? col.format(row[col.key], row) : renderValue(row[col.key])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function renderValue(value) {
  if (value === null || value === undefined) return '–';
  if (typeof value === 'number') {
    return Number.isInteger(value) ? value.toLocaleString() : value.toLocaleString(undefined, { maximumFractionDigits: 2 });
  }
  if (Array.isArray(value)) return value.join(', ');
  return String(value);
}
