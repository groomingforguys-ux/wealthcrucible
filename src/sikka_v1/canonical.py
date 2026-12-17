"""Load and serialize the authoritative Sikka Wealth V1 specifications.

The canonical JSON files are deliberately internal-only. Public serializers in
this module expose mandate-level information but never the current fund lineup
or line-level weights.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from specs.sikka_v1.schemas.canonical_baskets import CanonicalBasketsContract
from specs.sikka_v1.schemas.models import BasketsV1, MethodologyRulesV1

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SPEC_DIR = PROJECT_ROOT / "specs" / "sikka_v1"
BASKETS_PATH = SPEC_DIR / "baskets_v1.json"
CANONICAL_BASKETS_PATH = SPEC_DIR / "baskets.json"
METHODOLOGY_PATH = SPEC_DIR / "methodology_rules_v1.json"

SLEEVE_LABELS: dict[str, str] = {
    "core_equity": "Core equity",
    "small_cap_satellite": "Small-cap satellite",
    "ballast": "Ballast",
    "real_assets": "Real assets",
    "diversifier": "Diversifier",
    "yield": "Yield",
}

FACTOR_LABELS: dict[str, str] = {
    "value": "Value",
    "growth": "Growth",
    "quality": "Quality",
    "momentum": "Momentum",
    "low_volatility": "Low volatility",
}

PUBLIC_DISCLOSURE_NOTE = (
    "Current fund lineups, line-level weights, and research workpapers are "
    "internal-only and are not published by this endpoint."
)
PUBLIC_LANGUAGE_NOTE = (
    "Basket descriptions are mandates, not return promises. Past performance "
    "does not indicate future results."
)


@lru_cache(maxsize=1)
def load_canonical_baskets() -> CanonicalBasketsContract:
    """Return the validated canonical 3-basket Sikka Wealth contract (baskets.json)."""

    with CANONICAL_BASKETS_PATH.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    return CanonicalBasketsContract.model_validate(payload)


@lru_cache(maxsize=1)
def load_baskets_v1() -> BasketsV1:
    """Return the validated canonical basket contract."""

    with BASKETS_PATH.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    return BasketsV1.model_validate(payload)


@lru_cache(maxsize=1)
def load_methodology_v1() -> MethodologyRulesV1:
    """Return the validated canonical methodology contract."""

    with METHODOLOGY_PATH.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    return MethodologyRulesV1.model_validate(payload)


def _sleeve_payload(basket: Any) -> list[dict[str, Any]]:
    sleeves = basket.sleeve_mix_pct
    values = {
        "core_equity": sleeves.core_equity,
        "small_cap_satellite": sleeves.small_cap_satellite,
        "ballast": sleeves.ballast,
        "real_assets": sleeves.real_assets,
        "diversifier": sleeves.diversifier,
        "yield": sleeves.yield_,
    }
    return [
        {
            "id": sleeve_id,
            "label": SLEEVE_LABELS[sleeve_id],
            "weight_pct": values[sleeve_id],
        }
        for sleeve_id, value in values.items()
        if value > 0
    ]


def _factor_payload(basket: Any) -> list[dict[str, Any]]:
    values = basket.factor_weights_pct.model_dump()
    return [
        {
            "id": factor_id,
            "label": FACTOR_LABELS[factor_id],
            "weight_pct": values[factor_id],
        }
        for factor_id in basket.factor_weights_pct.model_fields
    ]


def public_basket_summary(basket: Any) -> dict[str, Any]:
    """Serialize mandate-level information without restricted holdings data."""

    rebalancing = basket.rebalancing
    return {
        "id": basket.id,
        "name": basket.name,
        "purpose": basket.purpose,
        "equity_target_pct": basket.equity_target_pct,
        "equity_target_is_approximate": basket.equity_target_is_approximate,
        "look_through_equity_pct": basket.look_through_equity_pct,
        "look_through_equity_is_approximate": basket.look_through_equity_is_approximate,
        "typical_holding_period_years_min": basket.typical_holding_period_years_min,
        "typical_holding_period_label": basket.typical_holding_period_label,
        "drawdown_expectation": {
            "severity": basket.drawdown_expectation.severity,
            "description": basket.drawdown_expectation.description,
            "numeric_pct": None,
        },
        "sleeves": _sleeve_payload(basket),
        "factors": _factor_payload(basket),
        "rebalancing": {
            "formal_rebalance_cadence": rebalancing.formal_rebalance_cadence,
            "full_review_cadence": rebalancing.full_review_cadence,
            "check_cadence": rebalancing.check_cadence,
            "cash_flow_cadence": rebalancing.cash_flow_cadence,
            "default_sleeve_band_pct_points": rebalancing.default_sleeve_band_pct_points,
            "equity_band_pct_points": rebalancing.equity_band_pct_points,
            "equity_band_is_hard": rebalancing.equity_band_is_hard,
            "sleeve_band_overrides_pct_points": dict(rebalancing.sleeve_band_overrides_pct_points),
            "special_rules": list(rebalancing.special_rules),
        },
        "concentration_caps": {
            "single_sector_pct": basket.caps.single_sector_pct,
            "supersector_pct": basket.caps.supersector_pct,
            "max_pair_overlap_pct": basket.caps.max_pair_overlap_pct,
        },
        "fund_count": basket.fund_count,
    }


def public_baskets_payload() -> dict[str, Any]:
    contract = load_baskets_v1()
    return {
        "schema_version": contract.schema_version,
        "methodology_version": contract.methodology_version,
        "document_date": contract.document_date.isoformat(),
        "weights_as_of": contract.weights_as_of.isoformat(),
        "baskets": [public_basket_summary(basket) for basket in contract.baskets],
        "disclosure_note": PUBLIC_DISCLOSURE_NOTE,
        "language_note": PUBLIC_LANGUAGE_NOTE,
    }


def public_funnel_payload() -> dict[str, Any]:
    contract = load_methodology_v1()
    funnel = contract.funnel_display
    return {
        "counts": funnel.counts,
        "labels": funnel.labels,
        "approximate_stages": funnel.approximate_stages,
        "note": funnel.note,
        "display_counts": [
            f"~{count}" if stage in funnel.approximate_stages else str(count)
            for stage, count in enumerate(funnel.counts, start=1)
        ],
    }


def public_gates_payload() -> dict[str, Any]:
    contract = load_methodology_v1()
    return {
        "gates": [
            {
                "gate": gate.gate,
                "id": gate.id,
                "label": gate.ui.label,
                "question": gate.question,
                "count_display": gate.ui.count_display,
                "failure_mode_caught": gate.failure_mode_caught,
                "status": gate.output.status,
                "approximate": gate.output.approximate,
            }
            for gate in contract.gates
        ]
    }


def internal_baskets_payload() -> dict[str, Any]:
    """Serialize restricted lineups and weights for authenticated staff only."""

    contract = load_baskets_v1()
    funds = {fund.id: fund for fund in contract.funds}
    return {
        "schema_version": contract.schema_version,
        "methodology_version": contract.methodology_version,
        "weights_as_of": contract.weights_as_of.isoformat(),
        "internal_only": True,
        "baskets": [
            {
                **public_basket_summary(basket),
                "funds": [
                    {
                        "id": fund_id,
                        "name": funds[fund_id].name,
                        "weight_pct": weight,
                        "sleeve": funds[fund_id].sleeve,
                        "category": funds[fund_id].category,
                        "launch_date": (
                            funds[fund_id].launch_date.isoformat()
                            if funds[fund_id].launch_date
                            else None
                        ),
                        "expense_ratio_direct_pct": funds[fund_id].expense_ratio_direct_pct,
                        "tax_treatment": funds[fund_id].tax_treatment.model_dump(),
                        "removal_triggers": [
                            trigger.model_dump() for trigger in funds[fund_id].removal_triggers
                        ],
                    }
                    for fund_id, weight in basket.fund_weights.items()
                ],
            }
            for basket in contract.baskets
        ],
        "proxy_map": contract.backtest_proxy_map.model_dump(),
        "data_gaps_and_ambiguities": [
            gap.model_dump() for gap in contract.data_gaps_and_ambiguities
        ],
    }


EQUITY_UNIVERSE_PATH = SPEC_DIR / "equity_universe_v1.json"


@lru_cache(maxsize=1)
def load_equity_universe_v1() -> dict[str, Any]:
    with EQUITY_UNIVERSE_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def public_equity_universe_payload() -> dict[str, Any]:
    """Return mandate-level equity universe metadata without restricted stock tickers."""
    raw = load_equity_universe_v1()
    active = [row for row in raw.get("instruments", []) if row.get("active", True)]
    sector_counts: dict[str, int] = {}
    style_counts: dict[str, int] = {}
    etf_count = 0
    for row in active:
        sec = str(row.get("sector") or "Equity")
        sty = str(row.get("risk_style") or "CORE")
        sector_counts[sec] = sector_counts.get(sec, 0) + 1
        style_counts[sty] = style_counts.get(sty, 0) + 1
        if "ETF" in sec.upper():
            etf_count += 1
    return {
        "schema_version": raw.get("schema_version", "sikka.equity_universe.v1"),
        "methodology_version": raw.get("methodology_version", "1.0"),
        "document_date": raw.get("document_date"),
        "public_safe": True,
        "restricted_lineup_redacted": True,
        "instrument_counts": {
            "total_active": len(active),
            "equities": len(active) - etf_count,
            "etfs": etf_count,
        },
        "sectors": [
            {"sector": sec, "count": cnt}
            for sec, cnt in sorted(sector_counts.items())
        ],
        "risk_styles": [
            {"risk_style": sty, "count": cnt}
            for sty, cnt in sorted(style_counts.items())
        ],
        "disclosure_note": PUBLIC_DISCLOSURE_NOTE,
        "language_note": PUBLIC_LANGUAGE_NOTE,
    }


__all__ = [
    "BASKETS_PATH",
    "EQUITY_UNIVERSE_PATH",
    "METHODOLOGY_PATH",
    "internal_baskets_payload",
    "load_baskets_v1",
    "load_equity_universe_v1",
    "load_methodology_v1",
    "public_basket_summary",
    "public_baskets_payload",
    "public_equity_universe_payload",
    "public_funnel_payload",
    "public_gates_payload",
]
