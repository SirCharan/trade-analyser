import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell, ScatterChart, Scatter, ZAxis } from 'recharts';
import { formatINR, formatINRFull, pnlColor } from '../utils/format';

const MetricCard = ({ label, value, color }) => (
  <div className="summary-card">
    <div className="label">{label}</div>
    <div className="value" style={{ color: color || '#e2e8f0', fontSize: 20 }}>{value}</div>
  </div>
);

const ScatterTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null;
  const d = payload[0]?.payload;
  return (
    <div style={{ background: '#1a1f2e', border: '1px solid #252a3a', borderRadius: 6, padding: '8px 12px', fontSize: 12 }}>
      <div style={{ color: '#94a3b8' }}>{d?.symbol}</div>
      <div>Capital: {formatINRFull(d?.capital)}</div>
      <div style={{ color: pnlColor(d?.pnl) }}>P&L: {formatINRFull(d?.pnl)}</div>
    </div>
  );
};

export default function RiskMetrics({ data }) {
  if (!data) return null;

  const { metrics, abs_histogram, pct_histogram, scatter_data } = data;

  return (
    <div>
      {/* Risk Metrics Grid */}
      <div className="chart-card">
        <div className="chart-title">Risk Metrics</div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16 }}>
          <MetricCard label="Profit Factor" value={metrics.profit_factor} color={metrics.profit_factor >= 1 ? '#22c55e' : '#ef4444'} />
          <MetricCard label="Payoff Ratio" value={metrics.payoff_ratio} />
          <MetricCard label="Expectancy" value={formatINR(metrics.expectancy)} color={pnlColor(metrics.expectancy)} />
          <MetricCard label="Max Drawdown" value={`${formatINR(metrics.max_drawdown)} (${metrics.max_drawdown_pct}%)`} color="#ef4444" />

          <MetricCard label="Max Consec. Wins" value={metrics.max_consec_wins} color="#22c55e" />
          <MetricCard label="Max Consec. Losses" value={metrics.max_consec_losses} color="#ef4444" />
          <MetricCard label="Sharpe Ratio" value={metrics.sharpe_ratio} />
          <MetricCard label="Recovery Factor" value={metrics.recovery_factor} />

          <MetricCard label="Average Win" value={formatINR(metrics.avg_win)} color="#22c55e" />
          <MetricCard label="Average Loss" value={formatINR(metrics.avg_loss)} color="#ef4444" />
          <MetricCard label="Total Wins" value={formatINRFull(metrics.total_wins)} color="#22c55e" />
          <MetricCard label="Total Losses" value={formatINRFull(metrics.total_losses)} color="#ef4444" />
        </div>
      </div>

      {/* P&L Distribution */}
      <div className="chart-card">
        <div className="chart-title">P&L Distribution</div>
        <div className="two-col">
          <div>
            <div style={{ color: '#94a3b8', fontSize: 12, marginBottom: 8, textTransform: 'uppercase' }}>Absolute P&L</div>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={abs_histogram}>
                <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
                <XAxis dataKey="bin_start" tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={formatINR} />
                <YAxis tick={{ fill: '#64748b', fontSize: 11 }} />
                <Tooltip formatter={(v, name, props) => [v, 'Count']}
                  labelFormatter={v => `Range: ${formatINR(v)}`} />
                <Bar dataKey="count" name="Trades">
                  {abs_histogram.map((d, i) => (
                    <Cell key={i} fill={d.is_positive ? '#22c55e' : '#ef4444'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div>
            <div style={{ color: '#94a3b8', fontSize: 12, marginBottom: 8, textTransform: 'uppercase' }}>Percentage P&L</div>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={pct_histogram}>
                <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
                <XAxis dataKey="bin_start" tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={v => `${v.toFixed(0)}%`} />
                <YAxis tick={{ fill: '#64748b', fontSize: 11 }} />
                <Tooltip formatter={(v) => [v, 'Count']}
                  labelFormatter={v => `Range: ${v.toFixed(0)}%`} />
                <Bar dataKey="count" name="Trades">
                  {pct_histogram.map((d, i) => (
                    <Cell key={i} fill={d.is_positive ? '#22c55e' : '#ef4444'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Risk-Reward Scatter */}
      <div className="chart-card">
        <div className="chart-title">Risk-Reward Analysis</div>
        <p style={{ color: '#64748b', fontSize: 12, marginBottom: 12 }}>Capital deployed vs P&L per trade</p>
        <ResponsiveContainer width="100%" height={400}>
          <ScatterChart>
            <CartesianGrid strokeDasharray="3 3" stroke="#252a3a" />
            <XAxis type="number" dataKey="capital" tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatINR} name="Capital" />
            <YAxis type="number" dataKey="pnl" tick={{ fill: '#64748b', fontSize: 11 }} tickFormatter={formatINR} name="P&L" />
            <ZAxis range={[20, 20]} />
            <Tooltip content={<ScatterTooltip />} />
            <Scatter data={scatter_data.filter(d => d.is_positive)} fill="#22c55e" opacity={0.7} name="Profit" />
            <Scatter data={scatter_data.filter(d => !d.is_positive)} fill="#ef4444" opacity={0.7} name="Loss" />
          </ScatterChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
