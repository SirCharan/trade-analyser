import { useState, useMemo } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell } from 'recharts';
import { formatINR, formatINRFull, formatPct, pnlColor, formatDate } from '../utils/format';

function SortableTable({ columns, data: rawData }) {
  const [sortCol, setSortCol] = useState(null);
  const [sortDir, setSortDir] = useState('desc');

  const data = useMemo(() => {
    if (!sortCol) return rawData;
    return [...rawData].sort((a, b) => {
      const va = a[sortCol] ?? 0;
      const vb = b[sortCol] ?? 0;
      if (typeof va === 'string') return sortDir === 'asc' ? va.localeCompare(vb) : vb.localeCompare(va);
      return sortDir === 'asc' ? (va > vb ? 1 : -1) : (va < vb ? 1 : -1);
    });
  }, [rawData, sortCol, sortDir]);

  return (
    <div className="data-table-wrapper">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map(col => (
              <th key={col.key} onClick={() => {
                if (col.sortable === false) return;
                if (sortCol === col.key) setSortDir(d => d === 'asc' ? 'desc' : 'asc');
                else { setSortCol(col.key); setSortDir('desc'); }
              }}>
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

const ChartTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  const d = payload[0]?.payload;
  return (
    <div style={{ background: '#1a1f2e', border: '1px solid #252a3a', borderRadius: 6, padding: '8px 12px', fontSize: 12 }}>
      <div style={{ color: '#94a3b8' }}>{formatDate(label)}</div>
      <div style={{ color: pnlColor(d?.pnl) }}>P&L: {formatINRFull(d?.pnl)}</div>
      <div style={{ color: '#e2e8f0' }}>Trades: {d?.trades} · Win Rate: {formatPct(d?.win_rate)}</div>
    </div>
  );
};

export default function ExpiryAnalysis({ data }) {
  if (!data) return null;

  const { summary, expiry_chart, dte_buckets } = data;

  const expiryCols = [
    { key: 'expiry_date', label: 'Expiry Date', render: v => formatDate(v) },
    { key: 'trades', label: '# Trades' },
    { key: 'pnl', label: 'P&L (₹)', render: v => formatINRFull(v), colorize: true },
    { key: 'win_rate', label: 'Win Rate', render: v => formatPct(v) },
    { key: 'avg_pnl', label: 'Avg P&L (₹)', render: v => formatINRFull(v), colorize: true },
  ];

  return (
    <div>
      {/* Summary cards */}
      <div className="cards-row" style={{ gridTemplateColumns: 'repeat(4, 1fr)' }}>
        <div className="summary-card">
          <div className="label">Monthly Expiry P&L</div>
          <div className="value" style={{ color: pnlColor(summary.monthly_expiry_pnl) }}>{formatINR(summary.monthly_expiry_pnl)}</div>
          <div className="subtitle">{summary.monthly_trades} trades · {formatPct(summary.monthly_win_rate)} win</div>
        </div>
        <div className="summary-card">
          <div className="label">Weekly Expiry P&L</div>
          <div className="value" style={{ color: pnlColor(summary.weekly_expiry_pnl) }}>{formatINR(summary.weekly_expiry_pnl)}</div>
          <div className="subtitle">{summary.weekly_trades} trades · {formatPct(summary.weekly_win_rate)} win</div>
        </div>
        <div className="summary-card">
          <div className="label">Monthly Avg Return</div>
          <div className="value" style={{ color: pnlColor(summary.monthly_avg_return) }}>{formatPct(summary.monthly_avg_return)}</div>
        </div>
        <div className="summary-card">
          <div className="label">Weekly Avg Return</div>
          <div className="value" style={{ color: pnlColor(summary.weekly_avg_return) }}>{formatPct(summary.weekly_avg_return)}</div>
        </div>
      </div>

      {/* P&L by Expiry Date */}
      <div className="chart-card">
        <div className="chart-title">P&L by Expiry Date</div>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={expiry_chart}>
            <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
            <XAxis dataKey="expiry_date" tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={v => formatDate(v)} interval={Math.max(0, Math.floor(expiry_chart.length / 15))} angle={-45} textAnchor="end" height={60} />
            <YAxis tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatINR} />
            <Tooltip content={<ChartTooltip />} />
            <Bar dataKey="pnl" name="P&L">
              {expiry_chart.map((d, i) => (
                <Cell key={i} fill={d.pnl >= 0 ? '#22c55e' : '#ef4444'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Performance by DTE */}
      <div className="chart-card">
        <div className="chart-title">Performance by Days to Expiry</div>
        <div className="cards-row" style={{ gridTemplateColumns: 'repeat(4, 1fr)', marginBottom: 16 }}>
          {dte_buckets.map(b => (
            <div key={b.label} className="summary-card">
              <div className="label">{b.label}</div>
              <div className="value" style={{ color: pnlColor(b.pnl), fontSize: 18 }}>{formatINR(b.pnl)}</div>
              <div className="subtitle">{b.trades} trades · {formatPct(b.win_rate)} win</div>
            </div>
          ))}
        </div>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={dte_buckets}>
            <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
            <XAxis dataKey="label" tick={{ fill: '#64748b', fontSize: 12 }} />
            <YAxis tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatINR} />
            <Tooltip formatter={v => formatINRFull(v)} />
            <Bar dataKey="pnl" name="P&L">
              {dte_buckets.map((d, i) => (
                <Cell key={i} fill={d.pnl >= 0 ? '#22c55e' : '#ef4444'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Expiry-wise table */}
      <div className="chart-card">
        <div className="chart-title">Expiry-wise Performance</div>
        <SortableTable columns={expiryCols} data={expiry_chart} />
      </div>
    </div>
  );
}
