"""SEBI RIA suitability, personalization, tax harvest, SIP, and rebalance APIs."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException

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
from src.crucible.suitability import SuitabilityAnswers, score_suitability
from src.db.session import init_db
from src.exceptions import InfeasiblePortfolioError, SuitabilityError

logger = logging.getLogger(__name__)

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
        init_db()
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
        init_db()
        return tax_harvest(req)
    except SuitabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] tax-harvest failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/smart-sip")
def allocate_sip(req: SmartSipRequest) -> dict[str, Any]:
    try:
        init_db()
        return smart_sip(req)
    except SuitabilityError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] smart-sip failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/rebalance")
def rebalance(req: ClientRebalanceRequest) -> dict[str, Any]:
    try:
        init_db()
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
        init_db()
        return issue_financial_plan(req)
    except SuitabilityError as exc:
        msg = str(exc)
        code = 409 if "expired" in msg.lower() or "agreement" in msg.lower() else 400
        raise HTTPException(status_code=code, detail=msg) from exc
    except Exception as exc:
        logger.error("[CRUCIBLE] household plan failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc)) from exc
