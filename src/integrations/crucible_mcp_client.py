"""Crucible Remote MCP Client for Ops Research & Optional Rebalance Staging.

Connects to `CRUCIBLE_MCP_URL` (JSON-RPC 2.0 Streamable HTTP) with
`CRUCIBLE_MCP_API_KEY` and a strict 10s timeout for two tools only:
  - `run_backtest` (Ops Research Studio ad-hoc backtests)
  - `stage_india_rebalance` (optional `EXECUTION_BACKEND=crucible_mcp` staging)
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any

import httpx

from src.config import get_settings

logger = logging.getLogger(__name__)


class CrucibleMcpError(RuntimeError):
    """Raised when a Crucible Remote MCP call fails, times out, or is unconfigured."""


class CrucibleMcpClient:
    """Thin client for Crucible Remote MCP `run_backtest` and `stage_india_rebalance`."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 10.0,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url if base_url is not None else settings.crucible_mcp_url).strip().rstrip("/")
        self.api_key = (api_key if api_key is not None else settings.crucible_mcp_api_key).strip()
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
            headers["x-crucible-api-key"] = self.api_key
        return headers

    def _parse_rpc_result(self, body: Any) -> dict[str, Any]:
        if not isinstance(body, dict):
            raise CrucibleMcpError("Invalid JSON-RPC response from Crucible MCP.")
        if body.get("error"):
            err = body["error"]
            raise CrucibleMcpError(f"Crucible MCP error: {err.get('message', err)}")
        result = body.get("result")
        if isinstance(result, dict) and isinstance(result.get("content"), list):
            for item in result["content"]:
                if isinstance(item, dict) and item.get("type") == "text":
                    try:
                        parsed = json.loads(item["text"])
                        if isinstance(parsed, dict):
                            return parsed
                    except json.JSONDecodeError:
                        return {"raw_text": item["text"]}
        return result if isinstance(result, dict) else {"result": result}

    def _call_tool_sync(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if not self.base_url:
            raise CrucibleMcpError("CRUCIBLE_MCP_URL is not configured.")
        rpc_payload = {
            "jsonrpc": "2.0",
            "id": f"sikka-{uuid.uuid4().hex[:10]}",
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments,
            },
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(self.base_url, headers=self._headers(), json=rpc_payload)
                resp.raise_for_status()
                return self._parse_rpc_result(resp.json())
        except httpx.TimeoutException as exc:
            raise CrucibleMcpError(f"Crucible MCP {tool_name} timed out after {self.timeout}s") from exc
        except httpx.HTTPError as exc:
            raise CrucibleMcpError(f"Crucible MCP {tool_name} HTTP error: {exc}") from exc

    async def _call_tool_async(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if not self.base_url:
            raise CrucibleMcpError("CRUCIBLE_MCP_URL is not configured.")
        rpc_payload = {
            "jsonrpc": "2.0",
            "id": f"sikka-{uuid.uuid4().hex[:10]}",
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments,
            },
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(self.base_url, headers=self._headers(), json=rpc_payload)
                resp.raise_for_status()
                return self._parse_rpc_result(resp.json())
        except httpx.TimeoutException as exc:
            raise CrucibleMcpError(f"Crucible MCP {tool_name} timed out after {self.timeout}s") from exc
        except httpx.HTTPError as exc:
            raise CrucibleMcpError(f"Crucible MCP {tool_name} HTTP error: {exc}") from exc

    def run_backtest(
        self,
        *,
        market: str = "INDIA",
        symbols: list[str] | None = None,
        weights: dict[str, float] | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        initial_capital: float = 1_000_000.0,
    ) -> dict[str, Any]:
        args: dict[str, Any] = {
            "market": market,
            "initial_capital": initial_capital,
        }
        if symbols:
            args["symbols"] = symbols
        if weights:
            args["weights"] = weights
        if start_date:
            args["start_date"] = start_date
        if end_date:
            args["end_date"] = end_date
        return self._call_tool_sync("run_backtest", args)

    async def run_backtest_async(
        self,
        *,
        market: str = "INDIA",
        symbols: list[str] | None = None,
        weights: dict[str, float] | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        initial_capital: float = 1_000_000.0,
    ) -> dict[str, Any]:
        args: dict[str, Any] = {
            "market": market,
            "initial_capital": initial_capital,
        }
        if symbols:
            args["symbols"] = symbols
        if weights:
            args["weights"] = weights
        if start_date:
            args["start_date"] = start_date
        if end_date:
            args["end_date"] = end_date
        return await self._call_tool_async("run_backtest", args)

    def stage_india_rebalance(
        self,
        *,
        client_id: str,
        broker: str,
        orders: list[dict[str, Any]],
        consent_token: str | None = None,
    ) -> dict[str, Any]:
        args: dict[str, Any] = {
            "client_id": client_id,
            "broker": broker,
            "orders": orders,
        }
        if consent_token:
            args["consent_token"] = consent_token
        return self._call_tool_sync("stage_india_rebalance", args)
