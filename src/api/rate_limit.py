"""Lightweight sliding-window rate limiting & security headers middleware."""

from __future__ import annotations

import os
import threading
import time
from collections import OrderedDict, deque

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

DEFAULT_RATE_LIMITS: dict[str, int] = {
    "/api/v1/personalization/xray/upload-cas": 10,
    "/api/v1/personalization/xray": 30,
    "/api/v1/personalization/solve-target": 40,
    "/api/v1/retention/otp-pull/initiate": 10,
    "/api/v1/retention/otp-pull/verify": 20,
}

_SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}


class SlidingWindowRateLimiter:
    """Thread-safe per-IP rate limiter with optional Redis shared backend and bounded in-memory fallback."""

    def __init__(self, window_seconds: int = 60, max_keys: int = 10_000) -> None:
        self.window_seconds = window_seconds
        self.max_keys = max(1, max_keys)
        self._lock = threading.Lock()
        self._hits: OrderedDict[tuple[str, str], deque[float]] = OrderedDict()
        self._redis_client: object | None = None
        self._redis_init_attempted = False

    def _get_redis(self):
        use_redis = os.getenv("SIKKA_RATE_LIMIT_USE_REDIS", "").strip().lower()
        redis_url = (os.getenv("REDIS_URL") or "").strip()
        if use_redis in {"0", "false", "no"} or not redis_url:
            return None
        if use_redis not in {"1", "true", "yes"}:
            env_name = (os.getenv("APP_ENV") or os.getenv("ENVIRONMENT") or "").strip().lower()
            if env_name != "production":
                return None
        if not self._redis_init_attempted:
            self._redis_init_attempted = True
            try:
                import redis

                self._redis_client = redis.Redis.from_url(
                    redis_url,
                    socket_connect_timeout=0.5,
                    socket_timeout=0.5,
                    decode_responses=True,
                )
            except Exception:
                self._redis_client = None
        return self._redis_client

    def check(self, client_key: str, bucket: str, limit: int) -> tuple[bool, int]:
        if limit <= 0:
            return False, self.window_seconds

        r = self._get_redis()
        if r is not None:
            try:
                window_slot = int(time.time() // self.window_seconds)
                rkey = f"sikka:rl:{bucket}:{client_key}:{window_slot}"
                pipe = r.pipeline()
                pipe.incr(rkey)
                pipe.expire(rkey, self.window_seconds + 2)
                count, _ = pipe.execute()
                if int(count) > limit:
                    retry_after = max(1, self.window_seconds - int(time.time() % self.window_seconds))
                    return False, retry_after
                return True, 0
            except Exception:
                pass  # Seamless fallback to bounded in-memory sliding window

        now = time.monotonic()
        cutoff = now - self.window_seconds
        key = (client_key, bucket)
        with self._lock:
            q = self._hits.get(key)
            if q is not None:
                while q and q[0] <= cutoff:
                    q.popleft()
                if not q:
                    del self._hits[key]
                    q = None

            if q is not None and len(q) >= limit:
                self._hits.move_to_end(key)
                retry_after = max(1, int(self.window_seconds - (now - q[0])))
                return False, retry_after

            if q is None:
                while len(self._hits) >= self.max_keys:
                    self._hits.popitem(last=False)
                q = deque()
                self._hits[key] = q
            else:
                self._hits.move_to_end(key)

            q.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


_limiter = SlidingWindowRateLimiter(window_seconds=60, max_keys=10_000)


def get_rate_limiter() -> SlidingWindowRateLimiter:
    return _limiter


def _trusted_proxies() -> set[str]:
    raw = os.getenv("SIKKA_TRUSTED_PROXIES", "127.0.0.1,::1")
    return {p.strip() for p in raw.split(",") if p.strip()}


def _extract_client_ip(request: Request) -> str:
    peer_ip = request.client.host if request.client and request.client.host else "unknown"
    trusted = _trusted_proxies()
    if peer_ip in trusted:
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            parts = [p.strip() for p in xff.split(",") if p.strip()]
            for candidate in reversed(parts):
                if candidate not in trusted:
                    return candidate
            if parts:
                return parts[-1]
    return peer_ip


def _apply_security_headers(response: Response, request: Request | None = None) -> Response:
    for header, value in _SECURITY_HEADERS.items():
        response.headers.setdefault(header, value)
    if request is not None:
        proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "").split(",")[0].strip().lower()
        if proto == "https":
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


class RateLimitAndSecurityMiddleware(BaseHTTPMiddleware):
    """Enforces per-IP rate limits on public compute routes and adds security headers."""

    async def dispatch(self, request: Request, call_next) -> Response:
        enabled = os.getenv("SIKKA_RATE_LIMIT_ENABLED", "true").lower() not in {"0", "false", "no"}
        path = request.url.path

        if enabled and request.method == "POST":
            matched_limit: int | None = None
            matched_bucket: str | None = None
            for prefix, default_limit in DEFAULT_RATE_LIMITS.items():
                if path == prefix or path.startswith(prefix + "/"):
                    env_override = os.getenv("SIKKA_PUBLIC_RATE_LIMIT_PER_MIN")
                    if env_override is not None and env_override.strip().lstrip("-").isdigit():
                        matched_limit = max(1, int(env_override.strip()))
                    else:
                        matched_limit = default_limit
                    matched_bucket = prefix
                    break

            if matched_limit is not None and matched_bucket is not None:
                ip = _extract_client_ip(request)
                allowed, retry_after = _limiter.check(ip, matched_bucket, matched_limit)
                if not allowed:
                    resp = JSONResponse(
                        status_code=429,
                        content={"detail": "Rate limit exceeded. Please retry shortly."},
                        headers={"Retry-After": str(retry_after)},
                    )
                    return _apply_security_headers(resp, request)

        response = await call_next(request)
        return _apply_security_headers(response, request)
