"""Standalone sync script for the `Sikka - Master Sheet` Google Sheet.

Reads the canonical 13 instruments from `specs/sikka_v1/baskets.json`:
  - 12 MF_AMFI mutual funds: loads local AMFI NAV parquets, with optional
    fallback to `https://portal.amfiindia.com/spages/NAVAll.txt` (latest EOD)
    and `https://api.mfapi.in/mf/{scheme_code}` (historical backfill).
  - 1 DEMAT_EXCHANGE instrument (RIIT): loads daily closes from local NSE UDiFF
    bhav copy CSVs (`BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv` with columns
    `TradDt`, `TckrSymb`, `ClsPric`, `PrevCls`) merged with local parquets.

Upserts two clean tabs (`Latest_Prices_NAV` and `Historical_Matrix` with a
`Data_Coverage` summary block) via `gspread`, or exports both locally as CSVs
under `--dry-run`.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

import polars as pl

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from specs.sikka_v1.schemas.canonical_baskets import CanonicalInstrument  # noqa: E402
from src.sikka_v1.canonical import load_canonical_baskets  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("sync_master_sheet")

MF_NAV_DIR = PROJECT_ROOT / "data" / "historical" / "benchmarks" / "mf"
BENCH_DIR = PROJECT_ROOT / "data" / "historical" / "benchmarks"
BHAVCOPY_DIR = PROJECT_ROOT / "data" / "raw" / "bhavcopy"
DEFAULT_DRY_RUN_DIR = PROJECT_ROOT / "data" / "output" / "master_sheet"

AMFI_NAVALL_URL = "https://portal.amfiindia.com/spages/NAVAll.txt"
MFAPI_URL = "https://api.mfapi.in/mf/{scheme_code}"


def fetch_amfi_navall_latest(target_codes: set[int]) -> dict[int, tuple[date, float]]:
    """Fetch latest EOD NAVs from AMFI NAVAll.txt filtered strictly to `target_codes`."""
    import requests

    resp = requests.get(AMFI_NAVALL_URL, timeout=30)
    resp.raise_for_status()
    results: dict[int, tuple[date, float]] = {}
    for line in resp.text.splitlines():
        parts = line.split(";")
        if len(parts) < 6:
            continue
        try:
            code = int(parts[0].strip())
        except ValueError:
            continue
        if code not in target_codes:
            continue
        try:
            nav = float(parts[4].strip())
            nav_date = datetime.strptime(parts[5].strip(), "%d-%b-%Y").date()
        except ValueError:
            continue
        if nav > 0:
            results[code] = (nav_date, nav)
    return results


def fetch_mfapi_history(scheme_code: int) -> list[tuple[date, float]]:
    """Fetch historical NAVs for a single AMFI scheme code from mfapi.in."""
    import requests

    resp = requests.get(MFAPI_URL.format(scheme_code=scheme_code), timeout=45)
    resp.raise_for_status()
    rows: list[tuple[date, float]] = []
    for entry in resp.json().get("data", []):
        try:
            d = datetime.strptime(entry["date"], "%d-%m-%Y").date()
            nav = float(entry["nav"])
            if nav > 0:
                rows.append((d, nav))
        except (KeyError, TypeError, ValueError):
            continue
    return rows


def load_mf_amfi_series(
    inst: CanonicalInstrument,
    *,
    allow_remote: bool = False,
    navall_cache: dict[int, tuple[date, float]] | None = None,
) -> tuple[dict[date, float], str]:
    """Load [date -> close] for an MF_AMFI instrument from local cache (+ optional remote)."""
    assert inst.amfi_code is not None
    series: dict[date, float] = {}
    source = "local_amfi_parquet"

    path = MF_NAV_DIR / f"{inst.amfi_code}.parquet"
    if path.exists():
        df = pl.read_parquet(path).select(
            pl.col("date").cast(pl.Utf8).str.to_date("%Y-%m-%d", strict=False).alias("date"),
            pl.col("close").cast(pl.Float64).alias("close"),
        ).drop_nulls()
        for row in df.iter_rows():
            if row[0] >= inst.inception_date and row[1] > 0:
                series[row[0]] = float(row[1])

    if allow_remote:
        if not series:
            try:
                for d, nav in fetch_mfapi_history(inst.amfi_code):
                    if d >= inst.inception_date:
                        series[d] = nav
                source = "mfapi_backfill"
            except Exception as exc:
                logger.warning("mfapi.in backfill failed for %s: %s", inst.amfi_code, exc)
        if navall_cache and inst.amfi_code in navall_cache:
            d_latest, nav_latest = navall_cache[inst.amfi_code]
            if d_latest >= inst.inception_date:
                series[d_latest] = nav_latest
                source = f"{source}+amfi_navall"

    return dict(sorted(series.items())), source


def parse_udiff_bhavcopy_csvs(
    bhavcopy_dirs: list[Path],
    target_symbols: set[str],
) -> dict[str, dict[date, tuple[float, float | None]]]:
    """
    Parse local NSE UDiFF bhav copy CSVs (`BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv`)
    for columns `TradDt`, `TckrSymb`, `ClsPric`, `PrevCls`, filtered strictly to
    `target_symbols`.
    """
    by_symbol: dict[str, dict[date, tuple[float, float | None]]] = {
        sym: {} for sym in target_symbols
    }
    csv_files: list[Path] = []
    for directory in bhavcopy_dirs:
        if directory.exists():
            csv_files.extend(sorted(directory.glob("BhavCopy_NSE_CM_0_0_0_*_F_0000.csv")))

    for csv_path in csv_files:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                sym = (row.get("TckrSymb") or "").strip().upper()
                if sym not in target_symbols:
                    continue
                trad_dt_raw = (row.get("TradDt") or "").strip()
                cls_raw = (row.get("ClsPric") or "").strip()
                prev_raw = (row.get("PrevCls") or "").strip()
                if not trad_dt_raw or not cls_raw:
                    continue
                try:
                    trad_dt = date.fromisoformat(trad_dt_raw[:10])
                    cls_pric = float(cls_raw)
                    prev_cls = float(prev_raw) if prev_raw else None
                except ValueError:
                    continue
                if cls_pric > 0:
                    by_symbol[sym][trad_dt] = (cls_pric, prev_cls)

    return by_symbol


def load_demat_series(
    inst: CanonicalInstrument,
    udiff_data: dict[str, dict[date, tuple[float, float | None]]],
) -> tuple[dict[date, float], float | None, str]:
    """Load [date -> close] for a DEMAT_EXCHANGE instrument (e.g. RIIT)."""
    assert inst.nse_symbol is not None
    sym = inst.nse_symbol.upper()
    series: dict[date, float] = {}
    prev_cls_hint: float | None = None
    sources: list[str] = []

    bench_path = BENCH_DIR / f"{sym}.parquet"
    if bench_path.exists():
        df = pl.read_parquet(bench_path).select(
            pl.col("date").cast(pl.Utf8).str.to_date("%Y-%m-%d", strict=False).alias("date"),
            pl.col("close").cast(pl.Float64).alias("close"),
        ).drop_nulls()
        for row in df.iter_rows():
            if row[0] >= inst.inception_date and row[1] > 0:
                series[row[0]] = float(row[1])
        if series:
            sources.append("local_benchmark_parquet")

    udiff_sym = udiff_data.get(sym, {})
    if udiff_sym:
        for d, (cls_pric, prev_cls) in sorted(udiff_sym.items()):
            if d >= inst.inception_date:
                series[d] = cls_pric
                prev_cls_hint = prev_cls
        sources.append("nse_udiff_bhavcopy_csv")

    return dict(sorted(series.items())), prev_cls_hint, "+".join(sources) or "unavailable"


def build_master_sheet_tables(
    *,
    allow_remote: bool = False,
    bhavcopy_dirs: list[Path] | None = None,
    fill_holidays: bool = False,
) -> tuple[list[list[Any]], list[list[Any]], dict[str, Any]]:
    """
    Build `Latest_Prices_NAV` and `Historical_Matrix` (with `Data_Coverage` block)
    as 2D row matrices ready for Google Sheets or CSV export.
    """
    contract = load_canonical_baskets()
    instruments = contract.instruments

    amfi_codes = {
        inst.amfi_code for inst in instruments if inst.rail == "MF_AMFI" and inst.amfi_code
    }
    demat_symbols = {
        inst.nse_symbol.upper()
        for inst in instruments
        if inst.rail == "DEMAT_EXCHANGE" and inst.nse_symbol
    }

    navall_cache: dict[int, tuple[date, float]] | None = None
    if allow_remote and amfi_codes:
        try:
            navall_cache = fetch_amfi_navall_latest(amfi_codes)
        except Exception as exc:
            logger.warning("AMFI NAVAll.txt fetch failed, continuing with local cache: %s", exc)

    search_dirs = bhavcopy_dirs or [BHAVCOPY_DIR, PROJECT_ROOT / "data" / "raw" / "udiff"]
    udiff_data = parse_udiff_bhavcopy_csvs(search_dirs, demat_symbols)

    series_by_id: dict[str, dict[date, float]] = {}
    prev_hint_by_id: dict[str, float | None] = {}
    source_by_id: dict[str, str] = {}
    all_dates: set[date] = set()

    for inst in instruments:
        if inst.rail == "MF_AMFI":
            s, src = load_mf_amfi_series(
                inst, allow_remote=allow_remote, navall_cache=navall_cache
            )
            prev_hint = None
        else:
            s, prev_hint, src = load_demat_series(inst, udiff_data)

        series_by_id[inst.id] = s
        prev_hint_by_id[inst.id] = prev_hint
        source_by_id[inst.id] = src
        all_dates.update(s.keys())

    # ── Tab 1: Latest_Prices_NAV ─────────────────────────────────────────────
    latest_rows: list[list[Any]] = [
        [
            "instrument_id",
            "name",
            "sleeve",
            "rail",
            "identifier",
            "tax_regime",
            "latest_date",
            "latest_nav_close",
            "prev_nav_close",
            "change_1d_pct",
            "source",
        ]
    ]
    for inst in instruments:
        s = series_by_id[inst.id]
        identifier = str(inst.amfi_code) if inst.amfi_code is not None else (inst.nse_symbol or "")
        if s:
            sorted_dates = sorted(s.keys())
            d_last = sorted_dates[-1]
            p_last = s[d_last]
            if len(sorted_dates) >= 2:
                p_prev = s[sorted_dates[-2]]
            else:
                p_prev = prev_hint_by_id[inst.id]
            chg_pct = ((p_last / p_prev) - 1.0) * 100.0 if (p_prev and p_prev > 0) else ""
            latest_rows.append(
                [
                    inst.id,
                    inst.name,
                    inst.sleeve,
                    inst.rail,
                    identifier,
                    inst.tax_regime,
                    d_last.isoformat(),
                    round(p_last, 4),
                    round(p_prev, 4) if p_prev is not None else "",
                    round(chg_pct, 4) if chg_pct != "" else "",
                    source_by_id[inst.id],
                ]
            )
        else:
            latest_rows.append(
                [
                    inst.id,
                    inst.name,
                    inst.sleeve,
                    inst.rail,
                    identifier,
                    inst.tax_regime,
                    "",
                    "",
                    "",
                    "",
                    source_by_id[inst.id],
                ]
            )

    # ── Tab 2: Historical_Matrix + Data_Coverage ─────────────────────────────
    inst_ids = [inst.id for inst in instruments]
    matrix_header = ["date", *inst_ids, "holiday_aligned_flags"]
    matrix_rows: list[list[Any]] = [matrix_header]

    sorted_calendar = sorted(all_dates)
    last_known: dict[str, float | None] = {inst_id: None for inst_id in inst_ids}
    first_obs: dict[str, date | None] = {
        inst_id: (min(series_by_id[inst_id]) if series_by_id[inst_id] else None)
        for inst_id in inst_ids
    }

    for d in sorted_calendar:
        row: list[Any] = [d.isoformat()]
        ffill_flags: list[str] = []
        for inst_id in inst_ids:
            val = series_by_id[inst_id].get(d)
            if val is not None:
                last_known[inst_id] = val
                row.append(round(val, 4))
            elif fill_holidays and first_obs[inst_id] is not None and d >= first_obs[inst_id] and last_known[inst_id] is not None:  # type: ignore[operator]
                row.append(round(last_known[inst_id], 4))  # type: ignore[arg-type]
                ffill_flags.append(inst_id)
            else:
                row.append("")
        row.append(",".join(ffill_flags))
        matrix_rows.append(row)

    # Append Data_Coverage summary block
    matrix_rows.append([])
    matrix_rows.append(["Data_Coverage"])
    matrix_rows.append(
        [
            "instrument_id",
            "identifier",
            "rail",
            "inception_date",
            "first_observed_date",
            "latest_observed_date",
            "row_count",
        ]
    )
    for inst in instruments:
        s = series_by_id[inst.id]
        identifier = str(inst.amfi_code) if inst.amfi_code is not None else (inst.nse_symbol or "")
        s_dates = sorted(s.keys())
        matrix_rows.append(
            [
                inst.id,
                identifier,
                inst.rail,
                inst.inception_date.isoformat(),
                s_dates[0].isoformat() if s_dates else "",
                s_dates[-1].isoformat() if s_dates else "",
                len(s),
            ]
        )

    summary = {
        "instrument_count": len(instruments),
        "calendar_days": len(sorted_calendar),
        "date_range": (
            f"{sorted_calendar[0].isoformat()} -> {sorted_calendar[-1].isoformat()}"
            if sorted_calendar
            else "empty"
        ),
        "riit_rows": len(series_by_id.get("raajmarg_invit", {})),
    }
    return latest_rows, matrix_rows, summary


def export_dry_run_csvs(
    latest_rows: list[list[Any]],
    matrix_rows: list[list[Any]],
    out_dir: Path,
) -> tuple[Path, Path]:
    """Write both tabs locally as CSVs for verification."""
    out_dir.mkdir(parents=True, exist_ok=True)
    latest_path = out_dir / "Latest_Prices_NAV.csv"
    matrix_path = out_dir / "Historical_Matrix.csv"

    for path, rows in ((latest_path, latest_rows), (matrix_path, matrix_rows)):
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerows(rows)

    return latest_path, matrix_path


def sync_to_google_sheets(
    latest_rows: list[list[Any]],
    matrix_rows: list[list[Any]],
    *,
    spreadsheet_id: str,
    service_account_json: str,
) -> None:
    """Upsert `Latest_Prices_NAV` and `Historical_Matrix` tabs using gspread."""
    import gspread

    sa_candidate = Path(service_account_json)
    if sa_candidate.exists() and sa_candidate.is_file():
        client = gspread.service_account(filename=str(sa_candidate))
    else:
        info = json.loads(service_account_json)
        client = gspread.service_account_from_dict(info)

    sh = client.open_by_key(spreadsheet_id)

    for tab_name, rows in (
        ("Latest_Prices_NAV", latest_rows),
        ("Historical_Matrix", matrix_rows),
    ):
        num_rows = max(len(rows), 1)
        num_cols = max((len(r) for r in rows), default=1)
        try:
            ws = sh.worksheet(tab_name)
            ws.clear()
            if ws.row_count < num_rows or ws.col_count < num_cols:
                ws.resize(rows=num_rows, cols=num_cols)
        except gspread.WorksheetNotFound:
            ws = sh.add_worksheet(title=tab_name, rows=num_rows, cols=num_cols)

        ws.update(values=rows, range_name="A1", value_input_option="USER_ENTERED")
        logger.info("Synced tab '%s': %d rows x %d cols", tab_name, len(rows), num_cols)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sync Sikka - Master Sheet with canonical 13-instrument AMFI NAVs & NSE UDiFF Bhav Copy closes."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Export Latest_Prices_NAV.csv and Historical_Matrix.csv locally instead of writing to Google Sheets.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_DRY_RUN_DIR,
        help="Output directory for --dry-run CSVs.",
    )
    parser.add_argument(
        "--bhavcopy-dir",
        type=Path,
        action="append",
        default=None,
        help="Directory containing NSE UDiFF BhavCopy CSVs (repeatable).",
    )
    parser.add_argument(
        "--fetch-remote",
        action="store_true",
        help="Fetch latest AMFI NAVAll.txt and missing mfapi.in history.",
    )
    parser.add_argument(
        "--fill-holidays",
        action="store_true",
        help="Forward-fill non-trading days and record flagged instruments in holiday_aligned_flags.",
    )
    args = parser.parse_args()

    latest_rows, matrix_rows, summary = build_master_sheet_tables(
        allow_remote=args.fetch_remote,
        bhavcopy_dirs=args.bhavcopy_dir,
        fill_holidays=args.fill_holidays,
    )
    logger.info(
        "Built master sheet tables: %d instruments, %d dates (%s), RIIT rows=%d",
        summary["instrument_count"],
        summary["calendar_days"],
        summary["date_range"],
        summary["riit_rows"],
    )

    if args.dry_run:
        latest_path, matrix_path = export_dry_run_csvs(latest_rows, matrix_rows, args.out_dir)
        logger.info("Dry-run CSVs written:\n  - %s\n  - %s", latest_path, matrix_path)
        return 0

    sa_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    sheet_id = os.getenv("SIKKA_MASTER_SHEET_ID", "").strip()
    if not sa_json or not sheet_id:
        logger.error(
            "Missing GOOGLE_SERVICE_ACCOUNT_JSON or SIKKA_MASTER_SHEET_ID environment variable. "
            "Use --dry-run to export CSVs locally."
        )
        return 1

    sync_to_google_sheets(
        latest_rows,
        matrix_rows,
        spreadsheet_id=sheet_id,
        service_account_json=sa_json,
    )
    logger.info("Successfully synced Sikka - Master Sheet (%s).", sheet_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
