"""Tests for scripts/sync_master_sheet.py."""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from scripts.sync_master_sheet import (
    build_master_sheet_tables,
    export_dry_run_csvs,
    parse_udiff_bhavcopy_csvs,
)


def test_parse_udiff_bhavcopy_csv_filters_to_riit(tmp_path: Path) -> None:
    csv_file = tmp_path / "BhavCopy_NSE_CM_0_0_0_20261214_F_0000.csv"
    with csv_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["TradDt", "TckrSymb", "ClsPric", "PrevCls", "OpnPric"])
        writer.writerow(["2026-12-14", "RELIANCE", "1200.50", "1195.00", "1196.00"])
        writer.writerow(["2026-12-14", "RIIT", "112.40", "111.80", "112.00"])
        writer.writerow(["2026-12-14", "INFY", "1500.00", "1490.00", "1492.00"])

    parsed = parse_udiff_bhavcopy_csvs([tmp_path], {"RIIT"})
    assert list(parsed.keys()) == ["RIIT"]
    assert parsed["RIIT"][date(2026, 12, 14)] == (112.40, 111.80)
    assert "RELIANCE" not in parsed


def test_build_master_sheet_and_dry_run_export(tmp_path: Path) -> None:
    udiff_dir = tmp_path / "udiff"
    udiff_dir.mkdir()
    csv_file = udiff_dir / "BhavCopy_NSE_CM_0_0_0_20261214_F_0000.csv"
    with csv_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["TradDt", "TckrSymb", "ClsPric", "PrevCls"])
        writer.writerow(["2026-12-14", "RIIT", "112.40", "111.80"])

    latest_rows, matrix_rows, summary = build_master_sheet_tables(
        allow_remote=False,
        bhavcopy_dirs=[udiff_dir],
    )
    assert summary["instrument_count"] == 13
    assert len(latest_rows) == 14  # 1 header + 13 instruments
    riit_row = next(r for r in latest_rows[1:] if r[0] == "raajmarg_invit")
    assert riit_row[6] == "2026-12-14"
    assert riit_row[7] == 112.4

    # Verify Data_Coverage block is present in Historical_Matrix
    assert ["Data_Coverage"] in matrix_rows
    cov_idx = matrix_rows.index(["Data_Coverage"])
    assert len(matrix_rows) == cov_idx + 2 + 13

    out_dir = tmp_path / "out"
    latest_path, matrix_path = export_dry_run_csvs(latest_rows, matrix_rows, out_dir)
    assert latest_path.exists()
    assert matrix_path.exists()
