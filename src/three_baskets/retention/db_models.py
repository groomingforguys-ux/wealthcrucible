"""SQLAlchemy ORM models for Phase 3 retention: multi-bank, OTP pull sessions, and notifications."""

from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint

from src.db.models import PortableJSON
from src.three_baskets.db_models import ThreeBasketsBase


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class ClientBankAccountORM(ThreeBasketsBase):
    __tablename__ = "client_bank_accounts"

    id = Column(String(64), primary_key=True)
    client_id = Column(
        String(64), ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    account_holder_name = Column(String(255), nullable=False)
    account_number_last4 = Column(String(8), nullable=False)
    account_number_encrypted = Column(Text, nullable=False)
    ifsc = Column(String(16), nullable=False)
    bank_name = Column(String(128), nullable=False)
    is_primary = Column(Boolean, nullable=False, default=False)
    penny_drop_verified = Column(Boolean, nullable=False, default=False)
    mandate_ref = Column(String(128), nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class ClientNotificationORM(ThreeBasketsBase):
    __tablename__ = "client_notifications"
    __table_args__ = (
        UniqueConstraint("client_id", "event_type", "notification_date", name="uq_client_notif_daily"),
    )

    id = Column(String(64), primary_key=True)
    client_id = Column(
        String(64), ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    channel = Column(String(24), nullable=False)  # EXPO_PUSH | EMAIL_SES | WHATSAPP | IN_APP
    event_type = Column(String(48), nullable=False)
    notification_date = Column(Date, nullable=False, default=date.today)
    title = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    payload_json = Column(PortableJSON, nullable=False, default=dict)
    status = Column(String(24), nullable=False, default="PENDING")
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    sent_at = Column(DateTime, nullable=True)


class OtpPullSessionORM(ThreeBasketsBase):
    __tablename__ = "otp_pull_sessions"

    id = Column(String(64), primary_key=True)
    provider = Column(String(24), nullable=False)  # MF_CENTRAL | SETU_AA
    mobile_hash = Column(String(128), nullable=False)
    pan_hash = Column(String(128), nullable=False)
    external_req_id = Column(String(128), nullable=True)
    attempt_count = Column(Integer, nullable=False, default=0)
    status = Column(String(24), nullable=False, default="OTP_SENT")
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    expires_at = Column(DateTime, nullable=False, index=True)
