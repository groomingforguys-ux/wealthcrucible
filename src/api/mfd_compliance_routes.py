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
from src.db.models import (
    CRMLead,
    MfdConsentAudit,
    MfdDeletionRequest,
    MfdPushToken,
    MfdUserProfile,
)
from src.db.session import session_scope

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/mfd", tags=["mfd-compliance"])

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONSENT_AUDIT_JSONL_PATH = PROJECT_ROOT / "data" / "mfd_compliance" / "consent_audit.jsonl"
DELETION_REQUEST_JSONL_PATH = PROJECT_ROOT / "data" / "mfd_compliance" / "deletion_requests.jsonl"
PUSH_TOKENS_JSONL_PATH = PROJECT_ROOT / "data" / "mfd_compliance" / "push_tokens.jsonl"
USER_PROFILES_JSONL_PATH = PROJECT_ROOT / "data" / "mfd_compliance" / "user_profiles.jsonl"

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


class MfdPushTokenRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    expo_push_token: str = Field(min_length=5, max_length=255)
    platform: str = Field(min_length=2, max_length=32)


class MfdUserProfileRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    name: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=40)
    basket_id: str = Field(min_length=2, max_length=64)
    risk_score: int = Field(ge=0, le=100)
    horizon_label: str | None = Field(default=None, max_length=64)
    sip_inr: int | None = Field(default=None, ge=0)
    lumpsum_inr: int | None = Field(default=None, ge=0)
    goals: list[str] | None = None


@router.post("/push-token")
def save_mfd_push_token(payload: MfdPushTokenRequest) -> dict[str, Any]:
    """Upsert an Expo push token for Sikka Mutual Funds drift alerts."""
    try:
        email = normalize_crm_email(payload.email)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not email:
        raise HTTPException(status_code=422, detail="A valid email address is required.")

    token = payload.expo_push_token.strip()
    platform = payload.platform.strip().lower()[:32]
    now = _utcnow_naive()

    try:
        with session_scope() as session:
            existing = (
                session.query(MfdPushToken)
                .filter(MfdPushToken.expo_push_token == token)
                .first()
            )
            if existing:
                existing.email = email
                existing.platform = platform
                existing.updated_at = now
            else:
                session.add(
                    MfdPushToken(
                        email=email,
                        expo_push_token=token,
                        platform=platform,
                        created_at=now,
                        updated_at=now,
                    )
                )
        return {"status": "saved", "platform": platform}
    except Exception as exc:
        logger.warning("[MFD-COMPLIANCE] Postgres unavailable for push-token, falling back to JSONL: %s", exc)
        _append_jsonl(
            PUSH_TOKENS_JSONL_PATH,
            {
                "email": email,
                "expo_push_token": token,
                "platform": platform,
                "updated_at": now.isoformat(),
            },
        )
        return {"status": "saved", "platform": platform}


@router.post("/profile")
def save_mfd_user_profile(payload: MfdUserProfileRequest) -> dict[str, Any]:
    """Upsert a user's suitability & matched-basket profile by normalized email."""
    try:
        email = normalize_crm_email(payload.email)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not email:
        raise HTTPException(status_code=422, detail="A valid email address is required.")

    clean_name = payload.name.strip() if payload.name else None
    clean_phone = payload.phone.strip() if payload.phone else None
    clean_basket = payload.basket_id.strip().lower()
    clean_horizon = payload.horizon_label.strip() if payload.horizon_label else None
    now = _utcnow_naive()

    try:
        with session_scope() as session:
            existing = (
                session.query(MfdUserProfile)
                .filter(func.lower(MfdUserProfile.email) == email)
                .first()
            )
            if existing:
                if clean_name is not None:
                    existing.name = clean_name
                if clean_phone is not None:
                    existing.phone = clean_phone
                existing.basket_id = clean_basket
                existing.risk_score = payload.risk_score
                if clean_horizon is not None:
                    existing.horizon_label = clean_horizon
                if payload.sip_inr is not None:
                    existing.sip_inr = payload.sip_inr
                if payload.lumpsum_inr is not None:
                    existing.lumpsum_inr = payload.lumpsum_inr
                if payload.goals is not None:
                    existing.goals_json = payload.goals
                existing.updated_at = now
            else:
                session.add(
                    MfdUserProfile(
                        email=email,
                        name=clean_name,
                        phone=clean_phone,
                        basket_id=clean_basket,
                        risk_score=payload.risk_score,
                        horizon_label=clean_horizon,
                        sip_inr=payload.sip_inr,
                        lumpsum_inr=payload.lumpsum_inr,
                        goals_json=payload.goals,
                        updated_at=now,
                    )
                )
        return {"status": "saved", "email": email, "basket_id": clean_basket}
    except Exception as exc:
        logger.warning("[MFD-COMPLIANCE] Postgres unavailable for profile save, falling back to JSONL: %s", exc)
        _append_jsonl(
            USER_PROFILES_JSONL_PATH,
            {
                "email": email,
                "name": clean_name,
                "phone": clean_phone,
                "basket_id": clean_basket,
                "risk_score": payload.risk_score,
                "horizon_label": clean_horizon,
                "sip_inr": payload.sip_inr,
                "lumpsum_inr": payload.lumpsum_inr,
                "goals": payload.goals,
                "updated_at": now.isoformat(),
            },
        )
        return {"status": "saved", "email": email, "basket_id": clean_basket}


@router.get("/profile")
def get_mfd_user_profile(email: str) -> dict[str, Any]:
    """Return the stored MfdUserProfile row for cross-device login sync."""
    try:
        clean_email = normalize_crm_email(email)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not clean_email:
        raise HTTPException(status_code=422, detail="A valid email address is required.")

    try:
        with session_scope() as session:
            row = (
                session.query(MfdUserProfile)
                .filter(func.lower(MfdUserProfile.email) == clean_email)
                .first()
            )
            if not row:
                return {"found": False}
            return {
                "found": True,
                "profile": {
                    "email": row.email,
                    "name": row.name,
                    "phone": row.phone,
                    "basket_id": row.basket_id,
                    "risk_score": row.risk_score,
                    "horizon_label": row.horizon_label,
                    "sip_inr": row.sip_inr,
                    "lumpsum_inr": row.lumpsum_inr,
                    "goals": row.goals_json or [],
                    "updated_at": row.updated_at.isoformat() if row.updated_at else None,
                },
            }
    except Exception as exc:
        logger.warning("[MFD-COMPLIANCE] Postgres unavailable for profile read, checking JSONL: %s", exc)
        latest: dict[str, Any] | None = None
        for row in _read_jsonl(USER_PROFILES_JSONL_PATH):
            if str(row.get("email") or "").lower() == clean_email:
                latest = row
        if not latest:
            return {"found": False}
        return {"found": True, "profile": latest}
