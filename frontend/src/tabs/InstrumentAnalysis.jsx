import { useState, useMemo } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid, Cell, PieChart, Pie, Legend
} from 'recharts';
import { formatINR, formatINRFull, formatPct, pnlColor } from '../utils/format';

const COLORS = ['#3b82f6', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16', '#f97316', '#6366f1'];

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

  return (
    <div className="data-table-wrapper">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map(col => (
              <th key={col.key} onClick={() => col.sortable !== false && (sortCol === col.key ? setSortDir(d => d === 'asc' ? 'desc' : 'asc') : (setSortCol(col.key), setSortDir('desc')))}>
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

export default function InstrumentAnalysis({ data }) {
  const [filter, setFilter] = useState('all');
  const [dirFilter, setDirFilter] = useState('all');

  if (!data) return null;

  const { summary, underlying_table, top_winners, top_losers,
    capital_concentration, directional, long_short_by_underlying } = data;

  const filteredTable = useMemo(() => {
    let items = underlying_table;
    if (filter === 'index') items = items.filter(x => x.is_index);
    if (filter === 'stock') items = items.filter(x => !x.is_index);
    return items;
  }, [underlying_table, filter]);

  const filteredLongShort = useMemo(() => {
    let items = long_short_by_underlying;
    if (dirFilter === 'index') items = items.filter(x => x.is_index);
    if (dirFilter === 'stock') items = items.filter(x => !x.is_index);
    return items;
  }, [long_short_by_underlying, dirFilter]);

  const tableCols = [
    { key: 'underlying', label: 'Underlying', sortable: false },
    { key: 'trades', label: '# Trades' },
    { key: 'total_pnl', label: 'Total P&L (₹)', render: v => formatINRFull(v), colorize: true },
    { key: 'pnl_pct', label: 'P&L %', render: v => formatPct(v), colorize: true },
    { key: 'win_rate', label: 'Win Rate', render: v => formatPct(v) },
    { key: 'avg_return_pct', label: 'Avg Return %', render: v => formatPct(v), colorize: true },
    { key: 'capital', label: 'Capital (₹)', render: v => formatINRFull(v) },
  ];

  return (
    <div>
      {/* Summary cards */}
      <div className="cards-row" style={{ gridTemplateColumns: 'repeat(5, 1fr)' }}>
        {[
          { label: 'Futures', value: summary.futures_pnl },
          { label: 'Call Options (CE)', value: summary.ce_pnl },
          { label: 'Put Options (PE)', value: summary.pe_pnl },
          { label: 'Index P&L', value: summary.index_pnl },
          { label: 'Stock P&L', value: summary.stock_pnl },
        ].map(c => (
          <div key={c.label} className="summary-card">
            <div className="label">{c.label}</div>
            <div className="value" style={{ color: pnlColor(c.value), fontSize: 20 }}>{formatINR(c.value)}</div>
          </div>
        ))}
      </div>

      {/* Performance table with toggle */}
      <div className="chart-card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
          <div className="chart-title" style={{ margin: 0 }}>Performance by Underlying</div>
          <div className="toggle-group">
            {['all', 'index', 'stock'].map(f => (
              <button key={f} className={`toggle-btn ${filter === f ? 'active' : ''}`} onClick={() => setFilter(f)}>
                {f.charAt(0).toUpperCase() + f.slice(1)}
              </button>
            ))}
          </div>
        </div>
        <SortableTable columns={tableCols} data={filteredTable} />
      </div>

      {/* Top Winners & Losers */}
      <div className="two-col">
        <div className="chart-card">
          <div className="chart-title">Top Winners</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={top_winners} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
              <XAxis type="number" tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatINR} />
              <YAxis type="category" dataKey="underlying" tick={{ fill: '#94a3b8', fontSize: 12 }} width={80} />
              <Tooltip formatter={v => formatINRFull(v)} />
              <Bar dataKey="total_pnl" name="P&L" fill="#22c55e" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="chart-card">
          <div className="chart-title">Top Losers</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={top_losers} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
              <XAxis type="number" tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatINR} />
              <YAxis type="category" dataKey="underlying" tick={{ fill: '#94a3b8', fontSize: 12 }} width={80} />
              <Tooltip formatter={v => formatINRFull(v)} />
              <Bar dataKey="total_pnl" name="P&L" fill="#ef4444" radius={[4, 0, 0, 4]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Capital Concentration */}
      <div className="chart-card">
        <div className="chart-title">Capital Concentration by Underlying (Top 10)</div>
        <ResponsiveContainer width="100%" height={300}>
          <PieChart>
            <Pie
              data={capital_concentration}
              dataKey="capital"
              nameKey="underlying"
              cx="50%"
              cy="50%"
              innerRadius={60}
              outerRadius={120}
              label={({ underlying, percent }) => `${underlying} ${(percent * 100).toFixed(0)}%`}
              labelLine={{ stroke: '#64748b' }}
            >
              {capital_concentration.map((_, i) => (
                <Cell key={i} fill={COLORS[i % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip formatter={v => formatINRFull(v)} />
          </PieChart>
        </ResponsiveContainer>
      </div>

      {/* Directional Analysis */}
      <div className="chart-card">
        <div className="chart-title">Directional Analysis</div>
        <p style={{ color: '#64748b', fontSize: 12, marginBottom: 16 }}>
          Market direction: Futures & CE use trade direction. PE is flipped (Long PE = Short exposure, Short PE = Long exposure).
        </p>
        <div className="cards-row" style={{ gridTemplateColumns: '1fr 1fr' }}>
          <div className="summary-card">
            <div className="label">Overall Long (Bullish)</div>
            <div className="value" style={{ color: pnlColor(directional.long.pnl), fontSize: 20 }}>{formatINR(directional.long.pnl)}</div>
            <div className="subtitle">{directional.long.trades} trades · {formatPct(directional.long.win_rate)} win rate</div>
          </div>
          <div className="summary-card">
            <div className="label">Overall Short (Bearish)</div>
            <div className="value" style={{ color: pnlColor(directional.short.pnl), fontSize: 20 }}>{formatINR(directional.short.pnl)}</div>
            <div className="subtitle">{directional.short.trades} trades · {formatPct(directional.short.win_rate)} win rate</div>
          </div>
        </div>
      </div>

      {/* Long vs Short by Underlying */}
      <div className="chart-card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
          <div className="chart-title" style={{ margin: 0 }}>Long vs Short P&L by Underlying (Top 20)</div>
          <div className="toggle-group">
            {['all', 'index', 'stock'].map(f => (
              <button key={f} className={`toggle-btn ${dirFilter === f ? 'active' : ''}`} onClick={() => setDirFilter(f)}>
                {f.charAt(0).toUpperCase() + f.slice(1)}
              </button>
            ))}
          </div>
        </div>
        <ResponsiveContainer width="100%" height={Math.max(400, filteredLongShort.length * 28)}>
          <BarChart data={filteredLongShort} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
            <XAxis type="number" tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatINR} />
            <YAxis type="category" dataKey="underlying" tick={{ fill: '#94a3b8', fontSize: 11 }} width={90} />
            <Tooltip formatter={v => formatINRFull(v)} />
            <Legend />
            <Bar dataKey="long_pnl" name="Long (Bullish)" fill="#22c55e" stackId="a" />
            <Bar dataKey="short_pnl" name="Short (Bearish)" fill="#ef4444" stackId="a" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
