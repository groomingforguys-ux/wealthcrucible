"""
Billing, Exact Capital Quotes, Payment Orders & Subscription Activation
=======================================================================
Endpoints:
  - GET  /api/v1/billing/quote        -> Capital-specific Quarterly & Annual payable quote
  - POST /api/v1/billing/orders       -> Create gateway payment order (Auth required)
  - POST /api/v1/billing/verify       -> Verify payment signature & unlock blueprint/subscription
  - POST /api/v1/webhooks/payment     -> Asynchronous payment gateway webhook (idempotent)
"""

from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from src.api.auth import require_client_auth
from src.crucible.gst_invoice import build_gst_invoice_payload, render_gst_invoice_html
from src.crucible.payment_gateway import (
    PaymentGatewayNotConfiguredError,
    create_gateway_order,
    generate_internal_order_id,
    verify_payment_signature,
    verify_webhook_signature,
)
from src.crucible.pricing import BillingCycle, PlanType, compute_exact_client_quote, get_cycle_payable
from src.db.models import (
    BillingInvoice,
    ClientAuditLog,
    ClientSubscription,
    CustomBlueprintSnapshot,
    PaymentOrder,
    WebhookEvent,
)
from src.db.session import init_db, session_scope

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["billing"])


class CreatePaymentOrderRequest(BaseModel):
    plan_type: PlanType
    billing_cycle: BillingCycle
    capital_inr: float = Field(gt=0)
    blueprint_id: str | None = None
    idempotency_key: str = Field(default="")


class VerifyPaymentRequest(BaseModel):
    gateway_order_id: str
    gateway_payment_id: str
    gateway_signature: str


def _activate_paid_order(
    *,
    session,
    order: PaymentOrder,
    payment_id: str,
    signature: str | None,
) -> dict[str, Any]:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if order.status == "PAID":
        sub = (
            session.query(ClientSubscription)
            .filter_by(client_id=order.client_id, status="ACTIVE")
            .order_by(ClientSubscription.current_period_end.desc())
            .first()
        )
        inv = session.query(BillingInvoice).filter_by(payment_order_id=order.order_id).one_or_none()
        return {
            "status": "PAID",
            "order_id": order.order_id,
            "subscription_id": sub.subscription_id if sub else None,
            "invoice_number": inv.invoice_number if inv else None,
            "blueprint_id": order.blueprint_id,
        }

    order.status = "PAID"
    order.gateway_payment_id = payment_id
    if signature:
        order.gateway_signature = signature
    order.webhook_verified_at = now

    days = 365 if order.billing_cycle == "ANNUAL" else 90
    sub_id = f"SUB_{uuid.uuid4().hex[:12].upper()}"
    sub = ClientSubscription(
        subscription_id=sub_id,
        client_id=order.client_id,
        plan_type=order.plan_type,
        billing_cycle=order.billing_cycle,
        active_blueprint_id=order.blueprint_id,
        status="ACTIVE",
        current_period_start=now,
        current_period_end=now + timedelta(days=days),
        auto_renew=False,
    )
    session.add(sub)

    if order.blueprint_id:
        bp = (
            session.query(CustomBlueprintSnapshot)
            .filter_by(blueprint_id=order.blueprint_id)
            .one_or_none()
        )
        if bp:
            bp.client_id = order.client_id
            bp.is_unlocked = True

    # Generate GST invoice
    fy = f"FY{now.year}-{str(now.year + 1)[-2:]}" if now.month >= 4 else f"FY{now.year - 1}-{str(now.year)[-2:]}"
    inv_num = f"SW-{fy}-{uuid.uuid4().hex[:6].upper()}"
    cgst = round(order.gst_amount_inr / 2.0, 2)
    sgst = round(order.gst_amount_inr - cgst, 2)
    inv = BillingInvoice(
        invoice_number=inv_num,
        client_id=order.client_id,
        payment_order_id=order.order_id,
        sac_code="998319",
        base_inr=order.base_amount_inr,
        cgst_inr=cgst,
        sgst_inr=sgst,
        igst_inr=0.0,
        total_inr=order.total_amount_inr,
        sebi_cap_ytd_inr=order.base_amount_inr,
    )
    session.add(inv)
    session.add(
        ClientAuditLog(
            client_id=order.client_id,
            event_type="BILLING_SUBSCRIPTION_ACTIVATED",
            payload={
                "order_id": order.order_id,
                "subscription_id": sub_id,
                "invoice_number": inv_num,
                "plan_type": order.plan_type,
                "billing_cycle": order.billing_cycle,
                "total_inr": order.total_amount_inr,
            },
            hash_signature=hashlib.sha256(
                f"{order.client_id}:{order.order_id}:{payment_id}".encode()
            ).hexdigest(),
        )
    )
    return {
        "status": "PAID",
        "order_id": order.order_id,
        "subscription_id": sub_id,
        "invoice_number": inv_num,
        "blueprint_id": order.blueprint_id,
    }


@router.get("/billing/quote")
def get_client_quote(
    capital_inr: float = Query(..., gt=0, description="Allocated capital in INR"),
    plan_type: PlanType = Query(default="PERSONALIZED"),
) -> dict[str, Any]:
    """Return ONLY this client's exact Quarterly & Annual payable quote."""
    return compute_exact_client_quote(capital_inr=capital_inr, plan_type=plan_type).model_dump()


@router.post("/billing/orders")
def create_payment_order(
    req: CreatePaymentOrderRequest,
    claims: dict[str, Any] = Depends(require_client_auth),
) -> dict[str, Any]:
    init_db()
    client_id = str(claims["sub"])
    idem = req.idempotency_key.strip() or f"{client_id}:{req.plan_type}:{req.billing_cycle}:{uuid.uuid4().hex[:10]}"

    with session_scope() as session:
        existing = session.query(PaymentOrder).filter_by(idempotency_key=idem).one_or_none()
        if existing:
            return {
                "order_id": existing.order_id,
                "gateway_provider": existing.gateway_provider,
                "gateway_order_id": existing.gateway_order_id,
                "total_amount_inr": existing.total_amount_inr,
                "status": existing.status,
                "checkout": existing.gateway_metadata or {},
            }

    payable = get_cycle_payable(req.capital_inr, req.plan_type, req.billing_cycle)
    internal_order_id = generate_internal_order_id()

    try:
        gw_order = create_gateway_order(
            internal_order_id=internal_order_id,
            amount_inr=payable.total_payable_inr,
            client_id=client_id,
            description=f"Sikka Wealth {req.plan_type} ({req.billing_cycle})",
            notes={"plan_type": req.plan_type, "blueprint_id": req.blueprint_id or ""},
        )
    except PaymentGatewayNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("[BILLING] Gateway order creation failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=502, detail="Payment gateway order creation failed.") from exc

    with session_scope() as session:
        session.add(
            PaymentOrder(
                order_id=internal_order_id,
                gateway_provider=gw_order.provider,
                gateway_order_id=gw_order.gateway_order_id,
                client_id=client_id,
                blueprint_id=req.blueprint_id,
                plan_type=req.plan_type,
                billing_cycle=req.billing_cycle,
                capital_band_inr=req.capital_inr,
                base_amount_inr=payable.base_amount_inr,
                gst_amount_inr=payable.gst_amount_inr,
                total_amount_inr=payable.total_payable_inr,
                currency="INR",
                status="CREATED",
                idempotency_key=idem,
                gateway_metadata=gw_order.checkout_payload,
            )
        )

    return {
        "order_id": internal_order_id,
        "gateway_provider": gw_order.provider,
        "gateway_order_id": gw_order.gateway_order_id,
        "base_amount_inr": payable.base_amount_inr,
        "gst_amount_inr": payable.gst_amount_inr,
        "total_amount_inr": payable.total_payable_inr,
        "status": "CREATED",
        "checkout": gw_order.checkout_payload,
    }


@router.post("/billing/verify")
def verify_payment(
    req: VerifyPaymentRequest,
    claims: dict[str, Any] = Depends(require_client_auth),
) -> dict[str, Any]:
    init_db()
    client_id = str(claims["sub"])

    with session_scope() as session:
        order = (
            session.query(PaymentOrder)
            .filter_by(gateway_order_id=req.gateway_order_id, client_id=client_id)
            .one_or_none()
        )
        if not order:
            raise HTTPException(status_code=404, detail="Payment order not found for client.")

        try:
            ok = verify_payment_signature(
                provider=order.gateway_provider,
                gateway_order_id=req.gateway_order_id,
                gateway_payment_id=req.gateway_payment_id,
                gateway_signature=req.gateway_signature,
            )
        except PaymentGatewayNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

        if not ok:
            raise HTTPException(status_code=400, detail="Invalid payment signature.")

        return _activate_paid_order(
            session=session,
            order=order,
            payment_id=req.gateway_payment_id,
            signature=req.gateway_signature,
        )


@router.post("/webhooks/payment")
async def payment_gateway_webhook(
    request: Request,
    provider: Literal["direct_bank", "razorpay"] = Query(default="direct_bank"),
) -> dict[str, Any]:
    init_db()
    raw_body = await request.body()
    sig = (
        request.headers.get("X-Razorpay-Signature", "")
        or request.headers.get("X-Bank-Signature", "")
        or request.headers.get("X-Webhook-Signature", "")
    )
    try:
        if not verify_webhook_signature(provider, raw_body, sig):
            raise HTTPException(status_code=401, detail="Invalid payment webhook signature.")
    except PaymentGatewayNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    payload = await request.json()
    event_name = str(payload.get("event") or "")
    gw_order_id = str(
        payload.get("gateway_order_id")
        or (((payload.get("payload") or {}).get("payment") or {}).get("entity") or {}).get("order_id")
        or ""
    )
    gw_payment_id = str(
        payload.get("gateway_payment_id")
        or (((payload.get("payload") or {}).get("payment") or {}).get("entity") or {}).get("id")
        or ""
    )

    with session_scope() as session:
        session.add(
            WebhookEvent(
                event_id=f"PAYWEB_{uuid.uuid4().hex[:12].upper()}",
                event_source=provider.upper(),
                event_type=event_name or "payment.event",
                payload=payload,
                processing_status="RECEIVED",
            )
        )
        if gw_order_id and event_name in {"payment.captured", "order.paid", "payment.succeeded"}:
            order = session.query(PaymentOrder).filter_by(gateway_order_id=gw_order_id).one_or_none()
            if order:
                return _activate_paid_order(
                    session=session,
                    order=order,
                    payment_id=gw_payment_id or f"PAY_{uuid.uuid4().hex[:10].upper()}",
                    signature=sig,
                )
        if gw_order_id and event_name in {"payment.failed"}:
            order = session.query(PaymentOrder).filter_by(gateway_order_id=gw_order_id).one_or_none()
            if order and order.status != "PAID":
                order.status = "FAILED"

    return {"status": "ACKNOWLEDGED"}


@router.get("/billing/invoice/{order_or_invoice_id}")
def get_gst_invoice(
    order_or_invoice_id: str,
    format: Literal["html", "json"] = Query(default="html"),
    state: str | None = Query(default=None),
    gstin: str | None = Query(default=None),
    claims: dict[str, Any] = Depends(require_client_auth),
):
    """Return a CGST/SGST/IGST compliant tax invoice (HTML or JSON) for the authenticated client."""
    init_db()
    client_id = str(claims["sub"])
    with session_scope() as session:
        inv = (
            session.query(BillingInvoice)
            .filter(
                BillingInvoice.client_id == client_id,
                (BillingInvoice.invoice_number == order_or_invoice_id)
                | (BillingInvoice.payment_order_id == order_or_invoice_id),
            )
            .first()
        )
        if not inv:
            raise HTTPException(status_code=404, detail="Tax invoice not found for this client.")
        order = session.query(PaymentOrder).filter_by(order_id=inv.payment_order_id).one_or_none()
        payload = build_gst_invoice_payload(
            invoice_number=inv.invoice_number,
            client_id=client_id,
            customer_name=claims.get("phone") or client_id,
            customer_state=state,
            customer_gstin=gstin,
            plan_type=order.plan_type if order else "ADVISORY",
            billing_cycle=order.billing_cycle if order else "QUARTERLY",
            base_inr=inv.base_inr,
            gst_inr=inv.cgst_inr + inv.sgst_inr + inv.igst_inr,
            total_inr=inv.total_inr,
            payment_order_id=inv.payment_order_id,
            gateway_payment_id=order.gateway_payment_id if order else None,
            issued_at=inv.issued_at,
            sac_code=inv.sac_code or "997159",
        )
    if format == "json":
        return {"success": True, "invoice": payload}
    return HTMLResponse(content=render_gst_invoice_html(payload), headers={"Cache-Control": "no-store"})
