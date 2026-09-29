"""
Macro Regime Classifier — Dynamic Factor Weight Switching
=========================================================
Phase 1: Rule-based classifier using hardcoded thresholds.
Phase 2 (Month 3+): Replace with HMM (hmmlearn) trained on expanding window.

Monitors:
  - RBI Repo Rate trajectory
  - India VIX level
  - FII/DII net flows
  - USD/INR reference rate
  - 10Y G-Sec yield

Outputs a regime label that dynamically overwrites factor weights
in the Composite Score Ranker.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class Regime(str, Enum):
    """Market regime states."""
    LIQUIDITY_BOOM = "LIQUIDITY_BOOM"
    NEUTRAL = "NEUTRAL"
    STRESS = "STRESS"
    ROTATION = "ROTATION"


@dataclass(frozen=True)
class MacroSnapshot:
    """Point-in-time macro data for regime classification."""
    india_vix: float
    rbi_repo_rate: float
    rbi_repo_rate_change_3m: float   # Positive = hiking, negative = cutting
    fii_net_flow_30d_cr: float       # Crores, positive = buying
    dii_net_flow_30d_cr: float
    usd_inr: float
    gsec_10y_yield: float


# =============================================================================
# Factor Weight Profiles Per Regime
# =============================================================================

REGIME_FACTOR_WEIGHTS: dict[Regime, dict[str, float]] = {
    Regime.LIQUIDITY_BOOM: {
        "momentum_6m": 0.40,
        "value": 0.10,
        "quality": 0.20,
        "low_vol": 0.05,
        "growth": 0.25,
    },
    Regime.NEUTRAL: {
        "momentum_6m": 0.25,
        "value": 0.25,
        "quality": 0.25,
        "low_vol": 0.15,
        "growth": 0.10,
    },
    Regime.STRESS: {
        "momentum_6m": 0.05,
        "value": 0.35,
        "quality": 0.30,
        "low_vol": 0.25,
        "growth": 0.05,
    },
    Regime.ROTATION: {
        "momentum_6m": 0.15,
        "value": 0.20,
        "quality": 0.30,
        "low_vol": 0.25,
        "growth": 0.10,
    },
}

# Position sizing multiplier per regime (reduces exposure in stress)
REGIME_POSITION_MULTIPLIER: dict[Regime, float] = {
    Regime.LIQUIDITY_BOOM: 1.0,    # Full exposure
    Regime.NEUTRAL: 1.0,           # Full exposure
    Regime.STRESS: 0.60,           # 40% cash buffer
    Regime.ROTATION: 0.70,         # 30% cash buffer
}


# =============================================================================
# Phase 1: Rule-Based Classifier
# =============================================================================

class RuleBasedRegimeClassifier:
    """
    Simple rule-based regime classifier.

    Scoring system:
      Each signal contributes a score: positive = bullish, negative = bearish.
      Aggregate score determines regime:
        score >= 2   → LIQUIDITY_BOOM
        score == 1   → NEUTRAL
        score <= -1  → STRESS
        conflicting  → ROTATION (some signals bullish, some bearish)
    """

    def classify(self, snapshot: MacroSnapshot) -> Regime:
        """Classify current macro state into a regime."""
        signals: dict[str, int] = {}

        # VIX signal
        if snapshot.india_vix < 14:
            signals["vix"] = 1       # Low fear
        elif snapshot.india_vix > 22:
            signals["vix"] = -1      # High fear
        else:
            signals["vix"] = 0

        # RBI rate trajectory
        if snapshot.rbi_repo_rate_change_3m < -0.10:
            signals["rbi"] = 1       # Cutting rates
        elif snapshot.rbi_repo_rate_change_3m > 0.10:
            signals["rbi"] = -1      # Hiking rates
        else:
            signals["rbi"] = 0

        # FII flows (30-day cumulative)
        if snapshot.fii_net_flow_30d_cr > 5000:
            signals["fii"] = 1       # Strong foreign buying
        elif snapshot.fii_net_flow_30d_cr < -5000:
            signals["fii"] = -1      # Foreign selling
        else:
            signals["fii"] = 0

        # USD/INR (rupee strength)
        # This is relative — a weakening rupee adds stress
        if snapshot.usd_inr > 87:
            signals["currency"] = -1
        elif snapshot.usd_inr < 83:
            signals["currency"] = 1
        else:
            signals["currency"] = 0

        # Aggregate
        total = sum(signals.values())
        has_conflict = any(v > 0 for v in signals.values()) and any(
            v < 0 for v in signals.values()
        )

        if total >= 2:
            return Regime.LIQUIDITY_BOOM
        elif total <= -2:
            return Regime.STRESS
        elif has_conflict:
            return Regime.ROTATION
        else:
            return Regime.NEUTRAL

    def get_factor_weights(self, snapshot: MacroSnapshot) -> dict[str, float]:
        """Get regime-adjusted factor weights for the composite ranker."""
        regime = self.classify(snapshot)
        return REGIME_FACTOR_WEIGHTS[regime]

    def get_position_multiplier(self, snapshot: MacroSnapshot) -> float:
        """Get position sizing multiplier (reduces exposure in stress)."""
        regime = self.classify(snapshot)
        return REGIME_POSITION_MULTIPLIER[regime]

    def full_diagnosis(self, snapshot: MacroSnapshot) -> dict[str, Any]:
        """Full diagnostic output for audit logging."""
        regime = self.classify(snapshot)
        return {
            "regime": regime.value,
            "factor_weights": REGIME_FACTOR_WEIGHTS[regime],
            "position_multiplier": REGIME_POSITION_MULTIPLIER[regime],
            "snapshot": {
                "india_vix": snapshot.india_vix,
                "rbi_repo_rate": snapshot.rbi_repo_rate,
                "rbi_repo_rate_change_3m": snapshot.rbi_repo_rate_change_3m,
                "fii_net_flow_30d_cr": snapshot.fii_net_flow_30d_cr,
                "usd_inr": snapshot.usd_inr,
            },
        }
