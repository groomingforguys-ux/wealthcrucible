"""
NSE/BSE Market Hours Gate
=========================
Deterministic checks for whether the markets are currently open for trading.
Blocks order execution outside 9:15 AM – 3:30 PM IST on weekdays, and
returns the next available market open time for UX scheduling.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import NamedTuple

import pytz

IST = pytz.timezone("Asia/Kolkata")
MARKET_OPEN = time(9, 15, 0)
MARKET_CLOSE = time(15, 30, 0)

try:
    import holidays as holidays_pkg
    INDIA_HOLIDAYS = holidays_pkg.India(years=[date.today().year])
except Exception:
    INDIA_HOLIDAYS = {}


class MarketSession(NamedTuple):
    is_open: bool
    next_open: datetime
    next_close: datetime
    reason: str


def _next_trading_day(from_dt: datetime | None = None) -> datetime:
    from_dt = from_dt or datetime.now(IST)
    candidate = from_dt.replace(hour=9, minute=15, second=0, microsecond=0)

    for _ in range(10):
        if candidate.weekday() < 5 and candidate.date() not in INDIA_HOLIDAYS:
            return candidate
        candidate = candidate + timedelta(days=1)

    return candidate


def check_nse_session(now: datetime | None = None) -> bool:
    """Return True if NSE/BSE is currently open for trading."""
    now = now or datetime.now(IST)
    if now.weekday() >= 5:
        return False
    if now.date() in INDIA_HOLIDAYS:
        return False
    return MARKET_OPEN <= now.time() <= MARKET_CLOSE


def get_market_session(now: datetime | None = None) -> MarketSession:
    now = now or datetime.now(IST)
    is_open = check_nse_session(now)

    if is_open:
        next_close = now.replace(hour=15, minute=30, second=0, microsecond=0)
        return MarketSession(
            is_open=True,
            next_open=now,
            next_close=next_close,
            reason="NSE/BSE Session Active",
        )
    else:
        next_open: datetime
        if now.time() < MARKET_OPEN and now.weekday() < 5 and now.date() not in INDIA_HOLIDAYS:
            next_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
            reason = f"Market opens today at 09:15 IST"
        elif now.time() >= MARKET_CLOSE:
            next_open = _next_trading_day(now + timedelta(days=1))
            reason = f"Markets closed for the day. Next session: {next_open.strftime('%Y-%m-%d %H:%M IST')}"
        else:
            next_open = _next_trading_day(now)
            reason = f"Market closed (weekend or holiday). Next session: {next_open.strftime('%Y-%m-%d %H:%M IST')}"

        return MarketSession(
            is_open=False,
            next_open=next_open,
            next_close=next_open.replace(hour=15, minute=30),
            reason=reason,
        )


def minutes_until_market_open() -> int:
    session = get_market_session()
    if session.is_open:
        return 0
    delta = session.next_open - datetime.now(IST)
    return max(0, int(delta.total_seconds() / 60))


def can_schedule_execution(desired_time: datetime) -> tuple[bool, str]:
    if desired_time.weekday() >= 5:
        return False, "Execution cannot be scheduled on weekends."
    if desired_time.date() in INDIA_HOLIDAYS:
        return False, "Execution cannot be scheduled on a market holiday."
    if not (MARKET_OPEN <= desired_time.time() <= MARKET_CLOSE):
        return False, "Execution must be scheduled between 9:15 AM and 3:30 PM IST."
    return True, "Valid execution window."
