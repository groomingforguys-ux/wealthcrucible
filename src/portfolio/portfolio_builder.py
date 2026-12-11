"""
Portfolio Builder Module
========================
Deterministic portfolio construction from user profile JSON.
Maps risk appetite + horizon to base basket (Conservative/Balanced/Aggressive)
and outputs exact target weights, rupee amounts, and SIP splits.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field, field_validator


# ──────────────────────────────────────────────────────────────────────────────
# Pydantic Request / Response Models
# ──────────────────────────────────────────────────────────────────────────────

class PortfolioBuildRequest(BaseModel):
    """User profile input for portfolio construction."""
    goal: str = Field(..., description="Investment goal label (e.g., 'retirement', 'wealth_creation')")
    horizon_years: int = Field(..., ge=1, le=40, description="Investment horizon in years")
    risk_appetite: Literal["conservative", "moderate", "aggressive"] = Field(
        ..., description="Risk appetite category"
    )
    lump_sum: float = Field(..., ge=0, description="One-time lump sum capital in INR")
    monthly_sip: float = Field(..., ge=0, description="Monthly SIP amount in INR")

    @field_validator("goal")
    @classmethod
    def _goal_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("goal cannot be empty")
        return v.strip().lower()


class SleeveAllocation(BaseModel):
    """Individual sleeve (asset class) allocation."""
    sleeve: str
    target_weight_pct: float
    lump_sum_inr: float
    monthly_sip_inr: float


class PortfolioBuildResponse(BaseModel):
    """Complete portfolio build output."""
    base_basket: Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"]
    horizon_adjustment: str
    equity_pct: float
    debt_pct: float
    gold_pct: float
    total_capital_inr: float
    total_monthly_sip_inr: float
    sleeves: list[SleeveAllocation]
    disclaimer: str


# ──────────────────────────────────────────────────────────────────────────────
# Core Allocation Logic (Deterministic, No External Dependencies)
# ──────────────────────────────────────────────────────────────────────────────

# Base basket definitions (equity/debt/gold %) - aligned with baskets_config.py
BASE_BASKETS: dict[str, dict[str, float]] = {
    "CONSERVATIVE": {"equity": 35.0, "debt": 60.0, "gold": 5.0},
    "BALANCED": {"equity": 55.0, "debt": 40.0, "gold": 5.0},
    "AGGRESSIVE": {"equity": 80.0, "debt": 15.0, "gold": 5.0},
}

# Sub-sleeve breakdown within each major asset class
SLEEVE_DEFINITIONS: dict[str, dict[str, float]] = {
    # Equity sub-sleeves
    "large_cap": {"equity": 0.40},
    "mid_cap": {"equity": 0.25},
    "small_cap": {"equity": 0.15},
    "flexi_cap": {"equity": 0.10},
    "international": {"equity": 0.10},
    # Debt sub-sleeves
    "short_duration": {"debt": 0.50},
    "corporate_bond": {"debt": 0.30},
    "gilt": {"debt": 0.20},
    # Gold sub-sleeve
    "gold_etf": {"gold": 1.0},
}

# Ticker mapping for each sleeve (for execution layer)
SLEEVE_TICKERS: dict[str, list[str]] = {
    "large_cap": ["HDFC Flexicap Fund - Direct Growth", "ICICI Pru Bluechip Fund - Direct Growth"],
    "mid_cap": ["Invesco India Mid Cap Fund - Direct Growth", "Axis Midcap Fund - Direct Growth"],
    "small_cap": ["Bandhan Small Cap Fund - Direct Growth", "Nippon India Small Cap Fund - Direct Growth"],
    "flexi_cap": ["Parag Parikh Flexi Cap Fund - Direct Growth", "UTI Flexi Cap Fund - Direct Growth"],
    "international": ["Motilal Oswal Nasdaq 100 FOF - Direct Growth", "Franklin India Feeder Franklin US Opportunities - Direct Growth"],
    "short_duration": ["HDFC Short Term Debt Fund - Direct Growth", "ICICI Pru Short Term Fund - Direct Growth"],
    "corporate_bond": ["Bharat Bond ETF April 2032", "ICICI Pru Corporate Bond Fund - Direct Growth"],
    "gilt": ["SBI Magnum Gilt Fund - Direct Growth", "HDFC Gilt Fund - Direct Growth"],
    "gold_etf": ["GOLDBEES", "Nippon India ETF Gold BeES"],
}


def map_risk_to_base_basket(risk_appetite: str) -> Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"]:
    """Map risk appetite string to base basket."""
    mapping = {
        "conservative": "CONSERVATIVE",
        "moderate": "BALANCED",
        "aggressive": "AGGRESSIVE",
    }
    return mapping[risk_appetite.lower()]


def apply_horizon_adjustment(
    base_basket: Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"],
    horizon_years: int,
) -> tuple[dict[str, float], str]:
    """
    Adjust equity/debt tilt based on horizon.
    Returns (adjusted_weights, adjustment_description).
    """
    weights = BASE_BASKETS[base_basket].copy()
    adjustment_notes = []

    if horizon_years <= 3:
        # Short horizon: reduce equity, increase debt
        equity_reduction = min(15.0, weights["equity"] * 0.3)
        weights["equity"] -= equity_reduction
        weights["debt"] += equity_reduction
        adjustment_notes.append(f"Short horizon ({horizon_years}Y): equity reduced by {equity_reduction:.0f}%")
    elif horizon_years <= 7:
        # Medium horizon: slight equity boost for BALANCED/AGGRESSIVE
        if base_basket in ("BALANCED", "AGGRESSIVE"):
            equity_boost = min(5.0, weights["debt"] * 0.1)
            weights["equity"] += equity_boost
            weights["debt"] -= equity_boost
            adjustment_notes.append(f"Medium horizon ({horizon_years}Y): equity boosted by {equity_boost:.0f}%")
    else:
        # Long horizon (7+): full equity allocation per base basket
        if base_basket == "CONSERVATIVE":
            equity_boost = min(10.0, weights["debt"] * 0.15)
            weights["equity"] += equity_boost
            weights["debt"] -= equity_boost
            adjustment_notes.append(f"Long horizon ({horizon_years}Y): conservative equity boosted by {equity_boost:.0f}%")

    # Normalize to 100%
    total = weights["equity"] + weights["debt"] + weights["gold"]
    weights = {k: round(v / total * 100, 2) for k, v in weights.items()}

    desc = "; ".join(adjustment_notes) if adjustment_notes else "No horizon adjustment applied"
    return weights, desc


def compute_sleeve_weights(
    equity_pct: float,
    debt_pct: float,
    gold_pct: float,
) -> dict[str, float]:
    """Compute individual sleeve weights from major asset class weights."""
    sleeves = {}

    # Equity sleeves
    for sleeve, mapping in SLEEVE_DEFINITIONS.items():
        if "equity" in mapping:
            sleeves[sleeve] = round(equity_pct * mapping["equity"], 2)
        elif "debt" in mapping:
            sleeves[sleeve] = round(debt_pct * mapping["debt"], 2)
        elif "gold" in mapping:
            sleeves[sleeve] = round(gold_pct * mapping["gold"], 2)

    # Normalize sleeves to sum to 100%
    total = sum(sleeves.values())
    if total > 0:
        sleeves = {k: round(v / total * 100, 2) for k, v in sleeves.items()}

    return sleeves


def build_portfolio(request: PortfolioBuildRequest) -> PortfolioBuildResponse:
    """
    Main entry point: build portfolio from user profile.
    Deterministic, no external calls, no randomness.
    """
    # Step 1: Map risk appetite to base basket
    base_basket = map_risk_to_base_basket(request.risk_appetite)

    # Step 2: Apply horizon adjustment
    adjusted_weights, horizon_adj_desc = apply_horizon_adjustment(base_basket, request.horizon_years)

    equity_pct = adjusted_weights["equity"]
    debt_pct = adjusted_weights["debt"]
    gold_pct = adjusted_weights["gold"]

    # Step 3: Compute sleeve-level weights
    sleeve_weights = compute_sleeve_weights(equity_pct, debt_pct, gold_pct)

    # Step 4: Compute rupee allocations
    total_capital = request.lump_sum
    total_sip = request.monthly_sip

    sleeves = []
    for sleeve_name, weight_pct in sorted(sleeve_weights.items(), key=lambda x: -x[1]):
        lump_sum_inr = round(total_capital * weight_pct / 100, 2)
        sip_inr = round(total_sip * weight_pct / 100, 2)
        sleeves.append(SleeveAllocation(
            sleeve=sleeve_name,
            target_weight_pct=weight_pct,
            lump_sum_inr=lump_sum_inr,
            monthly_sip_inr=sip_inr,
        ))

    return PortfolioBuildResponse(
        base_basket=base_basket,
        horizon_adjustment=horizon_adj_desc,
        equity_pct=equity_pct,
        debt_pct=debt_pct,
        gold_pct=gold_pct,
        total_capital_inr=total_capital,
        total_monthly_sip_inr=total_sip,
        sleeves=sleeves,
        disclaimer=(
            "This is a model portfolio for research subscription under SEBI RA framework. "
            "Execution is non-discretionary and performed directly by the client in their own Demat. "
            "Past performance is not indicative of future results. "
            "Consult a SEBI-registered Investment Adviser before investing."
        ),
    )


# ──────────────────────────────────────────────────────────────────────────────
# FastAPI Endpoint
# ──────────────────────────────────────────────────────────────────────────────

def create_portfolio_build_router() -> "APIRouter":
    """Create FastAPI router with POST /api/v1/portfolio/build endpoint."""
    from fastapi import APIRouter, HTTPException

    router = APIRouter(prefix="/api/v1", tags=["portfolio-builder"])

    @router.post("/portfolio/build", response_model=PortfolioBuildResponse)
    def build_portfolio_endpoint(request: PortfolioBuildRequest) -> PortfolioBuildResponse:
        """
        Build a deterministic portfolio from user profile.

        Input:
        {
            "goal": "retirement",
            "horizon_years": 10,
            "risk_appetite": "moderate",
            "lump_sum": 1000000,
            "monthly_sip": 50000
        }

        Output:
        - base_basket: CONSERVATIVE | BALANCED | AGGRESSIVE
        - equity/debt/gold % after horizon adjustment
        - sleeve-level target weights, lump_sum INR, monthly SIP INR
        """
        try:
            return build_portfolio(request)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Portfolio build failed: {exc}") from exc

    return router


# ──────────────────────────────────────────────────────────────────────────────
# CLI / Direct Module Test
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import json

    # Test cases
    test_cases = [
        {
            "goal": "emergency_fund",
            "horizon_years": 2,
            "risk_appetite": "conservative",
            "lump_sum": 5_00_000,
            "monthly_sip": 25_000,
        },
        {
            "goal": "wealth_creation",
            "horizon_years": 10,
            "risk_appetite": "moderate",
            "lump_sum": 25_00_000,
            "monthly_sip": 1_00_000,
        },
        {
            "goal": "retirement",
            "horizon_years": 25,
            "risk_appetite": "aggressive",
            "lump_sum": 10_00_000,
            "monthly_sip": 2_00_000,
        },
    ]

    for i, tc in enumerate(test_cases, 1):
        req = PortfolioBuildRequest(**tc)
        resp = build_portfolio(req)
        print(f"\n=== Test Case {i}: {tc['goal'].upper()} ({tc['risk_appetite']}, {tc['horizon_years']}Y) ===")
        print(f"Base Basket: {resp.base_basket}")
        print(f"Horizon Adj: {resp.horizon_adjustment}")
        print(f"Equity: {resp.equity_pct}% | Debt: {resp.debt_pct}% | Gold: {resp.gold_pct}%")
        print(f"Total Capital: INR {resp.total_capital_inr:,.2f} | Monthly SIP: INR {resp.total_monthly_sip_inr:,.2f}")
        print("\nSleeve Allocations:")
        for s in resp.sleeves:
            print(f"  {s.sleeve:20s} | {s.target_weight_pct:6.2f}% | Lump: INR {s.lump_sum_inr:>12,.2f} | SIP: INR {s.monthly_sip_inr:>10,.2f}")
        print(f"\nDisclaimer: {resp.disclaimer}")