"""
Personalization Domain Schemas & Models
========================================
Pydantic schemas for client accounts, FIFO tax lots, institutional constraints,
and broker-ready rebalancing proposals under SEBI RA regulations.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class RiskProfile(str, Enum):
    CONSERVATIVE = "CONSERVATIVE"
    BALANCED = "BALANCED"
    AGGRESSIVE = "AGGRESSIVE"


class CapitalBand(str, Enum):
    MICRO = "MICRO"          # < ₹1.5 Lakhs (ETF-core required)
    EMERGING = "EMERGING"    # ₹1.5L - ₹5L (Condensed 10-12 scrips)
    AFFLUENT = "AFFLUENT"    # ₹5L - ₹25L (Full direct index 25-30 scrips)
    HNI = "HNI"              # > ₹25L (Deep tax overlay & ESOP custom)


class ConstraintType(str, Enum):
    EXCLUDE_BUY = "EXCLUDE_BUY"                  # Never buy this stock (e.g. ESG, negative list)
    LOCK_SELL = "LOCK_SELL"                      # Never sell (promoter lock-in, long-term heirloom)
    HELD_AWAY_EXPOSURE = "HELD_AWAY_EXPOSURE"    # Unmanaged holdings (e.g. ₹20L employer ESOP)
    MAX_WEIGHT = "MAX_WEIGHT"                    # Custom cap lower than global 10%


class TaxLot(BaseModel):
    """
    Individual tax lot for a scrip, maintaining strict FIFO order.
    Mandated by Section 45(2A) of the Indian Income Tax Act.
    """
    lot_id: str
    ticker: str
    quantity: int = Field(gt=0)
    purchase_price: float = Field(gt=0.0)
    purchase_date: date
    source: Literal["TRADE_FILL", "CAS_IMPORT", "MANUAL"] = "TRADE_FILL"
    is_exhausted: bool = False

    @property
    def holding_days(self) -> int:
        return (date.today() - self.purchase_date).days

    @property
    def is_ltcg(self) -> bool:
        # > 365 days = LTCG in Indian listed equity
        return self.holding_days > 365

    def unrealized_pnl(self, current_price: float) -> float:
        return (current_price - self.purchase_price) * self.quantity

    def unrealized_pnl_pct(self, current_price: float) -> float:
        return ((current_price / self.purchase_price) - 1.0) * 100.0


class ClientConstraint(BaseModel):
    """Institutional overlay constraints set by or for the client."""
    constraint_type: ConstraintType
    ticker: str | None = None
    sector: str | None = None
    held_away_value_inr: float = 0.0
    max_weight_cap: float | None = None
    reason: str = Field(description="Audit reason for suitability logging")


class ClientProfile(BaseModel):
    """
    Complete state representation of an advised client.
    """
    client_id: str
    risk_profile: RiskProfile = RiskProfile.BALANCED
    capital_band: CapitalBand = CapitalBand.AFFLUENT
    portfolio_value: float = Field(gt=0.0)
    cash_balance: float = 0.0

    # Current demat state
    holdings: dict[str, int] = Field(default_factory=dict)  # ticker -> integer shares
    tax_lots: list[TaxLot] = Field(default_factory=list)

    # Personalization rules
    constraints: list[ClientConstraint] = Field(default_factory=list)
    ltcg_exemption_used_ytd: float = 0.0  # Annual ₹1.25L exemption tracker (Section 112A)

    # Preferences & Governance
    drift_threshold_pct: float = 6.0
    min_trade_size_inr: float = 1000.0
    broker: Literal["DHAN", "ANGEL_ONE", "ZERODHA", "SMALLCASE"] = "DHAN"

    @property
    def excluded_tickers(self) -> set[str]:
        return {
            c.ticker for c in self.constraints
            if c.constraint_type == ConstraintType.EXCLUDE_BUY and c.ticker
        }

    @property
    def locked_sell_tickers(self) -> set[str]:
        return {
            c.ticker for c in self.constraints
            if c.constraint_type == ConstraintType.LOCK_SELL and c.ticker
        }

    @property
    def held_away_sector_exposures(self) -> dict[str, float]:
        """Map of sector -> total INR held away outside the portfolio."""
        res: dict[str, float] = {}
        for c in self.constraints:
            if c.constraint_type == ConstraintType.HELD_AWAY_EXPOSURE and c.sector:
                res[c.sector] = res.get(c.sector, 0.0) + c.held_away_value_inr
        return res


class ProposedTrade(BaseModel):
    """Individual trade order inside a 1-tap rebalancing proposal."""
    ticker: str
    side: Literal["BUY", "SELL"]
    shares: int = Field(gt=0)
    price: float
    trade_value: float
    estimated_costs: float
    estimated_tax_savings: float = 0.0
    reason: str


class RebalanceProposal(BaseModel):
    """
    SEBI RA research recommendation payload presented to the client for 1-tap approval.
    """
    proposal_id: str
    client_id: str
    model_tier: str
    model_version_id: str
    drift_pct: float
    proposed_trades: list[ProposedTrade]
    total_sell_value: float
    total_buy_value: float
    total_friction_inr: float
    net_tax_impact_inr: float
    residual_cash_inr: float
    suitability_rationale: str
    broker_payload: dict[str, Any]
    hash_signature: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    @staticmethod
    def generate_hash(client_id: str, trades: list[ProposedTrade], timestamp: str) -> str:
        """Create SHA-256 tamper-proof signature for regulatory audit compliance."""
        payload_str = f"{client_id}|{timestamp}|" + "|".join(
            f"{t.ticker}:{t.side}:{t.shares}@{t.price}" for t in trades
        )
        return hashlib.sha256(payload_str.encode()).hexdigest()
