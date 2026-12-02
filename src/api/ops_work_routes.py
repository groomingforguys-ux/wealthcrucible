"""
Internal Operations Console — Work Management, 360, Grievances, Approvals & Reliability API
===========================================================================================
Mounted under /ops/api/v1. Every route requires ops_staff_dep and mutating
actions derive actor identity from the authenticated staff session and write
to ops_audit_log with prev_hash chaining.
"""

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import date, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import func

from src.api.ops_auth import audit, ops_staff_dep, require_role
from src.config import get_settings
from src.crucible.valuation_engine import value_single_portfolio
from src.db.models import (
    AARecurringConsent,
    AdvisoryProposal,
    ClientAccount,
    ClientTaxLotRow,
    FinancialPlanRow,
    OpsApproval,
    OpsClientNote,
    OpsComplaint,
    OpsGeneratedReport,
    OpsIncident,
    OpsInteraction,
    OpsMeeting,
    OpsServiceRequest,
    OpsStaff,
    OpsTask,
    PriceHistory,
    RebalanceDeepLink,
    ReconciliationEvent,
    SuitabilityAssessment,
    WebhookEvent,
)
from src.db.redis import get_redis_health
from src.db.session import session_scope

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/ops/api/v1",
    tags=["ops-work-management"],
    dependencies=[Depends(ops_staff_dep)],
)


def _iso(dt: datetime | date | None) -> str | None:
    return dt.isoformat() if dt else None


def _actor(staff: OpsStaff | None, fallback: str | None = None, default_dev: str = "DEV_OPS_STAFF") -> str:
    """Derive actor identity from authenticated staff session; never trust spoofable client fields."""
    if staff is not None:
        return staff.staff_id
    if get_settings().ops_auth_enforced:
        raise HTTPException(status_code=403, detail="Authenticated staff identity required")
    return (fallback or "").strip() or default_dev


def _parse_dt(val: str | None) -> datetime | None:
    if not val:
        return None
    try:
        return datetime.fromisoformat(val.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def _parse_date(val: str | None) -> date | None:
    if not val:
        return None
    try:
        return date.fromisoformat(val[:10])
    except ValueError:
        return None


# =============================================================================
# 1. Tasks (/tasks)
# =============================================================================

def _task_dict(t: OpsTask) -> dict[str, Any]:
    return {
        "task_id": t.task_id,
        "title": t.title,
        "description": t.description,
        "client_id": t.client_id,
        "lead_id": t.lead_id,
        "assigned_staff_id": t.assigned_staff_id,
        "priority": t.priority,
        "status": t.status,
        "source": t.source,
        "due_date": _iso(t.due_date),
        "created_by": t.created_by,
        "created_at": _iso(t.created_at),
        "updated_at": _iso(t.updated_at),
        "completed_at": _iso(t.completed_at),
    }


@router.get("/tasks")
def list_tasks(
    status: str | None = None,
    assigned_staff_id: str | None = None,
    client_id: str | None = None,
    lead_id: str | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    with session_scope() as session:
        q = session.query(OpsTask)
        if status and status.upper() != "ALL":
            q = q.filter(OpsTask.status == status.upper())
        if assigned_staff_id:
            q = q.filter(OpsTask.assigned_staff_id == assigned_staff_id)
        if client_id:
            q = q.filter(OpsTask.client_id == client_id)
        if lead_id:
            q = q.filter(OpsTask.lead_id == lead_id)
        rows = q.order_by(OpsTask.created_at.desc()).limit(limit).all()
        return {"count": len(rows), "tasks": [_task_dict(r) for r in rows]}


@router.post("/tasks")
def create_task(
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    title = (payload.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="title is required")
    actor = _actor(staff, payload.get("created_by"))
    task_id = payload.get("task_id") or f"TSK-{uuid.uuid4().hex[:8].upper()}"

    with session_scope() as session:
        task = OpsTask(
            task_id=task_id,
            title=title,
            description=payload.get("description"),
            client_id=payload.get("client_id"),
            lead_id=payload.get("lead_id"),
            assigned_staff_id=payload.get("assigned_staff_id") or actor,
            priority=(payload.get("priority") or "MEDIUM").upper(),
            status=(payload.get("status") or "OPEN").upper(),
            source=(payload.get("source") or "DESK").upper(),
            due_date=_parse_date(payload.get("due_date")),
            created_by=actor,
        )
        session.add(task)
        session.flush()
        out = _task_dict(task)

    audit(actor, "TASK_CREATED", target_client_id=out["client_id"], payload={"task_id": task_id, "title": title})
    return {"status": "created", "task": out}


@router.patch("/tasks/{task_id}")
def update_task(
    task_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    actor = _actor(staff, payload.get("updated_by"))
    with session_scope() as session:
        task = session.query(OpsTask).filter_by(task_id=task_id).one_or_none()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        if "title" in payload and payload["title"]:
            task.title = payload["title"].strip()
        if "description" in payload:
            task.description = payload["description"]
        if "assigned_staff_id" in payload:
            task.assigned_staff_id = payload["assigned_staff_id"]
        if "priority" in payload and payload["priority"]:
            task.priority = payload["priority"].upper()
        if "status" in payload and payload["status"]:
            new_status = payload["status"].upper()
            task.status = new_status
            if new_status == "DONE" and task.completed_at is None:
                task.completed_at = datetime.utcnow()
        if "due_date" in payload:
            task.due_date = _parse_date(payload["due_date"])
        task.updated_at = datetime.utcnow()
        session.flush()
        out = _task_dict(task)

    audit(actor, "TASK_UPDATED", target_client_id=out["client_id"], payload={"task_id": task_id, "status": out["status"]})
    return {"status": "updated", "task": out}


# =============================================================================
# 2. Meetings (/meetings)
# =============================================================================

def _meeting_dict(m: OpsMeeting) -> dict[str, Any]:
    return {
        "meeting_id": m.meeting_id,
        "client_id": m.client_id,
        "lead_id": m.lead_id,
        "title": m.title,
        "starts_at": _iso(m.starts_at),
        "mode": m.mode,
        "location_or_link": m.location_or_link,
        "agenda": m.agenda,
        "created_by": m.created_by,
        "created_at": _iso(m.created_at),
        "updated_at": _iso(m.updated_at),
    }


@router.get("/meetings")
def list_meetings(client_id: str | None = None, lead_id: str | None = None, limit: int = 100) -> dict[str, Any]:
    with session_scope() as session:
        q = session.query(OpsMeeting)
        if client_id:
            q = q.filter(OpsMeeting.client_id == client_id)
        if lead_id:
            q = q.filter(OpsMeeting.lead_id == lead_id)
        rows = q.order_by(OpsMeeting.starts_at.asc()).limit(limit).all()
        return {"count": len(rows), "meetings": [_meeting_dict(r) for r in rows]}


@router.post("/meetings")
def create_meeting(
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    title = (payload.get("title") or "").strip()
    starts_at = _parse_dt(payload.get("starts_at"))
    if not title or not starts_at:
        raise HTTPException(status_code=400, detail="title and valid ISO starts_at are required")
    actor = _actor(staff, payload.get("created_by"))
    meeting_id = payload.get("meeting_id") or f"MTG-{uuid.uuid4().hex[:8].upper()}"

    with session_scope() as session:
        mtg = OpsMeeting(
            meeting_id=meeting_id,
            client_id=payload.get("client_id"),
            lead_id=payload.get("lead_id"),
            title=title,
            starts_at=starts_at,
            mode=(payload.get("mode") or "VIRTUAL").upper(),
            location_or_link=payload.get("location_or_link"),
            agenda=payload.get("agenda"),
            created_by=actor,
        )
        session.add(mtg)
        session.flush()
        out = _meeting_dict(mtg)

    audit(actor, "MEETING_SCHEDULED", target_client_id=out["client_id"], payload={"meeting_id": meeting_id, "title": title})
    return {"status": "created", "meeting": out}


@router.patch("/meetings/{meeting_id}")
def update_meeting(
    meeting_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    actor = _actor(staff, payload.get("updated_by"))
    with session_scope() as session:
        mtg = session.query(OpsMeeting).filter_by(meeting_id=meeting_id).one_or_none()
        if not mtg:
            raise HTTPException(status_code=404, detail="Meeting not found")
        if "title" in payload and payload["title"]:
            mtg.title = payload["title"].strip()
        if "starts_at" in payload and payload["starts_at"]:
            parsed = _parse_dt(payload["starts_at"])
            if not parsed:
                raise HTTPException(status_code=400, detail="Invalid starts_at ISO timestamp")
            mtg.starts_at = parsed
        if "mode" in payload and payload["mode"]:
            mtg.mode = payload["mode"].upper()
        if "location_or_link" in payload:
            mtg.location_or_link = payload["location_or_link"]
        if "agenda" in payload:
            mtg.agenda = payload["agenda"]
        mtg.updated_at = datetime.utcnow()
        session.flush()
        out = _meeting_dict(mtg)

    audit(actor, "MEETING_UPDATED", target_client_id=out["client_id"], payload={"meeting_id": meeting_id})
    return {"status": "updated", "meeting": out}


# =============================================================================
# 3. Service Requests (/service-requests)
# =============================================================================

def _sr_dict(sr: OpsServiceRequest, now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.utcnow()
    sla_breached = bool(
        sr.sla_due and sr.status not in ("RESOLVED", "CLOSED") and now > sr.sla_due
    )
    return {
        "request_id": sr.request_id,
        "client_id": sr.client_id,
        "lead_id": sr.lead_id,
        "type": sr.type,
        "status": sr.status,
        "priority": sr.priority,
        "sla_due": _iso(sr.sla_due),
        "sla_breached": sla_breached,
        "assigned_staff_id": sr.assigned_staff_id,
        "linked_event_id": sr.linked_event_id,
        "resolution_notes": sr.resolution_notes,
        "created_by": sr.created_by,
        "created_at": _iso(sr.created_at),
        "updated_at": _iso(sr.updated_at),
        "resolved_at": _iso(sr.resolved_at),
    }


@router.get("/service-requests")
def list_service_requests(
    status: str | None = None,
    client_id: str | None = None,
    assigned_staff_id: str | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    now = datetime.utcnow()
    with session_scope() as session:
        q = session.query(OpsServiceRequest)
        if status and status.upper() != "ALL":
            q = q.filter(OpsServiceRequest.status == status.upper())
        if client_id:
            q = q.filter(OpsServiceRequest.client_id == client_id)
        if assigned_staff_id:
            q = q.filter(OpsServiceRequest.assigned_staff_id == assigned_staff_id)
        rows = q.order_by(OpsServiceRequest.created_at.desc()).limit(limit).all()
        return {"count": len(rows), "service_requests": [_sr_dict(r, now) for r in rows]}


@router.post("/service-requests")
def create_service_request(
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    sr_type = (payload.get("type") or "").strip().upper()
    if not sr_type:
        raise HTTPException(status_code=400, detail="type is required")
    actor = _actor(staff, payload.get("created_by"))
    req_id = payload.get("request_id") or f"SR-{uuid.uuid4().hex[:8].upper()}"
    priority = (payload.get("priority") or "MEDIUM").upper()
    default_hours = 24 if priority == "HIGH" else 72
    sla_due = _parse_dt(payload.get("sla_due")) or (datetime.utcnow() + timedelta(hours=default_hours))

    with session_scope() as session:
        sr = OpsServiceRequest(
            request_id=req_id,
            client_id=payload.get("client_id"),
            lead_id=payload.get("lead_id"),
            type=sr_type,
            status=(payload.get("status") or "OPEN").upper(),
            priority=priority,
            sla_due=sla_due,
            assigned_staff_id=payload.get("assigned_staff_id"),
            linked_event_id=payload.get("linked_event_id"),
            resolution_notes=payload.get("resolution_notes"),
            created_by=actor,
        )
        session.add(sr)
        session.flush()
        out = _sr_dict(sr)

    audit(actor, "SERVICE_REQUEST_CREATED", target_client_id=out["client_id"], payload={"request_id": req_id, "type": sr_type})
    return {"status": "created", "service_request": out}


@router.patch("/service-requests/{request_id}")
def update_service_request(
    request_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    actor = _actor(staff, payload.get("updated_by"))
    with session_scope() as session:
        sr = session.query(OpsServiceRequest).filter_by(request_id=request_id).one_or_none()
        if not sr:
            raise HTTPException(status_code=404, detail="Service request not found")
        if "status" in payload and payload["status"]:
            new_status = payload["status"].upper()
            sr.status = new_status
            if new_status in ("RESOLVED", "CLOSED") and sr.resolved_at is None:
                sr.resolved_at = datetime.utcnow()
        if "priority" in payload and payload["priority"]:
            sr.priority = payload["priority"].upper()
        if "assigned_staff_id" in payload:
            sr.assigned_staff_id = payload["assigned_staff_id"]
        if "resolution_notes" in payload:
            sr.resolution_notes = payload["resolution_notes"]
        sr.updated_at = datetime.utcnow()
        session.flush()
        out = _sr_dict(sr)

    audit(actor, "SERVICE_REQUEST_UPDATED", target_client_id=out["client_id"], payload={"request_id": request_id, "status": out["status"]})
    return {"status": "updated", "service_request": out}


# =============================================================================
# 4. Regulatory Complaints (/complaints) — Separate from Service Requests
# =============================================================================

SEBI_SCORES_SLA_DAYS = 21


def _complaint_dict(c: OpsComplaint, now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.utcnow()
    sla_breached = bool(
        c.regulatory_due_at and c.status not in ("RESOLVED", "CLOSED") and now > c.regulatory_due_at
    )
    days_remaining = (
        round((c.regulatory_due_at - now).total_seconds() / 86400.0, 1)
        if c.regulatory_due_at
        else None
    )
    return {
        "complaint_id": c.complaint_id,
        "client_id": c.client_id,
        "receipt_channel": c.receipt_channel,
        "received_at": _iso(c.received_at),
        "regulatory_due_at": _iso(c.regulatory_due_at),
        "days_remaining": days_remaining,
        "sla_breached": sla_breached,
        "allegation_category": c.allegation_category,
        "severity": c.severity,
        "compliance_owner_id": c.compliance_owner_id,
        "status": c.status,
        "scores_ref": c.scores_ref,
        "investigation_notes": c.investigation_notes,
        "resolution_evidence": c.resolution_evidence,
        "legal_hold": bool(c.legal_hold),
        "monthly_disclosure_included": bool(c.monthly_disclosure_included),
        "created_at": _iso(c.created_at),
        "updated_at": _iso(c.updated_at),
        "resolved_at": _iso(c.resolved_at),
    }


@router.get("/complaints")
def list_complaints(
    status: str | None = None,
    receipt_channel: str | None = None,
    client_id: str | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    now = datetime.utcnow()
    with session_scope() as session:
        q = session.query(OpsComplaint)
        if status and status.upper() != "ALL":
            q = q.filter(OpsComplaint.status == status.upper())
        if receipt_channel and receipt_channel.upper() != "ALL":
            q = q.filter(OpsComplaint.receipt_channel == receipt_channel.upper())
        if client_id:
            q = q.filter(OpsComplaint.client_id == client_id)
        rows = q.order_by(OpsComplaint.received_at.desc()).limit(limit).all()
        return {"count": len(rows), "complaints": [_complaint_dict(r, now) for r in rows]}


@router.post("/complaints")
def create_complaint(
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(require_role("COMPLIANCE", "PRINCIPAL_OFFICER", "OPS_SUPPORT", "RIA")),
) -> dict[str, Any]:
    category = (payload.get("allegation_category") or "").strip()
    if not category:
        raise HTTPException(status_code=400, detail="allegation_category is required")
    actor = _actor(staff, payload.get("created_by"))
    cid = payload.get("complaint_id") or f"CMP-{uuid.uuid4().hex[:8].upper()}"
    received_at = _parse_dt(payload.get("received_at")) or datetime.utcnow()
    reg_due = _parse_dt(payload.get("regulatory_due_at")) or (received_at + timedelta(days=SEBI_SCORES_SLA_DAYS))

    with session_scope() as session:
        comp = OpsComplaint(
            complaint_id=cid,
            client_id=payload.get("client_id"),
            receipt_channel=(payload.get("receipt_channel") or "DIRECT").upper(),
            received_at=received_at,
            regulatory_due_at=reg_due,
            allegation_category=category,
            severity=(payload.get("severity") or "MEDIUM").upper(),
            compliance_owner_id=payload.get("compliance_owner_id") or actor,
            status=(payload.get("status") or "OPEN").upper(),
            scores_ref=payload.get("scores_ref"),
            investigation_notes=payload.get("investigation_notes"),
            resolution_evidence=payload.get("resolution_evidence"),
            legal_hold=bool(payload.get("legal_hold", False)),
            monthly_disclosure_included=bool(payload.get("monthly_disclosure_included", True)),
        )
        session.add(comp)
        session.flush()
        out = _complaint_dict(comp)

    audit(actor, "COMPLAINT_REGISTERED", target_client_id=out["client_id"], payload={"complaint_id": cid, "category": category})
    return {"status": "created", "complaint": out}


@router.patch("/complaints/{complaint_id}")
def update_complaint(
    complaint_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(require_role("COMPLIANCE", "PRINCIPAL_OFFICER")),
) -> dict[str, Any]:
    actor = _actor(staff, payload.get("updated_by"))
    with session_scope() as session:
        comp = session.query(OpsComplaint).filter_by(complaint_id=complaint_id).one_or_none()
        if not comp:
            raise HTTPException(status_code=404, detail="Complaint not found")

        new_status = payload.get("status", comp.status).upper() if payload.get("status") else comp.status
        if new_status in ("RESOLVED", "CLOSED"):
            if comp.legal_hold and not payload.get("legal_hold_override"):
                raise HTTPException(
                    status_code=409,
                    detail="Complaint is under legal_hold and cannot be resolved/closed without legal_hold_override",
                )
            evidence = payload.get("resolution_evidence") or comp.resolution_evidence
            if not evidence:
                raise HTTPException(
                    status_code=400,
                    detail="resolution_evidence is required to resolve or close a regulatory complaint",
                )
            comp.resolution_evidence = evidence
            if comp.resolved_at is None:
                comp.resolved_at = datetime.utcnow()

        comp.status = new_status
        for field in ("severity", "compliance_owner_id", "scores_ref", "investigation_notes"):
            if field in payload and payload[field] is not None:
                setattr(comp, field, payload[field].upper() if field == "severity" else payload[field])
        if "legal_hold" in payload:
            comp.legal_hold = bool(payload["legal_hold"])
        if "monthly_disclosure_included" in payload:
            comp.monthly_disclosure_included = bool(payload["monthly_disclosure_included"])
        comp.updated_at = datetime.utcnow()
        session.flush()
        out = _complaint_dict(comp)

    audit(actor, "COMPLAINT_UPDATED", target_client_id=out["client_id"], payload={"complaint_id": complaint_id, "status": out["status"]})
    return {"status": "updated", "complaint": out}


@router.get("/complaints/disclosure/monthly")
def export_monthly_complaint_disclosure(
    year: int | None = None,
    month: int | None = None,
) -> dict[str, Any]:
    """SEBI Reg 21 monthly investor-grievance disclosure summary."""
    now = datetime.utcnow()
    y = year or now.year
    m = month or now.month
    period_start = datetime(y, m, 1)
    period_end = datetime(y + 1, 1, 1) if m == 12 else datetime(y, m + 1, 1)

    with session_scope() as session:
        all_rows = session.query(OpsComplaint).filter(OpsComplaint.monthly_disclosure_included.is_(True)).all()
        pending_start = sum(1 for c in all_rows if c.received_at < period_start and (c.resolved_at is None or c.resolved_at >= period_start))
        received = sum(1 for c in all_rows if period_start <= c.received_at < period_end)
        resolved = sum(1 for c in all_rows if c.resolved_at and period_start <= c.resolved_at < period_end)
        pending_end = sum(1 for c in all_rows if c.received_at < period_end and (c.resolved_at is None or c.resolved_at >= period_end))
        by_channel: dict[str, int] = {}
        for c in all_rows:
            if period_start <= c.received_at < period_end:
                by_channel[c.receipt_channel] = by_channel.get(c.receipt_channel, 0) + 1

    return {
        "period": f"{y:04d}-{m:02d}",
        "pending_at_beginning": pending_start,
        "received_during_month": received,
        "resolved_during_month": resolved,
        "pending_at_end": pending_end,
        "by_channel": by_channel,
        "generated_at": now.isoformat(),
    }


# =============================================================================
# 5. Incidents (/incidents)
# =============================================================================

def _incident_dict(inc: OpsIncident) -> dict[str, Any]:
    return {
        "incident_id": inc.incident_id,
        "severity": inc.severity,
        "title": inc.title,
        "status": inc.status,
        "commander_staff_id": inc.commander_staff_id,
        "affected_integrations": inc.affected_integrations or [],
        "impact_summary": inc.impact_summary,
        "detected_at": _iso(inc.detected_at),
        "acknowledged_at": _iso(inc.acknowledged_at),
        "resolved_at": _iso(inc.resolved_at),
        "postmortem_notes": inc.postmortem_notes,
    }


@router.get("/incidents")
def list_incidents(status: str | None = None, severity: str | None = None, limit: int = 100) -> dict[str, Any]:
    with session_scope() as session:
        q = session.query(OpsIncident)
        if status and status.upper() != "ALL":
            q = q.filter(OpsIncident.status == status.upper())
        if severity and severity.upper() != "ALL":
            q = q.filter(OpsIncident.severity == severity.upper())
        rows = q.order_by(OpsIncident.detected_at.desc()).limit(limit).all()
        return {"count": len(rows), "incidents": [_incident_dict(r) for r in rows]}


@router.post("/incidents")
def create_incident(
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(require_role("TECH_ADMIN", "PRINCIPAL_OFFICER", "OPS_SUPPORT")),
) -> dict[str, Any]:
    title = (payload.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=400, detail="title is required")
    actor = _actor(staff, payload.get("commander_staff_id"))
    inc_id = payload.get("incident_id") or f"INC-{uuid.uuid4().hex[:8].upper()}"

    with session_scope() as session:
        inc = OpsIncident(
            incident_id=inc_id,
            severity=(payload.get("severity") or "SEV2").upper(),
            title=title,
            status=(payload.get("status") or "OPEN").upper(),
            commander_staff_id=payload.get("commander_staff_id") or actor,
            affected_integrations=payload.get("affected_integrations") or [],
            impact_summary=payload.get("impact_summary"),
            postmortem_notes=payload.get("postmortem_notes"),
        )
        session.add(inc)
        session.flush()
        out = _incident_dict(inc)

    audit(actor, "INCIDENT_OPENED", payload={"incident_id": inc_id, "severity": out["severity"], "title": title})
    return {"status": "created", "incident": out}


@router.patch("/incidents/{incident_id}")
def update_incident(
    incident_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(require_role("TECH_ADMIN", "PRINCIPAL_OFFICER", "OPS_SUPPORT")),
) -> dict[str, Any]:
    actor = _actor(staff, payload.get("updated_by"))
    now = datetime.utcnow()
    with session_scope() as session:
        inc = session.query(OpsIncident).filter_by(incident_id=incident_id).one_or_none()
        if not inc:
            raise HTTPException(status_code=404, detail="Incident not found")
        if "status" in payload and payload["status"]:
            new_st = payload["status"].upper()
            inc.status = new_st
            if new_st == "ACKNOWLEDGED" and inc.acknowledged_at is None:
                inc.acknowledged_at = now
            if new_st in ("RESOLVED", "CLOSED") and inc.resolved_at is None:
                inc.resolved_at = now
        for field in ("severity", "title", "commander_staff_id", "affected_integrations", "impact_summary", "postmortem_notes"):
            if field in payload and payload[field] is not None:
                setattr(inc, field, payload[field].upper() if field == "severity" else payload[field])
        session.flush()
        out = _incident_dict(inc)

    audit(actor, "INCIDENT_UPDATED", payload={"incident_id": incident_id, "status": out["status"]})
    return {"status": "updated", "incident": out}


# =============================================================================
# 6. Client 360, Notes & Interactions
# =============================================================================

@router.get("/clients/{client_id}/360")
def get_client_360(
    client_id: str,
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    """Composed Client 360 view across account, IBOR, lots, proposals, deep-links, recon, suitability, plan, work & comms."""
    with session_scope() as session:
        account = session.query(ClientAccount).filter_by(client_id=client_id).one_or_none()
        if not account:
            raise HTTPException(status_code=404, detail=f"Client {client_id} not found")

        account_data = {
            "client_id": account.client_id,
            "broker": account.broker,
            "capital_band": account.capital_band,
            "last_risk_profile": account.last_risk_profile,
            "last_basket": account.last_basket,
            "pipeline_phase": account.pipeline_phase,
            "ltcg_exemption_used": account.ltcg_exemption_used or 0.0,
            "ltcg_exemption_remaining": max(0.0, 125_000.0 - (account.ltcg_exemption_used or 0.0)),
            "ltcg_exemption_fy": account.ltcg_exemption_fy,
            "created_at": _iso(account.created_at),
            "updated_at": _iso(account.updated_at),
        }

        lots = [
            {
                "lot_id": l.lot_id,
                "ticker": l.ticker,
                "quantity": l.quantity,
                "purchase_price": l.purchase_price,
                "purchase_date": _iso(l.purchase_date),
                "source": l.source,
                "is_exhausted": l.is_exhausted,
            }
            for l in session.query(ClientTaxLotRow).filter_by(client_id=client_id).order_by(ClientTaxLotRow.purchase_date.asc()).all()
        ]
        proposals = [
            {
                "proposal_id": p.proposal_id,
                "model_tier": p.model_tier,
                "status": p.status,
                "created_at": _iso(p.created_at),
                "orders_count": len((p.payload or {}).get("orders", [])),
            }
            for p in session.query(AdvisoryProposal).filter_by(client_id=client_id).order_by(AdvisoryProposal.created_at.desc()).limit(25).all()
        ]
        deep_links = [
            {
                "link_id": dl.link_id,
                "proposal_id": dl.proposal_id,
                "state": dl.state,
                "gateway": dl.gateway_provider,
                "short_url": dl.short_url,
                "approved_at": _iso(dl.approved_at),
                "executed_at": _iso(dl.executed_at),
            }
            for dl in session.query(RebalanceDeepLink).filter_by(client_id=client_id).order_by(RebalanceDeepLink.approved_at.desc()).limit(25).all()
        ]
        recon = [
            {
                "id": r.id,
                "ticker": r.ticker,
                "event_type": r.event_type,
                "delta": r.delta,
                "resolution": r.resolution,
                "detected_at": _iso(r.detected_at),
            }
            for r in session.query(ReconciliationEvent).filter_by(client_id=client_id).order_by(ReconciliationEvent.detected_at.desc()).limit(25).all()
        ]
        suitability_row = session.query(SuitabilityAssessment).filter_by(client_id=client_id).order_by(SuitabilityAssessment.assessed_at.desc()).first()
        suitability = (
            {
                "id": suitability_row.id,
                "risk_profile": suitability_row.risk_profile,
                "assigned_basket": suitability_row.assigned_basket,
                "capacity_score": suitability_row.capacity_score,
                "tolerance_score": suitability_row.tolerance_score,
                "review_due_on": _iso(suitability_row.review_due_on),
                "assessed_at": _iso(suitability_row.assessed_at),
            }
            if suitability_row
            else None
        )
        plan_row = session.query(FinancialPlanRow).filter_by(client_id=client_id).order_by(FinancialPlanRow.created_at.desc()).first()
        financial_plan = (
            {"id": plan_row.id, "payload": plan_row.payload, "created_at": _iso(plan_row.created_at)}
            if plan_row
            else None
        )
        tasks = [_task_dict(t) for t in session.query(OpsTask).filter_by(client_id=client_id).order_by(OpsTask.created_at.desc()).all()]
        service_requests = [_sr_dict(sr) for sr in session.query(OpsServiceRequest).filter_by(client_id=client_id).order_by(OpsServiceRequest.created_at.desc()).all()]
        complaints = [_complaint_dict(c) for c in session.query(OpsComplaint).filter_by(client_id=client_id).order_by(OpsComplaint.received_at.desc()).all()]
        interactions = [
            {
                "interaction_id": i.interaction_id,
                "channel": i.channel,
                "direction": i.direction,
                "summary": i.summary,
                "staff_id": i.staff_id,
                "delivery_status": i.delivery_status,
                "occurred_at": _iso(i.occurred_at),
            }
            for i in session.query(OpsInteraction).filter_by(client_id=client_id).order_by(OpsInteraction.occurred_at.desc()).all()
        ]
        notes = [
            {
                "note_id": n.note_id,
                "staff_id": n.staff_id,
                "body": n.body,
                "created_at": _iso(n.created_at),
            }
            for n in session.query(OpsClientNote).filter_by(client_id=client_id).order_by(OpsClientNote.created_at.desc()).all()
        ]

    portfolio = value_single_portfolio(client_id)

    if staff is not None:
        audit(
            staff.staff_id,
            "CLIENT_DATA_VIEWED",
            target_client_id=client_id,
            payload={"endpoint": f"GET /ops/api/v1/clients/{client_id}/360"},
        )

    return {
        "client_id": client_id,
        "account": account_data,
        "portfolio": portfolio,
        "lots": lots,
        "proposals": proposals,
        "deep_links": deep_links,
        "reconciliation_events": recon,
        "suitability": suitability,
        "financial_plan": financial_plan,
        "tasks": tasks,
        "service_requests": service_requests,
        "complaints": complaints,
        "interactions": interactions,
        "notes": notes,
    }


@router.get("/clients/{client_id}/notes")
def list_client_notes(client_id: str) -> dict[str, Any]:
    with session_scope() as session:
        rows = session.query(OpsClientNote).filter_by(client_id=client_id).order_by(OpsClientNote.created_at.desc()).all()
        return {
            "count": len(rows),
            "notes": [
                {"note_id": n.note_id, "client_id": n.client_id, "staff_id": n.staff_id, "body": n.body, "created_at": _iso(n.created_at)}
                for n in rows
            ],
        }


@router.post("/clients/{client_id}/notes")
def create_client_note(
    client_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    body = (payload.get("body") or "").strip()
    if not body:
        raise HTTPException(status_code=400, detail="body is required")
    actor = _actor(staff, payload.get("staff_id"))
    note_id = f"NT-{uuid.uuid4().hex[:8].upper()}"
    with session_scope() as session:
        note = OpsClientNote(note_id=note_id, client_id=client_id, staff_id=actor, body=body)
        session.add(note)
        session.flush()
        out = {"note_id": note.note_id, "client_id": client_id, "staff_id": actor, "body": body, "created_at": _iso(note.created_at)}

    audit(actor, "CLIENT_NOTE_ADDED", target_client_id=client_id, payload={"note_id": note_id})
    return {"status": "created", "note": out}


@router.get("/clients/{client_id}/interactions")
def list_client_interactions(client_id: str) -> dict[str, Any]:
    with session_scope() as session:
        rows = session.query(OpsInteraction).filter_by(client_id=client_id).order_by(OpsInteraction.occurred_at.desc()).all()
        return {
            "count": len(rows),
            "interactions": [
                {
                    "interaction_id": i.interaction_id,
                    "client_id": i.client_id,
                    "lead_id": i.lead_id,
                    "channel": i.channel,
                    "direction": i.direction,
                    "summary": i.summary,
                    "staff_id": i.staff_id,
                    "delivery_status": i.delivery_status,
                    "evidence_url": i.evidence_url,
                    "occurred_at": _iso(i.occurred_at),
                }
                for i in rows
            ],
        }


@router.post("/clients/{client_id}/interactions")
def create_client_interaction(
    client_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    summary = (payload.get("summary") or "").strip()
    channel = (payload.get("channel") or "CALL").upper()
    if not summary:
        raise HTTPException(status_code=400, detail="summary is required")
    actor = _actor(staff, payload.get("staff_id"))
    int_id = f"INT-{uuid.uuid4().hex[:8].upper()}"

    with session_scope() as session:
        row = OpsInteraction(
            interaction_id=int_id,
            client_id=client_id,
            lead_id=payload.get("lead_id"),
            channel=channel,
            direction=(payload.get("direction") or "OUTBOUND").upper(),
            summary=summary,
            staff_id=actor,
            delivery_status=payload.get("delivery_status") or "LOGGED",
            evidence_url=payload.get("evidence_url"),
            occurred_at=_parse_dt(payload.get("occurred_at")) or datetime.utcnow(),
        )
        session.add(row)
        session.flush()
        out = {
            "interaction_id": row.interaction_id,
            "client_id": client_id,
            "channel": row.channel,
            "direction": row.direction,
            "summary": row.summary,
            "staff_id": actor,
            "occurred_at": _iso(row.occurred_at),
        }

    audit(actor, "CLIENT_INTERACTION_LOGGED", target_client_id=client_id, payload={"interaction_id": int_id, "channel": channel})
    return {"status": "created", "interaction": out}


# =============================================================================
# 7. Dual-Control Maker/Checker Approvals (/approvals)
# =============================================================================

def _approval_dict(a: OpsApproval) -> dict[str, Any]:
    return {
        "approval_id": a.approval_id,
        "subject_type": a.subject_type,
        "subject_id": a.subject_id,
        "subject_version": a.subject_version,
        "requested_action": a.requested_action,
        "maker_staff_id": a.maker_staff_id,
        "checker_staff_id": a.checker_staff_id,
        "status": a.status,
        "reason": a.reason,
        "evidence": a.evidence,
        "payload_hash": a.payload_hash,
        "idempotency_key": a.idempotency_key,
        "decided_at": _iso(a.decided_at),
        "created_at": _iso(a.created_at),
    }


@router.get("/approvals")
def list_approvals(status: str | None = None, limit: int = 100) -> dict[str, Any]:
    with session_scope() as session:
        q = session.query(OpsApproval)
        if status and status.upper() != "ALL":
            q = q.filter(OpsApproval.status == status.upper())
        rows = q.order_by(OpsApproval.created_at.desc()).limit(limit).all()
        return {"count": len(rows), "approvals": [_approval_dict(r) for r in rows]}


@router.post("/approvals")
def create_approval_request(
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    subject_type = (payload.get("subject_type") or "").strip().upper()
    subject_id = (payload.get("subject_id") or "").strip()
    requested_action = (payload.get("requested_action") or "").strip().upper()
    if not subject_type or not subject_id or not requested_action:
        raise HTTPException(status_code=400, detail="subject_type, subject_id, and requested_action are required")

    maker = _actor(staff, payload.get("maker_staff_id"))
    idem_key = payload.get("idempotency_key")
    if idem_key:
        with session_scope() as session:
            existing = session.query(OpsApproval).filter_by(idempotency_key=idem_key).one_or_none()
            if existing:
                return {"status": "idempotent_replay", "approval": _approval_dict(existing)}

    approval_id = f"APR-{uuid.uuid4().hex[:8].upper()}"
    canonical = json.dumps(
        {"subject_type": subject_type, "subject_id": subject_id, "requested_action": requested_action, "evidence": payload.get("evidence")},
        sort_keys=True,
        default=str,
    )
    payload_hash = hashlib.sha256(canonical.encode()).hexdigest()

    with session_scope() as session:
        row = OpsApproval(
            approval_id=approval_id,
            subject_type=subject_type,
            subject_id=subject_id,
            subject_version=int(payload.get("subject_version") or 1),
            requested_action=requested_action,
            maker_staff_id=maker,
            status="PENDING",
            reason=payload.get("reason"),
            evidence=payload.get("evidence"),
            payload_hash=payload_hash,
            idempotency_key=idem_key,
        )
        session.add(row)
        session.flush()
        out = _approval_dict(row)

    audit(maker, "APPROVAL_REQUESTED", payload={"approval_id": approval_id, "subject_type": subject_type, "subject_id": subject_id})
    return {"status": "created", "approval": out}


@router.post("/approvals/{approval_id}/decide")
def decide_approval(
    approval_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(require_role("PRINCIPAL_OFFICER", "COMPLIANCE", "RIA")),
) -> dict[str, Any]:
    decision = (payload.get("decision") or "").strip().upper()
    if decision not in ("APPROVED", "REJECTED"):
        raise HTTPException(status_code=400, detail="decision must be APPROVED or REJECTED")

    checker = _actor(staff, payload.get("checker_staff_id"), "DEV_CHECKER")

    with session_scope() as session:
        row = session.query(OpsApproval).filter_by(approval_id=approval_id).one_or_none()
        if not row:
            raise HTTPException(status_code=404, detail="Approval request not found")
        if row.status != "PENDING":
            raise HTTPException(status_code=409, detail=f"Approval is already {row.status}")
        if checker == row.maker_staff_id:
            raise HTTPException(
                status_code=403,
                detail="Maker cannot approve or reject their own request (dual-control violation).",
            )
        row.checker_staff_id = checker
        row.status = decision
        if payload.get("reason"):
            row.reason = payload["reason"]
        row.decided_at = datetime.utcnow()
        session.flush()
        out = _approval_dict(row)

    audit(checker, f"APPROVAL_{decision}", payload={"approval_id": approval_id, "maker": out["maker_staff_id"]}, reason=payload.get("reason"))
    return {"status": decision, "approval": out}


# =============================================================================
# 8. Compliance Alerts, Queues, Webhooks DLQ, Scheduler, Feeds & Reports
# =============================================================================

@router.get("/compliance/alerts")
def get_compliance_alerts() -> dict[str, Any]:
    """Live compliance alerts derived strictly from real DB records (zero synthetic alerts)."""
    now = datetime.utcnow()
    alerts: list[dict[str, Any]] = []
    with session_scope() as session:
        overdue_complaints = (
            session.query(OpsComplaint)
            .filter(OpsComplaint.status.notin_(["RESOLVED", "CLOSED"]))
            .filter(OpsComplaint.regulatory_due_at < now)
            .all()
        )
        for c in overdue_complaints:
            alerts.append({
                "alert_type": "COMPLAINT_SLA_BREACH",
                "severity": "CRITICAL",
                "subject_id": c.complaint_id,
                "client_id": c.client_id,
                "message": f"Complaint {c.complaint_id} ({c.allegation_category}) breached SEBI SLA",
                "due_at": _iso(c.regulatory_due_at),
            })

        expiring_aa = (
            session.query(AARecurringConsent)
            .filter_by(is_active=True)
            .filter(AARecurringConsent.consent_expires_at <= now + timedelta(days=14))
            .all()
        )
        for aa in expiring_aa:
            alerts.append({
                "alert_type": "AA_CONSENT_EXPIRING",
                "severity": "HIGH",
                "subject_id": aa.consent_handle_id,
                "client_id": aa.client_id,
                "message": f"AA recurring consent expiring for {aa.client_id}",
                "due_at": _iso(aa.consent_expires_at),
            })

        pending_recon = session.query(ReconciliationEvent).filter_by(resolution="PENDING").count()
        if pending_recon > 0:
            alerts.append({
                "alert_type": "RECON_BREAKS_PENDING",
                "severity": "HIGH" if pending_recon >= 5 else "MEDIUM",
                "subject_id": "RECON_QUEUE",
                "client_id": None,
                "message": f"{pending_recon} IBOR-vs-Demat reconciliation break(s) pending resolution",
                "due_at": None,
            })

        pending_approvals = session.query(OpsApproval).filter_by(status="PENDING").count()
        if pending_approvals > 0:
            alerts.append({
                "alert_type": "APPROVALS_PENDING",
                "severity": "MEDIUM",
                "subject_id": "APPROVAL_QUEUE",
                "client_id": None,
                "message": f"{pending_approvals} dual-control approval request(s) awaiting checker sign-off",
                "due_at": None,
            })

    return {"count": len(alerts), "alerts": alerts, "as_of": now.isoformat()}


@router.get("/queues")
def get_queue_health() -> dict[str, Any]:
    """Celery & Redis queue health check."""
    redis_health = get_redis_health()
    return {
        "redis": redis_health,
        "queues": [
            {"name": "default", "status": "HEALTHY" if redis_health.get("ok") else "UNAVAILABLE"},
            {"name": "aa_reconciliation", "status": "HEALTHY" if redis_health.get("ok") else "UNAVAILABLE"},
        ],
        "checked_at": datetime.utcnow().isoformat(),
    }


@router.get("/webhooks/dlq")
def get_webhook_dlq(limit: int = 50) -> dict[str, Any]:
    """List failed or dead-lettered webhook events."""
    with session_scope() as session:
        rows = (
            session.query(WebhookEvent)
            .filter(WebhookEvent.processing_status.in_(["FAILED", "DLQ", "ERROR"]))
            .order_by(WebhookEvent.created_at.desc())
            .limit(limit)
            .all()
        )
        return {
            "count": len(rows),
            "events": [
                {
                    "event_id": w.event_id,
                    "event_source": w.event_source,
                    "event_type": w.event_type,
                    "client_id": w.client_id,
                    "processing_status": w.processing_status,
                    "payload": w.payload,
                    "created_at": _iso(w.created_at),
                }
                for w in rows
            ],
        }


@router.post("/webhooks/{event_id}/replay")
def replay_webhook_event(
    event_id: str,
    staff: OpsStaff | None = Depends(require_role("TECH_ADMIN", "OPS_SUPPORT", "PRINCIPAL_OFFICER")),
) -> dict[str, Any]:
    """Mark a failed/DLQ webhook event for replay."""
    actor = _actor(staff)
    with session_scope() as session:
        ev = session.query(WebhookEvent).filter_by(event_id=event_id).one_or_none()
        if not ev:
            raise HTTPException(status_code=404, detail="Webhook event not found")
        ev.processing_status = "REPLAY_QUEUED"
        ev.processed_at = datetime.utcnow()
        client_id = ev.client_id

    audit(actor, "WEBHOOK_REPLAYED", target_client_id=client_id, payload={"event_id": event_id})
    return {"status": "REPLAY_QUEUED", "event_id": event_id, "replayed_by": actor}


@router.get("/scheduler/jobs")
def get_scheduler_jobs() -> dict[str, Any]:
    """List configured Celery Beat scheduled jobs."""
    try:
        from src.workers.celery_app import app as celery_app
        beat = getattr(celery_app.conf, "beat_schedule", {}) or {}
        jobs = [
            {
                "name": name,
                "task": cfg.get("task"),
                "schedule": str(cfg.get("schedule")),
                "queue": (cfg.get("options") or {}).get("queue", "default"),
            }
            for name, cfg in beat.items()
        ]
        return {"count": len(jobs), "jobs": jobs}
    except Exception as exc:
        return {"count": 0, "jobs": [], "status": "UNAVAILABLE", "error": str(exc)}


@router.get("/feeds/prices")
def get_price_feed_status() -> dict[str, Any]:
    """Check latest PriceHistory / Bhavcopy feed freshness."""
    with session_scope() as session:
        latest_date = session.query(func.max(PriceHistory.trade_date)).scalar()
        row_count = session.query(func.count(PriceHistory.id)).scalar() or 0

    if latest_date is None:
        return {
            "status": "EMPTY",
            "latest_trade_date": None,
            "total_rows": 0,
            "is_stale": True,
            "stale_days": None,
        }
    stale_days = (date.today() - latest_date).days
    return {
        "status": "STALE" if stale_days > 3 else "FRESH",
        "latest_trade_date": latest_date.isoformat(),
        "total_rows": int(row_count),
        "is_stale": stale_days > 3,
        "stale_days": stale_days,
    }


@router.get("/reports")
def list_generated_reports(client_id: str | None = None, limit: int = 50) -> dict[str, Any]:
    with session_scope() as session:
        q = session.query(OpsGeneratedReport)
        if client_id:
            q = q.filter(OpsGeneratedReport.client_id == client_id)
        rows = q.order_by(OpsGeneratedReport.created_at.desc()).limit(limit).all()
        return {
            "count": len(rows),
            "reports": [
                {
                    "report_id": r.report_id,
                    "client_id": r.client_id,
                    "kind": r.kind,
                    "status": r.status,
                    "hash_signature": r.hash_signature,
                    "generated_by": r.generated_by,
                    "shared_with_client": r.shared_with_client,
                    "created_at": _iso(r.created_at),
                    "completed_at": _iso(r.completed_at),
                }
                for r in rows
            ],
        }


@router.post("/reports/generate")
def generate_client_report(
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    client_id = (payload.get("client_id") or "").strip()
    kind = (payload.get("kind") or "PORTFOLIO_REVIEW").strip().upper()
    if not client_id:
        raise HTTPException(status_code=400, detail="client_id is required")

    actor = _actor(staff, payload.get("generated_by"))
    report_id = f"RPT-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.utcnow()
    digest = hashlib.sha256(f"{report_id}:{client_id}:{kind}:{now.isoformat()}".encode()).hexdigest()

    with session_scope() as session:
        rpt = OpsGeneratedReport(
            report_id=report_id,
            client_id=client_id,
            kind=kind,
            status="READY",
            storage_path=f"reports/{client_id}/{report_id}.json",
            hash_signature=digest,
            generated_by=actor,
            shared_with_client=bool(payload.get("shared_with_client", False)),
            completed_at=now,
        )
        session.add(rpt)

    audit(actor, "REPORT_GENERATED", target_client_id=client_id, payload={"report_id": report_id, "kind": kind})
    return {
        "status": "READY",
        "report_id": report_id,
        "client_id": client_id,
        "kind": kind,
        "hash_signature": digest,
        "generated_by": actor,
    }
