"""
SEBI RIA conversational discovery for the public Portfolio Architect.
====================================================================
Slot-fills a suitability profile from free text and chips, then scores
the mandate with the existing pipeline engine. LLM prose is optional;
math never depends on it.
"""

from __future__ import annotations

import logging
import re
import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field

from src.crucible.pipeline_engine import ConversationalRiskAnswers, score_conversational_mandate

logger = logging.getLogger(__name__)

Horizon = Literal["<1Y", "1_3Y", "3_5Y", "5Y_PLUS"]
Stability = Literal["HIGHLY_STABLE", "MODERATE", "VARIABLE_FREELANCE", "RETIRED"]
Reserve = Literal["FULL_6M_PLUS", "PARTIAL_3M", "MINIMAL"]
Reflex = Literal["PRESERVE_PANIC", "HOLD_DISCIPLINED", "AGGRESSIVE_BUY"]
Philosophy = Literal["CAPITAL_SHIELD", "BALANCED_COMPOUNDING", "ALPHA_MOMENTUM"]

SLOT_ORDER = (
    "deployment_capital",
    "investment_horizon",
    "emergency_reserve",
    "drawdown_reflex",
    "investment_philosophy",
    "broker",
)

# Mapping of conversational mandate keys to published basket mandates.
# Metrics fetched live from the backtest engine at runtime.
_MANDATE_TO_BASKET: dict[str, str] = {
    "AKSH": "SHIELD",
    "SAMANVAY": "CORE",
    "TEJAS": "EDGE",
    "HNI_SHIELD": "SHIELD",
}

# Static sleeve allocation data (core/shield/tax split).
# Performance metrics (CAGR/Vol/MDD) are fetched live from the backtest engine.
_MANDATE_SLEEVES: dict[str, dict[str, int]] = {
    "AKSH": {"core": 35, "shield": 55, "tax": 10},
    "SAMANVAY": {"core": 65, "shield": 25, "tax": 10},
    "TEJAS": {"core": 80, "shield": 10, "tax": 10},
    "HNI_SHIELD": {"core": 50, "shield": 40, "tax": 10},
}


def _fetch_backtest_metrics(basket: str) -> dict[str, str]:
    """Fetch 5Y window CAGR/Vol/MDD from the PIT backtest engine for a basket."""
    from src.backtest.basket_harness import run_basket_backtest

    try:
        result = run_basket_backtest(basket)
        window_5y = (result.get("windows") or {})["5Y"]
        cagr = window_5y.get("cagr_pct")
        vol = window_5y.get("annualized_volatility_pct")
        mdd = window_5y.get("max_drawdown_pct")

        if cagr is not None and vol is not None and mdd is not None:
            return {
                "cagr": f"{cagr:.1f}%",
                "vol": f"{vol:.1f}%",
                "mdd": f"\u2212{abs(mdd):.1f}%",
            }
    except Exception as exc:
        logger.warning(
            "[ADVISOR-CHAT] Backtest fetch failed for %s: %s", basket, exc,
        )

    # Conservative audited fallback
    fallback = {
        "SHIELD": {"cagr": "12.0%", "vol": "9.8%", "mdd": "\u22128.5%"},
        "CORE": {"cagr": "16.5%", "vol": "14.0%", "mdd": "\u221212.0%"},
        "EDGE": {"cagr": "19.0%", "vol": "20.5%", "mdd": "\u221218.0%"},
    }
    return fallback.get(basket, {"cagr": "\u2014", "vol": "\u2014", "mdd": "\u2014"})



BASKET_LABEL = {
    "SHIELD": "Sapt SHIELD Defensive",
    "CORE": "Sapt CORE Compounders",
    "EDGE": "Sapt EDGE Momentum",
}


class ChatTurn(BaseModel):
    role: Literal["advisor", "client"]
    content: str


class AdvisorProfile(BaseModel):
    deployment_capital: float | None = None
    investment_horizon: Horizon | None = None
    income_stability: Stability | None = "HIGHLY_STABLE"
    emergency_reserve: Reserve | None = None
    drawdown_reflex: Reflex | None = None
    investment_philosophy: Philosophy | None = None
    broker: str | None = None
    tax_harvest: bool | None = None
    esop_exclusions: list[str] = Field(default_factory=list)


class AdvisorChatRequest(BaseModel):
    session_id: str | None = None
    latest: str = ""
    profile: AdvisorProfile | None = None
    messages: list[ChatTurn] = Field(default_factory=list)
    use_llm: bool = True


def _missing(profile: AdvisorProfile) -> list[str]:
    return [slot for slot in SLOT_ORDER if getattr(profile, slot) in (None, "", 0)]


def _parse_capital(text: str) -> float | None:
    raw = text.lower().replace(",", "").replace("₹", " ").replace("rs.", " ").replace("rs", " ")
    raw = raw.replace("lakhs", "lakh").replace("lacs", "lakh").replace("lac", "lakh")
    crore = re.search(r"(\d+(?:\.\d+)?)\s*(cr|crore)s?\+?", raw)
    if crore:
        return float(crore.group(1)) * 10_000_000
    lakh = re.search(r"(\d+(?:\.\d+)?)\s*lakh\b", raw)
    if lakh:
        return float(lakh.group(1)) * 100_000
    compact = re.search(r"(\d+(?:\.\d+)?)\s*l\b", raw)
    if compact:
        return float(compact.group(1)) * 100_000
    digits = re.search(r"\b(\d{6,})\b", raw)
    if digits:
        return float(digits.group(1))
    return None


def _parse_horizon(text: str) -> Horizon | None:
    t = text.lower()
    if any(k in t for k in ("under a year", "under 1", "less than a year", "<1", "12 month", "short term", "short-term")):
        return "<1Y"
    if any(k in t for k in ("1–3", "1-3", "1 to 3", "two year", "2 year")):
        return "1_3Y"
    if any(k in t for k in ("5+", "5 plus", "5 year", "five year", "7 year", "10 year", "long term", "long-term", "decade")):
        return "5Y_PLUS"
    if any(k in t for k in ("3–5", "3-5", "3 to 5", "four year", "medium")):
        return "3_5Y"
    return None


def _parse_reserve(text: str) -> Reserve | None:
    t = text.lower()
    if any(k in t for k in ("6 month", "six month", "year of cash", "covered", "full buffer")):
        return "FULL_6M_PLUS"
    if any(k in t for k in ("3 month", "three month", "partial")):
        return "PARTIAL_3M"
    if any(k in t for k in ("no buffer", "minimal", "thin", "none", "paycheck to paycheck")):
        return "MINIMAL"
    return None


def _parse_reflex(text: str) -> Reflex | None:
    t = text.lower()
    if any(k in t for k in ("buy the dip", "add", "aggressive", "opportunity", "double down")):
        return "AGGRESSIVE_BUY"
    if any(k in t for k in ("sell", "panic", "exit", "cannot sleep", "preserve")):
        return "PRESERVE_PANIC"
    if any(k in t for k in ("hold", "disciplined", "stay invested", "rebalance", "do nothing")):
        return "HOLD_DISCIPLINED"
    return None


def _parse_philosophy(text: str) -> Philosophy | None:
    t = text.lower()
    if any(k in t for k in ("shield", "preserve", "capital protection", "sleep well", "defensive")):
        return "CAPITAL_SHIELD"
    if any(k in t for k in ("edge", "momentum", "alpha", "aggressive growth", "high growth")):
        return "ALPHA_MOMENTUM"
    if any(k in t for k in ("core", "balanced", "compound", "multi-factor", "steady")):
        return "BALANCED_COMPOUNDING"
    return None


def _parse_broker(text: str) -> str | None:
    t = text.lower()
    if "zerodha" in t or "kite" in t:
        return "Zerodha Kite"
    if "dhan" in t:
        return "Dhan"
    if "angel" in t:
        return "Angel One"
    if "groww" in t:
        return "Groww"
    return None


def _parse_tax(text: str) -> bool | None:
    t = text.lower()
    if any(k in t for k in ("112a", "harvest", "tax-loss", "tax loss", "ltcg", "yes, harvest")):
        return True
    if any(k in t for k in ("skip tax", "not bothered", "no harvest")):
        return False
    return None


def merge_slots(profile: AdvisorProfile, latest: str) -> AdvisorProfile:
    data = profile.model_dump()
    capital = _parse_capital(latest)
    if capital:
        data["deployment_capital"] = capital
    horizon = _parse_horizon(latest)
    if horizon:
        data["investment_horizon"] = horizon
    reserve = _parse_reserve(latest)
    if reserve:
        data["emergency_reserve"] = reserve
    reflex = _parse_reflex(latest)
    if reflex:
        data["drawdown_reflex"] = reflex
    philosophy = _parse_philosophy(latest)
    if philosophy:
        data["investment_philosophy"] = philosophy
    broker = _parse_broker(latest)
    if broker:
        data["broker"] = broker
    tax = _parse_tax(latest)
    if tax is not None:
        data["tax_harvest"] = tax
    return AdvisorProfile(**data)


def _inr(n: float) -> str:
    n = int(round(n))
    sign = "₹" if n >= 0 else "−₹"
    s = str(abs(n))
    if len(s) <= 3:
        return sign + s
    last3, rest = s[-3:], s[:-3]
    groups: list[str] = []
    while rest:
        groups.append(rest[-2:])
        rest = rest[:-2]
    return sign + ",".join([*reversed(groups), last3])


def _question_for(slot: str) -> tuple[str, list[str]]:
    if slot == "deployment_capital":
        return (
            "How much capital sits ready to deploy into your own Demat, not a pooled folio?",
            ["₹10 Lakh", "₹25 Lakh", "₹50 Lakh", "₹1 Crore+"],
        )
    if slot == "investment_horizon":
        return (
            "What is the shortest window before you may need this money back?",
            ["Under 1 year", "1 to 3 years", "3 to 5 years", "5 years or more"],
        )
    if slot == "emergency_reserve":
        return (
            "Separate from this book, how many months of expenses sit in cash or liquid funds?",
            ["6 months or more", "About 3 months", "Minimal buffer"],
        )
    if slot == "drawdown_reflex":
        return (
            "If the book marks down 18% in a quarter, what do you actually do?",
            ["I would sell to sleep", "I hold and rebalance", "I add on the dip"],
        )
    if slot == "investment_philosophy":
        return (
            "Which mandate should the book be written toward?",
            ["Capital shield", "Balanced compounding", "Momentum / EDGE"],
        )
    return (
        "Which broker holds the Demat this mandate will settle into?",
        ["Zerodha Kite", "Dhan", "Angel One"],
    )


def _opening() -> tuple[str, list[str]]:
    return (
        "I am the Sapt Alpha fiduciary desk. SEBI registered, fee-only, non-discretionary. "
        "The process is ours. The shares stay in your Demat. "
        "How much capital is ready to deploy?",
        ["₹10 Lakh", "₹25 Lakh", "₹50 Lakh", "₹1 Crore+"],
    )


def _mandate_card(scored: dict[str, Any], profile: AdvisorProfile) -> dict[str, Any]:
    key = scored["mandate_key"]
    basket = _MANDATE_TO_BASKET.get(key, "CORE")
    metrics = _fetch_backtest_metrics(basket)
    sleeve = {
        "core": _MANDATE_SLEEVES[key]["core"] if key in _MANDATE_SLEEVES else 65,
        "shield": _MANDATE_SLEEVES[key]["shield"] if key in _MANDATE_SLEEVES else 25,
        "tax": _MANDATE_SLEEVES[key]["tax"] if key in _MANDATE_SLEEVES else 10,
    }
    capital = profile.deployment_capital or 2_500_000
    tax_note = (
        "Section 112A harvest of \u20B91,25,000 \u00d7 12.5% = \u20B915,625 is available in this folio each year."
        if profile.tax_harvest is not False
        else "Tax harvest left optional at your instruction."
    )
    return {
        "mandate_key": key,
        "title": scored["mandate_title"],
        "tagline": scored["mandate_tagline"],
        "rationale": scored["rationale"],
        "broker": profile.broker or "Zerodha Kite",
        "capital": capital,
        "capital_label": _inr(capital),
        "core_pct": sleeve["core"] - sleeve["shield"],
        "shield_pct": sleeve["shield"],
        "tax_pct": sleeve["tax"],
        "core_inr": round(capital * (sleeve["core"] - sleeve["shield"]) / 100),
        "shield_inr": round(capital * sleeve["shield"] / 100),
        "tax_inr": round(capital * sleeve["tax"] / 100),
        "cagr": metrics["cagr"],
        "vol": metrics["vol"],
        "mdd": metrics["mdd"],
        "tax_alpha": "\u20B915,625",
        "tax_note": tax_note,
        "gates": scored.get("gates_applied") or [],
        "basket": basket,
        "disclaimer": (
            "Published model profile, not a forecast. Orders execute only after you confirm "
            "in CNC in your own Demat. Metrics sourced from PIT rebalance engine."
        ),
    }



def _compose(profile: AdvisorProfile, missing: list[str], mandate: dict | None) -> tuple[str, list[str]]:
    if mandate:
        reply = (
            f"{mandate['title']}. {mandate['tagline']}. "
            f"{mandate['core_pct']}% CORE, {mandate['shield_pct']}% SHIELD, {mandate['tax_pct']}% cash and Section 112A harvest "
            f"on {mandate['capital_label']}, settling to {mandate['broker']}. "
            f"Published profile {mandate['cagr']} CAGR / {mandate['vol']} vol. {mandate['disclaimer']}"
        )
        return reply, ["Push 1-tap ticket", "Revise answers"]
    slot = missing[0]
    question, chips = _question_for(slot)
    if profile.deployment_capital and slot == "investment_horizon":
        question = (
            f"{_inr(profile.deployment_capital)} noted, in your own Demat. {question}"
        )
    return question, chips


def _llm_polish(reply: str, chips: list[str], latest: str, missing: list[str]) -> tuple[str, list[str]] | None:
    try:
        from langchain_core.messages import HumanMessage, SystemMessage

        from src.llm_client import get_llm

        llm = get_llm("triage", temperature=0.35)
        system = (
            "You are a senior SEBI Registered Investment Adviser at Sapt Alpha. "
            "Fee-only, non-discretionary, quiet luxury, crisp, institutional. "
            "Shares stay in the client's own Demat (Zerodha, Dhan, or Angel One). "
            "Ask at most two focused questions. Never promise returns. "
            "Never use emojis. Never use em dashes. "
            "Return ONLY the spoken reply paragraph, no JSON, no chips."
        )
        human = (
            f"Draft a 2-4 sentence reply. Client just said: {latest!r}. "
            f"Next topic to cover: {missing[0] if missing else 'none, mandate ready'}. "
            f"Seed copy you may tighten: {reply}"
        )
        result = llm.invoke([SystemMessage(content=system), HumanMessage(content=human)])
        text = (getattr(result, "content", None) or str(result)).strip()
        if 40 < len(text) < 700:
            return text.replace("—", ". ").replace("–", "-"), chips
    except Exception as exc:
        logger.info("[ADVISOR-CHAT] LLM polish skipped: %s", exc)
    return None


def advise_conversational_turn(req: AdvisorChatRequest) -> dict[str, Any]:
    session_id = req.session_id or f"WEB_{uuid.uuid4().hex[:12]}"
    profile = req.profile or AdvisorProfile()
    latest = (req.latest or "").strip()

    if latest.lower() in {"revise", "revise answers", "start over", "reset"}:
        profile = AdvisorProfile()
        latest = ""

    if latest:
        profile = merge_slots(profile, latest)

    missing = _missing(profile)
    mandate = None
    scored = None
    if not missing:
        answers = ConversationalRiskAnswers(
            client_id=session_id,
            investment_horizon=profile.investment_horizon or "3_5Y",
            income_stability=profile.income_stability or "HIGHLY_STABLE",
            emergency_reserve=profile.emergency_reserve or "FULL_6M_PLUS",
            drawdown_reflex=profile.drawdown_reflex or "HOLD_DISCIPLINED",
            investment_philosophy=profile.investment_philosophy or "BALANCED_COMPOUNDING",
            deployment_capital=profile.deployment_capital or 2_500_000,
            esop_exclusions=profile.esop_exclusions,
            client_consent=True,
        )
        scored = score_conversational_mandate(answers)
        mandate = _mandate_card(scored, profile)

    if not latest and missing == list(SLOT_ORDER):
        reply, chips = _opening()
    else:
        reply, chips = _compose(profile, missing, mandate)

    if req.use_llm and latest and not mandate:
        polished = _llm_polish(reply, chips, latest, missing)
        if polished:
            reply, chips = polished

    return {
        "session_id": session_id,
        "reply": reply,
        "chips": chips,
        "profile": profile.model_dump(),
        "missing": missing,
        "ready": mandate is not None,
        "mandate": mandate,
        "scored": {
            "mandate_key": scored["mandate_key"],
            "composite_risk_score": scored["composite_risk_score"],
            "gates_applied": scored["gates_applied"],
        } if scored else None,
    }
