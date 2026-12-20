"""
FurnaceBench-India-200 Episode Generator (`src/furnace/benchmark/episodes.py`).

Evaluation-only module containing `get_forward_realized_returns` — strictly
isolated from agent tools so Layer 1/2 code can NEVER access future bars.

Splits:
  - 140 Dev/Train Episodes: 2015-01-01 -> 2023-12-31
  -  60 Blind Holdout Episodes: 2024-01-01 -> 2026-07-01 (ensuring full T+90d outcomes)
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Sequence

import numpy as np
import pandas as pd
from pydantic import BaseModel

from src.furnace.pit_store import PointInTimeStore

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_BENCH_DIR = REPO_ROOT / "data" / "furnace_bench"

BENCH_SECTORS: tuple[str, ...] = (
    "NIFTY_BANK",
    "NIFTY_IT",
    "NIFTY_PHARMA",
    "NIFTY_AUTO",
    "NIFTY_FMCG",
    "NIFTY_ENERGY",
    "NIFTY_METAL",
    "NIFTY_INFRA",
)


class BenchEpisode(BaseModel):
    episode_id: str
    split: str  # "dev" | "holdout"
    as_of_date: date
    trigger_event_summary: str
    primary_shock_var: str
    primary_shock_sigma: float
    sample_portfolio: list[dict]
    # Isolated ground truth — NEVER passed to agents during inference
    realized_excess_30d: dict[str, float]
    realized_excess_90d: dict[str, float]


def get_forward_realized_returns(
    store: PointInTimeStore,
    as_of_date: date,
    horizons: Sequence[int] = (15, 30, 60, 90),
    sectors: Sequence[str] = BENCH_SECTORS,
    benchmark: str = "NIFTY50",
) -> dict[int, dict[str, float]]:
    """EVALUATION ONLY: compute realized cumulative excess returns over `benchmark` after `as_of_date`."""
    all_keys = list(dict.fromkeys([benchmark] + list(sectors)))
    max_h = max(horizons)
    # Read full history internally inside benchmark module only
    future_cutoff = date.fromordinal(as_of_date.toordinal() + max_h * 2 + 30)
    daily = store.get_sector_returns(as_of_date=future_cutoff, sectors=all_keys)
    if benchmark not in daily.columns or daily.empty:
        return {int(h): {} for h in horizons}

    cum = (1.0 + daily.fillna(0.0)).cumprod()
    base_ts = pd.Timestamp(as_of_date)
    pos_arr = cum.index.searchsorted(base_ts, side="right") - 1
    if pos_arr < 0:
        return {int(h): {} for h in horizons}

    out: dict[int, dict[str, float]] = {}
    for h in horizons:
        target_pos = pos_arr + int(h)
        if target_pos >= len(cum):
            out[int(h)] = {}
            continue
        b_ret = float(cum[benchmark].iloc[target_pos] / cum[benchmark].iloc[pos_arr] - 1.0)
        sec_map: dict[str, float] = {}
        for s in sectors:
            if s in cum.columns:
                s_ret = float(cum[s].iloc[target_pos] / cum[s].iloc[pos_arr] - 1.0)
                if np.isfinite(s_ret) and np.isfinite(b_ret):
                    sec_map[s] = round((s_ret - b_ret) * 100.0, 4)
        out[int(h)] = sec_map
    return out


def get_forward_downside_drawdowns(
    store: PointInTimeStore,
    as_of_date: date,
    horizon: int = 30,
    sectors: Sequence[str] = BENCH_SECTORS,
) -> dict[str, float]:
    """EVALUATION ONLY: realized max drawdown (%) over the next `horizon` trading days."""
    future_cutoff = date.fromordinal(as_of_date.toordinal() + horizon * 2 + 30)
    daily = store.get_sector_returns(as_of_date=future_cutoff, sectors=list(sectors))
    if daily.empty:
        return {}
    cum = (1.0 + daily.fillna(0.0)).cumprod()
    base_ts = pd.Timestamp(as_of_date)
    pos_arr = cum.index.searchsorted(base_ts, side="right") - 1
    if pos_arr < 0 or pos_arr + horizon >= len(cum):
        return {}

    window = cum.iloc[pos_arr : pos_arr + horizon + 1]
    out: dict[str, float] = {}
    for s in sectors:
        if s not in window.columns:
            continue
        path = window[s].values
        peaks = np.maximum.accumulate(path)
        dd = (path / np.maximum(peaks, 1e-12) - 1.0) * 100.0
        out[s] = round(float(np.min(dd)), 4)
    return out


def _sample_portfolio() -> list[dict]:
    return [
        {"isin": "INE040A01034", "symbol": "HDFCBANK", "name": "HDFC Bank", "asset_class": "EQUITY", "sector": "BANK", "current_value": 400000.0},
        {"isin": "INE467B01029", "symbol": "TCS", "name": "TCS", "asset_class": "EQUITY", "sector": "IT", "current_value": 300000.0},
        {"isin": "INE021A01026", "symbol": "ASIANPAINT", "name": "Asian Paints", "asset_class": "EQUITY", "sector": "PAINTS", "current_value": 250000.0},
        {"isin": "INE585B01010", "symbol": "MARUTI", "name": "Maruti Suzuki", "asset_class": "EQUITY", "sector": "AUTO", "current_value": 250000.0},
        {"isin": "INF204KB17I5", "symbol": "GOLDBEES", "name": "Nippon Gold ETF", "asset_class": "GOLD", "sector": "GOLD", "current_value": 200000.0},
    ]


def _select_episode_dates(
    mac_df: pd.DataFrame,
    start_date: date,
    end_date: date,
    target_count: int,
    min_gap_days: int = 10,
) -> list[tuple[date, str, float, str]]:
    """Select real high-signal macro shock dates + evenly spaced control dates."""
    s_ts = pd.Timestamp(start_date)
    e_ts = pd.Timestamp(end_date)
    win = mac_df.loc[(mac_df.index >= s_ts) & (mac_df.index <= e_ts)].copy()
    if win.empty:
        return []

    shock_z = pd.DataFrame(index=win.index)
    for col, is_diff in [("BRENT_CRUDE", False), ("USD_INR", False), ("US_10Y", True), ("US_VIX", True)]:
        if col in win.columns:
            chg = win[col].diff(21) if is_diff else win[col].pct_change(21)
            sd = float(chg.std())
            if np.isfinite(sd) and sd > 1e-9:
                shock_z[col] = (chg - float(chg.mean())) / sd

    shock_z = shock_z.dropna(how="all")
    if shock_z.empty:
        return []

    abs_max = shock_z.abs().max(axis=1).fillna(0.0)
    dom_col = shock_z.abs().idxmax(axis=1)

    chosen: list[tuple[date, str, float, str]] = []
    chosen_dates: list[pd.Timestamp] = []

    # 1) Top shock days (70% of budget)
    shock_budget = int(target_count * 0.7)
    for ts in abs_max.sort_values(ascending=False).index:
        if len(chosen) >= shock_budget:
            break
        if any(abs((ts - prev).days) < min_gap_days for prev in chosen_dates):
            continue
        col = str(dom_col.loc[ts])
        sig = float(shock_z.loc[ts, col])
        chosen_dates.append(ts)
        chosen.append(
            (
                ts.date(),
                col,
                round(sig, 2),
                f"Trailing 21d move in {col} reached {sig:+.2f} sigma as of {ts.date().isoformat()}.",
            )
        )

    # 2) Evenly spaced control dates (remaining 30%)
    all_idx = list(shock_z.index)
    step = max(1, len(all_idx) // max(1, target_count))
    for ts in all_idx[::step]:
        if len(chosen) >= target_count:
            break
        if any(abs((ts - prev).days) < max(5, min_gap_days // 2) for prev in chosen_dates):
            continue
        col = str(dom_col.loc[ts]) if pd.notna(dom_col.loc[ts]) else "BRENT_CRUDE"
        sig = float(shock_z.loc[ts, col]) if col in shock_z.columns and pd.notna(shock_z.loc[ts, col]) else 0.0
        chosen_dates.append(ts)
        chosen.append(
            (
                ts.date(),
                col,
                round(sig, 2),
                f"Control regime snapshot as of {ts.date().isoformat()} (dominant move: {col} {sig:+.2f} sigma).",
            )
        )

    # 3) Backfill if strict gap left us slightly short
    if len(chosen) < target_count:
        for ts in all_idx:
            if len(chosen) >= target_count:
                break
            if ts in chosen_dates:
                continue
            col = str(dom_col.loc[ts]) if pd.notna(dom_col.loc[ts]) else "BRENT_CRUDE"
            sig = float(shock_z.loc[ts, col]) if col in shock_z.columns and pd.notna(shock_z.loc[ts, col]) else 0.0
            chosen_dates.append(ts)
            chosen.append(
                (
                    ts.date(),
                    col,
                    round(sig, 2),
                    f"Macro snapshot as of {ts.date().isoformat()} ({col} {sig:+.2f} sigma).",
                )
            )

    chosen.sort(key=lambda x: x[0])
    return chosen


def generate_benchmark_episodes(
    store: PointInTimeStore | None = None,
    dev_count: int = 140,
    holdout_count: int = 60,
) -> tuple[list[BenchEpisode], list[BenchEpisode]]:
    """Build deterministic non-overlapping Dev (140) and Holdout (60) episodes."""
    st = store or PointInTimeStore()
    mac = st.get_macro_series(
        ["BRENT_CRUDE", "USD_INR", "US_10Y", "US_VIX"],
        as_of_date=date(2026, 12, 1),
    ).ffill()

    dev_raw = _select_episode_dates(mac, date(2015, 1, 1), date(2023, 12, 31), dev_count, min_gap_days=14)
    hold_raw = _select_episode_dates(mac, date(2024, 1, 1), date(2026, 7, 1), holdout_count, min_gap_days=7)

    portfolio = _sample_portfolio()

    def _materialize(raw_list, split_name: str) -> list[BenchEpisode]:
        eps: list[BenchEpisode] = []
        for idx, (dt, shock_var, sigma, summary) in enumerate(raw_list, start=1):
            fwd = get_forward_realized_returns(st, dt, horizons=(30, 90))
            if not fwd.get(30) or not fwd.get(90):
                continue
            eps.append(
                BenchEpisode(
                    episode_id=f"{split_name.upper()}-{idx:03d}-{dt.isoformat()}",
                    split=split_name,
                    as_of_date=dt,
                    trigger_event_summary=summary,
                    primary_shock_var=shock_var,
                    primary_shock_sigma=sigma,
                    sample_portfolio=portfolio,
                    realized_excess_30d=fwd[30],
                    realized_excess_90d=fwd[90],
                )
            )
        return eps

    return _materialize(dev_raw, "dev"), _materialize(hold_raw, "holdout")


def save_episodes_jsonl(
    dev_episodes: Sequence[BenchEpisode],
    holdout_episodes: Sequence[BenchEpisode],
    out_dir: Path | str | None = None,
) -> tuple[Path, Path]:
    dest = Path(out_dir) if out_dir is not None else DEFAULT_BENCH_DIR
    dest.mkdir(parents=True, exist_ok=True)
    dev_path = dest / "dev_2015_2023.jsonl"
    hold_path = dest / "holdout_2024_2026.jsonl"

    with dev_path.open("w", encoding="utf-8") as fh:
        for ep in dev_episodes:
            fh.write(ep.model_dump_json() + "\n")
    with hold_path.open("w", encoding="utf-8") as fh:
        for ep in holdout_episodes:
            fh.write(ep.model_dump_json() + "\n")
    return dev_path, hold_path
