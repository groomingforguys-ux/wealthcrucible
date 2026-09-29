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

    # ── OpenRouter (LLM) ─────────────────────────────────────────
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    # Model routing: primary (high reasoning) → secondary (cost-opt) → triage (cheapest)
    llm_primary_model: str = "anthropic/claude-3.5-sonnet"
    llm_secondary_model: str = "deepseek/deepseek-chat"
    llm_triage_model: str = "openai/gpt-4o-mini"

    # ── Database ─────────────────────────────────────────────────
    database_url: str = "sqlite:///wealthcrucible.db"

    # ── Data Feeds ───────────────────────────────────────────────
    eodhd_api_key: str = "demo"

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

    # ── Paths ────────────────────────────────────────────────────
    data_dir: Path = PROJECT_ROOT / "data"
    raw_data_dir: Path = PROJECT_ROOT / "data" / "raw"
    processed_data_dir: Path = PROJECT_ROOT / "data" / "processed"

    model_config = {
        "env_file": str(PROJECT_ROOT / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Singleton settings accessor. Cached after first call."""
    return Settings()
