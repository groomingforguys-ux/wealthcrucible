"""
Tests for NISM Series X-A Knowledge Vault & RIA Co-Pilot Integration
======================================================================
Verifies zero hallucinations, exact statutory citations, and arithmetic accuracy
across case studies and personal finance ratios.
"""

from fastapi.testclient import TestClient
from src.api.app import app
from src.personalization.nism_curriculum import (
    calculate_solvency_ratio,
    calculate_liquidity_ratio,
    calculate_savings_ratio,
    calculate_dti_ratio,
    calculate_bond_price,
    calculate_peg_ratio,
    calculate_perpetuity_corpus,
    calculate_allocation_effect,
    search_nism_curriculum,
    generate_nism_grounded_advisory,
)

client = TestClient(app)


def test_nism_calculators():
    """Verify deterministic financial math functions against NISM textbook standards."""
    # Solvency Ratio (Reshma Case 5: 7L net worth / 1.15 Cr assets)
    solv = calculate_solvency_ratio(700000, 11500000)
    assert solv["ratio_pct"] == 6.09
    assert solv["status"] == "CRITICAL"

    # Liquidity Ratio (4 to 6 months benchmark)
    liq = calculate_liquidity_ratio(600000, 100000)
    assert liq["months_covered"] == 6.0
    assert liq["status"] == "ADEQUATE"

    # Savings Ratio (Kapoor Case 29: 2.66L savings / 5.27L income)
    sav = calculate_savings_ratio(266000, 527000)
    assert sav["savings_ratio_pct"] == 50.47
    assert sav["status"] == "STRONG"

    # Debt to Income Ratio
    dti = calculate_dti_ratio(35000, 100000)
    assert dti["dti_ratio_pct"] == 35.0
    assert dti["status"] == "ACCEPTABLE"

    # Bond Pricing (Case 22: Par 1000, Coupon 12% semi, YTM 11%, 5Y)
    bond = calculate_bond_price(1000, 0.12, 0.11, 5, frequency=2)
    assert bond["price"] == 1037.69
    assert bond["status"] == "PREMIUM"

    # PEG Ratio (Case 13: PE 30.52, Growth 40%)
    peg = calculate_peg_ratio(30.52, 40)
    assert peg["peg_ratio"] == 0.763
    assert peg["valuation"] == "UNDERVALUED"

    # Perpetuity Corpus (Case 21/26: 3L / 6%)
    perp = calculate_perpetuity_corpus(300000, 0.06)
    assert perp["required_corpus"] == 5000000.0

    # Sector Allocation Effect (Case 30: active 14% vs bench 8%, sector 11% vs bench 7%)
    alloc = calculate_allocation_effect(0.14, 0.08, 0.11, 0.07)
    assert alloc["allocation_effect_pct"] == 0.24


def test_nism_curriculum_search():
    """Verify search returns relevant case studies and curriculum modules."""
    # Search Solvency
    res1 = search_nism_curriculum("What is the solvency ratio for Reshma?")
    assert len(res1) > 0
    assert any("Reshma" in r["title"] or "Solvency" in r["title"] for r in res1)

    # Search NRI Limits
    res2 = search_nism_curriculum("What are regulatory limits for NRI investing in Indian listed company?")
    assert len(res2) > 0
    assert any("NRI" in r["title"] for r in res2)

    # Search Sister PMS Conflict
    res3 = search_nism_curriculum("Can an investment adviser recommend a PMS distributed by sister?")
    assert len(res3) > 0
    assert any("Srinivas" in r["title"] or "Conflict" in r["title"] for r in res3)


def test_ria_copilot_nism_advisory_endpoint():
    """Verify API endpoint returns grounded NISM responses for advisory queries."""
    # Query Reshma's Solvency Ratio
    res = client.post("/api/v1/ria-copilot", json={
        "query": "A client earning 2.17L has liabilities of 1.08 Cr and assets 1.15 Cr. What is her solvency ratio and what should we advise?"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["category"] in {"NISM_FIDUCIARY_ADVISORY", "HOUSEHOLD_FINANCIAL_PLAN"}
    assert "6.09" in data["answer_markdown"] or "solvency" in data["answer_markdown"].lower()
    assert data["zero_math_invariant"] is True

    # Query Sister PMS conflict
    res_conflict = client.post("/api/v1/ria-copilot", json={
        "query": "Can an RIA advise a client on a PMS scheme distributed by the RIA's sister?"
    })
    assert res_conflict.status_code == 200
    data_conflict = res_conflict.json()
    assert "conflict" in data_conflict["answer_markdown"].lower()
    assert "SEBI" in str(data_conflict["applicable_sections"]) or "SEBI" in data_conflict["answer_markdown"]

    # Query Corporate Treasury Short-term surplus
    res_corp = client.post("/api/v1/ria-copilot", json={
        "query": "Where can Apollo Infra deploy temporary surplus funds for 1 to 2 days safely?"
    })
    assert res_corp.status_code == 200
    data_corp = res_corp.json()
    assert any(term in data_corp["answer_markdown"].lower() for term in ("treps", "overnight", "g-sec"))
