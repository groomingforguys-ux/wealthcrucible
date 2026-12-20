"""
Deterministic GRPO / RLVR Reward Function (`src/furnace/benchmark/grpo_reward.py`).

Pure Python (no torch/trl dependency) so it runs identically inside:
  - `trl.GRPOTrainer` on `furnace1-trainer` (<2ms per completion in-memory)
  - Local CPU pytest verification (`tests/test_furnace_phase1.py`)

Reward scale roughly in `[-1.0, +1.0]`:
  - Hard `-1.0` for JSON parse error, fabricated `source_doc`, or ungrounded number.
  - Otherwise weighted composite from `scorer.py`:
      35% Risk-Regime Brier Calibration (`calibration_score_20 / 20`)
      30% Tail-Risk Rank Accuracy (`tail_risk_score_30 / 30`)
      20% Verified Causal/Filing Precision (`causal_score_30 / 30`)
      15% Grounding Completeness (`grounding_score_20 / 20`)
"""

from __future__ import annotations

import json
import re

from src.furnace.benchmark.episodes import BENCH_SECTORS
from src.furnace.benchmark.scorer import PredictionPayload, score_prediction


def _parse_json(text: str) -> dict:
    raw = text.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if not m:
        return {}
    try:
        obj = json.loads(m.group(0))
        return obj if isinstance(obj, dict) else {}
    except json.JSONDecodeError:
        return {}


def compute_grpo_reward(completion_text: str, row_meta: dict) -> float:
    """Return a deterministic reward in `[-1.0, 1.0]` for one GRPO candidate completion."""
    parsed = _parse_json(completion_text)
    if not parsed:
        return -1.0

    # Require minimal schema validity
    if not isinstance(parsed.get("sector_ranking"), list) or not isinstance(parsed.get("sector_stress_probabilities"), dict):
        return -1.0

    base_probs = row_meta.get("calibrated_p_breach_30d") or {}
    raw_probs = parsed.get("sector_stress_probabilities") or {}
    probs: dict[str, float] = {}
    for sec, bp in base_probs.items():
        cand = raw_probs.get(sec)
        if isinstance(cand, (int, float)):
            probs[sec] = round(max(0.05, min(0.90, float(cand))), 4)
        else:
            probs[sec] = float(bp)

    pred = PredictionPayload(
        sector_ranking=[s for s in parsed.get("sector_ranking", []) if s in BENCH_SECTORS] or row_meta.get("har_ranking", list(BENCH_SECTORS)),
        sector_stress_probabilities=probs,
        lag_window_days=parsed.get("lag_window_days") if isinstance(parsed.get("lag_window_days"), int) else None,
        regime_modifier=str(parsed.get("regime_modifier") or "") or None,
        transmission_mechanism=str(parsed.get("transmission_mechanism") or "") or None,
        invalidation_trigger=str(parsed.get("invalidation_trigger") or "") or None,
        verified_source_docs=[str(d) for d in (parsed.get("verified_source_docs") or []) if isinstance(d, str)],
        reasoning_text=str(parsed.get("reasoning_text") or ""),
        cited_numbers=[float(x) for x in (parsed.get("cited_numbers") or []) if isinstance(x, (int, float))],
    )

    synthetic_trace = [
        {"tool": "layer1_summary", "output": {"nums": row_meta.get("allowed_tool_numbers") or []}},
        {
            "tool": "query_graph",
            "output": [
                {
                    "entity_id": "SYNTH",
                    "cost_drivers": [
                        {"evidence": {"verification_status": "VERIFIED_FILING", "source_doc": doc}}
                        for doc in (row_meta.get("allowed_source_docs") or [])
                    ],
                }
            ],
        },
    ]
    sc = score_prediction(
        pred=pred,
        realized_excess_30d={},
        realized_excess_90d={},
        tool_trace=synthetic_trace,
        realized_downside_30d=row_meta.get("realized_downside_30d") or {},
    )

    # Hard negative penalty for ANY ungrounded number or fabricated source_doc
    if sc.fabricated_docs or sc.ungrounded_numbers:
        return -1.0

    # Emphasize Calibration (35%) & Tail-Risk Rank IC (30%) alongside Verified Causal (20%) & Grounding (15%)
    reward = (
        0.35 * (sc.calibration_score_20 / 20.0)
        + 0.30 * (sc.tail_risk_score_30 / 30.0)
        + 0.20 * (sc.causal_score_30 / 30.0)
        + 0.15 * (sc.grounding_score_20 / 20.0)
    )
    # Extra penalty if cited_numbers was left empty so GRPO reinforces grounding=20/20
    if not pred.cited_numbers:
        reward -= 0.25
    return round(float(max(-1.0, min(1.0, reward))), 4)
