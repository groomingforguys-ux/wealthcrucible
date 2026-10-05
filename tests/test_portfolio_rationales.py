"""
Test portfolio due diligence rationales and API endpoints.
"""

import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from src.api.app import app

client = TestClient(app)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
PUBLISHED_JSON = PROJECT_ROOT / "data" / "sample_portfolio_published.json"
DOCS_MD = PROJECT_ROOT / "docs" / "PORTFOLIO_RATIONALES_SEPT_OCT_2026.md"

EXPECTED_13_INSTRUMENTS = [
    ("Parag Parikh Flexi Cap Fund", 122639),
    ("ICICI Prudential Dividend Yield Fund", 129312),
    ("SBI Focused Fund", 119727),
    ("Abakkus Flexi Cap Fund", 154043),
    ("Bajaj Finserv Flexi Cap Fund", 151895),
    ("Bandhan Small Cap Fund", 147946),
    ("HDFC Small Cap Fund", 130503),
    ("DSP Small Cap Fund", 119212),
    ("Edelweiss Nifty500 Multicap MomQual 50 Index", 152985),
    ("ICICI Prudential Nifty Private Bank Index Fund", 153679),
    ("Edelweiss Nifty REITs & Realty Index Fund", 154548),
    ("SBI Gold Fund", 119788),
    ("Raajmarg InvIT", None),
]


def test_markdown_documentation_exists_and_covers_all_13():
    assert DOCS_MD.exists(), "docs/PORTFOLIO_RATIONALES_SEPT_OCT_2026.md must exist"
    content = DOCS_MD.read_text(encoding="utf-8")
    assert "Parag Parikh Flexi Cap Fund" in content
    assert "Abakkus Flexi Cap Fund" in content
    assert "Raajmarg Infra Investment Trust" in content
    assert "MEETS" in content
    assert "TRENDs" in content
    assert "GARP" in content
    assert "Rajeev Thakkar" in content
    assert "Chirag Setalvad" in content
    assert "Vinit Sambre" in content
    assert "R. Srinivasan" in content
    assert "**A01**" in content or "Appendix A01" in content
    assert "**A13**" in content or "Appendix A13" in content



def test_published_portfolio_json_contains_enriched_rationales():
    with open(PUBLISHED_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    shield = data["baskets"]["SHIELD"]
    shield_names = {h["name"]: h for h in shield["holdings"]}

    # Verify key direct funds have full thesis, people, and framework
    ppfas = shield_names["Parag Parikh Flexi Cap Fund"]
    assert "thesis" in ppfas
    assert "Rajeev Thakkar" in ppfas["people"]
    assert len(ppfas["framework"]) >= 3
    assert ppfas["evidence_snapshot"]["pe"] == 16.36
    assert ppfas["reference_id"] == "A01"

    abakkus = shield_names["Abakkus Flexi Cap Fund"]
    assert "MEETS" in abakkus["thesis"] or "MEETS" in str(abakkus["framework"])
    assert "Sanjay Doshi" in abakkus["people"]

    hdfc = shield_names["HDFC Small Cap Fund"]
    assert "Chirag Setalvad" in hdfc["people"]
    assert hdfc["evidence_snapshot"]["turnover_pct"] == 8

    dsp = shield_names["DSP Small Cap Fund"]
    assert "Vinit Sambre" in dsp["people"]

    # Verify Raajmarg InvIT due diligence exists in SHIELD liquid reserve and in MUTUAL_FUND_BASKET
    cash = next(h for h in shield["holdings"] if "Cash" in h["name"])
    assert "invit_due_diligence" in cash
    assert cash["invit_due_diligence"]["snapshot"]["q1_fy27_revenue_cr"] == 232.4

    mf_basket = data["baskets"]["MUTUAL_FUND_BASKET"]
    mf_names = {h["name"]: h for h in mf_basket["holdings"]}
    assert "Raajmarg InvIT" in mf_names
    raaj = mf_names["Raajmarg InvIT"]
    assert raaj["listed"] is True
    assert "232.4" in raaj["rationale"] or raaj["evidence_snapshot"]["q1_fy27_revenue_cr"] == 232.4


def test_api_portfolio_rationales_endpoint():
    res = client.get("/api/v1/portfolio/rationales")
    assert res.status_code == 200
    data = res.json()
    assert data["as_of"] == "2026-10-05"
    assert data["total_instruments"] >= 13
    assert "SEBI (Research Analyst) Regulations" in data["regulatory_framework"]

    # Test single instrument lookup by code
    res_pp = client.get("/api/v1/portfolio/rationales/122639")
    assert res_pp.status_code == 200
    pp = res_pp.json()
    assert "Parag Parikh" in pp["name"]
    assert "Rajeev Thakkar" in pp["people"]

    # Test single instrument lookup by name
    res_raaj = client.get("/api/v1/portfolio/rationales/Raajmarg")
    assert res_raaj.status_code == 200
    raaj = res_raaj.json()
    assert "Raajmarg" in raaj["name"]
    assert raaj["evidence_snapshot"]["q1_fy27_revenue_cr"] == 232.4
