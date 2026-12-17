"""
Webhook Endpoints
=================
External service callbacks for broker fills, AA data readiness,
eSign completion, and CKYC verification results.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from src.config import get_settings
from src.crucible.market_hours import check_nse_session
from src.db.models import (
    AdvisoryProposal,
    BrokerFillLog,
    ClientAuditLog,
    RebalanceDeepLink,
    WebhookEvent,
)
from src.db.session import session_scope
from src.workers.execution_worker import reconcile_partial_fill

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])


def _record_broker_fill(broker: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Persist real broker fill callbacks and update proposal + deep-link state."""
    client_id = str(payload.get("client_id") or "")
    proposal_id = str(payload.get("proposal_id") or "")
    link_id = str(payload.get("link_id") or "")
    batch_id = str(payload.get("exchange_batch_id") or f"{broker}_{uuid.uuid4().hex[:8].upper()}")
    fills = payload.get("fills") or (
        [
            {
                "trading_symbol": payload.get("tradingsymbol") or payload.get("trading_symbol") or "",
                "exchange_order_id": payload.get("order_id") or f"ORD_{uuid.uuid4().hex[:8]}",
                "side": payload.get("transaction_type") or payload.get("side") or "BUY",
                "ordered_qty": int(payload.get("quantity") or payload.get("ordered_qty") or 0),
                "filled_qty": int(payload.get("filled_quantity") or payload.get("filled_qty") or 0),
                "ordered_price": float(payload.get("price") or payload.get("ordered_price") or 0.0),
                "filled_price": float(payload.get("average_price") or payload.get("filled_price") or 0.0),
                "status": str(payload.get("status") or "COMPLETE").upper(),
            }
        ]
        if (payload.get("tradingsymbol") or payload.get("trading_symbol"))
        else []
    )

    has_partials = any(
        f.get("status") == "PARTIAL" or f.get("filled_qty", 0) < f.get("ordered_qty", 0)
        for f in fills
    )
    recorded = 0
    if client_id and fills:
        with session_scope() as session:
            for f in fills:
                session.add(
                    BrokerFillLog(
                        client_id=client_id,
                        exchange_batch_id=batch_id,
                        exchange_order_id=str(f.get("exchange_order_id") or f"ORD_{uuid.uuid4().hex[:8]}"),
                        trading_symbol=str(f.get("trading_symbol") or ""),
                        side=str(f.get("side") or "BUY"),
                        ordered_qty=int(f.get("ordered_qty") or 0),
                        filled_qty=int(f.get("filled_qty") or 0),
                        ordered_price=float(f.get("ordered_price") or 0.0),
                        filled_price=float(f.get("filled_price") or 0.0),
                        fill_status=str(f.get("status") or "COMPLETE"),
                    )
                )
                recorded += 1

            if proposal_id:
                prop = session.query(AdvisoryProposal).filter_by(proposal_id=proposal_id).one_or_none()
                if prop:
                    prop.status = "EXECUTED_PARTIAL" if has_partials else "EXECUTED_CONFIRMED"

            if link_id:
                dl = session.query(RebalanceDeepLink).filter_by(link_id=link_id).one_or_none()
                if dl:
                    dl.state = "EXECUTED"

            session.add(
                ClientAuditLog(
                    client_id=client_id,
                    event_type="AUTH_5_BROKER_FILL_WEBHOOK",
                    payload={"broker": broker, "batch_id": batch_id, "fills_recorded": recorded},
                    hash_signature=hashlib.sha256(f"{client_id}:{batch_id}:{recorded}".encode()).hexdigest(),
                )
            )

    return {"fills_recorded": recorded, "batch_id": batch_id, "has_partials": has_partials}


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
    return hmac.compare_digest(sig, expected)


def _verify_compliance_webhook_hmac(request: Request, raw_body: bytes, secret_env_var: str) -> None:
    """Verify HMAC-SHA256 webhook signature (fail-closed in production or whenever secret is set)."""
    secret = (
        os.getenv(secret_env_var)
        or os.getenv("SIKKA_WEBHOOK_SECRET")
        or ""
    ).strip()
    env_name = (os.getenv("APP_ENV") or os.getenv("ENVIRONMENT") or "").strip().lower()
    if not secret:
        if env_name == "production":
            raise HTTPException(
                status_code=503,
                detail=f"Webhook secret {secret_env_var} / SIKKA_WEBHOOK_SECRET not configured in production.",
            )
        return

    provided = (
        request.headers.get("X-Webhook-Signature")
        or request.headers.get("X-Digio-Checksum")
        or request.headers.get("X-KRA-Signature")
        or ""
    ).strip()
    if provided.lower().startswith("sha256="):
        provided = provided[7:].strip()
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    if not provided or not hmac.compare_digest(provided.lower(), expected.lower()):
        raise HTTPException(status_code=401, detail="Invalid webhook HMAC signature.")


@router.post("/broker/zerodha/fills")
async def broker_zerodha_fills(request: Request) -> dict[str, Any]:
    payload = await request.json()
    secret = get_settings().zerodha_webhook_secret
    if not _verify_signature(request, secret):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    logger.info("[Webhook] Zerodha fill received: %s", payload)
    _log_webhook("ZERODHA", "order.fill", payload, client_id=payload.get("client_id"))
    summary = _record_broker_fill("ZERODHA", payload)

    return {"status": "ACKNOWLEDGED", "event": "zerodha_fill_received", **summary}


@router.post("/broker/dhan/fills")
async def broker_dhan_fills(request: Request) -> dict[str, Any]:
    payload = await request.json()
    _log_webhook("DHAN", "order.fill", payload, client_id=payload.get("client_id"))
    summary = _record_broker_fill("DHAN", payload)
    logger.info("[Webhook] Dhan fill received: %s", payload)
    return {"status": "ACKNOWLEDGED", **summary}


@router.post("/broker/angel-one/fills")
async def broker_angel_one_fills(request: Request) -> dict[str, Any]:
    payload = await request.json()
    _log_webhook("ANGEL_ONE", "order.fill", payload, client_id=payload.get("client_id"))
    summary = _record_broker_fill("ANGEL_ONE", payload)
    logger.info("[Webhook] Angel One fill received: %s", payload)
    return {"status": "ACKNOWLEDGED", **summary}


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
    raw_body = await request.body()
    _verify_compliance_webhook_hmac(request, raw_body, "SIKKA_DIGIO_WEBHOOK_SECRET")
    payload = await request.json()
    _log_webhook("DIGIO", "esign.complete", payload)

    client_id = str(payload.get("client_id") or "").strip()
    doc_id = str(payload.get("contract_id") or payload.get("document_id") or payload.get("esign_doc_id") or f"DIGIO-{uuid.uuid4().hex[:10]}").strip()
    provider = str(payload.get("provider") or "DIGIO").strip().upper()
    sha256_digest = str(payload.get("sha256_digest") or payload.get("agreement_sha256") or "").strip() or hashlib.sha256(
        f"{client_id}:{doc_id}:esign:complete".encode("utf-8")
    ).hexdigest()

    onboarding_status: str | None = None
    try:
        from src.three_baskets.compliance.service import complete_esign_agreement
        from src.three_baskets.personalization.db_models import ClientProfileORM

        with session_scope() as session:
            session.add(ClientAuditLog(
                client_id=client_id,
                event_type="AUTH_4_ADVISORY_AGREEMENT_ESIGNED",
                payload={"contract_id": doc_id, "sha256": sha256_digest},
                hash_signature=sha256_digest,
            ))
            if client_id:
                profile = (
                    session.query(ClientProfileORM).filter_by(id=client_id).first()
                    or session.query(ClientProfileORM).filter_by(external_user_id=client_id).first()
                )
                if profile is not None:
                    gate = complete_esign_agreement(session, profile.id, provider, doc_id, sha256_digest)
                    now = datetime.now(UTC).replace(tzinfo=None)
                    profile.agreement_signed_at = now
                    profile.mitc_accepted_at = now
                    session.commit()
                    onboarding_status = gate.onboarding_status
    except Exception as exc:
        logger.warning("[Webhook] eSign DB save error: %s", exc)

    return {"status": "ACKNOWLEDGED", "client_id": client_id, "onboarding_status": onboarding_status}


@router.post("/ckyc/kra/response")
async def ckyc_kra_response(request: Request) -> dict[str, Any]:
    raw_body = await request.body()
    _verify_compliance_webhook_hmac(request, raw_body, "SIKKA_KRA_WEBHOOK_SECRET")
    payload = await request.json()
    _log_webhook("CVL_KRA", "kyc.verified", payload)

    client_id = str(payload.get("client_id") or "").strip()
    pan = str(payload.get("pan") or "").strip()
    kra_status = str(payload.get("status") or "VERIFIED").strip().upper()
    kra_agency = str(payload.get("kra_agency") or "CVL_KRA").strip().upper()
    kra_ref = str(payload.get("kra_ref") or payload.get("reference_id") or f"KRA-{uuid.uuid4().hex[:10]}").strip()

    onboarding_status: str | None = None
    if client_id and kra_status in {"VERIFIED", "KYC_REGISTERED", "KYC_VALIDATED", "SUCCESS"}:
        try:
            from src.three_baskets.compliance.service import verify_kra_kyc
            from src.three_baskets.personalization.db_models import ClientProfileORM

            with session_scope() as session:
                profile = (
                    session.query(ClientProfileORM).filter_by(id=client_id).first()
                    or session.query(ClientProfileORM).filter_by(external_user_id=client_id).first()
                )
                if profile is not None:
                    gate = verify_kra_kyc(session, profile.id, kra_agency, kra_ref)
                    profile.kyc_verified = True
                    session.commit()
                    onboarding_status = gate.onboarding_status
        except Exception as exc:
            logger.warning("[Webhook] KRA gate update error: %s", exc)

    task_id: str | None = None
    if pan:
        try:
            from src.workers.kyc_worker import verify_ckyc_async

            result = verify_ckyc_async.delay(
                client_id,
                pan,
                payload.get("dob", ""),
                payload.get("expected_name"),
            )
            task_id = getattr(result, "id", None)
        except Exception as exc:
            logger.warning("[Webhook] KRA async worker dispatch skipped: %s", exc)

    return {
        "status": "VERIFIED" if onboarding_status else "PROCESSING",
        "client_id": client_id,
        "onboarding_status": onboarding_status,
        "task_id": task_id,
    }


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
