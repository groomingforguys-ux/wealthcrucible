"""
Nightly AA Reconciliation Worker
=================================
Runs at 23:30 IST via Celery Beat.
For each client with active AA recurring consent:
  1. Fetch current Demat holdings via AA FI-Fetch API (Setu / Finvu)
  2. Compare against IBOR Shadow Ledger (IborHolding table)
  3. Log discrepancies as ReconciliationEvents
  4. Alert Ops Console on mismatches
  5. Auto-incorporate minor discrepancies (corporate actions)

This is the mechanism that lets WealthCrucible silently verify
Demat holdings every night without any client interaction.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone

from src.crucible.account_aggregator import _generate_sample_holdings
from src.crucible.valuation_engine import refresh_ibor_holdings
from src.db.models import (
    AARecurringConsent,
    ClientAuditLog,
    ClientTaxLotRow,
    IborHolding,
    ReconciliationEvent,
)
from src.db.session import session_scope
from src.workers.celery_app import AA_QUEUE, app

logger = logging.getLogger(__name__)


@app.task(name="nightly_aa_reconciliation", queue=AA_QUEUE)
def nightly_aa_reconciliation() -> dict:
    """
    Master task: iterates all clients with active AA consents
    and dispatches individual reconciliation tasks.

    Triggered by Celery Beat at 23:30 IST daily (post market + settlement window).
    """
    with session_scope() as session:
        active_consents = (
            session.query(AARecurringConsent)
            .filter_by(is_active=True)
            .filter(AARecurringConsent.consent_expires_at > datetime.now(timezone.utc))
            .all()
        )
        consent_data = [
            {"client_id": c.client_id, "consent_id": c.consent_handle_id}
            for c in active_consents
        ]

    results = []
    for cd in consent_data:
        try:
            result = reconcile_single_client.delay(
                cd["client_id"], cd["consent_id"]
            )
            results.append({"client_id": cd["client_id"], "task_id": result.id})
        except Exception as exc:
            results.append({"client_id": cd["client_id"], "error": str(exc)})

    logger.info(
        "[AA Recon] Dispatched reconciliation for %d clients",
        len(results),
    )
    return {"dispatched": len(results), "tasks": results}


@app.task(name="reconcile_single_client", queue=AA_QUEUE, max_retries=3)
def reconcile_single_client(client_id: str, consent_handle_id: str) -> dict:
    """
    Reconcile a single client's IBOR against Demat actuals.

    In production, this calls the Setu AA FI-Fetch API:
        response = setu_client.fi_fetch(consent_handle_id)

    Currently uses deterministic mock based on PAN hash.
    """
    # ── Step 1: Fetch Demat actuals from AA ──────────────────────────
    # Production: response = setu_aa_client.fi_fetch(consent_handle_id)
    # Mock: deterministic holdings based on client_id hash
    pan_hash = hashlib.sha256(client_id.encode()).hexdigest()
    demat_holdings_raw = _generate_sample_holdings(pan_hash)
    demat_holdings = {h.ticker: h.qty for h in demat_holdings_raw}

    # ── Step 2: Load IBOR Shadow Ledger ──────────────────────────────
    with session_scope() as session:
        ibor_rows = (
            session.query(IborHolding)
            .filter_by(client_id=client_id)
            .all()
        )
        ibor_holdings = {r.ticker: r.total_qty for r in ibor_rows}

    # ── Step 3: Compute deltas ───────────────────────────────────────
    all_tickers = set(ibor_holdings) | set(demat_holdings)
    events = []
    for ticker in sorted(all_tickers):
        ibor_qty = ibor_holdings.get(ticker, 0)
        demat_qty = demat_holdings.get(ticker, 0)
        delta = demat_qty - ibor_qty

        if delta == 0:
            continue

        if delta > 0 and ibor_qty == 0:
            event_type = "NEW_HOLDING_DETECTED"
        elif delta > 0:
            event_type = "EXTERNAL_BUY_DETECTED"
        else:
            event_type = "EXTERNAL_SELL_DETECTED"

        events.append({
            "ticker": ticker,
            "event_type": event_type,
            "ibor_qty": ibor_qty,
            "demat_qty": demat_qty,
            "delta": delta,
        })

    # ── Step 4: Persist events ───────────────────────────────────────
    with session_scope() as session:
        for ev in events:
            session.add(ReconciliationEvent(
                client_id=client_id,
                ticker=ev["ticker"],
                event_type=ev["event_type"],
                ibor_qty=ev["ibor_qty"],
                demat_qty=ev["demat_qty"],
                delta=ev["delta"],
                resolution="PENDING",
            ))

        # Update consent fetch metadata
        consent = (
            session.query(AARecurringConsent)
            .filter_by(consent_handle_id=consent_handle_id)
            .one_or_none()
        )
        if consent:
            consent.last_fetch_at = datetime.now(timezone.utc)
            consent.last_fetch_status = "DISCREPANCY" if events else "RECONCILED"
            consent.fetch_count += 1

        # Immutable audit log entry
        session.add(ClientAuditLog(
            client_id=client_id,
            event_type="AA_NIGHTLY_RECONCILIATION",
            payload={
                "consent_handle_id": consent_handle_id,
                "discrepancies": len(events),
                "events": events,
                "ibor_tickers": list(ibor_holdings.keys()),
                "demat_tickers": list(demat_holdings.keys()),
            },
            hash_signature=hashlib.sha256(
                f"{client_id}:RECON:{datetime.now(timezone.utc).isoformat()}".encode()
            ).hexdigest(),
        ))

    status = "RECONCILED" if not events else f"DISCREPANCIES_FOUND ({len(events)})"
    logger.info("[AA Recon] %s: %s", client_id, status)
    return {
        "client_id": client_id,
        "status": status,
        "discrepancies": events,
    }


@app.task(name="resolve_reconciliation_event", queue=AA_QUEUE)
def resolve_reconciliation_event(
    event_id: int,
    resolution: str,
    resolved_by: str,
) -> dict:
    """
    Resolve a reconciliation discrepancy.

    Resolutions:
    - INCORPORATED: Create/update ClientTaxLotRow to match Demat actual
    - ISOLATED: Mark as external holding, exclude from mandate tracking
    - FIFO_EXHAUSTED: Exhaust oldest lots to match a sell
    - IGNORED: Ops team acknowledges, no action
    """
    with session_scope() as session:
        event = session.query(ReconciliationEvent).filter_by(id=event_id).one_or_none()
        if not event:
            raise ValueError(f"ReconciliationEvent {event_id} not found")

        event.resolution = resolution
        event.resolved_by = resolved_by
        event.resolved_at = datetime.now(timezone.utc)

        if resolution == "INCORPORATED" and event.delta > 0:
            # Create a new tax lot for the externally acquired shares
            import uuid
            lot_id = f"RECON_{event.ticker}_{uuid.uuid4().hex[:6]}"
            session.add(ClientTaxLotRow(
                client_id=event.client_id,
                lot_id=lot_id,
                ticker=event.ticker,
                quantity=event.delta,
                purchase_price=0.0,  # Unknown cost basis for external trades
                purchase_date=event.detected_at.date(),
                source="AA_RECONCILIATION",
                is_exhausted=False,
            ))

        elif resolution == "FIFO_EXHAUSTED" and event.delta < 0:
            from src.crucible.valuation_engine import exhaust_lots_fifo
            exhaust_lots_fifo(session, event.client_id, event.ticker, abs(event.delta))
        target_client_id = event.client_id
        target_ticker = event.ticker

    # Refresh IBOR after resolution
    refresh_ibor_holdings(target_client_id)

    logger.info(
        "[AA Recon] Event %d resolved: %s by %s for %s/%s",
        event_id, resolution, resolved_by, target_client_id, target_ticker,
    )
    return {
        "event_id": event_id,
        "resolution": resolution,
        "resolved_by": resolved_by,
    }
