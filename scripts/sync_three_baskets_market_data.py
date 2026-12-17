"""Daily & Historical Market Data Backfill CLI for the Unified 3-Basket Engine.

Fetches real historical & latest daily prices:
  - RTA_MF: `https://api.mfapi.in/mf/{amfi_code}` (historical) + `NAVAll.txt` (latest)
  - DEMAT_EXCHANGE: Yahoo Finance NSE `.NS` daily bars + dividends/splits -> `adjusted_tri_price`
Replaces any synthetic SEED rows for backfilled instruments so zero synthetic curves remain.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.three_baskets.db_models import (  # noqa: E402
    BasketORM,
    InstrumentORM,
    MarketPriceDailyORM,
    ThreeBasketsBase,
)
from src.three_baskets.engine.backtester import run_tri_backtest  # noqa: E402
from src.three_baskets.ingestion.amfi_nav import (  # noqa: E402
    AmfiNavRecord,
    ingest_amfi_daily_navs,
    upsert_amfi_nav_records,
)
from src.three_baskets.ingestion.exchange_tri import (  # noqa: E402
    ExchangeDailyBar,
    upsert_exchange_bars,
)
from src.three_baskets.models import BasketConstituentModel  # noqa: E402
from src.three_baskets.seed import seed_three_baskets_catalog  # noqa: E402


def backfill_mf_history(db: Session, lookback_days: int = 1095) -> int:
    cutoff = date.today() - timedelta(days=lookback_days)
    mf_insts = db.query(InstrumentORM).filter(InstrumentORM.execution_rail == "RTA_MF").all()
    total_upserted = 0

    with httpx.Client(timeout=20.0, follow_redirects=True) as client:
        for inst in mf_insts:
            if not inst.amfi_code:
                continue
            resp = client.get(f"https://api.mfapi.in/mf/{inst.amfi_code}")
            if resp.status_code != 200:
                print(f"  [WARN] mfapi.in returned {resp.status_code} for {inst.symbol} ({inst.amfi_code})")
                continue
            rows = (resp.json() or {}).get("data") or []
            records: list[AmfiNavRecord] = []
            for r in rows:
                try:
                    dt = datetime.strptime(r["date"].strip(), "%d-%m-%Y").date()
                    nav = float(r["nav"])
                except Exception:
                    continue
                if dt < cutoff or nav <= 0:
                    continue
                records.append(
                    AmfiNavRecord(
                        amfi_code=inst.amfi_code,
                        isin=inst.isin,
                        scheme_name=inst.name,
                        nav=nav,
                        nav_date=dt,
                    )
                )
            if records:
                db.query(MarketPriceDailyORM).filter(
                    MarketPriceDailyORM.instrument_id == inst.id,
                    MarketPriceDailyORM.source == "SEED",
                ).delete(synchronize_session=False)
                db.flush()
                count = upsert_amfi_nav_records(db, records, source="MFAPI_HIST")
                total_upserted += count
                print(f"  [MF] {inst.symbol} ({inst.isin}): {count} real NAV bars ({min(r.nav_date for r in records)} -> {max(r.nav_date for r in records)})")

    latest_count = ingest_amfi_daily_navs(db)
    print(f"  [AMFI NAVAll.txt] Upserted {latest_count} latest daily NAV records.")
    return total_upserted + latest_count


def backfill_exchange_history(db: Session, range_str: str = "3y") -> int:
    ex_insts = db.query(InstrumentORM).filter(InstrumentORM.execution_rail == "DEMAT_EXCHANGE").all()
    total_upserted = 0
    headers = {"User-Agent": "Mozilla/5.0"}

    with httpx.Client(timeout=20.0, headers=headers, follow_redirects=True) as client:
        for inst in ex_insts:
            ticker = f"{inst.symbol}.NS"
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range={range_str}&interval=1d&events=div,split"
            resp = client.get(url)
            if resp.status_code != 200:
                print(f"  [WARN] Yahoo Finance returned {resp.status_code} for {ticker}")
                continue
            chart = ((resp.json() or {}).get("chart") or {}).get("result") or []
            if not chart:
                print(f"  [WARN] Empty chart for {ticker}")
                continue

            res0 = chart[0]
            timestamps = res0.get("timestamp") or []
            closes = (((res0.get("indicators") or {}).get("quote") or [{}])[0]).get("close") or []
            events = res0.get("events") or {}

            div_by_date: dict[date, float] = {}
            for ev in (events.get("dividends") or {}).values():
                dt = datetime.fromtimestamp(ev["date"], tz=UTC).date()
                div_by_date[dt] = div_by_date.get(dt, 0.0) + float(ev.get("amount") or 0.0)

            split_by_date: dict[date, float] = {}
            for ev in (events.get("splits") or {}).values():
                dt = datetime.fromtimestamp(ev["date"], tz=UTC).date()
                num = float(ev.get("numerator") or 1.0)
                den = float(ev.get("denominator") or 1.0)
                if den > 0:
                    split_by_date[dt] = num / den

            bars: list[ExchangeDailyBar] = []
            seen_dates: set[date] = set()
            for ts, cl in zip(timestamps, closes):
                if cl is None or float(cl) <= 0:
                    continue
                dt = datetime.fromtimestamp(ts, tz=UTC).date()
                if dt in seen_dates:
                    continue
                seen_dates.add(dt)
                bars.append(
                    ExchangeDailyBar(
                        isin=inst.isin,
                        trade_date=dt,
                        raw_close=round(float(cl), 4),
                        distribution_cash=round(div_by_date.get(dt, 0.0), 4),
                        split_ratio=split_by_date.get(dt, 1.0),
                    )
                )

            if bars:
                db.query(MarketPriceDailyORM).filter(
                    MarketPriceDailyORM.instrument_id == inst.id,
                    MarketPriceDailyORM.source == "SEED",
                ).delete(synchronize_session=False)
                db.flush()
                count = upsert_exchange_bars(db, bars, source="NSE_YAHOO_TRI")
                total_upserted += count
                dist_count = sum(1 for b in bars if b.distribution_cash > 0)
                print(f"  [NSE] {inst.symbol} ({inst.isin}): {count} real bars ({bars[0].trade_date} -> {bars[-1].trade_date}), {dist_count} distribution events")

    return total_upserted


def print_backtest_summary(db: Session) -> None:
    print("\n=== Real TRI Backtest Verification ===")
    for slug in ("equity-core", "multi-asset-balanced", "mf-wealth-core", "mf-wealth-core-direct"):
        b = db.query(BasketORM).filter(BasketORM.slug == slug).first()
        if not b or not b.versions:
            continue
        ver = sorted(b.versions, key=lambda v: v.version_number, reverse=True)[0]
        c_models = [BasketConstituentModel.model_validate(c) for c in ver.constituents]
        price_series: dict[str, list[tuple[date, float, float]]] = {}
        for c in c_models:
            rows = (
                db.query(MarketPriceDailyORM)
                .filter(MarketPriceDailyORM.instrument_id == c.instrument_id)
                .order_by(MarketPriceDailyORM.trade_date.asc())
                .all()
            )
            price_series[c.instrument_id] = [
                (r.trade_date, float(r.raw_close), float(r.adjusted_tri_price)) for r in rows
            ]

        presets = list(b.preset_weights.keys()) if b.preset_weights else [None]
        for preset in presets:
            override = b.preset_weights.get(preset) if (preset and b.preset_weights) else None
            res = run_tri_backtest(c_models, price_series, target_override_bps=override)
            label = f"{slug} [{preset}]" if preset else slug
            print(
                f"  {label:38s} | {res.start_date} -> {res.end_date} | "
                f"CAGR={res.cagr_pct:6.2f}% | MaxDD={res.max_drawdown_pct:6.2f}% | "
                f"Vol={res.volatility_pct:5.2f}% | Sharpe={res.sharpe_ratio:4.2f} | Sortino={res.sortino_ratio:4.2f}"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync real AMFI & NSE TRI market data for 3-Basket Engine.")
    parser.add_argument(
        "--db-url",
        default="sqlite:///data/three_baskets.db",
        help="SQLAlchemy database URL (default: sqlite:///data/three_baskets.db)",
    )
    parser.add_argument("--range", default="3y", help="Yahoo Finance lookback range (default: 3y)")
    args = parser.parse_args()

    if args.db_url.startswith("sqlite:///"):
        db_path = Path(args.db_url.replace("sqlite:///", ""))
        db_path.parent.mkdir(parents=True, exist_ok=True)

    engine = create_engine(args.db_url)
    ThreeBasketsBase.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with SessionLocal() as db:
        seed_three_baskets_catalog(db, seed_prices=False)
        print("Backfilling RTA_MF historical NAVs & AMFI NAVAll.txt...")
        mf_count = backfill_mf_history(db)
        print("Backfilling DEMAT_EXCHANGE NSE daily bars & distributions...")
        ex_count = backfill_exchange_history(db, range_str=args.range)
        seed_remaining = db.query(MarketPriceDailyORM).filter(MarketPriceDailyORM.source == "SEED").count()
        print(f"\nSummary: MF bars={mf_count}, NSE bars={ex_count}, Remaining SEED rows={seed_remaining}")
        print_backtest_summary(db)


if __name__ == "__main__":
    main()
