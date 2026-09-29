"""
Smart SIP & Cash Inflow Allocator
==================================
Zero-friction, tax-neutral portfolio rebalancing using incoming cash flows.

Institutional Advantage:
  - Buys incur ZERO DP charges (DP fee applies exclusively on sell/debit).
  - Triggers ZERO capital gains tax liabilities (no existing shares sold).
  - Minimizes portfolio drift by funneling new liquidity strictly to underweight names.
"""

from __future__ import annotations

import logging
import math
from typing import Any

from src.personalization.models import ClientProfile, ProposedTrade
from src.quant.transaction_costs import MarketCapTier, compute_transaction_cost

logger = logging.getLogger(__name__)


def allocate_smart_sip(
    client: ClientProfile,
    deposit_amount_inr: float,
    model_weights: dict[str, float],
    prices: dict[str, float],
    market_cap_tiers: dict[str, MarketCapTier] | None = None,
) -> list[ProposedTrade]:
    """
    Deploy cash inflow into whole integer shares of the most underweight assets.

    Parameters
    ----------
    client : ClientProfile
        Client portfolio state.
    deposit_amount_inr : float
        Fresh liquidity (SIP or dividend).
    model_weights : dict[str, float]
        Target model allocation.
    prices : dict[str, float]
        Current market prices.
    market_cap_tiers : dict[str, MarketCapTier], optional

    Returns
    -------
    list[ProposedTrade]
        List of BUY orders that reduce tracking error without selling.
    """
    market_cap_tiers = market_cap_tiers or {}
    new_total_val = client.portfolio_value + deposit_amount_inr
    available_cash = deposit_amount_inr + client.cash_balance

    # Calculate current and target values
    deficits: list[dict[str, Any]] = []

    for ticker, target_wt in model_weights.items():
        if ticker in client.excluded_tickers:
            continue

        p = prices.get(ticker, 0.0)
        if p <= 0:
            continue

        curr_shares = client.holdings.get(ticker, 0)
        curr_val = curr_shares * p
        target_val = target_wt * new_total_val
        val_deficit = target_val - curr_val

        if val_deficit > 0:
            deficits.append({
                "ticker": ticker,
                "price": p,
                "val_deficit": val_deficit,
                "target_wt": target_wt,
                "curr_shares": curr_shares,
            })

    # Sort candidates by largest value deficit first (most underweight)
    deficits.sort(key=lambda x: x["val_deficit"], reverse=True)

    proposed_buys: list[ProposedTrade] = []

    # Iterative knapsack: buy whole shares of most underweight names
    for item in deficits:
        t = item["ticker"]
        p = item["price"]
        needed_val = item["val_deficit"]

        tier = market_cap_tiers.get(t, MarketCapTier.LARGE)

        # How many shares needed to close deficit?
        needed_shares = math.floor(needed_val / p)
        if needed_shares <= 0:
            continue

        # Can we afford this with available cash?
        cost_est = compute_transaction_cost(t, "BUY", needed_shares * p, tier)
        if available_cash >= (needed_shares * p + cost_est.total):
            buy_shares = needed_shares
        else:
            # Partial purchase with available cash
            buy_shares = math.floor(available_cash / (p * 1.002))

        if buy_shares > 0:
            trade_val = buy_shares * p
            cost = compute_transaction_cost(t, "BUY", trade_val, tier)
            available_cash -= (trade_val + cost.total)

            proposed_buys.append(ProposedTrade(
                ticker=t,
                side="BUY",
                shares=buy_shares,
                price=p,
                trade_value=round(trade_val, 2),
                estimated_costs=round(cost.total, 2),
                reason=f"Smart SIP deficit reduction (target weight {item['target_wt']:.1%})",
            ))

        if available_cash < 500.0:  # Exhausted cash
            break

    return proposed_buys
