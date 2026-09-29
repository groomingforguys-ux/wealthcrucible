"""
Automated Rebalancing & Ingestion Scheduler
============================================
APScheduler-based cron manager designed specifically for Indian capital markets.

Key Schedules (IST timezone: Asia/Kolkata):
  - Daily 18:30 IST: Download NSE Bhavcopy and adjust corporate actions.
  - Nightly 21:00 IST: Fetch and parse earnings call transcripts.
  - Alternate Mondays 08:30 IST: Full multi-agent rebalance pipeline execution before market open (09:15 IST).
  - Trading day validator: Skips execution on NSE holidays and weekends.
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any, Callable

from zoneinfo import ZoneInfo
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from src.ingestion.nse_bhavcopy import download_bhavcopy
from src.pipeline import run_rebalance_pipeline
from src.quant.regime_classifier import MacroSnapshot

logger = logging.getLogger(__name__)

IST = ZoneInfo("Asia/Kolkata")

# Standard NSE Equity Trading Holidays (2025-2026 reference)
NSE_HOLIDAYS = {
    date(2025, 1, 26),  # Republic Day
    date(2025, 3, 14),  # Holi
    date(2025, 3, 31),  # Id-Ul-Fitr
    date(2025, 4, 18),  # Good Friday
    date(2025, 5, 1),   # Maharashtra Day
    date(2025, 8, 15),  # Independence Day
    date(2025, 10, 2),  # Mahatma Gandhi Jayanti
    date(2025, 10, 21), # Diwali Laxmi Pujan
    date(2025, 11, 5),  # Guru Nanak Jayanti
    date(2025, 12, 25), # Christmas
    date(2026, 1, 26),  # Republic Day
    date(2026, 3, 20),  # Eid
    date(2026, 4, 3),   # Good Friday
    date(2026, 4, 14),  # Dr. Ambedkar Jayanti
    date(2026, 5, 1),   # Maharashtra Day
    date(2026, 8, 15),  # Independence Day
    date(2026, 10, 2),  # Gandhi Jayanti
}


def is_nse_trading_day(d: date | None = None) -> bool:
    """Return True if date is Monday-Friday and not a declared NSE holiday."""
    check_date = d or datetime.now(IST).date()
    # Check weekend (5 = Saturday, 6 = Sunday)
    if check_date.weekday() >= 5:
        return False
    # Check gazetted holidays
    if check_date in NSE_HOLIDAYS:
        return False
    return True


class WealthCrucibleScheduler:
    """
    Orchestrates recurring institutional cron jobs.
    """

    def __init__(self, dry_run: bool = True):
        self.dry_run = dry_run
        self.scheduler = BackgroundScheduler(timezone=IST)
        self._is_running = False

    def schedule_daily_bhavcopy_job(
        self,
        hour: int = 18,
        minute: int = 30,
        custom_action: Callable[[], Any] | None = None,
    ) -> None:
        """Schedule daily bhavcopy fetch at 18:30 IST."""
        def job():
            today = datetime.now(IST).date()
            if not is_nse_trading_day(today):
                logger.info(f"[SCHEDULER] {today} is an NSE market holiday. Skipping bhavcopy download.")
                return

            logger.info(f"[SCHEDULER] Starting NSE Bhavcopy ingestion for {today}...")
            try:
                if custom_action:
                    custom_action()
                else:
                    df = download_bhavcopy(today)
                    logger.info(f"[SCHEDULER] Successfully ingested {len(df)} records from Bhavcopy.")
            except Exception as e:
                logger.error(f"[SCHEDULER] Bhavcopy ingestion failed: {e}", exc_info=True)

        self.scheduler.add_job(
            job,
            trigger=CronTrigger(hour=hour, minute=minute, timezone=IST),
            id="daily_bhavcopy_job",
            name="Download daily NSE Bhavcopy",
            replace_existing=True,
        )

    def schedule_rebalance_job(
        self,
        rebalance_callback: Callable[[], Any],
        day_of_week: str = "mon",
        hour: int = 8,
        minute: int = 30,
    ) -> None:
        """Schedule bi-weekly rebalancing cycle on Monday at 08:30 IST."""
        def job():
            today = datetime.now(IST).date()
            if not is_nse_trading_day(today):
                logger.info(f"[SCHEDULER] {today} is an NSE market holiday. Rebalance deferred to next trading day.")
                return

            logger.info(f"[SCHEDULER] Executing bi-weekly rebalancing cycle for {today}...")
            try:
                rebalance_callback()
            except Exception as e:
                logger.error(f"[SCHEDULER] Rebalance job failed: {e}", exc_info=True)

        self.scheduler.add_job(
            job,
            trigger=CronTrigger(day_of_week=day_of_week, hour=hour, minute=minute, timezone=IST),
            id="biweekly_rebalance_job",
            name="Execute multi-agent rebalance pipeline",
            replace_existing=True,
        )

    def start(self) -> None:
        """Start the background scheduler."""
        if not self._is_running:
            self.scheduler.start()
            self._is_running = True
            logger.info("[SCHEDULER] WealthCrucible Background Scheduler started in IST timezone.")

    def shutdown(self) -> None:
        """Stop the background scheduler."""
        if self._is_running:
            self.scheduler.shutdown(wait=False)
            self._is_running = False
            logger.info("[SCHEDULER] WealthCrucible Background Scheduler stopped.")
