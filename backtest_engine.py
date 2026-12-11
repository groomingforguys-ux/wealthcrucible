"""
Deterministic Daily Backtest Engine for Sikka Wealth Baskets
=============================================================
Simulates the three model baskets from baskets_config.py on cleaned
daily NAV/price data:

  - Data: local parquet cache (data/historical/benchmarks/mf/<amfi>.parquet,
    same store as src/ingestion/data_loader.py). Missing or stale series are
    fetched once from AMFI (via api.mfapi.in) / Yahoo (for the listed InvIT)
    and written back to the cache, so every run after the first is fully
    deterministic and offline.
  - Panel: union of all trading dates in [start, end]; each symbol is
    forward-filled (carries last known NAV — no lookahead).
  - Rebalance rule: a rebalance may happen ONLY on a scheduled check date
    (annual / quarterly / monthly per basket cadence) AND only if at least
    one sleeve's current weight deviates from its target by >= the basket's
    drift band (in percentage points). On trigger, the portfolio is reset to
    target fund weights at that day's closing NAVs.
  - Costs: estimated transaction + statutory cost on one-way turnover
    (TRANSACTION_COST_BPS + STATUTORY_BPS) plus any exit load on lots still
    inside the fund's lock-in window.
  - Pre-inception handling: when pre_inception_mode="redistribute" (default),
    weights of funds not yet launched are pro-rata redistributed across other
    active funds in the same sleeve (or across the basket if the sleeve is empty)
    until the fund's inception date, then transitioned in on the next rebalance.
  - Output: CAGR, max drawdown, Sharpe, Sortino, rolling 1Y/3Y returns,
    daily equity curve, and a full rebalance event log (date, pre/post
    weights, turnover, estimated cost).
"""

from __future__ import annotations

import argparse
import io
import json
import logging
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Literal

import numpy as np
import polars as pl

from baskets_config import (
    BASKETS,
    FUNDS,
    INITIAL_CAPITAL_INR,
    RISK_FREE_RATE_ANNUAL,
    STATUTORY_BPS,
    TRADING_DAYS_PER_YEAR,
    TRANSACTION_COST_BPS,
    Basket,
    validate,
)

# Force UTF-8 stdout on Windows (avoids cp1252 crashes on ₹ / —)
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("BacktestEngine")

BASE_DIR = Path(__file__).resolve().parent
MF_DIR = BASE_DIR / "data" / "historical" / "benchmarks" / "mf"
BENCH_DIR = BASE_DIR / "data" / "historical" / "benchmarks"
AMFI_API = "https://api.mfapi.in/mf/{code}"

CASH_RATE_DAILY = (1 + RISK_FREE_RATE_ANNUAL) ** (1 / 365) - 1

PreInceptionMode = Literal["redistribute", "shift_start", "cash"]


# ─── Data loading ───────────────────────────────────────────────────────────

def _fetch_amfi_nav(code: int) -> pl.DataFrame:
    """Fetch full NAV history for an AMFI scheme code and cache as parquet."""
    import requests

    resp = None
    for attempt in range(3):
        try:
            resp = requests.get(AMFI_API.format(code=code), timeout=60)
            resp.raise_for_status()
            break
        except requests.RequestException as e:
            logger.warning(f"AMFI fetch {code} attempt {attempt + 1} failed: {e}")
            if attempt == 2:
                raise
    rows = []
    for entry in resp.json().get("data", []):
        try:
            d = datetime.strptime(entry["date"], "%d-%m-%Y").strftime("%Y-%m-%d")
            rows.append((d, float(entry["nav"])))
        except (ValueError, KeyError, TypeError):
            continue
    df = pl.DataFrame(rows, schema=["date", "close"], orient="row")
    df = df.with_columns(pl.lit(f"AMFI_{code}").alias("ticker")).sort("date")
    MF_DIR.mkdir(parents=True, exist_ok=True)
    tmp = MF_DIR / f"{code}.tmp.parquet"
    df.select(["date", "close", "ticker"]).write_parquet(tmp, compression="snappy")
    tmp.replace(MF_DIR / f"{code}.parquet")
    logger.info(f"Fetched+cached AMFI_{code}: {len(df)} NAVs ({df['date'][0]} → {df['date'][-1]})")
    return df


def _fetch_equity_prices(symbol: str) -> pl.DataFrame:
    """Fetch daily closes for a listed security (e.g. RIIT) via Yahoo and cache."""
    import yfinance as yf

    raw = None
    for suffix in (".NS", ".BO"):
        try:
            candidate = yf.Ticker(f"{symbol}{suffix}").history(start="2020-01-01", auto_adjust=False)
            if not candidate.empty:
                raw = candidate
                break
        except Exception as e:
            logger.warning(f"yahoo {symbol}{suffix}: {e}")
    if raw is None or raw.empty:
        raise ValueError(f"no price data for {symbol} (.NS/.BO)")
    raw = raw.reset_index()
    raw["Date"] = raw["Date"].dt.tz_localize(None).dt.strftime("%Y-%m-%d")
    df = pl.from_pandas(raw[["Date", "Close"]]).rename({"Date": "date", "Close": "close"})
    df = df.with_columns(pl.lit(symbol).alias("ticker")).sort("date")
    BENCH_DIR.mkdir(parents=True, exist_ok=True)
    tmp = BENCH_DIR / f"{symbol}.tmp.parquet"
    df.write_parquet(tmp, compression="snappy")
    tmp.replace(BENCH_DIR / f"{symbol}.parquet")
    logger.info(f"Fetched+cached {symbol}: {len(df)} closes ({df['date'][0]} → {df['date'][-1]})")
    return df


def load_symbol_series(symbol: str, start: str, end: str, allow_fetch: bool = True) -> pl.DataFrame:
    """
    Load [date, close] for one panel symbol from the local cache, fetching and
    caching from the upstream source only when missing or stale.
    """
    if symbol.startswith("AMFI_"):
        code = int(symbol.split("_", 1)[1])
        path = MF_DIR / f"{code}.parquet"
        stale = True
        if path.exists():
            df = pl.read_parquet(path, columns=["date", "close"])
            stale = df["date"][-1] < end
        if stale and allow_fetch:
            df = _fetch_amfi_nav(code).select(["date", "close"])
        elif not path.exists():
            raise FileNotFoundError(f"no cache for {symbol} and allow_fetch=False")
    else:
        path = BENCH_DIR / f"{symbol}.parquet"
        stale = True
        if path.exists():
            df = pl.read_parquet(path, columns=["date", "close"])
            stale = df["date"][-1] < end
        if stale and allow_fetch:
            df = _fetch_equity_prices(symbol).select(["date", "close"])
        elif not path.exists():
            raise FileNotFoundError(f"no cache for {symbol} and allow_fetch=False")

    return df.filter((pl.col("date") >= start) & (pl.col("date") <= end)).sort("date")


def build_panel(symbols: list[str], start: str, end: str, allow_fetch: bool = True) -> pl.DataFrame:
    """
    Build a dense daily panel [date, <symbol...>] on the union of observed
    trading dates, forward-filling each symbol (no lookahead).
    """
    frames = []
    for s in symbols:
        df = load_symbol_series(s, start, end, allow_fetch=allow_fetch)
        if df.is_empty():
            raise ValueError(f"no data for {s} in [{start}, {end}]")
        frames.append(df.rename({"close": s}))
    dates = sorted({d for f in frames for d in f["date"].to_list()})
    panel = pl.DataFrame({"date": dates})
    for f in frames:
        panel = panel.join(f, on="date", how="left")
    panel = panel.sort("date").fill_null(strategy="forward")
    return panel


# ─── Scheduled check dates ──────────────────────────────────────────────────

def scheduled_check_dates(panel_dates: list[str], cadence: str) -> set[str]:
    """
    First trading day of each period (year / quarter / month) within the
    panel, excluding the very first backtest day (inception).
    """
    first, last = panel_dates[0], panel_dates[-1]
    y0, m0 = int(first[:4]), int(first[5:7])
    y1, m1 = int(last[:4]), int(last[5:7])
    candidates: list[str] = []
    if cadence == "annual":
        for y in range(y0, y1 + 1):
            candidates.append(f"{y}-01-01")
    elif cadence == "quarterly":
        for y in range(y0, y1 + 1):
            for m in (1, 4, 7, 10):
                if (y, m) >= (y0, m0):
                    candidates.append(f"{y}-{m:02d}-01")
    elif cadence == "monthly":
        y, m = y0, m0
        while (y, m) <= (y1, m1):
            candidates.append(f"{y}-{m:02d}-01")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    else:
        raise ValueError(f"unknown cadence: {cadence}")

    checks = set()
    for c in candidates:
        for d in panel_dates:
            if d >= c:
                if d != first:  # inception day is not a check date
                    checks.add(d)
                break
    return checks


# ─── Backtest ───────────────────────────────────────────────────────────────

@dataclass
class RebalanceEvent:
    date: str
    trigger: str
    pre_weights_pct: dict
    post_weights_pct: dict
    turnover_pct: float
    traded_value_inr: float
    transaction_cost_inr: float
    exit_load_inr: float
    total_cost_inr: float
    max_sleeve_drift_pp: float


@dataclass
class BacktestResult:
    basket_id: str
    start: str
    end: str
    initial_capital_inr: float
    final_value_inr: float
    cagr_pct: float
    total_return_pct: float
    annualized_vol_pct: float
    max_drawdown_pct: float
    sharpe: float
    sortino: float
    rolling_1y_cagr_pct: float | None
    rolling_3y_cagr_pct: float | None
    equity_curve: list = field(default_factory=list)        # [{"date", "value"}]
    rebalance_log: list = field(default_factory=list)       # [RebalanceEvent]
    total_cost_inr: float = 0.0
    data_start: str = ""
    methodology_note: str = ""
    inception_transitions: list = field(default_factory=list)  # [{"fund_id", "inception_date", "transition_date", "sleeve"}]


def _metrics(equity: np.ndarray, dates: list[str]) -> dict:
    returns = np.diff(equity) / equity[:-1]
    n = len(returns)
    years = n / TRADING_DAYS_PER_YEAR
    cagr = (equity[-1] / equity[0]) ** (1.0 / max(years, 1e-9)) - 1.0
    ann_vol = float(np.std(returns, ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR)) if n > 1 else 0.0
    sharpe = (cagr - RISK_FREE_RATE_ANNUAL) / ann_vol if ann_vol > 1e-9 else 0.0
    downside = returns[returns < 0]
    down_vol = float(np.std(downside, ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR)) if len(downside) > 1 else 1e-9
    sortino = (cagr - RISK_FREE_RATE_ANNUAL) / down_vol if down_vol > 1e-9 else 0.0
    peaks = np.maximum.accumulate(equity)
    max_dd = float(np.min((equity - peaks) / peaks))

    def rolling_cagr(k: int) -> float | None:
        if n < k:
            return None
        return float((equity[-1] / equity[-1 - k]) ** (TRADING_DAYS_PER_YEAR / k) - 1.0)

    return {
        "cagr": cagr,
        "total_return": equity[-1] / equity[0] - 1.0,
        "ann_vol": ann_vol,
        "max_dd": max_dd,
        "sharpe": float(sharpe),
        "sortino": float(sortino),
        "rolling_1y": rolling_cagr(TRADING_DAYS_PER_YEAR),
        "rolling_3y": rolling_cagr(3 * TRADING_DAYS_PER_YEAR),
    }


def run_backtest(
    basket: Basket,
    start: str,
    end: str,
    initial_capital: float = INITIAL_CAPITAL_INR,
    allow_fetch: bool = True,
    pre_inception_mode: PreInceptionMode = "redistribute",
) -> BacktestResult:
    """
    Run backtest with configurable pre-inception handling.

    pre_inception_mode:
      - "redistribute" (default): weights of not-yet-launched funds are pro-rata
        redistributed across other active funds in the same sleeve (or across
        the basket if sleeve is empty) until the fund's inception date, then
        transitioned in on the next scheduled rebalance date.
      - "shift_start": legacy behavior — shift backtest start to the latest
        fund inception date (truncates history).
      - "cash": hold not-yet-launched fund weights in cash until inception.
    """
    validate()
    fund_ids = sorted(basket.fund_weights)
    targets = {f: basket.fund_weights[f] / 100.0 for f in fund_ids}
    symbols = {f: FUNDS[f].symbol for f in fund_ids}
    fund_sleeve = {f: FUNDS[f].sleeve for f in fund_ids}

    panel = build_panel(sorted(set(symbols.values())), start, end, allow_fetch=allow_fetch)
    dates = panel["date"].to_list()
    nav = {f: panel[symbols[f]].to_numpy() for f in fund_ids}

    # Find first valid NAV index for each fund (inception date in the panel)
    first_nav_idx = {}
    first_nav_date = {}
    for f in fund_ids:
        arr = nav[f]
        idx = next((i for i, v in enumerate(arr) if v is not None and not np.isnan(v)), None)
        if idx is not None:
            first_nav_idx[f] = idx
            first_nav_date[f] = dates[idx]
        else:
            first_nav_idx[f] = len(dates)  # never launches in this window
            first_nav_date[f] = None

    # Handle pre_inception_mode
    inception_transitions = []
    methodology_note = ""

    if pre_inception_mode == "shift_start":
        # Legacy behavior: shift start to latest inception
        data_start = max(d for d in first_nav_date.values() if d is not None)
        if data_start > dates[0]:
            logger.warning(f"[{basket.id}] shifting start {dates[0]} → {data_start} "
                           f"(funds without NAV at requested start; mode=shift_start)")
            i0 = dates.index(data_start)
            dates = dates[i0:]
            nav = {f: nav[f][i0:] for f in fund_ids}
            panel = panel.slice(i0)
            # Recompute first_nav_idx after slice
            for f in fund_ids:
                arr = nav[f]
                idx = next((i for i, v in enumerate(arr) if v is not None and not np.isnan(v)), None)
                first_nav_idx[f] = idx if idx is not None else len(dates)
                first_nav_date[f] = dates[idx] if idx is not None else None
        methodology_note = (
            "Backtest start shifted to the latest fund inception date. "
            "Returns reflect only the period where all selected funds had live NAVs."
        )

    elif pre_inception_mode == "cash":
        # Hold missing fund weights in cash until inception
        methodology_note = (
            "Weights of funds not yet launched are held in cash (earning 6.5% annual) "
            "until their inception date, then invested on the next scheduled rebalance."
        )

    else:  # "redistribute" (default)
        # Redistribute missing fund weights pro-rata within sleeve (or basket)
        methodology_note = (
            "Pre-inception: weights of funds not yet launched are pro-rata redistributed "
            "across other active funds in the same sleeve (or across the basket if the "
            "sleeve is empty) until the fund's inception date. On the next scheduled "
            "rebalance after inception, the portfolio transitions to target weights "
            "including the newly launched fund. This preserves the full requested "
            "backtest window while maintaining sleeve-level allocation intent."
        )

    check_dates = scheduled_check_dates(dates, basket.rebalance_cadence)
    band = basket.drift_band_pct_points

    # Helper: compute effective target weights for a given date index
    def compute_effective_targets(day_idx: int, current_targets: dict[str, float] | None = None) -> dict[str, float]:
        """Compute target weights for day_idx, respecting fund launches and redistribution."""
        if current_targets is None:
            current_targets = targets

        # Determine which funds have launched by day_idx
        launched = {f for f in fund_ids if first_nav_idx.get(f, len(dates)) <= day_idx}
        not_launched = set(fund_ids) - launched

        if not not_launched:
            return dict(current_targets)

        if pre_inception_mode == "cash":
            # Missing weights go to cash (handled by not investing them)
            eff = {f: current_targets[f] for f in launched}
            total_launched = sum(eff.values())
            if total_launched > 0:
                # Renormalize to 1.0 (cash gets the remainder)
                eff = {f: w / total_launched for f, w in eff.items()}
            return eff

        # pre_inception_mode == "redistribute"
        # Group not-launched funds by sleeve.
        # NOTE: iterate in sorted order — `not_launched` is a set, so its natural
        # iteration order depends on PYTHONHASHSEED and would make the output
        # non-deterministic across processes (and float sums order-dependent).
        sleeve_not_launched: dict[str, list[str]] = {}
        for f in sorted(not_launched):
            s = fund_sleeve[f]
            sleeve_not_launched.setdefault(s, []).append(f)

        eff = dict(current_targets)

        # For each sleeve with not-launched funds, redistribute their weight
        for sleeve, missing_funds in sleeve_not_launched.items():
            missing_weight = sum(current_targets[f] for f in missing_funds)
            if missing_weight <= 0:
                continue

            # Find launched funds in the same sleeve
            sleeve_launched = [f for f in launched if fund_sleeve[f] == sleeve]
            if sleeve_launched:
                # Redistribute pro-rata within sleeve
                launched_weight = sum(current_targets[f] for f in sleeve_launched)
                if launched_weight > 0:
                    for f in sleeve_launched:
                        eff[f] = current_targets[f] * (1.0 + missing_weight / launched_weight)
                    for f in missing_funds:
                        eff[f] = 0.0
                else:
                    # Sleeve has launched funds but zero weight — treat as no launched funds
                    for f in missing_funds:
                        eff[f] = 0.0
            else:
                # No launched funds in this sleeve — set to 0 for basket-level redistribution
                for f in missing_funds:
                    eff[f] = 0.0

        # Second pass: any remaining zero-weight funds (sleeves with no launched funds)
        # redistribute across all launched funds in the basket
        still_missing = [f for f in sorted(not_launched) if eff.get(f, 0.0) == 0.0]
        if still_missing:
            missing_weight = sum(current_targets[f] for f in still_missing)
            all_launched = list(launched)
            if all_launched:
                launched_weight = sum(current_targets[f] for f in all_launched)
                if launched_weight > 0:
                    for f in all_launched:
                        eff[f] = current_targets[f] * (1.0 + missing_weight / launched_weight)
                    for f in still_missing:
                        eff[f] = 0.0

        return eff

    # Helper: check if any fund transitions from not-launched to launched on or before day_idx
    # and hasn't been transitioned yet
    transitioned_funds: set[str] = set()

    # Inception: buy effective target weights at first-day NAVs
    day0_targets = compute_effective_targets(0)
    units = {}
    for f in fund_ids:
        if day0_targets.get(f, 0.0) > 0 and nav[f][0] is not None and not np.isnan(nav[f][0]) and nav[f][0] > 0:
            units[f] = initial_capital * day0_targets[f] / nav[f][0]
        else:
            units[f] = 0.0
    cash = initial_capital - sum(units[f] * nav[f][0] for f in fund_ids if nav[f][0] is not None and not np.isnan(nav[f][0]) and nav[f][0] > 0)
    lot_start = {f: dates[0] for f in fund_ids}  # for exit-load lock-in tracking

    equity_curve: list[dict] = []
    rebalance_log: list[RebalanceEvent] = []
    total_cost = 0.0

    for i, d in enumerate(dates):
        cash *= 1 + CASH_RATE_DAILY
        values = {f: units[f] * nav[f][i] for f in fund_ids if nav[f][i] is not None and not np.isnan(nav[f][i]) and nav[f][i] > 0}
        total = cash + sum(values.values())

        # Check for fund inception transitions (funds that launched since last rebalance)
        # A fund transitions on the first rebalance date >= its inception date
        newly_launched = {f for f in fund_ids
                          if f not in transitioned_funds
                          and first_nav_idx.get(f, len(dates)) <= i
                          and (d in check_dates or i == 0)}
        if newly_launched and (d in check_dates or i == 0):
            # Transition: recompute targets including the new funds.
            # Iterate in sorted order so the transition log (and therefore the
            # generated report) is byte-identical across runs — `newly_launched`
            # is a set, so its natural order varies with PYTHONHASHSEED.
            for f in sorted(newly_launched):
                transitioned_funds.add(f)
                inception_transitions.append({
                    "fund_id": f,
                    "fund_name": FUNDS[f].name,
                    "inception_date": first_nav_date[f],
                    "transition_date": d,
                    "sleeve": fund_sleeve[f],
                    "target_weight_pct": round(targets[f] * 100.0, 2),
                })
                logger.info(f"[{basket.id}] {d} TRANSITION {f} (inception {first_nav_date[f]}) added to portfolio")

        # ── Rebalance gate: scheduled check date AND sleeve drift breach ──
        if d in check_dates:
            # Compute current effective targets (respecting launched funds)
            current_eff_targets = compute_effective_targets(i)
            
            # Compute effective sleeve mix from effective targets (for drift comparison)
            eff_sleeve_mix = {s: 0.0 for s in basket.sleeve_mix_pct}
            for f, w in current_eff_targets.items():
                if w > 0:
                    eff_sleeve_mix[FUNDS[f].sleeve] += w
            
            weights = {f: values.get(f, 0.0) / total for f in fund_ids} if total > 0 else {f: 0.0 for f in fund_ids}
            sleeve_w = {s: sum(weights[f] for f in fund_ids if FUNDS[f].sleeve == s)
                        for s in basket.sleeve_mix_pct}
            # Drift is measured against EFFECTIVE sleeve mix (respecting pre-inception redistribution),
            # not the static basket.sleeve_mix_pct
            drift = {s: (sleeve_w[s] - eff_sleeve_mix[s]) * 100.0
                     for s in sleeve_w}
            max_drift = max(abs(v) for v in drift.values()) if drift else 0.0

            if max_drift >= band:
                pre = {f: weights.get(f, 0.0) * 100.0 for f in fund_ids}
                turnover_pct = 0.5 * sum(abs(current_eff_targets.get(f, 0.0) - weights.get(f, 0.0)) for f in fund_ids) * 100.0
                traded_value = total * turnover_pct / 100.0
                txn_cost = traded_value * (TRANSACTION_COST_BPS + STATUTORY_BPS) / 1e4
                # exit load on sold lots still inside the lock-in window
                exit_load = 0.0
                for f in fund_ids:
                    sold_value = max(0.0, values.get(f, 0.0) - total * current_eff_targets.get(f, 0.0))
                    el = FUNDS[f].exit_load
                    if sold_value > 0 and el:
                        rate, within = el
                        held_days = (date.fromisoformat(d) - date.fromisoformat(lot_start[f])).days
                        if held_days < within:
                            exit_load += sold_value * rate / 100.0
                cost = txn_cost + exit_load
                total -= cost
                total_cost += cost
                # reset to effective target weights at today's NAVs
                units = {}
                for f in fund_ids:
                    w = current_eff_targets.get(f, 0.0)
                    if w > 0 and nav[f][i] is not None and not np.isnan(nav[f][i]) and nav[f][i] > 0:
                        units[f] = total * w / nav[f][i]
                    else:
                        units[f] = 0.0
                cash = total - sum(units[f] * nav[f][i] for f in fund_ids if nav[f][i] is not None and not np.isnan(nav[f][i]) and nav[f][i] > 0)
                lot_start = {f: d for f in fund_ids}
                values = {f: units[f] * nav[f][i] for f in fund_ids if nav[f][i] is not None and not np.isnan(nav[f][i]) and nav[f][i] > 0}
                total = cash + sum(values.values())
                rebalance_log.append(RebalanceEvent(
                    date=d,
                    trigger=f"{basket.rebalance_cadence}_check+sleeve_drift>={band}pp",
                    pre_weights_pct=pre,
                    post_weights_pct={f: current_eff_targets.get(f, 0.0) * 100.0 for f in fund_ids},
                    turnover_pct=round(turnover_pct, 4),
                    traded_value_inr=round(traded_value, 2),
                    transaction_cost_inr=round(txn_cost, 2),
                    exit_load_inr=round(exit_load, 2),
                    total_cost_inr=round(cost, 2),
                    max_sleeve_drift_pp=round(max_drift, 3),
                ))
                logger.info(f"[{basket.id}] {d} REBALANCE drift={max_drift:.2f}pp "
                            f"turnover={turnover_pct:.2f}% cost=₹{cost:,.0f}")

        equity_curve.append({"date": d, "value": round(total, 2)})

    eq = np.array([e["value"] for e in equity_curve], dtype=np.float64)
    m = _metrics(eq, dates)
    return BacktestResult(
        basket_id=basket.id,
        start=dates[0],
        end=dates[-1],
        initial_capital_inr=initial_capital,
        final_value_inr=float(eq[-1]),
        cagr_pct=m["cagr"] * 100.0,
        total_return_pct=m["total_return"] * 100.0,
        annualized_vol_pct=m["ann_vol"] * 100.0,
        max_drawdown_pct=m["max_dd"] * 100.0,
        sharpe=m["sharpe"],
        sortino=m["sortino"],
        rolling_1y_cagr_pct=None if m["rolling_1y"] is None else m["rolling_1y"] * 100.0,
        rolling_3y_cagr_pct=None if m["rolling_3y"] is None else m["rolling_3y"] * 100.0,
        equity_curve=equity_curve,
        rebalance_log=rebalance_log,
        total_cost_inr=round(total_cost, 2),
        data_start=dates[0],
        methodology_note=methodology_note,
        inception_transitions=inception_transitions,
    )


# ─── Reporting ──────────────────────────────────────────────────────────────

def print_summary(result: BacktestResult) -> None:
    r1 = f"{result.rolling_1y_cagr_pct:.2f}%" if result.rolling_1y_cagr_pct is not None else "n/a (window < 1Y)"
    r3 = f"{result.rolling_3y_cagr_pct:.2f}%" if result.rolling_3y_cagr_pct is not None else "n/a (window < 3Y)"
    print("=" * 72)
    print(f"  SIKKA WEALTH BASKET BACKTEST — {result.basket_id.upper()}")
    print(f"  Period: {result.start} → {result.end}   Capital: ₹{result.initial_capital_inr:,.0f}")
    print("=" * 72)
    print(f"  Final portfolio value : ₹{result.final_value_inr:,.2f}")
    print(f"  Total return          : {result.total_return_pct:.2f}%")
    print(f"  CAGR                  : {result.cagr_pct:.2f}%")
    print(f"  Annualized volatility : {result.annualized_vol_pct:.2f}%")
    print(f"  Max drawdown          : {result.max_drawdown_pct:.2f}%")
    print(f"  Sharpe (rf={RISK_FREE_RATE_ANNUAL*100:.1f}%)    : {result.sharpe:.3f}")
    print(f"  Sortino               : {result.sortino:.3f}")
    print(f"  Rolling 1Y CAGR       : {r1}")
    print(f"  Rolling 3Y CAGR       : {r3}")
    print(f"  Rebalances            : {len(result.rebalance_log)}   "
          f"Total est. cost: ₹{result.total_cost_inr:,.2f}")
    print(f"  Equity curve points   : {len(result.equity_curve)}")
    if result.inception_transitions:
        print("-" * 72)
        print("  Inception transitions (pre-inception redistribution):")
        for t in result.inception_transitions:
            print(f"    {t['transition_date']}  {t['fund_name']} ({t['fund_id']}) "
                  f"[inception: {t['inception_date']}, sleeve: {t['sleeve']}, target: {t['target_weight_pct']:.1f}%]")
    if result.rebalance_log:
        print("-" * 72)
        print(f"  {'date':<12}{'max drift':>10}{'turnover':>10}{'cost (₹)':>12}")
        for e in result.rebalance_log:
            print(f"  {e.date:<12}{e.max_sleeve_drift_pp:>9.2f}pp"
                  f"{e.turnover_pct:>9.2f}%{e.total_cost_inr:>12,.0f}")
    if result.methodology_note:
        print("-" * 72)
        print(f"  Methodology: {result.methodology_note}")
    print("=" * 72)


def main() -> None:
    parser = argparse.ArgumentParser(description="Sikka Wealth basket backtester")
    parser.add_argument("--basket", default="balanced", choices=list(BASKETS))
    parser.add_argument("--start", default="2026-09-01")
    parser.add_argument("--end", default="2026-12-10")
    parser.add_argument("--capital", type=float, default=INITIAL_CAPITAL_INR)
    parser.add_argument("--json-out", default=None, help="optional path to dump full result JSON")
    parser.add_argument("--pre-inception-mode", default="redistribute",
                        choices=["redistribute", "shift_start", "cash"],
                        help="How to handle funds not yet launched at backtest start")
    args = parser.parse_args()

    result = run_backtest(BASKETS[args.basket], args.start, args.end, args.capital,
                          pre_inception_mode=args.pre_inception_mode)
    print_summary(result)

    if args.json_out:
        payload = {
            k: v for k, v in vars(result).items()
            if k != "rebalance_log"
        }
        payload["rebalance_log"] = [vars(e) for e in result.rebalance_log]
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, default=str)
        print(f"Full result written to {args.json_out}")


if __name__ == "__main__":
    main()
