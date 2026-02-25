# LLM Context for Trade Analyser

This file provides context for LLMs working on this codebase.

## Architecture

```
├── api/analyze.py           # Vercel serverless function (all-in-one backend)
├── backend/                 # Local development backend (modular)
│   ├── main.py             # FastAPI entry point
│   ├── symbol_parser.py    # Zerodha F&O symbol parsing
│   ├── trade_matcher.py    # FIFO trade matching engine
│   └── metrics.py          # All metric computations (6 tabs)
├── frontend/src/
│   ├── App.jsx             # Main app: CSV upload + tab routing
│   ├── utils/format.js     # INR formatting, color helpers
│   └── tabs/               # One component per dashboard tab
│       ├── Overview.jsx
│       ├── PnLAnalysis.jsx
│       ├── InstrumentAnalysis.jsx
│       ├── ExpiryAnalysis.jsx
│       ├── RiskMetrics.jsx
│       └── TradeLog.jsx
└── vercel.json             # Vercel deployment config
```

## Data Flow

1. User uploads CSV via `FileUpload` in `App.jsx`
2. `POST /api/analyze` sends CSV to backend
3. Backend pipeline: `CSV → parse symbols → FIFO match trades → compute metrics → JSON`
4. Frontend receives single JSON response, passes sections to tab components
5. Each tab renders its own charts/tables from the pre-computed data

## Key Design Decisions

- **Single API endpoint**: All analysis returned in one JSON response (~400KB) to avoid multiple round-trips
- **All-in-one serverless file**: `api/analyze.py` bundles all logic for Vercel deployment. `backend/` directory has modular files for local dev
- **FIFO matching per symbol**: Each unique symbol is matched independently. First execution sets position direction. Partial fills create multiple completed trades
- **PE direction flipped**: Buy PE = bearish exposure (short), Sell PE = bullish exposure (long). This is the standard convention for directional analysis
- **Weekly vs monthly detection**: Based on symbol format, not calendar calculation. 3-letter month code = monthly, numeric day code = weekly
- **INR formatting**: `₹1.35L` (lakh), `₹44.6K` (thousand), `₹12,34,567` (full Indian notation in tables)

## Symbol Formats

| Type | Example | Pattern |
|------|---------|---------|
| Monthly option | `NIFTY25APR23500CE` | `{UNDERLYING}{YY}{MMM}{STRIKE}{CE/PE}` |
| Weekly option | `NIFTY2540323000PE` | `{UNDERLYING}{YY}{M}{DD}{STRIKE}{CE/PE}` |
| Future | `NIFTY25APRFUT` | `{UNDERLYING}{YY}{MMM}FUT` |

Weekly month codes: 1-9 = Jan-Sep, O = Oct, N = Nov, D = Dec

## Index Underlyings

`{NIFTY, BANKNIFTY, MIDCPNIFTY, SENSEX, FINNIFTY}` — BSE is a stock (BSE Ltd), not an index.

## Testing

Upload the sample CSV in `.context/attachments/`. Expected: ~616 completed trades, ~57 open positions, ~₹2.6L total P&L.
