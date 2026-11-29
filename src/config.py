"""
WealthCrucible Configuration
=============================
Central config loaded from .env via pydantic-settings.
All secrets and tunables live here — never hardcoded in business logic.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic_settings import BaseSettings

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Ensure .env is loaded before Settings reads env vars
load_dotenv(PROJECT_ROOT / ".env", override=True)


class Settings(BaseSettings):
    """Application-wide settings, loaded from .env file."""

    # ── Environment ──────────────────────────────────────────────
    app_env: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"

    # ── LLM Provider & Settings ──────────────────────────────────
    llm_provider: Literal["openrouter", "azure_openai"] = "azure_openai"

    # OpenRouter (Fallback)
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    llm_primary_model: str = "anthropic/claude-3.5-sonnet"
    llm_secondary_model: str = "deepseek/deepseek-chat"
    llm_triage_model: str = "openai/gpt-4o-mini"

    # Azure OpenAI & AI Foundry (Microsoft for Startups - 100% Free Credits)
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_api_version: str = "2024-08-01-preview"
    azure_openai_primary_deployment: str = "grok-4.6"
    azure_openai_secondary_deployment: str = "deepseek-v4-pro"
    azure_openai_tertiary_deployment: str = "kimi-k2.7-code"
    azure_openai_triage_deployment: str = "deepseek-v4-pro"

    # ── Database ─────────────────────────────────────────────────
    database_url: str = "sqlite:///wealthcrucible.db"

    # ── Redis ──────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ── Data Feeds ───────────────────────────────────────────────
    eodhd_api_key: str = "demo"

    # ── Setu Account Aggregator (Sandbox / Prod) ─────────────────
    setu_client_id: str = "66d44f59-b02e-4a48-a636-9822ed284167"
    setu_client_secret: str = "ekdA4zL1YYMh3d22a3J5OWWPnJ8cebCu"
    setu_product_instance_id: str = "497637f8-cf02-4bef-9f62-35066480edae"
    setu_aa_env: str = "sandbox"
    setu_redirect_url: str = "https://wealthcrucible-e6hvbwerf5cghyac.indiasouthcentral-01.azurewebsites.net/static/index.html"
    setu_webhook_url: str = "https://wealthcrucible-e6hvbwerf5cghyac.indiasouthcentral-01.azurewebsites.net/api/v1/webhooks/aa/setu/fi-ready"

    # ── Agent Tuning ─────────────────────────────────────────────
    # Max stocks that pass quant screen into triage
    funnel_stage1_top_n: int = 50
    # Max stocks that pass triage into full agent debate
    funnel_stage2_top_n: int = 20
    # Minimum conviction score (0-100) for a stock to enter any basket
    min_conviction_threshold: int = 60
    # Hysteresis buffer: replacement candidate must beat incumbent by this %
    hysteresis_score_delta_pct: float = 15.0
    # Maximum single position weight in any basket (0-1)
    max_position_weight: float = 0.10
    # Maximum sector concentration in any basket (0-1)
    max_sector_weight: float = 0.30

    # ── Core-Satellite Basket Architecture ──────────────────────
    # Each basket has distinct universe, constraints, and rebalance cadence.
    #   SHIELD / CORE = "Core Layer" (broad, diversified, institutional)
    #   EDGE          = "Satellite Layer" (concentrated, Nifty 50 alpha)
    #
    # Default split: 65% Core (SHIELD+CORE) / 35% Satellite (EDGE)
    core_satellite_core_pct: float = 0.65
    core_satellite_satellite_pct: float = 0.35

    # ── Paths ────────────────────────────────────────────────────
    data_dir: Path = PROJECT_ROOT / "data"
    raw_data_dir: Path = PROJECT_ROOT / "data" / "raw"
    processed_data_dir: Path = PROJECT_ROOT / "data" / "processed"

    # ── Ops Console (internal terminal) ──────────────────────────
    # Demo seed rows (CRM leads / telemetry events) are only inserted when
    # explicitly enabled — never auto-seed a production-looking database.
    ops_seed_demo: bool = False
    # When True, the ops API requires staff auth. Auth is always enforced
    # in production via the ops_auth_enforced property below.
    ops_auth_required: bool = False
    # Static bearer token for the ops API (dev/static token). If auth is
    # enforced and this is empty, ops auth endpoints return 503.
    ops_api_token: str = ""
    # Charter member slot target surfaced in CRM stats.
    charter_slots_target: int = 50

    @property
    def ops_auth_enforced(self) -> bool:
        """Ops API auth is enforced when explicitly required or in production."""
        return self.ops_auth_required or self.app_env == "production"

    model_config = {
        "env_file": str(PROJECT_ROOT / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Singleton settings accessor. Cached after first call."""
    return Settings()
