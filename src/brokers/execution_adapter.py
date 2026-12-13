"""Live Indian Broker Execution, Holdings Sync & Real-Time Quote Adapter.

Ported from quant-algo-saas (broker_feed_service.py, dhan/holdings, baskets/dispatch)
for DhanHQ v2, Zerodha Kite Connect v3, and Upstox v2.
Never fakes or MD5-simulates fills.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from src.brokers.instrument_registry import normalize_symbol_for_broker
from src.config import get_settings

logger = logging.getLogger(__name__)


class BrokerExecutionError(RuntimeError):
    """Raised when a live broker API call fails or credentials are missing."""


def fetch_broker_holdings(broker: str, creds: dict[str, Any]) -> list[dict[str, Any]]:
    """Fetch actual Demat equity/ETF holdings from client's authenticated broker."""
    b = broker.upper().strip()
    token = creds.get("access_token", "")
    account_id = creds.get("account_id", "")

    if b == "DHAN":
        resp = httpx.get(
            "https://api.dhan.co/v2/holdings",
            headers={"access-token": token, "client-id": account_id, "Accept": "application/json"},
            timeout=10.0,
        )
        if resp.status_code == 401:
            raise BrokerExecutionError("DhanHQ session expired. Please reconnect.")
        resp.raise_for_status()
        rows = resp.json() if isinstance(resp.json(), list) else []
        return [
            {
                "ticker": str(r.get("tradingSymbol") or "").upper(),
                "isin": str(r.get("isin") or ""),
                "quantity": int(r.get("totalQty") or r.get("dpQty") or 0),
                "avg_cost": float(r.get("avgCostPrice") or 0.0),
                "ltp": float(r.get("lastTradedPrice") or 0.0),
            }
            for r in rows
            if int(r.get("totalQty") or r.get("dpQty") or 0) > 0
        ]

    if b == "ZERODHA":
        api_key = get_settings().zerodha_api_key
        resp = httpx.get(
            "https://api.kite.trade/portfolio/holdings",
            headers={"X-Kite-Version": "3", "Authorization": f"token {api_key}:{token}"},
            timeout=10.0,
        )
        if resp.status_code == 403:
            raise BrokerExecutionError("Zerodha Kite session expired. Please reconnect.")
        resp.raise_for_status()
        rows = (resp.json() or {}).get("data") or []
        return [
            {
                "ticker": str(r.get("tradingsymbol") or "").upper(),
                "isin": str(r.get("isin") or ""),
                "quantity": int(r.get("quantity") or 0) + int(r.get("t1_quantity") or 0),
                "avg_cost": float(r.get("average_price") or 0.0),
                "ltp": float(r.get("last_price") or 0.0),
            }
            for r in rows
            if (int(r.get("quantity") or 0) + int(r.get("t1_quantity") or 0)) > 0
        ]

    if b == "UPSTOX":
        resp = httpx.get(
            "https://api.upstox.com/v2/portfolio/long-term-holdings",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=10.0,
        )
        if resp.status_code == 401:
            raise BrokerExecutionError("Upstox session expired. Please reconnect.")
        resp.raise_for_status()
        rows = (resp.json() or {}).get("data") or []
        return [
            {
                "ticker": str(r.get("trading_symbol") or "").upper(),
                "isin": str(r.get("isin") or ""),
                "quantity": int(r.get("quantity") or 0),
                "avg_cost": float(r.get("average_price") or 0.0),
                "ltp": float(r.get("last_price") or 0.0),
            }
            for r in rows
            if int(r.get("quantity") or 0) > 0
        ]

    raise BrokerExecutionError(f"Holdings sync is not implemented for {b}.")


def fetch_broker_ltp_quotes(broker: str, creds: dict[str, Any], tickers: list[str]) -> dict[str, float]:
    """Fetch live market LTPs via client's BYOB broker session."""
    b = broker.upper().strip()
    token = creds.get("access_token", "")
    account_id = creds.get("account_id", "")
    quotes: dict[str, float] = {}

    if not tickers:
        return quotes

    try:
        if b == "ZERODHA":
            api_key = get_settings().zerodha_api_key
            params = [("i", f"NSE:{t.upper()}") for t in tickers]
            resp = httpx.get(
                "https://api.kite.trade/quote/ltp",
                params=params,
                headers={"X-Kite-Version": "3", "Authorization": f"token {api_key}:{token}"},
                timeout=8.0,
            )
            if resp.is_success:
                data = (resp.json() or {}).get("data") or {}
                for t in tickers:
                    px = float((data.get(f"NSE:{t.upper()}") or {}).get("last_price") or 0.0)
                    if px > 0:
                        quotes[t.upper()] = px

        elif b == "DHAN":
            sec_map = {int(normalize_symbol_for_broker(t, "DHAN")): t.upper() for t in tickers if normalize_symbol_for_broker(t, "DHAN").isdigit()}
            if sec_map:
                resp = httpx.post(
                    "https://api.dhan.co/v2/marketfeed/ltp",
                    headers={"access-token": token, "client-id": account_id, "Content-Type": "application/json"},
                    json={"NSE_EQ": list(sec_map.keys())},
                    timeout=8.0,
                )
                if resp.is_success:
                    nse_data = ((resp.json() or {}).get("data") or {}).get("NSE_EQ") or {}
                    for sid, sym in sec_map.items():
                        px = float((nse_data.get(str(sid)) or {}).get("last_price") or 0.0)
                        if px > 0:
                            quotes[sym] = px

        elif b == "UPSTOX":
            key_map = {normalize_symbol_for_broker(t, "UPSTOX"): t.upper() for t in tickers}
            resp = httpx.get(
                "https://api.upstox.com/v2/market-quote/ltp",
                params={"instrument_key": ",".join(key_map.keys())},
                headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
                timeout=8.0,
            )
            if resp.is_success:
                data = (resp.json() or {}).get("data") or {}
                for k, sym in key_map.items():
                    px = float((data.get(k) or {}).get("last_price") or 0.0)
                    if px > 0:
                        quotes[sym] = px
    except Exception as exc:
        logger.warning("[BrokerFeed] Live LTP fetch warning for %s: %s", b, exc)

    return quotes


def place_broker_basket_orders(
    broker: str,
    creds: dict[str, Any],
    orders: list[dict[str, Any]],
    *,
    client_id: str = "",
    consent_token: str | None = None,
) -> list[dict[str, Any]]:
    """Submit real CNC delivery orders to the client's authenticated broker,
    or stage via Crucible MCP when EXECUTION_BACKEND=crucible_mcp.
    """
    settings = get_settings()
    if settings.execution_backend == "crucible_mcp":
        from src.integrations.crucible_mcp_client import CrucibleMcpClient

        staged = CrucibleMcpClient().stage_india_rebalance(
            client_id=client_id or creds.get("account_id") or "SIKKA_CLIENT",
            broker=broker.upper().strip(),
            orders=orders,
            consent_token=consent_token,
        )
        approval_url = staged.get("approval_url") or staged.get("handoff_url") or ""
        staged_legs = staged.get("orders") or staged.get("deltas") or orders
        return [
            {
                "trading_symbol": str(o.get("ticker") or o.get("trading_symbol") or "").upper(),
                "exchange_order_id": str(o.get("order_id") or staged.get("handoff_id") or "CRUCIBLE_STAGED"),
                "side": str(o.get("action") or o.get("side") or "BUY").upper(),
                "ordered_qty": int(o.get("shares") or o.get("quantity") or 0),
                "filled_qty": 0,
                "ordered_price": round(float(o.get("market_price") or o.get("price") or 0.0), 2),
                "filled_price": round(float(o.get("market_price") or o.get("price") or 0.0), 2),
                "status": "STAGED_FOR_APPROVAL",
                "approval_url": approval_url,
                "execution_backend": "crucible_mcp",
            }
            for o in staged_legs
        ]

    b = broker.upper().strip()
    token = creds.get("access_token", "")
    account_id = creds.get("account_id", "")
    results: list[dict[str, Any]] = []

    if b == "DHAN":
        headers = {"access-token": token, "client-id": account_id, "Content-Type": "application/json"}
        for order in orders:
            sym = str(order.get("ticker") or order.get("trading_symbol") or "").upper()
            sec_id = normalize_symbol_for_broker(sym, "DHAN", strict=True)
            qty = int(order.get("shares") or order.get("quantity") or 0)
            px = round(float(order.get("market_price") or order.get("price") or 0.0), 2)
            payload = {
                "dhanClientId": account_id,
                "transactionType": str(order.get("action") or "BUY").upper(),
                "exchangeSegment": "NSE_EQ",
                "productType": "CNC",
                "orderType": "LIMIT" if px > 0 else "MARKET",
                "validity": "DAY",
                "securityId": sec_id,
                "quantity": qty,
                "price": px if px > 0 else 0,
            }
            resp = httpx.post("https://api.dhan.co/v2/orders", headers=headers, json=payload, timeout=10.0)
            data = resp.json() if resp.content else {}
            if not resp.is_success:
                raise BrokerExecutionError(data.get("errorMessage") or f"Dhan order failed for {sym}")
            results.append({
                "trading_symbol": sym,
                "exchange_order_id": str(data.get("orderId") or ""),
                "side": payload["transactionType"],
                "ordered_qty": qty,
                "filled_qty": 0,
                "ordered_price": px,
                "filled_price": px,
                "status": str(data.get("orderStatus") or "TRANSIT").upper(),
            })
        return results

    if b == "ZERODHA":
        api_key = get_settings().zerodha_api_key
        headers = {"X-Kite-Version": "3", "Authorization": f"token {api_key}:{token}"}
        for order in orders:
            sym = str(order.get("ticker") or order.get("trading_symbol") or "").upper()
            qty = int(order.get("shares") or order.get("quantity") or 0)
            px = round(float(order.get("market_price") or order.get("price") or 0.0), 2)
            side = str(order.get("action") or "BUY").upper()
            resp = httpx.post(
                "https://api.kite.trade/orders/regular",
                headers=headers,
                data={
                    "tradingsymbol": sym,
                    "exchange": "NSE",
                    "transaction_type": side,
                    "order_type": "LIMIT" if px > 0 else "MARKET",
                    "quantity": qty,
                    "price": px if px > 0 else 0,
                    "product": "CNC",
                    "validity": "DAY",
                },
                timeout=10.0,
            )
            data = resp.json() if resp.content else {}
            if not resp.is_success or data.get("status") != "success":
                raise BrokerExecutionError(data.get("message") or f"Zerodha order failed for {sym}")
            results.append({
                "trading_symbol": sym,
                "exchange_order_id": str((data.get("data") or {}).get("order_id") or ""),
                "side": side,
                "ordered_qty": qty,
                "filled_qty": 0,
                "ordered_price": px,
                "filled_price": px,
                "status": "OPEN",
            })
        return results

    if b == "UPSTOX":
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json", "Accept": "application/json"}
        payload = [
            {
                "quantity": int(order.get("shares") or order.get("quantity") or 0),
                "product": "D",
                "validity": "DAY",
                "price": round(float(order.get("market_price") or order.get("price") or 0.0), 2),
                "instrument_token": normalize_symbol_for_broker(str(order.get("ticker") or order.get("trading_symbol") or ""), "UPSTOX", strict=True),
                "order_type": "LIMIT" if float(order.get("market_price") or 0.0) > 0 else "MARKET",
                "transaction_type": str(order.get("action") or "BUY").upper(),
                "disclosed_quantity": 0,
                "trigger_price": 0,
                "is_amo": False,
                "correlation_id": f"sw_{idx + 1}",
            }
            for idx, order in enumerate(orders)
        ]
        resp = httpx.post("https://api.upstox.com/v2/order/multi/place", headers=headers, json=payload, timeout=12.0)
        data = resp.json() if resp.content else {}
        if not resp.is_success or data.get("status") != "success":
            raise BrokerExecutionError(data.get("message") or "Upstox multi-order placement failed.")
        placed = data.get("data") or []
        for idx, order in enumerate(orders):
            sym = str(order.get("ticker") or order.get("trading_symbol") or "").upper()
            oid = str(placed[idx].get("order_id") if idx < len(placed) else "")
            results.append({
                "trading_symbol": sym,
                "exchange_order_id": oid,
                "side": str(order.get("action") or "BUY").upper(),
                "ordered_qty": int(order.get("shares") or order.get("quantity") or 0),
                "filled_qty": 0,
                "ordered_price": round(float(order.get("market_price") or order.get("price") or 0.0), 2),
                "filled_price": round(float(order.get("market_price") or order.get("price") or 0.0), 2),
                "status": "OPEN",
            })
        return results

    raise BrokerExecutionError(f"Live order placement is not implemented for {b}.")


def fetch_broker_orderbook(broker: str, creds: dict[str, Any]) -> list[dict[str, Any]]:
    """Poll real order statuses and filled quantities from the broker."""
    b = broker.upper().strip()
    token = creds.get("access_token", "")
    account_id = creds.get("account_id", "")

    if b == "DHAN":
        resp = httpx.get(
            "https://api.dhan.co/v2/orders",
            headers={"access-token": token, "client-id": account_id, "Accept": "application/json"},
            timeout=10.0,
        )
        resp.raise_for_status()
        rows = resp.json() if isinstance(resp.json(), list) else []
        return [
            {
                "exchange_order_id": str(r.get("orderId") or ""),
                "trading_symbol": str(r.get("tradingSymbol") or "").upper(),
                "side": str(r.get("transactionType") or "BUY").upper(),
                "ordered_qty": int(r.get("quantity") or 0),
                "filled_qty": int(r.get("filledQty") or 0),
                "ordered_price": float(r.get("price") or 0.0),
                "filled_price": float(r.get("averageTradedPrice") or r.get("price") or 0.0),
                "status": "COMPLETE" if str(r.get("orderStatus") or "").upper() == "TRADED" else str(r.get("orderStatus") or "").upper(),
            }
            for r in rows
        ]

    if b == "ZERODHA":
        api_key = get_settings().zerodha_api_key
        resp = httpx.get(
            "https://api.kite.trade/orders",
            headers={"X-Kite-Version": "3", "Authorization": f"token {api_key}:{token}"},
            timeout=10.0,
        )
        resp.raise_for_status()
        rows = (resp.json() or {}).get("data") or []
        return [
            {
                "exchange_order_id": str(r.get("order_id") or ""),
                "trading_symbol": str(r.get("tradingsymbol") or "").upper(),
                "side": str(r.get("transaction_type") or "BUY").upper(),
                "ordered_qty": int(r.get("quantity") or 0),
                "filled_qty": int(r.get("filled_quantity") or 0),
                "ordered_price": float(r.get("price") or 0.0),
                "filled_price": float(r.get("average_price") or r.get("price") or 0.0),
                "status": str(r.get("status") or "").upper(),
            }
            for r in rows
        ]

    if b == "UPSTOX":
        resp = httpx.get(
            "https://api.upstox.com/v2/order/retrieve-all",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=10.0,
        )
        resp.raise_for_status()
        rows = (resp.json() or {}).get("data") or []
        return [
            {
                "exchange_order_id": str(r.get("order_id") or ""),
                "trading_symbol": str(r.get("trading_symbol") or "").upper(),
                "side": str(r.get("transaction_type") or "BUY").upper(),
                "ordered_qty": int(r.get("quantity") or 0),
                "filled_qty": int(r.get("filled_quantity") or 0),
                "ordered_price": float(r.get("price") or 0.0),
                "filled_price": float(r.get("average_price") or r.get("price") or 0.0),
                "status": str(r.get("status") or "").upper(),
            }
            for r in rows
        ]

    raise BrokerExecutionError(f"Orderbook polling is not implemented for {b}.")
