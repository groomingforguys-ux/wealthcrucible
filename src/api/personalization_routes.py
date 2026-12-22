"""FastAPI routes for the Personalized Portfolio Pipeline (/api/v1/personalization/*)."""

from __future__ import annotations

import hashlib
import os
import uuid
from datetime import UTC, date, datetime
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.api.client_auth import (
    AuthenticatedClient,
    assert_client_ownership,
    get_optional_client_user,
    require_client_user,
    set_pg_rls_subject,
)
from src.api.three_baskets_auth import require_ops_admin
from src.api.three_baskets_routes import (
    _ensure_seeded,
    _get_basket_and_active_version,
    _load_instruments_and_prices,
)
from src.db.session import get_db
from src.three_baskets.db_models import (
    ClientPortfolioORM,
    ClientRailAccountORM,
    ExecutionOrderORM,
    ExecutionWebhookEventORM,
    MarketPriceDailyORM,
    RebalanceProposalORM,
    ThreeBasketsBase,
    decrypt_token,
    encrypt_token,
)
from src.three_baskets.execution.base import ApprovalGateError
from src.three_baskets.execution.demat_adapter import DematBrokerAdapter
from src.three_baskets.execution.mf_adapter import MfRailAdapter
from src.three_baskets.models import (
    BasketConstituentModel,
    BasketModel,
    ClientRegulatoryMode,
    ProposedLeg,
    RebalanceProposalModel,
    RiskProfile,
    validate_client_regulatory_isolation,
)
from src.three_baskets.personalization.db_models import (
    ClientPortfolioConstraintsORM,
    ClientProfileORM,
    ClientTargetAllocationORM,
    ExternalHoldingsSnapshotORM,
    RiskAssessmentORM,
    ScheduledTransitionLegORM,
    TransitionPlanORM,
)
from src.three_baskets.personalization.models import (
    ClientPortfolioConstraintsModel,
    ExternalHoldingLot,
    HouseholdContext,
    PersonalizedTargetWeight,
    RiskQuestionnaireAnswers,
)
from src.three_baskets.personalization.cas_pdf import CasParseError, parse_cas_pdf
from src.three_baskets.personalization.overlay_solver import (
    solve_dynamic_sip_routing,
    solve_personalized_overlay,
)
from src.three_baskets.personalization.risk_ips import compute_risk_score_and_ips
from src.three_baskets.personalization.tax_harvester import preview_q4_tax_harvest
from src.three_baskets.personalization.transition_planner import build_transition_plan
from src.three_baskets.personalization.xray import parse_holdings_csv, run_portfolio_xray

router = APIRouter(prefix="/api/v1/personalization", tags=["personalization"])


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _ensure_personalization_tables(db: Session) -> None:
    _ensure_seeded(db)
    ThreeBasketsBase.metadata.create_all(bind=db.get_bind())


class XRayRequest(BaseModel):
    lots: list[ExternalHoldingLot] = Field(default_factory=list)
    csv_text: str | None = None
    household: HouseholdContext = Field(default_factory=HouseholdContext)


class RiskProfileRequest(BaseModel):
    external_user_id: str = Field(default="demo-user", min_length=1)
    full_name: str = Field(default="Sikka Client", min_length=1)
    pan: str = Field(default="ABCDE1234F", min_length=5)
    regulatory_mode: ClientRegulatoryMode = "ADVISORY"
    cefcom_mandate_ref: str | None = None
    household: HouseholdContext = Field(default_factory=HouseholdContext)
    answers: RiskQuestionnaireAnswers


class SolveTargetRequest(BaseModel):
    client_id: str | None = None
    basket_slug: str
    regulatory_mode: ClientRegulatoryMode = "ADVISORY"
    risk_score: int = Field(default=55, ge=1, le=100)
    risk_tier: RiskProfile = "BALANCED"
    household: HouseholdContext = Field(default_factory=HouseholdContext)
    constraints: ClientPortfolioConstraintsModel


class TransitionPlanRequest(BaseModel):
    client_id: str = "demo-client"
    target_allocation_id: str = "demo-alloc"
    legacy_lots: list[ExternalHoldingLot]
    target_weights: list[PersonalizedTargetWeight]
    do_not_sell_isins: list[str] = Field(default_factory=list)
    annual_ltcg_tax_budget_inr: float = Field(default=125000.0, ge=0.0)


class DynamicSipRequest(BaseModel):
    basket_slug: str
    monthly_sip_inr: float = Field(gt=0)
    current_holdings_inr: dict[str, float] = Field(default_factory=dict)
    target_override_bps: dict[str, int] | None = None


class TaxHarvestRequest(BaseModel):
    lots: list[ExternalHoldingLot]
    ltcg_used_ytd_inr: float = Field(default=0.0, ge=0.0)


class ProposeWithConsentRequest(BaseModel):
    client_id: str
    basket_slug: str
    regulatory_mode: ClientRegulatoryMode
    kyc_verified: bool
    mitc_accepted: bool
    agreement_signed: bool
    consent_ip: str = "127.0.0.1"
    legs: list[ProposedLeg]
    target_weights: dict[str, float] = Field(default_factory=dict)


@router.post("/xray")
def api_portfolio_xray(req: XRayRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    lots = list(req.lots)
    if req.csv_text:
        lots.extend(parse_holdings_csv(req.csv_text))
    res = run_portfolio_xray(lots, household=req.household)
    return {
        "total_value_inr": res.total_value_inr,
        "regular_mf_value_inr": res.regular_mf_value_inr,
        "annual_commission_drag_inr": res.annual_commission_drag_inr,
        "five_year_compounded_drag_inr": res.five_year_compounded_drag_inr,
        "concentration_alerts": [
            {
                "isin": a.isin,
                "name": a.name,
                "weight_pct": a.weight_pct,
                "reason": a.reason,
            }
            for a in res.concentration_alerts
        ],
        "overlap_alerts": res.overlap_alerts,
        "duplicate_folio_alerts": res.duplicate_folio_alerts,
        "asset_class_skew_pct": res.asset_class_skew_pct,
        "recommended_skew_pct": res.recommended_skew_pct,
        "tri_benchmark_gap_pct": res.tri_benchmark_gap_pct,
    }


@router.post("/xray/upload-cas")
async def api_upload_cas_pdf(
    file: UploadFile = File(...),
    password: str = Form(default=""),
    target_basket_slug: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Anonymous-friendly in-memory CAS PDF parser + instant X-Ray diagnostic."""
    _ensure_personalization_tables(db)
    pdf_bytes = await file.read()
    try:
        lots = parse_cas_pdf(pdf_bytes, password=password)
    except CasParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    res = run_portfolio_xray(lots)
    return {
        "lot_count": len(lots),
        "target_basket_slug": target_basket_slug,
        "lots": [l.model_dump(mode="json") for l in lots],
        "xray": {
            "total_value_inr": res.total_value_inr,
            "regular_mf_value_inr": res.regular_mf_value_inr,
            "annual_commission_drag_inr": res.annual_commission_drag_inr,
            "five_year_compounded_drag_inr": res.five_year_compounded_drag_inr,
            "concentration_alerts": [
                {
                    "isin": a.isin,
                    "name": a.name,
                    "weight_pct": a.weight_pct,
                    "reason": a.reason,
                }
                for a in res.concentration_alerts
            ],
            "overlap_alerts": res.overlap_alerts,
            "duplicate_folio_alerts": res.duplicate_folio_alerts,
            "asset_class_skew_pct": res.asset_class_skew_pct,
            "recommended_skew_pct": res.recommended_skew_pct,
            "tri_benchmark_gap_pct": res.tri_benchmark_gap_pct,
        },
    }


@router.post("/risk-profile")
def api_risk_profile(
    req: RiskProfileRequest,
    user: AuthenticatedClient = Depends(require_client_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    set_pg_rls_subject(db, user.user_id)
    assert_client_ownership(user, req.external_user_id)
    if req.regulatory_mode == "DISTRIBUTOR" and req.cefcom_mandate_ref is not None:
        raise HTTPException(
            status_code=422,
            detail="SEBI isolation: DISTRIBUTOR client cannot carry a cefcom_mandate_ref.",
        )

    pan_hash = hashlib.sha256(req.pan.strip().upper().encode("utf-8")).hexdigest()
    profile = (
        db.query(ClientProfileORM)
        .filter(ClientProfileORM.external_user_id == req.external_user_id)
        .first()
    )
    if profile is None:
        profile = ClientProfileORM(
            id=f"cli-{uuid.uuid4().hex[:10]}",
            external_user_id=req.external_user_id,
            full_name=req.full_name,
            pan_hash=pan_hash,
            regulatory_mode=req.regulatory_mode,
            kyc_verified=True,
            cefcom_mandate_ref=req.cefcom_mandate_ref,
            household_context=req.household.model_dump(),
        )
        db.add(profile)
    else:
        profile.full_name = req.full_name
        profile.regulatory_mode = req.regulatory_mode
        profile.cefcom_mandate_ref = req.cefcom_mandate_ref
        profile.household_context = req.household.model_dump()

    res = compute_risk_score_and_ips(
        req.answers,
        client_name=req.full_name,
        regulatory_mode=req.regulatory_mode,
        household=req.household,
    )
    assessment = RiskAssessmentORM(
        id=f"risk-{uuid.uuid4().hex[:10]}",
        client_id=profile.id,
        answers_json=req.answers.model_dump(),
        risk_score=res.risk_score,
        risk_tier=res.risk_tier,
        goal_horizon_years=req.answers.horizon_years,
        ips_json=res.ips_json,
        assessed_at=res.assessed_at,
        expires_at=res.expires_at,
    )
    db.add(assessment)
    db.commit()

    return {
        "client_id": profile.id,
        "risk_score": res.risk_score,
        "risk_tier": res.risk_tier,
        "recommended_mf_basket": res.recommended_mf_basket,
        "recommended_equity_sleeves": res.recommended_equity_sleeves,
        "allowed_baskets": res.allowed_baskets,
        "ips_json": res.ips_json,
        "expires_at": res.expires_at.isoformat(),
    }


@router.post("/solve-target")
def api_solve_target(
    req: SolveTargetRequest,
    user: AuthenticatedClient | None = Depends(get_optional_client_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    b, ver = _get_basket_and_active_version(db, req.basket_slug)
    b_model = BasketModel.model_validate(b)

    try:
        validate_client_regulatory_isolation(req.regulatory_mode, b_model.regulatory_mode)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    instruments, latest_prices = _load_instruments_and_prices(db)
    c_models = [BasketConstituentModel.model_validate(c) for c in ver.constituents]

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

    try:
        solved = solve_personalized_overlay(
            b_model,
            c_models,
            instruments,
            latest_prices,
            price_series,
            req.constraints,
            risk_score=req.risk_score,
            risk_tier=req.risk_tier,
            regulatory_mode=req.regulatory_mode,
            household=req.household,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    alloc_id = f"alloc-{uuid.uuid4().hex[:10]}"
    if user is not None and req.client_id:
        profile = db.get(ClientProfileORM, req.client_id)
        if profile is not None:
            assert_client_ownership(user, profile.external_user_id)
            db.add(
                ClientPortfolioConstraintsORM(
                    id=f"cons-{uuid.uuid4().hex[:10]}",
                    client_id=req.client_id,
                    basket_id=b.id,
                    capital_inr=req.constraints.capital_inr,
                    monthly_sip_inr=req.constraints.monthly_sip_inr,
                    excluded_isins=req.constraints.excluded_isins,
                    excluded_sectors=req.constraints.excluded_sectors,
                    do_not_sell_isins=req.constraints.do_not_sell_isins,
                    max_single_weight_bps=req.constraints.max_single_weight_bps,
                    annual_ltcg_tax_budget_inr=req.constraints.annual_ltcg_tax_budget_inr,
                    custom_sleeve_bounds=req.constraints.custom_sleeve_bounds,
                    glide_path_target_date=req.constraints.glide_path_target_date,
                    allow_suitability_override=req.constraints.allow_suitability_override,
                    override_acknowledgement=req.constraints.override_acknowledgement,
                )
            )
            db.add(
                ClientTargetAllocationORM(
                    id=alloc_id,
                    client_id=req.client_id,
                    basket_version_id=ver.id,
                    target_weights_json=[t.model_dump() for t in solved.target_weights],
                    tracking_error_bps=solved.tracking_error_bps,
                    suitability_status=solved.suitability_status,
                    solver_notes=solved.solver_notes,
                )
            )
            db.commit()

    return {
        "target_allocation_id": alloc_id,
        "basket_slug": solved.basket_slug,
        "suitability_status": solved.suitability_status,
        "tracking_error_bps": solved.tracking_error_bps,
        "solver_notes": solved.solver_notes,
        "target_weights": [t.model_dump() for t in solved.target_weights],
        "order_plan": {
            "deployed_amount_inr": solved.order_plan.deployed_amount_inr,
            "cash_buffer_inr": solved.order_plan.cash_buffer_inr,
            "max_weight_error_pct": solved.order_plan.max_weight_error_pct,
            "min_recommended_ticket_inr": solved.order_plan.min_recommended_ticket_inr,
            "legs": [l.model_dump() for l in solved.order_plan.legs],
        },
    }


@router.post("/transition-plan")
def api_transition_plan(
    req: TransitionPlanRequest,
    user: AuthenticatedClient | None = Depends(get_optional_client_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    plan = build_transition_plan(
        req.client_id,
        req.target_allocation_id,
        req.legacy_lots,
        req.target_weights,
        do_not_sell_isins=req.do_not_sell_isins,
        annual_ltcg_tax_budget_inr=req.annual_ltcg_tax_budget_inr,
    )
    if (
        user is not None
        and db.get(ClientProfileORM, req.client_id) is not None
        and db.get(ClientTargetAllocationORM, req.target_allocation_id) is not None
    ):
        profile = db.get(ClientProfileORM, req.client_id)
        assert profile is not None
        assert_client_ownership(user, profile.external_user_id)
        db.add(
            ExternalHoldingsSnapshotORM(
                id=f"snap-{uuid.uuid4().hex[:10]}",
                client_id=req.client_id,
                source="MANUAL_JSON",
                as_of_date=date.today(),
                lots_json=[l.model_dump(mode="json") for l in req.legacy_lots],
            )
        )
        tplan_orm = TransitionPlanORM(
            id=plan.id,
            client_id=req.client_id,
            target_allocation_id=req.target_allocation_id,
            estimated_exit_load_inr=plan.estimated_exit_load_inr,
            estimated_stcg_inr=plan.estimated_stcg_inr,
            estimated_ltcg_inr=plan.estimated_ltcg_inr,
            tax_saved_vs_immediate_inr=plan.tax_saved_vs_immediate_inr,
            status="DRAFT",
        )
        db.add(tplan_orm)
        for leg in plan.legs:
            db.add(
                ScheduledTransitionLegORM(
                    id=leg.id,
                    plan_id=plan.id,
                    isin=leg.isin,
                    action=leg.action,
                    scheduled_date=leg.scheduled_date,
                    units_or_amount=leg.units_or_amount,
                    reason=leg.reason,
                    estimated_gain_inr=leg.estimated_gain_inr,
                    status=leg.status,
                )
            )
        db.commit()

    return {
        "plan_id": plan.id,
        "estimated_exit_load_inr": plan.estimated_exit_load_inr,
        "estimated_stcg_inr": plan.estimated_stcg_inr,
        "estimated_ltcg_inr": plan.estimated_ltcg_inr,
        "tax_saved_vs_immediate_inr": plan.tax_saved_vs_immediate_inr,
        "exit_load_saved_inr": plan.exit_load_saved_inr,
        "legs": [l.model_dump(mode="json") for l in plan.legs],
    }


@router.post("/dynamic-sip")
def api_dynamic_sip(req: DynamicSipRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    b, ver = _get_basket_and_active_version(db, req.basket_slug)
    b_model = BasketModel.model_validate(b)
    instruments, latest_prices = _load_instruments_and_prices(db)
    c_models = [BasketConstituentModel.model_validate(c) for c in ver.constituents]

    legs = solve_dynamic_sip_routing(
        b_model,
        c_models,
        instruments,
        latest_prices,
        req.current_holdings_inr,
        req.monthly_sip_inr,
        target_override_bps=req.target_override_bps,
    )
    return {
        "basket_slug": b.slug,
        "monthly_sip_inr": req.monthly_sip_inr,
        "legs": [l.model_dump() for l in legs],
    }


@router.post("/tax-harvest-preview")
def api_tax_harvest_preview(req: TaxHarvestRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    res = preview_q4_tax_harvest(req.lots, ltcg_used_ytd_inr=req.ltcg_used_ytd_inr)
    return {
        "annual_ltcg_exemption_inr": res.annual_ltcg_exemption_inr,
        "remaining_ltcg_exemption_inr": res.remaining_ltcg_exemption_inr,
        "harvestable_ltcg_gain_inr": res.harvestable_ltcg_gain_inr,
        "estimated_tax_saved_inr": res.estimated_tax_saved_inr,
        "loss_offset_available_inr": res.loss_offset_available_inr,
        "candidates": [
            {
                "isin": c.isin,
                "name": c.name,
                "holding_days": c.holding_days,
                "gain_type": c.gain_type,
                "units_to_harvest": c.units_to_harvest,
                "estimated_gain_or_loss_inr": c.estimated_gain_or_loss_inr,
                "action": c.action,
            }
            for c in res.candidates
        ],
    }


@router.post("/propose-with-consent")
def api_propose_with_consent(
    req: ProposeWithConsentRequest,
    user: AuthenticatedClient = Depends(require_client_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    set_pg_rls_subject(db, user.user_id)
    profile = db.get(ClientProfileORM, req.client_id)
    if profile is not None:
        assert_client_ownership(user, profile.external_user_id)
    elif not user.is_ops_admin:
        # Ensure caller can only propose for their own external_user_id
        assert_client_ownership(user, req.client_id)
    if not (req.kyc_verified and req.mitc_accepted and req.agreement_signed):
        raise HTTPException(
            status_code=422,
            detail="SEBI compliance gate: KYC, MITC, and client agreement acceptance are required.",
        )

    from src.three_baskets.compliance.service import append_audit_ledger, assert_pre_advice_gate

    _env_name = (os.getenv("APP_ENV") or os.getenv("ENVIRONMENT") or "").strip().lower()
    _gate_default = "true" if _env_name == "production" else "false"
    if os.getenv("SIKKA_ENFORCE_SEBI_GATE", _gate_default).strip().lower() in {"1", "true", "yes"}:
        if profile is None:
            raise HTTPException(status_code=403, detail="SEBI_PRE_ADVICE_GATE_BLOCKED: Client profile required.")
        assert_pre_advice_gate(db, profile.id)

    b, ver = _get_basket_and_active_version(db, req.basket_slug)
    b_model = BasketModel.model_validate(b)
    try:
        validate_client_regulatory_isolation(req.regulatory_mode, b_model.regulatory_mode)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    portfolio = ClientPortfolioORM(
        id=f"port-{uuid.uuid4().hex[:10]}",
        client_id=req.client_id,
        basket_id=b.id,
        regulatory_mode=req.regulatory_mode,
        basket_regulatory_mode=b_model.regulatory_mode,
    )
    db.add(portfolio)
    db.flush()

    now = _now()
    approval_meta = {
        "kyc_verified": req.kyc_verified,
        "mitc_accepted": req.mitc_accepted,
        "agreement_signed": req.agreement_signed,
        "consent_ip": req.consent_ip,
        "approved_at": now.isoformat(),
    }
    prop_id = f"prop-{uuid.uuid4().hex[:10]}"
    proposal_orm = RebalanceProposalORM(
        id=prop_id,
        portfolio_id=portfolio.id,
        basket_version_id=ver.id,
        current_weights={},
        target_weights=req.target_weights,
        estimated_exit_load=0.0,
        estimated_tax_impact=0.0,
        proposed_legs=[l.model_dump() for l in req.legs],
        status="APPROVED",
        approved_at=now,
        approval_meta=approval_meta,
    )
    db.add(proposal_orm)
    append_audit_ledger(
        db,
        event_type="ADVICE_PROPOSED",
        client_id=req.client_id,
        metadata={
            "proposal_id": prop_id,
            "basket_slug": req.basket_slug,
            "basket_version_id": ver.id,
            "regulatory_mode": req.regulatory_mode,
            "consent_ip": req.consent_ip,
            "leg_count": len(req.legs),
        },
    )

    prop_model = RebalanceProposalModel(
        id=prop_id,
        portfolio_id=portfolio.id,
        basket_version_id=ver.id,
        current_weights={},
        target_weights=req.target_weights,
        proposed_legs=req.legs,
        status="APPROVED",
        approved_at=now,
        approval_meta=approval_meta,
    )

    adapter = (
        DematBrokerAdapter("DHAN")
        if b_model.execution_rail == "DEMAT_EXCHANGE"
        else MfRailAdapter("BSE_STAR_MF")
    )
    orders = adapter.place_batch(prop_model, {"client_id": req.client_id})
    for o in orders:
        db.add(
            ExecutionOrderORM(
                id=o.id,
                proposal_id=o.proposal_id,
                idempotency_key=o.idempotency_key,
                instrument_id=o.instrument_id,
                side=o.side,
                quantity_or_amount=o.quantity_or_amount,
                limit_price=o.limit_price,
                execution_rail=o.execution_rail,
                sequence_order=o.sequence_order,
                status=o.status,
                external_order_id=o.external_order_id,
            )
        )
    db.commit()

    return {
        "proposal_id": prop_id,
        "portfolio_id": portfolio.id,
        "dry_run": adapter.dry_run,
        "order_count": len(orders),
        "orders": [o.model_dump() for o in orders],
    }


class ExecuteProposalRequest(BaseModel):
    proposal_id: str
    broker: str = "DHAN"


@router.post("/execute-proposal")
def api_execute_proposal(
    req: ExecuteProposalRequest,
    user: AuthenticatedClient = Depends(require_client_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    set_pg_rls_subject(db, user.user_id)
    prop = db.get(RebalanceProposalORM, req.proposal_id)
    if prop is None:
        raise HTTPException(status_code=404, detail="Proposal not found.")
    portfolio = db.get(ClientPortfolioORM, prop.portfolio_id)
    if portfolio is None:
        raise HTTPException(status_code=404, detail="Portfolio not found.")
    profile = db.get(ClientProfileORM, portfolio.client_id)
    if profile is not None:
        assert_client_ownership(user, profile.external_user_id)
    else:
        assert_client_ownership(user, portfolio.client_id)

    from src.three_baskets.compliance.service import assert_pre_advice_gate

    _env_name = (os.getenv("APP_ENV") or os.getenv("ENVIRONMENT") or "").strip().lower()
    _gate_default = "true" if _env_name == "production" else "false"
    if os.getenv("SIKKA_ENFORCE_SEBI_GATE", _gate_default).strip().lower() in {"1", "true", "yes"}:
        if profile is None:
            raise HTTPException(status_code=403, detail="SEBI_PRE_ADVICE_GATE_BLOCKED: Client profile required.")
        assert_pre_advice_gate(db, profile.id)

    legs = [ProposedLeg(**l) for l in (prop.proposed_legs or [])]
    if not legs:
        raise HTTPException(status_code=422, detail="Proposal has no legs to execute.")

    rail = legs[0].execution_rail
    prop_model = RebalanceProposalModel(
        id=prop.id,
        portfolio_id=prop.portfolio_id,
        basket_version_id=prop.basket_version_id,
        current_weights=prop.current_weights or {},
        target_weights=prop.target_weights or {},
        proposed_legs=legs,
        status=prop.status,  # type: ignore[arg-type]
        approved_at=prop.approved_at,
        approval_meta=prop.approval_meta,
    )

    rail_acct = (
        db.query(ClientRailAccountORM)
        .filter(ClientRailAccountORM.client_id == portfolio.client_id)
        .first()
    )
    client_ctx: dict[str, Any] = {
        "client_id": portfolio.client_id,
        "regulatory_mode": portfolio.regulatory_mode,
        "ucc": rail_acct.external_account_ref if rail_acct else None,
        "kyc_status": rail_acct.kyc_status if rail_acct else "PENDING",
        "broker_client_id": rail_acct.external_account_ref if rail_acct else None,
        "access_token": decrypt_token(rail_acct.token_encrypted) if (rail_acct and rail_acct.token_encrypted) else None,
    }
    adapter = DematBrokerAdapter(req.broker) if rail == "DEMAT_EXCHANGE" else MfRailAdapter()
    try:
        orders = adapter.place_batch(prop_model, client_ctx)
    except ApprovalGateError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    return {
        "proposal_id": prop.id,
        "execution_mode": adapter.execution_mode,
        "dry_run": adapter.dry_run,
        "orders": [o.model_dump() for o in orders],
    }


@router.get("/me/portfolios")
def api_my_portfolios(
    user: AuthenticatedClient = Depends(require_client_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    set_pg_rls_subject(db, user.user_id)
    profile = (
        db.query(ClientProfileORM)
        .filter(ClientProfileORM.external_user_id == user.user_id)
        .first()
    )
    if profile is None:
        return {"portfolios": []}
    ports = (
        db.query(ClientPortfolioORM)
        .filter(ClientPortfolioORM.client_id == profile.id)
        .all()
    )
    return {
        "portfolios": [
            {
                "id": p.id,
                "basket_id": p.basket_id,
                "regulatory_mode": p.regulatory_mode,
                "risk_preset": p.risk_preset,
                "cash_balance_inr": p.cash_balance_inr,
            }
            for p in ports
        ]
    }


def _mask_rail_account(acct: ClientRailAccountORM) -> dict[str, Any]:
    ref = acct.external_account_ref or ""
    masked_ref = f"***{ref[-4:]}" if len(ref) > 4 else "***"
    return {
        "id": acct.id,
        "rail_type": acct.rail_type,
        "external_account_ref": ref,
        "masked_ref": masked_ref,
        "mandate_id": acct.mandate_id,
        "mandate_status": acct.mandate_status,
        "kyc_status": acct.kyc_status,
        "has_token": bool(acct.token_encrypted),
        "token_masked": "••••••••" if acct.token_encrypted else None,
        "updated_at": acct.updated_at.isoformat(),
    }


class RailAccountUpsertRequest(BaseModel):
    rail_type: str = Field(pattern="^(BSE_STAR_MF|MFAPIS|ASSETPLUS|DHAN|ZERODHA)$")
    external_account_ref: str = Field(min_length=2, max_length=128)
    mandate_id: str | None = None
    mandate_status: str = Field(default="PENDING", pattern="^(PENDING|ACTIVE|REVOKED|NONE)$")
    kyc_status: str = Field(default="VERIFIED", pattern="^(PENDING|VERIFIED|REJECTED)$")
    access_token: str | None = None


@router.get("/me/rail-accounts")
def api_get_my_rail_accounts(
    user: AuthenticatedClient = Depends(require_client_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    set_pg_rls_subject(db, user.user_id)
    profile = (
        db.query(ClientProfileORM)
        .filter(ClientProfileORM.external_user_id == user.user_id)
        .first()
    )
    if profile is None:
        return {"rail_accounts": []}
    accts = (
        db.query(ClientRailAccountORM)
        .filter(ClientRailAccountORM.client_id == profile.id)
        .order_by(ClientRailAccountORM.updated_at.desc())
        .all()
    )
    return {"rail_accounts": [_mask_rail_account(a) for a in accts]}


@router.post("/me/rail-accounts")
def api_upsert_my_rail_account(
    req: RailAccountUpsertRequest,
    user: AuthenticatedClient = Depends(require_client_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    set_pg_rls_subject(db, user.user_id)
    profile = (
        db.query(ClientProfileORM)
        .filter(ClientProfileORM.external_user_id == user.user_id)
        .first()
    )
    if profile is None:
        raise HTTPException(
            status_code=404,
            detail="Client profile not found. Complete Risk Profile first.",
        )

    # Strict SEBI compliance: DISTRIBUTOR clients cannot link Demat equity broker rails
    if profile.regulatory_mode == "DISTRIBUTOR" and req.rail_type in ("DHAN", "ZERODHA"):
        raise HTTPException(
            status_code=403,
            detail="SEBI isolation: DISTRIBUTOR client cannot link Demat equity broker rail.",
        )

    existing = (
        db.query(ClientRailAccountORM)
        .filter(
            ClientRailAccountORM.client_id == profile.id,
            ClientRailAccountORM.rail_type == req.rail_type,
        )
        .first()
    )
    enc_tok = encrypt_token(req.access_token) if req.access_token else None
    if existing is None:
        acct = ClientRailAccountORM(
            id=f"rail-{uuid.uuid4().hex[:10]}",
            client_id=profile.id,
            rail_type=req.rail_type,
            external_account_ref=req.external_account_ref.strip(),
            mandate_id=req.mandate_id,
            mandate_status=req.mandate_status,
            kyc_status=req.kyc_status,
            token_encrypted=enc_tok,
        )
        db.add(acct)
    else:
        acct = existing
        acct.external_account_ref = req.external_account_ref.strip()
        acct.mandate_id = req.mandate_id
        acct.mandate_status = req.mandate_status
        acct.kyc_status = req.kyc_status
        if enc_tok is not None:
            acct.token_encrypted = enc_tok

    db.commit()
    db.refresh(acct)
    return {"rail_account": _mask_rail_account(acct)}


@router.get("/me/summary")
def api_my_summary(
    user: AuthenticatedClient = Depends(require_client_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    set_pg_rls_subject(db, user.user_id)
    profile = (
        db.query(ClientProfileORM)
        .filter(ClientProfileORM.external_user_id == user.user_id)
        .first()
    )
    if profile is None:
        return {
            "has_profile": False,
            "client_profile": None,
            "risk_assessment": None,
            "holdings": [],
            "total_value_inr": 0.0,
            "target_allocation": None,
            "transition_plan": None,
            "scheduled_transition_legs": [],
            "rail_accounts": [],
            "proposals": [],
            "execution_orders": [],
        }

    risk = (
        db.query(RiskAssessmentORM)
        .filter(RiskAssessmentORM.client_id == profile.id)
        .order_by(RiskAssessmentORM.assessed_at.desc())
        .first()
    )
    snap = (
        db.query(ExternalHoldingsSnapshotORM)
        .filter(ExternalHoldingsSnapshotORM.client_id == profile.id)
        .order_by(ExternalHoldingsSnapshotORM.created_at.desc())
        .first()
    )
    holdings = list(snap.lots_json or []) if snap else []
    total_val = round(sum(float(h.get("current_value") or 0.0) for h in holdings), 2)

    target_alloc = (
        db.query(ClientTargetAllocationORM)
        .filter(ClientTargetAllocationORM.client_id == profile.id)
        .order_by(ClientTargetAllocationORM.created_at.desc())
        .first()
    )
    tplan = (
        db.query(TransitionPlanORM)
        .filter(TransitionPlanORM.client_id == profile.id)
        .order_by(TransitionPlanORM.created_at.desc())
        .first()
    )
    tlegs = (
        db.query(ScheduledTransitionLegORM)
        .filter(ScheduledTransitionLegORM.plan_id == tplan.id)
        .order_by(ScheduledTransitionLegORM.scheduled_date.asc())
        .all()
        if tplan
        else []
    )
    rails = (
        db.query(ClientRailAccountORM)
        .filter(ClientRailAccountORM.client_id == profile.id)
        .all()
    )
    ports = (
        db.query(ClientPortfolioORM)
        .filter(ClientPortfolioORM.client_id == profile.id)
        .all()
    )
    port_ids = [p.id for p in ports]
    proposals = (
        db.query(RebalanceProposalORM)
        .filter(RebalanceProposalORM.portfolio_id.in_(port_ids))
        .order_by(RebalanceProposalORM.created_at.desc())
        .limit(10)
        .all()
        if port_ids
        else []
    )
    prop_ids = [pr.id for pr in proposals]
    orders = (
        db.query(ExecutionOrderORM)
        .filter(ExecutionOrderORM.proposal_id.in_(prop_ids))
        .order_by(ExecutionOrderORM.sequence_order.asc())
        .limit(50)
        .all()
        if prop_ids
        else []
    )

    return {
        "has_profile": True,
        "client_profile": {
            "id": profile.id,
            "external_user_id": profile.external_user_id,
            "full_name": profile.full_name,
            "regulatory_mode": profile.regulatory_mode,
            "kyc_verified": profile.kyc_verified,
            "mitc_accepted_at": profile.mitc_accepted_at.isoformat() if profile.mitc_accepted_at else None,
            "household_context": profile.household_context,
        },
        "risk_assessment": (
            {
                "id": risk.id,
                "risk_score": risk.risk_score,
                "risk_tier": risk.risk_tier,
                "goal_horizon_years": risk.goal_horizon_years,
                "ips_json": risk.ips_json,
                "expires_at": risk.expires_at.isoformat(),
            }
            if risk
            else None
        ),
        "holdings": holdings,
        "total_value_inr": total_val,
        "target_allocation": (
            {
                "id": target_alloc.id,
                "basket_version_id": target_alloc.basket_version_id,
                "suitability_status": target_alloc.suitability_status,
                "tracking_error_bps": target_alloc.tracking_error_bps,
                "target_weights": target_alloc.target_weights_json,
                "solver_notes": target_alloc.solver_notes,
            }
            if target_alloc
            else None
        ),
        "transition_plan": (
            {
                "id": tplan.id,
                "estimated_exit_load_inr": tplan.estimated_exit_load_inr,
                "estimated_stcg_inr": tplan.estimated_stcg_inr,
                "estimated_ltcg_inr": tplan.estimated_ltcg_inr,
                "tax_saved_vs_immediate_inr": tplan.tax_saved_vs_immediate_inr,
                "status": tplan.status,
            }
            if tplan
            else None
        ),
        "scheduled_transition_legs": [
            {
                "id": l.id,
                "isin": l.isin,
                "action": l.action,
                "scheduled_date": l.scheduled_date.isoformat(),
                "units_or_amount": l.units_or_amount,
                "reason": l.reason,
                "estimated_gain_inr": l.estimated_gain_inr,
                "status": l.status,
            }
            for l in tlegs
        ],
        "rail_accounts": [_mask_rail_account(r) for r in rails],
        "proposals": [
            {
                "id": pr.id,
                "portfolio_id": pr.portfolio_id,
                "status": pr.status,
                "created_at": pr.created_at.isoformat(),
                "leg_count": len(pr.proposed_legs or []),
            }
            for pr in proposals
        ],
        "execution_orders": [
            {
                "id": o.id,
                "proposal_id": o.proposal_id,
                "instrument_id": o.instrument_id,
                "side": o.side,
                "quantity_or_amount": o.quantity_or_amount,
                "execution_rail": o.execution_rail,
                "status": o.status,
                "external_order_id": o.external_order_id,
            }
            for o in orders
        ],
    }


@router.get("/ops/queue")
def api_ops_personalization_queue(
    _admin: str = Depends(require_ops_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ensure_personalization_tables(db)
    allocs = (
        db.query(ClientTargetAllocationORM)
        .order_by(ClientTargetAllocationORM.created_at.desc())
        .limit(25)
        .all()
    )
    risks = (
        db.query(RiskAssessmentORM)
        .order_by(RiskAssessmentORM.assessed_at.desc())
        .limit(25)
        .all()
    )
    staged_legs = (
        db.query(ScheduledTransitionLegORM)
        .filter(ScheduledTransitionLegORM.action == "STAGED_EXIT")
        .order_by(ScheduledTransitionLegORM.scheduled_date.asc())
        .limit(50)
        .all()
    )
    webhooks = (
        db.query(ExecutionWebhookEventORM)
        .order_by(ExecutionWebhookEventORM.processed_at.desc())
        .limit(20)
        .all()
    )

    return {
        "suitability_overrides": [
            {
                "id": a.id,
                "client_id": a.client_id,
                "suitability_status": a.suitability_status,
                "tracking_error_bps": a.tracking_error_bps,
                "solver_notes": a.solver_notes,
                "created_at": a.created_at.isoformat(),
            }
            for a in allocs
        ],
        "ips_snapshots": [
            {
                "id": r.id,
                "client_id": r.client_id,
                "risk_score": r.risk_score,
                "risk_tier": r.risk_tier,
                "ips_json": r.ips_json,
                "expires_at": r.expires_at.isoformat(),
            }
            for r in risks
        ],
        "upcoming_staged_unlocks": [
            {
                "id": leg.id,
                "plan_id": leg.plan_id,
                "isin": leg.isin,
                "scheduled_date": leg.scheduled_date.isoformat(),
                "units_or_amount": leg.units_or_amount,
                "estimated_gain_inr": leg.estimated_gain_inr,
                "reason": leg.reason,
                "status": leg.status,
            }
            for leg in staged_legs
        ],
        "webhook_events": [
            {
                "id": w.id,
                "provider": w.provider,
                "event_id": w.event_id,
                "event_type": w.event_type,
                "external_order_id": w.external_order_id,
                "signature_verified": w.signature_verified,
                "processed_at": w.processed_at.isoformat(),
            }
            for w in webhooks
        ],
    }


@router.delete("/me/account")
def delete_my_account(
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    """Apple App Store 5.1.1(v) in-app account deletion: anonymize PII while preserving 5-year SEBI audit records."""
    _ensure_personalization_tables(db)
    set_pg_rls_subject(db, user.user_id)
    profile = db.query(ClientProfileORM).filter_by(external_user_id=user.user_id).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Client profile not found.")

    from src.three_baskets.compliance.db_models import HouseholdMemberORM, HouseholdORM
    from src.three_baskets.compliance.service import append_audit_ledger
    from src.three_baskets.retention.db_models import ClientBankAccountORM, ClientNotificationORM

    import logging
    from sqlalchemy import or_

    orig_sub = profile.external_user_id
    orig_pan_hash = profile.pan_hash
    deleted_rails = db.query(ClientRailAccountORM).filter_by(client_id=profile.id).delete()
    deleted_banks = db.query(ClientBankAccountORM).filter_by(client_id=profile.id).delete()
    deleted_snaps = db.query(ExternalHoldingsSnapshotORM).filter_by(client_id=profile.id).delete()
    deleted_notifs = db.query(ClientNotificationORM).filter_by(client_id=profile.id).delete()

    owned_households = db.query(HouseholdORM).filter_by(primary_client_id=profile.id).all()
    owned_hh_ids = [hh.id for hh in owned_households]
    for hh in owned_households:
        hh.household_name = "DELETED_HOUSEHOLD"

    member_filters = [HouseholdMemberORM.client_id == profile.id]
    if owned_hh_ids:
        member_filters.append(HouseholdMemberORM.household_id.in_(owned_hh_ids))
    if orig_pan_hash:
        member_filters.append(HouseholdMemberORM.pan_hash == orig_pan_hash)
    for hm in db.query(HouseholdMemberORM).filter(or_(*member_filters)).all():
        hm.full_name = "DELETED_MEMBER"
        hm.pan_hash = "ANONYMIZED_" + hashlib.sha256(hm.id.encode("utf-8")).hexdigest()[:32]

    profile.full_name = "DELETED_USER"
    profile.pan_hash = "ANONYMIZED_" + hashlib.sha256(profile.id.encode("utf-8")).hexdigest()[:32]
    profile.household_context = {}
    profile.cefcom_mandate_ref = None
    profile.external_user_id = f"deleted-{profile.id}-{uuid.uuid4().hex[:8]}"
    profile.kyc_verified = False

    append_audit_ledger(
        db,
        event_type="ACCOUNT_DELETED_ANONYMIZED",
        client_id=profile.id,
        metadata={
            "deleted_rail_accounts": deleted_rails,
            "deleted_bank_accounts": deleted_banks,
            "deleted_snapshots": deleted_snaps,
            "deleted_notifications": deleted_notifs,
            "audit_retention_years": 5,
        },
    )
    db.commit()

    # Best-effort Cognito user deletion when AWS credentials & pool ID are configured
    pool_id = (os.getenv("COGNITO_USER_POOL_ID") or "").strip()
    if pool_id and orig_sub and not orig_sub.startswith("deleted-"):
        try:
            import boto3

            idp = boto3.client("cognito-idp", region_name=os.getenv("AWS_REGION", "ap-south-1"))
            try:
                idp.admin_delete_user(UserPoolId=pool_id, Username=orig_sub)
            except Exception:
                listed = idp.list_users(UserPoolId=pool_id, Filter=f'sub = "{orig_sub}"', Limit=1)
                users = listed.get("Users") or []
                if users and users[0].get("Username"):
                    idp.admin_delete_user(UserPoolId=pool_id, Username=users[0]["Username"])
        except Exception as exc:
            logging.getLogger(__name__).warning("Cognito admin_delete_user failed for %s: %s", orig_sub, exc)

    return {
        "status": "ANONYMIZED",
        "client_id": profile.id,
        "deleted_rail_accounts": deleted_rails,
        "deleted_bank_accounts": deleted_banks,
        "sebi_audit_records_retained": True,
    }
