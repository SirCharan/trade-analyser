import { useMemo, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell } from 'recharts';
import { formatINR, formatINRFull, formatPct, pnlColor, formatMonth } from '../utils/format';

function Heatmap({ data }) {
  const { months, maxAbs } = useMemo(() => {
    if (!data.length) return { months: [], maxAbs: 1 };
    const byMonth = {};
    let maxAbs = 0;
    data.forEach(({ date, pnl }) => {
      const d = new Date(date);
      const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
      if (!byMonth[key]) byMonth[key] = [];
      byMonth[key].push({ date, pnl, day: d.getDate(), dow: d.getDay() });
      maxAbs = Math.max(maxAbs, Math.abs(pnl));
    });
    const months = Object.entries(byMonth)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([key, days]) => ({
        label: formatMonth(key),
        days: days.sort((a, b) => a.day - b.day),
      }));
    return { months, maxAbs: maxAbs || 1 };
  }, [data]);

  const getColor = (pnl) => {
    if (pnl === 0) return '#1a1f2e';
    const intensity = Math.min(Math.abs(pnl) / maxAbs, 1);
    const alpha = 0.2 + intensity * 0.8;
    return pnl > 0
      ? `rgba(34, 197, 94, ${alpha})`
      : `rgba(239, 68, 68, ${alpha})`;
  };

  return (
    <div className="heatmap-grid">
      {months.map((m) => (
        <div key={m.label} className="heatmap-month">
          <div className="heatmap-month-label">{m.label}</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 2, maxWidth: 120 }}>
            {m.days.map((d) => (
              <div
                key={d.date}
                className="heatmap-cell"
                style={{ background: getColor(d.pnl) }}
                data-tooltip={`${d.date}: ${formatINRFull(d.pnl)}`}
                title={`${d.date}: ${formatINRFull(d.pnl)}`}
              />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

function SortableTable({ columns, data: rawData }) {
  const [sortCol, setSortCol] = useState(null);
  const [sortDir, setSortDir] = useState('desc');

  const data = useMemo(() => {
    if (!sortCol) return rawData;
    return [...rawData].sort((a, b) => {
      const va = a[sortCol] ?? 0;
      const vb = b[sortCol] ?? 0;
      return sortDir === 'asc' ? (va > vb ? 1 : -1) : (va < vb ? 1 : -1);
    });
  }, [rawData, sortCol, sortDir]);

  const handleSort = (key) => {
    if (sortCol === key) {
      setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    } else {
      setSortCol(key);
      setSortDir('desc');
    }
  };

  return (
    <div className="data-table-wrapper">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map(col => (
              <th key={col.key} onClick={() => col.sortable !== false && handleSort(col.key)}>
                {col.label} {sortCol === col.key ? (sortDir === 'asc' ? '↑' : '↓') : ''}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((row, i) => (
            <tr key={i}>
              {columns.map(col => (
                <td key={col.key} className={col.colorize ? (row[col.key] >= 0 ? 'positive' : 'negative') : ''}>
                  {col.render ? col.render(row[col.key], row) : row[col.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const CustomTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background: '#1a1f2e', border: '1px solid #252a3a', borderRadius: 6, padding: '8px 12px', fontSize: 12 }}>
      {payload.map((p, i) => (
        <div key={i} style={{ color: p.payload?.total_pnl >= 0 ? '#22c55e' : '#ef4444' }}>
          {p.name}: {formatINRFull(p.value)}
        </div>
      ))}
    </div>
  );
};

export default function PnLAnalysis({ data }) {
  if (!data) return null;

  const monthCols = [
    { key: 'month', label: 'Month', render: v => formatMonth(v), sortable: false },
    { key: 'trades', label: '# Trades' },
    { key: 'gross_pnl', label: 'Gross P&L', render: v => formatINRFull(v), colorize: true },
    { key: 'pnl_pct', label: 'P&L %', render: v => formatPct(v), colorize: true },
    { key: 'win_rate', label: 'Win Rate', render: v => formatPct(v) },
    { key: 'avg_pnl', label: 'Avg P&L', render: v => formatINRFull(v), colorize: true },
    { key: 'largest_win', label: 'Largest Win', render: v => formatINRFull(v), colorize: true },
    { key: 'largest_loss', label: 'Largest Loss', render: v => formatINRFull(v), colorize: true },
    { key: 'profit_factor', label: 'Profit Factor' },
  ];

  const dowCols = [
    { key: 'day', label: 'Day', sortable: false },
    { key: 'trades', label: '# Trades' },
    { key: 'avg_pnl', label: 'Avg P&L', render: v => formatINRFull(v), colorize: true },
    { key: 'total_pnl', label: 'Total P&L', render: v => formatINRFull(v), colorize: true },
    { key: 'win_rate', label: 'Win Rate', render: v => formatPct(v) },
  ];

  return (
    <div>
      {/* Monthly Performance */}
      <div className="chart-card">
        <div className="chart-title">Monthly Performance</div>
        <SortableTable columns={monthCols} data={data.monthly_table} />
      </div>

      {/* Daily P&L Heatmap */}
      <div className="chart-card">
        <div className="chart-title">Daily P&L Heatmap</div>
        <Heatmap data={data.daily_heatmap} />
      </div>

      {/* Day of Week */}
      <div className="two-col">
        <div className="chart-card">
          <div className="chart-title">Day of Week Performance</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={data.dow_table}>
              <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
              <XAxis dataKey="day" tick={{ fill: '#64748b', fontSize: 11 }} />
              <YAxis tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatINR} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="total_pnl" name="Total P&L">
                {data.dow_table.map((d, i) => (
                  <Cell key={i} fill={d.total_pnl >= 0 ? '#22c55e' : '#ef4444'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
          <div style={{ marginTop: 16 }}>
            <SortableTable columns={dowCols} data={data.dow_table} />
          </div>
        </div>
        <div className="chart-card">
          <div className="chart-title">Number of Trades per Day</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={data.trades_per_day}>
              <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
              <XAxis dataKey="day" tick={{ fill: '#64748b', fontSize: 11 }} />
              <YAxis tick={{ fill: '#64748b', fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" name="Trades" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
