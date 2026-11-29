"""
Comprehensive Tests for RIA Ops Terminal Rebuild (Phases 0-5)
===============================================================
Covers:
1. Empty DB = 0 and GETs never mutate DB tables
2. Auth & RBAC enforcement
3. Server-derived actor identity on approvals & recon resolution
4. Proposal optimistic locking, Idempotency-Key, per-row approve/reject
5. Honest NO_COMMITTEE_RUN (no synthetic verified verdicts)
6. Execution tracker aging, filters, retry/revoke
7. Reconciliation controlled resolution codes
8. Tax book FY rollover & §112A harvest opportunities
9. Work management (/tasks, /meetings, /service-requests, /complaints SLA & legal hold, /incidents)
10. Dual-control maker != checker (/approvals)
11. Client 360, notes, interactions, compliance alerts, queues, webhooks DLQ/replay, scheduler, feeds, reports
12. CRM lead deduplication & lead-to-client conversion preserving history
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from src.api.app import app
from src.config import get_settings
from src.db.models import (
    AdvisoryProposal,
    Base,
    ClientAccount,
    ClientTaxLotRow,
    CRMLead,
    OpsApproval,
    OpsAuditLog,
    OpsClientNote,
    OpsComplaint,
    OpsIncident,
    OpsInteraction,
    OpsMeeting,
    OpsServiceRequest,
    OpsStaff,
    OpsTask,
    RebalanceDeepLink,
    ReconciliationEvent,
    WebhookEvent,
)
from src.db.session import session_scope

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_db(tmp_path_factory):
    import src.db.session as db_session
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    db_dir = tmp_path_factory.mktemp("ops_rebuild_db")
    db_url = f"sqlite:///{db_dir / 'ops_rebuild_test.db'}"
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
def staff_setup():
    with session_scope() as session:
        for sid in ("STF_PO_1", "STF_COMP_1", "STF_SALES_1", "STF_TECH_1"):
            session.query(OpsStaff).filter_by(staff_id=sid).delete()
        session.add_all([
            OpsStaff(staff_id="STF_PO_1", name="PO One", email="po1@ops.local", role="PRINCIPAL_OFFICER", is_active=True),
            OpsStaff(staff_id="STF_COMP_1", name="Comp One", email="comp1@ops.local", role="COMPLIANCE", is_active=True),
            OpsStaff(staff_id="STF_SALES_1", name="Sales One", email="sales1@ops.local", role="SALES", is_active=True),
            OpsStaff(staff_id="STF_TECH_1", name="Tech One", email="tech1@ops.local", role="TECH_ADMIN", is_active=True),
        ])
    yield
    with session_scope() as session:
        for sid in ("STF_PO_1", "STF_COMP_1", "STF_SALES_1", "STF_TECH_1"):
            session.query(OpsStaff).filter_by(staff_id=sid).delete()


def test_empty_db_zeros_and_gets_never_mutate():
    endpoints = [
        ("/ops/api/v1/tasks", "count", 0),
        ("/ops/api/v1/meetings", "count", 0),
        ("/ops/api/v1/service-requests", "count", 0),
        ("/ops/api/v1/complaints", "count", 0),
        ("/ops/api/v1/incidents", "count", 0),
        ("/ops/api/v1/approvals", "count", 0),
        ("/ops/api/v1/compliance/alerts", "count", 0),
        ("/ops/api/v1/webhooks/dlq", "count", 0),
        ("/ops/api/v1/reports", "count", 0),
        ("/ops/api/v1/crm/leads", "count", 0),
        ("/ops/api/v1/telemetry/live", "count", 0),
    ]
    for path, key, expected in endpoints:
        res = client.get(path)
        assert res.status_code == 200, path
        assert res.json()[key] == expected, path

    with session_scope() as session:
        assert session.query(CRMLead).count() == 0
        assert session.query(OpsTask).count() == 0
        assert session.query(OpsComplaint).count() == 0


def test_no_synthetic_committee_verdict():
    res = client.get("/ops/api/v1/engine/committee/RELIANCE")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "NO_COMMITTEE_RUN"
    assert data["verified"] is False
    assert data["final_decision"] is None

    eval_res = client.post("/ops/api/v1/engine/evaluate/RELIANCE")
    assert eval_res.status_code == 200
    ev = eval_res.json()
    assert ev["status"] == "NO_COMMITTEE_RUN"
    assert ev["verified"] is False
    assert ev["final_decision"] is None


def test_server_derived_actor_idempotency_and_optimistic_lock(staff_setup, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "ops_auth_required", True)
    monkeypatch.setattr(settings, "ops_api_token", "test-secret-token")

    cid = "CL_REBUILD_STG_01"
    pid = "PROP_REBUILD_01"
    with session_scope() as session:
        session.query(RebalanceDeepLink).filter_by(client_id=cid).delete()
        session.query(AdvisoryProposal).filter_by(proposal_id=pid).delete()
        session.query(ClientAccount).filter_by(client_id=cid).delete()
        session.add(ClientAccount(client_id=cid, broker="ZERODHA", last_basket="CORE", pipeline_phase="ACTIVE"))
        session.add(AdvisoryProposal(
            proposal_id=pid,
            client_id=cid,
            model_tier="CORE",
            status="OPTIMIZED_PENDING_1TAP",
            payload={"version": 1, "orders": [{"ticker": "TCS", "action": "BUY", "qty": 5}]},
            hash_signature="a" * 64,
        ))

    po_headers = {"Authorization": "Bearer test-secret-token", "X-Ops-Staff": "STF_PO_1"}
    sales_headers = {"Authorization": "Bearer test-secret-token", "X-Ops-Staff": "STF_SALES_1"}

    # Sales cannot approve
    r_forbid = client.post(f"/ops/api/v1/staging/proposals/{pid}/approve", headers=sales_headers)
    assert r_forbid.status_code == 403

    # Wrong expected_version => 409
    r_conflict = client.post(
        f"/ops/api/v1/staging/proposals/{pid}/approve?expected_version=99",
        headers=po_headers,
    )
    assert r_conflict.status_code == 409

    # Batch approve with spoofed approved_by & Idempotency-Key => server derives STF_PO_1
    idem_headers = {**po_headers, "Idempotency-Key": "IDEM-BATCH-001"}
    r_ok = client.post(
        "/ops/api/v1/staging/approve-batch",
        json={"client_ids": [cid], "approved_by": "SPOOFED_ADMIN"},
        headers=idem_headers,
    )
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["approved_by"] == "STF_PO_1"
    assert body["links_created"] == 1
    link_id = body["results"][0]["link_id"]

    # Idempotent replay returns exact same batch_id
    r_replay = client.post(
        "/ops/api/v1/staging/approve-batch",
        json={"client_ids": [cid], "approved_by": "SPOOFED_ADMIN"},
        headers=idem_headers,
    )
    assert r_replay.status_code == 200
    assert r_replay.json()["batch_id"] == body["batch_id"]

    # Execution tracker aging & provider filter + retry/revoke
    trk = client.get("/ops/api/v1/execution/tracker?provider=SMALLCASE", headers=po_headers)
    assert trk.status_code == 200
    assert trk.json()["total_links"] >= 1
    assert "time_in_state_hours" in trk.json()["links"][0]

    r_retry = client.post(f"/ops/api/v1/execution/{link_id}/retry", headers=po_headers)
    assert r_retry.status_code == 200
    assert r_retry.json()["retried_by"] == "STF_PO_1"

    r_revoke = client.post(f"/ops/api/v1/execution/{link_id}/revoke?reason=Client+paused", headers=po_headers)
    assert r_revoke.status_code == 200
    assert r_revoke.json()["status"] == "REVOKED"


def test_per_row_proposal_reject_and_recon_controlled_codes(staff_setup, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "ops_auth_required", True)
    monkeypatch.setattr(settings, "ops_api_token", "test-secret-token")
    po_headers = {"Authorization": "Bearer test-secret-token", "X-Ops-Staff": "STF_PO_1"}

    pid = "PROP_REJECT_01"
    with session_scope() as session:
        session.query(AdvisoryProposal).filter_by(proposal_id=pid).delete()
        session.add(AdvisoryProposal(
            proposal_id=pid,
            client_id="CL_REBUILD_STG_01",
            model_tier="CORE",
            status="PROPOSED",
            payload={"version": 1, "orders": [{"ticker": "INFY", "action": "BUY", "qty": 2}]},
            hash_signature="b" * 64,
        ))
        ev = ReconciliationEvent(
            client_id="CL_REBUILD_STG_01",
            ticker="TCS",
            event_type="EXTERNAL_BUY_DETECTED",
            ibor_qty=10,
            demat_qty=15,
            delta=5,
            resolution="PENDING",
        )
        session.add(ev)
        session.flush()
        ev_id = ev.id

    r_rej = client.post(
        f"/ops/api/v1/staging/proposals/{pid}/reject?reason=Drift+below+threshold",
        headers=po_headers,
    )
    assert r_rej.status_code == 200
    assert r_rej.json()["status"] == "REJECTED"
    assert r_rej.json()["rejected_by"] == "STF_PO_1"

    # Invalid recon code => 400
    r_bad = client.post(
        f"/ops/api/v1/reconciliation/resolve/{ev_id}?resolution=MAGIC_FIX&resolved_by=SPOOFED",
        headers=po_headers,
    )
    assert r_bad.status_code == 400

    # Valid recon code => server-derived actor
    r_good = client.post(
        f"/ops/api/v1/reconciliation/resolve/{ev_id}?resolution=ISOLATED&resolved_by=SPOOFED",
        headers=po_headers,
    )
    assert r_good.status_code == 200
    assert r_good.json()["resolved_by"] == "STF_PO_1"


def test_maker_checker_approval_enforcement(staff_setup, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "ops_auth_required", True)
    monkeypatch.setattr(settings, "ops_api_token", "test-secret-token")

    comp_headers = {"Authorization": "Bearer test-secret-token", "X-Ops-Staff": "STF_COMP_1"}
    po_headers = {"Authorization": "Bearer test-secret-token", "X-Ops-Staff": "STF_PO_1"}

    r_req = client.post(
        "/ops/api/v1/approvals",
        json={
            "subject_type": "COMPLAINT_CLOSURE",
            "subject_id": "CMP-001",
            "requested_action": "CLOSE_COMPLAINT",
            "reason": "Resolved with client sign-off",
        },
        headers=comp_headers,
    )
    assert r_req.status_code == 200
    apr_id = r_req.json()["approval"]["approval_id"]

    # Same maker tries to approve => 403 dual-control violation
    r_self = client.post(
        f"/ops/api/v1/approvals/{apr_id}/decide",
        json={"decision": "APPROVED"},
        headers=comp_headers,
    )
    assert r_self.status_code == 403
    assert "dual-control" in r_self.json()["detail"].lower()

    # Different checker (PO) approves => 200
    r_ok = client.post(
        f"/ops/api/v1/approvals/{apr_id}/decide",
        json={"decision": "APPROVED", "reason": "Verified evidence"},
        headers=po_headers,
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["status"] == "APPROVED"
    assert r_ok.json()["approval"]["checker_staff_id"] == "STF_PO_1"


def test_complaints_sla_legal_hold_and_disclosure(staff_setup):
    headers = {"X-Ops-Staff": "STF_COMP_1"}
    r_create = client.post(
        "/ops/api/v1/complaints",
        json={
            "client_id": "CL_REBUILD_STG_01",
            "receipt_channel": "SCORES",
            "allegation_category": "UNAUTHORIZED_ADVICE",
            "severity": "HIGH",
            "scores_ref": "SEBI/SCORES/2026/001",
            "legal_hold": True,
        },
        headers=headers,
    )
    assert r_create.status_code == 200
    comp = r_create.json()["complaint"]
    cid = comp["complaint_id"]
    assert comp["regulatory_due_at"] is not None
    assert comp["legal_hold"] is True

    # Cannot close while under legal_hold
    r_hold = client.patch(
        f"/ops/api/v1/complaints/{cid}",
        json={"status": "CLOSED", "resolution_evidence": "Signed settlement"},
        headers=headers,
    )
    assert r_hold.status_code == 409

    # Monthly disclosure export
    r_disc = client.get("/ops/api/v1/complaints/disclosure/monthly")
    assert r_disc.status_code == 200
    assert r_disc.json()["received_during_month"] >= 1


def test_work_management_incidents_360_dlq_and_crm_conversion(staff_setup):
    po_headers = {"X-Ops-Staff": "STF_PO_1"}
    tech_headers = {"X-Ops-Staff": "STF_TECH_1"}
    sales_headers = {"X-Ops-Staff": "STF_SALES_1"}

    with session_scope() as session:
        if not session.query(ClientAccount).filter_by(client_id="CL_REBUILD_STG_01").first():
            session.add(ClientAccount(client_id="CL_REBUILD_STG_01", broker="ZERODHA", last_basket="CORE", pipeline_phase="ACTIVE"))

    # Tasks, Meetings, Service Requests
    assert client.post("/ops/api/v1/tasks", json={"title": "Review KYC", "client_id": "CL_REBUILD_STG_01"}, headers=po_headers).status_code == 200
    assert client.post(
        "/ops/api/v1/meetings",
        json={"title": "Quarterly Review", "client_id": "CL_REBUILD_STG_01", "starts_at": "2026-12-10T11:00:00"},
        headers=po_headers,
    ).status_code == 200
    assert client.post(
        "/ops/api/v1/service-requests",
        json={"type": "NOMINEE_UPDATE", "client_id": "CL_REBUILD_STG_01", "priority": "HIGH"},
        headers=po_headers,
    ).status_code == 200

    # Client notes & interactions
    assert client.post("/ops/api/v1/clients/CL_REBUILD_STG_01/notes", json={"body": "Prefers WhatsApp updates"}, headers=po_headers).status_code == 200
    assert client.post(
        "/ops/api/v1/clients/CL_REBUILD_STG_01/interactions",
        json={"channel": "WHATSAPP", "summary": "Sent Q4 rebalance summary"},
        headers=po_headers,
    ).status_code == 200

    # Client 360 composed endpoint
    r_360 = client.get("/ops/api/v1/clients/CL_REBUILD_STG_01/360", headers=po_headers)
    assert r_360.status_code == 200
    d360 = r_360.json()
    assert d360["account"]["client_id"] == "CL_REBUILD_STG_01"
    assert len(d360["tasks"]) >= 1
    assert len(d360["service_requests"]) >= 1
    assert len(d360["notes"]) >= 1
    assert len(d360["interactions"]) >= 1

    # Incidents lifecycle
    r_inc = client.post(
        "/ops/api/v1/incidents",
        json={"severity": "SEV1", "title": "Smallcase webhook timeout", "affected_integrations": ["SMALLCASE"]},
        headers=tech_headers,
    )
    assert r_inc.status_code == 200
    inc_id = r_inc.json()["incident"]["incident_id"]
    r_ack = client.patch(f"/ops/api/v1/incidents/{inc_id}", json={"status": "ACKNOWLEDGED"}, headers=tech_headers)
    assert r_ack.status_code == 200
    assert r_ack.json()["incident"]["acknowledged_at"] is not None

    # Webhook DLQ & replay
    with session_scope() as session:
        session.add(WebhookEvent(
            event_id="WH-DLQ-001",
            event_source="SMALLCASE",
            event_type="ORDER_FILL",
            client_id="CL_REBUILD_STG_01",
            payload={"order_id": "ORD-1"},
            processing_status="FAILED",
        ))
    r_dlq = client.get("/ops/api/v1/webhooks/dlq")
    assert r_dlq.status_code == 200
    assert r_dlq.json()["count"] >= 1
    r_rep = client.post("/ops/api/v1/webhooks/WH-DLQ-001/replay", headers=tech_headers)
    assert r_rep.status_code == 200
    assert r_rep.json()["status"] == "REPLAY_QUEUED"

    # Queues, scheduler, feeds, tax book, reports
    assert client.get("/ops/api/v1/queues").status_code == 200
    assert client.get("/ops/api/v1/scheduler/jobs").status_code == 200
    assert client.get("/ops/api/v1/feeds/prices").status_code == 200
    r_tax = client.get("/ops/api/v1/tax/book")
    assert r_tax.status_code == 200
    assert "fy_label" in r_tax.json()
    assert "harvest_opportunities" in r_tax.json()

    r_rpt = client.post("/ops/api/v1/reports/generate", json={"client_id": "CL_REBUILD_STG_01", "kind": "PORTFOLIO_REVIEW"}, headers=po_headers)
    assert r_rpt.status_code == 200
    assert r_rpt.json()["status"] == "READY"

    # CRM Lead deduplication & conversion preserving history
    r_l1 = client.post(
        "/ops/api/v1/crm/leads",
        json={"full_name": "Ananya Verma", "email": "Ananya.Verma@Test.IN", "phone": "+91 98111 22334", "notes": "Initial inquiry"},
        headers=sales_headers,
    )
    assert r_l1.status_code == 200
    lead_id = r_l1.json()["lead_id"]

    # Duplicate email/phone deduplicates
    r_l2 = client.post(
        "/ops/api/v1/crm/leads",
        json={"full_name": "Ananya Verma", "email": "ananya.verma@test.in", "phone": "9811122334", "notes": "Follow-up"},
        headers=sales_headers,
    )
    assert r_l2.status_code == 200
    assert r_l2.json()["status"] == "deduplicated"
    assert r_l2.json()["lead_id"] == lead_id

    # Convert lead to client preserving history
    r_conv = client.post(
        f"/ops/api/v1/crm/leads/{lead_id}/convert",
        json={"model_tier": "CORE"},
        headers=sales_headers,
    )
    assert r_conv.status_code == 200
    new_cid = r_conv.json()["client_id"]
    r_new_360 = client.get(f"/ops/api/v1/clients/{new_cid}/360", headers=po_headers)
    assert r_new_360.status_code == 200
    assert len(r_new_360.json()["notes"]) >= 1
