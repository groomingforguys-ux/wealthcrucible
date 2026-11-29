"""
Tests for Ops Console work-management models (P1 data-model foundation)
========================================================================
Creates all tables in a throwaway SQLite DB via Base.metadata.create_all
and round-trips one row per new ops_* table, including column defaults.
"""

from datetime import date, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.db.models import (
    Base,
    OpsApproval,
    OpsAuditLog,
    OpsClientNote,
    OpsComplaint,
    OpsGeneratedReport,
    OpsIncident,
    OpsInteraction,
    OpsMeeting,
    OpsServiceRequest,
    OpsStaff,
    OpsTask,
)


@pytest.fixture()
def session(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/ops_models_test.db")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    with Session() as s:
        yield s
    engine.dispose()


def test_ops_task_round_trip(session):
    task = OpsTask(
        task_id="TSK-TEST-001",
        title="Collect KYC documents",
        description="PAN + Aadhaar + cancelled cheque",
        client_id="CL-TEST-001",
        lead_id="LD-TEST-001",
        assigned_staff_id="STF-TEST-001",
        priority="HIGH",
        status="IN_PROGRESS",
        source="RECON",
        due_date=date(2026, 12, 5),
        created_by="STF-TEST-001",
    )
    session.add(task)
    session.commit()

    row = session.query(OpsTask).filter_by(task_id="TSK-TEST-001").one()
    assert row.title == "Collect KYC documents"
    assert row.description == "PAN + Aadhaar + cancelled cheque"
    assert row.client_id == "CL-TEST-001"
    assert row.lead_id == "LD-TEST-001"
    assert row.assigned_staff_id == "STF-TEST-001"
    assert row.priority == "HIGH"
    assert row.status == "IN_PROGRESS"
    assert row.source == "RECON"
    assert row.due_date == date(2026, 12, 5)
    assert row.created_by == "STF-TEST-001"
    assert row.created_at is not None
    assert row.updated_at is not None
    assert row.completed_at is None


def test_ops_task_defaults(session):
    session.add(OpsTask(task_id="TSK-TEST-002", title="Default check", created_by="SYSTEM"))
    session.commit()

    row = session.query(OpsTask).filter_by(task_id="TSK-TEST-002").one()
    assert row.priority == "MEDIUM"
    assert row.status == "OPEN"
    assert row.source == "DESK"
    assert row.client_id is None
    assert row.due_date is None


def test_ops_meeting_round_trip(session):
    starts = datetime(2026, 12, 1, 10, 30)
    meeting = OpsMeeting(
        meeting_id="MTG-TEST-001",
        client_id="CL-TEST-001",
        title="Quarterly portfolio review",
        starts_at=starts,
        mode="VIRTUAL",
        location_or_link="https://meet.example.com/abc",
        agenda="Drift review, tax harvesting plan",
        created_by="STF-TEST-001",
    )
    session.add(meeting)
    session.commit()

    row = session.query(OpsMeeting).filter_by(meeting_id="MTG-TEST-001").one()
    assert row.client_id == "CL-TEST-001"
    assert row.lead_id is None
    assert row.title == "Quarterly portfolio review"
    assert row.starts_at == starts
    assert row.mode == "VIRTUAL"
    assert row.location_or_link == "https://meet.example.com/abc"
    assert row.agenda == "Drift review, tax harvesting plan"
    assert row.created_at is not None
    assert row.updated_at is not None


def test_ops_meeting_default_mode(session):
    session.add(
        OpsMeeting(meeting_id="MTG-TEST-002", title="Intro call", starts_at=datetime(2026, 12, 2, 15, 0))
    )
    session.commit()

    row = session.query(OpsMeeting).filter_by(meeting_id="MTG-TEST-002").one()
    assert row.mode == "VIRTUAL"


def test_ops_service_request_round_trip(session):
    sla = datetime(2026, 12, 3, 18, 0)
    sr = OpsServiceRequest(
        request_id="SR-TEST-001",
        client_id="CL-TEST-001",
        type="RECON_BREAK",
        status="ASSIGNED",
        priority="HIGH",
        sla_due=sla,
        assigned_staff_id="STF-TEST-001",
        linked_event_id="REC-TEST-001",
        resolution_notes="Investigating delta",
        created_by="SYSTEM",
    )
    session.add(sr)
    session.commit()

    row = session.query(OpsServiceRequest).filter_by(request_id="SR-TEST-001").one()
    assert row.client_id == "CL-TEST-001"
    assert row.type == "RECON_BREAK"
    assert row.status == "ASSIGNED"
    assert row.priority == "HIGH"
    assert row.sla_due == sla
    assert row.assigned_staff_id == "STF-TEST-001"
    assert row.linked_event_id == "REC-TEST-001"
    assert row.resolution_notes == "Investigating delta"
    assert row.created_at is not None
    assert row.updated_at is not None
    assert row.resolved_at is None


def test_ops_service_request_defaults(session):
    session.add(OpsServiceRequest(request_id="SR-TEST-002", type="KYC_DOCS"))
    session.commit()

    row = session.query(OpsServiceRequest).filter_by(request_id="SR-TEST-002").one()
    assert row.status == "OPEN"
    assert row.priority == "MEDIUM"
    assert row.client_id is None


def test_ops_client_note_round_trip(session):
    note = OpsClientNote(
        note_id="NTE-TEST-001",
        client_id="CL-TEST-001",
        staff_id="STF-TEST-001",
        body="Client prefers email over calls; nominee update pending.",
    )
    session.add(note)
    session.commit()

    row = session.query(OpsClientNote).filter_by(note_id="NTE-TEST-001").one()
    assert row.client_id == "CL-TEST-001"
    assert row.staff_id == "STF-TEST-001"
    assert row.body == "Client prefers email over calls; nominee update pending."
    assert row.created_at is not None


def test_ops_generated_report_round_trip(session):
    report = OpsGeneratedReport(
        report_id="RPT-TEST-001",
        client_id="CL-TEST-001",
        kind="PORTFOLIO_REVIEW",
        status="READY",
        storage_path="/reports/RPT-TEST-001.pdf",
        hash_signature="a" * 64,
        generated_by="STF-TEST-001",
        shared_with_client=True,
        completed_at=datetime(2026, 11, 29, 12, 0),
    )
    session.add(report)
    session.commit()

    row = session.query(OpsGeneratedReport).filter_by(report_id="RPT-TEST-001").one()
    assert row.client_id == "CL-TEST-001"
    assert row.kind == "PORTFOLIO_REVIEW"
    assert row.status == "READY"
    assert row.storage_path == "/reports/RPT-TEST-001.pdf"
    assert row.hash_signature == "a" * 64
    assert row.generated_by == "STF-TEST-001"
    assert row.shared_with_client is True
    assert row.created_at is not None
    assert row.completed_at == datetime(2026, 11, 29, 12, 0)


def test_ops_generated_report_defaults(session):
    session.add(
        OpsGeneratedReport(report_id="RPT-TEST-002", client_id="CL-TEST-001", kind="TAX_PLANNING", hash_signature="b" * 64)
    )
    session.commit()

    row = session.query(OpsGeneratedReport).filter_by(report_id="RPT-TEST-002").one()
    assert row.status == "PENDING"
    assert row.shared_with_client is False
    assert row.storage_path is None
    assert row.completed_at is None


def test_ops_complaint_round_trip_and_defaults(session):
    received = datetime(2026, 11, 29, 9, 0)
    due = datetime(2026, 12, 20, 18, 0)
    c = OpsComplaint(
        complaint_id="CMP-TEST-001",
        client_id="CL-TEST-001",
        receipt_channel="SCORES",
        received_at=received,
        regulatory_due_at=due,
        allegation_category="FEE_DISPUTE",
        severity="HIGH",
        compliance_owner_id="STF-COMP-001",
        status="INVESTIGATING",
        scores_ref="SEBIE/MH26/000123",
        investigation_notes="Checking invoice vs advisory agreement.",
        resolution_evidence="Fee ledger attached",
        legal_hold=True,
        monthly_disclosure_included=True,
    )
    session.add(c)
    session.add(OpsComplaint(complaint_id="CMP-TEST-002", allegation_category="SERVICE_DELAY"))
    session.commit()

    row = session.query(OpsComplaint).filter_by(complaint_id="CMP-TEST-001").one()
    assert row.client_id == "CL-TEST-001"
    assert row.receipt_channel == "SCORES"
    assert row.received_at == received
    assert row.regulatory_due_at == due
    assert row.allegation_category == "FEE_DISPUTE"
    assert row.severity == "HIGH"
    assert row.compliance_owner_id == "STF-COMP-001"
    assert row.status == "INVESTIGATING"
    assert row.scores_ref == "SEBIE/MH26/000123"
    assert row.legal_hold is True
    assert row.monthly_disclosure_included is True
    assert row.created_at is not None
    assert row.updated_at is not None

    default_row = session.query(OpsComplaint).filter_by(complaint_id="CMP-TEST-002").one()
    assert default_row.receipt_channel == "DIRECT"
    assert default_row.severity == "MEDIUM"
    assert default_row.status == "OPEN"
    assert default_row.legal_hold is False
    assert default_row.monthly_disclosure_included is False


def test_ops_approval_round_trip_and_defaults(session):
    decided = datetime(2026, 11, 29, 11, 30)
    a = OpsApproval(
        approval_id="APR-TEST-001",
        subject_type="REBALANCE_BATCH",
        subject_id="BATCH-001",
        subject_version=2,
        requested_action="DISPATCH_BATCH",
        maker_staff_id="STF-RIA-001",
        checker_staff_id="STF-PO-001",
        status="APPROVED",
        reason="Drift > 5% threshold",
        evidence={"drift_pct": 5.4},
        payload_hash="c" * 64,
        idempotency_key="idem-apr-001",
        decided_at=decided,
    )
    session.add(a)
    session.add(
        OpsApproval(
            approval_id="APR-TEST-002",
            subject_type="RECON_OVERRIDE",
            subject_id="REC-001",
            requested_action="MARK_RESOLVED",
            maker_staff_id="STF-OPS-001",
            payload_hash="d" * 64,
        )
    )
    session.commit()

    row = session.query(OpsApproval).filter_by(approval_id="APR-TEST-001").one()
    assert row.subject_type == "REBALANCE_BATCH"
    assert row.subject_version == 2
    assert row.maker_staff_id == "STF-RIA-001"
    assert row.checker_staff_id == "STF-PO-001"
    assert row.status == "APPROVED"
    assert row.evidence == {"drift_pct": 5.4}
    assert row.idempotency_key == "idem-apr-001"
    assert row.decided_at == decided
    assert row.created_at is not None

    default_row = session.query(OpsApproval).filter_by(approval_id="APR-TEST-002").one()
    assert default_row.subject_version == 1
    assert default_row.status == "PENDING"
    assert default_row.checker_staff_id is None
    assert default_row.decided_at is None


def test_ops_interaction_round_trip_and_defaults(session):
    occurred = datetime(2026, 11, 29, 10, 15)
    inter = OpsInteraction(
        interaction_id="INT-TEST-001",
        client_id="CL-TEST-001",
        lead_id="LD-TEST-001",
        channel="WHATSAPP",
        direction="INBOUND",
        summary="Client confirmed nominee update form signed.",
        staff_id="STF-OPS-001",
        delivery_status="READ",
        evidence_url="https://vault.example.com/wa/001",
        occurred_at=occurred,
    )
    session.add(inter)
    session.add(
        OpsInteraction(
            interaction_id="INT-TEST-002",
            client_id="CL-TEST-001",
            channel="NOTE",
            summary="Internal follow-up note",
            staff_id="STF-RIA-001",
        )
    )
    session.commit()

    row = session.query(OpsInteraction).filter_by(interaction_id="INT-TEST-001").one()
    assert row.channel == "WHATSAPP"
    assert row.direction == "INBOUND"
    assert row.delivery_status == "READ"
    assert row.evidence_url == "https://vault.example.com/wa/001"
    assert row.occurred_at == occurred
    assert row.created_at is not None

    default_row = session.query(OpsInteraction).filter_by(interaction_id="INT-TEST-002").one()
    assert default_row.direction == "OUTBOUND"
    assert default_row.delivery_status == "SENT"


def test_ops_incident_round_trip_and_defaults(session):
    detected = datetime(2026, 11, 29, 8, 0)
    acked = datetime(2026, 11, 29, 8, 5)
    resolved = datetime(2026, 11, 29, 8, 45)
    inc = OpsIncident(
        incident_id="INC-TEST-001",
        severity="SEV1",
        title="Kite Publisher API 502 spike",
        status="RESOLVED",
        commander_staff_id="STF-TECH-001",
        affected_integrations=["KITE", "WEBHOOK_DLQ"],
        impact_summary="14 rebalance deep-links delayed",
        detected_at=detected,
        acknowledged_at=acked,
        resolved_at=resolved,
        postmortem_notes="Upstream gateway timeout; retry queue drained.",
    )
    session.add(inc)
    session.add(OpsIncident(incident_id="INC-TEST-002", title="AA consent latency"))
    session.commit()

    row = session.query(OpsIncident).filter_by(incident_id="INC-TEST-001").one()
    assert row.severity == "SEV1"
    assert row.status == "RESOLVED"
    assert row.commander_staff_id == "STF-TECH-001"
    assert row.affected_integrations == ["KITE", "WEBHOOK_DLQ"]
    assert row.detected_at == detected
    assert row.acknowledged_at == acked
    assert row.resolved_at == resolved

    default_row = session.query(OpsIncident).filter_by(incident_id="INC-TEST-002").one()
    assert default_row.severity == "SEV2"
    assert default_row.status == "OPEN"


def test_audit_prev_hash_chaining_and_roles(tmp_path):
    import src.db.session as db_session
    from fastapi import HTTPException
    from src.api.ops_auth import (
        CANONICAL_OPS_ROLES,
        ROLE_COMPLIANCE,
        ROLE_OPS_SUPPORT,
        ROLE_PRINCIPAL_OFFICER,
        ROLE_RIA,
        ROLE_SALES,
        ROLE_TECH_ADMIN,
        audit,
        require_role,
    )

    assert CANONICAL_OPS_ROLES == frozenset({
        ROLE_SALES,
        ROLE_RIA,
        ROLE_PRINCIPAL_OFFICER,
        ROLE_OPS_SUPPORT,
        ROLE_COMPLIANCE,
        ROLE_TECH_ADMIN,
    })

    engine = create_engine(f"sqlite:///{tmp_path}/audit_chain.db", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    prev_engine = db_session._engine
    prev_session_local = db_session.SessionLocal
    db_session._engine = engine
    db_session.SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    try:
        audit("STF-1", "LOGIN", request_id="req-001", reason="Shift start")
        audit("STF-2", "APPROVE_BATCH", target_batch_id="B-1", payload={"count": 3}, request_id="req-002", reason="Checked")

        with db_session.session_scope() as s:
            rows = s.query(OpsAuditLog).order_by(OpsAuditLog.id.asc()).all()
            assert len(rows) == 2
            assert rows[0].prev_hash is None
            assert rows[0].request_id == "req-001"
            assert rows[0].reason == "Shift start"
            assert rows[1].prev_hash == rows[0].hash_signature
            assert rows[1].request_id == "req-002"
            assert rows[1].reason == "Checked"
            assert rows[1].hash_signature != rows[0].hash_signature

        # Verify require_role dependency behavior in enforced mode
        dep = require_role(ROLE_COMPLIANCE, ROLE_PRINCIPAL_OFFICER)
        staff_ok = OpsStaff(staff_id="STF-C", name="Comp", email="c@ops.local", role=ROLE_COMPLIANCE, is_active=True)
        staff_bad = OpsStaff(staff_id="STF-S", name="Sales", email="s@ops.local", role=ROLE_SALES, is_active=True)

        # Temporarily simulate enforced auth via monkeypatch-free attribute check on get_settings
        import src.api.ops_auth as ops_auth_mod
        orig_get_settings = ops_auth_mod.get_settings

        class _EnforcedSettings:
            ops_auth_enforced = True

        ops_auth_mod.get_settings = lambda: _EnforcedSettings()
        try:
            assert dep(staff=staff_ok) is staff_ok
            with pytest.raises(HTTPException) as exc:
                dep(staff=staff_bad)
            assert exc.value.status_code == 403
        finally:
            ops_auth_mod.get_settings = orig_get_settings
    finally:
        db_session._engine = prev_engine
        db_session.SessionLocal = prev_session_local
        engine.dispose()
