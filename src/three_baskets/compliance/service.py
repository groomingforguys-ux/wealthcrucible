"""Core SEBI IA 2026 compliance services: Pre-Advice Gate, Family Fee Cap, WORM Ledger, 15d Restrictions, and Auditor ZIP Export."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import uuid
import zipfile
from datetime import UTC, date, datetime, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.three_baskets.compliance.db_models import (
    AdvisoryAuditLedgerORM,
    AdvisorySubscriptionORM,
    ClientOnboardingGateORM,
    ComplaintRecordORM,
    FeeInvoiceORM,
    HouseholdMemberORM,
    HouseholdORM,
    RegulatoryConfigORM,
    RestrictedSecurityLogORM,
)
from src.three_baskets.personalization.db_models import ClientProfileORM

SEBI_MAX_FAMILY_FIXED_FEE_INR = 151_000.0
SEBI_MAX_AUA_PCT = 0.025
GST_RATE = 0.18
GENESIS_HASH = "0" * 64


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def current_fy_label(today: date | None = None) -> str:
    d = today or date.today()
    start_year = d.year if d.month >= 4 else d.year - 1
    end_short = str((start_year + 1) % 100).zfill(2)
    return f"FY{start_year}-{end_short}"


def _sha256_json(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _safe_csv_cell(val: Any) -> Any:
    if isinstance(val, str) and val and val[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + val
    return val


def _upload_to_s3_worm(
    object_key: str,
    body_bytes: bytes,
    s3_client: Any | None = None,
) -> tuple[str | None, str | None]:
    bucket = (
        os.getenv("SIKKA_AUDIT_S3_BUCKET")
        or os.getenv("S3_COMPLIANCE_BUCKET")
        or ""
    ).strip()
    if not bucket:
        return None, None
    strict = os.getenv("SIKKA_AUDIT_S3_STRICT", "false").lower() in {"1", "true", "yes"}
    try:
        if s3_client is None:
            import boto3

            s3_client = boto3.client("s3", region_name=os.getenv("AWS_REGION", "ap-south-1"))
        retain_until = datetime.now(UTC) + timedelta(days=365 * 5 + 2)
        mode = os.getenv("SIKKA_AUDIT_S3_LOCK_MODE", "GOVERNANCE")
        resp = s3_client.put_object(
            Bucket=bucket,
            Key=object_key,
            Body=body_bytes,
            ContentType="application/json",
            ObjectLockMode=mode,
            ObjectLockRetainUntilDate=retain_until,
        )
        return object_key, resp.get("VersionId")
    except Exception as exc:
        if strict:
            raise HTTPException(status_code=503, detail=f"Audit S3 WORM upload failed: {exc}") from exc
        return None, None


def append_audit_ledger(
    db: Session,
    event_type: str,
    metadata: dict[str, Any],
    client_id: str | None = None,
    household_id: str | None = None,
    s3_client: Any | None = None,
) -> AdvisoryAuditLedgerORM:
    """Append an immutable SHA-256 hash-chained entry to advisory_audit_ledger (and S3 Object Lock if configured)."""
    if db.bind and db.bind.dialect.name == "postgresql":
        from sqlalchemy import text as _text

        db.execute(_text("SELECT pg_advisory_xact_lock(918273645)"))

    last = (
        db.query(AdvisoryAuditLedgerORM)
        .order_by(AdvisoryAuditLedgerORM.sequence_no.desc())
        .with_for_update()
        .first()
    )
    seq = (last.sequence_no + 1) if last else 1
    prev_hash = last.payload_sha256 if last else GENESIS_HASH

    payload_hash = _sha256_json(
        {
            "seq": seq,
            "event_type": event_type,
            "client_id": client_id,
            "household_id": household_id,
            "prev_entry_sha256": prev_hash,
            "metadata": metadata,
        }
    )
    entry_id = f"aud-{uuid.uuid4().hex[:16]}"
    s3_key = f"audit-ledger/{current_fy_label()}/{seq:08d}_{entry_id}.json"
    created_at = _utcnow()

    # Upload to S3 WORM *before* inserting into advisory_audit_ledger so the DB row
    # is written in a single INSERT and never triggers the Postgres BEFORE UPDATE WORM guard.
    obj_key, ver_id = _upload_to_s3_worm(
        s3_key,
        json.dumps(
            {
                "id": entry_id,
                "sequence_no": seq,
                "event_type": event_type,
                "client_id": client_id,
                "household_id": household_id,
                "payload_sha256": payload_hash,
                "prev_entry_sha256": prev_hash,
                "metadata": metadata,
                "created_at": created_at.isoformat(),
            },
            sort_keys=True,
            default=str,
        ).encode("utf-8"),
        s3_client=s3_client,
    )

    row = AdvisoryAuditLedgerORM(
        id=entry_id,
        sequence_no=seq,
        client_id=client_id,
        household_id=household_id,
        event_type=event_type,
        payload_sha256=payload_hash,
        prev_entry_sha256=prev_hash,
        s3_object_key=obj_key,
        s3_version_id=ver_id,
        metadata_json=metadata,
        created_at=created_at,
    )
    db.add(row)
    db.flush()
    return row


def _compute_onboarding_status(gate: ClientOnboardingGateORM) -> str:
    if gate.kra_status != "VERIFIED":
        return "PENDING_KYC"
    if gate.esign_status != "SIGNED":
        return "PENDING_ESIGN"
    if gate.ips_emailed_at is None:
        return "PENDING_IPS"
    return "READY_FOR_ADVICE"


def get_or_init_onboarding_gate(db: Session, client_id: str) -> ClientOnboardingGateORM:
    gate = db.query(ClientOnboardingGateORM).filter_by(client_id=client_id).first()
    if not gate:
        gate = ClientOnboardingGateORM(
            client_id=client_id,
            kra_status="PENDING",
            esign_status="PENDING",
            onboarding_status="PENDING_KYC",
            updated_at=_utcnow(),
        )
        db.add(gate)
        db.flush()
    return gate


def assert_pre_advice_gate(db: Session, client_id: str) -> ClientOnboardingGateORM:
    """Enforce SEBI IA Pre-Advice Hard Gate: KRA KYC + Aadhaar eSign + IPS delivery."""
    gate = get_or_init_onboarding_gate(db, client_id)
    missing: list[str] = []
    if gate.kra_status != "VERIFIED":
        missing.append("KRA KYC verification")
    if gate.esign_status != "SIGNED":
        missing.append("Aadhaar eSign of Client Agreement & MITC")
    if gate.ips_emailed_at is None:
        missing.append("Risk Profile & IPS delivery receipt")

    if missing:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "SEBI_PRE_ADVICE_GATE_BLOCKED",
                "onboarding_status": gate.onboarding_status,
                "missing_steps": missing,
                "message": f"SEBI Pre-Advice Gate blocked. Complete: {', '.join(missing)}.",
            },
        )
    return gate


def verify_kra_kyc(
    db: Session,
    client_id: str,
    kra_agency: str,
    kra_ref: str,
) -> ClientOnboardingGateORM:
    gate = get_or_init_onboarding_gate(db, client_id)
    now = _utcnow()
    gate.kra_status = "VERIFIED"
    gate.kra_agency = kra_agency.upper()
    gate.kra_ref = kra_ref
    gate.kra_verified_at = now
    gate.onboarding_status = _compute_onboarding_status(gate)
    gate.updated_at = now
    append_audit_ledger(
        db,
        event_type="KRA_VERIFIED",
        client_id=client_id,
        metadata={"kra_agency": gate.kra_agency, "kra_ref": kra_ref},
    )
    db.commit()
    db.refresh(gate)
    return gate


def complete_esign_agreement(
    db: Session,
    client_id: str,
    esign_provider: str,
    esign_doc_id: str,
    agreement_sha256: str,
) -> ClientOnboardingGateORM:
    gate = get_or_init_onboarding_gate(db, client_id)
    now = _utcnow()
    gate.esign_status = "SIGNED"
    gate.esign_provider = esign_provider.upper()
    gate.esign_doc_id = esign_doc_id
    gate.esign_sha256 = agreement_sha256
    gate.esign_signed_at = now
    gate.onboarding_status = _compute_onboarding_status(gate)
    gate.updated_at = now
    append_audit_ledger(
        db,
        event_type="ESIGN_AGREEMENT",
        client_id=client_id,
        metadata={
            "provider": gate.esign_provider,
            "doc_id": esign_doc_id,
            "agreement_sha256": agreement_sha256,
        },
    )
    db.commit()
    db.refresh(gate)
    return gate


def record_ips_delivery(
    db: Session,
    client_id: str,
    ips_pdf_sha256: str,
    recipient_email: str,
) -> ClientOnboardingGateORM:
    gate = get_or_init_onboarding_gate(db, client_id)
    now = _utcnow()
    gate.ips_pdf_sha256 = ips_pdf_sha256
    gate.ips_emailed_at = now
    gate.onboarding_status = _compute_onboarding_status(gate)
    gate.updated_at = now
    append_audit_ledger(
        db,
        event_type="IPS_DELIVERED",
        client_id=client_id,
        metadata={
            "ips_pdf_sha256": ips_pdf_sha256,
            "recipient_email": recipient_email,
            "delivered_at": now.isoformat(),
        },
    )
    db.commit()
    db.refresh(gate)
    return gate


def create_household_with_members(
    db: Session,
    primary_client_id: str,
    household_name: str,
    members: list[dict[str, Any]],
) -> HouseholdORM:
    hh = HouseholdORM(
        id=f"hh-{uuid.uuid4().hex[:12]}",
        primary_client_id=primary_client_id,
        household_name=household_name,
        created_at=_utcnow(),
    )
    db.add(hh)
    db.flush()

    for m in members:
        pan_raw = str(m.get("pan_hash") or m.get("pan") or "").strip()
        is_sha256 = len(pan_raw) == 64 and all(ch in "0123456789abcdefABCDEF" for ch in pan_raw)
        pan_hash = pan_raw.lower() if is_sha256 else hashlib.sha256(pan_raw.upper().encode("utf-8")).hexdigest()
        row = HouseholdMemberORM(
            id=f"hhm-{uuid.uuid4().hex[:12]}",
            household_id=hh.id,
            client_id=m.get("client_id"),
            pan_hash=pan_hash,
            relationship_type=str(m.get("relationship_type") or "SELF").upper(),
            full_name=str(m.get("full_name") or "Member"),
            created_at=_utcnow(),
        )
        db.add(row)
    db.commit()
    db.refresh(hh)
    return hh


def create_fee_invoice(
    db: Session,
    household_id: str,
    subscription_id: str,
    base_fee_inr: float,
    fy_label: str | None = None,
    cefcom_txn_ref: str | None = None,
) -> FeeInvoiceORM:
    """Create a GST-compliant fee invoice while strictly enforcing SEBI ₹1,51,000/yr family cap."""
    hh = db.query(HouseholdORM).filter_by(id=household_id).with_for_update().first()
    if not hh:
        raise HTTPException(status_code=404, detail="Household not found.")

    sub = db.query(AdvisorySubscriptionORM).filter_by(id=subscription_id, household_id=household_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Advisory subscription not found for household.")

    if sub.fee_mode not in {"FIXED", "AUA_PCT"}:
        raise HTTPException(status_code=400, detail=f"Invalid fee_mode '{sub.fee_mode}'.")

    period_days = (sub.billing_period_end - sub.billing_period_start).days
    if period_days <= 0 or period_days > 366:
        raise HTTPException(
            status_code=400,
            detail="SEBI Fee Rule violation: billing period must be 1 to 366 days.",
        )

    if base_fee_inr <= 0:
        raise HTTPException(status_code=400, detail="base_fee_inr must be positive.")

    import re as _re

    fy = (fy_label or current_fy_label()).strip()
    if not _re.match(r"^FY\d{4}-\d{2}$", fy):
        raise HTTPException(status_code=400, detail="Invalid fy_label format; expected FY2026-27.")
    existing_fy_total = (
        db.query(func.coalesce(func.sum(FeeInvoiceORM.base_fee_inr), 0.0))
        .filter(
            FeeInvoiceORM.household_id == household_id,
            FeeInvoiceORM.fy_label == fy,
            FeeInvoiceORM.status != "VOID",
        )
        .scalar()
        or 0.0
    )

    projected = float(existing_fy_total) + float(base_fee_inr)
    if sub.fee_mode == "FIXED" and projected > SEBI_MAX_FAMILY_FIXED_FEE_INR:
        raise HTTPException(
            status_code=400,
            detail=(
                f"SEBI Family Fee Cap exceeded for {fy}: projected ₹{projected:,.2f} "
                f"exceeds ₹{SEBI_MAX_FAMILY_FIXED_FEE_INR:,.2f}/yr fixed-fee ceiling."
            ),
        )
    if sub.fee_mode == "AUA_PCT":
        max_aua_fee = float(sub.aua_snapshot_inr or 0.0) * SEBI_MAX_AUA_PCT
        if projected > max_aua_fee:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"SEBI AUA Fee Cap exceeded for {fy}: projected ₹{projected:,.2f} "
                    f"exceeds 2.5% of AUA (₹{max_aua_fee:,.2f})."
                ),
            )

    gst = round(base_fee_inr * GST_RATE, 2)
    total = round(base_fee_inr + gst, 2)
    inv_num = f"SIKKA-{fy}-{uuid.uuid4().hex[:6].upper()}"
    inv = FeeInvoiceORM(
        id=f"inv-{uuid.uuid4().hex[:12]}",
        subscription_id=subscription_id,
        household_id=household_id,
        invoice_number=inv_num,
        fy_label=fy,
        base_fee_inr=round(base_fee_inr, 2),
        gst_inr=gst,
        total_inr=total,
        cefcom_txn_ref=cefcom_txn_ref,
        status="PAID" if cefcom_txn_ref else "ISSUED",
        issued_at=_utcnow(),
        paid_at=_utcnow() if cefcom_txn_ref else None,
    )
    db.add(inv)
    append_audit_ledger(
        db,
        event_type="FEE_INVOICE",
        client_id=sub.client_id,
        household_id=household_id,
        metadata={
            "invoice_number": inv_num,
            "fy_label": fy,
            "base_fee_inr": inv.base_fee_inr,
            "gst_inr": gst,
            "total_inr": total,
            "cefcom_txn_ref": cefcom_txn_ref,
        },
    )
    db.commit()
    db.refresh(inv)
    return inv


def record_model_change_restrictions(
    db: Session,
    basket_version_id: str,
    changes: list[dict[str, str]],
    effective_from: date | None = None,
) -> list[RestrictedSecurityLogORM]:
    """Populate 15-day employee/proprietary trading blackout entries on basket publish."""
    start = effective_from or date.today()
    until = start + timedelta(days=15)
    rows: list[RestrictedSecurityLogORM] = []
    for ch in changes:
        row = RestrictedSecurityLogORM(
            id=f"rst-{uuid.uuid4().hex[:12]}",
            basket_version_id=basket_version_id,
            instrument_id=ch["instrument_id"],
            symbol=ch["symbol"],
            isin=ch["isin"],
            action_side=ch["action_side"].upper(),
            effective_from=start,
            restricted_until=until,
            employee_disclosure_notes="Auto-locked 15-day SEBI IA proprietary blackout window",
            created_at=_utcnow(),
        )
        db.add(row)
        rows.append(row)
    db.commit()
    return rows


def get_or_seed_regulatory_config(db: Session) -> RegulatoryConfigORM:
    cfg = db.query(RegulatoryConfigORM).filter_by(id="default").first()
    if not cfg:
        cfg = RegulatoryConfigORM(
            id="default",
            entity_name="Sikka Wealth Advisory",
            sebi_reg_number="PENDING_INA_REGISTRATION",
            basl_membership_id="PENDING_BASL_ID",
            principal_officer_name="Principal Officer (Pending Appointment)",
            principal_officer_email="compliance@sikkawealth.com",
            grievance_officer_name="Grievance Officer",
            grievance_officer_email="grievance@sikkawealth.com",
            scores_url="https://scores.sebi.gov.in/",
            smart_odr_url="https://smartodr.in/",
            investor_charter_md=(
                "### Investor Charter (SEBI Investment Advisers)\n"
                "- Fiduciary advice aligned to documented risk profile & IPS.\n"
                "- Direct-plan execution with zero hidden distributor commissions on advisory mandates.\n"
                "- Grievances resolved within 21 calendar days; escalate via SCORES 2.0 or SMART ODR."
            ),
            last_audit_status="Pre-registration readiness (Annual IA Audit enabled)",
            updated_at=_utcnow(),
        )
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


def build_fy_audit_pack_zip(db: Session, fy_label: str | None = None) -> bytes:
    """Export 1-click CA/CS/CMA Annual Compliance Audit Pack ZIP."""
    fy = fy_label or current_fy_label()
    buf = io.BytesIO()

    def _csv_bytes(headers: list[str], rows: list[list[Any]]) -> bytes:
        sio = io.StringIO()
        writer = csv.writer(sio)
        writer.writerow(headers)
        writer.writerows([[_safe_csv_cell(c) for c in row] for row in rows])
        return sio.getvalue().encode("utf-8")

    clients = db.query(ClientProfileORM).all()
    gates = db.query(ClientOnboardingGateORM).all()
    ledger = db.query(AdvisoryAuditLedgerORM).order_by(AdvisoryAuditLedgerORM.sequence_no.asc()).all()
    invoices = db.query(FeeInvoiceORM).filter(FeeInvoiceORM.fy_label == fy).all()
    restricted = db.query(RestrictedSecurityLogORM).all()
    complaints = db.query(ComplaintRecordORM).all()

    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "01_client_master.csv",
            _csv_bytes(
                ["id", "external_user_id", "full_name", "regulatory_mode", "kyc_verified", "created_at"],
                [[c.id, c.external_user_id, c.full_name, c.regulatory_mode, c.kyc_verified, c.created_at] for c in clients],
            ),
        )
        zf.writestr(
            "02_onboarding_kra_esign.csv",
            _csv_bytes(
                ["client_id", "onboarding_status", "kra_status", "kra_agency", "kra_ref", "esign_status", "esign_doc_id", "esign_sha256", "ips_pdf_sha256"],
                [[g.client_id, g.onboarding_status, g.kra_status, g.kra_agency, g.kra_ref, g.esign_status, g.esign_doc_id, g.esign_sha256, g.ips_pdf_sha256] for g in gates],
            ),
        )
        zf.writestr(
            "03_advisory_audit_ledger.json",
            json.dumps(
                [
                    {
                        "sequence_no": row.sequence_no,
                        "id": row.id,
                        "client_id": row.client_id,
                        "household_id": row.household_id,
                        "event_type": row.event_type,
                        "payload_sha256": row.payload_sha256,
                        "prev_entry_sha256": row.prev_entry_sha256,
                        "s3_object_key": row.s3_object_key,
                        "metadata": row.metadata_json,
                        "created_at": row.created_at.isoformat() if row.created_at else None,
                    }
                    for row in ledger
                ],
                indent=2,
            ),
        )
        zf.writestr(
            "04_fee_invoices_gst_cefcom.csv",
            _csv_bytes(
                ["invoice_number", "household_id", "fy_label", "base_fee_inr", "gst_inr", "total_inr", "cefcom_txn_ref", "status"],
                [[i.invoice_number, i.household_id, i.fy_label, i.base_fee_inr, i.gst_inr, i.total_inr, i.cefcom_txn_ref, i.status] for i in invoices],
            ),
        )
        zf.writestr(
            "05_restricted_securities_15d.csv",
            _csv_bytes(
                ["basket_version_id", "symbol", "isin", "action_side", "effective_from", "restricted_until"],
                [[r.basket_version_id, r.symbol, r.isin, r.action_side, r.effective_from, r.restricted_until] for r in restricted],
            ),
        )
        zf.writestr(
            "06_complaints_scores.csv",
            _csv_bytes(
                ["id", "source", "month_label", "status", "summary", "received_at", "resolved_at"],
                [[cp.id, cp.source, cp.month_label, cp.status, cp.summary, cp.received_at, cp.resolved_at] for cp in complaints],
            ),
        )

    return buf.getvalue()
