"""
Multi-Asset Mutual Fund Basket — Buy-and-Hold & Annual Rebalance Backtest
========================================================================
Fetches historical NAV data from AMFI India's public API and simulates:
  1. Buy-and-Hold: Initial allocation, no rebalancing
  2. Annual Rebalance: Realign to target weights each Jan (or closest NAV date)

Benchmark: Nifty 50 TRI (proxied by NIFTYBEES ETF in backtest engine,
           or live via AMFI DSP Nifty 50 Index Fund NAV series)

Core basket (more allocation  → 60% total)
  Bajaj Finserv Flexicap Fund             : 12%
  Edelweiss Nifty500 Momentum Quality 50  : 12%
  Parag Parikh Flexicap Fund              : 12%
  ICICI Pru Dividend Yield Fund           : 12%
  SBI Focused Fund                        : 6%
  Abakkus Flexicap Fund                   : 6%

Satellite basket (less allocation → 25% total)
  Bandhan Small Cap Fund                  : 7%
  ICICI Nifty Private Bank Index Fund     : 6%
  HDFC Small Cap Fund                     : 6%
  DSP Small Cap Fund                      : 6%

Other instruments (15% total)
  SBI Gold Fund                           : 6%
  Edelweiss Nifty REITs & InvIT Index     : 5%
  Raajmarg INVIT (unlisted / new)         : 4%  ← treated as cash until NAV available
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, date
from pathlib import Path

import numpy as np
import requests

# Force UTF-8 stdout on Windows (avoids cp1252 rupee-sign crash)
if sys.stdout.encoding != "utf-8":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("MFBacktest")

# ─── Fund → AMFI Scheme Code mapping ──────────────────────────────────────────
# Verified AMFI scheme codes from mfapi.in
FUND_CODES: dict[str, int] = {
    # CORE (54%)
    "Parag Parikh Flexicap":            122639,  # Parag Parikh Flexi Cap Fund - Direct Plan - Growth
    "Edelweiss N500 MomQual50":         152985,  # Edelweiss Nifty500 Multicap Momentum Quality 50 Index - Direct Plan - Growth
    "ICICI Pru Dividend Yield":         129312,  # ICICI Prudential Dividend Yield Fund - Direct Plan - Growth
    "Motilal Oswal Midcap":             147622,  # Motilal Oswal Nifty Midcap 150 Index Fund - Direct Plan - Growth
    "SBI Focused":                      119727,  # SBI FOCUSED FUND - Direct Plan - Growth
    "Bajaj Finserv Flexicap":           151895,  # Bajaj Finserv Flexi Cap Fund - Direct Plan - Growth
    "Abakkus Flexicap":                 154043,  # Abakkus Flexi Cap Fund - Direct Plan - Growth

    # SATELLITE (20%)
    "HDFC Small Cap":                   130503,  # HDFC Small Cap Fund - Direct Plan - Growth Option
    "DSP Small Cap":                    119212,  # DSP Small Cap Fund - Direct Plan - Growth
    "Bandhan Small Cap":                147946,  # BANDHAN Small Cap Fund - Direct Plan - Growth
    "ICICI Nifty Pvt Bank":             153679,  # ICICI Prudential Nifty Private Bank Index Fund - Direct Plan - Growth

    # ALTERNATIVES & HEDGES (12%)
    "SBI Gold Fund":                    119788,  # SBI GOLD FUND - Direct Plan - Growth
    "Edelweiss REITs Realty":           154548,  # Edelweiss Nifty REITs & Realty Index Fund - Direct Plan - Growth
    # Raajmarg INVIT (2%) + Cash Buffer (10%) remain as liquid yield buffer (12% total)
}

# Target portfolio weights (sums to 0.88; remainder 12% is 10% Cash + 2% Raajmarg InvIT)
TARGET_WEIGHTS: dict[str, float] = {
    # CORE (52%)
    "Parag Parikh Flexicap":    0.12,
    "Edelweiss N500 MomQual50":  0.12,
    "ICICI Pru Dividend Yield":  0.10,
    "Motilal Oswal Midcap":      0.08,
    "SBI Focused":               0.06,
    "Bajaj Finserv Flexicap":    0.06,
    "Abakkus Flexicap":          0.04,

    # SATELLITE (20%)
    "HDFC Small Cap":            0.06,
    "ICICI Nifty Pvt Bank":      0.06,
    "DSP Small Cap":             0.04,
    "Bandhan Small Cap":         0.04,

    # ALTERNATIVES / HEDGES (10%)
    "SBI Gold Fund":             0.05,
    "Edelweiss REITs Realty":    0.05,
}

INITIAL_CAPITAL = 10_000_000.0       # ₹1 Crore for clean scaling
RISK_FREE_RATE  = 0.065              # 6.5% RBI 91d T-Bill
BACKTEST_START  = "2020-01-01"       # 5-year window from Jan 2020
CASH_RATE_DAILY = (1 + 0.065) ** (1 / 365) - 1

AMFI_BASE_URL = "https://api.mfapi.in/mf"


# ─── Data Fetching ─────────────────────────────────────────────────────────────

def fetch_nav_history(scheme_code: int, name: str) -> dict[str, float]:
    """Fetch full NAV history from mfapi.in for a scheme code."""
    url = f"{AMFI_BASE_URL}/{scheme_code}"
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        nav_map: dict[str, float] = {}
        for entry in data.get("data", []):
            try:
                d = datetime.strptime(entry["date"], "%d-%m-%Y").strftime("%Y-%m-%d")
                nav_map[d] = float(entry["nav"])
            except (ValueError, KeyError):
                continue
        logger.info(f"  ✓ {name}: {len(nav_map)} NAV data points fetched")
        return nav_map
    except Exception as e:
        logger.warning(f"  ✗ {name} (code={scheme_code}): {e}")
        return {}


def get_nav_on_or_after(nav_map: dict[str, float], target_date: str) -> tuple[str, float] | None:
    """Get the nearest NAV on or after target_date (handles weekends/holidays)."""
    sorted_dates = sorted(nav_map.keys())
    for d in sorted_dates:
        if d >= target_date:
            return d, nav_map[d]
    return None


def get_nav_on_or_before(nav_map: dict[str, float], target_date: str) -> tuple[str, float] | None:
    """Get the nearest NAV on or before target_date."""
    sorted_dates = sorted(nav_map.keys(), reverse=True)
    for d in sorted_dates:
        if d <= target_date:
            return d, nav_map[d]
    return None


def build_daily_nav_series(
    fund_navs: dict[str, dict[str, float]],
    weights: dict[str, float],
    start_date: str,
    end_date: str,
) -> tuple[list[str], list[float]]:
    """
    Build a daily portfolio NAV series from fund-level NAV maps.
    Uses the most recent available NAV for each fund on each date.
    """
    # Collect all dates across all funds in the window
    all_dates: set[str] = set()
    for fund, nav_map in fund_navs.items():
        for d in nav_map:
            if start_date <= d <= end_date:
                all_dates.add(d)

    sorted_dates = sorted(all_dates)
    if not sorted_dates:
        return [], []

    dates_out: list[str] = []
    navs_out: list[float] = []

    # Initial NAV per unit: on start_date buy 1 unit of portfolio
    # Portfolio NAV starts at 100
    initial_fund_navs: dict[str, float] = {}
    for fund, nav_map in fund_navs.items():
        result = get_nav_on_or_after(nav_map, start_date)
        if result:
            initial_fund_navs[fund] = result[1]

    if not initial_fund_navs:
        return [], []

    for d in sorted_dates:
        # For each fund, get latest available NAV on this date
        portfolio_val = 0.0
        total_weight = 0.0
        for fund, w in weights.items():
            nav_map = fund_navs.get(fund, {})
            result = get_nav_on_or_before(nav_map, d)
            if result and fund in initial_fund_navs and initial_fund_navs[fund] > 0:
                _, current_nav = result
                # Relative return of this fund from start
                rel_return = current_nav / initial_fund_navs[fund]
                portfolio_val += w * rel_return
                total_weight += w

        if total_weight > 0:
            # Normalize by allocated weight, add cash return for remainder
            unallocated = 1.0 - total_weight
            cash_days = (datetime.strptime(d, "%Y-%m-%d") - datetime.strptime(start_date, "%Y-%m-%d")).days
            cash_return = (1 + CASH_RATE_DAILY) ** cash_days
            portfolio_val += unallocated * cash_return
            # Scale to initial capital
            dates_out.append(d)
            navs_out.append(INITIAL_CAPITAL * portfolio_val)

    return dates_out, navs_out


# ─── Backtest Implementations ──────────────────────────────────────────────────

def run_buy_and_hold(
    fund_navs: dict[str, dict[str, float]],
    weights: dict[str, float],
    start_date: str,
    end_date: str,
) -> dict:
    """Buy-and-hold: allocate on start_date, let weights drift, no rebalancing."""
    logger.info("\n── Buy-and-Hold Backtest ─────────────────────────────────")

    # Get initial NAVs
    initial_navs: dict[str, float] = {}
    initial_dates: dict[str, str] = {}
    for fund, w in weights.items():
        nav_map = fund_navs.get(fund, {})
        result = get_nav_on_or_after(nav_map, start_date)
        if result:
            initial_dates[fund] = result[0]
            initial_navs[fund] = result[1]
            logger.info(f"  {fund}: Initial NAV = ₹{result[1]:.4f} on {result[0]}")
        else:
            logger.warning(f"  {fund}: No NAV available from {start_date} — treated as cash")

    # Units purchased per fund
    units: dict[str, float] = {}
    remaining_cash = INITIAL_CAPITAL
    for fund, w in weights.items():
        if fund in initial_navs and initial_navs[fund] > 0:
            alloc = INITIAL_CAPITAL * w
            units[fund] = alloc / initial_navs[fund]
            remaining_cash -= alloc

    # Build daily portfolio value
    all_dates: set[str] = set()
    for fund, nav_map in fund_navs.items():
        for d in nav_map:
            if start_date <= d <= end_date:
                all_dates.add(d)

    sorted_dates = sorted(all_dates)
    daily_dates: list[str] = []
    daily_navs: list[float] = []
    cash = remaining_cash

    for d in sorted_dates:
        cash *= (1 + CASH_RATE_DAILY)
        equity_val = 0.0
        for fund, u in units.items():
            nav_map = fund_navs.get(fund, {})
            result = get_nav_on_or_before(nav_map, d)
            if result:
                equity_val += u * result[1]
        total = cash + equity_val
        daily_dates.append(d)
        daily_navs.append(round(total, 2))

    return _compute_metrics("Buy-and-Hold", daily_dates, daily_navs, friction_inr=0.0)


def run_contrarian_rebalance(
    fund_navs: dict[str, dict[str, float]],
    weights: dict[str, float],
    start_date: str,
    end_date: str,
) -> dict:
    """
    Contrarian Rebalance (classic 'rebalancing' in textbooks):
    Each Jan, SELL winners that have grown above target weight,
    BUY losers that have fallen below target weight.
    Reverts portfolio back to original fixed % allocations.
    Also known as: Constant-Mix Rebalancing / Mean-Reversion Rebalancing.
    """
    logger.info("\n── Contrarian Rebalance Backtest (Sell winners, buy losers) ──")

    # Get all NAV dates in window
    all_dates: set[str] = set()
    for fund, nav_map in fund_navs.items():
        for d in nav_map:
            if start_date <= d <= end_date:
                all_dates.add(d)
    sorted_dates = sorted(all_dates)

    # Identify annual rebalance dates (first NAV date of each year after start)
    rebalance_years = set()
    rebalance_dates: set[str] = set()
    start_year = int(start_date[:4])
    end_year = int(end_date[:4])
    for yr in range(start_year + 1, end_year + 1):
        rebalance_years.add(yr)
        target = f"{yr}-01-01"
        for d in sorted_dates:
            if d >= target:
                rebalance_dates.add(d)
                logger.info(f"  Rebalance scheduled: {d} (year {yr})")
                break

    # Initial allocation — cash tracks ONLY undeployed portion
    def allocate_available(portfolio_val: float, navs_today: dict[str, float]) -> tuple[dict[str, float], float]:
        """Allocate to available funds. Returns (units_dict, cash_not_invested)."""
        new_units = {}
        invested = 0.0
        for fund, w in weights.items():
            nav = navs_today.get(fund, 0)
            if nav > 0:
                alloc = portfolio_val * w
                new_units[fund] = alloc / nav
                invested += alloc
        cash_out = portfolio_val - invested   # residual: missing funds + structural slack
        return new_units, cash_out

    def get_navs_on(d: str) -> dict[str, float]:
        navs = {}
        for fund, nav_map in fund_navs.items():
            result = get_nav_on_or_before(nav_map, d)
            if result:
                navs[fund] = result[1]
        return navs

    # Day 0: Initial buy-in
    init_navs = get_navs_on(sorted_dates[0])
    units, cash = allocate_available(INITIAL_CAPITAL, init_navs)
    for fund, u in units.items():
        nav = init_navs.get(fund, 0)
        logger.info(f"  {fund}: Bought {u:.4f} units @ {nav:.4f}")
    logger.info(f"  Undeployed cash (missing funds + slack): INR {cash:,.0f}")

    total_friction = 0.0
    daily_dates: list[str] = []
    daily_navs: list[float] = []


    for d in sorted_dates:
        # Daily cash interest on undeployed portion
        cash *= (1 + CASH_RATE_DAILY)

        navs_today = get_navs_on(d)
        equity_val = sum(units.get(f, 0) * navs_today.get(f, 0) for f in weights)
        total_val = cash + equity_val

        # Rebalance if this is a rebalance date
        if d in rebalance_dates:
            # Exit load / spread approximation: 0.5% of AUM
            friction = total_val * 0.005
            total_friction += friction
            net_val = total_val - friction
            # Re-deploy net_val; returns true cash residual
            units, cash = allocate_available(net_val, navs_today)
            equity_val = sum(units.get(f, 0) * navs_today.get(f, 0) for f in weights)
            total_val = cash + equity_val
            logger.info(f"  [{d}] Rebalanced. Friction: INR {friction:,.0f}. "
                        f"Portfolio NAV: INR {total_val:,.0f}")

        daily_dates.append(d)
        daily_navs.append(round(total_val, 2))

    return _compute_metrics("Contrarian Rebalance", daily_dates, daily_navs,
                            friction_inr=total_friction)


def run_momentum_rebalance(
    fund_navs: dict[str, dict[str, float]],
    weights: dict[str, float],
    start_date: str,
    end_date: str,
    lookback_days: int = 252,
) -> dict:
    """
    Momentum Rebalance (what Crucible actually does):
    Each Jan, recalculate each fund's trailing 12M return.
    Funds that OUTPERFORMED get MORE allocation.
    Funds that UNDERPERFORMED get LESS allocation.
    New weights are proportional to trailing momentum scores.
    Also known as: Trend-Following Rebalancing / Momentum Tilting.

    This is the opposite of contrarian rebalancing.
    It lets winners compound and exits laggards.
    """
    logger.info("\n── Momentum Rebalance Backtest (Add to winners, reduce losers) ──")

    all_dates: set[str] = set()
    for fund, nav_map in fund_navs.items():
        for d in nav_map:
            if start_date <= d <= end_date:
                all_dates.add(d)
    sorted_dates = sorted(all_dates)

    # Identify annual rebalance dates
    rebalance_dates: set[str] = set()
    start_year = int(start_date[:4])
    end_year = int(end_date[:4])
    for yr in range(start_year + 1, end_year + 1):
        target = f"{yr}-01-01"
        for d in sorted_dates:
            if d >= target:
                rebalance_dates.add(d)
                break

    def get_nav_on(d: str, nav_map: dict[str, float]) -> float | None:
        result = get_nav_on_or_before(nav_map, d)
        return result[1] if result else None

    def compute_momentum_weights(
        navs_today: dict[str, float],
        d: str,
        base_weights: dict[str, float],
    ) -> dict[str, float]:
        """
        Compute new weights proportional to trailing 12M return.
        Funds with no return data keep their base weight.
        Winners get overweighted, losers get underweighted.
        """
        # Get NAV from ~252 trading days ago (approx 1 calendar year back)
        target_past = sorted_dates[max(0, sorted_dates.index(d) - lookback_days)]

        momentum_scores: dict[str, float] = {}
        for fund, w in base_weights.items():
            nav_map = fund_navs.get(fund, {})
            nav_now = navs_today.get(fund)
            nav_past = get_nav_on(target_past, nav_map)
            if nav_now and nav_past and nav_past > 0:
                trailing_return = (nav_now / nav_past) - 1.0
                # Floor at 0 (don't give negative weight to big losers, just shrink to min)
                momentum_scores[fund] = max(0.05, 1.0 + trailing_return)
            else:
                momentum_scores[fund] = 0.5  # No data → half-weight

        # Normalize scores → new weights, anchored around base weights
        # New weight = base_weight × (momentum_score / avg_momentum_score)
        avg_score = sum(momentum_scores.values()) / len(momentum_scores)
        raw_new_weights = {
            f: base_weights[f] * (momentum_scores[f] / avg_score)
            for f in base_weights
        }

        # Cap any single fund at 20%, re-normalize
        for f in raw_new_weights:
            raw_new_weights[f] = min(raw_new_weights[f], 0.20)
        total = sum(raw_new_weights.values())
        # Scale so total matches original total allocation
        original_total = sum(base_weights.values())
        return {f: (w / total) * original_total for f, w in raw_new_weights.items()}

    def allocate_with_weights(
        portfolio_val: float,
        navs_today: dict[str, float],
        new_weights: dict[str, float],
    ) -> tuple[dict[str, float], float]:
        new_units = {}
        invested = 0.0
        for fund, w in new_weights.items():
            nav = navs_today.get(fund, 0)
            if nav > 0:
                alloc = portfolio_val * w
                new_units[fund] = alloc / nav
                invested += alloc
        return new_units, portfolio_val - invested

    def get_navs_on(d: str) -> dict[str, float]:
        navs = {}
        for fund, nav_map in fund_navs.items():
            result = get_nav_on_or_before(nav_map, d)
            if result:
                navs[fund] = result[1]
        return navs

    # Day 0: Buy at base weights
    init_navs = get_navs_on(sorted_dates[0])
    current_weights = dict(weights)  # Start with model target weights
    units, cash = allocate_with_weights(INITIAL_CAPITAL, init_navs, current_weights)
    logger.info(f"  Initial buy-in. Undeployed cash: INR {cash:,.0f}")

    total_friction = 0.0
    daily_dates: list[str] = []
    daily_navs: list[float] = []

    for d in sorted_dates:
        cash *= (1 + CASH_RATE_DAILY)
        navs_today = get_navs_on(d)
        equity_val = sum(units.get(f, 0) * navs_today.get(f, 0) for f in current_weights)
        total_val = cash + equity_val

        if d in rebalance_dates:
            # Compute momentum-tilted weights for next period
            new_weights = compute_momentum_weights(navs_today, d, weights)

            # Log the top tilt
            sorted_funds = sorted(new_weights.items(), key=lambda x: x[1], reverse=True)
            logger.info(f"  [{d}] Momentum weights: " +
                        ", ".join(f"{f}: {w:.1%}" for f, w in sorted_funds[:3]) + "...")

            friction = total_val * 0.005
            total_friction += friction
            net_val = total_val - friction
            units, cash = allocate_with_weights(net_val, navs_today, new_weights)
            current_weights = new_weights  # Track for next period
            equity_val = sum(units.get(f, 0) * navs_today.get(f, 0) for f in current_weights)
            total_val = cash + equity_val
            logger.info(f"  [{d}] Rebalanced (momentum). Portfolio NAV: INR {total_val:,.0f}")

        daily_dates.append(d)
        daily_navs.append(round(total_val, 2))

    return _compute_metrics("Momentum Rebalance", daily_dates, daily_navs,
                            friction_inr=total_friction)


# ─── Metrics ──────────────────────────────────────────────────────────────────

def _compute_metrics(label: str, dates: list[str], navs: list[float],
                     friction_inr: float = 0.0) -> dict:
    if len(navs) < 2:
        return {"label": label, "error": "Insufficient data"}

    nav_arr = np.array(navs, dtype=np.float64)
    returns = np.diff(nav_arr) / nav_arr[:-1]

    initial = INITIAL_CAPITAL
    final = nav_arr[-1]
    total_return = (final / initial) - 1.0
    n_days = len(returns)
    years = n_days / 252.0
    cagr = (final / initial) ** (1.0 / max(years, 1/252)) - 1.0

    daily_vol = float(np.std(returns, ddof=1))
    ann_vol = daily_vol * np.sqrt(252.0)
    sharpe = (cagr - RISK_FREE_RATE) / ann_vol if ann_vol > 1e-6 else 0.0

    downside = returns[returns < 0]
    down_vol = float(np.std(downside, ddof=1)) * np.sqrt(252.0) if len(downside) > 1 else 1e-6
    sortino = (cagr - RISK_FREE_RATE) / down_vol if down_vol > 1e-6 else 0.0

    peaks = np.maximum.accumulate(nav_arr)
    dds = (nav_arr - peaks) / peaks
    max_dd = float(np.min(dds))

    calmar = cagr / abs(max_dd) if abs(max_dd) > 1e-4 else 0.0

    # Drawdown duration
    peak_i = 0
    max_dur = 0
    for i in range(len(nav_arr)):
        if nav_arr[i] >= peaks[i]:
            peak_i = i
        else:
            dur = i - peak_i
            if dur > max_dur:
                max_dur = dur

    friction_drag = (friction_inr / initial) * 100.0

    return {
        "label": label,
        "period": f"{dates[0]} → {dates[-1]}",
        "years_simulated": round(years, 2),
        "initial_capital_inr": initial,
        "final_nav_inr": round(final, 2),
        "total_return_pct": round(total_return * 100, 2),
        "cagr_pct": round(cagr * 100, 2),
        "annualized_vol_pct": round(ann_vol * 100, 2),
        "sharpe_ratio": round(sharpe, 3),
        "sortino_ratio": round(sortino, 3),
        "calmar_ratio": round(calmar, 3),
        "max_drawdown_pct": round(max_dd * 100, 2),
        "max_dd_duration_days": max_dur,
        "friction_inr": round(friction_inr, 2),
        "friction_drag_pct": round(friction_drag, 2),
        "daily_dates": dates,
        "daily_navs": navs,
    }


def print_report(results: list[dict]) -> None:
    """Print a formatted comparison report."""
    sep = "─" * 70
    header = f"""
{'='*70}
  MULTI-ASSET MUTUAL FUND BASKET - BACKTEST REPORT
  Period: {BACKTEST_START} -> {date.today().isoformat()}
  Capital: INR {INITIAL_CAPITAL:,.0f}  |  Benchmark RF: {RISK_FREE_RATE*100:.1f}%
{'='*70}
"""
    print(header)

    metrics_order = [
        ("total_return_pct",       "Total Return",        "%"),
        ("cagr_pct",               "CAGR",                "%"),
        ("annualized_vol_pct",     "Annualized Vol",       "%"),
        ("sharpe_ratio",           "Sharpe Ratio",         ""),
        ("sortino_ratio",          "Sortino Ratio",        ""),
        ("calmar_ratio",           "Calmar Ratio",         ""),
        ("max_drawdown_pct",       "Max Drawdown",         "%"),
        ("max_dd_duration_days",   "Max DD Duration",      " days"),
        ("friction_drag_pct",      "Friction Drag",        "%"),
        ("final_nav_inr",          "Final Portfolio NAV",  " INR"),
    ]

    # Header row
    labels_col = f"{'Metric':<28}"
    cols = "  ".join(f"{r['label']:>20}" for r in results if "error" not in r)
    print(f"  {labels_col}{cols}")
    print(f"  {sep}")

    for key, label, unit in metrics_order:
        row = f"  {label:<28}"
        for r in results:
            if "error" in r:
                continue
            val = r.get(key, "N/A")
            if isinstance(val, float):
                if unit == " INR":
                    cell = f"INR {val:>13,.0f}"
                elif unit == "%":
                    cell = f"{val:>17.2f}%"
                elif unit == " days":
                    cell = f"{int(val):>16}d"
                else:
                    cell = f"{val:>18.3f}"
            else:
                cell = f"{str(val):>19}"
            row += f"  {cell}"
        print(row)

    print(f"\n  {sep}")
    print("  PORTFOLIO COMPOSITION:")
    print(f"  {'Fund':<35} {'Weight':>8}  {'Layer':<12}")
    print(f"  {'─'*57}")
    layers = {
        "Bajaj Finserv Flexicap": "CORE",
        "Edelweiss N500 MomQual50": "CORE",
        "Parag Parikh Flexicap": "CORE",
        "ICICI Pru Dividend Yield": "CORE",
        "SBI Focused": "CORE",
        "Abakkus Flexicap": "CORE",
        "Bandhan Small Cap": "SATELLITE",
        "ICICI Nifty Pvt Bank": "SATELLITE",
        "HDFC Small Cap": "SATELLITE",
        "DSP Small Cap": "SATELLITE",
        "SBI Gold Fund": "OTHER",
        "Edelweiss REITs Realty": "OTHER",
    }
    for fund, w in TARGET_WEIGHTS.items():
        layer = layers.get(fund, "")
        print(f"  {fund:<35} {w*100:>7.0f}%  {layer:<12}")
    print(f"  {'─'*57}")
    total_w = sum(TARGET_WEIGHTS.values())
    print(f"  {'TOTAL ALLOCATED':<35} {total_w*100:>7.0f}%")
    print(f"  {'CASH / RAAJMARG INVIT':<35} {(1-total_w)*100:>7.0f}%")
    print(f"\n{'═' * 70}\n")


# ─── Main ──────────────────────────────────────────────────────────────────────

def main():
    today = date.today().isoformat()
    logger.info("Fetching NAV histories from AMFI (mfapi.in)…")
    logger.info("=" * 60)

    fund_navs: dict[str, dict[str, float]] = {}
    for name, code in FUND_CODES.items():
        data = fetch_nav_history(code, name)
        # Filter to backtest window
        fund_navs[name] = {d: v for d, v in data.items() if d >= BACKTEST_START}

    # Check data coverage
    logger.info("\nData Coverage Summary:")
    for fund, navs in fund_navs.items():
        if navs:
            dates = sorted(navs.keys())
            logger.info(f"  {fund:<35}: {dates[0]} → {dates[-1]} ({len(dates)} days)")
        else:
            logger.warning(f"  {fund:<35}: NO DATA — will be treated as cash")

    # Run all three backtests
    bnh = run_buy_and_hold(fund_navs, TARGET_WEIGHTS, BACKTEST_START, today)
    contrarian = run_contrarian_rebalance(fund_navs, TARGET_WEIGHTS, BACKTEST_START, today)
    momentum = run_momentum_rebalance(fund_navs, TARGET_WEIGHTS, BACKTEST_START, today)

    # Print 3-way comparison report
    print_report([bnh, contrarian, momentum])

    # Save results to disk
    out_path = Path(__file__).parent / "mutual_fund_backtest_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        summary = {
            "generated_at": datetime.now().isoformat(),
            "buy_and_hold": {k: v for k, v in bnh.items() if k not in ("daily_dates", "daily_navs")},
            "contrarian_rebalance": {k: v for k, v in contrarian.items() if k not in ("daily_dates", "daily_navs")},
            "momentum_rebalance": {k: v for k, v in momentum.items() if k not in ("daily_dates", "daily_navs")},
            "target_weights": TARGET_WEIGHTS,
            "fund_codes": FUND_CODES,
        }
        json.dump(summary, f, indent=2)
    logger.info(f"\nResults saved to: {out_path}")



if __name__ == "__main__":
    main()
