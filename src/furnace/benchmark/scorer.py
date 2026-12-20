"""
Deterministic 100-Point Scorer for FurnaceBench-India-200 (`src/furnace/benchmark/scorer.py`).

Metrics:
  1. Sector Rank Accuracy (35 pts): Spearman Rank IC vs realized T+30d / T+90d excess returns.
  2. Probability Calibration (25 pts): Brier Score on directional probabilities.
  3. Multi-Hop Causal & Invalidation Structure (25 pts): Checks lag window, regime modifier,
     verifiable invalidation trigger, and penalizes generic 1-hop clichés.
  4. Zero-Hallucination Tool Grounding (15 pts): Verifies numeric claims match Layer 1/2 tool outputs.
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
    sector_ranking: list[str] = Field(
        default_factory=list,
        description="Predicted sectors ordered from most resilient (index 0) to most vulnerable.",
    )
    sector_up_probabilities: dict[str, float] = Field(
        default_factory=dict,
        description="Calibrated probability in [0, 1] that each sector outperforms NIFTY50.",
    )
    lag_window_days: int | None = None
    regime_modifier: str | None = None
    invalidation_trigger: str | None = None
    reasoning_text: str = ""
    cited_numbers: list[float] = Field(default_factory=list)


class BenchmarkScore(BaseModel):
    rank_ic_30d: float
    rank_ic_90d: float
    rank_score_35: float
    brier_score: float
    calibration_score_25: float
    causal_score_25: float
    grounding_score_15: float
    ungrounded_numbers: list[float]
    total_score_100: float


def _spearman_ic(predicted_order: list[str], realized: dict[str, float]) -> float:
    common = [s for s in predicted_order if s in realized]
    if len(common) < 3:
        return 0.0
    # Higher rank score = predicted better performance
    pred_scores = np.array([len(common) - i for i in range(len(common))], dtype=float)
    real_vals = np.array([realized[s] for s in common], dtype=float)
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
) -> BenchmarkScore:
    # 1. Sector Rank Accuracy (35 pts)
    ic30 = _spearman_ic(pred.sector_ranking, realized_excess_30d)
    ic90 = _spearman_ic(pred.sector_ranking, realized_excess_90d)
    avg_ic = 0.5 * (ic30 + ic90)
    # Map IC in [-1, 1] -> [0, 35]
    rank_score = float(np.clip((avg_ic + 1.0) * 0.5 * 35.0, 0.0, 35.0))

    # 2. Probability Calibration via Brier Score (25 pts)
    sq_errs: list[float] = []
    for sec, real_ret in realized_excess_30d.items():
        if sec in pred.sector_up_probabilities:
            p = float(np.clip(pred.sector_up_probabilities[sec], 0.0, 1.0))
            outcome = 1.0 if real_ret > 0.0 else 0.0
            sq_errs.append((p - outcome) ** 2)
    brier = float(np.mean(sq_errs)) if sq_errs else 0.5
    # Brier 0.0 -> 25 pts, 0.25 -> 12.5 pts, >=0.5 -> 0 pts
    cal_score = float(np.clip((1.0 - brier / 0.5) * 25.0, 0.0, 25.0))

    # 3. Multi-Hop Causal & Invalidation Structure (25 pts)
    causal = 0.0
    if pred.lag_window_days is not None and 5 <= pred.lag_window_days <= 365:
        causal += 8.0
    if pred.regime_modifier and len(pred.regime_modifier.strip()) >= 4:
        causal += 8.0
    if pred.invalidation_trigger and len(pred.invalidation_trigger.strip()) >= 10:
        causal += 9.0
    lower_txt = pred.reasoning_text.lower()
    for cliche in GENERIC_CLICHES:
        if cliche in lower_txt:
            causal = max(0.0, causal - 6.0)

    # 4. Zero-Hallucination Tool Grounding (15 pts)
    tool_nums = _extract_tool_numbers(tool_trace or [])
    ungrounded: list[float] = []
    if not pred.cited_numbers:
        grounding_score = 15.0 if tool_trace else 7.5
    else:
        for num in pred.cited_numbers:
            if not _is_grounded(float(num), tool_nums):
                ungrounded.append(float(num))
        penalty = min(15.0, len(ungrounded) * 5.0)
        grounding_score = max(0.0, 15.0 - penalty)

    total = round(rank_score + cal_score + causal + grounding_score, 2)
    return BenchmarkScore(
        rank_ic_30d=round(ic30, 4),
        rank_ic_90d=round(ic90, 4),
        rank_score_35=round(rank_score, 2),
        brier_score=round(brier, 4),
        calibration_score_25=round(cal_score, 2),
        causal_score_25=round(causal, 2),
        grounding_score_15=round(grounding_score, 2),
        ungrounded_numbers=ungrounded,
        total_score_100=total,
    )
