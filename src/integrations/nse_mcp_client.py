"""NSE MCP Market Data Client for Ops Terminal monitoring.

Provides async live/delayed equity quotes via `NSE_MCP_URL` with a 60-second
Redis cache and automatic in-memory TTL fallback when Redis is unavailable.
Public client routes never call NSE MCP directly.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any

import httpx

from src.config import get_settings
from src.db.redis import _get_redis

logger = logging.getLogger(__name__)

_CACHE_TTL_SECONDS = 60
_MEM_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


class NseMcpError(RuntimeError):
    """Raised when NSE MCP quote retrieval fails or is unconfigured."""


def clear_nse_mcp_cache() -> None:
    _MEM_CACHE.clear()


class NseMcpClient:
    """Async NSE MCP quote client with 60s Redis + in-memory TTL caching."""

    def __init__(self, base_url: str | None = None, timeout: float = 8.0) -> None:
        settings = get_settings()
        self.base_url = (base_url if base_url is not None else settings.nse_mcp_url).strip().rstrip("/")
        self.timeout = timeout

    def _cache_get(self, key: str) -> dict[str, Any] | None:
        client = _get_redis()
        if client is not None:
            try:
                raw = client.get(key)
                if raw:
                    return json.loads(raw)
            except Exception as exc:
                logger.debug("[NSE-MCP] Redis read failed, using memory fallback: %s", exc)
        entry = _MEM_CACHE.get(key)
        if entry is not None:
            expires_at, payload = entry
            if time.monotonic() < expires_at:
                return payload
            _MEM_CACHE.pop(key, None)
        return None

    def _cache_set(self, key: str, payload: dict[str, Any]) -> None:
        client = _get_redis()
        if client is not None:
            try:
                client.setex(key, _CACHE_TTL_SECONDS, json.dumps(payload))
            except Exception as exc:
                logger.debug("[NSE-MCP] Redis write failed, storing in memory: %s", exc)
        _MEM_CACHE[key] = (time.monotonic() + _CACHE_TTL_SECONDS, payload)

    async def get_quote(self, symbol: str) -> dict[str, Any]:
        sym = symbol.strip().upper()
        if not sym:
            raise ValueError("symbol must not be empty")

        cache_key = f"nse_mcp:quote:{sym}"
        cached = self._cache_get(cache_key)
        if cached is not None:
            return {**cached, "cached": True}

        if not self.base_url:
            raise NseMcpError("NSE_MCP_URL is not configured.")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(
                    self.base_url,
                    json={
                        "jsonrpc": "2.0",
                        "id": f"nse-{sym}",
                        "method": "tools/call",
                        "params": {
                            "name": "get_quote",
                            "arguments": {"symbol": sym},
                        },
                    },
                )
                resp.raise_for_status()
                body = resp.json()
        except httpx.TimeoutException as exc:
            raise NseMcpError(f"NSE MCP timed out for {sym}") from exc
        except httpx.HTTPError as exc:
            raise NseMcpError(f"NSE MCP HTTP error for {sym}: {exc}") from exc

        if isinstance(body, dict) and body.get("error"):
            err = body["error"]
            raise NseMcpError(f"NSE MCP error: {err.get('message', err)}")

        result = body.get("result", body) if isinstance(body, dict) else {}
        if isinstance(result, dict) and "content" in result and isinstance(result["content"], list):
            for item in result["content"]:
                if isinstance(item, dict) and item.get("type") == "text":
                    try:
                        parsed = json.loads(item["text"])
                        if isinstance(parsed, dict):
                            result = parsed
                            break
                    except json.JSONDecodeError:
                        pass

        payload = {
            "symbol": sym,
            "source": "NSE_MCP",
            "data": result,
            "fetched_at": int(time.time()),
            "cached": False,
        }
        self._cache_set(cache_key, payload)
        return payload
