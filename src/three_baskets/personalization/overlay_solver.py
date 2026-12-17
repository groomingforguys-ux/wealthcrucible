"""Core Model + Client Constraint Overlay Solver (Equity, Multi-Asset, MF)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from typing import Any

from src.three_baskets.engine.solver import (
    InvestmentPlanResult,
    compute_dynamic_min_ticket_inr,
    solve_initial_investment,
)
from src.three_baskets.models import (
    BasketConstituentModel,
    BasketModel,
    ClientRegulatoryMode,
    InstrumentModel,
    ProposedLeg,
)
from src.three_baskets.personalization.models import (
    ClientPortfolioConstraintsModel,
    HouseholdContext,
    PersonalizedTargetWeight,
    SuitabilityStatus,
)
from src.three_baskets.personalization.risk_ips import evaluate_suitability

INSTRUMENT_SECTOR_MAP: dict[str, str] = {
    "HDFCBANK": "FINANCIALS",
    "ICICIBANK": "FINANCIALS",
    "INFY": "IT",
    "TCS": "IT",
    "RELIANCE": "ENERGY",
    "LT": "INDUSTRIALS",
    "BHARTIARTL": "TELECOM",
    "ITC": "FMCG",
    "SUNPHARMA": "HEALTHCARE",
    "TITAN": "CONSUMER",
    "BEL": "INDUSTRIALS",
    "TRENT": "CONSUMER",
}


@dataclass(frozen=True)
class OverlaySolveResult:
    basket_slug: str
    suitability_status: SuitabilityStatus
    tracking_error_bps: int
    solver_notes: dict[str, Any]
    target_weights: list[PersonalizedTargetWeight]
    order_plan: InvestmentPlanResult


def _normalize_to_10000_bps(raw_weights: dict[str, float]) -> dict[str, int]:
    """Largest-remainder integer bps normalization summing strictly to 10,000."""
    positive = {k: max(0.0, v) for k, v in raw_weights.items() if v > 0}
    total = sum(positive.values())
    if total <= 0:
        raise ValueError("Cannot normalize zero weights to 10000 bps")

    scaled = {k: (v / total) * 10000.0 for k, v in positive.items()}
    floored = {k: int(math.floor(val)) for k, val in scaled.items()}
    # Ensure every active constituent has at least 1 bps
    for k, val in floored.items():
        if val == 0:
            floored[k] = 1

    remainder = 10000 - sum(floored.values())
    if remainder > 0:
        by_frac = sorted(scaled.keys(), key=lambda k: scaled[k] - floored[k], reverse=True)
        for idx in range(remainder):
            floored[by_frac[idx % len(by_frac)]] += 1
    elif remainder < 0:
        by_size = sorted(floored.keys(), key=lambda k: floored[k], reverse=True)
        for idx in range(-remainder):
            k = by_size[idx % len(by_size)]
            if floored[k] > 1:
                floored[k] -= 1
    return floored


def _cap_and_normalize_bps(
    raw_weights: dict[str, float],
    max_single_bps: int,
    floors_bps: dict[str, int] | None = None,
) -> dict[str, int]:
    """Iteratively cap single weights at `max_single_bps` while honoring `floors_bps`."""
    floors = floors_bps or {}
    w = _normalize_to_10000_bps(raw_weights)
    for _ in range(12):
        over = {k: v - max_single_bps for k, v in w.items() if v > max_single_bps and k not in floors}
        if not over:
            break
        excess = sum(over.values())
        for k in over:
            w[k] = max_single_bps
        under = [k for k, v in w.items() if v < max_single_bps and k not in over]
        if not under:
            break
        under_sum = sum(w[k] for k in under)
        for k in under:
            add = round(excess * (w[k] / under_sum)) if under_sum > 0 else (excess // len(under))
            w[k] = min(max_single_bps, w[k] + add)
        w = _normalize_to_10000_bps({k: float(v) for k, v in w.items()})
    return w


def compute_tracking_error_bps(
    base_weights_bps: dict[str, int],
    custom_weights_bps: dict[str, int],
    price_series: dict[str, list[tuple[date, float, float]]],
) -> int:
    """Compute ex-post annualized tracking error (in bps) from real TRI history."""
    all_ids = set(base_weights_bps) | set(custom_weights_bps)
    date_maps: dict[str, dict[date, float]] = {}
    common_dates: set[date] | None = None
    for iid in all_ids:
        pts = price_series.get(iid) or []
        if not pts:
            continue
        dmap = {d: tri for d, _raw, tri in pts}
        date_maps[iid] = dmap
        dset = set(dmap.keys())
        common_dates = dset if common_dates is None else (common_dates & dset)

    if not common_dates or len(common_dates) < 10:
        # Fallback proxy when history is unavailable
        l1 = sum(abs(base_weights_bps.get(i, 0) - custom_weights_bps.get(i, 0)) for i in all_ids)
        return int(round(l1 * 0.08))

    sorted_dates = sorted(common_dates)
    active_diffs: list[float] = []
    for i in range(1, len(sorted_dates)):
        d0, d1 = sorted_dates[i - 1], sorted_dates[i]
        r_base = 0.0
        r_cust = 0.0
        for iid in all_ids:
            dmap = date_maps.get(iid)
            if not dmap:
                continue
            ret = (dmap[d1] / dmap[d0]) - 1.0
            r_base += (base_weights_bps.get(iid, 0) / 10000.0) * ret
            r_cust += (custom_weights_bps.get(iid, 0) / 10000.0) * ret
        active_diffs.append(r_cust - r_base)

    n = len(active_diffs)
    mean_d = sum(active_diffs) / n
    var = sum((x - mean_d) ** 2 for x in active_diffs) / max(1, n - 1)
    ann_te = math.sqrt(var) * math.sqrt(252.0)
    return int(round(ann_te * 10000.0))


def solve_personalized_overlay(
    basket: BasketModel,
    constituents: list[BasketConstituentModel],
    instruments: dict[str, InstrumentModel],
    prices: dict[str, float],
    price_series: dict[str, list[tuple[date, float, float]]],
    constraints: ClientPortfolioConstraintsModel,
    *,
    risk_score: int,
    risk_tier: str,
    regulatory_mode: ClientRegulatoryMode,
    household: HouseholdContext | None = None,
    as_of: date | None = None,
) -> OverlaySolveResult:
    """Compute personalized 10,000 bps target weights + tracking error + order plan."""
    eval_date = as_of or date.today()
    suitability, suit_reason = evaluate_suitability(
        risk_score,
        risk_tier,  # type: ignore[arg-type]
        basket.slug,
        regulatory_mode=regulatory_mode,
        allow_suitability_override=constraints.allow_suitability_override,
        override_acknowledgement=constraints.override_acknowledgement,
    )

    notes: dict[str, Any] = {"suitability_note": suit_reason}
    base_map = {c.instrument_id: c.target_weight_bps for c in constituents}
    excl_isins = {x.upper() for x in constraints.excluded_isins}
    excl_sectors = {x.upper() for x in constraints.excluded_sectors}
    dns_isins = {x.upper() for x in constraints.do_not_sell_isins}

    # Filter exclusions (never exclude do_not_sell)
    active_constituents: list[BasketConstituentModel] = []
    excluded_symbols: list[str] = []
    for c in constituents:
        inst = instruments[c.instrument_id]
        sector = INSTRUMENT_SECTOR_MAP.get(inst.symbol.upper(), "")
        is_dns = inst.isin.upper() in dns_isins or inst.symbol.upper() in dns_isins
        is_excl = (
            inst.isin.upper() in excl_isins
            or inst.symbol.upper() in excl_isins
            or (sector and sector in excl_sectors)
        )
        if is_excl and not is_dns:
            excluded_symbols.append(inst.symbol)
            continue
        active_constituents.append(c)

    if not active_constituents:
        raise ValueError("All constituents were excluded by client constraints.")
    if excluded_symbols:
        notes["excluded_instruments"] = excluded_symbols

    raw_weights: dict[str, float] = {c.instrument_id: float(c.target_weight_bps) for c in active_constituents}

    # --- Basket-Specific Personalization ---
    if basket.category == "MULTI_ASSET":
        # 1. Continuous Risk-Score Blending (1..100)
        alpha = max(0.0, min(1.0, (risk_score - 1) / 99.0))
        eq_target = 2500.0 + alpha * (6000.0 - 2500.0)       # 25% -> 60%
        gold_target = 1500.0                                  # 15%
        reit_target = 2000.0 - alpha * (2000.0 - 1500.0)      # 20% -> 15%
        debt_target = 10000.0 - eq_target - gold_target - reit_target  # 40% -> 10%

        # 2. Household Asset-Aware Tilts
        if household:
            total_hh = (
                constraints.capital_inr
                + household.physical_real_estate_inr
                + household.employer_stock_inr
                + household.existing_sgb_gold_inr
                + household.liquid_cash_fd_inr
            )
            if total_hh > 0:
                re_share = household.physical_real_estate_inr / total_hh
                sgb_share = household.existing_sgb_gold_inr / total_hh
                if re_share > 0.30 and reit_target > 500.0:
                    trim = min(reit_target - 500.0, reit_target * min(0.65, re_share))
                    reit_target -= trim
                    eq_target += trim * 0.5
                    debt_target += trim * 0.5
                    notes["household_real_estate_tilt"] = f"Trimmed REIT sleeve by {trim/100:.1f}% (real estate {re_share*100:.0f}% of net worth)"
                if sgb_share > 0.10 and gold_target > 500.0:
                    trim_g = min(gold_target - 500.0, gold_target * min(0.60, sgb_share * 2.0))
                    gold_target -= trim_g
                    debt_target += trim_g
                    notes["household_sgb_tilt"] = f"Trimmed Gold/Silver sleeve by {trim_g/100:.1f}% (existing SGB/Gold {sgb_share*100:.0f}% of net worth)"

        # 3. Glide-Path De-Risking (< 5 years to goal)
        if constraints.glide_path_target_date:
            years_left = max(0.0, (constraints.glide_path_target_date - eval_date).days / 365.25)
            if years_left < 5.0:
                shift_ratio = (5.0 - years_left) / 5.0 * 0.65
                shift_bps = eq_target * shift_ratio
                eq_target -= shift_bps
                debt_target += shift_bps
                notes["glide_path_derisk"] = f"Shifted {shift_bps/100:.1f}% Equity -> Debt/Cash ({years_left:.1f}y to goal)"

        sleeve_targets = {
            "CORE_EQUITY": eq_target,
            "GOLD_SILVER": gold_target,
            "REIT_INVIT": reit_target,
            "DEBT_CASH": debt_target,
        }
        sleeve_sums: dict[str, float] = {}
        for c in active_constituents:
            sleeve_sums[c.sleeve] = sleeve_sums.get(c.sleeve, 0.0) + c.target_weight_bps
        for c in active_constituents:
            sl_sum = sleeve_sums.get(c.sleeve, 1.0)
            raw_weights[c.instrument_id] = sleeve_targets.get(c.sleeve, 0.0) * (c.target_weight_bps / sl_sum)

        final_bps = _normalize_to_10000_bps(raw_weights)

    elif basket.category == "EQUITY":
        # 1. Pure Sleeve Blending for EVERY client (continuous risk_score 1..100)
        from src.three_baskets.personalization.risk_ips import compute_pure_equity_sleeve_blend

        sleeve_targets = compute_pure_equity_sleeve_blend(risk_score)
        sleeve_sums: dict[str, float] = {}
        for c in active_constituents:
            sleeve_sums[c.sleeve] = sleeve_sums.get(c.sleeve, 0.0) + c.target_weight_bps
        if len(sleeve_sums) > 1:
            for c in active_constituents:
                if c.sleeve in sleeve_targets and sleeve_sums.get(c.sleeve, 0.0) > 0:
                    raw_weights[c.instrument_id] = sleeve_targets[c.sleeve] * (
                        c.target_weight_bps / sleeve_sums[c.sleeve]
                    )
            notes["equity_sleeve_blend_bps"] = sleeve_targets

        # 2. Automatic Household Employer-Stock Concentration Trim for EVERY client
        if household and household.employer_tickers:
            emp_set = {t.upper() for t in household.employer_tickers}
            trimmed_emp: list[str] = []
            for c in active_constituents:
                inst = instruments[c.instrument_id]
                is_dns = inst.isin.upper() in dns_isins or inst.symbol.upper() in dns_isins
                if inst.symbol.upper() in emp_set and not is_dns and len(active_constituents) > 3:
                    raw_weights[c.instrument_id] = raw_weights.get(c.instrument_id, 0.0) * 0.25
                    trimmed_emp.append(inst.symbol)
            if trimmed_emp:
                notes["employer_concentration_trim"] = (
                    f"Reduced employer ticker(s) {', '.join(trimmed_emp)} by 75% to avoid double concentration"
                )

        # 3. Capital-Adaptive Subset Solver: if capital < full ticket, select subset keeping integer error <= 1.5%
        min_full_ticket = compute_dynamic_min_ticket_inr(
            active_constituents,
            instruments,
            prices,
            execution_rail="DEMAT_EXCHANGE",
        )
        subset_constituents = list(active_constituents)
        if constraints.capital_inr < min_full_ticket and len(active_constituents) > 6:
            ranked = sorted(
                active_constituents,
                key=lambda c: (prices.get(c.instrument_id, 1000.0) / max(1.0, raw_weights.get(c.instrument_id, 1.0))),
            )
            chosen = ranked[:8]
            chosen_bps: dict[str, int] | None = None
            best_err = float("inf")
            for k in range(len(ranked), 4, -1):
                candidate = ranked[:k]
                eff_cap = max(constraints.max_single_weight_bps, math.ceil(10000 / k) + 300)
                cand_bps = _cap_and_normalize_bps(
                    {c.instrument_id: raw_weights[c.instrument_id] for c in candidate},
                    eff_cap,
                )
                plan_test = solve_initial_investment(
                    basket,
                    candidate,
                    instruments,
                    prices,
                    constraints.capital_inr,
                    target_override_bps=cand_bps,
                )
                if plan_test.max_weight_error_pct < best_err:
                    best_err = plan_test.max_weight_error_pct
                    chosen = candidate
                    chosen_bps = cand_bps
                if plan_test.max_weight_error_pct <= 1.5:
                    chosen = candidate
                    chosen_bps = cand_bps
                    break
            subset_constituents = chosen
            raw_weights = {c.instrument_id: raw_weights[c.instrument_id] for c in subset_constituents}
            notes["capital_adaptive_subset"] = (
                f"Adapted {len(active_constituents)} -> {len(subset_constituents)} liquid constituents for ₹{constraints.capital_inr:,.0f} ticket"
            )
            eff_cap = max(constraints.max_single_weight_bps, math.ceil(10000 / len(subset_constituents)) + 300)
            final_bps = chosen_bps if chosen_bps is not None else _cap_and_normalize_bps(raw_weights, eff_cap)
            active_constituents = subset_constituents
        else:
            final_bps = _cap_and_normalize_bps(raw_weights, constraints.max_single_weight_bps)

    else:
        # RTA_MF: Automated Layer-2 Personalization Overlay for EVERY client
        if household:
            total_hh = (
                constraints.capital_inr
                + household.physical_real_estate_inr
                + household.employer_stock_inr
                + household.existing_sgb_gold_inr
                + household.liquid_cash_fd_inr
            )
            if total_hh > 0:
                re_share = household.physical_real_estate_inr / total_hh
                sgb_share = household.existing_sgb_gold_inr / total_hh
                ballast_ids = [c.instrument_id for c in active_constituents if c.sleeve in ("BALLAST", "ARBITRAGE")]
                core_ids = [c.instrument_id for c in active_constituents if c.sleeve in ("CORE_EQUITY", "FLEXI_CAP")]
                re_ids = [c.instrument_id for c in active_constituents if c.sleeve in ("REAL_ASSETS", "REIT_INVIT")]
                gold_ids = [c.instrument_id for c in active_constituents if c.sleeve in ("DIVERSIFIER", "GOLD_SILVER")]

                if re_share > 0.30 and re_ids and (core_ids or ballast_ids):
                    reclaimed = 0.0
                    for rid in re_ids:
                        trim = raw_weights[rid] * min(0.50, re_share)
                        raw_weights[rid] -= trim
                        reclaimed += trim
                    targets = ballast_ids or core_ids
                    for tid in targets:
                        raw_weights[tid] += reclaimed / len(targets)
                    notes["mf_household_real_estate_tilt"] = (
                        f"Trimmed Real Assets/REITs by {reclaimed/100:.1f}% (existing real estate {re_share*100:.0f}% of net worth)"
                    )

                if sgb_share > 0.10 and gold_ids and (ballast_ids or core_ids):
                    reclaimed_g = 0.0
                    for gid in gold_ids:
                        trim_g = raw_weights[gid] * min(0.50, sgb_share * 1.5)
                        raw_weights[gid] -= trim_g
                        reclaimed_g += trim_g
                    targets_g = ballast_ids or core_ids
                    for tid in targets_g:
                        raw_weights[tid] += reclaimed_g / len(targets_g)
                    notes["mf_household_sgb_tilt"] = (
                        f"Trimmed Gold/Silver FoF by {reclaimed_g/100:.1f}% (existing SGB/Gold {sgb_share*100:.0f}% of net worth)"
                    )

        # Glide-Path De-Risking (< 5 years to goal) into Ballast/Arbitrage
        if constraints.glide_path_target_date:
            years_left = max(0.0, (constraints.glide_path_target_date - eval_date).days / 365.25)
            ballast_ids = [c.instrument_id for c in active_constituents if c.sleeve in ("BALLAST", "ARBITRAGE")]
            eq_ids = [
                c.instrument_id
                for c in active_constituents
                if c.sleeve in ("CORE_EQUITY", "FLEXI_CAP", "SMALL_CAP_SATELLITE", "SMALL_CAP")
            ]
            if years_left < 5.0 and ballast_ids and eq_ids:
                shift_ratio = (5.0 - years_left) / 5.0 * 0.55
                shifted = 0.0
                for eid in eq_ids:
                    delta = raw_weights[eid] * shift_ratio
                    raw_weights[eid] -= delta
                    shifted += delta
                for bid in ballast_ids:
                    raw_weights[bid] += shifted / len(ballast_ids)
                notes["mf_glide_path_derisk"] = (
                    f"Shifted {shifted/100:.1f}% Equity MF -> Arbitrage/Ballast ({years_left:.1f}y to goal)"
                )

        final_bps = _normalize_to_10000_bps(raw_weights)

    te_bps = compute_tracking_error_bps(base_map, final_bps, price_series)

    target_weights: list[PersonalizedTargetWeight] = []
    for c in active_constituents:
        inst = instruments[c.instrument_id]
        t_bps = final_bps[c.instrument_id]
        b_bps = base_map.get(c.instrument_id, 0)
        is_dns = inst.isin.upper() in dns_isins or inst.symbol.upper() in dns_isins
        target_weights.append(
            PersonalizedTargetWeight(
                instrument_id=inst.id,
                isin=inst.isin,
                symbol=inst.symbol,
                name=inst.name,
                sleeve=c.sleeve,
                execution_rail=inst.execution_rail,
                base_weight_bps=b_bps,
                target_weight_bps=t_bps,
                delta_bps=t_bps - b_bps,
                locked_do_not_sell=is_dns,
            )
        )

    order_plan = solve_initial_investment(
        basket,
        active_constituents,
        instruments,
        prices,
        constraints.capital_inr,
        target_override_bps=final_bps,
    )

    return OverlaySolveResult(
        basket_slug=basket.slug,
        suitability_status=suitability,
        tracking_error_bps=te_bps,
        solver_notes=notes,
        target_weights=target_weights,
        order_plan=order_plan,
    )


def solve_dynamic_sip_routing(
    basket: BasketModel,
    constituents: list[BasketConstituentModel],
    instruments: dict[str, InstrumentModel],
    prices: dict[str, float],
    current_holdings_inr: dict[str, float],
    monthly_sip_inr: float,
    *,
    target_override_bps: dict[str, int] | None = None,
) -> list[ProposedLeg]:
    """Route 100% of monthly SIP into the most underweight sleeves first (zero sells, zero tax)."""
    if monthly_sip_inr <= 0:
        return []

    cur_total = sum(max(0.0, current_holdings_inr.get(c.instrument_id, 0.0)) for c in constituents)
    post_total = cur_total + monthly_sip_inr

    deficits: list[tuple[float, BasketConstituentModel]] = []
    for c in constituents:
        w_bps = target_override_bps[c.instrument_id] if (target_override_bps and c.instrument_id in target_override_bps) else c.target_weight_bps
        tgt_val = post_total * (w_bps / 10000.0)
        cur_val = max(0.0, current_holdings_inr.get(c.instrument_id, 0.0))
        deficit = max(0.0, tgt_val - cur_val)
        if deficit > 0:
            deficits.append((deficit, c))

    if not deficits:
        # Fallback to standard proportional split
        return solve_initial_investment(
            basket, constituents, instruments, prices, monthly_sip_inr, target_override_bps=target_override_bps
        ).legs

    deficits.sort(key=lambda x: x[0], reverse=True)
    total_def = sum(d for d, _ in deficits)
    legs: list[ProposedLeg] = []
    remaining_sip = monthly_sip_inr
    seq = 0

    for idx, (def_val, c) in enumerate(deficits):
        inst = instruments[c.instrument_id]
        raw_alloc = remaining_sip if idx == len(deficits) - 1 else min(remaining_sip, monthly_sip_inr * (def_val / total_def))
        if raw_alloc <= 0:
            continue

        if basket.execution_rail == "RTA_MF":
            min_amt = max(inst.metadata.min_additional_amt, 100.0)
            mult = max(inst.metadata.investment_multiples, 1.0)
            if raw_alloc < min_amt:
                continue
            snapped = math.floor(raw_alloc / mult) * mult
            if snapped < min_amt:
                continue
            remaining_sip -= snapped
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
                    reason=f"Dynamic SIP to underweight {c.sleeve}",
                )
            )
            seq += 1
        else:
            price = prices.get(inst.id, 0.0)
            if price <= 0:
                continue
            qty = int(math.floor(raw_alloc / price))
            if qty <= 0:
                continue
            val = qty * price
            remaining_sip -= val
            legs.append(
                ProposedLeg(
                    instrument_id=inst.id,
                    symbol=inst.symbol,
                    name=inst.name,
                    side="BUY",
                    execution_rail="DEMAT_EXCHANGE",
                    quantity_or_amount=float(qty),
                    estimated_value_inr=round(val, 2),
                    limit_price=round(price * 1.003, 2),
                    sequence_order=seq,
                    reason=f"Dynamic SIP to underweight {c.sleeve}",
                )
            )
            seq += 1

    return legs


def compute_reit_distribution_reinvestment(
    constituents: list[BasketConstituentModel],
    instruments: dict[str, InstrumentModel],
    prices: dict[str, float],
    current_holdings_inr: dict[str, float],
    distribution_cash_inr: float,
) -> list[ProposedLeg]:
    """Route quarterly REIT/InvIT cash payouts straight into the most underweight sleeve."""
    if distribution_cash_inr <= 0:
        return []
    cur_total = sum(max(0.0, current_holdings_inr.get(c.instrument_id, 0.0)) for c in constituents) + distribution_cash_inr
    most_underweight = max(
        constituents,
        key=lambda c: (cur_total * (c.target_weight_bps / 10000.0)) - current_holdings_inr.get(c.instrument_id, 0.0),
    )
    inst = instruments[most_underweight.instrument_id]
    price = prices.get(inst.id, 0.0)
    if price <= 0:
        return []
    qty = int(math.floor(distribution_cash_inr / price))
    if qty <= 0:
        return []
    return [
        ProposedLeg(
            instrument_id=inst.id,
            symbol=inst.symbol,
            name=inst.name,
            side="BUY",
            execution_rail="DEMAT_EXCHANGE",
            quantity_or_amount=float(qty),
            estimated_value_inr=round(qty * price, 2),
            limit_price=round(price * 1.003, 2),
            sequence_order=0,
            reason=f"Reinvest quarterly REIT/InvIT distribution into underweight {most_underweight.sleeve}",
        )
    ]
