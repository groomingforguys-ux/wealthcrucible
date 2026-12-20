#!/usr/bin/env python3
"""
Phase 2 SFT Trajectory Exporter (`scripts/export_furnace_sft_dataset.py`).

STRICT ANTI-LEAKAGE GUARANTEE:
  - Runs `FurnaceLLMPhase1Agent` strictly on `dev` (`2015-2023`).
  - Hard-asserts `episode.as_of_date <= date(2023, 12, 31)` on EVERY episode.
  - Rejection sampling keeps only trajectories scoring >= 75/100 with 20/20 grounding.
  - Writes ChatML JSONL (`data/furnace_training/sft_train.jsonl`).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.furnace.agent.orchestrator import FurnaceLLMPhase1Agent
from src.furnace.benchmark.episodes import (
    generate_benchmark_episodes,
    get_forward_downside_drawdowns,
)
from src.furnace.benchmark.scorer import score_prediction
from src.furnace.pit_store import PointInTimeStore

DEV_HARD_CUTOFF = date(2023, 12, 31)
DEFAULT_OUT = REPO_ROOT / "data" / "furnace_training" / "sft_train.jsonl"


def main() -> int:
    parser = argparse.ArgumentParser(description="Export rejection-sampled SFT trajectories for Phase 2.")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--min-year", type=int, default=2021)
    parser.add_argument("--min-score", type=float, default=75.0)
    parser.add_argument("--dry-run", action="store_true", help="Run smoke test without overwriting full dataset")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()

    store = PointInTimeStore()
    dev_eps, _hold_eps = generate_benchmark_episodes(store=store)
    pool = [e for e in dev_eps if e.as_of_date.year >= args.min_year][: max(1, args.limit)]

    # Hard PIT assertion before running any trajectory
    for ep in pool:
        assert ep.as_of_date <= DEV_HARD_CUTOFF, (
            f"HOLD-OUT LEAKAGE DETECTED: {ep.episode_id} ({ep.as_of_date}) > {DEV_HARD_CUTOFF}"
        )

    agent = FurnaceLLMPhase1Agent(store=store)
    kept: list[dict] = []
    for i, ep in enumerate(pool, start=1):
        dd30 = get_forward_downside_drawdowns(store, ep.as_of_date, horizon=30)
        res = agent.run(ep)
        sc = score_prediction(
            res.prediction,
            ep.realized_excess_30d,
            ep.realized_excess_90d,
            res.tool_trace,
            realized_downside_30d=dd30,
        )
        passed = sc.total_score_100 >= args.min_score and sc.grounding_score_20 >= 20.0
        print(
            f"  [{i:02d}/{len(pool)}] {ep.as_of_date} | score={sc.total_score_100:5.1f} "
            f"| ground={sc.grounding_score_20:4.1f}/20 | kept={passed}"
        )
        if passed:
            kept.append(
                {
                    "episode_id": ep.episode_id,
                    "as_of_date": ep.as_of_date.isoformat(),
                    "score_100": sc.total_score_100,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are Furnace-1-9B, a grounded Indian macro risk-attribution engine. "
                                "Always anchor to HAR-RV downside vol, calibrated breach probabilities, "
                                "and verbatim-verified PIT corporate filings."
                            ),
                        },
                        {
                            "role": "user",
                            "content": (
                                f"As of {ep.as_of_date.isoformat()}: {ep.trigger_event_summary}\n"
                                f"Tool Trace Summary: {json.dumps([t['tool'] for t in res.tool_trace])}"
                            ),
                        },
                        {
                            "role": "assistant",
                            "content": res.prediction.model_dump_json(),
                        },
                    ],
                }
            )

    if not args.dry_run:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8") as fh:
            for row in kept:
                fh.write(json.dumps(row) + "\n")
        print(f"Wrote {len(kept)} verified trajectories to {out_path}")
    else:
        print(f"DRY-RUN OK: PIT <= {DEV_HARD_CUTOFF} asserted on {len(pool)} episodes, {len(kept)}/{len(pool)} passed rejection gate (>={args.min_score}, grounding=20/20).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
