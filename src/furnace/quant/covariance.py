"""
Regime-Conditional Ledoit-Wolf Covariance & Correlation Shift (`src/furnace/quant/covariance.py`).

Computes shrunk covariance across full trailing history vs conditioned on the
active (or requested) macro regime strictly `date <= as_of_date`.
"""

from __future__ import annotations

from datetime import date
from typing import Sequence

import numpy as np
import pandas as pd
from pydantic import BaseModel
from sklearn.covariance import LedoitWolf

from src.furnace.pit_store import PointInTimeStore
from src.furnace.quant.regime import (
    RegimeLabel,
    _build_feature_matrix,
    _classify_series_history,
    detect_macro_regime,
)


class RegimeCovarianceResult(BaseModel):
    as_of_date: date
    regime_used: RegimeLabel
    tickers: list[str]
    n_normal_obs: int
    n_stress_obs: int
    shrinkage_normal: float
    shrinkage_stress: float
    normal_corr: dict[str, dict[str, float]]
    stress_corr: dict[str, dict[str, float]]
    delta_corr: dict[str, dict[str, float]]
    tail_beta_shift: dict[str, float]
    covariance_normal_annualized: list[list[float]]
    covariance_stress_annualized: list[list[float]]
    warning: str | None = None


def _cov_to_corr_dict(cov: np.ndarray, tickers: list[str]) -> dict[str, dict[str, float]]:
    std = np.sqrt(np.maximum(np.diag(cov), 1e-12))
    corr = cov / np.outer(std, std)
    corr = np.clip(corr, -1.0, 1.0)
    np.fill_diagonal(corr, 1.0)
    return {
        t1: {t2: round(float(corr[i, j]), 4) for j, t2 in enumerate(tickers)}
        for i, t1 in enumerate(tickers)
    }


def _compute_betas(rets: pd.DataFrame, bench_col: str) -> dict[str, float]:
    if bench_col not in rets.columns or len(rets) < 10:
        return {c: 1.0 for c in rets.columns}
    b_var = float(rets[bench_col].var())
    if b_var <= 1e-12:
        return {c: 0.0 for c in rets.columns}
    return {
        c: round(float(rets[c].cov(rets[bench_col]) / b_var), 4)
        for c in rets.columns
    }


def compute_regime_covariance(
    tickers: Sequence[str],
    as_of_date: date,
    regime: RegimeLabel | None = None,
    store: PointInTimeStore | None = None,
    lookback_days: int = 1800,
) -> RegimeCovarianceResult:
    """Compute Ledoit-Wolf shrunk normal vs stress-regime correlation and tail-beta shift."""
    st = store or PointInTimeStore()
    active_regime = regime or detect_macro_regime(as_of_date, store=st).regime_label

    start_date = date.fromordinal(max(1, as_of_date.toordinal() - lookback_days))
    prices = st.get_multi_market_prices(tickers, as_of_date=as_of_date, start_date=start_date)
    if prices.empty or len(prices.columns) < 2:
        raise ValueError(f"Need >=2 valid tickers with price history as of {as_of_date}.")

    # Add Nifty 50 internally as beta benchmark if not already present
    bench_prices = st.get_multi_market_prices(["NIFTY50"], as_of_date=as_of_date, start_date=start_date)
    merged = prices.join(bench_prices, rsuffix="_BENCH").ffill(limit=5)
    rets = merged.pct_change().dropna(how="any")
    valid_tickers = list(prices.columns)
    bench_col = "NIFTY50" if "NIFTY50" in rets.columns else "NIFTY50_BENCH"

    if len(rets) < 30:
        raise ValueError(
            f"Insufficient aligned return observations ({len(rets)}) as of {as_of_date}."
        )

    # Normal (full trailing) Ledoit-Wolf covariance
    lw_norm = LedoitWolf().fit(rets[valid_tickers].values)
    cov_norm = lw_norm.covariance_
    norm_corr = _cov_to_corr_dict(cov_norm, valid_tickers)
    beta_norm = _compute_betas(rets[valid_tickers + ([bench_col] if bench_col not in valid_tickers else [])], bench_col)

    # Condition on active regime strictly `<= as_of_date`
    feat_df = _build_feature_matrix(st, as_of_date)
    regime_series = _classify_series_history(feat_df)
    aligned_regimes = regime_series.reindex(rets.index, method="ffill")
    stress_mask = aligned_regimes == active_regime
    stress_rets = rets.loc[stress_mask, valid_tickers]

    warning: str | None = None
    if len(stress_rets) < 25:
        # Fallback to top-25% Nifty volatility tail days strictly `<= as_of_date`
        if bench_col in rets.columns:
            vol_proxy = rets[bench_col].abs()
            thresh = float(vol_proxy.quantile(0.75))
            stress_rets = rets.loc[vol_proxy >= thresh, valid_tickers]
            warning = (
                f"Fewer than 25 days matched regime '{active_regime}' in trailing window; "
                f"used top-quartile volatility tail days ({len(stress_rets)} obs)."
            )
        else:
            stress_rets = rets[valid_tickers].tail(max(25, len(rets) // 3))
            warning = f"Insufficient regime-matched observations; fell back to recent {len(stress_rets)} days."

    lw_stress = LedoitWolf().fit(stress_rets.values)
    cov_stress = lw_stress.covariance_
    stress_corr = _cov_to_corr_dict(cov_stress, valid_tickers)

    stress_with_bench = rets.loc[
        stress_rets.index,
        valid_tickers + ([bench_col] if bench_col not in valid_tickers else []),
    ]
    beta_stress = _compute_betas(stress_with_bench, bench_col)

    delta_corr = {
        t1: {
            t2: round(stress_corr[t1][t2] - norm_corr[t1][t2], 4)
            for t2 in valid_tickers
        }
        for t1 in valid_tickers
    }
    tail_beta_shift = {
        t: round(beta_stress.get(t, 0.0) - beta_norm.get(t, 0.0), 4)
        for t in valid_tickers
    }

    return RegimeCovarianceResult(
        as_of_date=as_of_date,
        regime_used=active_regime,
        tickers=valid_tickers,
        n_normal_obs=int(len(rets)),
        n_stress_obs=int(len(stress_rets)),
        shrinkage_normal=round(float(lw_norm.shrinkage_), 4),
        shrinkage_stress=round(float(lw_stress.shrinkage_), 4),
        normal_corr=norm_corr,
        stress_corr=stress_corr,
        delta_corr=delta_corr,
        tail_beta_shift=tail_beta_shift,
        covariance_normal_annualized=(cov_norm * 252.0).round(6).tolist(),
        covariance_stress_annualized=(cov_stress * 252.0).round(6).tolist(),
        warning=warning,
    )
