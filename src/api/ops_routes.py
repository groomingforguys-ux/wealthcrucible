"""
Internal Operations Console API Routes
========================================
Serves the private Ops Console (ops.wealthcrucible.com).
JWT-authenticated, RBAC-enforced, SSE-capable.

Core Modules:
  1. Firm-Wide AUM & Universe Drift Monitor
  2. Advisory Staging & Principal Officer Sign-Off (Batch Approval)
  3. Execution Drop-off Tracker (1-Tap Deep-Link Pipeline)
  4. AA Reconciliation Viewer & Resolution
  5. Feed & Pipeline Health Monitor
  6. SEBI Audit Export

RBAC Matrix:
  PRINCIPAL_OFFICER   — full access, batch approve
  PORTFOLIO_MANAGER   — view + drill-down, no approve
  COMPLIANCE_AUDITOR  — audit vault + PII access
  OPS_SUPPORT         — health monitor + execution tracker
"""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, HTTPException

from src.crucible.valuation_engine import (
    DEFAULT_UNIVERSE,
    refresh_ibor_holdings,
    value_all_portfolios,
    value_single_portfolio,
)
from src.db.models import (
    AARecurringConsent,
    AdvisoryProposal,
    ClientAccount,
    ClientTaxLotRow,
    IborHolding,
    OpsAuditLog,
    OpsStaff,
    RebalanceDeepLink,
    ReconciliationEvent,
)
from src.db.redis import get_redis_health
from src.db.session import session_scope

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ops/api/v1", tags=["ops-console"])

FIRM_UNIVERSE = DEFAULT_UNIVERSE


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
        accounts = session.query(ClientAccount).filter(
            ClientAccount.pipeline_phase.in_(
                ["EXECUTED", "ACTIVE", "PORTFOLIO_SYNTHESIZED"]
            )
        ).all()
        client_ids = [a.client_id for a in accounts]
        mandate_counts: dict[str, int] = {}
        for a in accounts:
            key = a.last_basket or "UNASSIGNED"
            mandate_counts[key] = mandate_counts.get(key, 0) + 1

    if not client_ids:
        return {
            "total_aum_inr": 0,
            "total_clients": 0,
            "active_mandates": {},
            "drift_summary": {"above_threshold": 0, "approaching": 0, "in_band": 0},
            "redis": get_redis_health(),
            "top_drift_clients": [],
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
        "top_drift_clients": sorted(
            valuations,
            key=lambda v: v["absolute_drift_pct"],
            reverse=True,
        )[:20],
    }


@router.get("/client/{client_id}/portfolio")
def get_client_portfolio(client_id: str) -> dict[str, Any]:
    """
    Detailed portfolio view for a single client.
    Includes per-holding valuation, weights, drift, and P&L.
    """
    return value_single_portfolio(client_id)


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
                    "created_at": p.created_at.isoformat(),
                    "orders_count": len(p.payload.get("orders", [])) if p.payload else 0,
                }
                for p in proposals
            ],
        }


@router.post("/staging/approve-batch")
def approve_batch_dispatch(
    client_ids: list[str],
    approved_by: str,
    dispatch_via: str = "WHATSAPP",
    gateway: str = "SMALLCASE",
) -> dict[str, Any]:
    """
    Principal Officer batch-approves rebalance proposals
    and dispatches 1-tap deep-links to clients.

    Only staff with role PRINCIPAL_OFFICER can execute this.
    All approvals are immutably logged in ops_audit_log.
    """
    from src.crucible.deeplink_factory import generate_deep_link

    # Verify approver is Principal Officer
    with session_scope() as session:
        staff = session.query(OpsStaff).filter_by(
            staff_id=approved_by, is_active=True
        ).one_or_none()
        if not staff or staff.role != "PRINCIPAL_OFFICER":
            raise HTTPException(
                status_code=403,
                detail="Only the Principal Officer can approve batch dispatches. "
                       "SEBI RIA Regulation 22A requires designated sign-off."
            )

    batch_id = f"BATCH_{datetime.utcnow().strftime('%Y%m%d_%H%M')}_{len(client_ids)}"
    results = []

    for cid in client_ids:
        # Find latest pending proposal for this client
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
            proposal_id = proposal.proposal_id

        try:
            link = generate_deep_link(
                client_id=cid,
                proposal_id=proposal_id,
                gateway=gateway,
                approved_by=approved_by,
                batch_id=batch_id,
            )
            results.append({
                "client_id": cid,
                "status": "LINK_CREATED",
                "link_id": link["link_id"],
                "short_url": link["short_url"],
            })
        except Exception as exc:
            logger.warning("[Ops] Deep-link error for %s: %s", cid, exc)
            results.append({"client_id": cid, "status": "ERROR", "error": str(exc)})

    # Immutable audit log for the batch approval
    with session_scope() as session:
        session.add(OpsAuditLog(
            staff_id=approved_by,
            action="BATCH_DISPATCHED",
            target_batch_id=batch_id,
            payload={
                "client_count": len(client_ids),
                "gateway": gateway,
                "dispatch_via": dispatch_via,
                "links_created": sum(1 for r in results if r["status"] == "LINK_CREATED"),
                "errors": sum(1 for r in results if r["status"] == "ERROR"),
            },
            hash_signature=hashlib.sha256(
                f"{approved_by}:{batch_id}:{len(client_ids)}".encode()
            ).hexdigest(),
        ))

    return {
        "batch_id": batch_id,
        "total_clients": len(client_ids),
        "links_created": sum(1 for r in results if r["status"] == "LINK_CREATED"),
        "errors": sum(1 for r in results if r["status"] == "ERROR"),
        "results": results,
    }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 3: Execution Drop-off Tracker
# ═══════════════════════════════════════════════════════════════════════

@router.get("/execution/tracker")
def get_execution_tracker(
    batch_id: str | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    """
    Real-time pipeline state tracking for 1-tap deep-links.
    Shows conversion funnel: DISPATCHED → OPENED → EXECUTED → SETTLED
    """
    with session_scope() as session:
        query = session.query(RebalanceDeepLink)
        if batch_id:
            query = query.filter_by(batch_id=batch_id)

        links = (
            query.order_by(RebalanceDeepLink.approved_at.desc())
            .limit(limit)
            .all()
        )

        state_counts: dict[str, int] = {}
        link_details = []
        for link in links:
            state_counts[link.state] = state_counts.get(link.state, 0) + 1
            link_details.append({
                "link_id": link.link_id,
                "client_id": link.client_id,
                "proposal_id": link.proposal_id,
                "state": link.state,
                "gateway": link.gateway_provider,
                "short_url": link.short_url,
                "approved_by": link.approved_by,
                "dispatched_via": link.dispatched_via,
                "dispatched_at": link.dispatched_at.isoformat() if link.dispatched_at else None,
                "opened_at": link.opened_at.isoformat() if link.opened_at else None,
                "executed_at": link.executed_at.isoformat() if link.executed_at else None,
                "expires_at": link.expires_at.isoformat(),
            })

    total = len(links)
    executed = state_counts.get("EXECUTED", 0) + state_counts.get("SETTLED", 0)

    return {
        "batch_id": batch_id,
        "total_links": total,
        "state_distribution": state_counts,
        "conversion_rate_pct": round(executed / total * 100, 1) if total > 0 else 0,
        "links": link_details,
    }


# ═══════════════════════════════════════════════════════════════════════
# MODULE 4: AA Reconciliation Viewer
# ═══════════════════════════════════════════════════════════════════════

@router.get("/reconciliation/events")
def get_reconciliation_events(
    status: str = "PENDING",
    limit: int = 50,
) -> dict[str, Any]:
    """List reconciliation discrepancies, filterable by resolution status."""
    with session_scope() as session:
        events = (
            session.query(ReconciliationEvent)
            .filter_by(resolution=status)
            .order_by(ReconciliationEvent.detected_at.desc())
            .limit(limit)
            .all()
        )
        return {
            "total": len(events),
            "filter_status": status,
            "events": [
                {
                    "id": e.id,
                    "client_id": e.client_id,
                    "ticker": e.ticker,
                    "event_type": e.event_type,
                    "ibor_qty": e.ibor_qty,
                    "demat_qty": e.demat_qty,
                    "delta": e.delta,
                    "resolution": e.resolution,
                    "resolved_by": e.resolved_by,
                    "detected_at": e.detected_at.isoformat(),
                    "resolved_at": e.resolved_at.isoformat() if e.resolved_at else None,
                }
                for e in events
            ],
        }


@router.post("/reconciliation/resolve/{event_id}")
def resolve_recon_event(
    event_id: int,
    resolution: str,
    resolved_by: str,
) -> dict[str, Any]:
    """Resolve a reconciliation discrepancy from the Ops Console."""
    from src.workers.aa_reconciliation_worker import resolve_reconciliation_event
    result = resolve_reconciliation_event(event_id, resolution, resolved_by)

    # Log the resolution action
    with session_scope() as session:
        session.add(OpsAuditLog(
            staff_id=resolved_by,
            action="RECON_RESOLVED",
            payload={"event_id": event_id, "resolution": resolution},
            hash_signature=hashlib.sha256(
                f"{resolved_by}:RECON:{event_id}:{resolution}".encode()
            ).hexdigest(),
        ))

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
    market = get_market_session()

    # Database health
    db_health = "healthy"
    db_stats: dict[str, Any] = {}
    try:
        with session_scope() as session:
            client_count = session.query(ClientAccount).count()
            lot_count = session.query(ClientTaxLotRow).count()
            ibor_count = session.query(IborHolding).count()
            db_stats = {
                "total_clients": client_count,
                "total_tax_lots": lot_count,
                "ibor_holdings": ibor_count,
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
        "valuation_engine": {
            "universe_size": len(FIRM_UNIVERSE),
            "universe_tickers": FIRM_UNIVERSE,
        },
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
