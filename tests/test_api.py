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
    assert "Crucible Wealth" in res_root.text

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
