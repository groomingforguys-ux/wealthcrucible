"""
Read-only Internal / Ops Preview Router for Furnace One Phase 1 (`src/api/furnace_routes.py`).

Protected by fail-closed `require_ops_admin` (X-Sikka-Ops-Key, Cognito ops_admin JWT,
or active OpsStaff OIDC session).
"""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from src.api.three_baskets_auth import require_ops_admin
from src.furnace.agent.sikka_bridge import build_xray_macro_report
from src.furnace.quant import (
    detect_macro_regime,
    run_lagged_shock_irf,
    stress_test_portfolio,
)

furnace_router = APIRouter(
    prefix="/api/v1/furnace",
    tags=["furnace-ops-preview"],
    dependencies=[Depends(require_ops_admin)],
)


class RegimeRequest(BaseModel):
    as_of_date: date


class IRFRequest(BaseModel):
    shock_var: str = Field(min_length=2, max_length=40)
    shock_sigma: float = Field(default=1.0, gt=-10.0, lt=10.0)
    target_sectors: list[str] | None = None
    as_of_date: date


class StressTestRequest(BaseModel):
    holdings: list[dict[str, Any]] = Field(min_length=1)
    scenario_id: str = Field(default="BRENT_PLUS_2SIGMA_USDINR_SPIKE")
    as_of_date: date


@furnace_router.post("/regime")
def post_furnace_regime(req: RegimeRequest):
    try:
        return detect_macro_regime(as_of_date=req.as_of_date).model_dump(mode="json")
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@furnace_router.post("/irf")
def post_furnace_irf(req: IRFRequest):
    try:
        return run_lagged_shock_irf(
            shock_var=req.shock_var,
            shock_sigma=req.shock_sigma,
            target_sectors=req.target_sectors,
            as_of_date=req.as_of_date,
        ).model_dump(mode="json")
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@furnace_router.post("/stress-test")
def post_furnace_stress_test(req: StressTestRequest):
    try:
        return stress_test_portfolio(
            holdings=req.holdings,
            scenario_id=req.scenario_id,
            as_of_date=req.as_of_date,
        ).model_dump(mode="json")
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class XRayMacroRequest(BaseModel):
    holdings: list[dict[str, Any]] = Field(min_length=1)
    as_of_date: date


@furnace_router.post("/xray-macro-report")
def post_furnace_xray_macro_report(req: XRayMacroRequest):
    try:
        return build_xray_macro_report(
            holdings=req.holdings,
            as_of_date=req.as_of_date,
        ).model_dump(mode="json")
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
