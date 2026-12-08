"""
Client Authentication & Paid Entitlement Guards
================================================
HMAC-SHA256 signed JWT session tokens (Bearer header or HttpOnly cookie)
and FastAPI dependencies enforcing authentication and paid subscription status.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any

from fastapi import Depends, HTTPException, Request

from src.config import get_settings
from src.db.models import ClientSubscription
from src.db.session import session_scope

CLIENT_COOKIE_NAME = "sikka_client_session"


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + pad)


def sign_client_jwt(
    client_id: str,
    phone_masked: str = "",
    ttl_hours: int | None = None,
) -> str:
    settings = get_settings()
    ttl = ttl_hours if ttl_hours is not None else settings.client_session_ttl_hours
    now = int(time.time())
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = _b64url_encode(
        json.dumps(
            {
                "sub": client_id,
                "phone": phone_masked,
                "iat": now,
                "exp": now + (ttl * 3600),
            },
            separators=(",", ":"),
        ).encode()
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = hmac.new(settings.client_jwt_secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64url_encode(sig)}"


def verify_client_jwt(token: str) -> dict[str, Any] | None:
    if not token or token.count(".") != 2:
        return None
    try:
        header_b64, payload_b64, sig_b64 = token.split(".")
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        secret = get_settings().client_jwt_secret.encode("utf-8")
        expected_sig = hmac.new(secret, signing_input, hashlib.sha256).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        if not payload.get("sub"):
            return None
        return payload
    except Exception:
        return None


def _extract_token(request: Request) -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        return auth_header.split(" ", 1)[1].strip()
    cookie_tok = request.cookies.get(CLIENT_COOKIE_NAME)
    if cookie_tok:
        return cookie_tok.strip()
    return None


def optional_client_auth(request: Request) -> dict[str, Any] | None:
    token = _extract_token(request)
    if not token:
        return None
    return verify_client_jwt(token)


def require_client_auth(request: Request) -> dict[str, Any]:
    claims = optional_client_auth(request)
    if not claims:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please verify your mobile number via OTP.",
        )
    return claims


def has_active_subscription(client_id: str) -> ClientSubscription | None:
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with session_scope() as session:
        sub = (
            session.query(ClientSubscription)
            .filter(
                ClientSubscription.client_id == client_id,
                ClientSubscription.status == "ACTIVE",
                ClientSubscription.current_period_end >= now,
            )
            .order_by(ClientSubscription.current_period_end.desc())
            .first()
        )
        if sub is not None:
            session.expunge(sub)
        return sub


def require_active_subscription(
    claims: dict[str, Any] = Depends(require_client_auth),
) -> dict[str, Any]:
    client_id = str(claims["sub"])
    sub = has_active_subscription(client_id)
    if not sub:
        raise HTTPException(
            status_code=402,
            detail="Active subscription required to unlock exact portfolio holdings and rebalancing.",
        )
    return {**claims, "subscription_id": sub.subscription_id, "plan_type": sub.plan_type}
