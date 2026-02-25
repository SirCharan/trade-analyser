import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, ComposedChart, Bar, Line, CartesianGrid, Cell } from 'recharts';
import { formatINR, formatINRFull, formatPct, pnlColor, formatMonth, formatDateShort } from '../utils/format';

function CustomTooltip({ active, payload, label, type }) {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background: '#1a1f2e', border: '1px solid #252a3a', borderRadius: 6, padding: '8px 12px', fontSize: 12 }}>
      <div style={{ color: '#94a3b8', marginBottom: 4 }}>{type === 'equity' ? formatDateShort(label) : formatMonth(label)}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ color: p.color || '#e2e8f0' }}>
          {p.name}: {formatINRFull(p.value)}
        </div>
      ))}
    </div>
  );
}

export default function Overview({ data }) {
  if (!data) return null;

  const { total_pnl, total_trades, win_rate, profit_factor, best_trade, worst_trade,
    avg_pnl_per_trade, avg_holding_period, avg_dte, equity_curve, monthly_pnl,
    long_trades, short_trades } = data;

  return (
    <div>
      {/* Row 1: Key metrics */}
      <div className="cards-row" style={{ gridTemplateColumns: 'repeat(4, 1fr)' }}>
        <div className="summary-card">
          <div className="label">Total P&L</div>
          <div className="value" style={{ color: pnlColor(total_pnl) }}>{formatINR(total_pnl)}</div>
          <div className="subtitle">{formatPct(total_trades ? total_pnl / 100 : 0)}</div>
        </div>
        <div className="summary-card">
          <div className="label">Total Trades</div>
          <div className="value">{total_trades}</div>
          <div className="subtitle">{long_trades} long · {short_trades} short</div>
        </div>
        <div className="summary-card">
          <div className="label">Win Rate</div>
          <div className="value" style={{ color: win_rate > 50 ? '#22c55e' : '#ef4444' }}>{formatPct(win_rate)}</div>
        </div>
        <div className="summary-card">
          <div className="label">Profit Factor</div>
          <div className="value">{profit_factor}</div>
        </div>
      </div>

      {/* Row 2: Trade highlights */}
      <div className="cards-row" style={{ gridTemplateColumns: 'repeat(4, 1fr)' }}>
        <div className="summary-card">
          <div className="label">Best Trade</div>
          <div className="value positive">{formatINR(best_trade.pnl)}</div>
          <div className="subtitle">{best_trade.underlying}</div>
        </div>
        <div className="summary-card">
          <div className="label">Worst Trade</div>
          <div className="value negative">{formatINR(worst_trade.pnl)}</div>
          <div className="subtitle">{worst_trade.underlying}</div>
        </div>
        <div className="summary-card">
          <div className="label">Avg P&L / Trade</div>
          <div className="value" style={{ color: pnlColor(avg_pnl_per_trade) }}>{formatINR(avg_pnl_per_trade)}</div>
        </div>
        <div className="summary-card">
          <div className="label">Avg Holding</div>
          <div className="value">{avg_holding_period}d</div>
          <div className="subtitle">Avg DTE: {avg_dte}d</div>
        </div>
      </div>

      {/* Equity Curve */}
      <div className="chart-card">
        <div className="chart-title">Equity Curve</div>
        <ResponsiveContainer width="100%" height={300}>
          <AreaChart data={equity_curve}>
            <defs>
              <linearGradient id="eqGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#22c55e" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
            <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatDateShort} interval="preserveStartEnd" />
            <YAxis tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatINR} />
            <Tooltip content={<CustomTooltip type="equity" />} />
            <Area type="monotone" dataKey="cumulative_pnl" name="P&L" stroke="#22c55e" fill="url(#eqGrad)" strokeWidth={2} dot={false} />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Monthly P&L */}
      <div className="chart-card">
        <div className="chart-title">Monthly P&L</div>
        <ResponsiveContainer width="100%" height={300}>
          <ComposedChart data={monthly_pnl}>
            <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
            <XAxis dataKey="month" tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatMonth} />
            <YAxis yAxisId="left" tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatINR} />
            <YAxis yAxisId="right" orientation="right" tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatINR} />
            <Tooltip content={<CustomTooltip type="monthly" />} />
            <Bar yAxisId="left" dataKey="pnl" name="Monthly P&L" radius={[2, 2, 0, 0]}>
              {monthly_pnl.map((entry, i) => (
                <Cell key={i} fill={entry.pnl >= 0 ? '#22c55e' : '#ef4444'} />
              ))}
            </Bar>
            <Line yAxisId="right" type="monotone" dataKey="cumulative" name="Cumulative" stroke="#60a5fa" strokeWidth={2} dot={false} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
