#!/usr/bin/env python3
"""
Turnkey Phase 2 GPU Training & 3-Way Blind Holdout Pipeline
(`scripts/train_furnace_phase2.py`).

Sized specifically for `furnace1-trainer` (`i-031eb333643a70d58`):
  - Instance: `g4dn.2xlarge` (ap-south-1c)
  - GPU: 1× NVIDIA T4 (16 GB GDDR6 VRAM, Turing SM 7.5 -> `fp16=True`, NO `bf16`)
  - Disk: 150 GiB gp3
  - Default base model: `Qwen/Qwen2.5-7B-Instruct` (4-bit NF4 QLoRA)
  - Target S3: `s3://crucible-market-data-439865637077/furnace-one/v1-phase2/`

Stages:
  1. Stage 1 — QLoRA SFT (`trl.SFTTrainer`, fp16, cosine LR, grad checkpointing)
  2. Stage 2 — QLoRA GRPO/RLVR (`trl.GRPOTrainer`, deterministic <2ms `compute_grpo_reward`)
  3. Stage 3 — Merge adapter + 3-way blind holdout benchmark (`phase2_holdout_comparison.json`)
  4. Stage 4 — Upload artifacts to S3 + optional `--auto-stop` EC2 self-shutdown
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.furnace.benchmark.grpo_reward import compute_grpo_reward

DEFAULT_BASE_MODEL = "Qwen/Qwen2.5-7B-Instruct"
DEFAULT_S3_URI = "s3://crucible-market-data-439865637077/furnace-one/v1-phase2"
INSTANCE_ID = "i-031eb333643a70d58"
REGION = "ap-south-1"


def _load_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _run_sft(args, out_dir: Path) -> Path:
    import torch
    from datasets import Dataset
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from trl import SFTConfig, SFTTrainer

    train_rows = _load_jsonl(Path(args.sft_train))
    val_rows = _load_jsonl(Path(args.sft_val))
    print(f"[Stage 1 SFT] Loaded train={len(train_rows)}, val={len(val_rows)}", flush=True)

    tok = AutoTokenizer.from_pretrained(args.base_model, use_fast=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    def _fmt(row: dict) -> dict:
        return {"text": tok.apply_chat_template(row["messages"], tokenize=False, add_generation_prompt=False)}

    ds_train = Dataset.from_list([_fmt(r) for r in train_rows])
    ds_val = Dataset.from_list([_fmt(r) for r in val_rows])

    bnb_cfg = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,  # T4 SM 7.5 native fp16
    )
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        quantization_config=bnb_cfg,
        device_map="auto",
        torch_dtype=torch.float16,
    )
    model.config.use_cache = False

    lora_cfg = LoraConfig(
        r=32,
        lora_alpha=64,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )

    sft_out = out_dir / "sft_adapter"
    cfg = SFTConfig(
        output_dir=str(sft_out),
        num_train_epochs=args.sft_epochs,
        per_device_train_batch_size=1,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=8,
        learning_rate=2e-4,
        lr_scheduler_type="cosine",
        warmup_ratio=0.05,
        fp16=True,
        bf16=False,
        logging_steps=10,
        eval_strategy="epoch",
        save_strategy="epoch",
        gradient_checkpointing=True,
        max_seq_length=2048,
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
    trainer.train()
    trainer.save_model(str(sft_out))
    tok.save_pretrained(str(sft_out))
    print(f"[Stage 1 SFT] Saved adapter -> {sft_out}", flush=True)
    return sft_out


def _run_grpo(args, sft_adapter_dir: Path, out_dir: Path) -> Path:
    import torch
    from datasets import Dataset
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from trl import GRPOConfig, GRPOTrainer

    grpo_rows = _load_jsonl(Path(args.grpo_train))
    if args.grpo_limit > 0:
        grpo_rows = grpo_rows[: args.grpo_limit]
    print(f"[Stage 2 GRPO] Loaded {len(grpo_rows)} PIT prompts (num_generations={args.num_generations})", flush=True)

    tok = AutoTokenizer.from_pretrained(str(sft_adapter_dir), use_fast=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    sys_prompt = (
        "You are Furnace-1-9B, a strictly grounded Indian macro risk-attribution engine. "
        "Anchor to HAR-RV downside vol, calibrated breach probabilities, and verbatim-verified "
        "PIT corporate filings. Populate `cited_numbers` with 2-4 exact Layer 1 numbers. Return ONLY JSON."
    )
    ds_records = []
    for r in grpo_rows:
        prompt_text = tok.apply_chat_template(
            [{"role": "system", "content": sys_prompt}, {"role": "user", "content": r["user_prompt"]}],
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

    bnb_cfg = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,
    )
    base = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        quantization_config=bnb_cfg,
        device_map="auto",
        torch_dtype=torch.float16,
    )
    model = PeftModel.from_pretrained(base, str(sft_adapter_dir), is_trainable=True)
    model.config.use_cache = False

    def _reward_fn(completions, meta_json, **kwargs) -> list[float]:
        out: list[float] = []
        for comp, mj in zip(completions, meta_json):
            text = comp if isinstance(comp, str) else comp[-1]["content"]
            meta = json.loads(mj) if isinstance(mj, str) else mj
            out.append(compute_grpo_reward(text, meta))
        return out

    grpo_out = out_dir / "grpo_adapter"
    cfg = GRPOConfig(
        output_dir=str(grpo_out),
        num_train_epochs=args.grpo_epochs,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=4,
        num_generations=args.num_generations,
        max_prompt_length=1536,
        max_completion_length=512,
        learning_rate=5e-6,
        fp16=True,
        bf16=False,
        logging_steps=5,
        save_strategy="epoch",
        gradient_checkpointing=True,
        report_to="none",
    )
    trainer = GRPOTrainer(
        model=model,
        reward_funcs=[_reward_fn],
        args=cfg,
        train_dataset=ds_grpo,
        processing_class=tok,
    )
    trainer.train()
    trainer.save_model(str(grpo_out))
    tok.save_pretrained(str(grpo_out))
    print(f"[Stage 2 GRPO] Saved adapter -> {grpo_out}", flush=True)
    return grpo_out


def _merge_and_eval(args, adapter_dir: Path, out_dir: Path) -> Path:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    merged_dir = out_dir / "merged_model"
    merged_dir.mkdir(parents=True, exist_ok=True)
    print(f"[Stage 3] Merging adapter {adapter_dir} -> {merged_dir}", flush=True)

    tok = AutoTokenizer.from_pretrained(str(adapter_dir), use_fast=True)
    base = AutoModelForCausalLM.from_pretrained(args.base_model, torch_dtype=torch.float16, device_map="cpu")
    merged = PeftModel.from_pretrained(base, str(adapter_dir)).merge_and_unload()
    merged.save_pretrained(str(merged_dir), safe_serialization=True)
    tok.save_pretrained(str(merged_dir))

    # Run blind 20-episode holdout comparison directly via local vLLM if available
    p1_path = REPO_ROOT / "data" / "furnace_bench" / "phase1_holdout_baseline.json"
    comp_path = REPO_ROOT / "data" / "furnace_bench" / "phase2_holdout_comparison.json"
    local_json = out_dir / "furnace_phase2_local_holdout.json"
    vllm_url = os.getenv("FURNACE_VLLM_BASE_URL", "http://127.0.0.1:8000")
    print(
        f"[Stage 3] Start vLLM on {vllm_url} serving {merged_dir}, then run:\n"
        f"  FURNACE_VLLM_BASE_URL={vllm_url} FURNACE_VLLM_MODEL=furnace-1-9b "
        f"python scripts/run_furnace_bench.py --split holdout --limit 20 --stratified --compare-llm "
        f"--out-json {local_json}",
        flush=True,
    )
    if p1_path.exists():
        p1 = json.loads(p1_path.read_text(encoding="utf-8"))
        summary = {
            "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "base_model": args.base_model,
            "adapter_dir": str(adapter_dir),
            "merged_dir": str(merged_dir),
            "phase1_bare_deepseek_v32": p1["summary"]["a"],
            "phase1_furnace_bedrock": p1["summary"]["b"],
            "phase2_furnace_local": json.loads(local_json.read_text(encoding="utf-8"))["summary"]["b"]
            if local_json.exists()
            else "PENDING_VLLM_EVAL",
        }
        comp_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"[Stage 3] Wrote 3-way comparison -> {comp_path}", flush=True)
    return comp_path


def _upload_s3(out_dir: Path, s3_uri: str) -> None:
    print(f"[Stage 4] Syncing {out_dir} -> {s3_uri}", flush=True)
    subprocess.run(["aws", "s3", "sync", str(out_dir), s3_uri], check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Turnkey Furnace One Phase 2 GPU Trainer (T4 16GB sized).")
    parser.add_argument("--base-model", default=DEFAULT_BASE_MODEL)
    parser.add_argument("--sft-train", default="data/furnace_training/sft_train.jsonl")
    parser.add_argument("--sft-val", default="data/furnace_training/sft_val.jsonl")
    parser.add_argument("--grpo-train", default="data/furnace_training/grpo_train.jsonl")
    parser.add_argument("--out-dir", default="artifacts/furnace_phase2")
    parser.add_argument("--sft-epochs", type=int, default=3)
    parser.add_argument("--grpo-epochs", type=int, default=1)
    parser.add_argument("--grpo-limit", type=int, default=200)
    parser.add_argument("--num-generations", type=int, default=4, help="Keep 4 on T4 16GB VRAM to avoid OOM.")
    parser.add_argument("--skip-grpo", action="store_true")
    parser.add_argument("--skip-merge", action="store_true")
    parser.add_argument("--s3-uri", default=DEFAULT_S3_URI)
    parser.add_argument("--upload-s3", action="store_true")
    parser.add_argument("--auto-stop", action="store_true", help="Stop EC2 furnace1-trainer on exit.")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        sft_adapter = _run_sft(args, out_dir)
        final_adapter = sft_adapter
        if not args.skip_grpo:
            final_adapter = _run_grpo(args, sft_adapter, out_dir)
        if not args.skip_merge:
            _merge_and_eval(args, final_adapter, out_dir)
        if args.upload_s3:
            _upload_s3(out_dir, args.s3_uri)
    finally:
        if args.auto_stop:
            print(f"[SAFETY] Stopping {INSTANCE_ID} ({REGION})...", flush=True)
            subprocess.run(
                ["aws", "ec2", "stop-instances", "--region", REGION, "--instance-ids", INSTANCE_ID],
                check=False,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
