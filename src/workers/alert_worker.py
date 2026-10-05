"""
Background Worker: Alerts & Notifications
==========================================
Handles push notifications, WhatsApp alerts, and rebalance triggers.
Runs in 'alert' queue.
"""

from __future__ import annotations

import logging

from src.workers.celery_app import ALERT_QUEUE, app

logger = logging.getLogger(__name__)


@app.task(name="send_rebalance_alert", queue=ALERT_QUEUE)
def send_rebalance_alert(
    client_id: str,
    drift_pct: float,
    projected_alpha: float | None,
    projected_friction: float,
    rationale: str,
) -> dict:
    if projected_alpha is not None and projected_alpha <= projected_friction:
        logger.info(
            "[Alert] Rebalance suppressed for %s: alpha ₹%.2f <= friction ₹%.2f",
            client_id, projected_alpha, projected_friction,
        )
        return {
            "status": "SUPPRESSED",
            "reason": "Alpha does not exceed transaction friction",
            "client_id": client_id,
        }

    alpha_note = (
        f"Projected rebalance alpha: ₹{projected_alpha:,.0f}. "
        if projected_alpha is not None else ""
    )
    logger.info(
        "[Alert] Rebalance alert dispatched for %s: drift %.1f%%",
        client_id, drift_pct,
    )
    return {
        "status": "NOTIFIED",
        "client_id": client_id,
        "channel": "WHATSAPP_PUSH",
        "drift_pct": drift_pct,
        "message": (
            f"SaptAlpha: Portfolio drift detected ({drift_pct:.1f}%). "
            f"{alpha_note}"
            f"Tap to review and confirm."
        ),
    }


@app.task(name="send_execution_confirmation", queue=ALERT_QUEUE)
def send_execution_confirmation(
    client_id: str,
    broker: str,
    total_value: float,
    fills_count: int,
) -> dict:
    logger.info("[Alert] Execution confirmation sent to %s", client_id)
    return {
        "status": "CONFIRMED",
        "client_id": client_id,
        "channel": "WHATSAPP_PUSH",
        "message": (
            f"SaptAlpha: {fills_count} order(s) executed via {broker}. "
            f"Total turnover: ₹{total_value:,.0f}. "
            f"Settlement: T+1 to your Demat."
        ),
    }


@app.task(name="send_consent_reminder", queue=ALERT_QUEUE)
def send_consent_reminder(client_id: str, consent_type: str) -> dict:
    logger.info("[Alert] Consent reminder sent to %s: %s", client_id, consent_type)
    return {
        "status": "REMINDER_SENT",
        "client_id": client_id,
        "consent_type": consent_type,
    }
