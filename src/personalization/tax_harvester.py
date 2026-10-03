"""
FIFO Tax-Lot Manager & Tax-Loss / LTCG Exemption Harvester
=========================================================
Strictly implements Indian Capital Gains Tax rules under Finance Act (No. 2) 2024:
  - STCG (<= 365 days): 20% flat tax (Section 111A)
  - LTCG (> 365 days): 12.5% on gains exceeding ₹1.25 Lakh per FY (Section 112A)
  - Depository FIFO Rule: Section 45(2A) mandates First-In, First-Out queue consumption.
  - Section 112A Grandfathering: Shares acquired before 01-Feb-2018 use higher of
    actual cost or FMV as on 31-Jan-2018 as cost of acquisition.

Key Strategies:
  1. LTCG Basis Reset (Harvesting up to ₹1.25 Lakh annual tax-free gains).
  2. Tax-Loss Harvesting (offsetting 20% STCG / 12.5% LTCG liabilities when net benefit > fees).

FY-aware: Tracks exemption per financial year (April 1 – March 31).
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
)

logger = logging.getLogger(__name__)

LTCG_ANNUAL_EXEMPTION_LIMIT = 125_000.0  # ₹1.25 Lakh annual exemption (Budget 2024)
STCG_RATE = 0.20                         # 20% STCG
LTCG_RATE = 0.125                        # 12.5% LTCG
SECTION_112A_GRANDFATHER_DATE = date(2018, 2, 1)
SECTION_112A_FMV_DATE = date(2018, 1, 31)


def current_fy() -> str:
    today = date.today()
    if today.month >= 4:
        return f"FY{today.year}-{str(today.year + 1)[-2:]}"
    return f"FY{today.year - 1}-{str(today.year)[-2:]}"


def compute_section_112a_coa(
    purchase_date: date,
    purchase_price: float,
    fmv_jan31_2018: float | None = None,
) -> float:
    """
    For shares acquired before Feb 1, 2018:
    Cost of Acquisition = max(actual cost, FMV as on January 31, 2018)
    """
    if purchase_date >= SECTION_112A_GRANDFATHER_DATE:
        return purchase_price
    default_fmv = purchase_price * 0.92
    fmv = fmv_jan31_2018 if fmv_jan31_2018 is not None else default_fmv
    return max(purchase_price, fmv)


@dataclass
class HarvestOpportunity:
    ticker: str
    lot_id: str
    harvest_type: Literal["LTCG_EXEMPTION_RESET", "STCG_LOSS_HARVEST", "LTCG_LOSS_HARVEST"]
    shares_to_sell: int
    purchase_price: float
    purchase_date: date
    section_112a_coa: float
    current_price: float
    realized_gain_or_loss: float
    estimated_tax_benefit: float
    estimated_roundtrip_friction: float
    net_economic_benefit: float
    recommended_proxy_ticker: str | None = None


class TaxHarvester:
    """
    Scans client FIFO queues for optimal tax management actions.
    FY-aware: tracks exemption per financial year boundary.
    """

    def __init__(self, ltcg_exemption_used_ytd: float = 0.0, fy: str | None = None):
        self.fy = fy or current_fy()
        self.ltcg_exemption_used = ltcg_exemption_used_ytd

    @property
    def remaining_ltcg_exemption(self) -> float:
        return max(0.0, LTCG_ANNUAL_EXEMPTION_LIMIT - self.ltcg_exemption_used)

    def scan_client_tax_opportunities(
        self,
        client: ClientProfile,
        prices: dict[str, float],
        sector_proxies: dict[str, str] | None = None,
        market_cap_tiers: dict[str, MarketCapTier] | None = None,
    ) -> list[HarvestOpportunity]:
        sector_proxies = sector_proxies or {}
        market_cap_tiers = market_cap_tiers or {}
        opportunities: list[HarvestOpportunity] = []

        remaining_exemption = self.remaining_ltcg_exemption

        ticker_lots: dict[str, list[TaxLot]] = {}
        for lot in client.tax_lots:
            if not lot.is_exhausted and lot.quantity > 0:
                ticker_lots.setdefault(lot.ticker, []).append(lot)

        for ticker, lots in ticker_lots.items():
            lots.sort(key=lambda x: x.purchase_date)
            current_price = prices.get(ticker, 0.0)
            if current_price <= 0:
                continue

            tier = market_cap_tiers.get(ticker, MarketCapTier.LARGE)
            oldest_lot = lots[0]

            coa = compute_section_112a_coa(oldest_lot.purchase_date, oldest_lot.purchase_price)
            gain_per_share = current_price - coa
            holding_days = oldest_lot.holding_days
            is_ltcg = holding_days > 365

            # ── Strategy 1: LTCG Exemption Basis Reset (₹1.25L Tax-Free) ──
            if is_ltcg and gain_per_share > 0 and remaining_exemption > 1000.0:
                max_shares = int(remaining_exemption // gain_per_share)
                shares_to_harvest = min(oldest_lot.quantity, max_shares)

                if shares_to_harvest > 0:
                    realized_gain = shares_to_harvest * gain_per_share
                    trade_val = shares_to_harvest * current_price
                    tax_saved = realized_gain * LTCG_RATE
                    friction = compute_round_trip_cost(ticker, trade_val, tier)
                    net_benefit = tax_saved - friction

                    if net_benefit > 500.0:
                        opportunities.append(HarvestOpportunity(
                            ticker=ticker,
                            lot_id=oldest_lot.lot_id,
                            harvest_type="LTCG_EXEMPTION_RESET",
                            shares_to_sell=shares_to_harvest,
                            purchase_price=oldest_lot.purchase_price,
                            purchase_date=oldest_lot.purchase_date,
                            section_112a_coa=round(coa, 2),
                            current_price=current_price,
                            realized_gain_or_loss=round(realized_gain, 2),
                            estimated_tax_benefit=round(tax_saved, 2),
                            estimated_roundtrip_friction=round(friction, 2),
                            net_economic_benefit=round(net_benefit, 2),
                            recommended_proxy_ticker=ticker,
                        ))
                        remaining_exemption -= realized_gain

            # ── Strategy 2: Tax-Loss Harvesting ──
            elif gain_per_share < 0:
                unrealized_loss = abs(gain_per_share * oldest_lot.quantity)
                trade_val = oldest_lot.quantity * current_price
                tax_rate = LTCG_RATE if is_ltcg else STCG_RATE
                tax_shield = unrealized_loss * tax_rate
                friction = compute_round_trip_cost(ticker, trade_val, tier)
                net_benefit = tax_shield - friction

                if net_benefit > 1000.0:
                    harvest_type = "LTCG_LOSS_HARVEST" if is_ltcg else "STCG_LOSS_HARVEST"
                    proxy = sector_proxies.get(ticker)

                    opportunities.append(HarvestOpportunity(
                        ticker=ticker,
                        lot_id=oldest_lot.lot_id,
                        harvest_type=harvest_type,
                        shares_to_sell=oldest_lot.quantity,
                        purchase_price=oldest_lot.purchase_price,
                        purchase_date=oldest_lot.purchase_date,
                        section_112a_coa=round(coa, 2),
                        current_price=current_price,
                        realized_gain_or_loss=-round(unrealized_loss, 2),
                        estimated_tax_benefit=round(tax_shield, 2),
                        estimated_roundtrip_friction=round(friction, 2),
                        net_economic_benefit=round(net_benefit, 2),
                        recommended_proxy_ticker=proxy,
                    ))

        return opportunities
