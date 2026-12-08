"""Unit and integration tests for Phase 1-5 production adapters ported & built."""

from __future__ import annotations

from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient

from src.api.app import app
from src.api.auth import sign_client_jwt
from src.brokers.instrument_registry import (
    InstrumentResolutionError,
    normalize_symbol_for_broker,
)
from src.brokers.oauth_gateway import (
    build_authorize_url,
    sign_oauth_state,
    verify_oauth_state,
)
from src.config import get_settings
from src.crucible.crypto_vault import decrypt_secret, encrypt_secret
from src.crucible.gst_invoice import (
    build_gst_invoice_payload,
    render_gst_invoice_html,
    validate_gstin,
)
from src.db.models import BillingInvoice, PaymentOrder
from src.db.session import init_db, session_scope


def test_crypto_vault_aes_gcm_roundtrip() -> None:
    enc, iv, tag = encrypt_secret("dhan-live-token-xyz")
    assert enc != "dhan-live-token-xyz"
    assert decrypt_secret(enc, iv, tag) == "dhan-live-token-xyz"


def test_gst_invoice_intra_and_inter_state() -> None:
    assert validate_gstin("07AALCC9812K1Z8") is True
    assert validate_gstin("INVALID123") is False

    intra = build_gst_invoice_payload(
        invoice_number="SW-FY26-0001",
        client_id="SAPT_TEST01",
        customer_name="Aarav Mehta",
        customer_state="Delhi",
        customer_gstin=None,
        plan_type="CORE",
        billing_cycle="QUARTERLY",
        base_inr=10000.0,
        gst_inr=1800.0,
        total_inr=11800.0,
        payment_order_id="ORD_1",
        gateway_payment_id="PAY_1",
        issued_at=datetime(2026, 12, 8),
    )
    assert intra["is_inter_state"] is False
    assert intra["totals"]["cgst_inr"] == 900.0
    assert intra["totals"]["sgst_inr"] == 900.0
    assert intra["totals"]["igst_inr"] == 0.0
    html_out = render_gst_invoice_html(intra)
    assert "SW-FY26-0001" in html_out
    assert "CGST (9%)" in html_out

    inter = build_gst_invoice_payload(
        invoice_number="SW-FY26-0002",
        client_id="SAPT_TEST02",
        customer_name="Priya Nair",
        customer_state="Maharashtra",
        customer_gstin="27AAACP1234A1Z5",
        plan_type="PERSONALIZED",
        billing_cycle="ANNUAL",
        base_inr=20000.0,
        gst_inr=3600.0,
        total_inr=23600.0,
        payment_order_id="ORD_2",
        gateway_payment_id="PAY_2",
        issued_at=datetime(2026, 12, 8),
    )
    assert inter["is_inter_state"] is True
    assert inter["totals"]["igst_inr"] == 3600.0
    assert inter["totals"]["cgst_inr"] == 0.0


def test_broker_instrument_registry_and_oauth_state() -> None:
    assert normalize_symbol_for_broker("TCS", "DHAN", strict=True) == "11536"
    assert normalize_symbol_for_broker("HDFCBANK", "UPSTOX", strict=True) == "NSE_EQ|INE040A01034"
    with pytest.raises(InstrumentResolutionError):
        normalize_symbol_for_broker("UNKNOWNTICKER99", "DHAN", strict=True)

    state = sign_oauth_state("SAPT_CLIENT1", "ZERODHA")
    decoded = verify_oauth_state(state)
    assert decoded["sub"] == "SAPT_CLIENT1"
    assert decoded["broker"] == "ZERODHA"

    auth_info = build_authorize_url(
        broker="ZERODHA",
        client_id="SAPT_CLIENT1",
        redirect_uri="https://sikkawealth.com/api/v1/pipeline/broker/oauth/callback",
    )
    assert "kite.zerodha.com/connect/login" in auth_info["authorize_url"]


def test_billing_invoice_endpoint_returns_html() -> None:
    init_db()
    client_id = "SAPT_INV_TEST"
    token = sign_client_jwt(client_id=client_id, phone_masked="+91******00")
    with session_scope() as session:
        session.add(
            PaymentOrder(
                order_id="ORD_INV_01",
                gateway_provider="direct_bank",
                gateway_order_id="GW_INV_01",
                gateway_payment_id="PAY_INV_01",
                client_id=client_id,
                plan_type="CORE",
                billing_cycle="QUARTERLY",
                capital_band_inr=1_500_000.0,
                base_amount_inr=10000.0,
                gst_amount_inr=1800.0,
                total_amount_inr=11800.0,
                status="PAID",
                idempotency_key="idem_inv_01",
            )
        )
        session.add(
            BillingInvoice(
                invoice_number="SW-FY26-TEST01",
                client_id=client_id,
                payment_order_id="ORD_INV_01",
                sac_code="997159",
                base_inr=10000.0,
                cgst_inr=900.0,
                sgst_inr=900.0,
                igst_inr=0.0,
                total_inr=11800.0,
                sebi_cap_ytd_inr=10000.0,
            )
        )

    client = TestClient(app)
    res = client.get(
        "/api/v1/billing/invoice/SW-FY26-TEST01",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    assert "SW-FY26-TEST01" in res.text
    assert "TAX INVOICE" in res.text

    res_json = client.get(
        "/api/v1/billing/invoice/ORD_INV_01?format=json&state=Maharashtra",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_json.status_code == 200
    assert res_json.json()["invoice"]["is_inter_state"] is True
    assert res_json.json()["invoice"]["totals"]["igst_inr"] == 1800.0
