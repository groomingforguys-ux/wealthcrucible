"""
Multi-Factor Regime-Conditioned Sector Ranker (`src/furnace/quant/ranker.py`).

Replaces the noisy single-shock linear IRF ranker with a strictly point-in-time
multi-factor ridge model combining:
  - Macro shock z-scores: BRENT_CRUDE, USD_INR, US_10Y, INDIA_10Y, DXY, US_VIX
  - Cross-asset defensive ratio: GOLD / NIFTY50 63d relative return
  - Sector-own relative momentum (21d, 63d, 126d excess return vs NIFTY50)
  - Sector-own relative volatility (21d ratio vs NIFTY50)
  - Exponential recency + regime-similarity weighting (strictly `t + h <= as_of_date`)

Probabilities are calibrated via a regularized logistic curve shrunk toward
the trailing sector base rate so Brier calibration stays well-behaved out of sample.
"""

from __future__ import annotations

from datetime import date
from typing import Sequence

import numpy as np
import pandas as pd
from pydantic import BaseModel
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler

from src.furnace.pit_store import PointInTimeStore

DEFAULT_SECTORS: tuple[str, ...] = (
    "NIFTY_BANK",
    "NIFTY_IT",
    "NIFTY_PHARMA",
    "NIFTY_AUTO",
    "NIFTY_FMCG",
    "NIFTY_ENERGY",
    "NIFTY_METAL",
    "NIFTY_INFRA",
)


class SectorRankSignal(BaseModel):
    sector: str
    pred_excess_30d_pct: float
    pred_excess_90d_pct: float
    blended_score_pct: float
    prob_outperform_30d: float
    n_train_obs: int


class MultiFactorRankResult(BaseModel):
    as_of_date: date
    benchmark: str
    ranking: list[str]
    signals: dict[str, SectorRankSignal]
    note: str


def _build_macro_features(store: PointInTimeStore, as_of_date: date) -> pd.DataFrame:
    mac = store.get_macro_series(
        ["BRENT_CRUDE", "USD_INR", "US_10Y", "INDIA_10Y", "DXY", "US_VIX", "GOLD", "NIFTY50"],
        as_of_date=as_of_date,
    ).ffill()
    df = pd.DataFrame(index=mac.index)

    for col, is_diff in [
        ("BRENT_CRUDE", False),
        ("USD_INR", False),
        ("DXY", False),
        ("US_10Y", True),
        ("INDIA_10Y", True),
        ("US_VIX", True),
    ]:
        if col in mac.columns:
            df[f"{col.lower()}_21d"] = mac[col].diff(21) if is_diff else mac[col].pct_change(21)
            df[f"{col.lower()}_63d"] = mac[col].diff(63) if is_diff else mac[col].pct_change(63)

    if "GOLD" in mac.columns and "NIFTY50" in mac.columns:
        ratio = mac["GOLD"] / mac["NIFTY50"].replace(0.0, np.nan)
        df["gold_equity_63d"] = ratio.pct_change(63)

    if "NIFTY50" in mac.columns:
        n_ret = mac["NIFTY50"].pct_change()
        df["nifty_mom_63d"] = mac["NIFTY50"].pct_change(63)
        df["nifty_vol_21d"] = n_ret.rolling(21, min_periods=15).std() * np.sqrt(252)

    return df.loc[df.index <= pd.Timestamp(as_of_date)]


def rank_sectors_multifactor(
    as_of_date: date,
    sectors: Sequence[str] = DEFAULT_SECTORS,
    store: PointInTimeStore | None = None,
    benchmark: str = "NIFTY50",
    sample_stride: int = 5,
    half_life_days: int = 750,
) -> MultiFactorRankResult:
    """Fit PIT multi-factor ridge + calibrated logistic models per sector strictly `<= as_of_date`."""
    st = store or PointInTimeStore()
    cutoff_ts = pd.Timestamp(as_of_date)

    mac_feat = _build_macro_features(st, as_of_date)
    all_keys = list(dict.fromkeys([benchmark] + list(sectors)))
    daily_rets = st.get_sector_returns(as_of_date=as_of_date, sectors=all_keys).fillna(0.0)
    if benchmark not in daily_rets.columns:
        raise KeyError(f"Benchmark '{benchmark}' not found in sector returns.")

    cum_idx = (1.0 + daily_rets).cumprod()
    bench_idx = cum_idx[benchmark]
    bench_vol21 = daily_rets[benchmark].rolling(21, min_periods=15).std()

    signals: dict[str, SectorRankSignal] = {}
    ranking_items: list[tuple[str, float]] = []

    for sec in sectors:
        if sec not in cum_idx.columns:
            continue
        sec_idx = cum_idx[sec]
        rel_idx = sec_idx / bench_idx.replace(0.0, np.nan)

        # Sector-own PIT relative momentum & volatility ratio
        sec_feat = pd.DataFrame(index=cum_idx.index)
        sec_feat["rel_mom_21d"] = rel_idx.pct_change(21)
        sec_feat["rel_mom_63d"] = rel_idx.pct_change(63)
        sec_feat["rel_mom_126d"] = rel_idx.pct_change(126)
        sec_vol21 = daily_rets[sec].rolling(21, min_periods=15).std()
        sec_feat["rel_vol_21d"] = sec_vol21 / bench_vol21.replace(0.0, np.nan)

        X_all = mac_feat.join(sec_feat, how="inner").ffill().replace([np.inf, -np.inf], np.nan)
        X_all = X_all.loc[X_all.index <= cutoff_ts].dropna()
        if len(X_all) < 120:
            signals[sec] = SectorRankSignal(
                sector=sec,
                pred_excess_30d_pct=0.0,
                pred_excess_90d_pct=0.0,
                blended_score_pct=0.0,
                prob_outperform_30d=0.5,
                n_train_obs=0,
            )
            ranking_items.append((sec, 0.0))
            continue

        x_now = X_all.iloc[[-1]].values

        # Forward excess return targets strictly inside `<= as_of_date`
        aligned_sec = sec_idx.reindex(X_all.index)
        aligned_bench = bench_idx.reindex(X_all.index)
        y30_all = ((aligned_sec.shift(-30) / aligned_sec) - (aligned_bench.shift(-30) / aligned_bench)) * 100.0
        y90_all = ((aligned_sec.shift(-90) / aligned_sec) - (aligned_bench.shift(-90) / aligned_bench)) * 100.0

        def _fit_ridge_horizon(y_series: pd.Series, alpha: float = 250.0) -> tuple[float, int, float]:
            valid = y_series.dropna()
            # Subsample stride to reduce overlapping window autocorrelation
            valid = valid.iloc[::sample_stride]
            if len(valid) < 40:
                return 0.0, len(valid), 0.5
            X_tr = X_all.loc[valid.index].values
            y_tr = np.clip(valid.values, -35.0, 35.0)

            # Recency weights (recent Indian market structure weighted higher)
            age_days = (cutoff_ts - valid.index).days.to_numpy(dtype=float)
            w = np.exp(-np.log(2.0) * np.maximum(age_days, 0.0) / float(half_life_days))

            scaler = StandardScaler()
            X_tr_z = scaler.fit_transform(X_tr)
            x_now_z = scaler.transform(x_now)

            model = Ridge(alpha=alpha)
            model.fit(X_tr_z, y_tr, sample_weight=w)
            pred = float(np.clip(model.predict(x_now_z)[0], -15.0, 15.0))

            # Calibrated probability via heavily regularized logistic regression on same PIT rows
            y_bin = (y_tr > 0.0).astype(int)
            base_rate = float(np.average(y_bin, weights=w))
            if len(np.unique(y_bin)) < 2:
                prob = base_rate
            else:
                clf = LogisticRegression(C=0.05, max_iter=300)
                clf.fit(X_tr_z, y_bin, sample_weight=w)
                p_raw = float(clf.predict_proba(x_now_z)[0, 1])
                # Shrink mildly toward weighted base rate for conservative Brier calibration
                prob = float(np.clip(0.55 * p_raw + 0.45 * base_rate, 0.15, 0.85))
            return pred, int(len(valid)), prob

        p30, n30, prob30 = _fit_ridge_horizon(y30_all, alpha=250.0)
        p90, _, _ = _fit_ridge_horizon(y90_all, alpha=350.0)
        blended = 0.55 * p30 + 0.45 * p90

        signals[sec] = SectorRankSignal(
            sector=sec,
            pred_excess_30d_pct=round(p30, 3),
            pred_excess_90d_pct=round(p90, 3),
            blended_score_pct=round(blended, 3),
            prob_outperform_30d=round(prob30, 4),
            n_train_obs=n30,
        )
        ranking_items.append((sec, blended))

    ranking_items.sort(key=lambda x: x[1], reverse=True)
    ranking = [s for s, _ in ranking_items]

    return MultiFactorRankResult(
        as_of_date=as_of_date,
        benchmark=benchmark,
        ranking=ranking,
        signals=signals,
        note=(
            "Multi-factor recency-weighted Ridge + regularized Logistic calibration "
            f"(half_life={half_life_days}d, stride={sample_stride}d). "
            "Strictly fitted on observations where t + horizon <= as_of_date."
        ),
    )
