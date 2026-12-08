"""
Background Worker: Broker Execution & Fill Reconciliation
==========================================================
Routes basket orders to broker gateways, polls for fill status,
and reconciles partial fills with the original order manifest.
Runs in 'execution' queue.
"""

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import datetime, timezone

from src.db.models import AdvisoryProposal, BrokerFillLog, ClientAuditLog
from src.db.session import session_scope
from src.workers.celery_app import EXECUTION_QUEUE, app

logger = logging.getLogger(__name__)

PARTIAL_FILL_RETRY_DELAY = 60
MAX_PARTIAL_FILL_RETRIES = 3


@app.task(name="execute_broker_basket_async", queue=EXECUTION_QUEUE, max_retries=2)
def execute_broker_basket_async(
    client_id: str,
    broker: str,
    proposal_id: str,
    order_batch: list[dict],
) -> dict:
    from src.brokers.execution_adapter import place_broker_basket_orders
    from src.brokers.oauth_gateway import get_active_broker_credentials
    from src.config import get_settings

    exchange_batch_id = f"NSE_{uuid.uuid4().hex[:10].upper()}"
    logger.info("[Execution] Dispatching %d orders to %s for %s", len(order_batch), broker, client_id)

    creds = get_active_broker_credentials(client_id, broker)
    settings = get_settings()
    if creds:
        fills = place_broker_basket_orders(broker, creds, order_batch)
    elif settings.app_env == "production":
        raise RuntimeError(f"No active {broker} OAuth session found for {client_id}.")
    else:
        fills = [
            {
                "trading_symbol": order["ticker"],
                "exchange_order_id": f"DEV_{uuid.uuid4().hex[:8]}",
                "side": order.get("action", "BUY"),
                "ordered_qty": order.get("shares", 0),
                "filled_qty": order.get("shares", 0),
                "ordered_price": order.get("market_price", 0),
                "filled_price": order.get("market_price", 0),
                "fill_pct": 100.0,
                "status": "COMPLETE",
            }
            for order in order_batch
        ]

    total_filled = sum(
        (f.get("filled_qty") or f.get("ordered_qty") or 0) * (f.get("filled_price") or f.get("ordered_price") or 0.0)
        for f in fills
    )
    has_any_partials = any(f["status"] == "PARTIAL" for f in fills)
    digest = hashlib.sha256(json.dumps(fills, sort_keys=True).encode()).hexdigest()

    try:
        with session_scope() as session:
            for f in fills:
                session.add(BrokerFillLog(
                    client_id=client_id,
                    exchange_batch_id=exchange_batch_id,
                    exchange_order_id=f["exchange_order_id"],
                    trading_symbol=f["trading_symbol"],
                    side=f["side"],
                    ordered_qty=f["ordered_qty"],
                    filled_qty=f["filled_qty"],
                    ordered_price=f["ordered_price"],
                    filled_price=f["filled_price"],
                    fill_status=f["status"],
                ))

            prop = session.query(AdvisoryProposal).filter_by(proposal_id=proposal_id).one_or_none()
            if prop:
                prop.status = "EXECUTED_CONFIRMED" if not has_any_partials else "EXECUTED_PARTIAL"

            session.add(ClientAuditLog(
                client_id=client_id,
                event_type="AUTH_5_BROKER_TRADES_EXECUTED",
                payload={
                    "broker": broker,
                    "batch_id": exchange_batch_id,
                    "executed_value_inr": total_filled,
                    "fills_count": len(fills),
                    "has_partials": has_any_partials,
                },
                hash_signature=digest,
            ))
    except Exception as exc:
        logger.error("[Execution] DB write failed for %s: %s", client_id, exc)
        raise

    try:
        from src.workers.settlement_worker import process_settlement_t1
        process_settlement_t1.delay(client_id, exchange_batch_id)
    except Exception as exc:
        logger.warning("[Execution] Settlement trigger failed: %s", exc)

    result = {
        "status": "PARTIAL_EXECUTION" if has_any_partials else "FULLY_EXECUTED",
        "client_id": client_id,
        "broker": broker,
        "exchange_batch_id": exchange_batch_id,
        "executed_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S IST"),
        "total_turnover_inr": round(total_filled, 2),
        "fills": fills,
        "settlement_cycle": "T+1",
        "digest": digest,
    }

    if has_any_partials:
        partials = [f for f in fills if f["status"] == "PARTIAL"]
        unfilled = [
            {
                "ticker": f["trading_symbol"],
                "ordered": f["ordered_qty"],
                "filled": f["filled_qty"],
                "unfilled": f["ordered_qty"] - f["filled_qty"],
                "price": f["ordered_price"],
            }
            for f in partials
        ]
        result["residual_orders"] = unfilled
        result["next_action"] = "Re-optimize unfilled portion at updated market prices"

    return result


@app.task(name="reconcile_partial_fill", queue=EXECUTION_QUEUE, max_retries=3)
def reconcile_partial_fill(client_id: str, exchange_batch_id: str) -> dict:
    try:
        with session_scope() as session:
            fills = session.query(BrokerFillLog).filter_by(
                client_id=client_id, exchange_batch_id=exchange_batch_id
            ).all()

            total_ordered = sum(f.ordered_qty * f.ordered_price for f in fills)
            total_filled = sum(f.filled_qty * f.filled_price for f in fills)
            overall_fill_pct = (total_filled / total_ordered * 100) if total_ordered > 0 else 0

            if overall_fill_pct >= 95.0:
                for f in fills:
                    if f.fill_status == "PARTIAL":
                        f.fill_status = "SETTLED_PARTIAL"
                return {"status": "ACCEPTED_WITHIN_TOLERANCE", "fill_pct": overall_fill_pct}

            partials = [
                {
                    "ticker": f.trading_symbol,
                    "unfilled_qty": f.ordered_qty - f.filled_qty,
                    "price": f.ordered_price,
                }
                for f in fills if f.fill_status == "PARTIAL"
            ]
            return {
                "status": "RESIDUAL_ORDER_NEEDED",
                "client_id": client_id,
                "batch_id": exchange_batch_id,
                "overall_fill_pct": round(overall_fill_pct, 1),
                "unfilled": partials,
            }
    except Exception as exc:
        logger.error("[Execution] Reconcilation failed for batch %s: %s", exchange_batch_id, exc)
        raise
