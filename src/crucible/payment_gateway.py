"""
Gateway-Agnostic Payment Adapter (Direct Bank Account Gateway / Razorpay)
=========================================================================
Supports switching between Direct Bank Account Gateway (UPI/Netbanking/e-Mandate)
and Razorpay strictly via configuration (`Settings.payment_gateway_provider`).
Never fakes payment success when gateway credentials are unconfigured.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import uuid
from dataclasses import dataclass
from typing import Any

import httpx

from src.config import get_settings

logger = logging.getLogger(__name__)


class PaymentGatewayNotConfiguredError(RuntimeError):
    """Raised when live payment gateway credentials are not yet configured."""


@dataclass
class GatewayOrderResult:
    provider: str
    gateway_order_id: str
    amount_paise: int
    currency: str
    checkout_payload: dict[str, Any]


def create_gateway_order(
    *,
    internal_order_id: str,
    amount_inr: float,
    client_id: str,
    description: str,
    notes: dict[str, Any] | None = None,
) -> GatewayOrderResult:
    settings = get_settings()
    provider = settings.payment_gateway_provider
    amount_paise = int(round(amount_inr * 100))

    if provider == "razorpay":
        if not settings.razorpay_key_id or not settings.razorpay_key_secret:
            raise PaymentGatewayNotConfiguredError(
                "Razorpay credentials (RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET) are not configured."
            )
        resp = httpx.post(
            "https://api.razorpay.com/v1/orders",
            auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
            json={
                "amount": amount_paise,
                "currency": "INR",
                "receipt": internal_order_id,
                "notes": {"client_id": client_id, "description": description, **(notes or {})},
            },
            timeout=15.0,
        )
        resp.raise_for_status()
        data = resp.json()
        return GatewayOrderResult(
            provider="razorpay",
            gateway_order_id=str(data["id"]),
            amount_paise=amount_paise,
            currency="INR",
            checkout_payload={
                "provider": "razorpay",
                "key_id": settings.razorpay_key_id,
                "order_id": str(data["id"]),
                "amount": amount_paise,
                "currency": "INR",
                "name": "Sikka Wealth",
                "description": description,
            },
        )

    # Default: Direct Bank Account Gateway (Merchant / NPCI / Bank PG API)
    if (
        not settings.direct_bank_gateway_url
        or not settings.direct_bank_merchant_id
        or not settings.direct_bank_api_key
    ):
        raise PaymentGatewayNotConfiguredError(
            "Direct bank payment gateway credentials "
            "(DIRECT_BANK_GATEWAY_URL / DIRECT_BANK_MERCHANT_ID / DIRECT_BANK_API_KEY) "
            "are not configured yet."
        )

    resp = httpx.post(
        f"{settings.direct_bank_gateway_url.rstrip('/')}/orders",
        headers={
            "Authorization": f"Bearer {settings.direct_bank_api_key}",
            "X-Merchant-Id": settings.direct_bank_merchant_id,
        },
        json={
            "merchant_order_id": internal_order_id,
            "amount_inr": round(amount_inr, 2),
            "amount_paise": amount_paise,
            "currency": "INR",
            "customer_ref": client_id,
            "description": description,
            "metadata": notes or {},
        },
        timeout=15.0,
    )
    resp.raise_for_status()
    data = resp.json()
    gateway_order_id = str(data.get("gateway_order_id") or data.get("order_id") or internal_order_id)
    return GatewayOrderResult(
        provider="direct_bank",
        gateway_order_id=gateway_order_id,
        amount_paise=amount_paise,
        currency="INR",
        checkout_payload={
            "provider": "direct_bank",
            "order_id": gateway_order_id,
            "redirect_url": data.get("payment_url") or data.get("redirect_url"),
            "upi_intent_uri": data.get("upi_intent_uri"),
            "amount_inr": round(amount_inr, 2),
            "currency": "INR",
        },
    )


def verify_payment_signature(
    *,
    provider: str,
    gateway_order_id: str,
    gateway_payment_id: str,
    gateway_signature: str,
) -> bool:
    settings = get_settings()
    if provider == "razorpay":
        secret = settings.razorpay_key_secret
        if not secret:
            raise PaymentGatewayNotConfiguredError("RAZORPAY_KEY_SECRET is not configured.")
    else:
        secret = settings.direct_bank_api_key
        if not secret:
            raise PaymentGatewayNotConfiguredError("DIRECT_BANK_API_KEY is not configured.")

    msg = f"{gateway_order_id}|{gateway_payment_id}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, gateway_signature.strip())


def verify_webhook_signature(provider: str, raw_body: bytes, signature_header: str) -> bool:
    settings = get_settings()
    secret = (
        settings.razorpay_webhook_secret
        if provider == "razorpay"
        else settings.direct_bank_webhook_secret
    )
    if not secret:
        raise PaymentGatewayNotConfiguredError(
            f"Webhook secret for payment provider '{provider}' is not configured."
        )
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header.strip())


def generate_internal_order_id() -> str:
    return f"PAY_{uuid.uuid4().hex[:14].upper()}"
