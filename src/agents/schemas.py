"""
Agent Output Schemas — Zero-Hallucination Enforcement
=====================================================
Every agent in the Investment Committee MUST output data conforming to
one of these Pydantic models. Free-text responses are rejected.

Key anti-hallucination features:
  1. exact_supporting_quotes — verified against source text post-inference
  2. Literal enums — LLM cannot invent new categories
  3. Field constraints (ge, le, max_length) — bounds on every value
  4. NULL_DATA sentinel — agent must explicitly declare missing data
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


# =============================================================================
# Sentinel for missing data (agent cannot guess — must declare)
# =============================================================================
NULL = "NULL_DATA"


# =============================================================================
# Stage 1: Triage Result (GPT-4o-mini, ~1 second per stock)
# =============================================================================

class TriageResult(BaseModel):
    """Quick pass/fail screening. No deep analysis — just a gate."""

    ticker: str
    passes_nlp_screen: bool
    reason: str = Field(max_length=200)
    red_flags_detected: int = Field(ge=0, le=10)
    confidence: int = Field(ge=0, le=100)


# =============================================================================
# Stage 2: Full Agent Debate Outputs
# =============================================================================

class BullCaseResult(BaseModel):
    """Output from the Growth Analyst agent (finds the bull case)."""

    ticker: str
    revenue_acceleration: bool
    revenue_growth_quote: str = Field(
        description="Verbatim quote from transcript supporting revenue claim. "
        "Must be exact substring of source text. Use NULL_DATA if not found."
    )
    order_book_trend: Literal["EXPANDING", "STABLE", "CONTRACTING", "NULL_DATA"]
    capacity_utilization_pct: float | None = Field(
        default=None, ge=0, le=100,
        description="From transcript only. None if not mentioned."
    )
    market_share_trend: Literal["GAINING", "STABLE", "LOSING", "NULL_DATA"]
    bull_thesis_summary: str = Field(max_length=500)
    exact_supporting_quotes: list[str] = Field(
        default_factory=list,
        description="List of verbatim quotes. Each MUST be a substring of source text."
    )
    confidence: int = Field(ge=0, le=100)


class BearCaseResult(BaseModel):
    """Output from the Credit & Risk Officer agent (destroys the bull case)."""

    ticker: str
    debt_maturity_risk: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL", "NULL_DATA"]
    raw_material_cost_trend: Literal["RISING", "STABLE", "FALLING", "NULL_DATA"]
    currency_exposure_flag: bool
    promoter_pledge_risk: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL", "NULL_DATA"]
    working_capital_stress: bool
    bear_thesis_summary: str = Field(max_length=500)
    exact_supporting_quotes: list[str] = Field(
        default_factory=list,
        description="List of verbatim quotes. Each MUST be a substring of source text."
    )
    confidence: int = Field(ge=0, le=100)


# =============================================================================
# Deception Taxonomy Labels
# =============================================================================
DeceptionLabel = Literal[
    "WORKING_CAPITAL_STRESS",
    "CAPEX_DEFERRAL",
    "AUDITOR_FRICTION",
    "PROMOTER_DILUTION",
    "RELATED_PARTY_TUNNELING",
    "REVENUE_RECOGNITION_PULL",
    "SUBSIDIARY_BLACK_HOLE",
    "NONE_DETECTED",
]


class ForensicAuditResult(BaseModel):
    """Output from the Forensic Auditor agent (detects accounting fraud)."""

    ticker: str
    auditor_resignation_detected: bool
    depreciation_method_change: bool
    related_party_anomaly: bool
    management_evasion_detected: bool
    cash_flow_profit_divergence: bool = Field(
        description="True if operating cash flow is significantly lower than reported profit."
    )
    risk_severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    deception_labels: list[DeceptionLabel] = Field(default_factory=list)
    exact_supporting_quotes: list[str] = Field(
        default_factory=list,
        description="Verbatim quotes from source text supporting each finding."
    )


# =============================================================================
# Round 2: Rebuttal (Bull responds to Bear's objections)
# =============================================================================

class RebuttalResult(BaseModel):
    """
    Output from the Growth Analyst's rebuttal to the Bear case.

    Round 2 of the 3-round debate structure:
      Round 1: Thesis   (Bull + Bear independently analyze)
      Round 2: Rebuttal (Bull sees Bear's objections and counter-argues)
      Round 3: Verdict  (Judge synthesizes all evidence)
    """

    ticker: str
    concedes_bear_points: list[str] = Field(
        default_factory=list,
        description="Bear objections the bull analyst AGREES with. Intellectual honesty.",
    )
    counter_arguments: list[str] = Field(
        default_factory=list,
        description="Specific rebuttals to Bear's weak or incorrect claims.",
    )
    revised_confidence: int = Field(
        ge=0, le=100,
        description="Bull confidence AFTER considering the bear case. Must be <= original confidence.",
    )
    strongest_surviving_thesis: str = Field(
        max_length=500,
        description="The single strongest bull argument that survives the bear attack.",
    )
    exact_supporting_quotes: list[str] = Field(
        default_factory=list,
        description="New verbatim quotes supporting the rebuttal points.",
    )


# =============================================================================
# Stage 3: Judge Output (Final Conviction)
# =============================================================================

class ConvictionScore(BaseModel):
    """Output from the Portfolio Manager / Judge agent."""

    ticker: str
    conviction: int = Field(ge=0, le=100)
    position_size_suggestion_pct: float = Field(
        ge=0, le=10,
        description="Suggested position size as % of basket. "
        "This is an INPUT to the portfolio optimizer, not the final weight."
    )
    target_basket: Literal["SHIELD", "CORE", "EDGE", "NONE"]
    rationale: str = Field(max_length=1000)
    dissenting_opinion: str = Field(
        max_length=500,
        description="The strongest counter-argument against this position."
    )
    key_risk: str = Field(max_length=300)
    catalyst: str = Field(
        max_length=300,
        description="The most likely near-term event that would move the stock."
    )


# =============================================================================
# Verification Agent
# =============================================================================

class QuoteVerification(BaseModel):
    """Result of verifying a single quote against source text."""

    quote: str
    found_in_source: bool
    similarity_score: float = Field(
        ge=0, le=1.0,
        description="1.0 = exact match, <0.85 = likely hallucination"
    )


class VerificationResult(BaseModel):
    """Output from the Verification Agent — cross-checks all quotes."""

    ticker: str
    all_quotes_verified: bool
    total_quotes_checked: int = Field(ge=0)
    failed_quotes: list[QuoteVerification] = Field(default_factory=list)
    verdict: Literal["APPROVED", "REJECTED", "PARTIAL"]


# =============================================================================
# Decision Audit Log (immutable record for every basket change)
# =============================================================================

class DecisionAuditLog(BaseModel):
    """
    Append-only audit record for every investment decision.
    This is your legal defense, subscriber transparency layer,
    and performance attribution data source — all in one.
    """

    decision_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    basket: Literal["SHIELD", "CORE", "EDGE"]
    ticker: str
    action: Literal["BUY", "SELL", "HOLD", "REDUCE", "INCREASE"]

    # Quant layer
    composite_score: float
    regime_adjusted_score: float
    active_regime: str
    factor_weights_used: dict[str, float]

    # Agent layer
    bull_confidence: int
    bear_confidence: int
    forensic_severity: str
    conviction_score: int
    judge_rationale: str
    dissenting_opinion: str

    # Verification
    all_quotes_verified: bool
    verification_failures: list[str] = Field(default_factory=list)

    # Portfolio optimizer
    pre_optimization_weight: float
    post_optimization_weight: float
    optimizer_constraints_binding: list[str] = Field(default_factory=list)

    # Risk management
    risk_overrides_applied: list[str] = Field(default_factory=list)
    drawdown_at_decision_pct: float
