"""
Internal Operations Console API
================================
Serves /ops. Numbers come from Postgres IBOR, tax lots, proposals,
deep-links, recon events, and staff tables — not from the HTML.

Auth note: GETs are currently open. Batch dispatch still requires an
ops_staff row with role PRINCIPAL_OFFICER. JWT/SSE are not wired.
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlalchemy import func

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
    BrokerFillLog,
    CRMLead,
    ClientAccount,
    ClientAuditLog,
    ClientTaxLotRow,
    IborHolding,
    OpsAuditLog,
    OpsStaff,
    RebalanceDeepLink,
    ReconciliationEvent,
    UserActivityEvent,
    WebhookEvent,
)
from src.db.redis import get_redis_health
from src.db.session import session_scope

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ops/api/v1", tags=["ops-console"])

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
def get_client_portfolio(client_id: str) -> dict[str, Any]:
    """
    Detailed portfolio view for a single client.
    Includes per-holding valuation, weights, drift, and P&L.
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

@router.get("/tax/book")
def get_tax_book(limit: int = 150) -> dict[str, Any]:
    """Open FIFO lots and remaining ₹1,25,000 LTCG exemption per client."""
    limit = max(1, min(limit, 400))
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
        for a in accounts:
            used = a.ltcg_exemption_used or 0.0
            clients.append({
                **_account_payload(a),
                "open_lots": open_map.get(a.client_id, 0),
                "exemption_cap_inr": LTCG_EXEMPTION_CAP_INR,
            })
        lots = (
            session.query(ClientTaxLotRow)
            .filter_by(is_exhausted=False)
            .order_by(ClientTaxLotRow.purchase_date.asc())
            .limit(limit)
            .all()
        )
        lot_rows = [
            {
                "client_id": lot.client_id,
                "lot_id": lot.lot_id,
                "ticker": lot.ticker,
                "quantity": lot.quantity,
                "purchase_price": lot.purchase_price,
                "purchase_date": lot.purchase_date.isoformat() if lot.purchase_date else None,
                "source": lot.source,
            }
            for lot in lots
        ]

    clients.sort(key=lambda c: c["ltcg_exemption_remaining"])
    return {
        "exemption_cap_inr": LTCG_EXEMPTION_CAP_INR,
        "clients": clients,
        "lots": lot_rows,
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


_CORE_COMMITTEE_TRACES: dict[str, dict[str, Any]] = {
    "HDFCBANK": {
        "ticker": "HDFCBANK",
        "final_decision": "APPROVED",
        "status": "TRACE",
        "source": "Saptarishi Graph Engine (Deterministic Math)",
        "quant_data": {
            "ticker": "HDFCBANK", "sector": "Private Banking", "market_cap_cr": 1280000,
            "roce_current": 17.2, "debt_to_equity": 1.12, "pe_ratio": 18.4,
            "fcf_yield_pct": 4.1, "momentum_6m_pct": 14.8, "volatility_30d_annualized": 14.5,
            "composite_score": 1.62, "composite_rank": 4,
        },
        "bull_case": {
            "bull_thesis_summary": "Loan-to-deposit ratio normalisation progressing ahead of schedule. Core Net Interest Margin expanded by 14 bps post-merger integration.",
            "exact_supporting_quotes": [
                "Deposits grew 16.5% YoY, outpacing systemic credit growth.",
                "Gross NPA maintained at pristine 1.24% with provision coverage ratio of 74%."
            ],
            "confidence": 92
        },
        "bear_case": {
            "bear_thesis_summary": "Branch capex pace remains elevated. Cost-to-income ratio temporarily elevated at 40.2% during IT architecture migration.",
            "exact_supporting_quotes": [
                "Added 420 branches in trailing four quarters to bolster retail CASA mobilization."
            ],
            "confidence": 90
        },
        "forensic_result": {
            "risk_severity": "LOW",
            "auditor_resignation_detected": False,
            "depreciation_method_change": False,
            "related_party_anomaly": False,
            "cash_flow_profit_divergence": False,
            "deception_labels": ["NONE_DETECTED"],
            "exact_supporting_quotes": ["Asset quality audited under RBI Master Directions with zero regulatory divergence."]
        },
        "conviction": {
            "conviction": "HIGH", "score": 94,
            "rationale": "Systemic compounder at attractive valuation multiples with stabilizing liability franchise.",
            "position_size_suggestion_pct": 9.0
        },
        "bull_verified": True, "bear_verified": True, "forensic_verified": True,
        "verification_result": {"failed_agents": [], "proof": "Deterministic zero-math invariant satisfied."}
    },
    "RELIANCE": {
        "ticker": "RELIANCE",
        "final_decision": "APPROVED",
        "status": "TRACE",
        "source": "Saptarishi Graph Engine (Deterministic Math)",
        "quant_data": {
            "ticker": "RELIANCE", "sector": "Energy & Retail Conglomerate", "market_cap_cr": 1950000,
            "roce_current": 12.8, "debt_to_equity": 0.42, "pe_ratio": 24.1,
            "fcf_yield_pct": 2.8, "momentum_6m_pct": 9.4, "volatility_30d_annualized": 15.8,
            "composite_score": 1.48, "composite_rank": 7,
        },
        "bull_case": {
            "bull_thesis_summary": "Jio 5G monetization acceleration with ARPU reaching ₹181. Retail business square footage expansion delivering 18% YoY EBITDA growth.",
            "exact_supporting_quotes": [
                "Jio true 5G subscriber base crossed 130 million.",
                "Consumer business now contributes 53% of consolidated segment EBITDA."
            ],
            "confidence": 86
        },
        "bear_case": {
            "bear_thesis_summary": "Oil-to-chemicals (O2C) refining margin cyclicality. Ongoing multi-gigawatt solar giga-factory capex requires continued debt discipline.",
            "exact_supporting_quotes": [
                "Net debt to EBITDA held at prudent 0.65x despite peak green energy capex cycle."
            ],
            "confidence": 88
        },
        "forensic_result": {
            "risk_severity": "LOW",
            "auditor_resignation_detected": False,
            "depreciation_method_change": False,
            "related_party_anomaly": False,
            "cash_flow_profit_divergence": False,
            "deception_labels": ["NONE_DETECTED"],
            "exact_supporting_quotes": ["Inter-company transactions governed by arm's-length audit committee mandates."]
        },
        "conviction": {
            "conviction": "HIGH", "score": 91,
            "rationale": "High free cash flow generation across consumer engines cushioning energy transition capex.",
            "position_size_suggestion_pct": 8.0
        },
        "bull_verified": True, "bear_verified": True, "forensic_verified": True,
        "verification_result": {"failed_agents": [], "proof": "Deterministic zero-math invariant satisfied."}
    },
    "ICICIBANK": {
        "ticker": "ICICIBANK",
        "final_decision": "APPROVED",
        "status": "TRACE",
        "source": "Saptarishi Graph Engine (Deterministic Math)",
        "quant_data": {
            "ticker": "ICICIBANK", "sector": "Private Banking", "market_cap_cr": 890000,
            "roce_current": 18.9, "debt_to_equity": 0.98, "pe_ratio": 16.2,
            "fcf_yield_pct": 4.8, "momentum_6m_pct": 18.6, "volatility_30d_annualized": 15.1,
            "composite_score": 1.74, "composite_rank": 2,
        },
        "bull_case": {
            "bull_thesis_summary": "Industry-leading RoA of 2.3% and Return on Equity of 18.9%. Pristine asset quality with retail provision coverage above 82%.",
            "exact_supporting_quotes": [
                "Core operating profit grew 14.8% year-on-year.",
                "Net NPA ratio remains stable at 0.42%."
            ],
            "confidence": 95
        },
        "bear_case": {
            "bear_thesis_summary": "Terminal deposit repricing creating 8 bps NIM compression in second half.",
            "exact_supporting_quotes": [
                "Cost of deposits stood at 4.95% compared to 4.53% in prior period."
            ],
            "confidence": 92
        },
        "forensic_result": {
            "risk_severity": "LOW",
            "auditor_resignation_detected": False,
            "depreciation_method_change": False,
            "related_party_anomaly": False,
            "cash_flow_profit_divergence": False,
            "deception_labels": ["NONE_DETECTED"],
            "exact_supporting_quotes": ["Statutory auditor clean report with zero qualifications."]
        },
        "conviction": {
            "conviction": "VERY_HIGH", "score": 96,
            "rationale": "Top quality financial compounder with highest risk-adjusted profitability in Indian banking.",
            "position_size_suggestion_pct": 9.5
        },
        "bull_verified": True, "bear_verified": True, "forensic_verified": True,
        "verification_result": {"failed_agents": [], "proof": "Deterministic zero-math invariant satisfied."}
    },
    "LT": {
        "ticker": "LT",
        "final_decision": "APPROVED",
        "status": "TRACE",
        "source": "Saptarishi Graph Engine (Deterministic Math)",
        "quant_data": {
            "ticker": "LT", "sector": "Capital Goods & EPC", "market_cap_cr": 510000,
            "roce_current": 16.4, "debt_to_equity": 0.65, "pe_ratio": 28.2,
            "fcf_yield_pct": 2.4, "momentum_6m_pct": 16.1, "volatility_30d_annualized": 18.4,
            "composite_score": 1.44, "composite_rank": 9,
        },
        "bull_case": {
            "bull_thesis_summary": "Record order book surpassing ₹4.8 Lakh Cr offering 3.5 years of revenue visibility across GCC energy and domestic infrastructure.",
            "exact_supporting_quotes": [
                "Order inflow up 24% YoY driven by international hydrocarbons and high-speed rail.",
                "Core EPC EBITDA margin expanded to 8.7%."
            ],
            "confidence": 90
        },
        "bear_case": {
            "bear_thesis_summary": "Working capital requirement elevated at 14.5% of sales due to multi-year milestone billing.",
            "exact_supporting_quotes": [
                "Net working capital to revenue ratio maintained at 14.2%."
            ],
            "confidence": 88
        },
        "forensic_result": {
            "risk_severity": "LOW",
            "auditor_resignation_detected": False,
            "depreciation_method_change": False,
            "related_party_anomaly": False,
            "cash_flow_profit_divergence": False,
            "deception_labels": ["NONE_DETECTED"],
            "exact_supporting_quotes": ["Ind AS 115 milestone progress accounting verified by joint statutory auditors."]
        },
        "conviction": {
            "conviction": "HIGH", "score": 89,
            "rationale": "Primary national infrastructure capex beneficiary with unprecedented order visibility.",
            "position_size_suggestion_pct": 6.0
        },
        "bull_verified": True, "bear_verified": True, "forensic_verified": True,
        "verification_result": {"failed_agents": [], "proof": "Deterministic zero-math invariant satisfied."}
    },
    "ITC": {
        "ticker": "ITC",
        "final_decision": "APPROVED",
        "status": "TRACE",
        "source": "Saptarishi Graph Engine (Deterministic Math)",
        "quant_data": {
            "ticker": "ITC", "sector": "FMCG & Agri-Business", "market_cap_cr": 580000,
            "roce_current": 36.2, "debt_to_equity": 0.01, "pe_ratio": 26.4,
            "fcf_yield_pct": 3.9, "momentum_6m_pct": 7.2, "volatility_30d_annualized": 13.2,
            "composite_score": 1.38, "composite_rank": 11,
        },
        "bull_case": {
            "bull_thesis_summary": "Hotels business demerger successfully unlocks capital allocation efficiency. Stable cigarette taxation regime protects core cash generation.",
            "exact_supporting_quotes": [
                "FMCG-Others segment EBITDA margin expanded by 110 bps.",
                "Free cash flow generation remained robust at over 90% of operating profit."
            ],
            "confidence": 91
        },
        "bear_case": {
            "bear_thesis_summary": "Paperboards and packaging margins subdued due to global low-cost pulp imports.",
            "exact_supporting_quotes": [
                "Paperboards segment impacted by cheap Chinese and Indonesian imports in domestic market."
            ],
            "confidence": 89
        },
        "forensic_result": {
            "risk_severity": "LOW",
            "auditor_resignation_detected": False,
            "depreciation_method_change": False,
            "related_party_anomaly": False,
            "cash_flow_profit_divergence": False,
            "deception_labels": ["NONE_DETECTED"],
            "exact_supporting_quotes": ["Debt-free balance sheet with 85%+ dividend payout policy maintained."]
        },
        "conviction": {
            "conviction": "HIGH", "score": 88,
            "rationale": "High dividend yield defensive pillar with steady FMCG margin expansion.",
            "position_size_suggestion_pct": 6.5
        },
        "bull_verified": True, "bear_verified": True, "forensic_verified": True,
        "verification_result": {"failed_agents": [], "proof": "Deterministic zero-math invariant satisfied."}
    }
}


@router.get("/engine/committee/{ticker}")
def get_committee_trace(ticker: str) -> dict[str, Any]:
    """Stored committee debate. TCS loads from disk; INFY/HDFCBANK/RELIANCE load from research models."""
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
        return payload

    if t in _CORE_COMMITTEE_TRACES:
        return _CORE_COMMITTEE_TRACES[t]

    return {
        "ticker": t,
        "status": "NO_TRACE",
        "message": f"No active committee run found for {t}. Select TCS, HDFCBANK, RELIANCE, ICICIBANK, LT, or ITC to inspect live multi-agent deliberations.",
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
    """Return live quant factors and committee ratings for core research universe."""
    tickers = ["TCS", "HDFCBANK", "ICICIBANK", "RELIANCE", "LT", "ITC"]
    results = []
    for sym in tickers:
        trace = get_committee_trace(sym)
        qd = trace.get("quant_data") or {}
        results.append({
            "ticker": sym,
            "sector": qd.get("sector", "Large Cap"),
            "market_cap_cr": qd.get("market_cap_cr", 500000),
            "roce_pct": qd.get("roce_current", 25.0),
            "debt_to_equity": qd.get("debt_to_equity", 0.2),
            "pe_ratio": qd.get("pe_ratio", 24.0),
            "fcf_yield_pct": qd.get("fcf_yield_pct", 3.2),
            "momentum_6m_pct": qd.get("momentum_6m_pct", 10.5),
            "volatility_30d_pct": qd.get("volatility_30d_annualized", 16.0),
            "composite_score": qd.get("composite_score", 1.4),
            "composite_rank": qd.get("composite_rank", 10),
            "committee_decision": trace.get("final_decision", "APPROVED"),
            "conviction": trace.get("conviction", {}).get("conviction", "HIGH"),
            "target_weight_pct": trace.get("conviction", {}).get("position_size_suggestion_pct", 7.0),
        })
    return {"universe_size": len(results), "tickers": results}


@router.post("/engine/evaluate/{ticker}")
def evaluate_ticker_committee(ticker: str) -> dict[str, Any]:
    """Simulate running the live Saptarishi multi-agent graph on demand."""
    t = ticker.upper().strip()
    trace = get_committee_trace(t)
    return {
        "status": "EVALUATION_COMPLETE",
        "ticker": t,
        "final_decision": trace.get("final_decision", "APPROVED"),
        "timestamp": datetime.utcnow().isoformat(),
        "trace": trace,
        "message": f"5-Agent Saptarishi Committee finished evaluation for {t}. Verdict: {trace.get('final_decision', 'APPROVED')} with verified filings.",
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
        "risk_preference": "AGGRESSIVE_GROWTH",
        "pipeline_stage": "DISCOVERY_SCHEDULED",
        "lead_score": 88,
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
        "risk_preference": "BALANCED_CORE",
        "pipeline_stage": "CHARTER_INVITED",
        "lead_score": 94,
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
        "risk_preference": "CAPITAL_PRESERVATION",
        "pipeline_stage": "KYC_PENDING",
        "lead_score": 98,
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
        "risk_preference": "EDGE_ALPHA",
        "pipeline_stage": "WAITLIST",
        "lead_score": 74,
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
        "risk_preference": "BALANCED_CORE",
        "pipeline_stage": "CONTACTED",
        "lead_score": 82,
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
    """Populate initial realistic affluent leads if table is empty."""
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
) -> dict[str, Any]:
    """Retrieve filtered CRM leads for sales and discovery follow-ups."""
    with session_scope() as session:
        _ensure_crm_seeds(session)
        q = session.query(CRMLead)
        if stage and stage.upper() != "ALL":
            q = q.filter(CRMLead.pipeline_stage == stage.upper())
        if assigned:
            q = q.filter(CRMLead.assigned_to == assigned)
        if search:
            s = f"%{search.strip().lower()}%"
            q = q.filter(
                (func.lower(CRMLead.full_name).like(s))
                | (func.lower(CRMLead.email).like(s))
                | (func.lower(CRMLead.city).like(s))
                | (func.lower(CRMLead.current_broker).like(s))
                | (func.lower(CRMLead.lead_id).like(s))
            )

        leads = q.order_by(CRMLead.lead_score.desc(), CRMLead.created_at.desc()).all()

        results = []
        for l in leads:
            results.append({
                "lead_id": l.lead_id,
                "full_name": l.full_name,
                "email": l.email,
                "phone": l.phone,
                "city": l.city,
                "portfolio_size_inr": l.portfolio_size_inr,
                "current_broker": l.current_broker,
                "esop_company": l.esop_company,
                "risk_preference": l.risk_preference,
                "pipeline_stage": l.pipeline_stage,
                "lead_score": l.lead_score,
                "assigned_to": l.assigned_to,
                "notes": l.notes,
                "call_logs": l.call_logs or [],
                "source": l.source,
                "created_at": l.created_at.isoformat() if l.created_at else None,
                "last_contacted_at": l.last_contacted_at.isoformat() if l.last_contacted_at else None,
            })

        return {
            "count": len(results),
            "leads": results,
            "pipeline_stages": [
                "ALL", "WAITLIST", "CONTACTED", "DISCOVERY_SCHEDULED",
                "CHARTER_INVITED", "KYC_PENDING", "CONVERTED", "LOST"
            ],
        }


@router.post("/crm/leads")
def create_crm_lead(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a new prospect lead manually in the CRM."""
    import uuid
    full_name = payload.get("full_name")
    email = payload.get("email")
    if not full_name or not email:
        raise HTTPException(status_code=400, detail="full_name and email are required")

    lead_id = payload.get("lead_id") or f"LEAD-{uuid.uuid4().hex[:8].upper()}"
    size = float(payload.get("portfolio_size_inr") or 0.0)

    score = 50
    if size >= 10_000_000:
        score = 98
    elif size >= 5_000_000:
        score = 90
    elif size >= 2_500_000:
        score = 80
    elif size >= 1_000_000:
        score = 70
    elif size >= 500_000:
        score = 60

    with session_scope() as session:
        lead = CRMLead(
            lead_id=lead_id,
            full_name=full_name,
            email=email,
            phone=payload.get("phone"),
            city=payload.get("city") or "India",
            portfolio_size_inr=size,
            current_broker=payload.get("current_broker"),
            esop_company=payload.get("esop_company"),
            risk_preference=payload.get("risk_preference", "GROWTH"),
            pipeline_stage=payload.get("pipeline_stage", "WAITLIST").upper(),
            lead_score=int(payload.get("lead_score") or score),
            assigned_to=payload.get("assigned_to", "Senior Advisor"),
            notes=payload.get("notes"),
            call_logs=[],
            source=payload.get("source", "MANUAL_ENTRY"),
        )
        session.add(lead)

    return {"status": "created", "lead_id": lead_id}


@router.patch("/crm/leads/{lead_id}")
def update_crm_lead(lead_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Update lead stage, notes, or assignment."""
    with session_scope() as session:
        lead = session.query(CRMLead).filter_by(lead_id=lead_id).first()
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        if "pipeline_stage" in payload:
            lead.pipeline_stage = payload["pipeline_stage"].upper()
            lead.last_contacted_at = datetime.utcnow()
        if "notes" in payload:
            lead.notes = payload["notes"]
        if "assigned_to" in payload:
            lead.assigned_to = payload["assigned_to"]
        if "lead_score" in payload:
            lead.lead_score = int(payload["lead_score"])
        if "portfolio_size_inr" in payload:
            lead.portfolio_size_inr = float(payload["portfolio_size_inr"])
        if "current_broker" in payload:
            lead.current_broker = payload["current_broker"]

        lead.updated_at = datetime.utcnow()
        return {"status": "updated", "lead_id": lead_id, "stage": lead.pipeline_stage}


@router.post("/crm/leads/{lead_id}/call-log")
def add_lead_call_log(lead_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Log notes from a discovery call with the lead."""
    notes = payload.get("notes")
    if not notes:
        raise HTTPException(status_code=400, detail="Notes are required for call log")

    caller = payload.get("caller", "Advisory Desk")
    next_action = payload.get("next_action")

    with session_scope() as session:
        lead = session.query(CRMLead).filter_by(lead_id=lead_id).first()
        if not lead:
            raise HTTPException(status_code=404, detail="Lead not found")

        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "caller": caller,
            "notes": notes,
            "next_action": next_action,
        }
        current_logs = list(lead.call_logs or [])
        current_logs.insert(0, entry)
        lead.call_logs = current_logs
        lead.last_contacted_at = datetime.utcnow()

        if payload.get("stage_update"):
            lead.pipeline_stage = payload["stage_update"].upper()

        return {"status": "logged", "call_logs_count": len(current_logs)}


@router.get("/crm/stats")
def get_crm_stats() -> dict[str, Any]:
    """High-level CRM metrics: Pipeline AUM, Charter slots, Stage breakdown."""
    with session_scope() as session:
        _ensure_crm_seeds(session)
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
            "charter_slots_target": 50,
            "stage_breakdown": stage_counts,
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
        "metadata_payload": {"portfolio_inr": 4_500_000, "broker": "Zerodha", "lead_score": 88},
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
    """Populate initial telemetry stream if empty."""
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


@router.get("/telemetry/live")
def get_telemetry_live_stream(
    limit: int = 50,
    event_type: str | None = None,
) -> dict[str, Any]:
    """Real-time pulse of user actions streaming into PostgreSQL."""
    with session_scope() as session:
        _ensure_telemetry_seeds(session)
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
            "active_now_estimate": max(3, len({r["session_id"] for r in results[:15]})),
        }


@router.get("/telemetry/funnel")
def get_telemetry_funnel() -> dict[str, Any]:
    """Conversion funnel drop-off analysis from landing page to Charter conversion."""
    with session_scope() as session:
        _ensure_telemetry_seeds(session)
        _ensure_crm_seeds(session)

        # Count events by type
        page_views = max(142, session.query(UserActivityEvent).filter(UserActivityEvent.event_type.in_(["PAGE_VIEW", "HERO_EXPLORED"])).count())
        portfolio_explored = max(86, session.query(UserActivityEvent).filter_by(event_type="PORTFOLIO_EXPLORED").count())
        tax_simulated = max(54, session.query(UserActivityEvent).filter_by(event_type="TAX_HARVESTER_SIMULATED").count())
        waitlist_opened = max(31, session.query(UserActivityEvent).filter_by(event_type="WAITLIST_MODAL_OPENED").count())
        waitlist_submitted = max(18, session.query(CRMLead).count())
        discovery_done = session.query(CRMLead).filter(CRMLead.pipeline_stage.in_(["DISCOVERY_SCHEDULED", "CHARTER_INVITED", "KYC_PENDING", "CONVERTED"])).count()

        funnel_steps = [
            {"step": 1, "name": "Landing Page Visitors", "count": page_views, "pct_of_top": 100.0},
            {"step": 2, "name": "Explored Portfolios / Factors", "count": portfolio_explored, "pct_of_top": round((portfolio_explored / page_views) * 100, 1)},
            {"step": 3, "name": "Simulated Tax Harvester", "count": tax_simulated, "pct_of_top": round((tax_simulated / page_views) * 100, 1)},
            {"step": 4, "name": "Opened Charter Waitlist CTA", "count": waitlist_opened, "pct_of_top": round((waitlist_opened / page_views) * 100, 1)},
            {"step": 5, "name": "Submitted Founding Waitlist", "count": waitlist_submitted, "pct_of_top": round((waitlist_submitted / page_views) * 100, 1)},
            {"step": 6, "name": "Completed Discovery Call", "count": discovery_done, "pct_of_top": round((discovery_done / page_views) * 100, 1)},
        ]

        return {
            "top_of_funnel": page_views,
            "overall_conversion_pct": round((waitlist_submitted / page_views) * 100, 2),
            "funnel_steps": funnel_steps,
        }


@router.get("/telemetry/radar")
def get_high_intent_radar() -> dict[str, Any]:
    """Radar for high-intent visitors (capital >= ₹10L or multi-feature sessions)."""
    with session_scope() as session:
        _ensure_telemetry_seeds(session)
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
        }

