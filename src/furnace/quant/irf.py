"""
Jordà Local Projections / Lagged Shock Impulse Response (`src/furnace/quant/irf.py`).

Estimates cumulative excess sector returns at T+15d, T+30d, T+60d, T+90d
for a `+shock_sigma` shock in a macro variable (`BRENT_CRUDE`, `USD_INR`,
`US_10Y`, `INDIA_10Y`, `GOLD`, `US_VIX`, etc.) using strictly point-in-time
observations where the FULL forward outcome window `t + h <= as_of_date`.

Uses ridge-regularized OLS with exact Bartlett-kernel Newey-West / HAC
standard errors so overlapping forward horizons never understate uncertainty.
"""

from __future__ import annotations

from datetime import date
from typing import Sequence

import numpy as np
import pandas as pd
from pydantic import BaseModel

from src.furnace.pit_store import PointInTimeStore

DEFAULT_HORIZONS: tuple[int, ...] = (15, 30, 60, 90)
Z_90: float = 1.6448536269514722  # two-sided 90% normal critical value


class IRFHorizonPoint(BaseModel):
    horizon_days: int
    point_estimate_pct: float
    ci_low_pct: float
    ci_high_pct: float
    se_pct: float
    t_stat: float
    n_observations: int
    statistical_significance: bool


class IRFResult(BaseModel):
    as_of_date: date
    shock_var: str
    shock_sigma: float
    benchmark: str
    sector_irfs: dict[str, list[IRFHorizonPoint]]
    note: str


def _ridge_newey_west(
    X: np.ndarray,
    y: np.ndarray,
    ridge_alpha: float = 1.0,
    max_lag: int = 10,
) -> tuple[np.ndarray, np.ndarray]:
    """Fit ridge OLS (no penalty on intercept col 0) with Newey-West HAC covariance."""
    n, k = X.shape
    pen = np.eye(k) * ridge_alpha
    pen[0, 0] = 0.0  # do not penalize intercept

    xtx = X.T @ X + pen
    xtx_inv = np.linalg.inv(xtx)
    beta = xtx_inv @ (X.T @ y)
    resid = y - X @ beta

    # Bartlett-kernel HAC meat matrix S
    scores = X * resid[:, None]
    S = scores.T @ scores
    lags = min(max_lag, max(1, n - 2))
    for lag in range(1, lags + 1):
        w = 1.0 - lag / (lags + 1.0)
        gamma = scores[lag:].T @ scores[:-lag]
        S += w * (gamma + gamma.T)

    cov_beta = xtx_inv @ S @ xtx_inv
    se = np.sqrt(np.maximum(np.diag(cov_beta), 1e-16))
    return beta, se


def run_lagged_shock_irf(
    shock_var: str,
    shock_sigma: float = 1.0,
    target_sectors: Sequence[str] | None = None,
    as_of_date: date | None = None,
    store: PointInTimeStore | None = None,
    horizons: Sequence[int] = DEFAULT_HORIZONS,
    benchmark: str = "NIFTY50",
    shock_window_days: int = 21,
) -> IRFResult:
    """Estimate lagged cumulative excess sector returns for a `+shock_sigma` macro shock."""
    if as_of_date is None:
        raise ValueError("as_of_date is required for strict point-in-time IRF estimation.")
    st = store or PointInTimeStore()

    sectors = list(target_sectors) if target_sectors else [
        "NIFTY_BANK",
        "NIFTY_IT",
        "NIFTY_PHARMA",
        "NIFTY_AUTO",
        "NIFTY_FMCG",
        "NIFTY_ENERGY",
        "NIFTY_METAL",
        "NIFTY_INFRA",
    ]

    mac = st.get_macro_series([shock_var], as_of_date=as_of_date).ffill()
    if shock_var.upper().strip() not in mac.columns:
        raise KeyError(f"Shock variable '{shock_var}' not found in macro store.")
    shock_col = shock_var.upper().strip()

    # Use level differences for rate/yield/VIX series, percentage changes for price series
    is_rate_like = any(
        tok in shock_col for tok in ("10Y", "2Y", "RATE", "VIX", "T10Y2Y", "OAS", "CPI", "FUNDS")
    )
    if is_rate_like:
        raw_shock = mac[shock_col].diff(shock_window_days)
    else:
        raw_shock = mac[shock_col].pct_change(shock_window_days)

    std = float(raw_shock.std())
    if not np.isfinite(std) or std <= 1e-12:
        raise ValueError(f"Shock variable '{shock_var}' has zero/invalid variance as of {as_of_date}.")
    z_shock = ((raw_shock - float(raw_shock.mean())) / std).rename("shock_z")

    all_keys = list(dict.fromkeys([benchmark] + sectors))
    daily_rets = st.get_sector_returns(as_of_date=as_of_date, sectors=all_keys)
    if benchmark not in daily_rets.columns:
        raise KeyError(f"Benchmark '{benchmark}' not available in sector returns.")

    # Convert to cumulative price index strictly `<= as_of_date`
    cum_idx = (1.0 + daily_rets.fillna(0.0)).cumprod()
    bench_idx = cum_idx[benchmark]

    cutoff_ts = pd.Timestamp(as_of_date)
    sector_irfs: dict[str, list[IRFHorizonPoint]] = {}

    for sec in sectors:
        if sec not in cum_idx.columns:
            continue
        sec_idx = cum_idx[sec]
        pts: list[IRFHorizonPoint] = []

        # Sample non-overlapping or every 5th trading day for cleaner HAC estimation
        aligned = pd.DataFrame({"shock_z": z_shock, "sec": sec_idx, "bench": bench_idx}).dropna()
        aligned = aligned.loc[aligned.index <= cutoff_ts]

        for h in horizons:
            # Strict PIT: forward return `sec.shift(-h)` is only valid where `t + h <= as_of_date`
            # (guaranteed because `aligned` itself ends at or before `as_of_date` and NaN rows drop).
            fwd_sec = aligned["sec"].shift(-h) / aligned["sec"] - 1.0
            fwd_bench = aligned["bench"].shift(-h) / aligned["bench"] - 1.0
            excess_y = (fwd_sec - fwd_bench) * 100.0  # in %

            # Include lag-1 control of shock_z to absorb autocorrelation
            df_reg = pd.DataFrame(
                {
                    "y": excess_y,
                    "shock_z": aligned["shock_z"],
                    "shock_z_lag1": aligned["shock_z"].shift(1),
                }
            ).dropna()

            # Subsample every 5 trading days to reduce extreme serial overlap
            df_reg = df_reg.iloc[::5]
            n_obs = len(df_reg)
            if n_obs < 30:
                pts.append(
                    IRFHorizonPoint(
                        horizon_days=int(h),
                        point_estimate_pct=0.0,
                        ci_low_pct=0.0,
                        ci_high_pct=0.0,
                        se_pct=0.0,
                        t_stat=0.0,
                        n_observations=n_obs,
                        statistical_significance=False,
                    )
                )
                continue

            X = np.column_stack(
                [
                    np.ones(n_obs),
                    df_reg["shock_z"].values,
                    df_reg["shock_z_lag1"].values,
                ]
            )
            y = df_reg["y"].values
            max_lag = max(2, min(12, h // 5))
            beta, se = _ridge_newey_west(X, y, ridge_alpha=1.0, max_lag=max_lag)

            b1 = float(beta[1]) * shock_sigma
            se1 = float(se[1]) * abs(shock_sigma)
            t_stat = b1 / se1 if se1 > 1e-12 else 0.0
            ci_low = b1 - Z_90 * se1
            ci_high = b1 + Z_90 * se1

            pts.append(
                IRFHorizonPoint(
                    horizon_days=int(h),
                    point_estimate_pct=round(b1, 3),
                    ci_low_pct=round(ci_low, 3),
                    ci_high_pct=round(ci_high, 3),
                    se_pct=round(se1, 3),
                    t_stat=round(t_stat, 3),
                    n_observations=n_obs,
                    statistical_significance=bool(abs(t_stat) >= Z_90),
                )
            )
        sector_irfs[sec] = pts

    return IRFResult(
        as_of_date=as_of_date,
        shock_var=shock_col,
        shock_sigma=float(shock_sigma),
        benchmark=benchmark,
        sector_irfs=sector_irfs,
        note=(
            "Jorda Local Projections (ridge alpha=1.0, Bartlett Newey-West HAC 90% CIs). "
            "Every training window ends strictly at or before as_of_date."
        ),
    )
