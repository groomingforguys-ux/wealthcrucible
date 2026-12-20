#!/usr/bin/env python3
"""
Turnkey Phase 2 GPU Training & 4-Way Blind Holdout Pipeline
(`scripts/train_furnace_phase2.py`).

Hardened specifically for `furnace1-trainer` (`i-031eb333643a70d58`):
  - Instance: `g4dn.2xlarge` (ap-south-1c)
  - GPU: 1× NVIDIA T4 (16 GB GDDR6 VRAM, Turing SM 7.5 -> `fp16=True`, NO `bf16`)
  - Attention: `attn_implementation="sdpa"`
  - Optimizer: `paged_adamw_8bit` + gradient checkpointing
  - Disk: 150 GiB gp3
  - Default base model: `Qwen/Qwen2.5-7B-Instruct` (4-bit NF4 QLoRA)
  - Target S3: `s3://crucible-market-data-439865637077/furnace-one/v1-phase2/`

Stages:
  1. Stage 1 — QLoRA SFT (`trl.SFTTrainer`), saved to `outputs/furnace1_sft_adapter`,
               followed by a 5-episode `sft_val.jsonl` schema + score sanity check.
  2. Stage 2 — QLoRA GRPO/RLVR (`trl.GRPOTrainer`, `num_generations=4`,
               `max_completion_length=512`, deterministic <2ms `compute_grpo_reward`).
  3. Stage 3 — Local **4-bit NF4 inference** (never fp16 reload on T4!) on the exact
               20 blind holdout `episode_id`s from `phase1_holdout_baseline.json`,
               evaluating BOTH `Furnace-1-7B (SFT)` and `Furnace-1-7B (SFT+GRPO)`.
               Outputs `data/furnace_bench/phase2_holdout_comparison.json`.
  4. Stage 4 — Merge final LoRA adapter on CPU RAM, sync adapter/merged weights/logs/
               comparison JSON to S3, and crash-proof `--auto-stop` EC2 self-shutdown.
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import subprocess
import sys
import time
import traceback
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.furnace.benchmark.grpo_reward import _parse_json, compute_grpo_reward

DEFAULT_BASE_MODEL = "Qwen/Qwen2.5-7B-Instruct"
DEFAULT_S3_URI = "s3://crucible-market-data-439865637077/furnace-one/v1-phase2"
INSTANCE_ID = "i-031eb333643a70d58"
REGION = "ap-south-1"

GRPO_SYSTEM_PROMPT = (
    "You are Furnace-1-9B, a strictly grounded Indian macro risk-attribution engine. "
    "Anchor `sector_ranking` (#1 MOST VULNERABLE -> #8 MOST RESILIENT) to HAR-RV downside vol, "
    "and `sector_stress_probabilities` to `calibrated_p_breach_30d` (adjust <= +/-0.10 only with "
    "verified filing evidence). Only cite `source_doc` strings present in LAYER 2 VERIFIED_FILINGS. "
    "You MUST populate `cited_numbers` with 2 to 4 exact unrounded Layer 1 numbers. Return ONLY JSON."
)


def _load_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _cleanup_gpu() -> None:
    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.ipc_collect()
    except Exception:
        pass


def _cast_trainable_for_t4(model) -> None:
    """T4 (SM 7.5) GradScaler rejects BFloat16 trainable params; cast them to FP32."""
    import torch

    for param in model.parameters():
        if param.requires_grad and param.dtype == torch.bfloat16:
            param.data = param.data.to(torch.float32)


def _get_bnb_config():
    import torch
    from transformers import BitsAndBytesConfig

    return BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,  # T4 SM 7.5 native fp16
    )


def _log_vram(tag: str) -> None:
    try:
        import torch

        if torch.cuda.is_available():
            alloc = torch.cuda.memory_allocated() / (1024**3)
            resv = torch.cuda.memory_reserved() / (1024**3)
            peak = torch.cuda.max_memory_allocated() / (1024**3)
            print(f"[VRAM {tag}] alloc={alloc:.2f}GB reserved={resv:.2f}GB peak={peak:.2f}GB", flush=True)
    except Exception:
        pass


def _generate_one(model, tok, system_prompt: str, user_prompt: str, max_new_tokens: int = 512) -> tuple[str, float, int]:
    import torch

    prompt_text = tok.apply_chat_template(
        [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        tokenize=False,
        add_generation_prompt=True,
    )
    inputs = tok(prompt_text, return_tensors="pt", truncation=True, max_length=1664).to(model.device)
    t0 = time.perf_counter()
    with torch.inference_mode():
        out_ids = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=tok.pad_token_id or tok.eos_token_id,
            eos_token_id=tok.eos_token_id,
        )
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    gen_ids = out_ids[0][inputs["input_ids"].shape[1] :]
    text = tok.decode(gen_ids, skip_special_tokens=True)
    total_toks = int(inputs["input_ids"].shape[1] + gen_ids.shape[0])
    return text, latency_ms, total_toks


def _run_sft_val_check(args, sft_adapter_dir: Path, n_check: int = 5) -> dict:
    """Quick 5-episode sft_val.jsonl schema + score check using 4-bit NF4 local inference."""
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    val_rows = _load_jsonl(Path(args.sft_val))[:n_check]
    print(f"[Stage 1B Val Check] Evaluating {len(val_rows)} sft_val episodes on 4-bit NF4...", flush=True)
    tok = AutoTokenizer.from_pretrained(str(sft_adapter_dir), use_fast=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    base = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        quantization_config=_get_bnb_config(),
        device_map="auto",
        dtype=torch.float16,
        attn_implementation="sdpa",
    )
    model = PeftModel.from_pretrained(base, str(sft_adapter_dir))
    model.eval()

    valid_json = 0
    has_cited_nums = 0
    latencies = []
    for i, r in enumerate(val_rows, start=1):
        msgs = r["messages"]
        sys_p, usr_p = msgs[0]["content"], msgs[1]["content"]
        text, lat, _ = _generate_one(model, tok, sys_p, usr_p, max_new_tokens=512)
        latencies.append(lat)
        parsed = _parse_json(text)
        ok = bool(parsed and isinstance(parsed.get("sector_ranking"), list) and isinstance(parsed.get("sector_stress_probabilities"), dict))
        if ok:
            valid_json += 1
        if ok and parsed.get("cited_numbers"):
            has_cited_nums += 1
        print(f"  [VAL {i}/{len(val_rows)}] json_ok={ok} cited_nums={bool(parsed.get('cited_numbers'))} lat={lat:.0f}ms", flush=True)

    summary = {
        "n_checked": len(val_rows),
        "valid_json_count": valid_json,
        "valid_json_rate": round(valid_json / max(1, len(val_rows)), 3),
        "non_empty_cited_nums_count": has_cited_nums,
        "avg_latency_ms": round(sum(latencies) / max(1, len(latencies)), 1),
    }
    print(f"[Stage 1B Val Check] Summary: {json.dumps(summary)}", flush=True)
    del model, base
    _cleanup_gpu()
    return summary


def _run_sft(args, out_dir: Path) -> Path:
    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import SFTConfig, SFTTrainer

    train_rows = _load_jsonl(Path(args.sft_train))
    val_rows = _load_jsonl(Path(args.sft_val))
    if args.smoke_test:
        train_rows = train_rows[:4]
        val_rows = val_rows[:2]
    print(f"[Stage 1 SFT] Loaded train={len(train_rows)}, val={len(val_rows)} (smoke={args.smoke_test})", flush=True)

    tok = AutoTokenizer.from_pretrained(args.base_model, use_fast=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    def _fmt(row: dict) -> dict:
        return {"text": tok.apply_chat_template(row["messages"], tokenize=False, add_generation_prompt=False)}

    ds_train = Dataset.from_list([_fmt(r) for r in train_rows])
    ds_val = Dataset.from_list([_fmt(r) for r in val_rows])

    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        quantization_config=_get_bnb_config(),
        device_map="auto",
        dtype=torch.float16,
        attn_implementation="sdpa",
    )
    model.config.use_cache = False
    model.config.pretraining_tp = 1
    _cast_trainable_for_t4(model)

    lora_cfg = LoraConfig(
        r=32,
        lora_alpha=64,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )

    sft_out = Path(args.sft_adapter_dir)
    sft_out.mkdir(parents=True, exist_ok=True)
    max_steps = 2 if args.smoke_test else -1
    cfg = SFTConfig(
        output_dir=str(sft_out),
        num_train_epochs=1 if args.smoke_test else args.sft_epochs,
        max_steps=max_steps,
        per_device_train_batch_size=1,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=2 if args.smoke_test else 8,
        optim="paged_adamw_8bit",
        learning_rate=2e-4,
        lr_scheduler_type="cosine",
        warmup_steps=1 if args.smoke_test else 10,
        fp16=True,
        bf16=False,
        logging_steps=1 if args.smoke_test else 10,
        eval_strategy="no" if args.smoke_test else "epoch",
        save_strategy="epoch" if not args.smoke_test else "no",
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        max_length=1792,
        dataset_text_field="text",
        report_to="none",
    )
    trainer = SFTTrainer(
        model=model,
        args=cfg,
        train_dataset=ds_train,
        eval_dataset=ds_val,
        processing_class=tok,
        peft_config=lora_cfg,
    )
    _cast_trainable_for_t4(trainer.model)
    trainer.train()
    trainer.save_model(str(sft_out))
    tok.save_pretrained(str(sft_out))
    _log_vram("SFT_END")
    print(f"[Stage 1 SFT] Saved adapter -> {sft_out}", flush=True)

    # Save training log history
    (out_dir / "sft_log_history.json").write_text(json.dumps(trainer.state.log_history, indent=2), encoding="utf-8")

    del trainer, model
    _cleanup_gpu()
    return sft_out


def _run_grpo(args, sft_adapter_dir: Path, out_dir: Path) -> Path:
    import torch
    from datasets import Dataset
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import GRPOConfig, GRPOTrainer

    grpo_rows = _load_jsonl(Path(args.grpo_train))
    if args.smoke_test:
        grpo_rows = grpo_rows[:2]
    elif args.grpo_limit > 0:
        # Evenly sample across chronological range so GRPO sees 2021-2023 regimes
        step = max(1, len(grpo_rows) // args.grpo_limit)
        grpo_rows = grpo_rows[::step][: args.grpo_limit]
    print(
        f"[Stage 2 GRPO] Loaded {len(grpo_rows)} PIT prompts (num_generations={args.num_generations}, smoke={args.smoke_test})",
        flush=True,
    )

    tok = AutoTokenizer.from_pretrained(str(sft_adapter_dir), use_fast=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    ds_records = []
    for r in grpo_rows:
        prompt_text = tok.apply_chat_template(
            [{"role": "system", "content": GRPO_SYSTEM_PROMPT}, {"role": "user", "content": r["user_prompt"]}],
            tokenize=False,
            add_generation_prompt=True,
        )
        ds_records.append(
            {
                "prompt": prompt_text,
                "meta_json": json.dumps(
                    {
                        "har_ranking": r["har_ranking"],
                        "calibrated_p_breach_30d": r["calibrated_p_breach_30d"],
                        "allowed_source_docs": r["allowed_source_docs"],
                        "allowed_tool_numbers": r["allowed_tool_numbers"],
                        "realized_downside_30d": r["realized_downside_30d"],
                    }
                ),
            }
        )
    ds_grpo = Dataset.from_list(ds_records)

    base = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        quantization_config=_get_bnb_config(),
        device_map="auto",
        dtype=torch.float16,
        attn_implementation="sdpa",
    )
    model = PeftModel.from_pretrained(base, str(sft_adapter_dir), is_trainable=True)
    model.config.use_cache = False
    _cast_trainable_for_t4(model)

    def _reward_fn(completions, meta_json, **kwargs) -> list[float]:
        out: list[float] = []
        for comp, mj in zip(completions, meta_json):
            text = comp if isinstance(comp, str) else comp[-1]["content"]
            meta = json.loads(mj) if isinstance(mj, str) else mj
            out.append(compute_grpo_reward(text, meta))
        return out

    grpo_out = out_dir / "grpo_adapter"
    grpo_out.mkdir(parents=True, exist_ok=True)
    cfg = GRPOConfig(
        output_dir=str(grpo_out),
        num_train_epochs=1 if args.smoke_test else args.grpo_epochs,
        max_steps=1 if args.smoke_test else -1,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=4,
        num_generations=args.num_generations,
        max_completion_length=512,
        optim="paged_adamw_8bit",
        learning_rate=5e-6,
        fp16=True,
        bf16=False,
        logging_steps=1 if args.smoke_test else 5,
        save_strategy="epoch" if not args.smoke_test else "no",
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        report_to="none",
    )
    trainer = GRPOTrainer(
        model=model,
        reward_funcs=[_reward_fn],
        args=cfg,
        train_dataset=ds_grpo,
        processing_class=tok,
    )
    _cast_trainable_for_t4(trainer.model)
    trainer.train()
    trainer.save_model(str(grpo_out))
    tok.save_pretrained(str(grpo_out))
    _log_vram("GRPO_END")
    print(f"[Stage 2 GRPO] Saved adapter -> {grpo_out}", flush=True)

    (out_dir / "grpo_log_history.json").write_text(json.dumps(trainer.state.log_history, indent=2), encoding="utf-8")

    del trainer, model, base
    _cleanup_gpu()
    return grpo_out


def _eval_adapter_on_holdout(base_model: str, adapter_dir: Path, label: str, episode_ids: list[str]) -> dict:
    """Actual local 4-bit NF4 inference on the EXACT blind holdout episode IDs."""
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    from src.furnace.agent.orchestrator import _gather_pit_context
    from src.furnace.benchmark.episodes import (
        BENCH_SECTORS,
        generate_benchmark_episodes,
        get_forward_downside_drawdowns,
    )
    from src.furnace.benchmark.scorer import PredictionPayload, score_prediction
    from src.furnace.graph import GraphStore
    from src.furnace.pit_store import PointInTimeStore

    store = PointInTimeStore()
    graph_store = GraphStore()
    _dev, hold_eps = generate_benchmark_episodes(store=store)
    ep_map = {e.episode_id: e for e in hold_eps}
    selected = [ep_map[eid] for eid in episode_ids if eid in ep_map]

    print(f"[Stage 3 Eval] Running 4-bit NF4 '{label}' on {len(selected)} exact holdout episodes...", flush=True)
    tok = AutoTokenizer.from_pretrained(str(adapter_dir), use_fast=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    base = AutoModelForCausalLM.from_pretrained(
        base_model,
        quantization_config=_get_bnb_config(),
        device_map="auto",
        dtype=torch.float16,
        attn_implementation="sdpa",
    )
    model = PeftModel.from_pretrained(base, str(adapter_dir))
    model.eval()

    scores = []
    latencies = []
    tokens = []
    per_ep = []

    for i, ep in enumerate(selected, start=1):
        t0_tools = time.perf_counter()
        tool_trace, _verified_docs, har, regime, stress = _gather_pit_context(ep, store, graph_store)
        tool_ms = (time.perf_counter() - t0_tools) * 1000.0
        dd30 = get_forward_downside_drawdowns(store, ep.as_of_date, horizon=30)

        graph_compact = [
            {
                "entity": g["entity_id"],
                "effective_from": g["effective_from"],
                "drivers": [
                    {
                        "input": cd["input_name"],
                        "proxy": cd["proxy_series"],
                        "source_doc": cd["evidence"]["source_doc"],
                        "period": cd.get("applicable_fiscal_period"),
                        "quote": cd["evidence"]["evidence_quote"][:130],
                    }
                    for cd in g.get("cost_drivers", [])
                    if cd.get("evidence", {}).get("verification_status") == "VERIFIED_FILING"
                ],
            }
            for g in tool_trace[4]["output"]
        ]
        har_vol_map = {s: f.har_forecast_downside_vol_30d_pct for s, f in har.forecasts.items()}
        user_prompt = (
            f"As of Date: {ep.as_of_date.isoformat()}\n"
            f"Portfolio Focus: Broad Sector Risk Audit (Scenario: BRENT_PLUS_2SIGMA_USDINR_SPIKE)\n"
            f"LAYER 1 REGIME: {regime.regime_label} (prob={regime.probabilities[regime.regime_label]:.4f})\n"
            f"LAYER 1 HAR-RV FORECAST 30D DOWNSIDE VOL (%): {json.dumps(har_vol_map)}\n"
            f"LAYER 1 HAR-RV VULNERABILITY RANKING (#1 MOST VULNERABLE -> #8 MOST RESILIENT): {har.vulnerability_ranking}\n"
            f"LAYER 1 EMPIRICAL 30D <= -4% DD BASE RATES: {json.dumps(har.empirical_base_rates)}\n"
            f"LAYER 1 CALIBRATED p_breach_30d: {json.dumps(har.calibrated_p_breach_30d)}\n"
            f"LAYER 1 PORTFOLIO 30D STRESS (%): {stress.expected_30d_pct}\n"
            f"LAYER 2 VERIFIED_FILINGS (strictly <= as_of_date): {json.dumps(graph_compact)}\n"
            "Return ONLY the JSON object."
        )

        text, llm_ms, total_toks = _generate_one(model, tok, GRPO_SYSTEM_PROMPT, user_prompt, max_new_tokens=512)
        parsed = _parse_json(text)
        raw_probs = parsed.get("sector_stress_probabilities") or {}
        clamped_probs = {}
        for sec, bp in har.calibrated_p_breach_30d.items():
            cand = raw_probs.get(sec)
            if isinstance(cand, (int, float)):
                clamped_probs[sec] = round(max(0.05, min(0.90, max(bp - 0.10, min(bp + 0.10, float(cand))))), 4)
            else:
                clamped_probs[sec] = bp

        pred = PredictionPayload(
            sector_ranking=[s for s in (parsed.get("sector_ranking") or []) if s in BENCH_SECTORS] or har.vulnerability_ranking,
            sector_stress_probabilities=clamped_probs,
            lag_window_days=parsed.get("lag_window_days") if isinstance(parsed.get("lag_window_days"), int) else 30,
            regime_modifier=str(parsed.get("regime_modifier") or regime.regime_label),
            transmission_mechanism=str(parsed.get("transmission_mechanism") or "") or None,
            invalidation_trigger=str(parsed.get("invalidation_trigger") or "") or None,
            verified_source_docs=[str(d) for d in (parsed.get("verified_source_docs") or []) if isinstance(d, str)],
            reasoning_text=str(parsed.get("reasoning_text") or ""),
            cited_numbers=[float(x) for x in (parsed.get("cited_numbers") or []) if isinstance(x, (int, float))],
        )
        sc = score_prediction(pred, ep.realized_excess_30d, ep.realized_excess_90d, tool_trace, realized_downside_30d=dd30)
        tot_ms = round(tool_ms + llm_ms, 1)
        scores.append(sc)
        latencies.append(tot_ms)
        tokens.append(total_toks)
        per_ep.append(
            {
                "episode_id": ep.episode_id,
                "as_of_date": ep.as_of_date.isoformat(),
                "total_score_100": sc.total_score_100,
                "tail_risk_score_30": sc.tail_risk_score_30,
                "causal_score_30": sc.causal_score_30,
                "calibration_score_20": sc.calibration_score_20,
                "grounding_score_20": sc.grounding_score_20,
                "verified_citations_matched": sc.verified_citations_matched,
                "latency_ms": tot_ms,
                "total_tokens": total_toks,
            }
        )
        print(
            f"  [{label} {i:02d}/{len(selected)}] {ep.as_of_date} | total={sc.total_score_100:5.1f} "
            f"(rank={sc.tail_risk_score_30:4.1f}, caus={sc.causal_score_30:4.1f}, cal={sc.calibration_score_20:4.1f}, grnd={sc.grounding_score_20:4.1f}) "
            f"| {tot_ms:.0f}ms",
            flush=True,
        )

    del model, base
    _cleanup_gpu()

    def _avg(attr: str) -> float:
        return round(sum(getattr(x, attr) for x in scores) / max(1, len(scores)), 2)

    return {
        "label": label,
        "n_episodes": len(selected),
        "total_score_100": _avg("total_score_100"),
        "tail_risk_score_30": _avg("tail_risk_score_30"),
        "causal_score_30": _avg("causal_score_30"),
        "calibration_score_20": _avg("calibration_score_20"),
        "grounding_score_20": _avg("grounding_score_20"),
        "avg_latency_ms": round(sum(latencies) / max(1, len(latencies)), 1),
        "total_tokens": sum(tokens),
        "episodes": per_ep,
    }


def _merge_on_cpu(base_model: str, adapter_dir: Path, merged_dir: Path) -> None:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    merged_dir.mkdir(parents=True, exist_ok=True)
    print(f"[Stage 4 Merge] Merging {adapter_dir} -> {merged_dir} on CPU RAM...", flush=True)
    tok = AutoTokenizer.from_pretrained(str(adapter_dir), use_fast=True)
    base = AutoModelForCausalLM.from_pretrained(base_model, torch_dtype=torch.float16, device_map="cpu")
    merged = PeftModel.from_pretrained(base, str(adapter_dir)).merge_and_unload()
    merged.save_pretrained(str(merged_dir), safe_serialization=True)
    tok.save_pretrained(str(merged_dir))
    del merged, base
    gc.collect()
    print(f"[Stage 4 Merge] Saved merged fp16 weights -> {merged_dir}", flush=True)


def _upload_s3(out_dir: Path, s3_uri: str, comp_path: Path | None = None) -> None:
    try:
        if out_dir.exists():
            print(f"[Stage 4 S3] Syncing {out_dir} -> {s3_uri}", flush=True)
            subprocess.run(["aws", "s3", "sync", str(out_dir), s3_uri, "--only-show-errors"], check=True)
        if comp_path and comp_path.exists():
            subprocess.run(
                ["aws", "s3", "cp", str(comp_path), f"{s3_uri}/phase2_holdout_comparison.json", "--only-show-errors"],
                check=True,
            )
    except Exception as exc:
        print(f"[WARN S3 Upload] {exc}", flush=True)


def _stop_self_ec2() -> None:
    inst_id = INSTANCE_ID
    try:
        token_req = urllib.request.Request(
            "http://169.254.169.254/latest/api/token",
            method="PUT",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"},
        )
        token = urllib.request.urlopen(token_req, timeout=2).read().decode()
        id_req = urllib.request.Request(
            "http://169.254.169.254/latest/meta-data/instance-id",
            headers={"X-aws-ec2-metadata-token": token},
        )
        inst_id = urllib.request.urlopen(id_req, timeout=2).read().decode().strip()
    except Exception:
        pass
    print(f"[SAFETY] Stopping {inst_id} ({REGION})...", flush=True)
    res = subprocess.run(
        ["aws", "ec2", "stop-instances", "--region", REGION, "--instance-ids", inst_id],
        check=False,
    )
    if res.returncode != 0:
        print("[SAFETY] ec2:StopInstances failed — falling back to `sudo shutdown -h now`", flush=True)
        subprocess.run(["sudo", "shutdown", "-h", "now"], check=False)


def main() -> int:
    parser = argparse.ArgumentParser(description="Hardened Furnace One Phase 2 GPU Trainer (T4 16GB).")
    parser.add_argument("--base-model", default=DEFAULT_BASE_MODEL)
    parser.add_argument("--sft-train", default="data/furnace_training/sft_train.jsonl")
    parser.add_argument("--sft-val", default="data/furnace_training/sft_val.jsonl")
    parser.add_argument("--grpo-train", default="data/furnace_training/grpo_train.jsonl")
    parser.add_argument("--sft-adapter-dir", default="outputs/furnace1_sft_adapter")
    parser.add_argument("--out-dir", default="artifacts/furnace_phase2")
    parser.add_argument("--sft-epochs", type=int, default=3)
    parser.add_argument("--grpo-epochs", type=int, default=1)
    parser.add_argument("--grpo-limit", type=int, default=150)
    parser.add_argument("--num-generations", type=int, default=4, help="Keep 4 on T4 16GB VRAM.")
    parser.add_argument("--smoke-test", action="store_true", help="2 SFT steps + 1 GRPO step + 1 eval ep.")
    parser.add_argument("--skip-grpo", action="store_true")
    parser.add_argument("--skip-merge", action="store_true")
    parser.add_argument("--s3-uri", default=DEFAULT_S3_URI)
    parser.add_argument("--upload-s3", action="store_true")
    parser.add_argument("--auto-stop", action="store_true", help="Crash-proof EC2 stop on exit.")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    comp_path = REPO_ROOT / "data" / "furnace_bench" / "phase2_holdout_comparison.json"
    t_start = time.perf_counter()
    exit_code = 0

    try:
        # Stage 1: QLoRA SFT + 5-episode val sanity check
        sft_adapter = _run_sft(args, out_dir)
        val_summary = _run_sft_val_check(args, sft_adapter, n_check=1 if args.smoke_test else 5)
        (out_dir / "sft_val_check.json").write_text(json.dumps(val_summary, indent=2), encoding="utf-8")

        # Stage 2: QLoRA GRPO/RLVR
        final_adapter = sft_adapter
        if not args.skip_grpo:
            final_adapter = _run_grpo(args, sft_adapter, out_dir)

        # Stage 3: Actual 4-bit NF4 holdout eval for BOTH SFT and SFT+GRPO
        p1_path = REPO_ROOT / "data" / "furnace_bench" / "phase1_holdout_baseline.json"
        if p1_path.exists():
            p1 = json.loads(p1_path.read_text(encoding="utf-8"))
            ep_ids = [e["episode_id"] for e in p1["episodes"]]
            if args.smoke_test:
                ep_ids = ep_ids[:1]
            sft_eval = _eval_adapter_on_holdout(args.base_model, sft_adapter, "Furnace-1-7B (SFT)", ep_ids)
            grpo_eval = (
                _eval_adapter_on_holdout(args.base_model, final_adapter, "Furnace-1-7B (SFT+GRPO)", ep_ids)
                if not args.skip_grpo
                else None
            )
            comparison = {
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "base_model": args.base_model,
                "smoke_test": args.smoke_test,
                "runtime_minutes": round((time.perf_counter() - t_start) / 60.0, 2),
                "sft_val_check": val_summary,
                "bare_deepseek_v32": p1["summary"]["a"],
                "furnace_p1_bedrock": p1["summary"]["b"],
                "furnace_1_7b_sft": {k: v for k, v in sft_eval.items() if k != "episodes"},
                "furnace_1_7b_sft_grpo": {k: v for k, v in grpo_eval.items() if k != "episodes"} if grpo_eval else None,
                "sft_episodes": sft_eval["episodes"],
                "grpo_episodes": grpo_eval["episodes"] if grpo_eval else None,
            }
            comp_path.parent.mkdir(parents=True, exist_ok=True)
            comp_path.write_text(json.dumps(comparison, indent=2), encoding="utf-8")
            (out_dir / "phase2_holdout_comparison.json").write_text(json.dumps(comparison, indent=2), encoding="utf-8")
            print(f"[Stage 3] Saved 4-way holdout comparison -> {comp_path}", flush=True)

        # Stage 4: Merge final adapter on CPU RAM
        if not args.skip_merge and not args.smoke_test:
            _merge_on_cpu(args.base_model, final_adapter, out_dir / "merged_model")
    except Exception:
        exit_code = 1
        err_txt = traceback.format_exc()
        print(err_txt, flush=True)
        (out_dir / "error_traceback.log").write_text(err_txt, encoding="utf-8")
    finally:
        if args.upload_s3:
            _upload_s3(out_dir, args.s3_uri, comp_path=comp_path)
        if args.auto_stop:
            _stop_self_ec2()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
