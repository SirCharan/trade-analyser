# Trade Analyser

Professional-grade F&O trade performance attribution and risk dashboard. Upload a Zerodha tradebook CSV and get instant analysis across 6 tabs.

## Features

- **Overview** - Total P&L, win rate, profit factor, equity curve, monthly P&L
- **P&L Analysis** - Monthly performance table, daily P&L heatmap, day-of-week breakdown
- **Instrument Analysis** - Per-underlying P&L, top winners/losers, capital concentration, directional analysis (long vs short)
- **Expiry Analysis** - Weekly vs monthly expiry performance, DTE buckets (0 DTE, 1-3, 4-7, 7+), expiry-wise P&L
- **Risk & Metrics** - Sharpe ratio, max drawdown, profit factor, payoff ratio, P&L distribution histograms, risk-reward scatter
- **Trade Log** - Filterable/sortable table of all completed trades with open positions

## Tech Stack

- **Backend**: Python (FastAPI) with FIFO trade matching engine
- **Frontend**: React + Vite with Recharts for visualizations
- **Deployment**: Vercel (Python serverless function + static frontend)

## Quick Start

### Local Development

```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python main.py  # runs on http://localhost:8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev  # runs on http://localhost:5173
```

### Deploy to Vercel

```bash
npx vercel
```

The project is configured with `vercel.json` to build the frontend and serve the Python API as a serverless function.

## How It Works

1. **Upload** a Zerodha F&O tradebook CSV (from Console > Reports > Tradebook)
2. **Symbol Parsing** extracts underlying, strike, instrument type (CE/PE/FUT) from Zerodha symbol formats
3. **FIFO Trade Matching** pairs buy/sell executions into completed round-trip trades
4. **Metrics Engine** computes all analytics across 6 tabs
5. **Frontend** renders the dark-themed dashboard with interactive charts

## CSV Format

The tool expects Zerodha's standard tradebook CSV with these columns:

| Column | Description |
|--------|-------------|
| symbol | Instrument symbol (e.g., `NIFTY25APR23500CE`) |
| trade_date | Date of trade |
| trade_type | `buy` or `sell` |
| quantity | Number of units |
| price | Execution price |
| order_execution_time | Timestamp of execution |
| expiry_date | Contract expiry date |

## Key Formulas

| Metric | Formula |
|--------|---------|
| Profit Factor | `sum(winning P&L) / abs(sum(losing P&L))` |
| Win Rate | `winning trades / total trades * 100` |
| Sharpe Ratio | `mean(daily P&L) / stdev(daily P&L) * sqrt(252)` |
| Max Drawdown | Peak-to-trough on cumulative equity curve |
| Payoff Ratio | `avg win / avg loss` |
| Expectancy | `avg P&L per trade` |
| Recovery Factor | `total P&L / max drawdown` |

## Direction Classification

For directional analysis, PE options are flipped:
- **Futures & CE**: buy = Long (Bullish), sell = Short (Bearish)
- **PE**: buy = Short (Bearish), sell = Long (Bullish)

## License

MIT
