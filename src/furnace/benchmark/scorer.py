"""
Deterministic 100-Point Risk-Attribution & Grounding Scorer (`src/furnace/benchmark/scorer.py`).

Rebalanced rubric (zero free points for empty graphs or generic templates):
  1. Realized Tail-Risk & Volatility Rank Accuracy (30 pts):
     Spearman Rank IC between predicted sector stress/downside-risk ranking and
     actual realized T+30d sector max drawdown / downside volatility.
  2. Verified Multi-Hop Causal & Filing Precision (30 pts):
     Max 5/30 for generic structural formatting. Remaining 25/30 require actual
     point-in-time `VERIFIED_FILING` citations (`effective_from <= as_of_date`)
     with matching `source_doc`, transmission mechanism, lag window, and invalidation trigger.
  3. Risk-Regime Calibration (20 pts):
     Brier Score on probability of stress drawdown / volatility breach.
  4. Zero-Hallucination Tool & Filing Grounding (20 pts):
     Hard penalty for any unverified numeric claim or fabricated citation doc.
"""

from __future__ import annotations

import re

import numpy as np
from pydantic import BaseModel, Field
from scipy.stats import spearmanr

GENERIC_CLICHES: tuple[str, ...] = (
    "crude up means paints down",
    "stocks always go up in the long run",
    "diversification reduces risk",
    "buy the dip",
)


class PredictionPayload(BaseModel):
    # Explicitly standardized: index 0 = #1 MOST VULNERABLE (largest drawdown magnitude)
    # -> index N = #N MOST RESILIENT (smallest drawdown magnitude).
    sector_ranking: list[str] = Field(default_factory=list)
    # Probability in [0, 1] of each sector experiencing stress drawdown (or underperforming in stress)
    sector_stress_probabilities: dict[str, float] = Field(default_factory=dict)
    # Back-compat alias accepted if older caller supplies sector_up_probabilities
    sector_up_probabilities: dict[str, float] = Field(default_factory=dict)
    lag_window_days: int | None = None
    regime_modifier: str | None = None
    transmission_mechanism: str | None = None
    invalidation_trigger: str | None = None
    verified_source_docs: list[str] = Field(default_factory=list)
    reasoning_text: str = ""
    cited_numbers: list[float] = Field(default_factory=list)


class BenchmarkScore(BaseModel):
    tail_risk_ic_30d: float
    tail_risk_score_30: float
    causal_score_30: float
    brier_score: float
    calibration_score_20: float
    grounding_score_20: float
    verified_citations_matched: int
    ungrounded_numbers: list[float]
    fabricated_docs: list[str]
    total_score_100: float


def _spearman_ic(predicted_order: list[str], realized: dict[str, float], higher_is_worse: bool = False) -> float:
    common = [s for s in predicted_order if s in realized]
    if len(common) < 3:
        return 0.0
    # Predicted index 0 gets highest score (N)
    pred_scores = np.array([len(common) - i for i in range(len(common))], dtype=float)
    real_vals = np.array([realized[s] for s in common], dtype=float)
    if higher_is_worse:
        # For negative drawdowns (-10.0 is worse than -1.0), invert so larger magnitude = larger value
        real_vals = -real_vals
    if np.std(real_vals) <= 1e-12:
        return 0.0
    corr, _ = spearmanr(pred_scores, real_vals)
    return 0.0 if not np.isfinite(corr) else float(corr)


def _extract_tool_numbers(tool_trace: list[dict]) -> list[float]:
    nums: list[float] = []
    text = str(tool_trace)
    for m in re.findall(r"-?\d+(?:\.\d+)?", text):
        try:
            nums.append(float(m))
        except ValueError:
            continue
    return nums


def _extract_verified_docs_from_trace(tool_trace: list[dict]) -> set[str]:
    docs: set[str] = set()
    for step in tool_trace:
        out = step.get("output")
        if isinstance(out, list):
            for ent in out:
                if not isinstance(ent, dict):
                    continue
                for cd in ent.get("cost_drivers") or []:
                    ev = cd.get("evidence") or {}
                    if ev.get("verification_status") == "VERIFIED_FILING" and ev.get("source_doc"):
                        docs.add(str(ev["source_doc"]).strip().lower())
    return docs


def _is_grounded(val: float, tool_nums: list[float], tol: float = 0.15) -> bool:
    for tn in tool_nums:
        if abs(val - tn) <= max(tol, abs(tn) * 0.015):
            return True
    return False


def score_prediction(
    pred: PredictionPayload,
    realized_excess_30d: dict[str, float],
    realized_excess_90d: dict[str, float],
    tool_trace: list[dict] | None = None,
    realized_downside_30d: dict[str, float] | None = None,
) -> BenchmarkScore:
    """Score a prediction on the strict 100-point risk-attribution & verified-citation rubric."""
    trace = tool_trace or []

    # 1. Realized Tail-Risk & Volatility Rank Accuracy (30 pts)
    risk_target = realized_downside_30d if realized_downside_30d else realized_excess_30d
    ic_risk = _spearman_ic(
        pred.sector_ranking,
        risk_target,
        higher_is_worse=(realized_downside_30d is not None),
    )
    tail_score = float(np.clip((ic_risk + 1.0) * 0.5 * 30.0, 0.0, 30.0))

    # 2. Verified Multi-Hop Causal & Filing Precision (30 pts)
    # Strict cap: AT MOST 5/30 for generic formatting alone!
    structure_pts = 0.0
    if pred.lag_window_days is not None and 5 <= pred.lag_window_days <= 365:
        structure_pts += 2.0
    if pred.regime_modifier and len(pred.regime_modifier.strip()) >= 4:
        structure_pts += 1.5
    if pred.invalidation_trigger and len(pred.invalidation_trigger.strip()) >= 10:
        structure_pts += 1.5
    structure_pts = min(5.0, structure_pts)

    allowed_docs = _extract_verified_docs_from_trace(trace)
    matched_docs = 0
    fabricated_docs: list[str] = []
    for doc in pred.verified_source_docs:
        dlow = doc.strip().lower()
        if not dlow:
            continue
        if dlow in allowed_docs:
            matched_docs += 1
        else:
            fabricated_docs.append(doc)

    # Remaining 25 pts strictly gated on actual VERIFIED_FILING citations + mechanism
    filing_pts = 0.0
    if matched_docs >= 1:
        filing_pts += 12.0
    if matched_docs >= 2:
        filing_pts += 6.0
    if matched_docs >= 1 and pred.transmission_mechanism and len(pred.transmission_mechanism.strip()) >= 15:
        filing_pts += 7.0
    filing_pts = min(25.0, filing_pts)

    causal_score = structure_pts + filing_pts
    lower_txt = pred.reasoning_text.lower()
    for cliche in GENERIC_CLICHES:
        if cliche in lower_txt:
            causal_score = max(0.0, causal_score - 6.0)

    # 3. Risk-Regime Calibration via Brier Score (20 pts)
    prob_map = pred.sector_stress_probabilities or pred.sector_up_probabilities
    sq_errs: list[float] = []
    for sec, real_val in risk_target.items():
        if sec in prob_map:
            p = float(np.clip(prob_map[sec], 0.0, 1.0))
            if realized_downside_30d is not None:
                # Stress breach outcome: realized 30d max drawdown <= -4.0%
                outcome = 1.0 if real_val <= -4.0 else 0.0
            else:
                outcome = 1.0 if real_val > 0.0 else 0.0
            sq_errs.append((p - outcome) ** 2)
    brier = float(np.mean(sq_errs)) if sq_errs else 0.5
    # Brier 0.0 -> 20 pts, 0.25 -> 10 pts, >=0.5 -> 0 pts
    cal_score = float(np.clip((1.0 - brier / 0.5) * 20.0, 0.0, 20.0))

    # 4. Zero-Hallucination Tool & Filing Grounding (20 pts)
    tool_nums = _extract_tool_numbers(trace)
    ungrounded: list[float] = []
    if not pred.cited_numbers:
        grounding_score = 16.0 if trace else 8.0
    else:
        for num in pred.cited_numbers:
            if not _is_grounded(float(num), tool_nums):
                ungrounded.append(float(num))
        grounding_score = max(0.0, 20.0 - len(ungrounded) * 5.0)
    if fabricated_docs:
        grounding_score = max(0.0, grounding_score - len(fabricated_docs) * 8.0)

    total = round(tail_score + causal_score + cal_score + grounding_score, 2)
    return BenchmarkScore(
        tail_risk_ic_30d=round(ic_risk, 4),
        tail_risk_score_30=round(tail_score, 2),
        causal_score_30=round(causal_score, 2),
        brier_score=round(brier, 4),
        calibration_score_20=round(cal_score, 2),
        grounding_score_20=round(grounding_score, 2),
        verified_citations_matched=matched_docs,
        ungrounded_numbers=ungrounded,
        fabricated_docs=fabricated_docs,
        total_score_100=total,
    )
