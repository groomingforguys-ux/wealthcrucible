"""Production Hardening, CAS PDF Upload, and Live Rail Integration Tests."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from datetime import UTC, datetime

import httpx
import pymupdf
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from src.api.app import app
from src.db.session import get_db
from src.three_baskets.db_models import (
    ClientPortfolioORM,
    ClientTaxLotORM,
    ExecutionOrderORM,
    ExecutionWebhookEventORM,
    RebalanceProposalORM,
    ThreeBasketsBase,
)
from src.three_baskets.execution.base import ApprovalGateError
from src.three_baskets.execution.demat_adapter import DematBrokerAdapter
from src.three_baskets.execution.mf_adapter import MfRailAdapter
from src.three_baskets.execution.providers.bse_star_mf import BseStarMfV2Client
from src.three_baskets.execution.providers.dhan_provider import DhanProviderClient
from src.three_baskets.execution.providers.mfapis_provider import MfApisClient
from src.three_baskets.execution.providers.zerodha_provider import ZerodhaProviderClient
from src.three_baskets.models import ProposedLeg, RebalanceProposalModel
from src.three_baskets.seed import seed_three_baskets_catalog


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    ThreeBasketsBase.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSession()
    seed_three_baskets_catalog(session, seed_prices=True)
    try:
        yield session
    finally:
        session.close()


_RSA_PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_RSA_PUBLIC_NUMBERS = _RSA_PRIVATE_KEY.public_key().public_numbers()


def _b64u_int(val: int) -> str:
    raw = val.to_bytes((val.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _mock_jwks(_region: str, _pool_id: str) -> list[dict]:
    return [
        {
            "kid": "test-cognito-kid-1",
            "kty": "RSA",
            "alg": "RS256",
            "use": "sig",
            "n": _b64u_int(_RSA_PUBLIC_NUMBERS.n),
            "e": _b64u_int(_RSA_PUBLIC_NUMBERS.e),
        }
    ]


def _make_cognito_rs256_jwt(
    sub: str,
    *,
    region: str = "ap-south-1",
    pool_id: str = "ap-south-1_TestPool",
    client_id: str = "test-cognito-client",
    groups: list[str] | None = None,
) -> str:
    header = (
        base64.urlsafe_b64encode(json.dumps({"alg": "RS256", "kid": "test-cognito-kid-1", "typ": "JWT"}).encode())
        .rstrip(b"=")
        .decode()
    )
    claims: dict = {
        "sub": sub,
        "iss": f"https://cognito-idp.{region}.amazonaws.com/{pool_id}",
        "token_use": "id",
        "aud": client_id,
        "exp": int(time.time()) + 3600,
    }
    if groups:
        claims["cognito:groups"] = groups
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = _RSA_PRIVATE_KEY.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=").decode()
    return f"{header}.{payload}.{sig_b64}"


def _build_encrypted_cas_pdf(password: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    text = (
        "Consolidated Account Statement\n"
        "Folio No: 99887766\n"
        "Parag Parikh Flexi Cap Fund - Regular Growth INF879O01019 1000.00 80.00 80000.00 62.00\n"
        "Nippon India Small Cap Fund - Direct Growth INF204K01K15 500.00 180.00 90000.00 140.00\n"
    )
    page.insert_text((50, 72), text)
    return doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw=password,
        owner_pw=password,
    )


def test_client_jwt_auth_and_anonymous_preview(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AWS_REGION", "ap-south-1")
    monkeypatch.setenv("COGNITO_USER_POOL_ID", "ap-south-1_TestPool")
    monkeypatch.setenv("COGNITO_CLIENT_ID", "test-cognito-client")
    monkeypatch.setattr("src.api.client_auth.fetch_cognito_jwks", _mock_jwks)

    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        # Anonymous preview works on /xray and /solve-target
        r_xray = client.post("/api/v1/personalization/xray", json={"lots": []})
        assert r_xray.status_code == 200
        r_solve = client.post(
            "/api/v1/personalization/solve-target",
            json={
                "basket_slug": "multi-asset-balanced",
                "regulatory_mode": "ADVISORY",
                "risk_score": 60,
                "risk_tier": "BALANCED",
                "constraints": {"capital_inr": 200000},
            },
        )
        assert r_solve.status_code == 200

        # Persistence endpoints require Bearer JWT
        risk_payload = {
            "external_user_id": "user-a",
            "full_name": "User A",
            "pan": "ABCDE1234F",
            "regulatory_mode": "ADVISORY",
            "answers": {"horizon_years": 7, "max_drawdown_tolerance_pct": 20},
        }
        assert client.post("/api/v1/personalization/risk-profile", json=risk_payload).status_code == 401
        assert client.get("/api/v1/personalization/me/portfolios").status_code == 401

        # User B cannot write User A's risk profile -> 403
        jwt_b = _make_cognito_rs256_jwt("user-b")
        r_cross = client.post(
            "/api/v1/personalization/risk-profile",
            json=risk_payload,
            headers={"Authorization": f"Bearer {jwt_b}"},
        )
        assert r_cross.status_code == 403

        # User A succeeds -> 200
        jwt_a = _make_cognito_rs256_jwt("user-a")
        r_ok = client.post(
            "/api/v1/personalization/risk-profile",
            json=risk_payload,
            headers={"Authorization": f"Bearer {jwt_a}"},
        )
        assert r_ok.status_code == 200

        # Cognito ops_admin group succeeds on /ops/queue -> 200
        jwt_ops = _make_cognito_rs256_jwt("ops-user-1", groups=["ops_admin"])
        assert (
            client.get(
                "/api/v1/personalization/ops/queue",
                headers={"Authorization": f"Bearer {jwt_ops}"},
            ).status_code
            == 200
        )
        # Non-ops Cognito user -> 403 on /ops/queue
        assert (
            client.get(
                "/api/v1/personalization/ops/queue",
                headers={"Authorization": f"Bearer {jwt_a}"},
            ).status_code
            == 403
        )
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_me_summary_and_rail_accounts(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AWS_REGION", "ap-south-1")
    monkeypatch.setenv("COGNITO_USER_POOL_ID", "ap-south-1_TestPool")
    monkeypatch.setenv("COGNITO_CLIENT_ID", "test-cognito-client")
    monkeypatch.setattr("src.api.client_auth.fetch_cognito_jwks", _mock_jwks)

    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        # Unauthenticated -> 401
        assert client.get("/api/v1/personalization/me/summary").status_code == 401
        assert client.get("/api/v1/personalization/me/rail-accounts").status_code == 401

        jwt_new = _make_cognito_rs256_jwt("new-mobile-user")
        # Brand new user -> empty clean state
        r_empty = client.get(
            "/api/v1/personalization/me/summary",
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_empty.status_code == 200
        assert r_empty.json()["has_profile"] is False
        assert r_empty.json()["holdings"] == []

        # Create profile via /risk-profile
        r_rp = client.post(
            "/api/v1/personalization/risk-profile",
            json={
                "external_user_id": "new-mobile-user",
                "full_name": "Mobile Investor",
                "pan": "ABCDE1234F",
                "regulatory_mode": "ADVISORY",
                "answers": {"horizon_years": 10, "max_drawdown_tolerance_pct": 25},
            },
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_rp.status_code == 200

        # Link Dhan rail account with secret token -> read back masked
        r_rail = client.post(
            "/api/v1/personalization/me/rail-accounts",
            json={
                "rail_type": "DHAN",
                "external_account_ref": "1100998877",
                "kyc_status": "VERIFIED",
                "access_token": "super-secret-dhan-oauth",
            },
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_rail.status_code == 200
        acct = r_rail.json()["rail_account"]
        assert acct["has_token"] is True
        assert "super-secret-dhan-oauth" not in json.dumps(acct)

        # Summary now populated
        r_sum = client.get(
            "/api/v1/personalization/me/summary",
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_sum.status_code == 200
        assert r_sum.json()["has_profile"] is True
        assert len(r_sum.json()["rail_accounts"]) == 1
        assert "super-secret-dhan-oauth" not in r_sum.text
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_cas_pdf_upload_encrypted_wrong_password_and_non_pdf(db_session: Session) -> None:
    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        pdf_bytes = _build_encrypted_cas_pdf("ABCDE1234F")

        # 1. Valid encrypted CAS PDF
        r_ok = client.post(
            "/api/v1/personalization/xray/upload-cas",
            files={"file": ("cas.pdf", pdf_bytes, "application/pdf")},
            data={"password": "ABCDE1234F"},
        )
        assert r_ok.status_code == 200
        data = r_ok.json()
        assert data["lot_count"] == 2
        assert data["xray"]["regular_mf_value_inr"] == 80000.0

        # 2. Wrong password -> 400
        r_bad_pw = client.post(
            "/api/v1/personalization/xray/upload-cas",
            files={"file": ("cas.pdf", pdf_bytes, "application/pdf")},
            data={"password": "WRONG"},
        )
        assert r_bad_pw.status_code == 400

        # 3. Non-PDF -> 400
        r_non_pdf = client.post(
            "/api/v1/personalization/xray/upload-cas",
            files={"file": ("not.pdf", b"hello world", "application/pdf")},
            data={"password": ""},
        )
        assert r_non_pdf.status_code == 400
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_me_summary_and_rail_accounts(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AWS_REGION", "ap-south-1")
    monkeypatch.setenv("COGNITO_USER_POOL_ID", "ap-south-1_TestPool")
    monkeypatch.setenv("COGNITO_CLIENT_ID", "test-cognito-client")
    monkeypatch.setattr("src.api.client_auth.fetch_cognito_jwks", _mock_jwks)

    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        # Unauthenticated -> 401
        assert client.get("/api/v1/personalization/me/summary").status_code == 401
        assert client.get("/api/v1/personalization/me/rail-accounts").status_code == 401

        jwt_new = _make_cognito_rs256_jwt("new-mobile-user")
        # Brand new user -> empty clean state
        r_empty = client.get(
            "/api/v1/personalization/me/summary",
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_empty.status_code == 200
        assert r_empty.json()["has_profile"] is False
        assert r_empty.json()["holdings"] == []

        # Create profile via /risk-profile
        r_rp = client.post(
            "/api/v1/personalization/risk-profile",
            json={
                "external_user_id": "new-mobile-user",
                "full_name": "Mobile Investor",
                "pan": "ABCDE1234F",
                "regulatory_mode": "ADVISORY",
                "answers": {"horizon_years": 10, "max_drawdown_tolerance_pct": 25},
            },
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_rp.status_code == 200

        # Link Dhan rail account with secret token -> read back masked
        r_rail = client.post(
            "/api/v1/personalization/me/rail-accounts",
            json={
                "rail_type": "DHAN",
                "external_account_ref": "1100998877",
                "kyc_status": "VERIFIED",
                "access_token": "super-secret-dhan-oauth",
            },
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_rail.status_code == 200
        acct = r_rail.json()["rail_account"]
        assert acct["has_token"] is True
        assert "super-secret-dhan-oauth" not in json.dumps(acct)

        # Summary now populated
        r_sum = client.get(
            "/api/v1/personalization/me/summary",
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_sum.status_code == 200
        assert r_sum.json()["has_profile"] is True
        assert len(r_sum.json()["rail_accounts"]) == 1
        assert "super-secret-dhan-oauth" not in r_sum.text
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_mf_rail_adapter_bse_mfapis_and_signed_webhook(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []

    def bse_handler(request: httpx.Request) -> httpx.Response:
        calls.append(f"BSE:{request.url.path}")
        if request.url.path.endswith("/login"):
            return httpx.Response(200, json={"access_token": "bse-tok-123", "expires_in": 3600})
        if request.url.path.endswith("/order_new"):
            return httpx.Response(200, json={"order_id": "BSE-ORD-1001"})
        return httpx.Response(200, json={"status": "SUBMITTED"})

    bse_http = httpx.Client(transport=httpx.MockTransport(bse_handler))
    bse_client = BseStarMfV2Client(mode="UAT", member_id="M1", user_id="U1", password="P1", http_client=bse_http)

    leg = ProposedLeg(
        instrument_id="inst-mf-ppfcf-reg",
        symbol="PPFCF-REG",
        name="Parag Parikh Flexi Cap",
        side="BUY",
        execution_rail="RTA_MF",
        quantity_or_amount=10000.0,
        estimated_value_inr=10000.0,
        sequence_order=0,
    )
    prop = RebalanceProposalModel(
        id="prop-mf-1",
        portfolio_id="port-mf-1",
        basket_version_id="v1",
        current_weights={},
        target_weights={"inst-mf-ppfcf-reg": 1.0},
        proposed_legs=[leg],
        status="APPROVED",
        approved_at=datetime.now(UTC).replace(tzinfo=None),
        approval_meta={"ok": True},
    )

    adapter = MfRailAdapter(provider="BSE_STAR_MF_V2", dry_run=False, execution_mode="UAT", bse_client=bse_client)
    # SEBI guard: DISTRIBUTOR cannot execute DIRECT
    with pytest.raises(ApprovalGateError, match="SEBI isolation"):
        adapter.place_batch(
            prop,
            {
                "regulatory_mode": "DISTRIBUTOR",
                "ucc": "UCC123",
                "kyc_status": "VERIFIED",
                "instrument_plans": {"inst-mf-ppfcf-reg": "DIRECT"},
            },
        )

    orders = adapter.place_batch(
        prop,
        {
            "regulatory_mode": "DISTRIBUTOR",
            "ucc": "UCC123",
            "kyc_status": "VERIFIED",
            "instrument_plans": {"inst-mf-ppfcf-reg": "REGULAR"},
        },
    )
    assert orders[0].external_order_id == "BSE-ORD-1001"
    assert calls.count("BSE:/api/login") == 1

    # MfAPIs provider test
    def mfapis_handler(request: httpx.Request) -> httpx.Response:
        calls.append(f"MFAPIS:{request.url.path}")
        return httpx.Response(200, json={"order_id": "MFAPIS-9001"})

    mfapis_client = MfApisClient(api_key="k1", http_client=httpx.Client(transport=httpx.MockTransport(mfapis_handler)))
    adapter2 = MfRailAdapter(provider="MFAPIS", dry_run=False, execution_mode="UAT", mfapis_client=mfapis_client)
    orders2 = adapter2.place_batch(prop, {"regulatory_mode": "DISTRIBUTOR", "ucc": "UCC123", "kyc_status": "VERIFIED"})
    assert orders2[0].external_order_id == "MFAPIS-9001"

    # Signed Webhook test + idempotent dedup + lot creation
    db_session.add(
        ClientPortfolioORM(
            id="port-mf-1",
            client_id="cli-1",
            basket_id="basket-mf-wealth-core",
            regulatory_mode="DISTRIBUTOR",
            basket_regulatory_mode="MFD_REGULAR",
        )
    )
    db_session.add(
        RebalanceProposalORM(
            id="prop-mf-1",
            portfolio_id="port-mf-1",
            basket_version_id="basket-mf-wealth-core-v1",
            current_weights={},
            target_weights={},
            proposed_legs=[],
            status="APPROVED",
        )
    )
    db_session.add(
        ExecutionOrderORM(
            id="ord-mf-1",
            proposal_id="prop-mf-1",
            idempotency_key="prop-mf-1:0:inst-mf-ppfcf-reg:BUY",
            instrument_id="inst-mf-ppfcf-reg",
            side="BUY",
            quantity_or_amount=10000.0,
            execution_rail="RTA_MF",
            sequence_order=0,
            status="SUBMITTED",
            external_order_id="BSE-ORD-1001",
        )
    )
    db_session.commit()

    monkeypatch.setenv("SIKKA_WEBHOOK_SECRET", "wh-secret-xyz")

    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        wh_body = json.dumps(
            {
                "event_id": "evt-1001",
                "provider": "BSE_STAR_MF_V2",
                "event_type": "UNITS_ALLOTTED",
                "external_order_id": "BSE-ORD-1001",
                "allotted_units": 125.5,
                "allotted_nav": 79.68,
                "folio_number": "FOL-99",
            }
        ).encode("utf-8")
        sig = hmac.new(b"wh-secret-xyz", wh_body, hashlib.sha256).hexdigest()

        # Invalid sig -> 401
        assert (
            client.post("/api/v1/webhooks/mf-rail", content=wh_body, headers={"X-Sikka-Webhook-Signature": "bad"}).status_code
            == 401
        )
        # Valid sig -> processed & creates lot
        r_wh = client.post("/api/v1/webhooks/mf-rail", content=wh_body, headers={"X-Sikka-Webhook-Signature": sig})
        assert r_wh.status_code == 200
        assert r_wh.json()["status"] == "processed"
        assert db_session.query(ClientTaxLotORM).filter(ClientTaxLotORM.portfolio_id == "port-mf-1").count() == 1

        # Duplicate event_id -> duplicate_ignored
        r_dup = client.post("/api/v1/webhooks/mf-rail", content=wh_body, headers={"X-Sikka-Webhook-Signature": sig})
        assert r_dup.status_code == 200
        assert r_dup.json()["status"] == "duplicate_ignored"
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_me_summary_and_rail_accounts(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AWS_REGION", "ap-south-1")
    monkeypatch.setenv("COGNITO_USER_POOL_ID", "ap-south-1_TestPool")
    monkeypatch.setenv("COGNITO_CLIENT_ID", "test-cognito-client")
    monkeypatch.setattr("src.api.client_auth.fetch_cognito_jwks", _mock_jwks)

    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        # Unauthenticated -> 401
        assert client.get("/api/v1/personalization/me/summary").status_code == 401
        assert client.get("/api/v1/personalization/me/rail-accounts").status_code == 401

        jwt_new = _make_cognito_rs256_jwt("new-mobile-user")
        # Brand new user -> empty clean state
        r_empty = client.get(
            "/api/v1/personalization/me/summary",
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_empty.status_code == 200
        assert r_empty.json()["has_profile"] is False
        assert r_empty.json()["holdings"] == []

        # Create profile via /risk-profile
        r_rp = client.post(
            "/api/v1/personalization/risk-profile",
            json={
                "external_user_id": "new-mobile-user",
                "full_name": "Mobile Investor",
                "pan": "ABCDE1234F",
                "regulatory_mode": "ADVISORY",
                "answers": {"horizon_years": 10, "max_drawdown_tolerance_pct": 25},
            },
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_rp.status_code == 200

        # Link Dhan rail account with secret token -> read back masked
        r_rail = client.post(
            "/api/v1/personalization/me/rail-accounts",
            json={
                "rail_type": "DHAN",
                "external_account_ref": "1100998877",
                "kyc_status": "VERIFIED",
                "access_token": "super-secret-dhan-oauth",
            },
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_rail.status_code == 200
        acct = r_rail.json()["rail_account"]
        assert acct["has_token"] is True
        assert "super-secret-dhan-oauth" not in json.dumps(acct)

        # Summary now populated
        r_sum = client.get(
            "/api/v1/personalization/me/summary",
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_sum.status_code == 200
        assert r_sum.json()["has_profile"] is True
        assert len(r_sum.json()["rail_accounts"]) == 1
        assert "super-secret-dhan-oauth" not in r_sum.text
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_demat_adapter_dhan_zerodha_sell_before_buy_and_sync_auth(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    dhan_payloads: list[dict] = []
    kite_payloads: list[str] = []

    def dhan_handler(request: httpx.Request) -> httpx.Response:
        dhan_payloads.append(json.loads(request.content.decode()))
        return httpx.Response(200, json={"orderId": f"DHAN-{len(dhan_payloads)}"})

    def kite_handler(request: httpx.Request) -> httpx.Response:
        kite_payloads.append(request.content.decode())
        return httpx.Response(200, json={"data": {"order_id": f"KITE-{len(kite_payloads)}"}})

    sell_leg = ProposedLeg(
        instrument_id="inst-niftybees",
        symbol="NIFTYBEES",
        name="Nifty BeES",
        side="SELL",
        execution_rail="DEMAT_EXCHANGE",
        quantity_or_amount=10,
        estimated_value_inr=2700.0,
        limit_price=269.19,
        sequence_order=0,
    )
    buy_leg = ProposedLeg(
        instrument_id="inst-goldbees",
        symbol="GOLDBEES",
        name="Gold BeES",
        side="BUY",
        execution_rail="DEMAT_EXCHANGE",
        quantity_or_amount=40,
        estimated_value_inr=2580.0,
        limit_price=64.69,
        sequence_order=1,
    )
    prop = RebalanceProposalModel(
        id="prop-demat-1",
        portfolio_id="port-d-1",
        basket_version_id="v1",
        current_weights={},
        target_weights={},
        proposed_legs=[sell_leg, buy_leg],
        status="APPROVED",
        approved_at=datetime.now(UTC).replace(tzinfo=None),
        approval_meta={"ok": True},
    )

    dhan_adapter = DematBrokerAdapter(
        "DHAN",
        dry_run=False,
        execution_mode="LIVE",
        dhan_client=DhanProviderClient(http_client=httpx.Client(transport=httpx.MockTransport(dhan_handler))),
    )
    dhan_orders = dhan_adapter.place_batch(prop, {"client_id": "c1", "broker_client_id": "D1", "access_token": "tok"})
    assert [o.side for o in dhan_orders] == ["SELL", "BUY"]
    assert dhan_payloads[0]["productType"] == "CNC"
    assert dhan_payloads[0]["transactionType"] == "SELL"
    assert dhan_payloads[1]["transactionType"] == "BUY"

    kite_adapter = DematBrokerAdapter(
        "ZERODHA",
        dry_run=False,
        execution_mode="LIVE",
        zerodha_client=ZerodhaProviderClient(api_key="k1", http_client=httpx.Client(transport=httpx.MockTransport(kite_handler))),
    )
    kite_orders = kite_adapter.place_batch(prop, {"client_id": "c1", "access_token": "tok"})
    assert [o.external_order_id for o in kite_orders] == ["KITE-1", "KITE-2"]
    assert "product=CNC" in kite_payloads[0]

    # /ops/sync-market-data fails closed without X-Sikka-Ops-Key
    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        monkeypatch.setenv("SIKKA_OPS_ADMIN_KEY", "ops-sync-secret")
        client = TestClient(app)
        assert client.post("/api/v1/three-baskets/ops/sync-market-data", json={"scope": "AMFI"}).status_code == 401
        assert (
            client.post(
                "/api/v1/three-baskets/ops/sync-market-data",
                json={"scope": "AMFI"},
                headers={"X-Sikka-Ops-Key": "wrong"},
            ).status_code
            == 403
        )
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_me_summary_and_rail_accounts(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AWS_REGION", "ap-south-1")
    monkeypatch.setenv("COGNITO_USER_POOL_ID", "ap-south-1_TestPool")
    monkeypatch.setenv("COGNITO_CLIENT_ID", "test-cognito-client")
    monkeypatch.setattr("src.api.client_auth.fetch_cognito_jwks", _mock_jwks)

    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        # Unauthenticated -> 401
        assert client.get("/api/v1/personalization/me/summary").status_code == 401
        assert client.get("/api/v1/personalization/me/rail-accounts").status_code == 401

        jwt_new = _make_cognito_rs256_jwt("new-mobile-user")
        # Brand new user -> empty clean state
        r_empty = client.get(
            "/api/v1/personalization/me/summary",
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_empty.status_code == 200
        assert r_empty.json()["has_profile"] is False
        assert r_empty.json()["holdings"] == []

        # Create profile via /risk-profile
        r_rp = client.post(
            "/api/v1/personalization/risk-profile",
            json={
                "external_user_id": "new-mobile-user",
                "full_name": "Mobile Investor",
                "pan": "ABCDE1234F",
                "regulatory_mode": "ADVISORY",
                "answers": {"horizon_years": 10, "max_drawdown_tolerance_pct": 25},
            },
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_rp.status_code == 200

        # Link Dhan rail account with secret token -> read back masked
        r_rail = client.post(
            "/api/v1/personalization/me/rail-accounts",
            json={
                "rail_type": "DHAN",
                "external_account_ref": "1100998877",
                "kyc_status": "VERIFIED",
                "access_token": "super-secret-dhan-oauth",
            },
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_rail.status_code == 200
        acct = r_rail.json()["rail_account"]
        assert acct["has_token"] is True
        assert "super-secret-dhan-oauth" not in json.dumps(acct)

        # Summary now populated
        r_sum = client.get(
            "/api/v1/personalization/me/summary",
            headers={"Authorization": f"Bearer {jwt_new}"},
        )
        assert r_sum.status_code == 200
        assert r_sum.json()["has_profile"] is True
        assert len(r_sum.json()["rail_accounts"]) == 1
        assert "super-secret-dhan-oauth" not in r_sum.text
    finally:
        app.dependency_overrides.pop(get_db, None)
