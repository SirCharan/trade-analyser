import { useState, useMemo } from 'react';
import { formatINRFull, formatPct, pnlColor, formatDate } from '../utils/format';

export default function TradeLog({ data }) {
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('all');
  const [dirFilter, setDirFilter] = useState('all');
  const [sortCol, setSortCol] = useState('exit_date');
  const [sortDir, setSortDir] = useState('desc');
  const [page, setPage] = useState(0);
  const PAGE_SIZE = 50;

  if (!data) return null;

  const { completed_trades, open_positions } = data;

  const filtered = useMemo(() => {
    let items = completed_trades;
    if (search) {
      const q = search.toUpperCase();
      items = items.filter(t => t.underlying.includes(q) || t.symbol.includes(q));
    }
    if (typeFilter !== 'all') items = items.filter(t => t.instrument_type === typeFilter);
    if (dirFilter !== 'all') items = items.filter(t => t.direction === dirFilter);
    return items;
  }, [completed_trades, search, typeFilter, dirFilter]);

  const sorted = useMemo(() => {
    return [...filtered].sort((a, b) => {
      let va = a[sortCol];
      let vb = b[sortCol];
      if (typeof va === 'string') return sortDir === 'asc' ? va.localeCompare(vb) : vb.localeCompare(va);
      return sortDir === 'asc' ? va - vb : vb - va;
    });
  }, [filtered, sortCol, sortDir]);

  const paginated = sorted.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);
  const totalPages = Math.ceil(sorted.length / PAGE_SIZE);

  const handleSort = (key) => {
    if (sortCol === key) setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    else { setSortCol(key); setSortDir('desc'); }
  };

  const columns = [
    { key: 'underlying', label: 'Underlying' },
    { key: 'instrument_type', label: 'Type' },
    { key: 'strike', label: 'Strike', render: v => v || '-' },
    { key: 'direction', label: 'Direction', render: v => v === 'long' ? 'Long' : 'Short' },
    { key: 'entry_type', label: 'Entry', render: v => v === 'buy' ? 'Buy' : 'Sell' },
    { key: 'entry_date', label: 'Entry Date', render: v => formatDate(v) },
    { key: 'entry_price', label: 'Entry Price', render: v => `₹${v.toFixed(2)}` },
    { key: 'exit_date', label: 'Exit Date', render: v => formatDate(v) },
    { key: 'exit_price', label: 'Exit Price', render: v => `₹${v.toFixed(2)}` },
    { key: 'entry_quantity', label: 'Qty' },
    { key: 'pnl', label: 'P&L', render: v => formatINRFull(v), colorize: true },
    { key: 'pnl_pct', label: 'P&L %', render: v => formatPct(v), colorize: true },
    { key: 'capital_deployed', label: 'Capital', render: v => formatINRFull(v) },
    { key: 'holding_period_days', label: 'Holding', render: v => `${v}d` },
    { key: 'dte', label: 'DTE' },
  ];

  return (
    <div>
      {/* Filters */}
      <div className="filter-bar">
        <input
          placeholder="Search underlying..."
          value={search}
          onChange={e => { setSearch(e.target.value); setPage(0); }}
        />
        <select value={typeFilter} onChange={e => { setTypeFilter(e.target.value); setPage(0); }}>
          <option value="all">All Types</option>
          <option value="CE">Call (CE)</option>
          <option value="PE">Put (PE)</option>
          <option value="FUT">Future</option>
        </select>
        <select value={dirFilter} onChange={e => { setDirFilter(e.target.value); setPage(0); }}>
          <option value="all">All Directions</option>
          <option value="long">Long</option>
          <option value="short">Short</option>
        </select>
        <span style={{ color: '#94a3b8', fontSize: 13 }}>
          {filtered.length} trades
        </span>
      </div>

      {/* Table */}
      <div className="data-table-wrapper">
        <table className="data-table">
          <thead>
            <tr>
              {columns.map(col => (
                <th key={col.key} onClick={() => handleSort(col.key)}>
                  {col.label} {sortCol === col.key ? (sortDir === 'asc' ? '↑' : '↓') : ''}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {paginated.map((row, i) => (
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

      {/* Pagination */}
      {totalPages > 1 && (
        <div style={{ display: 'flex', gap: 8, justifyContent: 'center', alignItems: 'center', marginBottom: 24 }}>
          <button className="toggle-btn" disabled={page === 0} onClick={() => setPage(p => p - 1)}>
            Prev
          </button>
          <span style={{ color: '#94a3b8', fontSize: 13 }}>
            Page {page + 1} of {totalPages}
          </span>
          <button className="toggle-btn" disabled={page >= totalPages - 1} onClick={() => setPage(p => p + 1)}>
            Next
          </button>
        </div>
      )}

      {/* Open Positions */}
      {open_positions.length > 0 && (
        <div className="chart-card">
          <div className="chart-title">Open Positions ({open_positions.length})</div>
          <div className="data-table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Symbol</th>
                  <th>Underlying</th>
                  <th>Type</th>
                  <th>Side</th>
                  <th>Qty</th>
                  <th>Price</th>
                  <th>Entry Date</th>
                  <th>Expiry</th>
                </tr>
              </thead>
              <tbody>
                {open_positions.map((p, i) => (
                  <tr key={i}>
                    <td>{p.symbol}</td>
                    <td>{p.underlying}</td>
                    <td>{p.instrument_type}</td>
                    <td>{p.side}</td>
                    <td>{p.quantity}</td>
                    <td>₹{p.price.toFixed(2)}</td>
                    <td>{formatDate(p.entry_date)}</td>
                    <td>{formatDate(p.expiry_date)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
