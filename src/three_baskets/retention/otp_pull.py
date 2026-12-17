"""1-Minute OTP Portfolio Pull adapter (MF Central & Setu Account Aggregator)."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Literal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.three_baskets.personalization.models import ExternalHoldingLot
from src.three_baskets.retention.db_models import OtpPullSessionORM

OtpProvider = Literal["MF_CENTRAL", "SETU_AA"]

_PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
_MOBILE_RE = re.compile(r"^[6-9][0-9]{9}$")
MAX_OTP_ATTEMPTS = 5


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _hash_pii(val: str) -> str:
    secret = (
        os.getenv("SIKKA_PII_HMAC_KEY")
        or os.getenv("SIKKA_WEBHOOK_SECRET")
        or "sikka-dev-pii-hmac-key"
    ).encode("utf-8")
    return hmac.new(secret, val.strip().upper().encode("utf-8"), hashlib.sha256).hexdigest()


def initiate_otp_pull(
    db: Session,
    mobile: str,
    pan: str,
    provider: OtpProvider = "MF_CENTRAL",
) -> OtpPullSessionORM:
    """Create a 10-minute OTP pull session for MF Central or Setu AA."""
    clean_mobile = "".join(ch for ch in mobile if ch.isdigit())
    if len(clean_mobile) == 12 and clean_mobile.startswith("91"):
        clean_mobile = clean_mobile[2:]
    clean_pan = pan.strip().upper()
    if not _MOBILE_RE.match(clean_mobile):
        raise HTTPException(status_code=400, detail="Valid 10-digit Indian mobile number is required.")
    if not _PAN_RE.match(clean_pan):
        raise HTTPException(status_code=400, detail="Valid 10-character PAN (ABCDE1234F) is required.")

    mode = os.getenv("SIKKA_EXECUTION_MODE", "DRY_RUN").upper()
    if mode != "DRY_RUN":
        raise HTTPException(
            status_code=501,
            detail=f"Live {provider} OTP dispatch requires production aggregator webhook/SDK wiring.",
        )

    now = _utcnow()
    session = OtpPullSessionORM(
        id=f"otp-{uuid.uuid4().hex[:14]}",
        provider=provider,
        mobile_hash=_hash_pii(clean_mobile),
        pan_hash=_hash_pii(clean_pan),
        external_req_id=f"{provider.lower()}-{uuid.uuid4().hex[:10]}",
        attempt_count=0,
        status="OTP_SENT",
        created_at=now,
        expires_at=now + timedelta(minutes=10),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def verify_otp_and_fetch_lots(
    db: Session,
    session_id: str,
    otp: str,
) -> tuple[OtpPullSessionORM, list[ExternalHoldingLot]]:
    """Verify OTP with lockout + row-locking and return normalized ExternalHoldingLot records."""
    session = (
        db.query(OtpPullSessionORM)
        .filter_by(id=session_id)
        .with_for_update()
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="OTP session not found.")
    if session.status != "OTP_SENT":
        raise HTTPException(status_code=409, detail=f"OTP session already {session.status}.")
    if _utcnow() > session.expires_at:
        session.status = "EXPIRED"
        db.commit()
        raise HTTPException(status_code=410, detail="OTP session expired. Request a new OTP.")
    if (session.attempt_count or 0) >= MAX_OTP_ATTEMPTS:
        session.status = "LOCKED"
        db.commit()
        raise HTTPException(status_code=429, detail="Maximum OTP attempts exceeded.")

    clean_otp = otp.strip()
    if len(clean_otp) != 6 or not clean_otp.isdigit():
        session.attempt_count = (session.attempt_count or 0) + 1
        db.commit()
        raise HTTPException(status_code=400, detail="OTP must be a 6-digit numeric code.")

    mode = os.getenv("SIKKA_EXECUTION_MODE", "DRY_RUN").upper()
    if mode != "DRY_RUN":
        raise HTTPException(
            status_code=501,
            detail=f"Live {session.provider} OTP verification requires production aggregator credentials.",
        )

    expected_sandbox_otp = os.getenv("SIKKA_SANDBOX_OTP", "123456")
    if not hmac.compare_digest(clean_otp, expected_sandbox_otp):
        session.attempt_count = (session.attempt_count or 0) + 1
        if session.attempt_count >= MAX_OTP_ATTEMPTS:
            session.status = "LOCKED"
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid OTP.")

    session.status = "VERIFIED"
    db.commit()
    db.refresh(session)

    lots = [
        ExternalHoldingLot(
            isin="INF204K01HY8",
            name="Nippon India Multi Cap Fund - Regular Plan Growth",
            asset_class="MF",
            plan_type="REGULAR",
            folio_or_dp="MFC-40918273",
            purchase_date=date.today() - timedelta(days=480),
            units=1420.5,
            cost_basis_per_unit=210.0,
            current_price=285.4,
            current_value=round(1420.5 * 285.4, 2),
            ter_bps=172,
        ),
        ExternalHoldingLot(
            isin="INF179K01BE2",
            name="HDFC Flexi Cap Fund - Regular Plan Growth",
            asset_class="MF",
            plan_type="REGULAR",
            folio_or_dp="MFC-88120934",
            purchase_date=date.today() - timedelta(days=220),
            units=285.0,
            cost_basis_per_unit=1620.0,
            current_price=1910.2,
            current_value=round(285.0 * 1910.2, 2),
            ter_bps=158,
        ),
    ]
    return session, lots
