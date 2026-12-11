#!/usr/bin/env python
"""
Daily Market-Close Refresh Orchestrator
========================================
Single, idempotent entry point for the post-market-close daily refresh.

Designed to be invoked by a daily cron entry or an AWS EventBridge Scheduler
target after the close (recommended 18:30 IST, matching the existing NSE
Bhavcopy publication window)::

    30 18 * * *  cd /srv/wealthcrucible && python scripts/daily_refresh.py

Pipeline
--------
1. INGEST
   a. Fetch the market-date NSE Bhavcopy if it is not already cached
      (best effort — an empty response simply means "not published yet /
      non-trading day" and is not an error).
   b. Refresh any AMFI NAV parquet cache that lags the market date.
   c. Run ``src/ingestion/data_loader.py`` to rebuild the unified Parquet
      cache under ``data/processed/unified/`` from the ingested Bhavcopy /
      NAV stores. ``rows_loaded`` is the row count of that cache.

2. REPORTS
   Run ``scripts/generate_basket_reports.py`` to regenerate the three basket
   reports in ``data/output/basket_performance/``. Each report is written to a
   sibling ``.tmp`` file and then atomically renamed over the final path, so
   the live FastAPI endpoint (``GET /api/v1/baskets/{id}/performance``) can
   never observe a half-written document. ``rebalance_alerts`` is the total
   number of rebalance events across the three regenerated reports.

3. STATUS
   Emit exactly one line of JSON on stdout (and append it to a JSONL audit
   log)::

       {"timestamp":"...","rows_loaded":0,"rebalance_alerts":0,"duration_sec":0.0,"status":"ok"}

   ``status`` is one of:
     * ``ok``      — every step completed cleanly
     * ``partial`` — the refresh completed but an optional step degraded
                     (e.g. the Bhavcopy download failed); the reports are current
     * ``failed``  — a core step (cache refresh or report generation) failed
     * ``skipped`` — another refresh was already holding the lock

   Exit code is ``0`` for ``ok``/``partial``/``skipped`` and ``1`` for ``failed``.

Idempotency
-----------
* A lock file serialises overlapping cron / EventBridge invocations.
* Every artefact is rebuilt from source (no incremental counters), so two
  consecutive runs produce identical outputs.
* Writes are atomic (``.tmp`` -> rename), so an interrupted run leaves the
  previous, fully valid reports in place and readable.
* Network fetches are cached on disk by the upstream modules, so a re-run does
  not re-download what is already present.

Environment
-----------
``DAILY_REFRESH_LOG_DIR``       Override the log/audit directory (default
                                ``logs/daily_refresh``).
``DAILY_REFRESH_SKIP_BHAVCOPY`` Set to ``1`` to skip the Bhavcopy download.
``DAILY_REFRESH_TIMEOUT_SEC``   Per-subprocess timeout (default 3600).
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

IST = ZoneInfo("Asia/Kolkata")

# `backtest_engine` re-wraps sys.stdout for UTF-8 on Windows. Keep a pristine
# handle so the status line is always emitted on the real stdout.
_STDOUT = sys.stdout


class _StdoutShim:
    """
    UTF-8 stdout stand-in used while importing modules that re-wrap
    ``sys.stdout`` (notably ``backtest_engine`` on Windows).

    Without this, the import replaces the real stdout with a new
    ``TextIOWrapper`` around the same buffer; when that wrapper is garbage
    collected it closes the shared buffer and the real stdout raises
    ``ValueError: I/O operation on closed file`` on the next write.
    """

    encoding = "utf-8"

    def write(self, data: str) -> int:  # pragma: no cover - defensive
        return len(data)

    def flush(self) -> None:  # pragma: no cover - defensive
        return None

    def isatty(self) -> bool:
        return False

DATA_LOADER_MODULE = "src.ingestion.data_loader"
REPORT_SCRIPT = PROJECT_ROOT / "scripts" / "generate_basket_reports.py"

UNIFIED_CACHE = PROJECT_ROOT / "data" / "processed" / "unified" / "unified.parquet"
REPORT_DIR = PROJECT_ROOT / "data" / "output" / "basket_performance"
REPORT_FILES = (
    "aggressive_performance.json",
    "balanced_performance.json",
    "conservative_performance.json",
)

LOG_DIR = Path(
    os.getenv("DAILY_REFRESH_LOG_DIR") or (PROJECT_ROOT / "logs" / "daily_refresh")
).resolve()
STATUS_LOG = LOG_DIR / "status.jsonl"
RUN_LOG = LOG_DIR / "refresh.log"
LOCK_FILE = LOG_DIR / "refresh.lock"

# Look-back used when rebuilding the unified Parquet cache (5 years, matching
# the `data_loader.refresh_cache()` default).
CACHE_LOOKBACK_DAYS = 5 * 365

# A NAV cache is only considered stale once it trails the market date by more
# than this many days: AMFI publishes NAV with a lag and weekends/holidays are
# non-trading days, so a tighter threshold would refetch on every weekend.
NAV_STALENESS_DAYS = 7

# A lock older than this is treated as abandoned and may be reclaimed.
LOCK_STALE_SECONDS = 6 * 3600

SUBPROCESS_TIMEOUT = int(os.getenv("DAILY_REFRESH_TIMEOUT_SEC", "3600"))

logger = logging.getLogger("daily_refresh")


# ─── Logging ──────────────────────────────────────────────────────────────

def _configure_logging() -> None:
    """Log to ``logs/daily_refresh/refresh.log`` and stderr (never stdout)."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )

    file_handler = logging.FileHandler(RUN_LOG, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)
    root.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stderr)
    stream_handler.setFormatter(formatter)
    stream_handler.setLevel(logging.INFO)
    root.addHandler(stream_handler)


# ─── Lock ─────────────────────────────────────────────────────────────────

def _lock_is_stale() -> bool:
    """True when the lock file is older than ``LOCK_STALE_SECONDS``."""
    try:
        age = time.time() - LOCK_FILE.stat().st_mtime
    except OSError:
        return True
    return age > LOCK_STALE_SECONDS


def acquire_lock() -> bool:
    """
    Take the single-instance lock (O_EXCL) so overlapping cron / EventBridge
    runs cannot interleave their writes.
    """
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    for attempt in (1, 2):
        try:
            fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if attempt == 1 and _lock_is_stale():
                logger.warning("Reclaiming stale lock (older than %ss).", LOCK_STALE_SECONDS)
                LOCK_FILE.unlink(missing_ok=True)
                continue
            return False
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "pid": os.getpid(),
                    "started_at": datetime.now(timezone.utc).isoformat(),
                },
                fh,
            )
        return True
    return False


def release_lock() -> None:
    """Release the lock file (safe to call when it was never acquired)."""
    try:
        LOCK_FILE.unlink(missing_ok=True)
    except OSError as exc:
        logger.warning("Could not remove lock %s: %s", LOCK_FILE, exc)


# ─── Subprocess helper ────────────────────────────────────────────────────

def _run(cmd: list[str], label: str, env: dict[str, str] | None = None) -> None:
    """Run a child step, streaming its output into the log."""
    logger.info("[%s] %s", label, subprocess.list2cmdline(cmd))
    proc = subprocess.run(
        cmd,
        cwd=str(PROJECT_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=SUBPROCESS_TIMEOUT,
    )
    for line in (proc.stdout or "").splitlines():
        logger.info("[%s] %s", label, line)
    for line in (proc.stderr or "").splitlines():
        logger.warning("[%s] %s", label, line)
    if proc.returncode != 0:
        raise RuntimeError(f"{label} exited with code {proc.returncode}")


# ─── Step 1: ingest ───────────────────────────────────────────────────────

def ingest_bhavcopy(market_date: date) -> tuple[int, str | None]:
    """
    Fetch the market-date NSE Bhavcopy when it is not already cached.

    Best effort: an empty response (weekend / holiday / not published yet) is
    a no-op, while a hard failure is returned as a degradation note.
    """
    if os.getenv("DAILY_REFRESH_SKIP_BHAVCOPY", "").strip().lower() in ("1", "true", "yes"):
        logger.info("Bhavcopy download skipped (DAILY_REFRESH_SKIP_BHAVCOPY set).")
        return 0, None
    if market_date.weekday() >= 5:
        logger.info("%s is a weekend — no Bhavcopy to fetch.", market_date)
        return 0, None

    from src.config import get_settings
    from src.ingestion.nse_bhavcopy import download_bhavcopy

    save_dir = get_settings().raw_data_dir / "bhavcopy"
    cache_path = save_dir / f"bhavcopy_{market_date.isoformat()}.parquet"
    if cache_path.exists():
        logger.info("Bhavcopy for %s already cached — nothing new to ingest.", market_date)
        return 0, None

    try:
        df = download_bhavcopy(market_date, save_dir=save_dir)
    except Exception as exc:
        return 0, f"bhavcopy download failed for {market_date}: {exc}"

    if df.height == 0:
        logger.info("Bhavcopy for %s not published (empty response) — continuing.", market_date)
        return 0, None

    logger.info("Ingested %d Bhavcopy rows for %s.", df.height, market_date)
    return int(df.height), None


def refresh_nav_caches(market_date: date, window_start: date) -> tuple[int, list[str]]:
    """
    Refresh AMFI NAV parquet caches that lag the market date.

    The parquet caches under ``data/historical/benchmarks/mf/`` are the NAV
    store that both ``data_loader`` and the backtest engine read from, so
    they must be current before the unified cache is rebuilt.
    """
    import polars as pl

    stdout_guard = sys.stdout
    try:
        # Import through a UTF-8 shim so `backtest_engine` leaves the real
        # stdout (and its buffer) untouched.
        sys.stdout = _StdoutShim()
        from baskets_config import FUNDS
        from backtest_engine import MF_DIR, load_symbol_series
    finally:
        sys.stdout = stdout_guard

    refreshed = 0
    errors: list[str] = []

    for fund in FUNDS.values():
        code = fund.amfi_code
        if code is None:
            continue  # listed InvIT — priced from the equity store, not NAV

        path = MF_DIR / f"{code}.parquet"
        if path.exists():
            df = pl.read_parquet(path, columns=["date"])
            if df.height:
                last = date.fromisoformat(str(df["date"][-1]))
                if (market_date - last).days <= NAV_STALENESS_DAYS:
                    continue

        try:
            load_symbol_series(
                fund.symbol,
                window_start.isoformat(),
                market_date.isoformat(),
                allow_fetch=True,
            )
            refreshed += 1
            logger.info("Refreshed NAV cache %s.", fund.symbol)
        except Exception as exc:
            errors.append(f"NAV refresh failed for {fund.symbol}: {exc}")
            logger.warning("NAV refresh failed for %s: %s", fund.symbol, exc)

    return refreshed, errors


def run_data_loader(market_date: date, cache_start: date) -> None:
    """Rebuild the unified Parquet cache via ``data_loader.py``."""
    cmd = [
        sys.executable,
        "-m",
        DATA_LOADER_MODULE,
        "--start",
        cache_start.isoformat(),
        "--end",
        market_date.isoformat(),
    ]
    _run(cmd, "data_loader")


def count_cache_rows() -> int:
    """Row count of the unified Parquet cache (0 when it is absent)."""
    if not UNIFIED_CACHE.exists():
        return 0
    import polars as pl

    return int(pl.read_parquet(UNIFIED_CACHE, columns=["date"]).height)


# ─── Step 2: reports ──────────────────────────────────────────────────────

def regenerate_reports(market_date: date, window_start: date) -> int:
    """
    Regenerate the three basket performance reports and return the total
    number of rebalance events across them.
    """
    env = os.environ.copy()
    env["BASKET_REPORT_START_DATE"] = window_start.isoformat()
    env["BASKET_REPORT_END_DATE"] = market_date.isoformat()

    _run([sys.executable, str(REPORT_SCRIPT)], "generate_basket_reports", env=env)
    return count_rebalance_events()


def count_rebalance_events() -> int:
    """Total rebalance events across the three generated reports."""
    total = 0
    for name in REPORT_FILES:
        path = REPORT_DIR / name
        if not path.exists():
            raise FileNotFoundError(f"missing basket report: {path}")
        with open(path, "r", encoding="utf-8") as fh:
            report = json.load(fh)
        total += len(report.get("rebalance_log", []))
    return total


# ─── Status emission ──────────────────────────────────────────────────────

def _emit(summary: dict[str, object]) -> None:
    """Write the single-line JSON status to stdout and to the JSONL audit log."""
    line = json.dumps(summary, separators=(",", ":"), ensure_ascii=True)
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with open(STATUS_LOG, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError as exc:
        logger.warning("Could not append to %s: %s", STATUS_LOG, exc)

    try:
        sys.stdout = _STDOUT
        sys.stdout.write(line + "\n")
        sys.stdout.flush()
    except Exception as exc:  # pragma: no cover - stdout is best effort
        logger.error("Could not write status line to stdout: %s", exc)


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _minus_years(d: date, years: int) -> date:
    """Subtract whole years, clamping 29 Feb to 28 Feb."""
    try:
        return d.replace(year=d.year - years)
    except ValueError:
        return d.replace(year=d.year - years, day=28)


# ─── Entry point ──────────────────────────────────────────────────────────

def main() -> int:
    started = time.perf_counter()
    market_date = datetime.now(IST).date()
    window_start = _minus_years(market_date, 5)
    cache_start = market_date - timedelta(days=CACHE_LOOKBACK_DAYS)

    _configure_logging()
    logger.info("=" * 72)
    logger.info(
        "Daily refresh — market date %s (IST), report window %s → %s",
        market_date,
        window_start,
        market_date,
    )

    if not acquire_lock():
        logger.error("Another daily refresh is already running (lock: %s).", LOCK_FILE)
        _emit(
            {
                "timestamp": _timestamp(),
                "rows_loaded": 0,
                "rebalance_alerts": 0,
                "duration_sec": round(time.perf_counter() - started, 2),
                "status": "skipped",
            }
        )
        return 0

    rows_loaded = 0
    rebalance_alerts = 0
    failures: list[str] = []
    degraded: list[str] = []

    try:
        # ── 1. INGEST ────────────────────────────────────────────────
        try:
            bhav_rows, bhav_error = ingest_bhavcopy(market_date)
            if bhav_rows:
                logger.info("Ingested %d new Bhavcopy rows.", bhav_rows)
            if bhav_error:
                degraded.append(bhav_error)
        except Exception as exc:
            degraded.append(f"bhavcopy stage error: {exc}")

        try:
            refreshed, nav_errors = refresh_nav_caches(market_date, window_start)
            if refreshed:
                logger.info("Refreshed %d NAV cache(s).", refreshed)
            degraded.extend(nav_errors)
        except Exception as exc:
            degraded.append(f"NAV refresh stage error: {exc}")

        try:
            run_data_loader(market_date, cache_start)
            rows_loaded = count_cache_rows()
            logger.info("Unified cache now holds %d rows.", rows_loaded)
        except Exception as exc:
            failures.append(f"data_loader failed: {exc}")

        # ── 2. REPORTS ───────────────────────────────────────────────
        # Runs even if the ingest stage failed, so the live API keeps serving
        # freshly regenerated reports whenever that is still possible.
        try:
            rebalance_alerts = regenerate_reports(market_date, window_start)
            logger.info(
                "Regenerated 3 basket reports (%d rebalance events).",
                rebalance_alerts,
            )
        except Exception as exc:
            failures.append(f"generate_basket_reports failed: {exc}")
    finally:
        release_lock()

    duration_sec = round(time.perf_counter() - started, 2)

    if failures:
        status = "failed"
    elif degraded:
        status = "partial"
    else:
        status = "ok"

    for note in degraded:
        logger.warning("DEGRADED: %s", note)
    for note in failures:
        logger.error("FAILED: %s", note)

    summary = {
        "timestamp": _timestamp(),
        "rows_loaded": rows_loaded,
        "rebalance_alerts": rebalance_alerts,
        "duration_sec": duration_sec,
        "status": status,
    }
    _emit(summary)
    logger.info("Daily refresh finished with status=%s in %.2fs.", status, duration_sec)
    return 1 if status == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
