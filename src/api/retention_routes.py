"""FastAPI routes for Phase 3 retention: 1-minute OTP pull, Family X-Ray, Multi-Bank, Order Timeline & Alerts."""

from __future__ import annotations

import uuid
from dataclasses import asdict
from datetime import UTC, date, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.api.client_auth import AuthenticatedClient, require_client_user, set_pg_rls_subject
from src.api.three_baskets_auth import require_ops_admin
from src.db.session import get_db
from src.three_baskets.compliance.db_models import HouseholdMemberORM, HouseholdORM
from src.three_baskets.db_models import (
    ClientPortfolioORM,
    ExecutionOrderORM,
    RebalanceProposalORM,
    encrypt_token,
)
from src.three_baskets.personalization.db_models import (
    ClientProfileORM,
    ExternalHoldingsSnapshotORM,
)
from src.three_baskets.personalization.models import ExternalHoldingLot
from src.three_baskets.personalization.xray import run_portfolio_xray
from src.three_baskets.retention.alerts import dispatch_pending_notifications, evaluate_all_clients_alerts
from src.three_baskets.retention.db_models import ClientBankAccountORM, ClientNotificationORM
from src.three_baskets.retention.otp_pull import initiate_otp_pull, verify_otp_and_fetch_lots

router = APIRouter(prefix="/api/v1/retention", tags=["retention"])


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class OtpInitiateRequest(BaseModel):
    mobile: str = Field(..., min_length=10, max_length=16)
    pan: str = Field(..., min_length=10, max_length=10)
    provider: Literal["MF_CENTRAL", "SETU_AA"] = "MF_CENTRAL"


class OtpVerifyRequest(BaseModel):
    session_id: str
    otp: str = Field(..., min_length=6, max_length=6)


class BankAccountCreateRequest(BaseModel):
    account_holder_name: str = Field(..., min_length=2, max_length=255)
    account_number: str = Field(..., pattern=r"^\d{6,32}$")
    ifsc: str = Field(..., pattern=r"^[A-Za-z]{4}0[A-Za-z0-9]{6}$")
    bank_name: str = Field(..., min_length=2, max_length=128)
    is_primary: bool = False
    mandate_ref: str | None = None


def _resolve_profile(db: Session, user: AuthenticatedClient) -> ClientProfileORM:
    set_pg_rls_subject(db, user.user_id)
    profile = db.query(ClientProfileORM).filter_by(external_user_id=user.user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Client profile not found.")
    return profile


@router.post("/otp-pull/initiate")
def post_otp_initiate(
    req: OtpInitiateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    session = initiate_otp_pull(db, req.mobile, req.pan, req.provider)
    return {
        "session_id": session.id,
        "provider": session.provider,
        "status": session.status,
        "expires_at": session.expires_at.isoformat(),
    }


@router.post("/otp-pull/verify")
def post_otp_verify(
    req: OtpVerifyRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    session, lots = verify_otp_and_fetch_lots(db, req.session_id, req.otp)
    xray_report = run_portfolio_xray(lots)
    return {
        "session_id": session.id,
        "provider": session.provider,
        "status": session.status,
        "lots": [lot.model_dump(mode="json") for lot in lots],
        "xray": asdict(xray_report),
    }


@router.get("/family-xray")
def get_family_xray(
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    profile = _resolve_profile(db, user)
    hh = db.query(HouseholdORM).filter_by(primary_client_id=profile.id).first()
    client_ids = {profile.id}
    if hh:
        members = db.query(HouseholdMemberORM).filter_by(household_id=hh.id).all()
        for m in members:
            if m.client_id:
                client_ids.add(m.client_id)

    all_lots: list[ExternalHoldingLot] = []
    for cid in sorted(client_ids):
        snap = (
            db.query(ExternalHoldingsSnapshotORM)
            .filter_by(client_id=cid)
            .order_by(ExternalHoldingsSnapshotORM.created_at.desc())
            .first()
        )
        if snap and snap.lots_json:
            for item in snap.lots_json:
                all_lots.append(ExternalHoldingLot.model_validate(item))

    xray = run_portfolio_xray(all_lots)
    return {
        "household_id": hh.id if hh else None,
        "member_client_count": len(client_ids),
        "total_lots": len(all_lots),
        "xray": asdict(xray),
    }


@router.get("/banks")
def get_my_banks(
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    profile = _resolve_profile(db, user)
    rows = db.query(ClientBankAccountORM).filter_by(client_id=profile.id).all()
    return {
        "banks": [
            {
                "id": b.id,
                "account_holder_name": b.account_holder_name,
                "account_masked": f"****{b.account_number_last4}",
                "ifsc": b.ifsc,
                "bank_name": b.bank_name,
                "is_primary": b.is_primary,
                "penny_drop_verified": b.penny_drop_verified,
                "mandate_ref": b.mandate_ref,
            }
            for b in rows
        ]
    }


@router.post("/banks")
def post_add_bank(
    req: BankAccountCreateRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    set_pg_rls_subject(db, user.user_id)
    profile = (
        db.query(ClientProfileORM)
        .filter_by(external_user_id=user.user_id)
        .with_for_update()
        .first()
    )
    if not profile:
        raise HTTPException(status_code=404, detail="Client profile not found.")

    clean_acct = req.account_number.strip()
    existing = (
        db.query(ClientBankAccountORM)
        .filter_by(
            client_id=profile.id,
            account_number_last4=clean_acct[-4:],
            ifsc=req.ifsc.upper(),
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Bank account already linked.")

    if req.is_primary:
        db.query(ClientBankAccountORM).filter_by(client_id=profile.id).update({"is_primary": False})

    row = ClientBankAccountORM(
        id=f"bnk-{uuid.uuid4().hex[:12]}",
        client_id=profile.id,
        account_holder_name=req.account_holder_name.strip(),
        account_number_last4=clean_acct[-4:],
        account_number_encrypted=encrypt_token(clean_acct),
        ifsc=req.ifsc.upper(),
        bank_name=req.bank_name.strip(),
        is_primary=req.is_primary,
        penny_drop_verified=False,
        mandate_ref=req.mandate_ref,
        created_at=_utcnow(),
    )
    db.add(row)
    db.commit()
    return {
        "id": row.id,
        "account_masked": f"****{row.account_number_last4}",
        "ifsc": row.ifsc,
        "bank_name": row.bank_name,
        "is_primary": row.is_primary,
    }


@router.get("/orders/timeline")
def get_order_timeline(
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    profile = _resolve_profile(db, user)
    portfolios = db.query(ClientPortfolioORM).filter_by(client_id=profile.id).all()
    p_ids = [p.id for p in portfolios]
    if not p_ids:
        return {"timeline": []}

    proposals = (
        db.query(RebalanceProposalORM)
        .filter(RebalanceProposalORM.portfolio_id.in_(p_ids))
        .order_by(RebalanceProposalORM.created_at.desc())
        .all()
    )
    items: list[dict[str, Any]] = []
    for prop in proposals:
        orders = (
            db.query(ExecutionOrderORM)
            .filter_by(proposal_id=prop.id)
            .order_by(ExecutionOrderORM.sequence_order.asc())
            .all()
        )
        statuses = {o.status for o in orders}
        if not orders:
            stage = "CONSENTED" if prop.status == "APPROVED" else "PROPOSED"
        elif statuses & {"FAILED", "PAYMENT_PENDING"}:
            stage = "PAYMENT_PENDING"
        elif statuses <= {"UNITS_ALLOTTED", "FILLED", "EXECUTED", "DRY_RUN"}:
            stage = "ALLOTTED / FILLED"
        else:
            stage = "IN_PROGRESS"

        items.append(
            {
                "proposal_id": prop.id,
                "stage": stage,
                "created_at": prop.created_at.isoformat() if prop.created_at else None,
                "orders": [
                    {
                        "id": o.id,
                        "instrument_id": o.instrument_id,
                        "side": o.side,
                        "quantity_or_amount": o.quantity_or_amount,
                        "status": o.status,
                        "sequence_order": o.sequence_order,
                    }
                    for o in orders
                ],
            }
        )
    return {"timeline": items}


@router.get("/notifications/me")
def get_my_notifications(
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    profile = _resolve_profile(db, user)
    rows = (
        db.query(ClientNotificationORM)
        .filter_by(client_id=profile.id)
        .order_by(ClientNotificationORM.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "notifications": [
            {
                "id": n.id,
                "event_type": n.event_type,
                "title": n.title,
                "body": n.body,
                "status": n.status,
                "payload": n.payload_json,
                "created_at": n.created_at.isoformat(),
            }
            for n in rows
        ]
    }


@router.post("/ops/evaluate-alerts")
def ops_evaluate_all_alerts(
    as_of_date: date | None = None,
    db: Session = Depends(get_db),
    _admin: str = Depends(require_ops_admin),
) -> dict[str, Any]:
    count = evaluate_all_clients_alerts(db, today=as_of_date)
    dispatch = dispatch_pending_notifications(db)
    return {"notifications_created": count, "dispatch": dispatch}


@router.post("/ops/dispatch-alerts")
def ops_dispatch_pending_alerts(
    limit: int = 100,
    db: Session = Depends(get_db),
    _admin: str = Depends(require_ops_admin),
) -> dict[str, Any]:
    return dispatch_pending_notifications(db, limit=max(1, min(limit, 500)))
