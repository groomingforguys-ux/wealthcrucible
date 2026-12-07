"""Latest prices from parquet, with labeled fallbacks."""

from __future__ import annotations

import logging
from typing import Literal

import numpy as np

from src.backtest.basket_harness import load_close_series, resolve_ticker
from src.backtest.mf_peer import load_amfi_closes
from src.risk.covariance_engine import RollingCovarianceEngine

logger = logging.getLogger(__name__)

FALLBACK_PRICES: dict[str, float] = {
    "TCS": 3520.0,
    "TITAN": 3450.0,
    "SHRIRAMFIN": 3250.0,
    "BAJAJ-AUTO": 8900.0,
    "HINDALCO": 680.0,
    "BHARTIARTL": 1650.0,
    "ICICIBANK": 1280.0,
    "SUNPHARMA": 1820.0,
    "HDFCBANK": 1600.0,
    "ITC": 450.0,
    "HINDUNILVR": 2400.0,
    "RELIANCE": 2800.0,
    "LT": 3600.0,
    "KOTAKBANK": 1750.0,
    "BAJFINANCE": 7200.0,
    "TRENT": 5500.0,
    "TATAMOTORS": 700.0,
    "TMPV": 700.0,
    "HCLTECH": 1800.0,
    "ZOMATO": 250.0,
    "ETERNAL": 250.0,
    "DIXON": 15000.0,
    "BEL": 300.0,
    "TATAPOWER": 400.0,
    "PERSISTENT": 5500.0,
    "SUZLON": 60.0,
    "KAYNES": 4500.0,
    "HAL": 4500.0,
    "INDHOTEL": 750.0,
    "LIQUIDBEES": 1000.0,
    "GOLDBEES": 65.0,
    "NIFTYBEES": 275.0,
    "INFY": 1800.0,
}

PriceSource = Literal["PARQUET", "BHAVCOPY", "FALLBACK_PUBLISHED", "MIXED"]


def _latest_bhavcopy_close(ticker: str) -> float | None:
    """Return latest close from cached NSE Bhavcopy parquet files if available."""
    try:
        import polars as pl
        from src.config import get_settings

        bhav_dir = get_settings().raw_data_dir / "bhavcopy"
        if not bhav_dir.exists():
            return None
        files = sorted(bhav_dir.glob("bhavcopy_*.parquet"), reverse=True)
        for path in files[:5]:
            df = pl.read_parquet(path)
            if "ticker" not in df.columns or "close" not in df.columns:
                continue
            row = df.filter(pl.col("ticker") == ticker.upper())
            if row.height > 0:
                px = float(row["close"][0] or 0.0)
                if px > 0:
                    return px
    except Exception:
        return None
    return None


def latest_close(ticker: str) -> tuple[float, Literal["PARQUET", "BHAVCOPY", "FALLBACK_PUBLISHED"]]:
    resolved = resolve_ticker(ticker)
    bhav_px = _latest_bhavcopy_close(resolved)
    if bhav_px is not None and bhav_px > 0:
        return bhav_px, "BHAVCOPY"
    series = load_close_series(resolved)
    if not series and resolved.startswith("AMFI_"):
        try:
            series = load_amfi_closes(int(resolved.split("_", 1)[1]))
        except ValueError:
            series = {}
    if series:
        last_day = max(series)
        close = series[last_day][1]
        if close > 0:
            return float(close), "PARQUET"
    fallback = FALLBACK_PRICES.get(resolved) or FALLBACK_PRICES.get(ticker.upper())
    if fallback:
        return float(fallback), "FALLBACK_PUBLISHED"
    return 0.0, "FALLBACK_PUBLISHED"


def load_latest_prices(tickers: list[str]) -> tuple[dict[str, float], PriceSource]:
    prices: dict[str, float] = {}
    sources: set[str] = set()
    for ticker in tickers:
        px, src = latest_close(ticker)
        if px > 0:
            prices[resolve_ticker(ticker)] = px
            sources.add(src)
    if sources == {"PARQUET"}:
        return prices, "PARQUET"
    if sources == {"BHAVCOPY"}:
        return prices, "BHAVCOPY"
    if sources == {"FALLBACK_PUBLISHED"}:
        return prices, "FALLBACK_PUBLISHED"
    return prices, "MIXED"


def load_covariance(
    tickers: list[str],
    weights: dict[str, float],
) -> np.ndarray | None:
    if len(tickers) < 2:
        return None
    try:
        holdings = [
            {"ticker": t, "weight": float(weights.get(t, 0.0)) * 100.0 or (100.0 / len(tickers))}
            for t in tickers
        ]
        analytics = RollingCovarianceEngine().compute_risk_analytics(holdings)
        idx = {t.upper(): i for i, t in enumerate(analytics.tickers)}
        cov = np.array(analytics.covariance_matrix, dtype=float)
        n = len(tickers)
        sigma = np.eye(n, dtype=float)
        for i, ti in enumerate(tickers):
            for j, tj in enumerate(tickers):
                a = idx.get(ti.upper())
                b = idx.get(tj.upper())
                if a is not None and b is not None:
                    sigma[i, j] = cov[a, b]
        return sigma
    except Exception as exc:
        logger.info("[CRUCIBLE] Covariance unavailable (%s); solver uses identity.", exc)
        return None
