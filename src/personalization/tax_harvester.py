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

import calendar
import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Literal

from src.personalization.models import ClientProfile, TaxLot
from src.quant.transaction_costs import (
    MarketCapTier,
    compute_round_trip_cost,
)

logger = logging.getLogger(__name__)

LTCG_ANNUAL_EXEMPTION_LIMIT = 125_000.0  # ₹1.25 Lakh annual exemption (Budget 2024, Sec 112A)
STCG_RATE = 0.20                         # 20% STCG (Sec 111A)
LTCG_RATE = 0.125                        # 12.5% LTCG (Sec 112A / 112)
DEFAULT_SLAB_RATE = 0.30                 # 30% marginal slab fallback
SECTION_112A_GRANDFATHER_DATE = date(2018, 2, 1)
SECTION_112A_FMV_DATE = date(2018, 1, 31)

TaxRegimeType = Literal[
    "EQUITY_112A",
    "NON_EQUITY_FOF_24M",
    "SPECIFIED_DEBT_50AA",
    "LISTED_INVIT_12M",
]


def add_calendar_months(start_date: date, months: int) -> date:
    """Add exact calendar months to a date, clamping day to month-end."""
    total_months = (start_date.year * 12 + (start_date.month - 1)) + months
    year = total_months // 12
    month = (total_months % 12) + 1
    day = min(start_date.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def is_long_term_holding(purchase_date: date, sale_date: date, threshold_months: int) -> bool:
    """Return True iff holding period strictly exceeds `threshold_months` calendar months."""
    return sale_date > add_calendar_months(purchase_date, threshold_months)


def current_fy() -> str:
    today = date.today()
    if today.month >= 4:
        return f"FY{today.year}-{str(today.year + 1)[-2:]}"
    return f"FY{today.year - 1}-{str(today.year)[-2:]}"


def compute_section_112a_coa(
    purchase_date: date,
    purchase_price: float,
    fmv_jan31_2018: float | None = None,
    sale_price: float | None = None,
) -> float:
    """
    Compute Cost of Acquisition (COA) under Section 55(2) of the Income Tax Act, 1961.

    For shares acquired before Feb 1, 2018, the COA is the higher of:
      1. Actual cost of acquisition, OR
      2. Fair Market Value (FMV) as on January 31, 2018

    Additional guard: FMV cannot exceed the actual sale price, per
    judicial precedent that prevents negative LTCG through inflated cost basis.

    Parameters
    ----------
    purchase_date : date
        Date of original acquisition.
    purchase_price : float
        Actual price paid by the investor.
    fmv_jan31_2018 : float, optional
        Official NSE FMV as of January 31, 2018. REQUIRED for pre-Feb-2018 lots.
        If not provided, falls back to actual cost (conservative) with a warning.
    sale_price : float, optional
        Actual sale price. When provided, FMV is capped at this value to prevent
        negative LTCG outcomes per case law.

    Returns
    -------
    float
        Computed Cost of Acquisition for LTCG/STCG calculation.

    Notes
    -----
    Per the Finance Act (No. 2) 2024 and judicial precedent, when FMV as of
    Jan 31, 2018 exceeds the purchase price, the investor can elect the higher
    FMV as cost basis. However, COA must never exceed the actual sale price
    (prevents negative capital gains manipulation).
    """
    if purchase_date >= SECTION_112A_GRANDFATHER_DATE:
        return purchase_price

    if fmv_jan31_2018 is not None:
        # User-provided official FMV; cap at sale_price to prevent negative LTCG
        if sale_price is not None:
            effective_fmv = min(fmv_jan31_2018, sale_price)
        else:
            effective_fmv = fmv_jan31_2018
        return max(purchase_price, effective_fmv)
    else:
        # No FMV provided — fall back to actual cost (conservative per IT Act)
        # This is the legal fallback: when FMV is not established, use actual cost.
        logger.warning(
            "Section 112A: FMV as of Jan 31, 2018 not provided for %s (purchased %s). "
            "Falling back to actual acquisition cost of %.2f. "
            "For accurate LTCG computation on pre-Feb-2018 lots, the official NSE FMV "
            "should be supplied via fmv_jan31_2018 parameter.",
            "unknown_ticker",
            purchase_date.isoformat(),
            purchase_price,
        )
        return purchase_price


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


@dataclass
class InstrumentTaxLot:
    """Lot-level position record supporting all 4 Indian tax regimes."""

    lot_id: str
    instrument_id: str
    purchase_date: date
    units: float
    cost_per_unit: float
    tax_regime: TaxRegimeType
    capital_repayment_per_unit: float = 0.0
    fmv_jan31_2018: float | None = None

    @property
    def effective_cost_per_unit(self) -> float:
        return max(0.0, self.cost_per_unit - self.capital_repayment_per_unit)


@dataclass(frozen=True)
class InvitDistributionRecord:
    """Cash distribution split for LISTED_INVIT_12M (Raajmarg InvIT)."""

    instrument_id: str
    distribution_date: date
    interest_inr: float = 0.0
    dividend_inr: float = 0.0
    capital_repayment_inr: float = 0.0

    @property
    def taxable_income_inr(self) -> float:
        return self.interest_inr + self.dividend_inr


@dataclass(frozen=True)
class LotTaxBreakdown:
    """Computed tax outcome for a single FIFO lot consumption."""

    lot_id: str
    instrument_id: str
    tax_regime: TaxRegimeType
    units_sold: float
    purchase_date: date
    sale_date: date
    holding_days: int
    gain_type: Literal["STCG", "LTCG", "SLAB"]
    effective_cost_per_unit: float
    sale_price: float
    gross_gain_inr: float
    exemption_applied_inr: float
    taxable_gain_inr: float
    tax_rate: float
    tax_inr: float


@dataclass(frozen=True)
class SaleTaxPreview:
    """Aggregated FIFO tax preview across one or more instrument redemptions."""

    lot_breakdowns: list[LotTaxBreakdown] = field(default_factory=list)
    total_stcg_inr: float = 0.0
    total_ltcg_112a_inr: float = 0.0
    total_ltcg_non_112a_inr: float = 0.0
    total_slab_gain_inr: float = 0.0
    exemption_112a_used_inr: float = 0.0
    exemption_112a_remaining_inr: float = LTCG_ANNUAL_EXEMPTION_LIMIT
    total_tax_inr: float = 0.0


def apply_invit_distribution(
    lots: list[InstrumentTaxLot],
    distribution: InvitDistributionRecord,
) -> dict[str, float]:
    """
    Track InvIT cash distributions separately:
      - Interest & dividend are taxable income at investor slab rate.
      - Capital repayment reduces cost basis across active lots of that InvIT.
    """
    active_lots = [
        lot
        for lot in lots
        if lot.instrument_id == distribution.instrument_id
        and lot.tax_regime == "LISTED_INVIT_12M"
        and lot.units > 0
    ]
    total_units = sum(lot.units for lot in active_lots)
    repayment_per_unit = (
        distribution.capital_repayment_inr / total_units if total_units > 0 else 0.0
    )
    excess_over_basis = 0.0
    if repayment_per_unit > 0:
        for lot in active_lots:
            remaining_basis = lot.effective_cost_per_unit
            applied = min(remaining_basis, repayment_per_unit)
            lot.capital_repayment_per_unit += applied
            if repayment_per_unit > remaining_basis:
                excess_over_basis += (repayment_per_unit - remaining_basis) * lot.units

    return {
        "taxable_interest_inr": round(distribution.interest_inr, 2),
        "taxable_dividend_inr": round(distribution.dividend_inr, 2),
        "taxable_distribution_total_inr": round(distribution.taxable_income_inr, 2),
        "cost_basis_reduction_inr": round(distribution.capital_repayment_inr - excess_over_basis, 2),
        "excess_repayment_taxable_inr": round(excess_over_basis, 2),
    }


def compute_fifo_sale_tax(
    lots: list[InstrumentTaxLot],
    sale_orders: dict[str, tuple[float, float]],
    *,
    sale_date: date,
    investor_slab_rate: float = DEFAULT_SLAB_RATE,
    ltcg_112a_exemption_used_ytd: float = 0.0,
) -> SaleTaxPreview:
    """
    Compute exact 4-regime FIFO tax for a batch of sell orders.

    Parameters
    ----------
    lots : list[InstrumentTaxLot]
        Available tax lots across instruments.
    sale_orders : dict[str, tuple[float, float]]
        Mapping of ``instrument_id -> (units_to_sell, sale_price_per_unit)``.
    sale_date : date
        Execution date for holding-period boundary evaluation.
    investor_slab_rate : float
        Marginal income tax slab rate (e.g., 0.30) for NON_EQUITY_FOF_24M STCG
        and SPECIFIED_DEBT_50AA.
    ltcg_112a_exemption_used_ytd : float
        Amount of the ₹1,25,000 Section 112A annual exemption already consumed.
    """
    remaining_112a = max(0.0, LTCG_ANNUAL_EXEMPTION_LIMIT - ltcg_112a_exemption_used_ytd)
    breakdowns: list[LotTaxBreakdown] = []

    total_stcg = 0.0
    total_ltcg_112a = 0.0
    total_ltcg_non_112a = 0.0
    total_slab = 0.0
    exemption_used = 0.0
    total_tax = 0.0

    for instrument_id, (units_requested, sale_price) in sale_orders.items():
        if units_requested <= 0:
            continue

        inst_lots = sorted(
            (lot for lot in lots if lot.instrument_id == instrument_id and lot.units > 0),
            key=lambda l: (l.purchase_date, l.lot_id),
        )
        units_left = float(units_requested)

        for lot in inst_lots:
            if units_left <= 1e-9:
                break
            units_sold = min(lot.units, units_left)
            units_left -= units_sold

            if lot.tax_regime == "EQUITY_112A":
                coa = compute_section_112a_coa(
                    lot.purchase_date,
                    lot.effective_cost_per_unit,
                    fmv_jan31_2018=lot.fmv_jan31_2018,
                    sale_price=sale_price,
                )
            else:
                coa = lot.effective_cost_per_unit

            gross_gain = (sale_price - coa) * units_sold
            holding_days = max(0, (sale_date - lot.purchase_date).days)
            exemption = 0.0

            if lot.tax_regime == "EQUITY_112A":
                if is_long_term_holding(lot.purchase_date, sale_date, 12):
                    gain_type: Literal["STCG", "LTCG", "SLAB"] = "LTCG"
                    rate = LTCG_RATE
                    if gross_gain > 0 and remaining_112a > 0:
                        exemption = min(gross_gain, remaining_112a)
                        remaining_112a -= exemption
                        exemption_used += exemption
                    total_ltcg_112a += gross_gain
                else:
                    gain_type = "STCG"
                    rate = STCG_RATE
                    total_stcg += gross_gain

            elif lot.tax_regime == "NON_EQUITY_FOF_24M":
                # Zero 112A exemption! <= 24m at slab rate; > 24m at 12.5% flat.
                if is_long_term_holding(lot.purchase_date, sale_date, 24):
                    gain_type = "LTCG"
                    rate = LTCG_RATE
                    total_ltcg_non_112a += gross_gain
                else:
                    gain_type = "SLAB"
                    rate = investor_slab_rate
                    total_slab += gross_gain

            elif lot.tax_regime == "SPECIFIED_DEBT_50AA":
                # Always investor slab rate regardless of holding period.
                gain_type = "SLAB"
                rate = investor_slab_rate
                total_slab += gross_gain

            elif lot.tax_regime == "LISTED_INVIT_12M":
                # Capital gains: <= 12m @ 20%, > 12m @ 12.5% (no 112A exemption).
                if is_long_term_holding(lot.purchase_date, sale_date, 12):
                    gain_type = "LTCG"
                    rate = LTCG_RATE
                    total_ltcg_non_112a += gross_gain
                else:
                    gain_type = "STCG"
                    rate = STCG_RATE
                    total_stcg += gross_gain
            else:
                raise ValueError(f"Unsupported tax regime: {lot.tax_regime}")

            taxable_gain = max(0.0, gross_gain - exemption)
            tax_inr = taxable_gain * rate
            total_tax += tax_inr

            breakdowns.append(
                LotTaxBreakdown(
                    lot_id=lot.lot_id,
                    instrument_id=instrument_id,
                    tax_regime=lot.tax_regime,
                    units_sold=round(units_sold, 6),
                    purchase_date=lot.purchase_date,
                    sale_date=sale_date,
                    holding_days=holding_days,
                    gain_type=gain_type,
                    effective_cost_per_unit=round(coa, 4),
                    sale_price=round(sale_price, 4),
                    gross_gain_inr=round(gross_gain, 2),
                    exemption_applied_inr=round(exemption, 2),
                    taxable_gain_inr=round(taxable_gain, 2),
                    tax_rate=rate,
                    tax_inr=round(tax_inr, 2),
                )
            )

    return SaleTaxPreview(
        lot_breakdowns=breakdowns,
        total_stcg_inr=round(total_stcg, 2),
        total_ltcg_112a_inr=round(total_ltcg_112a, 2),
        total_ltcg_non_112a_inr=round(total_ltcg_non_112a, 2),
        total_slab_gain_inr=round(total_slab, 2),
        exemption_112a_used_inr=round(exemption_used, 2),
        exemption_112a_remaining_inr=round(remaining_112a, 2),
        total_tax_inr=round(total_tax, 2),
    )
