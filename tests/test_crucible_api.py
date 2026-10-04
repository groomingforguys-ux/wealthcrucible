"""API tests for RIA crucible endpoints."""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from src.api.app import app
from src.db.session import init_db

client = TestClient(app)

BASE = {
    "capital": 2_500_000,
    "annual_income_tier": "₹25L – ₹50L",
    "age_band": "35_50",
    "emergency_buffer": "YES_6M",
    "investment_horizon": "3_7Y",
    "investment_objective": "GROWTH",
    "investment_knowledge": "INTERMEDIATE",
    "dependents": "SOME",
    "loss_scenario_reflex": "BALANCED",
    "excluded_sectors": [],
    "excluded_tickers": [],
    "tax_regime": "NEW",
    "broker": "ZERODHA",
}


def test_suitability_requires_consent():
    res = client.post("/api/v1/crucible/suitability", json={**BASE, "client_consent": False})
    assert res.status_code == 400


def test_suitability_scores_balanced_core():
    res = client.post("/api/v1/crucible/suitability", json={**BASE, "client_consent": True})
    assert res.status_code == 200
    data = res.json()
    assert data["risk_profile"] == "BALANCED"
    assert data["assigned_basket"] == "CORE"


def test_personalize_wires_solver_and_disclaimers():
    init_db()
    res = client.post(
        "/api/v1/crucible/personalize",
        json={**BASE, "client_consent": True, "client_id": "CL_API_BAL"},
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["operating_framework"] == "SEBI_RIA_NON_DISCRETIONARY"
    assert data["suitability"]["assigned_basket"] == "CORE"
    assert data["execution_requires_client_confirmation"] is True
    assert data["proposal"]["proposed_trades"]
    assert all(t["shares"] == int(t["shares"]) for t in data["proposal"]["proposed_trades"])
    assert any("not indicative of future results" in d for d in data["disclaimers"])
    assert data["fee_disclosure"]["distribution_commission"] == 0.0
    metrics = data["published_metrics"]
    assert "Not a return guarantee" in metrics["label"]


def test_personalize_short_horizon_uses_shield():
    init_db()
    res = client.post(
        "/api/v1/crucible/personalize",
        json={
            **BASE,
            "client_id": "CL_API_SHIELD",
            "client_consent": True,
            "investment_horizon": "1_3Y",
            "loss_scenario_reflex": "AGGRESSIVE",
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["suitability"]["assigned_basket"] == "SHIELD"
    assert "HORIZON_1_3Y_MAX_CONSERVATIVE" in data["suitability"]["gates_applied"]


def test_tax_harvest_no_lots_is_no_lots():
    init_db()
    res = client.post(
        "/api/v1/crucible/tax-harvest",
        json={"client_id": "CL_API_TAX", "client_consent": True, "tax_lots": []},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "NO_LOTS"


def test_tax_harvest_scans_fifo_lot():
    init_db()
    res = client.post(
        "/api/v1/crucible/tax-harvest",
        json={
            "client_id": "CL_API_TAX2",
            "client_consent": True,
            "tax_lots": [{
                "lot_id": "L1",
                "ticker": "TCS",
                "quantity": 20,
                "purchase_price": 8000.0,
                "purchase_date": (date.today() - timedelta(days=40)).isoformat(),
            }],
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["status"] in {"HARVEST_CANDIDATES", "NO_ACTION"}
    assert data["execution_requires_client_confirmation"] is True


def test_smart_sip_buy_only():
    init_db()
    res = client.post(
        "/api/v1/crucible/smart-sip",
        json={
            "client_id": "CL_API_SIP",
            "deposit_amount_inr": 50_000,
            "assigned_basket": "CORE",
            "client_consent": True,
            "holdings": {},
            "cash_balance": 0,
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["status"] in {"SIP_BUYS_READY", "NO_ACTION"}
    for trade in data.get("trades", []):
        assert trade["side"] == "BUY"


def test_rebalance_requires_assessment():
    init_db()
    res = client.post(
        "/api/v1/crucible/rebalance",
        json={
            "client_id": "CL_NEVER_SEEN",
            "client_consent": True,
            "holdings": {"TCS": 10},
            "cash_balance": 100000,
        },
    )
    assert res.status_code == 409


def test_household_plan_requires_consent():
    res = client.post(
        "/api/v1/crucible/plan",
        json={
            "client_id": "CL_PLAN_NOCONSENT",
            "client_consent": False,
            "factbase": {
                "age": 38,
                "monthly_take_home_income": 250000,
                "monthly_mandatory_expenses": 120000,
            },
        },
    )
    assert res.status_code == 400
    assert "consent" in res.json()["detail"].lower()
