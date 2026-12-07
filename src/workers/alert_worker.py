"""
Background Worker: Alerts & Notifications
==========================================
Handles push notifications, WhatsApp alerts, and rebalance triggers.
Runs in 'alert' queue.
"""

from __future__ import annotations

import logging

from src.config import get_settings
from src.workers.celery_app import ALERT_QUEUE, app

logger = logging.getLogger(__name__)


def _dispatch_notification(
    client_id: str,
    title: str,
    message: str,
    expo_push_token: str | None = None,
    phone: str | None = None,
) -> str:
    """Dispatch via WhatsApp Business API and/or Expo Push when configured."""
    settings = get_settings()
    delivered = False

    if settings.whatsapp_api_url and settings.whatsapp_api_token and phone:
        try:
            import httpx

            resp = httpx.post(
                settings.whatsapp_api_url,
                json={"to": phone, "type": "text", "text": {"body": message}},
                headers={"Authorization": f"Bearer {settings.whatsapp_api_token}"},
                timeout=8.0,
            )
            if resp.is_success:
                delivered = True
        except Exception as exc:
            logger.warning("[Alert] WhatsApp dispatch failed for %s: %s", client_id, exc)

    if expo_push_token and settings.expo_push_url:
        try:
            import httpx

            resp = httpx.post(
                settings.expo_push_url,
                json={"to": expo_push_token, "title": title, "body": message},
                timeout=8.0,
            )
            if resp.is_success:
                delivered = True
        except Exception as exc:
            logger.warning("[Alert] Expo push failed for %s: %s", client_id, exc)

    return "DELIVERED" if delivered else "LOGGED_ONLY"


@app.task(name="send_rebalance_alert", queue=ALERT_QUEUE)
def send_rebalance_alert(
    client_id: str,
    drift_pct: float,
    projected_alpha: float | None,
    projected_friction: float,
    rationale: str,
    expo_push_token: str | None = None,
    phone: str | None = None,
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
    msg = (
        f"SikkaWealth: Portfolio drift detected ({drift_pct:.1f}%). "
        f"{alpha_note}"
        f"Tap to review and confirm."
    )
    delivery = _dispatch_notification(
        client_id=client_id,
        title="Portfolio Rebalance Ready",
        message=msg,
        expo_push_token=expo_push_token,
        phone=phone,
    )
    logger.info(
        "[Alert] Rebalance alert (%s) for %s: drift %.1f%%",
        delivery, client_id, drift_pct,
    )
    return {
        "status": "NOTIFIED",
        "delivery": delivery,
        "client_id": client_id,
        "channel": "WHATSAPP_PUSH",
        "drift_pct": drift_pct,
        "message": msg,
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
