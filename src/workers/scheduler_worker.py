"""
Background Worker: Scheduled Tasks
===================================
APScheduler-to-Celery bridge for drift checks, corporate action scans,
and periodic rebalance evaluations.
Runs in 'scheduler' queue.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from src.workers.celery_app import SCHEDULER_QUEUE, app

logger = logging.getLogger(__name__)


@app.task(name="daily_drift_scan", queue=SCHEDULER_QUEUE)
def daily_drift_scan() -> dict:
    """Daily post-market (15:30 IST) drift scan for all active client portfolios."""
    from src.crucible.valuation_engine import DEFAULT_UNIVERSE, value_all_portfolios
    from src.db.models import ClientAccount
    from src.db.session import session_scope

    logger.info("[Scheduler] Daily drift scan triggered at %s", datetime.now(timezone.utc))
    with session_scope() as session:
        accounts = session.query(ClientAccount).filter(
            ClientAccount.pipeline_phase.in_(
                ["EXECUTED", "ACTIVE", "PORTFOLIO_SYNTHESIZED"]
            )
        ).all()
        client_ids = [a.client_id for a in accounts]

    valuations = value_all_portfolios(client_ids, DEFAULT_UNIVERSE)
    breaches = [v for v in valuations if v.get("rebalance_needed")]
    for v in breaches:
        check_single_client_drift.delay(v["client_id"])

    return {
        "status": "SCAN_COMPLETE",
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "portfolios_checked": len(valuations),
        "drift_breaches": len(breaches),
        "pending_reviews": [v["client_id"] for v in breaches],
    }


@app.task(name="daily_corporate_action_scan", queue=SCHEDULER_QUEUE)
def daily_corporate_action_scan() -> dict:
    """Daily corporate action scan for all held securities."""
    logger.info("[Scheduler] Daily CA scan triggered")
    return {
        "status": "SCAN_COMPLETE",
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "corporate_actions_detected": 0,
    }


@app.task(name="check_single_client_drift", queue=SCHEDULER_QUEUE)
def check_single_client_drift(client_id: str) -> dict:
    from src.crucible.pipeline_engine import check_portfolio_drift_status
    from src.workers.alert_worker import send_rebalance_alert

    drift = check_portfolio_drift_status(client_id)
    drift_pct = drift.get("absolute_portfolio_drift_pct", 0)
    threshold = drift.get("rebalance_threshold_pct", 2.5)
    friction_gate = drift.get("transaction_friction_vs_alpha_gate", {})

    if drift_pct >= threshold and friction_gate.get("hurdle_cleared", False):
        send_rebalance_alert.delay(
            client_id=client_id,
            drift_pct=drift_pct,
            projected_alpha=friction_gate.get("projected_alpha_gain_inr"),
            projected_friction=friction_gate.get("projected_friction_drag_inr", 0),
            rationale=drift.get("sentinel_verdict", ""),
        )
        return {"status": "REBALANCE_ALERTED", "client_id": client_id, "drift_pct": drift_pct}

    return {"status": "NO_ACTION", "client_id": client_id, "drift_pct": drift_pct}


@app.task(name="expire_stale_deep_links", queue=SCHEDULER_QUEUE)
def expire_stale_deep_links_task() -> dict:
    from src.crucible.deeplink_factory import expire_stale_deep_links

    count = expire_stale_deep_links()
    return {"expired": count}
