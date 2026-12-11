"""
Unified Market Data Loader for WealthCrucible
==============================================
Single module to ingest, normalize, and cache NSE Bhavcopy (equities)
and AMFI NAV (mutual funds) into a unified [date, symbol, close, adj_close]
Parquet store for fast backtest reads.

Key Invariants:
- Strict YYYY-MM-DD date parsing (ISO 8601)
- Forward-fill ONLY missing trading holidays (no lookahead)
- Deduplication on (date, symbol) — last write wins
- Corporate-action adjusted close = adj_close
"""

from __future__ import annotations

import argparse
import logging
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Literal

import polars as pl

from src.config import get_settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("DataLoader")

# ─── Paths ──────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent.parent
CACHE_DIR = BASE_DIR / "data" / "processed" / "unified"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

EQUITY_CACHE = CACHE_DIR / "equities.parquet"
MF_CACHE = CACHE_DIR / "mutual_funds.parquet"
UNIFIED_CACHE = CACHE_DIR / "unified.parquet"

# ─── Column Normalization ───────────────────────────────────────────────

TARGET_COLS = ["date", "symbol", "close", "adj_close"]


def _normalize_equity_frame(df: pl.DataFrame) -> pl.DataFrame:
    """
    Convert NSE Bhavcopy frame to [date, symbol, close, adj_close].
    Assumes df has: ticker, date, close, and adjustment_factor (from corporate_actions).
    """
    if df.is_empty():
        return pl.DataFrame(schema={c: pl.Utf8 if c in ("date", "symbol") else pl.Float64 for c in TARGET_COLS})

    # Ensure date is string YYYY-MM-DD
    df = df.with_columns(
        pl.col("date").dt.strftime("%Y-%m-%d").alias("date")
        if df["date"].dtype == pl.Date
        else pl.col("date").cast(pl.Utf8).alias("date")
    )

    # adj_close = close * adjustment_factor (backward-adjusted)
    if "adjustment_factor" in df.columns:
        df = df.with_columns(
            (pl.col("close") * pl.col("adjustment_factor")).round(4).alias("adj_close")
        )
    else:
        df = df.with_columns(pl.col("close").alias("adj_close"))

    return df.select([
        pl.col("date"),
        pl.col("ticker").alias("symbol"),
        pl.col("close").round(4),
        pl.col("adj_close"),
    ]).sort(["symbol", "date"])


def _normalize_mf_frame(df: pl.DataFrame) -> pl.DataFrame:
    """
    Convert MF NAV frame to [date, symbol, close, adj_close].
    MF NAV is already adjusted (no corporate actions on NAV).
    Assumes df has: date, close, ticker (AMFI code).
    """
    if df.is_empty():
        return pl.DataFrame(schema={c: pl.Utf8 if c in ("date", "symbol") else pl.Float64 for c in TARGET_COLS})

    # Ensure date is string YYYY-MM-DD
    df = df.with_columns(
        pl.col("date").dt.strftime("%Y-%m-%d").alias("date")
        if df["date"].dtype == pl.Date
        else pl.col("date").cast(pl.Utf8).alias("date")
    )

    # For MF, close == adj_close (NAV is already adjusted)
    return df.select([
        pl.col("date"),
        pl.col("ticker").alias("symbol"),
        pl.col("close").round(4),
        pl.col("close").alias("adj_close"),
    ]).sort(["symbol", "date"])


# ─── Holiday Calendar & Forward Fill ────────────────────────────────────

def _get_nse_holidays(start: date, end: date) -> set[date]:
    """Return set of NSE trading holidays in range. Static list for 2020-2030."""
    # Major NSE holidays (non-exhaustive, covers most common)
    holidays = {
        # 2020
        date(2020, 1, 26), date(2020, 2, 21), date(2020, 3, 10), date(2020, 4, 6),
        date(2020, 4, 10), date(2020, 4, 14), date(2020, 5, 1), date(2020, 5, 25),
        date(2020, 8, 15), date(2020, 8, 31), date(2020, 10, 2), date(2020, 11, 16),
        date(2020, 11, 30), date(2020, 12, 25),
        # 2021
        date(2021, 1, 26), date(2021, 3, 11), date(2021, 4, 2), date(2021, 4, 14),
        date(2021, 4, 21), date(2021, 5, 13), date(2021, 7, 21), date(2021, 8, 15),
        date(2021, 8, 19), date(2021, 9, 10), date(2021, 10, 15), date(2021, 11, 4),
        date(2021, 11, 5), date(2021, 11, 19),
        # 2022
        date(2022, 1, 26), date(2022, 3, 1), date(2022, 3, 18), date(2022, 4, 14),
        date(2022, 4, 15), date(2022, 5, 3), date(2022, 8, 9), date(2022, 8, 15),
        date(2022, 8, 31), date(2022, 10, 5), date(2022, 10, 24), date(2022, 11, 8),
        # 2023
        date(2023, 1, 26), date(2023, 3, 7), date(2023, 3, 30), date(2023, 4, 4),
        date(2023, 4, 7), date(2023, 4, 14), date(2023, 5, 1), date(2023, 6, 28),
        date(2023, 8, 15), date(2023, 9, 19), date(2023, 10, 2), date(2023, 10, 24),
        date(2023, 11, 14), date(2023, 11, 27), date(2023, 12, 25),
        # 2024
        date(2024, 1, 26), date(2024, 3, 8), date(2024, 3, 25), date(2024, 3, 29),
        date(2024, 4, 11), date(2024, 4, 17), date(2024, 5, 1), date(2024, 6, 17),
        date(2024, 7, 17), date(2024, 8, 15), date(2024, 10, 2), date(2024, 11, 1),
        date(2024, 11, 15), date(2024, 12, 25),
        # 2025
        date(2025, 1, 26), date(2025, 2, 26), date(2025, 3, 14), date(2025, 3, 31),
        date(2025, 4, 10), date(2025, 4, 14), date(2025, 4, 18), date(2025, 5, 1),
        date(2025, 8, 15), date(2025, 8, 27), date(2025, 10, 2), date(2025, 10, 21),
        date(2025, 11, 5), date(2025, 12, 25),
        # 2026
        date(2026, 1, 26), date(2026, 2, 17), date(2026, 3, 3), date(2026, 3, 20),
        date(2026, 4, 2), date(2026, 4, 14), date(2026, 5, 1), date(2026, 8, 15),
        date(2026, 8, 31), date(2026, 10, 2), date(2026, 10, 20), date(2026, 11, 24),
        date(2026, 12, 25),
    }
    return {h for h in holidays if start <= h <= end}


def _is_trading_day(d: date, holidays: set[date]) -> bool:
    """Check if date is a trading day (Mon-Fri, not a holiday)."""
    return d.weekday() < 5 and d not in holidays


def _forward_fill_trading_days(
    df: pl.DataFrame,
    start: date,
    end: date,
) -> pl.DataFrame:
    """
    Forward-fill missing trading days ONLY (no lookahead).
    For each symbol, ensure every trading day has a row by carrying forward
    the last known close/adj_close. Non-trading days (weekends/holidays) are skipped.
    """
    if df.is_empty():
        return df

    holidays = _get_nse_holidays(start, end)
    all_trading_days = [
        d for d in (start + timedelta(days=i) for i in range((end - start).days + 1))
        if _is_trading_day(d, holidays)
    ]
    trading_day_strs = [d.strftime("%Y-%m-%d") for d in all_trading_days]

    # Create complete grid of (symbol, date)
    symbols = df["symbol"].unique().to_list()
    grid = pl.DataFrame({
        "symbol": [s for s in symbols for _ in trading_day_strs],
        "date": trading_day_strs * len(symbols),
    })

    # Left join to existing data
    df = df.with_columns(pl.col("date").cast(pl.Utf8))
    joined = grid.join(df, on=["symbol", "date"], how="left")

    # Forward fill per symbol (carry last known close/adj_close forward)
    joined = joined.sort(["symbol", "date"]).with_columns([
        pl.col("close").forward_fill().over("symbol"),
        pl.col("adj_close").forward_fill().over("symbol"),
    ])

    return joined.select(TARGET_COLS).sort(["symbol", "date"])


# ─── Main Ingestion Functions ───────────────────────────────────────────

def load_equities(
    start: date,
    end: date,
    tickers: list[str] | None = None,
) -> pl.DataFrame:
    """
    Load NSE equity data from local historical parquet cache.
    Returns normalized [date, symbol, close, adj_close] frame.
    """
    logger.info(f"Loading equities from {start} to {end}")

    from src.ingestion.historical_loader import HistoricalDataLoader

    loader = HistoricalDataLoader()
    stocks_dir = loader.stocks_dir

    if not stocks_dir.exists():
        logger.warning(f"Equity data directory not found: {stocks_dir}")
        return pl.DataFrame(schema=dict.fromkeys(TARGET_COLS, pl.Float64))

    all_frames: list[pl.DataFrame] = []

    for parquet_file in stocks_dir.glob("*.parquet"):
        ticker = parquet_file.stem
        if tickers and ticker not in tickers:
            continue

        try:
            df = pl.read_parquet(parquet_file)
            # Filter date range (date is string in historical data)
            df = df.filter(
                (pl.col("date") >= start.strftime("%Y-%m-%d")) &
                (pl.col("date") <= end.strftime("%Y-%m-%d"))
            )
            if not df.is_empty():
                # Use adjusted close as 'close' and 'adj_close' (already adjusted)
                df = df.select([
                    pl.col("date"),
                    pl.col("ticker").alias("symbol"),
                    pl.col("close").round(4),
                    pl.col("close").alias("adj_close"),
                ])
                all_frames.append(df)
        except Exception as e:
            logger.warning(f"Failed to read {parquet_file}: {e}")

    if not all_frames:
        logger.warning("No equity data found for range")
        return pl.DataFrame(schema=dict.fromkeys(TARGET_COLS, pl.Float64))

    combined = pl.concat(all_frames).sort(["symbol", "date"])
    norm_df = _forward_fill_trading_days(combined, start, end)

    return norm_df


def load_mutual_funds(
    start: date,
    end: date,
    amfi_codes: list[int] | None = None,
) -> pl.DataFrame:
    """
    Load mutual fund NAV data from historical parquet cache.
    Returns normalized [date, symbol, close, adj_close] frame.
    """
    logger.info(f"Loading mutual funds from {start} to {end}")

    from src.ingestion.historical_loader import HistoricalDataLoader

    loader = HistoricalDataLoader()
    mf_dir = loader.benchmarks_dir / "mf"

    if not mf_dir.exists():
        logger.warning(f"MF data directory not found: {mf_dir}")
        return pl.DataFrame(schema=dict.fromkeys(TARGET_COLS, pl.Float64))

    all_frames: list[pl.DataFrame] = []

    for parquet_file in mf_dir.glob("*.parquet"):
        amfi_code = int(parquet_file.stem)
        if amfi_codes and amfi_code not in amfi_codes:
            continue

        try:
            df = pl.read_parquet(parquet_file)
            # Normalise each frame to the unified schema *before* concatenating.
            # Peer-benchmark NAV caches live in this same directory but carry an
            # OHLC schema (date, open, high, low, close, ticker); without this
            # normalisation pl.concat() raises a ShapeError on the width
            # mismatch and the whole cache refresh fails.
            if "close" not in df.columns:
                logger.warning("Skipping %s: missing 'close' column", parquet_file.name)
                continue
            if "ticker" not in df.columns:
                df = df.with_columns(pl.lit(f"AMFI_{amfi_code}").alias("ticker"))
            df = _normalize_mf_frame(df)
            # Filter date range
            df = df.filter(
                (pl.col("date") >= start.strftime("%Y-%m-%d")) &
                (pl.col("date") <= end.strftime("%Y-%m-%d"))
            )
            if not df.is_empty():
                all_frames.append(df)
        except Exception as e:
            logger.warning(f"Failed to read {parquet_file}: {e}")

    if not all_frames:
        logger.warning("No mutual fund data found for range")
        return pl.DataFrame(schema=dict.fromkeys(TARGET_COLS, pl.Float64))

    combined = pl.concat(all_frames).sort(["symbol", "date"])
    combined = _forward_fill_trading_days(combined, start, end)

    return combined


def load_unified(
    start: date,
    end: date,
    include_equities: bool = True,
    include_mf: bool = True,
    amfi_codes: list[int] | None = None,
) -> pl.DataFrame:
    """
    Load and combine equities + mutual funds into unified cache.
    Deduplicates on (date, symbol) — last write wins.
    """
    frames: list[pl.DataFrame] = []

    if include_equities:
        eq_df = load_equities(start, end)
        if not eq_df.is_empty():
            frames.append(eq_df)

    if include_mf:
        mf_df = load_mutual_funds(start, end, amfi_codes)
        if not mf_df.is_empty():
            frames.append(mf_df)

    if not frames:
        return pl.DataFrame(schema=dict.fromkeys(TARGET_COLS, pl.Float64))

    unified = pl.concat(frames).sort(["symbol", "date"])

    # Deduplicate: last write wins (MF may overwrite equity if same symbol)
    unified = unified.unique(subset=["date", "symbol"], keep="last", maintain_order=True)

    return unified


def save_cache(
    df: pl.DataFrame,
    cache_path: Path,
    also_csv: bool = False,
) -> None:
    """Save DataFrame to Parquet (and optionally CSV) atomically."""
    cache_path.parent.mkdir(parents=True, exist_ok=True)

    # Parquet with Snappy compression
    tmp_path = cache_path.with_suffix(".tmp.parquet")
    df.write_parquet(tmp_path, compression="snappy")
    tmp_path.replace(cache_path)
    logger.info(f"Saved {len(df)} rows to {cache_path}")

    if also_csv:
        csv_path = cache_path.with_suffix(".csv")
        df.write_csv(csv_path)
        logger.info(f"Also saved CSV to {csv_path}")


def refresh_cache(
    start: date | None = None,
    end: date | None = None,
    include_equities: bool = True,
    include_mf: bool = True,
) -> pl.DataFrame:
    """
    Full cache refresh for date range.
    Defaults to last 5 years if no dates provided.
    """
    if end is None:
        end = date.today()
    if start is None:
        start = end - timedelta(days=5 * 365)

    logger.info(f"Refreshing unified cache: {start} to {end}")

    unified = load_unified(start, end, include_equities, include_mf)

    if not unified.is_empty():
        save_cache(unified, UNIFIED_CACHE, also_csv=True)
        # Also save individual splits
        if include_equities:
            eq_df = load_equities(start, end)
            save_cache(eq_df, EQUITY_CACHE)
        if include_mf:
            mf_df = load_mutual_funds(start, end)
            save_cache(mf_df, MF_CACHE)

    return unified


def read_cache(cache_path: Path = UNIFIED_CACHE) -> pl.DataFrame:
    """Fast read of cached unified data."""
    if not cache_path.exists():
        raise FileNotFoundError(f"Cache not found: {cache_path}. Run refresh_cache() first.")
    return pl.read_parquet(cache_path)


# ─── CLI Test (≤10 lines) ───────────────────────────────────────────────

def _cli_test() -> None:
    """10-line CLI test: prints date range, row count, missing-data warnings."""
    import sys
    end = date.today()
    start = end - timedelta(days=365)
    df = refresh_cache(start, end)
    missing = df.filter(pl.col("close").is_null() | pl.col("adj_close").is_null())
    print(f"Range: {start} -> {end} | Rows: {len(df)} | Symbols: {df['symbol'].n_unique()} | Missing: {len(missing)}")
    if len(missing):
        print(f"WARNING: Missing data for: {missing['symbol'].unique().to_list()[:10]}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="WealthCrucible Unified Data Loader")
    parser.add_argument("--start", type=str, help="Start date YYYY-MM-DD")
    parser.add_argument("--end", type=str, help="End date YYYY-MM-DD")
    parser.add_argument("--test", action="store_true", help="Run 10-line CLI test")
    parser.add_argument("--equities-only", action="store_true")
    parser.add_argument("--mf-only", action="store_true")

    args = parser.parse_args()

    if args.test:
        _cli_test()
    else:
        start = date.fromisoformat(args.start) if args.start else None
        end = date.fromisoformat(args.end) if args.end else None
        refresh_cache(
            start, end,
            include_equities=not args.mf_only,
            include_mf=not args.equities_only,
        )