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
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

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
    factor_weights_used = Column(JSONB, nullable=True)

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
    triage_result = Column(JSONB, nullable=True)
    passes_triage = Column(Boolean, nullable=True)

    # Debate outputs
    bull_case = Column(JSONB, nullable=True)
    bear_case = Column(JSONB, nullable=True)
    forensic_result = Column(JSONB, nullable=True)
    conviction = Column(JSONB, nullable=True)

    # Verification
    verification_result = Column(JSONB, nullable=True)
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
    factor_weights_used = Column(JSONB, nullable=True)

    # Agent layer
    bull_confidence = Column(Integer, nullable=True)
    bear_confidence = Column(Integer, nullable=True)
    forensic_severity = Column(String(20), nullable=True)
    conviction_score = Column(Integer, nullable=True)
    judge_rationale = Column(Text, nullable=True)
    dissenting_opinion = Column(Text, nullable=True)

    # Verification
    all_quotes_verified = Column(Boolean, nullable=True)
    verification_failures = Column(JSONB, nullable=True)

    # Portfolio optimizer
    pre_optimization_weight = Column(Float, nullable=True)
    post_optimization_weight = Column(Float, nullable=True)
    optimizer_constraints_binding = Column(JSONB, nullable=True)

    # Risk
    risk_overrides_applied = Column(JSONB, nullable=True)
    drawdown_at_decision_pct = Column(Float, nullable=True)

    __table_args__ = (
        Index("ix_decision_basket_date", "basket", "timestamp"),
    )
