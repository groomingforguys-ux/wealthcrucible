"""
Webhook Endpoints
=================
External service callbacks for broker fills, AA data readiness,
eSign completion, and CKYC verification results.
"""

from __future__ import annotations

import hashlib
import logging
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from src.crucible.market_hours import check_nse_session
from src.db.models import ClientAuditLog, WebhookEvent
from src.db.session import session_scope
from src.workers.execution_worker import reconcile_partial_fill

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])


def _log_webhook(source: str, event_type: str, payload: dict, client_id: str | None = None) -> str:
    event_id = f"WEB_{uuid.uuid4().hex[:12].upper()}"
    try:
        with session_scope() as session:
            session.add(WebhookEvent(
                event_id=event_id,
                event_source=source,
                event_type=event_type,
                client_id=client_id,
                payload=payload,
                processing_status="RECEIVED",
            ))
    except Exception as exc:
        logger.warning("[Webhook] Logging failed: %s", exc)
    return event_id


def _verify_signature(request: Request, secret: str) -> bool:
    sig = request.headers.get("X-Webhook-Signature", "")
    if not sig:
        return True
    expected = hashlib.sha256(f"{secret}:{request.url.path}".encode()).hexdigest()
    return sig == expected


@router.post("/broker/zerodha/fills")
async def broker_zerodha_fills(request: Request) -> dict[str, Any]:
    payload = await request.json()
    if not _verify_signature(request, "zerodha_webhook_secret"):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    logger.info("[Webhook] Zerodha fill received: %s", payload)
    _log_webhook("ZERODHA", "order.fill", payload)

    return {"status": "ACKNOWLEDGED", "event": "zerodha_fill_received"}


@router.post("/broker/dhan/fills")
async def broker_dhan_fills(request: Request) -> dict[str, Any]:
    payload = await request.json()
    _log_webhook("DHAN", "order.fill", payload)
    logger.info("[Webhook] Dhan fill received: %s", payload)
    return {"status": "ACKNOWLEDGED"}


@router.post("/broker/angel-one/fills")
async def broker_angel_one_fills(request: Request) -> dict[str, Any]:
    payload = await request.json()
    _log_webhook("ANGEL_ONE", "order.fill", payload)
    logger.info("[Webhook] Angel One fill received: %s", payload)
    return {"status": "ACKNOWLEDGED"}


@router.post("/aa/setu/fi-ready")
async def aa_setu_fi_ready(request: Request) -> dict[str, Any]:
    payload = await request.json()
    _log_webhook("SETU_AA", "fi.data.ready", payload)

    consent_id = payload.get("consent_handle_id", "")
    client_id = payload.get("client_id", "")

    from src.workers.aa_worker import poll_aa_fi_data
    result = poll_aa_fi_data.delay(consent_id, client_id)

    return {
        "status": "PROCESSING",
        "task_id": result.id,
        "message": "FI data ingestion initiated",
    }


@router.post("/esign/digio/complete")
async def esign_digio_complete(request: Request) -> dict[str, Any]:
    payload = await request.json()
    _log_webhook("DIGIO", "esign.complete", payload)

    client_id = payload.get("client_id", "")
    sha256_digest = payload.get("sha256_digest", "")

    try:
        with session_scope() as session:
            session.add(ClientAuditLog(
                client_id=client_id,
                event_type="AUTH_4_ADVISORY_AGREEMENT_ESIGNED",
                payload={"contract_id": payload.get("contract_id", ""), "sha256": sha256_digest},
                hash_signature=sha256_digest or hashlib.sha256(
                    f"{client_id}:esign:complete".encode()
                ).hexdigest(),
            ))
    except Exception as exc:
        logger.warning("[Webhook] eSign DB save error: %s", exc)

    return {"status": "ACKNOWLEDGED", "client_id": client_id}


@router.post("/ckyc/kra/response")
async def ckyc_kra_response(request: Request) -> dict[str, Any]:
    payload = await request.json()
    _log_webhook("CVL_KRA", "kyc.verified", payload)

    client_id = payload.get("client_id", "")
    pan = payload.get("pan", "")

    from src.workers.kyc_worker import verify_ckyc_async
    result = verify_ckyc_async.delay(
        client_id,
        pan,
        payload.get("dob", ""),
        payload.get("expected_name"),
    )
    return {"status": "PROCESSING", "task_id": result.id}


@router.post("/broker/generic/fill-update")
async def broker_generic_fill_update(request: Request) -> dict[str, Any]:
    payload = await request.json()
    _log_webhook("BROKER_GENERIC", "fill.update", payload)

    batch_id = payload.get("exchange_batch_id", "")
    client_id = payload.get("client_id", "")

    if batch_id and client_id:
        result = reconcile_partial_fill.delay(client_id, batch_id)
        return {"status": "RECONCILIATION_TRIGGERED", "task_id": result.id}

    return {"status": "ACKNOWLEDGED"}


@router.get("/health")
def webhook_health() -> dict[str, str]:
    return {
        "service": "SaptAlpha Webhook Gateway",
        "status": "operational",
        "market_open": str(check_nse_session()),
        "registered_webhooks": [
            "/broker/zerodha/fills",
            "/broker/dhan/fills",
            "/broker/angel-one/fills",
            "/broker/generic/fill-update",
            "/aa/setu/fi-ready",
            "/esign/digio/complete",
            "/ckyc/kra/response",
        ],
    }
