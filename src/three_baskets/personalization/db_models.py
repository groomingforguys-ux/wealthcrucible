"""SQLAlchemy ORM models for the Personalized Portfolio Pipeline."""

from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from src.db.models import PortableJSON
from src.three_baskets.db_models import ThreeBasketsBase


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class ClientProfileORM(ThreeBasketsBase):
    __tablename__ = "client_profiles"
    __table_args__ = (
        CheckConstraint(
            "regulatory_mode = 'ADVISORY' OR cefcom_mandate_ref IS NULL",
            name="chk_client_profile_cefcom_advisory",
        ),
    )

    id = Column(String(64), primary_key=True)
    external_user_id = Column(String(128), unique=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    pan_hash = Column(String(128), nullable=False)
    regulatory_mode = Column(String(24), nullable=False)
    kyc_verified = Column(Boolean, nullable=False, default=False)
    mitc_accepted_at = Column(DateTime, nullable=True)
    agreement_signed_at = Column(DateTime, nullable=True)
    cefcom_mandate_ref = Column(String(128), nullable=True)
    household_context = Column(PortableJSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)


class RiskAssessmentORM(ThreeBasketsBase):
    __tablename__ = "risk_assessments"

    id = Column(String(64), primary_key=True)
    client_id = Column(String(64), ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False)
    answers_json = Column(PortableJSON, nullable=False)
    risk_score = Column(Integer, nullable=False)
    risk_tier = Column(String(24), nullable=False)
    goal_horizon_years = Column(Integer, nullable=False)
    ips_json = Column(PortableJSON, nullable=False)
    assessed_at = Column(DateTime, nullable=False, default=_utcnow)
    expires_at = Column(DateTime, nullable=False)


class ExternalHoldingsSnapshotORM(ThreeBasketsBase):
    __tablename__ = "external_holdings_snapshots"

    id = Column(String(64), primary_key=True)
    client_id = Column(String(64), ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False)
    source = Column(String(24), nullable=False)
    as_of_date = Column(Date, nullable=False, default=date.today)
    lots_json = Column(PortableJSON, nullable=False, default=list)
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class ClientPortfolioConstraintsORM(ThreeBasketsBase):
    __tablename__ = "client_portfolio_constraints"

    id = Column(String(64), primary_key=True)
    client_id = Column(String(64), ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False)
    basket_id = Column(String(64), ForeignKey("baskets.id"), nullable=False)
    capital_inr = Column(Float, nullable=False)
    monthly_sip_inr = Column(Float, nullable=False, default=0.0)
    excluded_isins = Column(PortableJSON, nullable=False, default=list)
    excluded_sectors = Column(PortableJSON, nullable=False, default=list)
    do_not_sell_isins = Column(PortableJSON, nullable=False, default=list)
    max_single_weight_bps = Column(Integer, nullable=False, default=1200)
    annual_ltcg_tax_budget_inr = Column(Float, nullable=False, default=125000.0)
    custom_sleeve_bounds = Column(PortableJSON, nullable=False, default=dict)
    glide_path_target_date = Column(Date, nullable=True)
    allow_suitability_override = Column(Boolean, nullable=False, default=False)
    override_acknowledgement = Column(PortableJSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class ClientTargetAllocationORM(ThreeBasketsBase):
    __tablename__ = "client_target_allocations"

    id = Column(String(64), primary_key=True)
    client_id = Column(String(64), ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False)
    basket_version_id = Column(String(64), ForeignKey("basket_versions.id"), nullable=False)
    target_weights_json = Column(PortableJSON, nullable=False)
    tracking_error_bps = Column(Integer, nullable=False, default=0)
    suitability_status = Column(String(24), nullable=False)
    solver_notes = Column(PortableJSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class TransitionPlanORM(ThreeBasketsBase):
    __tablename__ = "transition_plans"

    id = Column(String(64), primary_key=True)
    client_id = Column(String(64), ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False)
    target_allocation_id = Column(String(64), ForeignKey("client_target_allocations.id", ondelete="CASCADE"), nullable=False)
    estimated_exit_load_inr = Column(Float, nullable=False, default=0.0)
    estimated_stcg_inr = Column(Float, nullable=False, default=0.0)
    estimated_ltcg_inr = Column(Float, nullable=False, default=0.0)
    tax_saved_vs_immediate_inr = Column(Float, nullable=False, default=0.0)
    status = Column(String(24), nullable=False, default="DRAFT")
    created_at = Column(DateTime, nullable=False, default=_utcnow)

    legs = relationship("ScheduledTransitionLegORM", back_populates="plan", cascade="all, delete-orphan")


class ScheduledTransitionLegORM(ThreeBasketsBase):
    __tablename__ = "scheduled_transition_legs"

    id = Column(String(64), primary_key=True)
    plan_id = Column(String(64), ForeignKey("transition_plans.id", ondelete="CASCADE"), nullable=False)
    isin = Column(String(16), nullable=False)
    action = Column(String(24), nullable=False)
    scheduled_date = Column(Date, nullable=False)
    units_or_amount = Column(Float, nullable=False)
    reason = Column(Text, nullable=False, default="")
    estimated_gain_inr = Column(Float, nullable=False, default=0.0)
    status = Column(String(24), nullable=False, default="PENDING")

    plan = relationship("TransitionPlanORM", back_populates="legs")
