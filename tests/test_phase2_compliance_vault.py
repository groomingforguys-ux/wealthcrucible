"""Phase 2 tests: SEBI IA 2026 compliance vault, pre-advice gate, family fee cap, WORM ledger, and auditor ZIP."""

from __future__ import annotations

import io
import zipfile
from datetime import date, timedelta
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.api.app import app
from src.api.client_auth import AuthenticatedClient, require_client_user
from src.db.session import get_db
from src.three_baskets.compliance.db_models import AdvisorySubscriptionORM
from src.three_baskets.compliance.service import (
    GENESIS_HASH,
    append_audit_ledger,
    record_model_change_restrictions,
)
from src.three_baskets.db_models import ThreeBasketsBase
from src.three_baskets.personalization.db_models import ClientProfileORM


def _make_session(tmp_path):
    db_file = tmp_path / "phase2_test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    ThreeBasketsBase.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


def test_sebi_pre_advice_gate_blocks_then_unblocks(tmp_path, monkeypatch):
    SessionLocal = _make_session(tmp_path)
    monkeypatch.setenv("SIKKA_ENFORCE_SEBI_GATE", "true")
    monkeypatch.setenv("SIKKA_OPS_ADMIN_KEY", "test-ops-secret")

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_user():
        return AuthenticatedClient(user_id="cognito-sub-1", email="client@sikka.in", is_ops_admin=False)

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_client_user] = override_user

    try:
        with SessionLocal() as db:
            db.add(
                ClientProfileORM(
                    id="cli-1",
                    external_user_id="cognito-sub-1",
                    full_name="Aarav Mehta",
                    pan_hash="panhash1",
                    regulatory_mode="ADVISORY",
                    kyc_verified=False,
                    household_context={},
                )
            )
            db.commit()

        client = TestClient(app)
        propose_payload = {
            "client_id": "cli-1",
            "basket_slug": "multi-asset-balanced",
            "regulatory_mode": "ADVISORY",
            "kyc_verified": True,
            "mitc_accepted": True,
            "agreement_signed": True,
            "consent_ip": "127.0.0.1",
            "target_weights": {"inst-niftybees": 10000},
            "legs": [],
        }

        blocked = client.post("/api/v1/personalization/propose-with-consent", json=propose_payload)
        assert blocked.status_code == 403
        assert blocked.json()["detail"]["code"] == "SEBI_PRE_ADVICE_GATE_BLOCKED"

        assert client.post("/api/v1/compliance/kra/verify", json={"kra_agency": "CVL_KRA", "kra_ref": "KRA123"}).status_code == 200
        assert (
            client.post(
                "/api/v1/compliance/esign/complete",
                json={"esign_provider": "DIGIO", "esign_doc_id": "DIGIO-1", "agreement_sha256": "a" * 32},
            ).status_code
            == 200
        )
        assert (
            client.post(
                "/api/v1/compliance/ips/deliver",
                json={"ips_pdf_sha256": "b" * 32, "recipient_email": "client@sikka.in"},
            ).status_code
            == 200
        )

        status_resp = client.get("/api/v1/compliance/onboarding-status")
        assert status_resp.status_code == 200
        assert status_resp.json()["onboarding_status"] == "READY_FOR_ADVICE"

        allowed = client.post("/api/v1/personalization/propose-with-consent", json=propose_payload)
        assert allowed.status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_family_fee_cap_worm_ledger_and_auditor_zip(tmp_path, monkeypatch):
    SessionLocal = _make_session(tmp_path)
    monkeypatch.setenv("SIKKA_OPS_ADMIN_KEY", "test-ops-secret")
    monkeypatch.setenv("SIKKA_AUDIT_S3_BUCKET", "sikka-audit-worm")

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_user():
        return AuthenticatedClient(user_id="cognito-sub-2", email="family@sikka.in", is_ops_admin=False)

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_client_user] = override_user

    try:
        with SessionLocal() as db:
            db.add(
                ClientProfileORM(
                    id="cli-2",
                    external_user_id="cognito-sub-2",
                    full_name="Priya Sharma",
                    pan_hash="panhash2",
                    regulatory_mode="ADVISORY",
                    kyc_verified=True,
                    household_context={},
                )
            )
            db.commit()

        client = TestClient(app)

        # Create household with spouse
        hh_resp = client.post(
            "/api/v1/compliance/households",
            json={
                "household_name": "Sharma Family",
                "members": [
                    {"full_name": "Priya Sharma", "relationship_type": "SELF", "pan": "ABCDE1234F", "client_id": "cli-2"},
                    {"full_name": "Rohan Sharma", "relationship_type": "SPOUSE", "pan": "FGHIJ5678K"},
                ],
            },
        )
        assert hh_resp.status_code == 200
        hh_id = hh_resp.json()["household_id"]

        # Create subscription via ops
        ops_hdr = {"X-Sikka-Ops-Key": "test-ops-secret"}
        sub_resp = client.post(
            "/api/v1/compliance/ops/subscriptions",
            headers=ops_hdr,
            json={
                "household_id": hh_id,
                "client_id": "cli-2",
                "fee_mode": "FIXED",
                "annual_fee_inr": 100000,
                "billing_period_start": date.today().isoformat(),
                "billing_period_end": (date.today() + timedelta(days=364)).isoformat(),
            },
        )
        assert sub_resp.status_code == 200
        sub_id = sub_resp.json()["subscription_id"]

        # Invoice 1: 100,000 + 18% GST = 118,000 (allowed)
        inv1 = client.post(
            "/api/v1/compliance/ops/invoices",
            headers=ops_hdr,
            json={"household_id": hh_id, "subscription_id": sub_id, "base_fee_inr": 100000, "fy_label": "FY2026-27"},
        )
        assert inv1.status_code == 200
        assert inv1.json()["gst_inr"] == 18000.0
        assert inv1.json()["total_inr"] == 118000.0

        # Invoice 2: +60,000 pushes family FY total to 160,000 > 151,000 SEBI cap -> blocked
        inv2 = client.post(
            "/api/v1/compliance/ops/invoices",
            headers=ops_hdr,
            json={"household_id": hh_id, "subscription_id": sub_id, "base_fee_inr": 60000, "fy_label": "FY2026-27"},
        )
        assert inv2.status_code == 400
        assert "151,000" in inv2.json()["detail"]

        # Test WORM S3 upload + hash chain
        with SessionLocal() as db:
            fake_s3 = MagicMock()
            fake_s3.put_object.return_value = {"VersionId": "v1"}
            e1 = append_audit_ledger(db, "TEST_EVENT_1", {"k": "v1"}, client_id="cli-2", s3_client=fake_s3)
            e2 = append_audit_ledger(db, "TEST_EVENT_2", {"k": "v2"}, client_id="cli-2", s3_client=fake_s3)
            db.commit()
            assert e2.prev_entry_sha256 == e1.payload_sha256
            assert e1.prev_entry_sha256 != GENESIS_HASH or e1.sequence_no == 1
            assert fake_s3.put_object.call_args.kwargs["ObjectLockMode"] == "GOVERNANCE"

            record_model_change_restrictions(
                db,
                "ver-1",
                [{"instrument_id": "inst-tcs", "symbol": "TCS", "isin": "INE467B01029", "action_side": "BUY"}],
            )

        # Restricted list & Public disclosures
        rst = client.get("/api/v1/compliance/ops/restricted-list", headers=ops_hdr)
        assert rst.status_code == 200
        assert any(item["symbol"] == "TCS" for item in rst.json()["items"])

        disc = client.get("/api/v1/compliance/disclosures")
        assert disc.status_code == 200
        assert disc.json()["sebi_reg_number"] == "PENDING_INA_REGISTRATION"

        # Audit Pack fail-closed without key, ZIP download with key
        assert client.get("/api/v1/compliance/ops/audit-pack").status_code in (401, 403)
        pack = client.get("/api/v1/compliance/ops/audit-pack?fy_label=FY2026-27", headers=ops_hdr)
        assert pack.status_code == 200
        with zipfile.ZipFile(io.BytesIO(pack.content), "r") as zf:
            names = set(zf.namelist())
            assert {
                "01_client_master.csv",
                "02_onboarding_kra_esign.csv",
                "03_advisory_audit_ledger.json",
                "04_fee_invoices_gst_cefcom.csv",
                "05_restricted_securities_15d.csv",
                "06_complaints_scores.csv",
            }.issubset(names)
    finally:
        app.dependency_overrides.clear()
