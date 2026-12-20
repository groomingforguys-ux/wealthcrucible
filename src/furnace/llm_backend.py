"""
Provider-agnostic LLM chat helper for Furnace One (`src/furnace/llm_backend.py`).

Supports:
  1. OpenRouter (`OPENROUTER_API_KEY`, `OPENROUTER_BASE_URL`, `LLM_PRIMARY_MODEL`)
  2. Azure OpenAI (`AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_PRIMARY_DEPLOYMENT`)
  3. Local OpenAI-compatible vLLM (`FURNACE_VLLM_BASE_URL`, `FURNACE_VLLM_MODEL`)

Returns `(text, latency_ms, total_tokens, est_cost_usd)` so benchmarks can track
real latency and token cost without printing secrets.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path

import requests

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_dotenv_if_needed() -> None:
    env_path = REPO_ROOT / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


@dataclass
class LLMCallResult:
    text: str
    provider: str
    model: str
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    est_cost_usd: float


def _estimate_cost(model: str, prompt_tok: int, comp_tok: int) -> float:
    m = model.lower()
    if "deepseek" in m:
        return (prompt_tok * 0.27 + comp_tok * 1.10) / 1_000_000.0
    if "gpt-4o-mini" in m:
        return (prompt_tok * 0.15 + comp_tok * 0.60) / 1_000_000.0
    if "sonnet" in m or "claude" in m:
        return (prompt_tok * 3.00 + comp_tok * 15.00) / 1_000_000.0
    return (prompt_tok * 0.50 + comp_tok * 1.50) / 1_000_000.0


def call_furnace_llm(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.0,
    max_tokens: int = 1024,
    prefer: str | None = None,
    timeout: int = 45,
) -> LLMCallResult:
    """Call configured OpenRouter / Azure OpenAI / vLLM endpoint via raw HTTP."""
    _load_dotenv_if_needed()

    vllm_url = os.getenv("FURNACE_VLLM_BASE_URL", "").rstrip("/")
    or_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    or_base = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
    or_model = os.getenv("LLM_PRIMARY_MODEL", "deepseek/deepseek-chat").strip()

    az_key = os.getenv("AZURE_OPENAI_API_KEY", "").strip()
    az_base = os.getenv("AZURE_OPENAI_ENDPOINT", "").rstrip("/")
    az_ver = os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21").strip()
    az_dep = os.getenv("AZURE_OPENAI_PRIMARY_DEPLOYMENT", "gpt-4o-mini").strip()

    order: list[str] = []
    if prefer:
        order.append(prefer.lower())
    if vllm_url:
        order.append("vllm")
    if or_key:
        order.append("openrouter")
    if az_key and az_base:
        order.append("azure")

    seen: set[str] = set()
    providers = [p for p in order if not (p in seen or seen.add(p))]
    if not providers:
        raise RuntimeError("No LLM provider configured (set OPENROUTER_API_KEY or AZURE_OPENAI_API_KEY).")

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    last_err: Exception | None = None
    for provider in providers:
        t0 = time.perf_counter()
        try:
            if provider == "openrouter" and or_key:
                resp = requests.post(
                    f"{or_base}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {or_key}",
                        "Content-Type": "application/json",
                        "X-Title": "FurnaceOne-SikkaWealth",
                    },
                    json={
                        "model": or_model,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                    timeout=timeout,
                )
                resp.raise_for_status()
                data = resp.json()
                model_used = data.get("model", or_model)
            elif provider == "azure" and az_key and az_base:
                resp = requests.post(
                    f"{az_base}/openai/deployments/{az_dep}/chat/completions?api-version={az_ver}",
                    headers={"api-key": az_key, "Content-Type": "application/json"},
                    json={
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                    timeout=timeout,
                )
                resp.raise_for_status()
                data = resp.json()
                model_used = az_dep
            elif provider == "vllm" and vllm_url:
                v_model = os.getenv("FURNACE_VLLM_MODEL", "furnace-1-9b")
                resp = requests.post(
                    f"{vllm_url}/v1/chat/completions",
                    headers={"Content-Type": "application/json"},
                    json={
                        "model": v_model,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                    timeout=timeout,
                )
                resp.raise_for_status()
                data = resp.json()
                model_used = v_model
            else:
                continue

            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            text = data["choices"][0]["message"]["content"]
            usage = data.get("usage") or {}
            pt = int(usage.get("prompt_tokens", 0))
            ct = int(usage.get("completion_tokens", 0))
            return LLMCallResult(
                text=text,
                provider=provider,
                model=model_used,
                latency_ms=latency_ms,
                prompt_tokens=pt,
                completion_tokens=ct,
                est_cost_usd=round(_estimate_cost(model_used, pt, ct), 6),
            )
        except Exception as exc:  # try next configured provider
            last_err = exc
            continue

    raise RuntimeError(f"All configured LLM providers failed. Last error: {last_err}")
