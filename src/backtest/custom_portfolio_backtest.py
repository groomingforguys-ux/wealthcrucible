"""
Custom & Personalized Portfolio Point-In-Time Backtester
=======================================================
Backtests any custom {ticker: weight} allocation (e.g., from the 4th AI
Personalized Portfolio Maker) or published basket (SHIELD / CORE / EDGE)
against local historical Parquet series with Indian market frictions,
integer-share rounding, drift-gated or scheduled rebalancing, and 6.5% cash yield.
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from src.backtest.basket_harness import (
    BENCHMARK_FILES,
    CASH_RATE_ANNUAL,
    WINDOW_TRADING_DAYS,
    load_close_series,
    resolve_ticker,
)
from src.backtest.metrics import calculate_performance_metrics
from src.quant.transaction_costs import MarketCapTier, compute_transaction_cost

logger = logging.getLogger(__name__)


def load_returns_dataframe(
    tickers: list[str],
    lookback_days: int = 504,
) -> pd.DataFrame:
    """
    Build an aligned daily-return DataFrame from local historical Parquet files
    for Crucible's HRP / Max-Sharpe / Min-Variance / Risk-Parity optimizers.
    """
    series_map: dict[str, pd.Series] = {}
    for raw_t in tickers:
        resolved = resolve_ticker(raw_t)
        closes = load_close_series(resolved)
        if not closes:
            continue
        dates = sorted(closes.keys())[-lookback_days:]
        if len(dates) < 10:
            continue
        vals = [float(closes[d][1]) for d in dates]
        s = pd.Series(vals, index=pd.Index(dates, name="date"), dtype=float)
        rets = s.pct_change().dropna()
        if not rets.empty:
            series_map[raw_t.upper()] = rets

    if not series_map:
        return pd.DataFrame()

    df = pd.DataFrame(series_map).sort_index().fillna(0.0)
    return df


def _load_benchmark_series(benchmark_key: str = "nifty50") -> dict[str, float]:
    import polars as pl

    path_tuple = BENCHMARK_FILES.get(benchmark_key) or BENCHMARK_FILES["nifty50"]
    path = path_tuple[0]
    if not path.exists():
        return {}
    df = pl.read_parquet(path).sort("date")
    out: dict[str, float] = {}
    for row in df.iter_rows(named=True):
        d = str(row["date"])[:10]
        c = float(row.get("close") or 0.0)
        if c > 0:
            out[d] = c
    return out


def run_custom_portfolio_backtest(
    target_weights: dict[str, float],
    initial_capital: float = 1_000_000.0,
    rebalance_interval_days: int = 30,
    drift_corridor_pct: float = 4.0,
    windows: tuple[str, ...] = ("1Y", "3Y", "5Y"),
    benchmark_key: str = "nifty50",
) -> dict[str, Any]:
    """
    Simulate a custom portfolio allocation through historical Parquet closes
    with Indian delivery frictions, integer shares, and drift-gated rebalancing.
    """
    clean_weights = {
        k.upper(): float(v) for k, v in target_weights.items() if float(v) > 0
    }
    if not clean_weights:
        raise ValueError("target_weights must contain at least one positive weight.")

    total_w = sum(clean_weights.values())
    clean_weights = {k: v / total_w for k, v in clean_weights.items()}

    # Load close price series for each ticker
    price_series: dict[str, dict[str, float]] = {}
    all_dates_sets: list[set[str]] = []
    for t in clean_weights:
        resolved = resolve_ticker(t)
        raw = load_close_series(resolved)
        if not raw:
            continue
        px_map = {str(d)[:10]: float(v[1]) for d, v in raw.items() if v[1] > 0}
        if px_map:
            price_series[t] = px_map
            all_dates_sets.append(set(px_map.keys()))

    if not price_series:
        return {
            "status": "NO_HISTORICAL_DATA",
            "windows": {},
            "priced_tickers": [],
            "missing_tickers": sorted(clean_weights.keys()),
        }

    # Re-normalize over priced tickers
    priced_tickers = sorted(price_series.keys())
    missing_tickers = sorted(set(clean_weights.keys()) - set(priced_tickers))
    priced_sum = sum(clean_weights[t] for t in priced_tickers)
    weights = {t: clean_weights[t] / priced_sum for t in priced_tickers}

    # Union of dates sorted chronologically; forward-fill missing days
    all_dates = sorted(set().union(*all_dates_sets))
    price_df = pd.DataFrame(
        {t: pd.Series(price_series[t]) for t in priced_tickers},
        index=all_dates,
    ).sort_index().ffill().bfill()

    bench_map = _load_benchmark_series(benchmark_key)
    cash_daily = (1.0 + CASH_RATE_ANNUAL) ** (1.0 / 252.0) - 1.0

    results_by_window: dict[str, Any] = {}
    for win in windows:
        n_days = WINDOW_TRADING_DAYS.get(win, 252)
        sub_df = price_df.iloc[-min(n_days, len(price_df)) :]
        if len(sub_df) < 15:
            continue

        dates_list = list(sub_df.index)
        cash = float(initial_capital)
        holdings: dict[str, int] = {t: 0 for t in priced_tickers}
        total_friction = 0.0
        rebalance_count = 0
        trade_count = 0
        nav_series: list[float] = []
        last_rebal_idx = -rebalance_interval_days

        for idx, dt in enumerate(dates_list):
            px = {t: float(sub_df.iloc[idx][t]) for t in priced_tickers}
            cash *= 1.0 + cash_daily if idx > 0 else 1.0
            holdings_val = sum(holdings[t] * px[t] for t in priced_tickers)
            nav = cash + holdings_val

            # Check scheduled cadence + drift threshold (always invest on day 0)
            should_check = (idx == 0) or ((idx - last_rebal_idx) >= rebalance_interval_days)
            if should_check and nav > 0:
                curr_w = {t: (holdings[t] * px[t]) / nav for t in priced_tickers}
                max_drift_pct = max(abs(curr_w[t] - weights[t]) * 100.0 for t in priced_tickers)

                if idx == 0 or max_drift_pct >= drift_corridor_pct:
                    rebalance_count += 1
                    last_rebal_idx = idx
                    investable = nav * 0.99  # 1% cash buffer

                    # Sells first, then buys
                    for side in ("SELL", "BUY"):
                        for t in priced_tickers:
                            target_shares = int((investable * weights[t]) // px[t])
                            diff = target_shares - holdings[t]
                            if side == "SELL" and diff < 0:
                                qty = abs(diff)
                                val = qty * px[t]
                                cost = compute_transaction_cost(
                                    ticker=t,
                                    side="SELL",
                                    traded_value=val,
                                    market_cap_tier=MarketCapTier.LARGE,
                                )
                                cash += val - cost.total
                                holdings[t] -= qty
                                total_friction += cost.total
                                trade_count += 1
                            elif side == "BUY" and diff > 0:
                                qty = diff
                                val = qty * px[t]
                                cost = compute_transaction_cost(
                                    ticker=t,
                                    side="BUY",
                                    traded_value=val,
                                    market_cap_tier=MarketCapTier.LARGE,
                                )
                                if cash >= val + cost.total:
                                    cash -= val + cost.total
                                    holdings[t] += qty
                                    total_friction += cost.total
                                    trade_count += 1

                    nav = cash + sum(holdings[t] * px[t] for t in priced_tickers)

            nav_series.append(round(nav, 2))

        metrics = calculate_performance_metrics(
            daily_nav=nav_series,
            daily_dates=dates_list,
            total_friction_inr=total_friction,
        ).model_dump()

        # Benchmark return over same window
        bench_return_pct = None
        if bench_map:
            b_start = bench_map.get(dates_list[0])
            b_end = bench_map.get(dates_list[-1])
            if b_start and b_end and b_start > 0:
                bench_return_pct = round(((b_end / b_start) - 1.0) * 100.0, 2)

        # Downsampled curve for UI charts (max ~60 points)
        step = max(1, len(dates_list) // 60)
        curve = [
            {"date": dates_list[i], "nav": nav_series[i]}
            for i in range(0, len(dates_list), step)
        ]
        if curve and curve[-1]["date"] != dates_list[-1]:
            curve.append({"date": dates_list[-1], "nav": nav_series[-1]})

        results_by_window[win] = {
            **metrics,
            "rebalance_events": rebalance_count,
            "total_trades_count": trade_count,
            "benchmark_return_pct": bench_return_pct,
            "equity_curve": curve,
        }

    return {
        "status": "OK",
        "initial_capital_inr": initial_capital,
        "rebalance_interval_days": rebalance_interval_days,
        "drift_corridor_pct": drift_corridor_pct,
        "priced_tickers": priced_tickers,
        "missing_tickers": missing_tickers,
        "weights": {k: round(v, 4) for k, v in weights.items()},
        "windows": results_by_window,
    }
