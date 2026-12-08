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
    from src.db.models import ClientAccount, ClientSubscription
    from src.db.session import session_scope

    logger.info("[Scheduler] Daily drift scan triggered at %s", datetime.now(timezone.utc))
    with session_scope() as session:
        accounts = session.query(ClientAccount).filter(
            ClientAccount.pipeline_phase.in_(
                ["EXECUTED", "ACTIVE", "PORTFOLIO_SYNTHESIZED"]
            )
        ).all()
        active_subs = session.query(ClientSubscription).filter_by(status="ACTIVE").all()
        client_ids = sorted({a.client_id for a in accounts} | {s.client_id for s in active_subs})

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
    """Scan held client tickers for overnight >35% price discontinuities (unadjusted splits/bonuses)."""
    import uuid
    from src.backtest.basket_harness import load_close_series, resolve_ticker
    from src.db.models import IborHolding, ReconciliationEvent
    from src.db.session import session_scope

    with session_scope() as session:
        tickers = sorted({str(r[0]).upper() for r in session.query(IborHolding.ticker).distinct().all() if r[0]})

    anomalies: list[dict] = []
    for sym in tickers:
        series = load_close_series(resolve_ticker(sym))
        if len(series) < 2:
            continue
        days = sorted(series.keys())
        prev_px = float(series[days[-2]][1] or 0.0)
        curr_px = float(series[days[-1]][1] or 0.0)
        if prev_px > 0 and curr_px > 0 and (curr_px / prev_px) < 0.65:
            anomalies.append({"ticker": sym, "prev_close": prev_px, "curr_close": curr_px, "date": days[-1].isoformat()})

    if anomalies:
        with session_scope() as session:
            for item in anomalies:
                session.add(
                    ReconciliationEvent(
                        event_id=f"CA_{uuid.uuid4().hex[:10].upper()}",
                        client_id="SYSTEM",
                        event_type="CORPORATE_ACTION_SPLIT_ALERT",
                        ticker=item["ticker"],
                        details=item,
                        resolved=False,
                    )
                )

    logger.info("[Scheduler] Daily CA scan checked %d tickers, detected %d anomalies.", len(tickers), len(anomalies))
    return {
        "status": "SCAN_COMPLETE",
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "tickers_checked": len(tickers),
        "corporate_actions_detected": len(anomalies),
    }


@app.task(name="check_single_client_drift", queue=SCHEDULER_QUEUE)
def check_single_client_drift(client_id: str) -> dict:
    from src.crucible.custom_portfolio_service import (
        GoalRebalanceRequest,
        goal_based_rebalance,
    )
    from src.crucible.deeplink_factory import generate_deep_link
    from src.crucible.pipeline_engine import check_portfolio_drift_status
    from src.db.models import AdvisoryProposal, ClientTaxLotRow
    from src.db.session import session_scope
    from src.portfolio.rebalance_policies import RebalanceGoal
    from src.workers.alert_worker import send_rebalance_alert

    # Check if client has an active CUSTOM_AI portfolio first
    custom_prop_payload: dict | None = None
    holdings: dict[str, int] = {}
    with session_scope() as session:
        custom_prop = (
            session.query(AdvisoryProposal)
            .filter_by(client_id=client_id, model_tier="CUSTOM_AI")
            .order_by(AdvisoryProposal.created_at.desc())
            .first()
        )
        if custom_prop and isinstance(custom_prop.payload, dict) and custom_prop.payload.get("target_weights"):
            custom_prop_payload = dict(custom_prop.payload)
            lot_rows = (
                session.query(ClientTaxLotRow)
                .filter_by(client_id=client_id)
                .all()
            )
            for row in lot_rows:
                holdings[row.ticker.upper()] = holdings.get(row.ticker.upper(), 0) + int(row.quantity or 0)

    if custom_prop_payload and holdings:
        policy_meta = custom_prop_payload.get("policy") or {}
        goal_val = policy_meta.get("goal", "TAX_AWARE")
        try:
            goal_enum = RebalanceGoal(goal_val)
        except ValueError:
            goal_enum = RebalanceGoal.TAX_AWARE

        reb = goal_based_rebalance(
            GoalRebalanceRequest(
                client_id=client_id,
                goal=goal_enum,
                target_weights=custom_prop_payload["target_weights"],
                holdings=holdings,
                client_consent=True,
            )
        )
        proposal_data = reb.get("proposal") or {}
        drift_pct = float(proposal_data.get("drift_pct", 0.0))
        threshold = float(policy_meta.get("drift_corridor_pct", 4.0))
        if reb.get("status") == "PROPOSED" and drift_pct >= threshold:
            proposal_id = proposal_data.get("proposal_id")
            deep_link = None
            if proposal_id:
                try:
                    deep_link = generate_deep_link(
                        client_id=client_id,
                        proposal_id=proposal_id,
                        gateway="SMALLCASE",
                        approved_by="AUTO_DRIFT_SCAN",
                    )
                except Exception as exc:
                    logger.warning("[Scheduler] DeepLink generation skipped for %s: %s", client_id, exc)

            send_rebalance_alert.delay(
                client_id=client_id,
                drift_pct=drift_pct,
                projected_alpha=float(proposal_data.get("net_tax_impact_inr") or 0.0) + 1500.0,
                projected_friction=float(proposal_data.get("estimated_total_costs_inr") or 0.0),
                rationale=f"Custom {policy_meta.get('optimizer', 'HRP')} drift {drift_pct:.1f}% >= {threshold:.1f}%",
            )
            return {
                "status": "REBALANCE_ALERTED",
                "client_id": client_id,
                "mode": "CUSTOM_AI",
                "drift_pct": drift_pct,
                "deep_link": deep_link,
            }
        return {"status": "NO_ACTION", "client_id": client_id, "mode": "CUSTOM_AI", "drift_pct": drift_pct}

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


@app.task(name="daily_bhavcopy_refresh", queue=SCHEDULER_QUEUE)
def daily_bhavcopy_refresh() -> dict:
    """Download today's NSE Bhavcopy (18:30 IST) into shared raw_data_dir/bhavcopy."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from src.ingestion.nse_bhavcopy import download_bhavcopy
    from src.scheduler.rebalancer import is_nse_trading_day

    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    if not is_nse_trading_day(today):
        logger.info("[Scheduler] %s is an NSE holiday/weekend; skipping Bhavcopy refresh.", today)
        return {"status": "SKIPPED_HOLIDAY", "date": today.isoformat()}

    df = download_bhavcopy(today)
    logger.info("[Scheduler] Refreshed NSE Bhavcopy for %s (%d rows).", today, len(df))
    return {"status": "REFRESHED", "date": today.isoformat(), "rows": len(df)}
