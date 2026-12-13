"""SEBI RIA suitability, personalization, tax harvest, SIP, and rebalance APIs."""

from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.auth import optional_client_auth, require_active_subscription
from src.crucible.service import (
    ClientRebalanceRequest,
    HouseholdPlanRequest,
    PersonalizeRequest,
    SmartSipRequest,
    TaxHarvestRequest,
    issue_financial_plan,
    personalize_client,
    rebalance_client,
    smart_sip,
    tax_harvest,
)
from src.crucible.custom_portfolio_service import (
    BacktestPortfolioRequest,
    CustomPortfolioRequest,
    GoalRebalanceRequest,
    backtest_any_portfolio,
    build_custom_ai_portfolio,
    get_public_basket_detail,
    get_public_baskets,
    get_unlocked_basket,
    get_unlocked_blueprint,
    goal_based_rebalance,
    preview_custom_ai_portfolio,
)
from src.crucible.suitability import SuitabilityAnswers, score_suitability
from src.db.session import init_db
from src.exceptions import InfeasiblePortfolioError, SuitabilityError

logger = logging.getLogger(__name__)


def _try_init_db() -> None:
    """Initialize DB tables if reachable; fall back cleanly when offline or disabled."""
    if os.getenv("DISABLE_DB_PERSISTENCE", "").strip().lower() in {"1", "true", "yes"}:
        return
    try:
        init_db()
    except Exception as exc:
        logger.warning("[CRUCIBLE] init_db unavailable, using local fallback: %s", exc)

router = APIRouter(prefix="/api/v1/crucible", tags=["crucible-ria"])


@router.post("/suitability")
def assess_suitability(req: SuitabilityAnswers) -> dict[str, Any]:
    if not req.client_consent:
        raise HTTPException(
            status_code=400,
            detail="Client consent is required for a SEBI RIA suitability assessment.",
        )
    result = score_suitability(req)
    return result.model_dump(mode="json")


@router.post("/personalize")
def personalize(req: PersonalizeRequest) -> dict[str, Any]:
    try:
        _try_init_db()
        return personalize_client(req)
    except SuitabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except InfeasiblePortfolioError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] personalize failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/tax-harvest")
def harvest_tax(req: TaxHarvestRequest) -> dict[str, Any]:
    try:
        _try_init_db()
        return tax_harvest(req)
    except SuitabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] tax-harvest failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/smart-sip")
def allocate_sip(req: SmartSipRequest) -> dict[str, Any]:
    try:
        _try_init_db()
        return smart_sip(req)
    except SuitabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] smart-sip failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/rebalance")
def rebalance(req: ClientRebalanceRequest) -> dict[str, Any]:
    try:
        _try_init_db()
        return rebalance_client(req)
    except SuitabilityError as exc:
        msg = str(exc)
        code = 409 if "on file" in msg.lower() or "expired" in msg.lower() else 400
        raise HTTPException(status_code=code, detail=msg) from exc
    except InfeasiblePortfolioError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] rebalance failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/plan")
def household_plan(req: HouseholdPlanRequest) -> dict[str, Any]:
    try:
        _try_init_db()
        return issue_financial_plan(req)
    except SuitabilityError as exc:
        msg = str(exc)
        code = 409 if "expired" in msg.lower() or "agreement" in msg.lower() else 400
        raise HTTPException(status_code=code, detail=msg) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] household plan failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/public-baskets")
def list_public_baskets(capital_inr: float = Query(default=1_500_000.0, gt=0)) -> dict[str, Any]:
    """IP-redacted curated baskets (sectors, hints, real backtests, capital-specific quote)."""
    try:
        return get_public_baskets(capital_inr=capital_inr)
    except Exception as exc:
        logger.error("[CRUCIBLE] public-baskets failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/public-baskets/{basket}")
def detail_public_basket(
    basket: str,
    capital_inr: float = Query(default=1_500_000.0, gt=0),
) -> dict[str, Any]:
    try:
        return get_public_basket_detail(basket=basket, capital_inr=capital_inr)
    except SuitabilityError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] public-basket detail failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/custom-portfolio/preview")
def preview_custom_ai(
    req: CustomPortfolioRequest,
    claims: dict[str, Any] | None = Depends(optional_client_auth),
) -> dict[str, Any]:
    """Build 1-of-1 portfolio server-side and return IP-redacted sectors, backtest, and quote."""
    try:
        _try_init_db()
        client_id = str(claims["sub"]) if claims else None
        return preview_custom_ai_portfolio(req, authenticated_client_id=client_id)
    except SuitabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except InfeasiblePortfolioError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] custom-portfolio preview failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/blueprint/{blueprint_id}")
def read_unlocked_blueprint(
    blueprint_id: str,
    claims: dict[str, Any] = Depends(require_active_subscription),
) -> dict[str, Any]:
    """Unlock exact holdings, integer share counts, and trades for paid subscribers."""
    try:
        _try_init_db()
        return get_unlocked_blueprint(blueprint_id=blueprint_id, client_id=str(claims["sub"]))
    except PermissionError as exc:
        raise HTTPException(status_code=402, detail=str(exc)) from exc
    except SuitabilityError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/baskets/{basket}/unlocked")
def read_unlocked_basket(
    basket: str,
    capital_inr: float = Query(default=1_500_000.0, gt=0),
    claims: dict[str, Any] = Depends(require_active_subscription),
) -> dict[str, Any]:
    """Unlock exact holdings and share allocations for a curated basket after payment."""
    try:
        return get_unlocked_basket(
            basket=basket,
            capital_inr=capital_inr,
            client_id=str(claims["sub"]),
        )
    except SuitabilityError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/custom-portfolio")
def create_custom_ai_portfolio(req: CustomPortfolioRequest) -> dict[str, Any]:
    """4th Offering: Build an AI-personalized portfolio with Crucible optimizers & backtest."""
    try:
        _try_init_db()
        return build_custom_ai_portfolio(req)
    except SuitabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except InfeasiblePortfolioError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] custom-portfolio failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/backtest-portfolio")
def run_portfolio_backtest(req: BacktestPortfolioRequest) -> dict[str, Any]:
    """Backtest any of the 3 published baskets or a custom weight allocation."""
    try:
        return backtest_any_portfolio(req)
    except SuitabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] backtest-portfolio failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/goal-rebalance")
def run_goal_rebalance(req: GoalRebalanceRequest) -> dict[str, Any]:
    """Rebalance a portfolio using Crucible's goal-based policies (drift, cash-flow, tax-aware)."""
    try:
        _try_init_db()
        return goal_based_rebalance(req)
    except SuitabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except InfeasiblePortfolioError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] goal-rebalance failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc
