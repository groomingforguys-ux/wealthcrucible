"""Daily Automated Market Data Sync Scheduler (AMFI MFs + NSE Stocks/ETFs/REITs/InvITs).

Schedules (Asia/Kolkata / IST):
  - Mon–Fri 18:30 IST: NSE CM Bhavcopy + Yahoo/NSE fallback for all DEMAT_EXCHANGE instruments.
  - Mon–Fri 23:15 IST: Official AMFI NAVAll.txt + mfapi.in fallback for all RTA_MF schemes.

Every scheduled and manual run is persisted to `market_sync_runs` so the Ops Terminal
has a complete live audit log of every sync attempt, source breakdown, and failure.
"""

from __future__ import annotations

import logging
import os
import time
import uuid
from datetime import UTC, date, datetime
from typing import Any, Literal
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from src.three_baskets.db_models import (
    BasketORM,
    InstrumentORM,
    MarketPriceDailyORM,
    MarketSyncRunORM,
    ThreeBasketsBase,
)
from src.three_baskets.ingestion.amfi_nav import ingest_amfi_daily_navs
from src.three_baskets.ingestion.exchange_tri import ingest_nse_daily_prices

logger = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")

SyncScope = Literal["ALL", "NSE", "AMFI"]
SyncTriggerType = Literal["SCHEDULED_NSE", "SCHEDULED_AMFI", "MANUAL_OPS"]


def _is_trading_day(d: date | None = None) -> bool:
    try:
        from src.scheduler.rebalancer import is_nse_trading_day

        return is_nse_trading_day(d)
    except Exception:
        check = d or datetime.now(IST).date()
        return check.weekday() < 5


def _ensure_tables_and_seed(db: Session) -> None:
    ThreeBasketsBase.metadata.create_all(bind=db.get_bind())
    if (
        db.query(BasketORM).count() == 0
        or db.query(BasketORM).filter_by(slug="mf-aggressive-direct").first() is None
    ):
        from src.three_baskets.seed import seed_three_baskets_catalog

        seed_three_baskets_catalog(db, seed_prices=True)


def run_market_data_sync(
    db: Session,
    *,
    scope: SyncScope = "ALL",
    trigger_type: SyncTriggerType = "MANUAL_OPS",
    triggered_by: str = "system",
    respect_holiday_calendar: bool = False,
) -> dict[str, Any]:
    """Execute AMFI MF NAV and/or NSE Equity/ETF/REIT/InvIT sync and persist an Ops audit row."""
    _ensure_tables_and_seed(db)
    started_at = datetime.now(UTC)
    t0 = time.monotonic()
    today_ist = datetime.now(IST).date()

    if respect_holiday_calendar and not _is_trading_day(today_ist):
        run = MarketSyncRunORM(
            id=f"sync-{uuid.uuid4().hex[:12]}",
            trigger_type=trigger_type,
            scope=scope,
            status="SKIPPED_HOLIDAY",
            triggered_by=triggered_by,
            as_of_date=today_ist,
            instruments_total=0,
            instruments_updated=0,
            bars_written=0,
            duration_ms=int((time.monotonic() - t0) * 1000),
            source_breakdown_json={},
            errors_json=[],
            started_at=started_at,
            finished_at=datetime.now(UTC),
        )
        db.add(run)
        db.commit()
        return _serialize_sync_run(run)

    instruments_total = 0
    instruments_updated = 0
    bars_written = 0
    source_breakdown: dict[str, int] = {}
    errors: list[str] = []
    as_of_date = today_ist

    if scope in ("ALL", "AMFI"):
        mf_total = db.query(InstrumentORM).filter(InstrumentORM.execution_rail == "RTA_MF").count()
        instruments_total += mf_total
        try:
            amfi_written = ingest_amfi_daily_navs(db)
            bars_written += amfi_written
            instruments_updated += amfi_written
            if amfi_written > 0:
                source_breakdown["AMFI_NAV"] = amfi_written
            elif mf_total > 0:
                errors.append("AMFI sync returned 0 matching NAVs (NAVAll.txt / mfapi.in)")
        except Exception as exc:
            errors.append(f"AMFI sync error: {exc}")

    if scope in ("ALL", "NSE"):
        try:
            nse_res = ingest_nse_daily_prices(db, target_date=today_ist)
            instruments_total += int(nse_res["instruments_total"])
            instruments_updated += int(nse_res["instruments_updated"])
            bars_written += int(nse_res["bars_written"])
            for src_k, src_v in (nse_res.get("source_counts") or {}).items():
                source_breakdown[src_k] = source_breakdown.get(src_k, 0) + int(src_v)
            errors.extend(nse_res.get("errors") or [])
        except Exception as exc:
            errors.append(f"NSE sync error: {exc}")

    if bars_written == 0 and instruments_total > 0:
        status = "FAILED"
    elif errors or instruments_updated < instruments_total:
        status = "PARTIAL"
    else:
        status = "SUCCESS"

    duration_ms = int((time.monotonic() - t0) * 1000)
    finished_at = datetime.now(UTC)
    run = MarketSyncRunORM(
        id=f"sync-{uuid.uuid4().hex[:12]}",
        trigger_type=trigger_type,
        scope=scope,
        status=status,
        triggered_by=triggered_by,
        as_of_date=as_of_date,
        instruments_total=instruments_total,
        instruments_updated=instruments_updated,
        bars_written=bars_written,
        duration_ms=duration_ms,
        source_breakdown_json=source_breakdown,
        errors_json=errors[:25],
        started_at=started_at,
        finished_at=finished_at,
    )
    db.add(run)
    db.commit()
    logger.info(
        "[MarketSync] %s (%s) -> %s | %d/%d updated (%d bars) in %dms",
        trigger_type,
        scope,
        status,
        instruments_updated,
        instruments_total,
        bars_written,
        duration_ms,
    )
    return _serialize_sync_run(run)


def _serialize_sync_run(run: MarketSyncRunORM) -> dict[str, Any]:
    return {
        "id": run.id,
        "trigger_type": run.trigger_type,
        "scope": run.scope,
        "status": run.status,
        "triggered_by": run.triggered_by,
        "as_of_date": run.as_of_date.isoformat() if run.as_of_date else None,
        "instruments_total": run.instruments_total,
        "instruments_updated": run.instruments_updated,
        "bars_written": run.bars_written,
        "duration_ms": run.duration_ms,
        "source_breakdown": run.source_breakdown_json or {},
        "errors": run.errors_json or [],
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
    }


def get_market_freshness_snapshot(db: Session) -> dict[str, Any]:
    """Build per-rail and per-instrument price freshness metrics for the Ops Terminal."""
    _ensure_tables_and_seed(db)
    today_ist = datetime.now(IST).date()
    instruments = db.query(InstrumentORM).order_by(InstrumentORM.execution_rail, InstrumentORM.symbol).all()

    rail_summary: dict[str, dict[str, Any]] = {
        "DEMAT_EXCHANGE": {"total": 0, "live_synced": 0, "stale": 0, "latest_date": None},
        "RTA_MF": {"total": 0, "live_synced": 0, "stale": 0, "latest_date": None},
    }
    rows: list[dict[str, Any]] = []

    for inst in instruments:
        latest = (
            db.query(MarketPriceDailyORM)
            .filter(MarketPriceDailyORM.instrument_id == inst.id)
            .order_by(MarketPriceDailyORM.trade_date.desc())
            .first()
        )
        rail = inst.execution_rail
        bucket = rail_summary.setdefault(
            rail, {"total": 0, "live_synced": 0, "stale": 0, "latest_date": None}
        )
        bucket["total"] += 1
        trade_dt = latest.trade_date if latest else None
        source = latest.source if latest else "NONE"
        age_days = (today_ist - trade_dt).days if trade_dt else 999
        is_stale = age_days > 4 or source == "SEED"
        if not is_stale:
            bucket["live_synced"] += 1
        else:
            bucket["stale"] += 1
        if trade_dt and (bucket["latest_date"] is None or trade_dt.isoformat() > bucket["latest_date"]):
            bucket["latest_date"] = trade_dt.isoformat()

        rows.append(
            {
                "instrument_id": inst.id,
                "symbol": inst.symbol,
                "name": inst.name,
                "isin": inst.isin,
                "asset_class": inst.asset_class,
                "execution_rail": rail,
                "latest_price": round(float(latest.raw_close), 2) if latest else None,
                "latest_date": trade_dt.isoformat() if trade_dt else None,
                "source": source,
                "stale": is_stale,
            }
        )

    return {
        "as_of_ist": datetime.now(IST).isoformat(),
        "rails": rail_summary,
        "instruments": rows,
    }


def list_recent_sync_runs(db: Session, *, limit: int = 25) -> list[dict[str, Any]]:
    _ensure_tables_and_seed(db)
    runs = (
        db.query(MarketSyncRunORM)
        .order_by(MarketSyncRunORM.started_at.desc())
        .limit(limit)
        .all()
    )
    return [_serialize_sync_run(r) for r in runs]


class _MarketDataSchedulerHolder:
    scheduler: Any = None
    running: bool = False
    started_at: str | None = None
    last_error: str | None = None


_HOLDER = _MarketDataSchedulerHolder()


def _run_scheduled_job(scope: SyncScope, trigger_type: SyncTriggerType) -> None:
    from src.db.session import SessionLocal

    db = SessionLocal()
    try:
        run_market_data_sync(
            db,
            scope=scope,
            trigger_type=trigger_type,
            triggered_by="apscheduler_ist",
            respect_holiday_calendar=True,
        )
    except Exception as exc:
        logger.error("[MarketSyncScheduler] %s failed: %s", trigger_type, exc, exc_info=True)
    finally:
        db.close()


def start_market_data_scheduler() -> bool:
    """Start the IST background market data scheduler inside FastAPI lifespan."""
    if os.getenv("SIKKA_ENABLE_MARKET_SCHEDULER", "true").strip().lower() in ("0", "false", "no"):
        logger.info("[MarketSyncScheduler] Disabled via SIKKA_ENABLE_MARKET_SCHEDULER=false.")
        return False
    if _HOLDER.running and _HOLDER.scheduler is not None:
        return True

    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.cron import CronTrigger

        sched = BackgroundScheduler(timezone=IST)
        sched.add_job(
            _run_scheduled_job,
            trigger=CronTrigger(day_of_week="mon-fri", hour=18, minute=30, timezone=IST),
            kwargs={"scope": "NSE", "trigger_type": "SCHEDULED_NSE"},
            id="daily_nse_equity_sync",
            name="Daily NSE Stocks/ETFs/REITs/InvITs Sync (18:30 IST)",
            replace_existing=True,
            misfire_grace_time=3600,
        )
        sched.add_job(
            _run_scheduled_job,
            trigger=CronTrigger(day_of_week="mon-fri", hour=23, minute=15, timezone=IST),
            kwargs={"scope": "AMFI", "trigger_type": "SCHEDULED_AMFI"},
            id="daily_amfi_mf_sync",
            name="Daily AMFI Direct/Regular MF NAV Sync (23:15 IST)",
            replace_existing=True,
            misfire_grace_time=3600,
        )
        sched.start()
        _HOLDER.scheduler = sched
        _HOLDER.running = True
        _HOLDER.started_at = datetime.now(IST).isoformat()
        _HOLDER.last_error = None
        logger.info("[MarketSyncScheduler] Started (NSE 18:30 IST, AMFI 23:15 IST).")
        return True
    except Exception as exc:
        _HOLDER.running = False
        _HOLDER.last_error = str(exc)
        logger.warning("[MarketSyncScheduler] Failed to start: %s", exc)
        return False


def stop_market_data_scheduler() -> None:
    if _HOLDER.scheduler is not None and _HOLDER.running:
        try:
            _HOLDER.scheduler.shutdown(wait=False)
        except Exception:
            pass
    _HOLDER.running = False


def get_market_scheduler_status() -> dict[str, Any]:
    jobs: list[dict[str, Any]] = []
    if _HOLDER.scheduler is not None and _HOLDER.running:
        for job in _HOLDER.scheduler.get_jobs():
            nxt = job.next_run_time
            jobs.append(
                {
                    "id": job.id,
                    "name": job.name,
                    "schedule_ist": "Mon–Fri 18:30 IST" if "nse" in job.id else "Mon–Fri 23:15 IST",
                    "next_run_at": nxt.isoformat() if nxt else None,
                }
            )
    else:
        jobs = [
            {
                "id": "daily_nse_equity_sync",
                "name": "Daily NSE Stocks/ETFs/REITs/InvITs Sync (18:30 IST)",
                "schedule_ist": "Mon–Fri 18:30 IST",
                "next_run_at": None,
            },
            {
                "id": "daily_amfi_mf_sync",
                "name": "Daily AMFI Direct/Regular MF NAV Sync (23:15 IST)",
                "schedule_ist": "Mon–Fri 23:15 IST",
                "next_run_at": None,
            },
        ]

    return {
        "running": _HOLDER.running,
        "timezone": "Asia/Kolkata",
        "started_at": _HOLDER.started_at,
        "last_error": _HOLDER.last_error,
        "jobs": jobs,
    }
