"""
HAR-RV Downside Volatility Forecaster & Calibrated 30d Drawdown Breach Model
(`src/furnace/quant/volatility.py`).

Strictly point-in-time (`date <= as_of_date`):
  - Computes trailing 5d, 21d, 63d realized downside semi-volatility, EWMA vol,
    trailing 63d max drawdown, and stress-regime conditional beta.
  - Fits a Ridge-regularized HAR-RV model strictly where `t + 30 <= as_of_date`
    to forecast each sector's T+30d downside volatility and rank sectors
    explicitly from **#1 Most Vulnerable -> #N Most Resilient**.
  - Fits a heavily regularized Logistic probability model for the event
    `30d_max_drawdown <= -4.0%`, shrunk conservatively toward the trailing
    empirical base rate and bounded to `[0.05, 0.90]`.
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


class SectorDownsideForecast(BaseModel):
    sector: str
    downside_vol_5d_pct: float
    downside_vol_21d_pct: float
    downside_vol_63d_pct: float
    ewma_vol_pct: float
    trailing_dd_63d_pct: float
    stress_beta: float
    har_forecast_downside_vol_30d_pct: float
    empirical_base_rate_breach_30d: float
    calibrated_p_breach_30d: float
    n_train_obs: int


class DownsideRiskForecastResult(BaseModel):
    as_of_date: date
    breach_threshold_pct: float
    # Explicitly ordered: index 0 = #1 MOST VULNERABLE (highest forecast downside risk)
    vulnerability_ranking: list[str]
    forecasts: dict[str, SectorDownsideForecast]
    empirical_base_rates: dict[str, float]
    calibrated_p_breach_30d: dict[str, float]
    note: str


def _downside_semivol(rets: pd.Series, window: int) -> pd.Series:
    neg = np.minimum(rets.values, 0.0)
    neg_s = pd.Series(neg ** 2, index=rets.index)
    return np.sqrt(neg_s.rolling(window, min_periods=max(3, window // 2)).mean()) * np.sqrt(252.0) * 100.0


def _rolling_max_dd(cum_idx: pd.Series, window: int) -> pd.Series:
    peak = cum_idx.rolling(window, min_periods=5).max()
    return (cum_idx / peak.replace(0.0, np.nan) - 1.0) * 100.0


def _forward_max_dd_pct(cum_idx: pd.Series, horizon: int = 30) -> pd.Series:
    """Strictly vectorized forward max drawdown (%) over `(t, t + horizon]`."""
    vals = cum_idx.to_numpy(dtype=float)
    n = len(vals)
    out = np.full(n, np.nan, dtype=float)
    for i in range(0, n - horizon):
        win = vals[i : i + horizon + 1]
        if not np.all(np.isfinite(win)) or win[0] <= 0:
            continue
        peaks = np.maximum.accumulate(win)
        dd = (win / np.maximum(peaks, 1e-12) - 1.0) * 100.0
        out[i] = float(np.min(dd))
    return pd.Series(out, index=cum_idx.index)


def _forward_downside_vol_pct(rets: pd.Series, horizon: int = 30) -> pd.Series:
    neg2 = np.minimum(rets.to_numpy(dtype=float), 0.0) ** 2
    n = len(neg2)
    out = np.full(n, np.nan, dtype=float)
    for i in range(0, n - horizon):
        win = neg2[i + 1 : i + horizon + 1]
        if np.all(np.isfinite(win)):
            out[i] = float(np.sqrt(np.mean(win)) * np.sqrt(252.0) * 100.0)
    return pd.Series(out, index=rets.index)


def forecast_sector_downside_risk(
    as_of_date: date,
    sectors: Sequence[str] = DEFAULT_SECTORS,
    store: PointInTimeStore | None = None,
    benchmark: str = "NIFTY50",
    horizon: int = 30,
    breach_threshold_pct: float = -4.0,
) -> DownsideRiskForecastResult:
    """Forecast sector T+30d downside volatility (HAR-RV) & drawdown breach probability (PIT)."""
    st = store or PointInTimeStore()
    cutoff_ts = pd.Timestamp(as_of_date)

    all_keys = list(dict.fromkeys([benchmark] + list(sectors)))
    daily = st.get_sector_returns(as_of_date=as_of_date, sectors=all_keys).fillna(0.0)
    daily = daily.loc[daily.index <= cutoff_ts]
    cum = (1.0 + daily).cumprod()

    mac = st.get_macro_series(["USD_INR", "BRENT_CRUDE"], as_of_date=as_of_date).ffill()
    mac = mac.loc[mac.index <= cutoff_ts]
    fx_z = pd.Series(0.0, index=daily.index)
    br_z = pd.Series(0.0, index=daily.index)
    if "USD_INR" in mac.columns:
        fx_chg = mac["USD_INR"].pct_change(21).reindex(daily.index, method="ffill").fillna(0.0)
        sd = float(fx_chg.std())
        fx_z = (fx_chg - float(fx_chg.mean())) / (sd if sd > 1e-9 else 1.0)
    if "BRENT_CRUDE" in mac.columns:
        br_chg = mac["BRENT_CRUDE"].pct_change(21).reindex(daily.index, method="ffill").fillna(0.0)
        sd = float(br_chg.std())
        br_z = (br_chg - float(br_chg.mean())) / (sd if sd > 1e-9 else 1.0)

    bench_ret = daily[benchmark] if benchmark in daily.columns else pd.Series(0.0, index=daily.index)
    stress_days = bench_ret <= bench_ret.quantile(0.20)
    b_var_stress = float(bench_ret.loc[stress_days].var()) if stress_days.sum() >= 10 else float(bench_ret.var())

    forecasts: dict[str, SectorDownsideForecast] = {}
    emp_rates: dict[str, float] = {}
    cal_probs: dict[str, float] = {}

    for sec in sectors:
        if sec not in daily.columns:
            continue
        r = daily[sec]
        c = cum[sec]

        dv5 = _downside_semivol(r, 5)
        dv21 = _downside_semivol(r, 21)
        dv63 = _downside_semivol(r, 63)
        ewma = r.ewm(span=21, min_periods=10).std() * np.sqrt(252.0) * 100.0
        dd63 = _rolling_max_dd(c, 63)
        dd21 = _rolling_max_dd(c, 21)

        if b_var_stress > 1e-12 and stress_days.sum() >= 10:
            s_beta = float(r.loc[stress_days].cov(bench_ret.loc[stress_days]) / b_var_stress)
        else:
            s_beta = 1.0

        feats = pd.DataFrame(
            {
                "dv5": dv5,
                "dv21": dv21,
                "dv63": dv63,
                "ewma": ewma,
                "dd21": dd21,
                "dd63": dd63,
                "fx_z": fx_z,
                "br_z": br_z,
            }
        ).replace([np.inf, -np.inf], np.nan).dropna()

        if len(feats) < 120:
            continue

        x_now_har = feats[["dv5", "dv21", "dv63", "ewma"]].iloc[[-1]].values
        x_now_clf = feats[["dv5", "dv21", "dv63", "dd21", "fx_z", "br_z"]].iloc[[-1]].values

        # Strict PIT targets: `t + horizon <= as_of_date` guaranteed because `daily` ends <= as_of_date
        y_dv = _forward_downside_vol_pct(r, horizon=horizon).reindex(feats.index)
        y_dd = _forward_max_dd_pct(c, horizon=horizon).reindex(feats.index)
        valid_mask = y_dv.notna() & y_dd.notna()

        # Subsample every 5 trading days to reduce overlapping window autocorrelation
        valid_idx = feats.index[valid_mask][::5]
        if len(valid_idx) < 40:
            continue

        # 1. HAR-RV Ridge regression for T+30d downside volatility
        X_har = feats.loc[valid_idx, ["dv5", "dv21", "dv63", "ewma"]].values
        y_har = np.clip(y_dv.loc[valid_idx].values, 1.0, 90.0)
        sc_har = StandardScaler()
        har_model = Ridge(alpha=25.0)
        har_model.fit(sc_har.fit_transform(X_har), y_har)
        pred_dv30 = float(np.clip(har_model.predict(sc_har.transform(x_now_har))[0], 2.0, 80.0))

        # 2. Trailing empirical base rate & regularized Logistic breach model
        y_breach = (y_dd.loc[valid_idx].values <= breach_threshold_pct).astype(int)
        # Exponential recency weighting (1.5-year / ~378 trading days half-life = 548 calendar days)
        # prevents stale COVID-2020 volatility spikes from over-inflating later calm regimes.
        ages = np.maximum((cutoff_ts - valid_idx).days.to_numpy(dtype=float), 0.0)
        w = np.exp(-np.log(2.0) * ages / 548.0)
        w_sum = float(np.sum(w))
        # Laplace/Beta(1, 1) shrinkage smoothing for stability when effective sample size is small
        base_rate = float((np.sum(w * y_breach) + 1.0) / (w_sum + 2.0))

        X_clf = feats.loc[valid_idx, ["dv5", "dv21", "dv63", "dd21", "fx_z", "br_z"]].values
        if len(np.unique(y_breach)) < 2:
            p_cal = base_rate
        else:
            sc_clf = StandardScaler()
            clf = LogisticRegression(C=0.08, max_iter=300)
            clf.fit(sc_clf.fit_transform(X_clf), y_breach, sample_weight=w)
            p_raw = float(clf.predict_proba(sc_clf.transform(x_now_clf))[0, 1])
            p_cal = 0.65 * p_raw + 0.35 * base_rate

        p_cal = float(np.clip(p_cal, 0.05, 0.90))
        base_rate = float(np.clip(base_rate, 0.05, 0.90))

        forecasts[sec] = SectorDownsideForecast(
            sector=sec,
            downside_vol_5d_pct=round(float(dv5.iloc[-1]), 2),
            downside_vol_21d_pct=round(float(dv21.iloc[-1]), 2),
            downside_vol_63d_pct=round(float(dv63.iloc[-1]), 2),
            ewma_vol_pct=round(float(ewma.iloc[-1]), 2),
            trailing_dd_63d_pct=round(float(dd63.iloc[-1]), 2),
            stress_beta=round(s_beta, 3),
            har_forecast_downside_vol_30d_pct=round(pred_dv30, 2),
            empirical_base_rate_breach_30d=round(base_rate, 4),
            calibrated_p_breach_30d=round(p_cal, 4),
            n_train_obs=int(len(valid_idx)),
        )
        emp_rates[sec] = round(base_rate, 4)
        cal_probs[sec] = round(p_cal, 4)

    # Explicitly rank #1 MOST VULNERABLE -> #N MOST RESILIENT
    vuln_ranking = sorted(
        forecasts.keys(),
        key=lambda s: forecasts[s].har_forecast_downside_vol_30d_pct,
        reverse=True,
    )

    return DownsideRiskForecastResult(
        as_of_date=as_of_date,
        breach_threshold_pct=breach_threshold_pct,
        vulnerability_ranking=vuln_ranking,
        forecasts=forecasts,
        empirical_base_rates=emp_rates,
        calibrated_p_breach_30d=cal_probs,
        note=(
            "HAR-RV Ridge downside semi-volatility forecast & regularized Logistic "
            f"breach probability ({breach_threshold_pct:.1f}% 30d max drawdown). "
            "Strictly fitted on t + 30 <= as_of_date."
        ),
    )
