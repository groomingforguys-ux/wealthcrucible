"""Deterministic household solvers. LLMs may only cite named_keys."""
# ruff: noqa: E501

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field

from src.personalization.advisory_rules import (
    StatutoryRules,
    rules_current,
    statutory_named_keys,
)

PLAN_INTENTS = frozenset({"emergency", "retirement", "debt", "insurance", "household"})
REQUIRED_PLAN_FIELDS = (
    "age",
    "monthly_take_home_income",
    "monthly_mandatory_expenses",
)
PLAN_DISCLAIMERS = [
    "Non-discretionary SEBI RIA simulation. Not an issued investment-adviser plan until suitability and a signed IA agreement are on file.",
    "Every rupee and rate below is computed by the household engine. The language layer may not invent figures.",
    "Assumptions (return, inflation, step-up, longevity) are client-chosen inputs, not forecasts or guarantees.",
    "Term and health figures are coverage-gap analysis only. Crucible does not sell insurance.",
    "Loan versus invest is an arithmetic comparison. Prepayment is executed with the lender, not on this platform.",
    "Capital-gains estimates are indicative. Filing remains with the client's CA.",
    "Securities stay in the client's own Demat. No pooled custody.",
]


class HouseholdFactbase(BaseModel):
    client_id: str | None = None
    age: int = Field(ge=18, le=100)
    target_retirement_age: int = Field(default=60, ge=40, le=80)
    monthly_take_home_income: float = Field(ge=0)
    monthly_mandatory_expenses: float = Field(ge=0)
    monthly_discretionary_expenses: float = Field(default=0.0, ge=0)
    liquid_emergency_fund: float = Field(default=0.0, ge=0)
    equity_direct_and_mf: float = Field(default=0.0, ge=0)
    debt_and_fixed_income: float = Field(default=0.0, ge=0)
    gold_and_commodities: float = Field(default=0.0, ge=0)
    real_estate_net_equity: float = Field(default=0.0, ge=0)
    outstanding_home_loan: float = Field(default=0.0, ge=0)
    home_loan_interest_rate: float = Field(default=0.0875, ge=0, le=0.25)
    monthly_emi_total: float = Field(default=0.0, ge=0)
    existing_term_life_cover: float = Field(default=0.0, ge=0)
    existing_health_cover: float = Field(default=0.0, ge=0)
    dependents_count: int = Field(default=0, ge=0)
    expected_portfolio_return: float = Field(default=0.10, ge=0, le=0.20)
    inflation_rate: float = Field(default=0.06, ge=0, le=0.15)
    sip_annual_step_up: float = Field(default=0.10, ge=0, le=0.25)
    emergency_months_target: int = Field(default=6, ge=3, le=12)
    retirement_years: int = Field(default=25, ge=10, le=45)
    tax_regime: Literal["NEW", "OLD"] = "NEW"


class FinancialPlan(BaseModel):
    plan_id: str
    client_id: str | None = None
    fy: str
    summary: str
    applicable_sections: list[str]
    facts_hash: str
    plan_hash: str
    issued_at: datetime
    review_due_on: date
    issued: bool
    focus: str
    assumptions: dict[str, float | int | str]
    named_keys: dict[str, float | int | str]
    answer_markdown: str
    disclaimers: list[str]


def format_inr(value: float) -> str:
    sign = "-" if value < 0 else ""
    n = int(round(abs(value)))
    s = str(n)
    if len(s) <= 3:
        return f"{sign}₹{s}"
    last3 = s[-3:]
    rest = s[:-3]
    groups: list[str] = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    return f"{sign}₹{','.join(reversed(groups))},{last3}"


def format_pct(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}%"


def _hash_payload(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def classify_advisory_intent(query: str) -> str:
    """Classify the user's query intent for routing to the appropriate solver."""
    from src.personalization.ria_knowledge import classify_expanded_intent

    q = query.lower()
    if any(k in q for k in ("emergency", "runway", "buffer", "liquid fund", "6 month", "12 month")):
        return "emergency"
    if any(k in q for k in ("retire", "fire", "sip", "corpus", "compound", "step-up", "step up")):
        return "retirement"
    if any(k in q for k in ("prepay", "pre-pay", "home loan", "debt vs", "prepayment")):
        return "debt"
    if any(k in q for k in ("insurance", "term cover", "term life", "hlv", "health cover", "human life")):
        return "insurance"
    if any(k in q for k in ("new vs old", "regime", "115bac", "slab", "slabs", "income tax")):
        return "regime"
    if any(k in q for k in ("ltcg", "stcg", "112a", "111a", "capital gain", "stock tax", "mutual fund tax")):
        return "capital_gains"
    if any(k in q for k in ("advance tax", "234b", "234c", "deadline", "due date")):
        return "advance_tax"
    if any(k in q for k in ("real estate", "section 54", "54f", "house property", "indexation")):
        return "real_estate"
    if any(k in q for k in ("hra", "house rent allowance", "10(13a)")):
        return "hra"
    if any(k in q for k in ("household", "financial plan", "net worth", "asset mix", "cfo")):
        return "household"
    # Delegate to expanded RIA knowledge classifier for: ria_compliance, product_info,
    # market_infra, esop_rsu, and other RIA-specific intents
    expanded = classify_expanded_intent(query)
    if expanded != "fiduciary":
        return expanded
    return "fiduciary"

RIA_KNOWLEDGE_INTENTS = frozenset({
    "ria_compliance", "product_info", "market_infra", "esop_rsu",
})


def factbase_from_context(ctx: dict[str, Any] | None) -> HouseholdFactbase | None:
    if not ctx:
        return None
    raw = ctx.get("factbase") if isinstance(ctx.get("factbase"), dict) else ctx
    if not isinstance(raw, dict):
        return None
    if any(raw.get(k) in (None, "") for k in REQUIRED_PLAN_FIELDS):
        return None
    try:
        return HouseholdFactbase.model_validate(raw)
    except Exception:
        return None


def missing_plan_fields(ctx: dict[str, Any] | None) -> list[str]:
    raw: dict[str, Any] = {}
    if ctx:
        raw = ctx.get("factbase") if isinstance(ctx.get("factbase"), dict) else ctx
        if not isinstance(raw, dict):
            raw = {}
    return [k for k in REQUIRED_PLAN_FIELDS if raw.get(k) in (None, "")]


def _monthly_rate(annual: float) -> float:
    if annual <= -0.999:
        return 0.0
    return (1.0 + annual) ** (1.0 / 12.0) - 1.0


def future_value_lump(principal: float, years: int, annual_return: float) -> float:
    if years <= 0:
        return principal
    return principal * ((1.0 + annual_return) ** years)


def future_value_step_up_sip(
    monthly: float,
    years: int,
    annual_return: float,
    step_up: float,
) -> float:
    if years <= 0 or monthly <= 0:
        return 0.0
    rate = _monthly_rate(annual_return)
    fv = 0.0
    contrib = monthly
    for month in range(years * 12):
        if month > 0 and month % 12 == 0:
            contrib *= 1.0 + step_up
        fv = fv * (1.0 + rate) + contrib
    return fv


def solve_monthly_sip(
    target_fv: float,
    years: int,
    annual_return: float,
    step_up: float,
) -> float:
    if target_fv <= 0:
        return 0.0
    if years <= 0:
        return target_fv
    low = 0.0
    high = max(target_fv / (years * 12), 1_000.0)
    while future_value_step_up_sip(high, years, annual_return, step_up) < target_fv:
        high *= 2.0
        if high > 1_000_000_000:
            break
    for _ in range(48):
        mid = (low + high) / 2.0
        if future_value_step_up_sip(mid, years, annual_return, step_up) < target_fv:
            low = mid
        else:
            high = mid
    return round(high, 0)


def required_corpus(
    annual_expense_at_retire: float,
    years: int,
    nominal: float,
    inflation: float,
) -> float:
    if years <= 0:
        return 0.0
    real = (1.0 + nominal) / (1.0 + inflation) - 1.0
    if abs(real) < 1e-12:
        return annual_expense_at_retire * years
    return annual_expense_at_retire * (1.0 - (1.0 + real) ** (-years)) / real


def size_emergency(facts: HouseholdFactbase) -> dict[str, float | int]:
    monthly = facts.monthly_mandatory_expenses
    target = monthly * facts.emergency_months_target
    deficit = max(0.0, target - facts.liquid_emergency_fund)
    runway = (facts.liquid_emergency_fund / monthly) if monthly > 0 else 0.0
    return {
        "emergency_months_target": facts.emergency_months_target,
        "emergency_target_inr": round(target, 0),
        "emergency_on_hand_inr": round(facts.liquid_emergency_fund, 0),
        "emergency_deficit_inr": round(deficit, 0),
        "emergency_runway_months": round(runway, 1),
    }


def solve_retirement(facts: HouseholdFactbase, as_of: date | None = None) -> dict[str, float | int]:
    years = max(0, facts.target_retirement_age - facts.age)
    annual_now = facts.monthly_mandatory_expenses * 12.0
    expense_at_retire = annual_now * ((1.0 + facts.inflation_rate) ** years)
    corpus = required_corpus(
        expense_at_retire,
        facts.retirement_years,
        facts.expected_portfolio_return,
        facts.inflation_rate,
    )
    emergency_target = facts.monthly_mandatory_expenses * facts.emergency_months_target
    earmarked = min(facts.liquid_emergency_fund, emergency_target)
    retirement_assets = (
        facts.equity_direct_and_mf
        + facts.debt_and_fixed_income
        + facts.gold_and_commodities
        + max(0.0, facts.liquid_emergency_fund - earmarked)
    )
    fv_assets = future_value_lump(retirement_assets, years, facts.expected_portfolio_return)
    remaining = max(0.0, corpus - fv_assets)
    sip = solve_monthly_sip(
        remaining,
        years,
        facts.expected_portfolio_return,
        facts.sip_annual_step_up,
    )
    return {
        "years_to_retirement": years,
        "annual_mandatory_now_inr": round(annual_now, 0),
        "annual_expense_at_retire_inr": round(expense_at_retire, 0),
        "required_corpus_inr": round(corpus, 0),
        "retirement_assets_inr": round(retirement_assets, 0),
        "projected_assets_at_retire_inr": round(fv_assets, 0),
        "corpus_shortfall_inr": round(remaining, 0),
        "required_monthly_sip_inr": sip,
        "sip_annual_step_up_pct": round(facts.sip_annual_step_up * 100.0, 1),
        "expected_return_pct": round(facts.expected_portfolio_return * 100.0, 1),
        "inflation_pct": round(facts.inflation_rate * 100.0, 1),
        "retirement_years": facts.retirement_years,
    }


def compare_debt_vs_invest(facts: HouseholdFactbase, rules: StatutoryRules) -> dict[str, float | int | str]:
    loan_rate_pct = round(facts.home_loan_interest_rate * 100.0, 2)
    new_post_tax_pct = loan_rate_pct
    old_post_tax_pct = round(facts.home_loan_interest_rate * (1.0 - 0.30) * 100.0, 2)
    equity_net_pct = round(facts.expected_portfolio_return * (1.0 - rules.ltcg_rate) * 100.0, 2)
    compare_rate = new_post_tax_pct if facts.tax_regime == "NEW" else old_post_tax_pct
    spread = round(equity_net_pct - compare_rate, 2)
    if facts.outstanding_home_loan <= 0:
        decision = "NO_LOAN"
    elif abs(spread) < 1.5:
        decision = "COMPARE_FURTHER"
    elif spread < 0:
        decision = "PREPAY_PREFERRED"
    else:
        decision = "INVEST_PREFERRED"
    return {
        "outstanding_home_loan_inr": round(facts.outstanding_home_loan, 0),
        "home_loan_rate_pct": loan_rate_pct,
        "new_regime_post_tax_loan_pct": new_post_tax_pct,
        "old_regime_post_tax_loan_pct": old_post_tax_pct,
        "equity_net_of_ltcg_pct": equity_net_pct,
        "debt_vs_invest_spread_pct": spread,
        "debt_vs_invest_decision": decision,
        "monthly_emi_total_inr": round(facts.monthly_emi_total, 0),
    }


def size_term_gap(facts: HouseholdFactbase) -> dict[str, float | int]:
    annual_income = facts.monthly_take_home_income * 12.0
    low = 15.0 * annual_income + facts.outstanding_home_loan - facts.liquid_emergency_fund
    high = 20.0 * annual_income + facts.outstanding_home_loan - facts.liquid_emergency_fund
    gap_low = max(0.0, low - facts.existing_term_life_cover)
    gap_high = max(0.0, high - facts.existing_term_life_cover)
    return {
        "annual_income_inr": round(annual_income, 0),
        "term_cover_existing_inr": round(facts.existing_term_life_cover, 0),
        "term_cover_needs_low_inr": round(max(0.0, low), 0),
        "term_cover_needs_high_inr": round(max(0.0, high), 0),
        "term_cover_gap_low_inr": round(gap_low, 0),
        "term_cover_gap_high_inr": round(gap_high, 0),
        "health_cover_existing_inr": round(facts.existing_health_cover, 0),
        "dependents_count": facts.dependents_count,
    }


def actual_mix(facts: HouseholdFactbase) -> dict[str, float]:
    total = (
        facts.liquid_emergency_fund
        + facts.equity_direct_and_mf
        + facts.debt_and_fixed_income
        + facts.gold_and_commodities
        + facts.real_estate_net_equity
    )
    if total <= 0:
        return {
            "household_net_worth_inr": 0.0,
            "actual_equity_pct": 0.0,
            "actual_debt_pct": 0.0,
            "actual_gold_pct": 0.0,
            "actual_liquid_pct": 0.0,
            "actual_real_estate_pct": 0.0,
        }
    return {
        "household_net_worth_inr": round(total, 0),
        "actual_equity_pct": round(facts.equity_direct_and_mf / total * 100.0, 1),
        "actual_debt_pct": round(facts.debt_and_fixed_income / total * 100.0, 1),
        "actual_gold_pct": round(facts.gold_and_commodities / total * 100.0, 1),
        "actual_liquid_pct": round(facts.liquid_emergency_fund / total * 100.0, 1),
        "actual_real_estate_pct": round(facts.real_estate_net_equity / total * 100.0, 1),
    }


def _k(keys: dict[str, float | int | str], name: str) -> str:
    value = keys[name]
    if isinstance(value, str):
        return value
    if name.endswith("_months") or name.endswith("months_target"):
        return f"{float(value):.1f}".rstrip("0").rstrip(".")
    if name.endswith("_pct"):
        return format_pct(float(value), digits=2)
    if name.endswith("_count") or name.endswith("_years") or name.endswith("_age") or name.endswith("_months") or name in {
        "years_to_retirement",
        "term_multiple_low",
        "term_multiple_high",
        "equity_ltcg_holding_months",
    }:
        return str(int(value))
    return format_inr(float(value))


def render_plan_markdown(keys: dict[str, float | int | str], focus: str) -> str:
    def g(name: str) -> str:
        return _k(keys, name)
    emergency = (
        f"### Emergency runway\n\n"
        f"Target is **{g('emergency_months_target')} months** of mandatory expenses "
        f"({g('emergency_target_inr')}). On hand: **{g('emergency_on_hand_inr')}**. "
        f"Runway: **{g('emergency_runway_months')} months**. "
        f"Deficit: **{g('emergency_deficit_inr')}**.\n"
    )
    retirement = (
        f"### Retirement corpus and SIP\n\n"
        f"{g('years_to_retirement')} years to the stated retirement age. "
        f"Mandatory spend today {g('annual_mandatory_now_inr')} per year becomes "
        f"**{g('annual_expense_at_retire_inr')}** at retirement after {g('inflation_pct')} inflation. "
        f"Required corpus (growing withdrawals for {g('retirement_years')} years at "
        f"{g('expected_return_pct')} nominal) is **{g('required_corpus_inr')}**.\n\n"
        f"Financial assets tagged to this goal: {g('retirement_assets_inr')}, "
        f"projected to {g('projected_assets_at_retire_inr')}. "
        f"Shortfall **{g('corpus_shortfall_inr')}**. "
        f"Required monthly SIP with {g('sip_annual_step_up_pct')} annual step-up: "
        f"**{g('required_monthly_sip_inr')}**.\n"
    )
    debt = (
        f"### Home loan versus invest\n\n"
        f"Outstanding loan **{g('outstanding_home_loan_inr')}** at {g('home_loan_rate_pct')}. "
        f"New-regime post-tax hurdle {g('new_regime_post_tax_loan_pct')}; "
        f"old-regime indicative hurdle (30% slab on Section 24(b) interest) "
        f"{g('old_regime_post_tax_loan_pct')}. "
        f"Equity net of {g('ltcg_rate_pct')} LTCG: {g('equity_net_of_ltcg_pct')}. "
        f"Spread {g('debt_vs_invest_spread_pct')}. "
        f"Engine decision: **{g('debt_vs_invest_decision')}**. "
        f"Monthly EMI total {g('monthly_emi_total_inr')}. "
        f"Prepayment, if chosen, is executed with the lender.\n"
    )
    insurance = (
        f"### Protection gap (analysis only)\n\n"
        f"Needs-based term range is **{g('term_cover_needs_low_inr')} to {g('term_cover_needs_high_inr')}** "
        f"({g('term_multiple_low')}× to {g('term_multiple_high')}× income of {g('annual_income_inr')} plus outstanding debt, minus liquid assets). "
        f"Existing term cover {g('term_cover_existing_inr')}. "
        f"Gap **{g('term_cover_gap_low_inr')} to {g('term_cover_gap_high_inr')}**. "
        f"Existing health cover {g('health_cover_existing_inr')}. "
        f"Dependents: {g('dependents_count')}. "
        f"This is not an insurance solicitation.\n"
    )
    mix = (
        f"### Household mix\n\n"
        f"Declared net worth **{g('household_net_worth_inr')}** — "
        f"equity {g('actual_equity_pct')}, debt {g('actual_debt_pct')}, "
        f"gold {g('actual_gold_pct')}, liquid {g('actual_liquid_pct')}, "
        f"real estate {g('actual_real_estate_pct')}. "
        f"Target mix, if a suitability assessment is on file, is equity "
        f"{g('target_equity_pct')} / debt {g('target_debt_pct')} / gold {g('target_gold_pct')}.\n"
    )
    head = (
        f"### Household plan · {g('fy')}\n\n"
        f"Figures are engine output for {g('assessment_year')} ({g('source')}). "
        f"Assumptions: return {g('expected_return_pct')}, inflation {g('inflation_pct')}, "
        f"SIP step-up {g('sip_annual_step_up_pct')}.\n\n"
    )
    sections = {
        "emergency": emergency,
        "retirement": retirement,
        "debt": debt,
        "insurance": insurance,
        "household": emergency + "\n" + retirement + "\n" + debt + "\n" + insurance + "\n" + mix,
    }
    body = sections.get(focus, sections["household"])
    return head + body


def _slab_lines(slabs: tuple) -> str:
    lines: list[str] = []
    for slab in slabs:
        rate = "Nil" if slab.rate == 0 else format_pct(slab.rate * 100.0, 0)
        if slab.lower_inr == 0 and slab.upper_inr is not None:
            band = f"{format_inr(0)} to {format_inr(slab.upper_inr)}"
        elif slab.upper_inr is None:
            band = f"Above {format_inr(slab.lower_inr)}"
        else:
            band = f"{format_inr(slab.lower_inr + 1)} to {format_inr(slab.upper_inr)}"
        lines.append(f"- **{band}**: {rate}")
    return "\n".join(lines)


def _stat(keys: dict[str, float | int | str], name: str) -> str:
    return _k(keys, name)


def render_statutory_markdown(intent: str, rules: StatutoryRules) -> tuple[str, str, list[str], str]:
    keys = statutory_named_keys(rules)

    def g(name: str) -> str:
        return _stat(keys, name)
    if intent == "regime":
        answer = (
            f"### New vs Old tax regime ({rules.fy} / {rules.source})\n\n"
            f"**1. New tax regime (Section 115BAC — default):**\n"
            f"{_slab_lines(rules.new_regime_slabs)}\n"
            f"- Salaried standard deduction: **{g('standard_deduction_new_inr')}**. "
            f"Section 87A rebate covers taxable income up to **{g('rebate_87a_new_income_limit_inr')}** "
            f"(maximum rebate {g('rebate_87a_new_max_inr')}).\n\n"
            f"**2. Old regime deduction caps (not available in the default new regime):**\n"
            f"- Section 80C: {g('deduction_80c_inr')}\n"
            f"- Section 80D (self): {g('deduction_80d_self_inr')} "
            f"(senior {g('deduction_80d_senior_inr')})\n"
            f"- Section 80CCD(1B) NPS: {g('deduction_80ccd_1b_inr')}\n"
            f"- Section 24(b) self-occupied interest: {g('section_24b_self_occupied_inr')}\n"
            f"- Standard deduction: {g('standard_deduction_old_inr')}\n\n"
            f"Compare both regimes with the client's actual deductions. "
            f"The engine will not guess a breakeven without those inputs.\n"
        )
        return "INCOME_TAX_REGIMES", f"New vs Old tax regime ({rules.fy})", ["Section 115BAC", "Section 87A", "Section 16(ia)"], answer
    if intent == "capital_gains":
        answer = (
            f"### Capital gains ({rules.fy} / {rules.source})\n\n"
            f"**Equity shares and equity mutual funds (STT paid):**\n"
            f"- LTCG held over {g('equity_ltcg_holding_months')} months: **{g('ltcg_rate_pct')}** under Section 112A, "
            f"annual exemption **{g('ltcg_exemption_inr')}**.\n"
            f"- STCG held {g('equity_ltcg_holding_months')} months or less: **{g('stcg_rate_pct')}** under Section 111A.\n\n"
            f"Harvesting the Section 112A exemption resets cost basis only on lots the FIFO engine selects. "
            f"Debt mutual funds acquired on or after 1 April 2023 are taxed at slab rates under Section 50AA.\n"
        )
        return "CAPITAL_GAINS_TAX", "Capital gains tax framework", ["Section 112A", "Section 111A", "Section 50AA"], answer
    if intent == "advance_tax":
        answer = (
            "### Advance tax calendar\n\n"
            f"If estimated net tax after TDS exceeds **{g('advance_tax_threshold_inr')}**, four instalments apply:\n\n"
            f"1. On or before 15 June: {g('advance_tax_q1_pct')} of estimated tax\n"
            f"2. On or before 15 September: {g('advance_tax_q2_pct')}\n"
            f"3. On or before 15 December: {g('advance_tax_q3_pct')}\n"
            f"4. On or before 15 March: {g('advance_tax_q4_pct')}\n\n"
            "Section 234C: 1% per month on an instalment shortfall. "
            "Section 234B: 1% per month if at least 90% is unpaid by 31 March.\n"
        )
        return "ADVANCE_TAX_COMPLIANCE", "Advance tax instalment schedule", ["Section 208", "Section 234B", "Section 234C"], answer
    if intent == "real_estate":
        cutoff = rules.real_estate_indexation_cutoff.strftime("%d %B %Y")
        answer = (
            f"### Real estate capital gains ({rules.fy})\n\n"
            f"- Acquired on or after {cutoff}: LTCG at **{g('ltcg_rate_pct')}** without indexation.\n"
            f"- Acquired before {cutoff}: choose {g('ltcg_rate_pct')} without indexation or {g('real_estate_indexed_rate_pct')} with indexation.\n\n"
            f"Section 54 / 54F: reinvest into a residential house in India within 1 year before or 2 years after "
            f"(or construct within 3 years). Exemption cap **{g('section_54_cap_inr')}**. "
            f"Park unutilised gains in CGAS before the ITR due date.\n"
        )
        return "REAL_ESTATE_TAXATION", "Real estate capital gains & Section 54/54F", ["Section 54", "Section 54F", "Section 112"], answer
    if intent == "hra":
        answer = (
            "### HRA exemption (old regime only)\n\n"
            "Exemption is the minimum of:\n"
            "1. Actual HRA received\n"
            f"2. Rent paid minus {g('hra_salary_offset_pct')} of basic salary plus DA\n"
            f"3. {g('hra_metro_pct')} of basic salary in Delhi, Mumbai, Kolkata, Chennai; otherwise {g('hra_non_metro_pct')}\n\n"
            "HRA is not available under the default new regime (Section 115BAC).\n"
        )
        return "HRA_EXEMPTION", "HRA tax exemption formula", ["Section 10(13A)", "Rule 2A"], answer
    answer = (
        f"### Fiduciary note ({rules.fy})\n\n"
        "1. Direct Demat equity and direct mutual funds carry zero distributor trail.\n"
        "2. A household plan requires age, take-home income, and mandatory expenses in the factbase. "
        "The language layer will not invent those figures.\n"
        "3. Assets remain in the client's own PAN Demat at CDSL/NSDL.\n"
    )
    return "FIDUCIARY_FINANCIAL_ADVISORY", "Institutional fiduciary guidance", ["SEBI (Investment Advisers) Regulations, 2013", "Income Tax Act, 1961"], answer


def compose_plan(
    facts: HouseholdFactbase,
    *,
    focus: str = "household",
    suitability_allocation: dict[str, float] | None = None,
    gates: list[str] | None = None,
    issued: bool = False,
    as_of: date | None = None,
    plan_id: str | None = None,
) -> FinancialPlan:
    as_of = as_of or date.today()
    rules = rules_current(as_of)
    emergency = size_emergency(facts)
    retirement = solve_retirement(facts, as_of)
    debt = compare_debt_vs_invest(facts, rules)
    insurance = size_term_gap(facts)
    mix = actual_mix(facts)
    alloc = suitability_allocation or {}
    named: dict[str, float | int | str] = {}
    named.update(statutory_named_keys(rules))
    named.update(emergency)
    named.update(retirement)
    named.update(debt)
    named.update(insurance)
    named.update(mix)
    named["target_equity_pct"] = float(alloc.get("equity_pct", 0.0))
    named["target_debt_pct"] = float(alloc.get("debt_pct", 0.0))
    named["target_gold_pct"] = float(alloc.get("gold_pct", 0.0))
    named["age"] = facts.age
    named["target_retirement_age"] = facts.target_retirement_age
    named["term_multiple_low"] = 15
    named["term_multiple_high"] = 20
    if gates:
        named["suitability_gates"] = ", ".join(gates)
    use_focus = focus if focus in PLAN_INTENTS else "household"
    markdown = render_plan_markdown(named, use_focus)
    facts_hash = _hash_payload(facts.model_dump())
    pid = plan_id or f"PLAN_{uuid.uuid4().hex[:12].upper()}"
    issued_at = datetime.now(timezone.utc)
    review = as_of + timedelta(days=365)
    plan_hash = _hash_payload(
        {
            "plan_id": pid,
            "facts_hash": facts_hash,
            "named_keys": named,
            "issued": issued,
            "fy": rules.fy,
        }
    )
    summary = {
        "emergency": "Emergency runway",
        "retirement": "Retirement corpus and step-up SIP",
        "debt": "Home loan versus invest",
        "insurance": "Protection gap analysis",
        "household": "Household financial plan",
    }[use_focus]
    disclaimers = list(PLAN_DISCLAIMERS)
    if issued:
        disclaimers[0] = (
            "Non-discretionary SEBI RIA household plan issued under a signed IA agreement. "
            "No return is guaranteed. Orders execute only after client confirmation."
        )
    return FinancialPlan(
        plan_id=pid,
        client_id=facts.client_id,
        fy=rules.fy,
        summary=f"{summary} ({rules.fy})",
        applicable_sections=["SEBI (Investment Advisers) Regulations, 2013", "Income Tax Act, 1961", "Section 112A"],
        facts_hash=facts_hash,
        plan_hash=plan_hash,
        issued_at=issued_at,
        review_due_on=review,
        issued=issued,
        focus=use_focus,
        assumptions={
            "expected_portfolio_return": facts.expected_portfolio_return,
            "inflation_rate": facts.inflation_rate,
            "sip_annual_step_up": facts.sip_annual_step_up,
            "emergency_months_target": facts.emergency_months_target,
            "retirement_years": facts.retirement_years,
            "tax_regime": facts.tax_regime,
        },
        named_keys=named,
        answer_markdown=markdown,
        disclaimers=disclaimers,
    )
