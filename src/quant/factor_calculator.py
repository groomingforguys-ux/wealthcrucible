"""
Factor Calculator — The Deterministic Math Layer
=================================================
GOLDEN RULE: AI NEVER DOES MATH. This module does 100% of calculations
using Polars/NumPy on raw NSE/BSE data. The LLM only receives the
final, immutable numbers packaged as JSON.

Factors Computed:
  - Momentum (6M, 12M price returns)
  - Value (P/E, P/B ratios)
  - Quality (ROCE, Debt-to-Equity, FCF Yield)
  - Volatility (30-day rolling standard deviation)
  - Composite Score (regime-weighted combination of all factors)

All outputs are Z-score normalized using TRAILING windows only
(no look-ahead bias).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import polars as pl


# =============================================================================
# Factor Definitions
# =============================================================================

@dataclass(frozen=True)
class FactorConfig:
    """Configuration for a single factor."""
    name: str
    higher_is_better: bool  # True = high value is bullish
    z_score_window: int = 252  # Trading days for trailing Z-score


# Core factor set
FACTORS = {
    "momentum_6m": FactorConfig("momentum_6m", higher_is_better=True),
    "momentum_12m": FactorConfig("momentum_12m", higher_is_better=True),
    "pe_ratio": FactorConfig("pe_ratio", higher_is_better=False),  # Lower P/E = cheaper
    "pb_ratio": FactorConfig("pb_ratio", higher_is_better=False),
    "roce": FactorConfig("roce", higher_is_better=True),
    "debt_to_equity": FactorConfig("debt_to_equity", higher_is_better=False),
    "fcf_yield": FactorConfig("fcf_yield", higher_is_better=True),
    "volatility_30d": FactorConfig("volatility_30d", higher_is_better=False),  # Lower vol = better
}


# =============================================================================
# Momentum Calculation
# =============================================================================

def compute_momentum(
    prices: pl.DataFrame,
    periods: list[int] | None = None,
) -> pl.DataFrame:
    """
    Compute price momentum (total return) over specified periods.

    Parameters
    ----------
    prices : pl.DataFrame
        Must have columns: ["ticker", "date", "close"]
        Prices MUST be adjusted for corporate actions (splits, bonuses).
    periods : list[int]
        Lookback periods in trading days. Default: [126, 252] (6M, 12M).

    Returns
    -------
    pl.DataFrame
        Columns: ["ticker", "date", "momentum_6m", "momentum_12m"]
    """
    if periods is None:
        periods = [126, 252]

    period_names = {126: "momentum_6m", 252: "momentum_12m"}

    result = prices.select(["ticker", "date", "close"])

    for period in periods:
        col_name = period_names.get(period, f"momentum_{period}d")
        result = result.with_columns(
            (pl.col("close") / pl.col("close").shift(period).over("ticker") - 1)
            .alias(col_name)
        )

    return result


# =============================================================================
# Volatility Calculation
# =============================================================================

def compute_volatility(
    prices: pl.DataFrame,
    window: int = 30,
) -> pl.DataFrame:
    """
    Compute rolling annualized volatility from daily returns.

    Parameters
    ----------
    prices : pl.DataFrame
        Must have columns: ["ticker", "date", "close"]
    window : int
        Rolling window in trading days.

    Returns
    -------
    pl.DataFrame
        Columns: ["ticker", "date", "volatility_30d"]
    """
    return (
        prices
        .sort(["ticker", "date"])
        .with_columns(
            (pl.col("close") / pl.col("close").shift(1).over("ticker"))
            .log()
            .alias("daily_return")
        )
        .with_columns(
            (
                pl.col("daily_return")
                .rolling_std(window_size=window)
                .over("ticker")
                * np.sqrt(252)  # Annualize
            ).alias("volatility_30d")
        )
        .select(["ticker", "date", "volatility_30d"])
    )


# =============================================================================
# Z-Score Normalization (TRAILING WINDOW ONLY — no look-ahead)
# =============================================================================

def trailing_z_score(
    df: pl.DataFrame,
    value_col: str,
    window: int = 252,
    group_col: str = "ticker",
) -> pl.DataFrame:
    """
    Compute trailing Z-score for a factor column.

    CRITICAL: Uses only trailing data (mean and std computed on [t-window, t]).
    This prevents look-ahead bias in backtesting.

    Parameters
    ----------
    df : pl.DataFrame
        Must contain `group_col`, "date", and `value_col`.
    value_col : str
        The column to Z-score normalize.
    window : int
        Trailing lookback window in rows (typically trading days).
    group_col : str
        Column to group by (typically "ticker").

    Returns
    -------
    pl.DataFrame
        Original df with additional column "{value_col}_zscore".
    """
    z_col = f"{value_col}_zscore"

    return df.with_columns(
        (
            (pl.col(value_col) - pl.col(value_col).rolling_mean(window_size=window).over(group_col))
            / pl.col(value_col).rolling_std(window_size=window).over(group_col)
        ).alias(z_col)
    )


# =============================================================================
# Cross-Sectional Z-Score (for ranking stocks against each other on a date)
# =============================================================================

def cross_sectional_z_score(
    df: pl.DataFrame,
    value_col: str,
    date_col: str = "date",
) -> pl.DataFrame:
    """
    Z-score a factor ACROSS all stocks on each date.

    Used for the composite ranking: on any given day, which stocks
    score highest relative to their peers?

    Parameters
    ----------
    df : pl.DataFrame
        Must contain `date_col` and `value_col`.
    value_col : str
        The column to Z-score.

    Returns
    -------
    pl.DataFrame
        With additional column "{value_col}_cs_zscore".
    """
    z_col = f"{value_col}_cs_zscore"

    return df.with_columns(
        (
            (pl.col(value_col) - pl.col(value_col).mean().over(date_col))
            / pl.col(value_col).std().over(date_col)
        ).alias(z_col)
    )


# =============================================================================
# Composite Score Ranker
# =============================================================================

# Default factor weights (overridden by regime classifier)
DEFAULT_FACTOR_WEIGHTS: dict[str, float] = {
    "momentum_6m": 0.25,
    "value": 0.25,       # Average of PE + PB z-scores
    "quality": 0.25,     # Average of ROCE + D/E + FCF z-scores
    "low_vol": 0.15,
    "growth": 0.10,      # Placeholder — populated by revenue growth data
}


def compute_composite_score(
    factor_df: pl.DataFrame,
    weights: dict[str, float] | None = None,
) -> pl.DataFrame:
    """
    Compute regime-weighted composite score for each stock on each date.

    Parameters
    ----------
    factor_df : pl.DataFrame
        Must contain cross-sectional Z-score columns for each factor.
        Expected columns: ticker, date, plus Z-score columns.
    weights : dict[str, float]
        Factor group weights. Keys: momentum_6m, value, quality, low_vol, growth.
        Must sum to 1.0. If None, uses DEFAULT_FACTOR_WEIGHTS.

    Returns
    -------
    pl.DataFrame
        With additional "composite_score" column.
    """
    if weights is None:
        weights = DEFAULT_FACTOR_WEIGHTS

    # Validate weights sum to ~1.0
    total = sum(weights.values())
    if abs(total - 1.0) > 0.01:
        raise ValueError(f"Factor weights must sum to 1.0, got {total:.4f}")

    # Build the weighted composite
    # Note: For factors where lower is better (P/E, D/E, volatility),
    # the z-scores are NEGATED before combining so that a high composite
    # score always means "this stock is attractive".
    return factor_df.with_columns(
        (
            pl.col("momentum_6m_cs_zscore") * weights.get("momentum_6m", 0.25)
            + pl.col("value_cs_zscore") * weights.get("value", 0.25)
            + pl.col("quality_cs_zscore") * weights.get("quality", 0.25)
            + (-pl.col("volatility_30d_cs_zscore")) * weights.get("low_vol", 0.15)
            + pl.col("growth_cs_zscore") * weights.get("growth", 0.10)
        ).alias("composite_score")
    )


# =============================================================================
# Package Factor Data for LLM Injection
# =============================================================================

def package_for_llm(row: dict[str, Any]) -> dict[str, Any]:
    """
    Convert a single stock's factor data into the immutable JSON dict
    that gets injected into the LLM prompt.

    The LLM receives this as absolute ground truth.
    It does NOT calculate any of these numbers.

    Example output:
    {
        "ticker": "TCS",
        "roce_current": 42.5,
        "roce_5yr_avg": 39.1,
        "debt_to_equity": 0.04,
        "momentum_6m_pct": 12.3,
        "momentum_12m_pct": 28.7,
        "pe_ratio": 31.2,
        "pb_ratio": 12.8,
        "fcf_yield_pct": 3.1,
        "volatility_30d_annualized": 18.5,
        "composite_score": 1.82,
        "composite_rank": 7,
        "regime": "NEUTRAL"
    }
    """
    # Round all floats to 2 decimal places for clean prompts
    return {
        k: round(v, 2) if isinstance(v, float) else v
        for k, v in row.items()
    }
