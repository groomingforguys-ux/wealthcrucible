"""
Generate an interactive, standalone HTML Spreadsheet Viewer
===========================================================
Outputs:
- data/spreadsheet_viewer.html
- static/spreadsheet_viewer.html

Allows immediate browser preview of the entire Mutual Fund Master Suite
with real spreadsheet tabs, cell inspector, formula bar, search, and sorting.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
STATIC_DIR = PROJECT_ROOT / "static"

# 1. Load CSV 1: Master MF Database
mf_csv_path = DATA_DIR / "MUTUAL_FUND_DATABASE_MASTER.csv"
mf_rows = []
if mf_csv_path.exists():
    with open(mf_csv_path, "r", encoding="utf-8-sig") as f:
        mf_rows = list(csv.reader(f))

# 2. Load CSV 2: Anomaly Audit
audit_csv_path = DATA_DIR / "MF_RECONCILER_ANOMALY_AUDIT.csv"
audit_rows = []
if audit_csv_path.exists():
    with open(audit_csv_path, "r", encoding="utf-8-sig") as f:
        audit_rows = list(csv.reader(f))

# 3. Load Backtest Data for Sheet 3
bt_rows = [[
    "STRATEGY", "PERIOD", "YEARS", "INITIAL_CAPITAL_INR", "FINAL_NAV_INR",
    "TOTAL_RETURN_PCT", "CAGR_PCT", "ANNUALIZED_VOL_PCT", "SHARPE_RATIO",
    "SORTINO_RATIO", "CALMAR_RATIO", "MAX_DRAWDOWN_PCT", "MAX_DD_DAYS",
    "TOTAL_FRICTION_INR", "FRICTION_DRAG_PCT"
]]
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
                str(strat.get("years_simulated", "")),
                f"Rs. {strat.get('initial_capital_inr', 0):,}",
                f"Rs. {strat.get('final_nav_inr', 0):,}",
                f"{strat.get('total_return_pct', 0):.2f}%",
                f"{strat.get('cagr_pct', 0):.2f}%",
                f"{strat.get('annualized_vol_pct', 0):.2f}%",
                f"{strat.get('sharpe_ratio', 0):.2f}",
                f"{strat.get('sortino_ratio', 0):.2f}",
                f"{strat.get('calmar_ratio', 0):.2f}",
                f"{strat.get('max_drawdown_pct', 0):.2f}%",
                str(strat.get("max_dd_duration_days", "")),
                f"Rs. {strat.get('friction_inr', 0):,}",
                f"{strat.get('friction_drag_pct', 0):.2f}%",
            ])

sheets_data = {
    "Master Fund Database": {
        "headers": mf_rows[0] if mf_rows else [],
        "rows": mf_rows[1:] if mf_rows else [],
        "desc": "13 Core and Satellite Mutual Funds + Liquid Reserves with AMFI codes, SEBI categories, historical NAV records, and manager tenures."
    },
    "Reconciler Anomaly Audit": {
        "headers": audit_rows[0] if audit_rows else [],
        "rows": audit_rows[1:] if audit_rows else [],
        "desc": "Prioritized audit of NAV valuation timing lags, proxy imputation rules, illiquid prints, and depository ISIN cross-references."
    },
    "Backtest Strategies": {
        "headers": bt_rows[0] if bt_rows else [],
        "rows": bt_rows[1:] if bt_rows else [],
        "desc": "Comparative empirical backtest of Multi-Asset Mutual Fund Basket simulating Buy-and-Hold, Contrarian, and Momentum rebalance regimes."
    }
}

html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>WealthCrucible — Mutual Fund Master Suite Spreadsheet</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;1,6..72,400&family=Sora:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg-cream: #FAF8F5;
      --bg-card: #FFFFFF;
      --navy-900: #0B192C;
      --navy-800: #1A365D;
      --navy-700: #2A4365;
      --gold-600: #C5A880;
      --gold-700: #9A7B4F;
      --border-soft: #E5E0D8;
      --border-grid: #E8E4DD;
      --text-main: #1E293B;
      --text-muted: #64748B;
      --cell-stripe: #FDFCFA;
      --cell-hover: #F1EFEA;
      --cell-selected: #E8F0FE;
      --header-bg: #0B192C;
      --header-text: #FFFFFF;
      --accent-green: #15803D;
      --accent-amber: #B45309;
      --accent-coral: #B91C1C;
    }}

    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}

    body {{
      font-family: 'Sora', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      background-color: var(--bg-cream);
      color: var(--text-main);
      display: flex;
      flex-direction: column;
      height: 100vh;
      overflow: hidden;
      -webkit-font-smoothing: antialiased;
    }}

    /* Top Ribbon */
    .ribbon {{
      background: linear-gradient(135deg, var(--navy-900) 0%, var(--navy-800) 100%);
      color: #FFFFFF;
      padding: 12px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 1px solid rgba(197, 168, 128, 0.3);
      box-shadow: 0 2px 8px rgba(11, 25, 44, 0.08);
      flex-shrink: 0;
    }}

    .brand-title {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}

    .brand-badge {{
      background: rgba(197, 168, 128, 0.15);
      border: 1px solid var(--gold-600);
      color: var(--gold-600);
      font-size: 10px;
      text-transform: uppercase;
      letter-spacing: 1px;
      padding: 3px 8px;
      border-radius: 4px;
      font-weight: 600;
    }}

    .brand-title h1 {{
      font-family: 'Newsreader', Georgia, serif;
      font-size: 20px;
      font-weight: 500;
      letter-spacing: 0.2px;
    }}

    .ribbon-actions {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}

    .btn {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: rgba(255, 255, 255, 0.1);
      color: #FFFFFF;
      border: 1px solid rgba(255, 255, 255, 0.2);
      padding: 6px 14px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.15s ease;
      text-decoration: none;
    }}

    .btn:hover {{
      background: rgba(255, 255, 255, 0.2);
      border-color: rgba(255, 255, 255, 0.4);
      transform: translateY(-1px);
    }}

    .btn:active {{
      transform: scale(0.98);
    }}

    .btn-gold {{
      background: var(--gold-600);
      color: var(--navy-900);
      border-color: var(--gold-600);
      font-weight: 600;
    }}

    .btn-gold:hover {{
      background: #D4BA95;
      color: var(--navy-900);
    }}

    /* Formula & Filter Bar */
    .toolbar {{
      background: #FFFFFF;
      padding: 8px 24px;
      border-bottom: 1px solid var(--border-soft);
      display: flex;
      align-items: center;
      gap: 16px;
      flex-shrink: 0;
    }}

    .cell-address {{
      background: var(--bg-cream);
      border: 1px solid var(--border-soft);
      padding: 4px 10px;
      border-radius: 4px;
      font-size: 12px;
      font-weight: 600;
      color: var(--navy-800);
      min-width: 60px;
      text-align: center;
      font-variant-numeric: tabular-nums;
    }}

    .formula-bar {{
      flex: 1;
      background: #FFFFFF;
      border: 1px solid var(--border-soft);
      border-radius: 4px;
      padding: 5px 12px;
      font-size: 13px;
      color: var(--text-main);
      outline: none;
      font-family: inherit;
    }}

    .formula-bar:focus {{
      border-color: var(--navy-700);
    }}

    .search-box {{
      position: relative;
      width: 260px;
    }}

    .search-box input {{
      width: 100%;
      padding: 5px 12px 5px 30px;
      border: 1px solid var(--border-soft);
      border-radius: 4px;
      font-size: 12px;
      font-family: inherit;
      outline: none;
    }}

    .search-box input:focus {{
      border-color: var(--navy-700);
    }}

    .search-icon {{
      position: absolute;
      left: 10px;
      top: 50%;
      transform: translateY(-50%);
      color: var(--text-muted);
      font-size: 12px;
      pointer-events: none;
    }}

    /* Sheet Header Summary */
    .sheet-desc {{
      padding: 8px 24px;
      background: #F7F5F0;
      border-bottom: 1px solid var(--border-soft);
      font-size: 12px;
      color: var(--text-muted);
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-shrink: 0;
    }}

    .sheet-desc span b {{
      color: var(--navy-900);
    }}

    /* Main Grid Canvas */
    .grid-container {{
      flex: 1;
      overflow: auto;
      background: #FFFFFF;
      position: relative;
    }}

    table.spreadsheet {{
      border-collapse: collapse;
      table-layout: auto;
      width: max-content;
      min-width: 100%;
      font-size: 12px;
    }}

    /* Row header & Col header letters */
    th.col-letter {{
      background: #EDEAE4;
      color: #64748B;
      font-weight: 600;
      font-size: 10px;
      text-align: center;
      border: 1px solid var(--border-grid);
      height: 22px;
      padding: 0 4px;
      user-select: none;
      position: sticky;
      top: 0;
      z-index: 10;
    }}

    th.main-header {{
      background: var(--navy-900);
      color: #FFFFFF;
      font-weight: 600;
      text-align: left;
      border: 1px solid rgba(255, 255, 255, 0.15);
      padding: 10px 14px;
      white-space: nowrap;
      position: sticky;
      top: 22px;
      z-index: 10;
      user-select: none;
      cursor: pointer;
    }}

    th.main-header:hover {{
      background: var(--navy-800);
    }}

    td.row-number {{
      background: #EDEAE4;
      color: #64748B;
      font-weight: 600;
      font-size: 10px;
      text-align: center;
      border: 1px solid var(--border-grid);
      width: 40px;
      min-width: 40px;
      user-select: none;
      position: sticky;
      left: 0;
      z-index: 5;
      font-variant-numeric: tabular-nums;
    }}

    th.corner-cell {{
      position: sticky;
      left: 0;
      top: 0;
      z-index: 20;
      background: #E2DFD8;
      border: 1px solid var(--border-grid);
    }}

    th.corner-subcell {{
      position: sticky;
      left: 0;
      top: 22px;
      z-index: 20;
      background: var(--navy-900);
      border: 1px solid rgba(255, 255, 255, 0.2);
    }}

    td.cell {{
      border: 1px solid var(--border-grid);
      padding: 8px 14px;
      color: var(--text-main);
      white-space: nowrap;
      background: #FFFFFF;
      transition: background-color 0.1s ease;
      font-variant-numeric: tabular-nums;
    }}

    tr:nth-child(even) td.cell {{
      background: var(--cell-stripe);
    }}

    tr:hover td.cell {{
      background: var(--cell-hover) !important;
    }}

    td.cell.selected {{
      background: var(--cell-selected) !important;
      outline: 2px solid var(--navy-800);
      outline-offset: -2px;
    }}

    /* Badges */
    .badge {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 4px;
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }}

    .badge-liquid {{ background: #DCFCE7; color: #166534; }}
    .badge-watch {{ background: #FEF3C7; color: #92400E; }}
    .badge-thin {{ background: #FEE2E2; color: #991B1B; }}
    .badge-high {{ background: #FEE2E2; color: #991B1B; font-weight: 700; }}
    .badge-med {{ background: #FEF3C7; color: #92400E; }}
    .badge-low {{ background: #F3F4F6; color: #374151; }}

    /* Bottom Sheet Tabs */
    .tab-bar {{
      background: #EFECE6;
      border-top: 1px solid var(--border-soft);
      display: flex;
      align-items: stretch;
      padding: 0 16px;
      gap: 2px;
      flex-shrink: 0;
      height: 38px;
    }}

    .sheet-tab {{
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 0 20px;
      background: #E2DFD8;
      border: 1px solid var(--border-soft);
      border-bottom: none;
      border-radius: 6px 6px 0 0;
      font-size: 12px;
      font-weight: 500;
      color: var(--text-muted);
      cursor: pointer;
      user-select: none;
      transition: all 0.15s ease;
      margin-top: 4px;
    }}

    .sheet-tab:hover {{
      background: #F4F1EC;
      color: var(--text-main);
    }}

    .sheet-tab.active {{
      background: #FFFFFF;
      color: var(--navy-900);
      font-weight: 600;
      border-top: 3px solid var(--gold-600);
      margin-top: 1px;
      box-shadow: 0 -2px 6px rgba(0,0,0,0.04);
    }}

    .sheet-tab svg {{
      width: 14px;
      height: 14px;
      opacity: 0.7;
    }}

    .sheet-tab.active svg {{
      opacity: 1;
      stroke: var(--navy-800);
    }}

    /* Status Bar */
    .status-bar {{
      background: #E8E4DC;
      border-top: 1px solid #DCD7CE;
      padding: 4px 24px;
      display: flex;
      justify-content: space-between;
      font-size: 11px;
      color: #64748B;
      flex-shrink: 0;
      font-variant-numeric: tabular-nums;
    }}
  </style>
</head>
<body>

  <!-- Top Ribbon -->
  <header class="ribbon">
    <div class="brand-title">
      <span class="brand-badge">SEBI RA · AMFI MFD</span>
      <h1>WealthCrucible Mutual Fund Master Suite</h1>
    </div>
    <div class="ribbon-actions">
      <button class="btn btn-gold" onclick="downloadActiveCSV()">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
        Download CSV
      </button>
      <a class="btn" href="MUTUAL_FUND_MASTER_SUITE.xlsx" download="MUTUAL_FUND_MASTER_SUITE.xlsx">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
        Download .xlsx
      </a>
    </div>
  </header>

  <!-- Toolbar & Formula Bar -->
  <div class="toolbar">
    <div class="cell-address" id="selectedAddress">A1</div>
    <input type="text" class="formula-bar" id="formulaBar" readonly placeholder="Select a cell to view raw value...">
    <div class="search-box">
      <span class="search-icon">🔍</span>
      <input type="text" id="searchInput" placeholder="Filter rows..." oninput="filterRows()">
    </div>
  </div>

  <!-- Sheet Description -->
  <div class="sheet-desc">
    <span id="sheetDescText">Loading sheet...</span>
    <span id="rowCountText">15 rows · 17 columns</span>
  </div>

  <!-- Spreadsheet Grid -->
  <main class="grid-container" id="gridContainer">
    <table class="spreadsheet" id="spreadsheetTable">
      <!-- Generated via JS -->
    </table>
  </main>

  <!-- Bottom Sheet Tabs -->
  <footer class="tab-bar" id="tabBar">
    <!-- Generated via JS -->
  </footer>

  <!-- Status Bar -->
  <div class="status-bar">
    <span>Ready · Direct Demat Custody Transparency</span>
    <span id="statCalc">Sum: - | Avg: - | Count: 0</span>
  </div>

  <script>
    const SHEETS = {json.dumps(sheets_data, indent=2)};
    let activeSheetKey = "Master Fund Database";
    let activeCell = null;

    function colLetter(n) {{
      let s = "";
      while (n >= 0) {{
        s = String.fromCharCode((n % 26) + 65) + s;
        n = Math.floor(n / 26) - 1;
      }}
      return s;
    }}

    function initTabs() {{
      const tabBar = document.getElementById("tabBar");
      tabBar.innerHTML = "";
      Object.keys(SHEETS).forEach(key => {{
        const btn = document.createElement("div");
        btn.className = `sheet-tab ${{key === activeSheetKey ? "active" : ""}}`;
        btn.innerHTML = `
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
          ${{key}}
        `;
        btn.onclick = () => switchSheet(key);
        tabBar.appendChild(btn);
      }});
    }}

    function switchSheet(key) {{
      activeSheetKey = key;
      initTabs();
      document.getElementById("searchInput").value = "";
      renderGrid();
    }}

    function renderGrid() {{
      const sheet = SHEETS[activeSheetKey];
      const table = document.getElementById("spreadsheetTable");
      document.getElementById("sheetDescText").innerHTML = `<b>${{activeSheetKey}}</b>: ${{sheet.desc}}`;
      document.getElementById("rowCountText").innerText = `${{sheet.rows.length}} rows · ${{sheet.headers.length}} columns`;

      let html = "<thead>";
      // Top col letter headers
      html += "<tr><th class='col-letter corner-cell'></th>";
      sheet.headers.forEach((_, idx) => {{
        html += `<th class='col-letter'>${{colLetter(idx)}}</th>`;
      }});
      html += "</tr>";

      // Main descriptive headers
      html += "<tr><th class='main-header corner-subcell'>#</th>";
      sheet.headers.forEach((h, idx) => {{
        html += `<th class='main-header' onclick='sortTable(${{idx}})'>${{h}} ⇕</th>`;
      }});
      html += "</tr></thead><tbody>";

      // Data Rows
      sheet.rows.forEach((row, rIdx) => {{
        html += `<tr data-row-idx="${{rIdx}}">`;
        html += `<td class='row-number'>${{rIdx + 1}}</td>`;
        row.forEach((val, cIdx) => {{
          let cellHtml = val;
          if (val === "liquid") cellHtml = `<span class='badge badge-liquid'>Liquid</span>`;
          else if (val === "watch") cellHtml = `<span class='badge badge-watch'>Watch</span>`;
          else if (val === "thin") cellHtml = `<span class='badge badge-thin'>Thin</span>`;
          else if (val === "HIGH") cellHtml = `<span class='badge badge-high'>High</span>`;
          else if (val === "MEDIUM") cellHtml = `<span class='badge badge-med'>Medium</span>`;
          else if (val === "LOW") cellHtml = `<span class='badge badge-low'>Low</span>`;

          const cellCoord = `${{colLetter(cIdx)}}${{rIdx + 1}}`;
          html += `<td class='cell' data-coord='${{cellCoord}}' data-col='${{cIdx}}' data-val='${{encodeURIComponent(val)}}' onclick='selectCell(this)'>${{cellHtml}}</td>`;
        }});
        html += "</tr>";
      }});
      html += "</tbody>";

      table.innerHTML = html;
      selectFirstCell();
    }}

    function selectFirstCell() {{
      const first = document.querySelector("td.cell");
      if (first) selectCell(first);
    }}

    function selectCell(cell) {{
      if (activeCell) activeCell.classList.remove("selected");
      activeCell = cell;
      activeCell.classList.add("selected");

      const coord = cell.getAttribute("data-coord");
      const val = decodeURIComponent(cell.getAttribute("data-val") || "");
      document.getElementById("selectedAddress").innerText = coord;
      document.getElementById("formulaBar").value = val;
    }}

    function filterRows() {{
      const query = document.getElementById("searchInput").value.toLowerCase();
      const rows = document.querySelectorAll("#spreadsheetTable tbody tr");
      let visible = 0;
      rows.forEach(r => {{
        const text = r.innerText.toLowerCase();
        if (text.includes(query)) {{
          r.style.display = "";
          visible++;
        }} else {{
          r.style.display = "none";
        }}
      }});
      document.getElementById("rowCountText").innerText = `${{visible}} of ${{rows.length}} rows visible`;
    }}

    let sortAsc = true;
    function sortTable(colIdx) {{
      const sheet = SHEETS[activeSheetKey];
      sortAsc = !sortAsc;
      sheet.rows.sort((a, b) => {{
        let vA = a[colIdx] || "";
        let vB = b[colIdx] || "";
        let numA = parseFloat(vA.replace(/[^0-9.-]/g, ""));
        let numB = parseFloat(vB.replace(/[^0-9.-]/g, ""));
        if (!isNaN(numA) && !isNaN(numB)) {{
          return sortAsc ? numA - numB : numB - numA;
        }}
        return sortAsc ? vA.localeCompare(vB) : vB.localeCompare(vA);
      }});
      renderGrid();
    }}

    function downloadActiveCSV() {{
      const sheet = SHEETS[activeSheetKey];
      let csvContent = "data:text/csv;charset=utf-8," 
        + [sheet.headers, ...sheet.rows].map(e => e.map(x => `"${{x.replace(/"/g, '""')}}"`).join(",")).join("\\n");
      const encodedUri = encodeURI(csvContent);
      const link = document.createElement("a");
      link.setAttribute("href", encodedUri);
      link.setAttribute("download", `${{activeSheetKey.replace(/\\s+/g, "_")}}.csv`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    }}

    initTabs();
    renderGrid();
  </script>
</body>
</html>
"""

# Write HTML files
out_paths = [
    DATA_DIR / "spreadsheet_viewer.html",
    STATIC_DIR / "spreadsheet_viewer.html",
]

for p in out_paths:
    with open(p, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"Generated: {p} ({len(html_content)} bytes)")
