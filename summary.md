# Trade Analyser - Project Summary

## What It Does

Accepts a Zerodha F&O tradebook CSV and produces a 6-tab performance attribution dashboard:

1. **Overview** - P&L summary, equity curve, monthly breakdown
2. **P&L Analysis** - Monthly/daily/weekday performance tables and heatmaps
3. **Instrument Analysis** - Per-underlying breakdown, winners/losers, directional analysis
4. **Expiry Analysis** - Weekly vs monthly, DTE performance, expiry-level P&L
5. **Risk & Metrics** - Sharpe, drawdown, profit factor, P&L distributions, scatter
6. **Trade Log** - Full filterable trade list with open positions

## How the Backend Works

### Symbol Parsing
Zerodha F&O symbols encode the underlying, expiry, strike, and option type:
- `NIFTY25APR23500CE` → Underlying: NIFTY, Monthly, Strike: 23500, Type: CE
- `NIFTY2540323000PE` → Underlying: NIFTY, Weekly (Apr 3), Strike: 23000, Type: PE
- `BSE25APRFUT` → Underlying: BSE, Monthly, Type: Future

### Trade Matching (FIFO)
Raw CSV has individual execution rows. The matcher:
1. Groups by symbol
2. Sorts by execution time
3. First trade sets position direction
4. Opposite trades close positions FIFO
5. Produces `CompletedTrade` objects with P&L, capital, holding period, DTE

### Metrics Formulas

| Metric | Formula |
|--------|---------|
| P&L (Long) | `(exit_price - entry_price) * quantity` |
| P&L (Short) | `(entry_price - exit_price) * quantity` |
| Capital | `entry_price * quantity` |
| Win Rate | `wins / total * 100` |
| Profit Factor | `sum(wins) / abs(sum(losses))` |
| Sharpe Ratio | `mean(daily_pnl) / std(daily_pnl) * sqrt(252)` |
| Max Drawdown | Peak-to-trough on equity curve |
| Payoff Ratio | `avg_win / avg_loss` |
| Recovery Factor | `total_pnl / max_drawdown` |
| Expectancy | `total_pnl / total_trades` |

### Direction Classification
- Futures & CE: buy = Long/Bullish, sell = Short/Bearish
- PE (flipped): buy = Short/Bearish, sell = Long/Bullish

### Weekly vs Monthly
- Monthly: symbol uses 3-letter month code (APR, MAY, JUN)
- Weekly: symbol uses single digit/letter for month + 2-digit day

## Tech Stack
- Python (FastAPI) backend with pandas for CSV processing
- React + Vite frontend with Recharts
- Vercel deployment (Python serverless + static site)
- Dark theme with INR formatting (₹, L for lakh, K for thousand)
