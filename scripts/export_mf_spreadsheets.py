"""
Export Mutual Fund Master Database, Reconciler Anomaly Audit, & Backtest Suite
=============================================================================
Creates:
1. data/MUTUAL_FUND_DATABASE_MASTER.csv
2. data/MF_RECONCILER_ANOMALY_AUDIT.csv
3. data/MUTUAL_FUND_MASTER_SUITE.xlsx (Multi-sheet styled Excel workbook)

Fulfills the core action item agreed upon during the Oct 8, 2026 meeting:
- [Priyankit Raj]: Structure Mutual Fund Database into a shared spreadsheet
- Flag data issues so Sourav can formulate mathematical cleansing rules
"""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

# 1. Load published sample portfolio
sample_pub_file = DATA_DIR / "sample_portfolio_published.json"
with open(sample_pub_file, "r", encoding="utf-8") as f:
    pub = json.load(f)

shield_holdings = pub["baskets"]["SHIELD"]["holdings"]

# 2. Load historical benchmark fund details
shield_funds_file = DATA_DIR / "historical" / "benchmarks" / "shield_funds.json"
nav_stats = {}
if shield_funds_file.exists():
    with open(shield_funds_file, "r", encoding="utf-8") as f:
        sf_data = json.load(f)
        for code, fund in sf_data.get("funds", {}).items():
            nav_stats[code] = {
                "first_nav": fund.get("first_nav"),
                "last_nav": fund.get("last_nav"),
                "points": fund.get("points"),
            }

# 3. Prepare Master MF Database rows
mf_headers = [
    "TICKER",
    "AMFI_CODE",
    "SCHEME_NAME",
    "PLAN_TYPE",
    "SEBI_CATEGORY",
    "AMC_HOUSE",
    "MANDATE_ROLE",
    "TARGET_WEIGHT_PCT",
    "BENCHMARK",
    "LEAD_FUND_MANAGER",
    "FIRST_NAV_DATE",
    "LATEST_NAV",
    "HISTORICAL_DAYS",
    "LIQUIDITY",
    "TER_DIRECT_PCT",
    "EMPIRICAL_AUM_AND_METRICS",
    "REFERENCE_ID",
]

mf_rows = []
for h in shield_holdings:
    code_str = str(h.get("amfi_code") or "")
    stats = nav_stats.get(code_str, {})
    mf_rows.append([
        h.get("ticker", ""),
        h.get("amfi_code") or "N/A",
        h.get("name", ""),
        h.get("plan", "Direct Plan - Growth"),
        h.get("category", ""),
        h.get("house", ""),
        h.get("role", ""),
        f"{h.get('weight_pct', 0.0)}%",
        "Nifty 500 TRI" if "Flexi" in h.get("category", "") else (
            "Nifty Smallcap 250 TRI" if "Small" in h.get("category", "") else "Composite Benchmark"
        ),
        h.get("people", "").split(".")[0] if h.get("people") else "Investment Committee",
        stats.get("first_nav") or h.get("first_nav", "2013-05-24"),
        stats.get("last_nav") or "N/A",
        stats.get("points") or "3,000+",
        h.get("liquidity", "normal"),
        "0.45% - 0.75%",
        json.dumps(h.get("evidence_snapshot", {})) if isinstance(h.get("evidence_snapshot"), dict) else str(h.get("evidence_snapshot") or ""),
        h.get("reference_id", ""),
    ])

# Write Master MF CSV
mf_master_path = DATA_DIR / "MUTUAL_FUND_DATABASE_MASTER.csv"
with open(mf_master_path, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(mf_headers)
    for r in mf_rows:
        writer.writerow(r)

# 4. Prepare Reconciler Anomaly & Quality Audit rows
anomaly_headers = [
    "AUDIT_ID",
    "AMFI_CODE",
    "SCHEME_NAME",
    "DATA_SOURCE",
    "IDENTIFIED_DATA_ISSUE",
    "SEVERITY",
    "QUANT_CLEANSING_RULE_PROPOSED",
    "RESOLUTION_STATUS",
    "COMPLIANCE_REVIEW",
]

anomaly_rows = [
    [
        "REC-001",
        "122639",
        "Parag Parikh Flexi Cap Fund",
        "Daily MF Reconciler Dump",
        "Foreign equity sleeve (Alphabet, Meta, Microsoft) NAV valuation timing lag (US close vs IST 11pm cutoff)",
        "MEDIUM",
        "Apply T-1 US closing price conversion rule for overseas sleeve NAV audit",
        "PENDING QUANT REVIEW",
        "Flagged for quant rule specification",
    ],
    [
        "REC-002",
        "154043",
        "Abakkus Flexi Cap Fund",
        "Daily MF Reconciler Dump",
        "NFO launch late 2025: historical 5Y backtest series lacks pre-2025 NAV records",
        "HIGH",
        "Synthetic proxy imputation using underlying portfolio index factor weights",
        "PENDING QUANT REVIEW",
        "Flagged for mathematical proxy rule",
    ],
    [
        "REC-003",
        "154548",
        "Edelweiss Nifty REITs & Realty",
        "AMFI NAV Feed",
        "Low trading liquidity in underlying REIT lots causing intermittent stale NAV prints on illiquid days",
        "MEDIUM",
        "Last-traded-price fallback with 3-day stale filter",
        "PENDING QUANT REVIEW",
        "Flagged for rule specification",
    ],
    [
        "REC-004",
        "119788",
        "SBI Gold Fund",
        "AMFI Daily NAV",
        "Cash buffer drag divergence between FoF NAV and underlying Gold ETF bullion spot",
        "LOW",
        "Reconcile tracking difference threshold at max 25 bps",
        "PENDING QUANT REVIEW",
        "Flagged for threshold rule",
    ],
    [
        "REC-005",
        "N/A",
        "Raajmarg Infra InvIT",
        "Depository / BSE Feed",
        "Listed Infrastructure Investment Trust traded on BSE/NSE but missing from standard AMFI mutual fund reconciler feed",
        "HIGH",
        "Bifurcate InvIT into listed equities/bonds scraper rather than mutual fund API",
        "PENDING QUANT REVIEW",
        "Bifurcation agreed in strategy review",
    ],
    [
        "REC-006",
        "ALL",
        "13 Core Schemes",
        "Consolidated CAS / Depository",
        "ISIN to AMFI Code mapping discrepancy across brokers (Zerodha vs Dhan vs Angel One)",
        "HIGH",
        "Build immutable cross-reference lookup table matching ISIN (INF...) to AMFI Code",
        "PENDING QUANT REVIEW",
        "Master mapping verified in database",
    ],
]

# Write Anomaly CSV
anomaly_path = DATA_DIR / "MF_RECONCILER_ANOMALY_AUDIT.csv"
with open(anomaly_path, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(anomaly_headers)
    for r in anomaly_rows:
        writer.writerow(r)

# 5. Load Backtest Results for Sheet 3
bt_headers = [
    "STRATEGY",
    "PERIOD",
    "YEARS",
    "INITIAL_CAPITAL_INR",
    "FINAL_NAV_INR",
    "TOTAL_RETURN_PCT",
    "CAGR_PCT",
    "ANNUALIZED_VOL_PCT",
    "SHARPE_RATIO",
    "SORTINO_RATIO",
    "CALMAR_RATIO",
    "MAX_DRAWDOWN_PCT",
    "MAX_DD_DAYS",
    "TOTAL_FRICTION_INR",
    "FRICTION_DRAG_PCT",
]
bt_rows = []
bt_file = PROJECT_ROOT / "scripts" / "sourav_mf_backtest_results.json"
if bt_file.exists():
    with open(bt_file, "r", encoding="utf-8") as f:
        bt_data = json.load(f)
    for key, label in [
        ("buy_and_hold", "Buy & Hold (Zero Rebalance)"),
        ("contrarian_rebalance", "Annual Contrarian Rebalance"),
        ("momentum_rebalance", "Momentum Weighted Rebalance"),
    ]:
        strat = bt_data.get(key, {})
        if strat:
            bt_rows.append([
                label,
                strat.get("period", ""),
                strat.get("years_simulated", ""),
                f"Rs. {strat.get('initial_capital_inr', 0):,}",
                f"Rs. {strat.get('final_nav_inr', 0):,}",
                f"{strat.get('total_return_pct', 0):.2f}%",
                f"{strat.get('cagr_pct', 0):.2f}%",
                f"{strat.get('annualized_vol_pct', 0):.2f}%",
                f"{strat.get('sharpe_ratio', 0):.2f}",
                f"{strat.get('sortino_ratio', 0):.2f}",
                f"{strat.get('calmar_ratio', 0):.2f}",
                f"{strat.get('max_drawdown_pct', 0):.2f}%",
                strat.get("max_dd_duration_days", ""),
                f"Rs. {strat.get('friction_inr', 0):,}",
                f"{strat.get('friction_drag_pct', 0):.2f}%",
            ])

# 6. Generate Multi-Sheet Excel Workbook if openpyxl is installed
excel_path = DATA_DIR / "MUTUAL_FUND_MASTER_SUITE.xlsx"
if HAS_OPENPYXL:
    wb = openpyxl.Workbook()
    # Remove default sheet
    wb.remove(wb.active)

    # Styles
    navy_fill = PatternFill(start_color="0B192C", end_color="0B192C", fill_type="solid")
    header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    cell_font = Font(name="Segoe UI", size=10, color="1E293B")
    border_thin = Side(border_style="thin", color="CBD5E1")
    grid_border = Border(top=border_thin, left=border_thin, right=border_thin, bottom=border_thin)
    stripe_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")

    def build_sheet(title, headers, rows):
        ws = wb.create_sheet(title=title)
        ws.views.sheetView[0].showGridLines = True
        
        # Header Row
        ws.append(headers)
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = navy_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = grid_border
        ws.row_dimensions[1].height = 28

        # Data Rows
        for r_idx, row_data in enumerate(rows, start=2):
            ws.append(row_data)
            ws.row_dimensions[r_idx].height = 22
            is_stripe = (r_idx % 2 == 0)
            for c_idx in range(1, len(row_data) + 1):
                cell = ws.cell(row=r_idx, column=c_idx)
                cell.font = cell_font
                cell.border = grid_border
                cell.alignment = Alignment(vertical="center")
                if is_stripe:
                    cell.fill = stripe_fill

        # Auto-adjust column widths
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                val = str(cell.value or "")
                # truncate extreme strings for width calc
                if len(val) > 60:
                    val = val[:60]
                if len(val) > max_len:
                    max_len = len(val)
            ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

    build_sheet("Master Fund Database", mf_headers, mf_rows)
    build_sheet("Reconciler Anomaly Audit", anomaly_headers, anomaly_rows)
    if bt_rows:
        build_sheet("Backtest Strategies", bt_headers, bt_rows)

    try:
        wb.save(excel_path)
    except PermissionError:
        alt_path = DATA_DIR / "MUTUAL_FUND_MASTER_SUITE_UPDATED.xlsx"
        wb.save(alt_path)
        print(f"Notice: {excel_path.name} is currently open in Excel. Saved clean copy to {alt_path.name}")

print("Export completed successfully!")
print(f"1. CSV Master: {mf_master_path} ({os.path.getsize(mf_master_path)} bytes)")
print(f"2. CSV Audit:  {anomaly_path} ({os.path.getsize(anomaly_path)} bytes)")
if excel_path.exists():
    print(f"3. Excel Suite:{excel_path} ({os.path.getsize(excel_path)} bytes)")
