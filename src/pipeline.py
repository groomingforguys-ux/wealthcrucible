"""
Main Pipeline Orchestrator
===========================
Ties together all components into the full WealthCrucible pipeline:

  1. DATA INGESTION     → NSE Bhavcopy + corporate action adjustment
  2. QUANT ENGINE       → Factor calculation + regime classification
  3. FUNNEL STAGE 1     → Top N stocks by composite score
  4. FUNNEL STAGE 2     → NLP triage (quick pass/fail)
  5. AGENT DEBATE       → Full Investment Committee (Bull/Bear/Forensic/Judge)
  6. VERIFICATION       → Quote verification (anti-hallucination)
  7. PORTFOLIO OPTIMIZE → Conviction → constrained weights
  8. DECISION LOG       → Append-only audit trail

This is what runs on the bi-weekly/monthly rebalancing schedule.
"""

from __future__ import annotations

import json
import logging
from datetime import date, datetime, timezone
from typing import Any

from src.agents.committee_graph import analyze_stock, CommitteeState
from src.config import get_settings
from src.portfolio.optimizer import PortfolioOptimizer, StockCandidate, OptimizationResult
from src.quant.regime_classifier import (
    MacroSnapshot,
    Regime,
    RuleBasedRegimeClassifier,
    REGIME_POSITION_MULTIPLIER,
)
from src.quant.transaction_costs import (
    allocate_integer_shares,
    compute_transaction_cost,
    MarketCapTier,
)
from src.portfolio.basket_config import (
    get_basket_constraints,
    filter_universe_for_basket,
    BASKET_CONFIG,
)

logger = logging.getLogger(__name__)


def run_rebalance_pipeline(
    universe: list[dict[str, Any]],
    transcripts: dict[str, str],
    macro_snapshot: MacroSnapshot,
    announcements: dict[str, str] | None = None,
    current_holdings: dict[str, dict[str, float]] | None = None,
    prices: dict[str, float] | None = None,
    portfolio_value: float = 10_000_000.0,
    nifty_50_tickers: set[str] | None = None,
    dry_run: bool = True,
) -> dict[str, Any]:
    """
    Execute a full rebalancing cycle.

    Parameters
    ----------
    universe : list[dict]
        Pre-computed quant data for each stock in the universe.
        Each dict must have at least: ticker, sector, composite_score, composite_rank.
    transcripts : dict[str, str]
        Mapping of ticker → transcript text for stocks that have recent transcripts.
    macro_snapshot : MacroSnapshot
        Current macro data for regime classification.
    announcements : dict[str, str], optional
        Mapping of ticker → announcement summary for triage.
    current_holdings : dict[str, dict[str, float]], optional
        Current portfolio: {"SHIELD": {"TCS": 0.08, ...}, "CORE": {...}, "EDGE": {...}}
    nifty_50_tickers : set[str], optional
        Current Nifty 50 constituent tickers. Required for EDGE (satellite)
        universe filtering. If not provided, EDGE will use the full universe.
    dry_run : bool
        If True, do not commit decisions to database. Just return results.

    Returns
    -------
    dict
        Full pipeline output with decisions for each basket.
    """
    settings = get_settings()
    announcements = announcements or {}
    current_holdings = current_holdings or {"SHIELD": {}, "CORE": {}, "EDGE": {}}

    # ── Step 1: Regime Classification ────────────────────────────
    classifier = RuleBasedRegimeClassifier()
    regime = classifier.classify(macro_snapshot)
    factor_weights = classifier.get_factor_weights(macro_snapshot)
    position_multiplier = classifier.get_position_multiplier(macro_snapshot)
    regime_diag = classifier.full_diagnosis(macro_snapshot)

    logger.info(f"[PIPELINE] Regime: {regime.value}, Position Multiplier: {position_multiplier}")

    # ── Step 2: Funnel Stage 1 — Top N by composite score ────────
    sorted_universe = sorted(universe, key=lambda x: x.get("composite_score", 0), reverse=True)
    top_n = sorted_universe[: settings.funnel_stage1_top_n]

    logger.info(f"[PIPELINE] Funnel Stage 1: {len(top_n)}/{len(universe)} stocks pass composite filter")

    # ── Step 3-5: Triage + Agent Debate for each stock ───────────
    debate_results: list[CommitteeState] = []
    for stock_data in top_n:
        ticker = stock_data["ticker"]
        transcript = transcripts.get(ticker, "")

        if not transcript:
            logger.info(f"[PIPELINE] {ticker}: No transcript available, skipping agent debate")
            continue

        try:
            result = analyze_stock(
                ticker=ticker,
                quant_data=stock_data,
                transcript_text=transcript,
                announcement_summary=announcements.get(ticker, ""),
                skip_triage=False,
            )
            debate_results.append(result)
        except Exception as e:
            logger.error(f"[PIPELINE] {ticker}: Agent debate failed: {e}")
            continue

    logger.info(f"[PIPELINE] Agent debates completed: {len(debate_results)}/{len(top_n)}")

    # ── Step 6: Build portfolio candidates from approved debates ──
    candidates: list[StockCandidate] = []
    for result in debate_results:
        if result.final_decision != "APPROVED":
            logger.info(f"[PIPELINE] {result.ticker}: Skipped (decision={result.final_decision})")
            continue

        if not result.conviction:
            continue

        ticker = result.ticker
        conv = result.conviction
        stock_data = next((s for s in universe if s["ticker"] == ticker), {})

        # Extract trailing 12M return for momentum rebalance tilt.
        # Winners (high trailing return) get more alpha weight in optimizer.
        # Falls back to None → pure conviction alpha if data unavailable.
        trailing_return = (
            stock_data.get("trailing_return_12m")
            or stock_data.get("momentum_12m_pct")
            or stock_data.get("price_return_12m")
        )
        if trailing_return is not None:
            trailing_return = float(trailing_return)
            # Normalize: convert from % (e.g. 24.5) to decimal (0.245) if needed
            if abs(trailing_return) > 2.0:
                trailing_return = trailing_return / 100.0

        candidates.append(StockCandidate(
            ticker=ticker,
            sector=stock_data.get("sector", "Unknown"),
            conviction=conv.get("conviction", 0),
            target_basket=conv.get("target_basket", "NONE"),
            judge_position_pct=conv.get("position_size_suggestion_pct", 0),
            current_weight=current_holdings.get(
                conv.get("target_basket", "NONE"), {}
            ).get(ticker, 0.0),
            is_incumbent=ticker in current_holdings.get(
                conv.get("target_basket", "NONE"), {}
            ),
            trailing_return_pct=trailing_return,
        ))


    logger.info(f"[PIPELINE] Approved candidates: {len(candidates)}")

    # ── Step 7: Portfolio Optimization per basket (Core-Satellite) ─
    optimizer = PortfolioOptimizer(regime_multiplier=position_multiplier)
    basket_results: dict[str, OptimizationResult] = {}

    for basket in ["SHIELD", "CORE", "EDGE"]:
        # Filter candidates by per-basket universe restriction
        # EDGE (satellite) → only Nifty 50 tickers are eligible
        basket_cfg = get_basket_constraints(basket)
        basket_candidates = [c for c in candidates if c.target_basket == basket]

        if basket_cfg.universe.value == "NIFTY_50" and nifty_50_tickers:
            pre_filter_count = len(basket_candidates)
            basket_candidates = [
                c for c in basket_candidates if c.ticker in nifty_50_tickers
            ]
            filtered_out = pre_filter_count - len(basket_candidates)
            if filtered_out > 0:
                logger.info(
                    f"[PIPELINE] {basket} (satellite): Filtered {filtered_out} "
                    f"non-Nifty-50 stocks from candidates"
                )

        if basket_candidates:
            opt_result = optimizer.optimize(basket_candidates, basket)
            basket_results[basket] = opt_result
            logger.info(
                f"[PIPELINE] {basket} ({basket_cfg.layer}): "
                f"{len(opt_result.allocations)} holdings, "
                f"allocated={opt_result.total_allocated:.1%}, "
                f"cash={opt_result.cash_weight:.1%}"
            )
        else:
            logger.info(f"[PIPELINE] {basket}: No candidates")

    # ── Step 8: Compile Final Output ─────────────────────────────
    pipeline_output = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dry_run": dry_run,
        "regime": regime_diag,
        "funnel": {
            "universe_size": len(universe),
            "stage1_pass": len(top_n),
            "debates_completed": len(debate_results),
            "approved": len(candidates),
        },
        "baskets": {},
        "debate_details": [],
    }

    for basket, opt in basket_results.items():
        basket_info: dict[str, Any] = {
            "allocations": opt.allocations,
            "total_allocated": opt.total_allocated,
            "cash_weight": opt.cash_weight,
            "binding_constraints": opt.binding_constraints,
            "dropped_stocks": opt.dropped_stocks,
            "turnover_pct": opt.turnover_pct,
        }

        # If prices provided, compute integer share allocation and friction costs
        if prices:
            share_allocs, residual = allocate_integer_shares(
                allocations=opt.allocations,
                prices=prices,
                portfolio_value=portfolio_value,
            )
            basket_info["share_allocations"] = [
                {
                    "ticker": sa.ticker,
                    "shares": sa.shares,
                    "target_weight": sa.target_weight,
                    "actual_weight": sa.actual_weight,
                    "actual_value": sa.actual_value,
                    "residual": sa.residual,
                }
                for sa in share_allocs
            ]
            basket_info["residual_cash"] = residual

            # Transaction costs for rebalancing
            prev_alloc = current_holdings.get(basket, {})
            all_tickers = set(opt.allocations.keys()) | set(prev_alloc.keys())
            total_friction = 0.0
            trade_costs = []

            for t in all_tickers:
                curr_w = prev_alloc.get(t, 0.0)
                new_w = opt.allocations.get(t, 0.0)
                delta_w = new_w - curr_w
                if abs(delta_w) > 1e-4:
                    side = "BUY" if delta_w > 0 else "SELL"
                    trade_val = abs(delta_w) * portfolio_value
                    cost = compute_transaction_cost(t, side, trade_val)
                    total_friction += cost.total
                    trade_costs.append({
                        "ticker": t,
                        "side": side,
                        "traded_value": round(trade_val, 2),
                        "total_cost": round(cost.total, 2),
                        "stt": round(cost.stt, 2),
                        "impact_cost": round(cost.impact_cost, 2),
                    })

            basket_info["transaction_costs"] = {
                "total_friction_inr": round(total_friction, 2),
                "total_friction_pct": round(total_friction / portfolio_value * 100, 4) if portfolio_value > 0 else 0.0,
                "trades": trade_costs,
            }

        pipeline_output["baskets"][basket] = basket_info

    for result in debate_results:
        pipeline_output["debate_details"].append({
            "ticker": result.ticker,
            "decision": result.final_decision,
            "triage_pass": result.passes_triage,
            "bull_confidence": result.bull_case.get("confidence") if result.bull_case else None,
            "bear_confidence": result.bear_case.get("confidence") if result.bear_case else None,
            "rebuttal_revised_confidence": result.rebuttal.get("revised_confidence") if result.rebuttal else None,
            "rebuttal_conceded_count": len(result.rebuttal.get("concedes_bear_points", [])) if result.rebuttal else 0,
            "forensic_severity": result.forensic_result.get("risk_severity") if result.forensic_result else None,
            "conviction": result.conviction.get("conviction") if result.conviction else None,
            "target_basket": result.conviction.get("target_basket") if result.conviction else None,
            "quotes_verified": result.all_verified,
        })

    return pipeline_output
