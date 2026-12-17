"""BSE StAR MF v2.0 REST Client (UAT & LIVE) with token caching and retry."""

from __future__ import annotations

import os
import time
import uuid
from typing import Any

import httpx

from src.three_baskets.models import ProposedLeg


class BseStarMfError(RuntimeError):
    """Raised when BSE StAR MF v2.0 rejects a request."""


class BseStarMfV2Client:
    UAT_BASE_URL = "https://starmfv2demo.bseindia.com/api"
    LIVE_BASE_URL = "https://v2.bsestarmf.in/api"

    def __init__(
        self,
        *,
        mode: str = "UAT",
        member_id: str | None = None,
        user_id: str | None = None,
        password: str | None = None,
        arn_code: str | None = None,
        ria_code: str | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.mode = mode.upper().strip()
        self.base_url = (
            os.getenv("BSE_STAR_MF_BASE_URL")
            or (self.LIVE_BASE_URL if self.mode == "LIVE" else self.UAT_BASE_URL)
        ).rstrip("/")
        self.member_id = member_id or os.getenv("BSE_STAR_MF_MEMBER_ID", "")
        self.user_id = user_id or os.getenv("BSE_STAR_MF_USER_ID", "")
        self.password = password or os.getenv("BSE_STAR_MF_PASSWORD", "")
        self.arn_code = arn_code or os.getenv("BSE_STAR_MF_ARN_CODE", "ARN-000000")
        self.ria_code = ria_code or os.getenv("BSE_STAR_MF_RIA_CODE", "INA000000")
        self._client = http_client
        self._token: str | None = None
        self._token_expires_at: float = 0.0

    def _request(self, method: str, path: str, *, json_body: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        req_headers = {
            "Content-Type": "application/json",
            "X-Correlation-ID": uuid.uuid4().hex,
            **(headers or {}),
        }
        last_exc: Exception | None = None
        for attempt in range(3):
            try:
                if self._client is not None:
                    resp = self._client.request(method, url, json=json_body, headers=req_headers, timeout=15.0)
                else:
                    resp = httpx.request(method, url, json=json_body, headers=req_headers, timeout=15.0)
                if resp.status_code >= 500 and attempt < 2:
                    time.sleep(0.2 * (2 ** attempt))
                    continue
                if resp.status_code >= 400:
                    raise BseStarMfError(f"BSE StAR MF {path} failed ({resp.status_code}): {resp.text}")
                return resp.json() if resp.content else {}
            except BseStarMfError:
                raise
            except Exception as exc:
                last_exc = exc
                if attempt < 2:
                    time.sleep(0.2 * (2 ** attempt))
        raise BseStarMfError(f"BSE StAR MF request error on {path}: {last_exc}")

    def authenticate(self) -> str:
        if self._token and time.time() < self._token_expires_at - 30:
            return self._token
        data = self._request(
            "POST",
            "/login",
            json_body={
                "member_id": self.member_id,
                "user_id": self.user_id,
                "password": self.password,
            },
        )
        token = str(data.get("access_token") or data.get("token") or "")
        if not token:
            raise BseStarMfError("BSE StAR MF /login did not return access_token")
        ttl = int(data.get("expires_in") or 3600)
        self._token = token
        self._token_expires_at = time.time() + ttl
        return token

    def _auth_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.authenticate()}"}

    def verify_ucc(self, ucc: str) -> dict[str, Any]:
        return self._request("GET", f"/ucc/{ucc}", headers=self._auth_headers())

    def place_order(
        self,
        leg: ProposedLeg,
        ucc: str,
        idempotency_key: str,
        *,
        regulatory_mode: str = "DISTRIBUTOR",
        folio_number: str | None = None,
    ) -> dict[str, Any]:
        broker_code = self.arn_code if regulatory_mode == "DISTRIBUTOR" else self.ria_code
        payload = {
            "ucc": ucc,
            "scheme_code": leg.symbol,
            "buy_sell": "P" if leg.side == "BUY" else ("R" if leg.side == "REDEEM" else leg.side),
            "amount": round(leg.quantity_or_amount, 2),
            "folio_no": folio_number or "",
            "euin_or_ria_code": broker_code,
            "dp_txn": "P",
            "idempotency_key": idempotency_key,
        }
        return self._request("POST", "/order_new", json_body=payload, headers=self._auth_headers())

    def register_sip(
        self,
        leg: ProposedLeg,
        ucc: str,
        mandate_id: str,
        *,
        start_date: str,
        frequency: str = "MONTHLY",
    ) -> dict[str, Any]:
        payload = {
            "ucc": ucc,
            "scheme_code": leg.symbol,
            "installment_amount": round(leg.quantity_or_amount, 2),
            "mandate_id": mandate_id,
            "frequency": frequency,
            "start_date": start_date,
        }
        return self._request("POST", "/sip_register", json_body=payload, headers=self._auth_headers())

    def initiate_payment(self, order_ids: list[str], ucc: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/payment_initiate",
            json_body={"ucc": ucc, "order_ids": order_ids},
            headers=self._auth_headers(),
        )

    def get_order_status(self, external_order_id: str) -> dict[str, Any]:
        return self._request("GET", f"/orders/{external_order_id}", headers=self._auth_headers())
