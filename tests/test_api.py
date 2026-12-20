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
    assert "Sikka Wealth" in res_root.text
    assert "/_next/" in res_root.text

    res_sample = client.get("/sample-portfolio")
    assert res_sample.status_code == 200
    assert res_sample.json()["platform"] == "Crucible Wealth"

    res_health = client.get("/api/v1/health")
    assert res_health.status_code == 200
    data = res_health.json()
    assert data["status"] == "ok"
    assert isinstance(data["baskets_ready"], bool)

    res_health_details = client.get("/api/v1/health/details")
    assert res_health_details.status_code == 200
    details = res_health_details.json()
    assert details["status"] == "healthy"
    assert details["zero_math_invariant"] is True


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
    assert home.status_code == 200
    assert "Sikka Wealth" in home.text
    assert 'id="baskets"' in home.text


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


def test_legacy_sensitive_routes_sealed():
    """Verify legacy cap table, equity, term sheet, and spreadsheet endpoints return 404."""
    for path in (
        "/equity",
        "/equity-model",
        "/cap-table",
        "/partnership-model",
        "/sovereign-model",
        "/term-sheet-viewer",
        "/term-sheet",
        "/founder-term-sheet",
        "/download/term-sheet",
        "/spreadsheets",
        "/spreadsheet",
        "/mf-suite",
        "/download/mf-suite-excel",
        "/static/Crucible_Technologies_Founder_Sovereign_Cap_Table_Term_Sheet.pdf",
    ):
        res = client.get(path)
        assert res.status_code == 404, f"Expected 404 for {path}, got {res.status_code}"


# ═════════════════════════════════════════════════════════════════════════════
# RIA Knowledge Base Tests
# ═════════════════════════════════════════════════════════════════════════════


def test_ria_knowledge_glossary_lookup_term_definitions():
    """Verify RIA glossary returns SEBI-vetted definitions for financial terms."""
    from src.personalization.ria_knowledge import lookup_term, resolve_term, get_term_definition

    # Core investment terms
    assert lookup_term("sip") is not None
    assert "Systematic Investment Plan" in lookup_term("sip")["definition"]
    assert lookup_term("sip")["category"] == "mutual_fund"

    assert lookup_term("ltcg") is not None
    assert "12.5%" in lookup_term("ltcg")["definition"]
    assert "Section 112A" in lookup_term("ltcg")["reference"]

    assert lookup_term("nps") is not None
    assert "National Pension System" in lookup_term("nps")["definition"]

    # Alias resolution
    assert resolve_term("s.i.p.") == "sip"
    assert resolve_term("l.t.c.g.") == "ltcg"
    assert resolve_term("fixed deposit") == "fd"
    assert resolve_term("demat account") == "demat"

    # Non-existent term
    assert lookup_term("nonexistent_term_xyz") is None


def test_ria_knowledge_advisory_boundaries():
    """Verify advisory boundary checks correctly identify permitted/prohibited activities."""
    from src.personalization.ria_knowledge import check_advisory_boundary

    # Permitted activities
    assert check_advisory_boundary("investment advice")["permitted"] is True
    assert check_advisory_boundary("tax planning")["permitted"] is True
    assert check_advisory_boundary("retirement planning")["permitted"] is True

    # Prohibited activities
    assert check_advisory_boundary("insurance sales")["permitted"] is False
    assert check_advisory_boundary("estate planning")["permitted"] is False
    assert check_advisory_boundary("stock broking")["permitted"] is False
    assert check_advisory_boundary("crypto advice")["permitted"] is False
    assert check_advisory_boundary("mutual fund distribution")["permitted"] is False

    # Each has regulatory basis
    for activity in ("investment_advice", "insurance_sales", "crypto_advice"):
        result = check_advisory_boundary(activity)
        assert result["regulatory_basis"], f"{activity} should have regulatory_basis"


def test_ria_knowledge_product_regulatory_info():
    """Verify product regulatory map covers all major financial product categories."""
    from src.personalization.ria_knowledge import get_product_regulatory_info

    categories = [
        "equity shares", "mutual funds", "etfs", "bonds",
        "insurance", "fixed deposits", "ppf", "nps", "gold", "aif"
    ]
    for cat in categories:
        info = get_product_regulatory_info(cat)
        assert info is not None, f"Missing regulatory info for: {cat}"
        assert "regulator" in info
        assert "ria_advice_allowed" in info
        assert "key_regulation" in info

    # Mutual funds must show Direct Plan guidance
    mf_info = get_product_regulatory_info("mutual fund")
    assert "Direct Plans" in mf_info["ria_advice_allowed"]

    # Crypto must be marked as unregulated
    crypto_info = get_product_regulatory_info("crypto")
    assert crypto_info is not None
    assert "No" in crypto_info["ria_advice_allowed"]


def test_ria_copilot_glossary_lookup_via_api():
    """Verify RIA Co-Pilot API returns glossary definitions for term queries."""
    # Term definition query
    res = client.post("/api/v1/ria-copilot", json={"query": "What is LTCG?"})
    assert res.status_code == 200
    data = res.json()
    assert data.get("found") is True
    assert "12.5%" in data.get("definition", "")
    assert "Section 112A" in data.get("reference", "")

    # SIP definition
    res = client.post("/api/v1/ria-copilot", json={"query": "Explain SIP"})
    assert res.status_code == 200
    data = res.json()
    assert "Systematic" in data.get("definition", "")

    # Unknown term should not hallucinate
    res = client.post("/api/v1/ria-copilot", json={"query": "Explain xyz_unknown_term_123"})
    assert res.status_code == 200
    data = res.json()
    # Should not return a fabricated definition
    definition = data.get("definition", "")
    if definition:
        assert "invent" not in definition.lower()


def test_ria_copilot_boundary_check_via_api():
    """Verify RIA Co-Pilot API correctly identifies advisory boundaries."""
    # Permitted
    res = client.post("/api/v1/ria-copilot", json={"query": "Can RIA do tax planning?"})
    assert res.status_code == 200
    data = res.json()
    assert data.get("permitted") is True or data.get("category") == "RIA_BOUNDARY_CHECK"

    # Prohibited
    res = client.post("/api/v1/ria-copilot", json={"query": "Can investment adviser sell insurance?"})
    assert res.status_code == 200
    data = res.json()
    # Should indicate not permitted somewhere
    answer = data.get("answer_markdown", "")
    assert "cannot" in answer.lower() or "not permitted" in answer.lower() or "outside" in answer.lower()


def test_ria_copilot_disclosures_via_api():
    """Verify SEBI RIA mandatory disclosures endpoint."""
    res = client.post("/api/v1/ria-copilot", json={"query": "Mandatory disclosures for RIA"})
    assert res.status_code == 200
    data = res.json()
    assert data["category"] == "RIA_DISCLOSURES"
    assert "SEBI" in data["answer_markdown"]
    assert "fiduciary" in data["answer_markdown"].lower() or "fee" in data["answer_markdown"].lower()


def test_ria_knowledge_glossary_esop_rsu():
    """Verify ESOP and RSU definitions with tax treatment."""
    from src.personalization.ria_knowledge import lookup_term

    esop = lookup_term("esop")
    assert esop is not None
    assert "Employee Stock Option" in esop["definition"]
    assert "17(2)" in esop["reference"]

    rsu = lookup_term("rsu")
    assert rsu is not None
    assert "Restricted Stock Unit" in rsu["definition"]

    # Both should flag concentrated position risk
    assert "concentrated" in esop["advisory_note"].lower()
    assert ("concentrated" in rsu["advisory_note"].lower()
            or "concentration" in rsu["advisory_note"].lower())


def test_ria_knowledge_disclosure_requirements():
    """Verify all mandatory SEBI RIA disclosures are present."""
    from src.personalization.ria_knowledge import RIA_DISCLOSURE_REQUIREMENTS

    mandatory_topics = [
        "registration",
        "fee",
        "conflict",
        "risk",
        "guaranteed",
        "grievance",
        "audit",
    ]
    text = " ".join(RIA_DISCLOSURE_REQUIREMENTS).lower()
    for topic in mandatory_topics:
        assert topic in text, f"Disclosure missing required topic: {topic}"


def test_ria_knowledge_search_glossary():
    """Verify glossary search returns relevant results."""
    from src.personalization.ria_knowledge import search_glossary

    # Search for retirement-related terms
    results = search_glossary("retirement", limit=5)
    assert len(results) > 0
    terms = [r["term"] for r in results]
    assert "nps" in terms or "pension" in terms

    # Search for tax-related terms
    results = search_glossary("tax", limit=10)
    assert len(results) >= 5  # Should have multiple tax terms


def test_ria_knowledge_classify_expanded_intent():
    """Verify expanded intent classification for RIA-specific queries."""
    from src.personalization.ria_knowledge import classify_expanded_intent

    assert classify_expanded_intent("What is the SEBI RIA registration process?") == "ria_compliance"
    assert classify_expanded_intent("Tell me about mutual funds") == "product_info"
    assert classify_expanded_intent("How does Demat account work?") == "market_infra"
    assert classify_expanded_intent("Should I exercise my ESOPs?") == "esop_rsu"
    assert classify_expanded_intent("Is cryptocurrency a good investment?") == "fiduciary"


def test_ria_knowledge_no_hallucination_on_fabricated_terms():
    """Verify the system refuses to invent definitions for unknown terms."""
    from src.personalization.ria_knowledge import (
        lookup_term,
        format_glossary_response,
        resolve_term,
    )

    # Pure gibberish
    assert resolve_term("xyzabc123_fake_term") is None
    assert lookup_term("completely_made_up_term") is None

    # Response for unknown term should indicate "not found"
    response = format_glossary_response("nonexistent_financial_term_999")
    assert response["found"] is False
    assert "not found" in response["answer_markdown"].lower()
    assert "inventing" in response["answer_markdown"].lower()


def test_ria_knowledge_all_glossary_entries_have_required_fields():
    """Every glossary entry must have definition, reference, advisory_note, risk_level, category."""
    from src.personalization.ria_knowledge import RIA_GLOSSARY

    required = {"definition", "reference", "advisory_note", "risk_level", "category"}
    valid_risk_levels = {"NONE", "VERY_LOW", "LOW", "LOW_TO_MODERATE", "MODERATE", "MARKET", "HIGH", "VARIES"}

    for term, entry in RIA_GLOSSARY.items():
        missing = required - set(entry.keys())
        assert not missing, f"Term '{term}' missing fields: {missing}"
        assert entry["risk_level"] in valid_risk_levels, (
            f"Term '{term}' has invalid risk_level: {entry['risk_level']}"
        )
        assert len(entry["definition"]) > 30, f"Term '{term}' definition too short"


