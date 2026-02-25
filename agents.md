# Agent Guide for Trade Analyser

Task definitions and extension points for AI coding agents.

## Common Tasks

### Add a new metric to Risk & Metrics tab
1. **Backend**: Add computation in `backend/metrics.py` → `_risk_metrics()` function. Add the value to the `metrics` dict return.
2. **Serverless**: Mirror the change in `api/analyze.py` → `_risk_metrics()` function.
3. **Frontend**: Add a `<MetricCard>` in `frontend/src/tabs/RiskMetrics.jsx` inside the metrics grid.

### Add a new tab
1. **Backend**: Add a new function `_new_tab(trades)` in `metrics.py`. Call it from `compute_all()`.
2. **Serverless**: Mirror in `api/analyze.py`.
3. **Frontend**: Create `frontend/src/tabs/NewTab.jsx`. Import in `App.jsx`, add to `TABS` array and `tabContent` array.

### Support a new broker CSV format
1. **Backend**: The CSV parsing happens in `main.py` → `analyze()`. Add column mapping logic to normalize the new broker's columns to the expected format: `symbol, trade_type, quantity, price, order_execution_time, expiry_date`.
2. **Symbol Parser**: If the broker uses different symbol naming, add parsing logic in `symbol_parser.py` → `parse_symbol()`.

### Add a new chart to an existing tab
1. **Backend**: If new data is needed, add it to the relevant `_tab_name()` function in `metrics.py`.
2. **Frontend**: Import the Recharts component you need, add it to the tab's JSX.

## File Quick Reference

| File | Purpose | When to edit |
|------|---------|-------------|
| `backend/symbol_parser.py` | Parse Zerodha symbols | New symbol formats, new underlyings |
| `backend/trade_matcher.py` | FIFO trade matching | Matching logic changes, new trade fields |
| `backend/metrics.py` | All metric computation | New metrics, new charts, new tabs |
| `backend/main.py` | FastAPI endpoint | New endpoints, CSV format changes |
| `api/analyze.py` | Vercel serverless (all-in-one) | Must mirror any backend changes |
| `frontend/src/App.jsx` | Main app + routing | New tabs, upload logic |
| `frontend/src/utils/format.js` | INR formatting | New format functions |
| `frontend/src/tabs/*.jsx` | Tab UI components | New charts, new tables, layout changes |

## Architecture Constraints

- `api/analyze.py` must remain a single file (Vercel serverless constraint)
- The JSON response from `/api/analyze` must fit in memory (~400KB for 1200 rows)
- Frontend uses Recharts — all chart types available: AreaChart, BarChart, ComposedChart, PieChart, ScatterChart, RadarChart
- Dark theme colors defined in `frontend/src/index.css` as CSS variables
