"""Statutory registry and household planner (zero-math) tests."""

from __future__ import annotations

import re
from datetime import date, timedelta

import pytest

from src.crucible.persist import StoredAccount, StoredAssessment
from src.crucible.service import HouseholdPlanRequest, issue_financial_plan
from src.exceptions import SuitabilityError
from src.personalization.advisory_rules import (
    UnknownAssessmentYearError,
    current_fy,
    rules_current,
    rules_for,
)
from src.personalization.financial_planner import (
    HouseholdFactbase,
    compose_plan,
    factbase_from_context,
    format_inr,
    format_pct,
    future_value_step_up_sip,
    missing_plan_fields,
    size_emergency,
    solve_monthly_sip,
)
from src.personalization.tax_harvester import LTCG_ANNUAL_EXEMPTION_LIMIT, LTCG_RATE, STCG_RATE


def _facts(**kwargs) -> HouseholdFactbase:
    payload = {
        "age": 38,
        "target_retirement_age": 60,
        "monthly_take_home_income": 250_000,
        "monthly_mandatory_expenses": 120_000,
        "liquid_emergency_fund": 200_000,
        "equity_direct_and_mf": 4_000_000,
        "debt_and_fixed_income": 1_000_000,
        "gold_and_commodities": 300_000,
        "outstanding_home_loan": 5_000_000,
        "home_loan_interest_rate": 0.0875,
        "monthly_emi_total": 45_000,
        "existing_term_life_cover": 10_000_000,
        "expected_portfolio_return": 0.12,
    }
    payload.update(kwargs)
    return HouseholdFactbase(**payload)


def _allowed(named: dict) -> set[str]:
    allowed: set[str] = set()
    for value in named.values():
        if isinstance(value, str):
            allowed.add(value)
            continue
        allowed.add(format_inr(float(value)))
        allowed.add(format_pct(float(value), 1))
        allowed.add(format_pct(float(value), 2))
        allowed.add(str(int(value)) if float(value) == int(float(value)) else str(value))
        allowed.add(f"{float(value):.1f}".rstrip("0").rstrip("."))
    return allowed


def test_current_fy_is_registered():
    fy = current_fy(date(2026, 10, 4))
    assert fy == "FY2026-27"
    rules = rules_for(fy)
    assert rules.ltcg_exemption_inr == 125_000
    assert rules.new_regime_slabs[0].upper_inr == 400_000


def test_unknown_fy_fails_loudly():
    with pytest.raises(UnknownAssessmentYearError):
        rules_for("FY2099-00")


def test_harvester_rates_match_current_rules():
    rules = rules_current(date(2026, 10, 4))
    assert LTCG_RATE == rules.ltcg_rate
    assert STCG_RATE == rules.stcg_rate
    assert LTCG_ANNUAL_EXEMPTION_LIMIT == rules.ltcg_exemption_inr


def test_emergency_deficit_is_deterministic():
    result = size_emergency(_facts())
    assert result["emergency_target_inr"] == 720_000
    assert result["emergency_deficit_inr"] == 520_000
    assert result["emergency_runway_months"] == pytest.approx(1.7, abs=0.05)


def test_step_up_sip_roundtrip():
    monthly = 40_000
    fv = future_value_step_up_sip(monthly, 10, 0.12, 0.10)
    solved = solve_monthly_sip(fv, 10, 0.12, 0.10)
    assert solved == pytest.approx(monthly, rel=0.01)


def test_plan_markdown_cites_only_named_keys():
    plan = compose_plan(_facts())
    allowed = _allowed(plan.named_keys)
    for amount in re.findall(r"₹[\d,]*\d", plan.answer_markdown):
        assert amount in allowed
    assert plan.named_keys["debt_vs_invest_decision"] in {
        "INVEST_PREFERRED",
        "COMPARE_FURTHER",
        "PREPAY_PREFERRED",
        "NO_LOAN",
    }
    assert plan.named_keys["required_monthly_sip_inr"] >= 0


def test_factbase_from_context_requires_three_fields():
    assert factbase_from_context({"age": 40}) is None
    assert missing_plan_fields({"age": 40}) == [
        "monthly_take_home_income",
        "monthly_mandatory_expenses",
    ]
    facts = factbase_from_context({
        "age": 40,
        "monthly_take_home_income": 100000,
        "monthly_mandatory_expenses": 50000,
    })
    assert facts is not None
    assert facts.age == 40


def _assessment() -> StoredAssessment:
    return StoredAssessment(
        id=1,
        client_id="CL_GATE",
        assigned_basket="CORE",
        risk_profile="BALANCED",
        review_due_on=date.today() + timedelta(days=300),
        answers={},
        allocation={"equity_pct": 70.0, "debt_pct": 20.0, "gold_pct": 10.0},
        gates_applied=[],
    )


def test_issue_plan_requires_signed_agreement(monkeypatch):
    monkeypatch.setattr("src.crucible.service.latest_assessment", lambda _cid: _assessment())
    monkeypatch.setattr(
        "src.crucible.service.load_account",
        lambda _cid: StoredAccount("CL_GATE", "KYC_VERIFIED", "CORE", "BALANCED"),
    )
    with pytest.raises(SuitabilityError, match="agreement"):
        issue_financial_plan(HouseholdPlanRequest(
            client_id="CL_GATE",
            client_consent=True,
            factbase=_facts(client_id="CL_GATE"),
        ))


def test_issue_plan_after_agreement(monkeypatch):
    monkeypatch.setattr("src.crucible.service.latest_assessment", lambda _cid: _assessment())
    monkeypatch.setattr(
        "src.crucible.service.load_account",
        lambda _cid: StoredAccount("CL_GATE", "AGREEMENT_SIGNED", "CORE", "BALANCED"),
    )
    monkeypatch.setattr("src.crucible.service.persist_factbase", lambda *a, **k: None)
    monkeypatch.setattr("src.crucible.service.persist_financial_plan", lambda *a, **k: None)
    out = issue_financial_plan(HouseholdPlanRequest(
        client_id="CL_GATE",
        client_consent=True,
        factbase=_facts(client_id="CL_GATE"),
    ))
    assert out["status"] == "ISSUED"
    assert out["zero_math_invariant"] is True
    assert out["verified_facts"]["emergency_deficit_inr"] == 520000
    assert out["plan"]["issued"] is True
