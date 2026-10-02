"""
SEBI RIA suitability scorer (IA Regulations 16 & 17).
=====================================================
Capacity and tolerance are scored independently. The assigned risk profile
is the lower of the two. Hard gates then cap risk for short horizon,
inadequate emergency reserves, and novice knowledge.

No LLM. No promised returns. Output is a documented assessment for
5-year retention under the IA record-keeping rules.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, Field

from src.personalization.models import CapitalBand, RiskProfile

AgeBand = Literal["UNDER_35", "35_50", "51_60", "OVER_60"]
IncomeTier = Literal["< ₹25 Lakhs", "₹25L – ₹50L", "₹50L – ₹1 Crore", "₹1 Crore+"]
BufferBand = Literal["YES_6M", "PARTIAL_3M", "MINIMAL"]
HorizonBand = Literal["1_3Y", "3_7Y", "7Y_PLUS"]
ReflexBand = Literal["DEFENSIVE", "BALANCED", "AGGRESSIVE"]
ObjectiveBand = Literal["PRESERVE", "INCOME", "GROWTH", "MAX_GROWTH"]
KnowledgeBand = Literal["NOVICE", "INTERMEDIATE", "EXPERIENCED"]
DependentsBand = Literal["NONE", "SOME", "HIGH"]

AGE_CAPACITY: dict[str, float] = {
    "UNDER_35": 8.0,
    "35_50": 6.0,
    "51_60": 4.0,
    "OVER_60": 2.0,
}
INCOME_CAPACITY: dict[str, float] = {
    "< ₹25 Lakhs": 3.0,
    "₹25L – ₹50L": 5.0,
    "₹50L – ₹1 Crore": 7.0,
    "₹1 Crore+": 9.0,
}
BUFFER_CAPACITY: dict[str, float] = {
    "YES_6M": 8.0,
    "PARTIAL_3M": 5.0,
    "MINIMAL": 1.0,
}
DEPENDENTS_CAPACITY: dict[str, float] = {
    "NONE": 8.0,
    "SOME": 5.0,
    "HIGH": 2.0,
}
KNOWLEDGE_CAPACITY: dict[str, float] = {
    "NOVICE": 3.0,
    "INTERMEDIATE": 6.0,
    "EXPERIENCED": 8.0,
}
HORIZON_TOLERANCE: dict[str, float] = {
    "1_3Y": 2.0,
    "3_7Y": 6.0,
    "7Y_PLUS": 9.0,
}
REFLEX_TOLERANCE: dict[str, float] = {
    "DEFENSIVE": 2.0,
    "BALANCED": 6.0,
    "AGGRESSIVE": 9.0,
}
OBJECTIVE_TOLERANCE: dict[str, float] = {
    "PRESERVE": 2.0,
    "INCOME": 4.0,
    "GROWTH": 7.0,
    "MAX_GROWTH": 9.0,
}

RISK_ORDINAL = {
    RiskProfile.CONSERVATIVE: 0,
    RiskProfile.BALANCED: 1,
    RiskProfile.AGGRESSIVE: 2,
}
ORDINAL_RISK = {v: k for k, v in RISK_ORDINAL.items()}

BASKET_FOR_RISK = {
    RiskProfile.CONSERVATIVE: "SHIELD",
    RiskProfile.BALANCED: "CORE",
    RiskProfile.AGGRESSIVE: "EDGE",
}

ALLOCATION_FOR_RISK: dict[RiskProfile, dict[str, float]] = {
    RiskProfile.CONSERVATIVE: {
        "equity_pct": 45.0,
        "core_pct": 45.0,
        "satellite_pct": 0.0,
        "debt_pct": 40.0,
        "gold_pct": 15.0,
    },
    RiskProfile.BALANCED: {
        "equity_pct": 70.0,
        "core_pct": 70.0,
        "satellite_pct": 0.0,
        "debt_pct": 20.0,
        "gold_pct": 10.0,
    },
    RiskProfile.AGGRESSIVE: {
        "equity_pct": 85.0,
        "core_pct": 0.0,
        "satellite_pct": 85.0,
        "debt_pct": 10.0,
        "gold_pct": 5.0,
    },
}

MANDATE_COPY = {
    RiskProfile.CONSERVATIVE: {
        "title": "Sapt SHIELD · Capital Preservation Mandate",
        "desc": (
            "Assigned because capacity or tolerance is conservative under SEBI IA "
            "suitability rules. Equity is the SHIELD published sleeve only. "
            "Debt and gold sit outside the equity optimizer as liquidity buffers."
        ),
    },
    RiskProfile.BALANCED: {
        "title": "Sapt CORE · Balanced Compounding Mandate",
        "desc": (
            "Assigned because both capacity and tolerance support a balanced "
            "equity sleeve. CORE is the published model; debt and gold remain "
            "as the non-equity buffer required by the risk profile."
        ),
    },
    RiskProfile.AGGRESSIVE: {
        "title": "Sapt EDGE · Growth Overlay Mandate",
        "desc": (
            "Assigned only after capacity and tolerance both cleared aggressive "
            "gates. EDGE is a concentrated published sleeve. Drawdowns of the "
            "published model have historically exceeded 20% and are not capped."
        ),
    },
}


class SuitabilityAnswers(BaseModel):
    capital: float = Field(gt=0)
    annual_income_tier: IncomeTier = "₹25L – ₹50L"
    age_band: AgeBand = "35_50"
    emergency_buffer: BufferBand = "YES_6M"
    investment_horizon: HorizonBand = "3_7Y"
    investment_objective: ObjectiveBand = "GROWTH"
    investment_knowledge: KnowledgeBand = "INTERMEDIATE"
    dependents: DependentsBand = "SOME"
    loss_scenario_reflex: ReflexBand = "BALANCED"
    excluded_sectors: list[str] = Field(default_factory=list)
    excluded_tickers: list[str] = Field(default_factory=list)
    tax_regime: Literal["NEW", "OLD"] = "NEW"
    broker: str = "ZERODHA"
    client_consent: bool = False


class SuitabilityResult(BaseModel):
    risk_profile: RiskProfile
    assigned_basket: str
    capital_band: CapitalBand
    capacity_score: float
    tolerance_score: float
    capacity_band: RiskProfile
    tolerance_band: RiskProfile
    gates_applied: list[str]
    allocation: dict[str, float]
    mandate_title: str
    mandate_desc: str
    rationale: str
    answers_hash: str
    review_due_on: date
    retention_until: date
    answers: dict


def capital_band_for(capital: float) -> CapitalBand:
    if capital < 150_000:
        return CapitalBand.MICRO
    if capital < 500_000:
        return CapitalBand.EMERGING
    if capital < 2_500_000:
        return CapitalBand.AFFLUENT
    return CapitalBand.HNI


def _band_from_score(score: float) -> RiskProfile:
    if score < 4.0:
        return RiskProfile.CONSERVATIVE
    if score < 7.0:
        return RiskProfile.BALANCED
    return RiskProfile.AGGRESSIVE


def _mean(values: list[float]) -> float:
    return round(sum(values) / len(values), 2)


def _answers_hash(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def score_suitability(answers: SuitabilityAnswers, as_of: date | None = None) -> SuitabilityResult:
    """Score SEBI IA Reg 16/17 suitability. Final risk is min(capacity, tolerance)."""
    as_of = as_of or date.today()
    payload = answers.model_dump()

    capacity_score = _mean([
        AGE_CAPACITY[answers.age_band],
        INCOME_CAPACITY[answers.annual_income_tier],
        BUFFER_CAPACITY[answers.emergency_buffer],
        DEPENDENTS_CAPACITY[answers.dependents],
        KNOWLEDGE_CAPACITY[answers.investment_knowledge],
    ])
    tolerance_score = _mean([
        HORIZON_TOLERANCE[answers.investment_horizon],
        REFLEX_TOLERANCE[answers.loss_scenario_reflex],
        OBJECTIVE_TOLERANCE[answers.investment_objective],
    ])

    capacity_band = _band_from_score(capacity_score)
    tolerance_band = _band_from_score(tolerance_score)
    assigned = ORDINAL_RISK[min(RISK_ORDINAL[capacity_band], RISK_ORDINAL[tolerance_band])]
    gates: list[str] = []

    if answers.investment_horizon == "1_3Y" and assigned != RiskProfile.CONSERVATIVE:
        assigned = RiskProfile.CONSERVATIVE
        gates.append("HORIZON_1_3Y_MAX_CONSERVATIVE")

    if answers.emergency_buffer == "MINIMAL" and RISK_ORDINAL[assigned] > 0:
        assigned = RiskProfile.CONSERVATIVE
        gates.append("EMERGENCY_BUFFER_MINIMAL_MAX_CONSERVATIVE")

    if (
        answers.investment_knowledge == "NOVICE"
        and assigned == RiskProfile.AGGRESSIVE
    ):
        assigned = RiskProfile.BALANCED
        gates.append("NOVICE_KNOWLEDGE_MAX_BALANCED")

    if answers.age_band == "OVER_60" and assigned == RiskProfile.AGGRESSIVE:
        assigned = RiskProfile.BALANCED
        gates.append("AGE_OVER_60_MAX_BALANCED")

    allocation = dict(ALLOCATION_FOR_RISK[assigned])
    copy = MANDATE_COPY[assigned]
    review_due = as_of + timedelta(days=365)
    retention_until = as_of + timedelta(days=365 * 5)

    rationale = (
        f"SEBI IA Regulations 16 and 17 suitability assessment dated {as_of.isoformat()}. "
        f"Capacity score {capacity_score:.1f} ({capacity_band.value}) and tolerance score "
        f"{tolerance_score:.1f} ({tolerance_band.value}). Assigned risk is the lower of the two"
        f"{' after gates: ' + ', '.join(gates) if gates else ''}: {assigned.value}. "
        f"Published equity sleeve: {BASKET_FOR_RISK[assigned]}. "
        f"Asset mix equity {allocation['equity_pct']:.0f}% / debt {allocation['debt_pct']:.0f}% / "
        f"gold {allocation['gold_pct']:.0f}%. "
        "This is non-discretionary investment advice. No return is guaranteed. "
        "Published model backtests are not indicative of future results. "
        "Orders execute only after client confirmation in the client's own Demat. "
        f"Review due {review_due.isoformat()}. Retained until {retention_until.isoformat()}."
    )

    return SuitabilityResult(
        risk_profile=assigned,
        assigned_basket=BASKET_FOR_RISK[assigned],
        capital_band=capital_band_for(answers.capital),
        capacity_score=capacity_score,
        tolerance_score=tolerance_score,
        capacity_band=capacity_band,
        tolerance_band=tolerance_band,
        gates_applied=gates,
        allocation=allocation,
        mandate_title=copy["title"],
        mandate_desc=copy["desc"],
        rationale=rationale,
        answers_hash=_answers_hash(payload),
        review_due_on=review_due,
        retention_until=retention_until,
        answers=payload,
    )
