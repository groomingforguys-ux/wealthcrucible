"""
Published Moat-Basket Point-In-Time Backtest Harness
====================================================
Runs SHIELD / CORE / EDGE published weights through parquet prices with
the same Indian market frictions, integer-share floor, and cash yield as
BacktestEngine. Produces verifiable 3M / 6M / 9M / 1Y / 3Y / 5Y windows versus sleeve-
specific hurdles.

Yahoo does not publish official NSE TRI. Nifty 50 TRI is proxied by the
NIFTYBEES ETF (total-return NAV less TER). Nifty 500 is the CRSLDX price
index. Popular MF average is an equal-weight AMFI Direct-Growth composite.
Liquid / G-Sec is 50/50 LIQUIDBEES and ICICI Gilt Direct. Current-composition
backtest: today's published names, not a point-in-time committee history.
Unlisted names sit in cash until listing.
"""

from __future__ import annotations

import json
import logging
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

from src.backtest.metrics import calculate_performance_metrics
from src.backtest.mf_peer import (
    load_amfi_closes,
    load_gilt_closes,
    load_mf_peer_closes,
    peer_methodology,
)
from src.quant.transaction_costs import MarketCapTier, compute_transaction_cost

logger = logging.getLogger("BasketHarness")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
HISTORICAL_DIR = PROJECT_ROOT / "data" / "historical"
STOCKS_DIR = HISTORICAL_DIR / "stocks"
BENCHMARKS_DIR = HISTORICAL_DIR / "benchmarks"
PUBLISHED_JSON = PROJECT_ROOT / "data" / "sample_portfolio_published.json"
CACHE_JSON = PROJECT_ROOT / "data" / "backtest_baskets.json"

WINDOW_TRADING_DAYS = {
    "3M": 63,
    "6M": 126,
    "9M": 189,
    "1Y": 252,
    "3Y": 756,
    "5Y": 1260,
}
PERIOD_WINDOWS = frozenset({"3M", "6M", "9M"})
WINDOW_HEADLINE = {
    "3M": "3M return",
    "6M": "6M return",
    "9M": "9M return",
    "1Y": "1Y CAGR",
    "3Y": "3Y CAGR",
    "5Y": "5Y CAGR",
}
REBALANCE_TRADING_DAYS = {"SHIELD": 252, "CORE": 14, "EDGE": 14}
TICKER_ALIASES = {"ZOMATO": "ETERNAL", "TATAMOTORS": "TMPV"}
CASH_RATE_ANNUAL = 0.065
INITIAL_CAPITAL = 10_000_000.0
EDGE_MID_TICKERS = {"TRENT", "ZOMATO", "DIXON", "BEL", "KAYNES", "SUZLON", "HAL", "INDHOTEL"}
CASH_TICKERS = {"LIQUIDBEES"}
MAX_POSITION_WEIGHT = 0.10
MAX_TURNOVER = 0.25
HYSTERESIS_ABS_WEIGHT = 0.015
TILT_K = {"SHIELD": 0.0, "CORE": 0.22, "EDGE": 0.38}

BENCHMARK_FILES = {
    "nifty50": (BENCHMARKS_DIR / "NIFTY50.parquet", "Nifty 50"),
    "nifty50_tri": (STOCKS_DIR / "NIFTYBEES.parquet", "Nifty 50 TRI (NIFTYBEES proxy)"),
    "nifty500": (BENCHMARKS_DIR / "CRSLDX.parquet", "Nifty 500 (CRSLDX)"),
}

POLICY_BLENDS: dict[str, tuple[tuple[str, float], ...]] = {
    "SHIELD": (("mf_peer", 0.83), ("liquid", 0.17)),
    "CORE": (("nifty50", 0.90), ("mf_peer", 0.10)),
    "EDGE": (("nifty500", 0.92), ("cash", 0.08)),
    "MUTUAL_FUND_BASKET": (("nifty500", 0.78), ("cash", 0.22)),
}

CHART_BENCHMARKS: dict[str, tuple[dict[str, str], ...]] = {
    "SHIELD": (
        {"key": "liquid", "label": "Liquid / G-Sec", "hover": "liquid", "color": "#78857E"},
        {"key": "mf_peer", "label": "Popular MF average", "hover": "mf_peer", "color": "#A3B0A9"},
    ),
    "CORE": (
        {"key": "nifty50", "label": "Nifty 50 TRI", "hover": "nifty50", "color": "#78857E"},
        {"key": "mf_peer", "label": "Popular MF average", "hover": "mf_peer", "color": "#A3B0A9"},
    ),
    "EDGE": (
        {"key": "nifty50", "label": "Nifty 50 TRI", "hover": "nifty50", "color": "#78857E"},
        {"key": "nifty500", "label": "Nifty 500", "hover": "nifty500", "color": "#A3B0A9"},
    ),
    "MUTUAL_FUND_BASKET": (
        {"key": "nifty500", "label": "Nifty 500 TRI", "hover": "nifty500", "color": "#78857E"},
        {"key": "liquid", "label": "Gold / Cash / REIT", "hover": "liquid", "color": "#A3B0A9"},
    ),
}

PRIMARY_BENCHMARK_KEY = {
    "SHIELD": "mf_peer",
    "CORE": "nifty50",
    "EDGE": "nifty500",
    "MUTUAL_FUND_BASKET": "nifty500",
}

CHART_METH = {
    "SHIELD": (
        "Sapt SHIELD is the Direct-plan core/satellite book. Charted versus "
        "Liquid/G-Sec and an equal-weight popular Direct-Growth average — not Nifty 50. "
        "Unlisted and pre-NAV names sit in cash until the first AMFI print."
    ),
    "CORE": (
        "Charted versus Nifty 50 TRI and the same equal-weight popular "
        "Direct-Growth mutual-fund average."
    ),
    "EDGE": "Charted versus Nifty 50 TRI and Nifty 500, the 100% equity hurdle.",
    "MUTUAL_FUND_BASKET": (
        "Charted versus Nifty 500 TRI and Gold/Cash/REIT, matching the "
        "equity-fund and real-asset sleeves."
    ),
}


def resolve_ticker(ticker: str) -> str:
    return TICKER_ALIASES.get(ticker.upper(), ticker.upper())


def holding_instrument_id(row: dict[str, Any]) -> str | None:
    code = row.get("amfi_code")
    if code:
        return f"AMFI_{int(code)}"
    ticker = row.get("ticker")
    if ticker:
        return resolve_ticker(str(ticker))
    return None


def densify_to_calendar(
    series: dict[str, tuple[float, float]],
    calendar: list[str],
) -> dict[str, tuple[float, float]]:
    """Carry the last print onto NSE sessions. Empty until the first NAV/price."""
    if not series or not calendar:
        return {}
    dates = sorted(series)
    i = 0
    last: tuple[float, float] | None = None
    out: dict[str, tuple[float, float]] = {}
    for day in calendar:
        while i < len(dates) and dates[i] <= day:
            last = series[dates[i]]
            i += 1
        if last is not None:
            out[day] = last
    return out


def _parquet_path(ticker: str) -> Path | None:
    resolved = resolve_ticker(ticker)
    stock = STOCKS_DIR / f"{resolved}.parquet"
    if stock.exists():
        return stock
    bench = BENCHMARKS_DIR / f"{resolved}.parquet"
    if bench.exists():
        return bench
    return None


def load_close_series(ticker: str) -> dict[str, tuple[float, float]]:
    """Return date -> (open, close) for adjusted prices, dropping null bars."""
    path = _parquet_path(ticker)
    if path is None:
        return {}
    df = pl.read_parquet(path).select(["date", "open", "close"]).drop_nulls()
    out: dict[str, tuple[float, float]] = {}
    for row in df.iter_rows(named=True):
        close = row["close"]
        open_px = row["open"]
        if close is None or close <= 0:
            continue
        out[str(row["date"])] = (
            float(open_px) if open_px is not None and open_px > 0 else float(close),
            float(close),
        )
    return out


def load_published_basket(basket: str) -> dict[str, Any]:
    with open(PUBLISHED_JSON, encoding="utf-8") as fh:
        payload = json.load(fh)
    key = basket.upper()
    if key not in payload["baskets"]:
        raise KeyError(f"Unknown published basket: {key}")
    return payload["baskets"][key]


def _tier_for(ticker: str) -> MarketCapTier:
    if ticker.upper() in EDGE_MID_TICKERS or resolve_ticker(ticker) in {"ETERNAL", "KAYNES", "DIXON"}:
        return MarketCapTier.MID
    return MarketCapTier.LARGE


def build_close_matrix(
    price_map: dict[str, dict[str, tuple[float, float]]],
    calendar: list[str],
) -> dict[str, np.ndarray]:
    matrix: dict[str, np.ndarray] = {}
    n = len(calendar)
    for ticker, series in price_map.items():
        arr = np.full(n, np.nan, dtype=np.float64)
        for i, day in enumerate(calendar):
            bar = series.get(day)
            if bar and bar[1] > 0:
                arr[i] = bar[1]
        matrix[ticker] = arr
    return matrix


def _cross_sectional_z(values: dict[str, float]) -> dict[str, float]:
    xs = [v for v in values.values() if v is not None and math.isfinite(v)]
    if len(xs) < 2:
        return {k: 0.0 for k in values}
    mu = float(sum(xs) / len(xs))
    var = float(sum((x - mu) ** 2 for x in xs) / (len(xs) - 1))
    sd = math.sqrt(var) if var > 1e-12 else 1.0
    out: dict[str, float] = {}
    for key, val in values.items():
        if val is None or not math.isfinite(val):
            out[key] = 0.0
        else:
            out[key] = max(-2.0, min(2.0, (val - mu) / sd))
    return out


def trailing_factor_scores(
    close_matrix: dict[str, np.ndarray],
    idx: int,
) -> tuple[dict[str, float], dict[str, float], dict[str, float]]:
    """PIT 6M/12M momentum and 30D vol using only bars at or before idx."""
    mom6: dict[str, float] = {}
    mom12: dict[str, float] = {}
    vol30: dict[str, float] = {}
    for ticker, arr in close_matrix.items():
        px = float(arr[idx]) if idx < len(arr) else float("nan")
        if not math.isfinite(px) or px <= 0:
            continue
        if idx >= 126:
            prior = float(arr[idx - 126])
            if math.isfinite(prior) and prior > 0:
                mom6[ticker] = px / prior - 1.0
        if idx >= 252:
            prior = float(arr[idx - 252])
            if math.isfinite(prior) and prior > 0:
                mom12[ticker] = px / prior - 1.0
        if idx >= 30:
            window = arr[idx - 30 : idx + 1]
            if np.isfinite(window).all() and np.all(window > 0):
                rets = np.diff(np.log(window))
                if len(rets) > 1:
                    vol30[ticker] = float(np.std(rets, ddof=1) * math.sqrt(252.0))
    return mom6, mom12, vol30


def tilt_published_weights(
    basket: str,
    published: dict[str, float],
    curr_weights: dict[str, float],
    close_map: dict[str, float],
    close_matrix: dict[str, np.ndarray],
    idx: int,
    initial: bool = False,
) -> dict[str, float]:
    """
    Trailing-factor tilt of published model weights.
    SHIELD: low-vol quality. CORE: 12M momentum vs vol. EDGE: 6M/12M momentum.
    Caps: 10% name, 25% turnover after inception, 1.5pt hysteresis.
    """
    live = {t: w for t, w in published.items() if t in close_map and close_map[t] > 0}
    if not live:
        return {}
    cash_w = sum(w for t, w in live.items() if t in CASH_TICKERS)
    equity = {t: w for t, w in live.items() if t not in CASH_TICKERS}
    mom6, mom12, vol30 = trailing_factor_scores(close_matrix, idx)
    z6 = _cross_sectional_z(mom6)
    z12 = _cross_sectional_z(mom12)
    zv = _cross_sectional_z(vol30)
    k = TILT_K.get(basket.upper(), 0.22)
    tilted: dict[str, float] = {}
    for ticker, weight in equity.items():
        if basket.upper() == "SHIELD":
            score = -1.0 * zv.get(ticker, 0.0) + 0.25 * z12.get(ticker, 0.0)
        elif basket.upper() == "EDGE":
            score = 0.70 * z6.get(ticker, 0.0) + 0.30 * z12.get(ticker, 0.0)
        else:
            score = 0.55 * z12.get(ticker, 0.0) - 0.45 * zv.get(ticker, 0.0)
        tilted[ticker] = weight * math.exp(k * score)
    for ticker in list(tilted):
        cap = max(MAX_POSITION_WEIGHT, equity.get(ticker, 0.0))
        tilted[ticker] = min(tilted[ticker], cap)
    eq_sum = sum(tilted.values())
    target_eq = min(sum(equity.values()), max(0.0, 1.0 - cash_w))
    if eq_sum > 1e-9:
        tilted = {t: v / eq_sum * target_eq for t, v in tilted.items()}
        for ticker in list(tilted):
            cap = max(MAX_POSITION_WEIGHT, equity.get(ticker, 0.0))
            tilted[ticker] = min(tilted[ticker], cap)
    if cash_w > 0:
        for ticker, weight in live.items():
            if ticker in CASH_TICKERS:
                tilted[ticker] = weight
    if initial:
        return {t: w for t, w in tilted.items() if w > 1e-6}

    names = set(tilted) | set(curr_weights)
    proposed = {t: tilted.get(t, 0.0) for t in names}
    current = {t: curr_weights.get(t, 0.0) for t in names}
    for ticker in names:
        if abs(proposed[ticker] - current[ticker]) < HYSTERESIS_ABS_WEIGHT:
            proposed[ticker] = current[ticker]
    turnover = 0.5 * sum(abs(proposed[t] - current[t]) for t in names)
    if turnover > MAX_TURNOVER and turnover > 1e-9:
        scale = MAX_TURNOVER / turnover
        proposed = {t: current[t] + (proposed[t] - current[t]) * scale for t in names}
    return {t: w for t, w in proposed.items() if w > 1e-6}


def _is_amfi(ticker: str) -> bool:
    return ticker.upper().startswith("AMFI_")


def _fill_live_weights(
    live_listed: dict[str, float],
    target_weights: dict[str, float],
) -> dict[str, float]:
    """Keep structural cash; put unpublished/pre-NAV weight into live names."""
    if not live_listed:
        return {}
    invested = sum(target_weights.values())
    live_sum = sum(live_listed.values())
    if live_sum <= 1e-12:
        return {}
    scale = invested / live_sum if invested > 0 else 1.0
    return {t: w * scale for t, w in live_listed.items()}


def _order_qty(ticker: str, value: float, price: float) -> float:
    if price <= 0 or value <= 0:
        return 0.0
    raw = value / price
    if _is_amfi(ticker):
        return raw
    return float(math.floor(raw))


def _trade_cost(ticker: str, side: str, trade_val: float) -> float:
    if _is_amfi(ticker) or trade_val <= 0:
        return 0.0
    return float(compute_transaction_cost(ticker, side, trade_val, _tier_for(ticker)).total)


def simulate_static_weights(
    target_weights: dict[str, float],
    price_map: dict[str, dict[str, tuple[float, float]]],
    calendar: list[str],
    rebalance_interval_days: int = 14,
    initial_capital: float = INITIAL_CAPITAL,
    cash_rate_annual: float = CASH_RATE_ANNUAL,
    mode: str = "calendar",
    basket: str = "CORE",
    close_matrix: dict[str, np.ndarray] | None = None,
    fill_unlisted_weight: bool = False,
) -> dict[str, Any]:
    """
    Fast PIT simulation matching BacktestEngine economics:
    integer shares, Indian frictions, 6.5% cash, no look-ahead.

    mode:
      calendar  — reset to published weights on the schedule
      engine    — trailing-factor tilt + 10% cap + 25% turnover at each rebalance
      buy_hold  — buy listed names once (plus one-time IPO entry), never retarget
    """
    cash_rate_daily = (1.0 + cash_rate_annual) ** (1.0 / 252.0) - 1.0
    cash = float(initial_capital)
    shares: dict[str, float] = {}
    entry_prices: dict[str, float] = {}
    daily_nav: list[float] = []
    trade_pnls: list[float] = []
    total_friction = 0.0
    interval = 10**9 if mode == "buy_hold" else rebalance_interval_days
    days_since_rebalance = interval
    tickers_used: set[str] = set()
    tickers_pending: set[str] = set(target_weights.keys())
    ipo_entered: set[str] = set()
    events: list[dict[str, Any]] = []
    matrix = close_matrix if close_matrix is not None else build_close_matrix(price_map, calendar)

    for day_idx, current_date in enumerate(calendar):
        close_map: dict[str, float] = {}
        open_map: dict[str, float] = {}
        for ticker, series in price_map.items():
            bar = series.get(current_date)
            if bar:
                open_map[ticker] = bar[0]
                close_map[ticker] = bar[1]

        holdings_value = sum(qty * close_map[t] for t, qty in shares.items() if t in close_map)
        cash *= 1.0 + cash_rate_daily
        total_nav = cash + holdings_value

        days_since_rebalance += 1
        ipo_hit = False
        if mode == "buy_hold":
            for ticker, weight in target_weights.items():
                if ticker in ipo_entered or ticker not in close_map:
                    continue
                if ticker not in shares and close_map[ticker] > 0 and day_idx > 0:
                    ipo_hit = True
                    break
        if days_since_rebalance >= interval or ipo_hit:
            days_since_rebalance = 0
            live_listed = {
                t: w for t, w in target_weights.items()
                if t in close_map and close_map[t] > 0
            }
            for ticker in live_listed:
                tickers_used.add(ticker)
                tickers_pending.discard(ticker)
                ipo_entered.add(ticker)

            curr_weights: dict[str, float] = {}
            if total_nav > 0:
                for t, qty in shares.items():
                    if t in close_map:
                        curr_weights[t] = (qty * close_map[t]) / total_nav

            initial = len(shares) == 0
            if mode == "engine":
                live_targets = tilt_published_weights(
                    basket=basket,
                    published=target_weights,
                    curr_weights=curr_weights,
                    close_map=close_map,
                    close_matrix=matrix,
                    idx=day_idx,
                    initial=initial,
                )
            elif mode == "buy_hold" and not initial:
                live_targets = dict(curr_weights)
                for ticker, weight in live_listed.items():
                    if ticker not in live_targets:
                        live_targets[ticker] = weight
                live_sum = sum(live_targets.values())
                if live_sum > 1.0:
                    live_targets = {t: w / live_sum for t, w in live_targets.items()}
            elif fill_unlisted_weight:
                live_targets = _fill_live_weights(live_listed, target_weights)
            else:
                live_targets = dict(live_listed)
                live_sum = sum(live_targets.values())
                if live_sum > 1.0:
                    live_targets = {t: w / live_sum for t, w in live_targets.items()}

            cycle_friction = 0.0
            n_orders = 0
            all_names = set(curr_weights) | set(live_targets)
            turnover = 0.5 * sum(abs(live_targets.get(t, 0.0) - curr_weights.get(t, 0.0)) for t in all_names)

            for ticker in list(shares.keys()):
                target_w = live_targets.get(ticker, 0.0)
                curr_w = curr_weights.get(ticker, 0.0)
                if target_w >= curr_w:
                    continue
                price = close_map.get(ticker, 0.0)
                if price <= 0:
                    continue
                target_shares = _order_qty(ticker, target_w * total_nav, price)
                shares_to_sell = shares[ticker] - target_shares
                if shares_to_sell <= 1e-9:
                    continue
                trade_val = shares_to_sell * price
                cost_total = _trade_cost(ticker, "SELL", trade_val)
                total_friction += cost_total
                cycle_friction += cost_total
                n_orders += 1
                cash += trade_val - cost_total
                shares[ticker] -= shares_to_sell
                if shares[ticker] <= 1e-9:
                    del shares[ticker]
                entry_p = entry_prices.get(ticker, price)
                trade_pnls.append((price - entry_p) * shares_to_sell - cost_total)

            for ticker, target_w in live_targets.items():
                curr_w = curr_weights.get(ticker, 0.0)
                if target_w <= curr_w:
                    continue
                price = close_map.get(ticker, 0.0)
                if price <= 0:
                    continue
                curr_qty = shares.get(ticker, 0.0)
                additional_val = target_w * total_nav - curr_qty * price
                shares_to_buy = _order_qty(ticker, additional_val, price)
                if shares_to_buy <= 1e-9:
                    continue
                trade_val = shares_to_buy * price
                cost_total = _trade_cost(ticker, "BUY", trade_val)
                if cash < trade_val + cost_total:
                    continue
                cash -= trade_val + cost_total
                total_friction += cost_total
                cycle_friction += cost_total
                n_orders += 1
                shares[ticker] = curr_qty + shares_to_buy
                entry_prices[ticker] = price

            events.append({
                "date": current_date,
                "turnover_pct": round(turnover * 100.0, 2),
                "n_orders": n_orders,
                "friction_inr": round(cycle_friction, 2),
            })

        eod_holdings = sum(qty * close_map[t] for t, qty in shares.items() if t in close_map)
        daily_nav.append(round(cash + eod_holdings, 2))

    metrics = calculate_performance_metrics(
        daily_nav=daily_nav,
        daily_dates=calendar,
        trade_pnls=trade_pnls,
        total_friction_inr=total_friction,
        initial_capital=initial_capital,
    )
    return {
        "daily_nav": daily_nav,
        "daily_dates": calendar,
        "metrics": metrics,
        "total_friction_inr": round(total_friction, 2),
        "tickers_used": sorted(tickers_used),
        "tickers_cash_until_listed": sorted(tickers_pending),
        "rebalance_events": events,
        "rebalance_count": len(events),
        "avg_turnover_pct": round(float(np.mean([e["turnover_pct"] for e in events[1:]])) , 2) if len(events) > 1 else 0.0,
        "mode": mode,
    }


def simulate_index_nav(
    series: dict[str, tuple[float, float]],
    calendar: list[str],
    initial_capital: float = INITIAL_CAPITAL,
) -> list[float]:
    nav: list[float] = []
    units: float | None = None
    last_close = None
    for day in calendar:
        bar = series.get(day)
        close = bar[1] if bar else last_close
        if close is None:
            nav.append(nav[-1] if nav else initial_capital)
            continue
        if units is None:
            units = initial_capital / close
        nav.append(round(units * close, 2))
        last_close = close
    return nav


def _slice_window(dates: list[str], nav: list[float], trading_days: int) -> tuple[list[str], list[float]]:
    if len(dates) <= trading_days:
        return dates, nav
    return dates[-trading_days:], nav[-trading_days:]


def _index_to_100(nav: list[float]) -> list[float]:
    if not nav or nav[0] == 0:
        return [100.0 for _ in nav]
    base = nav[0]
    return [round(v / base * 100.0, 4) for v in nav]


def _downsample(dates: list[str], series: dict[str, list[float]], max_points: int = 220) -> dict[str, Any]:
    n = len(dates)
    if n <= max_points:
        step = 1
        idx = list(range(n))
    else:
        step = max(1, n // max_points)
        idx = list(range(0, n - 1, step))
        if idx[-1] != n - 1:
            idx.append(n - 1)
    out = {
        "dates": [dates[i] for i in idx],
        "basket": [series["basket"][i] for i in idx],
        "nifty50": [series["nifty50"][i] for i in idx],
        "nifty500": [series["nifty500"][i] for i in idx],
    }
    if "buyhold" in series:
        out["buyhold"] = [series["buyhold"][i] for i in idx]
    return out


def _spread_pct(left: float, right: float) -> float:
    return round(left - right, 2)


def _metric_return(metrics: Any, period: bool) -> float:
    if metrics is None:
        return 0.0
    if not isinstance(metrics, dict):
        metrics = metrics.model_dump()
    key = "total_return_pct" if period else "cagr_pct"
    return float(metrics.get(key) or 0.0)


def _window_payload(
    dates: list[str],
    basket_nav: list[float],
    nifty50_nav: list[float],
    nifty500_nav: list[float],
    friction: float,
    trading_days: int,
    buyhold_nav: list[float] | None = None,
    rebalance_events: list[dict[str, Any]] | None = None,
    window_label: str = "5Y",
) -> dict[str, Any]:
    d, b = _slice_window(dates, basket_nav, trading_days)
    _, n50 = _slice_window(dates, nifty50_nav, trading_days)
    _, n500 = _slice_window(dates, nifty500_nav, trading_days)
    bh_nav = buyhold_nav or basket_nav
    _, bh = _slice_window(dates, bh_nav, trading_days)
    basket_metrics = calculate_performance_metrics(
        daily_nav=b, daily_dates=d, total_friction_inr=friction, initial_capital=b[0] if b else 0.0
    )
    n50_metrics = calculate_performance_metrics(
        daily_nav=n50, daily_dates=d, initial_capital=n50[0] if n50 else 0.0
    )
    n500_metrics = calculate_performance_metrics(
        daily_nav=n500, daily_dates=d, initial_capital=n500[0] if n500 else 0.0
    )
    bh_metrics = calculate_performance_metrics(
        daily_nav=bh, daily_dates=d, initial_capital=bh[0] if bh else 0.0
    )
    basket_idx = _index_to_100(b)
    n50_idx = _index_to_100(n50)
    n500_idx = _index_to_100(n500)
    bh_idx = _index_to_100(bh)
    date_set = set(d)
    window_events = [e for e in (rebalance_events or []) if e["date"] in date_set]
    period = window_label in PERIOD_WINDOWS
    headline = (
        basket_metrics.total_return_pct if period else basket_metrics.cagr_pct
    )
    return {
        "start_date": d[0] if d else None,
        "end_date": d[-1] if d else None,
        "trading_days": len(d),
        "window": window_label,
        "return_kind": "period" if period else "cagr",
        "headline_label": WINDOW_HEADLINE.get(window_label, f"{window_label} CAGR"),
        "headline_return_pct": headline,
        "basket": basket_metrics.model_dump(),
        "nifty50": n50_metrics.model_dump(),
        "nifty500": n500_metrics.model_dump(),
        "buyhold": bh_metrics.model_dump(),
        "alpha_vs_nifty50_pct": _spread_pct(
            _metric_return(basket_metrics, period), _metric_return(n50_metrics, period)
        ),
        "alpha_vs_nifty500_pct": _spread_pct(
            _metric_return(basket_metrics, period), _metric_return(n500_metrics, period)
        ),
        "rebalance_alpha_pct": _spread_pct(
            _metric_return(basket_metrics, period), _metric_return(bh_metrics, period)
        ),
        "rebalance_return_spread_pct": round(
            basket_metrics.total_return_pct - bh_metrics.total_return_pct, 2
        ),
        "total_return_pct": basket_metrics.total_return_pct,
        "nifty50_total_return_pct": n50_metrics.total_return_pct,
        "nifty500_total_return_pct": n500_metrics.total_return_pct,
        "buyhold_total_return_pct": bh_metrics.total_return_pct,
        "rebalance_events": window_events,
        "rebalance_count": len(window_events),
        "chart": _downsample(d, {"basket": basket_idx, "nifty50": n50_idx, "nifty500": n500_idx, "buyhold": bh_idx}),
        "hover": {
            "dates": d,
            "basket": basket_idx,
            "nifty50": n50_idx,
            "nifty500": n500_idx,
            "buyhold": bh_idx,
        },
    }


def _cash_indexed(n: int) -> list[float]:
    if n <= 0:
        return []
    daily = (1.0 + CASH_RATE_ANNUAL) ** (1.0 / 252.0) - 1.0
    out = [100.0]
    for _ in range(n - 1):
        out.append(round(out[-1] * (1.0 + daily), 4))
    return out


def _blend_indexed(parts: list[tuple[list[float], float]]) -> list[float]:
    n = len(parts[0][0])
    return [round(sum(series[i] * weight for series, weight in parts), 4) for i in range(n)]


def _strip_runtime_benchmarks(payload: dict[str, Any]) -> dict[str, Any]:
    payload.pop("chart_benchmarks", None)
    payload.pop("primary_benchmark_key", None)
    for win in (payload.get("windows") or {}).values():
        hover = win.get("hover")
        if isinstance(hover, dict):
            hover.pop("policy", None)
            hover.pop("liquid", None)
            hover.pop("mf_peer", None)
        win.pop("policy", None)
        win.pop("liquid", None)
        win.pop("mf_peer", None)
        win.pop("alpha_vs_policy_pct", None)
        win.pop("alpha_vs_mf_peer_pct", None)
        win.pop("alpha_vs_liquid_pct", None)
        win.pop("alpha_vs_primary_pct", None)
    return payload


def _indexed_from_closes(
    close_map: dict[str, tuple[float, float]],
    dates: list[str],
) -> list[float] | None:
    if not dates:
        return None
    last: float | None = None
    raw: list[float] = []
    for day in dates:
        bar = close_map.get(day)
        px = bar[1] if bar else last
        if px is None or px <= 0:
            raw.append(float("nan"))
        else:
            raw.append(px)
            last = px
    first = next((v for v in raw if v == v and v > 0), None)
    if first is None:
        return None
    filled: list[float] = []
    cur = first
    for v in raw:
        if v == v and v > 0:
            cur = v
        filled.append(cur)
    return _index_to_100(filled)


def _series_metrics(indexed: list[float], dates: list[str]) -> dict[str, Any]:
    nav = [v * 100.0 for v in indexed]
    return calculate_performance_metrics(
        daily_nav=nav,
        daily_dates=dates,
        initial_capital=nav[0] if nav else 0.0,
    ).model_dump()


@lru_cache(maxsize=1)
def _liquid_closes() -> dict[str, tuple[float, float]]:
    return load_close_series("LIQUIDBEES")


@lru_cache(maxsize=1)
def _mf_peer_closes() -> dict[str, tuple[float, float]]:
    return load_mf_peer_closes()


@lru_cache(maxsize=1)
def _gilt_closes() -> dict[str, tuple[float, float]]:
    return load_gilt_closes()


def _liquid_gsec_indexed(dates: list[str], cash: list[float]) -> list[float] | None:
    liquid = _indexed_from_closes(_liquid_closes(), dates) if dates else None
    gilt = _indexed_from_closes(_gilt_closes(), dates) if dates else None
    if liquid and gilt and len(liquid) == len(gilt):
        return _blend_indexed([(liquid, 0.5), (gilt, 0.5)])
    return liquid or gilt or (cash or None)


def annotate_basket_benchmarks(payload: dict[str, Any]) -> dict[str, Any]:
    """Attach per-sleeve chart hurdles. Does not change the basket NAV line."""
    key = str(payload.get("basket") or "").upper()
    benches = CHART_BENCHMARKS.get(key, CHART_BENCHMARKS["CORE"])
    payload["chart_benchmarks"] = [dict(row) for row in benches]
    payload["primary_benchmark_key"] = PRIMARY_BENCHMARK_KEY.get(key, "nifty500")
    blend = POLICY_BLENDS.get(key)
    for win in (payload.get("windows") or {}).values():
        hover = win.get("hover") or {}
        dates = hover.get("dates") or []
        n = len(dates)
        cash = _cash_indexed(n) if n else []
        liquid = _liquid_gsec_indexed(dates, cash) if dates else None
        if not liquid:
            liquid = cash
        if liquid:
            hover["liquid"] = liquid
            win["liquid"] = _series_metrics(liquid, dates)
        mf_peer = _indexed_from_closes(_mf_peer_closes(), dates) if dates else None
        if mf_peer:
            hover["mf_peer"] = mf_peer
            win["mf_peer"] = _series_metrics(mf_peer, dates)
        period = win.get("return_kind") == "period"
        basket_ret = _metric_return(win.get("basket"), period)
        if win.get("mf_peer"):
            win["alpha_vs_mf_peer_pct"] = _spread_pct(
                basket_ret, _metric_return(win.get("mf_peer"), period)
            )
        if win.get("liquid"):
            win["alpha_vs_liquid_pct"] = _spread_pct(
                basket_ret, _metric_return(win.get("liquid"), period)
            )
        if n and blend:
            parts: list[tuple[list[float], float]] = []
            ok = True
            for src, weight in blend:
                if src == "cash":
                    parts.append((cash or liquid, weight))
                    continue
                series = hover.get(src)
                if not series or len(series) != n:
                    ok = False
                    break
                parts.append((series, weight))
            if ok:
                policy = _blend_indexed(parts)
                hover["policy"] = policy
                win["policy"] = _series_metrics(policy, dates)
                win["alpha_vs_policy_pct"] = _spread_pct(
                    basket_ret, _metric_return(win.get("policy"), period)
                )
        primary = payload["primary_benchmark_key"]
        if primary == "policy":
            win["alpha_vs_primary_pct"] = win.get("alpha_vs_policy_pct")
        elif primary == "nifty50":
            win["alpha_vs_primary_pct"] = win.get("alpha_vs_nifty50_pct")
        elif primary == "mf_peer":
            win["alpha_vs_primary_pct"] = win.get("alpha_vs_mf_peer_pct")
        elif primary == "liquid":
            win["alpha_vs_primary_pct"] = win.get("alpha_vs_liquid_pct")
        else:
            win["alpha_vs_primary_pct"] = win.get("alpha_vs_nifty500_pct")
    return payload


def run_basket_backtest(basket: str) -> dict[str, Any]:
    key = basket.upper()
    published = load_published_basket(key)
    target_weights: dict[str, float] = {}
    amfi_codes: dict[str, int] = {}
    for row in published.get("holdings", []):
        instrument = holding_instrument_id(row)
        if not instrument:
            continue
        target_weights[instrument] = float(row.get("weight_pct") or 0.0) / 100.0
        if row.get("amfi_code"):
            amfi_codes[instrument] = int(row["amfi_code"])
    amfi_book = bool(amfi_codes)

    nifty50 = load_close_series("NIFTY50")
    nifty50_tri = load_close_series("NIFTYBEES") or nifty50
    nifty500 = load_close_series("CRSLDX") or nifty50

    if not nifty50:
        raise FileNotFoundError("NIFTY50 parquet is required as the trading calendar.")

    calendar = sorted(d for d, bar in nifty50.items() if bar[1] > 0)
    lookback = WINDOW_TRADING_DAYS["5Y"] + 5
    calendar = calendar[-lookback:]

    price_map: dict[str, dict[str, tuple[float, float]]] = {}
    missing: list[str] = []
    for ticker in target_weights:
        if ticker in amfi_codes:
            series = load_amfi_closes(amfi_codes[ticker])
        else:
            series = load_close_series(ticker)
        if series:
            price_map[ticker] = densify_to_calendar(series, calendar)
        else:
            missing.append(ticker)

    matrix = build_close_matrix(price_map, calendar)
    interval = REBALANCE_TRADING_DAYS.get(key, 14)
    sim_mode = "calendar" if amfi_book else "engine"

    result = simulate_static_weights(
        target_weights=target_weights,
        price_map=price_map,
        calendar=calendar,
        rebalance_interval_days=interval,
        mode=sim_mode,
        basket=key,
        close_matrix=matrix,
        fill_unlisted_weight=amfi_book,
    )
    buyhold = simulate_static_weights(
        target_weights=target_weights,
        price_map=price_map,
        calendar=calendar,
        rebalance_interval_days=interval,
        mode="buy_hold",
        basket=key,
        close_matrix=matrix,
        fill_unlisted_weight=amfi_book,
    )
    n50_nav = simulate_index_nav(nifty50_tri, calendar)
    n500_nav = simulate_index_nav(nifty500, calendar)

    windows = {
        label: _window_payload(
            result["daily_dates"],
            result["daily_nav"],
            n50_nav,
            n500_nav,
            result["total_friction_inr"],
            days,
            buyhold_nav=buyhold["daily_nav"],
            rebalance_events=result["rebalance_events"],
            window_label=label,
        )
        for label, days in WINDOW_TRADING_DAYS.items()
    }

    payload = {
        "basket": key,
        "name": published.get("name", f"Sapt {key}"),
        "tagline": published.get("tagline", ""),
        "engine": "WealthCrucible PIT Rebalance Engine",
        "engine_module": "src.backtest.basket_harness",
        "metrics_module": "src.backtest.metrics.calculate_performance_metrics",
        "friction_module": "src.quant.transaction_costs.compute_transaction_cost",
        "data_cutoff": calendar[-1] if calendar else None,
        "inception_simulated_from": calendar[0] if calendar else None,
        "rebalance_interval_trading_days": interval,
        "rebalance_count": result["rebalance_count"],
        "avg_turnover_pct": result["avg_turnover_pct"],
        "buyhold_friction_inr": buyhold["total_friction_inr"],
        "published_benchmark": published.get("benchmark"),
        "benchmarks_used": {
            "nifty50": BENCHMARK_FILES["nifty50_tri"][1],
            "nifty500": BENCHMARK_FILES["nifty500"][1],
            "mf_peer": "Equal-weight AMFI Direct Growth composite (6 popular large/flexi-cap funds)",
            "liquid": "50/50 LIQUIDBEES + ICICI Prudential Gilt Direct Growth",
        },
        "tickers_used": result["tickers_used"],
        "tickers_missing_parquet": missing,
        "tickers_cash_until_listed": result["tickers_cash_until_listed"],
        "ticker_aliases": {src: dst for src, dst in TICKER_ALIASES.items() if src in target_weights},
        "total_friction_inr": result["total_friction_inr"],
        "methodology": (
            (
                "SHIELD engine line: Direct-plan AMFI NAVs, annual rebalance to published "
                "weights. Pre-NAV names are filled into live funds; the 12% cash sleeve stays cash. "
                "No stock-factor tilt or STT on units. "
                if amfi_book
                else
                "Engine line: scheduled PIT rebalance (bi-weekly CORE/EDGE) "
                "tilts published weights by trailing 6M/12M momentum and 30D volatility, "
                "then enforces 10% name cap, 1.5pt hysteresis, and 25% turnover. "
            )
            + "Buy-and-hold: same names bought once (IPO/new-fund names enter once when listed). "
            "Rebalance contribution = engine CAGR minus buy-and-hold CAGR, after Indian "
            "STT/exchange/SEBI/GST/stamp/DP/impact frictions. "
            + CHART_METH.get(key, "")
            + " Nifty 50 TRI is NIFTYBEES; Nifty 500 is Yahoo CRSLDX. "
            + peer_methodology()
            + " Current-composition backtest, not a live track record."
        ),
        "windows": windows,
        "sector_allocation": published.get("sector_allocation", {}),
        "min_investment_inr": published.get("min_investment_inr"),
        "rebalance_frequency": published.get("rebalance_frequency"),
        "risk_profile": published.get("risk_profile"),
    }
    return annotate_basket_benchmarks(payload)


def run_all_basket_backtests() -> dict[str, Any]:
    baskets = {name: run_basket_backtest(name) for name in ("SHIELD", "CORE", "EDGE")}
    payload = {
        "engine": "WealthCrucible PIT Basket Harness",
        "baskets": baskets,
    }
    CACHE_JSON.parent.mkdir(parents=True, exist_ok=True)
    disk = json.loads(json.dumps(payload))
    for row in disk["baskets"].values():
        _strip_runtime_benchmarks(row)
    with open(CACHE_JSON, "w", encoding="utf-8") as fh:
        json.dump(disk, fh)
    return payload


@lru_cache(maxsize=1)
def load_backtest_cache() -> dict[str, Any]:
    if CACHE_JSON.exists():
        with open(CACHE_JSON, encoding="utf-8") as fh:
            payload = json.load(fh)
        for row in (payload.get("baskets") or {}).values():
            annotate_basket_benchmarks(row)
        return payload
    return run_all_basket_backtests()


def get_basket_backtest(basket: str, refresh: bool = False) -> dict[str, Any]:
    key = basket.upper()
    if refresh:
        load_backtest_cache.cache_clear()
        payload = run_all_basket_backtests()
    else:
        payload = load_backtest_cache()
    if key not in payload.get("baskets", {}):
        raise KeyError(key)
    return payload["baskets"][key]
