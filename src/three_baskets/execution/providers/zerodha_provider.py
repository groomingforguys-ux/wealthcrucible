"""Zerodha Kite Connect v3 & Kite Publisher Provider."""

from __future__ import annotations

import os
from typing import Any

import httpx

from src.three_baskets.models import ProposedLeg


class ZerodhaProviderError(RuntimeError):
    """Raised on Zerodha Kite Connect v3 API errors."""


class ZerodhaProviderClient:
    BASE_URL = "https://api.kite.trade"

    def __init__(self, *, api_key: str | None = None, http_client: httpx.Client | None = None) -> None:
        self.api_key = api_key or os.getenv("ZERODHA_API_KEY", "")
        self._client = http_client

    def place_order(
        self,
        leg: ProposedLeg,
        *,
        access_token: str,
        tag: str,
    ) -> dict[str, Any]:
        payload = {
            "variety": "regular",
            "exchange": "NSE",
            "tradingsymbol": leg.symbol,
            "transaction_type": "BUY" if leg.side == "BUY" else "SELL",
            "quantity": int(leg.quantity_or_amount),
            "product": "CNC",
            "order_type": "LIMIT" if leg.limit_price else "MARKET",
            "price": round(leg.limit_price, 2) if leg.limit_price else 0.0,
            "tag": tag[:20],
        }
        headers = {
            "X-Kite-Version": "3",
            "Authorization": f"token {self.api_key}:{access_token}",
        }
        url = f"{self.BASE_URL}/orders/regular"
        resp = (
            self._client.post(url, data=payload, headers=headers, timeout=12.0)
            if self._client is not None
            else httpx.post(url, data=payload, headers=headers, timeout=12.0)
        )
        if resp.status_code >= 400:
            raise ZerodhaProviderError(f"Zerodha /orders/regular failed ({resp.status_code}): {resp.text}")
        return resp.json() if resp.content else {}

    def build_kite_publisher_payload(self, legs: list[ProposedLeg]) -> list[dict[str, Any]]:
        """Generate 1-click Kite Publisher basket confirmation payload."""
        ordered = sorted(legs, key=lambda l: l.sequence_order)
        return [
            {
                "variety": "regular",
                "exchange": "NSE",
                "tradingsymbol": l.symbol,
                "transaction_type": "BUY" if l.side == "BUY" else "SELL",
                "quantity": int(l.quantity_or_amount),
                "order_type": "LIMIT" if l.limit_price else "MARKET",
                "price": round(l.limit_price, 2) if l.limit_price else 0.0,
                "product": "CNC",
                "sequence_order": l.sequence_order,
            }
            for l in ordered
        ]
