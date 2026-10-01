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

from langchain_openai import AzureChatOpenAI, ChatOpenAI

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
    provider: Literal["azure", "openrouter"],
    model_name: str,
    temperature: float = 0.0,
) -> ChatOpenAI | AzureChatOpenAI | None:
    """Helper to instantiate an individual LLM client."""
    settings = get_settings()

    if provider == "azure":
        if not settings.azure_openai_api_key or not settings.azure_openai_endpoint:
            return None
        if "services.ai.azure.com" in settings.azure_openai_endpoint or settings.azure_openai_endpoint.rstrip("/").endswith("/v1"):
            return ChatOpenAI(
                model=model_name,
                api_key=settings.azure_openai_api_key,
                base_url=settings.azure_openai_endpoint,
                temperature=temperature,
            )
        return AzureChatOpenAI(
            azure_deployment=model_name,
            api_key=settings.azure_openai_api_key,
            azure_endpoint=settings.azure_openai_endpoint,
            api_version=settings.azure_openai_api_version,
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
            "HTTP-Referer": "https://wealthcrucible.in",
            "X-Title": "WealthCrucible",
        },
    )


@lru_cache(maxsize=6)
def get_llm(tier: ModelTier, temperature: float = 0.0):
    """
    Return an LLM client with automatic 4-tier self-healing fallback:
      1. Primary Azure Model (e.g. Grok-4.6 or DeepSeek-V4-Pro)
      2. Secondary Azure Model (DeepSeek-V4-Pro / Kimi-K2.7-Code)
      3. Tertiary Azure Model (Kimi-K2.7-Code / Grok-4.6)
      4. OpenRouter Gateway (fallback when Azure limits are reached)
    """
    settings = get_settings()

    # Determine priority order based on tier
    if tier == "primary":
        azure_order = [
            settings.azure_openai_primary_deployment,     # grok-4.6
            settings.azure_openai_secondary_deployment,   # deepseek-v4-pro
            settings.azure_openai_tertiary_deployment,    # kimi-k2.7-code
        ]
        openrouter_model = settings.llm_primary_model
    elif tier == "secondary":
        azure_order = [
            settings.azure_openai_secondary_deployment,   # deepseek-v4-pro
            settings.azure_openai_tertiary_deployment,    # kimi-k2.7-code
            settings.azure_openai_primary_deployment,     # grok-4.6
        ]
        openrouter_model = settings.llm_secondary_model
    else:  # triage
        azure_order = [
            settings.azure_openai_triage_deployment,      # deepseek-v4-pro
            settings.azure_openai_tertiary_deployment,    # kimi-k2.7-code
            settings.azure_openai_primary_deployment,     # grok-4.6
        ]
        openrouter_model = settings.llm_triage_model

    clients = []

    # 1. Build Azure clients (Preferred — consumes $5k startup credits)
    if settings.llm_provider == "azure_openai":
        for model in azure_order:
            inst = _create_llm_instance("azure", model, temperature)
            if inst is not None:
                clients.append(inst)

    # 2. Build OpenRouter fallback
    or_inst = _create_llm_instance("openrouter", openrouter_model, temperature)
    if or_inst is not None:
        clients.append(or_inst)

    # If openrouter was set as primary, put it first
    if settings.llm_provider == "openrouter":
        clients = [or_inst] + [c for c in clients if c is not or_inst]

    clients = [c for c in clients if c is not None]

    if not clients:
        raise RuntimeError("No valid LLM configuration found in .env (Azure and OpenRouter both missing keys)")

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
