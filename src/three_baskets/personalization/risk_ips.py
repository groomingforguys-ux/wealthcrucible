"""Deterministic Risk Profiling, Suitability Lock, Pure Sleeve Blending & SEBI IPS Generator."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from src.three_baskets.models import ClientRegulatoryMode, RiskProfile
from src.three_baskets.personalization.models import (
    HouseholdContext,
    RiskQuestionnaireAnswers,
    SuitabilityStatus,
)


@dataclass(frozen=True)
class RiskProfileResult:
    risk_score: int
    risk_tier: RiskProfile
    allowed_baskets: list[str]
    recommended_mf_basket: str
    recommended_equity_sleeves: dict[str, int]
    ips_json: dict[str, Any]
    assessed_at: datetime
    expires_at: datetime


def compute_pure_equity_sleeve_blend(risk_score: int) -> dict[str, int]:
    """Map continuous risk_score (1..100) to pure non-overlapping Equity sleeves summing to 10,000 bps.

    Sleeves mirror Sikka Equity Core's pure building blocks:
    - CORE_EQUITY (Nifty 100 quality compounders)
    - DEFENSIVE_EQUITY (low-beta dividend & defensive leaders)
    - CONSUMER_GROWTH (structural consumer alpha)
    - INDUSTRIAL_GROWTH (high-beta capex & industrial alpha)
    """
    alpha = max(0.0, min(1.0, (risk_score - 1) / 99.0))
    defensive = round(3500 - alpha * 2500)       # 35% -> 10%
    consumer = round(1000 + alpha * 1500)        # 10% -> 25%
    industrial = round(500 + alpha * 1500)       # 5%  -> 20%
    core = 10000 - defensive - consumer - industrial  # 50% -> 45%
    return {
        "CORE_EQUITY": core,
        "DEFENSIVE_EQUITY": defensive,
        "CONSUMER_GROWTH": consumer,
        "INDUSTRIAL_GROWTH": industrial,
    }


def compute_risk_score_and_ips(
    answers: RiskQuestionnaireAnswers,
    *,
    client_name: str,
    regulatory_mode: ClientRegulatoryMode,
    household: HouseholdContext | None = None,
) -> RiskProfileResult:
    """Compute deterministic risk score (1..100), risk tier, allotted MF basket, pure equity sleeve blend, and SEBI IPS."""
    score = 0.0
    # Horizon (up to 30 pts)
    score += min(30.0, answers.horizon_years * 2.5)
    # Drawdown tolerance (up to 30 pts)
    score += min(30.0, (answers.max_drawdown_tolerance_pct / 50.0) * 30.0)
    # Liquidity need penalty (up to 15 pts)
    score += max(0.0, 15.0 - (answers.liquidity_need_12m_pct / 100.0) * 15.0)
    # Income stability (up to 15 pts)
    stability_pts = {"HIGH": 15.0, "MEDIUM": 10.0, "LOW": 4.0}[answers.income_stability]
    score += stability_pts
    # Experience (up to 10 pts)
    score += min(10.0, answers.equity_experience_years * 1.25)
    # EMI/leverage penalty
    if answers.leverage_or_emi_pct > 40:
        score -= min(12.0, (answers.leverage_or_emi_pct - 40) * 0.3)

    if household and household.employer_stock_inr > 0 and household.liquid_cash_fd_inr > 0:
        # Employer concentration is handled explicitly by overlay_solver exclusions/caps
        pass

    final_score = max(1, min(100, round(score)))

    if final_score < 40:
        tier: RiskProfile = "CONSERVATIVE"
        vol_band = "5% – 9% annualized"
        dd_exp = "-6% to -10%"
        cadence = "MONTHLY"
        rec_mf = "mf-conservative-direct"
    elif final_score < 70:
        tier = "BALANCED"
        vol_band = "8% – 13% annualized"
        dd_exp = "-10% to -16%"
        cadence = "QUARTERLY"
        rec_mf = "mf-balanced-direct"
    else:
        tier = "AGGRESSIVE"
        vol_band = "12% – 20% annualized"
        dd_exp = "-15% to -25%"
        cadence = "ANNUAL"
        rec_mf = "mf-aggressive-direct"

    equity_sleeves = compute_pure_equity_sleeve_blend(final_score)

    if regulatory_mode == "DISTRIBUTOR":
        allowed = ["mf-wealth-core"]
        rec_mf = "mf-wealth-core"
        sebi_note = (
            "AMFI-Registered Mutual Fund Distributor (MFD) Execution-Only / Regular Plan Mandate. "
            "No advisory fee charged; distributor commission embedded in Regular Plan TER."
        )
    else:
        if tier == "CONSERVATIVE":
            allowed = [
                "mf-conservative-direct",
                "mf-balanced-direct",
                "multi-asset-balanced",
                "mf-wealth-core-direct",
            ]
        else:
            allowed = [
                "mf-aggressive-direct",
                "mf-balanced-direct",
                "mf-conservative-direct",
                "equity-core",
                "multi-asset-balanced",
                "mf-wealth-core-direct",
            ]
        sebi_note = (
            "SEBI-Registered Investment Adviser (RIA) / Research Analyst (RA) Fiduciary Mandate. "
            "Zero-commission Direct plans & direct Demat custody; client retains 100% ownership."
        )

    now = datetime.now(UTC).replace(tzinfo=None)
    expires = now + timedelta(days=365)

    ips = {
        "client_name": client_name,
        "regulatory_mode": regulatory_mode,
        "risk_score": final_score,
        "risk_tier": tier,
        "recommended_mf_basket": rec_mf,
        "recommended_equity_sleeves_bps": equity_sleeves,
        "goal_horizon_years": answers.horizon_years,
        "target_volatility_band_pct": vol_band,
        "max_drawdown_expectation_pct": dd_exp,
        "rebalance_cadence": cadence,
        "sebi_disclosure": sebi_note,
        "review_cycle": "12-month mandatory SEBI suitability review",
    }

    return RiskProfileResult(
        risk_score=final_score,
        risk_tier=tier,
        allowed_baskets=allowed,
        recommended_mf_basket=rec_mf,
        recommended_equity_sleeves=equity_sleeves,
        ips_json=ips,
        assessed_at=now,
        expires_at=expires,
    )


def evaluate_suitability(
    risk_score: int,
    risk_tier: RiskProfile,
    basket_slug: str,
    *,
    regulatory_mode: ClientRegulatoryMode,
    allow_suitability_override: bool = False,
    override_acknowledgement: dict[str, Any] | None = None,
) -> tuple[SuitabilityStatus, str | None]:
    """Enforce SEBI suitability lock between client risk profile and target basket."""
    if regulatory_mode == "DISTRIBUTOR" and basket_slug != "mf-wealth-core":
        return (
            "BLOCKED",
            f"SEBI isolation: DISTRIBUTOR client cannot subscribe to advisory/RA basket '{basket_slug}'.",
        )
    if regulatory_mode == "ADVISORY" and basket_slug == "mf-wealth-core":
        return (
            "BLOCKED",
            "SEBI isolation: ADVISORY client cannot subscribe to MFD_REGULAR basket 'mf-wealth-core'.",
        )

    # Suitability gate: Conservative (risk_score < 40) targeting aggressive baskets
    if risk_score < 40 and basket_slug in ("equity-core", "mf-aggressive-direct"):
        if allow_suitability_override and override_acknowledgement:
            return (
                "OVERRIDE_LOGGED",
                f"Client risk_score < 40 (CONSERVATIVE) targeting {basket_slug}; explicit timestamped override logged.",
            )
        return (
            "BLOCKED",
            f"Suitability lock: {risk_tier} profile (score={risk_score}) cannot invest in '{basket_slug}' without explicit override acknowledgement.",
        )

    return ("SUITABLE", None)
