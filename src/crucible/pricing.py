"""
Single Source of Truth: Capital-Specific Advisory Pricing & GST Calculator
==========================================================================
Computes ONLY the exact payable Quarterly and Annual amounts for a specific
client's allocated capital. Never exposes multi-tier pricing matrices or
threshold comparison tables to the client.

Fee schedules are configurable via `Settings.fee_schedule_json` and
`Settings.fee_gst_pct` so final fee/GST revisions require zero code edits.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Literal

from pydantic import BaseModel

from src.config import get_settings

logger = logging.getLogger(__name__)

PlanType = Literal["SHIELD", "CORE", "EDGE", "PERSONALIZED"]
BillingCycle = Literal["QUARTERLY", "ANNUAL"]

# Internal configurable schedule (evaluated strictly for the user's capital;
# brackets are never returned in API responses).
_DEFAULT_BRACKETS: list[dict[str, Any]] = [
    {"max_capital_inr": 1_500_000.0, "annual_base_inr": 4999.0, "quarterly_base_inr": 1499.0},
    {"max_capital_inr": 5_000_000.0, "annual_base_inr": 19999.0, "quarterly_base_inr": 5499.0},
    {"max_capital_inr": None, "annual_base_inr": 49999.0, "quarterly_base_inr": 13999.0},
]


class CyclePayableQuote(BaseModel):
    billing_cycle: BillingCycle
    base_amount_inr: float
    gst_rate_pct: float
    gst_amount_inr: float
    total_payable_inr: float
    sebi_cap_compliant: bool


class ClientExactPricingQuote(BaseModel):
    capital_inr: float
    plan_type: str
    currency: str = "INR"
    quarterly: CyclePayableQuote
    annual: CyclePayableQuote
    regulatory_note: str


def _load_brackets() -> list[dict[str, Any]]:
    raw = get_settings().fee_schedule_json
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list) and parsed:
                return parsed
        except Exception as exc:
            logger.warning("[PRICING] Invalid FEE_SCHEDULE_JSON (%s); using defaults.", exc)
    return _DEFAULT_BRACKETS


def _resolve_base_fees(capital_inr: float, plan_type: str) -> tuple[float, float]:
    cap = max(1.0, float(capital_inr))
    brackets = _load_brackets()
    chosen = brackets[-1]
    for b in brackets:
        limit = b.get("max_capital_inr")
        if limit is None or cap < float(limit):
            chosen = b
            break

    # Optional plan-specific multiplier via env JSON; defaults to 1.0
    mult = float(chosen.get("plan_multipliers", {}).get(plan_type.upper(), 1.0))
    annual_base = round(float(chosen["annual_base_inr"]) * mult, 2)
    quarterly_base = round(float(chosen["quarterly_base_inr"]) * mult, 2)
    return quarterly_base, annual_base


def compute_exact_client_quote(
    capital_inr: float,
    plan_type: str = "PERSONALIZED",
) -> ClientExactPricingQuote:
    """
    Compute the exact Quarterly & Annual payable quotes for this client's capital.
    Strictly returns ONLY this client's payable amounts (no tier brackets leaked).
    """
    settings = get_settings()
    gst_pct = max(0.0, float(settings.fee_gst_pct))
    cap_limit = float(settings.sebi_annual_fee_cap_inr)

    q_base, a_base = _resolve_base_fees(capital_inr, plan_type)
    # Enforce SEBI IA annual ceiling (pre-GST advisory fee)
    a_base = min(a_base, cap_limit)
    q_base = min(q_base, round(cap_limit / 4.0, 2))

    q_gst = round(q_base * (gst_pct / 100.0), 2)
    a_gst = round(a_base * (gst_pct / 100.0), 2)

    return ClientExactPricingQuote(
        capital_inr=round(float(capital_inr), 2),
        plan_type=plan_type.upper(),
        quarterly=CyclePayableQuote(
            billing_cycle="QUARTERLY",
            base_amount_inr=q_base,
            gst_rate_pct=gst_pct,
            gst_amount_inr=q_gst,
            total_payable_inr=round(q_base + q_gst, 2),
            sebi_cap_compliant=(q_base * 4.0) <= cap_limit + 1.0,
        ),
        annual=CyclePayableQuote(
            billing_cycle="ANNUAL",
            base_amount_inr=a_base,
            gst_rate_pct=gst_pct,
            gst_amount_inr=a_gst,
            total_payable_inr=round(a_base + a_gst, 2),
            sebi_cap_compliant=a_base <= cap_limit + 1.0,
        ),
        regulatory_note=(
            "SEBI Registered Investment Adviser (Non-Discretionary). "
            "Flat advisory fee strictly within SEBI ₹1,25,000/yr family ceiling. "
            "Zero distributor trail or profit-sharing."
        ),
    )


def get_cycle_payable(
    capital_inr: float,
    plan_type: str,
    billing_cycle: BillingCycle,
) -> CyclePayableQuote:
    quote = compute_exact_client_quote(capital_inr, plan_type)
    return quote.annual if billing_cycle == "ANNUAL" else quote.quarterly
