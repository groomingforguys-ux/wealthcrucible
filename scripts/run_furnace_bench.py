#!/usr/bin/env python3
"""
Side-by-side A/B benchmark runner for FurnaceBench-India-200.

Modes:
  - Default: NULL_BASELINE (0 ms stub) vs FURNACE_P1_TOOLS (deterministic CPU)
  - --compare-llm: Real Bare Frontier LLM vs Furnace Phase 1 (same LLM + Layer 1 + Layer 2)

Usage:
  .venv\\Scripts\\python.exe scripts/run_furnace_bench.py --split dev --limit 15 --compare-llm
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.furnace.agent.orchestrator import (
    BareFrontierLLMAgent,
    FurnaceAgent,
    FurnaceLLMPhase1Agent,
    NullBaselineAgent,
)
from src.furnace.benchmark.episodes import (
    generate_benchmark_episodes,
    get_forward_downside_drawdowns,
    save_episodes_jsonl,
)
from src.furnace.benchmark.scorer import score_prediction
from src.furnace.pit_store import PointInTimeStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Run FurnaceBench-India-200 A/B evaluation.")
    parser.add_argument("--split", choices=["dev", "holdout"], default="dev")
    parser.add_argument("--limit", type=int, default=15)
    parser.add_argument("--save", action="store_true")
    parser.add_argument("--compare-llm", action="store_true", help="Run real Bare Frontier LLM vs Furnace P1 LLM")
    args = parser.parse_args()

    store = PointInTimeStore()
    dev_eps, hold_eps = generate_benchmark_episodes(store=store)
    if args.save:
        dp, hp = save_episodes_jsonl(dev_eps, hold_eps)
        print(f"Saved episodes: {dp} ({len(dev_eps)}), {hp} ({len(hold_eps)})")

    pool = dev_eps if args.split == "dev" else hold_eps
    batch = pool[: max(1, args.limit)]

    if args.compare_llm:
        agent_a = BareFrontierLLMAgent()
        agent_b = FurnaceLLMPhase1Agent(store=store)
        label_a = "Bare Frontier LLM"
        label_b = "Furnace P1 (LLM+T)"
    else:
        agent_a = NullBaselineAgent()
        agent_b = FurnaceAgent(store=store)
        label_a = "NULL_BASELINE"
        label_b = "Furnace P1 Tools"

    a_scores, b_scores = [], []
    a_lat, b_lat = [], []
    a_tok, b_tok = [], []
    a_cost, b_cost = [], []

    for i, ep in enumerate(batch, start=1):
        dd30 = get_forward_downside_drawdowns(store, ep.as_of_date, horizon=30)
        ra = agent_a.run(ep)
        rb = agent_b.run(ep)
        sa = score_prediction(
            ra.prediction, ep.realized_excess_30d, ep.realized_excess_90d, ra.tool_trace, realized_downside_30d=dd30
        )
        sb = score_prediction(
            rb.prediction, ep.realized_excess_30d, ep.realized_excess_90d, rb.tool_trace, realized_downside_30d=dd30
        )
        a_scores.append(sa)
        b_scores.append(sb)
        a_lat.append(ra.latency_ms)
        b_lat.append(rb.latency_ms)
        a_tok.append(ra.total_tokens)
        b_tok.append(rb.total_tokens)
        a_cost.append(ra.est_cost_usd)
        b_cost.append(rb.est_cost_usd)
        if args.compare_llm:
            print(f"  [{i:02d}/{len(batch)}] {ep.as_of_date} | {label_a}: {sa.total_score_100:5.1f} | {label_b}: {sb.total_score_100:5.1f}")

    def _avg(items, attr: str) -> float:
        return sum(getattr(x, attr) for x in items) / max(1, len(items))

    print(f"\n=== FurnaceBench-India-200 ({args.split}, n={len(batch)}) ===")
    print(f"{'Metric':<30} {label_a:>18} {label_b:>18}")
    print("-" * 68)
    print(f"{'Total Score (100)':<30} {_avg(a_scores, 'total_score_100'):>18.2f} {_avg(b_scores, 'total_score_100'):>18.2f}")
    print(f"{'Tail-Risk Rank Acc (30)':<30} {_avg(a_scores, 'tail_risk_score_30'):>18.2f} {_avg(b_scores, 'tail_risk_score_30'):>18.2f}")
    print(f"{'Verified Causal/Filing (30)':<30} {_avg(a_scores, 'causal_score_30'):>18.2f} {_avg(b_scores, 'causal_score_30'):>18.2f}")
    print(f"{'Risk-Regime Calib (20)':<30} {_avg(a_scores, 'calibration_score_20'):>18.2f} {_avg(b_scores, 'calibration_score_20'):>18.2f}")
    print(f"{'Tool/Filing Grounding (20)':<30} {_avg(a_scores, 'grounding_score_20'):>18.2f} {_avg(b_scores, 'grounding_score_20'):>18.2f}")
    print(f"{'Avg Latency (ms)':<30} {sum(a_lat)/len(a_lat):>18.1f} {sum(b_lat)/len(b_lat):>18.1f}")
    if args.compare_llm:
        print(f"{'Total Tokens':<30} {sum(a_tok):>18d} {sum(b_tok):>18d}")
        print(f"{'Est Total Cost (USD)':<30} {sum(a_cost):>18.5f} {sum(b_cost):>18.5f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
