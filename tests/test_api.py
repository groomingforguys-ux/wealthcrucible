"""
Unit tests for FastAPI endpoints.
=================================
"""

import pytest
from fastapi.testclient import TestClient
from src.api.app import app

client = TestClient(app)


def test_root_and_health():
    res_root = client.get("/")
    assert res_root.status_code == 200
    assert "Sapt Alpha" in res_root.text or "सप्त" in res_root.text or "Crucible Wealth" in res_root.text

    res_sample = client.get("/sample-portfolio")
    assert res_sample.status_code == 200
    assert res_sample.json()["platform"] == "Crucible Wealth"

    res_health = client.get("/api/v1/health")
    assert res_health.status_code == 200
    data = res_health.json()
    assert data["status"] == "healthy"
    assert data["zero_math_invariant"] is True


def test_governance_seed_and_query():
    seed_payload = {
        "ticker": "INFY",
        "name": "Infosys Ltd",
        "sector": "Information Technology",
        "promoter_holding_pct": 14.8,
        "promoter_pledge_pct": 0.0,
        "annual_revenue_cr": 150000.0,
        "market_cap_cr": 650000.0,
        "directors": [
            {"din": "0101", "name": "Salil Parekh", "is_independent": False},
        ],
        "auditor": {
            "firm_name": "Deloitte Haskins & Sells LLP",
            "nfra_flagged": False,
            "mid_term_resignations": 0,
            "financial_year": "FY2026",
            "resigned_midterm": False,
        },
    }

    res_seed = client.post("/api/v1/governance/seed", json=seed_payload)
    assert res_seed.status_code == 200

    res_get = client.get("/api/v1/governance/INFY")
    assert res_get.status_code == 200
    gov = res_get.json()
    assert gov["ticker"] == "INFY"
    assert gov["governance_score"] >= 80
    assert gov["risk_level"] == "LOW"


def test_market_status_endpoint():
    res = client.get("/api/v1/market-status")
    assert res.status_code == 200
    data = res.json()
    assert "is_open" in data
    assert "current_time_ist" in data
    assert "market_session" in data


def test_personalize_dual_engine_with_tcs():
    payload = {
        "capital": 2500000.0,
        "scenario_reaction": "HOLD_AND_REBALANCE",
        "runway_months": "12+ Months",
        "horizon": "3-7 Years",
        "excluded_sectors": [],
        "excluded_tickers": []
    }
    res = client.post("/api/v1/personalize-client", json=payload)
    assert res.status_code == 200
    data = res.json()

    # Verify 4 Direct Mutual Funds
    mf_basket = data["mutual_fund_basket"]
    assert len(mf_basket) == 4
    assert sum(f["weight_pct"] for f in mf_basket) == 100.0

    # Verify 8 Conviction Stocks including TCS
    eq_basket = data["direct_equity_basket"]
    assert len(eq_basket) == 8
    tickers = [s["ticker"] for s in eq_basket]
    assert "TCS" in tickers
    tcs = next(s for s in eq_basket if s["ticker"] == "TCS")
    assert tcs["target_weight_pct"] == 12.0
    assert tcs["shares"] > 0
    assert tcs["sector"] == "Information Technology"

    # Verify discrete integer share arithmetic
    total_eq_val = sum(s["actual_value_inr"] for s in eq_basket)
    assert total_eq_val <= 2500000.0
    assert data["residual_cash_sweep_inr"] >= 0.0


def test_execute_mandate_simulation():
    payload = {
        "mandate_id": "MANDATE_TEST_101",
        "broker": "Zerodha Kite",
        "capital": 2500000.0,
        "confirmed_by_client": True
    }
    res = client.post("/api/v1/execute-mandate-simulation", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert "order_id" in data
    assert data["equity_orders_status"] == "8/8 LOTS SLICED & CONFIRMED"
    assert data["demat_custody"]["depository"] == "CDSL"
    assert data["demat_custody"]["client_pan_verified"] is True


def test_ria_copilot_regime_and_privacy():
    # Primary RIA Co-Pilot endpoint test
    res = client.post("/api/v1/ria-copilot", json={"query": "New vs Old tax regime comparison for FY 2025-26"})
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "INCOME_TAX_REGIMES"
    assert "Section 115BAC" in data["applicable_sections"]
    assert "Ephemeral In-Memory Advisory" in data["confidentiality_guarantee"]

    # Backward-compatible alias verification
    res_alias = client.post("/api/v1/ca-copilot", json={"query": "New vs Old tax regime comparison for FY 2025-26"})
    assert res_alias.status_code == 200
    assert res_alias.json()["category"] == "INCOME_TAX_REGIMES"

    # Fiduciary advisory query
    res2 = client.post("/api/v1/ria-copilot", json={"query": "Direct Demat vs distributor regular plan commission bleed"})
    assert res2.status_code == 200
    data2 = res2.json()
    assert "Direct Demat" in data2["answer_markdown"]
    assert data2["zero_math_invariant"] is True


def test_ria_copilot_runs_household_solvers():
    res = client.post("/api/v1/ria-copilot", json={
        "query": "How much emergency fund and SIP do I need?",
        "client_context": {
            "age": 38,
            "monthly_take_home_income": 250000,
            "monthly_mandatory_expenses": 120000,
            "liquid_emergency_fund": 200000,
            "equity_direct_and_mf": 4000000,
        },
    })
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "HOUSEHOLD_FINANCIAL_PLAN"
    assert data["plan_status"] == "SIMULATION"
    assert data["verified_facts"]["emergency_deficit_inr"] == 520000
    assert "₹5,20,000" in data["answer_markdown"]


def test_ria_copilot_refuses_to_invent_plan_numbers():
    res = client.post("/api/v1/ria-copilot", json={"query": "Calculate my FIRE corpus and monthly SIP"})
    assert res.status_code == 200
    data = res.json()
    assert data["plan_status"] == "NEEDS_INPUTS"
    assert "age" in data["missing_inputs"]
    assert data["verified_facts"] == {}


def test_basket_backtest_windows():
    res = client.get("/api/v1/backtest/CORE")
    assert res.status_code == 200
    data = res.json()
    assert data["basket"] == "CORE"
    assert "PIT" in data["engine"]
    labels = [row["label"] for row in data["chart_benchmarks"]]
    assert labels == ["Nifty 50 TRI", "Popular MF average"]
    shield = client.get("/api/v1/backtest/SHIELD")
    assert shield.status_code == 200
    assert [row["label"] for row in shield.json()["chart_benchmarks"]] == [
        "Liquid / G-Sec",
        "Popular MF average",
    ]
    edge = client.get("/api/v1/backtest/EDGE")
    assert edge.status_code == 200
    assert [row["label"] for row in edge.json()["chart_benchmarks"]] == [
        "Nifty 50 TRI",
        "Nifty 500",
    ]
    for window in ("3M", "6M", "9M", "1Y", "3Y", "5Y"):
        w = data["windows"][window]
        assert w["trading_days"] > 10
        assert w["hover"]["basket"][0] == 100.0
        assert len(w["hover"]["dates"]) == len(w["hover"]["basket"])
        assert "cagr_pct" in w["basket"]
        assert "cagr_pct" in w["nifty50"]
        assert "buyhold" in w["hover"]
        assert "rebalance_alpha_pct" in w
        if window in ("3M", "6M", "9M"):
            assert w["return_kind"] == "period"
            assert w["headline_return_pct"] == w["total_return_pct"]
        else:
            assert w["return_kind"] == "cagr"
    bad = client.get("/api/v1/backtest/FOO")
    assert bad.status_code == 404


def test_legal_and_trust_pages():
    pages = {
        "/about": "About Us",
        "/terms": "Terms",
        "/privacy": "Privacy",
        "/cookies": "Cookie",
        "/security": "Security",
        "/refunds": "Refund",
        "/compliance": "SEBI",
        "/support": "Support",
        "/status": "Telemetry",
    }
    css = client.get("/static/legal.css")
    assert css.status_code == 200
    assert b"--gold-dark" in css.content

    for logo_path in [
        "/static/images/crucible_logo_dark.svg",
        "/static/images/crucible_logo_light.svg",
        "/static/images/crucible_mark_dark.svg",
        "/static/images/crucible_mark_light.svg",
    ]:
        logo = client.get(logo_path)
        assert logo.status_code == 200
        assert b"<svg" in logo.content

    for path, needle in pages.items():
        res = client.get(path)
        assert res.status_code == 200, path
        assert "legal.css" in res.text
        assert needle.lower() in res.text.lower() or "सप्त" in res.text


def test_calculators_and_advisor_surfaces():
    calcs = client.get("/calculators")
    assert calcs.status_code == 200
    assert "Direct indexing" in calcs.text
    assert "Section 112A" in calcs.text
    assert client.get("/static/calculators.css").status_code == 200
    assert client.get("/static/calculators.js").status_code == 200

    desk = client.get("/advisor")
    assert desk.status_code == 200
    assert "Adviser Desk" in desk.text
    assert "Suitability scanner" in desk.text
    assert client.get("/adviser").status_code == 200
    assert client.get("/static/advisor.css").status_code == 200
    assert client.get("/static/advisor.js").status_code == 200

    home = client.get("/")
    assert 'id="journey"' in home.text
    assert "/static/journey.css" in home.text
    assert client.get("/static/journey.js").status_code == 200
    assert "The leak" in home.text
    assert "Section 112A harvest" in home.text
    assert 'id="luxury-phone"' in home.text
    assert 'id="ria-chat"' in home.text
    assert "SEBI RIA Fiduciary" in home.text


def test_advisor_chat_discovery_to_mandate():
    open_turn = client.post(
        "/api/v1/pipeline/advisor/chat",
        json={"latest": "", "use_llm": False},
    )
    assert open_turn.status_code == 200
    data = open_turn.json()
    assert data["ready"] is False
    assert "Demat" in data["reply"]
    assert "₹25 Lakh" in data["chips"]
    session = data["session_id"]
    profile = data["profile"]

    script = [
        "₹25 Lakh",
        "5 years or more",
        "6 months or more",
        "I hold and rebalance",
        "Balanced compounding",
        "Zerodha Kite",
    ]
    for line in script:
        res = client.post(
            "/api/v1/pipeline/advisor/chat",
            json={
                "session_id": session,
                "latest": line,
                "profile": profile,
                "use_llm": False,
            },
        )
        assert res.status_code == 200, line
        payload = res.json()
        profile = payload["profile"]
        session = payload["session_id"]

    assert payload["ready"] is True
    assert payload["mandate"]["tax_alpha"] == "₹15,625"
    assert payload["mandate"]["broker"] == "Zerodha Kite"
    assert payload["mandate"]["core_pct"] >= 65
    assert payload["scored"]["mandate_key"] in ("SAMANVAY", "TEJAS")


def test_partnership_model_and_term_sheet():
    """Verify Sovereign Cap Table Simulator and 20-Page Term Sheet PDF endpoints."""
    res_part = client.get("/partnership-model")
    assert res_part.status_code == 200
    assert "Sovereign Cap Table" in res_part.text
    assert "Priyankit Raj" in res_part.text

    res_eq = client.get("/equity")
    assert res_eq.status_code == 200

    res_pdf = client.get("/term-sheet")
    assert res_pdf.status_code == 200
    assert res_pdf.headers["content-type"] == "application/pdf"
    assert len(res_pdf.content) > 50_000


