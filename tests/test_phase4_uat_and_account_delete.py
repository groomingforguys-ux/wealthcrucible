"""Phase 4 tests: Apple in-app account deletion (PII anonymization + 5Y SEBI retention) & MF/Demat UAT flows."""

from __future__ import annotations

import hashlib
import hmac
import json
from datetime import date, timedelta
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.api.app import app
from src.api.client_auth import AuthenticatedClient, require_client_user
from src.db.session import get_db
from src.three_baskets.compliance.db_models import AdvisoryAuditLedgerORM
from src.three_baskets.compliance.service import append_audit_ledger
from src.three_baskets.db_models import (
    ClientPortfolioORM,
    ClientRailAccountORM,
    ClientTaxLotORM,
    ExecutionOrderORM,
    InstrumentORM,
    RebalanceProposalORM,
    ThreeBasketsBase,
    encrypt_token,
)
from src.three_baskets.execution.demat_adapter import DematBrokerAdapter
from src.three_baskets.execution.mf_adapter import MfRailAdapter
from src.three_baskets.models import ProposedLeg, RebalanceProposalModel
from src.three_baskets.personalization.db_models import ClientProfileORM
from src.three_baskets.retention.db_models import ClientBankAccountORM


def _make_session(tmp_path):
    db_file = tmp_path / "phase4_test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    ThreeBasketsBase.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


def test_in_app_delete_account_anonymizes_pii_and_keeps_sebi_audit(tmp_path):
    SessionLocal = _make_session(tmp_path)

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_user():
        return AuthenticatedClient(user_id="cognito-del-1", email="del@sikka.in", is_ops_admin=False)

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_client_user] = override_user

    try:
        with SessionLocal() as db:
            db.add(
                ClientProfileORM(
                    id="cli-del-1",
                    external_user_id="cognito-del-1",
                    full_name="Kabir Verma",
                    pan_hash="raw_or_hashed_pan",
                    regulatory_mode="ADVISORY",
                    kyc_verified=True,
                    household_context={"real_estate_inr": 5000000},
                )
            )
            db.add(
                ClientRailAccountORM(
                    id="rail-del-1",
                    client_id="cli-del-1",
                    rail_type="DHAN",
                    external_account_ref="DHAN999",
                    mandate_status="NONE",
                    kyc_status="VERIFIED",
                    token_encrypted=encrypt_token("secret-broker-token"),
                )
            )
            db.add(
                ClientBankAccountORM(
                    id="bnk-del-1",
                    client_id="cli-del-1",
                    account_holder_name="Kabir Verma",
                    account_number_last4="4321",
                    account_number_encrypted=encrypt_token("999988884321"),
                    ifsc="ICIC0000123",
                    bank_name="ICICI Bank",
                )
            )
            append_audit_ledger(db, "KRA_VERIFIED", {"ref": "KRA-1"}, client_id="cli-del-1")
            db.commit()

        client = TestClient(app)
        resp = client.delete("/api/v1/personalization/me/account")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ANONYMIZED"
        assert body["deleted_rail_accounts"] == 1
        assert body["deleted_bank_accounts"] == 1
        assert body["sebi_audit_records_retained"] is True

        with SessionLocal() as db:
            prof = db.get(ClientProfileORM, "cli-del-1")
            assert prof.full_name == "DELETED_USER"
            assert prof.pan_hash.startswith("ANONYMIZED_")
            assert prof.external_user_id.startswith("deleted-cli-del-1-")
            assert db.query(ClientRailAccountORM).filter_by(client_id="cli-del-1").count() == 0
            assert db.query(ClientBankAccountORM).filter_by(client_id="cli-del-1").count() == 0
            # 5-year SEBI audit ledger entries must remain intact
            assert db.query(AdvisoryAuditLedgerORM).filter_by(client_id="cli-del-1").count() == 2
    finally:
        app.dependency_overrides.clear()


def test_uat_mf_and_demat_execution_and_webhooks(tmp_path, monkeypatch):
    SessionLocal = _make_session(tmp_path)
    monkeypatch.setenv("SIKKA_EXECUTION_MODE", "UAT")
    monkeypatch.setenv("SIKKA_WEBHOOK_SECRET", "uat-webhook-secret")
    monkeypatch.setenv("BSE_STAR_MF_UAT_URL", "https://starmfv2demo.bseindia.com/api")
    monkeypatch.setenv("BSE_STAR_MF_USER_ID", "uat_user")
    monkeypatch.setenv("BSE_STAR_MF_PASSWORD", "uat_pass")

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    try:
        # 1. Demat UAT: verify sell-before-buy sequencing and CNC + limit buffer
        demat = DematBrokerAdapter("DHAN")
        assert demat.dry_run is False
        demat_prop = RebalanceProposalModel(
            id="prop-uat-demat",
            portfolio_id="port-uat",
            basket_version_id="ver-1",
            current_weights={},
            target_weights={"inst-infy": 5000, "inst-tcs": 5000},
            status="APPROVED",
            approval_meta={"kyc_verified": True, "mitc_accepted": True},
            proposed_legs=[
                ProposedLeg(
                    instrument_id="inst-infy",
                    symbol="INFY",
                    isin="INE009A01021",
                    name="Infosys Ltd",
                    side="BUY",
                    quantity_or_amount=2.0,
                    estimated_value_inr=3200.0,
                    limit_price=1600.0,
                    execution_rail="DEMAT_EXCHANGE",
                    sequence_order=2,
                ),
                ProposedLeg(
                    instrument_id="inst-tcs",
                    symbol="TCS",
                    isin="INE467B01029",
                    name="TCS Ltd",
                    side="SELL",
                    quantity_or_amount=1.0,
                    estimated_value_inr=3900.0,
                    limit_price=3900.0,
                    execution_rail="DEMAT_EXCHANGE",
                    sequence_order=1,
                ),
            ],
        )

        # Mock Dhan provider HTTP client
        from src.three_baskets.execution.providers.dhan_provider import DhanProviderClient

        mock_place = MagicMock(
            side_effect=[
                {"orderId": "DHAN-UAT-SELL-1", "orderStatus": "TRANSIT"},
                {"orderId": "DHAN-UAT-BUY-2", "orderStatus": "TRANSIT"},
            ]
        )
        monkeypatch.setattr(DhanProviderClient, "place_order", mock_place)
        orders = demat.place_batch(demat_prop, {"client_id": "cli-uat", "access_token": "tok-uat", "dhan_client_id": "DC1"})
        assert [o.side for o in orders] == ["SELL", "BUY"]
        assert orders[0].external_order_id == "DHAN-UAT-SELL-1"

        # 2. MF Rail UAT: exercise MfRailAdapter.place_batch + webhook settlement -> creates ClientTaxLotORM
        from src.three_baskets.execution.providers.bse_star_mf import BseStarMfV2Client

        mf_adapter = MfRailAdapter("BSE_STAR_MF_V2")
        assert mf_adapter.dry_run is False
        monkeypatch.setattr(BseStarMfV2Client, "authenticate", lambda self: "bse-uat-token")
        monkeypatch.setattr(
            BseStarMfV2Client,
            "place_order",
            lambda self, *args, **kwargs: {"order_id": "BSE-UAT-1001", "orderId": "BSE-UAT-1001", "status": "CREATED"},
        )
        mf_prop = RebalanceProposalModel(
            id="prop-mf-uat-batch",
            portfolio_id="port-mf-uat",
            basket_version_id="ver-mf-1",
            current_weights={},
            target_weights={"inst-mf-1": 10000},
            status="APPROVED",
            approval_meta={"kyc_verified": True, "mitc_accepted": True},
            proposed_legs=[
                ProposedLeg(
                    instrument_id="inst-mf-1",
                    symbol="NIPPONMULTI",
                    isin="INF204K01HY8",
                    name="Nippon Multi Cap",
                    side="BUY",
                    quantity_or_amount=5000.0,
                    estimated_value_inr=5000.0,
                    execution_rail="RTA_MF",
                    sequence_order=1,
                )
            ],
        )
        mf_orders = mf_adapter.place_batch(
            mf_prop,
            {"ucc": "UCC123", "regulatory_mode": "ADVISORY", "kyc_status": "VERIFIED"},
        )
        assert mf_orders[0].external_order_id and mf_orders[0].external_order_id.startswith("BSE-")
        assert mf_orders[0].status == "SUBMITTED"

        with SessionLocal() as db:
            db.add(
                InstrumentORM(
                    id="inst-mf-1",
                    isin="INF204K01HY8",
                    symbol="NIPPONMULTI",
                    name="Nippon Multi Cap",
                    asset_class="MF",
                    execution_rail="RTA_MF",
                    plan_type="DIRECT",
                    metadata_json={},
                )
            )
            db.add(
                ClientPortfolioORM(
                    id="port-mf-uat",
                    client_id="cli-uat",
                    basket_id="basket-mf-wealth-core-direct",
                    regulatory_mode="ADVISORY",
                    basket_regulatory_mode="RIA_DIRECT",
                )
            )
            db.add(
                RebalanceProposalORM(
                    id="prop-mf-uat",
                    portfolio_id="port-mf-uat",
                    basket_version_id="ver-mf-1",
                    current_weights={},
                    target_weights={"inst-mf-1": 10000},
                    proposed_legs=[],
                    status="APPROVED",
                )
            )
            db.add(
                ExecutionOrderORM(
                    id="ord-mf-uat",
                    proposal_id="prop-mf-uat",
                    idempotency_key="idem-mf-uat-1",
                    instrument_id="inst-mf-1",
                    side="BUY",
                    quantity_or_amount=5000.0,
                    execution_rail="RTA_MF",
                    sequence_order=1,
                    status="CREATED",
                    external_order_id="BSE-UAT-1001",
                )
            )
            db.commit()

        client = TestClient(app)
        wh_payload = json.dumps(
            {
                "event_id": "evt-uat-1",
                "event_type": "UNITS_ALLOTTED",
                "external_order_id": "BSE-UAT-1001",
                "allotted_units": 17.52,
                "allotted_nav": 285.39,
                "folio_number": "FOL-UAT-99",
            }
        ).encode("utf-8")
        sig = hmac.new(b"uat-webhook-secret", wh_payload, hashlib.sha256).hexdigest()

        wh_resp = client.post(
            "/api/v1/webhooks/mf-rail",
            content=wh_payload,
            headers={"Content-Type": "application/json", "X-Sikka-Webhook-Signature": sig},
        )
        assert wh_resp.status_code == 200
        with SessionLocal() as db:
            ord_row = db.get(ExecutionOrderORM, "ord-mf-uat")
            assert ord_row.status == "FILLED"
            lots = db.query(ClientTaxLotORM).filter_by(portfolio_id="port-mf-uat").all()
            assert len(lots) == 1
            assert lots[0].units == 17.52
    finally:
        app.dependency_overrides.clear()
