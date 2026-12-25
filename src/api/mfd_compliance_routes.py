"""DPDP Act 2023 Consent Audit Trail & Account Erasure Endpoints for Sikka Mutual Funds."""

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func

from src.api.crm_validation import normalize_crm_email
from src.db.models import CRMLead, MfdConsentAudit, MfdDeletionRequest
from src.db.session import session_scope

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/mfd", tags=["mfd-compliance"])

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONSENT_AUDIT_JSONL_PATH = PROJECT_ROOT / "data" / "mfd_compliance" / "consent_audit.jsonl"
DELETION_REQUEST_JSONL_PATH = PROJECT_ROOT / "data" / "mfd_compliance" / "deletion_requests.jsonl"

AMFI_RETENTION_DAYS = 8 * 365
DPDP_ERASURE_SLA_DAYS = 7


class MfdConsentAuditRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    name: str | None = Field(default=None, max_length=200)
    consent_type: str = Field(min_length=2, max_length=64)
    policy_version: str = Field(min_length=1, max_length=32)
    granted: bool
    basket_id: str | None = Field(default=None, max_length=64)
    risk_score: int | None = Field(default=None, ge=0, le=100)
    suitability_answers: dict[str, Any] | None = None
    idempotency_key: str | None = Field(default=None, max_length=128)


class MfdDeleteAccountRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    reason: str | None = Field(default=None, max_length=1000)


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def _derive_consent_idempotency_key(
    email: str,
    consent_type: str,
    policy_version: str,
    granted: bool,
    basket_id: str | None,
    risk_score: int | None,
    explicit_key: str | None,
    now: datetime,
) -> str:
    if explicit_key and explicit_key.strip():
        return explicit_key.strip()[:128]
    # Bucket to the same UTC minute so duplicate client retries are idempotent
    # while distinct grant/withdraw transitions remain separate immutable rows.
    bucket = now.strftime("%Y-%m-%dT%H:%M")
    raw = f"{email}|{consent_type}|{policy_version}|{int(granted)}|{basket_id or ''}|{risk_score if risk_score is not None else ''}|{bucket}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:48]


@router.post("/consent-audit")
def record_mfd_consent_audit(payload: MfdConsentAuditRequest) -> dict[str, Any]:
    """Store an immutable, timestamped consent audit row for AMFI 8-year & DPDP proof."""
    try:
        email = normalize_crm_email(payload.email)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not email:
        raise HTTPException(status_code=422, detail="A valid email address is required.")

    now = _utcnow_naive()
    retention_until = now + timedelta(days=AMFI_RETENTION_DAYS)
    audit_id = f"CONS-{uuid.uuid4().hex[:12].upper()}"
    idem_key = _derive_consent_idempotency_key(
        email=email,
        consent_type=payload.consent_type.strip(),
        policy_version=payload.policy_version.strip(),
        granted=payload.granted,
        basket_id=payload.basket_id.strip() if payload.basket_id else None,
        risk_score=payload.risk_score,
        explicit_key=payload.idempotency_key,
        now=now,
    )
    clean_name = payload.name.strip() if payload.name else None

    try:
        with session_scope() as session:
            existing = (
                session.query(MfdConsentAudit)
                .filter(MfdConsentAudit.idempotency_key == idem_key)
                .first()
            )
            if existing:
                return {
                    "status": "duplicate",
                    "audit_id": existing.audit_id,
                    "policy_version": existing.policy_version,
                    "retention_until": existing.retention_until.isoformat(),
                    "storage": "postgres",
                }

            row = MfdConsentAudit(
                audit_id=audit_id,
                idempotency_key=idem_key,
                email=email,
                name=clean_name,
                consent_type=payload.consent_type.strip(),
                policy_version=payload.policy_version.strip(),
                granted=payload.granted,
                basket_id=payload.basket_id.strip() if payload.basket_id else None,
                risk_score=payload.risk_score,
                suitability_answers=payload.suitability_answers,
                created_at=now,
                retention_until=retention_until,
            )
            session.add(row)

        return {
            "status": "recorded",
            "audit_id": audit_id,
            "policy_version": payload.policy_version.strip(),
            "retention_until": retention_until.isoformat(),
            "storage": "postgres",
        }
    except Exception as exc:
        logger.warning("[MFD-COMPLIANCE] Postgres unavailable for consent audit, falling back to JSONL: %s", exc)
        for existing_row in _read_jsonl(CONSENT_AUDIT_JSONL_PATH):
            if existing_row.get("idempotency_key") == idem_key:
                return {
                    "status": "duplicate",
                    "audit_id": existing_row["audit_id"],
                    "policy_version": existing_row["policy_version"],
                    "retention_until": existing_row["retention_until"],
                    "storage": "jsonl",
                }
        _append_jsonl(
            CONSENT_AUDIT_JSONL_PATH,
            {
                "audit_id": audit_id,
                "idempotency_key": idem_key,
                "email": email,
                "name": clean_name,
                "consent_type": payload.consent_type.strip(),
                "policy_version": payload.policy_version.strip(),
                "granted": payload.granted,
                "basket_id": payload.basket_id.strip() if payload.basket_id else None,
                "risk_score": payload.risk_score,
                "suitability_answers": payload.suitability_answers,
                "created_at": now.isoformat(),
                "retention_until": retention_until.isoformat(),
            },
        )
        return {
            "status": "recorded",
            "audit_id": audit_id,
            "policy_version": payload.policy_version.strip(),
            "retention_until": retention_until.isoformat(),
            "storage": "jsonl",
        }


@router.post("/delete-account")
def request_mfd_account_deletion(payload: MfdDeleteAccountRequest) -> dict[str, Any]:
    """
    Idempotent DPDP Act 2023 erasure request endpoint.
    Purges/anonymizes non-statutory CRM lead fields and schedules full deletion
    within 7 days while preserving statutory AMFI/KYC audit records.
    """
    try:
        email = normalize_crm_email(payload.email)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not email:
        raise HTTPException(status_code=422, detail="A valid email address is required.")

    now = _utcnow_naive()
    scheduled_at = now + timedelta(days=DPDP_ERASURE_SLA_DAYS)
    request_id = f"DEL-{uuid.uuid4().hex[:12].upper()}"
    clean_reason = payload.reason.strip() if payload.reason else None

    try:
        with session_scope() as session:
            existing = (
                session.query(MfdDeletionRequest)
                .filter(
                    func.lower(MfdDeletionRequest.email) == email,
                    MfdDeletionRequest.status == "scheduled",
                )
                .order_by(MfdDeletionRequest.requested_at.desc())
                .first()
            )
            if existing:
                return {
                    "status": "scheduled",
                    "request_id": existing.request_id,
                    "scheduled_completion_at": existing.scheduled_completion_at.isoformat(),
                    "statutory_records_preserved": True,
                    "storage": "postgres",
                }

            # Purge non-statutory lead/profile PII while preserving statutory audit rows
            leads = session.query(CRMLead).filter(func.lower(CRMLead.email) == email).all()
            for lead in leads:
                lead.full_name = "Deleted User"
                lead.phone = None
                lead.city = None
                lead.notes = f"DPDP erasure scheduled ({request_id}) — non-statutory lead data purged"
                lead.call_logs = []
                lead.contact_consent = False
                lead.pipeline_stage = "ERASURE_SCHEDULED"
                lead.updated_at = now

            req = MfdDeletionRequest(
                request_id=request_id,
                email=email,
                reason=clean_reason,
                status="scheduled",
                requested_at=now,
                scheduled_completion_at=scheduled_at,
                statutory_records_preserved=True,
            )
            session.add(req)

        return {
            "status": "scheduled",
            "request_id": request_id,
            "scheduled_completion_at": scheduled_at.isoformat(),
            "statutory_records_preserved": True,
            "storage": "postgres",
        }
    except Exception as exc:
        logger.warning("[MFD-COMPLIANCE] Postgres unavailable for delete-account, falling back to JSONL: %s", exc)
        for existing_row in _read_jsonl(DELETION_REQUEST_JSONL_PATH):
            if str(existing_row.get("email") or "").lower() == email and existing_row.get("status") == "scheduled":
                return {
                    "status": "scheduled",
                    "request_id": existing_row["request_id"],
                    "scheduled_completion_at": existing_row["scheduled_completion_at"],
                    "statutory_records_preserved": True,
                    "storage": "jsonl",
                }
        _append_jsonl(
            DELETION_REQUEST_JSONL_PATH,
            {
                "request_id": request_id,
                "email": email,
                "reason": clean_reason,
                "status": "scheduled",
                "requested_at": now.isoformat(),
                "scheduled_completion_at": scheduled_at.isoformat(),
                "statutory_records_preserved": True,
            },
        )
        return {
            "status": "scheduled",
            "request_id": request_id,
            "scheduled_completion_at": scheduled_at.isoformat(),
            "statutory_records_preserved": True,
            "storage": "jsonl",
        }
