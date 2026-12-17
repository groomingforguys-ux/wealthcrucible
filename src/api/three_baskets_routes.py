"""Unified 3-Basket Engine API Routes (/api/v1/three-baskets/*)."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.api.three_baskets_auth import require_ops_admin
from src.db.session import get_db
from src.three_baskets.db_models import (
    BasketConstituentORM,
    BasketORM,
    BasketVersionORM,
    InstrumentORM,
    MarketPriceDailyORM,
    ThreeBasketsBase,
)
from src.three_baskets.engine.backtester import run_tri_backtest
from src.three_baskets.engine.solver import (
    compute_dynamic_min_ticket_inr,
    solve_initial_investment,
    solve_rebalance_plan,
)
from src.three_baskets.ingestion.amfi_nav import ingest_amfi_daily_navs
from src.three_baskets.ingestion.exchange_tri import ExchangeDailyBar, fetch_nse_equity_quote, upsert_exchange_bars
from src.three_baskets.ingestion.master_sheet import create_draft_version_from_csv
from src.three_baskets.models import (
    BasketConstituentModel,
    BasketModel,
    ClientTaxLotModel,
    InstrumentMetadata,
    InstrumentModel,
    RiskProfile,
    validate_version_publish_invariants,
)
from src.three_baskets.seed import seed_three_baskets_catalog

router = APIRouter(prefix="/api/v1/three-baskets", tags=["three-baskets"])


def _ensure_seeded(db: Session) -> None:
    ThreeBasketsBase.metadata.create_all(bind=db.get_bind())
    if (
        db.query(BasketORM).count() == 0
        or db.query(BasketORM).filter_by(slug="mf-aggressive-direct").first() is None
    ):
        seed_three_baskets_catalog(db, seed_prices=True)


def _load_instruments_and_prices(
    db: Session,
) -> tuple[dict[str, InstrumentModel], dict[str, float]]:
    instruments: dict[str, InstrumentModel] = {}
    latest_prices: dict[str, float] = {}
    for inst in db.query(InstrumentORM).all():
        instruments[inst.id] = InstrumentModel(
            id=inst.id,
            isin=inst.isin,
            symbol=inst.symbol,
            amfi_code=inst.amfi_code,
            name=inst.name,
            asset_class=inst.asset_class,
            execution_rail=inst.execution_rail,
            plan_type=inst.plan_type,
            metadata=InstrumentMetadata(**(inst.metadata_json or {})),
        )
        latest = (
            db.query(MarketPriceDailyORM)
            .filter(MarketPriceDailyORM.instrument_id == inst.id)
            .order_by(MarketPriceDailyORM.trade_date.desc())
            .first()
        )
        latest_prices[inst.id] = float(latest.raw_close) if latest else 100.0
    return instruments, latest_prices


def _serialize_version(
    ver: BasketVersionORM,
    instruments: dict[str, InstrumentModel],
    latest_prices: dict[str, float],
    preset_override: dict[str, int] | None = None,
) -> dict[str, Any]:
    rows = []
    for c in ver.constituents:
        inst = instruments[c.instrument_id]
        w_bps = (
            preset_override[c.instrument_id]
            if (preset_override and c.instrument_id in preset_override)
            else c.target_weight_bps
        )
        rows.append(
            {
                "instrument_id": inst.id,
                "isin": inst.isin,
                "symbol": inst.symbol,
                "amfi_code": inst.amfi_code,
                "name": inst.name,
                "asset_class": inst.asset_class,
                "execution_rail": inst.execution_rail,
                "plan_type": inst.plan_type,
                "sleeve": c.sleeve,
                "target_weight_bps": w_bps,
                "min_weight_bps": c.min_weight_bps,
                "max_weight_bps": c.max_weight_bps,
                "latest_price": round(latest_prices.get(inst.id, 100.0), 2),
                "metadata": inst.metadata.model_dump(),
            }
        )
    return {
        "id": ver.id,
        "basket_id": ver.basket_id,
        "version_number": ver.version_number,
        "status": ver.status,
        "rationale": ver.rationale,
        "effective_from": ver.effective_from.isoformat(),
        "published_at": ver.published_at.isoformat() if ver.published_at else None,
        "constituents": rows,
    }


def _get_basket_and_active_version(
    db: Session, slug: str
) -> tuple[BasketORM, BasketVersionORM]:
    basket = db.query(BasketORM).filter(BasketORM.slug == slug).first()
    if basket is None:
        raise HTTPException(status_code=404, detail=f"Basket '{slug}' not found")
    ver = (
        db.query(BasketVersionORM)
        .filter(
            BasketVersionORM.basket_id == basket.id,
            BasketVersionORM.status == "PUBLISHED",
        )
        .order_by(BasketVersionORM.version_number.desc())
        .first()
    )
    if ver is None:
        raise HTTPException(status_code=404, detail=f"No published version for '{slug}'")
    return basket, ver


class SimulateInvestmentRequest(BaseModel):
    amount_inr: float = Field(gt=0)
    risk_preset: RiskProfile | None = None


class TaxLotInput(BaseModel):
    id: str
    instrument_id: str
    purchase_date: date
    units: float = Field(gt=0)
    cost_basis_per_unit: float = Field(ge=0)
    remaining_units: float = Field(ge=0)


class SimulateRebalanceRequest(BaseModel):
    holdings_inr: dict[str, float] = Field(default_factory=dict)
    inflow_cash_inr: float = Field(default=0.0, ge=0.0)
    risk_preset: RiskProfile | None = None
    suppress_exit_load_below_inr: float = Field(default=5000.0, ge=0.0)
    tax_lots: list[TaxLotInput] = Field(default_factory=list)


class DraftConstituentInput(BaseModel):
    instrument_id: str
    sleeve: str
    target_weight_bps: int = Field(gt=0, le=10000)
    min_weight_bps: int = Field(default=0, ge=0, le=10000)
    max_weight_bps: int = Field(default=10000, ge=0, le=10000)


class CreateDraftRequest(BaseModel):
    rationale: str = Field(min_length=1)
    effective_from: date | None = None
    constituents: list[DraftConstituentInput] | None = None
    csv_text: str | None = None


@router.get("")
def list_three_baskets(db: Session = Depends(get_db)) -> dict[str, Any]:
    _ensure_seeded(db)
    instruments, latest_prices = _load_instruments_and_prices(db)
    baskets = db.query(BasketORM).order_by(BasketORM.category, BasketORM.slug).all()

    items = []
    for b in baskets:
        ver = (
            db.query(BasketVersionORM)
            .filter(BasketVersionORM.basket_id == b.id, BasketVersionORM.status == "PUBLISHED")
            .order_by(BasketVersionORM.version_number.desc())
            .first()
        )
        if ver is None:
            continue
        c_models = [BasketConstituentModel.model_validate(c) for c in ver.constituents]
        min_ticket = compute_dynamic_min_ticket_inr(
            c_models,
            instruments,
            latest_prices,
            execution_rail=b.execution_rail,
        )
        items.append(
            {
                "id": b.id,
                "slug": b.slug,
                "name": b.name,
                "category": b.category,
                "execution_rail": b.execution_rail,
                "regulatory_mode": b.regulatory_mode,
                "rebalance_drift_bps": b.rebalance_drift_bps,
                "rebalance_cadence": b.rebalance_cadence,
                "risk_profile": b.risk_profile,
                "status": b.status,
                "description": b.description,
                "min_investment_inr": min_ticket,
                "preset_weights": b.preset_weights,
                "active_version": _serialize_version(ver, instruments, latest_prices),
            }
        )
    return {"baskets": items}


@router.get("/{slug}")
def get_three_basket_detail(
    slug: str,
    preset: RiskProfile | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_seeded(db)
    instruments, latest_prices = _load_instruments_and_prices(db)
    b, ver = _get_basket_and_active_version(db, slug)
    preset_override = (
        b.preset_weights.get(preset)
        if (preset and b.preset_weights and preset in b.preset_weights)
        else None
    )
    c_models = [BasketConstituentModel.model_validate(c) for c in ver.constituents]
    min_ticket = compute_dynamic_min_ticket_inr(
        c_models,
        instruments,
        latest_prices,
        execution_rail=b.execution_rail,
        target_override_bps=preset_override,
    )
    return {
        "id": b.id,
        "slug": b.slug,
        "name": b.name,
        "category": b.category,
        "execution_rail": b.execution_rail,
        "regulatory_mode": b.regulatory_mode,
        "rebalance_drift_bps": b.rebalance_drift_bps,
        "rebalance_cadence": b.rebalance_cadence,
        "risk_profile": b.risk_profile,
        "status": b.status,
        "description": b.description,
        "min_investment_inr": min_ticket,
        "preset_weights": b.preset_weights,
        "active_version": _serialize_version(ver, instruments, latest_prices, preset_override),
    }


@router.post("/{slug}/simulate-investment")
def simulate_investment(
    slug: str,
    req: SimulateInvestmentRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_seeded(db)
    instruments, latest_prices = _load_instruments_and_prices(db)
    b, ver = _get_basket_and_active_version(db, slug)
    b_model = BasketModel.model_validate(b)
    c_models = [BasketConstituentModel.model_validate(c) for c in ver.constituents]
    preset_override = (
        b.preset_weights.get(req.risk_preset)
        if (req.risk_preset and b.preset_weights and req.risk_preset in b.preset_weights)
        else None
    )
    plan = solve_initial_investment(
        b_model,
        c_models,
        instruments,
        latest_prices,
        req.amount_inr,
        target_override_bps=preset_override,
    )
    return {
        "basket_slug": plan.basket_slug,
        "execution_rail": plan.execution_rail,
        "requested_amount_inr": plan.requested_amount_inr,
        "deployed_amount_inr": plan.deployed_amount_inr,
        "cash_buffer_inr": plan.cash_buffer_inr,
        "max_weight_error_pct": plan.max_weight_error_pct,
        "min_recommended_ticket_inr": plan.min_recommended_ticket_inr,
        "legs": [leg.model_dump() for leg in plan.legs],
    }


@router.post("/{slug}/backtest")
def backtest_three_basket(
    slug: str,
    preset: RiskProfile | None = Query(default=None),
    version_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_seeded(db)
    b, active_ver = _get_basket_and_active_version(db, slug)
    ver = active_ver
    if version_id:
        candidate = (
            db.query(BasketVersionORM)
            .filter(BasketVersionORM.id == version_id, BasketVersionORM.basket_id == b.id)
            .first()
        )
        if candidate is None:
            raise HTTPException(status_code=404, detail="Version not found")
        ver = candidate

    c_models = [BasketConstituentModel.model_validate(c) for c in ver.constituents]
    preset_override = (
        b.preset_weights.get(preset)
        if (preset and b.preset_weights and preset in b.preset_weights)
        else None
    )

    price_series: dict[str, list[tuple[date, float, float]]] = {}
    for c in c_models:
        rows = (
            db.query(MarketPriceDailyORM)
            .filter(MarketPriceDailyORM.instrument_id == c.instrument_id)
            .order_by(MarketPriceDailyORM.trade_date.asc())
            .all()
        )
        price_series[c.instrument_id] = [
            (r.trade_date, float(r.raw_close), float(r.adjusted_tri_price)) for r in rows
        ]

    res = run_tri_backtest(c_models, price_series, target_override_bps=preset_override)
    return {
        "basket_slug": b.slug,
        "version_number": ver.version_number,
        "start_date": res.start_date.isoformat(),
        "end_date": res.end_date.isoformat(),
        "cagr_pct": res.cagr_pct,
        "max_drawdown_pct": res.max_drawdown_pct,
        "volatility_pct": res.volatility_pct,
        "sharpe_ratio": res.sharpe_ratio,
        "sortino_ratio": res.sortino_ratio,
        "rolling_1y_pct": res.rolling_1y_pct,
        "rolling_3y_pct": res.rolling_3y_pct,
        "curve": [
            {
                "date": pt.trade_date.isoformat(),
                "tri_value": pt.tri_value,
                "raw_value": pt.raw_value,
            }
            for pt in res.curve
        ],
    }


@router.post("/{slug}/simulate-rebalance")
def simulate_rebalance(
    slug: str,
    req: SimulateRebalanceRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_seeded(db)
    instruments, latest_prices = _load_instruments_and_prices(db)
    b, ver = _get_basket_and_active_version(db, slug)
    b_model = BasketModel.model_validate(b)
    c_models = [BasketConstituentModel.model_validate(c) for c in ver.constituents]
    preset_override = (
        b.preset_weights.get(req.risk_preset)
        if (req.risk_preset and b.preset_weights and req.risk_preset in b.preset_weights)
        else None
    )
    lots = [
        ClientTaxLotModel(
            id=l.id,
            portfolio_id="sim-portfolio",
            instrument_id=l.instrument_id,
            purchase_date=l.purchase_date,
            units=l.units,
            cost_basis_per_unit=l.cost_basis_per_unit,
            remaining_units=l.remaining_units,
        )
        for l in req.tax_lots
    ]
    res = solve_rebalance_plan(
        b_model,
        c_models,
        instruments,
        latest_prices,
        req.holdings_inr,
        inflow_cash_inr=req.inflow_cash_inr,
        tax_lots=lots,
        suppress_exit_load_below_inr=req.suppress_exit_load_below_inr,
        target_override_bps=preset_override,
    )
    return {
        "basket_slug": res.basket_slug,
        "drift_breached": res.drift_scan.drift_breached,
        "max_drift_bps": res.drift_scan.max_drift_bps,
        "sleeve_drifts": [
            {
                "sleeve": sd.sleeve,
                "current_bps": sd.current_bps,
                "target_bps": sd.target_bps,
                "drift_bps": sd.drift_bps,
                "breached": sd.breached,
            }
            for sd in res.drift_scan.sleeve_drifts
        ],
        "estimated_exit_load_inr": res.estimated_exit_load_inr,
        "tax_warnings": res.tax_warnings,
        "legs": [leg.model_dump() for leg in res.legs],
    }


@router.get("/{slug}/versions")
def list_basket_versions(slug: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    _ensure_seeded(db)
    instruments, latest_prices = _load_instruments_and_prices(db)
    b = db.query(BasketORM).filter(BasketORM.slug == slug).first()
    if b is None:
        raise HTTPException(status_code=404, detail=f"Basket '{slug}' not found")
    versions = (
        db.query(BasketVersionORM)
        .filter(BasketVersionORM.basket_id == b.id)
        .order_by(BasketVersionORM.version_number.desc())
        .all()
    )
    return {
        "basket_slug": b.slug,
        "versions": [_serialize_version(v, instruments, latest_prices) for v in versions],
    }


class SyncMarketDataRequest(BaseModel):
    scope: Literal["ALL", "NSE", "AMFI"] = "ALL"


@router.get("/ops/verify-auth")
def verify_ops_auth(_admin: str = Depends(require_ops_admin)) -> dict[str, Any]:
    return {"authorized": True, "principal": _admin}


@router.post("/ops/sync-market-data")
def sync_market_data(
    req: SyncMarketDataRequest,
    _admin: str = Depends(require_ops_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Trigger daily AMFI NAV and/or NSE exchange TRI market data sync."""
    _ensure_seeded(db)
    bars_written = 0
    updated_instruments = 0
    errors: list[str] = []
    today = date.today()

    if req.scope in ("ALL", "AMFI"):
        try:
            amfi_bars = ingest_amfi_daily_navs(db)
            bars_written += amfi_bars
            updated_instruments += amfi_bars
        except Exception as exc:
            errors.append(f"AMFI sync error: {exc}")

    if req.scope in ("ALL", "NSE"):
        ex_insts = (
            db.query(InstrumentORM)
            .filter(InstrumentORM.execution_rail == "DEMAT_EXCHANGE")
            .all()
        )
        nse_bars: list[ExchangeDailyBar] = []
        for inst in ex_insts:
            try:
                price = fetch_nse_equity_quote(inst.symbol, timeout=4.0)
                if price and price > 0:
                    nse_bars.append(
                        ExchangeDailyBar(
                            isin=inst.isin,
                            trade_date=today,
                            raw_close=price,
                        )
                    )
            except Exception as exc:
                errors.append(f"{inst.symbol}: {exc}")
        if nse_bars:
            written = upsert_exchange_bars(db, nse_bars, source="NSE_LIVE_SYNC")
            bars_written += written
            updated_instruments += written

    return {
        "scope": req.scope,
        "updated_instruments": updated_instruments,
        "bars_written": bars_written,
        "errors": errors,
        "as_of_date": today.isoformat(),
    }


@router.post("/{slug}/drafts")
def create_basket_draft(
    slug: str,
    req: CreateDraftRequest,
    _admin: str = Depends(require_ops_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_seeded(db)
    if req.csv_text:
        try:
            draft = create_draft_version_from_csv(
                db,
                slug,
                req.csv_text,
                rationale=req.rationale,
                effective_from=req.effective_from,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        instruments, latest_prices = _load_instruments_and_prices(db)
        return {"version": _serialize_version(draft, instruments, latest_prices)}

    if not req.constituents:
        raise HTTPException(status_code=422, detail="Provide either constituents or csv_text")

    b = db.query(BasketORM).filter(BasketORM.slug == slug).first()
    if b is None:
        raise HTTPException(status_code=404, detail=f"Basket '{slug}' not found")
    instruments, latest_prices = _load_instruments_and_prices(db)
    b_model = BasketModel.model_validate(b)
    c_models = [
        BasketConstituentModel(
            instrument_id=c.instrument_id,
            sleeve=c.sleeve,
            target_weight_bps=c.target_weight_bps,
            min_weight_bps=c.min_weight_bps,
            max_weight_bps=c.max_weight_bps,
        )
        for c in req.constituents
    ]
    try:
        validate_version_publish_invariants(b_model, c_models, instruments)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    max_ver = (
        db.query(BasketVersionORM)
        .filter(BasketVersionORM.basket_id == b.id)
        .order_by(BasketVersionORM.version_number.desc())
        .first()
    )
    next_num = (max_ver.version_number + 1) if max_ver else 1
    ver_id = f"{b.id}-v{next_num}-{uuid.uuid4().hex[:6]}"
    draft = BasketVersionORM(
        id=ver_id,
        basket_id=b.id,
        version_number=next_num,
        status="DRAFT",
        rationale=req.rationale,
        effective_from=req.effective_from or date.today(),
        published_at=None,
    )
    db.add(draft)
    for cm in c_models:
        db.add(
            BasketConstituentORM(
                id=f"{ver_id}-{cm.instrument_id}",
                version_id=ver_id,
                instrument_id=cm.instrument_id,
                sleeve=cm.sleeve,
                target_weight_bps=cm.target_weight_bps,
                min_weight_bps=cm.min_weight_bps,
                max_weight_bps=cm.max_weight_bps,
            )
        )
    db.commit()
    db.refresh(draft)
    return {"version": _serialize_version(draft, instruments, latest_prices)}


@router.post("/{slug}/versions/{version_id}/publish")
def publish_basket_version(
    slug: str,
    version_id: str,
    _admin: str = Depends(require_ops_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_seeded(db)
    b = db.query(BasketORM).filter(BasketORM.slug == slug).first()
    if b is None:
        raise HTTPException(status_code=404, detail=f"Basket '{slug}' not found")
    ver = (
        db.query(BasketVersionORM)
        .filter(BasketVersionORM.id == version_id, BasketVersionORM.basket_id == b.id)
        .first()
    )
    if ver is None:
        raise HTTPException(status_code=404, detail="Version not found")
    if ver.status == "PUBLISHED":
        raise HTTPException(status_code=409, detail="Version is already PUBLISHED")

    instruments, latest_prices = _load_instruments_and_prices(db)
    b_model = BasketModel.model_validate(b)
    c_models = [BasketConstituentModel.model_validate(c) for c in ver.constituents]
    try:
        validate_version_publish_invariants(b_model, c_models, instruments)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    prev_published = (
        db.query(BasketVersionORM)
        .filter(
            BasketVersionORM.basket_id == b.id,
            BasketVersionORM.status == "PUBLISHED",
            BasketVersionORM.id != ver.id,
        )
        .order_by(BasketVersionORM.version_number.desc())
        .first()
    )
    prev_weights = (
        {c.instrument_id: c.target_weight_bps for c in prev_published.constituents}
        if prev_published
        else {}
    )

    ver.status = "PUBLISHED"
    ver.published_at = datetime.now(UTC).replace(tzinfo=None)
    db.commit()
    db.refresh(ver)

    from src.three_baskets.compliance.service import record_model_change_restrictions

    new_weights = {c.instrument_id: c.target_weight_bps for c in ver.constituents}
    changes: list[dict[str, str]] = []
    for inst_id in set(new_weights) | set(prev_weights):
        if inst_id not in instruments:
            continue
        delta = new_weights.get(inst_id, 0) - prev_weights.get(inst_id, 0)
        if delta != 0 or not prev_weights:
            changes.append(
                {
                    "instrument_id": inst_id,
                    "symbol": instruments[inst_id].symbol,
                    "isin": instruments[inst_id].isin,
                    "action_side": "BUY" if delta >= 0 else "SELL",
                }
            )
    if changes:
        record_model_change_restrictions(db, ver.id, changes)

    return {"version": _serialize_version(ver, instruments, latest_prices)}
