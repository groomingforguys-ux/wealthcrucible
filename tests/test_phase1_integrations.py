"""Phase 1 tests: Canonical Equity Universe, NSE MCP client, Crucible MCP client."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from src.api.app import app
from src.brokers.execution_adapter import place_broker_basket_orders
from src.config import get_settings
from src.integrations.crucible_mcp_client import CrucibleMcpClient, CrucibleMcpError
from src.integrations.nse_mcp_client import NseMcpClient, NseMcpError, clear_nse_mcp_cache


def test_public_equity_universe_endpoint_redacts_tickers() -> None:
    client = TestClient(app)
    res = client.get("/api/v1/sikka/equity-universe")
    assert res.status_code == 200
    data = res.json()
    assert data["public_safe"] is True
    assert data["restricted_lineup_redacted"] is True
    assert data["instrument_counts"]["equities"] == 25
    assert data["instrument_counts"]["etfs"] == 3
    assert data["instrument_counts"]["total_active"] == 28
    serialized = str(data)
    assert "HDFCBANK" not in serialized
    assert "GOLDBEES" not in serialized


def test_nse_mcp_client_cache_and_fallback() -> None:
    clear_nse_mcp_cache()
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "jsonrpc": "2.0",
        "id": "nse-TCS",
        "result": {"symbol": "TCS", "ltp": 3542.5},
    }

    async def _run() -> None:
        with (
            patch("src.integrations.nse_mcp_client._get_redis", return_value=None),
            patch("httpx.AsyncClient.post", new=AsyncMock(return_value=mock_resp)) as mock_post,
        ):
            client = NseMcpClient(base_url="http://nse-mcp.local/mcp")
            first = await client.get_quote("tcs")
            assert first["cached"] is False
            assert first["data"]["ltp"] == 3542.5
            assert mock_post.await_count == 1

            second = await client.get_quote("TCS")
            assert second["cached"] is True
            assert second["data"]["ltp"] == 3542.5
            assert mock_post.await_count == 1

    asyncio.run(_run())


def test_crucible_mcp_client_and_timeout() -> None:
    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "jsonrpc": "2.0",
        "id": "sikka-1",
        "result": {"cagr_pct": 19.4, "max_drawdown_pct": -11.2},
    }

    with patch("httpx.Client.post", return_value=mock_resp):
        client = CrucibleMcpClient(base_url="https://crucible.local/api/mcp/server", api_key="test-key")
        res = client.run_backtest(symbols=["TCS", "INFY"], initial_capital=1_000_000.0)
        assert res["cagr_pct"] == 19.4

    with patch("httpx.Client.post", side_effect=httpx.ReadTimeout("timeout")):
        client = CrucibleMcpClient(base_url="https://crucible.local/api/mcp/server", api_key="test-key")
        with pytest.raises(CrucibleMcpError, match="timed out"):
            client.run_backtest(symbols=["TCS"])


def test_execution_adapter_crucible_mcp_backend() -> None:
    settings = get_settings()
    orig = settings.execution_backend
    settings.execution_backend = "crucible_mcp"
    try:
        with patch(
            "src.integrations.crucible_mcp_client.CrucibleMcpClient.stage_india_rebalance",
            return_value={
                "handoff_id": "HO_123",
                "approval_url": "https://cruciblealgo.com/approve/HO_123",
                "orders": [{"ticker": "TCS", "action": "BUY", "shares": 5, "market_price": 3500.0}],
            },
        ):
            staged = place_broker_basket_orders(
                "ZERODHA",
                {"account_id": "ZR123", "access_token": "tok"},
                [{"ticker": "TCS", "action": "BUY", "shares": 5, "market_price": 3500.0}],
                client_id="CLIENT_1",
                consent_token="CONSENT_OK",
            )
            assert len(staged) == 1
            assert staged[0]["status"] == "STAGED_FOR_APPROVAL"
            assert staged[0]["execution_backend"] == "crucible_mcp"
            assert staged[0]["approval_url"] == "https://cruciblealgo.com/approve/HO_123"
    finally:
        settings.execution_backend = orig
