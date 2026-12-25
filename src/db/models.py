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


# =============================================================================
# IBOR Infrastructure — Real-Time Portfolio Tracking (RFC Phase A)
# =============================================================================

class IborHolding(Base):
    """
    Materialized aggregate of ClientTaxLotRow.
    Collapses individual tax lots into a per-client, per-ticker holdings row
    for fast vectorized valuation: V = H · p(t).

    Refreshed on: every fill settlement, AA sync, corporate action.
    Cached in Redis as ibor:{client_id} hash.
    """
    __tablename__ = "ibor_holdings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(String(64), nullable=False, index=True)
    ticker = Column(String(20), nullable=False)
    isin = Column(String(12), nullable=True)
    total_qty = Column(Integer, nullable=False)
    avg_cost_price = Column(Float, nullable=False)
    total_cost_basis = Column(Float, nullable=False)
    last_refreshed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    source_lots_count = Column(Integer, nullable=False, default=1)

    __table_args__ = (
        UniqueConstraint("client_id", "ticker", name="uq_ibor_client_ticker"),
        Index("ix_ibor_client", "client_id"),
    )


class AARecurringConsent(Base):
    """
    Tracks 12-month recurring Account Aggregator consents
    for background nightly Demat synchronization via Setu / Finvu.
    """
    __tablename__ = "aa_recurring_consents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(String(64), nullable=False, index=True)
    consent_handle_id = Column(String(64), unique=True, nullable=False)
    aa_provider = Column(String(32), nullable=False, default="SETU")
    depository_scope = Column(PortableJSON, nullable=False)  # ["CDSL", "NSDL"]
    consent_granted_at = Column(DateTime, nullable=False)
    consent_expires_at = Column(DateTime, nullable=False)
    last_fetch_at = Column(DateTime, nullable=True)
    last_fetch_status = Column(String(20), nullable=True)  # SUCCESS, PARTIAL, FAILED, DISCREPANCY
    fetch_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)

    __table_args__ = (
        Index("ix_aa_consent_client_active", "client_id", "is_active"),
    )


class ReconciliationEvent(Base):
    """
    Records discrepancies detected between the IBOR Shadow Ledger
    and Demat actuals from AA nightly sync.
    """
    __tablename__ = "reconciliation_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(String(64), nullable=False, index=True)
    ticker = Column(String(20), nullable=False)
    event_type = Column(String(30), nullable=False)
        # EXTERNAL_BUY_DETECTED, EXTERNAL_SELL_DETECTED,
        # NEW_HOLDING_DETECTED, CORPORATE_ACTION_MISMATCH
    ibor_qty = Column(Integer, nullable=False)
    demat_qty = Column(Integer, nullable=False)
    delta = Column(Integer, nullable=False)
    resolution = Column(String(30), nullable=True)
        # INCORPORATED, ISOLATED, FIFO_EXHAUSTED, PENDING
    resolved_by = Column(String(64), nullable=True)  # staff_id
    detected_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_recon_client_status", "client_id", "resolution"),
    )


class RebalanceDeepLink(Base):
    """
    Tracks the full lifecycle of a 1-tap rebalance deep-link
    from creation through PM approval, client dispatch,
    broker authentication, execution, and settlement.
    """
    __tablename__ = "rebalance_deep_links"

    id = Column(Integer, primary_key=True, autoincrement=True)
    link_id = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=False, index=True)
    proposal_id = Column(String(80), nullable=False)
    gateway_provider = Column(String(20), nullable=False)  # SMALLCASE, KITE_PUBLISHER, DHAN
    gateway_transaction_id = Column(String(80), nullable=True)
    short_url = Column(String(128), nullable=False)
    basket_payload = Column(PortableJSON, nullable=False)

    # Pipeline state machine
    state = Column(String(30), nullable=False, default="CREATED")
        # CREATED, DISPATCHED, DELIVERED, OPENED, BROKER_AUTHENTICATED,
        # BASKET_REVIEWED, EXECUTED, SETTLED, EXPIRED, ABANDONED, REJECTED
    dispatched_via = Column(String(20), nullable=True)  # WHATSAPP, SMS, EMAIL, IN_APP
    dispatched_at = Column(DateTime, nullable=True)
    opened_at = Column(DateTime, nullable=True)
    executed_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=False)

    # Approval trail
    approved_by = Column(String(64), nullable=False)  # staff_id of Principal Officer
    approved_at = Column(DateTime, nullable=False)
    batch_id = Column(String(64), nullable=True)  # For batch dispatches

    __table_args__ = (
        Index("ix_deeplink_client_state", "client_id", "state"),
        Index("ix_deeplink_batch", "batch_id"),
    )


# =============================================================================
# Operations Console — Staff RBAC & Audit Trail
# =============================================================================

class OpsStaff(Base):
    """Internal staff member with RBAC role for the Operations Console."""
    __tablename__ = "ops_staff"

    id = Column(Integer, primary_key=True, autoincrement=True)
    staff_id = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    role = Column(String(30), nullable=False)
        # Canonical RIA RBAC roles: SALES, RIA, PRINCIPAL_OFFICER, OPS_SUPPORT, COMPLIANCE, TECH_ADMIN
    nism_xa_certified = Column(Boolean, default=False)
    nism_xb_certified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class OpsAuthSession(Base):
    """Revocable server-side session established after Google Workspace login."""
    __tablename__ = "ops_auth_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    staff_id = Column(String(64), ForeignKey("ops_staff.staff_id"), nullable=False, index=True)
    token_hash = Column(String(64), nullable=False, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    revoked_at = Column(DateTime, nullable=True)


class OpsOIDCNonce(Base):
    """Short-lived, one-use nonce for binding a Google ID token to its login attempt."""
    __tablename__ = "ops_oidc_nonces"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nonce_hash = Column(String(64), nullable=False, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    consumed_at = Column(DateTime, nullable=True)


class OpsAuditLog(Base):
    """
    Immutable audit trail for all operations performed
    in the internal Ops Console. Required for SEBI inspection.
    """
    __tablename__ = "ops_audit_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    staff_id = Column(String(64), nullable=False, index=True)
    action = Column(String(40), nullable=False)
        # REBALANCE_APPROVED, BATCH_DISPATCHED, PROPOSAL_REJECTED,
        # AA_RECON_FORCED, CLIENT_DATA_VIEWED, AUDIT_EXPORTED
    target_client_id = Column(String(64), nullable=True)
    target_batch_id = Column(String(64), nullable=True)
    payload = Column(PortableJSON, nullable=True)
    prev_hash = Column(String(64), nullable=True)
    request_id = Column(String(64), nullable=True, index=True)
    reason = Column(Text, nullable=True)
    hash_signature = Column(String(64), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_ops_audit_staff_time", "staff_id", "timestamp"),
    )


# =============================================================================
# CRM Pipeline — Leads, Discovery Calls & HNI Prospect Tracking
# =============================================================================

class CRMLead(Base):
    """
    Internal sales & waitlist pipeline record for affluent discovery calls,
    HNI profiling, and Charter Membership conversions.
    """
    __tablename__ = "crm_leads"

    id = Column(Integer, primary_key=True, autoincrement=True)
    lead_id = Column(String(64), unique=True, nullable=False, index=True)
    full_name = Column(String(200), nullable=False)
    email = Column(String(200), nullable=False, index=True)
    phone = Column(String(20), nullable=True, index=True)
    city = Column(String(100), nullable=True)
    portfolio_size_inr = Column(Float, nullable=True)
    current_broker = Column(String(50), nullable=True)
    esop_company = Column(String(100), nullable=True)
    risk_preference = Column(String(30), nullable=True)
    pipeline_stage = Column(
        String(40), nullable=False, default="WAITLIST", index=True,
        doc=(
            "WAITLIST, NEW, CONTACTED, DISCOVERY_SCHEDULED, DISCOVERY_DONE, QUALIFIED, "
            "CHARTER_INVITED, KYC_PENDING, ONBOARDING, CONVERTED, NURTURE, LOST, DISQUALIFIED"
        )
    )
    lead_score = Column(Integer, default=50, nullable=False)
    assigned_to = Column(String(64), default="Senior Advisor", nullable=True)
    notes = Column(Text, nullable=True)
    close_reason = Column(Text, nullable=True)
    call_logs = Column(PortableJSON, default=list, nullable=True)
    source = Column(String(40), default="WAITLIST_WEB", nullable=False)
    contact_consent = Column(Boolean, nullable=False, default=False)
    contact_consent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    last_contacted_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_crm_stage_score", "pipeline_stage", "lead_score"),
        Index("ix_crm_assigned_stage", "assigned_to", "pipeline_stage"),
    )


class CRMInvitation(Base):
    """Auditable invitation history for a CRM prospect."""

    __tablename__ = "crm_invitations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    invitation_id = Column(String(64), unique=True, nullable=False, index=True)
    lead_id = Column(String(64), nullable=False, index=True)
    channel = Column(String(24), nullable=False, default="EMAIL",
                     doc="EMAIL, WHATSAPP, PHONE, OTHER")
    recipient = Column(String(200), nullable=False)
    message = Column(Text, nullable=True)
    status = Column(String(24), nullable=False, default="DRAFT",
                    doc="DRAFT, SENT, DELIVERED, ACCEPTED, DECLINED, EXPIRED, FAILED, CANCELLED")
    created_by = Column(String(64), nullable=True)
    sent_at = Column(DateTime, nullable=True)
    responded_at = Column(DateTime, nullable=True)
    response_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_crm_invitation_lead_status", "lead_id", "status"),
        Index("ix_crm_invitation_status_created", "status", "created_at"),
    )


# =============================================================================
# User Telemetry & Web Activity Events — PostgreSQL Event Stream
# =============================================================================

class UserActivityEvent(Base):
    """
    Real-time visitor and user telemetry logged into PostgreSQL.
    Tracks feature heatmaps, calculator runs, modal views, and funnel drop-offs.
    """
    __tablename__ = "user_activity_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(64), nullable=False, index=True)
    lead_or_client_id = Column(String(64), nullable=True, index=True)
    event_type = Column(String(60), nullable=False, index=True)
    page_path = Column(String(255), nullable=False)
    metadata_payload = Column(PortableJSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    geo_city = Column(String(100), nullable=True)
    user_agent = Column(String(300), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    __table_args__ = (
        Index("ix_user_act_event_time", "event_type", "timestamp"),
        Index("ix_user_act_session_time", "session_id", "timestamp"),
    )


# =============================================================================
# Operations Console — Work Management (Desk tasks, meetings, SRs, notes, reports)
# =============================================================================

class OpsTask(Base):
    """
    Internal work-management task surfaced on the Ops Desk.
    Created from the desk, client 360, CRM follow-ups, or recon exceptions.
    """
    __tablename__ = "ops_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String(64), unique=True, nullable=False, index=True)
    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=True)
    client_id = Column(String(64), nullable=True, index=True)
    lead_id = Column(String(64), nullable=True, index=True)
    assigned_staff_id = Column(String(64), nullable=True, index=True)
        # ops_staff.staff_id — indexed only, no real FK (codebase convention)
    priority = Column(String(16), nullable=False, default="MEDIUM",
                      doc="LOW, MEDIUM, HIGH")
    status = Column(String(16), nullable=False, default="OPEN",
                    doc="OPEN, IN_PROGRESS, DONE, CANCELLED")
    source = Column(String(32), nullable=False, default="DESK",
                    doc="DESK, CLIENT, CRM, RECON, SYSTEM")
    due_date = Column(Date, nullable=True)
    created_by = Column(String(64), nullable=True)  # staff_id
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_ops_task_status_staff", "status", "assigned_staff_id"),
        Index("ix_ops_task_client_created", "client_id", "created_at"),
    )


class OpsMeeting(Base):
    """
    Scheduled client/prospect meeting shown on the Ops Desk calendar.
    """
    __tablename__ = "ops_meetings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    meeting_id = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=True, index=True)
    lead_id = Column(String(64), nullable=True, index=True)
    title = Column(String(300), nullable=False)
    starts_at = Column(DateTime, nullable=False)
    mode = Column(String(16), nullable=False, default="VIRTUAL",
                  doc="IN_PERSON, VIRTUAL")
    location_or_link = Column(String(500), nullable=True)
    agenda = Column(Text, nullable=True)
    created_by = Column(String(64), nullable=True)  # staff_id
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_ops_meeting_starts", "starts_at"),
        Index("ix_ops_meeting_client_starts", "client_id", "starts_at"),
    )


class OpsServiceRequest(Base):
    """
    Support queue item (KYC docs, nominee/address/mandate changes, recon breaks,
    AA consents) with SLA tracking. Seeded from real system signals.
    """
    __tablename__ = "ops_service_requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    request_id = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=True, index=True)
    lead_id = Column(String(64), nullable=True)
    type = Column(String(32), nullable=False,
                  doc="KYC_DOCS, NOMINEE_UPDATE, ADDRESS_CHANGE, BANK_MANDATE, "
                      "FOLIO_CREATE, REDEMPTION, RECON_BREAK, AA_CONSENT, OTHER")
    status = Column(String(16), nullable=False, default="OPEN",
                    doc="OPEN, ASSIGNED, IN_PROGRESS, AWAITING_CLIENT, RESOLVED, CLOSED")
    priority = Column(String(16), nullable=False, default="MEDIUM",
                      doc="LOW, MEDIUM, HIGH")
    sla_due = Column(DateTime, nullable=True)
    assigned_staff_id = Column(String(64), nullable=True, index=True)
        # ops_staff.staff_id — indexed only, no real FK (codebase convention)
    linked_event_id = Column(String(64), nullable=True)
        # e.g. reconciliation_events id, KYC manual-review flag ref, webhook event id
    resolution_notes = Column(Text, nullable=True)
    created_by = Column(String(64), nullable=True)  # staff_id
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_ops_sr_status_staff", "status", "assigned_staff_id"),
        Index("ix_ops_sr_client_created", "client_id", "created_at"),
    )


class OpsClientNote(Base):
    """
    Free-text staff note attached to a client record (Client 360).
    Replaces the old toast-only "Add Note" action.
    """
    __tablename__ = "ops_client_notes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    note_id = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=False, index=True)
    staff_id = Column(String(64), nullable=False)  # ops_staff.staff_id
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_ops_note_client_time", "client_id", "created_at"),
    )


class OpsGeneratedReport(Base):
    """
    Generated client report (portfolio review, goal progress, annual review pack,
    recommendation, tax planning) with content hash and sharing state.
    """
    __tablename__ = "ops_generated_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    report_id = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=False, index=True)
    kind = Column(String(32), nullable=False,
                  doc="PORTFOLIO_REVIEW, GOAL_PROGRESS, ANNUAL_REVIEW_PACK, "
                      "RECOMMENDATION, TAX_PLANNING")
    status = Column(String(16), nullable=False, default="PENDING",
                    doc="PENDING, RENDERING, READY, FAILED")
    storage_path = Column(String(500), nullable=True)
    hash_signature = Column(String(64), nullable=False)  # SHA-256 of rendered artifact
    generated_by = Column(String(64), nullable=True)  # staff_id
    shared_with_client = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_ops_report_client_time", "client_id", "created_at"),
        Index("ix_ops_report_status", "status"),
    )


class OpsComplaint(Base):
    """
    SEBI Reg 21 / SCORES client complaint register with SLA tracking,
    legal hold, and monthly disclosure flag.
    """
    __tablename__ = "ops_complaints"

    id = Column(Integer, primary_key=True, autoincrement=True)
    complaint_id = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=True, index=True)
    receipt_channel = Column(
        String(16),
        nullable=False,
        default="DIRECT",
        doc="DIRECT, SCORES, OTHER",
    )
    received_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    regulatory_due_at = Column(DateTime, nullable=True)
    allegation_category = Column(String(64), nullable=False)
    severity = Column(
        String(16),
        nullable=False,
        default="MEDIUM",
        doc="LOW, MEDIUM, HIGH, CRITICAL",
    )
    compliance_owner_id = Column(String(64), nullable=True, index=True)
    status = Column(
        String(24),
        nullable=False,
        default="OPEN",
        doc="OPEN, INVESTIGATING, RESOLVED, CLOSED, ESCALATED",
    )
    scores_ref = Column(String(100), nullable=True)
    investigation_notes = Column(Text, nullable=True)
    resolution_evidence = Column(Text, nullable=True)
    legal_hold = Column(Boolean, default=False, nullable=False)
    monthly_disclosure_included = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_ops_complaint_status_due", "status", "regulatory_due_at"),
        Index("ix_ops_complaint_client_received", "client_id", "received_at"),
    )


class OpsApproval(Base):
    """
    Dual-control maker/checker approval queue for sensitive ops actions
    (rebalance batches, recon overrides, complaint closures, etc.).
    """
    __tablename__ = "ops_approvals"

    id = Column(Integer, primary_key=True, autoincrement=True)
    approval_id = Column(String(64), unique=True, nullable=False, index=True)
    subject_type = Column(String(40), nullable=False, index=True)
    subject_id = Column(String(64), nullable=False, index=True)
    subject_version = Column(Integer, nullable=False, default=1)
    requested_action = Column(String(64), nullable=False)
    maker_staff_id = Column(String(64), nullable=False, index=True)
    checker_staff_id = Column(String(64), nullable=True, index=True)
    status = Column(
        String(16),
        nullable=False,
        default="PENDING",
        doc="PENDING, APPROVED, REJECTED",
    )
    reason = Column(Text, nullable=True)
    evidence = Column(PortableJSON, nullable=True)
    payload_hash = Column(String(64), nullable=False)
    idempotency_key = Column(String(128), unique=True, nullable=True, index=True)
    decided_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_ops_approval_status_created", "status", "created_at"),
        Index("ix_ops_approval_subject", "subject_type", "subject_id"),
    )


class OpsInteraction(Base):
    """
    Unified client/lead communication and interaction log for Client 360
    and CRM continuity across calls, emails, WhatsApp, meetings, and notes.
    """
    __tablename__ = "ops_interactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    interaction_id = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=True, index=True)
    lead_id = Column(String(64), nullable=True, index=True)
    channel = Column(
        String(16),
        nullable=False,
        doc="CALL, EMAIL, WHATSAPP, MEETING, NOTE",
    )
    direction = Column(
        String(16),
        nullable=False,
        default="OUTBOUND",
        doc="INBOUND, OUTBOUND, INTERNAL",
    )
    summary = Column(Text, nullable=False)
    staff_id = Column(String(64), nullable=False, index=True)
    delivery_status = Column(String(24), nullable=True, default="SENT")
    evidence_url = Column(String(500), nullable=True)
    occurred_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_ops_interaction_client_occurred", "client_id", "occurred_at"),
        Index("ix_ops_interaction_lead_occurred", "lead_id", "occurred_at"),
    )


class OpsIncident(Base):
    """
    Operational / integration incident tracker (broker API outages, AA delays,
    feed staleness, webhook DLQ spikes) with commander assignment and postmortem.
    """
    __tablename__ = "ops_incidents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    incident_id = Column(String(64), unique=True, nullable=False, index=True)
    severity = Column(
        String(16),
        nullable=False,
        default="SEV2",
        doc="SEV1, SEV2, SEV3, SEV4",
    )
    title = Column(String(300), nullable=False)
    status = Column(
        String(24),
        nullable=False,
        default="OPEN",
        doc="OPEN, ACKNOWLEDGED, MITIGATED, RESOLVED, CLOSED",
    )
    commander_staff_id = Column(String(64), nullable=True, index=True)
    affected_integrations = Column(PortableJSON, nullable=True)
    impact_summary = Column(Text, nullable=True)
    detected_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    acknowledged_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    postmortem_notes = Column(Text, nullable=True)

    __table_args__ = (
        Index("ix_ops_incident_status_sev", "status", "severity"),
    )


# =============================================================================
# 9. IP-Protected Blueprints, Payment Orders, Subscriptions & GST Invoices
# =============================================================================

class CustomBlueprintSnapshot(Base):
    """
    Stores synthesized portfolio blueprints (Curated or 1-of-1 Personalized).
    Exact target_weights and proposed_trades remain locked server-side until
    is_unlocked is True (activated by verified PaymentOrder / ClientSubscription).
    """
    __tablename__ = "custom_blueprint_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    blueprint_id = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=True, index=True)
    plan_type = Column(
        String(32),
        nullable=False,
        doc="SHIELD, CORE, EDGE, PERSONALIZED",
    )
    capital_inr = Column(Float, nullable=False)
    suitability_json = Column(PortableJSON, nullable=False)
    policy_json = Column(PortableJSON, nullable=False)
    sector_breakdown_json = Column(PortableJSON, nullable=False)
    redacted_backtest_json = Column(PortableJSON, nullable=True)
    full_target_weights_json = Column(PortableJSON, nullable=False)
    full_proposal_json = Column(PortableJSON, nullable=False)
    is_unlocked = Column(Boolean, nullable=False, default=False)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_blueprint_client_created", "client_id", "created_at"),
    )


class PaymentOrder(Base):
    """
    Gateway-agnostic payment order ledger (Direct Bank Gateway or Razorpay).
    """
    __tablename__ = "payment_orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(String(64), unique=True, nullable=False, index=True)
    gateway_provider = Column(String(32), nullable=False)
    gateway_order_id = Column(String(128), unique=True, nullable=False, index=True)
    gateway_payment_id = Column(String(128), unique=True, nullable=True)
    gateway_signature = Column(String(256), nullable=True)
    client_id = Column(String(64), nullable=False, index=True)
    blueprint_id = Column(String(64), nullable=True, index=True)
    plan_type = Column(String(32), nullable=False)
    billing_cycle = Column(String(16), nullable=False, doc="QUARTERLY, ANNUAL")
    capital_band_inr = Column(Float, nullable=False)
    base_amount_inr = Column(Float, nullable=False)
    gst_amount_inr = Column(Float, nullable=False)
    total_amount_inr = Column(Float, nullable=False)
    currency = Column(String(8), nullable=False, default="INR")
    status = Column(
        String(24),
        nullable=False,
        default="CREATED",
        doc="CREATED, PAID, FAILED, REFUNDED",
    )
    idempotency_key = Column(String(128), unique=True, nullable=False)
    gateway_metadata = Column(PortableJSON, nullable=True)
    webhook_verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class ClientSubscription(Base):
    """
    Active client entitlement granting access to unlocked stock blueprints,
    live rebalance proposals, and automated Celery drift monitoring.
    """
    __tablename__ = "client_subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    subscription_id = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=False, index=True)
    gateway_subscription_id = Column(String(128), unique=True, nullable=True)
    plan_type = Column(String(32), nullable=False)
    billing_cycle = Column(String(16), nullable=False)
    active_blueprint_id = Column(String(64), nullable=True)
    status = Column(
        String(24),
        nullable=False,
        default="ACTIVE",
        doc="ACTIVE, PAST_DUE, CANCELLED, EXPIRED",
    )
    current_period_start = Column(DateTime, nullable=False)
    current_period_end = Column(DateTime, nullable=False)
    auto_renew = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_client_sub_status", "client_id", "status"),
    )


class BillingInvoice(Base):
    """GST-compliant advisory invoice record."""
    __tablename__ = "billing_invoices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_number = Column(String(64), unique=True, nullable=False, index=True)
    client_id = Column(String(64), nullable=False, index=True)
    payment_order_id = Column(String(64), nullable=False, unique=True)
    sac_code = Column(String(16), nullable=False, default="998319")
    base_inr = Column(Float, nullable=False)
    cgst_inr = Column(Float, nullable=False)
    sgst_inr = Column(Float, nullable=False)
    igst_inr = Column(Float, nullable=False, default=0.0)
    total_inr = Column(Float, nullable=False)
    sebi_cap_ytd_inr = Column(Float, nullable=False)
    issued_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class ClientBrokerSession(Base):
    """Encrypted OAuth/API broker session token for live BYOB quotes, holdings & execution."""
    __tablename__ = "client_broker_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(String(64), nullable=False, index=True)
    broker = Column(String(32), nullable=False)
    broker_account_id = Column(String(128), nullable=False)
    access_token_enc = Column(Text, nullable=False)
    iv_hex = Column(String(32), nullable=False)
    auth_tag_hex = Column(String(64), nullable=False)
    refresh_token_enc = Column(Text, nullable=True)
    metadata_json = Column(PortableJSON, nullable=True)
    expires_at = Column(DateTime, nullable=False)
    status = Column(String(24), nullable=False, default="ACTIVE")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_client_broker_active", "client_id", "broker", "status"),
    )


class MfdConsentAudit(Base):
    """
    Immutable AMFI 8-year suitability & DPDP consent audit trail for Sikka Mutual Funds.
    Preserved across DPDP account erasure requests where required by statutory rules.
    """
    __tablename__ = "mfd_consent_audit"

    id = Column(Integer, primary_key=True, autoincrement=True)
    audit_id = Column(String(64), unique=True, nullable=False, index=True)
    idempotency_key = Column(String(128), unique=True, nullable=True, index=True)
    email = Column(String(200), nullable=False, index=True)
    name = Column(String(200), nullable=True)
    consent_type = Column(String(64), nullable=False, index=True)
    policy_version = Column(String(32), nullable=False)
    granted = Column(Boolean, nullable=False)
    basket_id = Column(String(64), nullable=True)
    risk_score = Column(Integer, nullable=True)
    suitability_answers = Column(PortableJSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    retention_until = Column(DateTime, nullable=False)

    __table_args__ = (
        Index("ix_mfd_consent_email_type", "email", "consent_type", "created_at"),
    )


class MfdDeletionRequest(Base):
    """
    DPDP Act 2023 account erasure request ledger (7-day completion SLA).
    Tracks purge of non-statutory profile/lead data while preserving AMFI/KYC audit rows.
    """
    __tablename__ = "mfd_deletion_requests"

    id = Column(Integer, primary_key=True, autoincrement=True)
    request_id = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(200), nullable=False, index=True)
    reason = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default="scheduled", index=True)
    requested_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    scheduled_completion_at = Column(DateTime, nullable=False)
    statutory_records_preserved = Column(Boolean, nullable=False, default=True)


class MfdPushToken(Base):
    """Registered Expo push tokens for Sikka Mutual Funds drift alerts."""
    __tablename__ = "mfd_push_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(200), nullable=False, index=True)
    expo_push_token = Column(String(255), unique=True, nullable=False, index=True)
    platform = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class MfdUserProfile(Base):
    """Cross-device synced suitability & matched-basket profile for Sikka Mutual Funds."""
    __tablename__ = "mfd_user_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(200), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=True)
    phone = Column(String(40), nullable=True)
    basket_id = Column(String(64), nullable=False)
    risk_score = Column(Integer, nullable=False)
    horizon_label = Column(String(64), nullable=True)
    sip_inr = Column(Integer, nullable=True)
    lumpsum_inr = Column(Integer, nullable=True)
    goals_json = Column(PortableJSON, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
