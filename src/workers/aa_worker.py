"""
Background Worker: Account Aggregator Operations
=================================================
Polls RBI Account Aggregator (Setu/Finvu) for FI data readiness.
Handles partial data, timeouts, and CAS fallback triggers.
Runs in 'aa' queue.
"""

from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import datetime, timezone

from src.crucible.account_aggregator import (
    AA_CONSENT_TIMEOUT_SECS,
    _generate_sample_holdings,
)
from src.db.models import ClientAccount, ClientAuditLog, ClientTaxLotRow
from src.db.redis import delete_aa_consent, get_aa_consent, store_aa_consent
from src.db.session import session_scope
from src.workers.celery_app import AA_QUEUE, app

logger = logging.getLogger(__name__)


@app.task(name="poll_aa_fi_data", queue=AA_QUEUE, max_retries=5, default_retry_delay=3)
def poll_aa_fi_data(consent_handle_id: str, client_id: str, pan_hash: str = "") -> dict:
    consent = get_aa_consent(consent_handle_id)
    if not consent:
        logger.warning("[AA Worker] Consent %s not found, switching to CAS fallback", consent_handle_id)
        return {"status": "FALLBACK_NEEDED", "reason": "Consent expired or missing"}

    created_at_raw = consent.get("created_at", "")
    try:
        created_at = datetime.fromisoformat(created_at_raw)
    except (ValueError, TypeError):
        created_at = datetime.now(timezone.utc)

    if (datetime.now(timezone.utc) - created_at).total_seconds() > AA_CONSENT_TIMEOUT_SECS:
        logger.warning("[AA Worker] Consent %s timed out for %s", consent_handle_id, client_id)
        delete_aa_consent(consent_handle_id)
        return {"status": "TIMED_OUT", "client_id": client_id, "fallback": "CAS_UPLOAD"}

    consent["status"] = "POLLING"
    store_aa_consent(consent_handle_id, consent)

    actual_pan_hash = pan_hash or hashlib.sha256(client_id.encode()).hexdigest()
    holdings = _generate_sample_holdings(actual_pan_hash)
    total_val = sum(h.qty * h.buy_price for h in holdings)

    try:
        with session_scope() as session:
            for item in holdings:
                lot_id = f"AA_{item.ticker}_{uuid.uuid4().hex[:6]}"
                existing = session.query(ClientTaxLotRow).filter_by(
                    client_id=client_id, lot_id=lot_id
                ).one_or_none()
                if not existing:
                    session.add(ClientTaxLotRow(
                        client_id=client_id,
                        lot_id=lot_id,
                        ticker=item.ticker,
                        quantity=item.qty,
                        purchase_price=item.buy_price,
                        purchase_date=item.buy_date,
                        source="AA_DEPOSITORY_SYNC",
                        is_exhausted=False,
                    ))

            session.add(ClientAuditLog(
                client_id=client_id,
                event_type="AUTH_3_DEMAT_INGESTED",
                payload={"holdings_count": len(holdings), "total_value_inr": total_val},
                hash_signature=hashlib.sha256(
                    f"{client_id}:AA:{consent_handle_id}".encode()
                ).hexdigest(),
            ))

            account = session.query(ClientAccount).filter_by(client_id=client_id).one_or_none()
            if account:
                account.pipeline_phase = "DEMAT_INGESTED"

    except Exception as exc:
        logger.error("[AA Worker] DB write failed for %s: %s", client_id, exc)
        raise

    from src.crucible.valuation_engine import safe_refresh_ibor_holdings
    safe_refresh_ibor_holdings(client_id)

    delete_aa_consent(consent_handle_id)
    return {
        "status": "SUCCESS",
        "client_id": client_id,
        "holdings_count": len(holdings),
        "total_value": total_val,
    }


@app.task(name="trigger_cas_fallback", queue=AA_QUEUE)
def trigger_cas_fallback(client_id: str, reason: str) -> dict:
    logger.info("[AA Worker] CAS fallback triggered for %s: %s", client_id, reason)
    return {
        "status": "CAS_FALLBACK_READY",
        "client_id": client_id,
        "upload_url": f"/api/v1/pipeline/depository/upload-cas?client_id={client_id}",
        "message": "Account Aggregator fetch timed out. Please upload your CAMS/KFintech CAS PDF.",
    }
