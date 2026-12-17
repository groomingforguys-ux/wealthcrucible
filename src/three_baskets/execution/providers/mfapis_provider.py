"""MfAPIs / AssetPlus REST Provider Client."""

from __future__ import annotations

import os
from typing import Any

import httpx

from src.three_baskets.models import ProposedLeg


class MfApisError(RuntimeError):
    """Raised when MfAPIs rejects a mutual fund request."""


class MfApisClient:
    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key or os.getenv("MFAPIS_API_KEY", "")
        self.base_url = (base_url or os.getenv("MFAPIS_BASE_URL", "https://api.mfapis.in/v1")).rstrip("/")
        self._client = http_client

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}/{path.lstrip('/')}"
        headers = {"x-api-key": self.api_key, "Content-Type": "application/json"}
        resp = (
            self._client.post(url, json=payload, headers=headers, timeout=15.0)
            if self._client is not None
            else httpx.post(url, json=payload, headers=headers, timeout=15.0)
        )
        if resp.status_code >= 400:
            raise MfApisError(f"MfAPIs {path} failed ({resp.status_code}): {resp.text}")
        return resp.json() if resp.content else {}

    def place_order(
        self,
        leg: ProposedLeg,
        ucc: str,
        idempotency_key: str,
        *,
        folio_number: str | None = None,
    ) -> dict[str, Any]:
        endpoint = {
            "BUY": "orders/purchase",
            "REDEEM": "orders/redeem",
            "SELL": "orders/redeem",
            "SWITCH": "orders/switch",
        }.get(leg.side, "orders/purchase")
        return self._post(
            endpoint,
            {
                "ucc": ucc,
                "symbol": leg.symbol,
                "amount": round(leg.quantity_or_amount, 2),
                "folio": folio_number,
                "idempotency_key": idempotency_key,
            },
        )

    def register_sip(self, leg: ProposedLeg, ucc: str, mandate_id: str) -> dict[str, Any]:
        return self._post(
            "orders/sip",
            {
                "ucc": ucc,
                "symbol": leg.symbol,
                "amount": round(leg.quantity_or_amount, 2),
                "mandate_id": mandate_id,
            },
        )

    def sync_holdings(self, ucc: str) -> list[dict[str, Any]]:
        url = f"{self.base_url}/holdings/sync?ucc={ucc}"
        headers = {"x-api-key": self.api_key}
        resp = (
            self._client.get(url, headers=headers, timeout=15.0)
            if self._client is not None
            else httpx.get(url, headers=headers, timeout=15.0)
        )
        if resp.status_code >= 400:
            raise MfApisError(f"MfAPIs holdings/sync failed ({resp.status_code})")
        return (resp.json() or {}).get("holdings") or []
