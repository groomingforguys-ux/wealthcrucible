"""
NSE Bhavcopy Ingestion Pipeline
================================
Downloads the daily NSE Bhavcopy CSV (equity segment) and loads it
into a clean Polars DataFrame.

Bhavcopy provides unadjusted OHLCV data for all listed securities.
Corporate action adjustments are applied separately.

Data source: https://nsearchives.nseindia.com/content/cm/
File format: BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv.zip (new format)
"""

from __future__ import annotations

import io
import zipfile
from datetime import date, timedelta
from pathlib import Path

import httpx
import polars as pl

from src.config import get_settings


# NSE blocks requests without a proper browser User-Agent
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/",
}

# New-format Bhavcopy URL pattern (post-2024)
_BHAVCOPY_URL = (
    "https://nsearchives.nseindia.com/content/cm/"
    "BhavCopy_NSE_CM_0_0_0_{date}_F_0000.csv.zip"
)

# Fallback: old-format URL
_BHAVCOPY_URL_OLD = (
    "https://archives.nseindia.com/content/historical/EQUITIES/"
    "{year}/{month}/cm{date}bhav.csv.zip"
)


def _format_date_new(d: date) -> str:
    """Format date for new Bhavcopy URL: YYYYMMDD."""
    return d.strftime("%Y%m%d")


def download_bhavcopy(
    target_date: date,
    save_dir: Path | None = None,
) -> pl.DataFrame:
    """
    Download and parse a single day's NSE Bhavcopy.

    Parameters
    ----------
    target_date : date
        Trading day to download. Weekends/holidays will return empty.
    save_dir : Path, optional
        Directory to save the raw CSV. If None, uses config.raw_data_dir.

    Returns
    -------
    pl.DataFrame
        Columns: ticker, date, open, high, low, close, volume, traded_value
        Empty DataFrame if the date is a non-trading day.
    """
    settings = get_settings()
    if save_dir is None:
        save_dir = settings.raw_data_dir / "bhavcopy"
    save_dir.mkdir(parents=True, exist_ok=True)

    # Check if already downloaded
    cache_path = save_dir / f"bhavcopy_{target_date.isoformat()}.parquet"
    if cache_path.exists():
        return pl.read_parquet(cache_path)

    # Try new-format URL first
    url = _BHAVCOPY_URL.format(date=_format_date_new(target_date))

    try:
        with httpx.Client(headers=_HEADERS, timeout=30, follow_redirects=True) as client:
            # First hit NSE homepage to get cookies (anti-scraping measure)
            client.get("https://www.nseindia.com/")
            resp = client.get(url)

            if resp.status_code == 404:
                # Non-trading day (weekend/holiday)
                return pl.DataFrame(
                    schema={
                        "ticker": pl.Utf8,
                        "date": pl.Date,
                        "open": pl.Float64,
                        "high": pl.Float64,
                        "low": pl.Float64,
                        "close": pl.Float64,
                        "volume": pl.Int64,
                        "traded_value": pl.Float64,
                    }
                )

            resp.raise_for_status()

    except httpx.HTTPError as e:
        raise ConnectionError(
            f"Failed to download Bhavcopy for {target_date}: {e}"
        ) from e

    # Extract CSV from ZIP
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        csv_name = zf.namelist()[0]
        csv_bytes = zf.read(csv_name)

    # Parse CSV → Polars
    raw_df = pl.read_csv(io.BytesIO(csv_bytes))

    # Normalize column names (NSE changes them occasionally)
    col_map = _detect_columns(raw_df.columns)
    if col_map is None:
        raise ValueError(
            f"Unrecognized Bhavcopy column format: {raw_df.columns}"
        )

    # Clean and filter to equity segment only
    df = (
        raw_df
        .rename(col_map)
        .filter(pl.col("series").is_in(["EQ", "BE", "BZ"]))
        .select([
            pl.col("symbol").alias("ticker"),
            pl.lit(target_date).alias("date"),
            pl.col("open").cast(pl.Float64),
            pl.col("high").cast(pl.Float64),
            pl.col("low").cast(pl.Float64),
            pl.col("close").cast(pl.Float64),
            pl.col("volume").cast(pl.Int64),
            pl.col("traded_value").cast(pl.Float64),
        ])
        .sort("ticker")
    )

    # Cache as Parquet for fast re-reads
    df.write_parquet(cache_path)

    return df


def _detect_columns(columns: list[str]) -> dict[str, str] | None:
    """
    Map raw Bhavcopy column names to our standard names.
    NSE has changed column naming conventions multiple times.
    """
    # Normalize to uppercase for matching
    cols_upper = [c.strip().upper() for c in columns]

    # New format (2024+)
    if "FININSTRMTP" in cols_upper or "TckrSymb" in [c.strip() for c in columns]:
        return {
            c: _map_new_format(c.strip())
            for c in columns
            if _map_new_format(c.strip()) is not None
        }

    # Old format
    if "SYMBOL" in cols_upper:
        return {
            c: _map_old_format(c.strip().upper())
            for c in columns
            if _map_old_format(c.strip().upper()) is not None
        }

    return None


def _map_new_format(col: str) -> str | None:
    """Map new-format Bhavcopy columns."""
    mapping = {
        "TckrSymb": "symbol",
        "SctySrs": "series",
        "OpnPric": "open",
        "HghPric": "high",
        "LwPric": "low",
        "ClsPric": "close",
        "TtlTradgVol": "volume",
        "TtlTrfVal": "traded_value",
    }
    return mapping.get(col)


def _map_old_format(col: str) -> str | None:
    """Map old-format Bhavcopy columns."""
    mapping = {
        "SYMBOL": "symbol",
        "SERIES": "series",
        "OPEN": "open",
        "HIGH": "high",
        "LOW": "low",
        "CLOSE": "close",
        "TOTTRDQTY": "volume",
        "TOTTRDVAL": "traded_value",
    }
    return mapping.get(col)


def download_date_range(
    start: date,
    end: date,
    save_dir: Path | None = None,
) -> pl.DataFrame:
    """
    Download Bhavcopy for a range of dates and stack into one DataFrame.

    Skips weekends automatically. Caches each day's data as Parquet.
    """
    all_frames: list[pl.DataFrame] = []
    current = start

    while current <= end:
        # Skip weekends
        if current.weekday() < 5:
            df = download_bhavcopy(current, save_dir)
            if df.height > 0:
                all_frames.append(df)
        current += timedelta(days=1)

    if not all_frames:
        return pl.DataFrame()

    return pl.concat(all_frames).sort(["ticker", "date"])
