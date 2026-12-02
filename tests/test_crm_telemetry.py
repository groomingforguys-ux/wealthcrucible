"""
Tests for CRM Pipeline and User Activity Telemetry APIs
=======================================================
Validates:
1. Public /api/v1/telemetry/event ingestion
2. Public /api/v1/waitlist/join flow with dynamic lead scoring
3. Internal /ops/api/v1/crm/leads listing, filters, and patching
4. Internal /ops/api/v1/crm/leads/{id}/call-log recording
5. Internal /ops/api/v1/crm/stats metrics calculation
6. Internal /ops/api/v1/telemetry/live streaming
7. Internal /ops/api/v1/telemetry/funnel 6-step conversion calculation
8. Internal /ops/api/v1/telemetry/radar high-intent alerts
9. Demo seeds are ONLY inserted when OPS_SEED_DEMO=true (default off)
10. Funnel/live-stream report honest counts — no hardcoded floors
11. Ops auth: dev bypass works with zero headers; enforced mode requires
    Bearer token or a valid X-Ops-Staff header; CLIENT_DATA_VIEWED is audited
"""

import pytest
from fastapi.testclient import TestClient

from src.api.app import app
from src.config import get_settings
from src.db.models import (
    CRMInvitation,
    CRMLead,
    OpsAuditLog,
    OpsStaff,
    OpsTask,
    UserActivityEvent,
)
from src.db.session import session_scope

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_db(tmp_path_factory):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    import src.db.session as db_session
    from src.db.models import Base

    db_dir = tmp_path_factory.mktemp("crm_telemetry_db")
    db_url = f"sqlite:///{db_dir / 'crm_telemetry_test.db'}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)

    prev_engine = db_session._engine
    prev_session_local = db_session.SessionLocal
    db_session._engine = engine
    db_session.SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    try:
        yield
    finally:
        db_session._engine = prev_engine
        db_session.SessionLocal = prev_session_local
        engine.dispose()


@pytest.fixture
def clean_crm_telemetry_db():
    """Start from an honest empty CRM/telemetry state, restore after."""
    with session_scope() as session:
        session.query(CRMInvitation).delete()
        session.query(OpsTask).delete()
        session.query(UserActivityEvent).delete()
        session.query(CRMLead).delete()
    yield
    with session_scope() as session:
        session.query(CRMInvitation).delete()
        session.query(OpsTask).delete()
        session.query(UserActivityEvent).delete()
        session.query(CRMLead).delete()


@pytest.fixture
def ops_staff_rows():
    """Insert known ops staff rows for auth tests; clean up after."""
    with session_scope() as session:
        for sid in ("STAFF_TEST_PO", "STAFF_TEST_SUPPORT"):
            session.query(OpsStaff).filter_by(staff_id=sid).delete()
        session.add(OpsStaff(
            staff_id="STAFF_TEST_PO", name="Test Principal Officer",
            email="po.test@ops.local", role="PRINCIPAL_OFFICER", is_active=True,
        ))
        session.add(OpsStaff(
            staff_id="STAFF_TEST_SUPPORT", name="Test Support",
            email="support.test@ops.local", role="OPS_SUPPORT", is_active=True,
        ))
    yield
    with session_scope() as session:
        for sid in ("STAFF_TEST_PO", "STAFF_TEST_SUPPORT"):
            session.query(OpsStaff).filter_by(staff_id=sid).delete()


def test_public_telemetry_event_recording():
    res = client.post(
        "/api/v1/telemetry/event",
        json={
            "session_id": "TEST-SES-001",
            "event_type": "PAGE_VIEW",
            "page_path": "/security",
            "metadata": {"section": "Direct Demat"},
            "geo_city": "Mumbai",
        },
    )
    assert res.status_code == 200
    assert res.json()["status"] == "recorded"


def test_public_waitlist_signup_flow():
    res = client.post(
        "/api/v1/waitlist/join",
        json={
            "full_name": "Kavita Rao",
            "email": "kavita.rao@testinvestor.in",
            "contact_consent": True,
            "phone": "+91 98200 99881",
            "city": "Bengaluru",
            "portfolio_size_inr": 3_500_000.0,
            "current_broker": "Zerodha",
            "esop_company": "INFY",
            "session_id": "TEST-SES-001",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] in ("created", "updated")
    assert "lead_id" in data
    lead = client.get("/ops/api/v1/crm/leads").json()["leads"][0]
    assert lead["phone"] == "9820099881"


def test_crm_leads_empty_when_seeds_disabled(clean_crm_telemetry_db):
    """Default (OPS_SEED_DEMO off): no demo leads are ever auto-inserted."""
    assert get_settings().ops_seed_demo is False

    res = client.get("/ops/api/v1/crm/leads")
    assert res.status_code == 200
    data = res.json()
    assert data["count"] == 0
    assert data["leads"] == []

    # Repeated calls must not seed either
    res_filt = client.get("/ops/api/v1/crm/leads?stage=WAITLIST")
    assert res_filt.status_code == 200
    assert res_filt.json()["count"] == 0

    with session_scope() as session:
        assert session.query(CRMLead).count() == 0


def test_crm_lead_create_filter_patch_and_call_log(clean_crm_telemetry_db):
    res_create = client.post(
        "/ops/api/v1/crm/leads",
        json={
            "full_name": "Test Prospect",
            "email": "prospect@test.in",
            "city": "Mumbai",
            "portfolio_size_inr": 6_000_000.0,
            "pipeline_stage": "CONTACTED",
        },
    )
    assert res_create.status_code == 200
    lead_id = res_create.json()["lead_id"]

    leads = client.get("/ops/api/v1/crm/leads").json()["leads"]
    assert len(leads) == 1
    assert leads[0]["lead_id"] == lead_id
    assert "lead_score" not in leads[0]
    assert "risk_preference" not in leads[0]

    # Filter by stage
    assert client.get("/ops/api/v1/crm/leads?stage=CONTACTED").json()["count"] == 1
    assert client.get("/ops/api/v1/crm/leads?stage=WAITLIST").json()["count"] == 0
    # Search
    assert client.get("/ops/api/v1/crm/leads?search=prospect").json()["count"] == 1

    # Patch stage
    res_patch = client.patch(
        f"/ops/api/v1/crm/leads/{lead_id}",
        json={"pipeline_stage": "DISCOVERY_SCHEDULED", "notes": "Updated note from pytest."},
    )
    assert res_patch.status_code == 200
    assert res_patch.json()["stage"] == "DISCOVERY_SCHEDULED"

    invalid_stage = client.patch(
        f"/ops/api/v1/crm/leads/{lead_id}",
        json={"pipeline_stage": "CONVERTED"},
    )
    assert invalid_stage.status_code == 409

    # Add call log
    res_call = client.post(
        f"/ops/api/v1/crm/leads/{lead_id}/call-log",
        json={
            "notes": "Discussed direct demat indexing advantages over mutual fund expense ratios.",
            "caller": "Aryan",
            "next_action": "Send proposal on Monday",
            "next_action_due": "2026-12-10",
            "stage_update": "DISCOVERY_SCHEDULED",
        },
    )
    assert res_call.status_code == 200
    assert res_call.json()["status"] == "logged"

    missing_reason = client.patch(
        f"/ops/api/v1/crm/leads/{lead_id}",
        json={"pipeline_stage": "LOST"},
    )
    assert missing_reason.status_code == 400
    closed = client.patch(
        f"/ops/api/v1/crm/leads/{lead_id}",
        json={"pipeline_stage": "LOST", "close_reason": "Prospect declined after discovery."},
    )
    assert closed.status_code == 200
    assert client.get("/ops/api/v1/crm/leads?bucket=CLOSED").json()["count"] == 1
    assert client.get("/ops/api/v1/crm/leads?bucket=OPEN").json()["count"] == 0


def test_manual_crm_lead_validates_email_and_indian_mobile(clean_crm_telemetry_db):
    base = {"full_name": "Validation Prospect"}
    for email, phone in (
        ("not-an-email", "9876543210"),
        ("valid@example.in", "1234567890"),
        ("valid@example.in", "987654321"),
    ):
        response = client.post(
            "/ops/api/v1/crm/leads",
            json={**base, "email": email, "phone": phone},
        )
        assert response.status_code == 400

    accepted = client.post(
        "/ops/api/v1/crm/leads",
        json={**base, "email": "valid@example.in", "phone": "+91 98765 43210"},
    )
    assert accepted.status_code == 200
    lead = client.get("/ops/api/v1/crm/leads").json()["leads"][0]
    assert lead["phone"] == "9876543210"


def test_crm_follow_up_is_saved_as_task_and_returned_on_lead(clean_crm_telemetry_db):
    created = client.post(
        "/ops/api/v1/crm/leads",
        json={"full_name": "Follow Up Prospect", "email": "followup@test.in"},
    )
    lead_id = created.json()["lead_id"]

    logged = client.post(
        f"/ops/api/v1/crm/leads/{lead_id}/call-log",
        json={
            "notes": "Requested a callback.",
            "next_action": "Call back about onboarding",
            "next_action_due": "2026-12-10",
        },
    )
    assert logged.status_code == 200
    task_id = logged.json()["follow_up_task_id"]
    assert task_id

    tasks = client.get(f"/ops/api/v1/tasks?lead_id={lead_id}").json()["tasks"]
    assert len(tasks) == 1
    assert tasks[0]["task_id"] == task_id
    assert tasks[0]["source"] == "CRM"
    assert tasks[0]["due_date"] == "2026-12-10"

    lead = client.get("/ops/api/v1/crm/leads").json()["leads"][0]
    assert lead["next_action_due"] == "2026-12-10"


def test_crm_inbound_requests_and_invitation_audit_flow(clean_crm_telemetry_db):
    waitlist = client.post(
        "/api/v1/waitlist/join",
        json={
            "full_name": "Interested Prospect",
            "email": "  PERSON@EXAMPLE.IN  ",
            "contact_consent": True,
        },
    )
    assert waitlist.status_code == 200
    lead_id = waitlist.json()["lead_id"]

    requests = client.get("/ops/api/v1/crm/requests").json()
    assert requests["count"] == 1
    assert requests["requests"][0]["lead_id"] == lead_id
    assert requests["requests"][0]["source"] == "WAITLIST_WEB"
    assert "lead_score" not in requests["requests"][0]
    assert "risk_preference" not in requests["requests"][0]

    created = client.post(
        f"/ops/api/v1/crm/leads/{lead_id}/invitations",
        json={
            "channel": "EMAIL",
            "recipient": "person@example.in",
            "message": "Invitation details",
        },
    )
    assert created.status_code == 200
    invitation_id = created.json()["invitation"]["invitation_id"]
    assert created.json()["invitation"]["status"] == "DRAFT"
    assert "no message was sent" in created.json()["delivery_note"].lower()

    sent = client.patch(
        f"/ops/api/v1/crm/invitations/{invitation_id}",
        json={"status": "SENT"},
    )
    assert sent.status_code == 200
    assert sent.json()["invitation"]["sent_at"]

    no_response = client.patch(
        f"/ops/api/v1/crm/invitations/{invitation_id}",
        json={"status": "ACCEPTED"},
    )
    assert no_response.status_code == 400

    accepted = client.patch(
        f"/ops/api/v1/crm/invitations/{invitation_id}",
        json={"status": "ACCEPTED", "response_notes": "Accepted by email."},
    )
    assert accepted.status_code == 200
    assert accepted.json()["invitation"]["responded_at"]
    assert client.get(f"/ops/api/v1/crm/invitations?lead_id={lead_id}").json()["count"] == 1

    invalid_transition = client.patch(
        f"/ops/api/v1/crm/invitations/{invitation_id}",
        json={"status": "SENT"},
    )
    assert invalid_transition.status_code == 409


def test_public_waitlist_validates_contact_details(clean_crm_telemetry_db):
    for email, phone in (
        ("not-an-email", "9876543210"),
        ("valid@example.in", "1234567890"),
        ("valid@example.in", "987654321"),
    ):
        response = client.post(
            "/api/v1/waitlist/join",
            json={
                "full_name": "Validation Prospect",
                "email": email,
                "phone": phone,
                "contact_consent": True,
            },
        )
        assert response.status_code == 422


def test_invitation_requires_recorded_contact_consent(clean_crm_telemetry_db):
    created = client.post(
        "/ops/api/v1/crm/leads",
        json={"full_name": "Manual Prospect", "email": "manual@test.in"},
    )
    lead_id = created.json()["lead_id"]
    body = {"channel": "EMAIL", "recipient": "manual@test.in", "message": "Early access details"}

    blocked = client.post(f"/ops/api/v1/crm/leads/{lead_id}/invitations", json=body)
    assert blocked.status_code == 403

    allowed = client.post(
        f"/ops/api/v1/crm/leads/{lead_id}/invitations",
        json={**body, "contact_consent_confirmed": True},
    )
    assert allowed.status_code == 200
    lead = client.get("/ops/api/v1/crm/leads").json()["leads"][0]
    assert lead["contact_consent"] is True
    assert lead["contact_consent_at"]


def test_crm_stats_honest_zeros_and_config_target(clean_crm_telemetry_db):
    res = client.get("/ops/api/v1/crm/stats")
    assert res.status_code == 200
    stats = res.json()
    assert stats["total_leads"] == 0
    assert stats["pipeline_aum_cr"] == 0
    assert stats["high_intent_hniz_count"] == 0
    assert stats["charter_slots_reserved"] == 0
    # Target comes from settings, not a hardcoded literal
    assert stats["charter_slots_target"] == get_settings().charter_slots_target == 50
    assert "provenance" in stats


def test_crm_stats_with_demo_seeds_enabled(clean_crm_telemetry_db, monkeypatch):
    """GET /crm/stats never mutates DB tables even when OPS_SEED_DEMO=true."""
    monkeypatch.setattr(get_settings(), "ops_seed_demo", True)

    stats = client.get("/ops/api/v1/crm/stats").json()
    assert stats["total_leads"] == 0
    assert stats["pipeline_aum_cr"] == 0
    assert stats["high_intent_hniz_count"] == 0
    assert stats["charter_slots_reserved"] == 0
    assert stats["charter_slots_target"] == 50


def test_telemetry_live_funnel_radar_honest_zeros(clean_crm_telemetry_db):
    res_live = client.get("/ops/api/v1/telemetry/live?limit=10")
    assert res_live.status_code == 200
    live = res_live.json()
    assert live["count"] == 0
    # No max(3, ...) floor — true distinct-session count over the window
    assert live["active_now_estimate"] == 0
    assert "provenance" in live and "OPS_SEED_DEMO" in live["provenance"]

    res_funnel = client.get("/ops/api/v1/telemetry/funnel")
    assert res_funnel.status_code == 200
    funnel = res_funnel.json()
    assert len(funnel["funnel_steps"]) == 6
    # No max(142, ...) floor — honest zero
    assert funnel["top_of_funnel"] == 0
    assert funnel["overall_conversion_pct"] == 0.0
    assert all(step["count"] == 0 for step in funnel["funnel_steps"])
    assert "provenance" in funnel

    res_radar = client.get("/ops/api/v1/telemetry/radar")
    assert res_radar.status_code == 200
    radar = res_radar.json()
    assert radar["radar_hits_count"] == 0
    assert radar["signals"] == []
    assert "provenance" in radar


def test_telemetry_counts_real_events_without_floors(clean_crm_telemetry_db):
    """One real event => count 1 everywhere; floors would have shown 142/3."""
    res = client.post(
        "/api/v1/telemetry/event",
        json={
            "session_id": "TEST-SES-REAL-1",
            "event_type": "PAGE_VIEW",
            "page_path": "/",
            "metadata": {"portfolio_inr": 5_000_000},
            "geo_city": "Delhi",
        },
    )
    assert res.status_code == 200

    live = client.get("/ops/api/v1/telemetry/live?limit=10").json()
    assert live["count"] == 1
    assert live["active_now_estimate"] == 1

    funnel = client.get("/ops/api/v1/telemetry/funnel").json()
    assert funnel["top_of_funnel"] == 1
    step1 = funnel["funnel_steps"][0]
    assert step1["count"] == 1
    assert step1["pct_of_top"] == 100.0
    assert funnel["overall_conversion_pct"] == 0.0  # no leads submitted

    radar = client.get("/ops/api/v1/telemetry/radar").json()
    assert radar["radar_hits_count"] == 1  # portfolio_inr >= ₹10L threshold


def test_telemetry_demo_seeds_only_when_enabled(clean_crm_telemetry_db, monkeypatch):
    """GET /telemetry/* never mutates DB tables even when OPS_SEED_DEMO=true."""
    monkeypatch.setattr(get_settings(), "ops_seed_demo", True)

    live = client.get("/ops/api/v1/telemetry/live").json()
    assert live["count"] == 0
    assert live["active_now_estimate"] == 0

    funnel = client.get("/ops/api/v1/telemetry/funnel").json()
    assert funnel["top_of_funnel"] == 0
    step5 = next(s for s in funnel["funnel_steps"] if s["step"] == 5)
    assert step5["count"] == 0


def test_ops_gets_work_with_zero_headers_in_dev(ops_staff_rows):
    """Dev bypass: router-level ops_staff_dep never blocks without headers."""
    assert get_settings().ops_auth_enforced is False
    for path in (
        "/ops/api/v1/clients",
        "/ops/api/v1/crm/leads",
        "/ops/api/v1/crm/stats",
        "/ops/api/v1/telemetry/live",
        "/ops/api/v1/telemetry/funnel",
        "/ops/api/v1/telemetry/radar",
        "/ops/api/v1/desk",
        "/ops/api/v1/staff",
    ):
        res = client.get(path)
        assert res.status_code == 200, path


def test_client_portfolio_view_audited_when_staff_header_present(ops_staff_rows):
    client_id = "CL_AUDIT_TEST_01"
    res = client.get(
        f"/ops/api/v1/client/{client_id}/portfolio",
        headers={"X-Ops-Staff": "STAFF_TEST_PO"},
    )
    assert res.status_code == 200
    assert res.json()["found"] is False

    with session_scope() as session:
        logs = (
            session.query(OpsAuditLog)
            .filter_by(
                staff_id="STAFF_TEST_PO",
                action="CLIENT_DATA_VIEWED",
                target_client_id=client_id,
            )
            .all()
        )
        assert len(logs) == 1
        assert len(logs[0].hash_signature) == 64  # sha256 hex

    # No header => still works in dev, and no additional audit row
    res2 = client.get(f"/ops/api/v1/client/{client_id}/portfolio")
    assert res2.status_code == 200
    with session_scope() as session:
        assert (
            session.query(OpsAuditLog)
            .filter_by(
                staff_id="STAFF_TEST_PO",
                action="CLIENT_DATA_VIEWED",
                target_client_id=client_id,
            )
            .count()
            == 1
        )


def test_approve_batch_dev_bypass_and_role_gate(ops_staff_rows, monkeypatch):
    # Dev (auth not enforced): any approved_by passes the role gate
    res = client.post(
        "/ops/api/v1/staging/approve-batch",
        json={"client_ids": ["CL_NO_PROPOSAL"], "approved_by": "ANYONE_DEV"},
    )
    assert res.status_code == 200
    assert res.json()["results"][0]["status"] == "NO_PENDING_PROPOSAL"

    # Enforced mode: no credentials => 401 on any ops route
    settings = get_settings()
    monkeypatch.setattr(settings, "ops_auth_required", True)
    monkeypatch.setattr(settings, "ops_api_token", "dev-ops-token")
    assert client.get("/ops/api/v1/clients").status_code == 401

    # Bearer token alone authenticates GETs...
    bearer = {"Authorization": "Bearer dev-ops-token"}
    assert client.get("/ops/api/v1/clients", headers=bearer).status_code == 200
    # ...but role-gated routes still need an active staff with the role
    res = client.post(
        "/ops/api/v1/staging/approve-batch",
        json={"client_ids": ["CL_NO_PROPOSAL"], "approved_by": "ANYONE"},
        headers=bearer,
    )
    assert res.status_code == 403
    assert "Principal Officer" in res.json()["detail"]

    # Wrong role => 403 with the same message
    res = client.post(
        "/ops/api/v1/staging/approve-batch",
        json={"client_ids": ["CL_NO_PROPOSAL"], "approved_by": "STAFF_TEST_SUPPORT"},
        headers={**bearer, "X-Ops-Staff": "STAFF_TEST_SUPPORT"},
    )
    assert res.status_code == 403
    assert "Principal Officer" in res.json()["detail"]

    # PRINCIPAL_OFFICER staff => allowed
    res = client.post(
        "/ops/api/v1/staging/approve-batch",
        json={"client_ids": ["CL_NO_PROPOSAL"], "approved_by": "STAFF_TEST_PO"},
        headers={**bearer, "X-Ops-Staff": "STAFF_TEST_PO"},
    )
    assert res.status_code == 200
    assert res.json()["results"][0]["status"] == "NO_PENDING_PROPOSAL"

    # X-Ops-Staff header alone (no bearer) also works for known active staff
    assert (
        client.get(
            "/ops/api/v1/clients", headers={"X-Ops-Staff": "STAFF_TEST_PO"}
        ).status_code
        == 200
    )
    # Unknown staff id => 401
    assert (
        client.get(
            "/ops/api/v1/clients", headers={"X-Ops-Staff": "STAFF_GHOST"}
        ).status_code
        == 401
    )


def test_ops_auth_enforced_without_token_configured_returns_503(ops_staff_rows, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "ops_auth_required", True)
    monkeypatch.setattr(settings, "ops_api_token", "")
    res = client.get(
        "/ops/api/v1/clients", headers={"Authorization": "Bearer anything"}
    )
    assert res.status_code == 503
