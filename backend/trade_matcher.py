from dataclasses import dataclass, asdict
from datetime import datetime, date
from typing import Optional
from collections import defaultdict

import pandas as pd

from symbol_parser import parse_symbol


@dataclass
class CompletedTrade:
    symbol: str
    underlying: str
    instrument_type: str       # CE, PE, FUT
    strike: Optional[float]
    entry_type: str            # "buy" or "sell" (the opening side)
    entry_price: float
    entry_quantity: float
    entry_date: str            # ISO date string
    exit_price: float
    exit_date: str             # ISO date string
    expiry_date: str           # ISO date string
    pnl: float
    capital_deployed: float
    pnl_pct: float
    holding_period_days: int
    dte: int                   # days to expiry at entry
    is_weekly_expiry: bool
    direction: str             # "long" or "short" (market direction, PE-adjusted)
    is_index: bool
    is_monthly: bool

    def to_dict(self):
        return asdict(self)


@dataclass
class OpenPosition:
    symbol: str
    underlying: str
    instrument_type: str
    strike: Optional[float]
    side: str                  # "buy" or "sell"
    price: float
    quantity: float
    entry_date: str
    expiry_date: str
    is_index: bool

    def to_dict(self):
        return asdict(self)


def classify_direction(entry_type: str, instrument_type: str) -> str:
    """Classify market direction.
    FUT/CE: buy = long (bullish), sell = short (bearish)
    PE: flipped - buy PE = short (bearish), sell PE = long (bullish)
    """
    if instrument_type == "PE":
        return "long" if entry_type == "sell" else "short"
    else:
        return "long" if entry_type == "buy" else "short"


def match_trades(df: pd.DataFrame) -> tuple[list[CompletedTrade], list[OpenPosition]]:
    """FIFO trade matching on raw execution data.

    Args:
        df: DataFrame with columns: symbol, trade_type, quantity, price,
            order_execution_time, expiry_date

    Returns:
        (completed_trades, open_positions)
    """
    completed = []
    open_positions = []

    # Group by symbol
    grouped = df.groupby("symbol")

    for symbol, group in grouped:
        parsed = parse_symbol(symbol)
        underlying = parsed["underlying"]
        instrument_type = parsed["instrument_type"]
        strike = parsed["strike"]
        is_monthly = parsed["is_monthly"]
        is_idx = parsed["is_index"]

        # Sort by execution time
        executions = group.sort_values("order_execution_time").reset_index(drop=True)

        # Position queue: list of (qty_remaining, price, datetime_str, expiry_date)
        position_queue = []
        position_side = None  # "buy" or "sell" - the opening side

        for _, row in executions.iterrows():
            trade_type = row["trade_type"]  # "buy" or "sell"
            qty = float(row["quantity"])
            price = float(row["price"])
            exec_time = str(row["order_execution_time"])
            expiry = str(row["expiry_date"])

            if position_side is None:
                # First execution establishes direction
                position_side = trade_type
                position_queue.append({
                    "qty": qty,
                    "price": price,
                    "time": exec_time,
                    "expiry": expiry,
                })
                continue

            if trade_type == position_side:
                # Adding to position
                position_queue.append({
                    "qty": qty,
                    "price": price,
                    "time": exec_time,
                    "expiry": expiry,
                })
            else:
                # Closing position (opposite side) - match FIFO
                remaining_qty = qty
                while remaining_qty > 0 and position_queue:
                    entry = position_queue[0]
                    match_qty = min(remaining_qty, entry["qty"])

                    # Compute P&L
                    entry_price = entry["price"]
                    exit_price = price
                    if position_side == "buy":
                        pnl = (exit_price - entry_price) * match_qty
                    else:
                        pnl = (entry_price - exit_price) * match_qty

                    capital = entry_price * match_qty
                    pnl_pct = (pnl / capital * 100) if capital > 0 else 0.0

                    # Dates
                    entry_dt = _parse_date(entry["time"])
                    exit_dt = _parse_date(exec_time)
                    expiry_dt = _parse_date_only(entry["expiry"])

                    holding = (exit_dt.date() - entry_dt.date()).days
                    dte = (expiry_dt - entry_dt.date()).days

                    direction = classify_direction(position_side, instrument_type)

                    completed.append(CompletedTrade(
                        symbol=symbol,
                        underlying=underlying,
                        instrument_type=instrument_type,
                        strike=strike,
                        entry_type=position_side,
                        entry_price=entry_price,
                        entry_quantity=match_qty,
                        entry_date=entry_dt.isoformat(),
                        exit_price=exit_price,
                        exit_date=exit_dt.isoformat(),
                        expiry_date=str(entry["expiry"]),
                        pnl=round(pnl, 2),
                        capital_deployed=round(capital, 2),
                        pnl_pct=round(pnl_pct, 2),
                        holding_period_days=holding,
                        dte=dte,
                        is_weekly_expiry=not is_monthly,
                        direction=direction,
                        is_index=is_idx,
                        is_monthly=is_monthly,
                    ))

                    # Update quantities
                    entry["qty"] -= match_qty
                    remaining_qty -= match_qty

                    if entry["qty"] <= 0:
                        position_queue.pop(0)

                # If we over-closed, the remaining qty flips the position
                if remaining_qty > 0:
                    position_side = trade_type
                    position_queue.append({
                        "qty": remaining_qty,
                        "price": price,
                        "time": exec_time,
                        "expiry": expiry,
                    })

        # Remaining queue = open positions
        for entry in position_queue:
            if entry["qty"] > 0:
                open_positions.append(OpenPosition(
                    symbol=symbol,
                    underlying=underlying,
                    instrument_type=instrument_type,
                    strike=strike,
                    side=position_side,
                    price=entry["price"],
                    quantity=entry["qty"],
                    entry_date=_parse_date(entry["time"]).isoformat(),
                    expiry_date=entry["expiry"],
                    is_index=is_idx,
                ))

    # Sort completed trades by exit date
    completed.sort(key=lambda t: t.exit_date)

    return completed, open_positions


def _parse_date(s: str) -> datetime:
    """Parse datetime string, handling both ISO format and date-only."""
    s = str(s).strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return datetime.fromisoformat(s)


def _parse_date_only(s: str) -> date:
    """Parse date-only string."""
    s = str(s).strip()[:10]
    return datetime.strptime(s, "%Y-%m-%d").date()
