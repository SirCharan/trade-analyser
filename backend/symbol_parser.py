import re

INDEX_UNDERLYINGS = {"NIFTY", "BANKNIFTY", "MIDCPNIFTY", "SENSEX", "FINNIFTY"}

MONTH_CODES = {"JAN", "FEB", "MAR", "APR", "MAY", "JUN",
               "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"}

# Weekly month encoding: 1-9 for Jan-Sep, O=Oct, N=Nov, D=Dec
WEEKLY_MONTH_MAP = {
    '1': 1, '2': 2, '3': 3, '4': 4, '5': 5,
    '6': 6, '7': 7, '8': 8, '9': 9,
    'O': 10, 'N': 11, 'D': 12
}


def parse_symbol(symbol: str) -> dict:
    """Parse a Zerodha F&O symbol into components.

    Returns dict with keys:
        underlying: str (e.g. "NIFTY", "BSE", "M&M")
        instrument_type: str ("CE", "PE", "FUT")
        strike: float | None
        is_monthly: bool
        is_index: bool
    """
    # Extract underlying: all leading [A-Z&]+ before the 2-digit year
    m = re.match(r'^([A-Z&]+?)(\d{2})', symbol)
    if not m:
        return _fallback(symbol)

    underlying = m.group(1)
    rest = symbol[len(underlying):]  # e.g. "25APRFUT", "2540323000PE", "25APR23500CE"

    # Handle FUT
    fut_match = re.match(
        r'^(\d{2})(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)FUT$', rest
    )
    if fut_match:
        return {
            "underlying": underlying,
            "instrument_type": "FUT",
            "strike": None,
            "is_monthly": True,
            "is_index": underlying in INDEX_UNDERLYINGS,
        }

    # Determine option type
    opt_type = None
    if symbol.endswith("CE"):
        opt_type = "CE"
        rest_body = rest[:-2]  # strip CE
    elif symbol.endswith("PE"):
        opt_type = "PE"
        rest_body = rest[:-2]  # strip PE
    else:
        return _fallback(symbol)

    # Try monthly option: {YY}{MMM}{STRIKE}
    monthly_match = re.match(
        r'^(\d{2})(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)(\d+(?:\.\d+)?)$',
        rest_body
    )
    if monthly_match:
        strike = float(monthly_match.group(3))
        return {
            "underlying": underlying,
            "instrument_type": opt_type,
            "strike": strike,
            "is_monthly": True,
            "is_index": underlying in INDEX_UNDERLYINGS,
        }

    # Try weekly option: {YY}{M}{DD}{STRIKE} where M is 1-9/O/N/D
    weekly_match = re.match(
        r'^(\d{2})([1-9OND])(\d{2})(\d+(?:\.\d+)?)$',
        rest_body
    )
    if weekly_match:
        strike = float(weekly_match.group(4))
        return {
            "underlying": underlying,
            "instrument_type": opt_type,
            "strike": strike,
            "is_monthly": False,
            "is_index": underlying in INDEX_UNDERLYINGS,
        }

    return _fallback(symbol)


def _fallback(symbol: str) -> dict:
    return {
        "underlying": symbol,
        "instrument_type": "UNKNOWN",
        "strike": None,
        "is_monthly": False,
        "is_index": False,
    }


def is_index(underlying: str) -> bool:
    return underlying in INDEX_UNDERLYINGS
