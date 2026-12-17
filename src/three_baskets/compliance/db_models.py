"""SQLAlchemy ORM models for SEBI IA 2026 compliance, households, fee caps, and WORM audit ledger."""

from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)

from src.db.models import PortableJSON
from src.three_baskets.db_models import ThreeBasketsBase


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class HouseholdORM(ThreeBasketsBase):
    __tablename__ = "households"

    id = Column(String(64), primary_key=True)
    primary_client_id = Column(
        String(64), ForeignKey("client_profiles.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    household_name = Column(String(255), nullable=False)
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class HouseholdMemberORM(ThreeBasketsBase):
    __tablename__ = "household_members"
    __table_args__ = (
        UniqueConstraint("household_id", "pan_hash", name="uq_household_member_pan"),
    )

    id = Column(String(64), primary_key=True)
    household_id = Column(
        String(64), ForeignKey("households.id", ondelete="CASCADE"), nullable=False
    )
    client_id = Column(
        String(64), ForeignKey("client_profiles.id", ondelete="SET NULL"), nullable=True
    )
    pan_hash = Column(String(128), nullable=False)
    relationship_type = Column(String(24), nullable=False)  # SELF | SPOUSE | PARENT | CHILD | HUF
    full_name = Column(String(255), nullable=False)
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class AdvisorySubscriptionORM(ThreeBasketsBase):
    __tablename__ = "advisory_subscriptions"

    id = Column(String(64), primary_key=True)
    household_id = Column(
        String(64), ForeignKey("households.id", ondelete="CASCADE"), nullable=False
    )
    client_id = Column(
        String(64), ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False
    )
    plan_name = Column(String(64), nullable=False)
    fee_mode = Column(String(16), nullable=False)  # FIXED | AUA_PCT
    annual_fee_inr = Column(Float, nullable=False, default=0.0)
    aua_bps = Column(Integer, nullable=False, default=0)
    aua_snapshot_inr = Column(Float, nullable=False, default=0.0)
    billing_period_start = Column(Date, nullable=False)
    billing_period_end = Column(Date, nullable=False)
    cefcom_mandate_ref = Column(String(128), nullable=True)
    status = Column(String(24), nullable=False, default="ACTIVE")
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class FeeInvoiceORM(ThreeBasketsBase):
    __tablename__ = "fee_invoices"

    id = Column(String(64), primary_key=True)
    subscription_id = Column(
        String(64), ForeignKey("advisory_subscriptions.id", ondelete="CASCADE"), nullable=False
    )
    household_id = Column(
        String(64), ForeignKey("households.id", ondelete="CASCADE"), nullable=False
    )
    invoice_number = Column(String(64), unique=True, nullable=False)
    fy_label = Column(String(16), nullable=False)
    base_fee_inr = Column(Float, nullable=False)
    gst_inr = Column(Float, nullable=False)
    total_inr = Column(Float, nullable=False)
    cefcom_txn_ref = Column(String(128), nullable=True)
    status = Column(String(24), nullable=False, default="ISSUED")
    issued_at = Column(DateTime, nullable=False, default=_utcnow)
    paid_at = Column(DateTime, nullable=True)


class AdvisoryAuditLedgerORM(ThreeBasketsBase):
    __tablename__ = "advisory_audit_ledger"

    id = Column(String(64), primary_key=True)
    sequence_no = Column(Integer, unique=True, nullable=False)
    client_id = Column(String(64), nullable=True)
    household_id = Column(String(64), nullable=True)
    event_type = Column(String(48), nullable=False)
    payload_sha256 = Column(String(64), nullable=False)
    prev_entry_sha256 = Column(String(64), nullable=False)
    s3_object_key = Column(String(255), nullable=True)
    s3_version_id = Column(String(128), nullable=True)
    metadata_json = Column(PortableJSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class RestrictedSecurityLogORM(ThreeBasketsBase):
    __tablename__ = "restricted_securities_log"

    id = Column(String(64), primary_key=True)
    basket_version_id = Column(String(64), nullable=False)
    instrument_id = Column(String(64), nullable=False)
    symbol = Column(String(32), nullable=False)
    isin = Column(String(24), nullable=False)
    action_side = Column(String(16), nullable=False)
    effective_from = Column(Date, nullable=False)
    restricted_until = Column(Date, nullable=False)
    employee_disclosure_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class RegulatoryConfigORM(ThreeBasketsBase):
    __tablename__ = "regulatory_config"

    id = Column(String(32), primary_key=True)
    entity_name = Column(String(255), nullable=False)
    sebi_reg_number = Column(String(64), nullable=False)
    basl_membership_id = Column(String(64), nullable=False)
    principal_officer_name = Column(String(128), nullable=False)
    principal_officer_email = Column(String(128), nullable=False)
    grievance_officer_name = Column(String(128), nullable=False)
    grievance_officer_email = Column(String(128), nullable=False)
    scores_url = Column(String(255), nullable=False)
    smart_odr_url = Column(String(255), nullable=False)
    investor_charter_md = Column(Text, nullable=False)
    last_audit_status = Column(String(128), nullable=False)
    updated_at = Column(DateTime, nullable=False, default=_utcnow)


class ComplaintRecordORM(ThreeBasketsBase):
    __tablename__ = "complaint_records"

    id = Column(String(64), primary_key=True)
    source = Column(String(24), nullable=False)  # DIRECT | SCORES | SMART_ODR
    month_label = Column(String(16), nullable=False)
    status = Column(String(24), nullable=False)  # OPEN | RESOLVED
    summary = Column(Text, nullable=False)
    received_at = Column(DateTime, nullable=False, default=_utcnow)
    resolved_at = Column(DateTime, nullable=True)


class ClientOnboardingGateORM(ThreeBasketsBase):
    __tablename__ = "client_onboarding_gates"

    client_id = Column(
        String(64), ForeignKey("client_profiles.id", ondelete="CASCADE"), primary_key=True
    )
    kra_status = Column(String(24), nullable=False, default="PENDING")
    kra_agency = Column(String(32), nullable=True)
    kra_ref = Column(String(128), nullable=True)
    kra_verified_at = Column(DateTime, nullable=True)
    esign_status = Column(String(24), nullable=False, default="PENDING")
    esign_provider = Column(String(32), nullable=True)
    esign_doc_id = Column(String(128), nullable=True)
    esign_sha256 = Column(String(64), nullable=True)
    esign_signed_at = Column(DateTime, nullable=True)
    ips_pdf_sha256 = Column(String(64), nullable=True)
    ips_emailed_at = Column(DateTime, nullable=True)
    onboarding_status = Column(String(32), nullable=False, default="PENDING_KYC")
    updated_at = Column(DateTime, nullable=False, default=_utcnow)
