"""Public-safe and authenticated-internal Sikka Wealth V1 API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.ops_auth import ops_staff_dep
from src.backtest.sikka_v1 import build_research_readiness
from src.db.models import OpsStaff
from src.sikka_v1.canonical import (
    internal_baskets_payload,
    public_baskets_payload,
    public_equity_universe_payload,
    public_funnel_payload,
    public_gates_payload,
)

router = APIRouter(prefix="/api/v1/sikka", tags=["sikka-v1"])


@router.get("/baskets")
def get_public_baskets_v1() -> dict:
    """Return mandate-level V1 baskets without restricted lineups or weights."""

    return public_baskets_payload()


@router.get("/equity-universe")
def get_public_equity_universe_v1() -> dict:
    """Return public-safe sector and style breakdown of the 25-stock + 3-ETF universe."""

    return public_equity_universe_payload()


@router.get("/funnel")
def get_public_funnel_v1() -> dict:
    """Return the canonical seven-gate funnel display."""

    return public_funnel_payload()


@router.get("/gates")
def get_public_gates_v1() -> dict:
    """Return publication-safe summaries of the seven selection gates."""

    return public_gates_payload()


@router.get("/internal/baskets")
def get_internal_baskets_v1(
    _staff: OpsStaff = Depends(ops_staff_dep),
) -> dict:
    """Return restricted exact lineups and line weights to authenticated staff."""

    return internal_baskets_payload()


@router.get("/internal/backtest-readiness/{basket_id}")
def get_internal_backtest_readiness_v1(
    basket_id: str,
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    _staff: OpsStaff = Depends(ops_staff_dep),
) -> dict:
    """Return evidence readiness and explicit gaps; unsupported metrics are null."""

    try:
        return build_research_readiness(
            basket_id,
            start_date=start_date,
            end_date=end_date,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


__all__ = ["router"]
