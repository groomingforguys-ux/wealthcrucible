"""Proactive Event & Notification Engine (Drift, 365d LTCG Unlock, REIT Payouts, Q4 Tax Harvest, Pending Payment)."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from src.three_baskets.db_models import ClientPortfolioORM, ExecutionOrderORM, RebalanceProposalORM
from src.three_baskets.personalization.db_models import (
    ClientProfileORM,
    ScheduledTransitionLegORM,
    TransitionPlanORM,
)
from src.three_baskets.retention.db_models import ClientNotificationORM

REIT_INVIT_ISINS = {
    "INE041025011": "EMBASSY",
    "INE0CCU25019": "MINDSPACE",
    "INE219X23014": "INDIGRID",
}


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _already_notified_today(db: Session, client_id: str, event_type: str, today: date) -> bool:
    return (
        db.query(ClientNotificationORM)
        .filter(
            ClientNotificationORM.client_id == client_id,
            ClientNotificationORM.event_type == event_type,
            ClientNotificationORM.notification_date == today,
        )
        .first()
        is not None
    )


def _emit_notification(
    db: Session,
    client_id: str,
    event_type: str,
    title: str,
    body: str,
    payload: dict[str, Any],
    channel: str = "IN_APP",
    today: date | None = None,
) -> ClientNotificationORM | None:
    d = today or date.today()
    if _already_notified_today(db, client_id, event_type, d):
        return None
    now = _utcnow()
    dry_run = os.getenv("SIKKA_EXECUTION_MODE", "DRY_RUN").upper() == "DRY_RUN"
    row = ClientNotificationORM(
        id=f"ntf-{uuid.uuid4().hex[:14]}",
        client_id=client_id,
        channel=channel,
        event_type=event_type,
        notification_date=d,
        title=title,
        body=body,
        payload_json=payload,
        status="SENT" if dry_run or channel == "IN_APP" else "PENDING",
        created_at=now,
        sent_at=now if dry_run or channel == "IN_APP" else None,
    )
    db.add(row)
    return row


def evaluate_client_proactive_alerts(
    db: Session,
    client_id: str,
    today: date | None = None,
    drift_bps: int | None = None,
    reit_payout_inr: float = 0.0,
) -> list[ClientNotificationORM]:
    """Evaluate all 5 proactive retention triggers for a client and persist notifications."""
    d = today or date.today()
    created: list[ClientNotificationORM] = []

    # 1. ±5% (500 bps) Drift Breach
    if drift_bps is not None and abs(drift_bps) >= 500:
        n = _emit_notification(
            db,
            client_id=client_id,
            event_type="DRIFT_BREACH",
            title="Portfolio drift exceeded ±5%",
            body=f"Your portfolio drifted by {drift_bps / 100:.2f}%. Review your rebalance proposal.",
            payload={"drift_bps": drift_bps},
            today=d,
        )
        if n:
            created.append(n)

    # 2. Staged Tax Lot hitting 365-day Exit-Load / LTCG Unlock
    plans = db.query(TransitionPlanORM).filter_by(client_id=client_id).all()
    plan_ids = [p.id for p in plans]
    if plan_ids:
        unlock_cutoff = d + timedelta(days=3)
        unlock_legs = (
            db.query(ScheduledTransitionLegORM)
            .filter(
                ScheduledTransitionLegORM.plan_id.in_(plan_ids),
                ScheduledTransitionLegORM.status == "PENDING",
                ScheduledTransitionLegORM.scheduled_date <= unlock_cutoff,
            )
            .all()
        )
        if unlock_legs:
            n = _emit_notification(
                db,
                client_id=client_id,
                event_type="LTCG_UNLOCK_365D",
                title=f"{len(unlock_legs)} tax lot(s) unlocked zero-exit-load LTCG",
                body="Staged transition legs have crossed their 365-day window and are ready to execute tax-efficiently.",
                payload={"leg_ids": [l.id for l in unlock_legs], "isins": [l.isin for l in unlock_legs]},
                today=d,
            )
            if n:
                created.append(n)

    # 3. Quarterly REIT / InvIT Cash Distribution Reinvestment
    if reit_payout_inr > 0:
        n = _emit_notification(
            db,
            client_id=client_id,
            event_type="REIT_PAYOUT",
            title=f"REIT/InvIT payout ₹{reit_payout_inr:,.0f} ready to reinvest",
            body="Route your quarterly EMBASSY/MINDSPACE/INDIGRID cash payout into your most underweight sleeve.",
            payload={"reit_payout_inr": reit_payout_inr},
            today=d,
        )
        if n:
            created.append(n)

    # 4. Q4 (Feb–Mar) Sec 112A ₹1,25,000 Tax-Gain Harvest Window
    if d.month in (2, 3):
        n = _emit_notification(
            db,
            client_id=client_id,
            event_type="Q4_TAX_HARVEST",
            title="Q4 Sec 112A ₹1.25L Tax-Gain Harvest Window Open",
            body="Step up cost basis tax-free before March 31 using your remaining ₹1,25,000 annual LTCG exemption.",
            payload={"fy_end": f"{d.year}-03-31"},
            today=d,
        )
        if n:
            created.append(n)

    # 5. Pending Payment / Failed Execution Legs
    portfolios = db.query(ClientPortfolioORM).filter_by(client_id=client_id).all()
    if portfolios:
        p_ids = [p.id for p in portfolios]
        proposals = db.query(RebalanceProposalORM).filter(RebalanceProposalORM.portfolio_id.in_(p_ids)).all()
        prop_ids = [pr.id for pr in proposals]
        if prop_ids:
            pending_orders = (
                db.query(ExecutionOrderORM)
                .filter(
                    ExecutionOrderORM.proposal_id.in_(prop_ids),
                    ExecutionOrderORM.status.in_(["PAYMENT_PENDING", "FAILED"]),
                )
                .all()
            )
            if pending_orders:
                n = _emit_notification(
                    db,
                    client_id=client_id,
                    event_type="PAYMENT_PENDING",
                    title=f"{len(pending_orders)} order leg(s) need payment or retry",
                    body="Complete your pending UPI/payment link or retry failed legs in Orders.",
                    payload={"order_ids": [o.id for o in pending_orders]},
                    today=d,
                )
                if n:
                    created.append(n)

    db.commit()
    return created


def _compute_latest_drift_bps(db: Session, client_id: str) -> int | None:
    """Compute max absolute weight drift (in bps) from the client's latest rebalance proposal."""
    portfolios = db.query(ClientPortfolioORM).filter_by(client_id=client_id).all()
    if not portfolios:
        return None
    p_ids = [p.id for p in portfolios]
    latest_prop = (
        db.query(RebalanceProposalORM)
        .filter(RebalanceProposalORM.portfolio_id.in_(p_ids))
        .order_by(RebalanceProposalORM.created_at.desc())
        .first()
    )
    if not latest_prop or not latest_prop.current_weights or not latest_prop.target_weights:
        return None
    keys = set(latest_prop.current_weights.keys()) | set(latest_prop.target_weights.keys())
    if not keys:
        return None
    return max(
        abs(int(latest_prop.current_weights.get(k, 0)) - int(latest_prop.target_weights.get(k, 0)))
        for k in keys
    )


def dispatch_pending_notifications(
    db: Session,
    limit: int = 100,
    ses_client: Any | None = None,
) -> dict[str, int]:
    """Dispatch PENDING notifications via Expo Push API or AWS SES."""
    import logging
    import httpx

    logger = logging.getLogger(__name__)
    rows = (
        db.query(ClientNotificationORM)
        .filter(ClientNotificationORM.status == "PENDING")
        .order_by(ClientNotificationORM.created_at.asc())
        .limit(limit)
        .all()
    )
    sent = 0
    failed = 0
    skipped = 0
    now = _utcnow()
    ses_sender = (
        os.getenv("SIKKA_SES_SENDER_EMAIL")
        or os.getenv("SES_SENDER_EMAIL")
        or ""
    ).strip()

    for n in rows:
        payload = n.payload_json or {}
        if n.channel == "IN_APP":
            n.status = "SENT"
            n.sent_at = now
            sent += 1
            continue

        if n.channel == "EXPO_PUSH":
            token = str(payload.get("expo_push_token") or "").strip()
            if not token:
                skipped += 1
                continue
            try:
                resp = httpx.post(
                    "https://exp.host/--/api/v2/push/send",
                    json={
                        "to": token,
                        "title": n.title,
                        "body": n.body,
                        "data": {"event_type": n.event_type, "notification_id": n.id},
                    },
                    timeout=5.0,
                )
                if resp.status_code < 400:
                    n.status = "SENT"
                    n.sent_at = now
                    sent += 1
                else:
                    n.status = "FAILED"
                    failed += 1
            except Exception as exc:
                logger.warning("Expo push dispatch failed for %s: %s", n.id, exc)
                n.status = "FAILED"
                failed += 1
            continue

        if n.channel == "EMAIL_SES":
            recipient = str(payload.get("recipient_email") or "").strip()
            if not ses_sender or not recipient or "@" not in recipient:
                skipped += 1
                continue
            try:
                if ses_client is None:
                    import boto3

                    ses_client = boto3.client("ses", region_name=os.getenv("AWS_REGION", "ap-south-1"))
                ses_client.send_email(
                    Source=ses_sender,
                    Destination={"ToAddresses": [recipient]},
                    Message={
                        "Subject": {"Data": n.title, "Charset": "UTF-8"},
                        "Body": {"Text": {"Data": n.body, "Charset": "UTF-8"}},
                    },
                )
                n.status = "SENT"
                n.sent_at = now
                sent += 1
            except Exception as exc:
                logger.warning("AWS SES alert dispatch failed for %s: %s", n.id, exc)
                n.status = "FAILED"
                failed += 1
            continue

        skipped += 1

    db.commit()
    return {"sent": sent, "failed": failed, "skipped": skipped}


def evaluate_all_clients_alerts(db: Session, today: date | None = None) -> int:
    clients = db.query(ClientProfileORM).all()
    total = 0
    for c in clients:
        drift_bps = _compute_latest_drift_bps(db, c.id)
        total += len(evaluate_client_proactive_alerts(db, c.id, today=today, drift_bps=drift_bps))
    return total
