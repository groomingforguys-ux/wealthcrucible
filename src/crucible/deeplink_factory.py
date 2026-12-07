"""
Deep-Link Basket Factory
=========================
Converts WealthCrucible's internal order_batch format (from Phase 5 MIP solver)
into broker-specific deep-link URLs for 1-tap mobile execution.

Supports:
  - Smallcase Gateway (multi-broker universal — 9+ brokers)
  - Zerodha Kite Publisher (Zerodha-only, direct basket URL)
  - DhanHQ Basket API (Dhan-only, direct)

The deep-link opens the client's native broker app, authenticates via
device biometrics (Face ID / Fingerprint), pre-loads the exact rebalancing
order basket, and requires only 1 user swipe to execute.

Strictly compliant with SEBI RIA Regulation 22A (Non-Discretionary Mandate):
  - Client receives the advisory recommendation (the basket)
  - Client reviews exact orders inside their regulated broker app
  - Client explicitly confirms and authorizes execution
"""

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from urllib.parse import quote, urlencode

from src.config import get_settings
from src.db.models import AdvisoryProposal, RebalanceDeepLink
from src.db.session import session_scope

logger = logging.getLogger(__name__)

LINK_EXPIRY_HOURS = 72  # Links expire after 3 days


def generate_deep_link(
    client_id: str,
    proposal_id: str,
    gateway: Literal["SMALLCASE", "KITE_PUBLISHER", "DHAN"] = "SMALLCASE",
    approved_by: str = "",
    batch_id: str | None = None,
) -> dict[str, Any]:
    """
    Generate a 1-tap execution deep-link from an existing advisory proposal.

    1. Load order basket from AdvisoryProposal
    2. Convert to gateway-specific format
    3. Generate signed shortlink
    4. Persist RebalanceDeepLink tracking record

    Parameters
    ----------
    client_id : str
        Target client.
    proposal_id : str
        The AdvisoryProposal.proposal_id containing the order batch.
    gateway : str
        Broker integration pathway.
    approved_by : str
        staff_id of the Principal Officer approving this dispatch.
    batch_id : str, optional
        Batch identifier if part of a multi-client dispatch.

    Returns
    -------
    dict with link_id, short_url, gateway_transaction_id, etc.
    """
    # Load the proposal
    with session_scope() as session:
        proposal = (
            session.query(AdvisoryProposal)
            .filter_by(proposal_id=proposal_id, client_id=client_id)
            .one_or_none()
        )
        if not proposal:
            raise ValueError(f"Proposal {proposal_id} not found for client {client_id}")

        order_batch = (
            proposal.payload.get("orders")
            or proposal.payload.get("proposed_trades")
            or []
        )

    if not order_batch:
        raise ValueError("Proposal contains no orders")

    settings = get_settings()

    # Convert to gateway format
    if gateway == "SMALLCASE":
        basket_payload = _to_smallcase_format(order_batch)
        gateway_txn_id = _create_smallcase_transaction_id(
            basket_payload,
            gateway_name=settings.smallcase_gateway_name,
            gateway_secret=settings.smallcase_gateway_secret,
            is_dev=settings.app_env == "development",
        )
    elif gateway == "KITE_PUBLISHER":
        basket_payload = _to_kite_publisher_format(order_batch)
        gateway_txn_id = f"KP_{uuid.uuid4().hex[:12].upper()}"
    elif gateway == "DHAN":
        basket_payload = _to_dhan_format(order_batch)
        gateway_txn_id = _create_dhan_basket_id(
            basket_payload,
            dhan_client_id=settings.dhan_client_id,
            dhan_access_token=settings.dhan_access_token,
            is_dev=settings.app_env == "development",
        )
    else:
        raise ValueError(f"Unsupported gateway: {gateway}")

    # Generate signed shortlink
    link_id = f"RL_{uuid.uuid4().hex[:12].upper()}"
    settings = get_settings()
    base_url = getattr(settings, "deeplink_base_url", "https://crucible.to")
    short_code = hashlib.sha256(
        f"{link_id}:{client_id}:{proposal_id}".encode()
    ).hexdigest()[:8]
    short_url = f"{base_url}/rb/{short_code}"

    expires_at = (datetime.now(timezone.utc) + timedelta(hours=LINK_EXPIRY_HOURS)).replace(tzinfo=None)

    # Persist tracking record
    with session_scope() as session:
        session.add(RebalanceDeepLink(
            link_id=link_id,
            client_id=client_id,
            proposal_id=proposal_id,
            gateway_provider=gateway,
            gateway_transaction_id=gateway_txn_id,
            short_url=short_url,
            basket_payload=basket_payload,
            state="CREATED",
            expires_at=expires_at,
            approved_by=approved_by or "SYSTEM",
            approved_at=datetime.now(timezone.utc).replace(tzinfo=None),
            batch_id=batch_id,
        ))

    logger.info(
        "[DeepLink] Generated %s link for %s: %s (proposal %s, %d orders)",
        gateway, client_id, short_url, proposal_id, len(order_batch),
    )

    return {
        "link_id": link_id,
        "short_url": short_url,
        "gateway": gateway,
        "gateway_transaction_id": gateway_txn_id,
        "orders_count": len(order_batch),
        "expires_at": expires_at.isoformat(),
        "state": "CREATED",
    }


def _create_smallcase_transaction_id(
    basket_payload: dict[str, Any],
    gateway_name: str,
    gateway_secret: str,
    is_dev: bool,
) -> str:
    """Create a Smallcase Gateway transactionId when credentials are configured."""
    if gateway_secret:
        import httpx

        resp = httpx.post(
            f"https://gatewayapi.smallcase.com/gateway/{gateway_name}/transaction",
            json={"intent": "TRANSACTION", "orderConfig": basket_payload},
            headers={"x-gateway-secret": gateway_secret},
            timeout=10.0,
        )
        resp.raise_for_status()
        data = resp.json()
        txn_id = (data.get("data") or {}).get("transactionId") or data.get("transactionId")
        if txn_id:
            return str(txn_id)
    if not is_dev:
        raise RuntimeError(
            "Smallcase Gateway secret is required in non-development environments."
        )
    return f"SC_{uuid.uuid4().hex[:12].upper()}"


def _create_dhan_basket_id(
    basket_payload: dict[str, Any],
    dhan_client_id: str,
    dhan_access_token: str,
    is_dev: bool,
) -> str:
    """Create a DhanHQ basket order ID when credentials are configured."""
    if dhan_client_id and dhan_access_token:
        import httpx

        resp = httpx.post(
            "https://api.dhan.co/v2/orders",
            json={**basket_payload, "dhanClientId": dhan_client_id},
            headers={"access-token": dhan_access_token},
            timeout=10.0,
        )
        resp.raise_for_status()
        data = resp.json()
        order_id = data.get("orderId") or data.get("basketId")
        if order_id:
            return str(order_id)
    if not is_dev:
        raise RuntimeError(
            "DhanHQ client_id and access_token are required in non-development environments."
        )
    return f"DH_{uuid.uuid4().hex[:12].upper()}"


def _to_smallcase_format(order_batch: list[dict]) -> dict:
    """
    Convert WealthCrucible order_batch to Smallcase Gateway format.
    Smallcase Gateway provides a universal deep-link that works across
    Zerodha, Groww, Angel One, Upstox, HDFC Sky, Kotak Neo, ICICI Direct, Dhan, 5paisa.
    """
    return {
        "type": "TRANSACTION",
        "orders": [
            {
                "ticker": o["ticker"],
                "exchange": o.get("exchange", "NSE"),
                "transactionType": o.get("action", "BUY"),
                "quantity": o.get("shares", 0),
                "orderType": o.get("order_type", "MARKET"),
                "product": o.get("product", "CNC"),
            }
            for o in order_batch
            if o.get("shares", 0) > 0
        ],
    }


def _to_kite_publisher_format(order_batch: list[dict]) -> dict:
    """
    Convert to Zerodha Kite Publisher basket URL format.
    Generates a URL of the form:
      https://kite.zerodha.com/connect/basket?api_key=KEY&data=[orders]
    On mobile, this deep-links into the native Kite app with biometric unlock.
    """
    return {
        "orders": [
            {
                "variety": "regular",
                "tradingsymbol": o["ticker"],
                "exchange": o.get("exchange", "NSE"),
                "transaction_type": o.get("action", "BUY"),
                "quantity": o.get("shares", 0),
                "order_type": o.get("order_type", "MARKET"),
                "product": o.get("product", "CNC"),
            }
            for o in order_batch
            if o.get("shares", 0) > 0
        ],
    }


def _to_dhan_format(order_batch: list[dict]) -> dict:
    """Convert to DhanHQ Basket API format."""
    return {
        "orders": [
            {
                "securityId": o["ticker"],
                "exchangeSegment": "NSE_EQ",
                "transactionType": o.get("action", "BUY"),
                "quantity": o.get("shares", 0),
                "orderType": "MARKET",
                "productType": "CNC",
            }
            for o in order_batch
            if o.get("shares", 0) > 0
        ],
    }


def update_deep_link_state(
    link_id: str,
    new_state: str,
    metadata: dict | None = None,
) -> dict[str, Any]:
    """
    Update the pipeline state of a deep-link.
    Called by webhook handlers when the client interacts with the link.

    State machine:
      CREATED → DISPATCHED → DELIVERED → OPENED → BROKER_AUTHENTICATED
      → BASKET_REVIEWED → EXECUTED → SETTLED

    Error states:
      EXPIRED (72h no action), ABANDONED (client closed app), REJECTED (client cancelled)
    """
    timestamp_field_map = {
        "DISPATCHED": "dispatched_at",
        "DELIVERED": "dispatched_at",
        "OPENED": "opened_at",
        "BROKER_AUTHENTICATED": "opened_at",
        "BASKET_REVIEWED": "opened_at",
        "EXECUTED": "executed_at",
        "SETTLED": "executed_at",
    }

    with session_scope() as session:
        link = (
            session.query(RebalanceDeepLink)
            .filter_by(link_id=link_id)
            .one_or_none()
        )
        if not link:
            raise ValueError(f"Deep-link {link_id} not found")

        old_state = link.state
        link.state = new_state

        target_client_id = link.client_id
        ts_field = timestamp_field_map.get(new_state)
        if ts_field and getattr(link, ts_field) is None:
            setattr(link, ts_field, datetime.now(timezone.utc).replace(tzinfo=None))

    logger.info(
        "[DeepLink] State transition: %s → %s for link %s (client %s)",
        old_state, new_state, link_id, target_client_id,
    )
    return {"link_id": link_id, "old_state": old_state, "new_state": new_state}


def expire_stale_deep_links() -> int:
    """Expire all deep-links past their 72h window. Called by Celery Beat."""
    now_utc = datetime.now(timezone.utc)
    count = 0
    with session_scope() as session:
        stale = (
            session.query(RebalanceDeepLink)
            .filter(
                RebalanceDeepLink.state.in_(["CREATED", "DISPATCHED", "DELIVERED"]),
                RebalanceDeepLink.expires_at < now_utc.replace(tzinfo=None),
            )
            .all()
        )
        for link in stale:
            link.state = "EXPIRED"
            count += 1

    if count:
        logger.info("[DeepLink] Expired %d stale deep-links", count)
    return count


def resolve_short_link(short_code: str) -> dict[str, Any]:
    """
    Resolve a /rb/{short_code} deep-link to the target broker URL.
    Transitions state: DISPATCHED/DELIVERED/CREATED -> OPENED.
    Returns target execution URL and metadata.
    """
    with session_scope() as session:
        link = (
            session.query(RebalanceDeepLink)
            .filter(RebalanceDeepLink.short_url.like(f"%/{short_code}"))
            .one_or_none()
        )
        if not link:
            raise ValueError(f"Deep link short code '{short_code}' not found")

        now_utc = datetime.now(timezone.utc)
        # Normalize expires_at to aware for comparison (DB stores naive UTC datetimes)
        expires_at = link.expires_at
        if expires_at is not None and expires_at.tzinfo is None:
            expires_at_aware = expires_at.replace(tzinfo=timezone.utc)
        else:
            expires_at_aware = expires_at
        if expires_at_aware and now_utc > expires_at_aware:
            link.state = "EXPIRED"
            raise ValueError(f"Deep link '{short_code}' expired at {link.expires_at.isoformat()}")

        if link.state in ("CREATED", "DISPATCHED", "DELIVERED"):
            link.state = "OPENED"
            # Strip tzinfo for naive DB column
            link.opened_at = now_utc.replace(tzinfo=None)

        gateway = link.gateway_provider
        orders = link.basket_payload or {}

        if gateway == "SMALLCASE":
            target_url = f"https://gateway.smallcase.com/transaction?transactionId={link.gateway_transaction_id}"
        elif gateway == "KITE_PUBLISHER":
            data_str = json.dumps(orders.get("orders", []))
            api_key = get_settings().zerodha_api_key or "wealthcrucible"
            target_url = f"https://kite.zerodha.com/connect/basket?api_key={quote(api_key)}&data={quote(data_str)}"
        elif gateway == "DHAN":
            target_url = f"https://invite.dhan.co/basket?id={link.gateway_transaction_id}"
        else:
            target_url = f"https://crucible.to/review/{link.link_id}"

        return {
            "link_id": link.link_id,
            "client_id": link.client_id,
            "proposal_id": link.proposal_id,
            "gateway": gateway,
            "target_url": target_url,
            "state": link.state,
            "expires_at": link.expires_at.isoformat() if link.expires_at else None,
        }


def get_client_deep_links(client_id: str) -> list[dict[str, Any]]:
    """Fetch all rebalance deep-links generated for a client."""
    with session_scope() as session:
        links = (
            session.query(RebalanceDeepLink)
            .filter_by(client_id=client_id)
            .order_by(RebalanceDeepLink.approved_at.desc())
            .all()
        )
        return [
            {
                "link_id": l.link_id,
                "client_id": l.client_id,
                "proposal_id": l.proposal_id,
                "gateway_provider": l.gateway_provider,
                "short_url": l.short_url,
                "state": l.state,
                "approved_at": l.approved_at.isoformat() if l.approved_at else None,
                "opened_at": l.opened_at.isoformat() if l.opened_at else None,
                "executed_at": l.executed_at.isoformat() if l.executed_at else None,
                "expires_at": l.expires_at.isoformat() if l.expires_at else None,
            }
            for l in links
        ]

