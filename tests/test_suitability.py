"""SEBI RIA suitability scorer tests."""

from src.crucible.suitability import SuitabilityAnswers, score_suitability
from src.personalization.models import RiskProfile


def _answers(**kwargs) -> SuitabilityAnswers:
    payload = {
        "capital": 2_500_000,
        "annual_income_tier": "₹25L – ₹50L",
        "age_band": "35_50",
        "emergency_buffer": "YES_6M",
        "investment_horizon": "3_7Y",
        "investment_objective": "GROWTH",
        "investment_knowledge": "INTERMEDIATE",
        "dependents": "SOME",
        "loss_scenario_reflex": "BALANCED",
        "client_consent": True,
    }
    payload.update(kwargs)
    return SuitabilityAnswers(**payload)


def test_balanced_profile_maps_to_core():
    result = score_suitability(_answers())
    assert result.risk_profile == RiskProfile.BALANCED
    assert result.assigned_basket == "CORE"
    assert result.allocation["equity_pct"] == 70.0
    assert "SEBI IA Regulations 16 and 17" in result.rationale
    assert result.retention_until.year - result.review_due_on.year >= 4


def test_short_horizon_gates_to_conservative():
    result = score_suitability(_answers(
        investment_horizon="1_3Y",
        loss_scenario_reflex="AGGRESSIVE",
        investment_objective="MAX_GROWTH",
        age_band="UNDER_35",
        emergency_buffer="YES_6M",
        investment_knowledge="EXPERIENCED",
        dependents="NONE",
        annual_income_tier="₹1 Crore+",
    ))
    assert result.risk_profile == RiskProfile.CONSERVATIVE
    assert result.assigned_basket == "SHIELD"
    assert "HORIZON_1_3Y_MAX_CONSERVATIVE" in result.gates_applied


def test_minimal_buffer_gates_to_conservative():
    result = score_suitability(_answers(
        emergency_buffer="MINIMAL",
        loss_scenario_reflex="AGGRESSIVE",
        investment_horizon="7Y_PLUS",
        investment_objective="MAX_GROWTH",
    ))
    assert result.risk_profile == RiskProfile.CONSERVATIVE
    assert "EMERGENCY_BUFFER_MINIMAL_MAX_CONSERVATIVE" in result.gates_applied


def test_novice_cannot_be_aggressive():
    result = score_suitability(_answers(
        investment_knowledge="NOVICE",
        loss_scenario_reflex="AGGRESSIVE",
        investment_horizon="7Y_PLUS",
        investment_objective="MAX_GROWTH",
        age_band="UNDER_35",
        dependents="NONE",
        annual_income_tier="₹1 Crore+",
        emergency_buffer="YES_6M",
    ))
    assert result.risk_profile != RiskProfile.AGGRESSIVE
    assert result.risk_profile in {RiskProfile.BALANCED, RiskProfile.CONSERVATIVE}


def test_assigned_risk_is_min_of_capacity_and_tolerance():
    result = score_suitability(_answers(
        age_band="OVER_60",
        dependents="HIGH",
        annual_income_tier="< ₹25 Lakhs",
        emergency_buffer="PARTIAL_3M",
        investment_knowledge="NOVICE",
        loss_scenario_reflex="AGGRESSIVE",
        investment_horizon="7Y_PLUS",
        investment_objective="MAX_GROWTH",
    ))
    assert result.capacity_band == RiskProfile.CONSERVATIVE
    assert result.risk_profile == RiskProfile.CONSERVATIVE
    assert result.assigned_basket == "SHIELD"


def test_aggressive_clears_only_when_both_sides_allow():
    result = score_suitability(_answers(
        capital=10_000_000,
        age_band="UNDER_35",
        annual_income_tier="₹1 Crore+",
        emergency_buffer="YES_6M",
        dependents="NONE",
        investment_knowledge="EXPERIENCED",
        investment_horizon="7Y_PLUS",
        investment_objective="MAX_GROWTH",
        loss_scenario_reflex="AGGRESSIVE",
    ))
    assert result.risk_profile == RiskProfile.AGGRESSIVE
    assert result.assigned_basket == "EDGE"
    assert result.allocation["equity_pct"] == 85.0
