"""
LLM Client Factory
===================
Creates OpenAI-compatible clients routed through OpenRouter.
Supports 3-tier model routing:
  - Primary   (Claude 3.5 Sonnet)  → Judge + Verifier agents
  - Secondary (DeepSeek V3)        → Growth, Bear, Forensic agents
  - Triage    (GPT-4o-mini)        → Lightweight stock screening

OpenRouter auto-switches providers when a model hits rate limits,
giving us built-in resilience without retry logic.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from langchain_openai import ChatOpenAI

from src.config import get_settings


ModelTier = Literal["primary", "secondary", "triage"]

# Map tiers to their settings field names
_TIER_MAP: dict[ModelTier, str] = {
    "primary": "llm_primary_model",
    "secondary": "llm_secondary_model",
    "triage": "llm_triage_model",
}

# Which agents use which tier (cost optimization)
AGENT_MODEL_ROUTING: dict[str, ModelTier] = {
    "growth_analyst": "secondary",      # DeepSeek — bull case analysis
    "risk_officer": "secondary",        # DeepSeek — bear case analysis
    "forensic_auditor": "secondary",    # DeepSeek — fraud detection (few-shot RAG)
    "portfolio_judge": "primary",       # Claude   — final conviction scoring
    "verification_agent": "primary",    # Claude   — quote verification (must be accurate)
    "triage_screener": "triage",        # GPT-4o-mini — quick pass/fail
}


@lru_cache(maxsize=3)
def get_llm(tier: ModelTier, temperature: float = 0.0) -> ChatOpenAI:
    """
    Return a ChatOpenAI client configured for the given model tier.

    Uses OpenRouter's OpenAI-compatible endpoint, so all standard
    LangChain tooling works out of the box.

    Parameters
    ----------
    tier : ModelTier
        "primary", "secondary", or "triage"
    temperature : float
        LLM temperature. 0.0 for deterministic outputs (default for quant work).
    """
    settings = get_settings()
    model_name = getattr(settings, _TIER_MAP[tier])

    return ChatOpenAI(
        model=model_name,
        api_key=settings.openrouter_api_key,
        base_url=settings.openrouter_base_url,
        temperature=temperature,
        default_headers={
            "HTTP-Referer": "https://wealthcrucible.in",
            "X-Title": "WealthCrucible",
        },
    )


def get_agent_llm(agent_name: str, temperature: float = 0.0) -> ChatOpenAI:
    """
    Get the correctly-routed LLM for a specific agent.

    Usage:
        llm = get_agent_llm("portfolio_judge")
        # → returns Claude 3.5 Sonnet via OpenRouter

        llm = get_agent_llm("growth_analyst")
        # → returns DeepSeek V3 via OpenRouter (85% cheaper)
    """
    tier = AGENT_MODEL_ROUTING.get(agent_name, "secondary")
    return get_llm(tier, temperature)
