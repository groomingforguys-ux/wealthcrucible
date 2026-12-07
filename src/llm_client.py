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

# Map tiers to their settings field names (for OpenRouter)
_TIER_MAP: dict[ModelTier, str] = {
    "primary": "llm_primary_model",
    "secondary": "llm_secondary_model",
    "triage": "llm_triage_model",
}

# Which agents use which tier (cost optimization)
AGENT_MODEL_ROUTING: dict[str, ModelTier] = {
    "growth_analyst": "secondary",      # DeepSeek / GPT-4o-mini — bull case analysis
    "risk_officer": "secondary",        # DeepSeek / GPT-4o-mini — bear case analysis
    "forensic_auditor": "secondary",    # DeepSeek / GPT-4o-mini — fraud detection (few-shot RAG)
    "portfolio_judge": "primary",       # Claude / GPT-4o — final conviction scoring
    "verification_agent": "primary",    # Claude / GPT-4o — quote verification (must be accurate)
    "triage_screener": "triage",        # GPT-4o-mini — quick pass/fail
}


def _create_llm_instance(
    provider: Literal["aws_bedrock", "openrouter"],
    model_name: str,
    temperature: float = 0.0,
) -> ChatOpenAI | None:
    """Helper to instantiate an individual LLM client (AWS Bedrock or OpenRouter)."""
    settings = get_settings()

    if provider == "aws_bedrock":
        if not settings.aws_bedrock_api_key or not settings.aws_bedrock_endpoint:
            return None
        return ChatOpenAI(
            model=model_name,
            api_key=settings.aws_bedrock_api_key,
            base_url=settings.aws_bedrock_endpoint,
            temperature=temperature,
        )

    # OpenRouter
    if not settings.openrouter_api_key:
        return None
    return ChatOpenAI(
        model=model_name,
        api_key=settings.openrouter_api_key,
        base_url=settings.openrouter_base_url,
        temperature=temperature,
        default_headers={
            "HTTP-Referer": settings.aws_amplify_web_url,
            "X-Title": "WealthCrucible",
        },
    )


@lru_cache(maxsize=6)
def get_llm(tier: ModelTier, temperature: float = 0.0):
    """
    Return an LLM client with automatic multi-provider fallback:
      1. AWS Bedrock (when AWS_BEDROCK_ENDPOINT + AWS_BEDROCK_API_KEY configured)
      2. OpenRouter Gateway
    """
    settings = get_settings()

    if tier == "primary":
        bedrock_order = [settings.aws_bedrock_primary_model, settings.aws_bedrock_secondary_model]
        openrouter_model = settings.llm_primary_model
    elif tier == "secondary":
        bedrock_order = [settings.aws_bedrock_secondary_model, settings.aws_bedrock_primary_model]
        openrouter_model = settings.llm_secondary_model
    else:  # triage
        bedrock_order = [settings.aws_bedrock_triage_model, settings.aws_bedrock_secondary_model]
        openrouter_model = settings.llm_triage_model

    clients = []

    if settings.llm_provider == "aws_bedrock":
        for model in bedrock_order:
            inst = _create_llm_instance("aws_bedrock", model, temperature)
            if inst is not None:
                clients.append(inst)

    or_inst = _create_llm_instance("openrouter", openrouter_model, temperature)
    if or_inst is not None:
        clients.append(or_inst)

    if settings.llm_provider == "openrouter":
        clients = [or_inst] + [c for c in clients if c is not or_inst]

    clients = [c for c in clients if c is not None]

    if not clients:
        raise RuntimeError("No valid LLM configuration found in .env (AWS Bedrock and OpenRouter both missing keys)")

    primary_client = clients[0]
    fallback_clients = clients[1:]

    if fallback_clients:
        return primary_client.with_fallbacks(fallback_clients)
    return primary_client


def get_agent_llm(agent_name: str, temperature: float = 0.0):
    """
    Get the correctly-routed, resilient LLM for a specific agent.
    """
    tier = AGENT_MODEL_ROUTING.get(agent_name, "secondary")
    return get_llm(tier, temperature)
