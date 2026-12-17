"""India-Aware Cash-Inflow-First & Rail-Specific Order Sizing Solver."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

from src.three_baskets.engine.drift import DriftScanResult, scan_portfolio_drift
from src.three_baskets.engine.tax_guard import evaluate_sell_tax_and_exit_load
from src.three_baskets.models import (
    BasketConstituentModel,
    BasketModel,
    ClientTaxLotModel,
    InstrumentModel,
    ProposedLeg,
)


@dataclass(frozen=True)
class InvestmentPlanResult:
    basket_slug: str
    execution_rail: str
    requested_amount_inr: float
    deployed_amount_inr: float
    cash_buffer_inr: float
    max_weight_error_pct: float
    min_recommended_ticket_inr: float
    legs: list[ProposedLeg]


@dataclass(frozen=True)
class RebalancePlanResult:
    basket_slug: str
    drift_scan: DriftScanResult
    estimated_exit_load_inr: float
    tax_warnings: list[str]
    legs: list[ProposedLeg]


def compute_dynamic_min_ticket_inr(
    constituents: list[BasketConstituentModel],
    instruments: dict[str, InstrumentModel],
    prices: dict[str, float],
    *,
    execution_rail: str,
    target_override_bps: dict[str, int] | None = None,
    max_weight_error_pct: float = 1.5,
    cash_buffer_pct: float = 0.015,
) -> float:
    """Compute the minimum investment ticket (INR) for the given basket.

    - DEMAT_EXCHANGE: ensures the smallest weighted constituent can buy at least 1 integer share
      and keeps rounding error within ±1.5% of target weights.
    - RTA_MF: ensures every constituent meets its AMC min_initial_amt.
    """
    min_tickets: list[float] = []
    for c in constituents:
        inst = instruments[c.instrument_id]
        w_bps = target_override_bps[c.instrument_id] if (target_override_bps and c.instrument_id in target_override_bps) else c.target_weight_bps
        if w_bps <= 0:
            continue
        w = w_bps / 10000.0
        if execution_rail == "RTA_MF":
            min_amt = max(inst.metadata.min_initial_amt, inst.metadata.min_additional_amt, 100.0)
            min_tickets.append(min_amt / w)
        else:
            price = prices.get(c.instrument_id, 0.0)
            if price <= 0:
                continue
            # 1 share must not exceed (w + max_weight_error_pct/100) or at least cover 1 share at weight w
            req_for_one_share = (price * inst.metadata.lot_size) / w
            req_for_tolerance = (price * inst.metadata.lot_size) / (max_weight_error_pct / 100.0)
            min_tickets.append(max(req_for_one_share, req_for_tolerance) / (1.0 - cash_buffer_pct))

    if not min_tickets:
        return 5000.0
    # Round up to clean ₹500 increment
    raw_min = max(min_tickets)
    return float(math.ceil(raw_min / 500.0) * 500)


def _limit_price_with_buffer(inst: InstrumentModel, ltp: float, side: str) -> float:
    """Apply ±0.3% limit-with-buffer for exchange orders (especially ETFs/REITs/InvITs)."""
    factor = 1.003 if side == "BUY" else 0.997
    return round(ltp * factor, 2)


def solve_initial_investment(
    basket: BasketModel,
    constituents: list[BasketConstituentModel],
    instruments: dict[str, InstrumentModel],
    prices: dict[str, float],
    amount_inr: float,
    *,
    target_override_bps: dict[str, int] | None = None,
    cash_buffer_pct: float = 0.015,
) -> InvestmentPlanResult:
    """Size a fresh lump-sum or SIP investment across the basket's constituents."""
    if amount_inr <= 0:
        raise ValueError("Investment amount must be positive")

    min_ticket = compute_dynamic_min_ticket_inr(
        constituents,
        instruments,
        prices,
        execution_rail=basket.execution_rail,
        target_override_bps=target_override_bps,
        cash_buffer_pct=cash_buffer_pct,
    )

    legs: list[ProposedLeg] = []
    deployed = 0.0

    if basket.execution_rail == "DEMAT_EXCHANGE":
        deployable = amount_inr * (1.0 - cash_buffer_pct)
        shares: dict[str, int] = {}
        residuals: list[tuple[float, str]] = []

        for c in constituents:
            inst = instruments[c.instrument_id]
            w_bps = target_override_bps[c.instrument_id] if (target_override_bps and c.instrument_id in target_override_bps) else c.target_weight_bps
            if w_bps <= 0:
                continue
            price = prices.get(c.instrument_id, 0.0)
            if price <= 0:
                continue
            target_inr = deployable * (w_bps / 10000.0)
            lot = inst.metadata.lot_size
            qty = int(math.floor(target_inr / (price * lot))) * lot
            shares[c.instrument_id] = qty
            deployed += qty * price
            rem = target_inr - (qty * price)
            residuals.append((rem, c.instrument_id))

        # Residual-minimizing greedy top-up using remaining deployable cash
        cash_left = deployable - deployed
        residuals.sort(reverse=True)
        for _, inst_id in residuals:
            inst = instruments[inst_id]
            price = prices.get(inst_id, 0.0)
            step_cost = price * inst.metadata.lot_size
            if price > 0 and cash_left >= step_cost:
                shares[inst_id] = shares.get(inst_id, 0) + inst.metadata.lot_size
                deployed += step_cost
                cash_left -= step_cost

        seq = 0
        max_err = 0.0
        for c in constituents:
            inst = instruments[c.instrument_id]
            w_bps = target_override_bps[c.instrument_id] if (target_override_bps and c.instrument_id in target_override_bps) else c.target_weight_bps
            qty = shares.get(c.instrument_id, 0)
            price = prices.get(c.instrument_id, 0.0)
            val = qty * price
            if deployed > 0 and w_bps > 0:
                actual_pct = (val / deployed) * 100.0
                target_pct = w_bps / 100.0
                max_err = max(max_err, abs(actual_pct - target_pct))
            if qty > 0:
                legs.append(
                    ProposedLeg(
                        instrument_id=inst.id,
                        symbol=inst.symbol,
                        name=inst.name,
                        side="BUY",
                        execution_rail="DEMAT_EXCHANGE",
                        quantity_or_amount=float(qty),
                        estimated_value_inr=round(val, 2),
                        limit_price=_limit_price_with_buffer(inst, price, "BUY"),
                        sequence_order=seq,
                        reason=f"Target {w_bps / 100:.1f}%",
                    )
                )
                seq += 1

        return InvestmentPlanResult(
            basket_slug=basket.slug,
            execution_rail=basket.execution_rail,
            requested_amount_inr=round(amount_inr, 2),
            deployed_amount_inr=round(deployed, 2),
            cash_buffer_inr=round(max(0.0, amount_inr - deployed), 2),
            max_weight_error_pct=round(max_err, 2),
            min_recommended_ticket_inr=min_ticket,
            legs=legs,
        )

    # RTA_MF rail: snap to min_additional_amt / min_initial_amt and investment_multiples
    seq = 0
    max_err = 0.0
    for c in constituents:
        inst = instruments[c.instrument_id]
        w_bps = target_override_bps[c.instrument_id] if (target_override_bps and c.instrument_id in target_override_bps) else c.target_weight_bps
        if w_bps <= 0:
            continue
        raw_amt = amount_inr * (w_bps / 10000.0)
        min_amt = max(inst.metadata.min_initial_amt, inst.metadata.min_additional_amt, 100.0)
        mult = max(inst.metadata.investment_multiples, 1.0)
        if raw_amt < min_amt:
            # Skip dust leg below AMC minimum
            continue
        snapped = math.floor(raw_amt / mult) * mult
        if snapped < min_amt:
            continue
        deployed += snapped
        legs.append(
            ProposedLeg(
                instrument_id=inst.id,
                symbol=inst.symbol,
                name=inst.name,
                side="BUY",
                execution_rail="RTA_MF",
                quantity_or_amount=round(snapped, 2),
                estimated_value_inr=round(snapped, 2),
                limit_price=None,
                sequence_order=seq,
                reason=f"Target {w_bps / 100:.1f}% (snapped to ₹{mult:g} multiple)",
            )
        )
        seq += 1

    if deployed > 0:
        for leg in legs:
            w_bps = target_override_bps[leg.instrument_id] if (target_override_bps and leg.instrument_id in target_override_bps) else next(
                c.target_weight_bps for c in constituents if c.instrument_id == leg.instrument_id
            )
            max_err = max(max_err, abs((leg.estimated_value_inr / deployed) * 100.0 - (w_bps / 100.0)))

    return InvestmentPlanResult(
        basket_slug=basket.slug,
        execution_rail=basket.execution_rail,
        requested_amount_inr=round(amount_inr, 2),
        deployed_amount_inr=round(deployed, 2),
        cash_buffer_inr=round(max(0.0, amount_inr - deployed), 2),
        max_weight_error_pct=round(max_err, 2),
        min_recommended_ticket_inr=min_ticket,
        legs=legs,
    )


def solve_rebalance_plan(
    basket: BasketModel,
    constituents: list[BasketConstituentModel],
    instruments: dict[str, InstrumentModel],
    prices: dict[str, float],
    holdings_inr: dict[str, float],
    *,
    inflow_cash_inr: float = 0.0,
    tax_lots: list[ClientTaxLotModel] | None = None,
    as_of: date | None = None,
    suppress_exit_load_below_inr: float = 5000.0,
    target_override_bps: dict[str, int] | None = None,
) -> RebalancePlanResult:
    """India-aware Cash-Inflow-First rebalance solver with Exit-Load/Tax Guard & Sell-Before-Buy."""
    eval_date = as_of or date.today()
    lots = tax_lots or []
    drift_scan = scan_portfolio_drift(
        holdings_inr,
        constituents,
        rebalance_drift_bps=basket.rebalance_drift_bps,
        target_override_bps=target_override_bps,
    )

    current_total = sum(max(0.0, holdings_inr.get(c.instrument_id, 0.0)) for c in constituents)
    post_inflow_total = current_total + max(0.0, inflow_cash_inr)
    if post_inflow_total <= 0:
        return RebalancePlanResult(basket.slug, drift_scan, 0.0, [], [])

    # Step 1: Cash-Inflow-First Allocator
    # Compute deficits against post-inflow target; allocate 100% of inflow_cash_inr to underweight sleeves first
    deficits: dict[str, float] = {}
    surpluses: dict[str, float] = {}
    for c in constituents:
        w_bps = target_override_bps[c.instrument_id] if (target_override_bps and c.instrument_id in target_override_bps) else c.target_weight_bps
        target_val = post_inflow_total * (w_bps / 10000.0)
        cur_val = max(0.0, holdings_inr.get(c.instrument_id, 0.0))
        diff = target_val - cur_val
        if diff > 0:
            deficits[c.instrument_id] = diff
        elif diff < 0:
            surpluses[c.instrument_id] = -diff

    inflow_allocations: dict[str, float] = {}
    remaining_inflow = max(0.0, inflow_cash_inr)
    if remaining_inflow > 0 and deficits:
        total_deficit = sum(deficits.values())
        # Allocate proportionally to deficits (capped by each deficit)
        for inst_id, def_val in sorted(deficits.items(), key=lambda kv: kv[1], reverse=True):
            share = min(def_val, remaining_inflow * (def_val / total_deficit))
            inflow_allocations[inst_id] = share
        allocated_sum = sum(inflow_allocations.values())
        leftover = remaining_inflow - allocated_sum
        if leftover > 1.0:
            # Put any leftover into the largest deficit
            top_id = max(deficits, key=lambda k: deficits[k])
            inflow_allocations[top_id] = inflow_allocations.get(top_id, 0.0) + leftover

    # After inflow allocation, recompute remaining deltas
    sell_legs: list[ProposedLeg] = []
    buy_legs: list[ProposedLeg] = []
    tax_warnings: list[str] = []
    total_exit_load = 0.0

    # If inflow alone brings drift below threshold (or no drift breached), no sells needed!
    updated_holdings = dict(holdings_inr)
    for inst_id, add_val in inflow_allocations.items():
        updated_holdings[inst_id] = updated_holdings.get(inst_id, 0.0) + add_val

    post_inflow_drift = scan_portfolio_drift(
        updated_holdings,
        constituents,
        rebalance_drift_bps=basket.rebalance_drift_bps,
        target_override_bps=target_override_bps,
    )

    need_sells = post_inflow_drift.drift_breached and bool(surpluses)

    if need_sells:
        for c in constituents:
            inst = instruments[c.instrument_id]
            surplus_inr = surpluses.get(c.instrument_id, 0.0)
            if surplus_inr <= 0:
                continue
            price = prices.get(c.instrument_id, 0.0)
            if price <= 0:
                continue

            tax_eval = evaluate_sell_tax_and_exit_load(
                inst,
                surplus_inr,
                price,
                lots,
                as_of=eval_date,
                suppress_below_inr=suppress_exit_load_below_inr,
            )
            tax_warnings.extend(tax_eval.warnings)
            if tax_eval.suppress_sell:
                tax_warnings.append(f"{inst.symbol}: sell of ₹{surplus_inr:,.0f} suppressed by Exit-Load/Tax Guard")
                continue

            if basket.execution_rail == "DEMAT_EXCHANGE":
                lot = inst.metadata.lot_size
                qty = int(math.floor(surplus_inr / (price * lot))) * lot
                if qty <= 0:
                    continue
                val = qty * price
                total_exit_load += tax_eval.exit_load_inr
                sell_legs.append(
                    ProposedLeg(
                        instrument_id=inst.id,
                        symbol=inst.symbol,
                        name=inst.name,
                        side="SELL",
                        execution_rail="DEMAT_EXCHANGE",
                        quantity_or_amount=float(qty),
                        estimated_value_inr=round(val, 2),
                        limit_price=_limit_price_with_buffer(inst, price, "SELL"),
                        sequence_order=0,  # assigned below
                        exit_load_inr=tax_eval.exit_load_inr,
                        tax_warning="; ".join(tax_eval.warnings) if tax_eval.warnings else None,
                        reason="Trim overweight sleeve",
                    )
                )
            else:
                min_amt = max(inst.metadata.min_additional_amt, 100.0)
                mult = max(inst.metadata.investment_multiples, 1.0)
                if surplus_inr < min_amt:
                    continue
                snapped = math.floor(surplus_inr / mult) * mult
                if snapped < min_amt:
                    continue
                total_exit_load += tax_eval.exit_load_inr
                sell_legs.append(
                    ProposedLeg(
                        instrument_id=inst.id,
                        symbol=inst.symbol,
                        name=inst.name,
                        side="REDEEM",
                        execution_rail="RTA_MF",
                        quantity_or_amount=round(snapped, 2),
                        estimated_value_inr=round(snapped, 2),
                        limit_price=None,
                        sequence_order=0,
                        exit_load_inr=tax_eval.exit_load_inr,
                        tax_warning="; ".join(tax_eval.warnings) if tax_eval.warnings else None,
                        reason="Redeem overweight sleeve",
                    )
                )

    # Buy legs: from inflow_allocations + proceeds of sells (when need_sells)
    for c in constituents:
        inst = instruments[c.instrument_id]
        buy_inr = inflow_allocations.get(c.instrument_id, 0.0)
        if need_sells:
            buy_inr = max(buy_inr, deficits.get(c.instrument_id, 0.0))
        if buy_inr <= 0:
            continue
        price = prices.get(c.instrument_id, 0.0)
        if price <= 0:
            continue

        if basket.execution_rail == "DEMAT_EXCHANGE":
            lot = inst.metadata.lot_size
            qty = int(math.floor(buy_inr / (price * lot))) * lot
            if qty <= 0:
                continue
            val = qty * price
            buy_legs.append(
                ProposedLeg(
                    instrument_id=inst.id,
                    symbol=inst.symbol,
                    name=inst.name,
                    side="BUY",
                    execution_rail="DEMAT_EXCHANGE",
                    quantity_or_amount=float(qty),
                    estimated_value_inr=round(val, 2),
                    limit_price=_limit_price_with_buffer(inst, price, "BUY"),
                    sequence_order=0,
                    reason="Cash-inflow-first allocation" if inflow_cash_inr > 0 else "Rebalance underweight sleeve",
                )
            )
        else:
            min_amt = max(inst.metadata.min_additional_amt, 100.0)
            mult = max(inst.metadata.investment_multiples, 1.0)
            if buy_inr < min_amt:
                continue
            snapped = math.floor(buy_inr / mult) * mult
            if snapped < min_amt:
                continue
            buy_legs.append(
                ProposedLeg(
                    instrument_id=inst.id,
                    symbol=inst.symbol,
                    name=inst.name,
                    side="BUY",
                    execution_rail="RTA_MF",
                    quantity_or_amount=round(snapped, 2),
                    estimated_value_inr=round(snapped, 2),
                    limit_price=None,
                    sequence_order=0,
                    reason="Cash-inflow-first allocation" if inflow_cash_inr > 0 else "Rebalance underweight sleeve",
                )
            )

    # Enforce strict sell-before-buy sequence_order
    ordered_legs: list[ProposedLeg] = []
    seq = 0
    for leg in sell_legs:
        ordered_legs.append(leg.model_copy(update={"sequence_order": seq}))
        seq += 1
    for leg in buy_legs:
        ordered_legs.append(leg.model_copy(update={"sequence_order": seq}))
        seq += 1

    return RebalancePlanResult(
        basket_slug=basket.slug,
        drift_scan=drift_scan,
        estimated_exit_load_inr=round(total_exit_load, 2),
        tax_warnings=tax_warnings,
        legs=ordered_legs,
    )
