"""DhanHQ v2 Non-Custodial Demat Broker Provider."""

from __future__ import annotations

from typing import Any

import httpx

from src.three_baskets.models import ProposedLeg


class DhanProviderError(RuntimeError):
    """Raised on DhanHQ v2 order/holdings API errors."""


class DhanProviderClient:
    BASE_URL = "https://api.dhan.co/v2"

    def __init__(self, *, http_client: httpx.Client | None = None) -> None:
        self._client = http_client

    def place_order(
        self,
        leg: ProposedLeg,
        *,
        client_id: str,
        access_token: str,
        correlation_id: str,
        security_id: str | None = None,
    ) -> dict[str, Any]:
        payload = {
            "dhanClientId": client_id,
            "correlationId": correlation_id[:25],
            "transactionType": "BUY" if leg.side == "BUY" else "SELL",
            "exchangeSegment": "NSE_EQ",
            "productType": "CNC",
            "orderType": "LIMIT" if leg.limit_price else "MARKET",
            "validity": "DAY",
            "tradingSymbol": leg.symbol,
            "securityId": security_id or leg.symbol,
            "quantity": int(leg.quantity_or_amount),
            "price": round(leg.limit_price, 2) if leg.limit_price else 0.0,
        }
        headers = {
            "access-token": access_token,
            "client-id": client_id,
            "Content-Type": "application/json",
        }
        url = f"{self.BASE_URL}/orders"
        resp = (
            self._client.post(url, json=payload, headers=headers, timeout=12.0)
            if self._client is not None
            else httpx.post(url, json=payload, headers=headers, timeout=12.0)
        )
        if resp.status_code >= 400:
            raise DhanProviderError(f"DhanHQ /orders failed ({resp.status_code}): {resp.text}")
        return resp.json() if resp.content else {}

    def get_order_status(self, order_id: str, *, client_id: str, access_token: str) -> dict[str, Any]:
        url = f"{self.BASE_URL}/orders/{order_id}"
        headers = {"access-token": access_token, "client-id": client_id}
        resp = (
            self._client.get(url, headers=headers, timeout=10.0)
            if self._client is not None
            else httpx.get(url, headers=headers, timeout=10.0)
        )
        if resp.status_code >= 400:
            raise DhanProviderError(f"DhanHQ /orders/{order_id} failed ({resp.status_code})")
        return resp.json() if resp.content else {}
