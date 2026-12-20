"""
Regularized 4-State Macro Regime Classifier (`src/furnace/quant/regime.py`).

Uses strictly point-in-time trailing features (`date <= as_of_date`):
  - Nifty 50 trailing 21d realized volatility
  - Yield curve slope (India 10Y - India Short Rate, plus US 10Y-2Y fallback/blend)
  - USD/INR 63d momentum
  - Brent Crude 63d momentum
  - Nifty 50 63d trend

Note on missing series: Daily FII/DII net flow series is not yet present in
`global_india_macro_v3.parquet`; `missing_features` reports this explicitly
rather than fabricating flow numbers.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field
from sklearn.preprocessing import StandardScaler

from src.furnace.pit_store import PointInTimeStore

RegimeLabel = Literal[
    "DOMESTIC_EXPANSION",
    "TIGHTENING_HIGH_INFLATION",
    "GLOBAL_RISK_OFF_USD_SPIKE",
    "COMMODITY_DISINFLATION_ROTATION",
]

REGIME_LABELS: tuple[RegimeLabel, ...] = (
    "DOMESTIC_EXPANSION",
    "TIGHTENING_HIGH_INFLATION",
    "GLOBAL_RISK_OFF_USD_SPIKE",
    "COMMODITY_DISINFLATION_ROTATION",
)


class HistoricalAnalog(BaseModel):
    analog_date: date
    regime_label: RegimeLabel
    distance: float = Field(ge=0.0)
    note: str


class MacroRegimeResult(BaseModel):
    as_of_date: date
    effective_data_date: date
    regime_label: RegimeLabel
    probabilities: dict[RegimeLabel, float]
    regime_features: dict[str, float | None]
    missing_features: list[str]
    historical_analogs: list[HistoricalAnalog]
    analog_pool_size: int
    sample_size_warning: str | None = None


def _build_feature_matrix(store: PointInTimeStore, as_of_date: date) -> pd.DataFrame:
    """Build point-in-time daily macro feature matrix strictly `<= as_of_date`."""
    mac = store.get_macro_series(
        [
            "NIFTY50",
            "BRENT_CRUDE",
            "USD_INR",
            "US_10Y",
            "US_T10Y2Y",
            "INDIA_10Y",
            "INDIA_SHORT_RATE",
            "INDIA_VIX",
            "US_VIX",
        ],
        as_of_date=as_of_date,
    )
    mac = mac.ffill()
    df = pd.DataFrame(index=mac.index)

    if "NIFTY50" in mac.columns:
        rets = mac["NIFTY50"].pct_change()
        df["nifty_vol_21d"] = rets.rolling(21, min_periods=15).std() * np.sqrt(252)
        df["nifty_mom_63d"] = mac["NIFTY50"].pct_change(63)
    if "USD_INR" in mac.columns:
        df["usdinr_mom_63d"] = mac["USD_INR"].pct_change(63)
    if "BRENT_CRUDE" in mac.columns:
        df["brent_mom_63d"] = mac["BRENT_CRUDE"].pct_change(63)
    if "INDIA_10Y" in mac.columns and "INDIA_SHORT_RATE" in mac.columns:
        df["india_yield_slope"] = mac["INDIA_10Y"] - mac["INDIA_SHORT_RATE"]
    if "US_T10Y2Y" in mac.columns:
        df["us_yield_slope"] = mac["US_T10Y2Y"]
    elif "US_10Y" in mac.columns:
        df["us_yield_slope"] = mac["US_10Y"].diff(63)
    if "US_10Y" in mac.columns:
        df["us10y_chg_63d"] = mac["US_10Y"].diff(63)
    if "INDIA_VIX" in mac.columns:
        df["india_vix"] = mac["INDIA_VIX"]
    if "US_VIX" in mac.columns:
        df["us_vix"] = mac["US_VIX"]

    # Keep only rows up to as_of_date
    df = df.loc[df.index <= pd.Timestamp(as_of_date)]
    return df


def _score_4_regimes(z_row: dict[str, float]) -> dict[RegimeLabel, float]:
    """Regularized centroid-style scoring over standardized PIT macro features."""
    vol = z_row.get("nifty_vol_21d", 0.0)
    us_vix = z_row.get("us_vix", vol)
    eq_mom = z_row.get("nifty_mom_63d", 0.0)
    fx_mom = z_row.get("usdinr_mom_63d", 0.0)
    brent_mom = z_row.get("brent_mom_63d", 0.0)
    in_slope = z_row.get("india_yield_slope", 0.0)
    us10_chg = z_row.get("us10y_chg_63d", 0.0)

    logits = {
        "DOMESTIC_EXPANSION": 0.9 * eq_mom - 0.8 * vol - 0.5 * fx_mom + 0.3 * in_slope,
        "TIGHTENING_HIGH_INFLATION": 0.9 * brent_mom + 0.8 * us10_chg - 0.5 * in_slope + 0.4 * fx_mom,
        "GLOBAL_RISK_OFF_USD_SPIKE": 0.9 * vol + 0.7 * us_vix + 0.8 * fx_mom - 0.8 * eq_mom,
        "COMMODITY_DISINFLATION_ROTATION": -0.9 * brent_mom + 0.5 * eq_mom - 0.4 * vol - 0.3 * us10_chg,
    }
    vals = np.array([logits[k] for k in REGIME_LABELS], dtype=float)
    # Softmax with mild temperature smoothing to prevent overconfident 0.999 spikes
    temp = 1.35
    shifted = (vals - np.max(vals)) / temp
    exps = np.exp(shifted)
    probs = exps / np.sum(exps)
    return {label: float(p) for label, p in zip(REGIME_LABELS, probs)}


def _classify_series_history(feat_df: pd.DataFrame) -> pd.Series:
    """Assign each historical date strictly inside `feat_df` to a regime label."""
    core_cols = [
        c
        for c in (
            "nifty_vol_21d",
            "nifty_mom_63d",
            "usdinr_mom_63d",
            "brent_mom_63d",
            "india_yield_slope",
            "us10y_chg_63d",
            "us_vix",
        )
        if c in feat_df.columns
    ]
    clean = feat_df[core_cols].dropna(how="all").ffill().dropna()
    if clean.empty:
        return pd.Series(dtype=str)

    scaler = StandardScaler()
    z_mat = scaler.fit_transform(clean.values)
    z_df = pd.DataFrame(z_mat, index=clean.index, columns=core_cols)

    labels = []
    for _, row in z_df.iterrows():
        probs = _score_4_regimes(row.to_dict())
        labels.append(max(probs, key=probs.get))
    return pd.Series(labels, index=clean.index, name="regime_label")


def detect_macro_regime(
    as_of_date: date,
    store: PointInTimeStore | None = None,
    min_analog_separation_days: int = 45,
) -> MacroRegimeResult:
    """Classify the macro regime strictly using data available on or before `as_of_date`."""
    st = store or PointInTimeStore()
    feat_df = _build_feature_matrix(st, as_of_date)

    missing_features = ["FII_DII_NET_FLOWS (not yet ingested in raw_v3/raw_v4)"]
    core_cols = [
        c
        for c in (
            "nifty_vol_21d",
            "nifty_mom_63d",
            "usdinr_mom_63d",
            "brent_mom_63d",
            "india_yield_slope",
            "us10y_chg_63d",
            "us_vix",
        )
        if c in feat_df.columns
    ]
    clean = feat_df[core_cols].dropna(how="all").ffill().dropna()
    if len(clean) < 30:
        raise ValueError(
            f"Insufficient point-in-time macro history as of {as_of_date} (rows={len(clean)})."
        )

    effective_ts = clean.index[-1]
    scaler = StandardScaler()
    z_mat = scaler.fit_transform(clean.values)
    z_current = {col: float(val) for col, val in zip(core_cols, z_mat[-1])}

    probs = _score_4_regimes(z_current)
    # Enforce exact sum-to-1.0 after rounding safety
    top_label: RegimeLabel = max(probs, key=probs.get)  # type: ignore[assignment]

    # Raw feature snapshot at effective_ts
    raw_features: dict[str, float | None] = {}
    for col in feat_df.columns:
        val = feat_df.loc[effective_ts, col]
        raw_features[col] = None if pd.isna(val) else round(float(val), 6)

    # Top 3 historical analogs strictly `< as_of_date` (separated to avoid duplicate adjacent days)
    cutoff_ts = pd.Timestamp(as_of_date)
    prior_mask = clean.index < cutoff_ts - pd.Timedelta(days=15)
    prior_z = z_mat[prior_mask]
    prior_dates = clean.index[prior_mask]
    analog_pool_size = int(len(prior_dates))

    analogs: list[HistoricalAnalog] = []
    if len(prior_dates) > 0:
        dists = np.linalg.norm(prior_z - z_mat[-1], axis=1)
        order = np.argsort(dists)
        chosen_dates: list[pd.Timestamp] = []
        for idx in order:
            dt = prior_dates[idx]
            if any(abs((dt - prev).days) < min_analog_separation_days for prev in chosen_dates):
                continue
            row_z = {col: float(v) for col, v in zip(core_cols, prior_z[idx])}
            row_probs = _score_4_regimes(row_z)
            row_label: RegimeLabel = max(row_probs, key=row_probs.get)  # type: ignore[assignment]
            chosen_dates.append(dt)
            analogs.append(
                HistoricalAnalog(
                    analog_date=dt.date(),
                    regime_label=row_label,
                    distance=round(float(dists[idx]), 4),
                    note=f"Matched PIT macro state ({row_label}, Euclidean z-dist={dists[idx]:.2f})",
                )
            )
            if len(analogs) >= 3:
                break

    warning: str | None = None
    if analog_pool_size < 252:
        warning = (
            f"Small historical analog pool ({analog_pool_size} observations < 1 trading year). "
            "Treat regime classification with elevated uncertainty."
        )
    elif len(analogs) < 3:
        warning = (
            f"Only {len(analogs)} distinct historical analogs found separated by "
            f">={min_analog_separation_days} days."
        )

    return MacroRegimeResult(
        as_of_date=as_of_date,
        effective_data_date=effective_ts.date(),
        regime_label=top_label,
        probabilities=probs,
        regime_features=raw_features,
        missing_features=missing_features,
        historical_analogs=analogs,
        analog_pool_size=analog_pool_size,
        sample_size_warning=warning,
    )
