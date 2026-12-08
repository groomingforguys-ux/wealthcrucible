"""Multi-Broker OAuth 2.0 Authorize, Token Exchange & Encrypted Session Vault.

Ported from quant-algo-saas/src/lib/broker-oauth-config.ts and oauth/authorize + callback.
Supports Zerodha Kite, Upstox v2, Fyers v3, Angel One, and DhanHQ.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import httpx

from src.config import get_settings
from src.crucible.crypto_vault import decrypt_secret, encrypt_secret
from src.db.models import ClientBrokerSession
from src.db.session import session_scope

IST = ZoneInfo("Asia/Kolkata")
SUPPORTED_BROKERS = {"ZERODHA", "UPSTOX", "FYERS", "ANGELONE", "ANGEL_ONE", "DHAN"}


def _canonical_broker(broker: str) -> str:
    b = (broker or "").upper().strip()
    if b == "ANGEL_ONE":
        return "ANGELONE"
    if b not in SUPPORTED_BROKERS:
        raise ValueError(f"Unsupported broker: {broker}")
    return b


def _next_6am_ist_utc() -> datetime:
    now_ist = datetime.now(IST)
    tomorrow = (now_ist + timedelta(days=1)).replace(hour=6, minute=0, second=0, microsecond=0)
    return tomorrow.astimezone(timezone.utc).replace(tzinfo=None)


def _state_signing_key() -> bytes:
    settings = get_settings()
    raw = settings.encryption_key or settings.client_jwt_secret
    return raw.encode("utf-8")


def sign_oauth_state(client_id: str, broker: str) -> str:
    payload_obj = {
        "sub": client_id,
        "broker": _canonical_broker(broker),
        "nonce": secrets.token_hex(12),
        "ts": int(time.time()),
    }
    encoded = base64.urlsafe_b64encode(json.dumps(payload_obj, separators=(",", ":")).encode()).rstrip(b"=").decode()
    sig = base64.urlsafe_b64encode(hmac.new(_state_signing_key(), encoded.encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
    return f"{encoded}.{sig}"


def verify_oauth_state(state: str, max_age_seconds: int = 900) -> dict[str, Any]:
    if not state or "." not in state:
        raise ValueError("Invalid OAuth state format.")
    encoded, sig = state.split(".", 1)
    expected = base64.urlsafe_b64encode(hmac.new(_state_signing_key(), encoded.encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
    if not hmac.compare_digest(sig, expected):
        raise ValueError("Invalid OAuth state signature.")
    pad = "=" * (-len(encoded) % 4)
    decoded = json.loads(base64.urlsafe_b64decode(encoded + pad).decode("utf-8"))
    if int(time.time()) - int(decoded.get("ts", 0)) > max_age_seconds:
        raise ValueError("OAuth state expired. Please retry broker connection.")
    return decoded


def build_authorize_url(broker: str, client_id: str, redirect_uri: str) -> dict[str, str]:
    settings = get_settings()
    b = _canonical_broker(broker)
    state = sign_oauth_state(client_id, b)

    if b == "ZERODHA":
        if not settings.zerodha_api_key or settings.zerodha_api_key == "wealthcrucible" and settings.app_env == "production":
            raise RuntimeError("ZERODHA_API_KEY is not configured for production OAuth.")
        qs = urlencode({"v": "3", "api_key": settings.zerodha_api_key, "redirect_uri": redirect_uri, "state": state})
        return {"broker": b, "authorize_url": f"https://kite.zerodha.com/connect/login?{qs}", "state": state}

    if b == "UPSTOX":
        if not settings.upstox_api_key:
            raise RuntimeError("UPSTOX_API_KEY is not configured.")
        qs = urlencode({"response_type": "code", "client_id": settings.upstox_api_key, "redirect_uri": redirect_uri, "state": state})
        return {"broker": b, "authorize_url": f"https://api.upstox.com/v2/login/authorization/dialog?{qs}", "state": state}

    if b == "FYERS":
        if not settings.fyers_app_id:
            raise RuntimeError("FYERS_APP_ID is not configured.")
        qs = urlencode({"client_id": settings.fyers_app_id, "redirect_uri": redirect_uri, "response_type": "code", "state": state})
        return {"broker": b, "authorize_url": f"https://api-t1.fyers.in/api/v3/generate-authcode?{qs}", "state": state}

    if b == "ANGELONE":
        if not settings.angelone_api_key:
            raise RuntimeError("ANGELONE_API_KEY is not configured.")
        qs = urlencode({"api_key": settings.angelone_api_key, "state": state})
        return {"broker": b, "authorize_url": f"https://smartapi.angelbroking.com/publisher-login?{qs}", "state": state}

    # DHAN uses access-token / consent app flow
    return {
        "broker": "DHAN",
        "authorize_url": f"{redirect_uri}?broker=DHAN&state={state}",
        "state": state,
    }


def exchange_broker_code(
    *,
    broker: str,
    code_or_token: str,
    redirect_uri: str,
    extra_params: dict[str, str] | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    b = _canonical_broker(broker)
    extra = extra_params or {}

    if b == "ZERODHA":
        if not settings.zerodha_api_key or not settings.zerodha_api_secret:
            raise RuntimeError("ZERODHA_API_KEY and ZERODHA_API_SECRET are required.")
        checksum = hashlib.sha256(
            f"{settings.zerodha_api_key}{code_or_token}{settings.zerodha_api_secret}".encode()
        ).hexdigest()
        resp = httpx.post(
            "https://api.kite.trade/session/token",
            headers={"X-Kite-Version": "3"},
            data={"api_key": settings.zerodha_api_key, "request_token": code_or_token, "checksum": checksum},
            timeout=15.0,
        )
        data = resp.json()
        if not resp.is_success or data.get("status") != "success":
            raise RuntimeError(data.get("message") or "Zerodha token exchange failed.")
        payload = data["data"]
        return {
            "broker": "ZERODHA",
            "access_token": payload["access_token"],
            "account_id": payload.get("user_id") or extra.get("user_id") or "ZERODHA_USER",
            "expires_at": _next_6am_ist_utc(),
            "metadata": {"user_name": payload.get("user_name")},
        }

    if b == "UPSTOX":
        if not settings.upstox_api_key or not settings.upstox_api_secret:
            raise RuntimeError("UPSTOX_API_KEY and UPSTOX_API_SECRET are required.")
        resp = httpx.post(
            "https://api.upstox.com/v2/login/authorization/token",
            headers={"Accept": "application/json"},
            data={
                "code": code_or_token,
                "client_id": settings.upstox_api_key,
                "client_secret": settings.upstox_api_secret,
                "redirect_uri": redirect_uri.split("?")[0],
                "grant_type": "authorization_code",
            },
            timeout=15.0,
        )
        data = resp.json()
        if not resp.is_success or not data.get("access_token"):
            raise RuntimeError(data.get("message") or "Upstox token exchange failed.")
        return {
            "broker": "UPSTOX",
            "access_token": data["access_token"],
            "account_id": str(data.get("user_id") or "UPSTOX_USER"),
            "expires_at": _next_6am_ist_utc(),
            "metadata": {"user_name": data.get("user_name")},
        }

    if b == "FYERS":
        if not settings.fyers_app_id or not settings.fyers_secret_key:
            raise RuntimeError("FYERS_APP_ID and FYERS_SECRET_KEY are required.")
        app_hash = hashlib.sha256(f"{settings.fyers_app_id}:{settings.fyers_secret_key}".encode()).hexdigest()
        resp = httpx.post(
            "https://api-t1.fyers.in/api/v3/validate-authcode",
            json={"grant_type": "authorization_code", "appIdHash": app_hash, "code": code_or_token.strip()},
            timeout=15.0,
        )
        data = resp.json()
        if not resp.is_success or data.get("s") != "ok" or not data.get("access_token"):
            raise RuntimeError(data.get("message") or "Fyers auth code validation failed.")
        return {
            "broker": "FYERS",
            "access_token": data["access_token"],
            "account_id": extra.get("user_id") or settings.fyers_app_id.split("-")[0],
            "expires_at": _next_6am_ist_utc(),
            "metadata": {},
        }

    if b == "ANGELONE":
        return {
            "broker": "ANGELONE",
            "access_token": code_or_token.strip(),
            "account_id": extra.get("client_id") or extra.get("clientcode") or "ANGEL_USER",
            "expires_at": _next_6am_ist_utc(),
            "metadata": {"feed_token": extra.get("feed_token", "")},
        }

    # DHAN direct access token
    return {
        "broker": "DHAN",
        "access_token": code_or_token.strip(),
        "account_id": extra.get("dhanClientId") or extra.get("client_id") or settings.dhan_client_id or "DHAN_USER",
        "expires_at": _next_6am_ist_utc(),
        "metadata": {},
    }


def save_client_broker_session(
    *,
    client_id: str,
    broker: str,
    account_id: str,
    access_token: str,
    expires_at: datetime,
    metadata: dict[str, Any] | None = None,
) -> None:
    b = _canonical_broker(broker)
    enc, iv_hex, tag_hex = encrypt_secret(access_token)
    with session_scope() as session:
        session.query(ClientBrokerSession).filter_by(client_id=client_id, broker=b, status="ACTIVE").update(
            {"status": "REVOKED"}, synchronize_session=False
        )
        session.add(
            ClientBrokerSession(
                client_id=client_id,
                broker=b,
                broker_account_id=account_id,
                access_token_enc=enc,
                iv_hex=iv_hex,
                auth_tag_hex=tag_hex,
                metadata_json=metadata or {},
                expires_at=expires_at,
                status="ACTIVE",
            )
        )


def get_active_broker_credentials(client_id: str, broker: str | None = None) -> dict[str, Any] | None:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with session_scope() as session:
        q = session.query(ClientBrokerSession).filter(
            ClientBrokerSession.client_id == client_id,
            ClientBrokerSession.status == "ACTIVE",
            ClientBrokerSession.expires_at > now,
        )
        if broker:
            q = q.filter(ClientBrokerSession.broker == _canonical_broker(broker))
        row = q.order_by(ClientBrokerSession.created_at.desc()).first()
        if not row:
            return None
        token = decrypt_secret(row.access_token_enc, row.iv_hex, row.auth_tag_hex)
        return {
            "broker": row.broker,
            "account_id": row.broker_account_id,
            "access_token": token,
            "metadata": row.metadata_json or {},
            "expires_at": row.expires_at.isoformat(),
        }
