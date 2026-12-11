#!/usr/bin/env python
"""
Basket Performance Report Generator
====================================
Runs backtests for Aggressive, Balanced, and Conservative baskets
using the deterministic backtest engine with pre-inception redistribution,
and exports clean JSON files with equity curve, drawdown series, rebalance log,
and summary metrics. Prints 1Y, 3Y, 5Y CAGR, Max DD, and rebalance count.

Atomicity
---------
Every report is serialised to a sibling ``.tmp`` file and then atomically
renamed over the final path (``os.replace`` is atomic on POSIX and Windows).
A concurrent reader — e.g. the live FastAPI endpoint
``GET /api/v1/baskets/{basket_id}/performance`` — therefore always observes
either the previous complete report or the new complete report, never a
half-written document.

Window
------
The backtest window defaults to a rolling 5-year window ending today (IST)
and can be pinned explicitly with the ``BASKET_REPORT_START_DATE`` and
``BASKET_REPORT_END_DATE`` environment variables (used by
``scripts/daily_refresh.py``).
"""

from __future__ import annotations

import json
import logging
import os
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

# Add project root to path for backtest_engine import
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backtest_engine import (
    run_backtest,
    print_summary,
    BacktestResult,
    BASKETS,
    PreInceptionMode,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("BasketReportGenerator")

# Output directory
OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "basket_performance"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 5-year window, rolling forward with the calendar.
# Override with BASKET_REPORT_START_DATE / BASKET_REPORT_END_DATE (ISO dates).
IST = ZoneInfo("Asia/Kolkata")


def _minus_years(d: date, years: int) -> date:
    """Subtract whole years, clamping 29 Feb to 28 Feb."""
    try:
        return d.replace(year=d.year - years)
    except ValueError:
        return d.replace(year=d.year - years, day=28)


def resolve_window() -> tuple[str, str]:
    """
    Resolve the backtest window as ``(START_DATE, END_DATE)`` ISO strings.

    Defaults to a rolling 5-year window ending today in IST. The daily
    refresh job pins an explicit market date via the environment so that
    every artefact in a given run describes the same market date.
    """
    raw_end = os.getenv("BASKET_REPORT_END_DATE", "").strip()
    end = date.fromisoformat(raw_end) if raw_end else datetime.now(IST).date()

    raw_start = os.getenv("BASKET_REPORT_START_DATE", "").strip()
    start = date.fromisoformat(raw_start) if raw_start else _minus_years(end, 5)

    return start.isoformat(), end.isoformat()


START_DATE, END_DATE = resolve_window()

# Pre-inception mode for full-history backtests
PRE_INCEPTION_MODE: PreInceptionMode = "redistribute"


def extract_equity_curve(result: BacktestResult) -> list[dict[str, Any]]:
    """Extract equity curve from BacktestResult."""
    return result.equity_curve


def extract_drawdown_series(result: BacktestResult) -> list[dict[str, Any]]:
    """Extract drawdown series from BacktestResult."""
    navs = [e["value"] for e in result.equity_curve]
    dates = [e["date"] for e in result.equity_curve]
    
    if not navs:
        return []
    
    peaks = []
    max_so_far = navs[0]
    for nav in navs:
        if nav > max_so_far:
            max_so_far = nav
        peaks.append(max_so_far)
    
    drawdowns = [(nav - peak) / peak * 100 for nav, peak in zip(navs, peaks)]
    
    return [
        {"date": date, "drawdown_pct": round(dd, 2)}
        for date, dd in zip(dates, drawdowns)
    ]


def extract_rebalance_log(result: BacktestResult) -> list[dict[str, Any]]:
    """Extract rebalance events from BacktestResult."""
    return [
        {
            "date": event.date,
            "trigger": event.trigger,
            "pre_weights_pct": event.pre_weights_pct,
            "post_weights_pct": event.post_weights_pct,
            "turnover_pct": event.turnover_pct,
            "traded_value_inr": event.traded_value_inr,
            "transaction_cost_inr": event.transaction_cost_inr,
            "exit_load_inr": event.exit_load_inr,
            "total_cost_inr": event.total_cost_inr,
            "max_sleeve_drift_pp": event.max_sleeve_drift_pp,
        }
        for event in result.rebalance_log
    ]


def compute_window_metrics(result: BacktestResult, window_label: str, trading_days: int) -> dict[str, Any] | None:
    """Compute metrics for a specific window (1Y, 3Y, 5Y)."""
    dates = [e["date"] for e in result.equity_curve]
    navs = [e["value"] for e in result.equity_curve]
    
    if len(dates) < trading_days:
        return None
    
    # Slice the last N trading days
    d = dates[-trading_days:]
    v = navs[-trading_days:]
    
    # Calculate return
    if window_label in ("1Y", "3Y", "5Y"):
        # CAGR for multi-year windows
        years = trading_days / 252.0
        cagr = (v[-1] / v[0]) ** (1.0 / years) - 1.0
        return_pct = cagr * 100.0
    else:
        # Period return for shorter windows
        return_pct = (v[-1] / v[0] - 1.0) * 100.0
    
    # Max drawdown in window
    peaks = []
    max_so_far = v[0]
    for nav in v:
        if nav > max_so_far:
            max_so_far = nav
        peaks.append(max_so_far)
    drawdowns = [(nav - peak) / peak * 100 for nav, peak in zip(v, peaks)]
    max_dd = min(drawdowns) if drawdowns else 0.0
    
    return {
        "window": window_label,
        "start_date": d[0],
        "end_date": d[-1],
        "return_pct": round(return_pct, 2),
        "max_drawdown_pct": round(max_dd, 2),
    }


def build_clean_report(basket_key: str, result: BacktestResult) -> dict[str, Any]:
    """Build a clean, lightweight JSON report from BacktestResult."""
    # Window definitions
    WINDOWS = {
        "1Y": 252,
        "3Y": 756,
        "5Y": 1260,
    }
    
    windows_data = {}
    for label, days in WINDOWS.items():
        metrics = compute_window_metrics(result, label, days)
        if metrics:
            windows_data[label] = metrics
    
    return {
        "basket_id": basket_key.lower(),
        "basket_name": result.basket_id.title(),
        "risk_profile": BASKETS[basket_key].name,
        "generated_at": END_DATE,
        "pre_inception_mode": PRE_INCEPTION_MODE,
        "methodology_note": result.methodology_note,
        "inception_transitions": result.inception_transitions,
        "equity_curve": extract_equity_curve(result),
        "drawdown_series": extract_drawdown_series(result),
        "rebalance_log": extract_rebalance_log(result),
        "summary_metrics": {
            "basket_id": result.basket_id,
            "basket_name": result.basket_id.title(),
            "risk_profile": BASKETS[basket_key].name,
            "start_date": result.start,
            "end_date": result.end,
            "initial_capital_inr": result.initial_capital_inr,
            "final_value_inr": result.final_value_inr,
            "total_return_pct": result.total_return_pct,
            "cagr_pct": result.cagr_pct,
            "annualized_volatility_pct": result.annualized_vol_pct,
            "max_drawdown_pct": result.max_drawdown_pct,
            "sharpe": result.sharpe,
            "sortino": result.sortino,
            "rolling_1y_cagr_pct": result.rolling_1y_cagr_pct,
            "rolling_3y_cagr_pct": result.rolling_3y_cagr_pct,
            "rebalance_count": len(result.rebalance_log),
            "total_cost_inr": result.total_cost_inr,
            "data_start": result.data_start,
        },
        "windows": windows_data,
    }


def save_report(basket_key: str, report: dict[str, Any]) -> Path:
    """
    Save the report as a JSON file, atomically.

    The document is serialised to a sibling ``.tmp`` file which is then
    renamed over the final path. ``Path.replace`` maps to ``os.replace``,
    which is atomic on both POSIX and Windows, so a concurrent reader (the
    live FastAPI endpoint) can never observe a half-written report.
    """
    filename = f"{basket_key.lower()}_performance.json"
    filepath = OUTPUT_DIR / filename
    tmp_path = filepath.with_suffix(".tmp")

    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        tmp_path.replace(filepath)
    finally:
        # No-op after a successful replace; removes the scratch file if the
        # serialisation failed so a stale .tmp can never be mistaken for output.
        tmp_path.unlink(missing_ok=True)

    logger.info(f"Saved {basket_key} report to {filepath}")
    return filepath


def print_window_summary(result: BacktestResult) -> None:
    """Print 1Y, 3Y, 5Y CAGR, Max DD, and rebalance count."""
    WINDOWS = {
        "1Y": 252,
        "3Y": 756,
        "5Y": 1260,
    }
    
    print(f"\n  {result.basket_id.upper()} — Window Metrics ({result.start} → {result.end})")
    print("  " + "-" * 60)
    print(f"  {'Window':<6} {'CAGR/Return':>12} {'Max DD':>10} {'Rebalances':>12}")
    print("  " + "-" * 60)
    
    for label, days in WINDOWS.items():
        metrics = compute_window_metrics(result, label, days)
        if metrics:
            ret_str = f"{metrics['return_pct']:.2f}%"
            dd_str = f"{metrics['max_drawdown_pct']:.2f}%"
        else:
            ret_str = "n/a"
            dd_str = "n/a"
        
        # Count rebalances in this window
        if metrics:
            reb_count = sum(1 for e in result.rebalance_log if metrics["start_date"] <= e.date <= metrics["end_date"])
        else:
            reb_count = 0
        
        print(f"  {label:<6} {ret_str:>12} {dd_str:>10} {reb_count:>12}")
    
    print("  " + "-" * 60)
    print(f"  Full-period CAGR: {result.cagr_pct:.2f}%  Max DD: {result.max_drawdown_pct:.2f}%  Total Rebalances: {len(result.rebalance_log)}")


def run_all_baskets() -> dict[str, BacktestResult]:
    """Run backtests for all three baskets and return results."""
    results = {}
    
    for basket_key in ("aggressive", "balanced", "conservative"):
        logger.info(f"Running backtest for {basket_key.title()} ({START_DATE} → {END_DATE}, mode={PRE_INCEPTION_MODE})...")
        
        try:
            result = run_backtest(
                BASKETS[basket_key],
                START_DATE,
                END_DATE,
                pre_inception_mode=PRE_INCEPTION_MODE,
            )
            results[basket_key] = result
            
            # Print summary
            print_summary(result)
            print_window_summary(result)
            
            # Build and save clean report
            clean_report = build_clean_report(basket_key, result)
            save_report(basket_key, clean_report)
            
            logger.info(f"  ✓ {basket_key} complete: {len(result.equity_curve)} equity points, "
                       f"{len(result.rebalance_log)} rebalances, "
                       f"{len(result.inception_transitions)} inception transitions")
            
        except Exception as e:
            logger.error(f"  ✗ {basket_key} failed: {e}")
            raise
    
    return results


def verify_reports() -> bool:
    """Verify all JSON files are non-empty and valid."""
    all_valid = True
    
    for basket_key in ("aggressive", "balanced", "conservative"):
        filepath = OUTPUT_DIR / f"{basket_key}_performance.json"
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Check required fields
            required = ["basket_id", "equity_curve", "drawdown_series", "rebalance_log", "summary_metrics", "methodology_note", "inception_transitions"]
            for field in required:
                if field not in data:
                    logger.error(f"  ✗ {basket_key}: Missing required field '{field}'")
                    all_valid = False
            
            # Check non-empty
            if not data.get("equity_curve"):
                logger.error(f"  ✗ {basket_key}: Empty equity_curve")
                all_valid = False
            else:
                logger.info(f"  ✓ {basket_key}: Valid report with {len(data['equity_curve'])} equity points, "
                           f"{len(data.get('inception_transitions', []))} inception transitions")
                 
        except json.JSONDecodeError as e:
            logger.error(f"  ✗ {basket_key}: Invalid JSON - {e}")
            all_valid = False
        except Exception as e:
            logger.error(f"  ✗ {basket_key}: Verification failed - {e}")
            all_valid = False
    
    return all_valid


if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info(f"Starting Basket Performance Report Generation ({START_DATE} → {END_DATE})")
    logger.info(f"Pre-inception mode: {PRE_INCEPTION_MODE}")
    logger.info("=" * 60)
    
    # Run backtests and generate reports
    results = run_all_baskets()
    
    logger.info("\n" + "=" * 60)
    logger.info("Verifying Generated Reports")
    logger.info("=" * 60)
    
    # Verify all reports
    if verify_reports():
        logger.info("\n✅ All 3 basket reports generated and verified successfully!")
        logger.info(f"Output directory: {OUTPUT_DIR}")
    else:
        logger.error("\n❌ Some reports failed verification")
        exit(1)
