import statistics
from collections import defaultdict
from datetime import datetime, date

from trade_matcher import CompletedTrade, OpenPosition


def compute_all(trades: list[CompletedTrade], open_positions: list[OpenPosition]) -> dict:
    """Compute all metrics for all 6 tabs."""
    return {
        "overview": _overview(trades),
        "pnl_analysis": _pnl_analysis(trades),
        "instrument_analysis": _instrument_analysis(trades),
        "expiry_analysis": _expiry_analysis(trades),
        "risk_metrics": _risk_metrics(trades),
        "trade_log": _trade_log(trades, open_positions),
    }


# ─── Tab 1: Overview ────────────────────────────────────────────────────────

def _overview(trades: list[CompletedTrade]) -> dict:
    if not trades:
        return _empty_overview()

    pnls = [t.pnl for t in trades]
    total_pnl = sum(pnls)
    total_trades = len(trades)
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    win_rate = len(wins) / total_trades * 100 if total_trades else 0
    profit_factor = sum(wins) / abs(sum(losses)) if losses else float('inf')

    best_idx = max(range(total_trades), key=lambda i: trades[i].pnl)
    worst_idx = min(range(total_trades), key=lambda i: trades[i].pnl)

    holdings = [t.holding_period_days for t in trades]
    dtes = [t.dte for t in trades]
    avg_holding = statistics.mean(holdings) if holdings else 0
    avg_dte = statistics.mean(dtes) if dtes else 0

    # Equity curve (cumulative P&L by exit date)
    sorted_trades = sorted(trades, key=lambda t: t.exit_date)
    equity_curve = []
    cumulative = 0
    for t in sorted_trades:
        cumulative += t.pnl
        equity_curve.append({
            "date": t.exit_date[:10],
            "cumulative_pnl": round(cumulative, 2),
        })

    # Monthly P&L
    monthly = defaultdict(lambda: {"pnl": 0, "count": 0})
    for t in trades:
        month_key = t.exit_date[:7]  # "YYYY-MM"
        monthly[month_key]["pnl"] += t.pnl
        monthly[month_key]["count"] += 1

    monthly_pnl = []
    cum = 0
    for key in sorted(monthly.keys()):
        cum += monthly[key]["pnl"]
        monthly_pnl.append({
            "month": key,
            "pnl": round(monthly[key]["pnl"], 2),
            "trades": monthly[key]["count"],
            "cumulative": round(cum, 2),
        })

    long_trades = sum(1 for t in trades if t.direction == "long")
    short_trades = sum(1 for t in trades if t.direction == "short")

    return {
        "total_pnl": round(total_pnl, 2),
        "total_trades": total_trades,
        "win_rate": round(win_rate, 2),
        "profit_factor": round(profit_factor, 2),
        "best_trade": {
            "pnl": round(trades[best_idx].pnl, 2),
            "underlying": trades[best_idx].underlying,
            "symbol": trades[best_idx].symbol,
        },
        "worst_trade": {
            "pnl": round(trades[worst_idx].pnl, 2),
            "underlying": trades[worst_idx].underlying,
            "symbol": trades[worst_idx].symbol,
        },
        "avg_pnl_per_trade": round(total_pnl / total_trades, 2),
        "avg_holding_period": round(avg_holding, 1),
        "avg_dte": round(avg_dte, 0),
        "equity_curve": equity_curve,
        "monthly_pnl": monthly_pnl,
        "long_trades": long_trades,
        "short_trades": short_trades,
    }


def _empty_overview():
    return {
        "total_pnl": 0, "total_trades": 0, "win_rate": 0, "profit_factor": 0,
        "best_trade": {"pnl": 0, "underlying": "", "symbol": ""},
        "worst_trade": {"pnl": 0, "underlying": "", "symbol": ""},
        "avg_pnl_per_trade": 0, "avg_holding_period": 0, "avg_dte": 0,
        "equity_curve": [], "monthly_pnl": [], "long_trades": 0, "short_trades": 0,
    }


# ─── Tab 2: P&L Analysis ────────────────────────────────────────────────────

def _pnl_analysis(trades: list[CompletedTrade]) -> dict:
    # Monthly performance table
    monthly = defaultdict(list)
    for t in trades:
        month_key = t.exit_date[:7]
        monthly[month_key].append(t)

    monthly_table = []
    for key in sorted(monthly.keys()):
        month_trades = monthly[key]
        pnls = [t.pnl for t in month_trades]
        caps = [t.capital_deployed for t in month_trades]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]
        total_cap = sum(caps)

        monthly_table.append({
            "month": key,
            "trades": len(month_trades),
            "gross_pnl": round(sum(pnls), 2),
            "pnl_pct": round(sum(pnls) / total_cap * 100, 2) if total_cap else 0,
            "win_rate": round(len(wins) / len(pnls) * 100, 2) if pnls else 0,
            "avg_pnl": round(sum(pnls) / len(pnls), 2) if pnls else 0,
            "largest_win": round(max(pnls), 2) if pnls else 0,
            "largest_loss": round(min(pnls), 2) if pnls else 0,
            "profit_factor": round(sum(wins) / abs(sum(losses)), 2) if losses else (float('inf') if wins else 0),
        })

    # Daily P&L heatmap
    daily = defaultdict(float)
    for t in trades:
        day = t.exit_date[:10]
        daily[day] += t.pnl

    daily_heatmap = [{"date": d, "pnl": round(v, 2)} for d, v in sorted(daily.items())]

    # Day of week performance
    dow_data = defaultdict(list)
    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    for t in trades:
        dt = datetime.fromisoformat(t.exit_date)
        dow = dt.weekday()
        dow_data[dow].append(t.pnl)

    dow_table = []
    for i in range(7):
        pnls = dow_data.get(i, [])
        if not pnls:
            continue
        wins = [p for p in pnls if p > 0]
        dow_table.append({
            "day": day_names[i],
            "day_index": i,
            "trades": len(pnls),
            "avg_pnl": round(statistics.mean(pnls), 2) if pnls else 0,
            "total_pnl": round(sum(pnls), 2),
            "win_rate": round(len(wins) / len(pnls) * 100, 2) if pnls else 0,
        })

    # Trades per day
    dow_counts = defaultdict(int)
    for t in trades:
        dt = datetime.fromisoformat(t.exit_date)
        dow_counts[dt.weekday()] += 1

    trades_per_day = [
        {"day": day_names[i], "day_index": i, "count": dow_counts.get(i, 0)}
        for i in range(5)  # Mon-Fri only
    ]

    return {
        "monthly_table": monthly_table,
        "daily_heatmap": daily_heatmap,
        "dow_table": dow_table,
        "trades_per_day": trades_per_day,
    }


# ─── Tab 3: Instrument Analysis ─────────────────────────────────────────────

def _instrument_analysis(trades: list[CompletedTrade]) -> dict:
    # Summary cards
    futures_pnl = sum(t.pnl for t in trades if t.instrument_type == "FUT")
    ce_pnl = sum(t.pnl for t in trades if t.instrument_type == "CE")
    pe_pnl = sum(t.pnl for t in trades if t.instrument_type == "PE")
    index_pnl = sum(t.pnl for t in trades if t.is_index)
    stock_pnl = sum(t.pnl for t in trades if not t.is_index)

    # Group by underlying
    by_underlying = defaultdict(list)
    for t in trades:
        by_underlying[t.underlying].append(t)

    underlying_table = []
    for name, ul_trades in by_underlying.items():
        pnls = [t.pnl for t in ul_trades]
        caps = [t.capital_deployed for t in ul_trades]
        pnl_pcts = [t.pnl_pct for t in ul_trades]
        wins = [p for p in pnls if p > 0]
        total_cap = sum(caps)
        is_idx = ul_trades[0].is_index

        underlying_table.append({
            "underlying": name,
            "is_index": is_idx,
            "trades": len(ul_trades),
            "total_pnl": round(sum(pnls), 2),
            "pnl_pct": round(sum(pnls) / total_cap * 100, 2) if total_cap else 0,
            "win_rate": round(len(wins) / len(pnls) * 100, 2) if pnls else 0,
            "avg_return_pct": round(statistics.mean(pnl_pcts), 2) if pnl_pcts else 0,
            "capital": round(total_cap, 2),
        })

    underlying_table.sort(key=lambda x: abs(x["total_pnl"]), reverse=True)

    # Top winners & losers
    sorted_by_pnl = sorted(underlying_table, key=lambda x: x["total_pnl"], reverse=True)
    top_winners = [x for x in sorted_by_pnl if x["total_pnl"] > 0][:5]
    top_losers = [x for x in sorted_by_pnl if x["total_pnl"] < 0][-5:]
    top_losers.reverse()

    # Capital concentration (top 10)
    sorted_by_capital = sorted(underlying_table, key=lambda x: x["capital"], reverse=True)[:10]
    capital_concentration = [
        {"underlying": x["underlying"], "capital": x["capital"]}
        for x in sorted_by_capital
    ]

    # Directional analysis
    long_trades = [t for t in trades if t.direction == "long"]
    short_trades = [t for t in trades if t.direction == "short"]

    long_pnl = sum(t.pnl for t in long_trades)
    short_pnl = sum(t.pnl for t in short_trades)
    long_wins = sum(1 for t in long_trades if t.pnl > 0)
    short_wins = sum(1 for t in short_trades if t.pnl > 0)

    directional = {
        "long": {
            "pnl": round(long_pnl, 2),
            "trades": len(long_trades),
            "win_rate": round(long_wins / len(long_trades) * 100, 2) if long_trades else 0,
        },
        "short": {
            "pnl": round(short_pnl, 2),
            "trades": len(short_trades),
            "win_rate": round(short_wins / len(short_trades) * 100, 2) if short_trades else 0,
        },
    }

    # Long vs short by underlying (top 20)
    ul_direction = defaultdict(lambda: {"long_pnl": 0, "short_pnl": 0,
                                         "long_trades": 0, "short_trades": 0,
                                         "is_index": False})
    for t in trades:
        d = ul_direction[t.underlying]
        d["is_index"] = t.is_index
        if t.direction == "long":
            d["long_pnl"] += t.pnl
            d["long_trades"] += 1
        else:
            d["short_pnl"] += t.pnl
            d["short_trades"] += 1

    long_short_list = []
    for name, d in ul_direction.items():
        long_short_list.append({
            "underlying": name,
            "is_index": d["is_index"],
            "long_pnl": round(d["long_pnl"], 2),
            "short_pnl": round(d["short_pnl"], 2),
            "long_trades": d["long_trades"],
            "short_trades": d["short_trades"],
            "net_pnl": round(d["long_pnl"] + d["short_pnl"], 2),
        })

    long_short_list.sort(key=lambda x: abs(x["long_pnl"]) + abs(x["short_pnl"]), reverse=True)
    long_short_top20 = long_short_list[:20]

    return {
        "summary": {
            "futures_pnl": round(futures_pnl, 2),
            "ce_pnl": round(ce_pnl, 2),
            "pe_pnl": round(pe_pnl, 2),
            "index_pnl": round(index_pnl, 2),
            "stock_pnl": round(stock_pnl, 2),
        },
        "underlying_table": underlying_table,
        "top_winners": top_winners,
        "top_losers": top_losers,
        "capital_concentration": capital_concentration,
        "directional": directional,
        "long_short_by_underlying": long_short_top20,
    }


# ─── Tab 4: Expiry Analysis ─────────────────────────────────────────────────

def _expiry_analysis(trades: list[CompletedTrade]) -> dict:
    # Monthly vs weekly summary
    monthly_trades = [t for t in trades if t.is_monthly]
    weekly_trades = [t for t in trades if not t.is_monthly]

    monthly_pnl = sum(t.pnl for t in monthly_trades)
    weekly_pnl = sum(t.pnl for t in weekly_trades)
    monthly_wins = sum(1 for t in monthly_trades if t.pnl > 0)
    weekly_wins = sum(1 for t in weekly_trades if t.pnl > 0)

    monthly_pcts = [t.pnl_pct for t in monthly_trades]
    weekly_pcts = [t.pnl_pct for t in weekly_trades]

    summary = {
        "monthly_expiry_pnl": round(monthly_pnl, 2),
        "monthly_trades": len(monthly_trades),
        "monthly_win_rate": round(monthly_wins / len(monthly_trades) * 100, 2) if monthly_trades else 0,
        "weekly_expiry_pnl": round(weekly_pnl, 2),
        "weekly_trades": len(weekly_trades),
        "weekly_win_rate": round(weekly_wins / len(weekly_trades) * 100, 2) if weekly_trades else 0,
        "monthly_avg_return": round(statistics.mean(monthly_pcts), 2) if monthly_pcts else 0,
        "weekly_avg_return": round(statistics.mean(weekly_pcts), 2) if weekly_pcts else 0,
    }

    # P&L by expiry date
    by_expiry = defaultdict(list)
    for t in trades:
        by_expiry[t.expiry_date].append(t)

    expiry_chart = []
    for exp_date in sorted(by_expiry.keys()):
        exp_trades = by_expiry[exp_date]
        pnls = [t.pnl for t in exp_trades]
        wins = [p for p in pnls if p > 0]
        expiry_chart.append({
            "expiry_date": exp_date,
            "pnl": round(sum(pnls), 2),
            "trades": len(exp_trades),
            "win_rate": round(len(wins) / len(pnls) * 100, 2) if pnls else 0,
            "avg_pnl": round(sum(pnls) / len(pnls), 2) if pnls else 0,
        })

    # DTE buckets
    dte_buckets = {
        "0_dte": {"label": "0 DTE", "trades": [], "min": 0, "max": 0},
        "1_3_dte": {"label": "1-3 DTE", "trades": [], "min": 1, "max": 3},
        "4_7_dte": {"label": "4-7 DTE", "trades": [], "min": 4, "max": 7},
        "7_plus_dte": {"label": "7+ DTE", "trades": [], "min": 8, "max": 99999},
    }

    for t in trades:
        dte = t.dte
        if dte <= 0:
            dte_buckets["0_dte"]["trades"].append(t)
        elif dte <= 3:
            dte_buckets["1_3_dte"]["trades"].append(t)
        elif dte <= 7:
            dte_buckets["4_7_dte"]["trades"].append(t)
        else:
            dte_buckets["7_plus_dte"]["trades"].append(t)

    dte_data = []
    for key in ["0_dte", "1_3_dte", "4_7_dte", "7_plus_dte"]:
        bucket = dte_buckets[key]
        bucket_trades = bucket["trades"]
        pnls = [t.pnl for t in bucket_trades]
        wins = [p for p in pnls if p > 0]
        dte_data.append({
            "label": bucket["label"],
            "pnl": round(sum(pnls), 2) if pnls else 0,
            "trades": len(bucket_trades),
            "win_rate": round(len(wins) / len(pnls) * 100, 2) if pnls else 0,
        })

    return {
        "summary": summary,
        "expiry_chart": expiry_chart,
        "dte_buckets": dte_data,
    }


# ─── Tab 5: Risk & Metrics ──────────────────────────────────────────────────

def _risk_metrics(trades: list[CompletedTrade]) -> dict:
    if not trades:
        return _empty_risk()

    pnls = [t.pnl for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]

    total_pnl = sum(pnls)
    total_trades = len(trades)

    # Profit Factor
    profit_factor = sum(wins) / abs(sum(losses)) if losses else float('inf')

    # Payoff Ratio
    avg_win = statistics.mean(wins) if wins else 0
    avg_loss = abs(statistics.mean(losses)) if losses else 0
    payoff_ratio = avg_win / avg_loss if avg_loss > 0 else float('inf')

    # Expectancy (avg P&L per trade)
    expectancy = total_pnl / total_trades if total_trades else 0

    # Max Drawdown
    sorted_trades = sorted(trades, key=lambda t: t.exit_date)
    cumulative = 0
    peak = 0
    max_dd = 0
    for t in sorted_trades:
        cumulative += t.pnl
        if cumulative > peak:
            peak = cumulative
        drawdown = peak - cumulative
        if drawdown > max_dd:
            max_dd = drawdown
    dd_pct = (max_dd / peak * 100) if peak > 0 else 0

    # Max consecutive wins/losses
    max_consec_wins = _max_consecutive(sorted_trades, lambda t: t.pnl > 0)
    max_consec_losses = _max_consecutive(sorted_trades, lambda t: t.pnl < 0)

    # Sharpe Ratio (annualized, using daily P&L)
    daily_pnl = defaultdict(float)
    for t in sorted_trades:
        day = t.exit_date[:10]
        daily_pnl[day] += t.pnl
    daily_returns = list(daily_pnl.values())
    if len(daily_returns) >= 2:
        mean_r = statistics.mean(daily_returns)
        std_r = statistics.stdev(daily_returns)
        sharpe = (mean_r / std_r) * (252 ** 0.5) if std_r > 0 else 0
    else:
        sharpe = 0

    # Recovery Factor
    recovery_factor = total_pnl / max_dd if max_dd > 0 else float('inf')

    # Total wins/losses
    total_wins_amount = sum(wins)
    total_losses_amount = abs(sum(losses))

    # P&L Distribution - Absolute
    abs_histogram = _compute_histogram(pnls, 12)

    # P&L Distribution - Percentage
    pnl_pcts = [t.pnl_pct for t in trades]
    pct_histogram = _compute_histogram(pnl_pcts, 12)

    # Risk-Reward scatter
    scatter_data = [
        {
            "capital": round(t.capital_deployed, 2),
            "pnl": round(t.pnl, 2),
            "is_positive": t.pnl >= 0,
            "symbol": t.symbol,
        }
        for t in trades
    ]

    return {
        "metrics": {
            "profit_factor": round(profit_factor, 2),
            "payoff_ratio": round(payoff_ratio, 2) if payoff_ratio != float('inf') else 999,
            "expectancy": round(expectancy, 2),
            "max_drawdown": round(max_dd, 2),
            "max_drawdown_pct": round(dd_pct, 2),
            "max_consec_wins": max_consec_wins,
            "max_consec_losses": max_consec_losses,
            "sharpe_ratio": round(sharpe, 2),
            "recovery_factor": round(recovery_factor, 2) if recovery_factor != float('inf') else 999,
            "avg_win": round(avg_win, 2),
            "avg_loss": round(avg_loss, 2),
            "total_wins": round(total_wins_amount, 2),
            "total_losses": round(total_losses_amount, 2),
        },
        "abs_histogram": abs_histogram,
        "pct_histogram": pct_histogram,
        "scatter_data": scatter_data,
    }


def _empty_risk():
    return {
        "metrics": {k: 0 for k in [
            "profit_factor", "payoff_ratio", "expectancy", "max_drawdown",
            "max_drawdown_pct", "max_consec_wins", "max_consec_losses",
            "sharpe_ratio", "recovery_factor", "avg_win", "avg_loss",
            "total_wins", "total_losses"
        ]},
        "abs_histogram": [],
        "pct_histogram": [],
        "scatter_data": [],
    }


def _max_consecutive(sorted_trades, condition_fn):
    max_streak = 0
    current = 0
    for t in sorted_trades:
        if condition_fn(t):
            current += 1
            max_streak = max(max_streak, current)
        else:
            current = 0
    return max_streak


def _compute_histogram(values: list[float], num_bins: int) -> list[dict]:
    if not values:
        return []
    min_val = min(values)
    max_val = max(values)
    if min_val == max_val:
        return [{"bin_start": min_val, "bin_end": max_val, "count": len(values), "is_positive": min_val >= 0}]

    bin_width = (max_val - min_val) / num_bins
    bins = []
    for i in range(num_bins):
        start = min_val + i * bin_width
        end = start + bin_width
        count = sum(1 for v in values if start <= v < end or (i == num_bins - 1 and v == end))
        mid = (start + end) / 2
        bins.append({
            "bin_start": round(start, 2),
            "bin_end": round(end, 2),
            "count": count,
            "is_positive": mid >= 0,
        })
    return bins


# ─── Tab 6: Trade Log ───────────────────────────────────────────────────────

def _trade_log(trades: list[CompletedTrade], open_positions: list[OpenPosition]) -> dict:
    return {
        "completed_trades": [t.to_dict() for t in trades],
        "open_positions": [p.to_dict() for p in open_positions],
    }
