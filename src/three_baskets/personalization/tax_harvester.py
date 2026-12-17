"""India Q4 FY Tax-Gain Harvesting (Sec 112A ₹1.25L Step-Up) & Loss Offset."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from src.three_baskets.personalization.models import ExternalHoldingLot


@dataclass(frozen=True)
class HarvestCandidate:
    isin: str
    name: str
    holding_days: int
    gain_type: str  # "LTCG" | "STCL" | "LTCL"
    units_to_harvest: float
    estimated_gain_or_loss_inr: float
    action: str


@dataclass(frozen=True)
class TaxHarvestResult:
    annual_ltcg_exemption_inr: float
    remaining_ltcg_exemption_inr: float
    harvestable_ltcg_gain_inr: float
    estimated_tax_saved_inr: float
    loss_offset_available_inr: float
    candidates: list[HarvestCandidate]


def preview_q4_tax_harvest(
    lots: list[ExternalHoldingLot],
    *,
    ltcg_used_ytd_inr: float = 0.0,
    annual_exemption_inr: float = 125000.0,
    as_of: date | None = None,
) -> TaxHarvestResult:
    """Scan FIFO lots >365d for 0% Sec 112A cost-basis step-up & flag STCL/LTCL offset lots."""
    eval_date = as_of or date.today()
    remaining_exempt = max(0.0, annual_exemption_inr - ltcg_used_ytd_inr)
    budget = remaining_exempt

    candidates: list[HarvestCandidate] = []
    harvested_ltcg = 0.0
    loss_offset = 0.0

    for lot in sorted(lots, key=lambda l: l.purchase_date):
        holding_days = (eval_date - lot.purchase_date).days
        in_exit_load = lot.exit_load_days > 0 and lot.exit_load_bps > 0 and holding_days < lot.exit_load_days
        if in_exit_load:
            continue  # Never trigger exit-load trap for tax harvesting

        gain_per_unit = lot.current_price - lot.cost_basis_per_unit
        total_gain = gain_per_unit * lot.units

        if total_gain < -500.0:
            loss_offset += abs(total_gain)
            candidates.append(
                HarvestCandidate(
                    isin=lot.isin,
                    name=lot.name,
                    holding_days=holding_days,
                    gain_type="LTCL" if holding_days >= 365 else "STCL",
                    units_to_harvest=lot.units,
                    estimated_gain_or_loss_inr=round(total_gain, 2),
                    action="Harvest loss to offset taxable capital gains",
                )
            )
            continue

        if holding_days >= 365 and gain_per_unit > 0 and budget > 0:
            max_units = min(lot.units, budget / gain_per_unit)
            if max_units <= 0:
                continue
            step_up_gain = max_units * gain_per_unit
            budget -= step_up_gain
            harvested_ltcg += step_up_gain
            candidates.append(
                HarvestCandidate(
                    isin=lot.isin,
                    name=lot.name,
                    holding_days=holding_days,
                    gain_type="LTCG",
                    units_to_harvest=round(max_units, 4),
                    estimated_gain_or_loss_inr=round(step_up_gain, 2),
                    action="Sell & Rebuy to permanently step up cost basis at 0% Sec 112A tax",
                )
            )

    est_tax_saved = harvested_ltcg * 0.125
    return TaxHarvestResult(
        annual_ltcg_exemption_inr=annual_exemption_inr,
        remaining_ltcg_exemption_inr=round(remaining_exempt, 2),
        harvestable_ltcg_gain_inr=round(harvested_ltcg, 2),
        estimated_tax_saved_inr=round(est_tax_saved, 2),
        loss_offset_available_inr=round(loss_offset, 2),
        candidates=candidates,
    )
