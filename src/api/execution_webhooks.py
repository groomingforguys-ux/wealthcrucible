"""Signed Execution Rail Webhooks (MF Rail & Broker Postback)."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import uuid
from datetime import UTC, date, datetime
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from src.db.session import get_db
from src.three_baskets.db_models import (
    ClientTaxLotORM,
    ExecutionOrderORM,
    ExecutionWebhookEventORM,
    RebalanceProposalORM,
    ThreeBasketsBase,
)

router = APIRouter(prefix="/api/v1/webhooks", tags=["execution-webhooks"])


def _verify_hmac_signature(raw_body: bytes, signature_header: str | None) -> bool:
    secret = (os.getenv("SIKKA_WEBHOOK_SECRET") or "").strip()
    if not secret or not signature_header:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    provided = signature_header.strip().replace("sha256=", "")
    return hmac.compare_digest(expected, provided)


@router.post("/mf-rail")
async def mf_rail_webhook(
    request: Request,
    x_sikka_webhook_signature: str | None = Header(default=None, alias="X-Sikka-Webhook-Signature"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ThreeBasketsBase.metadata.create_all(bind=db.get_bind())
    raw_body = await request.body()
    if not _verify_hmac_signature(raw_body, x_sikka_webhook_signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature.")

    payload = json.loads(raw_body.decode("utf-8"))
    event_id = str(payload.get("event_id") or "")
    event_type = str(payload.get("event_type") or "")
    ext_order_id = str(payload.get("external_order_id") or "")
    if not event_id or not ext_order_id:
        raise HTTPException(status_code=422, detail="event_id and external_order_id are required.")

    existing = (
        db.query(ExecutionWebhookEventORM)
        .filter(ExecutionWebhookEventORM.event_id == event_id)
        .first()
    )
    if existing is not None:
        return {"status": "duplicate_ignored", "event_id": event_id}

    db.add(
        ExecutionWebhookEventORM(
            id=f"wh-{uuid.uuid4().hex[:10]}",
            provider=str(payload.get("provider") or "BSE_STAR_MF_V2"),
            event_id=event_id,
            event_type=event_type,
            external_order_id=ext_order_id,
            payload_json=payload,
            signature_verified=True,
        )
    )

    order = (
        db.query(ExecutionOrderORM)
        .filter(ExecutionOrderORM.external_order_id == ext_order_id)
        .first()
    )
    if order is not None:
        status_map = {
            "CREATED": "SUBMITTED",
            "PAYMENT_SETTLED": "SUBMITTED",
            "UNITS_ALLOTTED": "FILLED",
            "FAILED": "FAILED",
        }
        order.status = status_map.get(event_type, order.status)
        if event_type == "UNITS_ALLOTTED":
            prop = db.get(RebalanceProposalORM, order.proposal_id)
            units = float(payload.get("allotted_units") or 0.0)
            nav = float(payload.get("allotted_nav") or 0.0)
            if prop and units > 0:
                db.add(
                    ClientTaxLotORM(
                        id=f"lot-{uuid.uuid4().hex[:10]}",
                        portfolio_id=prop.portfolio_id,
                        instrument_id=order.instrument_id,
                        folio_number=str(payload.get("folio_number") or ""),
                        purchase_date=date.today(),
                        units=units,
                        cost_basis_per_unit=nav,
                        remaining_units=units,
                    )
                )

    db.commit()
    return {"status": "processed", "event_id": event_id, "event_type": event_type}


@router.post("/broker")
async def broker_postback_webhook(
    request: Request,
    x_sikka_webhook_signature: str | None = Header(default=None, alias="X-Sikka-Webhook-Signature"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ThreeBasketsBase.metadata.create_all(bind=db.get_bind())
    raw_body = await request.body()
    if not _verify_hmac_signature(raw_body, x_sikka_webhook_signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid broker webhook signature.")

    payload = json.loads(raw_body.decode("utf-8"))
    event_id = str(payload.get("event_id") or "")
    ext_order_id = str(payload.get("external_order_id") or "")
    order_status = str(payload.get("order_status") or "FILLED").upper()
    if not event_id or not ext_order_id:
        raise HTTPException(status_code=422, detail="event_id and external_order_id are required.")

    existing = (
        db.query(ExecutionWebhookEventORM)
        .filter(ExecutionWebhookEventORM.event_id == event_id)
        .first()
    )
    if existing is not None:
        return {"status": "duplicate_ignored", "event_id": event_id}

    db.add(
        ExecutionWebhookEventORM(
            id=f"wh-{uuid.uuid4().hex[:10]}",
            provider=str(payload.get("provider") or "DHAN"),
            event_id=event_id,
            event_type=order_status,
            external_order_id=ext_order_id,
            payload_json=payload,
            signature_verified=True,
        )
    )

    order = (
        db.query(ExecutionOrderORM)
        .filter(ExecutionOrderORM.external_order_id == ext_order_id)
        .first()
    )
    if order is not None:
        order.status = "FILLED" if order_status in ("FILLED", "COMPLETE", "TRADED") else order_status
        if order.status == "FILLED" and order.side == "BUY":
            prop = db.get(RebalanceProposalORM, order.proposal_id)
            qty = float(payload.get("filled_qty") or order.quantity_or_amount)
            avg_px = float(payload.get("average_price") or order.limit_price or 0.0)
            if prop and qty > 0:
                db.add(
                    ClientTaxLotORM(
                        id=f"lot-{uuid.uuid4().hex[:10]}",
                        portfolio_id=prop.portfolio_id,
                        instrument_id=order.instrument_id,
                        purchase_date=date.today(),
                        units=qty,
                        cost_basis_per_unit=avg_px,
                        remaining_units=qty,
                    )
                )

    db.commit()
    return {"status": "processed", "event_id": event_id, "order_status": order_status}
