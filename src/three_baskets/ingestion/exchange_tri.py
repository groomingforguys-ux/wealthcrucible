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


def ingest_nse_daily_prices(
    db: Session,
    *,
    target_date: date | None = None,
) -> dict[str, object]:
    """Resilient daily sync for all DEMAT_EXCHANGE stocks, ETFs, REITs, and InvITs.

    Tier 1: Official NSE CM Bhavcopy bulk feed via src.ingestion.nse_bhavcopy.download_bhavcopy
    Tier 2: NSE India live equity quote API fallback for any missing symbols or intraday runs
    """
    from datetime import timedelta

    as_of = target_date or date.today()
    ex_insts = (
        db.query(InstrumentORM)
        .filter(InstrumentORM.execution_rail == "DEMAT_EXCHANGE")
        .all()
    )
    if not ex_insts:
        return {
            "instruments_total": 0,
            "instruments_updated": 0,
            "bars_written": 0,
            "source_counts": {},
            "errors": [],
            "as_of_date": as_of.isoformat(),
        }

    errors: list[str] = []
    source_counts: dict[str, int] = {}
    bars_by_source: dict[str, list[ExchangeDailyBar]] = {
        "NSE_BHAVCOPY": [],
        "NSE_LIVE_QUOTE": [],
    }

    # Tier 1: Official NSE CM Bhavcopy bulk download (try today, then previous 2 weekdays)
    bhav_by_symbol: dict[str, float] = {}
    bhav_date = as_of
    try:
        from src.ingestion.nse_bhavcopy import download_bhavcopy

        for lookback in range(0, 4):
            cand_date = as_of - timedelta(days=lookback)
            if cand_date.weekday() >= 5:
                continue
            try:
                df = download_bhavcopy(cand_date)
                if df is not None and len(df) > 0:
                    for row in df.iter_rows(named=True):
                        sym = str(row.get("ticker") or "").strip().upper()
                        cls_px = float(row.get("close") or 0.0)
                        if sym and cls_px > 0:
                            bhav_by_symbol[sym] = cls_px
                    if bhav_by_symbol:
                        bhav_date = cand_date
                        break
            except Exception as exc:
                if lookback == 0:
                    errors.append(f"NSE Bhavcopy ({cand_date}): {exc}")
    except Exception as exc:
        errors.append(f"NSE Bhavcopy loader unavailable: {exc}")

    missing_after_bhav: list[InstrumentORM] = []
    for inst in ex_insts:
        sym_key = (inst.symbol or "").strip().upper()
        px = bhav_by_symbol.get(sym_key)
        if px and px > 0:
            bars_by_source["NSE_BHAVCOPY"].append(
                ExchangeDailyBar(isin=inst.isin, trade_date=bhav_date, raw_close=px)
            )
        else:
            missing_after_bhav.append(inst)

    # Tier 2: NSE Live Quote API fallback for any symbols not in Bhavcopy (e.g., ETFs/REITs/intraday)
    for inst in missing_after_bhav:
        live_px = fetch_nse_equity_quote(inst.symbol, timeout=4.0)
        if live_px and live_px > 0:
            bars_by_source["NSE_LIVE_QUOTE"].append(
                ExchangeDailyBar(isin=inst.isin, trade_date=as_of, raw_close=live_px)
            )
        else:
            errors.append(f"{inst.symbol}: unavailable from Bhavcopy and NSE quote API")

    total_written = 0
    for src_name, bars in bars_by_source.items():
        if bars:
            written = upsert_exchange_bars(db, bars, source=src_name)
            source_counts[src_name] = written
            total_written += written

    return {
        "instruments_total": len(ex_insts),
        "instruments_updated": total_written,
        "bars_written": total_written,
        "source_counts": source_counts,
        "errors": errors,
        "as_of_date": bhav_date.isoformat(),
    }
