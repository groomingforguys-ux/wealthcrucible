#!/usr/bin/env python3
"""
Side-by-side A/B benchmark runner for FurnaceBench-India-200.

Usage:
  .venv\\Scripts\\python.exe scripts/run_furnace_bench.py --split dev --limit 10
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.furnace.agent.orchestrator import BareBaselineAgent, FurnaceAgent
from src.furnace.benchmark import (
    generate_benchmark_episodes,
    save_episodes_jsonl,
    score_prediction,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run FurnaceBench-India-200 A/B evaluation.")
    parser.add_argument("--split", choices=["dev", "holdout"], default="dev")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--save", action="store_true", help="Write dev/holdout JSONLs to data/furnace_bench/")
    args = parser.parse_args()

    dev_eps, hold_eps = generate_benchmark_episodes()
    if args.save:
        dp, hp = save_episodes_jsonl(dev_eps, hold_eps)
        print(f"Saved episodes: {dp} ({len(dev_eps)}), {hp} ({len(hold_eps)})")

    pool = dev_eps if args.split == "dev" else hold_eps
    batch = pool[: max(1, args.limit)]

    bare = BareBaselineAgent()
    furnace = FurnaceAgent()

    b_scores, f_scores = [], []
    b_lat, f_lat = [], []

    for ep in batch:
        br = bare.run(ep)
        fr = furnace.run(ep)
        bs = score_prediction(br.prediction, ep.realized_excess_30d, ep.realized_excess_90d, br.tool_trace)
        fs = score_prediction(fr.prediction, ep.realized_excess_30d, ep.realized_excess_90d, fr.tool_trace)
        b_scores.append(bs)
        f_scores.append(fs)
        b_lat.append(br.latency_ms)
        f_lat.append(fr.latency_ms)

    def _avg(items, attr: str) -> float:
        return sum(getattr(x, attr) for x in items) / max(1, len(items))

    print(f"\n=== FurnaceBench-India-200 ({args.split}, n={len(batch)}) ===")
    print(f"{'Metric':<28} {'Bare Baseline':>14} {'Furnace Phase 1':>16}")
    print("-" * 60)
    print(f"{'Total Score (100)':<28} {_avg(b_scores, 'total_score_100'):>14.2f} {_avg(f_scores, 'total_score_100'):>16.2f}")
    print(f"{'Rank Accuracy (35)':<28} {_avg(b_scores, 'rank_score_35'):>14.2f} {_avg(f_scores, 'rank_score_35'):>16.2f}")
    print(f"{'Calibration (25)':<28} {_avg(b_scores, 'calibration_score_25'):>14.2f} {_avg(f_scores, 'calibration_score_25'):>16.2f}")
    print(f"{'Causal Structure (25)':<28} {_avg(b_scores, 'causal_score_25'):>14.2f} {_avg(f_scores, 'causal_score_25'):>16.2f}")
    print(f"{'Tool Grounding (15)':<28} {_avg(b_scores, 'grounding_score_15'):>14.2f} {_avg(f_scores, 'grounding_score_15'):>16.2f}")
    print(f"{'Avg Latency (ms)':<28} {sum(b_lat)/len(b_lat):>14.1f} {sum(f_lat)/len(f_lat):>16.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
