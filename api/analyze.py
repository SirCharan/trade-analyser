"""
Vercel serverless function for Trade Analyser.
Zero external dependencies - uses only Python stdlib.
"""
import io
import re
import csv
import json
import statistics
from collections import defaultdict
from dataclasses import dataclass, asdict
from datetime import datetime, date
from typing import Optional
from http.server import BaseHTTPRequestHandler


# ━━━ Symbol Parser ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

INDEX_UNDERLYINGS = {"NIFTY", "BANKNIFTY", "MIDCPNIFTY", "SENSEX", "FINNIFTY"}

def parse_symbol(symbol):
    m = re.match(r'^([A-Z&]+?)(\d{2})', symbol)
    if not m:
        return {"underlying": symbol, "instrument_type": "UNKNOWN", "strike": None, "is_monthly": False, "is_index": False}
    underlying = m.group(1)
    rest = symbol[len(underlying):]
    fut_match = re.match(r'^(\d{2})(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)FUT$', rest)
    if fut_match:
        return {"underlying": underlying, "instrument_type": "FUT", "strike": None, "is_monthly": True, "is_index": underlying in INDEX_UNDERLYINGS}
    opt_type = None
    if symbol.endswith("CE"):
        opt_type = "CE"; rest_body = rest[:-2]
    elif symbol.endswith("PE"):
        opt_type = "PE"; rest_body = rest[:-2]
    else:
        return {"underlying": symbol, "instrument_type": "UNKNOWN", "strike": None, "is_monthly": False, "is_index": False}
    monthly_match = re.match(r'^(\d{2})(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)(\d+(?:\.\d+)?)$', rest_body)
    if monthly_match:
        return {"underlying": underlying, "instrument_type": opt_type, "strike": float(monthly_match.group(3)), "is_monthly": True, "is_index": underlying in INDEX_UNDERLYINGS}
    weekly_match = re.match(r'^(\d{2})([1-9OND])(\d{2})(\d+(?:\.\d+)?)$', rest_body)
    if weekly_match:
        return {"underlying": underlying, "instrument_type": opt_type, "strike": float(weekly_match.group(4)), "is_monthly": False, "is_index": underlying in INDEX_UNDERLYINGS}
    return {"underlying": symbol, "instrument_type": "UNKNOWN", "strike": None, "is_monthly": False, "is_index": False}


# ━━━ Trade Matcher ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class CompletedTrade:
    symbol: str; underlying: str; instrument_type: str; strike: Optional[float]
    entry_type: str; entry_price: float; entry_quantity: float; entry_date: str
    exit_price: float; exit_date: str; expiry_date: str
    pnl: float; capital_deployed: float; pnl_pct: float
    holding_period_days: int; dte: int; is_weekly_expiry: bool
    direction: str; is_index: bool; is_monthly: bool
    def to_dict(self): return asdict(self)

@dataclass
class OpenPosition:
    symbol: str; underlying: str; instrument_type: str; strike: Optional[float]
    side: str; price: float; quantity: float; entry_date: str; expiry_date: str; is_index: bool
    def to_dict(self): return asdict(self)

def classify_direction(entry_type, instrument_type):
    if instrument_type == "PE":
        return "long" if entry_type == "sell" else "short"
    return "long" if entry_type == "buy" else "short"

def _parse_dt(s):
    s = str(s).strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try: return datetime.strptime(s, fmt)
        except ValueError: continue
    return datetime.fromisoformat(s)

def _parse_date_only(s):
    return datetime.strptime(str(s).strip()[:10], "%Y-%m-%d").date()

def match_trades(rows):
    """FIFO trade matching. rows is a list of dicts from CSV."""
    # Group by symbol
    by_symbol = defaultdict(list)
    for row in rows:
        by_symbol[row["symbol"]].append(row)

    completed, open_positions = [], []

    for symbol, executions in by_symbol.items():
        parsed = parse_symbol(symbol)
        underlying, instrument_type, strike = parsed["underlying"], parsed["instrument_type"], parsed["strike"]
        is_monthly, is_idx = parsed["is_monthly"], parsed["is_index"]

        # Sort by execution time
        executions.sort(key=lambda r: r["order_execution_time"])

        position_queue, position_side = [], None

        for row in executions:
            trade_type = row["trade_type"]
            qty = float(row["quantity"])
            price = float(row["price"])
            exec_time = row["order_execution_time"]
            expiry = row["expiry_date"]

            if position_side is None:
                position_side = trade_type
                position_queue.append({"qty": qty, "price": price, "time": exec_time, "expiry": expiry})
                continue

            if trade_type == position_side:
                position_queue.append({"qty": qty, "price": price, "time": exec_time, "expiry": expiry})
            else:
                remaining_qty = qty
                while remaining_qty > 0 and position_queue:
                    entry = position_queue[0]
                    match_qty = min(remaining_qty, entry["qty"])
                    entry_price, exit_price = entry["price"], price
                    pnl = (exit_price - entry_price) * match_qty if position_side == "buy" else (entry_price - exit_price) * match_qty
                    capital = entry_price * match_qty
                    pnl_pct = (pnl / capital * 100) if capital > 0 else 0.0
                    entry_dt, exit_dt = _parse_dt(entry["time"]), _parse_dt(exec_time)
                    expiry_dt = _parse_date_only(entry["expiry"])
                    holding = (exit_dt.date() - entry_dt.date()).days
                    dte = (expiry_dt - entry_dt.date()).days
                    completed.append(CompletedTrade(
                        symbol=symbol, underlying=underlying, instrument_type=instrument_type, strike=strike,
                        entry_type=position_side, entry_price=entry_price, entry_quantity=match_qty,
                        entry_date=entry_dt.isoformat(), exit_price=exit_price, exit_date=exit_dt.isoformat(),
                        expiry_date=str(entry["expiry"]), pnl=round(pnl, 2), capital_deployed=round(capital, 2),
                        pnl_pct=round(pnl_pct, 2), holding_period_days=holding, dte=dte,
                        is_weekly_expiry=not is_monthly, direction=classify_direction(position_side, instrument_type),
                        is_index=is_idx, is_monthly=is_monthly,
                    ))
                    entry["qty"] -= match_qty; remaining_qty -= match_qty
                    if entry["qty"] <= 0: position_queue.pop(0)
                if remaining_qty > 0:
                    position_side = trade_type
                    position_queue.append({"qty": remaining_qty, "price": price, "time": exec_time, "expiry": expiry})

        for entry in position_queue:
            if entry["qty"] > 0:
                open_positions.append(OpenPosition(
                    symbol=symbol, underlying=underlying, instrument_type=instrument_type, strike=strike,
                    side=position_side, price=entry["price"], quantity=entry["qty"],
                    entry_date=_parse_dt(entry["time"]).isoformat(), expiry_date=entry["expiry"], is_index=is_idx,
                ))

    completed.sort(key=lambda t: t.exit_date)
    return completed, open_positions


# ━━━ Metrics ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _max_consecutive(sorted_trades, cond):
    mx, cur = 0, 0
    for t in sorted_trades:
        if cond(t): cur += 1; mx = max(mx, cur)
        else: cur = 0
    return mx

def _histogram(values, num_bins=12):
    if not values: return []
    mn, mx = min(values), max(values)
    if mn == mx: return [{"bin_start": mn, "bin_end": mx, "count": len(values), "is_positive": mn >= 0}]
    w = (mx - mn) / num_bins
    return [{"bin_start": round(mn + i*w, 2), "bin_end": round(mn + (i+1)*w, 2),
             "count": sum(1 for v in values if mn + i*w <= v < mn + (i+1)*w or (i == num_bins-1 and v == mn + (i+1)*w)),
             "is_positive": (mn + i*w + mn + (i+1)*w) / 2 >= 0} for i in range(num_bins)]

def compute_all(trades, open_positions):
    return {
        "overview": _overview(trades),
        "pnl_analysis": _pnl_analysis(trades),
        "instrument_analysis": _instrument_analysis(trades),
        "expiry_analysis": _expiry_analysis(trades),
        "risk_metrics": _risk_metrics(trades),
        "trade_log": {"completed_trades": [t.to_dict() for t in trades], "open_positions": [p.to_dict() for p in open_positions]},
    }

def _overview(trades):
    if not trades:
        return {"total_pnl": 0, "total_trades": 0, "win_rate": 0, "profit_factor": 0,
                "best_trade": {"pnl": 0, "underlying": "", "symbol": ""}, "worst_trade": {"pnl": 0, "underlying": "", "symbol": ""},
                "avg_pnl_per_trade": 0, "avg_holding_period": 0, "avg_dte": 0, "equity_curve": [], "monthly_pnl": [], "long_trades": 0, "short_trades": 0}
    pnls = [t.pnl for t in trades]
    total_pnl, n = sum(pnls), len(trades)
    wins = [p for p in pnls if p > 0]; losses = [p for p in pnls if p < 0]
    best_i = max(range(n), key=lambda i: trades[i].pnl)
    worst_i = min(range(n), key=lambda i: trades[i].pnl)
    sorted_t = sorted(trades, key=lambda t: t.exit_date)
    eq, cum = [], 0
    for t in sorted_t: cum += t.pnl; eq.append({"date": t.exit_date[:10], "cumulative_pnl": round(cum, 2)})
    monthly = defaultdict(lambda: {"pnl": 0, "count": 0})
    for t in trades: monthly[t.exit_date[:7]]["pnl"] += t.pnl; monthly[t.exit_date[:7]]["count"] += 1
    mp, mc = [], 0
    for k in sorted(monthly): mc += monthly[k]["pnl"]; mp.append({"month": k, "pnl": round(monthly[k]["pnl"], 2), "trades": monthly[k]["count"], "cumulative": round(mc, 2)})
    return {
        "total_pnl": round(total_pnl, 2), "total_trades": n, "win_rate": round(len(wins)/n*100, 2),
        "profit_factor": round(sum(wins)/abs(sum(losses)), 2) if losses else 999,
        "best_trade": {"pnl": round(trades[best_i].pnl, 2), "underlying": trades[best_i].underlying, "symbol": trades[best_i].symbol},
        "worst_trade": {"pnl": round(trades[worst_i].pnl, 2), "underlying": trades[worst_i].underlying, "symbol": trades[worst_i].symbol},
        "avg_pnl_per_trade": round(total_pnl/n, 2), "avg_holding_period": round(statistics.mean([t.holding_period_days for t in trades]), 1),
        "avg_dte": round(statistics.mean([t.dte for t in trades]), 0), "equity_curve": eq, "monthly_pnl": mp,
        "long_trades": sum(1 for t in trades if t.direction == "long"), "short_trades": sum(1 for t in trades if t.direction == "short"),
    }

def _pnl_analysis(trades):
    monthly = defaultdict(list)
    for t in trades: monthly[t.exit_date[:7]].append(t)
    mt = []
    for k in sorted(monthly):
        ts = monthly[k]; pnls = [t.pnl for t in ts]; caps = [t.capital_deployed for t in ts]
        wins = [p for p in pnls if p > 0]; losses = [p for p in pnls if p < 0]; tc = sum(caps)
        mt.append({"month": k, "trades": len(ts), "gross_pnl": round(sum(pnls), 2),
                    "pnl_pct": round(sum(pnls)/tc*100, 2) if tc else 0, "win_rate": round(len(wins)/len(pnls)*100, 2),
                    "avg_pnl": round(sum(pnls)/len(pnls), 2), "largest_win": round(max(pnls), 2), "largest_loss": round(min(pnls), 2),
                    "profit_factor": round(sum(wins)/abs(sum(losses)), 2) if losses else (999 if wins else 0)})
    daily = defaultdict(float)
    for t in trades: daily[t.exit_date[:10]] += t.pnl
    heatmap = [{"date": d, "pnl": round(v, 2)} for d, v in sorted(daily.items())]
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    dow = defaultdict(list)
    for t in trades: dow[datetime.fromisoformat(t.exit_date).weekday()].append(t.pnl)
    dt = [{"day": days[i], "day_index": i, "trades": len(dow[i]), "avg_pnl": round(statistics.mean(dow[i]), 2),
           "total_pnl": round(sum(dow[i]), 2), "win_rate": round(sum(1 for p in dow[i] if p > 0)/len(dow[i])*100, 2)}
          for i in range(7) if dow.get(i)]
    dc = defaultdict(int)
    for t in trades: dc[datetime.fromisoformat(t.exit_date).weekday()] += 1
    tpd = [{"day": days[i], "day_index": i, "count": dc.get(i, 0)} for i in range(5)]
    return {"monthly_table": mt, "daily_heatmap": heatmap, "dow_table": dt, "trades_per_day": tpd}

def _instrument_analysis(trades):
    fp = sum(t.pnl for t in trades if t.instrument_type == "FUT")
    cp = sum(t.pnl for t in trades if t.instrument_type == "CE")
    pp = sum(t.pnl for t in trades if t.instrument_type == "PE")
    ip = sum(t.pnl for t in trades if t.is_index)
    sp = sum(t.pnl for t in trades if not t.is_index)
    by_ul = defaultdict(list)
    for t in trades: by_ul[t.underlying].append(t)
    ut = []
    for name, ts in by_ul.items():
        pnls = [t.pnl for t in ts]; caps = [t.capital_deployed for t in ts]; pcts = [t.pnl_pct for t in ts]
        wins = [p for p in pnls if p > 0]; tc = sum(caps)
        ut.append({"underlying": name, "is_index": ts[0].is_index, "trades": len(ts), "total_pnl": round(sum(pnls), 2),
                    "pnl_pct": round(sum(pnls)/tc*100, 2) if tc else 0, "win_rate": round(len(wins)/len(pnls)*100, 2),
                    "avg_return_pct": round(statistics.mean(pcts), 2), "capital": round(tc, 2)})
    ut.sort(key=lambda x: abs(x["total_pnl"]), reverse=True)
    sbp = sorted(ut, key=lambda x: x["total_pnl"], reverse=True)
    tw = [x for x in sbp if x["total_pnl"] > 0][:5]
    tl = [x for x in sbp if x["total_pnl"] < 0][-5:]; tl.reverse()
    sbc = sorted(ut, key=lambda x: x["capital"], reverse=True)[:10]
    cc = [{"underlying": x["underlying"], "capital": x["capital"]} for x in sbc]
    lt = [t for t in trades if t.direction == "long"]; st = [t for t in trades if t.direction == "short"]
    lp2, sp2 = sum(t.pnl for t in lt), sum(t.pnl for t in st)
    lw, sw = sum(1 for t in lt if t.pnl > 0), sum(1 for t in st if t.pnl > 0)
    d = {"long": {"pnl": round(lp2, 2), "trades": len(lt), "win_rate": round(lw/len(lt)*100, 2) if lt else 0},
         "short": {"pnl": round(sp2, 2), "trades": len(st), "win_rate": round(sw/len(st)*100, 2) if st else 0}}
    uld = defaultdict(lambda: {"long_pnl": 0, "short_pnl": 0, "long_trades": 0, "short_trades": 0, "is_index": False})
    for t in trades:
        x = uld[t.underlying]; x["is_index"] = t.is_index
        if t.direction == "long": x["long_pnl"] += t.pnl; x["long_trades"] += 1
        else: x["short_pnl"] += t.pnl; x["short_trades"] += 1
    ls = [{"underlying": n, "is_index": v["is_index"], "long_pnl": round(v["long_pnl"], 2), "short_pnl": round(v["short_pnl"], 2),
           "long_trades": v["long_trades"], "short_trades": v["short_trades"], "net_pnl": round(v["long_pnl"]+v["short_pnl"], 2)} for n, v in uld.items()]
    ls.sort(key=lambda x: abs(x["long_pnl"])+abs(x["short_pnl"]), reverse=True)
    return {"summary": {"futures_pnl": round(fp, 2), "ce_pnl": round(cp, 2), "pe_pnl": round(pp, 2), "index_pnl": round(ip, 2), "stock_pnl": round(sp, 2)},
            "underlying_table": ut, "top_winners": tw, "top_losers": tl, "capital_concentration": cc, "directional": d, "long_short_by_underlying": ls[:20]}

def _expiry_analysis(trades):
    mt = [t for t in trades if t.is_monthly]; wt = [t for t in trades if not t.is_monthly]
    mp, wp = sum(t.pnl for t in mt), sum(t.pnl for t in wt)
    mw, ww = sum(1 for t in mt if t.pnl > 0), sum(1 for t in wt if t.pnl > 0)
    mpc = [t.pnl_pct for t in mt]; wpc = [t.pnl_pct for t in wt]
    s = {"monthly_expiry_pnl": round(mp, 2), "monthly_trades": len(mt),
         "monthly_win_rate": round(mw/len(mt)*100, 2) if mt else 0,
         "weekly_expiry_pnl": round(wp, 2), "weekly_trades": len(wt),
         "weekly_win_rate": round(ww/len(wt)*100, 2) if wt else 0,
         "monthly_avg_return": round(statistics.mean(mpc), 2) if mpc else 0,
         "weekly_avg_return": round(statistics.mean(wpc), 2) if wpc else 0}
    be = defaultdict(list)
    for t in trades: be[t.expiry_date].append(t)
    ec = []
    for ed in sorted(be):
        ts = be[ed]; pnls = [t.pnl for t in ts]; wins = [p for p in pnls if p > 0]
        ec.append({"expiry_date": ed, "pnl": round(sum(pnls), 2), "trades": len(ts),
                    "win_rate": round(len(wins)/len(pnls)*100, 2), "avg_pnl": round(sum(pnls)/len(pnls), 2)})
    buckets = {"0 DTE": [], "1-3 DTE": [], "4-7 DTE": [], "7+ DTE": []}
    for t in trades:
        if t.dte <= 0: buckets["0 DTE"].append(t)
        elif t.dte <= 3: buckets["1-3 DTE"].append(t)
        elif t.dte <= 7: buckets["4-7 DTE"].append(t)
        else: buckets["7+ DTE"].append(t)
    dd = []
    for lbl in ["0 DTE", "1-3 DTE", "4-7 DTE", "7+ DTE"]:
        ts = buckets[lbl]; pnls = [t.pnl for t in ts]; wins = [p for p in pnls if p > 0]
        dd.append({"label": lbl, "pnl": round(sum(pnls), 2) if pnls else 0, "trades": len(ts),
                    "win_rate": round(len(wins)/len(pnls)*100, 2) if pnls else 0})
    return {"summary": s, "expiry_chart": ec, "dte_buckets": dd}

def _risk_metrics(trades):
    if not trades:
        return {"metrics": {k: 0 for k in ["profit_factor","payoff_ratio","expectancy","max_drawdown","max_drawdown_pct","max_consec_wins","max_consec_losses","sharpe_ratio","recovery_factor","avg_win","avg_loss","total_wins","total_losses"]},
                "abs_histogram": [], "pct_histogram": [], "scatter_data": []}
    pnls = [t.pnl for t in trades]; wins = [p for p in pnls if p > 0]; losses = [p for p in pnls if p < 0]
    tp, n = sum(pnls), len(trades)
    pf = sum(wins)/abs(sum(losses)) if losses else 999
    aw = statistics.mean(wins) if wins else 0; al = abs(statistics.mean(losses)) if losses else 0
    pr = aw/al if al > 0 else 999
    st = sorted(trades, key=lambda t: t.exit_date)
    cum, peak, mdd = 0, 0, 0
    for t in st:
        cum += t.pnl
        if cum > peak: peak = cum
        dd = peak - cum
        if dd > mdd: mdd = dd
    ddp = (mdd/peak*100) if peak > 0 else 0
    dpnl = defaultdict(float)
    for t in st: dpnl[t.exit_date[:10]] += t.pnl
    dr = list(dpnl.values())
    sharpe = (statistics.mean(dr)/statistics.stdev(dr))*(252**0.5) if len(dr) >= 2 and statistics.stdev(dr) > 0 else 0
    rf = tp/mdd if mdd > 0 else 999
    return {
        "metrics": {"profit_factor": round(pf, 2), "payoff_ratio": round(pr, 2), "expectancy": round(tp/n, 2),
                     "max_drawdown": round(mdd, 2), "max_drawdown_pct": round(ddp, 2),
                     "max_consec_wins": _max_consecutive(st, lambda t: t.pnl > 0),
                     "max_consec_losses": _max_consecutive(st, lambda t: t.pnl < 0),
                     "sharpe_ratio": round(sharpe, 2), "recovery_factor": round(rf, 2),
                     "avg_win": round(aw, 2), "avg_loss": round(al, 2),
                     "total_wins": round(sum(wins), 2), "total_losses": round(abs(sum(losses)), 2)},
        "abs_histogram": _histogram(pnls), "pct_histogram": _histogram([t.pnl_pct for t in trades]),
        "scatter_data": [{"capital": round(t.capital_deployed, 2), "pnl": round(t.pnl, 2), "is_positive": t.pnl >= 0, "symbol": t.symbol} for t in trades],
    }


# ━━━ Multipart Parser ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def parse_multipart(body, content_type):
    """Extract file content from multipart/form-data body."""
    # Get boundary from content-type
    for part in content_type.split(";"):
        part = part.strip()
        if part.startswith("boundary="):
            boundary = part[9:].strip('"')
            break
    else:
        return None

    boundary_bytes = ("--" + boundary).encode()
    parts = body.split(boundary_bytes)

    for part in parts:
        if b"Content-Disposition" not in part:
            continue
        # Split headers from content
        header_end = part.find(b"\r\n\r\n")
        if header_end == -1:
            continue
        headers = part[:header_end].decode("utf-8", errors="replace")
        content = part[header_end + 4:]
        # Remove trailing \r\n--
        if content.endswith(b"\r\n"):
            content = content[:-2]
        if content.endswith(b"--"):
            content = content[:-2]
        if content.endswith(b"\r\n"):
            content = content[:-2]
        if 'name="file"' in headers or 'filename=' in headers:
            return content.decode("utf-8", errors="replace")

    return None


# ━━━ Vercel Handler ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            content_type = self.headers.get("Content-Type", "")

            # Parse multipart to get CSV content
            csv_content = parse_multipart(body, content_type)
            if not csv_content:
                self._json_response(400, {"error": "No CSV file found in request"})
                return

            # Parse CSV
            reader = csv.DictReader(io.StringIO(csv_content))
            rows = []
            for row in reader:
                # Normalize column names
                cleaned = {k.strip().lower(): v.strip() for k, v in row.items()}
                rows.append(cleaned)

            if not rows:
                self._json_response(400, {"error": "Empty CSV file"})
                return

            # Check required columns
            required = {"symbol", "trade_type", "quantity", "price", "order_execution_time", "expiry_date"}
            actual = set(rows[0].keys())
            missing = required - actual
            if missing:
                self._json_response(400, {"error": f"Missing columns: {missing}"})
                return

            # Match trades and compute metrics
            completed, open_pos = match_trades(rows)
            result = compute_all(completed, open_pos)

            self._json_response(200, result)

        except Exception as e:
            self._json_response(500, {"error": str(e)})

    def do_GET(self):
        self._json_response(200, {"status": "ok"})

    def _json_response(self, status, data):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()
