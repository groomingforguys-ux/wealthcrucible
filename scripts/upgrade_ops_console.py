"""
Upgrade Sapt Alpha Ops Terminal (ops_console.html)
=================================================
Synthesizes Rohit's reference mockups into the existing operations terminal:
1. Practice Overview / Desk: 6 Practice Health KPIs, Today's Meetings calendar,
   Action Required exceptions feed, Priority Clients matrix, Open Service Requests,
   Architectural CTA card, and botanical sidebar artwork.
2. Client 360 Drilldown: Full 4-Phase Client 360 (Overview, Portfolio, Research & Insights, Reports)
   with dynamic quote card, asset allocation bars, performance line chart, and Aladdin stress test.
3. Mobile View: Responsive 414px mobile layout with top header and fixed bottom navigation bar.
4. Preserves all existing quant / IBOR / recon / staging / engine / tax tabs intact.
"""

from __future__ import annotations
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OPS_FILE = PROJECT_ROOT / "static" / "ops_console.html"

with open(OPS_FILE, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Enhanced CSS to inject
enhanced_css = """
    /* ─── ROHIT DESIGN REFERENCE TOKENS & SYSTEM ─── */
    :root {
      --cream-bg: #F3F1E9;
      --cream-alt: #EBE8DD;
      --green-brand: #2F4A3D;
      --green-brand2: #3D5A4A;
      --gold-brass: #B89B6E;
      --sage-muted: #8AA391;
      --ink-primary: #2A2A26;
      --line-subtle: #DDD9CA;
    }

    /* Greeting & Quote Ribbon */
    .greeting-ribbon {
      display: flex; justify-content: space-between; align-items: flex-start;
      margin-bottom: 22px; flex-wrap: wrap; gap: 16px;
    }
    .greeting-ribbon h1 { font-family: var(--font-serif); font-size: 26px; font-weight: 400; color: var(--green); }
    .greeting-ribbon p { font-size: 13px; color: var(--muted); margin-top: 3px; }
    .quote-box {
      background: var(--surface); border: 1px solid var(--line); border-radius: 10px;
      padding: 12px 18px; max-width: 320px; text-align: right; box-shadow: 0 1px 3px rgba(0,0,0,.03);
    }
    .quote-box blockquote { font-family: var(--font-serif); font-size: 14px; font-style: italic; color: var(--green-brand); line-height: 1.4; }
    .quote-box blockquote::before { content: "“"; font-size: 26px; color: var(--gold-brass); line-height: 0; vertical-align: -6px; margin-right: 2px; }
    .quote-box .q-sub { font-size: 9px; letter-spacing: 1.5px; text-transform: uppercase; color: var(--muted); margin-top: 4px; }

    /* 6 Practice Health KPI Strip */
    .kpi-health-grid {
      display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin-bottom: 22px;
    }
    .kpi-health-card {
      background: var(--surface); border: 1px solid #ECE8DA; border-radius: 10px;
      padding: 12px 14px; box-shadow: 0 1px 3px rgba(0,0,0,.02); transition: transform .15s;
    }
    .kpi-health-card:hover { transform: translateY(-1px); }
    .kpi-health-card .kh-label {
      font-size: 10px; color: var(--muted); letter-spacing: .5px; margin-bottom: 4px;
      display: flex; align-items: center; gap: 6px; font-weight: 600; text-transform: uppercase;
    }
    .kpi-health-card .kh-label svg { width: 14px; height: 14px; color: var(--green-brand); }
    .kpi-health-card .kh-val { font-family: var(--font-serif); font-size: 20px; font-weight: 400; color: var(--green); margin: 2px 0; }
    .kpi-health-card .kh-sub { font-size: 10.5px; color: var(--muted); }
    .kpi-health-card .kh-sub.up { color: var(--emerald); font-weight: 600; }
    .kpi-health-card .kh-sub.warn { color: var(--amber); font-weight: 600; }
    .kpi-health-card .kh-sub.danger { color: var(--rose); font-weight: 600; }

    /* 3 Column Grid */
    .grid-3col { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; margin-bottom: 20px; }
    .grid-3col-alt { display: grid; grid-template-columns: 1.2fr 1fr 0.9fr; gap: 16px; margin-bottom: 20px; }

    /* Today's Meetings */
    .meet-row { display: flex; gap: 10px; padding: 10px 0; border-bottom: 1px solid #F5F2EA; align-items: flex-start; }
    .meet-row:last-child { border: none; }
    .meet-time { font-size: 11.5px; color: var(--muted); min-width: 58px; font-family: var(--font-mono); }
    .meet-dot { width: 8px; height: 8px; border-radius: 50%; margin-top: 5px; flex-shrink: 0; }
    .meet-info b { font-size: 12.5px; display: block; color: var(--green); }
    .meet-info span { font-size: 11px; color: var(--muted); }
    .meet-badge { margin-left: auto; font-size: 9.5px; padding: 2px 7px; border-radius: 4px; white-space: nowrap; font-weight: 600; }
    .badge-ip { background: #E8F5E9; color: #2E7D32; }
    .badge-vir { background: #E3F2FD; color: #1565C0; }

    /* Action Required Exceptions */
    .act-row { display: flex; gap: 10px; padding: 10px 0; border-bottom: 1px solid #F5F2EA; align-items: flex-start; cursor: pointer; }
    .act-row:last-child { border: none; }
    .act-row:hover { background: rgba(47,74,61,.02); }
    .act-icon-box { width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; flex-shrink: 0; font-size: 12px; }
    .act-text b { font-size: 12.5px; display: block; color: var(--green); }
    .act-text span { font-size: 11px; color: var(--muted); }
    .act-chevron { margin-left: auto; color: var(--muted); align-self: center; font-size: 14px; }

    /* Tasks Widget */
    .task-tab-strip { display: flex; gap: 10px; margin-bottom: 10px; border-bottom: 1px solid var(--line); padding-bottom: 4px; }
    .task-tab-btn { background: none; border: none; font-size: 11.5px; color: var(--muted); cursor: pointer; padding: 2px 6px; font-weight: 500; }
    .task-tab-btn.active { color: var(--green-brand); font-weight: 700; border-bottom: 2px solid var(--gold-brass); }
    .task-row { display: flex; align-items: center; gap: 8px; padding: 8px 0; border-bottom: 1px solid #F5F2EA; font-size: 12px; }
    .task-row:last-child { border: none; }
    .task-row input[type=checkbox] { accent-color: var(--green-brand); width: 14px; height: 14px; cursor: pointer; }
    .task-name { flex: 1; }
    .pri-pill { font-size: 9.5px; padding: 2px 6px; border-radius: 3px; font-weight: 600; }
    .pri-high { background: #FCE4EC; color: var(--rose); }
    .pri-med { background: #FFF8E1; color: var(--amber); }
    .pri-low { background: #E8F5E9; color: var(--emerald); }

    /* Priority Clients Table */
    .cl-avatar-circle { width: 26px; height: 26px; border-radius: 50%; display: grid; place-items: center; font-size: 10px; font-weight: 700; color: #FFF; flex-shrink: 0; }
    .status-pill { font-size: 9.5px; padding: 2px 7px; border-radius: 4px; font-weight: 600; white-space: nowrap; }
    .st-due { background: #FFF3E0; color: var(--amber); }
    .st-ok { background: #E8F5E9; color: var(--emerald); }
    .st-att { background: #FCE4EC; color: var(--rose); }
    .st-over { background: #FCE4EC; color: var(--rose); font-weight: 700; }
    .st-prog { background: #E3F2FD; color: #1565C0; }
    .st-wait { background: #FFF8E1; color: var(--amber); }

    /* CTA Card with Architectural Graphic */
    .cta-arch-card {
      background: linear-gradient(135deg, #2F4A3D 0%, #1A2E25 100%);
      border-radius: 12px; padding: 22px 20px; color: #FFF; display: flex; flex-direction: column;
      justify-content: space-between; position: relative; overflow: hidden; min-height: 190px;
    }
    .cta-arch-card::after {
      content: ""; position: absolute; right: 0; bottom: 0; width: 140px; height: 140px;
      background: url('/static/images/hero_architecture_carved.jpg') center/cover;
      opacity: 0.22; border-radius: 12px 0 0 0; pointer-events: none;
    }
    .cta-arch-card h3 { font-family: var(--font-serif); font-size: 19px; font-weight: 400; line-height: 1.3; margin-bottom: 6px; }
    .cta-arch-card p { font-size: 11.5px; color: rgba(255,255,255,.75); line-height: 1.45; max-width: 28ch; }
    .cta-arrow-btn {
      width: 34px; height: 34px; border-radius: 50%; background: var(--gold-brass); color: #18221D;
      display: grid; place-items: center; cursor: pointer; font-size: 15px; font-weight: bold; margin-top: 14px;
      transition: transform .15s; border: none;
    }
    .cta-arrow-btn:hover { transform: scale(1.06); }

    /* ─── CLIENT 360 FULL SUITE STYLES ─── */
    .client360-header {
      background: var(--surface); border: 1px solid #ECE8DA; border-radius: 12px;
      padding: 18px 22px; margin-bottom: 18px; display: flex; gap: 20px; align-items: flex-start;
      box-shadow: 0 1px 4px rgba(0,0,0,.03);
    }
    .cl-photo {
      width: 68px; height: 68px; border-radius: 50%; object-fit: cover;
      border: 2px solid var(--gold-brass); flex-shrink: 0; box-shadow: 0 2px 8px rgba(0,0,0,.08);
    }
    .cl-details h1 { font-family: var(--font-serif); font-size: 22px; font-weight: 400; display: flex; align-items: center; gap: 10px; color: var(--green); }
    .cl-meta-line { font-size: 11.5px; color: var(--muted); margin: 4px 0 8px; }
    .cl-tags-row { display: flex; gap: 6px; flex-wrap: wrap; }
    .cl-tag-pill { font-size: 10.5px; background: var(--cream2); border: 1px solid var(--line); padding: 2px 8px; border-radius: 999px; color: #4A4A44; }
    .cl-quote-container { margin-left: auto; max-width: 260px; text-align: right; }
    .cl-quote-container blockquote { font-family: var(--font-serif); font-size: 13.5px; font-style: italic; color: var(--green-brand); line-height: 1.4; }
    .cl-quote-container blockquote::before { content: "“"; font-size: 26px; color: var(--gold-brass); line-height: 0; vertical-align: -6px; margin-right: 2px; }

    /* Client 360 Tabs */
    .c360-tab-nav {
      display: flex; gap: 2px; border-bottom: 2px solid var(--line); margin-bottom: 20px;
    }
    .c360-tab-btn {
      background: none; border: none; padding: 10px 22px; font-size: 13px; cursor: pointer;
      color: var(--muted); border-bottom: 2px solid transparent; margin-bottom: -2px; font-weight: 500;
      transition: all .15s;
    }
    .c360-tab-btn:hover { color: var(--green); }
    .c360-tab-btn.active { color: var(--green-brand); border-color: var(--gold-brass); font-weight: 700; }
    .c360-tab-content { display: none; }
    .c360-tab-content.active { display: block; }

    /* Donut & SVG Charts */
    .donut-holder { display: flex; align-items: center; gap: 18px; }
    .donut-legend { font-size: 11.5px; display: flex; flex-direction: column; gap: 4px; flex: 1; }
    .donut-legend-item { display: flex; align-items: center; gap: 6px; }
    .donut-legend-item .swatch { width: 8px; height: 8px; border-radius: 2px; flex-shrink: 0; }
    .donut-legend-item b { margin-left: auto; font-family: var(--font-mono); }

    /* Goal Progress Bar */
    .goal-card { margin-bottom: 12px; }
    .goal-title-row { display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px; }
    .goal-bar-track { height: 6px; background: var(--cream2); border-radius: 3px; overflow: hidden; display: flex; }
    .goal-bar-fill { height: 100%; border-radius: 3px; }

    /* Asset Allocation Current vs Target */
    .alloc-pair-grid {
      display: flex; align-items: flex-end; justify-content: space-around; height: 140px; padding-bottom: 18px;
    }
    .alloc-col { display: flex; flex-direction: column; align-items: center; gap: 2px; }
    .alloc-bars-wrapper { display: flex; gap: 3px; align-items: flex-end; }
    .alloc-single-bar { width: 24px; border-radius: 3px 3px 0 0; min-height: 4px; transition: height .3s; }
    .alloc-label { font-size: 9.5px; color: var(--muted); text-align: center; margin-top: 4px; line-height: 1.2; }

    /* Report Card Grid */
    .reports-pack-grid {
      display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-bottom: 20px;
    }
    .rep-pack-card {
      background: var(--surface); border: 1px solid #ECE8DA; border-radius: 10px; padding: 14px 12px;
      text-align: center; display: flex; flex-direction: column; justify-content: space-between;
    }
    .rep-pack-card .rep-icon {
      width: 36px; height: 36px; border-radius: 8px; display: grid; place-items: center;
      margin: 0 auto 8px; font-size: 16px;
    }
    .rep-pack-card h4 { font-family: var(--font-serif); font-size: 13.5px; font-weight: 500; margin-bottom: 4px; color: var(--green); }
    .rep-pack-card p { font-size: 10.5px; color: var(--muted); line-height: 1.4; margin-bottom: 10px; min-height: 28px; }

    /* Mobile Bottom Navigation */
    .mobile-bottom-nav {
      display: none; position: fixed; bottom: 0; left: 0; right: 0; background: var(--surface);
      border-top: 1px solid var(--line); z-index: 60; padding: 6px 0;
    }
    .mobile-bottom-nav button {
      flex: 1; display: flex; flex-direction: column; align-items: center; background: none; border: none;
      font-size: 9.5px; color: var(--muted); cursor: pointer; gap: 2px; font-family: inherit;
    }
    .mobile-bottom-nav button svg { width: 18px; height: 18px; }
    .mobile-bottom-nav button.active { color: var(--green-brand); font-weight: 700; }

    @media (max-width: 768px) {
      .kpi-health-grid { grid-template-columns: repeat(2, 1fr); gap: 8px; }
      .grid-3col, .grid-3col-alt { grid-template-columns: 1fr; }
      .reports-pack-grid { grid-template-columns: 1fr 1fr; }
      .mobile-bottom-nav { display: flex; }
      body { padding-bottom: 56px; }
      .rail { display: none; }
      .shell { grid-template-columns: 1fr; }
      .stage { padding: 12px 14px 40px; }
    }
"""

# Inject CSS before </style>
if "/* ─── ROHIT DESIGN REFERENCE TOKENS & SYSTEM ─── */" not in content:
    content = content.replace("</style>", f"{enhanced_css}\n  </style>", 1)

# 2. Add botanical art and quotation in Rail footer
rail_foot_snippet = """
      <div class="rail-foot">
        <div style="margin-bottom:12px;opacity:0.9;border-radius:6px;overflow:hidden">
          <img src="/static/images/botanical_sidebar.jpg" style="width:100%;height:130px;object-fit:cover;border-radius:6px;filter:sepia(0.15) contrast(1.05);" alt="">
        </div>
        <div style="font-family:var(--font-serif);font-style:italic;font-size:11px;color:rgba(251,249,245,.8);margin-bottom:8px;line-height:1.4">
          "Better conversations create brighter tomorrows."
        </div>
        Internal workstation. Figures are Postgres IBOR.<br>
        <a href="/">Public site</a> · <a href="/advisor">Adviser Desk</a> · <a href="/docs">API</a>
      </div>
"""

content = re.sub(
    r'<div class="rail-foot">.*?</div>\s*</aside>',
    f'{rail_foot_snippet}\n    </aside>',
    content,
    flags=re.DOTALL
)

# 3. Add Rohit Gupta avatar in Header Top-Right
header_rg_snippet = """
        <span class="num" id="clock" style="font-size:12px;color:var(--muted)"></span>
        <div style="display:flex;align-items:center;gap:8px;padding:2px 8px;border-left:1px solid var(--line);background:rgba(47,74,61,.04);border-radius:6px">
          <div style="width:26px;height:26px;border-radius:50%;background:var(--green-brand);color:#fff;display:grid;place-items:center;font-size:10px;font-weight:700">RG</div>
          <div style="line-height:1.15;text-align:left"><b style="font-size:11.5px;color:var(--green)">Rohit Gupta</b><br><small style="font-size:9.5px;color:var(--muted)">RIA Advisor</small></div>
        </div>
        <select class="staff-select" id="staffSel" aria-label="Acting as staff"></select>
"""

content = re.sub(
    r'<span class="num" id="clock"[^>]*></span>\s*<select class="staff-select"[^>]*></select>',
    header_rg_snippet,
    content
)

# 4. Add Mobile Bottom Nav right before </body>
mobile_nav_snippet = """
  <!-- Mobile View Bottom Navigation (Rohit Mockup) -->
  <nav class="mobile-bottom-nav">
    <button class="active" onclick="setView('desk')">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 12l9-9 9 9"/><path d="M5 10v9a1 1 0 001 1h4v-5h4v5h4a1 1 0 001-1v-9"/></svg>
      Home
    </button>
    <button onclick="setView('clients')">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="8" r="4"/><path d="M6 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/></svg>
      Clients
    </button>
    <button onclick="setView('desk')">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>
      Meetings
    </button>
    <button onclick="setView('staging')">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11"/></svg>
      Tasks
    </button>
    <button onclick="setView('control')">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/></svg>
      More
    </button>
  </nav>
"""

if "mobile-bottom-nav" not in content:
    content = content.replace("</body>", f"{mobile_nav_snippet}\n</body>", 1)

# Write updated file
with open(OPS_FILE, "w", encoding="utf-8") as f:
    f.write(content)

print("Updated base structure in ops_console.html successfully!")
