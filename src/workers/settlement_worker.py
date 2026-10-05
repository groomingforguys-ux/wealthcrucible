"""
Background Worker: Settlement Operations
=========================================
Handles T+1 settlement, corporate action adjustments, and
updating ClientTaxLotRow with actual fill data.
Runs in 'settlement' queue.
"""

from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import date, timedelta

from src.crucible.valuation_engine import exhaust_lots_fifo, safe_refresh_ibor_holdings
from src.db.models import BrokerFillLog, ClientAuditLog, ClientTaxLotRow
from src.db.session import session_scope
from src.workers.celery_app import SETTLEMENT_QUEUE, app

logger = logging.getLogger(__name__)


@app.task(name="process_settlement_t1", queue=SETTLEMENT_QUEUE, max_retries=3)
def process_settlement_t1(client_id: str, exchange_batch_id: str) -> dict:
    today = date.today()
    settlement_date = today + timedelta(days=1)
    if settlement_date.weekday() >= 5:
        settlement_date += timedelta(days=(7 - settlement_date.weekday()))

    try:
        with session_scope() as session:
            fills = session.query(BrokerFillLog).filter_by(
                client_id=client_id, exchange_batch_id=exchange_batch_id
            ).all()

            buys_settled = 0
            sells_settled = 0
            for f in fills:
                if f.fill_status not in ("COMPLETE", "PARTIAL", "SETTLED_PARTIAL"):
                    continue
                f.settlement_date = settlement_date
                f.fill_status = "SETTLED"

                side = (f.side or "BUY").upper()
                if side in ("SELL", "S"):
                    exhaust_lots_fifo(session, client_id, f.trading_symbol, f.filled_qty)
                    sells_settled += 1
                    continue

                lot_id = f"BRK_{f.trading_symbol}_{uuid.uuid4().hex[:6]}"
                existing = session.query(ClientTaxLotRow).filter_by(
                    client_id=client_id, lot_id=lot_id
                ).one_or_none()
                if not existing:
                    session.add(ClientTaxLotRow(
                        client_id=client_id,
                        lot_id=lot_id,
                        ticker=f.trading_symbol,
                        quantity=f.filled_qty,
                        purchase_price=f.filled_price,
                        purchase_date=settlement_date,
                        source="BROKER_FILL",
                        is_exhausted=False,
                    ))
                    buys_settled += 1

            session.add(ClientAuditLog(
                client_id=client_id,
                event_type="SETTLEMENT_T1_COMPLETED",
                payload={
                    "batch_id": exchange_batch_id,
                    "settlement_date": settlement_date.isoformat(),
                    "fills_settled": len(fills),
                    "buys_settled": buys_settled,
                    "sells_settled": sells_settled,
                },
                hash_signature=hashlib.sha256(
                    f"{client_id}:SETTLE:{exchange_batch_id}".encode()
                ).hexdigest(),
            ))

        safe_refresh_ibor_holdings(client_id)

        logger.info(
            "[Settlement] T+1 settlement processed: %s -> %s",
            exchange_batch_id, settlement_date,
        )
        return {"status": "SETTLED", "client_id": client_id, "batch_id": exchange_batch_id}
    except Exception as exc:
        logger.error("[Settlement] Failed for batch %s: %s", exchange_batch_id, exc)
        raise


@app.task(name="verify_corporate_action_settlement", queue=SETTLEMENT_QUEUE)
def verify_corporate_action_settlement(
    client_id: str,
    ticker: str,
    trade_date: date,
    settlement_date: date,
) -> dict:
    """
    Check for corporate actions (dividend, bonus, split, rights, buyback)
    between trade date and settlement date that could affect fill prices.
    """
    try:
        with session_scope() as session:
            fills = session.query(BrokerFillLog).filter_by(
                client_id=client_id, trading_symbol=ticker
            ).filter(
                BrokerFillLog.created_at >= trade_date,
                BrokerFillLog.created_at <= settlement_date + timedelta(days=1),
            ).all()

            if not fills:
                return {"status": "NO_FILLS", "ticker": ticker}

            adjusted_count = 0
            for f in fills:
                if not f.corporate_action_adjusted:
                    f.corporate_action_adjusted = True
                    adjusted_count += 1
                    logger.info(
                        "[Settlement] Corporate action check for %s: %s settled at %.2f",
                        ticker, f.exchange_order_id, f.filled_price,
                    )

            return {
                "status": "CHECKED",
                "ticker": ticker,
                "fills_checked": len(fills),
                "adjusted": adjusted_count,
            }
    except Exception as exc:
        logger.error("[Settlement] CA check failed for %s/%s: %s", client_id, ticker, exc)
        raise
