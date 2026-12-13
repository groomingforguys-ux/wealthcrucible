"""
4th Offering: Custom AI Portfolio Maker & Goal-Based Rebalancer
===============================================================
Combines Crucible's institutional optimizers (HRP, Max-Sharpe, Min-Variance,
Risk-Parity) and goal-based rebalancing policies with Sikka Wealth's SEBI RIA
suitability gates, integer-share QP solver, Section 112A tax harvesting, and
point-in-time backtesting.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Literal

import numpy as np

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

_LOCAL_STORE_DIR = Path(__file__).resolve().parents[2] / "data" / "local_store"


def _db_disabled() -> bool:
    return os.getenv("DISABLE_DB_PERSISTENCE", "").strip().lower() in {"1", "true", "yes"}


def _append_local_jsonl(filename: str, record: dict[str, Any]) -> None:
    _LOCAL_STORE_DIR.mkdir(parents=True, exist_ok=True)
    path = _LOCAL_STORE_DIR / filename
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, default=str) + "\n")


def _read_local_jsonl(filename: str) -> list[dict[str, Any]]:
    path = _LOCAL_STORE_DIR / filename
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            continue
    return rows


def _safe_persist_assessment(client_id: str, scored: Any, broker: str) -> int | None:
    if not _db_disabled():
        try:
            res = persist_assessment(client_id, scored, broker)
            if res is not None:
                return res
        except Exception as exc:
            logger.warning("[CRUCIBLE] persist_assessment DB fallback: %s", exc)
    _append_local_jsonl(
        "assessments.jsonl",
        {
            "client_id": client_id,
            "risk_profile": scored.risk_profile.value,
            "broker": broker,
            "answers": getattr(scored, "answers", {}),
            "ts": datetime.now(timezone.utc).isoformat(),
        },
    )
    return None


def _safe_latest_assessment(client_id: str) -> Any:
    if not _db_disabled():
        try:
            row = latest_assessment(client_id)
            if row is not None:
                return row
        except Exception as exc:
            logger.warning("[CRUCIBLE] latest_assessment DB fallback: %s", exc)
    matches = [r for r in _read_local_jsonl("assessments.jsonl") if r.get("client_id") == client_id]
    if not matches:
        return None
    last = matches[-1]
    return SimpleNamespace(
        id=None,
        client_id=client_id,
        risk_profile=last.get("risk_profile", "BALANCED"),
        answers=last.get("answers", {}),
    )


def _safe_persist_tax_lots(client_id: str, lots: list[Any]) -> None:
    if not _db_disabled():
        try:
            persist_tax_lots(client_id, lots)
            return
        except Exception as exc:
            logger.warning("[CRUCIBLE] persist_tax_lots DB fallback: %s", exc)
    _append_local_jsonl(
        "tax_lots.jsonl",
        {
            "client_id": client_id,
            "lots": [lot.model_dump(mode="json") if hasattr(lot, "model_dump") else dict(lot) for lot in lots],
            "ts": datetime.now(timezone.utc).isoformat(),
        },
    )


def _safe_load_tax_lots(client_id: str) -> list[Any]:
    if not _db_disabled():
        try:
            return load_tax_lots(client_id)
        except Exception as exc:
            logger.warning("[CRUCIBLE] load_tax_lots DB fallback: %s", exc)
    return []


def _safe_persist_proposal(
    client_id: str,
    proposal_id: str,
    model_tier: str,
    payload: dict[str, Any],
    hash_signature: str,
    assessment_id: int | None,
    status: str = "PROPOSED",
) -> None:
    if not _db_disabled():
        try:
            persist_proposal(
                client_id,
                proposal_id,
                model_tier,
                payload,
                hash_signature,
                assessment_id,
                status=status,
            )
            return
        except Exception as exc:
            logger.warning("[CRUCIBLE] persist_proposal DB fallback: %s", exc)
    _append_local_jsonl(
        "proposals.jsonl",
        {
            "client_id": client_id,
            "proposal_id": proposal_id,
            "model_tier": model_tier,
            "status": status,
            "payload": payload,
            "hash_signature": hash_signature,
            "ts": datetime.now(timezone.utc).isoformat(),
        },
    )


def _safe_load_latest_custom_weights(client_id: str) -> dict[str, float]:
    if not _db_disabled():
        try:
            from src.db.models import AdvisoryProposal
            from src.db.session import session_scope

            with session_scope() as session:
                latest_prop = (
                    session.query(AdvisoryProposal)
                    .filter_by(client_id=client_id, model_tier="CUSTOM_AI")
                    .order_by(AdvisoryProposal.created_at.desc())
                    .first()
                )
                if latest_prop and isinstance(latest_prop.payload, dict):
                    raw_tw = latest_prop.payload.get("target_weights") or {}
                    return {str(k).upper(): float(v) for k, v in raw_tw.items() if float(v) > 0}
        except Exception as exc:
            logger.debug("[CRUCIBLE] Could not load persisted CUSTOM_AI weights from DB: %s", exc)

    matches = [
        r for r in _read_local_jsonl("proposals.jsonl")
        if r.get("client_id") == client_id and r.get("model_tier") == "CUSTOM_AI"
    ]
    if matches:
        raw_tw = (matches[-1].get("payload") or {}).get("target_weights") or {}
        return {str(k).upper(): float(v) for k, v in raw_tw.items() if float(v) > 0}
    return {}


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


def _score_equity_candidates(
    candidates: list[str],
    risk_profile: RiskProfile,
) -> dict[str, float]:
    """
    Deterministic composite factor score from local NSE Parquet closes:
      - 12M-ex-1M volatility-adjusted momentum
      - Inverse realized volatility
      - Risk-style fit bonus for client's RiskProfile
    """
    style_bonus_map: dict[RiskProfile, dict[str, float]] = {
        RiskProfile.CONSERVATIVE: {"DEFENSIVE": 0.6, "QUALITY": 0.5, "CORE": 0.3, "HEDGE": 0.4},
        RiskProfile.BALANCED: {"CORE": 0.5, "QUALITY": 0.45, "GROWTH": 0.35, "DEFENSIVE": 0.25},
        RiskProfile.AGGRESSIVE: {"MOMENTUM": 0.6, "GROWTH": 0.5, "QUALITY": 0.3, "CORE": 0.2},
    }
    bonus_table = style_bonus_map.get(risk_profile, {})
    returns_df = load_returns_dataframe(candidates, lookback_days=275)
    scores: dict[str, float] = {}

    for t in candidates:
        meta = CUSTOM_EQUITY_UNIVERSE.get(t, {"style": "CORE"})
        style_bonus = bonus_table.get(str(meta.get("style", "CORE")).upper(), 0.0)
        if not returns_df.empty and t in returns_df.columns:
            ser = returns_df[t].dropna()
            vol = float(ser.std() * np.sqrt(252.0)) if len(ser) >= 20 else 0.25
            vol = max(vol, 0.05)
            # 12M-ex-1M cumulative return
            if len(ser) >= 230:
                mom_slice = ser.iloc[-252:-21]
            elif len(ser) > 21:
                mom_slice = ser.iloc[:-21]
            else:
                mom_slice = ser
            mom = float((1.0 + mom_slice).prod() - 1.0) if len(mom_slice) > 0 else 0.0
            mom_z = mom / vol
            inv_vol = min(5.0, 0.20 / vol)
            scores[t] = round(0.55 * mom_z + 0.25 * inv_vol + 0.20 * style_bonus, 6)
        else:
            scores[t] = round(0.20 * style_bonus, 6)
    return scores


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
    sector_counts: dict[str, int] = {}
    max_per_sector = 4  # <= 30% of 15 holdings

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
            sector_counts[meta["sector"]] = sector_counts.get(meta["sector"], 0) + 1

    eligible_pool: list[str] = []
    for ticker, meta in CUSTOM_EQUITY_UNIVERSE.items():
        if ticker in excluded_t or ticker in selected:
            continue
        if ticker in {"GOLDBEES", "LIQUIDBEES"}:
            continue
        if meta["style"] not in allowed_styles:
            continue
        if _sector_excluded(meta["sector"], excluded_secs):
            continue
        eligible_pool.append(ticker)

    scores = _score_equity_candidates(eligible_pool, risk_profile)
    ranked_pool = sorted(eligible_pool, key=lambda t: (-scores.get(t, 0.0), t))

    deferred: list[str] = []
    for ticker in ranked_pool:
        if len(selected) >= 15:
            break
        sec = CUSTOM_EQUITY_UNIVERSE[ticker]["sector"]
        if sector_counts.get(sec, 0) >= max_per_sector:
            deferred.append(ticker)
            continue
        selected.append(ticker)
        sector_map[ticker] = sec
        sector_counts[sec] = sector_counts.get(sec, 0) + 1

    # Fill remaining slots only if sector-capped pool had <15 names
    for ticker in deferred:
        if len(selected) >= 15:
            break
        sec = CUSTOM_EQUITY_UNIVERSE[ticker]["sector"]
        selected.append(ticker)
        sector_map[ticker] = sec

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
    assessment_id = _safe_persist_assessment(client_id, scored, req.broker)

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

    lots = _lots_from(req.tax_lots) or _safe_load_tax_lots(client_id)
    _safe_persist_tax_lots(client_id, lots)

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
    _safe_persist_proposal(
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

    row = _safe_latest_assessment(req.client_id)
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
        persisted_weights = _safe_load_latest_custom_weights(req.client_id)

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
    lots = _lots_from(req.tax_lots) or _safe_load_tax_lots(req.client_id)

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
    _safe_persist_proposal(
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


def _load_published_and_backtests() -> tuple[dict[str, Any], dict[str, Any]]:
    import json
    from src.config import get_settings

    data_dir = get_settings().data_dir
    pub_path = data_dir / "sample_portfolio_published.json"
    bt_path = data_dir / "backtest_baskets.json"
    pub = json.loads(pub_path.read_text(encoding="utf-8")) if pub_path.exists() else {}
    bt = json.loads(bt_path.read_text(encoding="utf-8")) if bt_path.exists() else {}
    return pub, bt


def _redact_basket_detail(
    basket_id: str,
    b_data: dict[str, Any],
    bt_data: dict[str, Any],
    capital_inr: float,
) -> dict[str, Any]:
    from src.crucible.pricing import compute_exact_client_quote

    holdings = list(b_data.get("holdings") or [])
    sector_map: dict[str, float] = {}
    for row in holdings:
        sec = str(row.get("sector") or row.get("category") or "Other")
        wt = float(row.get("weight_pct") or 0.0)
        if wt > 0:
            sector_map[sec] = round(sector_map.get(sec, 0.0) + wt, 2)

    sector_allocation = [
        {"sector": k, "weight_pct": v}
        for k, v in sorted(sector_map.items(), key=lambda kv: kv[1], reverse=True)
    ]

    windows_out: dict[str, Any] = {}
    for wk, wv in (bt_data.get("windows") or {}).items():
        b_metrics = wv.get("basket") or {}
        n_metrics = wv.get("nifty50") or {}
        chart = wv.get("chart") or {}
        windows_out[wk] = {
            "start_date": wv.get("start_date"),
            "end_date": wv.get("end_date"),
            "cagr_pct": b_metrics.get("cagr_pct"),
            "total_return_pct": b_metrics.get("total_return_pct"),
            "benchmark_cagr_pct": n_metrics.get("cagr_pct"),
            "benchmark_total_return_pct": n_metrics.get("total_return_pct"),
            "alpha_vs_nifty50_pct": wv.get("alpha_vs_nifty50_pct"),
            "rebalance_alpha_pct": wv.get("rebalance_alpha_pct"),
            "sharpe_ratio": b_metrics.get("sharpe_ratio"),
            "sortino_ratio": b_metrics.get("sortino_ratio"),
            "max_drawdown_pct": b_metrics.get("max_drawdown_pct"),
            "rebalance_count": wv.get("rebalance_count"),
            "chart": {
                "dates": chart.get("dates") or [],
                "basket": chart.get("basket") or [],
                "nifty50": chart.get("nifty50") or [],
            },
        }

    rebalance_basis_map = {
        "SHIELD": {
            "cadence": b_data.get("rebalance_frequency") or "Annual / Trigger-Based",
            "trigger": "±3.5% sleeve drift or annual weight restoration",
            "basis": "Downside protection via direct-plan debt/gold buffers + transaction-friction hurdle.",
        },
        "CORE": {
            "cadence": b_data.get("rebalance_frequency") or "Quarterly / ±3.5% Drift",
            "trigger": "Quarterly drift check + Sec 112A LTCG tax-lot awareness",
            "basis": "Restores core compounder weights while harvesting ₹1.25L annual LTCG exemption.",
        },
        "EDGE": {
            "cadence": b_data.get("rebalance_frequency") or "Bi-Weekly / Regime Shift",
            "trigger": "Factor rank hysteresis (+15% score delta) & regime risk scaling",
            "basis": "Rotates momentum leaders only when expected alpha exceeds Indian delivery frictions.",
        },
    }

    quote = compute_exact_client_quote(capital_inr=capital_inr, plan_type=basket_id)
    hints = [
        f"{len(holdings)} direct instruments held directly in your CDSL/NSDL Demat (zero pooled PMS).",
        "Exact stock/fund names & share counts unlock immediately after subscription activation.",
    ]

    display_names = {"SHIELD": "Shield", "CORE": "Core", "EDGE": "Edge"}

    return {
        "basket": basket_id,
        "name": display_names.get(basket_id, basket_id.title()),
        "tagline": b_data.get("tagline") or "",
        "risk_profile": b_data.get("risk_profile") or "BALANCED",
        "min_investment_inr": b_data.get("min_investment_inr") or 100000,
        "benchmark": b_data.get("benchmark") or "NIFTY50",
        "metrics": b_data.get("metrics") or {},
        "sector_allocation": sector_allocation,
        "security_count": len(holdings),
        "hints": hints,
        "rebalance_rules": rebalance_basis_map.get(basket_id, rebalance_basis_map["CORE"]),
        "backtest_windows": windows_out,
        "pricing": quote.model_dump(),
        "ip_redacted": True,
    }


def get_public_baskets(capital_inr: float = 1_500_000.0) -> dict[str, Any]:
    pub, bt = _load_published_and_backtests()
    baskets_pub = pub.get("baskets") or {}
    baskets_bt = bt.get("baskets") or {}
    items = []
    for bid in ("SHIELD", "CORE", "EDGE"):
        if bid in baskets_pub:
            items.append(
                _redact_basket_detail(
                    bid,
                    baskets_pub[bid],
                    baskets_bt.get(bid) or {},
                    capital_inr,
                )
            )
    return {
        "capital_inr": capital_inr,
        "baskets": items,
        "disclaimers": RIA_DISCLAIMERS,
    }


def get_public_basket_detail(basket: str, capital_inr: float = 1_500_000.0) -> dict[str, Any]:
    bid = basket.upper()
    if bid not in ("SHIELD", "CORE", "EDGE"):
        raise SuitabilityError(f"Unknown basket '{basket}'. Valid: SHIELD, CORE, EDGE")
    pub, bt = _load_published_and_backtests()
    b_data = (pub.get("baskets") or {}).get(bid)
    if not b_data:
        raise SuitabilityError(f"Published metadata missing for basket '{bid}'.")
    bt_data = (bt.get("baskets") or {}).get(bid) or {}
    return _redact_basket_detail(bid, b_data, bt_data, capital_inr)


def preview_custom_ai_portfolio(
    req: CustomPortfolioRequest,
    authenticated_client_id: str | None = None,
) -> dict[str, Any]:
    """
    Synthesize a 1-of-1 Personalized Portfolio + real Parquet backtest, persist the
    full blueprint server-side, and return ONLY the IP-redacted preview (sectors,
    rebalance policy, backtest metrics/curves, and capital-specific pricing quote).
    """
    from datetime import datetime, timedelta, timezone
    from src.crucible.pricing import compute_exact_client_quote
    from src.db.models import CustomBlueprintSnapshot
    from src.db.session import session_scope

    if authenticated_client_id and not req.client_id:
        req.client_id = authenticated_client_id

    full = build_custom_ai_portfolio(req)
    blueprint_id = f"BP_{uuid.uuid4().hex[:14].upper()}"

    target_weights: dict[str, float] = full.get("target_weights") or {}
    sector_totals: dict[str, float] = {}
    for ticker, w in target_weights.items():
        if ticker == "GOLDBEES":
            sec = "Sovereign Gold ETF"
        elif ticker == "LIQUIDBEES":
            sec = "Short-Duration Debt ETF"
        else:
            sec = CUSTOM_EQUITY_UNIVERSE.get(ticker, {}).get("sector", "Core Equity")
        sector_totals[sec] = round(sector_totals.get(sec, 0.0) + (float(w) * 100.0), 2)

    sector_breakdown = [
        {"sector": k, "weight_pct": v}
        for k, v in sorted(sector_totals.items(), key=lambda kv: kv[1], reverse=True)
    ]

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if not _db_disabled():
        try:
            with session_scope() as session:
                session.add(
                    CustomBlueprintSnapshot(
                        blueprint_id=blueprint_id,
                        client_id=full["client_id"] if authenticated_client_id else None,
                        plan_type="PERSONALIZED",
                        capital_inr=req.capital,
                        suitability_json=full["suitability"],
                        policy_json=full["policy"],
                        sector_breakdown_json=sector_breakdown,
                        redacted_backtest_json=full.get("backtest"),
                        full_target_weights_json=target_weights,
                        full_proposal_json=full["proposal"],
                        is_unlocked=False,
                        expires_at=now + timedelta(days=7),
                    )
                )
        except Exception as exc:
            logger.warning("[CRUCIBLE] CustomBlueprintSnapshot DB fallback: %s", exc)
            _append_local_jsonl(
                "blueprints.jsonl",
                {
                    "blueprint_id": blueprint_id,
                    "client_id": full["client_id"] if authenticated_client_id else None,
                    "plan_type": "PERSONALIZED",
                    "capital_inr": req.capital,
                    "suitability_json": full["suitability"],
                    "policy_json": full["policy"],
                    "sector_breakdown_json": sector_breakdown,
                    "redacted_backtest_json": full.get("backtest"),
                    "full_target_weights_json": target_weights,
                    "full_proposal_json": full["proposal"],
                    "is_unlocked": False,
                },
            )
    else:
        _append_local_jsonl(
            "blueprints.jsonl",
            {
                "blueprint_id": blueprint_id,
                "client_id": full["client_id"] if authenticated_client_id else None,
                "plan_type": "PERSONALIZED",
                "capital_inr": req.capital,
                "suitability_json": full["suitability"],
                "policy_json": full["policy"],
                "sector_breakdown_json": sector_breakdown,
                "redacted_backtest_json": full.get("backtest"),
                "full_target_weights_json": target_weights,
                "full_proposal_json": full["proposal"],
                "is_unlocked": False,
            },
        )

    quote = compute_exact_client_quote(capital_inr=req.capital, plan_type="PERSONALIZED")
    return {
        "blueprint_id": blueprint_id,
        "ip_redacted": True,
        "offering": "CUSTOM_AI_PORTFOLIO_PREVIEW",
        "operating_framework": full["operating_framework"],
        "suitability": full["suitability"],
        "policy": full["policy"],
        "allocation": full["allocation"],
        "sector_breakdown": sector_breakdown,
        "security_count": len(target_weights),
        "backtest": full.get("backtest"),
        "pricing": quote.model_dump(),
        "disclaimers": RIA_DISCLAIMERS,
    }


def get_unlocked_blueprint(blueprint_id: str, client_id: str) -> dict[str, Any]:
    """Return full unlocked tickers, weights, trades, and backtest after active payment."""
    from src.api.auth import has_active_subscription
    from src.db.models import CustomBlueprintSnapshot
    from src.db.session import session_scope

    sub = has_active_subscription(client_id)
    with session_scope() as session:
        bp = (
            session.query(CustomBlueprintSnapshot)
            .filter_by(blueprint_id=blueprint_id)
            .one_or_none()
        )
        if not bp:
            raise SuitabilityError(f"Blueprint '{blueprint_id}' not found.")
        if bp.client_id and bp.client_id != client_id:
            raise SuitabilityError("Blueprint belongs to another client account.")
        if not bp.is_unlocked and not sub:
            raise PermissionError("Payment required to unlock exact portfolio holdings.")

        return {
            "blueprint_id": bp.blueprint_id,
            "client_id": client_id,
            "plan_type": bp.plan_type,
            "capital_inr": bp.capital_inr,
            "is_unlocked": True,
            "suitability": bp.suitability_json,
            "policy": bp.policy_json,
            "sector_breakdown": bp.sector_breakdown_json,
            "target_weights": bp.full_target_weights_json,
            "proposal": bp.full_proposal_json,
            "backtest": bp.redacted_backtest_json,
            "disclaimers": RIA_DISCLAIMERS,
        }


def get_unlocked_basket(basket: str, capital_inr: float, client_id: str) -> dict[str, Any]:
    """Return full published basket holdings + integer-share plan for paid clients."""
    bid = basket.upper()
    if bid not in ("SHIELD", "CORE", "EDGE"):
        raise SuitabilityError(f"Unknown basket '{basket}'. Valid: SHIELD, CORE, EDGE")

    weights, sector_map, names = model_weights_and_sectors(bid)
    prices, price_source = load_latest_prices(sorted(weights.keys()))
    holdings_out = []
    for ticker, w in sorted(weights.items(), key=lambda kv: kv[1], reverse=True):
        px = prices.get(ticker, 0.0)
        alloc_inr = round(capital_inr * w, 2)
        shares = int(alloc_inr // px) if px > 0 else 0
        holdings_out.append({
            "ticker": ticker,
            "name": names.get(ticker, ticker),
            "sector": sector_map.get(ticker, "Other"),
            "weight_pct": round(w * 100.0, 2),
            "cmp_inr": px,
            "suggested_shares": shares,
            "allocated_inr": round(shares * px, 2) if px > 0 else alloc_inr,
        })

    return {
        "basket": bid,
        "client_id": client_id,
        "capital_inr": capital_inr,
        "is_unlocked": True,
        "price_source": price_source,
        "holdings": holdings_out,
        "disclaimers": RIA_DISCLAIMERS,
    }
