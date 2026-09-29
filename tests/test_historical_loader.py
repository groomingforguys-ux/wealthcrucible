"""
Unit Tests for 25-Year Historical Market Data Ingestion
"""

from __future__ import annotations

from pathlib import Path
import polars as pl
import pytest
from src.ingestion.historical_loader import HistoricalDataLoader


def test_historical_catalog_and_parquet_integrity():
    """Verify that ingested Parquet files exist and follow strict schema."""
    loader = HistoricalDataLoader()
    catalog = loader.load_catalog()

    assert "tickers" in catalog
    assert len(catalog["tickers"]) > 0

    # Test TCS file schema and integrity
    if "TCS" in catalog["tickers"]:
        df = loader.read_ticker("TCS")
        assert len(df) > 5000  # Multi-decade depth
        
        # Verify required institutional schema
        required_cols = ["date", "open", "high", "low", "close", "volume", "daily_return"]
        for col in required_cols:
            assert col in df.columns

        # Verify no negative prices or corrupt values
        assert (df["close"] <= 0).sum() == 0
        assert (df["high"] < df["low"]).sum() == 0


def test_historical_loader_benchmark_read():
    """Verify reading benchmark index data."""
    loader = HistoricalDataLoader()
    catalog = loader.load_catalog()
    if "NIFTY50" in catalog["tickers"]:
        df_bench = loader.read_ticker("NIFTY50")
        assert len(df_bench) > 4000
        assert "close" in df_bench.columns
