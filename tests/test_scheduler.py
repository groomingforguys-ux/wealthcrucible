"""
Unit tests for WealthCrucible Scheduler and NSE trading calendar.
==================================================================
"""

from datetime import date
import pytest
from src.scheduler.rebalancer import WealthCrucibleScheduler, is_nse_trading_day


def test_nse_trading_day_calendar():
    # Saturday / Sunday are not trading days
    assert is_nse_trading_day(date(2025, 1, 4)) is False   # Saturday
    assert is_nse_trading_day(date(2025, 1, 5)) is False   # Sunday

    # Republic Day is a declared holiday
    assert is_nse_trading_day(date(2025, 1, 26)) is False

    # Standard trading weekday (e.g. Wednesday Jan 8, 2025)
    assert is_nse_trading_day(date(2025, 1, 8)) is True


def test_scheduler_lifecycle():
    scheduler = WealthCrucibleScheduler(dry_run=True)
    called = []

    def mock_rebalance():
        called.append(True)

    scheduler.schedule_rebalance_job(mock_rebalance, hour=8, minute=30)
    scheduler.schedule_daily_bhavcopy_job(hour=18, minute=30)

    # Check registered jobs
    jobs = scheduler.scheduler.get_jobs()
    job_ids = [j.id for j in jobs]
    assert "biweekly_rebalance_job" in job_ids
    assert "daily_bhavcopy_job" in job_ids

    # Lifecycle start and shutdown
    scheduler.start()
    assert scheduler._is_running is True
    scheduler.shutdown()
    assert scheduler._is_running is False
