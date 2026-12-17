"""Local NAV + NSE Bhav-Copy Backtester & Stress Tester for Canonical Sikka Baskets.

Reads local AMFI NAV parquets for MF_AMFI instruments and local NSE bhav-copy /
benchmark parquets for DEMAT_EXCHANGE instruments (e.g. RIIT), with inception-aware
sleeve renormalization so pre-listing periods never crash or zero-fill.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

from specs.sikka_v1.schemas.canonical_baskets import CanonicalBasket, CanonicalInstrument
from src.sikka_v1.canonical import load_canonical_baskets

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MF_NAV_DIR = PROJECT_ROOT / "data" / "historical" / "benchmarks" / "mf"
BENCH_DIR = PROJECT_ROOT / "data" / "historical" / "benchmarks"
STOCKS_DIR = PROJECT_ROOT / "data" / "historical" / "stocks"
BHAVCOPY_DIR = PROJECT_ROOT / "data" / "raw" / "bhavcopy"

INDIA_RF_FALLBACK = 0.067  # 6.7% India T-Bill fallback when live rate unavailable
TRADING_DAYS_PER_YEAR = 252
ONE_WAY_COST_BPS = 10.5

STRESS_WINDOWS: list[dict[str, str]] = [
    {
        "id": "covid_2020",
        "label": "COVID-19 Crash (2020)",
        "start_date": "2020-02-19",
        "end_date": "2020-04-30",
    },
    {
        "id": "rate_hike_2022",
        "label": "Global Rate-Hike Shock (2022)",
        "start_date": "2022-01-03",
        "end_date": "2022-06-30",
    },
    {
        "id": "mid_small_drawdown_2024_2026",
        "label": "2024–2026 Mid/Small-Cap Drawdown",
        "start_date": "2024-09-26",
        "end_date": "2026-03-31",
    },
]

MANDATORY_SIMULATION_DISCLOSURE = (
    "Simulated model backtest using historical AMFI NAVs and NSE bhav-copy closes "
    "with inception-aware sleeve renormalization. Past performance is not indicative "
    "of future returns. Mutual Fund investments are subject to market risks."
)


def resolve_risk_free_rate() -> tuple[float, str]:
    """Resolve India risk-free rate from env or 6.7% T-Bill fallback."""
    raw = os.getenv("SIKKA_RF_RATE")
    if raw:
        try:
            val = float(raw)
            if 0.0 <= val <= 0.25:
                return val, "env_override"
        except ValueError:
            pass
    return INDIA_RF_FALLBACK, "india_tbill_fallback_6.7pct"


def _load_mf_series(amfi_code: int) -> pl.DataFrame:
    path = MF_NAV_DIR / f"{amfi_code}.parquet"
    if not path.exists():
        return pl.DataFrame(schema={"date": pl.Date, "close": pl.Float64})
    df = pl.read_parquet(path).select(
        pl.col("date").cast(pl.Utf8).str.to_date("%Y-%m-%d", strict=False).alias("date"),
        pl.col("close").cast(pl.Float64).alias("close"),
    )
    return df.drop_nulls().filter(pl.col("close") > 0).sort("date").unique(subset=["date"], keep="last")


def _load_demat_series(nse_symbol: str) -> pl.DataFrame:
    frames: list[pl.DataFrame] = []

    for candidate_dir in (BENCH_DIR, STOCKS_DIR):
        path = candidate_dir / f"{nse_symbol}.parquet"
        if path.exists():
            df = pl.read_parquet(path).select(
                pl.col("date").cast(pl.Utf8).str.to_date("%Y-%m-%d", strict=False).alias("date"),
                pl.col("close").cast(pl.Float64).alias("close"),
            )
            frames.append(df)

    if BHAVCOPY_DIR.exists():
        bhav_files = sorted(BHAVCOPY_DIR.glob("bhavcopy_*.parquet"))
        if bhav_files:
            bhav = (
                pl.scan_parquet([str(f) for f in bhav_files])
                .filter(pl.col("ticker") == nse_symbol)
                .select(
                    pl.col("date").cast(pl.Date).alias("date"),
                    pl.col("close").cast(pl.Float64).alias("close"),
                )
                .collect()
            )
            if not bhav.is_empty():
                frames.append(bhav)

    if not frames:
        return pl.DataFrame(schema={"date": pl.Date, "close": pl.Float64})

    combined = pl.concat(frames, how="vertical").drop_nulls().filter(pl.col("close") > 0)
    return combined.sort("date").unique(subset=["date"], keep="last")


def load_instrument_prices(inst: CanonicalInstrument) -> pl.DataFrame:
    """Load local [date, close] series for an MF_AMFI or DEMAT_EXCHANGE instrument."""
    if inst.rail == "MF_AMFI" and inst.amfi_code is not None:
        return _load_mf_series(inst.amfi_code)
    if inst.rail == "DEMAT_EXCHANGE" and inst.nse_symbol:
        return _load_demat_series(inst.nse_symbol)
    return pl.DataFrame(schema={"date": pl.Date, "close": pl.Float64})


def _renormalize_weights(
    active_ids: list[str],
    basket: CanonicalBasket,
    instruments: dict[str, CanonicalInstrument],
) -> dict[str, float]:
    """
    Inception-aware sleeve renormalization:
      1. Within each sleeve that has >= 1 active instrument, preserve the sleeve's
         target weight by scaling active instruments pro-rata.
      2. If an entire sleeve has no active instruments yet, scale all active sleeves
         pro-rata so total portfolio weight sums to 100.0%.
    """
    if not active_ids:
        return {}

    active_set = set(active_ids)
    sleeve_targets: dict[str, float] = {}
    sleeve_active_raw: dict[str, dict[str, float]] = {}

    for inst_id, target_w in basket.allocations.items():
        sleeve = instruments[inst_id].sleeve
        sleeve_targets[sleeve] = sleeve_targets.get(sleeve, 0.0) + target_w
        if inst_id in active_set:
            sleeve_active_raw.setdefault(sleeve, {})[inst_id] = target_w

    active_sleeve_target_sum = sum(sleeve_targets[s] for s in sleeve_active_raw)
    if active_sleeve_target_sum <= 0:
        return {}

    weights: dict[str, float] = {}
    for sleeve, inst_map in sleeve_active_raw.items():
        sleeve_scale = (sleeve_targets[sleeve] / active_sleeve_target_sum) * 100.0
        raw_sum = sum(inst_map.values())
        for inst_id, raw_w in inst_map.items():
            weights[inst_id] = (raw_w / raw_sum) * sleeve_scale
    return weights


def _is_rebalance_date(prev_d: date, curr_d: date, cadence: str) -> bool:
    if cadence == "monthly":
        return (curr_d.year, curr_d.month) != (prev_d.year, prev_d.month)
    if cadence == "quarterly":
        return (curr_d.year, (curr_d.month - 1) // 3) != (prev_d.year, (prev_d.month - 1) // 3)
    return curr_d.year != prev_d.year


def _compute_metrics(
    dates: list[date],
    values: list[float],
    rf_rate: float,
) -> dict[str, Any]:
    if len(values) < 2:
        return {
            "total_return_pct": 0.0,
            "cagr_pct": 0.0,
            "annualized_volatility_pct": 0.0,
            "max_drawdown_pct": 0.0,
            "sharpe": 0.0,
            "rolling_1y_return_pct": None,
            "rolling_3y_return_pct": None,
        }

    arr = np.asarray(values, dtype=np.float64)
    rets = np.diff(arr) / arr[:-1]
    total_ret = (arr[-1] / arr[0]) - 1.0
    calendar_days = max(1, (dates[-1] - dates[0]).days)
    years = calendar_days / 365.25
    cagr = (arr[-1] / arr[0]) ** (1.0 / years) - 1.0 if years > 0 else 0.0

    vol = float(np.std(rets, ddof=1) * math.sqrt(TRADING_DAYS_PER_YEAR)) if len(rets) > 1 else 0.0
    sharpe = (cagr - rf_rate) / vol if vol > 1e-9 else 0.0

    peaks = np.maximum.accumulate(arr)
    drawdowns = (arr / peaks) - 1.0
    max_dd = float(np.min(drawdowns)) * 100.0

    rolling_1y: dict[str, float] | None = None
    if len(arr) > TRADING_DAYS_PER_YEAR:
        r1 = (arr[TRADING_DAYS_PER_YEAR:] / arr[:-TRADING_DAYS_PER_YEAR] - 1.0) * 100.0
        rolling_1y = {
            "latest_pct": round(float(r1[-1]), 2),
            "mean_pct": round(float(np.mean(r1)), 2),
            "min_pct": round(float(np.min(r1)), 2),
            "max_pct": round(float(np.max(r1)), 2),
        }

    rolling_3y: dict[str, float] | None = None
    w3 = TRADING_DAYS_PER_YEAR * 3
    if len(arr) > w3:
        r3 = ((arr[w3:] / arr[:-w3]) ** (1.0 / 3.0) - 1.0) * 100.0
        rolling_3y = {
            "latest_pct": round(float(r3[-1]), 2),
            "mean_pct": round(float(np.mean(r3)), 2),
            "min_pct": round(float(np.min(r3)), 2),
            "max_pct": round(float(np.max(r3)), 2),
        }

    return {
        "total_return_pct": round(total_ret * 100.0, 2),
        "cagr_pct": round(cagr * 100.0, 2),
        "annualized_volatility_pct": round(vol * 100.0, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "sharpe": round(sharpe, 2),
        "rolling_1y_return_pct": rolling_1y,
        "rolling_3y_return_pct": rolling_3y,
    }


def run_canonical_backtest(
    basket_id: str,
    *,
    start_date: str | None = None,
    end_date: str | None = None,
    initial_capital_inr: float = 1_000_000.0,
    rf_rate: float | None = None,
) -> dict[str, Any]:
    """
    Run deterministic local backtest + stress tests for a canonical Sikka basket.
    """
    contract = load_canonical_baskets()
    basket = contract.get_basket(basket_id)
    instruments = contract.instrument_map()

    if rf_rate is None:
        resolved_rf, rf_source = resolve_risk_free_rate()
    else:
        resolved_rf, rf_source = rf_rate, "parameter_override"

    start_d = date.fromisoformat(start_date) if start_date else None
    end_d = date.fromisoformat(end_date) if end_date else None
    if start_d and end_d and start_d >= end_d:
        raise ValueError("start_date must be earlier than end_date")

    # Load local series for all 9 instruments in this basket
    series_by_id: dict[str, dict[date, float]] = {}
    all_dates_set: set[date] = set()
    for inst_id in basket.allocations:
        inst = instruments[inst_id]
        df = load_instrument_prices(inst)
        if start_d:
            df = df.filter(pl.col("date") >= start_d)
        if end_d:
            df = df.filter(pl.col("date") <= end_d)
        mapping = {
            row[0]: float(row[1])
            for row in df.iter_rows()
            if row[0] >= inst.inception_date
        }
        series_by_id[inst_id] = mapping
        all_dates_set.update(mapping.keys())

    if not all_dates_set:
        raise ValueError(f"No local historical price data available for basket '{basket_id}' in requested range")

    calendar_dates = sorted(all_dates_set)
    inst_ids = list(basket.allocations.keys())

    # Forward-fill strictly AFTER each instrument's first observed date (no lookahead / no zero-fill)
    first_obs: dict[str, date | None] = {
        inst_id: (min(series_by_id[inst_id]) if series_by_id[inst_id] else None)
        for inst_id in inst_ids
    }
    last_price: dict[str, float | None] = {inst_id: None for inst_id in inst_ids}

    portfolio_val = float(initial_capital_inr)
    current_weights: dict[str, float] = {}
    prev_active_sig: tuple[str, ...] = ()

    curve: list[dict[str, Any]] = []
    drawdown_series: list[dict[str, Any]] = []
    reweighted_periods: list[dict[str, Any]] = []
    daily_coverages: list[float] = []
    rebalance_count = 0
    total_cost_inr = 0.0
    running_peak = portfolio_val

    for idx, curr_d in enumerate(calendar_dates):
        for inst_id in inst_ids:
            if curr_d in series_by_id[inst_id]:
                last_price[inst_id] = series_by_id[inst_id][curr_d]

        active_ids = [
            inst_id
            for inst_id in inst_ids
            if first_obs[inst_id] is not None
            and curr_d >= first_obs[inst_id]  # type: ignore[operator]
            and last_price[inst_id] is not None
        ]
        raw_coverage_pct = round(sum(basket.allocations[i] for i in active_ids), 2)
        daily_coverages.append(raw_coverage_pct)

        active_sig = tuple(sorted(active_ids))
        if raw_coverage_pct < 100.0:
            missing = [i for i in inst_ids if i not in active_ids]
            if not reweighted_periods or reweighted_periods[-1]["active_sig"] != active_sig:
                reweighted_periods.append(
                    {
                        "start_date": curr_d.isoformat(),
                        "end_date": curr_d.isoformat(),
                        "effective_coverage_pct": raw_coverage_pct,
                        "active_instruments": list(active_sig),
                        "missing_instruments": missing,
                        "active_sig": active_sig,
                    }
                )
            else:
                reweighted_periods[-1]["end_date"] = curr_d.isoformat()

        target_weights = _renormalize_weights(active_ids, basket, instruments)

        if idx == 0 or not current_weights:
            current_weights = dict(target_weights)
        else:
            prev_d = calendar_dates[idx - 1]
            # Daily return using instruments active on both days
            port_ret = 0.0
            new_weights: dict[str, float] = {}
            for inst_id, w_pct in current_weights.items():
                p_curr = series_by_id[inst_id].get(curr_d, last_price[inst_id])
                # Find previous price from yesterday's carried state
                p_prev = prev_prices.get(inst_id)  # noqa: F821
                if p_curr is not None and p_prev is not None and p_prev > 0:
                    r = (p_curr / p_prev) - 1.0
                else:
                    r = 0.0
                port_ret += (w_pct / 100.0) * r
                new_weights[inst_id] = w_pct * (1.0 + r)

            portfolio_val *= 1.0 + port_ret
            w_sum = sum(new_weights.values())
            if w_sum > 0:
                current_weights = {k: (v / w_sum) * 100.0 for k, v in new_weights.items()}

            # Check if new instrument came online or scheduled/drift rebalance triggered
            membership_changed = active_sig != prev_active_sig
            max_drift = max(
                abs(current_weights.get(k, 0.0) - target_weights.get(k, 0.0))
                for k in target_weights
            )
            if membership_changed or (
                _is_rebalance_date(prev_d, curr_d, basket.rebalance_cadence)
                and max_drift >= basket.drift_band_pct_points
            ):
                turnover_pct = 0.5 * sum(
                    abs(target_weights.get(k, 0.0) - current_weights.get(k, 0.0))
                    for k in set(target_weights) | set(current_weights)
                )
                cost = portfolio_val * (turnover_pct / 100.0) * (ONE_WAY_COST_BPS / 10_000.0)
                portfolio_val = max(0.0, portfolio_val - cost)
                total_cost_inr += cost
                current_weights = dict(target_weights)
                rebalance_count += 1

        prev_prices = {inst_id: last_price[inst_id] for inst_id in inst_ids}
        prev_active_sig = active_sig

        running_peak = max(running_peak, portfolio_val)
        dd_pct = ((portfolio_val / running_peak) - 1.0) * 100.0 if running_peak > 0 else 0.0
        curve.append({"date": curr_d.isoformat(), "value": round(portfolio_val, 2)})
        drawdown_series.append({"date": curr_d.isoformat(), "drawdown_pct": round(dd_pct, 2)})

    # Strip internal active_sig key from reweighted_periods
    clean_reweighted = [
        {k: v for k, v in p.items() if k != "active_sig"}
        for p in reweighted_periods
    ]

    dates_list = [date.fromisoformat(pt["date"]) for pt in curve]
    values_list = [pt["value"] for pt in curve]
    metrics = _compute_metrics(dates_list, values_list, resolved_rf)

    # Stress-test windows
    stress_tests: list[dict[str, Any]] = []
    for win in STRESS_WINDOWS:
        w_start = date.fromisoformat(win["start_date"])
        w_end = date.fromisoformat(win["end_date"])
        indices = [i for i, d in enumerate(dates_list) if w_start <= d <= w_end]
        if len(indices) < 2:
            stress_tests.append(
                {
                    "id": win["id"],
                    "label": win["label"],
                    "start_date": win["start_date"],
                    "end_date": win["end_date"],
                    "available": False,
                    "return_pct": None,
                    "max_drawdown_pct": None,
                    "annualized_volatility_pct": None,
                    "effective_coverage_pct": 0.0,
                }
            )
            continue
        sub_dates = [dates_list[i] for i in indices]
        sub_vals = [values_list[i] for i in indices]
        sub_cov = [daily_coverages[i] for i in indices]
        sub_metrics = _compute_metrics(sub_dates, sub_vals, resolved_rf)
        stress_tests.append(
            {
                "id": win["id"],
                "label": win["label"],
                "start_date": sub_dates[0].isoformat(),
                "end_date": sub_dates[-1].isoformat(),
                "available": True,
                "return_pct": sub_metrics["total_return_pct"],
                "max_drawdown_pct": sub_metrics["max_drawdown_pct"],
                "annualized_volatility_pct": sub_metrics["annualized_volatility_pct"],
                "effective_coverage_pct": round(float(np.mean(sub_cov)), 2),
            }
        )

    avg_coverage = round(float(np.mean(daily_coverages)), 2) if daily_coverages else 0.0

    return {
        "schema_version": "sikka.backtest.canonical.v1",
        "basket_id": basket.id,
        "basket_name": basket.name,
        "start_date": dates_list[0].isoformat(),
        "end_date": dates_list[-1].isoformat(),
        "initial_capital_inr": round(initial_capital_inr, 2),
        "final_value_inr": round(values_list[-1], 2),
        "risk_free_rate_pct": round(resolved_rf * 100.0, 2),
        "risk_free_source": rf_source,
        "effective_coverage_pct": avg_coverage,
        "min_coverage_pct": min(daily_coverages) if daily_coverages else 0.0,
        "latest_coverage_pct": daily_coverages[-1] if daily_coverages else 0.0,
        "reweighted_periods": clean_reweighted,
        "rebalance_count": rebalance_count,
        "total_cost_inr": round(total_cost_inr, 2),
        "metrics": metrics,
        "stress_tests": stress_tests,
        "equity_curve": curve,
        "drawdown_series": drawdown_series,
        "disclosure": MANDATORY_SIMULATION_DISCLOSURE,
    }
