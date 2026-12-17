"""SQLAlchemy ORM models for the Unified 3-Basket Engine."""

from __future__ import annotations

from datetime import UTC, date, datetime
import base64
import hashlib
import os

from cryptography.fernet import Fernet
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
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, relationship

from src.db.models import PortableJSON


class ThreeBasketsBase(DeclarativeBase):
    """Isolated SQLAlchemy Base for the Unified 3-Basket Engine."""
    pass


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class InstrumentORM(ThreeBasketsBase):
    __tablename__ = "instruments"

    id = Column(String(64), primary_key=True)
    isin = Column(String(16), unique=True, nullable=False)
    symbol = Column(String(32), nullable=False, index=True)
    amfi_code = Column(Integer, nullable=True)
    name = Column(String(255), nullable=False)
    asset_class = Column(String(16), nullable=False)
    execution_rail = Column(String(24), nullable=False)
    plan_type = Column(String(16), nullable=False)
    metadata_json = Column("metadata", PortableJSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)


class BasketORM(ThreeBasketsBase):
    __tablename__ = "baskets"

    id = Column(String(64), primary_key=True)
    slug = Column(String(64), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    category = Column(String(24), nullable=False)
    execution_rail = Column(String(24), nullable=False)
    regulatory_mode = Column(String(24), nullable=False)
    rebalance_drift_bps = Column(Integer, nullable=False, default=500)
    rebalance_cadence = Column(String(24), nullable=False)
    risk_profile = Column(String(24), nullable=False)
    status = Column(String(24), nullable=False, default="ACTIVE")
    preset_weights = Column(PortableJSON, nullable=True)
    description = Column(Text, nullable=False, default="")
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    versions = relationship("BasketVersionORM", back_populates="basket", cascade="all, delete-orphan")


class BasketVersionORM(ThreeBasketsBase):
    __tablename__ = "basket_versions"
    __table_args__ = (UniqueConstraint("basket_id", "version_number", name="uq_basket_version_number"),)

    id = Column(String(64), primary_key=True)
    basket_id = Column(String(64), ForeignKey("baskets.id", ondelete="CASCADE"), nullable=False)
    version_number = Column(Integer, nullable=False)
    status = Column(String(24), nullable=False, default="DRAFT")
    rationale = Column(Text, nullable=False, default="")
    effective_from = Column(Date, nullable=False, default=date.today)
    published_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)

    basket = relationship("BasketORM", back_populates="versions")
    constituents = relationship(
        "BasketConstituentORM",
        back_populates="version",
        cascade="all, delete-orphan",
    )


class BasketConstituentORM(ThreeBasketsBase):
    __tablename__ = "basket_constituents"
    __table_args__ = (UniqueConstraint("version_id", "instrument_id", name="uq_version_instrument"),)

    id = Column(String(64), primary_key=True)
    version_id = Column(String(64), ForeignKey("basket_versions.id", ondelete="CASCADE"), nullable=False)
    instrument_id = Column(String(64), ForeignKey("instruments.id"), nullable=False)
    sleeve = Column(String(64), nullable=False)
    target_weight_bps = Column(Integer, nullable=False)
    min_weight_bps = Column(Integer, nullable=False, default=0)
    max_weight_bps = Column(Integer, nullable=False, default=10000)

    version = relationship("BasketVersionORM", back_populates="constituents")
    instrument = relationship("InstrumentORM")


class MarketPriceDailyORM(ThreeBasketsBase):
    __tablename__ = "market_prices_daily"
    __table_args__ = (UniqueConstraint("instrument_id", "trade_date", name="uq_market_price_inst_date"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    instrument_id = Column(String(64), ForeignKey("instruments.id", ondelete="CASCADE"), nullable=False)
    trade_date = Column(Date, nullable=False)
    raw_close = Column(Float, nullable=False)
    distribution_cash = Column(Float, nullable=False, default=0.0)
    split_ratio = Column(Float, nullable=False, default=1.0)
    adjusted_tri_price = Column(Float, nullable=False)
    source = Column(String(32), nullable=False, default="SEED")
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class ClientPortfolioORM(ThreeBasketsBase):
    __tablename__ = "client_portfolios"
    __table_args__ = (
        CheckConstraint(
            "(regulatory_mode = 'DISTRIBUTOR' AND basket_regulatory_mode = 'MFD_REGULAR') OR "
            "(regulatory_mode = 'ADVISORY' AND basket_regulatory_mode IN ('RIA_DIRECT', 'RA_MODEL'))",
            name="chk_client_sebi_isolation",
        ),
    )

    id = Column(String(64), primary_key=True)
    client_id = Column(String(64), nullable=False)
    basket_id = Column(String(64), ForeignKey("baskets.id"), nullable=False)
    regulatory_mode = Column(String(24), nullable=False)
    basket_regulatory_mode = Column(String(24), nullable=False)
    risk_preset = Column(String(24), nullable=False, default="BALANCED")
    cash_balance_inr = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)


class ClientTaxLotORM(ThreeBasketsBase):
    __tablename__ = "client_tax_lots"

    id = Column(String(64), primary_key=True)
    portfolio_id = Column(String(64), ForeignKey("client_portfolios.id", ondelete="CASCADE"), nullable=False)
    instrument_id = Column(String(64), ForeignKey("instruments.id"), nullable=False)
    folio_number = Column(String(64), nullable=True)
    purchase_date = Column(Date, nullable=False)
    units = Column(Float, nullable=False)
    cost_basis_per_unit = Column(Float, nullable=False)
    remaining_units = Column(Float, nullable=False)
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class RebalanceProposalORM(ThreeBasketsBase):
    __tablename__ = "rebalance_proposals"

    id = Column(String(64), primary_key=True)
    portfolio_id = Column(String(64), ForeignKey("client_portfolios.id", ondelete="CASCADE"), nullable=False)
    basket_version_id = Column(String(64), ForeignKey("basket_versions.id"), nullable=False)
    current_weights = Column(PortableJSON, nullable=False)
    target_weights = Column(PortableJSON, nullable=False)
    estimated_exit_load = Column(Float, nullable=False, default=0.0)
    estimated_tax_impact = Column(Float, nullable=False, default=0.0)
    proposed_legs = Column(PortableJSON, nullable=False)
    status = Column(String(24), nullable=False, default="PENDING_APPROVAL")
    approved_at = Column(DateTime, nullable=True)
    approval_meta = Column(PortableJSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)


class ExecutionOrderORM(ThreeBasketsBase):
    __tablename__ = "execution_orders"

    id = Column(String(64), primary_key=True)
    proposal_id = Column(String(64), ForeignKey("rebalance_proposals.id", ondelete="CASCADE"), nullable=False)
    idempotency_key = Column(String(128), unique=True, nullable=False)
    instrument_id = Column(String(64), ForeignKey("instruments.id"), nullable=False)
    side = Column(String(16), nullable=False)
    quantity_or_amount = Column(Float, nullable=False)
    limit_price = Column(Float, nullable=True)
    execution_rail = Column(String(24), nullable=False)
    sequence_order = Column(Integer, nullable=False)
    status = Column(String(24), nullable=False, default="PENDING")
    external_order_id = Column(String(128), nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)


def _get_fernet() -> Fernet:
    raw_key = (os.getenv("SIKKA_TOKEN_ENCRYPTION_KEY") or "dev-only-insecure-ephemeral-key").encode("utf-8")
    digest = hashlib.sha256(raw_key).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_token(plaintext: str) -> str:
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt_token(ciphertext: str) -> str:
    return _get_fernet().decrypt(ciphertext.encode("ascii")).decode("utf-8")


class ClientRailAccountORM(ThreeBasketsBase):
    __tablename__ = "client_rail_accounts"
    __table_args__ = (UniqueConstraint("client_id", "rail_type", name="uq_client_rail_type"),)

    id = Column(String(64), primary_key=True)
    client_id = Column(String(64), nullable=False, index=True)
    rail_type = Column(String(24), nullable=False)
    external_account_ref = Column(String(128), nullable=False)
    mandate_id = Column(String(128), nullable=True)
    mandate_status = Column(String(24), nullable=False, default="PENDING")
    kyc_status = Column(String(24), nullable=False, default="VERIFIED")
    token_encrypted = Column(Text, nullable=True)
    token_expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)


class ExecutionWebhookEventORM(ThreeBasketsBase):
    __tablename__ = "execution_webhook_events"

    id = Column(String(64), primary_key=True)
    provider = Column(String(32), nullable=False)
    event_id = Column(String(128), unique=True, nullable=False)
    event_type = Column(String(64), nullable=False)
    external_order_id = Column(String(128), nullable=True, index=True)
    payload_json = Column(PortableJSON, nullable=False, default=dict)
    signature_verified = Column(Boolean, nullable=False, default=False)
    processed_at = Column(DateTime, nullable=False, default=_utcnow)


class MarketSyncRunORM(ThreeBasketsBase):
    __tablename__ = "market_sync_runs"

    id = Column(String(64), primary_key=True)
    trigger_type = Column(String(32), nullable=False, index=True)
    scope = Column(String(16), nullable=False)
    status = Column(String(24), nullable=False)
    triggered_by = Column(String(128), nullable=False, default="system")
    as_of_date = Column(Date, nullable=False)
    instruments_total = Column(Integer, nullable=False, default=0)
    instruments_updated = Column(Integer, nullable=False, default=0)
    bars_written = Column(Integer, nullable=False, default=0)
    duration_ms = Column(Integer, nullable=False, default=0)
    source_breakdown_json = Column(PortableJSON, nullable=False, default=dict)
    errors_json = Column(PortableJSON, nullable=False, default=list)
    started_at = Column(DateTime, nullable=False, default=_utcnow, index=True)
    finished_at = Column(DateTime, nullable=True)
