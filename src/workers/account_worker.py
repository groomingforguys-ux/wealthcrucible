"""
Background Worker: Account Management
=====================================
Creates/updates ClientAccount records and triggers welcome flows
after authentication. Runs in 'account' queue.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from src.db.models import ClientAccount
from src.db.session import session_scope
from src.workers.celery_app import ACCOUNT_QUEUE, app

logger = logging.getLogger(__name__)


@app.task(name="create_client_account", queue=ACCOUNT_QUEUE, max_retries=3)
def create_client_account(client_id: str, phone: str, capital_band: str = "AFFLUENT") -> dict:
    try:
        with session_scope() as session:
            existing = session.query(ClientAccount).filter_by(client_id=client_id).one_or_none()
            if existing:
                logger.info("ClientAccount %s already exists, skipping creation", client_id)
                return {"status": "EXISTS", "client_id": client_id}

            account = ClientAccount(
                client_id=client_id,
                broker="ZERODHA",
                capital_band=capital_band,
                pipeline_phase="AUTHENTICATED",
                ltcg_exemption_used=0.0,
                ltcg_exemption_fy=_current_fy(),
            )
            session.add(account)
            session.flush()
            logger.info("ClientAccount created for %s", client_id)
            return {"status": "CREATED", "client_id": client_id}
    except Exception as exc:
        logger.error("Failed to create ClientAccount for %s: %s", client_id, exc)
        raise


@app.task(name="update_pipeline_phase", queue=ACCOUNT_QUEUE)
def update_pipeline_phase(client_id: str, new_phase: str) -> dict:
    try:
        with session_scope() as session:
            account = session.query(ClientAccount).filter_by(client_id=client_id).one_or_none()
            if account:
                account.pipeline_phase = new_phase
                account.updated_at = datetime.now(timezone.utc)
                logger.info("Pipeline phase updated: %s -> %s", client_id, new_phase)
                return {"status": "UPDATED", "client_id": client_id, "phase": new_phase}
        return {"status": "NOT_FOUND", "client_id": client_id}
    except Exception as exc:
        logger.error("Failed to update phase for %s: %s", client_id, exc)
        raise


def _current_fy() -> str:
    now = datetime.now(timezone.utc)
    if now.month >= 4:
        return f"FY{now.year}-{str(now.year + 1)[-2:]}"
    return f"FY{now.year - 1}-{str(now.year)[-2:]}"
