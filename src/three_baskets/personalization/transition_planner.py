"""Tax-Aware Transition Planner ('Bring What You Have') for Legacy CAS / Demat Lots."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from src.three_baskets.personalization.models import (
    ExternalHoldingLot,
    PersonalizedTargetWeight,
    ScheduledTransitionLegModel,
    TransitionPlanModel,
)


def _next_fy_april_2(as_of: date) -> date:
    if as_of.month >= 4:
        return date(as_of.year + 1, 4, 2)
    return date(as_of.year, 4, 2)


def build_transition_plan(
    client_id: str,
    target_allocation_id: str,
    legacy_lots: list[ExternalHoldingLot],
    target_weights: list[PersonalizedTargetWeight],
    *,
    do_not_sell_isins: list[str] | None = None,
    annual_ltcg_tax_budget_inr: float = 125000.0,
    as_of: date | None = None,
) -> TransitionPlanModel:
    """Bucket legacy FIFO lots into KEEP_AND_MAP, SELL_NOW, and STAGED_EXIT."""
    eval_date = as_of or date.today()
    target_isins = {t.isin.upper() for t in target_weights}
    dns_isins = {x.upper() for x in (do_not_sell_isins or [])}

    ordered_lots = sorted(legacy_lots, key=lambda l: l.purchase_date)
    legs: list[ScheduledTransitionLegModel] = []

    remaining_ltcg_budget = max(0.0, annual_ltcg_tax_budget_inr)
    est_exit_load_now = 0.0
    est_stcg_now = 0.0
    est_ltcg_now = 0.0
    immediate_exit_load_all = 0.0
    immediate_tax_all = 0.0

    for lot in ordered_lots:
        isin_up = lot.isin.upper()
        gain = (lot.current_price - lot.cost_basis_per_unit) * lot.units
        holding_days = (eval_date - lot.purchase_date).days
        ltcg_days = 730 if (lot.asset_class == "MF" and "GOLD" in lot.name.upper()) else 365
        is_ltcg = holding_days >= ltcg_days
        in_exit_load = lot.exit_load_days > 0 and lot.exit_load_bps > 0 and holding_days < lot.exit_load_days
        exit_load_fee = (lot.current_value * (lot.exit_load_bps / 10000.0)) if in_exit_load else 0.0

        # Immediate liquidation baseline (for savings comparison)
        if isin_up not in target_isins and isin_up not in dns_isins:
            immediate_exit_load_all += exit_load_fee
            if gain > 0:
                immediate_tax_all += gain * (0.125 if is_ltcg else 0.20)

        # 1. KEEP_AND_MAP
        if isin_up in target_isins or isin_up in dns_isins:
            legs.append(
                ScheduledTransitionLegModel(
                    id=f"tleg-{uuid.uuid4().hex[:8]}",
                    isin=lot.isin,
                    symbol=lot.symbol,
                    name=lot.name,
                    action="KEEP_AND_MAP",
                    scheduled_date=eval_date,
                    units_or_amount=lot.units,
                    estimated_value_inr=round(lot.current_value, 2),
                    reason="Matches target basket or locked in do-not-sell list",
                    estimated_gain_inr=round(gain, 2),
                    estimated_exit_load_inr=0.0,
                )
            )
            continue

        # 2. Loss lots or zero-gain lots with no exit load -> SELL_NOW
        if gain <= 0 and not in_exit_load:
            legs.append(
                ScheduledTransitionLegModel(
                    id=f"tleg-{uuid.uuid4().hex[:8]}",
                    isin=lot.isin,
                    symbol=lot.symbol,
                    name=lot.name,
                    action="SELL_NOW",
                    scheduled_date=eval_date,
                    units_or_amount=lot.units,
                    estimated_value_inr=round(lot.current_value, 2),
                    reason="Tax-loss / zero-gain lot with zero exit load — liquidate immediately",
                    estimated_gain_inr=round(gain, 2),
                    estimated_exit_load_inr=0.0,
                )
            )
            continue

        # 3. Inside exit-load window or STCG window -> STAGED_EXIT on exact unlock date
        if in_exit_load or (gain > 0 and not is_ltcg):
            unlock_days = max(lot.exit_load_days, ltcg_days) + 1
            unlock_date = lot.purchase_date + timedelta(days=unlock_days)
            if unlock_date <= eval_date:
                unlock_date = eval_date + timedelta(days=1)
            legs.append(
                ScheduledTransitionLegModel(
                    id=f"tleg-{uuid.uuid4().hex[:8]}",
                    isin=lot.isin,
                    symbol=lot.symbol,
                    name=lot.name,
                    action="STAGED_EXIT",
                    scheduled_date=unlock_date,
                    units_or_amount=lot.units,
                    estimated_value_inr=round(lot.current_value, 2),
                    reason=f"Staged until {unlock_date.isoformat()} to avoid exit load / STCG ({holding_days}d held)",
                    estimated_gain_inr=round(gain, 2),
                    estimated_exit_load_inr=0.0,
                )
            )
            continue

        # 4. Profitable LTCG lot -> fit inside annual_ltcg_tax_budget_inr, stage remainder to next FY Apr 2
        if gain <= remaining_ltcg_budget:
            remaining_ltcg_budget -= gain
            est_ltcg_now += gain
            legs.append(
                ScheduledTransitionLegModel(
                    id=f"tleg-{uuid.uuid4().hex[:8]}",
                    isin=lot.isin,
                    symbol=lot.symbol,
                    name=lot.name,
                    action="SELL_NOW",
                    scheduled_date=eval_date,
                    units_or_amount=lot.units,
                    estimated_value_inr=round(lot.current_value, 2),
                    reason="LTCG lot fits within ₹1,25,000 annual 0% tax budget",
                    estimated_gain_inr=round(gain, 2),
                    estimated_exit_load_inr=0.0,
                )
            )
        else:
            next_fy = _next_fy_april_2(eval_date)
            legs.append(
                ScheduledTransitionLegModel(
                    id=f"tleg-{uuid.uuid4().hex[:8]}",
                    isin=lot.isin,
                    symbol=lot.symbol,
                    name=lot.name,
                    action="STAGED_EXIT",
                    scheduled_date=next_fy,
                    units_or_amount=lot.units,
                    estimated_value_inr=round(lot.current_value, 2),
                    reason=f"Exceeds current FY LTCG budget — staged for {next_fy.isoformat()} (new FY exemption)",
                    estimated_gain_inr=round(gain, 2),
                    estimated_exit_load_inr=0.0,
                )
            )

    # Calculate tax saved: immediate liquidation tax (above 1.25L exemption) + immediate exit load vs staged
    immediate_taxable_ltcg = max(0.0, sum(
        (l.current_price - l.cost_basis_per_unit) * l.units
        for l in ordered_lots
        if l.isin.upper() not in target_isins
        and l.isin.upper() not in dns_isins
        and (eval_date - l.purchase_date).days >= 365
        and (l.current_price - l.cost_basis_per_unit) > 0
    ) - annual_ltcg_tax_budget_inr)
    immediate_stcg_tax = sum(
        ((l.current_price - l.cost_basis_per_unit) * l.units) * 0.20
        for l in ordered_lots
        if l.isin.upper() not in target_isins
        and l.isin.upper() not in dns_isins
        and (eval_date - l.purchase_date).days < 365
        and (l.current_price - l.cost_basis_per_unit) > 0
    )
    naive_total_tax = (immediate_taxable_ltcg * 0.125) + immediate_stcg_tax
    staged_total_tax = (est_stcg_now * 0.20) + (max(0.0, est_ltcg_now - annual_ltcg_tax_budget_inr) * 0.125)
    tax_saved = max(0.0, naive_total_tax - staged_total_tax)
    exit_load_saved = max(0.0, immediate_exit_load_all - est_exit_load_now)

    return TransitionPlanModel(
        id=f"tplan-{uuid.uuid4().hex[:10]}",
        client_id=client_id,
        target_allocation_id=target_allocation_id,
        estimated_exit_load_inr=round(est_exit_load_now, 2),
        estimated_stcg_inr=round(est_stcg_now, 2),
        estimated_ltcg_inr=round(est_ltcg_now, 2),
        tax_saved_vs_immediate_inr=round(tax_saved, 2),
        exit_load_saved_inr=round(exit_load_saved, 2),
        status="DRAFT",
        legs=legs,
    )
