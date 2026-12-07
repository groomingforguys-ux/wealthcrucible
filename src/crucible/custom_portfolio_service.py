"""
4th Offering: Custom AI Portfolio Maker & Goal-Based Rebalancer
===============================================================
Combines Crucible's institutional optimizers (HRP, Max-Sharpe, Min-Variance,
Risk-Parity) and goal-based rebalancing policies with Sikka Wealth's SEBI RIA
suitability gates, integer-share QP solver, Section 112A tax harvesting, and
point-in-time backtesting.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field

from src.backtest.basket_harness import run_basket_backtest
from src.backtest.custom_portfolio_backtest import (
    load_returns_dataframe,
    run_custom_portfolio_backtest,
)
from src.crucible.catalog import _sector_excluded, model_weights_and_sectors
from src.crucible.persist import (
    latest_assessment,
    load_tax_lots,
    persist_assessment,
    persist_proposal,
    persist_tax_lots,
)
from src.crucible.prices import load_covariance, load_latest_prices
from src.crucible.service import (
    RIA_DISCLAIMERS,
    TaxLotIn,
    _broker,
    _constraints,
    _fee_disclosure,
    _lots_from,
    _proposal_dict,
)
from src.crucible.suitability import SuitabilityAnswers, score_suitability
from src.exceptions import SuitabilityError
from src.personalization.models import ClientProfile, RiskProfile
from src.personalization.smart_sip import allocate_smart_sip
from src.personalization.solver import PersonalizationSolver
from src.personalization.tax_harvester import TaxHarvester
from src.portfolio.crucible_allocator import (
    OptimizationMethod,
    compute_optimal_weights,
)
from src.portfolio.rebalance_policies import (
    CUSTOM_EQUITY_UNIVERSE,
    RebalanceGoal,
    RebalanceMethod,
    select_personalized_policy,
)

logger = logging.getLogger(__name__)


class CustomPortfolioRequest(SuitabilityAnswers):
    client_id: str | None = None
    goal: RebalanceGoal = RebalanceGoal.MAINTAIN
    horizon_years: float = Field(default=5.0, ge=0.5, le=40.0)
    optimizer_override: OptimizationMethod | None = None
    include_tickers: list[str] = Field(default_factory=list)
    holdings: dict[str, int] = Field(default_factory=dict)
    cash_balance: float | None = None
    tax_lots: list[TaxLotIn] = Field(default_factory=list)
    ltcg_exemption_used_ytd: float = 0.0
    prefer_tax_harvest: bool = True
    run_backtest: bool = True


class BacktestPortfolioRequest(BaseModel):
    basket: Literal["SHIELD", "CORE", "EDGE"] | None = None
    custom_weights: dict[str, float] = Field(default_factory=dict)
    initial_capital: float = Field(default=1_000_000.0, gt=0)
    rebalance_interval_days: int = Field(default=30, ge=1, le=365)
    drift_corridor_pct: float = Field(default=4.0, ge=0.5, le=25.0)
    windows: list[Literal["3M", "6M", "9M", "1Y", "3Y", "5Y"]] = Field(
        default_factory=lambda: ["1Y", "3Y", "5Y"]
    )
    benchmark: Literal["nifty50", "nifty50_tri", "nifty500"] = "nifty50"


class GoalRebalanceRequest(BaseModel):
    client_id: str
    goal: RebalanceGoal = RebalanceGoal.MAINTAIN
    horizon_years: float = Field(default=5.0, ge=0.5, le=40.0)
    target_weights: dict[str, float] = Field(default_factory=dict)
    holdings: dict[str, int] = Field(default_factory=dict)
    cash_balance: float = 0.0
    new_deposit_inr: float = Field(default=0.0, ge=0.0)
    tax_lots: list[TaxLotIn] = Field(default_factory=list)
    force: bool = False
    client_consent: bool = False


def _select_custom_tickers(
    risk_profile: RiskProfile,
    excluded_sectors: list[str],
    excluded_tickers: list[str],
    include_tickers: list[str],
) -> tuple[list[str], dict[str, str]]:
    excluded_secs = {s.upper() for s in excluded_sectors if s and s.upper() != "NONE"}
    excluded_t = {t.upper() for t in excluded_tickers}

    allowed_styles = {
        RiskProfile.CONSERVATIVE: {"CORE", "QUALITY", "DEFENSIVE", "HEDGE"},
        RiskProfile.BALANCED: {"CORE", "QUALITY", "DEFENSIVE", "GROWTH", "HEDGE"},
        RiskProfile.AGGRESSIVE: {"CORE", "QUALITY", "GROWTH", "MOMENTUM"},
    }[risk_profile]

    selected: list[str] = []
    sector_map: dict[str, str] = {}

    for t in include_tickers:
        tu = t.upper()
        if tu in excluded_t:
            continue
        meta = CUSTOM_EQUITY_UNIVERSE.get(tu, {"sector": "Custom Equity", "style": "CORE"})
        if _sector_excluded(meta["sector"], excluded_secs):
            continue
        if tu not in selected:
            selected.append(tu)
            sector_map[tu] = meta["sector"]

    for ticker, meta in CUSTOM_EQUITY_UNIVERSE.items():
        if ticker in excluded_t or ticker in selected:
            continue
        if ticker in {"GOLDBEES", "LIQUIDBEES"}:
            continue
        if meta["style"] not in allowed_styles:
            continue
        if _sector_excluded(meta["sector"], excluded_secs):
            continue
        selected.append(ticker)
        sector_map[ticker] = meta["sector"]

    # Cap to a focused institutional size (up to 15 holdings)
    return selected[:15], sector_map


def build_custom_ai_portfolio(req: CustomPortfolioRequest) -> dict[str, Any]:
    """
    Build a 4th AI-personalized portfolio tailored to user needs, risk appetite,
    and financial goals using Crucible's optimizers + backtester.
    """
    if not req.client_consent:
        raise SuitabilityError(
            "Client consent is required before a SEBI RIA suitability assessment "
            "or custom portfolio recommendation can be issued."
        )

    client_id = req.client_id or f"CUSTOM_{uuid.uuid4().hex[:12].upper()}"
    scored = score_suitability(req)
    assessment_id = persist_assessment(client_id, scored, req.broker)

    appetite_map: dict[RiskProfile, Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"]] = {
        RiskProfile.CONSERVATIVE: "CONSERVATIVE",
        RiskProfile.BALANCED: "BALANCED",
        RiskProfile.AGGRESSIVE: "AGGRESSIVE",
    }
    policy = select_personalized_policy(
        risk_appetite=appetite_map[scored.risk_profile],
        goal=req.goal,
        horizon_years=req.horizon_years,
        prefer_tax_harvest=req.prefer_tax_harvest,
    )
    opt_method = req.optimizer_override or policy.optimizer

    equity_tickers, sector_map = _select_custom_tickers(
        risk_profile=scored.risk_profile,
        excluded_sectors=req.excluded_sectors,
        excluded_tickers=req.excluded_tickers,
        include_tickers=req.include_tickers,
    )
    if not equity_tickers:
        raise SuitabilityError(
            "No eligible securities remain after sector/ticker exclusions."
        )

    excluded_t_upper = {t.upper() for t in req.excluded_tickers}
    sleeve_etfs: list[str] = []
    if policy.target_gold_pct > 0 and "GOLDBEES" not in excluded_t_upper:
        sleeve_etfs.append("GOLDBEES")
        sector_map["GOLDBEES"] = "Gold ETF"
    if policy.target_debt_pct > 0 and "LIQUIDBEES" not in excluded_t_upper:
        sleeve_etfs.append("LIQUIDBEES")
        sector_map["LIQUIDBEES"] = "Liquid Debt ETF"

    all_candidate_tickers = sorted(
        set(equity_tickers) | set(sleeve_etfs) | {t.upper() for t in req.holdings}
    )
    prices, price_source = load_latest_prices(all_candidate_tickers)
    priced_equities = [t for t in equity_tickers if t in prices and prices[t] > 0]
    if not priced_equities:
        raise SuitabilityError("No priced securities available for custom portfolio.")

    returns_df = load_returns_dataframe(priced_equities, lookback_days=504)
    equity_weights = compute_optimal_weights(
        tickers=priced_equities,
        returns_df=returns_df,
        method=opt_method,
        min_weight=policy.min_position_weight,
        max_weight=policy.max_position_weight,
    )

    # Combine Equity sleeve + Gold ETF + Debt ETF into a unified multi-asset target
    eq_fraction = policy.target_equity_pct / 100.0
    model_weights: dict[str, float] = {
        t: w * eq_fraction for t, w in equity_weights.items()
    }
    if "GOLDBEES" in sleeve_etfs and prices.get("GOLDBEES", 0.0) > 0:
        model_weights["GOLDBEES"] = model_weights.get("GOLDBEES", 0.0) + (
            policy.target_gold_pct / 100.0
        )
    if "LIQUIDBEES" in sleeve_etfs and prices.get("LIQUIDBEES", 0.0) > 0:
        model_weights["LIQUIDBEES"] = model_weights.get("LIQUIDBEES", 0.0) + (
            policy.target_debt_pct / 100.0
        )
    total_model_w = sum(model_weights.values())
    if total_model_w > 0:
        model_weights = {t: round(w / total_model_w, 6) for t, w in model_weights.items()}

    holdings = {k.upper(): int(v) for k, v in req.holdings.items() if int(v) > 0}
    holding_value = sum(qty * prices.get(t, 0.0) for t, qty in holdings.items())
    cash = (
        req.cash_balance
        if req.cash_balance is not None
        else max(0.0, req.capital - holding_value)
    )
    portfolio_value = max(req.capital, holding_value + cash, 1.0)

    lots = _lots_from(req.tax_lots) or load_tax_lots(client_id)
    persist_tax_lots(client_id, lots)

    client = ClientProfile(
        client_id=client_id,
        risk_profile=scored.risk_profile,
        capital_band=scored.capital_band,
        portfolio_value=portfolio_value,
        cash_balance=cash,
        holdings=holdings,
        tax_lots=lots,
        constraints=_constraints(req, sector_map),
        drift_threshold_pct=policy.drift_corridor_pct,
        ltcg_exemption_used_ytd=req.ltcg_exemption_used_ytd,
        broker=_broker(req.broker),
    )

    ordered = sorted(set(model_weights) | set(holdings))
    ordered = [t for t in ordered if t in prices]
    sigma = load_covariance(ordered, model_weights)
    proposal = PersonalizationSolver(
        default_max_pos_weight=policy.max_position_weight,
    ).solve(
        client=client,
        model_weights=model_weights,
        prices=prices,
        sector_map=sector_map,
        covariance_matrix=sigma,
        model_tier="CUSTOM_AI",
        model_version_id=f"crucible-{opt_method.value.lower()}-v1",
    )
    proposal.suitability_rationale = (
        f"[4th Offering · {policy.policy_id}] {policy.rationale} "
        + scored.rationale
        + " "
        + proposal.suitability_rationale
    )

    payload = _proposal_dict(proposal)
    payload["target_weights"] = model_weights
    payload["policy"] = {
        "policy_id": policy.policy_id,
        "goal": policy.goal.value,
        "rebalance_method": policy.method.value,
        "optimizer": opt_method.value,
        "drift_corridor_pct": policy.drift_corridor_pct,
        "rebalance_interval_days": policy.rebalance_interval_days,
    }
    persist_proposal(
        client_id,
        proposal.proposal_id,
        "CUSTOM_AI",
        payload,
        proposal.hash_signature,
        assessment_id,
    )

    backtest_summary = None
    if req.run_backtest:
        backtest_summary = run_custom_portfolio_backtest(
            target_weights=model_weights,
            initial_capital=max(req.capital, 100_000.0),
            rebalance_interval_days=policy.rebalance_interval_days,
            drift_corridor_pct=policy.drift_corridor_pct,
            windows=("1Y", "3Y", "5Y"),
        )

    return {
        "client_id": client_id,
        "offering": "CUSTOM_AI_PORTFOLIO",
        "operating_framework": "SEBI_RIA_NON_DISCRETIONARY",
        "suitability": {
            "risk_profile": scored.risk_profile.value,
            "capacity_score": scored.capacity_score,
            "tolerance_score": scored.tolerance_score,
            "gates_applied": scored.gates_applied,
            "review_due_on": scored.review_due_on.isoformat(),
        },
        "policy": {
            "policy_id": policy.policy_id,
            "goal": policy.goal.value,
            "rebalance_method": policy.method.value,
            "optimizer": opt_method.value,
            "drift_corridor_pct": policy.drift_corridor_pct,
            "rebalance_interval_days": policy.rebalance_interval_days,
            "rationale": policy.rationale,
        },
        "allocation": {
            "equity_pct": policy.target_equity_pct,
            "debt_pct": policy.target_debt_pct,
            "gold_pct": policy.target_gold_pct,
            "equity_inr": round(req.capital * policy.target_equity_pct / 100.0, 2),
            "debt_inr": round(req.capital * policy.target_debt_pct / 100.0, 2),
            "gold_inr": round(req.capital * policy.target_gold_pct / 100.0, 2),
        },
        "target_weights": model_weights,
        "price_source": price_source,
        "proposal": payload,
        "backtest": backtest_summary,
        "fee_disclosure": _fee_disclosure(req.capital),
        "disclaimers": RIA_DISCLAIMERS,
        "execution_requires_client_confirmation": True,
    }


def backtest_any_portfolio(req: BacktestPortfolioRequest) -> dict[str, Any]:
    """Backtest either one of the 3 baskets (SHIELD/CORE/EDGE) or a custom weight map."""
    if req.basket:
        if not req.custom_weights:
            # Also allow canonical basket harness directly
            harness_res = run_basket_backtest(req.basket)
            weights, _, _ = model_weights_and_sectors(req.basket)
            custom_res = run_custom_portfolio_backtest(
                target_weights=weights,
                initial_capital=req.initial_capital,
                rebalance_interval_days=req.rebalance_interval_days,
                drift_corridor_pct=req.drift_corridor_pct,
                windows=tuple(req.windows),
                benchmark_key=req.benchmark,
            )
            return {
                "mode": "PUBLISHED_BASKET",
                "basket": req.basket,
                "published_harness_windows": harness_res.get("windows", {}),
                "simulation": custom_res,
            }
    if not req.custom_weights:
        raise SuitabilityError("Provide either 'basket' or 'custom_weights' to backtest.")

    sim = run_custom_portfolio_backtest(
        target_weights=req.custom_weights,
        initial_capital=req.initial_capital,
        rebalance_interval_days=req.rebalance_interval_days,
        drift_corridor_pct=req.drift_corridor_pct,
        windows=tuple(req.windows),
        benchmark_key=req.benchmark,
    )
    return {
        "mode": "CUSTOM_PORTFOLIO",
        "simulation": sim,
    }


def goal_based_rebalance(req: GoalRebalanceRequest) -> dict[str, Any]:
    """
    Rebalance a client's portfolio according to their active goal, appetite,
    horizon glide-path, cash-flow deposits, and Section 112A tax lots.
    """
    if not req.client_consent:
        raise SuitabilityError("Client consent is required before a goal-based rebalance.")

    row = latest_assessment(req.client_id)
    risk_profile = RiskProfile(row.risk_profile) if row else RiskProfile.BALANCED
    appetite_map: dict[RiskProfile, Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"]] = {
        RiskProfile.CONSERVATIVE: "CONSERVATIVE",
        RiskProfile.BALANCED: "BALANCED",
        RiskProfile.AGGRESSIVE: "AGGRESSIVE",
    }
    policy = select_personalized_policy(
        risk_appetite=appetite_map[risk_profile],
        goal=req.goal,
        horizon_years=req.horizon_years,
    )

    holdings = {k.upper(): int(v) for k, v in req.holdings.items() if int(v) > 0}
    if req.target_weights:
        weights = {k.upper(): float(v) for k, v in req.target_weights.items() if float(v) > 0}
        tot = sum(weights.values())
        weights = {k: v / tot for k, v in weights.items()}
        sector_map = {
            k: CUSTOM_EQUITY_UNIVERSE.get(k, {}).get("sector", "Equity")
            for k in weights
        }
    else:
        persisted_weights: dict[str, float] = {}
        try:
            from src.db.models import AdvisoryProposal
            from src.db.session import session_scope

            with session_scope() as session:
                latest_prop = (
                    session.query(AdvisoryProposal)
                    .filter_by(client_id=req.client_id, model_tier="CUSTOM_AI")
                    .order_by(AdvisoryProposal.created_at.desc())
                    .first()
                )
                if latest_prop and isinstance(latest_prop.payload, dict):
                    raw_tw = latest_prop.payload.get("target_weights") or {}
                    persisted_weights = {
                        str(k).upper(): float(v)
                        for k, v in raw_tw.items()
                        if float(v) > 0
                    }
        except Exception as exc:
            logger.debug("[CRUCIBLE] Could not load persisted CUSTOM_AI weights: %s", exc)

        if persisted_weights:
            tot = sum(persisted_weights.values())
            weights = {k: v / tot for k, v in persisted_weights.items()}
            sector_map = {
                k: CUSTOM_EQUITY_UNIVERSE.get(k, {}).get("sector", "Equity")
                for k in weights
            }
        else:
            tickers, sector_map = _select_custom_tickers(risk_profile, [], [], list(holdings.keys()))
            returns_df = load_returns_dataframe(tickers, lookback_days=504)
            weights = compute_optimal_weights(
                tickers=tickers,
                returns_df=returns_df,
                method=policy.optimizer,
                min_weight=policy.min_position_weight,
                max_weight=policy.max_position_weight,
            )

    all_tickers = sorted(set(weights) | set(holdings))
    prices, price_source = load_latest_prices(all_tickers)
    holding_val = sum(qty * prices.get(t, 0.0) for t, qty in holdings.items())
    total_cash = req.cash_balance + req.new_deposit_inr
    portfolio_val = max(holding_val + total_cash, 1.0)
    lots = _lots_from(req.tax_lots) or load_tax_lots(req.client_id)

    client = ClientProfile(
        client_id=req.client_id,
        risk_profile=risk_profile,
        portfolio_value=portfolio_val,
        cash_balance=total_cash,
        holdings=holdings,
        tax_lots=lots,
        drift_threshold_pct=policy.drift_corridor_pct,
        broker=_broker((row.answers or {}).get("broker") if row else "ZERODHA"),
    )

    # Cash-flow first policy: deploy new deposit into underweight assets without selling
    if policy.method == RebalanceMethod.CASH_FLOW and req.new_deposit_inr > 0:
        sip_trades = allocate_smart_sip(client, req.new_deposit_inr, weights, prices)
        return {
            "client_id": req.client_id,
            "status": "CASH_FLOW_REBALANCE_READY" if sip_trades else "NO_ACTION",
            "policy": {
                "policy_id": policy.policy_id,
                "goal": policy.goal.value,
                "method": policy.method.value,
                "drift_corridor_pct": policy.drift_corridor_pct,
            },
            "trades": [t.model_dump() for t in sip_trades],
            "price_source": price_source,
            "execution_requires_client_confirmation": True,
            "disclaimers": RIA_DISCLAIMERS,
        }

    ordered = [t for t in all_tickers if t in prices]
    sigma = load_covariance(ordered, weights)
    proposal = PersonalizationSolver(
        default_max_pos_weight=policy.max_position_weight,
    ).solve(
        client=client,
        model_weights=weights,
        prices=prices,
        sector_map=sector_map,
        covariance_matrix=sigma,
        model_tier="CUSTOM_AI",
        model_version_id=f"goal-{policy.policy_id.lower()}",
    )

    harvest_opps = []
    if policy.method == RebalanceMethod.TAX_AWARE and lots:
        harvest_opps = TaxHarvester().scan_client_tax_opportunities(client, prices)
        sell_tickers = {t.ticker for t in proposal.proposed_trades if t.side == "SELL"}
        proposal.net_tax_impact_inr = round(
            sum(o.estimated_tax_benefit for o in harvest_opps if o.ticker in sell_tickers),
            2,
        )

    status = "PROPOSED"
    if not proposal.proposed_trades or (
        proposal.drift_pct < policy.drift_corridor_pct and not req.force
    ):
        status = "REVIEWED_NO_ACTION"

    payload = _proposal_dict(proposal)
    persist_proposal(
        req.client_id,
        proposal.proposal_id,
        "CUSTOM_AI",
        payload,
        proposal.hash_signature,
        row.id if row else None,
        status=status,
    )

    return {
        "client_id": req.client_id,
        "status": status,
        "policy": {
            "policy_id": policy.policy_id,
            "goal": policy.goal.value,
            "method": policy.method.value,
            "optimizer": policy.optimizer.value,
            "drift_corridor_pct": policy.drift_corridor_pct,
        },
        "target_weights": weights,
        "proposal": payload,
        "harvest_opportunities": [
            {
                "ticker": o.ticker,
                "lot_id": o.lot_id,
                "harvest_type": o.harvest_type,
                "shares_to_sell": o.shares_to_sell,
                "estimated_tax_benefit": o.estimated_tax_benefit,
            }
            for o in harvest_opps
        ],
        "price_source": price_source,
        "execution_requires_client_confirmation": True,
        "disclaimers": RIA_DISCLAIMERS,
    }
