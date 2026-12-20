#!/usr/bin/env python3
"""
Side-by-side A/B benchmark runner for FurnaceBench-India-200.

Supports `--min-year` and `--stratified` for balanced multi-year evaluation
while keeping `holdout_2024_2026` untouched.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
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


def _select_batch(pool: list, limit: int, min_year: int | None, stratified: bool) -> list:
    filtered = [e for e in pool if (min_year is None or e.as_of_date.year >= min_year)]
    if not filtered:
        return []
    n = min(len(filtered), max(1, limit))
    if not stratified or n >= len(filtered):
        return filtered[:n]
    # Evenly spaced across filtered chronological range
    step = (len(filtered) - 1) / max(1, n - 1)
    idxs = [round(i * step) for i in range(n)]
    return [filtered[i] for i in idxs]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run FurnaceBench-India-200 A/B evaluation.")
    parser.add_argument("--split", choices=["dev", "holdout"], default="dev")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--min-year", type=int, default=None)
    parser.add_argument("--stratified", action="store_true")
    parser.add_argument("--save", action="store_true")
    parser.add_argument("--compare-llm", action="store_true")
    parser.add_argument("--out-json", type=str, default=None, help="Write detailed immutable benchmark artifact JSON.")
    args = parser.parse_args()

    store = PointInTimeStore()
    dev_eps, hold_eps = generate_benchmark_episodes(store=store)
    if args.save:
        dp, hp = save_episodes_jsonl(dev_eps, hold_eps)
        print(f"Saved episodes: {dp} ({len(dev_eps)}), {hp} ({len(hold_eps)})")

    pool = dev_eps if args.split == "dev" else hold_eps
    batch = _select_batch(pool, args.limit, args.min_year, args.stratified)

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
    per_episode = []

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
        per_episode.append(
            {
                "episode_id": ep.episode_id,
                "as_of_date": ep.as_of_date.isoformat(),
                "a": {
                    "label": label_a,
                    "total_score_100": sa.total_score_100,
                    "tail_risk_score_30": sa.tail_risk_score_30,
                    "causal_score_30": sa.causal_score_30,
                    "calibration_score_20": sa.calibration_score_20,
                    "grounding_score_20": sa.grounding_score_20,
                    "verified_citations_matched": sa.verified_citations_matched,
                    "latency_ms": ra.latency_ms,
                    "total_tokens": ra.total_tokens,
                    "est_cost_usd": ra.est_cost_usd,
                },
                "b": {
                    "label": label_b,
                    "total_score_100": sb.total_score_100,
                    "tail_risk_score_30": sb.tail_risk_score_30,
                    "causal_score_30": sb.causal_score_30,
                    "calibration_score_20": sb.calibration_score_20,
                    "grounding_score_20": sb.grounding_score_20,
                    "verified_citations_matched": sb.verified_citations_matched,
                    "latency_ms": rb.latency_ms,
                    "total_tokens": rb.total_tokens,
                    "est_cost_usd": rb.est_cost_usd,
                },
            }
        )
        if args.compare_llm:
            print(
                f"  [{i:02d}/{len(batch)}] {ep.as_of_date} | {label_a}: {sa.total_score_100:5.1f} "
                f"| {label_b}: {sb.total_score_100:5.1f} (cites={sb.verified_citations_matched})"
            )

    def _avg(items, attr: str) -> float:
        return sum(getattr(x, attr) for x in items) / max(1, len(items))

    print(f"\n=== FurnaceBench-India-200 ({args.split}, n={len(batch)}, min_year={args.min_year}, stratified={args.stratified}) ===")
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

    if args.out_json:
        out_path = Path(args.out_json)
        if not out_path.is_absolute():
            out_path = REPO_ROOT / out_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "split": args.split,
            "n_episodes": len(batch),
            "min_year": args.min_year,
            "stratified": args.stratified,
            "compare_llm": args.compare_llm,
            "summary": {
                "label_a": label_a,
                "label_b": label_b,
                "a": {
                    "total_score_100": round(_avg(a_scores, "total_score_100"), 2),
                    "tail_risk_score_30": round(_avg(a_scores, "tail_risk_score_30"), 2),
                    "causal_score_30": round(_avg(a_scores, "causal_score_30"), 2),
                    "calibration_score_20": round(_avg(a_scores, "calibration_score_20"), 2),
                    "grounding_score_20": round(_avg(a_scores, "grounding_score_20"), 2),
                    "avg_latency_ms": round(sum(a_lat) / max(1, len(a_lat)), 1),
                    "total_tokens": sum(a_tok),
                    "est_total_cost_usd": round(sum(a_cost), 5),
                },
                "b": {
                    "total_score_100": round(_avg(b_scores, "total_score_100"), 2),
                    "tail_risk_score_30": round(_avg(b_scores, "tail_risk_score_30"), 2),
                    "causal_score_30": round(_avg(b_scores, "causal_score_30"), 2),
                    "calibration_score_20": round(_avg(b_scores, "calibration_score_20"), 2),
                    "grounding_score_20": round(_avg(b_scores, "grounding_score_20"), 2),
                    "avg_latency_ms": round(sum(b_lat) / max(1, len(b_lat)), 1),
                    "total_tokens": sum(b_tok),
                    "est_total_cost_usd": round(sum(b_cost), 5),
                },
            },
            "episodes": per_episode,
        }
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Saved benchmark JSON: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
