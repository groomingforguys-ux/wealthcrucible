"""Exchange TRI Ingestor for NSE Equities, ETFs, REITs, and InvITs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable

import httpx
from sqlalchemy.orm import Session

from src.three_baskets.db_models import InstrumentORM, MarketPriceDailyORM


@dataclass(frozen=True)
class ExchangeDailyBar:
    isin: str
    trade_date: date
    raw_close: float
    distribution_cash: float = 0.0
    split_ratio: float = 1.0


def compute_adjusted_tri_price(
    prev_tri: float | None,
    prev_raw_close: float | None,
    raw_close: float,
    distribution_cash: float = 0.0,
    split_ratio: float = 1.0,
) -> float:
    """Compute distribution- and split-adjusted Total Return Index (TRI) price.

    TRI_t = TRI_{t-1} * ((P_t * split_ratio + distribution_cash) / P_{t-1})
    """
    if raw_close <= 0:
        raise ValueError(f"raw_close must be > 0, got {raw_close}")
    if split_ratio <= 0:
        raise ValueError(f"split_ratio must be > 0, got {split_ratio}")
    if distribution_cash < 0:
        raise ValueError(f"distribution_cash must be >= 0, got {distribution_cash}")

    if prev_tri is None or prev_raw_close is None or prev_raw_close <= 0:
        return round(raw_close, 6)

    total_return_factor = (raw_close * split_ratio + distribution_cash) / prev_raw_close
    return round(prev_tri * total_return_factor, 6)


def upsert_exchange_bars(
    db: Session,
    bars: Iterable[ExchangeDailyBar],
    *,
    source: str = "NSE_EXCHANGE",
) -> int:
    """Upsert daily NSE bars into market_prices_daily with distribution-adjusted TRI."""
    by_isin = {
        inst.isin: inst
        for inst in db.query(InstrumentORM)
        .filter(InstrumentORM.execution_rail == "DEMAT_EXCHANGE")
        .all()
    }
    sorted_bars = sorted(bars, key=lambda b: (b.isin, b.trade_date))
    upserted = 0

    for bar in sorted_bars:
        inst = by_isin.get(bar.isin)
        if inst is None:
            continue

        prev = (
            db.query(MarketPriceDailyORM)
            .filter(
                MarketPriceDailyORM.instrument_id == inst.id,
                MarketPriceDailyORM.trade_date < bar.trade_date,
            )
            .order_by(MarketPriceDailyORM.trade_date.desc())
            .first()
        )
        tri_price = compute_adjusted_tri_price(
            prev_tri=prev.adjusted_tri_price if prev else None,
            prev_raw_close=prev.raw_close if prev else None,
            raw_close=bar.raw_close,
            distribution_cash=bar.distribution_cash,
            split_ratio=bar.split_ratio,
        )

        existing = (
            db.query(MarketPriceDailyORM)
            .filter(
                MarketPriceDailyORM.instrument_id == inst.id,
                MarketPriceDailyORM.trade_date == bar.trade_date,
            )
            .first()
        )
        if existing is None:
            db.add(
                MarketPriceDailyORM(
                    instrument_id=inst.id,
                    trade_date=bar.trade_date,
                    raw_close=bar.raw_close,
                    distribution_cash=bar.distribution_cash,
                    split_ratio=bar.split_ratio,
                    adjusted_tri_price=tri_price,
                    source=source,
                )
            )
        else:
            existing.raw_close = bar.raw_close
            existing.distribution_cash = bar.distribution_cash
            existing.split_ratio = bar.split_ratio
            existing.adjusted_tri_price = tri_price
            existing.source = source
        upserted += 1

    db.commit()
    return upserted


def fetch_nse_equity_quote(symbol: str, *, timeout: float = 8.0) -> float | None:
    """Fetch latest close/LTP from NSE India quote endpoint (best-effort)."""
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
    }
    try:
        with httpx.Client(timeout=timeout, headers=headers, follow_redirects=True) as client:
            client.get("https://www.nseindia.com")
            resp = client.get(f"https://www.nseindia.com/api/quote-equity?symbol={symbol}")
            if resp.status_code == 200:
                data = resp.json()
                price = (data.get("priceInfo") or {}).get("lastPrice")
                if price and float(price) > 0:
                    return float(price)
    except Exception:
        return None
    return None
