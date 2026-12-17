"""FastAPI routes for SEBI IA 2026 compliance (/api/v1/compliance/*)."""

from __future__ import annotations

import os
import re
import uuid
from datetime import UTC, date, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.api.client_auth import AuthenticatedClient, require_client_user, set_pg_rls_subject
from src.api.three_baskets_auth import require_ops_admin
from src.db.session import get_db
from src.three_baskets.compliance.db_models import (
    AdvisorySubscriptionORM,
    ComplaintRecordORM,
    HouseholdMemberORM,
    HouseholdORM,
    RestrictedSecurityLogORM,
)
from src.three_baskets.compliance.service import (
    build_fy_audit_pack_zip,
    complete_esign_agreement,
    create_fee_invoice,
    create_household_with_members,
    get_or_init_onboarding_gate,
    get_or_seed_regulatory_config,
    record_ips_delivery,
    verify_kra_kyc,
)
from src.three_baskets.personalization.db_models import ClientProfileORM

router = APIRouter(prefix="/api/v1/compliance", tags=["compliance"])


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class KraVerifyRequest(BaseModel):
    kra_agency: str = Field(default="CVL_KRA", description="CVL_KRA | NDML_KRA | CAMS_KRA")
    kra_ref: str = Field(..., min_length=3)


class EsignCompleteRequest(BaseModel):
    esign_provider: str = Field(default="DIGIO", description="DIGIO | LEEGALITY | ZOOP")
    esign_doc_id: str = Field(..., min_length=3)
    agreement_sha256: str = Field(..., min_length=16)


class IpsDeliverRequest(BaseModel):
    ips_pdf_sha256: str = Field(..., min_length=16)
    recipient_email: str = Field(..., min_length=5)


class HouseholdMemberInput(BaseModel):
    full_name: str
    relationship_type: str = "SPOUSE"
    pan: str = Field(..., min_length=5)
    client_id: str | None = None


class HouseholdCreateRequest(BaseModel):
    household_name: str
    members: list[HouseholdMemberInput] = Field(default_factory=list)


class SubscriptionCreateRequest(BaseModel):
    household_id: str
    client_id: str
    plan_name: str = "SIKKA_ADVISORY_ANNUAL"
    fee_mode: Literal["FIXED", "AUA_PCT"] = "FIXED"
    annual_fee_inr: float = 25_000.0
    aua_bps: int = 0
    aua_snapshot_inr: float = 0.0
    billing_period_start: date
    billing_period_end: date
    cefcom_mandate_ref: str | None = None


class FeeInvoiceCreateRequest(BaseModel):
    household_id: str
    subscription_id: str
    base_fee_inr: float
    fy_label: str | None = Field(default=None, pattern=r"^FY\d{4}-\d{2}$")
    cefcom_txn_ref: str | None = None


class RegulatoryConfigUpdateRequest(BaseModel):
    entity_name: str | None = None
    sebi_reg_number: str | None = None
    basl_membership_id: str | None = None
    principal_officer_name: str | None = None
    principal_officer_email: str | None = None
    grievance_officer_name: str | None = None
    grievance_officer_email: str | None = None
    last_audit_status: str | None = None


class ComplaintCreateRequest(BaseModel):
    source: Literal["DIRECT", "SCORES", "SMART_ODR"] = "DIRECT"
    month_label: str = Field(..., pattern=r"^\d{4}-\d{2}$")
    status: Literal["OPEN", "RESOLVED"] = "OPEN"
    summary: str = Field(..., min_length=3, max_length=2000)


def _resolve_client_profile(db: Session, user: AuthenticatedClient) -> ClientProfileORM:
    set_pg_rls_subject(db, user.user_id)
    profile = db.query(ClientProfileORM).filter_by(external_user_id=user.user_id).first()
    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Client profile not found. Complete risk profile setup first.",
        )
    return profile


@router.get("/disclosures")
def get_public_disclosures(db: Session = Depends(get_db)) -> dict[str, Any]:
    cfg = get_or_seed_regulatory_config(db)
    complaints = db.query(ComplaintRecordORM).order_by(ComplaintRecordORM.received_at.desc()).all()
    monthly_summary: dict[str, dict[str, int]] = {}
    for c in complaints:
        bucket = monthly_summary.setdefault(c.month_label, {"received": 0, "resolved": 0, "pending": 0})
        bucket["received"] += 1
        if c.status == "RESOLVED":
            bucket["resolved"] += 1
        else:
            bucket["pending"] += 1

    return {
        "entity_name": cfg.entity_name,
        "sebi_reg_number": cfg.sebi_reg_number,
        "basl_membership_id": cfg.basl_membership_id,
        "principal_officer_name": cfg.principal_officer_name,
        "principal_officer_email": cfg.principal_officer_email,
        "grievance_officer_name": cfg.grievance_officer_name,
        "grievance_officer_email": cfg.grievance_officer_email,
        "scores_url": cfg.scores_url,
        "smart_odr_url": cfg.smart_odr_url,
        "investor_charter_md": cfg.investor_charter_md,
        "last_audit_status": cfg.last_audit_status,
        "monthly_complaints": [
            {"month": k, **v} for k, v in sorted(monthly_summary.items(), reverse=True)
        ],
    }


@router.get("/onboarding-status")
def get_my_onboarding_status(
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    profile = _resolve_client_profile(db, user)
    gate = get_or_init_onboarding_gate(db, profile.id)
    db.commit()
    return {
        "client_id": gate.client_id,
        "onboarding_status": gate.onboarding_status,
        "kra_status": gate.kra_status,
        "kra_agency": gate.kra_agency,
        "esign_status": gate.esign_status,
        "esign_provider": gate.esign_provider,
        "ips_emailed_at": gate.ips_emailed_at.isoformat() if gate.ips_emailed_at else None,
    }


def _assert_attestation_allowed(user: AuthenticatedClient) -> None:
    env_name = (os.getenv("APP_ENV") or os.getenv("ENVIRONMENT") or "").strip().lower()
    default_mode = "WEBHOOK_ONLY" if env_name == "production" else "SANDBOX"
    mode = os.getenv("SIKKA_COMPLIANCE_ATTESTATION_MODE", default_mode).strip().upper()
    if mode == "WEBHOOK_ONLY" and not user.is_ops_admin:
        raise HTTPException(
            status_code=403,
            detail="Self-attestation disabled in WEBHOOK_ONLY mode; verified provider webhook or ops review required.",
        )


@router.post("/kra/verify")
def post_verify_kra(
    req: KraVerifyRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    _assert_attestation_allowed(user)
    profile = _resolve_client_profile(db, user)
    gate = verify_kra_kyc(db, profile.id, req.kra_agency, req.kra_ref)
    profile.kyc_verified = True
    db.commit()
    return {"client_id": gate.client_id, "onboarding_status": gate.onboarding_status, "kra_status": gate.kra_status}


@router.post("/esign/complete")
def post_complete_esign(
    req: EsignCompleteRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    _assert_attestation_allowed(user)
    profile = _resolve_client_profile(db, user)
    gate = complete_esign_agreement(db, profile.id, req.esign_provider, req.esign_doc_id, req.agreement_sha256)
    now = _utcnow()
    profile.agreement_signed_at = now
    profile.mitc_accepted_at = now
    db.commit()
    return {"client_id": gate.client_id, "onboarding_status": gate.onboarding_status, "esign_status": gate.esign_status}


@router.post("/ips/deliver")
def post_deliver_ips(
    req: IpsDeliverRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    _assert_attestation_allowed(user)
    profile = _resolve_client_profile(db, user)
    gate = record_ips_delivery(db, profile.id, req.ips_pdf_sha256, req.recipient_email)
    return {
        "client_id": gate.client_id,
        "onboarding_status": gate.onboarding_status,
        "ips_emailed_at": gate.ips_emailed_at.isoformat() if gate.ips_emailed_at else None,
    }


@router.post("/households")
def post_create_household(
    req: HouseholdCreateRequest,
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    profile = _resolve_client_profile(db, user)
    existing = db.query(HouseholdORM).filter_by(primary_client_id=profile.id).first()
    if existing:
        raise HTTPException(status_code=409, detail="Household already exists for this primary client.")
    sanitized_members = []
    for m in req.members:
        d = m.model_dump()
        if d.get("client_id") and d["client_id"] != profile.id and not user.is_ops_admin:
            raise HTTPException(status_code=403, detail="Cannot link another user's client_id without consent.")
        sanitized_members.append(d)
    hh = create_household_with_members(
        db,
        primary_client_id=profile.id,
        household_name=req.household_name,
        members=sanitized_members,
    )
    members = db.query(HouseholdMemberORM).filter_by(household_id=hh.id).all()
    return {
        "household_id": hh.id,
        "household_name": hh.household_name,
        "member_count": len(members),
    }


@router.get("/households/me")
def get_my_household(
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    profile = _resolve_client_profile(db, user)
    hh = db.query(HouseholdORM).filter_by(primary_client_id=profile.id).first()
    if not hh:
        return {"household": None, "members": []}
    members = db.query(HouseholdMemberORM).filter_by(household_id=hh.id).all()
    return {
        "household": {"id": hh.id, "household_name": hh.household_name},
        "members": [
            {
                "id": m.id,
                "full_name": m.full_name,
                "relationship_type": m.relationship_type,
                "pan_hash_prefix": m.pan_hash[:12],
            }
            for m in members
        ],
    }


@router.post("/ops/subscriptions")
def ops_create_subscription(
    req: SubscriptionCreateRequest,
    db: Session = Depends(get_db),
    _admin: str = Depends(require_ops_admin),
) -> dict[str, Any]:
    from src.three_baskets.compliance.service import SEBI_MAX_FAMILY_FIXED_FEE_INR

    period_days = (req.billing_period_end - req.billing_period_start).days
    if period_days <= 0 or period_days > 366:
        raise HTTPException(
            status_code=400,
            detail="SEBI Fee Rule violation: billing period must be between 1 and 366 days.",
        )
    fee_mode = req.fee_mode.upper()
    if fee_mode == "FIXED" and (req.annual_fee_inr <= 0 or req.annual_fee_inr > SEBI_MAX_FAMILY_FIXED_FEE_INR):
        raise HTTPException(
            status_code=400,
            detail=f"SEBI Fee Rule violation: annual_fee_inr must be between 1 and {SEBI_MAX_FAMILY_FIXED_FEE_INR:,.0f}.",
        )
    if fee_mode == "AUA_PCT" and (req.aua_bps <= 0 or req.aua_bps > 250):
        raise HTTPException(
            status_code=400,
            detail="SEBI Fee Rule violation: aua_bps must be between 1 and 250 (2.5% ceiling).",
        )
    hh = db.query(HouseholdORM).filter_by(id=req.household_id).first()
    if not hh:
        raise HTTPException(status_code=404, detail="Household not found.")
    if not db.query(ClientProfileORM).filter_by(id=req.client_id).first():
        raise HTTPException(status_code=404, detail="Client profile not found.")
    is_member = (
        hh.primary_client_id == req.client_id
        or db.query(HouseholdMemberORM).filter_by(household_id=hh.id, client_id=req.client_id).first() is not None
    )
    if not is_member:
        raise HTTPException(status_code=400, detail="client_id does not belong to the specified household.")
    sub = AdvisorySubscriptionORM(
        id=f"sub-{uuid.uuid4().hex[:12]}",
        household_id=req.household_id,
        client_id=req.client_id,
        plan_name=req.plan_name,
        fee_mode=fee_mode,
        annual_fee_inr=req.annual_fee_inr,
        aua_bps=req.aua_bps,
        aua_snapshot_inr=req.aua_snapshot_inr,
        billing_period_start=req.billing_period_start,
        billing_period_end=req.billing_period_end,
        cefcom_mandate_ref=req.cefcom_mandate_ref,
        status="ACTIVE",
        created_at=_utcnow(),
    )
    db.add(sub)
    db.commit()
    return {"subscription_id": sub.id, "status": sub.status}


@router.post("/ops/invoices")
def ops_create_fee_invoice(
    req: FeeInvoiceCreateRequest,
    db: Session = Depends(get_db),
    _admin: str = Depends(require_ops_admin),
) -> dict[str, Any]:
    inv = create_fee_invoice(
        db,
        household_id=req.household_id,
        subscription_id=req.subscription_id,
        base_fee_inr=req.base_fee_inr,
        fy_label=req.fy_label,
        cefcom_txn_ref=req.cefcom_txn_ref,
    )
    return {
        "invoice_id": inv.id,
        "invoice_number": inv.invoice_number,
        "fy_label": inv.fy_label,
        "base_fee_inr": inv.base_fee_inr,
        "gst_inr": inv.gst_inr,
        "total_inr": inv.total_inr,
        "status": inv.status,
    }


@router.get("/ops/restricted-list")
def ops_get_restricted_list(
    db: Session = Depends(get_db),
    _admin: str = Depends(require_ops_admin),
) -> dict[str, Any]:
    today = date.today()
    rows = (
        db.query(RestrictedSecurityLogORM)
        .filter(RestrictedSecurityLogORM.restricted_until >= today)
        .order_by(RestrictedSecurityLogORM.restricted_until.asc())
        .all()
    )
    return {
        "as_of_date": today.isoformat(),
        "items": [
            {
                "id": r.id,
                "basket_version_id": r.basket_version_id,
                "symbol": r.symbol,
                "isin": r.isin,
                "action_side": r.action_side,
                "effective_from": r.effective_from.isoformat(),
                "restricted_until": r.restricted_until.isoformat(),
            }
            for r in rows
        ],
    }


@router.put("/ops/disclosures")
def ops_update_regulatory_config(
    req: RegulatoryConfigUpdateRequest,
    db: Session = Depends(get_db),
    _admin: str = Depends(require_ops_admin),
) -> dict[str, Any]:
    cfg = get_or_seed_regulatory_config(db)
    for field_name, val in req.model_dump(exclude_none=True).items():
        setattr(cfg, field_name, val)
    cfg.updated_at = _utcnow()
    db.commit()
    return {"sebi_reg_number": cfg.sebi_reg_number, "entity_name": cfg.entity_name, "updated_at": cfg.updated_at.isoformat()}


@router.post("/ops/complaints")
def ops_log_complaint(
    req: ComplaintCreateRequest,
    db: Session = Depends(get_db),
    _admin: str = Depends(require_ops_admin),
) -> dict[str, Any]:
    now = _utcnow()
    row = ComplaintRecordORM(
        id=f"cmp-{uuid.uuid4().hex[:12]}",
        source=req.source.upper(),
        month_label=req.month_label,
        status=req.status.upper(),
        summary=req.summary,
        received_at=now,
        resolved_at=now if req.status.upper() == "RESOLVED" else None,
    )
    db.add(row)
    db.commit()
    return {"id": row.id, "status": row.status}


class OpsUnlockStepRequest(BaseModel):
    step: Literal["KRA", "ESIGN", "IPS"]
    provider_or_agency: str = "CVL_KRA"
    reference_id: str = Field(..., min_length=3)
    agreement_sha256: str | None = None
    recipient_email: str | None = None


class IpsRequestSelf(BaseModel):
    recipient_email: str | None = None


@router.post("/ips/request")
def post_request_ips_email(
    req: IpsRequestSelf,
    db: Session = Depends(get_db),
    user: AuthenticatedClient = Depends(require_client_user),
) -> dict[str, Any]:
    """Server-side IPS PDF generation & AWS SES email delivery (safe in WEBHOOK_ONLY mode)."""
    from src.three_baskets.compliance.ips_mailer import deliver_ips_pdf_via_ses

    profile = _resolve_client_profile(db, user)
    recipient = (req.recipient_email or user.email or "").strip()
    if not recipient or "@" not in recipient:
        raise HTTPException(status_code=400, detail="Valid recipient_email is required for IPS delivery.")
    gate, pdf_sha256, ses_msg_id = deliver_ips_pdf_via_ses(db, profile, recipient)
    return {
        "client_id": gate.client_id,
        "onboarding_status": gate.onboarding_status,
        "ips_pdf_sha256": pdf_sha256,
        "ses_message_id": ses_msg_id,
        "ips_emailed_at": gate.ips_emailed_at.isoformat() if gate.ips_emailed_at else None,
    }


@router.post("/ops/clients/{client_id}/unlock-step")
def ops_unlock_client_onboarding_step(
    client_id: str,
    req: OpsUnlockStepRequest,
    db: Session = Depends(get_db),
    _admin: str = Depends(require_ops_admin),
) -> dict[str, Any]:
    """Principal Officer / Compliance Ops manual verification unlock for KRA, eSign, or IPS."""
    import hashlib as _hashlib
    from src.three_baskets.compliance.ips_mailer import deliver_ips_pdf_via_ses

    profile = db.query(ClientProfileORM).filter_by(id=client_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Client profile not found.")

    if req.step == "KRA":
        gate = verify_kra_kyc(db, profile.id, req.provider_or_agency, req.reference_id)
        profile.kyc_verified = True
        db.commit()
    elif req.step == "ESIGN":
        digest = req.agreement_sha256 or _hashlib.sha256(
            f"{profile.id}:{req.reference_id}".encode("utf-8")
        ).hexdigest()
        gate = complete_esign_agreement(db, profile.id, req.provider_or_agency, req.reference_id, digest)
        now = _utcnow()
        profile.agreement_signed_at = now
        profile.mitc_accepted_at = now
        db.commit()
    else:
        if not req.recipient_email or "@" not in req.recipient_email:
            raise HTTPException(status_code=400, detail="recipient_email is required for IPS step.")
        gate, _, _ = deliver_ips_pdf_via_ses(db, profile, req.recipient_email.strip())

    return {
        "client_id": gate.client_id,
        "onboarding_status": gate.onboarding_status,
        "kra_status": gate.kra_status,
        "esign_status": gate.esign_status,
        "ips_emailed_at": gate.ips_emailed_at.isoformat() if gate.ips_emailed_at else None,
    }


@router.get("/ops/audit-pack")
def ops_download_audit_pack(
    fy_label: str | None = None,
    db: Session = Depends(get_db),
    _admin: str = Depends(require_ops_admin),
) -> Response:
    safe_fy = re.sub(r"[^A-Za-z0-9_-]", "", fy_label or "current") or "current"
    zip_bytes = build_fy_audit_pack_zip(db, fy_label=fy_label)
    filename = f"sikka_sebi_audit_pack_{safe_fy}.zip"
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
