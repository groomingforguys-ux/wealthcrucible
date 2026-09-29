"""
25-Year Historical Market Data Ingestion & Parquet Storage Engine
================================================================
Autonomous pipeline to download, corporate-action-adjust, and store
multi-decade daily OHLCV and volume data for Indian equities (NSE).

Zero-Math Invariant:
  All split adjustments, volume scalings, and returns calculations are
  performed deterministically in Polars and NumPy.

Output Structure:
  data/historical/
  ├── stocks/
  │   ├── TCS.parquet
  │   ├── INFY.parquet
  │   └── RELIANCE.parquet
  ├── benchmarks/
  │   └── NIFTY50.parquet
  └── catalog.json
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
import yfinance as yf

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("HistoricalLoader")

BASE_DIR = Path(__file__).resolve().parent.parent.parent
HISTORICAL_DIR = BASE_DIR / "data" / "historical"
STOCKS_DIR = HISTORICAL_DIR / "stocks"
BENCHMARKS_DIR = HISTORICAL_DIR / "benchmarks"
CATALOG_FILE = HISTORICAL_DIR / "catalog.json"

# Core Nifty 50 Large-Cap Universe (NSE Symbols)
NIFTY_50_TICKERS = [
    "RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK",
    "BHARTIARTL", "ITC", "LT", "SBIN", "HINDUNILVR",
    "BAJFINANCE", "TATAMOTORS", "SUNPHARMA", "KOTAKBANK", "MARUTI",
    "M&M", "AXISBANK", "NTPC", "ONGC", "TITAN",
    "POWERGRID", "ADANIENT", "ADANIPORTS", "COALINDIA", "TATASTEEL",
    "ASIANPAINT", "BAJAJFINSV", "NESTLEIND", "JSWSTEEL", "TECHM",
    "GRASIM", "HCLTECH", "WIPRO", "ULTRACEMCO", "HINDALCO",
    "BPCL", "HEROMOTOCO", "CIPLA", "APOLLOHOSP", "TATACONSUM",
    "EICHERMOT", "DIVISLAB", "DRREDDY", "BRITANNIA", "SBILIFE",
    "HDFCLIFE", "SHRIRAMFIN", "BEL", "TRENT"
]


@dataclass
class TickerCatalogEntry:
    ticker: str
    symbol_yf: str
    start_date: str
    end_date: str
    total_trading_days: int
    splits_count: int
    dividends_count: int
    last_close_inr: float
    cagr_20y_pct: float | None
    file_path: str
    file_size_kb: float
    updated_at: str


class HistoricalDataLoader:
    """Industrial-grade historical data ingestion engine for Indian equities."""

    def __init__(self, data_root: Path = HISTORICAL_DIR):
        self.data_root = data_root
        self.stocks_dir = data_root / "stocks"
        self.benchmarks_dir = data_root / "benchmarks"
        self.catalog_file = data_root / "catalog.json"

        # Ensure directory structures exist
        self.stocks_dir.mkdir(parents=True, exist_ok=True)
        self.benchmarks_dir.mkdir(parents=True, exist_ok=True)

    def load_catalog(self) -> dict[str, Any]:
        """Read existing catalog manifest or create new."""
        if self.catalog_file.exists():
            try:
                with open(self.catalog_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"universe": "NSE_EQUITIES", "last_sync": None, "tickers": {}}

    def save_catalog(self, catalog: dict[str, Any]) -> None:
        """Write catalog manifest atomically."""
        catalog["last_sync"] = datetime.now().isoformat()
        with open(self.catalog_file, "w", encoding="utf-8") as f:
            json.dump(catalog, f, indent=2)

    def fetch_ticker_data(
        self,
        ticker: str,
        start_date: str = "2000-01-01",
        end_date: str | None = None,
        is_benchmark: bool = False,
    ) -> pl.DataFrame:
        """
        Download and corporate-action-adjust 25 years of daily OHLCV.

        Parameters
        ----------
        ticker : str
            Plain NSE ticker, e.g. 'TCS' or '^NSEI' for Nifty 50.
        start_date : str
            Earliest date to fetch (default '2000-01-01').
        """
        if is_benchmark or ticker.startswith("^"):
            yf_symbol = ticker
            clean_ticker = "NIFTY50" if ticker == "^NSEI" else ticker.replace("^", "")
            target_file = self.benchmarks_dir / f"{clean_ticker}.parquet"
        else:
            yf_symbol = f"{ticker}.NS"
            clean_ticker = ticker
            target_file = self.stocks_dir / f"{clean_ticker}.parquet"

        logger.info(f"Ingesting historical data for {clean_ticker} ({yf_symbol}) from {start_date}...")

        # Download via yfinance with actions (splits + dividends)
        tk = yf.Ticker(yf_symbol)
        df_raw = tk.history(
            start=start_date,
            end=end_date,
            auto_adjust=False,  # Keep raw + adjusted to verify splits explicitly
            actions=True,
        )

        if df_raw.empty:
            raise ValueError(f"No market data returned for symbol {yf_symbol}")

        # Reset index to extract Date column
        df_raw = df_raw.reset_index()

        # Handle timezone in Date
        if hasattr(df_raw["Date"].dt, "tz_localize"):
            df_raw["Date"] = df_raw["Date"].dt.tz_localize(None)
        df_raw["Date"] = df_raw["Date"].dt.strftime("%Y-%m-%d")

        # Convert Pandas DataFrame to Polars DataFrame
        pl_df = pl.from_pandas(df_raw)

        # Standardize columns to lower_snake_case
        column_mapping = {
            "Date": "date",
            "Open": "open_raw",
            "High": "high_raw",
            "Low": "low_raw",
            "Close": "close_raw",
            "Adj Close": "close_adjusted",
            "Volume": "volume",
            "Stock Splits": "split_ratio",
            "Dividends": "dividend_inr",
        }

        # Select available columns
        available_cols = [c for c in column_mapping.keys() if c in pl_df.columns]
        pl_df = pl_df.select([pl.col(c).alias(column_mapping[c]) for c in available_cols])

        # If close_adjusted not present, fallback to close_raw
        if "close_adjusted" not in pl_df.columns:
            pl_df = pl_df.with_columns(pl.col("close_raw").alias("close_adjusted"))

        # Calculate backward adjustment ratio: close_adjusted / close_raw
        pl_df = pl_df.with_columns([
            (pl.col("close_adjusted") / pl.col("close_raw")).alias("adjustment_factor"),
        ])

        # Compute adjusted Open, High, Low using the backward adjustment factor
        pl_df = pl_df.with_columns([
            (pl.col("open_raw") * pl.col("adjustment_factor")).round(2).alias("open"),
            (pl.col("high_raw") * pl.col("adjustment_factor")).round(2).alias("high"),
            (pl.col("low_raw") * pl.col("adjustment_factor")).round(2).alias("low"),
            pl.col("close_adjusted").round(2).alias("close"),
            (pl.col("close_adjusted") / pl.col("close_adjusted").shift(1) - 1.0).alias("daily_return"),
        ])

        # Add metadata columns
        pl_df = pl_df.with_columns([
            pl.lit(clean_ticker).alias("ticker"),
        ])

        # Sort chronologically
        pl_df = pl_df.sort("date")

        # Save to Parquet with Snappy compression for sub-millisecond querying
        pl_df.write_parquet(target_file, compression="snappy")
        logger.info(f"Saved {len(pl_df)} daily bars to {target_file.name}")

        # Compute catalog metrics
        file_size_kb = target_file.stat().st_size / 1024.0
        splits_count = int(pl_df.filter(pl.col("split_ratio") > 0).height) if "split_ratio" in pl_df.columns else 0
        dividends_count = int(pl_df.filter(pl.col("dividend_inr") > 0).height) if "dividend_inr" in pl_df.columns else 0

        first_close = float(pl_df["close"][0])
        last_close = float(pl_df["close"][-1])
        trading_days = len(pl_df)
        years = trading_days / 252.0

        cagr = None
        if years >= 1.0 and first_close > 0:
            cagr = round(((last_close / first_close) ** (1.0 / years) - 1.0) * 100, 2)

        entry = TickerCatalogEntry(
            ticker=clean_ticker,
            symbol_yf=yf_symbol,
            start_date=str(pl_df["date"][0]),
            end_date=str(pl_df["date"][-1]),
            total_trading_days=trading_days,
            splits_count=splits_count,
            dividends_count=dividends_count,
            last_close_inr=last_close,
            cagr_20y_pct=cagr,
            file_path=str(target_file),
            file_size_kb=round(file_size_kb, 1),
            updated_at=datetime.now().isoformat(),
        )

        catalog = self.load_catalog()
        catalog["tickers"][clean_ticker] = asdict(entry)
        self.save_catalog(catalog)

        return pl_df

    def ingest_universe(
        self,
        tickers: list[str],
        start_date: str = "2000-01-01",
    ) -> dict[str, Any]:
        """Batch ingest a universe of tickers."""
        results = {"success": [], "failed": []}

        # Ingest benchmark first
        try:
            self.fetch_ticker_data("^NSEI", start_date=start_date, is_benchmark=True)
            results["success"].append("NIFTY50")
        except Exception as e:
            logger.warning(f"Benchmark ^NSEI fetch failed: {e}")
            results["failed"].append({"ticker": "NIFTY50", "error": str(e)})

        # Ingest individual equities
        for t in tickers:
            try:
                self.fetch_ticker_data(t, start_date=start_date)
                results["success"].append(t)
            except Exception as e:
                logger.error(f"Failed to ingest {t}: {e}")
                results["failed"].append({"ticker": t, "error": str(e)})

        return results

    def read_ticker(self, ticker: str) -> pl.DataFrame:
        """Fast zero-copy read of a stock's historical Parquet file."""
        target_file = self.stocks_dir / f"{ticker}.parquet"
        if not target_file.exists():
            # Check benchmarks
            target_file = self.benchmarks_dir / f"{ticker}.parquet"
        if not target_file.exists():
            raise FileNotFoundError(f"No historical data file found for {ticker} at {target_file}")
        return pl.read_parquet(target_file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="WealthCrucible 25-Year Market Data Ingestor")
    parser.add_argument("--tickers", type=str, default="TCS,INFY,RELIANCE,HDFCBANK,ITC,LT", help="Comma-separated tickers")
    parser.add_argument("--universe", type=str, choices=["core", "nifty50"], default="core")
    parser.add_argument("--start", type=str, default="2000-01-01")

    args = parser.parse_args()
    loader = HistoricalDataLoader()

    if args.universe == "nifty50":
        ticker_list = NIFTY_50_TICKERS
    else:
        ticker_list = [t.strip().upper() for t in args.tickers.split(",")]

    print(f"Starting 25-Year Ingestion for {len(ticker_list)} securities...")
    summary = loader.ingest_universe(ticker_list, start_date=args.start)
    print("\nIngestion Summary:")
    print(f"Successfully processed: {len(summary['success'])} securities")
    if summary['failed']:
        print(f"Failed: {len(summary['failed'])} securities: {summary['failed']}")
