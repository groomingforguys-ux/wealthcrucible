"""
Database Models — SQLAlchemy ORM
=================================
Core tables for WealthCrucible:
  1. stocks          — Master stock list with sector/metadata
  2. price_history   — Daily OHLCV from Bhavcopy (adjusted)
  3. factor_scores   — Computed quant factors per stock per date
  4. agent_outputs   — Full agent debate results (append-only audit)
  5. basket_holdings — Current portfolio holdings per basket
  6. decision_log    — Immutable audit trail of every buy/sell decision
  7. client_accounts / suitability / tax lots / proposals / client_audit_log
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy.types import JSON, TypeDecorator


class PortableJSON(TypeDecorator):
    """JSONB on Postgres, JSON on SQLite."""

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        return dialect.type_descriptor(JSON())


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


# =============================================================================
# 1. Stock Master
# =============================================================================

class Stock(Base):
    __tablename__ = "stocks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), unique=True, nullable=False, index=True)
    company_name = Column(String(200), nullable=False)
    isin = Column(String(12), unique=True, nullable=True)
    sector = Column(String(100), nullable=True)
    industry = Column(String(100), nullable=True)
    market_cap_cr = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    prices = relationship("PriceHistory", back_populates="stock", lazy="dynamic")
    factors = relationship("FactorScore", back_populates="stock", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Stock {self.ticker}>"


# =============================================================================
# 2. Price History (Daily OHLCV — corporate-action adjusted)
# =============================================================================

class PriceHistory(Base):
    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False)
    trade_date = Column(Date, nullable=False)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(Integer, nullable=False)
    traded_value = Column(Float, nullable=True)

    # Adjustment tracking
    adjustment_factor = Column(Float, default=1.0)
    is_adjusted = Column(Boolean, default=False)

    # Relationships
    stock = relationship("Stock", back_populates="prices")

    __table_args__ = (
        UniqueConstraint("stock_id", "trade_date", name="uq_stock_date"),
        Index("ix_price_stock_date", "stock_id", "trade_date"),
    )


# =============================================================================
# 3. Factor Scores (computed quant factors per stock per date)
# =============================================================================

class FactorScore(Base):
    __tablename__ = "factor_scores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False)
    calc_date = Column(Date, nullable=False)

    # Individual factors
    momentum_6m = Column(Float, nullable=True)
    momentum_12m = Column(Float, nullable=True)
    pe_ratio = Column(Float, nullable=True)
    pb_ratio = Column(Float, nullable=True)
    roce = Column(Float, nullable=True)
    debt_to_equity = Column(Float, nullable=True)
    fcf_yield = Column(Float, nullable=True)
    volatility_30d = Column(Float, nullable=True)

    # Cross-sectional Z-scores
    momentum_6m_zscore = Column(Float, nullable=True)
    value_zscore = Column(Float, nullable=True)
    quality_zscore = Column(Float, nullable=True)
    volatility_zscore = Column(Float, nullable=True)

    # Composite
    composite_score = Column(Float, nullable=True)
    composite_rank = Column(Integer, nullable=True)

    # Regime context
    active_regime = Column(String(30), nullable=True)
    factor_weights_used = Column(PortableJSON, nullable=True)

    # Relationships
    stock = relationship("Stock", back_populates="factors")

    __table_args__ = (
        UniqueConstraint("stock_id", "calc_date", name="uq_factor_stock_date"),
        Index("ix_factor_composite", "calc_date", "composite_rank"),
    )


# =============================================================================
# 4. Agent Outputs (full debate results — append-only)
# =============================================================================

class AgentOutput(Base):
    __tablename__ = "agent_outputs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, index=True)
    analysis_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    pipeline_run_id = Column(String(36), nullable=False, index=True)

    # Triage
    triage_result = Column(PortableJSON, nullable=True)
    passes_triage = Column(Boolean, nullable=True)

    # Debate outputs
    bull_case = Column(PortableJSON, nullable=True)
    bear_case = Column(PortableJSON, nullable=True)
    forensic_result = Column(PortableJSON, nullable=True)
    conviction = Column(PortableJSON, nullable=True)

    # Verification
    verification_result = Column(PortableJSON, nullable=True)
    all_quotes_verified = Column(Boolean, nullable=True)
    final_decision = Column(String(20), nullable=True)

    # Metadata
    model_primary = Column(String(100), nullable=True)
    model_secondary = Column(String(100), nullable=True)
    total_tokens_used = Column(Integer, nullable=True)
    total_cost_usd = Column(Float, nullable=True)

    __table_args__ = (
        Index("ix_agent_ticker_date", "ticker", "analysis_date"),
    )


# =============================================================================
# 5. Basket Holdings (current portfolio state)
# =============================================================================

class BasketHolding(Base):
    __tablename__ = "basket_holdings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    basket = Column(String(10), nullable=False)  # SHIELD, CORE, EDGE
    ticker = Column(String(20), nullable=False)
    entry_date = Column(Date, nullable=False)
    entry_price = Column(Float, nullable=False)
    current_weight = Column(Float, nullable=False)
    target_weight = Column(Float, nullable=False)
    conviction_at_entry = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True)
    exit_date = Column(Date, nullable=True)
    exit_price = Column(Float, nullable=True)
    exit_reason = Column(String(200), nullable=True)

    __table_args__ = (
        Index("ix_holding_basket_active", "basket", "is_active"),
    )


# =============================================================================
# 6. Decision Log (immutable audit trail)
# =============================================================================

class DecisionLog(Base):
    __tablename__ = "decision_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    decision_id = Column(String(36), unique=True, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    basket = Column(String(10), nullable=False)
    ticker = Column(String(20), nullable=False, index=True)
    action = Column(String(10), nullable=False)  # BUY, SELL, HOLD, REDUCE, INCREASE

    # Quant layer
    composite_score = Column(Float, nullable=True)
    regime_adjusted_score = Column(Float, nullable=True)
    active_regime = Column(String(30), nullable=True)
    factor_weights_used = Column(PortableJSON, nullable=True)

    # Agent layer
    bull_confidence = Column(Integer, nullable=True)
    bear_confidence = Column(Integer, nullable=True)
    forensic_severity = Column(String(20), nullable=True)
    conviction_score = Column(Integer, nullable=True)
    judge_rationale = Column(Text, nullable=True)
    dissenting_opinion = Column(Text, nullable=True)

    # Verification
    all_quotes_verified = Column(Boolean, nullable=True)
    verification_failures = Column(PortableJSON, nullable=True)

    # Portfolio optimizer
    pre_optimization_weight = Column(Float, nullable=True)
    post_optimization_weight = Column(Float, nullable=True)
    optimizer_constraints_binding = Column(PortableJSON, nullable=True)

    # Risk
    risk_overrides_applied = Column(PortableJSON, nullable=True)
    drawdown_at_decision_pct = Column(Float, nullable=True)

    __table_args__ = (
        Index("ix_decision_basket_date", "basket", "timestamp"),
    )


class ClientAccount(Base):
    __tablename__ = "client_accounts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(String(64), unique=True, nullable=False, index=True)
    broker = Column(String(32), nullable=True)
    capital_band = Column(String(20), nullable=True)
    last_risk_profile = Column(String(20), nullable=True)
    last_basket = Column(String(16), nullable=True)
    pipeline_phase = Column(
        String(32), nullable=False, default="ANONYMOUS",
        doc="Formal state machine phase: ANONYMOUS, AUTHENTICATED, MANDATE_ASSIGNED, "
            "KYC_VERIFIED, DEMAT_INGESTED, AGREEMENT_SIGNED, PORTFOLIO_SYNTHESIZED, "
            "EXECUTED, ACTIVE, SUSPENDED"
    )
    ltcg_exemption_used = Column(Float, default=0.0)
    ltcg_exemption_fy = Column(String(9), nullable=True, doc="FY year string, e.g. FY2025-26")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class SuitabilityAssessment(Base):
    __tablename__ = "suitability_assessments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(String(64), nullable=False, index=True)
    assessed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    answers = Column(PortableJSON, nullable=False)
    answers_hash = Column(String(64), nullable=False)
    capacity_score = Column(Float, nullable=False)
    tolerance_score = Column(Float, nullable=False)
    capacity_band = Column(String(20), nullable=False)
    tolerance_band = Column(String(20), nullable=False)
    risk_profile = Column(String(20), nullable=False)
    assigned_basket = Column(String(16), nullable=False)
    gates_applied = Column(PortableJSON, nullable=True)
    allocation = Column(PortableJSON, nullable=False)
    rationale = Column(Text, nullable=False)
    review_due_on = Column(Date, nullable=False)
    retention_until = Column(Date, nullable=False)

    __table_args__ = (
        Index("ix_suitability_client_date", "client_id", "assessed_at"),
    )


class ClientTaxLotRow(Base):
    __tablename__ = "client_tax_lots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(String(64), nullable=False, index=True)
    lot_id = Column(String(64), nullable=False)
    ticker = Column(String(20), nullable=False)
    quantity = Column(Integer, nullable=False)
    purchase_price = Column(Float, nullable=False)
    purchase_date = Column(Date, nullable=False)
    source = Column(String(20), default="MANUAL")
    is_exhausted = Column(Boolean, default=False)

    __table_args__ = (
        UniqueConstraint("client_id", "lot_id", name="uq_client_lot"),
        Index("ix_client_lot_ticker", "client_id", "ticker"),
    )


class AdvisoryProposal(Base):
    __tablename__ = "advisory_proposals"

    id = Column(Integer, primary_key=True, autoincrement=True)
    proposal_id = Column(String(80), unique=True, nullable=False)
    client_id = Column(String(64), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("suitability_assessments.id"), nullable=True)
    model_tier = Column(String(16), nullable=False)
    status = Column(String(32), nullable=False, default="PROPOSED")
    payload = Column(PortableJSON, nullable=False)
    hash_signature = Column(String(64), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_proposal_client_date", "client_id", "created_at"),
    )


class HouseholdFactbaseRow(Base):
    __tablename__ = "household_factbases"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(String(64), unique=True, nullable=False, index=True)
    payload = Column(PortableJSON, nullable=False)
    facts_hash = Column(String(64), nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class FinancialPlanRow(Base):
    __tablename__ = "financial_plans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    plan_id = Column(String(80), unique=True, nullable=False)
    client_id = Column(String(64), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("suitability_assessments.id"), nullable=True)
    fy = Column(String(12), nullable=False)
    payload = Column(PortableJSON, nullable=False)
    named_keys = Column(PortableJSON, nullable=False)
    plan_hash = Column(String(64), nullable=False)
    review_due_on = Column(Date, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_plan_client_date", "client_id", "created_at"),
    )


class ClientAuditLog(Base):
    __tablename__ = "client_audit_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(String(64), nullable=False, index=True)
    event_type = Column(String(40), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    payload = Column(PortableJSON, nullable=True)
    hash_signature = Column(String(64), nullable=False)

    __table_args__ = (
        Index("ix_client_audit_client_time", "client_id", "timestamp"),
    )


class IdempotencyLog(Base):
    __tablename__ = "idempotency_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    idempotency_key = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=False, index=True)
    pipeline_phase = Column(String(32), nullable=False)
    response_payload = Column(PortableJSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_idempotency_client_phase", "client_id", "pipeline_phase"),
    )


class BrokerGatewaySession(Base):
    __tablename__ = "broker_gateway_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    gateway_session_id = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=False, index=True)
    broker = Column(String(32), nullable=False)
    proposal_id = Column(String(80), nullable=True)
    token_expires_at = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_broker_session_client", "client_id", "is_active"),
    )


class BrokerFillLog(Base):
    __tablename__ = "broker_fill_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(String(64), nullable=False, index=True)
    exchange_batch_id = Column(String(64), nullable=False, index=True)
    exchange_order_id = Column(String(64), unique=True, nullable=False)
    trading_symbol = Column(String(20), nullable=False)
    side = Column(String(10), nullable=False)
    ordered_qty = Column(Integer, nullable=False)
    filled_qty = Column(Integer, nullable=False)
    ordered_price = Column(Float, nullable=False)
    filled_price = Column(Float, nullable=False)
    fill_status = Column(String(20), nullable=False, default="PENDING")
    settlement_date = Column(Date, nullable=True)
    corporate_action_adjusted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_fill_batch", "exchange_batch_id"),
        Index("ix_fill_client_status", "client_id", "fill_status"),
    )


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(64), unique=True, nullable=False, index=True)
    event_source = Column(String(40), nullable=False, index=True)
    event_type = Column(String(40), nullable=False)
    client_id = Column(String(64), nullable=True, index=True)
    payload = Column(PortableJSON, nullable=False)
    processing_status = Column(String(20), nullable=False, default="RECEIVED")
    processed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_webhook_source_status", "event_source", "processing_status"),
    )
