"""
Corporate Action Adjustment Engine
====================================
Adjusts raw NSE Bhavcopy OHLCV data for splits, bonuses, and rights issues.

WITHOUT THIS, your backtests are invalid. A stock that split 10:1 would
appear to have crashed 90% on the split date, triggering false sell signals
and destroying your momentum calculations.

Adjustment Method:
  - Backward adjustment (standard for backtesting)
  - Multiply all prices BEFORE the corporate action date by the adjustment factor
  - Volumes are inversely adjusted

Example:
  Stock splits 2:1 on 2025-01-15.
  Adjustment factor = 0.5
  All prices before 2025-01-15 are multiplied by 0.5
  All volumes before 2025-01-15 are multiplied by 2
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from enum import Enum

import polars as pl

logger = logging.getLogger(__name__)


class ActionType(str, Enum):
    SPLIT = "SPLIT"
    BONUS = "BONUS"
    RIGHTS = "RIGHTS"


@dataclass(frozen=True)
class CorporateAction:
    """
    A single corporate action event.

    Examples:
      Split 2:1  → numerator=2, denominator=1, adjustment_factor=0.5
      Bonus 1:1  → numerator=1, denominator=1, adjustment_factor=0.5
      Split 10:1 → numerator=10, denominator=1, adjustment_factor=0.1
    """
    ticker: str
    action_type: ActionType
    ex_date: date
    numerator: int      # New shares per old shares
    denominator: int    # Old shares
    adjustment_factor: float  # = denominator / (numerator + denominator) for bonus
                              # = 1 / numerator for split

    @staticmethod
    def from_split(ticker: str, ex_date: date, ratio_new: int, ratio_old: int = 1) -> CorporateAction:
        """
        Create a split action.

        Example: Split 5:1 (5 new shares for every 1 old share)
            from_split("TCS", date(2025,1,15), ratio_new=5, ratio_old=1)
            → adjustment_factor = 1/5 = 0.2
        """
        factor = ratio_old / ratio_new
        return CorporateAction(
            ticker=ticker,
            action_type=ActionType.SPLIT,
            ex_date=ex_date,
            numerator=ratio_new,
            denominator=ratio_old,
            adjustment_factor=factor,
        )

    @staticmethod
    def from_bonus(ticker: str, ex_date: date, bonus_new: int, existing: int) -> CorporateAction:
        """
        Create a bonus action.

        Example: Bonus 1:1 (1 free share for every 1 held)
            from_bonus("INFY", date(2025,6,10), bonus_new=1, existing=1)
            → adjustment_factor = 1/(1+1) = 0.5
        """
        factor = existing / (bonus_new + existing)
        return CorporateAction(
            ticker=ticker,
            action_type=ActionType.BONUS,
            ex_date=ex_date,
            numerator=bonus_new,
            denominator=existing,
            adjustment_factor=factor,
        )


def adjust_prices(
    prices: pl.DataFrame,
    actions: list[CorporateAction],
) -> pl.DataFrame:
    """
    Apply backward price adjustment for all corporate actions.

    Parameters
    ----------
    prices : pl.DataFrame
        Must have columns: ["ticker", "date", "open", "high", "low", "close", "volume"]
        Prices must be in chronological order per ticker.
    actions : list[CorporateAction]
        All known corporate actions for the stocks in `prices`.

    Returns
    -------
    pl.DataFrame
        Adjusted prices. Columns unchanged, values adjusted.
        Additional column "adjustment_factor" (cumulative) added.
    """
    if not actions:
        return prices.with_columns(pl.lit(1.0).alias("adjustment_factor"))

    # Group actions by ticker
    ticker_actions: dict[str, list[CorporateAction]] = {}
    for action in actions:
        ticker_actions.setdefault(action.ticker, []).append(action)

    # Sort actions by date (newest first for backward adjustment)
    for ticker in ticker_actions:
        ticker_actions[ticker].sort(key=lambda a: a.ex_date, reverse=True)

    # Build adjustment factor series per ticker
    all_frames: list[pl.DataFrame] = []
    tickers_in_data = prices.select("ticker").unique().to_series().to_list()

    for ticker in tickers_in_data:
        ticker_df = prices.filter(pl.col("ticker") == ticker).sort("date")

        if ticker not in ticker_actions:
            # No actions — prices are already correct
            ticker_df = ticker_df.with_columns(pl.lit(1.0).alias("adjustment_factor"))
            all_frames.append(ticker_df)
            continue

        # Compute cumulative adjustment factor for each date
        actions_list = ticker_actions[ticker]
        cumulative_factor = 1.0
        date_factors: list[tuple[date, float]] = []

        for action in actions_list:
            cumulative_factor *= action.adjustment_factor
            date_factors.append((action.ex_date, cumulative_factor))

        logger.info(
            f"[ADJUST] {ticker}: {len(actions_list)} actions, "
            f"cumulative_factor={cumulative_factor:.4f}"
        )

        # Apply adjustments: all prices BEFORE each ex_date get multiplied
        adj_factor_col = pl.lit(1.0).alias("adjustment_factor")
        for ex_date, factor in date_factors:
            adj_factor_col = (
                pl.when(pl.col("date") < ex_date)
                .then(pl.lit(factor))
                .otherwise(pl.lit(1.0))
            ).alias("adjustment_factor")

        # For multiple actions, we need to apply them cumulatively
        # Build a single adjustment factor column
        ticker_df = ticker_df.with_columns(pl.lit(1.0).alias("adjustment_factor"))

        for action in actions_list:
            ticker_df = ticker_df.with_columns(
                pl.when(pl.col("date") < action.ex_date)
                .then(pl.col("adjustment_factor") * action.adjustment_factor)
                .otherwise(pl.col("adjustment_factor"))
                .alias("adjustment_factor")
            )

        # Apply the adjustment factor to prices and volumes
        price_cols = ["open", "high", "low", "close"]
        ticker_df = ticker_df.with_columns(
            [
                (pl.col(col) * pl.col("adjustment_factor")).alias(col)
                for col in price_cols
            ]
            + [
                # Volume is inversely adjusted (more shares after split = higher volume)
                (pl.col("volume") / pl.col("adjustment_factor")).cast(pl.Int64).alias("volume")
            ]
        )

        all_frames.append(ticker_df)

    if not all_frames:
        return prices.with_columns(pl.lit(1.0).alias("adjustment_factor"))

    return pl.concat(all_frames).sort(["ticker", "date"])
