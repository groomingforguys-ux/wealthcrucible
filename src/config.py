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
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings

from src.utils.secrets_loader import load_aws_secrets_into_env

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Ensure .env is loaded before Settings reads env vars (without overriding explicit env vars)
load_dotenv(PROJECT_ROOT / ".env", override=False)
load_aws_secrets_into_env()


class Settings(BaseSettings):
    """Application-wide settings, loaded from .env file."""

    # ── Environment ──────────────────────────────────────────────
    app_env: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"

    # ── LLM Provider & Settings ──────────────────────────────────
    llm_provider: Literal["aws_bedrock", "openrouter"] = "openrouter"

    @field_validator("llm_provider", mode="before")
    @classmethod
    def _normalize_legacy_llm_provider(cls, v: str) -> str:
        if isinstance(v, str) and v.strip().lower() in {"azure", "azure_openai", "azure_foundry"}:
            return "openrouter"
        return v

    # AWS Infrastructure & Bedrock (ap-south-1)
    aws_region: str = "ap-south-1"
    aws_rds_endpoint: str = "sikka-wealth-db.c728ig04s2n6.ap-south-1.rds.amazonaws.com"
    aws_web_ec2_host: str = "3.108.162.74"
    aws_quant_ec2_host: str = "13.204.166.49"
    aws_amplify_web_url: str = "https://main.d64lq2xspxouy.amplifyapp.com"
    aws_amplify_mobile_url: str = "https://main.dub3orthtsmmk.amplifyapp.com"
    aws_bedrock_endpoint: str = ""
    aws_bedrock_api_key: str = ""
    aws_bedrock_primary_model: str = "anthropic.claude-3-5-sonnet-20241022-v2:0"
    aws_bedrock_secondary_model: str = "deepseek.r1-v1:0"
    aws_bedrock_triage_model: str = "anthropic.claude-3-5-haiku-20241022-v1:0"

    # OpenRouter
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    llm_primary_model: str = "anthropic/claude-3.5-sonnet"
    llm_secondary_model: str = "deepseek/deepseek-chat"
    llm_triage_model: str = "openai/gpt-4o-mini"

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
    setu_redirect_url: str = "https://main.d64lq2xspxouy.amplifyapp.com/index.html"
    setu_webhook_url: str = "http://3.108.162.74:8000/api/v1/webhooks/aa/setu/fi-ready"

    # ── Broker Gateways & Execution Deep-Links ─────────────────
    deeplink_base_url: str = "https://sikkawealth.com"
    smallcase_gateway_name: str = "wealthcrucible"
    smallcase_gateway_secret: str = ""
    zerodha_api_key: str = "wealthcrucible"
    zerodha_api_secret: str = ""
    zerodha_webhook_secret: str = "zerodha_webhook_secret"
    upstox_api_key: str = ""
    upstox_api_secret: str = ""
    fyers_app_id: str = ""
    fyers_secret_key: str = ""
    angelone_api_key: str = ""
    dhan_client_id: str = ""
    dhan_access_token: str = ""

    # ── Client Authentication, Encryption & Session JWT ──────────
    client_jwt_secret: str = "dev-insecure-change-in-prod-sikka-jwt"
    client_session_ttl_hours: int = 168
    encryption_key: str = ""
    s3_compliance_bucket: str = ""

    # ── Payment Gateway (Direct Bank / Razorpay Adapter) ─────────
    payment_gateway_provider: Literal["direct_bank", "razorpay"] = "direct_bank"
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    direct_bank_gateway_url: str = ""
    direct_bank_merchant_id: str = ""
    direct_bank_api_key: str = ""
    direct_bank_webhook_secret: str = ""

    # ── Fee & GST Configuration (Single Source of Truth) ─────────
    fee_gst_pct: float = 18.0
    fee_schedule_json: str = ""
    sebi_annual_fee_cap_inr: float = 125000.0
    gst_supplier_legal_name: str = "SikkaWealth Advisory Services"
    gst_supplier_trade_name: str = "SikkaWealth"
    gst_supplier_gstin: str = ""
    gst_supplier_pan: str = ""
    gst_supplier_state: str = "Delhi"
    gst_supplier_state_code: str = "07"
    gst_supplier_address: str = "New Delhi, India"
    gst_support_email: str = "billing@sikkawealth.com"

    # ── KYC, SMS OTP, Email & eSign Providers ───────────────────
    digio_api_url: str = "https://api.digio.in"
    digio_client_id: str = ""
    digio_client_secret: str = ""
    kra_api_url: str = ""
    kra_api_key: str = ""
    sms_provider: Literal["msg91", "kaleyra", "sns", "none"] = "none"
    sms_api_key: str = ""
    sms_sender_id: str = "SIKKAW"
    sms_template_id: str = ""
    ses_sender_email: str = "noreply@sikkawealth.com"

    # ── Notifications (WhatsApp Business & Expo Push) ────────────
    whatsapp_api_url: str = ""
    whatsapp_api_token: str = ""
    expo_push_url: str = "https://exp.host/--/api/v2/push/send"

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

    # ── External MCP & Execution Backend ─────────────────────────
    nse_mcp_url: str = ""
    crucible_mcp_url: str = ""
    crucible_mcp_api_key: str = ""
    execution_backend: Literal["local", "crucible_mcp"] = "local"

    # ── Ops Console (internal terminal) ──────────────────────────
    # Demo seed rows (CRM leads / telemetry events) are only inserted when
    # explicitly enabled — never auto-seed a production-looking database.
    ops_seed_demo: bool = False
    google_oidc_client_id: str = ""
    ops_allowed_email_domain: str = "sikkawealth.com"
    ops_session_ttl_hours: int = 8
    ops_login_rate_limit_per_minute: int = 10
    ops_cookie_secure: bool = True
    ops_allowed_origins: list[str] = Field(default_factory=list)
    cors_allowed_origins: list[str] = Field(default_factory=list)
    # Charter member slot target surfaced in CRM stats.
    charter_slots_target: int = 50

    model_config = {
        "env_file": str(PROJECT_ROOT / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Singleton settings accessor. Cached after first call."""
    return Settings()
