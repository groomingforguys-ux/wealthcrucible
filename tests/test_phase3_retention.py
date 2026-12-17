"""Phase 3 tests: 1-minute OTP pull, Family X-Ray, Multi-Bank, Order Timeline, and Proactive Alerts."""

from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.api.app import app
from src.api.client_auth import AuthenticatedClient, require_client_user
from src.db.session import get_db
from src.three_baskets.compliance.db_models import HouseholdMemberORM, HouseholdORM
from src.three_baskets.db_models import (
    ClientPortfolioORM,
    ExecutionOrderORM,
    RebalanceProposalORM,
    ThreeBasketsBase,
)
from src.three_baskets.personalization.db_models import (
    ClientProfileORM,
    ExternalHoldingsSnapshotORM,
    ScheduledTransitionLegORM,
    TransitionPlanORM,
)
from src.three_baskets.retention.alerts import evaluate_client_proactive_alerts


def _make_session(tmp_path):
    db_file = tmp_path / "phase3_test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    ThreeBasketsBase.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


def test_otp_pull_family_xray_banks_and_alerts(tmp_path, monkeypatch):
    SessionLocal = _make_session(tmp_path)
    monkeypatch.setenv("SIKKA_EXECUTION_MODE", "DRY_RUN")
    monkeypatch.setenv("SIKKA_OPS_ADMIN_KEY", "test-ops-secret")

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_user():
        return AuthenticatedClient(user_id="cognito-p3", email="p3@sikka.in", is_ops_admin=False)

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_client_user] = override_user

    try:
        with SessionLocal() as db:
            db.add_all(
                [
                    ClientProfileORM(
                        id="cli-p3-a",
                        external_user_id="cognito-p3",
                        full_name="Ananya Rao",
                        pan_hash="pan_a",
                        regulatory_mode="ADVISORY",
                        kyc_verified=True,
                        household_context={},
                    ),
                    ClientProfileORM(
                        id="cli-p3-b",
                        external_user_id="cognito-p3-spouse",
                        full_name="Vikram Rao",
                        pan_hash="pan_b",
                        regulatory_mode="ADVISORY",
                        kyc_verified=True,
                        household_context={},
                    ),
                    HouseholdORM(id="hh-p3", primary_client_id="cli-p3-a", household_name="Rao Family"),
                    HouseholdMemberORM(
                        id="hhm-1",
                        household_id="hh-p3",
                        client_id="cli-p3-a",
                        pan_hash="pan_a",
                        relationship_type="SELF",
                        full_name="Ananya Rao",
                    ),
                    HouseholdMemberORM(
                        id="hhm-2",
                        household_id="hh-p3",
                        client_id="cli-p3-b",
                        pan_hash="pan_b",
                        relationship_type="SPOUSE",
                        full_name="Vikram Rao",
                    ),
                    ExternalHoldingsSnapshotORM(
                        id="snap-a",
                        client_id="cli-p3-a",
                        source="CAS_MF",
                        as_of_date=date.today(),
                        lots_json=[
                            {
                                "isin": "INF204K01HY8",
                                "name": "Nippon Regular",
                                "asset_class": "MF",
                                "plan_type": "REGULAR",
                                "folio_or_dp": "F1",
                                "purchase_date": (date.today() - timedelta(days=400)).isoformat(),
                                "units": 100.0,
                                "cost_basis_per_unit": 100.0,
                                "current_price": 120.0,
                                "current_value": 12000.0,
                                "ter_bps": 175,
                            }
                        ],
                    ),
                    ExternalHoldingsSnapshotORM(
                        id="snap-b",
                        client_id="cli-p3-b",
                        source="CAS_MF",
                        as_of_date=date.today(),
                        lots_json=[
                            {
                                "isin": "INF179K01BE2",
                                "name": "HDFC Regular",
                                "asset_class": "MF",
                                "plan_type": "REGULAR",
                                "folio_or_dp": "F2",
                                "purchase_date": (date.today() - timedelta(days=200)).isoformat(),
                                "units": 50.0,
                                "cost_basis_per_unit": 200.0,
                                "current_price": 240.0,
                                "current_value": 12000.0,
                                "ter_bps": 160,
                            }
                        ],
                    ),
                    TransitionPlanORM(
                        id="tp-p3",
                        client_id="cli-p3-a",
                        target_allocation_id="alloc-1",
                        estimated_exit_load_inr=0.0,
                        estimated_stcg_inr=0.0,
                        estimated_ltcg_inr=0.0,
                        tax_saved_vs_immediate_inr=12000.0,
                        status="ACTIVE",
                    ),
                    ScheduledTransitionLegORM(
                        id="leg-p3-1",
                        plan_id="tp-p3",
                        isin="INF204K01HY8",
                        action="STAGED_EXIT",
                        scheduled_date=date(2026, 2, 16),
                        units_or_amount=100.0,
                        reason="365d exit load unlock",
                        estimated_gain_inr=2000.0,
                        status="PENDING",
                    ),
                    ClientPortfolioORM(
                        id="port-p3",
                        client_id="cli-p3-a",
                        basket_id="basket-equity-core",
                        regulatory_mode="ADVISORY",
                        basket_regulatory_mode="RA_MODEL",
                    ),
                    RebalanceProposalORM(
                        id="prop-p3",
                        portfolio_id="port-p3",
                        basket_version_id="ver-1",
                        current_weights={},
                        target_weights={"inst-tcs": 10000},
                        proposed_legs=[],
                        status="APPROVED",
                    ),
                    ExecutionOrderORM(
                        id="ord-p3",
                        proposal_id="prop-p3",
                        idempotency_key="idem-p3-1",
                        instrument_id="inst-tcs",
                        side="BUY",
                        quantity_or_amount=5.0,
                        execution_rail="DEMAT_EXCHANGE",
                        sequence_order=1,
                        status="PAYMENT_PENDING",
                    ),
                ]
            )
            db.commit()

        client = TestClient(app)

        # 1. OTP Pull flow
        init_r = client.post(
            "/api/v1/retention/otp-pull/initiate",
            json={"mobile": "9876543210", "pan": "ABCDE1234F", "provider": "MF_CENTRAL"},
        )
        assert init_r.status_code == 200
        sid = init_r.json()["session_id"]

        ver_r = client.post("/api/v1/retention/otp-pull/verify", json={"session_id": sid, "otp": "123456"})
        assert ver_r.status_code == 200
        assert len(ver_r.json()["lots"]) == 2
        assert ver_r.json()["xray"]["annual_commission_drag_inr"] > 0

        # Replay must fail with 409
        replay_r = client.post("/api/v1/retention/otp-pull/verify", json={"session_id": sid, "otp": "123456"})
        assert replay_r.status_code == 409

        # 2. Family X-Ray aggregates both spouses
        fam_r = client.get("/api/v1/retention/family-xray")
        assert fam_r.status_code == 200
        assert fam_r.json()["member_client_count"] == 2
        assert fam_r.json()["total_lots"] == 2
        assert fam_r.json()["xray"]["total_value_inr"] == 24000.0

        # 3. Multi-Bank encrypted storage & masked output
        bnk_post = client.post(
            "/api/v1/retention/banks",
            json={
                "account_holder_name": "Ananya Rao",
                "account_number": "123456789012",
                "ifsc": "HDFC0001234",
                "bank_name": "HDFC Bank",
                "is_primary": True,
            },
        )
        assert bnk_post.status_code == 200
        assert bnk_post.json()["account_masked"] == "****9012"

        bnk_get = client.get("/api/v1/retention/banks")
        assert bnk_get.status_code == 200
        assert bnk_get.json()["banks"][0]["account_masked"] == "****9012"

        # 4. Order Timeline
        tl_r = client.get("/api/v1/retention/orders/timeline")
        assert tl_r.status_code == 200
        assert tl_r.json()["timeline"][0]["stage"] == "PAYMENT_PENDING"

        # 5. Proactive Notifications (all 5 event types + deduplication)
        with SessionLocal() as db:
            created = evaluate_client_proactive_alerts(
                db,
                client_id="cli-p3-a",
                today=date(2026, 2, 15),
                drift_bps=620,
                reit_payout_inr=4500.0,
            )
            types = {n.event_type for n in created}
            assert types == {
                "DRIFT_BREACH",
                "LTCG_UNLOCK_365D",
                "REIT_PAYOUT",
                "Q4_TAX_HARVEST",
                "PAYMENT_PENDING",
            }
            # Re-run same day -> 0 duplicates
            dup = evaluate_client_proactive_alerts(
                db,
                client_id="cli-p3-a",
                today=date(2026, 2, 15),
                drift_bps=620,
                reit_payout_inr=4500.0,
            )
            assert len(dup) == 0

        notif_r = client.get("/api/v1/retention/notifications/me")
        assert notif_r.status_code == 200
        assert len(notif_r.json()["notifications"]) == 5
    finally:
        app.dependency_overrides.clear()
