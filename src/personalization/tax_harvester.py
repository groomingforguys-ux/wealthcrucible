"""
FIFO Tax-Lot Manager & Tax-Loss / LTCG Exemption Harvester
=========================================================
Strictly implements Indian Capital Gains Tax rules under Finance Act (No. 2) 2024:
  - STCG (<= 365 days): 20% flat tax (Section 111A)
  - LTCG (> 365 days): 12.5% on gains exceeding ₹1.25 Lakh per FY (Section 112A)
  - Depository FIFO Rule: Section 45(2A) mandates First-In, First-Out queue consumption.

Key Strategies:
  1. LTCG Basis Reset (Harvesting up to ₹1.25 Lakh annual tax-free gains).
  2. Tax-Loss Harvesting (offsetting 20% STCG / 12.5% LTCG liabilities when net benefit > fees).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from typing import Literal

from src.personalization.models import ClientProfile, TaxLot
from src.quant.transaction_costs import (
    MarketCapTier,
    compute_round_trip_cost,
    compute_transaction_cost,
)

logger = logging.getLogger(__name__)

LTCG_ANNUAL_EXEMPTION_LIMIT = 125_000.0  # ₹1.25 Lakh annual exemption (Budget 2024)
STCG_RATE = 0.20                         # 20% STCG
LTCG_RATE = 0.125                        # 12.5% LTCG


@dataclass
class HarvestOpportunity:
    ticker: str
    lot_id: str
    harvest_type: Literal["LTCG_EXEMPTION_RESET", "STCG_LOSS_HARVEST", "LTCG_LOSS_HARVEST"]
    shares_to_sell: int
    purchase_price: float
    current_price: float
    realized_gain_or_loss: float
    estimated_tax_benefit: float
    estimated_roundtrip_friction: float
    net_economic_benefit: float
    recommended_proxy_ticker: str | None = None


class TaxHarvester:
    """
    Scans client FIFO queues for optimal tax management actions.
    """

    def scan_client_tax_opportunities(
        self,
        client: ClientProfile,
        prices: dict[str, float],
        sector_proxies: dict[str, str] | None = None,
        market_cap_tiers: dict[str, MarketCapTier] | None = None,
    ) -> list[HarvestOpportunity]:
        """
        Scan all active tax lots across client demat account for harvestable tax alpha.
        """
        sector_proxies = sector_proxies or {}
        market_cap_tiers = market_cap_tiers or {}
        opportunities: list[HarvestOpportunity] = []

        remaining_ltcg_exemption = max(0.0, LTCG_ANNUAL_EXEMPTION_LIMIT - client.ltcg_exemption_used_ytd)

        # Group lots by ticker and sort by purchase date (FIFO order)
        ticker_lots: dict[str, list[TaxLot]] = {}
        for lot in client.tax_lots:
            if not lot.is_exhausted and lot.quantity > 0:
                ticker_lots.setdefault(lot.ticker, []).append(lot)

        for ticker, lots in ticker_lots.items():
            lots.sort(key=lambda x: x.purchase_date)  # Strict FIFO
            current_price = prices.get(ticker, 0.0)
            if current_price <= 0:
                continue

            tier = market_cap_tiers.get(ticker, MarketCapTier.LARGE)

            # In India, only the OLDEST unexhausted lot can be legally sold first under FIFO
            oldest_lot = lots[0]
            gain_per_share = current_price - oldest_lot.purchase_price
            holding_days = oldest_lot.holding_days
            is_ltcg = holding_days > 365

            # ── Strategy 1: LTCG Exemption Basis Reset (₹1.25L Tax-Free) ──
            if is_ltcg and gain_per_share > 0 and remaining_ltcg_exemption > 1000.0:
                # How many shares can we sell without exceeding the remaining ₹1.25L exemption?
                max_shares = int(remaining_ltcg_exemption // gain_per_share)
                shares_to_harvest = min(oldest_lot.quantity, max_shares)

                if shares_to_harvest > 0:
                    realized_gain = shares_to_harvest * gain_per_share
                    trade_val = shares_to_harvest * current_price
                    # Tax saved = 12.5% of realized gain that is reset tax-free
                    tax_saved = realized_gain * LTCG_RATE
                    friction = compute_round_trip_cost(ticker, trade_val, tier)
                    net_benefit = tax_saved - friction

                    if net_benefit > 500.0:  # Minimum ₹500 net alpha threshold
                        opportunities.append(HarvestOpportunity(
                            ticker=ticker,
                            lot_id=oldest_lot.lot_id,
                            harvest_type="LTCG_EXEMPTION_RESET",
                            shares_to_sell=shares_to_harvest,
                            purchase_price=oldest_lot.purchase_price,
                            current_price=current_price,
                            realized_gain_or_loss=round(realized_gain, 2),
                            estimated_tax_benefit=round(tax_saved, 2),
                            estimated_roundtrip_friction=round(friction, 2),
                            net_economic_benefit=round(net_benefit, 2),
                            recommended_proxy_ticker=ticker,  # Rebuy same stock on basis reset
                        ))
                        remaining_ltcg_exemption -= realized_gain

            # ── Strategy 2: Tax-Loss Harvesting (STCG 20% or LTCG 12.5%) ──
            elif gain_per_share < 0:
                unrealized_loss = abs(gain_per_share * oldest_lot.quantity)
                trade_val = oldest_lot.quantity * current_price
                tax_rate = LTCG_RATE if is_ltcg else STCG_RATE
                tax_shield = unrealized_loss * tax_rate
                friction = compute_round_trip_cost(ticker, trade_val, tier)
                net_benefit = tax_shield - friction

                # Gate: Only harvest if tax shield clearly clears all Indian frictions
                if net_benefit > 1000.0:
                    harvest_type = "LTCG_LOSS_HARVEST" if is_ltcg else "STCG_LOSS_HARVEST"
                    proxy = sector_proxies.get(ticker)

                    opportunities.append(HarvestOpportunity(
                        ticker=ticker,
                        lot_id=oldest_lot.lot_id,
                        harvest_type=harvest_type,
                        shares_to_sell=oldest_lot.quantity,
                        purchase_price=oldest_lot.purchase_price,
                        current_price=current_price,
                        realized_gain_or_loss=-round(unrealized_loss, 2),
                        estimated_tax_benefit=round(tax_shield, 2),
                        estimated_roundtrip_friction=round(friction, 2),
                        net_economic_benefit=round(net_benefit, 2),
                        recommended_proxy_ticker=proxy,
                    ))

        return opportunities
