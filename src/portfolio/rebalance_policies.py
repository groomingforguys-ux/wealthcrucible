"""
Goal-Based Rebalance Policies (Crucible -> Sikka Wealth)
========================================================
Maps user goals, risk appetite, and investment horizon to:
  - Institutional optimizer method (HRP, Risk Parity, Min Variance, Max Sharpe)
  - Rebalancing trigger policy (DRIFT, SCHEDULED, CASH_FLOW, RISK_BASED, TAX_AWARE)
  - Drift corridor, rebalance cadence, and single-stock / asset-class bounds

All rebalancing remains strictly SEBI RIA non-discretionary: policies compute
proposed restoration or glide-path trades for explicit client confirmation.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path
from typing import Literal

from src.portfolio.crucible_allocator import OptimizationMethod


class RebalanceGoal(str, Enum):
    MAINTAIN = "MAINTAIN"        # Stay aligned to target allocation
    PROTECT = "PROTECT"          # Capital preservation & volatility/drawdown control
    CASH_FLOW = "CASH_FLOW"      # Use new SIP/deposits first before selling
    TAX_AWARE = "TAX_AWARE"      # Harvest Sec 112A LTCG / avoid STCG churn
    GROWTH = "GROWTH"            # Compound high-conviction momentum & quality


class RebalanceMethod(str, Enum):
    SCHEDULED = "SCHEDULED"
    DRIFT = "DRIFT"
    CASH_FLOW = "CASH_FLOW"
    RISK_BASED = "RISK_BASED"
    TAX_AWARE = "TAX_AWARE"


@dataclass(frozen=True)
class PersonalizedPolicy:
    policy_id: str
    goal: RebalanceGoal
    method: RebalanceMethod
    optimizer: OptimizationMethod
    drift_corridor_pct: float
    rebalance_interval_days: int
    max_position_weight: float
    min_position_weight: float
    target_equity_pct: float
    target_debt_pct: float
    target_gold_pct: float
    rationale: str


# Curated Indian equity + defensive ETF universe for the 4th AI Portfolio Maker
_FALLBACK_EQUITY_UNIVERSE: dict[str, dict[str, str]] = {
    # Large-cap Core Quality & Compounders
    "TCS": {"sector": "Information Technology", "style": "QUALITY"},
    "INFY": {"sector": "Information Technology", "style": "QUALITY"},
    "HCLTECH": {"sector": "Information Technology", "style": "QUALITY"},
    "HDFCBANK": {"sector": "Financials", "style": "CORE"},
    "ICICIBANK": {"sector": "Financials", "style": "CORE"},
    "KOTAKBANK": {"sector": "Financials", "style": "QUALITY"},
    "AXISBANK": {"sector": "Financials", "style": "CORE"},
    "BAJFINANCE": {"sector": "Financials", "style": "GROWTH"},
    "RELIANCE": {"sector": "Energy", "style": "CORE"},
    "ITC": {"sector": "FMCG", "style": "DEFENSIVE"},
    "HINDUNILVR": {"sector": "FMCG", "style": "DEFENSIVE"},
    "ASIANPAINT": {"sector": "Consumer", "style": "QUALITY"},
    "BHARTIARTL": {"sector": "Telecom", "style": "GROWTH"},
    "TITAN": {"sector": "Consumer", "style": "GROWTH"},
    "LT": {"sector": "Capital Goods", "style": "CORE"},
    "SUNPHARMA": {"sector": "Healthcare", "style": "DEFENSIVE"},
    "MARUTI": {"sector": "Automobile", "style": "CORE"},
    "BAJAJ-AUTO": {"sector": "Automobile", "style": "CORE"},
    "SHRIRAMFIN": {"sector": "Financials", "style": "GROWTH"},
    # High-conviction Satellite / Momentum
    "TRENT": {"sector": "Consumer", "style": "MOMENTUM"},
    "DIXON": {"sector": "Specialty Tech", "style": "MOMENTUM"},
    "BEL": {"sector": "Capital Goods", "style": "MOMENTUM"},
    "HAL": {"sector": "Capital Goods", "style": "MOMENTUM"},
    "PERSISTENT": {"sector": "Information Technology", "style": "MOMENTUM"},
    "TATAPOWER": {"sector": "Utilities", "style": "GROWTH"},
    # Defensive / Multi-Asset ETFs
    "NIFTYBEES": {"sector": "Index ETF", "style": "CORE"},
    "GOLDBEES": {"sector": "Gold ETF", "style": "HEDGE"},
    "LIQUIDBEES": {"sector": "Liquid Debt ETF", "style": "DEFENSIVE"},
}


def _load_equity_universe_from_spec() -> dict[str, dict[str, str]]:
    spec_path = Path(__file__).resolve().parents[2] / "specs" / "sikka_v1" / "equity_universe_v1.json"
    try:
        if spec_path.exists():
            data = json.loads(spec_path.read_text(encoding="utf-8"))
            loaded: dict[str, dict[str, str]] = {}
            for row in data.get("instruments") or []:
                if row.get("active", True):
                    loaded[str(row["ticker"]).upper()] = {
                        "name": str(row.get("name") or row["ticker"]),
                        "sector": str(row.get("sector") or "Equity"),
                        "style": str(row.get("risk_style") or "CORE"),
                    }
            if loaded:
                return loaded
    except Exception:
        pass
    return dict(_FALLBACK_EQUITY_UNIVERSE)


CUSTOM_EQUITY_UNIVERSE: dict[str, dict[str, str]] = _load_equity_universe_from_spec()


def select_personalized_policy(
    risk_appetite: Literal["CONSERVATIVE", "BALANCED", "AGGRESSIVE"],
    goal: RebalanceGoal = RebalanceGoal.MAINTAIN,
    horizon_years: float = 5.0,
    prefer_tax_harvest: bool = True,
) -> PersonalizedPolicy:
    """
    Select an institutional Crucible optimization + rebalancing policy
    tailored to the client's risk appetite, goal, and time horizon.
    """
    # Horizon glide-path adjustment: shorter horizon caps equity exposure
    if horizon_years < 2.0:
        eq_cap = 35.0
    elif horizon_years < 4.0:
        eq_cap = 60.0
    else:
        eq_cap = 90.0

    if risk_appetite == "CONSERVATIVE" or goal == RebalanceGoal.PROTECT:
        equity_pct = min(45.0, eq_cap)
        gold_pct = 15.0
        debt_pct = round(100.0 - equity_pct - gold_pct, 2)
        return PersonalizedPolicy(
            policy_id="PROTECT_MIN_VAR",
            goal=goal,
            method=RebalanceMethod.RISK_BASED if goal == RebalanceGoal.PROTECT else RebalanceMethod.DRIFT,
            optimizer=OptimizationMethod.MIN_VARIANCE,
            drift_corridor_pct=3.0,
            rebalance_interval_days=30,
            max_position_weight=0.10,
            min_position_weight=0.03,
            target_equity_pct=equity_pct,
            target_debt_pct=debt_pct,
            target_gold_pct=gold_pct,
            rationale=(
                "Minimum-variance optimization with a 3% drift corridor and elevated "
                "debt/gold buffer to cap drawdowns."
            ),
        )

    if risk_appetite == "AGGRESSIVE" or goal == RebalanceGoal.GROWTH:
        equity_pct = min(85.0, eq_cap)
        gold_pct = 5.0
        debt_pct = round(100.0 - equity_pct - gold_pct, 2)
        method = RebalanceMethod.TAX_AWARE if prefer_tax_harvest else RebalanceMethod.DRIFT
        return PersonalizedPolicy(
            policy_id="GROWTH_MAX_SHARPE",
            goal=goal,
            method=method,
            optimizer=OptimizationMethod.MAX_SHARPE,
            drift_corridor_pct=5.0,
            rebalance_interval_days=14,
            max_position_weight=0.15,
            min_position_weight=0.04,
            target_equity_pct=equity_pct,
            target_debt_pct=debt_pct,
            target_gold_pct=gold_pct,
            rationale=(
                "Max-Sharpe tangency optimization (Rf=6.5% India G-Sec) with 14-day review "
                "and 5% drift corridor for concentrated compounding."
            ),
        )

    # Balanced / Cash-flow / Tax-aware default
    equity_pct = min(70.0, eq_cap)
    gold_pct = 10.0
    debt_pct = round(100.0 - equity_pct - gold_pct, 2)
    if goal == RebalanceGoal.CASH_FLOW:
        method = RebalanceMethod.CASH_FLOW
        optimizer = OptimizationMethod.RISK_PARITY
    elif goal == RebalanceGoal.TAX_AWARE or prefer_tax_harvest:
        method = RebalanceMethod.TAX_AWARE
        optimizer = OptimizationMethod.HRP
    else:
        method = RebalanceMethod.DRIFT
        optimizer = OptimizationMethod.HRP

    return PersonalizedPolicy(
        policy_id=f"{goal.value}_{optimizer.value}",
        goal=goal,
        method=method,
        optimizer=optimizer,
        drift_corridor_pct=4.0,
        rebalance_interval_days=30,
        max_position_weight=0.12,
        min_position_weight=0.03,
        target_equity_pct=equity_pct,
        target_debt_pct=debt_pct,
        target_gold_pct=gold_pct,
        rationale=(
            f"{optimizer.value} diversification paired with {method.value} rebalancing "
            f"(±4% drift band, monthly cadence) for balanced risk-adjusted growth."
        ),
    )
