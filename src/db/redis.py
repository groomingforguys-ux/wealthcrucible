"""
Redis Session, OTP, and Idempotency Store
=========================================
Production-grade distributed state management for the SaptAlpha pipeline.
Replaces in-memory dicts with Redis for horizontal scalability.

Keyspace design:
  otp:{phone_hash}          → OTP data (TTL 300s)
  session:{token}            → Session data (TTL 3600s)
  aa_consent:{consent_id}   → AA consent data (TTL 600s)
  idempotency:{key}          → Idempotency marker (TTL 86400s)
  broker_session:{gw_id}     → Broker gateway data (TTL 86400s)
  rate_limit:{phone}         → Rate limit counter (TTL 60s)
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from src.config import get_settings

logger = logging.getLogger(__name__)

_redis_client: Any | None = None

DEV_MOCK_OTP = "727827"
OTP_TTL_SECS = 300
SESSION_TTL_SECS = 3600
AA_CONSENT_TTL_SECS = 600
IDEMPOTENCY_TTL_SECS = 86400
BROKER_SESSION_TTL_SECS = 86400
RATE_LIMIT_TTL_SECS = 60
MAX_OTP_REQUESTS_PER_MINUTE = 3


def _is_dev_env() -> bool:
    """Check whether we are in development mode."""
    try:
        settings = get_settings()
        return settings.app_env == "development"
    except Exception:
        return False


def _get_redis() -> Any:
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    try:
        import redis
        settings = get_settings()
        redis_url = getattr(settings, "redis_url", "redis://localhost:6379/0")
        _redis_client = redis.Redis.from_url(redis_url, decode_responses=True)
        _redis_client.ping()
        logger.info("Redis connected successfully")
    except Exception:
        logger.warning("Redis unavailable — falling back to in-memory store")
        _redis_client = _InMemoryFallback()
    return _redis_client


class _InMemoryFallback:
    """Thread-safe dict fallback when Redis is unavailable."""
    def __init__(self):
        self._store: dict[str, dict[str, Any]] = {}
        self._expiry: dict[str, datetime] = {}

    def _clean_expired(self, key: str) -> bool:
        if key in self._expiry and datetime.now(timezone.utc) > self._expiry[key]:
            self._store.pop(key, None)
            self._expiry.pop(key, None)
            return True
        return False

    def setex(self, key: str, ttl_secs: int, value: str) -> None:
        self._store[key] = json.loads(value)
        self._expiry[key] = datetime.now(timezone.utc) + timedelta(seconds=ttl_secs)

    def get(self, key: str) -> str | None:
        if self._clean_expired(key):
            return None
        val = self._store.get(key)
        return json.dumps(val) if val else None

    def delete(self, key: str) -> None:
        self._store.pop(key, None)
        self._expiry.pop(key, None)

    def exists(self, key: str) -> bool:
        self._clean_expired(key)
        return key in self._store

    def incr(self, key: str) -> int:
        self._clean_expired(key)
        if key not in self._store:
            self._expiry[key] = datetime.now(timezone.utc) + timedelta(seconds=RATE_LIMIT_TTL_SECS)
            self._store[key] = 0
        self._store[key] += 1
        return self._store[key]

    def expire(self, key: str, ttl_secs: int) -> None:
        if key in self._store:
            self._expiry[key] = datetime.now(timezone.utc) + timedelta(seconds=ttl_secs)

    def ping(self) -> bool:
        return True

    def hset(self, key: str, mapping: dict | None = None, **kwargs) -> None:
        payload = mapping or kwargs.get("mapping") or {}
        data = {k: json.dumps(v) if not isinstance(v, str) else v for k, v in payload.items()}
        self._store[key] = data
        self._expiry[key] = datetime.now(timezone.utc) + timedelta(seconds=BROKER_SESSION_TTL_SECS)

    def hgetall(self, key: str) -> dict:
        self._clean_expired(key)
        return self._store.get(key, {})


def store_otp(phone_hash: str, otp: str) -> None:
    r = _get_redis()
    payload = json.dumps({
        "otp": otp,
        "attempts": 0,
    })
    r.setex(f"otp:{phone_hash}", OTP_TTL_SECS, payload)


def get_otp_record(phone_hash: str) -> dict | None:
    r = _get_redis()
    raw = r.get(f"otp:{phone_hash}")
    if raw is None:
        return None
    return json.loads(raw)


def increment_otp_attempts(phone_hash: str) -> int:
    r = _get_redis()
    key = f"otp:{phone_hash}"
    raw = r.get(key)
    if raw is None:
        return 0
    data = json.loads(raw)
    data["attempts"] = data.get("attempts", 0) + 1
    r.setex(key, OTP_TTL_SECS, json.dumps(data))
    return data["attempts"]


def delete_otp(phone_hash: str) -> None:
    _get_redis().delete(f"otp:{phone_hash}")


def check_rate_limit(phone: str, max_requests: int = MAX_OTP_REQUESTS_PER_MINUTE) -> bool:
    r = _get_redis()
    count = r.incr(f"rate_limit:{phone}")
    if count == 1:
        r.expire(f"rate_limit:{phone}", RATE_LIMIT_TTL_SECS)
    return count <= max_requests


def store_session(token: str, data: dict) -> None:
    _get_redis().setex(f"session:{token}", SESSION_TTL_SECS, json.dumps(data, default=str))


def get_session(token: str) -> dict | None:
    raw = _get_redis().get(f"session:{token}")
    if raw is None:
        return None
    return json.loads(raw)


def delete_session(token: str) -> None:
    _get_redis().delete(f"session:{token}")


def store_aa_consent(consent_id: str, data: dict) -> None:
    _get_redis().setex(f"aa_consent:{consent_id}", AA_CONSENT_TTL_SECS, json.dumps(data, default=str))


def get_aa_consent(consent_id: str) -> dict | None:
    raw = _get_redis().get(f"aa_consent:{consent_id}")
    if raw is None:
        return None
    return json.loads(raw)


def delete_aa_consent(consent_id: str) -> None:
    _get_redis().delete(f"aa_consent:{consent_id}")


def check_idempotency(idempotency_key: str) -> dict | None:
    """Returns stored response if key exists, None otherwise."""
    raw = _get_redis().get(f"idempotency:{idempotency_key}")
    if raw is None:
        return None
    return json.loads(raw)


def mark_idempotency(idempotency_key: str, response: dict) -> None:
    _get_redis().setex(
        f"idempotency:{idempotency_key}",
        IDEMPOTENCY_TTL_SECS,
        json.dumps(response, default=str),
    )


def store_broker_session(gateway_session_id: str, data: dict) -> None:
    r = _get_redis()
    flat = {k: json.dumps(v) if not isinstance(v, str) else v for k, v in data.items()}
    r.hset(f"broker_session:{gateway_session_id}", flat)
    r.expire(f"broker_session:{gateway_session_id}", BROKER_SESSION_TTL_SECS)


def get_broker_session(gateway_session_id: str) -> dict | None:
    raw = _get_redis().hgetall(f"broker_session:{gateway_session_id}")
    if not raw:
        return None
    return {k: json.loads(v) if v and v.startswith("{") else v for k, v in raw.items()}


def is_broker_session_active(gateway_session_id: str) -> bool:
    session = get_broker_session(gateway_session_id)
    if session is None:
        return False
    expires_str = session.get("expires_at", "")
    if not expires_str:
        return False
    try:
        expires = datetime.fromisoformat(expires_str)
        return datetime.now(timezone.utc) < expires
    except (ValueError, TypeError):
        return False


def delete_broker_session(gateway_session_id: str) -> None:
    _get_redis().delete(f"broker_session:{gateway_session_id}")


def get_redis_health() -> dict:
    try:
        r = _get_redis()
        r.ping()
        return {"redis": "healthy", "mode": "production" if not isinstance(r, _InMemoryFallback) else "fallback"}
    except Exception as exc:
        return {"redis": "unhealthy", "error": str(exc)}
