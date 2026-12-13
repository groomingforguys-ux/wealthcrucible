"""
Internal Operations Console API
================================
Serves /ops. Numbers come from Postgres IBOR, tax lots, proposals,
deep-links, recon events, and staff tables — not from the HTML.

Auth note: every route requires a Google Workspace-backed server session
through ops_staff_dep. The verified email must match an active OpsStaff row;
role-gated routes use require_role(). Batch dispatch requires PRINCIPAL_OFFICER.
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query
from sqlalchemy import func

from src.api.crm_validation import normalize_crm_email, normalize_indian_mobile
from src.api.ops_auth import audit, ops_csrf_dep, ops_staff_dep, require_role
from src.config import get_settings
from src.crucible.valuation_engine import (
    DEFAULT_UNIVERSE,
    MANDATE_TARGET_WEIGHTS,
    refresh_ibor_holdings,
    resolve_mandate_basket,
    value_all_portfolios,
    value_single_portfolio,
)
from src.db.models import (
    AARecurringConsent,
    AdvisoryProposal,
    AgentOutput,
    BrokerFillLog,
    ClientAccount,
    ClientAuditLog,
    ClientTaxLotRow,
    CRMInvitation,
    CRMLead,
    DecisionLog,
    IborHolding,
    IdempotencyLog,
    OpsAuditLog,
    OpsStaff,
    OpsTask,
    RebalanceDeepLink,
    ReconciliationEvent,
    UserActivityEvent,
    WebhookEvent,
)
from src.db.redis import get_redis_health
from src.db.session import session_scope

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/ops/api/v1",
    tags=["ops-console"],
    dependencies=[Depends(ops_staff_dep), Depends(ops_csrf_dep)],
)

FIRM_UNIVERSE = DEFAULT_UNIVERSE
LTCG_EXEMPTION_CAP_INR = 125_000.0
VALUED_PHASES = ("EXECUTED", "ACTIVE", "PORTFOLIO_SYNTHESIZED")
OPEN_EXEC_STATES = (
    "CREATED",
    "DISPATCHED",
    "DELIVERED",
    "OPENED",
    "BROKER_AUTHENTICATED",
    "BASKET_REVIEWED",
)
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"

CRM_LEAD_STAGES = (
    "WAITLIST",
    "NEW",
    "CONTACTED",
    "DISCOVERY_SCHEDULED",
    "DISCOVERY_DONE",
    "QUALIFIED",
    "CHARTER_INVITED",
    "KYC_PENDING",
    "ONBOARDING",
    "CONVERTED",
    "NURTURE",
    "LOST",
    "DISQUALIFIED",
)
CRM_CLOSED_STAGES = frozenset({"CONVERTED", "LOST", "DISQUALIFIED"})
CRM_STAGE_TRANSITIONS = {
    "WAITLIST": {
        "NEW", "CONTACTED", "DISCOVERY_SCHEDULED", "NURTURE", "LOST", "DISQUALIFIED"
    },
    "NEW": {
        "CONTACTED", "DISCOVERY_SCHEDULED", "QUALIFIED", "NURTURE", "LOST", "DISQUALIFIED"
    },
    "CONTACTED": {
        "DISCOVERY_SCHEDULED", "DISCOVERY_DONE", "QUALIFIED", "NURTURE", "LOST", "DISQUALIFIED"
    },
    "DISCOVERY_SCHEDULED": {
        "CONTACTED", "DISCOVERY_DONE", "QUALIFIED", "NURTURE", "LOST", "DISQUALIFIED"
    },
    "DISCOVERY_DONE": {
        "QUALIFIED", "CHARTER_INVITED", "KYC_PENDING", "ONBOARDING", "NURTURE", "LOST"
    },
    "QUALIFIED": {
        "CHARTER_INVITED", "KYC_PENDING", "ONBOARDING", "NURTURE", "LOST", "DISQUALIFIED"
    },
    "CHARTER_INVITED": {"KYC_PENDING", "ONBOARDING", "NURTURE", "LOST"},
    "KYC_PENDING": {"ONBOARDING", "NURTURE", "LOST"},
    "ONBOARDING": {"NURTURE", "LOST"},
    "NURTURE": {"CONTACTED", "DISCOVERY_SCHEDULED", "QUALIFIED", "LOST", "DISQUALIFIED"},
    "LOST": {"CONTACTED", "NURTURE", "DISQUALIFIED"},
    "DISQUALIFIED": set(),
    "CONVERTED": set(),
}
CRM_INVITATION_STATUSES = frozenset({
    "DRAFT", "SENT", "DELIVERED", "ACCEPTED", "DECLINED", "EXPIRED", "FAILED", "CANCELLED",
})
CRM_INVITATION_TRANSITIONS = {
    "DRAFT": {"SENT", "CANCELLED"},
    "SENT": {"DELIVERED", "ACCEPTED", "DECLINED", "EXPIRED", "FAILED", "CANCELLED"},
    "DELIVERED": {"ACCEPTED", "DECLINED", "EXPIRED", "FAILED", "CANCELLED"},
}

TICKER_SECTOR = {
    "TCS": "IT",
    "INFY": "IT",
    "HCLTECH": "IT",
    "HDFCBANK": "Financials",
    "ICICIBANK": "Financials",
    "KOTAKBANK": "Financials",
    "BAJFINANCE": "Financials",
    "RELIANCE": "Energy",
    "ITC": "FMCG",
    "HINDUNILVR": "FMCG",
    "BHARTIARTL": "Telecom",
    "TITAN": "Consumer",
    "LT": "Capital Goods",
    "SUNPHARMA": "Healthcare",
    "GSEC10YETF": "Cash Buffer",
    "GOLDBEES": "Cash Buffer",
}


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt else None


def _account_payload(account: ClientAccount) -> dict[str, Any]:
    return {
        "client_id": account.client_id,
        "broker": account.broker,
        "capital_band": account.capital_band,
        "last_risk_profile": account.last_risk_profile,
        "last_basket": account.last_basket,
        "mandate": resolve_mandate_basket(account.last_basket),
        "pipeline_phase": account.pipeline_phase,
        "ltcg_exemption_used": account.ltcg_exemption_used or 0.0,
        "ltcg_exemption_remaining": round(
            max(0.0, LTCG_EXEMPTION_CAP_INR - (account.ltcg_exemption_used or 0.0)),
            2,
        ),
        "ltcg_exemption_fy": account.ltcg_exemption_fy,
        "created_at": _iso(account.created_at),
        "updated_at": _iso(account.updated_at),
    }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 1: Firm-Wide AUM & Universe Drift Monitor
# ═══════════════════════════════════════════════════════════════════════

@router.get("/dashboard/overview")
def get_firm_overview() -> dict[str, Any]:
    """
    Firm-wide AUM, drift summary, mandate distribution, and market feed status.
    Powers the main Ops Console dashboard.
    """
    with session_scope() as session:
        accounts = session.query(ClientAccount).all()
        phase_counts: dict[str, int] = {}
        mandate_counts: dict[str, int] = {}
        client_ids: list[str] = []
        for a in accounts:
            phase_counts[a.pipeline_phase] = phase_counts.get(a.pipeline_phase, 0) + 1
            if a.pipeline_phase in VALUED_PHASES:
                client_ids.append(a.client_id)
                key = a.last_basket or "UNASSIGNED"
                mandate_counts[key] = mandate_counts.get(key, 0) + 1
        book_size = len(accounts)

    provenance = {
        "aum": (
            "Sum of IBOR qty × last parquet close (or published fallback) "
            f"for clients in {', '.join(VALUED_PHASES)}."
        ),
        "drift_formula": "Σ |w_current − w_mandate| across the full target book",
        "drift_threshold_pct": 2.5,
        "prices": "Not a live NSE tape. src.crucible.prices.load_latest_prices.",
    }

    if not client_ids:
        return {
            "total_aum_inr": 0,
            "total_clients": 0,
            "book_size": book_size,
            "pipeline_phases": phase_counts,
            "active_mandates": {},
            "drift_summary": {"above_threshold": 0, "approaching": 0, "in_band": 0},
            "redis": get_redis_health(),
            "top_drift_clients": [],
            "provenance": provenance,
        }

    valuations = value_all_portfolios(client_ids, FIRM_UNIVERSE)

    total_aum = sum(v["portfolio_value_inr"] for v in valuations)
    drift_above = sum(1 for v in valuations if v["absolute_drift_pct"] > 2.5)
    drift_approaching = sum(
        1 for v in valuations
        if 1.5 < v["absolute_drift_pct"] <= 2.5
    )

    return {
        "total_aum_inr": round(total_aum, 2),
        "total_clients": len(client_ids),
        "active_mandates": mandate_counts,
        "drift_summary": {
            "above_threshold": drift_above,
            "approaching": drift_approaching,
            "in_band": len(valuations) - drift_above - drift_approaching,
        },
        "redis": get_redis_health(),
        "book_size": book_size,
        "pipeline_phases": phase_counts,
        "top_drift_clients": sorted(
            valuations,
            key=lambda v: v["absolute_drift_pct"],
            reverse=True,
        )[:20],
        "provenance": provenance,
    }


@router.get("/client/{client_id}/portfolio")
def get_client_portfolio(
    client_id: str,
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    """
    Detailed portfolio view for a single client.
    Includes per-holding valuation, weights, drift, and P&L.
    Access by a resolved staff member is audited (CLIENT_DATA_VIEWED, SEBI Reg 24).
    """
    snap = value_single_portfolio(client_id)
    with session_scope() as session:
        account = (
            session.query(ClientAccount)
            .filter_by(client_id=client_id)
            .one_or_none()
        )
        open_lots = (
            session.query(func.count(ClientTaxLotRow.id))
            .filter_by(client_id=client_id, is_exhausted=False)
            .scalar()
        ) or 0
        last_fill = (
            session.query(BrokerFillLog)
            .filter_by(client_id=client_id)
            .order_by(BrokerFillLog.created_at.desc())
            .first()
        )
    snap["account"] = _account_payload(account) if account else None
    snap["open_lots"] = int(open_lots)
    snap["last_fill_at"] = _iso(last_fill.created_at) if last_fill else None
    snap["found"] = account is not None
    if staff is not None:
        audit(
            staff.staff_id,
            "CLIENT_DATA_VIEWED",
            target_client_id=client_id,
            payload={"endpoint": f"GET /ops/api/v1/client/{client_id}/portfolio"},
        )
    return snap


@router.post("/client/{client_id}/refresh-ibor")
def force_ibor_refresh(client_id: str) -> dict[str, Any]:
    """Force IBOR materialization for a single client."""
    holdings = refresh_ibor_holdings(client_id)
    return {
        "client_id": client_id,
        "refreshed": True,
        "holdings_count": len(holdings),
        "holdings": holdings,
    }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 2: Advisory Staging & Batch Approval
# ═══════════════════════════════════════════════════════════════════════

def _proposal_version(proposal: AdvisoryProposal) -> int:
    payload = proposal.payload or {}
    try:
        return int(payload.get("version", 1))
    except (TypeError, ValueError):
        return 1


def _resolve_actor(staff: OpsStaff | None, fallback: str | None, default_dev: str) -> str:
    """Derive actor identity from authenticated staff session; never trust spoofable client params."""
    if staff is not None:
        return staff.staff_id
    raise HTTPException(status_code=401, detail="Authenticated staff identity required")


@router.get("/staging/pending")
def get_pending_proposals() -> dict[str, Any]:
    """List all advisory proposals pending 1-tap dispatch."""
    with session_scope() as session:
        proposals = (
            session.query(AdvisoryProposal)
            .filter(AdvisoryProposal.status.in_([
                "OPTIMIZED_PENDING_1TAP", "PROPOSED"
            ]))
            .order_by(AdvisoryProposal.created_at.desc())
            .limit(100)
            .all()
        )
        return {
            "total": len(proposals),
            "proposals": [
                {
                    "proposal_id": p.proposal_id,
                    "client_id": p.client_id,
                    "mandate": p.model_tier,
                    "status": p.status,
                    "version": _proposal_version(p),
                    "hash_signature": p.hash_signature,
                    "created_at": p.created_at.isoformat(),
                    "orders_count": len(p.payload.get("orders", [])) if p.payload else 0,
                    "orders": (p.payload or {}).get("orders", []),
                    "tax_summary": (p.payload or {}).get("tax_summary") or (p.payload or {}).get("tax_impact"),
                    "drift_pct": (p.payload or {}).get("drift_pct"),
                }
                for p in proposals
            ],
        }


@router.get("/staging/proposals/{proposal_id}")
def get_proposal_detail(proposal_id: str) -> dict[str, Any]:
    """Inspect full proposal detail: orders, tax impact, drift, version, and signature."""
    with session_scope() as session:
        p = session.query(AdvisoryProposal).filter_by(proposal_id=proposal_id).one_or_none()
        if not p:
            raise HTTPException(status_code=404, detail="Proposal not found")
        payload = p.payload or {}
        return {
            "proposal_id": p.proposal_id,
            "client_id": p.client_id,
            "mandate": p.model_tier,
            "status": p.status,
            "version": _proposal_version(p),
            "hash_signature": p.hash_signature,
            "created_at": p.created_at.isoformat(),
            "orders": payload.get("orders", []),
            "tax_summary": payload.get("tax_summary") or payload.get("tax_impact"),
            "drift_pct": payload.get("drift_pct"),
            "payload": payload,
        }


@router.post("/staging/proposals/{proposal_id}/approve")
def approve_single_proposal(
    proposal_id: str,
    gateway: str = "SMALLCASE",
    dispatch_via: str = "WHATSAPP",
    expected_version: int | None = None,
    reason: str | None = None,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    approver: OpsStaff | None = Depends(require_role(
        "PRINCIPAL_OFFICER",
        detail="Only the Principal Officer can approve proposals. SEBI RIA Regulation 22A requires designated sign-off.",
    )),
) -> dict[str, Any]:
    """Approve a single pending advisory proposal with optimistic locking and idempotency."""
    from src.crucible.deeplink_factory import generate_deep_link

    actor = _resolve_actor(approver, None, "DEV_PRINCIPAL_OFFICER")

    if idempotency_key:
        with session_scope() as session:
            existing = session.query(IdempotencyLog).filter_by(idempotency_key=idempotency_key).one_or_none()
            if existing and existing.response_payload:
                return existing.response_payload

    with session_scope() as session:
        proposal = session.query(AdvisoryProposal).filter_by(proposal_id=proposal_id).one_or_none()
        if not proposal:
            raise HTTPException(status_code=404, detail="Proposal not found")
        if proposal.status not in ("OPTIMIZED_PENDING_1TAP", "PROPOSED"):
            raise HTTPException(status_code=409, detail=f"Proposal is already {proposal.status}")
        cur_ver = _proposal_version(proposal)
        if expected_version is not None and cur_ver != expected_version:
            raise HTTPException(
                status_code=409,
                detail=f"Proposal version conflict: expected {expected_version}, actual {cur_ver}",
            )
        client_id = proposal.client_id

    link = generate_deep_link(
        client_id=client_id,
        proposal_id=proposal_id,
        gateway=gateway,
        approved_by=actor,
        batch_id=None,
    )

    with session_scope() as session:
        proposal = session.query(AdvisoryProposal).filter_by(proposal_id=proposal_id).one()
        payload = dict(proposal.payload or {})
        payload["version"] = _proposal_version(proposal) + 1
        payload["approved_by"] = actor
        payload["approved_at"] = datetime.utcnow().isoformat()
        if reason:
            payload["approval_reason"] = reason
        proposal.payload = payload
        proposal.status = "DISPATCHED"

    response = {
        "status": "APPROVED",
        "proposal_id": proposal_id,
        "client_id": client_id,
        "approved_by": actor,
        "version": payload["version"],
        "link_id": link["link_id"],
        "short_url": link["short_url"],
    }

    if idempotency_key:
        with session_scope() as session:
            session.add(IdempotencyLog(
                idempotency_key=idempotency_key,
                client_id=client_id,
                pipeline_phase="OPS_PROPOSAL_APPROVE",
                response_payload=response,
            ))

    audit(
        actor,
        "PROPOSAL_APPROVED",
        target_client_id=client_id,
        payload={"proposal_id": proposal_id, "gateway": gateway, "dispatch_via": dispatch_via, "reason": reason},
    )
    return response


@router.post("/staging/proposals/{proposal_id}/reject")
def reject_single_proposal(
    proposal_id: str,
    reason: str = "Rejected by Principal Officer",
    expected_version: int | None = None,
    approver: OpsStaff | None = Depends(require_role(
        "PRINCIPAL_OFFICER",
        detail="Only the Principal Officer can reject proposals.",
    )),
) -> dict[str, Any]:
    """Reject a pending advisory proposal with optimistic locking and audit."""
    actor = _resolve_actor(approver, None, "DEV_PRINCIPAL_OFFICER")
    with session_scope() as session:
        proposal = session.query(AdvisoryProposal).filter_by(proposal_id=proposal_id).one_or_none()
        if not proposal:
            raise HTTPException(status_code=404, detail="Proposal not found")
        if proposal.status not in ("OPTIMIZED_PENDING_1TAP", "PROPOSED"):
            raise HTTPException(status_code=409, detail=f"Proposal is already {proposal.status}")
        cur_ver = _proposal_version(proposal)
        if expected_version is not None and cur_ver != expected_version:
            raise HTTPException(
                status_code=409,
                detail=f"Proposal version conflict: expected {expected_version}, actual {cur_ver}",
            )
        payload = dict(proposal.payload or {})
        payload["version"] = cur_ver + 1
        payload["rejected_by"] = actor
        payload["rejected_at"] = datetime.utcnow().isoformat()
        payload["rejection_reason"] = reason
        proposal.payload = payload
        proposal.status = "REJECTED"
        client_id = proposal.client_id

    audit(
        actor,
        "PROPOSAL_REJECTED",
        target_client_id=client_id,
        payload={"proposal_id": proposal_id, "reason": reason},
    )
    return {
        "status": "REJECTED",
        "proposal_id": proposal_id,
        "client_id": client_id,
        "rejected_by": actor,
        "reason": reason,
        "version": payload["version"],
    }


@router.post("/staging/approve-batch")
def approve_batch_dispatch(
    client_ids: list[str] | None = Query(default=None),
    approved_by: str | None = None,
    dispatch_via: str = "WHATSAPP",
    gateway: str = "SMALLCASE",
    payload: dict[str, Any] | None = Body(default=None),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    _approver: OpsStaff | None = Depends(require_role(
        "PRINCIPAL_OFFICER",
        detail="Only the Principal Officer can approve batch dispatches. "
               "SEBI RIA Regulation 22A requires designated sign-off.",
    )),
) -> dict[str, Any]:
    """
    Principal Officer batch-approves rebalance proposals
    and dispatches 1-tap deep-links to clients.

    Actor identity is derived from the authenticated staff session when present
    (never trusting spoofable approved_by when auth is enforced). Supports
    Idempotency-Key header and per-client expected_versions optimistic locking.
    """
    from src.crucible.deeplink_factory import generate_deep_link

    body = payload or {}
    cids = body.get("client_ids") if body.get("client_ids") is not None else (client_ids or [])
    if not cids:
        raise HTTPException(status_code=400, detail="client_ids is required")
    req_approved_by = body.get("approved_by") or approved_by
    dispatch_via = body.get("dispatch_via") or dispatch_via
    gateway = body.get("gateway") or gateway
    expected_versions: dict[str, int] | None = body.get("expected_versions")

    actor = _resolve_actor(_approver, req_approved_by, "DEV_PRINCIPAL_OFFICER")

    if idempotency_key:
        with session_scope() as session:
            existing = session.query(IdempotencyLog).filter_by(idempotency_key=idempotency_key).one_or_none()
            if existing and existing.response_payload:
                return existing.response_payload

    batch_id = f"BATCH_{datetime.utcnow().strftime('%Y%m%d_%H%M')}_{len(cids)}"
    results = []

    for cid in cids:
        with session_scope() as session:
            proposal = (
                session.query(AdvisoryProposal)
                .filter_by(client_id=cid)
                .filter(AdvisoryProposal.status.in_([
                    "OPTIMIZED_PENDING_1TAP", "PROPOSED"
                ]))
                .order_by(AdvisoryProposal.created_at.desc())
                .first()
            )
            if not proposal:
                results.append({"client_id": cid, "status": "NO_PENDING_PROPOSAL"})
                continue
            cur_ver = _proposal_version(proposal)
            if expected_versions and cid in expected_versions and cur_ver != expected_versions[cid]:
                results.append({
                    "client_id": cid,
                    "status": "CONFLICT",
                    "error": f"Version conflict: expected {expected_versions[cid]}, actual {cur_ver}",
                })
                continue
            proposal_id = proposal.proposal_id

        try:
            link = generate_deep_link(
                client_id=cid,
                proposal_id=proposal_id,
                gateway=gateway,
                approved_by=actor,
                batch_id=batch_id,
            )
            with session_scope() as session:
                prop = session.query(AdvisoryProposal).filter_by(proposal_id=proposal_id).one_or_none()
                if prop:
                    pl = dict(prop.payload or {})
                    pl["version"] = _proposal_version(prop) + 1
                    pl["approved_by"] = actor
                    pl["batch_id"] = batch_id
                    prop.payload = pl
                    prop.status = "DISPATCHED"

            results.append({
                "client_id": cid,
                "status": "LINK_CREATED",
                "link_id": link["link_id"],
                "short_url": link["short_url"],
            })
        except Exception as exc:
            logger.warning("[Ops] Deep-link error for %s: %s", cid, exc)
            results.append({"client_id": cid, "status": "ERROR", "error": str(exc)})

    response = {
        "batch_id": batch_id,
        "approved_by": actor,
        "total_clients": len(cids),
        "links_created": sum(1 for r in results if r["status"] == "LINK_CREATED"),
        "errors": sum(1 for r in results if r["status"] in ("ERROR", "CONFLICT")),
        "results": results,
    }

    if idempotency_key:
        with session_scope() as session:
            session.add(IdempotencyLog(
                idempotency_key=idempotency_key,
                client_id=",".join(cids)[:64] or "BATCH",
                pipeline_phase="OPS_BATCH_APPROVE",
                response_payload=response,
            ))

    # Immutable audit log for the batch approval
    audit(
        actor,
        "BATCH_DISPATCHED",
        target_batch_id=batch_id,
        payload={
            "client_count": len(cids),
            "gateway": gateway,
            "dispatch_via": dispatch_via,
            "links_created": response["links_created"],
            "errors": response["errors"],
        },
    )

    return response


# ═══════════════════════════════════════════════════════════════════════
# MODULE 3: Execution Drop-off Tracker
# ═══════════════════════════════════════════════════════════════════════

@router.get("/execution/tracker")
def get_execution_tracker(
    batch_id: str | None = None,
    provider: str | None = None,
    gateway: str | None = None,
    state: str | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    """
    Real-time pipeline state tracking for 1-tap deep-links.
    Includes time-in-state aging, batch/provider/state filters, and staleness flags.
    """
    now = datetime.utcnow()
    gw_filter = (provider or gateway or "").strip().upper() or None
    state_filter = (state or "").strip().upper() or None

    with session_scope() as session:
        query = session.query(RebalanceDeepLink)
        if batch_id:
            query = query.filter_by(batch_id=batch_id)
        if gw_filter and gw_filter != "ALL":
            query = query.filter(RebalanceDeepLink.gateway_provider == gw_filter)
        if state_filter and state_filter != "ALL":
            query = query.filter(RebalanceDeepLink.state == state_filter)

        links = (
            query.order_by(RebalanceDeepLink.approved_at.desc())
            .limit(limit)
            .all()
        )

        state_counts: dict[str, int] = {}
        provider_counts: dict[str, int] = {}
        stale_count = 0
        link_details = []
        for link in links:
            state_counts[link.state] = state_counts.get(link.state, 0) + 1
            provider_counts[link.gateway_provider] = provider_counts.get(link.gateway_provider, 0) + 1
            ref_ts = link.executed_at or link.opened_at or link.dispatched_at or link.approved_at
            time_in_state_hours = round(max(0.0, (now - ref_ts).total_seconds() / 3600.0), 1) if ref_ts else 0.0
            is_stale = link.state in OPEN_EXEC_STATES and time_in_state_hours >= 24.0
            is_expired = bool(link.expires_at and link.expires_at < now and link.state in OPEN_EXEC_STATES)
            if is_stale:
                stale_count += 1
            link_details.append({
                "link_id": link.link_id,
                "client_id": link.client_id,
                "proposal_id": link.proposal_id,
                "batch_id": link.batch_id,
                "state": link.state,
                "gateway": link.gateway_provider,
                "provider": link.gateway_provider,
                "short_url": link.short_url,
                "approved_by": link.approved_by,
                "dispatched_via": link.dispatched_via,
                "dispatched_at": link.dispatched_at.isoformat() if link.dispatched_at else None,
                "opened_at": link.opened_at.isoformat() if link.opened_at else None,
                "executed_at": link.executed_at.isoformat() if link.executed_at else None,
                "expires_at": link.expires_at.isoformat(),
                "time_in_state_hours": time_in_state_hours,
                "is_stale": is_stale,
                "is_expired": is_expired,
            })

    total = len(links)
    executed = state_counts.get("EXECUTED", 0) + state_counts.get("SETTLED", 0)

    return {
        "batch_id": batch_id,
        "provider": gw_filter,
        "total_links": total,
        "stale_count": stale_count,
        "state_distribution": state_counts,
        "provider_distribution": provider_counts,
        "conversion_rate_pct": round(executed / total * 100, 1) if total > 0 else 0,
        "links": link_details,
    }


@router.post("/execution/{link_id}/retry")
def retry_execution_link(
    link_id: str,
    dispatch_via: str = "WHATSAPP",
    staff: OpsStaff | None = Depends(require_role("PRINCIPAL_OFFICER", "RIA", "OPS_SUPPORT")),
) -> dict[str, Any]:
    """Retry/re-dispatch an open or expired deep-link and extend expiry by 72h."""
    actor = _resolve_actor(staff, None, "DEV_OPS_STAFF")
    now = datetime.utcnow()
    with session_scope() as session:
        link = session.query(RebalanceDeepLink).filter_by(link_id=link_id).one_or_none()
        if not link:
            raise HTTPException(status_code=404, detail="Deep-link not found")
        if link.state in ("EXECUTED", "SETTLED", "REVOKED"):
            raise HTTPException(status_code=409, detail=f"Cannot retry link in terminal state {link.state}")
        link.state = "DISPATCHED"
        link.dispatched_via = dispatch_via.upper()
        link.dispatched_at = now
        link.expires_at = now + timedelta(hours=72)
        client_id = link.client_id
        batch_id = link.batch_id
        expires_iso = link.expires_at.isoformat()

    audit(
        actor,
        "DEEPLINK_RETRIED",
        target_client_id=client_id,
        target_batch_id=batch_id,
        payload={"link_id": link_id, "dispatch_via": dispatch_via.upper()},
    )
    return {
        "status": "RETRIED",
        "link_id": link_id,
        "state": "DISPATCHED",
        "retried_by": actor,
        "expires_at": expires_iso,
    }


@router.post("/execution/{link_id}/revoke")
def revoke_execution_link(
    link_id: str,
    reason: str = "Revoked by ops staff",
    staff: OpsStaff | None = Depends(require_role("PRINCIPAL_OFFICER", "RIA")),
) -> dict[str, Any]:
    """Revoke an unexecuted deep-link so it can no longer be executed."""
    actor = _resolve_actor(staff, None, "DEV_PRINCIPAL_OFFICER")
    with session_scope() as session:
        link = session.query(RebalanceDeepLink).filter_by(link_id=link_id).one_or_none()
        if not link:
            raise HTTPException(status_code=404, detail="Deep-link not found")
        if link.state in ("EXECUTED", "SETTLED"):
            raise HTTPException(status_code=409, detail=f"Cannot revoke already {link.state} link")
        link.state = "REVOKED"
        client_id = link.client_id
        batch_id = link.batch_id

    audit(
        actor,
        "DEEPLINK_REVOKED",
        target_client_id=client_id,
        target_batch_id=batch_id,
        payload={"link_id": link_id, "reason": reason},
    )
    return {
        "status": "REVOKED",
        "link_id": link_id,
        "revoked_by": actor,
        "reason": reason,
    }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 4: AA Reconciliation Viewer
# ═══════════════════════════════════════════════════════════════════════

ALLOWED_RECON_RESOLUTIONS = {
    "INCORPORATED",
    "ISOLATED",
    "FIFO_EXHAUSTED",
    "CORPORATE_ACTION_ADJUSTED",
    "FALSE_POSITIVE",
}


def _recon_severity(event_type: str, delta: int) -> str:
    if abs(delta) >= 50 or event_type == "EXTERNAL_SELL_DETECTED":
        return "HIGH"
    if abs(delta) >= 10:
        return "MEDIUM"
    return "LOW"


@router.get("/reconciliation/events")
def get_reconciliation_events(
    status: str = "PENDING",
    limit: int = 50,
) -> dict[str, Any]:
    """List reconciliation discrepancies, filterable by resolution status, with severity/owner/SLA."""
    now = datetime.utcnow()
    with session_scope() as session:
        q = session.query(ReconciliationEvent)
        if status and status.upper() != "ALL":
            q = q.filter_by(resolution=status.upper())
        events = (
            q.order_by(ReconciliationEvent.detected_at.desc())
            .limit(limit)
            .all()
        )
        rows = []
        for e in events:
            sev = _recon_severity(e.event_type, e.delta)
            sla_hours = 24 if sev == "HIGH" else 72
            due_at = e.detected_at + timedelta(hours=sla_hours) if e.detected_at else None
            age_hours = round(max(0.0, (now - e.detected_at).total_seconds() / 3600.0), 1) if e.detected_at else 0.0
            rows.append({
                "id": e.id,
                "client_id": e.client_id,
                "ticker": e.ticker,
                "event_type": e.event_type,
                "ibor_qty": e.ibor_qty,
                "demat_qty": e.demat_qty,
                "delta": e.delta,
                "severity": sev,
                "owner": e.resolved_by or "OPS_RECON_DESK",
                "due_at": due_at.isoformat() if due_at else None,
                "age_hours": age_hours,
                "is_overdue": bool(e.resolution == "PENDING" and due_at and now > due_at),
                "resolution": e.resolution,
                "resolved_by": e.resolved_by,
                "detected_at": e.detected_at.isoformat(),
                "resolved_at": e.resolved_at.isoformat() if e.resolved_at else None,
            })
        return {
            "total": len(rows),
            "filter_status": status,
            "allowed_resolutions": sorted(ALLOWED_RECON_RESOLUTIONS),
            "events": rows,
        }


@router.post("/reconciliation/resolve/{event_id}")
def resolve_recon_event(
    event_id: int,
    resolution: str,
    resolved_by: str | None = None,
    notes: str | None = None,
    staff: OpsStaff | None = Depends(require_role(
        "PRINCIPAL_OFFICER", "OPS_SUPPORT", "COMPLIANCE", "RIA",
        detail="Reconciliation resolution requires OPS_SUPPORT, COMPLIANCE, RIA, or PRINCIPAL_OFFICER role.",
    )),
) -> dict[str, Any]:
    """Resolve a reconciliation discrepancy with controlled resolution codes and server-derived actor."""
    res_code = (resolution or "").strip().upper()
    if res_code not in ALLOWED_RECON_RESOLUTIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid resolution code '{resolution}'. Allowed: {sorted(ALLOWED_RECON_RESOLUTIONS)}",
        )
    actor = _resolve_actor(staff, resolved_by, "DEV_OPS_STAFF")

    from src.workers.aa_reconciliation_worker import resolve_reconciliation_event
    result = resolve_reconciliation_event(event_id, res_code, actor)
    if isinstance(result, dict) and result.get("error"):
        raise HTTPException(status_code=404, detail=result["error"])

    audit(
        actor,
        "RECON_RESOLVED",
        target_client_id=result.get("client_id") if isinstance(result, dict) else None,
        payload={"event_id": event_id, "resolution": res_code, "notes": notes},
    )
    if isinstance(result, dict):
        result["resolved_by"] = actor
    return result


@router.get("/reconciliation/summary")
def get_reconciliation_summary() -> dict[str, Any]:
    """Overview of reconciliation health across all clients."""
    with session_scope() as session:
        total_pending = (
            session.query(ReconciliationEvent)
            .filter_by(resolution="PENDING")
            .count()
        )
        total_resolved = (
            session.query(ReconciliationEvent)
            .filter(ReconciliationEvent.resolution != "PENDING")
            .count()
        )
        active_consents = (
            session.query(AARecurringConsent)
            .filter_by(is_active=True)
            .filter(AARecurringConsent.consent_expires_at > datetime.utcnow())
            .count()
        )
        now = datetime.utcnow()
        expiring_soon = (
            session.query(AARecurringConsent)
            .filter_by(is_active=True)
            .filter(
                AARecurringConsent.consent_expires_at > now,
                AARecurringConsent.consent_expires_at <= now + timedelta(days=30),
            )
            .count()
        )

    return {
        "pending_discrepancies": total_pending,
        "resolved_discrepancies": total_resolved,
        "active_aa_consents": active_consents,
        "consents_expiring_30d": expiring_soon,
    }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 5: System Health Monitor
# ═══════════════════════════════════════════════════════════════════════

@router.get("/health/system")
def get_system_health() -> dict[str, Any]:
    """
    Feed & pipeline health dashboard.
    Shows Redis, PostgreSQL, Celery, and market data feed status.
    """
    from src.crucible.market_hours import get_market_session
    from src.crucible.prices import latest_close

    market = get_market_session()
    sample_px, sample_src = latest_close("TCS")

    db_health = "healthy"
    db_stats: dict[str, Any] = {}
    try:
        with session_scope() as session:
            db_stats = {
                "total_clients": session.query(ClientAccount).count(),
                "total_tax_lots": session.query(ClientTaxLotRow).count(),
                "ibor_holdings": session.query(IborHolding).count(),
                "open_deep_links": (
                    session.query(RebalanceDeepLink)
                    .filter(RebalanceDeepLink.state.in_(OPEN_EXEC_STATES))
                    .count()
                ),
                "pending_proposals": (
                    session.query(AdvisoryProposal)
                    .filter(AdvisoryProposal.status.in_([
                        "OPTIMIZED_PENDING_1TAP", "PROPOSED",
                    ]))
                    .count()
                ),
            }
    except Exception as exc:
        db_health = f"unhealthy: {exc}"

    return {
        "market_session": {
            "is_open": market.is_open,
            "next_open": market.next_open.isoformat(),
            "next_close": market.next_close.isoformat(),
            "reason": market.reason,
        },
        "redis": get_redis_health(),
        "postgresql": {
            "status": db_health,
            **db_stats,
        },
        "prices": {
            "sample_ticker": "TCS",
            "ltp": sample_px,
            "source": sample_src,
            "note": "Last parquet close, else published fallback. Not TrueData live.",
        },
        "valuation_engine": {
            "universe_size": len(FIRM_UNIVERSE),
            "universe_tickers": FIRM_UNIVERSE,
            "formula": "V = H · p(t)",
        },
        "not_wired": [
            "JWT on ops GETs",
            "SSE live tape",
            "Celery worker lag probe",
            "TrueData /prices:live",
            "Account Aggregator live Demat (uses deterministic mock)",
            "WhatsApp / Gupshup dispatch",
        ],
    }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 6: Ops Audit Trail
# ═══════════════════════════════════════════════════════════════════════

@router.get("/audit/log")
def get_ops_audit_log(
    staff_id: str | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    """
    Immutable audit trail of all operations performed in the Ops Console.
    Required for SEBI inspection under Regulation 24.
    """
    with session_scope() as session:
        query = session.query(OpsAuditLog)
        if staff_id:
            query = query.filter_by(staff_id=staff_id)

        logs = (
            query.order_by(OpsAuditLog.timestamp.desc())
            .limit(limit)
            .all()
        )
        return {
            "total": len(logs),
            "logs": [
                {
                    "id": log.id,
                    "staff_id": log.staff_id,
                    "action": log.action,
                    "target_client_id": log.target_client_id,
                    "target_batch_id": log.target_batch_id,
                    "payload": log.payload,
                    "hash": log.hash_signature,
                    "timestamp": log.timestamp.isoformat(),
                }
                for log in logs
            ],
        }


# ═══════════════════════════════════════════════════════════════════════
# Staff Management
# ═══════════════════════════════════════════════════════════════════════

@router.get("/staff")
def list_ops_staff() -> dict[str, Any]:
    """List all registered Ops Console staff members."""
    with session_scope() as session:
        staff = session.query(OpsStaff).filter_by(is_active=True).all()
        return {
            "total": len(staff),
            "staff": [
                {
                    "staff_id": s.staff_id,
                    "name": s.name,
                    "email": s.email,
                    "role": s.role,
                    "nism_xa": s.nism_xa_certified,
                    "nism_xb": s.nism_xb_certified,
                }
                for s in staff
            ],
        }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 7: Client book
# ═══════════════════════════════════════════════════════════════════════

@router.get("/clients")
def list_clients(
    q: str | None = None,
    phase: str | None = None,
    limit: int = 200,
) -> dict[str, Any]:
    """Full client master for the ops book. Search is client_id substring."""
    limit = max(1, min(limit, 500))
    with session_scope() as session:
        query = session.query(ClientAccount)
        if q:
            query = query.filter(ClientAccount.client_id.ilike(f"%{q.strip()}%"))
        if phase:
            query = query.filter_by(pipeline_phase=phase.upper())
        rows = (
            query.order_by(ClientAccount.updated_at.desc())
            .limit(limit)
            .all()
        )
        phase_counts: dict[str, int] = {}
        for row in session.query(
            ClientAccount.pipeline_phase, func.count(ClientAccount.id)
        ).group_by(ClientAccount.pipeline_phase):
            phase_counts[row[0]] = int(row[1])
        return {
            "total": len(rows),
            "book_size": session.query(ClientAccount).count(),
            "pipeline_phases": phase_counts,
            "clients": [_account_payload(a) for a in rows],
        }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 8: Activity ticker (IBOR / fills / links / recon / ops)
# ═══════════════════════════════════════════════════════════════════════

@router.get("/activity")
def get_activity_feed(
    client_id: str | None = None,
    limit: int = 80,
) -> dict[str, Any]:
    """
    Merged activity stream for the desk ticker.
    Sources: client audit, broker fills, webhooks, deep-links, recon, ops audit.
    """
    limit = max(1, min(limit, 200))
    per_source = max(20, limit)
    events: list[dict[str, Any]] = []

    with session_scope() as session:
        audit_q = session.query(ClientAuditLog)
        fill_q = session.query(BrokerFillLog)
        hook_q = session.query(WebhookEvent)
        link_q = session.query(RebalanceDeepLink)
        recon_q = session.query(ReconciliationEvent)
        ops_q = session.query(OpsAuditLog)
        if client_id:
            audit_q = audit_q.filter_by(client_id=client_id)
            fill_q = fill_q.filter_by(client_id=client_id)
            hook_q = hook_q.filter_by(client_id=client_id)
            link_q = link_q.filter_by(client_id=client_id)
            recon_q = recon_q.filter_by(client_id=client_id)
            ops_q = ops_q.filter_by(target_client_id=client_id)

        for row in audit_q.order_by(ClientAuditLog.timestamp.desc()).limit(per_source):
            events.append({
                "at": _iso(row.timestamp),
                "source": "CLIENT_AUDIT",
                "client_id": row.client_id,
                "kind": row.event_type,
                "summary": f"{row.event_type} · {row.client_id}",
            })
        for row in fill_q.order_by(BrokerFillLog.created_at.desc()).limit(per_source):
            events.append({
                "at": _iso(row.created_at),
                "source": "FILL",
                "client_id": row.client_id,
                "kind": row.fill_status,
                "summary": (
                    f"{row.side} {row.filled_qty}/{row.ordered_qty} "
                    f"{row.trading_symbol} @ {row.filled_price} · {row.fill_status}"
                ),
            })
        for row in hook_q.order_by(WebhookEvent.created_at.desc()).limit(per_source):
            events.append({
                "at": _iso(row.created_at),
                "source": "WEBHOOK",
                "client_id": row.client_id,
                "kind": row.event_type,
                "summary": f"{row.event_source} {row.event_type} · {row.processing_status}",
            })
        for row in link_q.order_by(RebalanceDeepLink.approved_at.desc()).limit(per_source):
            stamp = row.executed_at or row.opened_at or row.dispatched_at or row.approved_at
            events.append({
                "at": _iso(stamp),
                "source": "DEEPLINK",
                "client_id": row.client_id,
                "kind": row.state,
                "summary": f"1-tap {row.gateway_provider} {row.state} via {row.dispatched_via or '—'}",
            })
        for row in recon_q.order_by(ReconciliationEvent.detected_at.desc()).limit(per_source):
            events.append({
                "at": _iso(row.detected_at),
                "source": "RECON",
                "client_id": row.client_id,
                "kind": row.event_type,
                "summary": (
                    f"{row.ticker} IBOR {row.ibor_qty} vs Demat {row.demat_qty} "
                    f"(Δ {row.delta}) · {row.resolution or 'PENDING'}"
                ),
            })
        for row in ops_q.order_by(OpsAuditLog.timestamp.desc()).limit(per_source):
            events.append({
                "at": _iso(row.timestamp),
                "source": "OPS_AUDIT",
                "client_id": row.target_client_id,
                "kind": row.action,
                "summary": f"{row.staff_id} {row.action}" + (
                    f" · {row.target_client_id}" if row.target_client_id else ""
                ),
            })

    events.sort(key=lambda e: e.get("at") or "", reverse=True)
    return {
        "total": len(events[:limit]),
        "events": events[:limit],
        "provenance": (
            "Merged from client_audit_log, broker_fill_logs, webhook_events, "
            "rebalance_deep_links, reconciliation_events, ops_audit_log."
        ),
    }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 9: Desk work queue
# ═══════════════════════════════════════════════════════════════════════

@router.get("/desk")
def get_desk_queue() -> dict[str, Any]:
    """Exception-first work queue for the morning desk."""
    overview = get_firm_overview()
    recon = get_reconciliation_summary()
    staging = get_pending_proposals()
    tracker = get_execution_tracker(limit=200)
    exceptions: list[dict[str, Any]] = []

    for row in overview.get("top_drift_clients", []):
        if not row.get("rebalance_needed"):
            continue
        exceptions.append({
            "severity": "high",
            "kind": "DRIFT",
            "client_id": row.get("client_id"),
            "title": f"Mandate drift {row.get('absolute_drift_pct')}%",
            "detail": (
                f"{row.get('mandate')} · AUM ₹{row.get('portfolio_value_inr')} "
                "· band is 2.5%"
            ),
            "href": "clients",
        })

    with session_scope() as session:
        recon_rows = (
            session.query(ReconciliationEvent)
            .filter_by(resolution="PENDING")
            .order_by(ReconciliationEvent.detected_at.desc())
            .limit(20)
            .all()
        )
        for e in recon_rows:
            exceptions.append({
                "severity": "high",
                "kind": "RECON",
                "client_id": e.client_id,
                "title": f"{e.ticker} IBOR/Demat break",
                "detail": f"{e.event_type} · Δ {e.delta}",
                "href": "recon",
            })

        stuck_phases = (
            "KYC_VERIFIED",
            "DEMAT_INGESTED",
            "AGREEMENT_SIGNED",
            "MANDATE_ASSIGNED",
            "AUTHENTICATED",
        )
        stuck = (
            session.query(ClientAccount)
            .filter(ClientAccount.pipeline_phase.in_(stuck_phases))
            .order_by(ClientAccount.updated_at.asc())
            .limit(20)
            .all()
        )
        for a in stuck:
            exceptions.append({
                "severity": "medium",
                "kind": "ONBOARDING",
                "client_id": a.client_id,
                "title": f"Pipeline parked at {a.pipeline_phase}",
                "detail": f"Updated {_iso(a.updated_at)}",
                "href": "clients",
            })

    for p in staging.get("proposals", [])[:20]:
        exceptions.append({
            "severity": "medium",
            "kind": "STAGING",
            "client_id": p["client_id"],
            "title": f"Proposal {p['status']}",
            "detail": f"{p['mandate']} · {p['orders_count']} orders",
            "href": "staging",
        })

    drop_off = 0
    for link in tracker.get("links", []):
        if link["state"] in OPEN_EXEC_STATES:
            drop_off += 1
            exceptions.append({
                "severity": "medium" if link["state"] != "CREATED" else "low",
                "kind": "EXECUTION",
                "client_id": link["client_id"],
                "title": f"1-tap {link['state']}",
                "detail": f"{link['gateway']} · {link['short_url']}",
                "href": "execution",
            })

    severity_rank = {"high": 0, "medium": 1, "low": 2}
    exceptions.sort(key=lambda e: severity_rank.get(e["severity"], 9))

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "aum": {
            "total_inr": overview["total_aum_inr"],
            "valued_clients": overview["total_clients"],
            "book_size": overview.get("book_size", 0),
        },
        "drift_summary": overview["drift_summary"],
        "pipeline_phases": overview.get("pipeline_phases", {}),
        "active_mandates": overview.get("active_mandates", {}),
        "counts": {
            "exceptions": len(exceptions),
            "drift_breach": overview["drift_summary"]["above_threshold"],
            "pending_proposals": staging["total"],
            "pending_recon": recon["pending_discrepancies"],
            "open_execution": drop_off,
            "aa_consents_expiring_30d": recon["consents_expiring_30d"],
        },
        "exceptions": exceptions[:60],
        "provenance": overview.get("provenance"),
        "redis": overview.get("redis"),
    }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 10: Tax book (Section 112A)
# ═══════════════════════════════════════════════════════════════════════

def _current_indian_fy(now: datetime | None = None) -> tuple[str, datetime, datetime]:
    now = now or datetime.utcnow()
    start_year = now.year if now.month >= 4 else now.year - 1
    fy_start = datetime(start_year, 4, 1)
    fy_end = datetime(start_year + 1, 3, 31, 23, 59, 59)
    return f"FY{start_year}-{str(start_year + 1)[-2:]}", fy_start, fy_end


@router.get("/tax/book")
def get_tax_book(limit: int = 150) -> dict[str, Any]:
    """Open FIFO lots, remaining ₹1,25,000 LTCG exemption, harvest opportunities, and FY rollover check."""
    from src.crucible.prices import load_latest_prices

    limit = max(1, min(limit, 400))
    now = datetime.utcnow()
    fy_label, fy_start, fy_end = _current_indian_fy(now)
    days_to_fy_end = max(0, (fy_end - now).days)
    fy_rollover_alert = days_to_fy_end <= 30

    with session_scope() as session:
        accounts = session.query(ClientAccount).all()
        open_q = (
            session.query(
                ClientTaxLotRow.client_id,
                func.count(ClientTaxLotRow.id),
            )
            .filter_by(is_exhausted=False)
            .group_by(ClientTaxLotRow.client_id)
            .all()
        )
        open_map = {row[0]: int(row[1]) for row in open_q}
        clients = []
        client_remaining_map: dict[str, float] = {}
        for a in accounts:
            used = a.ltcg_exemption_used or 0.0
            remaining = max(0.0, LTCG_EXEMPTION_CAP_INR - used)
            client_remaining_map[a.client_id] = remaining
            rollover_pending = bool(used > 0 and a.updated_at and a.updated_at < fy_start)
            clients.append({
                **_account_payload(a),
                "open_lots": open_map.get(a.client_id, 0),
                "exemption_cap_inr": LTCG_EXEMPTION_CAP_INR,
                "fy_rollover_pending": rollover_pending,
            })
        lots = (
            session.query(ClientTaxLotRow)
            .filter_by(is_exhausted=False)
            .order_by(ClientTaxLotRow.purchase_date.asc())
            .limit(limit)
            .all()
        )
        tickers = sorted({lot.ticker for lot in lots})
        try:
            prices, price_source = load_latest_prices(tickers) if tickers else ({}, "NONE")
        except Exception:
            prices, price_source = {}, "UNAVAILABLE"

        lot_rows = []
        harvest_opportunities = []
        for lot in lots:
            cmp = float(prices.get(lot.ticker, 0.0) or 0.0)
            holding_days = (now.date() - lot.purchase_date).days if lot.purchase_date else 0
            is_ltcg = holding_days >= 365
            unrealized_pnl = round((cmp - lot.purchase_price) * lot.quantity, 2) if cmp > 0 else None
            lot_rows.append({
                "client_id": lot.client_id,
                "lot_id": lot.lot_id,
                "ticker": lot.ticker,
                "quantity": lot.quantity,
                "purchase_price": lot.purchase_price,
                "current_price": cmp if cmp > 0 else None,
                "unrealized_pnl_inr": unrealized_pnl,
                "holding_days": holding_days,
                "tax_term": "LTCG" if is_ltcg else "STCG",
                "purchase_date": lot.purchase_date.isoformat() if lot.purchase_date else None,
                "source": lot.source,
            })
            rem_cap = client_remaining_map.get(lot.client_id, LTCG_EXEMPTION_CAP_INR)
            if unrealized_pnl is not None:
                if is_ltcg and 0 < unrealized_pnl <= rem_cap and rem_cap > 0:
                    harvest_opportunities.append({
                        "client_id": lot.client_id,
                        "lot_id": lot.lot_id,
                        "ticker": lot.ticker,
                        "strategy": "LTCG_112A_GAIN_HARVEST",
                        "quantity": lot.quantity,
                        "estimated_gain_inr": unrealized_pnl,
                        "remaining_112a_cap_inr": round(rem_cap, 2),
                    })
                elif unrealized_pnl < -1000.0:
                    harvest_opportunities.append({
                        "client_id": lot.client_id,
                        "lot_id": lot.lot_id,
                        "ticker": lot.ticker,
                        "strategy": "TAX_LOSS_HARVEST",
                        "quantity": lot.quantity,
                        "estimated_loss_inr": unrealized_pnl,
                        "remaining_112a_cap_inr": round(rem_cap, 2),
                    })

    clients.sort(key=lambda c: c["ltcg_exemption_remaining"])
    return {
        "fy_label": fy_label,
        "days_to_fy_end": days_to_fy_end,
        "fy_rollover_alert": fy_rollover_alert,
        "exemption_cap_inr": LTCG_EXEMPTION_CAP_INR,
        "price_source": price_source,
        "clients": clients,
        "lots": lot_rows,
        "harvest_opportunities": harvest_opportunities[:50],
        "provenance": (
            "client_accounts.ltcg_exemption_used and non-exhausted client_tax_lots. "
            "Harvest math is FIFO. Cap is Section 112A ₹1,25,000 for the FY."
        ),
    }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 11: Engine explainability
# ═══════════════════════════════════════════════════════════════════════

@router.get("/engine/brief")
def get_engine_brief() -> dict[str, Any]:
    """How the Saptarishi engine actually works — live vs not live."""
    from src.quant.regime_classifier import (
        REGIME_FACTOR_WEIGHTS,
        REGIME_POSITION_MULTIPLIER,
    )

    tcs_path = DATA_DIR / "tcs_analysis.json"
    return {
        "ibor": {
            "formula": "V(t) = H · p(t)",
            "H": "N clients × M tickers, materialized from non-exhausted tax lots",
            "p": "Last parquet close or published fallback — not a live tape",
            "drift_band_pct": 2.5,
            "mandates": {
                "AKSH": "SHIELD",
                "SAMANVAY": "CORE",
                "TEJAS": "EDGE",
            },
            "target_weights": MANDATE_TARGET_WEIGHTS,
            "universe": FIRM_UNIVERSE,
        },
        "committee": {
            "name": "Saptarishi investment committee",
            "flow": [
                "Quant JSON + earnings transcript (immutable inputs)",
                "Bull (growth) and Bear (credit/risk) run in parallel",
                "Forensic auditor is isolated — never sees bull/bear output",
                "Judge (PM) applies hardcoded forensic override rules",
                "Verification agent vetoes fabricated quotes",
                "Final state: APPROVED or REJECTED",
            ],
            "live_traces": ["TCS"] if tcs_path.exists() else [],
            "other_tickers": "Stub agent statuses only until a committee run is stored.",
        },
        "regime": {
            "classifier": "RuleBasedRegimeClassifier",
            "status": "NO_LIVE_MACRO_FEED",
            "states": [r.value for r in REGIME_FACTOR_WEIGHTS],
            "factor_weights": {
                (k.value if hasattr(k, "value") else str(k)): v
                for k, v in REGIME_FACTOR_WEIGHTS.items()
            },
            "position_multiplier": {
                (k.value if hasattr(k, "value") else str(k)): v
                for k, v in REGIME_POSITION_MULTIPLIER.items()
            },
            "note": (
                "Regime is computed only when a MacroSnapshot is passed into "
                "the rebalance pipeline. There is no background VIX/FII poll."
            ),
        },
        "live": [
            "IBOR from tax lots",
            "Vectorized valuation and mandate drift",
            "Advisory staging + Principal Officer batch dispatch",
            "Deep-link state machine",
            "Recon events in Postgres",
            "Ops audit log",
            "NSE session hours",
            "TCS committee trace on disk",
            "Aladdin historical crisis library",
        ],
        "not_live": [
            "JWT / RBAC on GET routes",
            "SSE",
            "TrueData live prices",
            "Account Aggregator live Demat (mock generator)",
            "Committee traces other than TCS",
            "Background regime classifier",
            "Celery lag telemetry",
            "WhatsApp / Smallcase live sessions",
        ],
    }


# Core ticker sector classification.
_CORE_TICKER_SECTORS: dict[str, str] = {
    "TCS": "Information Technology",
    "HDFCBANK": "Private Banking",
    "ICICIBANK": "Private Banking",
    "RELIANCE": "Energy & Retail Conglomerate",
    "LT": "Capital Goods & EPC",
    "ITC": "FMCG & Hotels",
}

def _compute_real_quant_factors(ticker: str) -> dict[str, Any]:
    """Compute real price-derived momentum and volatility from NSE Bhavcopy / price series."""
    import math

    cmp, source = 0.0, "OFFLINE"
    try:
        from src.crucible.prices import load_latest_prices
        prices, source = load_latest_prices([ticker])
        cmp = float(prices.get(ticker, 0.0) or 0.0)
    except Exception as exc:
        logger.warning("[QUANT] Price fetch failed for %s: %s", ticker, exc)

    mom_val: float | None = None
    vol_val: float | None = None
    try:
        from src.backtest.basket_harness import load_close_series
        close_dict = load_close_series(ticker)
        if close_dict and len(close_dict) > 60:
            sorted_dates = sorted(close_dict.keys())
            closes = [close_dict[d][1] for d in sorted_dates]
            mom_val = round((closes[-1] / closes[-61] - 1) * 100, 2)
            log_returns = [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes)) if closes[i - 1] > 0 and closes[i] > 0]
            if log_returns:
                mean_ret = sum(log_returns) / len(log_returns)
                variance = sum((r - mean_ret) ** 2 for r in log_returns) / len(log_returns)
                vol_val = round(math.sqrt(variance) * math.sqrt(252) * 100, 2)
    except Exception as exc:
        logger.warning("[QUANT] Factor computation failed for %s: %s", ticker, exc)

    return {
        "ticker": ticker,
        "sector": _CORE_TICKER_SECTORS.get(ticker, TICKER_SECTOR.get(ticker, "Large Cap")),
        "latest_price": cmp if cmp > 0 else None,
        "price_source": source,
        "momentum_6m_pct": mom_val,
        "volatility_30d_annualized": vol_val,
    }


@router.get("/engine/committee/{ticker}")
def get_committee_trace(ticker: str) -> dict[str, Any]:
    """
    Stored committee debate.
    Checks data/{ticker}_analysis.json, agent_outputs, and decision_log.
    Never fabricates synthetic bull/bear verdicts or verified=True when no run exists.
    """
    t = ticker.upper().strip()
    path = DATA_DIR / f"{t.lower()}_analysis.json"
    if not path.exists() and t == "TCS":
        path = DATA_DIR / "tcs_analysis.json"

    if path.exists():
        with path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
        transcript = payload.get("transcript_text") or ""
        payload["transcript_text"] = (
            transcript[:700] + "…" if len(transcript) > 700 else transcript
        )
        payload["status"] = "TRACE"
        payload["source"] = str(path.name)
        payload["verified"] = bool(
            payload.get("verified")
            or (
                payload.get("bull_verified")
                and payload.get("bear_verified")
                and payload.get("forensic_verified")
            )
        )
        return payload

    with session_scope() as session:
        ao = (
            session.query(AgentOutput)
            .filter_by(ticker=t)
            .order_by(AgentOutput.analysis_date.desc())
            .first()
        )
        if ao is not None:
            return {
                "ticker": t,
                "status": "TRACE",
                "source": "agent_outputs",
                "pipeline_run_id": ao.pipeline_run_id,
                "analysis_date": ao.analysis_date.isoformat() if ao.analysis_date else None,
                "final_decision": ao.final_decision,
                "verified": bool(ao.all_quotes_verified),
                "bull_case": ao.bull_case,
                "bear_case": ao.bear_case,
                "forensic_result": ao.forensic_result,
                "conviction": ao.conviction,
                "verification_result": ao.verification_result,
                "quant_data": _compute_real_quant_factors(t),
            }

        dl = (
            session.query(DecisionLog)
            .filter_by(ticker=t)
            .order_by(DecisionLog.timestamp.desc())
            .first()
        )
        if dl is not None:
            return {
                "ticker": t,
                "status": "TRACE",
                "source": "decision_log",
                "decision_id": dl.decision_id,
                "timestamp": dl.timestamp.isoformat() if dl.timestamp else None,
                "final_decision": dl.action,
                "verified": bool(dl.all_quotes_verified),
                "conviction": {
                    "score": dl.conviction_score,
                    "rationale": dl.judge_rationale,
                    "dissenting_opinion": dl.dissenting_opinion,
                },
                "quant_data": _compute_real_quant_factors(t),
            }

    return {
        "ticker": t,
        "status": "NO_COMMITTEE_RUN",
        "verified": False,
        "final_decision": None,
        "source": None,
        "message": f"No stored committee run found for {t} in data/, agent_outputs, or decision_log.",
        "quant_data": _compute_real_quant_factors(t),
        "agents": [
            {"id": "forensic", "role": "Isolated Accounting Auditor (MCA Knowledge Graph)"},
            {"id": "bull", "role": "Growth & Expansion Analyst"},
            {"id": "bear", "role": "Credit & Risk Officer"},
            {"id": "judge", "role": "Lead Portfolio Manager"},
            {"id": "verification", "role": "Quote Verifier (Zero-Math Invariant)"},
        ],
    }


@router.get("/engine/universe-factors")
def get_universe_factors() -> dict[str, Any]:
    """Return real quant factors and stored committee status (never fabricated) for core research universe."""
    tickers = ["TCS", "HDFCBANK", "ICICIBANK", "RELIANCE", "LT", "ITC"]
    results = []
    for sym in tickers:
        trace = get_committee_trace(sym)
        qd = trace.get("quant_data") or _compute_real_quant_factors(sym)
        conv = trace.get("conviction") or {}
        results.append({
            "ticker": sym,
            "sector": qd.get("sector", "Large Cap"),
            "latest_price": qd.get("latest_price"),
            "price_source": qd.get("price_source"),
            "momentum_6m_pct": qd.get("momentum_6m_pct"),
            "volatility_30d_pct": qd.get("volatility_30d_annualized"),
            "composite_score": qd.get("composite_score"),
            "composite_rank": qd.get("composite_rank"),
            "committee_status": trace.get("status"),
            "committee_decision": trace.get("final_decision"),
            "verified": bool(trace.get("verified", False)),
            "conviction": conv.get("conviction"),
            "target_weight_pct": conv.get("position_size_suggestion_pct"),
        })
    return {"universe_size": len(results), "tickers": results}


@router.post("/engine/evaluate/{ticker}")
def evaluate_ticker_committee(ticker: str) -> dict[str, Any]:
    """Return stored committee trace if one exists; never fabricate a synthetic evaluation."""
    t = ticker.upper().strip()
    trace = get_committee_trace(t)
    if trace.get("status") == "NO_COMMITTEE_RUN":
        return {
            "status": "NO_COMMITTEE_RUN",
            "ticker": t,
            "verified": False,
            "final_decision": None,
            "timestamp": datetime.utcnow().isoformat(),
            "trace": trace,
            "message": f"No stored committee run exists for {t}. Run the Saptarishi pipeline to generate a verified trace.",
        }
    return {
        "status": "EVALUATION_COMPLETE",
        "ticker": t,
        "verified": bool(trace.get("verified", False)),
        "final_decision": trace.get("final_decision"),
        "timestamp": datetime.utcnow().isoformat(),
        "trace": trace,
        "message": f"Loaded stored committee trace for {t} from {trace.get('source')}.",
    }


@router.get("/engine/stress")
def get_stress_library() -> dict[str, Any]:
    """Aladdin historical crisis library — parameters, not a fake portfolio run."""
    from src.risk.aladdin_stress_tester import HISTORICAL_CRISIS_LIBRARY

    scenarios = []
    for regime, spec in HISTORICAL_CRISIS_LIBRARY.items():
        scenarios.append({
            "id": regime.value if hasattr(regime, "value") else str(regime),
            "name": spec.name,
            "period": spec.period,
            "duration_trading_days": spec.duration_trading_days,
            "nifty50_drawdown_pct": spec.nifty50_drawdown_pct,
            "midcap_drawdown_pct": spec.midcap_drawdown_pct,
            "fii_outflow_scale_cr": spec.fii_outflow_scale_cr,
            "inr_depreciation_pct": spec.inr_depreciation_pct,
            "vix_peak": spec.vix_peak,
            "sector_shock_multipliers": spec.sector_shock_multipliers,
            "description": spec.description,
        })
    return {
        "count": len(scenarios),
        "scenarios": scenarios,
        "provenance": (
            "src.risk.aladdin_stress_tester.HISTORICAL_CRISIS_LIBRARY. "
            "To score a client, POST /ops/api/v1/client/{id}/stress."
        ),
    }


@router.post("/client/{client_id}/stress")
def stress_client_portfolio(client_id: str) -> dict[str, Any]:
    """Run the Aladdin crisis library against this client's current IBOR weights."""
    from src.risk.aladdin_stress_tester import run_aladdin_stress_test

    snap = value_single_portfolio(client_id)
    holdings = [
        {
            "ticker": h["ticker"],
            "weight": h.get("current_weight_pct") or 0.0,
            "sector": TICKER_SECTOR.get(h["ticker"], "General"),
        }
        for h in snap.get("holdings", [])
        if (h.get("qty") or 0) > 0
    ]
    if not holdings:
        raise HTTPException(
            status_code=400,
            detail="No IBOR holdings to stress. Materialize tax lots first.",
        )
    report = run_aladdin_stress_test(holdings, portfolio_name=client_id)
    payload = report.model_dump() if hasattr(report, "model_dump") else report.dict()
    payload["client_id"] = client_id
    payload["holdings_used"] = holdings
    return payload


# =============================================================================
# MODULE 11: CRM Pipeline & Affluent Discovery Desk
# =============================================================================

_INITIAL_CRM_SEEDS = [
    {
        "lead_id": "LEAD-2026-BLR-01",
        "full_name": "Rohan Mehta",
        "email": "rohan.mehta@techfirm.co",
        "phone": "+91 98450 12891",
        "city": "Bengaluru",
        "portfolio_size_inr": 4_500_000.0,
        "current_broker": "Zerodha",
        "esop_company": "INFY",
        "pipeline_stage": "DISCOVERY_SCHEDULED",
        "assigned_to": "Senior Advisor",
        "notes": "VP Engineering at SaaS startup. Holds heavy Infosys ESOP exposure. Wants quadratic knapsack lockout and §112A LTCG tax harvesting.",
        "call_logs": [
            {
                "timestamp": (datetime.utcnow() - timedelta(hours=6)).isoformat(),
                "caller": "Senior Advisor",
                "notes": "Intro call done. Rohan confirmed ₹45L demat size. Interested in Direct Demat custody instead of mutual fund 2% expense ratio. Scheduled 30-min deep dive.",
                "next_action": "Demo customized ESOP exclusion basket on Thursday 4 PM",
            }
        ],
        "source": "WAITLIST_WEB",
    },
    {
        "lead_id": "LEAD-2026-BOM-02",
        "full_name": "Ananya Iyer",
        "email": "ananya.iyer@corporate-law.in",
        "phone": "+91 98201 44782",
        "city": "Mumbai",
        "portfolio_size_inr": 7_500_000.0,
        "current_broker": "Groww",
        "esop_company": None,
        "pipeline_stage": "CHARTER_INVITED",
        "assigned_to": "Senior Advisor",
        "notes": "Senior Partner at law firm. High tax bracket (30% + surcharge). Impressed by tax loss harvesting paper. Reserved Charter Member Slot #12.",
        "call_logs": [
            {
                "timestamp": (datetime.utcnow() - timedelta(days=1)).isoformat(),
                "caller": "Advisory Desk",
                "notes": "Detailed walkthrough of SEBI RIA non-discretionary model. Reassured that funds remain in her own Demat.",
                "next_action": "Send Charter Beta onboarding packet once SEBI application is filed",
            }
        ],
        "source": "FOUNDER_NETWORK",
    },
    {
        "lead_id": "LEAD-2026-DEL-03",
        "full_name": "Vikramaditya Singhania",
        "email": "vikram@singhania-holdings.com",
        "phone": "+91 98110 99201",
        "city": "Delhi NCR",
        "portfolio_size_inr": 15_000_000.0,
        "current_broker": "ICICI Direct",
        "esop_company": None,
        "pipeline_stage": "KYC_PENDING",
        "assigned_to": "Senior Advisor",
        "notes": "Multi-generational family office branch. Transitioning ₹1.5 Cr from legacy PMS (charging 2.2% management fee) to direct indexing.",
        "call_logs": [
            {
                "timestamp": (datetime.utcnow() - timedelta(days=2)).isoformat(),
                "caller": "Advisory Desk",
                "notes": "Founder call completed. Explained Aladdin stress test and drawdown defense. Client satisfied with fiduciary structure.",
                "next_action": "Collect CKYC identifiers and PAN verification",
            }
        ],
        "source": "DIRECT_OUTREACH",
    },
    {
        "lead_id": "LEAD-2026-HYD-04",
        "full_name": "Siddharth Verma",
        "email": "siddharth.v@fintech.io",
        "phone": "+91 97011 83204",
        "city": "Hyderabad",
        "portfolio_size_inr": 2_200_000.0,
        "current_broker": "Dhan",
        "esop_company": None,
        "pipeline_stage": "WAITLIST",
        "assigned_to": "Senior Advisor",
        "notes": "Signed up via website waitlist. Explored Sapt Alpha momentum signals and backtest charts.",
        "call_logs": [],
        "source": "WAITLIST_WEB",
    },
    {
        "lead_id": "LEAD-2026-PUN-05",
        "full_name": "Pooja Kulkarni",
        "email": "pooja.k@auto-rnd.com",
        "phone": "+91 94220 55102",
        "city": "Pune",
        "portfolio_size_inr": 3_500_000.0,
        "current_broker": "Zerodha",
        "esop_company": "TCS",
        "pipeline_stage": "CONTACTED",
        "assigned_to": "Senior Advisor",
        "notes": "R&D Director. Wants direct equity portfolio with automated rebalancing notifications.",
        "call_logs": [
            {
                "timestamp": (datetime.utcnow() - timedelta(hours=14)).isoformat(),
                "caller": "Advisory Desk",
                "notes": "Sent introductory WhatsApp note and 1-pager PDF. Follow up set for tomorrow.",
                "next_action": "Intro discovery call",
            }
        ],
        "source": "WAITLIST_WEB",
    },
]


def _ensure_crm_seeds(session) -> None:
    """
    Populate demo CRM leads only when settings.ops_seed_demo is explicitly
    enabled (OPS_SEED_DEMO=true). By default no seed rows are ever inserted.
    """
    if not get_settings().ops_seed_demo:
        return
    count = session.query(CRMLead).count()
    if count == 0:
        for seed in _INITIAL_CRM_SEEDS:
            lead = CRMLead(**seed)
            session.add(lead)
        session.flush()


@router.get("/crm/leads")
def get_crm_leads(
    stage: str | None = None,
    search: str | None = None,
    assigned: str | None = None,
    bucket: str | None = None,
    limit: int = Query(default=250, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    """Retrieve the CRM pipeline with stage, open/closed, owner, and search filters."""
    with session_scope() as session:
        q = session.query(CRMLead)
        if stage and stage.upper() != "ALL":
            normalized_stage = stage.upper()
            if normalized_stage not in CRM_LEAD_STAGES:
                raise HTTPException(status_code=400, detail=f"Unsupported CRM stage: {stage}")
            q = q.filter(CRMLead.pipeline_stage == normalized_stage)
        if bucket and bucket.upper() not in {"ALL", "OPEN", "CLOSED"}:
            raise HTTPException(status_code=400, detail="bucket must be OPEN, CLOSED, or ALL")
        if bucket and bucket.upper() == "OPEN":
            q = q.filter(~CRMLead.pipeline_stage.in_(CRM_CLOSED_STAGES))
        elif bucket and bucket.upper() == "CLOSED":
            q = q.filter(CRMLead.pipeline_stage.in_(CRM_CLOSED_STAGES))
        if assigned:
            q = q.filter(CRMLead.assigned_to == assigned) if assigned != "UNASSIGNED" else q.filter(
                CRMLead.assigned_to.is_(None)
            )
        if search:
            s = f"%{search.strip().lower()}%"
            q = q.filter(
                (func.lower(CRMLead.full_name).like(s))
                | (func.lower(CRMLead.email).like(s))
                | (func.lower(CRMLead.phone).like(s))
                | (func.lower(CRMLead.city).like(s))
                | (func.lower(CRMLead.current_broker).like(s))
                | (func.lower(CRMLead.esop_company).like(s))
                | (func.lower(CRMLead.lead_id).like(s))
            )

        total = q.count()
        leads = (
            q.order_by(CRMLead.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        lead_ids = [lead.lead_id for lead in leads]
        tasks = (
            session.query(OpsTask)
            .filter(OpsTask.lead_id.in_(lead_ids), OpsTask.status.in_(("OPEN", "IN_PROGRESS")))
            .filter(OpsTask.due_date.isnot(None))
            .order_by(OpsTask.due_date.asc())
            .all()
        ) if lead_ids else []
        next_due: dict[str, str] = {}
        for task in tasks:
            next_due.setdefault(task.lead_id, task.due_date.isoformat())
        results = [_crm_lead_payload(lead, next_due.get(lead.lead_id)) for lead in leads]

        return {
            "count": total,
            "limit": limit,
            "offset": offset,
            "leads": results,
            "pipeline_stages": ["ALL", *CRM_LEAD_STAGES],
            "closed_stages": sorted(CRM_CLOSED_STAGES),
        }


def _crm_lead_payload(lead: CRMLead, next_action_due: str | None = None) -> dict[str, Any]:
    return {
        "lead_id": lead.lead_id,
        "full_name": lead.full_name,
        "email": lead.email,
        "phone": lead.phone,
        "city": lead.city,
        "portfolio_size_inr": lead.portfolio_size_inr,
        "current_broker": lead.current_broker,
        "esop_company": lead.esop_company,
        "pipeline_stage": lead.pipeline_stage,
        "lead_bucket": "CLOSED" if lead.pipeline_stage in CRM_CLOSED_STAGES else "OPEN",
        "allowed_stage_transitions": sorted(CRM_STAGE_TRANSITIONS.get(lead.pipeline_stage, set())),
        "assigned_to": lead.assigned_to,
        "notes": lead.notes,
        "close_reason": lead.close_reason,
        "call_logs": lead.call_logs or [],
        "source": lead.source,
        "created_at": lead.created_at.isoformat() if lead.created_at else None,
        "updated_at": lead.updated_at.isoformat() if lead.updated_at else None,
        "last_contacted_at": lead.last_contacted_at.isoformat() if lead.last_contacted_at else None,
        "next_action_due": next_action_due,
        "contact_consent": bool(lead.contact_consent),
        "contact_consent_at": (
            lead.contact_consent_at.isoformat() if lead.contact_consent_at else None
        ),
    }


def _validate_crm_stage_change(current: str, target: str) -> None:
    if target not in CRM_LEAD_STAGES:
        raise HTTPException(status_code=400, detail=f"Unsupported CRM stage: {target}")
    if target == "CONVERTED" and current != "CONVERTED":
        raise HTTPException(
            status_code=409,
            detail="Use the lead conversion action to create the client account.",
        )
    if current != target and target not in CRM_STAGE_TRANSITIONS.get(current, set()):
        raise HTTPException(
            status_code=409,
            detail=f"CRM lead cannot transition from {current} to {target}",
        )


@router.get("/crm/requests")
def get_crm_interest_requests(
    status: str | None = None,
    search: str | None = None,
    assigned: str | None = None,
    limit: int = Query(default=250, ge=1, le=500),
) -> dict[str, Any]:
    """List actual web waitlist/inbound interest records without mixing in manually added leads."""
    status_filter = (status or "OPEN").upper()
    if status_filter not in {"ALL", "OPEN", "CLOSED"}:
        raise HTTPException(status_code=400, detail="status must be OPEN, CLOSED, or ALL")

    with session_scope() as session:
        q = session.query(CRMLead).filter(CRMLead.source.like("%WAITLIST_WEB%"))
        if status_filter == "OPEN":
            q = q.filter(~CRMLead.pipeline_stage.in_(CRM_CLOSED_STAGES))
        elif status_filter == "CLOSED":
            q = q.filter(CRMLead.pipeline_stage.in_(CRM_CLOSED_STAGES))
        if assigned:
            q = q.filter(CRMLead.assigned_to == assigned) if assigned != "UNASSIGNED" else q.filter(
                CRMLead.assigned_to.is_(None)
            )
        if search:
            needle = f"%{search.strip().lower()}%"
            q = q.filter(
                func.lower(CRMLead.full_name).like(needle)
                | func.lower(CRMLead.email).like(needle)
                | func.lower(CRMLead.phone).like(needle)
                | func.lower(CRMLead.city).like(needle)
                | func.lower(CRMLead.lead_id).like(needle)
            )
        rows = q.order_by(CRMLead.created_at.desc()).limit(limit).all()
        return {
            "count": len(rows),
            "status_filter": status_filter,
            "requests": [_crm_lead_payload(row) for row in rows],
        }


@router.post("/crm/leads")
def create_crm_lead(
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    """Create a new prospect lead manually in the CRM, deduplicating on normalized email/phone."""
    import uuid
    full_name = str(payload.get("full_name") or "").strip()
    email = str(payload.get("email") or "").strip()
    if not full_name or not email:
        raise HTTPException(status_code=400, detail="full_name and email are required")
    try:
        norm_email = normalize_crm_email(email)
        norm_phone = normalize_indian_mobile(payload.get("phone"))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        size = float(payload.get("portfolio_size_inr") or 0.0)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail="portfolio_size_inr must be a non-negative number",
        ) from exc
    if size < 0:
        raise HTTPException(
            status_code=400,
            detail="portfolio_size_inr must be a non-negative number",
        )
    stage = str(payload.get("pipeline_stage") or "NEW").strip().upper()
    if stage not in CRM_LEAD_STAGES:
        raise HTTPException(status_code=400, detail=f"Unsupported CRM stage: {stage}")
    close_reason = str(payload.get("close_reason") or "").strip()
    if stage in {"LOST", "DISQUALIFIED"} and not close_reason:
        raise HTTPException(
            status_code=400,
            detail="close_reason is required for lost or disqualified leads",
        )
    actor = _resolve_actor(staff, None, "DEV_SALES_STAFF")

    with session_scope() as session:
        existing = session.query(CRMLead).filter(func.lower(CRMLead.email) == norm_email).first()
        if not existing and norm_phone:
            for candidate in session.query(CRMLead).filter(CRMLead.phone.isnot(None)).all():
                try:
                    candidate_phone = normalize_indian_mobile(candidate.phone)
                except ValueError:
                    candidate_phone = None
                if candidate_phone == norm_phone:
                    existing = candidate
                    break

        if existing:
            if size > (existing.portfolio_size_inr or 0.0):
                existing.portfolio_size_inr = size
            for key, attr in (
                ("full_name", "full_name"),
                ("phone", "phone"),
                ("city", "city"),
                ("current_broker", "current_broker"),
                ("esop_company", "esop_company"),
            ):
                value = payload.get(key)
                if value:
                    setattr(existing, attr, str(value).strip())
            if payload.get("notes"):
                existing.notes = (
                    f"{existing.notes}\n{payload['notes']}".strip()
                    if existing.notes
                    else payload["notes"]
                )
            if "WAITLIST_WEB" not in (existing.source or "").split(","):
                existing.source = f"{existing.source or 'MANUAL_ENTRY'},WAITLIST_WEB"[:40]
            existing.updated_at = datetime.utcnow()
            return {"status": "deduplicated", "lead_id": existing.lead_id, "existing": True}

        lead_id = payload.get("lead_id") or f"LEAD-{uuid.uuid4().hex[:8].upper()}"
        lead = CRMLead(
            lead_id=lead_id,
            full_name=full_name[:200],
            email=norm_email or email,
            phone=norm_phone,
            city=(str(payload.get("city") or "India").strip()[:100]),
            portfolio_size_inr=size,
            current_broker=(
                str(payload["current_broker"]).strip()[:50]
                if payload.get("current_broker")
                else None
            ),
            esop_company=(
                str(payload["esop_company"]).strip()[:100]
                if payload.get("esop_company")
                else None
            ),
            pipeline_stage=stage,
            assigned_to=actor,
            notes=(str(payload["notes"]).strip() if payload.get("notes") else None),
            close_reason=close_reason if stage in {"LOST", "DISQUALIFIED"} else None,
            call_logs=[],
            source="MANUAL_ENTRY",
        )
        session.add(lead)

    audit(actor, "CRM_LEAD_CREATED", payload={"lead_id": lead_id, "source": "MANUAL_ENTRY"})
    return {"status": "created", "lead_id": lead_id, "existing": False}


@router.post("/crm/leads/{lead_id}/convert")
def convert_lead_to_client(
    lead_id: str,
    payload: dict[str, Any] = Body(default={}),
    staff: OpsStaff | None = Depends(require_role("SALES", "RIA", "PRINCIPAL_OFFICER")),
) -> dict[str, Any]:
    """Convert a CRM lead into a ClientAccount while preserving call/interaction/note history."""
    import uuid

    from src.db.models import OpsClientNote, OpsInteraction

    actor = _resolve_actor(staff, payload.get("converted_by"), "DEV_SALES_STAFF")
    with session_scope() as session:
        lead = session.query(CRMLead).filter_by(lead_id=lead_id).one_or_none()
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")
        if lead.pipeline_stage == "CONVERTED":
            raise HTTPException(status_code=409, detail="Lead is already converted")

        client_id = payload.get("client_id") or f"CL-{uuid.uuid4().hex[:8].upper()}"
        existing_client = session.query(ClientAccount).filter_by(client_id=client_id).one_or_none()
        if existing_client:
            raise HTTPException(status_code=409, detail=f"ClientAccount {client_id} already exists")

        account = ClientAccount(
            client_id=client_id,
            broker=lead.current_broker,
            last_basket=(payload.get("model_tier") or "CORE").upper()[:16],
            pipeline_phase="MANDATE_ASSIGNED",
        )
        session.add(account)

        # Preserve lead notes & call logs on the new client record
        if lead.notes:
            session.add(OpsClientNote(
                note_id=f"NT-{uuid.uuid4().hex[:8].upper()}",
                client_id=client_id,
                staff_id=actor,
                body=f"[Converted from {lead_id}] {lead.notes}",
            ))
        for entry in (lead.call_logs or []):
            session.add(OpsInteraction(
                interaction_id=f"INT-{uuid.uuid4().hex[:8].upper()}",
                client_id=client_id,
                lead_id=lead_id,
                channel="CALL",
                direction="OUTBOUND",
                summary=f"[{entry.get('caller', 'Advisor')}] {entry.get('notes', '')}",
                staff_id=actor,
                delivery_status="LOGGED",
            ))
        # Link any existing OpsInteraction rows for this lead_id to the new client_id
        session.query(OpsInteraction).filter_by(lead_id=lead_id).update({"client_id": client_id})

        lead.pipeline_stage = "CONVERTED"
        lead.updated_at = datetime.utcnow()

    audit(
        actor,
        "LEAD_CONVERTED_TO_CLIENT",
        target_client_id=client_id,
        payload={"lead_id": lead_id, "client_id": client_id},
    )
    return {
        "status": "converted",
        "lead_id": lead_id,
        "client_id": client_id,
        "converted_by": actor,
    }


@router.patch("/crm/leads/{lead_id}")
def update_crm_lead(
    lead_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    """Update lead stage, notes, or assignment."""
    actor = _resolve_actor(staff, None, "DEV_SALES_STAFF")
    with session_scope() as session:
        lead = session.query(CRMLead).filter_by(lead_id=lead_id).first()
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        if "pipeline_stage" in payload:
            next_stage = str(payload["pipeline_stage"]).upper()
            _validate_crm_stage_change(lead.pipeline_stage, next_stage)
            close_reason = str(payload.get("close_reason") or "").strip()
            if next_stage in {"LOST", "DISQUALIFIED"} and not close_reason:
                raise HTTPException(
                    status_code=400,
                    detail="close_reason is required for lost or disqualified leads",
                )
            lead.pipeline_stage = next_stage
            lead.close_reason = close_reason if next_stage in {"LOST", "DISQUALIFIED"} else None
            lead.last_contacted_at = datetime.utcnow()
        if "notes" in payload:
            lead.notes = payload["notes"]
        if "assigned_to" in payload:
            assigned_to = str(payload["assigned_to"]).strip() if payload["assigned_to"] else None
            if assigned_to and assigned_to != lead.assigned_to:
                active_staff = (
                    session.query(OpsStaff)
                    .filter_by(staff_id=assigned_to, is_active=True)
                    .one_or_none()
                )
                if active_staff is None:
                    raise HTTPException(
                        status_code=400,
                        detail="assigned_to must identify active Ops staff",
                    )
            lead.assigned_to = assigned_to
        if "portfolio_size_inr" in payload:
            try:
                value = float(payload["portfolio_size_inr"])
            except (TypeError, ValueError) as exc:
                raise HTTPException(
                    status_code=400,
                    detail="portfolio_size_inr must be a non-negative number",
                ) from exc
            if value < 0:
                raise HTTPException(
                    status_code=400,
                    detail="portfolio_size_inr must be a non-negative number",
                )
            lead.portfolio_size_inr = value
        if "current_broker" in payload:
            lead.current_broker = payload["current_broker"]

        lead.updated_at = datetime.utcnow()
        stage = lead.pipeline_stage
        assigned_to = lead.assigned_to
    audit(
        actor,
        "CRM_LEAD_UPDATED",
        payload={"lead_id": lead_id, "stage": stage, "assigned_to": assigned_to},
    )
    return {"status": "updated", "lead_id": lead_id, "stage": stage, "assigned_to": assigned_to}


@router.post("/crm/leads/{lead_id}/call-log")
def add_lead_call_log(
    lead_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    """Log notes from a discovery call with the lead."""
    notes = payload.get("notes")
    if not isinstance(notes, str) or not notes.strip():
        raise HTTPException(status_code=400, detail="Notes are required for call log")

    actor = _resolve_actor(staff, None, "DEV_SALES_STAFF")
    caller = staff.name if staff else "Advisory Desk"
    next_action = str(payload["next_action"]).strip() if payload.get("next_action") else None
    due_date = None
    if payload.get("next_action_due"):
        try:
            from datetime import date
            due_date = date.fromisoformat(str(payload["next_action_due"]))
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail="next_action_due must be an ISO date",
            ) from exc
    if bool(next_action) != bool(due_date):
        raise HTTPException(
            status_code=400,
            detail="Provide both next_action and next_action_due to create a scheduled follow-up.",
        )

    with session_scope() as session:
        lead = session.query(CRMLead).filter_by(lead_id=lead_id).first()
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "caller": caller,
            "notes": notes.strip(),
            "next_action": next_action,
            "next_action_due": due_date.isoformat() if due_date else None,
        }
        current_logs = list(lead.call_logs or [])
        current_logs.insert(0, entry)
        lead.call_logs = current_logs
        lead.last_contacted_at = datetime.utcnow()
        lead.updated_at = datetime.utcnow()

        if payload.get("stage_update"):
            next_stage = str(payload["stage_update"]).upper()
            _validate_crm_stage_change(lead.pipeline_stage, next_stage)
            close_reason = str(payload.get("close_reason") or "").strip()
            if next_stage in {"LOST", "DISQUALIFIED"} and not close_reason:
                raise HTTPException(
                    status_code=400,
                    detail="close_reason is required for lost or disqualified leads",
                )
            lead.pipeline_stage = next_stage
            lead.close_reason = close_reason if next_stage in {"LOST", "DISQUALIFIED"} else None

        task_id = None
        if next_action and due_date:
            import uuid
            task_id = f"TSK-{uuid.uuid4().hex[:8].upper()}"
            session.add(
                OpsTask(
                    task_id=task_id,
                    title=str(next_action).strip()[:300],
                    description=f"Follow-up for CRM lead {lead_id}: {notes.strip()}",
                    lead_id=lead_id,
                    assigned_staff_id=staff.staff_id if staff else None,
                    priority="MEDIUM",
                    status="OPEN",
                    source="CRM",
                    due_date=due_date,
                    created_by=actor,
                )
            )
        stage = lead.pipeline_stage
        logs_count = len(current_logs)

    audit(
        actor,
        "CRM_CALL_LOGGED",
        payload={"lead_id": lead_id, "task_id": task_id, "stage": stage},
    )
    return {"status": "logged", "call_logs_count": logs_count, "follow_up_task_id": task_id}


@router.get("/crm/invitations")
def list_crm_invitations(
    lead_id: str | None = None,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> dict[str, Any]:
    with session_scope() as session:
        q = session.query(CRMInvitation)
        if lead_id:
            q = q.filter(CRMInvitation.lead_id == lead_id)
        if status and status.upper() != "ALL":
            normalized = status.upper()
            if normalized not in CRM_INVITATION_STATUSES:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported invitation status: {status}",
                )
            q = q.filter(CRMInvitation.status == normalized)
        rows = q.order_by(CRMInvitation.created_at.desc()).limit(limit).all()
        return {"count": len(rows), "invitations": [_crm_invitation_payload(row) for row in rows]}


def _crm_invitation_payload(invitation: CRMInvitation) -> dict[str, Any]:
    return {
        "invitation_id": invitation.invitation_id,
        "lead_id": invitation.lead_id,
        "channel": invitation.channel,
        "recipient": invitation.recipient,
        "message": invitation.message,
        "status": invitation.status,
        "created_by": invitation.created_by,
        "sent_at": invitation.sent_at.isoformat() if invitation.sent_at else None,
        "responded_at": invitation.responded_at.isoformat() if invitation.responded_at else None,
        "response_notes": invitation.response_notes,
        "created_at": invitation.created_at.isoformat() if invitation.created_at else None,
        "updated_at": invitation.updated_at.isoformat() if invitation.updated_at else None,
    }


@router.post("/crm/leads/{lead_id}/invitations")
def create_crm_invitation(
    lead_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    """Create an invitation draft; SENT is recorded only after staff actually sends it."""
    import uuid

    channel = str(payload.get("channel") or "EMAIL").upper()
    if channel not in {"EMAIL", "WHATSAPP", "PHONE", "OTHER"}:
        raise HTTPException(
            status_code=400,
            detail="channel must be EMAIL, WHATSAPP, PHONE, or OTHER",
        )
    recipient = str(payload.get("recipient") or "").strip()
    message = str(payload.get("message") or "").strip()
    if not recipient:
        raise HTTPException(status_code=400, detail="recipient is required")
    if not message:
        raise HTTPException(status_code=400, detail="message is required")

    actor = _resolve_actor(staff, None, "DEV_SALES_STAFF")
    invitation_id = f"INV-{uuid.uuid4().hex[:10].upper()}"
    with session_scope() as session:
        lead = session.query(CRMLead).filter_by(lead_id=lead_id).one_or_none()
        if lead is None:
            raise HTTPException(status_code=404, detail="Lead not found")
        consent_recorded = False
        if not lead.contact_consent:
            if payload.get("contact_consent_confirmed") is not True:
                raise HTTPException(
                    status_code=403,
                    detail=(
                        "Record the prospect's consent to be contacted before "
                        "creating an invitation."
                    ),
                )
            lead.contact_consent = True
            lead.contact_consent_at = datetime.utcnow()
            consent_recorded = True
        invitation = CRMInvitation(
            invitation_id=invitation_id,
            lead_id=lead_id,
            channel=channel,
            recipient=recipient[:200],
            message=message,
            status="DRAFT",
            created_by=actor,
        )
        session.add(invitation)
        session.flush()
        output = _crm_invitation_payload(invitation)
    audit(
        actor,
        "CRM_INVITATION_DRAFTED",
        payload={
            "lead_id": lead_id,
            "invitation_id": invitation_id,
            "contact_consent_recorded": consent_recorded,
        },
    )
    return {
        "status": "created",
        "invitation": output,
        "delivery_note": "Draft only; no message was sent.",
    }


@router.patch("/crm/invitations/{invitation_id}")
def update_crm_invitation(
    invitation_id: str,
    payload: dict[str, Any],
    staff: OpsStaff | None = Depends(ops_staff_dep),
) -> dict[str, Any]:
    next_status = str(payload.get("status") or "").upper()
    if next_status not in CRM_INVITATION_STATUSES:
        raise HTTPException(status_code=400, detail="A valid invitation status is required")
    actor = _resolve_actor(staff, None, "DEV_SALES_STAFF")
    now = datetime.utcnow()
    with session_scope() as session:
        invitation = (
            session.query(CRMInvitation)
            .filter_by(invitation_id=invitation_id)
            .one_or_none()
        )
        if invitation is None:
            raise HTTPException(status_code=404, detail="Invitation not found")
        allowed = CRM_INVITATION_TRANSITIONS.get(invitation.status, set())
        if next_status != invitation.status and next_status not in allowed:
            raise HTTPException(
                status_code=409,
                detail=f"Invitation cannot transition from {invitation.status} to {next_status}",
            )
        if next_status in {"ACCEPTED", "DECLINED"} and not payload.get("response_notes"):
            raise HTTPException(
                status_code=400,
                detail="response_notes are required for a recorded response",
            )
        invitation.status = next_status
        delivery_note = "Status updated."
        if next_status == "SENT" and invitation.sent_at is None:
            invitation.sent_at = now
            if invitation.channel == "EMAIL" and payload.get("dispatch_now", True):
                from src.crucible.notifications import send_email_ses

                ses_res = send_email_ses(
                    to_email=invitation.recipient,
                    subject="Your SikkaWealth Charter Invitation",
                    html_body=f"<p>{invitation.message}</p><p><a href='https://sikkawealth.com/app'>Open SikkaWealth</a></p>",
                    text_body=invitation.message,
                )
                delivery_note = f"Email dispatch: {ses_res.get('status', 'QUEUED')}"
        if next_status in {"ACCEPTED", "DECLINED"}:
            invitation.responded_at = now
            invitation.response_notes = str(payload["response_notes"]).strip()
        elif "response_notes" in payload:
            invitation.response_notes = str(payload["response_notes"]).strip() or None
        invitation.updated_at = now
        session.flush()
        output = _crm_invitation_payload(invitation)
    audit(
        actor,
        "CRM_INVITATION_STATUS_UPDATED",
        payload={"invitation_id": invitation_id, "status": next_status},
    )
    return {
        "status": "updated",
        "invitation": output,
        "delivery_note": delivery_note,
    }


@router.get("/crm/stats")
def get_crm_stats() -> dict[str, Any]:
    """High-level CRM metrics: Pipeline AUM, Charter slots, Stage breakdown. Read-only: never seeds."""
    with session_scope() as session:
        leads = session.query(CRMLead).all()

        total_aum = sum(l.portfolio_size_inr or 0.0 for l in leads)
        stage_counts: dict[str, int] = {}
        for l in leads:
            stage_counts[l.pipeline_stage] = stage_counts.get(l.pipeline_stage, 0) + 1

        hni_count = sum(1 for l in leads if (l.portfolio_size_inr or 0) >= 2_500_000)
        charter_reserved = stage_counts.get("CHARTER_INVITED", 0) + stage_counts.get("KYC_PENDING", 0) + stage_counts.get("CONVERTED", 0)

        return {
            "total_leads": len(leads),
            "pipeline_aum_cr": round(total_aum / 10_000_000.0, 2),
            "high_intent_hniz_count": hni_count,
            "charter_slots_reserved": charter_reserved,
            "charter_slots_target": get_settings().charter_slots_target,
            "stage_breakdown": stage_counts,
            "provenance": (
                "Raw crm_leads rows. Demo seed leads are only inserted when "
                f"OPS_SEED_DEMO=true (currently {'enabled' if get_settings().ops_seed_demo else 'disabled'})."
            ),
        }


# =============================================================================
# MODULE 12: Real-Time User Telemetry & Funnel Stream (PostgreSQL Backed)
# =============================================================================

_INITIAL_TELEMETRY_SEEDS = [
    {
        "session_id": "SES-9821-MUM",
        "event_type": "TAX_HARVESTER_SIMULATED",
        "page_path": "/",
        "metadata_payload": {"portfolio_inr": 2_500_000, "estimated_ltcg_savings_inr": 15_625, "broker": "Zerodha"},
        "ip_address": "49.36.12.8",
        "geo_city": "Mumbai",
        "mins_ago": 2,
    },
    {
        "session_id": "SES-7123-BLR",
        "event_type": "WAITLIST_SUBMITTED",
        "page_path": "/waitlist",
        "metadata_payload": {"portfolio_inr": 4_500_000, "broker": "Zerodha"},
        "ip_address": "106.51.78.20",
        "geo_city": "Bengaluru",
        "mins_ago": 7,
    },
    {
        "session_id": "SES-4190-DEL",
        "event_type": "KNAPSACK_RUN",
        "page_path": "/allocator",
        "metadata_payload": {"basket": "CORE", "risk_tolerance": "HIGH", "esop_locked": ["INFY"]},
        "ip_address": "122.161.45.19",
        "geo_city": "Delhi NCR",
        "mins_ago": 15,
    },
    {
        "session_id": "SES-3312-HYD",
        "event_type": "PORTFOLIO_EXPLORED",
        "page_path": "/",
        "metadata_payload": {"basket": "SHIELD", "drawdown_tolerance_pct": -6.5},
        "ip_address": "183.82.112.5",
        "geo_city": "Hyderabad",
        "mins_ago": 24,
    },
    {
        "session_id": "SES-1029-PUN",
        "event_type": "PAGE_VIEW",
        "page_path": "/security",
        "metadata_payload": {"dwell_time_sec": 84, "section": "Direct Demat Custody"},
        "ip_address": "14.139.120.3",
        "geo_city": "Pune",
        "mins_ago": 36,
    },
    {
        "session_id": "SES-8821-BLR",
        "event_type": "WAITLIST_MODAL_OPENED",
        "page_path": "/",
        "metadata_payload": {"source_cta": "Navbar Charter Slot"},
        "ip_address": "49.207.210.12",
        "geo_city": "Bengaluru",
        "mins_ago": 48,
    },
]


def _ensure_telemetry_seeds(session) -> None:
    """
    Populate demo telemetry events only when settings.ops_seed_demo is
    explicitly enabled (OPS_SEED_DEMO=true). By default no seed rows are
    ever inserted — telemetry endpoints report honest zeros when empty.
    """
    if not get_settings().ops_seed_demo:
        return
    count = session.query(UserActivityEvent).count()
    if count == 0:
        for seed in _INITIAL_TELEMETRY_SEEDS:
            mins = seed.pop("mins_ago", 5)
            evt = UserActivityEvent(
                session_id=seed["session_id"],
                event_type=seed["event_type"],
                page_path=seed["page_path"],
                metadata_payload=seed["metadata_payload"],
                ip_address=seed["ip_address"],
                geo_city=seed["geo_city"],
                timestamp=datetime.utcnow() - timedelta(minutes=mins),
            )
            session.add(evt)
        session.flush()


def _telemetry_provenance() -> str:
    settings = get_settings()
    return (
        "Raw user_activity_events / crm_leads rows — no synthetic floors or "
        "fabricated minimums. Demo seed rows (fake sessions/IPs) are only "
        f"inserted when OPS_SEED_DEMO=true (currently {'enabled' if settings.ops_seed_demo else 'disabled'})."
    )


@router.get("/telemetry/live")
def get_telemetry_live_stream(
    limit: int = 50,
    event_type: str | None = None,
) -> dict[str, Any]:
    """Real-time pulse of user actions streaming into PostgreSQL. Read-only: never seeds."""
    with session_scope() as session:
        q = session.query(UserActivityEvent)
        if event_type and event_type.upper() != "ALL":
            q = q.filter(UserActivityEvent.event_type == event_type.upper())

        events = q.order_by(UserActivityEvent.timestamp.desc()).limit(limit).all()

        results = []
        for e in events:
            results.append({
                "id": e.id,
                "session_id": e.session_id,
                "event_type": e.event_type,
                "page_path": e.page_path,
                "metadata": e.metadata_payload or {},
                "geo_city": e.geo_city or "India",
                "ip_address": e.ip_address,
                "timestamp": e.timestamp.isoformat() if e.timestamp else None,
            })

        return {
            "count": len(results),
            "stream": results,
            "active_now_estimate": len({r["session_id"] for r in results}),
            "provenance": _telemetry_provenance(),
        }


@router.get("/telemetry/funnel")
def get_telemetry_funnel() -> dict[str, Any]:
    """Conversion funnel drop-off analysis from landing page to Charter conversion. Read-only: never seeds."""
    with session_scope() as session:

        # Count events by type — real counts only, no hardcoded floors
        page_views = session.query(UserActivityEvent).filter(UserActivityEvent.event_type.in_(["PAGE_VIEW", "HERO_EXPLORED"])).count()
        portfolio_explored = session.query(UserActivityEvent).filter_by(event_type="PORTFOLIO_EXPLORED").count()
        tax_simulated = session.query(UserActivityEvent).filter_by(event_type="TAX_HARVESTER_SIMULATED").count()
        waitlist_opened = session.query(UserActivityEvent).filter_by(event_type="WAITLIST_MODAL_OPENED").count()
        waitlist_submitted = session.query(CRMLead).count()
        discovery_done = session.query(CRMLead).filter(CRMLead.pipeline_stage.in_(["DISCOVERY_SCHEDULED", "CHARTER_INVITED", "KYC_PENDING", "CONVERTED"])).count()

        def _pct(part: int) -> float:
            return round((part / page_views) * 100, 1) if page_views > 0 else 0.0

        funnel_steps = [
            {"step": 1, "name": "Landing Page Visitors", "count": page_views, "pct_of_top": 100.0 if page_views > 0 else 0.0},
            {"step": 2, "name": "Explored Portfolios / Factors", "count": portfolio_explored, "pct_of_top": _pct(portfolio_explored)},
            {"step": 3, "name": "Simulated Tax Harvester", "count": tax_simulated, "pct_of_top": _pct(tax_simulated)},
            {"step": 4, "name": "Opened Charter Waitlist CTA", "count": waitlist_opened, "pct_of_top": _pct(waitlist_opened)},
            {"step": 5, "name": "Submitted Founding Waitlist", "count": waitlist_submitted, "pct_of_top": _pct(waitlist_submitted)},
            {"step": 6, "name": "Completed Discovery Call", "count": discovery_done, "pct_of_top": _pct(discovery_done)},
        ]

        return {
            "top_of_funnel": page_views,
            "overall_conversion_pct": round((waitlist_submitted / page_views) * 100, 2) if page_views > 0 else 0.0,
            "funnel_steps": funnel_steps,
            "provenance": _telemetry_provenance(),
        }


@router.get("/telemetry/radar")
def get_high_intent_radar() -> dict[str, Any]:
    """Radar for high-intent visitors (capital >= ₹10L or multi-feature sessions). Read-only: never seeds."""
    with session_scope() as session:
        events = session.query(UserActivityEvent).order_by(UserActivityEvent.timestamp.desc()).limit(100).all()

        high_intent = []
        for e in events:
            meta = e.metadata_payload or {}
            port = meta.get("portfolio_inr") or meta.get("portfolio_size_inr") or 0
            if port >= 1_000_000 or e.event_type in ["WAITLIST_SUBMITTED", "KNAPSACK_RUN"]:
                high_intent.append({
                    "session_id": e.session_id,
                    "event_type": e.event_type,
                    "city": e.geo_city or "India",
                    "capital_inr": port,
                    "broker": meta.get("broker") or "Direct Demat",
                    "timestamp": e.timestamp.isoformat() if e.timestamp else None,
                })

        return {
            "radar_hits_count": len(high_intent),
            "signals": high_intent[:10],
            "provenance": _telemetry_provenance(),
        }


@router.get("/engine/custom-policies")
def get_custom_portfolio_policies() -> dict[str, Any]:
    """List Crucible optimization methods, goal policies, and custom universe for Ops."""
    from src.portfolio.crucible_allocator import OptimizationMethod
    from src.portfolio.rebalance_policies import (
        CUSTOM_EQUITY_UNIVERSE,
        RebalanceGoal,
        RebalanceMethod,
    )

    return {
        "optimizers": [m.value for m in OptimizationMethod],
        "goals": [g.value for g in RebalanceGoal],
        "rebalance_methods": [m.value for m in RebalanceMethod],
        "universe_count": len(CUSTOM_EQUITY_UNIVERSE),
        "universe": CUSTOM_EQUITY_UNIVERSE,
    }


@router.post("/engine/custom-backtest")
def ops_run_custom_backtest(payload: dict[str, Any]) -> dict[str, Any]:
    """Allow Ops Console to backtest any 3-basket or custom AI portfolio allocation."""
    from src.crucible.custom_portfolio_service import (
        BacktestPortfolioRequest,
        backtest_any_portfolio,
    )

    req = BacktestPortfolioRequest(**payload)
    return backtest_any_portfolio(req)


@router.get("/market/quote")
async def ops_get_nse_quote(
    symbol: str = Query(..., min_length=1, max_length=32),
) -> dict[str, Any]:
    """Fetch Ops Terminal equity quote via NSE MCP with 60s Redis/in-memory cache."""
    from src.integrations.nse_mcp_client import NseMcpClient, NseMcpError

    try:
        return await NseMcpClient().get_quote(symbol)
    except NseMcpError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/engine/crucible-backtest")
async def ops_run_crucible_mcp_backtest(payload: dict[str, Any]) -> dict[str, Any]:
    """Run an ad-hoc backtest via Crucible Remote MCP (`run_backtest`)."""
    from src.integrations.crucible_mcp_client import CrucibleMcpClient, CrucibleMcpError

    try:
        return await CrucibleMcpClient().run_backtest_async(
            market=str(payload.get("market") or "INDIA"),
            symbols=payload.get("symbols"),
            weights=payload.get("weights"),
            start_date=payload.get("start_date"),
            end_date=payload.get("end_date"),
            initial_capital=float(payload.get("initial_capital") or 1_000_000.0),
        )
    except CrucibleMcpError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
