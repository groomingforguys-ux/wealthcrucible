"""
Indian Market Transaction Cost Model
======================================
Deterministic calculation of ALL trading frictions on NSE/BSE.

Every backtest and live rebalance MUST pass through this module.
Without it, PnL is overstated by 0.5-1.5% per rebalance cycle.

Cost components (delivery-based equity trades):
  1. STT       — Securities Transaction Tax (0.1% buy + 0.1% sell)
  2. Exchange  — NSE transaction charges (0.00297% of traded value)
  3. SEBI      — Turnover fee (0.0001% of traded value)
  4. GST       — 18% on (exchange charges + SEBI fee)
  5. Stamp     — State stamp duty (varies, using 0.015% conservative)
  6. DP charge — ₹15.93 per scrip on sell (CDSL/NSDL)
  7. Impact    — Market impact cost (varies by market cap tier)

All rates as of September 2026. Update when SEBI revises.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Literal

import numpy as np


class MarketCapTier(str, Enum):
    """Market cap classification for impact cost estimation."""
    LARGE = "LARGE"      # Nifty 50 / top 100
    MID = "MID"          # Nifty Midcap 150
    SMALL = "SMALL"      # Below top 250


# Impact cost in basis points by tier (one-way)
IMPACT_COST_BPS: dict[MarketCapTier, float] = {
    MarketCapTier.LARGE: 5.0,
    MarketCapTier.MID: 20.0,
    MarketCapTier.SMALL: 50.0,
}


@dataclass(frozen=True)
class TransactionCosts:
    """Breakdown of all costs for a single trade."""
    ticker: str
    side: Literal["BUY", "SELL"]
    traded_value: float         # ₹

    # Individual components (₹)
    stt: float
    exchange_fee: float
    sebi_fee: float
    gst: float
    stamp_duty: float
    dp_charge: float
    impact_cost: float

    @property
    def total(self) -> float:
        """Total cost in ₹."""
        return (
            self.stt + self.exchange_fee + self.sebi_fee
            + self.gst + self.stamp_duty + self.dp_charge
            + self.impact_cost
        )

    @property
    def total_bps(self) -> float:
        """Total cost as basis points of traded value."""
        if self.traded_value == 0:
            return 0.0
        return (self.total / self.traded_value) * 10_000

    @property
    def total_pct(self) -> float:
        """Total cost as percentage of traded value."""
        if self.traded_value == 0:
            return 0.0
        return (self.total / self.traded_value) * 100


def compute_transaction_cost(
    ticker: str,
    side: Literal["BUY", "SELL"],
    traded_value: float,
    market_cap_tier: MarketCapTier = MarketCapTier.LARGE,
    num_scrips: int = 1,
) -> TransactionCosts:
    """
    Compute all transaction costs for a delivery equity trade on NSE.

    Parameters
    ----------
    ticker : str
        Stock symbol.
    side : "BUY" or "SELL"
        Trade direction.
    traded_value : float
        Total traded value in ₹ (price × quantity).
    market_cap_tier : MarketCapTier
        For impact cost estimation.
    num_scrips : int
        Number of unique scrips being sold (for DP charge calculation).
        DP charge applies per scrip, not per trade.

    Returns
    -------
    TransactionCosts
        Full cost breakdown.
    """
    # 1. STT — 0.1% on both buy and sell for delivery
    stt = traded_value * 0.001

    # 2. NSE Exchange Transaction Charges — 0.00297%
    exchange_fee = traded_value * 0.0000297

    # 3. SEBI Turnover Fee — 0.0001%
    sebi_fee = traded_value * 0.000001

    # 4. GST — 18% on (exchange charges + SEBI fee)
    gst = (exchange_fee + sebi_fee) * 0.18

    # 5. Stamp Duty — 0.015% on buy side only (Maharashtra rate, conservative)
    stamp_duty = traded_value * 0.00015 if side == "BUY" else 0.0

    # 6. DP Charges — ₹15.93 per scrip on sell only
    dp_charge = 15.93 * num_scrips if side == "SELL" else 0.0

    # 7. Impact Cost — market cap dependent
    impact_bps = IMPACT_COST_BPS.get(market_cap_tier, 20.0)
    impact_cost = traded_value * (impact_bps / 10_000)

    return TransactionCosts(
        ticker=ticker,
        side=side,
        traded_value=traded_value,
        stt=round(stt, 2),
        exchange_fee=round(exchange_fee, 2),
        sebi_fee=round(sebi_fee, 2),
        gst=round(gst, 2),
        stamp_duty=round(stamp_duty, 2),
        dp_charge=round(dp_charge, 2),
        impact_cost=round(impact_cost, 2),
    )


def compute_round_trip_cost(
    ticker: str,
    traded_value: float,
    market_cap_tier: MarketCapTier = MarketCapTier.LARGE,
) -> float:
    """
    Total round-trip cost (buy + sell) in ₹ for a delivery trade.

    Useful for quick cost estimates in backtesting.
    """
    buy = compute_transaction_cost(ticker, "BUY", traded_value, market_cap_tier)
    sell = compute_transaction_cost(ticker, "SELL", traded_value, market_cap_tier)
    return buy.total + sell.total


def compute_round_trip_bps(
    market_cap_tier: MarketCapTier = MarketCapTier.LARGE,
) -> float:
    """
    Quick reference: round-trip cost in basis points for a given tier.

    Returns approximate cost for a ₹1,00,000 trade.
    """
    cost = compute_round_trip_cost("REF", 100_000, market_cap_tier)
    return (cost / 100_000) * 10_000


# =============================================================================
# Integer Share Allocation (NSE/BSE — no fractional shares)
# =============================================================================

@dataclass
class ShareAllocation:
    """Result of converting a weight-based allocation to integer shares."""
    ticker: str
    target_weight: float
    target_value: float        # ₹
    share_price: float         # ₹
    shares: int                # Integer (floor-based)
    actual_value: float        # shares × price (₹)
    actual_weight: float       # actual_value / portfolio_value
    residual: float            # target_value - actual_value (₹)


def allocate_integer_shares(
    allocations: dict[str, float],
    prices: dict[str, float],
    portfolio_value: float,
) -> tuple[list[ShareAllocation], float]:
    """
    Convert weight-based allocations to integer share counts.

    Uses floor-based allocation with residual tracking.
    Residual cash should be swept to a liquid debt ETF.

    Parameters
    ----------
    allocations : dict[str, float]
        ticker -> target weight (0-1). From portfolio optimizer.
    prices : dict[str, float]
        ticker -> current market price (₹).
    portfolio_value : float
        Total portfolio value in ₹.

    Returns
    -------
    tuple[list[ShareAllocation], float]
        List of share allocations + total residual cash (₹).
    """
    results: list[ShareAllocation] = []
    total_residual = 0.0

    for ticker, weight in allocations.items():
        price = prices.get(ticker, 0.0)
        if price <= 0:
            continue

        target_value = portfolio_value * weight
        shares = math.floor(target_value / price)  # FLOOR — no fractional shares on NSE
        actual_value = shares * price
        actual_weight = actual_value / portfolio_value if portfolio_value > 0 else 0.0
        residual = target_value - actual_value

        results.append(ShareAllocation(
            ticker=ticker,
            target_weight=weight,
            target_value=round(target_value, 2),
            share_price=price,
            shares=shares,
            actual_value=round(actual_value, 2),
            actual_weight=round(actual_weight, 6),
            residual=round(residual, 2),
        ))

        total_residual += residual

    return results, round(total_residual, 2)
