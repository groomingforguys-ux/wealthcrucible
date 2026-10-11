"""
Background Worker: KYC Verification
====================================
Handles asynchronous CKYC verification via CVL-KRA / NDML APIs.
Runs in 'kyc' queue with retry and circuit breaker patterns.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone

from src.crucible.ckyc import verify_pan_against_ckyc
from src.db.models import ClientAccount, ClientAuditLog
from src.db.session import session_scope
from src.workers.celery_app import KYC_QUEUE, app

logger = logging.getLogger(__name__)


@app.task(name="verify_ckyc_async", queue=KYC_QUEUE, max_retries=3, default_retry_delay=30)
def verify_ckyc_async(client_id: str, pan: str, dob: str, expected_name: str | None = None) -> dict:
    result = verify_pan_against_ckyc(pan, dob, client_id, expected_name)

    sha_sig = hashlib.sha256(
        f"{client_id}:CKYC:{result.kra_id}:{datetime.now(timezone.utc).isoformat()}".encode()
    ).hexdigest()

    try:
        with session_scope() as session:
            session.add(ClientAuditLog(
                client_id=client_id,
                event_type="AUTH_2_CKYC_VERIFIED",
                payload={
                    "kra_id": result.kra_id,
                    "pan_masked": result.pan_masked,
                    "name_match_confidence": result.name_match_confidence,
                    "pep_cleared": result.pep_cleared,
                    "requires_manual_review": result.requires_manual_review,
                },
                hash_signature=sha_sig,
            ))

            if result.requires_manual_review:
                account = session.query(ClientAccount).filter_by(client_id=client_id).one_or_none()
                if account:
                    account.pipeline_phase = "SUSPENDED"
                    logger.warning("Client %s suspended for manual CKYC review", client_id)

                return {
                    "status": "SUSPENDED_FOR_REVIEW",
                    "client_id": client_id,
                    "discrepancy": result.discrepancy_detail,
                }

            return {
                "status": "VERIFIED",
                "client_id": client_id,
                "kra_id": result.kra_id,
                "name_match": result.name_match_confidence,
            }
    except Exception as exc:
        logger.error("CKYC DB write failed for %s: %s", client_id, exc)
        raise


@app.task(name="flag_manual_review", queue=KYC_QUEUE)
def flag_manual_review(client_id: str, reason: str) -> dict:
    logger.warning("Manual review flagged for %s: %s", client_id, reason)
    try:
        with session_scope() as session:
            session.add(ClientAuditLog(
                client_id=client_id,
                event_type="AML_MANUAL_REVIEW_REQUIRED",
                payload={"reason": reason, "flagged_at": datetime.now(timezone.utc).isoformat()},
                hash_signature=hashlib.sha256(f"{client_id}:AML:{reason}".encode()).hexdigest(),
            ))
            account = session.query(ClientAccount).filter_by(client_id=client_id).one_or_none()
            if account:
                account.pipeline_phase = "SUSPENDED"
            return {"status": "FLAGGED", "client_id": client_id}
    except Exception as exc:
        logger.error("Manual review flag failed for %s: %s", client_id, exc)
        raise
