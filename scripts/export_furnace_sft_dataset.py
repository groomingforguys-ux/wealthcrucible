#!/usr/bin/env python3
"""
Phase 2 Verified PIT Dataset Generator (`scripts/export_furnace_sft_dataset.py`).

Generates three strictly leakage-free datasets under `data/furnace_training/`:
  1. `sft_train.jsonl`  — Rejection-sampled ChatML teacher trajectories
                          (`total_score >= 78.0`, `grounding_score == 20.0`, valid JSON).
  2. `sft_val.jsonl`    — Disjoint `dev` validation trajectories (`2020-07-01..2023-12-15`).
  3. `grpo_train.jsonl` — Full weekly PIT prompts + compact Layer 1/2 tool contexts +
                          isolated ground-truth T+30d outcomes for <2ms in-memory GRPO rewards.

STRICT ANTI-LEAKAGE:
  - Hard-asserts `as_of_date <= date(2023, 12, 15)` on every train & GRPO row.
  - Excludes exact `dev_2015_2023.jsonl` dates from `sft_train` / `grpo_train`.
  - Zero overlap with `holdout_2024_2026.jsonl`.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.furnace.agent.orchestrator import _parse_json_prediction
from src.furnace.benchmark.episodes import (
    BENCH_SECTORS,
    generate_benchmark_episodes,
    get_forward_downside_drawdowns,
)
from src.furnace.benchmark.scorer import PredictionPayload, score_prediction
from src.furnace.graph import GraphStore
from src.furnace.llm_backend import call_furnace_llm
from src.furnace.pit_store import PointInTimeStore
from src.furnace.quant import (
    detect_macro_regime,
    forecast_sector_downside_risk,
    stress_test_portfolio,
)

TRAIN_START = date(2021, 2, 1)  # First date with >=2 VERIFIED_FILING docs in Layer 2 (2020-10-19, 2021-01-30)
TRAIN_HARD_CUTOFF = date(2023, 12, 15)
OUT_DIR = REPO_ROOT / "data" / "furnace_training"

PORTFOLIO_SCENARIOS: list[dict] = [
    {
        "scenario_key": "bank_nbfc_heavy",
        "label": "Bank & NBFC Heavy Portfolio",
        "stress_id": "RBI_RATE_HIKE_100BPS",
        "holdings": [
            {"ticker": "HDFCBANK", "sector": "NIFTY_BANK", "current_value": 900_000.0},
            {"ticker": "ICICIBANK", "sector": "NIFTY_BANK", "current_value": 700_000.0},
            {"ticker": "BAJFINANCE", "sector": "NIFTY_BANK", "current_value": 500_000.0},
            {"ticker": "GOLD", "sector": "GOLD", "current_value": 400_000.0},
        ],
    },
    {
        "scenario_key": "it_esop_heavy",
        "label": "IT & ESOP Heavy Portfolio",
        "stress_id": "GLOBAL_RISK_OFF",
        "holdings": [
            {"ticker": "TCS", "sector": "NIFTY_IT", "current_value": 850_000.0},
            {"ticker": "INFY", "sector": "NIFTY_IT", "current_value": 750_000.0},
            {"ticker": "HCLTECH", "sector": "NIFTY_IT", "current_value": 500_000.0},
            {"ticker": "GILT", "sector": "GILT", "current_value": 400_000.0},
        ],
    },
    {
        "scenario_key": "paint_consumer_heavy",
        "label": "Paint & Consumer Heavy Portfolio",
        "stress_id": "BRENT_PLUS_2SIGMA_USDINR_SPIKE",
        "holdings": [
            {"ticker": "ASIANPAINT", "sector": "NIFTY_FMCG", "current_value": 700_000.0},
            {"ticker": "HINDUNILVR", "sector": "NIFTY_FMCG", "current_value": 700_000.0},
            {"ticker": "MARUTI", "sector": "NIFTY_AUTO", "current_value": 600_000.0},
            {"ticker": "GOLD", "sector": "GOLD", "current_value": 500_000.0},
        ],
    },
    {
        "scenario_key": "multi_asset_balanced",
        "label": "Multi-Asset Balanced Portfolio",
        "stress_id": "FII_OUTFLOW_SHOCK",
        "holdings": [
            {"ticker": "NIFTY50", "sector": "NIFTY50", "current_value": 1_250_000.0},
            {"ticker": "GOLD", "sector": "GOLD", "current_value": 625_000.0},
            {"ticker": "GILT", "sector": "GILT", "current_value": 375_000.0},
            {"ticker": "ARB", "sector": "ARB", "current_value": 250_000.0},
        ],
    },
    {
        "scenario_key": "broad_sector_audit",
        "label": "Broad Sector Risk Audit",
        "stress_id": "BRENT_PLUS_2SIGMA_USDINR_SPIKE",
        "holdings": [
            {"ticker": "RELIANCE", "sector": "NIFTY_ENERGY", "current_value": 600_000.0},
            {"ticker": "SUNPHARMA", "sector": "NIFTY_PHARMA", "current_value": 600_000.0},
            {"ticker": "NTPC", "sector": "NIFTY_INFRA", "current_value": 600_000.0},
            {"ticker": "HDFCBANK", "sector": "NIFTY_BANK", "current_value": 700_000.0},
        ],
    },
]

GRAPH_SECTORS: tuple[str, ...] = (
    "PAINTS_CHEMICALS",
    "BANKS_NBFC",
    "IT_SERVICES",
    "AUTOS_OMC",
    "REAL_ESTATE_REITS",
    "ENERGY_O2C",
    "PHARMA_HEALTHCARE",
    "FMCG_CONSUMER",
    "INFRA_CAPEX",
    "POWER_UTILITIES",
)

SYSTEM_PROMPT = (
    "You are Furnace-1-9B, a strictly grounded Indian macro risk-attribution engine. "
    "RULES:\n"
    "1. Anchor `sector_ranking` (#1 MOST VULNERABLE -> #8 MOST RESILIENT) to HAR-RV downside vol.\n"
    "2. Anchor `sector_stress_probabilities` to `calibrated_p_breach_30d` (adjust at most +/-0.10 "
    "only when a VERIFIED_FILING provides concrete new margin/rate evidence).\n"
    "3. Only cite `source_doc` strings present in LAYER 2 VERIFIED_FILINGS (leave [] if empty).\n"
    "4. You MUST populate `cited_numbers` with 2 to 4 exact unrounded numbers copied verbatim from "
    "LAYER 1 outputs (e.g., regime prob, portfolio 30d stress %, a sector HAR-RV vol or p_breach_30d). "
    "NEVER leave `cited_numbers` empty. Return ONLY valid JSON:\n"
    "{\n"
    '  "sector_ranking": [8 sectors from #1 MOST VULNERABLE to #8 MOST RESILIENT],\n'
    '  "sector_stress_probabilities": {sector: float 0.05..0.90},\n'
    '  "lag_window_days": integer,\n'
    '  "regime_modifier": "regime label from tool",\n'
    '  "transmission_mechanism": "specific multi-hop channel grounded in tool outputs",\n'
    '  "invalidation_trigger": "specific testable invalidation condition",\n'
    '  "verified_source_docs": [exact source_doc strings copied from VERIFIED_FILINGS],\n'
    '  "cited_numbers": [2 to 4 exact unrounded numbers copied verbatim from tool outputs],\n'
    '  "reasoning_text": "brief grounded synthesis"\n'
    "}"
)


def _sample_weekly_dates(store: PointInTimeStore, excluded: set[date]) -> list[date]:
    df = store.get_sector_returns(as_of_date=TRAIN_HARD_CUTOFF, sectors=["NIFTY50"])
    idx = [ts.date() for ts in df.index if TRAIN_START <= ts.date() <= TRAIN_HARD_CUTOFF]
    # Sample every 5 trading days (~weekly) and exclude dev/val exact dates
    weekly: list[date] = []
    for dt in idx[::5]:
        if dt in excluded:
            continue
        weekly.append(dt)
    return weekly


def _build_date_bundle(
    as_of: date,
    scenario: dict,
    store: PointInTimeStore,
    graph_store: GraphStore,
    realized_cache: dict[date, dict[str, float]],
    base_context_cache: dict[date, dict],
    lock: threading.Lock,
) -> dict:
    assert as_of <= TRAIN_HARD_CUTOFF, f"PIT VIOLATION: {as_of} > {TRAIN_HARD_CUTOFF}"

    with lock:
        base = base_context_cache.get(as_of)
    if base is None:
        regime = detect_macro_regime(as_of, store=store)
        har = forecast_sector_downside_risk(as_of_date=as_of, sectors=list(BENCH_SECTORS), store=store)
        graph_hits = []
        for sec in GRAPH_SECTORS:
            hits = graph_store.query_graph(
                sec, as_of_date=as_of, verified_only=True, exclude_anecdotes=True
            )
            graph_hits.extend(hits[:1])

        graph_compact = [
            {
                "entity": ent.entity_id,
                "effective_from": ent.effective_from.isoformat(),
                "drivers": [
                    {
                        "input": cd.input_name,
                        "proxy": cd.proxy_series,
                        "source_doc": cd.evidence.source_doc,
                        "period": cd.applicable_fiscal_period,
                        "quote": cd.evidence.evidence_quote[:130],
                    }
                    for cd in ent.cost_drivers
                    if cd.evidence.verification_status == "VERIFIED_FILING"
                ],
            }
            for ent in graph_hits
        ]
        verified_docs = sorted(
            {
                cd.evidence.source_doc
                for ent in graph_hits
                for cd in ent.cost_drivers
                if cd.evidence.verification_status == "VERIFIED_FILING" and cd.evidence.source_doc
            }
        )
        har_vol_map = {s: f.har_forecast_downside_vol_30d_pct for s, f in har.forecasts.items()}
        dd30 = get_forward_downside_drawdowns(store, as_of, horizon=30)

        # Compact numeric grounding set for <2ms GRPO reward verification
        base = {
            "regime_label": regime.regime_label,
            "regime_prob": round(float(regime.probabilities[regime.regime_label]), 4),
            "har_vol_map": har_vol_map,
            "har_ranking": list(har.vulnerability_ranking),
            "emp_base_rates": dict(har.empirical_base_rates),
            "calibrated_p_breach_30d": dict(har.calibrated_p_breach_30d),
            "graph_compact": graph_compact,
            "verified_docs": verified_docs,
            "dd30": {k: round(float(v), 4) for k, v in dd30.items()},
        }
        with lock:
            base_context_cache[as_of] = base
            realized_cache[as_of] = base["dd30"]

    stress = stress_test_portfolio(
        holdings=scenario["holdings"],
        scenario_id=scenario["stress_id"],
        as_of_date=as_of,
        store=store,
    )
    stress_30_pct = round(float(stress.expected_30d_pct), 2)

    user_prompt = (
        f"As of Date: {as_of.isoformat()}\n"
        f"Portfolio Focus: {scenario['label']} (Scenario: {scenario['stress_id']})\n"
        f"LAYER 1 REGIME: {base['regime_label']} (prob={base['regime_prob']:.4f})\n"
        f"LAYER 1 HAR-RV FORECAST 30D DOWNSIDE VOL (%): {json.dumps(base['har_vol_map'])}\n"
        f"LAYER 1 HAR-RV VULNERABILITY RANKING (#1 MOST VULNERABLE -> #8 MOST RESILIENT): {base['har_ranking']}\n"
        f"LAYER 1 EMPIRICAL 30D <= -4% DD BASE RATES: {json.dumps(base['emp_base_rates'])}\n"
        f"LAYER 1 CALIBRATED p_breach_30d: {json.dumps(base['calibrated_p_breach_30d'])}\n"
        f"LAYER 1 PORTFOLIO 30D STRESS (%): {stress_30_pct}\n"
        f"LAYER 2 VERIFIED_FILINGS (strictly <= as_of_date): {json.dumps(base['graph_compact'])}\n"
        "Return ONLY the JSON object."
    )

    tool_nums = [
        base["regime_prob"],
        stress_30_pct,
        *base["har_vol_map"].values(),
        *base["emp_base_rates"].values(),
        *base["calibrated_p_breach_30d"].values(),
    ]
    return {
        "row_id": f"{as_of.isoformat()}__{scenario['scenario_key']}",
        "as_of_date": as_of.isoformat(),
        "scenario_key": scenario["scenario_key"],
        "scenario_label": scenario["label"],
        "stress_id": scenario["stress_id"],
        "user_prompt": user_prompt,
        "har_ranking": base["har_ranking"],
        "calibrated_p_breach_30d": base["calibrated_p_breach_30d"],
        "allowed_source_docs": base["verified_docs"],
        "allowed_tool_numbers": sorted({round(float(x), 4) for x in tool_nums}),
        "realized_downside_30d": base["dd30"],
    }


def _score_bundle_response(bundle: dict, raw_text: str) -> tuple[bool, float, float, PredictionPayload | None, str]:
    parsed = _parse_json_prediction(raw_text)
    if not parsed:
        return False, 0.0, 0.0, None, "json_parse_error"

    base_probs = bundle["calibrated_p_breach_30d"]
    raw_probs = parsed.get("sector_stress_probabilities") or {}
    clamped_probs: dict[str, float] = {}
    for sec, bp in base_probs.items():
        cand = raw_probs.get(sec)
        if isinstance(cand, (int, float)):
            clamped_probs[sec] = round(max(0.05, min(0.90, max(bp - 0.10, min(bp + 0.10, float(cand))))), 4)
        else:
            clamped_probs[sec] = bp

    pred = PredictionPayload(
        sector_ranking=[s for s in (parsed.get("sector_ranking") or []) if s in BENCH_SECTORS] or bundle["har_ranking"],
        sector_stress_probabilities=clamped_probs,
        lag_window_days=parsed.get("lag_window_days") if isinstance(parsed.get("lag_window_days"), int) else 30,
        regime_modifier=str(parsed.get("regime_modifier") or ""),
        transmission_mechanism=str(parsed.get("transmission_mechanism") or "") or None,
        invalidation_trigger=str(parsed.get("invalidation_trigger") or "") or None,
        verified_source_docs=[str(d) for d in (parsed.get("verified_source_docs") or []) if isinstance(d, str)],
        reasoning_text=str(parsed.get("reasoning_text") or ""),
        cited_numbers=[float(x) for x in (parsed.get("cited_numbers") or []) if isinstance(x, (int, float))],
    )

    synthetic_trace = [
        {"tool": "layer1_summary", "output": {"nums": bundle["allowed_tool_numbers"]}},
        {
            "tool": "query_graph",
            "output": [
                {
                    "entity_id": "SYNTH",
                    "cost_drivers": [
                        {"evidence": {"verification_status": "VERIFIED_FILING", "source_doc": doc}}
                        for doc in bundle["allowed_source_docs"]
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
        realized_downside_30d=bundle["realized_downside_30d"],
    )
    return True, sc.total_score_100, sc.grounding_score_20, pred, "ok"


def _call_teacher_with_retry(bundle: dict) -> tuple[dict, str, float, int]:
    last_err = ""
    for attempt in range(3):
        try:
            res = call_furnace_llm(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=bundle["user_prompt"],
                temperature=0.0,
                max_tokens=850,
            )
            return bundle, res.text, res.est_cost_usd, res.prompt_tokens + res.completion_tokens
        except Exception as exc:
            last_err = str(exc)
            time.sleep(1.5 * (attempt + 1))
    return bundle, f"ERROR: {last_err}", 0.0, 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Furnace One Phase 2 SFT & GRPO datasets.")
    parser.add_argument("--limit", type=int, default=0, help="Cap total train prompts (0 = full weekly × scenario batch)")
    parser.add_argument("--val-limit", type=int, default=40, help="Number of disjoint dev validation episodes")
    parser.add_argument("--scenarios-per-date", type=int, default=4, help="1..5 scenarios per weekly date")
    parser.add_argument("--workers", type=int, default=6, help="Concurrent Bedrock workers")
    parser.add_argument("--min-score", type=float, default=78.0)
    parser.add_argument("--skip-teacher", action="store_true", help="Only build grpo_train.jsonl (0 LLM calls)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    store = PointInTimeStore()
    graph_store = GraphStore()
    dev_eps, hold_eps = generate_benchmark_episodes(store=store)
    dev_dates = {e.as_of_date for e in dev_eps}
    hold_dates = {e.as_of_date for e in hold_eps}

    # 1. Sample weekly dates strictly disjoint from dev & holdout
    weekly_dates = _sample_weekly_dates(store, excluded=dev_dates | hold_dates)
    n_scen = max(1, min(len(PORTFOLIO_SCENARIOS), args.scenarios_per_date))

    print(
        f"Building PIT bundles: {len(weekly_dates)} weekly dates "
        f"({weekly_dates[0]} .. {weekly_dates[-1]}) × {n_scen} scenarios "
        f"(excluded {len(dev_dates)} dev & {len(hold_dates)} holdout dates)",
        flush=True,
    )

    realized_cache: dict[date, dict[str, float]] = {}
    base_context_cache: dict[date, dict] = {}
    lock = threading.Lock()

    work_pairs: list[tuple[date, dict]] = []
    for i, dt in enumerate(weekly_dates):
        for j in range(n_scen):
            scen = PORTFOLIO_SCENARIOS[(i + j) % len(PORTFOLIO_SCENARIOS)]
            work_pairs.append((dt, scen))
    if args.limit and args.limit > 0:
        work_pairs = work_pairs[: args.limit]

    bundles: list[dict] = []
    for idx, (dt, scen) in enumerate(work_pairs, start=1):
        assert dt <= TRAIN_HARD_CUTOFF
        assert dt not in hold_dates
        b = _build_date_bundle(dt, scen, store, graph_store, realized_cache, base_context_cache, lock)
        if b["realized_downside_30d"]:
            bundles.append(b)
        if idx % 100 == 0 or idx == len(work_pairs):
            print(f"  Precomputed {idx}/{len(work_pairs)} PIT bundles...", flush=True)

    # Disjoint validation pool from dev_2015_2023 (year >= 2020 and <= 2023-12-15)
    val_eps = [e for e in dev_eps if TRAIN_START <= e.as_of_date <= TRAIN_HARD_CUTOFF]
    if len(val_eps) > args.val_limit:
        step = (len(val_eps) - 1) / max(1, args.val_limit - 1)
        val_eps = [val_eps[round(i * step)] for i in range(args.val_limit)]
    val_bundles: list[dict] = []
    for i, ep in enumerate(val_eps):
        assert ep.as_of_date <= TRAIN_HARD_CUTOFF
        assert ep.as_of_date not in hold_dates
        scen = PORTFOLIO_SCENARIOS[i % len(PORTFOLIO_SCENARIOS)]
        vb = _build_date_bundle(ep.as_of_date, scen, store, graph_store, realized_cache, base_context_cache, lock)
        if vb["realized_downside_30d"]:
            val_bundles.append(vb)

    # Always write grpo_train.jsonl (unless dry-run)
    grpo_path = out_dir / "grpo_train.jsonl"
    if not args.dry_run:
        with grpo_path.open("w", encoding="utf-8") as fh:
            for b in bundles:
                fh.write(json.dumps(b) + "\n")
        print(f"Wrote {len(bundles)} GRPO rows -> {grpo_path}", flush=True)

    if args.skip_teacher:
        print("Skipped teacher generation (--skip-teacher).")
        return 0

    def _run_pool(target_bundles: list[dict], label: str) -> tuple[list[dict], float, int, int]:
        kept: list[dict] = []
        total_cost = 0.0
        total_tokens = 0
        errs = 0
        t0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = [ex.submit(_call_teacher_with_retry, b) for b in target_bundles]
            done = 0
            for fut in as_completed(futs):
                done += 1
                b, text, cost, toks = fut.result()
                total_cost += cost
                total_tokens += toks
                if text.startswith("ERROR:"):
                    errs += 1
                    continue
                ok, score, ground, pred, _reason = _score_bundle_response(b, text)
                if ok and pred is not None and score >= args.min_score and ground >= 20.0:
                    kept.append(
                        {
                            "row_id": b["row_id"],
                            "as_of_date": b["as_of_date"],
                            "scenario_key": b["scenario_key"],
                            "score_100": round(score, 2),
                            "grounding_score_20": round(ground, 2),
                            "messages": [
                                {"role": "system", "content": SYSTEM_PROMPT},
                                {"role": "user", "content": b["user_prompt"]},
                                {"role": "assistant", "content": pred.model_dump_json()},
                            ],
                        }
                    )
                if done % 20 == 0 or done == len(target_bundles):
                    elapsed = time.perf_counter() - t0
                    print(
                        f"  [{label}] {done}/{len(target_bundles)} done | kept={len(kept)} "
                        f"({100.0*len(kept)/max(1,done):.1f}%) | errs={errs} | cost=${total_cost:.4f} | {elapsed:.1f}s",
                        flush=True,
                    )
        kept.sort(key=lambda r: r["row_id"])
        return kept, total_cost, total_tokens, errs

    train_kept, tr_cost, tr_toks, tr_errs = _run_pool(bundles, "TRAIN")
    val_kept, va_cost, va_toks, va_errs = _run_pool(val_bundles, "VAL") if not args.dry_run else ([], 0.0, 0, 0)

    if args.dry_run:
        print(
            f"DRY-RUN OK: PIT <= {TRAIN_HARD_CUTOFF} asserted on {len(bundles)} bundles | "
            f"kept={len(train_kept)}/{len(bundles)} ({100.0*len(train_kept)/max(1,len(bundles)):.1f}%) | "
            f"cost=${tr_cost:.4f} | tokens={tr_toks} | errs={tr_errs}"
        )
        return 0

    sft_train_path = out_dir / "sft_train.jsonl"
    sft_val_path = out_dir / "sft_val.jsonl"
    with sft_train_path.open("w", encoding="utf-8") as fh:
        for row in train_kept:
            fh.write(json.dumps(row) + "\n")
    with sft_val_path.open("w", encoding="utf-8") as fh:
        for row in val_kept:
            fh.write(json.dumps(row) + "\n")

    print("\n=== Phase 2 Stage 2A Dataset Summary ===")
    print(f"grpo_train.jsonl : {len(bundles):>5d} rows -> {grpo_path}")
    print(f"sft_train.jsonl  : {len(train_kept):>5d} rows (from {len(bundles)}, gate >= {args.min_score} & grounding=20/20) -> {sft_train_path}")
    print(f"sft_val.jsonl    : {len(val_kept):>5d} rows (from {len(val_bundles)} disjoint dev episodes) -> {sft_val_path}")
    print(f"Teacher Cost USD : ${tr_cost + va_cost:.4f} (train=${tr_cost:.4f}, val=${va_cost:.4f})")
    print(f"Teacher Tokens   : {tr_toks + va_toks:,} | Errors: {tr_errs + va_errs}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
