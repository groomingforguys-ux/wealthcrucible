"""End-to-end verification tests for Sikka Wealth IP gate, pricing, payment, and CAS parser."""

from __future__ import annotations

import hashlib
import hmac
import json
import tempfile
from unittest.mock import patch

import fitz
from fastapi.testclient import TestClient

from src.api.app import app
from src.config import get_settings
from src.crucible.account_aggregator import process_cas_upload

client = TestClient(app)


def test_capital_specific_quote_hides_tier_table():
    r1 = client.get("/api/v1/billing/quote?capital_inr=750000&plan_type=PERSONALIZED")
    assert r1.status_code == 200, r1.text
    d1 = r1.json()
    assert d1["capital_inr"] == 750000.0
    assert "quarterly" in d1 and "annual" in d1
    assert d1["quarterly"]["total_payable_inr"] > d1["quarterly"]["base_amount_inr"]
    raw = json.dumps(d1)
    assert "max_capital_inr" not in raw
    assert "brackets" not in raw

    r2 = client.get("/api/v1/billing/quote?capital_inr=6000000&plan_type=CORE")
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["annual"]["total_payable_inr"] > d1["annual"]["total_payable_inr"]


def test_public_baskets_redacts_tickers_and_returns_real_backtests():
    resp = client.get("/api/v1/crucible/public-baskets?capital_inr=1500000")
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert len(data["baskets"]) == 3
    raw = json.dumps(data)
    for forbidden in ("Parag Parikh", "AMFI_122639", "SHRIRAMFIN", "TCS", "GOLDBEES"):
        assert forbidden not in raw
    core = next(b for b in data["baskets"] if b["basket"] == "CORE")
    assert core["ip_redacted"] is True
    assert len(core["sector_allocation"]) >= 2
    assert "3Y" in core["backtest_windows"] or "1Y" in core["backtest_windows"]


def test_personalized_preview_paywall_and_unlock_flow():
    # 1. Preview endpoint returns sectors + backtest + quote, ZERO tickers
    preview_resp = client.post(
        "/api/v1/crucible/custom-portfolio/preview",
        json={
            "age": "35_50",
            "income": "₹25L – ₹50L",
            "buffer": "YES_6M",
            "horizon": "7Y_PLUS",
            "reflex": "BALANCED",
            "objective": "GROWTH",
            "knowledge": "INTERMEDIATE",
            "dependents": "SOME",
            "capital": 2_000_000.0,
            "broker": "ZERODHA",
            "excluded_sectors": [],
            "excluded_tickers": [],
            "client_consent": True,
            "goal": "TAX_AWARE",
            "horizon_years": 7.0,
            "run_backtest": True,
        },
    )
    assert preview_resp.status_code == 200, preview_resp.text
    p_data = preview_resp.json()
    bp_id = p_data["blueprint_id"]
    assert p_data["ip_redacted"] is True
    assert "target_weights" not in p_data
    assert "proposed_trades" not in p_data
    assert len(p_data["sector_breakdown"]) >= 2
    assert p_data["backtest"]["status"] == "OK"
    assert "pricing" in p_data

    # 2. Unauthenticated unlock attempt -> 401
    unauth = client.get(f"/api/v1/crucible/blueprint/{bp_id}")
    assert unauth.status_code == 401

    # 3. Phone OTP auth -> returns JWT
    otp_req = client.post("/api/v1/pipeline/auth/request-otp", json={"phone": "9876543210"})
    assert otp_req.status_code == 200, otp_req.text
    dev_otp = otp_req.json()["dev_hint_otp"]

    otp_ver = client.post(
        "/api/v1/pipeline/auth/verify-otp",
        json={"phone": "9876543210", "otp": dev_otp},
    )
    assert otp_ver.status_code == 200, otp_ver.text
    token = otp_ver.json()["session_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 4. Authenticated but unpaid -> 402 Payment Required
    unpaid = client.get(f"/api/v1/crucible/blueprint/{bp_id}", headers=headers)
    assert unpaid.status_code == 402

    # 5. Unconfigured payment gateway fails honestly with 503 (never fakes payment)
    order_fail = client.post(
        "/api/v1/billing/orders",
        headers=headers,
        json={
            "plan_type": "PERSONALIZED",
            "billing_cycle": "ANNUAL",
            "capital_inr": 2_000_000.0,
            "blueprint_id": bp_id,
        },
    )
    assert order_fail.status_code == 503

    # 6. Configured payment gateway creates order, verifies HMAC, unlocks blueprint
    settings = get_settings()
    orig_provider = settings.payment_gateway_provider
    orig_gw_url = settings.direct_bank_gateway_url
    orig_m_id = settings.direct_bank_merchant_id
    orig_api_key = settings.direct_bank_api_key
    try:
        settings.payment_gateway_provider = "direct_bank"
        settings.direct_bank_gateway_url = "https://bank-pg.example.test"
        settings.direct_bank_merchant_id = "MERCH_001"
        settings.direct_bank_api_key = "test_secret_key_123"

        class _FakeResp:
            status_code = 200

            def raise_for_status(self):
                return None

            def json(self):
                return {"gateway_order_id": "BANK_ORD_999", "payment_url": "https://bank-pg.example.test/pay/999"}

        with patch("src.crucible.payment_gateway.httpx.post", return_value=_FakeResp()):
            order_ok = client.post(
                "/api/v1/billing/orders",
                headers=headers,
                json={
                    "plan_type": "PERSONALIZED",
                    "billing_cycle": "ANNUAL",
                    "capital_inr": 2_000_000.0,
                    "blueprint_id": bp_id,
                },
            )
        assert order_ok.status_code == 200, order_ok.text
        gw_order_id = order_ok.json()["gateway_order_id"]
        assert gw_order_id == "BANK_ORD_999"

        gw_payment_id = "BANK_PAY_777"
        sig = hmac.new(
            b"test_secret_key_123",
            f"{gw_order_id}|{gw_payment_id}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        ver_resp = client.post(
            "/api/v1/billing/verify",
            headers=headers,
            json={
                "gateway_order_id": gw_order_id,
                "gateway_payment_id": gw_payment_id,
                "gateway_signature": sig,
            },
        )
        assert ver_resp.status_code == 200, ver_resp.text
        assert ver_resp.json()["status"] == "PAID"
        assert ver_resp.json()["invoice_number"].startswith("SW-FY")

        # 7. Blueprint is now unlocked and reveals exact holdings
        unlocked = client.get(f"/api/v1/crucible/blueprint/{bp_id}", headers=headers)
        assert unlocked.status_code == 200, unlocked.text
        u_data = unlocked.json()
        assert u_data["is_unlocked"] is True
        assert len(u_data["target_weights"]) > 0
        assert len(u_data["proposal"]["proposed_trades"]) > 0

        # 8. Curated basket unlock also succeeds under active subscription
        basket_un = client.get("/api/v1/crucible/baskets/CORE/unlocked?capital_inr=2000000", headers=headers)
        assert basket_un.status_code == 200, basket_un.text
        assert len(basket_un.json()["holdings"]) > 0
    finally:
        settings.payment_gateway_provider = orig_provider
        settings.direct_bank_gateway_url = orig_gw_url
        settings.direct_bank_merchant_id = orig_m_id
        settings.direct_bank_api_key = orig_api_key


def test_real_cas_pdf_parser_extracts_isins(tmp_path):
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (50, 72),
        "CDSL Consolidated Account Statement\n"
        "INE009A01021 Infosys Ltd 40 1520.50 60820.00\n"
        "INE467B01029 Tata Consultancy Services 15 3850.00 57750.00\n",
    )
    pdf_file = tmp_path / "cas_sample.pdf"
    doc.save(str(pdf_file))
    doc.close()
    res = process_cas_upload("TEST_CAS_CLIENT", str(pdf_file))

    assert res["total_active_isins"] == 2
    isins = {h["isin"]: h for h in res["detected_holdings"]}
    assert isins["INE009A01021"]["qty"] == 40
    assert isins["INE009A01021"]["buy_price"] == 1520.5
    assert isins["INE467B01029"]["qty"] == 15
