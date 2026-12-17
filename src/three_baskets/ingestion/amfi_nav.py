"""AMFI Daily NAV Ingestor for Mutual Funds (strictly matched by ISIN)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Iterable

import httpx
from sqlalchemy.orm import Session

from src.three_baskets.db_models import InstrumentORM, MarketPriceDailyORM

AMFI_NAV_URL = "https://www.amfiindia.com/spages/NAVAll.txt"


@dataclass(frozen=True)
class AmfiNavRecord:
    amfi_code: int
    isin: str
    scheme_name: str
    nav: float
    nav_date: date


def _parse_amfi_date(raw: str) -> date | None:
    for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(raw.strip(), fmt).date()
        except ValueError:
            continue
    return None


def parse_amfi_nav_text(payload: str, target_isins: set[str] | None = None) -> list[AmfiNavRecord]:
    """Parse official AMFI NAVAll.txt semicolon-delimited feed, matching strictly by ISIN."""
    records: list[AmfiNavRecord] = []
    for line in payload.splitlines():
        if ";" not in line:
            continue
        parts = [p.strip() for p in line.split(";")]
        if len(parts) < 6:
            continue
        code_raw, isin_growth, isin_reinv, scheme_name = parts[:4]
        nav_raw, date_raw = parts[-2], parts[-1]
        if not code_raw.isdigit():
            continue
        try:
            nav_val = float(nav_raw)
        except ValueError:
            continue
        if nav_val <= 0:
            continue
        parsed_date = _parse_amfi_date(date_raw)
        if parsed_date is None:
            continue

        for candidate_isin in (isin_growth, isin_reinv):
            if not candidate_isin or candidate_isin == "-":
                continue
            if target_isins is not None and candidate_isin not in target_isins:
                continue
            records.append(
                AmfiNavRecord(
                    amfi_code=int(code_raw),
                    isin=candidate_isin,
                    scheme_name=scheme_name,
                    nav=nav_val,
                    nav_date=parsed_date,
                )
            )
    return records


def upsert_amfi_nav_records(
    db: Session,
    records: Iterable[AmfiNavRecord],
    *,
    source: str = "AMFI_NAV",
) -> int:
    """Upsert AMFI NAVs into market_prices_daily matched strictly by ISIN."""
    by_isin = {
        inst.isin: inst
        for inst in db.query(InstrumentORM)
        .filter(InstrumentORM.execution_rail == "RTA_MF")
        .all()
    }
    upserted = 0
    for rec in records:
        inst = by_isin.get(rec.isin)
        if inst is None:
            continue
        existing = (
            db.query(MarketPriceDailyORM)
            .filter(
                MarketPriceDailyORM.instrument_id == inst.id,
                MarketPriceDailyORM.trade_date == rec.nav_date,
            )
            .first()
        )
        if existing is None:
            db.add(
                MarketPriceDailyORM(
                    instrument_id=inst.id,
                    trade_date=rec.nav_date,
                    raw_close=rec.nav,
                    distribution_cash=0.0,
                    split_ratio=1.0,
                    adjusted_tri_price=rec.nav,
                    source=source,
                )
            )
        else:
            existing.raw_close = rec.nav
            existing.adjusted_tri_price = rec.nav
            existing.source = source
        upserted += 1

    db.commit()
    return upserted


def ingest_amfi_daily_navs(db: Session, *, timeout: float = 15.0) -> int:
    """Fetch official AMFI NAVAll.txt (with mfapi.in fallback) and upsert matching ISINs."""
    mf_instruments = (
        db.query(InstrumentORM)
        .filter(InstrumentORM.execution_rail == "RTA_MF")
        .all()
    )
    target_isins = {i.isin for i in mf_instruments}
    if not target_isins:
        return 0

    try:
        resp = httpx.get(AMFI_NAV_URL, timeout=timeout, follow_redirects=True)
        resp.raise_for_status()
        records = parse_amfi_nav_text(resp.text, target_isins=target_isins)
        if records:
            return upsert_amfi_nav_records(db, records, source="AMFI_NAV")
    except Exception:
        pass

    # Fallback: mfapi.in by amfi_code
    fallback_records: list[AmfiNavRecord] = []
    for inst in mf_instruments:
        if not inst.amfi_code:
            continue
        try:
            r = httpx.get(f"https://api.mfapi.in/mf/{inst.amfi_code}/latest", timeout=8.0)
            if r.status_code != 200:
                continue
            data = (r.json() or {}).get("data") or []
            if not data:
                continue
            latest = data[0]
            nav_val = float(latest["nav"])
            nav_dt = _parse_amfi_date(latest["date"])
            if nav_val > 0 and nav_dt is not None:
                fallback_records.append(
                    AmfiNavRecord(
                        amfi_code=inst.amfi_code,
                        isin=inst.isin,
                        scheme_name=inst.name,
                        nav=nav_val,
                        nav_date=nav_dt,
                    )
                )
        except Exception:
            continue

    return upsert_amfi_nav_records(db, fallback_records, source="MFAPI_FALLBACK")
