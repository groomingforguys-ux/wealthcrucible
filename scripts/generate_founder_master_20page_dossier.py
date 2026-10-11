"""
Crucible Technologies Private Limited
Master 20-Page Executive Dynamic Partnership & Deliverables Dossier (V2 - Ultra-Dense)
========================================================================================
Institutional, agency-tier, exactly 20-page visual master counter-dossier.
Completely fills every single page from top to bottom (content_y >= 745pt out of 808pt),
leaving ZERO empty bottom halves. Bold, large typography, high-impact hero KPI metric cards,
rich vector diagrams, segmented status bars, exhaustive tables, and interactive navigation anchors.
"""

import os
import sys
import shutil
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfgen import canvas
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Group, Polygon, Circle

# Force UTF-8 on Windows
if sys.stdout.encoding != "utf-8":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


PAGE_BOOKMARK_TITLES = {
    1: "Executive Directive & Master Mandate",
    2: "Strategic Forensic Counter-Audit of Dial Model",
    3: "Promoter Statutory Ordinary Majority Mechanics",
    4: "100% Dynamic Contributor Performance Pool",
    5: "3 Independent Tranches & Clean-Slate Scoring",
    6: "Tranche 1: Pre-Launch Commercial Pilot",
    7: "Tranche 2: Mandatory Full-Time Commitment Gate",
    8: "Tranche 3: Institutional Revenue & Scale Gate",
    9: "The 4-Pillar Objective Evaluation Engine",
    10: "Pillar 1: Distribution & Client Traction (40 Pts)",
    11: "Pillar 2: Commitment & Execution Logs (30 Pts)",
    12: "Pillar 3: Quantitative Architecture & IP (20 Pts)",
    13: "Pillar 4: Scale & Capital Efficiency (10 Pts)",
    14: "Mathematical Scoring Engine & Worked Scenarios",
    15: "Dual-Track Pathway: Equity vs Cash Origination",
    16: "Financial Projections & Cash BD Economics",
    17: "Fiduciary Safeguards & Regulatory Compliance",
    18: "Corporate Governance & Board Reserved Matters",
    19: "Operational Execution 90-Day Sprint Plan",
    20: "Statutory Execution Protocol & Counter-Signature"
}


class SovereignNumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute and display total page count.
    Renders refined running headers, dual-tone accent rules, footers,
    and interactive PDF outline bookmarks.
    """
    def __init__(self, *args, **kwargs):
        super(SovereignNumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for i, state in enumerate(self._saved_page_states):
            self.__dict__.update(state)
            p_num = i + 1
            key = f"page_{p_num}"
            self.bookmarkPage(key)
            title = PAGE_BOOKMARK_TITLES.get(p_num, f"Section {p_num}")
            self.addOutlineEntry(f"{p_num:02d}. {title}", key, level=0)
            self.draw_page_decorations(num_pages)
            super(SovereignNumberedCanvas, self).showPage()
        super(SovereignNumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        
        # Running Header
        self.setFont("Helvetica-Bold", 8.0)
        self.setFillColor(colors.HexColor("#0a1224"))
        self.drawString(32, 810, "CRUCIBLE TECHNOLOGIES PRIVATE LIMITED")
        self.setFont("Helvetica", 7.5)
        self.setFillColor(colors.HexColor("#64748b"))
        self.drawRightString(563, 810, "Dynamic Partnership & Deliverables Dossier | Sovereign Directive | October 2026")

        # Top Accent Rule (Navy with Gold Tip)
        self.setStrokeColor(colors.HexColor("#e2e8f0"))
        self.setLineWidth(0.8)
        self.line(32, 802, 563, 802)
        self.setStrokeColor(colors.HexColor("#b88c3a"))
        self.setLineWidth(1.5)
        self.line(32, 802, 120, 802)

        # Bottom Accent Rule
        self.setStrokeColor(colors.HexColor("#e2e8f0"))
        self.setLineWidth(0.8)
        self.line(32, 34, 563, 34)
        self.setStrokeColor(colors.HexColor("#b88c3a"))
        self.setLineWidth(1.5)
        self.line(475, 34, 563, 34)

        # Running Footer
        self.setFont("Helvetica-Bold", 7.2)
        self.setFillColor(colors.HexColor("#64748b"))
        self.drawString(32, 24, "FOUNDER STRATEGIC DIRECTIVE | CONFIDENTIAL & PRIVILEGED | MCA CIN: U62011MH2026PTC475798")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(563, 24, page_str)

        self.restoreState()


# =============================================================================
# VECTOR DIAGRAM GENERATORS (HIGH DENSITY & IMPACT)
# =============================================================================

def create_cap_table_flow_diagram(width=531, height=140):
    """Large vector diagram showing Promoter Anchor + Dynamic Pool Flow into 3 Tranches."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=1, rx=5, ry=5))
    
    # 1. Promoter Anchor (Left Card)
    d.add(Rect(12, 14, 145, 112, fillColor=colors.HexColor("#0a1224"), strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.5, rx=4, ry=4))
    d.add(Rect(12, 104, 145, 22, fillColor=colors.HexColor("#142242"), strokeColor=None, rx=4, ry=4))
    d.add(String(20, 112, "PROMOTER CAPITAL", fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.HexColor("#b88c3a")))
    d.add(String(20, 86, "Ordinary Majority", fontName="Helvetica-Bold", fontSize=13, fillColor=colors.white))
    d.add(String(20, 72, "Priyankit Raj (Founder & MD)", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#cbd5e1")))
    d.add(String(20, 58, "• Statutory Operational Control", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#94a3b8")))
    d.add(String(20, 46, "• SEBI Principal Officer Fiduciary", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#94a3b8")))
    d.add(String(20, 34, "• Permanent Corporate Anchor", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#94a3b8")))
    d.add(String(20, 22, "• Companies Act Sec 114 & 169", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#38bdf8")))

    # Flow Arrow from Promoter to Dynamic Pool
    d.add(Line(157, 70, 183, 70, strokeColor=colors.HexColor("#b88c3a"), strokeWidth=2))
    d.add(Polygon([183, 70, 176, 74, 176, 66], fillColor=colors.HexColor("#b88c3a"), strokeColor=None))

    # 2. Dynamic Contributor Pool Hub (Center Card)
    d.add(Rect(185, 14, 160, 112, fillColor=colors.white, strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.5, rx=4, ry=4))
    d.add(Rect(185, 104, 160, 22, fillColor=colors.HexColor("#fcf9f2"), strokeColor=None, rx=4, ry=4))
    d.add(String(195, 112, "DYNAMIC PERFORMANCE POOL", fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.HexColor("#b88c3a")))
    d.add(String(195, 86, "100% Dynamic", fontName="Helvetica-Bold", fontSize=13.5, fillColor=colors.HexColor("#0a1224")))
    d.add(String(195, 72, "Zero Upfront Pre-Committed %", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#107c41")))
    d.add(String(195, 58, "• Unallocated Contributor Hub", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#475569")))
    d.add(String(195, 46, "• Split into 3 Equal Tranches", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#475569")))
    d.add(String(195, 34, "• Earned via Documented Points", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#475569")))
    d.add(String(195, 22, "• Unearned Reverts to Treasury", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#b88c3a")))

    # Three Flow Lines from Hub to Tranches
    d.add(Line(345, 92, 368, 106, strokeColor=colors.HexColor("#1d4ed8"), strokeWidth=1.5))
    d.add(Polygon([368, 106, 361, 108, 363, 101], fillColor=colors.HexColor("#1d4ed8"), strokeColor=None))

    d.add(Line(345, 70, 368, 70, strokeColor=colors.HexColor("#107c41"), strokeWidth=1.5))
    d.add(Polygon([368, 70, 361, 74, 361, 66], fillColor=colors.HexColor("#107c41"), strokeColor=None))

    d.add(Line(345, 48, 368, 34, strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.5))
    d.add(Polygon([368, 34, 363, 39, 361, 32], fillColor=colors.HexColor("#b88c3a"), strokeColor=None))

    # 3. Tranche 1 Box (Top Right)
    d.add(Rect(370, 88, 149, 38, fillColor=colors.HexColor("#eff6ff"), strokeColor=colors.HexColor("#bfdbfe"), strokeWidth=1, rx=3, ry=3))
    d.add(String(378, 114, "TRANCHE 1 (33.33% OF POOL)", fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.HexColor("#1d4ed8")))
    d.add(String(378, 102, "Commercial Launch & Pilot Gate", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#0a1224")))
    d.add(String(378, 93, "Achievable Part-Time | Pre-Launch", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#64748b")))

    # 4. Tranche 2 Box (Middle Right)
    d.add(Rect(370, 51, 149, 35, fillColor=colors.HexColor("#f0fdf4"), strokeColor=colors.HexColor("#bbf7d0"), strokeWidth=1, rx=3, ry=3))
    d.add(String(378, 74, "TRANCHE 2 (33.33% OF POOL)", fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.HexColor("#107c41")))
    d.add(String(378, 62, "Full-Time Commitment Gate", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#0a1224")))
    d.add(String(378, 54, "Corporate Resignation | 4-Yr Vesting", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#64748b")))

    # 5. Tranche 3 Box (Bottom Right)
    d.add(Rect(370, 14, 149, 35, fillColor=colors.HexColor("#fefce8"), strokeColor=colors.HexColor("#fef08a"), strokeWidth=1, rx=3, ry=3))
    d.add(String(378, 37, "TRANCHE 3 (33.33% OF POOL)", fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.HexColor("#b88c3a")))
    d.add(String(378, 26, "Financial Scale & Cash Gate", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#0a1224")))
    d.add(String(378, 18, "INR 10 Cr AUM / INR 50L ARR Benchmark", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#64748b")))

    return d


def create_three_tranches_diagram(width=531, height=135):
    """Vector diagram of 3 Tranches with Clean-Slate Independent Phase Scoring."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=1, rx=5, ry=5))

    tranches = [
        {"num": "TRANCHE 1", "pool": "33.33% of Contributor Pool", "title": "Launch & Pilot Gate", "cond": "Part-Time Compatible", "gate": "Working Product + 5 HNI Pilot Users", "bg": "#eff6ff", "border": "#3b82f6", "head": "#1d4ed8"},
        {"num": "TRANCHE 2", "pool": "33.33% of Contributor Pool", "title": "Full-Time Gate", "cond": "Corporate Resignation", "gate": "4-Yr Linear Reverse Vesting (1-Yr Cliff)", "bg": "#f0fdf4", "border": "#22c55e", "head": "#107c41"},
        {"num": "TRANCHE 3", "pool": "33.33% of Contributor Pool", "title": "Financial Scale Gate", "cond": "INR 10 Cr AUM / INR 50L ARR", "gate": "Audited Bank Statement & Demat ISIN", "bg": "#fefce8", "border": "#eab308", "head": "#b88c3a"}
    ]

    card_w = 162
    gap = 12
    start_x = 12

    for i, t in enumerate(tranches):
        cx = start_x + i * (card_w + gap)
        d.add(Rect(cx, 10, card_w, 115, fillColor=colors.HexColor(t["bg"]), strokeColor=colors.HexColor(t["border"]), strokeWidth=1.5, rx=4, ry=4))
        d.add(Rect(cx, 97, card_w, 28, fillColor=colors.HexColor(t["head"]), strokeColor=None, rx=4, ry=4))
        d.add(String(cx + 8, 112, t["num"], fontName="Helvetica-Bold", fontSize=9, fillColor=colors.white))
        d.add(String(cx + 8, 101, t["pool"], fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#f8fafc")))
        
        d.add(String(cx + 8, 83, t["title"], fontName="Helvetica-Bold", fontSize=9, fillColor=colors.HexColor("#0a1224")))
        d.add(String(cx + 8, 69, f"Status: {t['cond']}", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor(t["head"])))
        d.add(String(cx + 8, 55, "Verification Gate:", fontName="Helvetica-Bold", fontSize=6.8, fillColor=colors.HexColor("#475569")))
        d.add(String(cx + 8, 43, t["gate"][:32], fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#334155")))
        d.add(String(cx + 8, 33, t["gate"][32:64] if len(t["gate"]) > 32 else "", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#334155")))
        d.add(String(cx + 8, 18, "Independent Phase Scoring", fontName="Helvetica-Bold", fontSize=6.8, fillColor=colors.HexColor("#0f172a")))

        if i < 2:
            ax = cx + card_w
            d.add(Line(ax, 70, ax + gap, 70, strokeColor=colors.HexColor("#b88c3a"), strokeWidth=2))
            d.add(Polygon([ax + gap, 70, ax + gap - 4, 73, ax + gap - 4, 67], fillColor=colors.HexColor("#b88c3a"), strokeColor=None))

    return d


def create_four_pillars_diagram(width=531, height=130):
    """Vector diagram showing the 4 Evaluation Pillars with visual point weights."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=1, rx=5, ry=5))

    pillars = [
        {"name": "PILLAR 1: DISTRIBUTION", "pts": "40 Points", "desc": "Live Clients, Direct AUM, SIP Flows, CA/RIA Channels", "color": "#1d4ed8", "bg": "#eff6ff"},
        {"name": "PILLAR 2: COMMITMENT", "pts": "30 Points", "desc": "Corporate Resignation, 40+ hrs/wk, Risk Parity", "color": "#107c41", "bg": "#f0fdf4"},
        {"name": "PILLAR 3: TECH & ARCH", "pts": "20 Points", "desc": "Engine B Frontend, RIA Copilot, API Integrations", "color": "#b88c3a", "bg": "#fefce8"},
        {"name": "PILLAR 4: SCALE & EFF", "pts": "10 Points", "desc": "Zero-Burn Infra, Process Automation, Unit Margin", "color": "#7c3aed", "bg": "#faf5ff"}
    ]

    card_w = 120
    gap = 9
    start_x = 10

    for i, p in enumerate(pillars):
        cx = start_x + i * (card_w + gap)
        d.add(Rect(cx, 10, card_w, 110, fillColor=colors.HexColor(p["bg"]), strokeColor=colors.HexColor(p["color"]), strokeWidth=1.5, rx=4, ry=4))
        d.add(Rect(cx, 90, card_w, 30, fillColor=colors.HexColor(p["color"]), strokeColor=None, rx=4, ry=4))
        d.add(String(cx + 6, 107, p["name"][:18], fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.white))
        d.add(String(cx + 6, 96, p["name"][18:], fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.white))
        d.add(String(cx + 6, 73, p["pts"], fontName="Helvetica-Bold", fontSize=13, fillColor=colors.HexColor("#0a1224")))
        d.add(String(cx + 6, 56, "Key Deliverables:", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.HexColor("#64748b")))
        words = p["desc"].split(", ")
        y_pos = 44
        for w in words[:3]:
            d.add(String(cx + 6, y_pos, f"• {w[:18]}", fontName="Helvetica", fontSize=6.2, fillColor=colors.HexColor("#334155")))
            y_pos -= 10

    return d


def create_decision_tree_diagram(width=531, height=135):
    """Vector diagram showing Dual-Track Pathway: Strategic Equity vs Cash BD Commission."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=1, rx=5, ry=5))

    # Root Box (Left)
    d.add(Rect(12, 40, 140, 58, fillColor=colors.HexColor("#0a1224"), strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.5, rx=4, ry=4))
    d.add(String(20, 78, "CONTRIBUTOR CHOICE", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#b88c3a")))
    d.add(String(20, 62, "Choose Pathway", fontName="Helvetica-Bold", fontSize=11, fillColor=colors.white))
    d.add(String(20, 50, "Full-Time vs Liquid Cash", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#cbd5e1")))

    # Branch Up (Track A: Strategic Equity)
    d.add(Line(152, 69, 185, 99, strokeColor=colors.HexColor("#107c41"), strokeWidth=1.8))
    d.add(Polygon([185, 99, 178, 100, 180, 93], fillColor=colors.HexColor("#107c41"), strokeColor=None))
    d.add(String(160, 89, "CAREER", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.HexColor("#107c41")))

    d.add(Rect(187, 75, 332, 50, fillColor=colors.HexColor("#f0fdf4"), strokeColor=colors.HexColor("#22c55e"), strokeWidth=1.2, rx=4, ry=4))
    d.add(String(197, 110, "TRACK A: STRATEGIC EQUITY PARTNER (CO-BUILDER)", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#107c41")))
    d.add(String(197, 97, "Requirements: Resign corporate job by Phase 2 | 40+ hrs/wk dedication | 4-Year Reverse Vesting", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#334155")))
    d.add(String(197, 85, "Reward: Earn up to 33.33% per tranche from Dynamic Contributor Pool | Long-Term Capital Gains", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#0a1224")))

    # Branch Down (Track B: Cash BD Partner)
    d.add(Line(152, 69, 185, 37, strokeColor=colors.HexColor("#1d4ed8"), strokeWidth=1.8))
    d.add(Polygon([185, 37, 180, 43, 178, 36], fillColor=colors.HexColor("#1d4ed8"), strokeColor=None))
    d.add(String(160, 49, "CASH BD", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.HexColor("#1d4ed8")))

    d.add(Rect(187, 14, 332, 50, fillColor=colors.HexColor("#eff6ff"), strokeColor=colors.HexColor("#3b82f6"), strokeWidth=1.2, rx=4, ry=4))
    d.add(String(197, 49, "TRACK B: CASH BUSINESS DEVELOPMENT PARTNER (CHANNEL)", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#1d4ed8")))
    d.add(String(197, 36, "Requirements: Zero corporate resignation required | Part-time / moonlighting fully allowed | Introductions only", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#334155")))
    d.add(String(197, 24, "Reward: 15% - 30% instant cash commission on gross advisory & SaaS revenue | Zero lock-in / Zero risk", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#0a1224")))

    return d


def create_colored_allocation_bar(width=531, height=22):
    """Segmented horizontal status bar displaying Cap Table Sovereign Allocation."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#e2e8f0"), strokeColor=None, rx=3, ry=3))

    promoter_w = width * 0.51
    pool_w = width * 0.49

    d.add(Rect(0, 0, promoter_w, height, fillColor=colors.HexColor("#0a1224"), strokeColor=None, rx=3, ry=3))
    d.add(String(10, 7, "PROMOTER ORDINARY MAJORITY (PRIYANKIT RAJ) — STATUTORY CONTROL", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#b88c3a")))

    d.add(Rect(promoter_w, 0, pool_w, height, fillColor=colors.HexColor("#107c41"), strokeColor=None, rx=3, ry=3))
    d.add(String(promoter_w + 10, 7, "100% DYNAMIC CONTRIBUTOR POOL — 3 TRANCHES", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.white))

    return d


# =============================================================================
# REUSABLE TABLE AND CARD BUILDERS
# =============================================================================

def build_section_header(badge_text, title_text, subtitle_text, styles, content_width=531):
    nav_table_data = [
        [
            Paragraph(f"<b>{badge_text}</b>", styles['BadgeStyle']),
            Paragraph("<b>NAV JUMP:</b> [ 1. Mandate ]  [ 3. Cap Table ]  [ 5. Tranches ]  [ 9. Pillars ]  [ 15. Dual-Track ]  [ 20. Execution ]", styles['NavJumpStyle'])
        ]
    ]
    t_nav = Table(nav_table_data, colWidths=[200, 331])
    t_nav.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))

    p_title = Paragraph(f"<b>{title_text}</b>", styles['DocTitle'])
    p_sub = Paragraph(subtitle_text, styles['DocSub'])

    return [t_nav, Spacer(1, 2), p_title, p_sub, Spacer(1, 3)]


def build_kpi_cards(card_list, col_widths, styles):
    table_data = []
    headers = []
    stats = []
    subtexts = []

    for c in card_list:
        headers.append(Paragraph(f"<b>{c['label']}</b>", styles['CardLabel']))
        stats.append(Paragraph(f"<b>{c['stat']}</b>", styles[c.get('stat_style', 'CardStat')]))
        subtexts.append(Paragraph(c['sub'], styles['CardSub']))

    table_data.append(headers)
    table_data.append(stats)
    table_data.append(subtexts)

    t = Table(table_data, colWidths=col_widths)
    t_style = [
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('TOPPADDING', (0, 0), (-1, -1), 4.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]

    for col_idx, c in enumerate(card_list):
        t_style.append(('BACKGROUND', (col_idx, 0), (col_idx, -1), c.get('bg_color', colors.HexColor("#f8fafc"))))
        t_style.append(('BOX', (col_idx, 0), (col_idx, -1), 1.2, c.get('border_color', colors.HexColor("#cbd5e1"))))

    t.setStyle(TableStyle(t_style))
    return t


def build_takeaway_card(title, bullet_points, styles, content_width=531, bg_color="#fcf9f2", border_color="#b88c3a"):
    p_title = Paragraph(f"<b>{title}</b>", styles['TakeawayTitle'])
    body_items = [p_title, Spacer(1, 2)]
    for pt in bullet_points:
        body_items.append(Paragraph(f"• {pt}", styles['TakeawayBody']))
        body_items.append(Spacer(1, 1.5))

    t_data = [[body_items]]
    t = Table(t_data, colWidths=[content_width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor(bg_color)),
        ('BOX', (0, 0), (-1, -1), 1.2, colors.HexColor(border_color)),
        ('LINELEFT', (0, 0), (0, -1), 3.5, colors.HexColor(border_color)),
        ('TOPPADDING', (0, 0), (-1, -1), 5.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    return t


def build_attestation_footer(text, styles, content_width=531):
    data = [[Paragraph(f"<b>STATUTORY GOVERNANCE ATTESTATION:</b> {text}", styles['TableCell'])]]
    t = Table(data, colWidths=[content_width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f1f5f9")),
        ('BOX', (0, 0), (-1, -1), 0.8, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0, 0), (-1, -1), 3.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    return t


def build_data_table(headers, rows, col_widths, styles, is_dark_header=True):
    header_style = styles['TableHeader'] if is_dark_header else styles['TableCellBold']
    header_bg = colors.HexColor("#0a1224") if is_dark_header else colors.HexColor("#e2e8f0")

    formatted_data = [[Paragraph(f"<b>{h}</b>", header_style) for h in headers]]
    for r in rows:
        row_cells = []
        for cell in r:
            if isinstance(cell, str):
                row_cells.append(Paragraph(cell, styles['TableCell']))
            else:
                row_cells.append(cell)
        formatted_data.append(row_cells)

    t = Table(formatted_data, colWidths=col_widths)
    t_style = [
        ('BACKGROUND', (0, 0), (-1, 0), header_bg),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
    ]

    for r_idx in range(1, len(formatted_data)):
        if r_idx % 2 == 0:
            t_style.append(('BACKGROUND', (0, r_idx), (-1, r_idx), colors.HexColor("#f8fafc")))
        else:
            t_style.append(('BACKGROUND', (0, r_idx), (-1, r_idx), colors.white))

    t.setStyle(TableStyle(t_style))
    return t


# =============================================================================
# MASTER 20-PAGE DOSSIER COMPILER
# =============================================================================

def generate_master_dossier(output_pdf_path):
    output_pdf_path = Path(output_pdf_path)
    output_pdf_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_pdf_path),
        pagesize=A4,
        leftMargin=32,
        rightMargin=32,
        topMargin=36,
        bottomMargin=36
    )

    CONTENT_WIDTH = 531

    styles = getSampleStyleSheet()

    # Color Tokens
    NAVY_DEEP = colors.HexColor("#0a1224")
    GOLD_ACCENT = colors.HexColor("#b88c3a")
    GOLD_LIGHT = colors.HexColor("#fcf9f2")
    SLATE_BG = colors.HexColor("#f8fafc")
    TEXT_MAIN = colors.HexColor("#0f172a")
    TEXT_BODY = colors.HexColor("#334155")
    TEXT_MUTED = colors.HexColor("#64748b")
    EMERALD_GREEN = colors.HexColor("#107c41")
    EMERALD_BG = colors.HexColor("#f0fdf4")
    BLUE_ACCENT = colors.HexColor("#1d4ed8")
    BLUE_BG = colors.HexColor("#eff6ff")
    AMBER_BG = colors.HexColor("#fefce8")
    CORAL_WARN = colors.HexColor("#b91c1c")
    CORAL_BG = colors.HexColor("#fef2f2")

    # Typography & Hierarchy
    styles.add(ParagraphStyle('BadgeStyle', fontName='Helvetica-Bold', fontSize=8.5, leading=10.5, textColor=GOLD_ACCENT))
    styles.add(ParagraphStyle('NavJumpStyle', fontName='Helvetica', fontSize=7.2, leading=9.5, textColor=TEXT_MUTED, alignment=TA_RIGHT))
    styles.add(ParagraphStyle('DocTitle', fontName='Helvetica-Bold', fontSize=20, leading=24, textColor=NAVY_DEEP, spaceAfter=2))
    styles.add(ParagraphStyle('DocSub', fontName='Helvetica', fontSize=9.5, leading=13, textColor=TEXT_MUTED, spaceAfter=3))
    styles.add(ParagraphStyle('SectionHead', fontName='Helvetica-Bold', fontSize=10.8, leading=13.8, textColor=NAVY_DEEP, spaceBefore=3, spaceAfter=2))
    
    styles.add(ParagraphStyle('DocBody', fontName='Helvetica', fontSize=8.5, leading=11.8, textColor=TEXT_BODY, spaceAfter=2.5))
    styles.add(ParagraphStyle('DocBodyBold', fontName='Helvetica-Bold', fontSize=8.5, leading=11.8, textColor=NAVY_DEEP, spaceAfter=2.5))
    styles.add(ParagraphStyle('DocBullet', fontName='Helvetica', fontSize=8.2, leading=11.5, textColor=TEXT_BODY, leftIndent=8, firstLineIndent=-5, spaceAfter=2))
    
    # Card Styles
    styles.add(ParagraphStyle('CardLabel', fontName='Helvetica-Bold', fontSize=8.2, leading=10.5, textColor=TEXT_MUTED))
    styles.add(ParagraphStyle('CardStat', fontName='Helvetica-Bold', fontSize=21, leading=24, textColor=NAVY_DEEP))
    styles.add(ParagraphStyle('CardStatGold', fontName='Helvetica-Bold', fontSize=21, leading=24, textColor=GOLD_ACCENT))
    styles.add(ParagraphStyle('CardStatGreen', fontName='Helvetica-Bold', fontSize=21, leading=24, textColor=EMERALD_GREEN))
    styles.add(ParagraphStyle('CardStatBlue', fontName='Helvetica-Bold', fontSize=21, leading=24, textColor=BLUE_ACCENT))
    styles.add(ParagraphStyle('CardStatRed', fontName='Helvetica-Bold', fontSize=21, leading=24, textColor=CORAL_WARN))
    styles.add(ParagraphStyle('CardSub', fontName='Helvetica', fontSize=7.6, leading=9.8, textColor=TEXT_MUTED))

    # Table Styles
    styles.add(ParagraphStyle('TableHeader', fontName='Helvetica-Bold', fontSize=8.2, leading=10.5, textColor=colors.white))
    styles.add(ParagraphStyle('TableCell', fontName='Helvetica', fontSize=8.0, leading=10.8, textColor=TEXT_BODY))
    styles.add(ParagraphStyle('TableCellBold', fontName='Helvetica-Bold', fontSize=8.0, leading=10.8, textColor=NAVY_DEEP))
    styles.add(ParagraphStyle('TableCellSuccess', fontName='Helvetica-Bold', fontSize=8.0, leading=10.8, textColor=EMERALD_GREEN))
    styles.add(ParagraphStyle('TableCellGold', fontName='Helvetica-Bold', fontSize=8.0, leading=10.8, textColor=GOLD_ACCENT))
    styles.add(ParagraphStyle('TableCellWarn', fontName='Helvetica-Bold', fontSize=8.0, leading=10.8, textColor=CORAL_WARN))

    # Takeaway Styles
    styles.add(ParagraphStyle('TakeawayTitle', fontName='Helvetica-Bold', fontSize=9.5, leading=12, textColor=NAVY_DEEP))
    styles.add(ParagraphStyle('TakeawayBody', fontName='Helvetica', fontSize=8.0, leading=11.0, textColor=TEXT_BODY))

    story = []

    # =========================================================================
    # PAGE 1: EXECUTIVE DIRECTIVE & MASTER MANDATE
    # =========================================================================
    story.extend(build_section_header(
        "DIRECTIVE 01/2026 // CORPORATE GOVERNANCE",
        "Executive Master Partnership & Deliverables Dossier",
        "Factual Framework, 20-Page Milestone Specification, and 3-Phase Value-Addition Earn-Out Engine",
        styles, CONTENT_WIDTH
    ))

    kpi_p1 = [
        {'label': "PROMOTER CAPITAL", 'stat': "Ordinary Majority", 'sub': "Priyankit Raj (Founder & MD)<br/>Statutory Operational & Board Control", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "CONTRIBUTOR PERFORMANCE POOL", 'stat': "100% Dynamic", 'sub': "3 Independent 33.33% Tranches<br/>Earned Strictly on Value Added", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "TREASURY & TALENT RESERVE", 'stat': "Balance of Pool", 'sub': "ESOP & Senior Hire Protection<br/>Unearned Equity Stays in Company", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'}
    ]
    story.append(build_kpi_cards(kpi_p1, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    cin_headers = ["Statutory Corporate Dimension", "Incorporated Reality & Baseline", "Regulatory / Fiduciary Status"]
    cin_rows = [
        ["Corporate Entity Name", "<b>Crucible Technologies Private Limited</b> (<a href=\"http://127.0.0.1:8000/partnership-model\" color=\"#1a365d\"><u>Web Companion ↗</u></a>)", "Active Private Limited Company"],
        ["Ministry of Corporate Affairs CIN", "<b>U62011MH2026PTC475798</b> (Registered Mumbai, MH)", "RoC Compliance Fully Active"],
        ["Single-Entity Overhead Architecture", "<b>INR 0.00 Additional Overhead</b> (Engine A + Engine B integrated)", "Zero duplicate audit or bank fees"],
        ["Statutory Principal Officer / MD", "<b>Priyankit Raj</b> (Sole Regulatory & Criminal Liability Holder)", "SEBI (IA) Regs 2013 Applicant"]
    ]
    story.append(build_data_table(cin_headers, cin_rows, [140, 221, 170], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("1. Executive Mandate & Institutional Scope", styles['SectionHead']))
    story.append(Paragraph(
        "Crucible Technologies operates as an integrated quantitative wealth-technology enterprise under one incorporated roof (CIN: U62011MH2026PTC475798). Both <b>Engine A (Crucible Algo IP)</b> and <b>Engine B (Sapt Alpha Advisory & Distribution)</b> operate within this single corporate structure at <b>INR 0.00 additional overhead</b>, completely saving duplicative annual statutory audits, RoC filings, and multi-bank management burns.",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "<b>The Fundamental Shift: Zero Pre-Committed Fixed Numbers, 100% Dynamic Earn-Out:</b> In early exploratory talks, hypothetical proposals claimed fixed equity stakes (e.g. 19.5%, 17.7%) on Day 1 while retaining salaried corporate jobs. Crucible firmly establishes that holding 100% of an uncommercialized entity creates zero enterprise value. Therefore, the promoter retains statutory Ordinary Majority, and <b>all non-promoter equity is placed into an unallocated 100% Dynamic Contributor Performance Pool</b> unlocked across 3 independent value-addition delivery gates.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    unlock_headers = ["Tranche ID", "Pool Share", "Governing Gate", "Target Window", "Equity Issuance Vehicle"]
    unlock_rows = [
        ["<a href=\"#page_6\" color=\"#0a1224\"><b>Tranche 1 ↗</b></a>", "33.33% of Pool", "Commercial Pilot & Tech Handshake (Part-Time OK)", "Months 1 - 3", "Advisory / ESOP Earn-Out Deed"],
        ["<a href=\"#page_7\" color=\"#0a1224\"><b>Tranche 2 ↗</b></a>", "33.33% of Pool", "Full-Time Resignation Gate (4-Yr Reverse Vesting)", "Months 4 - 6", "Board Demat Allotment Agreement"],
        ["<a href=\"#page_8\" color=\"#0a1224\"><b>Tranche 3 ↗</b></a>", "33.33% of Pool", "Commercial Scale (INR 10 Cr AUM / INR 50L ARR)", "Months 7 - 12", "Audited Depository Equity Registry"]
    ]
    story.append(build_data_table(unlock_headers, unlock_rows, [70, 95, 186, 75, 105], styles))
    story.append(Spacer(1, 4))

    story.append(create_colored_allocation_bar(CONTENT_WIDTH, 20))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "The Three Immutable Fiduciary Doctrines of Crucible Technologies",
        [
            "<b>1. Promoter Ordinary Majority:</b> Priyankit Raj retains statutory Ordinary Majority and Managing Director authority necessary to assume personal regulatory liability before SEBI, and maintain uncompromised corporate governance under Sections 114 and 169 of the Companies Act, 2013.",
            "<b>2. Dynamic Contributor Pool (The Rest):</b> The entirety of remaining equity resides in an unallocated Contributor Performance Pool. Zero individual numbers are fixed upfront. All allocations are earned dynamically based strictly on verified Value Addition.",
            "<b>3. The 3 Independent 33.33% Tranches:</b> The pool is unlocked across three equal, independent tranches of 33.33% each. Under the <i>Independent Phase Scoring Doctrine</i>, performance in Phase 1 is never an artificial barrier for Phase 2 or 3. Every phase offers a 100% clean slate."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Incorporated under Companies Act 2013 | Registered Office: Mumbai, MH | Equity subject to Board approval.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: STRATEGIC COUNTER-AUDIT: DIAL MANIPULATION VS VALUE ADDITION
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 02 // FORENSIC COUNTER-AUDIT",
        "Strategic Counter-Audit: Dial Manipulation vs. Value Addition",
        "Objective Legal, Mathematical, and Governance Audit of Sourav's 21-Page Speculative Draft",
        styles, CONTENT_WIDTH
    ))

    kpi_p2 = [
        {'label': "PROMOTER CUT ATTEMPT", 'stat': "35.8% Cut", 'sub': "Dial draft cuts founder to 35.8%<br/>Stripping statutory control", 'bg_color': CORAL_BG, 'border_color': CORAL_WARN, 'stat_style': 'CardStatRed'},
        {'label': "COALITION BLOCKING RISK", 'stat': "37.2% Bloc", 'sub': "Aaryan (19.5%) + Sourav (17.7%)<br/>Creates minority veto & gridlock", 'bg_color': CORAL_BG, 'border_color': CORAL_WARN, 'stat_style': 'CardStatRed'},
        {'label': "COMMITMENT DISCONNECT", 'stat': "3.5 hrs / wk", 'sub': "Part-time moonlighting claimed<br/>for co-founder scale equity", 'bg_color': AMBER_BG, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p2, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    audit_headers = ["Governance Dimension", "Speculative Dial Proposal (Draft)", "Crucible Sovereign Architecture (Reality)", "Institutional Risk Identified"]
    audit_rows = [
        ["Promoter Shareholding", "Priyankit cut to <b>35.8%</b>", "<b>Ordinary Majority (Non-Negotiable)</b>", "Founder loses control; company unfundable"],
        ["Minority Coalitions", "Aaryan (19.5%) + Sourav (17.7%) = <b>37.2%</b>", "No pre-allocated minority blocs", "Blocks Special Resolutions (75% threshold)"],
        ["Operational Commitment", "Part-time claimed as co-founder equity", "<b>Tranche 2 Gate: Mandatory Resignation</b>", "Dead-weight equity; inactive shareholders on cap table"],
        ["Regulatory Fiduciary Risk", "Priyankit holds 100% personal SEBI risk", "Governance matches statutory liability", "Contributors get unearned equity with zero liability"],
        ["Deadlock Exposure", "Informal equity dials with no legal basis", "<b>Companies Act Sec 114 & 169 enforceable</b>", "High litigation risk and RoC shareholder petition"]
    ]
    story.append(build_data_table(audit_headers, audit_rows, [110, 135, 145, 141], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("2. Forensic Analysis of the '5 Balancing Points' Fallacy", styles['SectionHead']))
    story.append(Paragraph(
        "Sourav's 21-page draft presented 5 slider dials labeled as an objective valuation model. In forensic reality, the sliders were arbitrarily calibrated to force a predetermined outcome: cutting Founder Priyankit from 100% down to 35.8%, while awarding 37.2% to part-time contributors before any client onboarding, revenue generation, or corporate resignation.",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "<b>The Coalition Hazard:</b> In Indian corporate law (Companies Act, 2013), holding 25%+1 share allows a minority coalition to veto Special Resolutions (Articles amendment, capital increases, ESOP creation). By handing 37.2% to part-time contributors, the company faces immediate governance paralysis.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    math_headers = ["Dial Metric", "Speculative Input Claimed", "Audited Reality & Flaw", "Fiduciary Correction"]
    math_rows = [
        ["Time Commitment", "Claimed 25-30 hrs/wk", "Actual: Salaried 9-to-5 day jobs retained (3.5 hrs/wk)", "Tranche 2 Resignation Cliff Gate"],
        ["Capital Contribution", "INR 0.00 cash injected", "Zero financial downside borne by contributors", "Sweat equity earned via Tranches"],
        ["Client Pipeline", "Subjective verbal contacts", "Zero verified KYC accounts / Zero Demat AUM", "Pillar 1 strict proof verification"],
        ["Intellectual Property", "Generic frontend modules", "Engine A quantitative models pre-date proposal", "100% Core IP retained in Crucible"]
    ]
    story.append(build_data_table(math_headers, math_rows, [100, 120, 161, 150], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Executive Audit Conclusion: Rejection of Dial Manipulation",
        [
            "<b>Factual Rejection:</b> Crucible formally rejects any mathematical model that pre-allocates Day-1 equity based on hypothetical sliders without ground milestone execution.",
            "<b>Protection of Future Funding:</b> Institutional venture funds will never invest in a startup where 64.2% of equity is held by moonlighters with salaried corporate employment.",
            "<b>The Sovereign Alternative:</b> 100% Dynamic Contributor Performance Pool. Real contributors who deliver real value will earn substantial equity—protected by audited delivery.",
            "<b>Fiduciary Primacy:</b> The company's corporate governance must remain anchored in statutory Indian company law, not speculative browser slider templates."
        ],
        styles, CONTENT_WIDTH, bg_color="#fef2f2", border_color="#b91c1c"
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Forensic Counter-Audit completed in compliance with Indian corporate governance standards.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: CORE GOVERNANCE ANCHORS: PROMOTER STATUTORY ORDINARY MAJORITY
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 03 // CORPORATE GOVERNANCE",
        "Core Governance Anchors: Promoter Statutory Ordinary Majority",
        "Statutory Mechanics Under Companies Act 2013, SEBI Fiduciary Liability, and Board Control",
        styles, CONTENT_WIDTH
    ))

    kpi_p3 = [
        {'label': "PROMOTER VOTING POWER", 'stat': "Ordinary Majority", 'sub': "Absolute control of Ordinary<br/>Resolutions (Sec 114 CA 2013)", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "MANAGING DIRECTOR", 'stat': "Priyankit Raj", 'sub': "Sole Board Authority & Casting<br/>Vote on Deadlocked Decisions", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "SEBI FIDUCIARY HOLDER", 'stat': "Sole Applicant", 'sub': "Priyankit assumes 100% personal<br/>regulatory & criminal liability", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'}
    ]
    story.append(build_kpi_cards(kpi_p3, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("3. Statutory Architecture & Legal Safeguards Under Indian Law", styles['SectionHead']))
    story.append(Paragraph(
        "In a private limited wealth-tech company governed by SEBI regulations, <b>governance must strictly mirror legal and criminal accountability</b>. Priyankit Raj is the sole statutory applicant and Principal Officer before SEBI. If an algorithm experiences execution failure or a client files a mis-selling grievance, SEBI summons Priyankit Raj personally—not part-time contributors.",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "Under <b>Section 114 of the Companies Act, 2013</b>, an Ordinary Resolution requires votes cast in favor to exceed votes cast against. By maintaining Ordinary Majority, the Promoter guarantees that vital day-to-day corporate decisions cannot be paralyzed by inactive or hostile minority shareholders.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    gov_headers = ["Corporate Action", "Governing Section", "Voting Threshold", "Crucible Sovereign Control Mechanism"]
    gov_rows = [
        ["Board Appointments / Removal", "Sec 169 CA 2013", "Ordinary Resolution (>50%)", "<b>Promoter Ordinary Majority (Secured)</b>"],
        ["Operating Budgets & Contracts", "Sec 179 CA 2013", "Board Majority", "<b>Managing Director Casting Vote</b>"],
        ["Regulatory Filings (SEBI / MCA)", "SEBI (IA) Reg 13", "Principal Officer Sole Mandate", "<b>Priyankit Raj Fiduciary Authority</b>"],
        ["ESOP & Talent Pool Allocation", "Sec 62(1)(b) CA 2013", "Special Resolution (75%)", "<b>Governed by Contributor Milestone Rubric</b>"],
        ["Articles of Association Amendment", "Sec 14 CA 2013", "Special Resolution (75%)", "<b>Promoter Reserved Negative Consent</b>"]
    ]
    story.append(build_data_table(gov_headers, gov_rows, [130, 95, 130, 176], styles))
    story.append(Spacer(1, 4))

    story.append(create_cap_table_flow_diagram(CONTENT_WIDTH, 140))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Statutory Safeguards: Why Ordinary Majority is Non-Negotiable",
        [
            "<b>1. Regulatory Shield:</b> Fiduciary and criminal liability before SEBI cannot be separated from corporate board control. The person carrying the legal risk must retain the final decision-making authority.",
            "<b>2. Capital Protection:</b> Future institutional investors require a single, clear captain at the helm. Multi-headed startups with fractured voting power fail Series A due diligence 100% of the time.",
            "<b>3. Operational Decisiveness:</b> Market opportunities in wealth tech require rapid algorithmic deployment, broker integrations, and regulatory filings that cannot wait for consensus among moonlighters.",
            "<b>4. Legal Enforceability:</b> Ordinary Majority is protected under Section 114 of Companies Act, 2013, providing rock-solid statutory stability."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Companies Act 2013 Sections 114, 169 & 179 enforceable. Promoter Ordinary Majority is non-negotiable.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: THE 100% DYNAMIC CONTRIBUTOR PERFORMANCE POOL
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 04 // CAP TABLE ARCHITECTURE",
        "The 100% Dynamic Contributor Performance Pool",
        "Zero Day-1 Entitlement, 3-Phase Value-Addition Earn-Out Engine, and Treasury Protection",
        styles, CONTENT_WIDTH
    ))

    kpi_p4 = [
        {'label': "CONTRIBUTOR POOL SIZE", 'stat': "100% Dynamic", 'sub': "Unallocated Performance Pool<br/>Split into 3 Equal Tranches", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "DAY-1 PRE-ALLOCATION", 'stat': "0.0% Fixed", 'sub': "Zero unearned equity issued<br/>Eliminating dead-weight risk", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "UNEARNED EQUITY", 'stat': "Reverts to Treasury", 'sub': "Retained for future senior hires<br/>and institutional investor ESOP", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'}
    ]
    story.append(build_kpi_cards(kpi_p4, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("4. Cap Table Philosophy: Sweat Equity Earned via Commercial Delivery", styles['SectionHead']))
    story.append(Paragraph(
        "In Crucible Technologies, equity is treated as the company's most precious asset—not poker chips to distribute across theoretical discussions. The <b>Dynamic Contributor Performance Pool</b> ensures that contributors who generate actual enterprise value earn meaningful equity, while protecting the company from individuals who make promises but fail to execute.",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "<b>Dilution Shield:</b> If a contributor achieves only 50% of their milestone targets in a phase, they earn exactly 50% of that tranche's allocation. The remaining 50% does not get absorbed by other co-founders or given away—it <b>automatically reverts to the Corporate Treasury</b>, protecting company valuation and creating runway for future senior talent.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    pool_headers = ["Cap Table Dimension", "Speculative Fixed Model (Sourav Draft)", "Crucible Dynamic Pool Model (Sovereign)", "Net Enterprise Impact"]
    pool_rows = [
        ["Day-1 Equity Issuance", "64.2% given away unconditionally", "<b>0% upfront; 100% earned over time</b>", "Zero risk of dead-weight co-founders"],
        ["Underperformance Risk", "Coaster retains equity permanently", "<b>Unearned shares revert to Treasury</b>", "Zero equity leakage to inactive members"],
        ["Vesting Rigor", "No enforceable legal clawback", "<b>4-Year Reverse Vesting + 1-Yr Cliff</b>", "Standard venture-grade alignment"],
        ["Investor Due Diligence", "Fails due to part-time cap table", "<b>Passes institutional LP/VC standards</b>", "Positioned for institutional Series A"],
        ["Fairness to High Performers", "Diluted equally by coasters", "<b>Top performers earn maximum pool share</b>", "100% merit-based compensation"]
    ]
    story.append(build_data_table(pool_headers, pool_rows, [110, 135, 145, 141], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("Dynamic Contributor Pool Allocation Mechanics", styles['SectionHead']))
    alloc_headers = ["Tranche ID", "Tranche Allocation", "Governing Phase", "Vesting / Issuance Vehicle", "Unearned Recapture"]
    alloc_rows = [
        ["Tranche 1", "33.33% of Contributor Pool", "Phase 1: Pre-Launch Pilot", "Advisory / ESOP Earn-Out Deed", "100% Reversion to Treasury"],
        ["Tranche 2", "33.33% of Contributor Pool", "Phase 2: Full-Time Commitment", "4-Year Linear Reverse Vesting", "100% Reversion to Treasury"],
        ["Tranche 3", "33.33% of Contributor Pool", "Phase 3: Revenue & AUM Scale", "Audited Demat Share Issuance", "100% Reversion to Treasury"],
        ["Treasury Balance", "Balance of Pool unearned", "Permanent Corporate Reserve", "Board Discretionary ESOP", "Zero Contributor Claim"]
    ]
    story.append(build_data_table(alloc_headers, alloc_rows, [75, 120, 115, 121, 100], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Fiduciary Principles of the Dynamic Contributor Pool",
        [
            "<b>1. Zero Free Rides:</b> Equity cannot be earned by attending weekend meetings or brainstorming. Every point is backed by GitHub commits, signed CA/RIA agreements, or client Demat AUM.",
            "<b>2. Automatic Treasury Protection:</b> Unearned pool shares permanently protect the corporate treasury, ensuring the company has equity to recruit senior full-time executives when funding arrives.",
            "<b>3. Complete Alignment:</b> High performers who dedicate full-time energy and hit commercial targets have access to the maximum possible equity pool without arbitrary dilution."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Dynamic Contributor Performance Pool structure fully compliant with Companies Act Sec 62(1)(b).", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 5: 3 INDEPENDENT TRANCHES & CLEAN-SLATE SCORING DOCTRINE
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 05 // TRANCHE ARCHITECTURE",
        "The 3 Independent Tranches & Clean-Slate Doctrine",
        "Eliminating the All-or-Nothing Trap via Independent Phase Scoring and Milestone Architecture",
        styles, CONTENT_WIDTH
    ))

    kpi_p5 = [
        {'label': "TRANCHE 1 (33.33%)", 'stat': "Pre-Launch Pilot", 'sub': "Part-Time Compatible<br/>Working Tech & 5 HNI Pilots", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "TRANCHE 2 (33.33%)", 'stat': "Full-Time Gate", 'sub': "Corporate Resignation<br/>4-Yr Vesting / 1-Yr Cliff", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "TRANCHE 3 (33.33%)", 'stat': "Scale & AUM Gate", 'sub': "INR 10 Cr AUM / INR 50L ARR<br/>Commercial Profitability Engine", 'bg_color': AMBER_BG, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p5, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(create_three_tranches_diagram(CONTENT_WIDTH, 135))
    story.append(Spacer(1, 4))

    story.append(Paragraph("5. The Independent Phase Scoring Doctrine", styles['SectionHead']))
    story.append(Paragraph(
        "A critical psychological barrier in traditional vesting agreements is the 'All-or-Nothing Trap': if a contributor struggles in the early months due to day-job constraints, they become demoralized and abandon the project. Crucible solves this permanently through the <b>Independent Phase Scoring Doctrine</b>. Each of the 3 Tranches is scored on a 100% clean slate.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    sim_headers = ["Phase Scoring Event", "Tranche 1 Score (Pilot)", "Tranche 2 Score (Full-Time)", "Tranche 3 Score (Scale)", "Net Earned Equity", "Treasury Reversion"]
    sim_rows = [
        ["Scenario A: High Execution", "85% (28.3% Pool)", "90% (30.0% Pool)", "95% (31.7% Pool)", "<b>90.0% of Pool</b>", "10.0% to Treasury"],
        ["Scenario B: Late Full-Time", "30% (10.0% Pool)", "90% (30.0% Pool)", "85% (28.3% Pool)", "<b>68.3% of Pool</b>", "31.7% to Treasury"],
        ["Scenario C: Part-Time Moonlighter", "70% (23.3% Pool)", "0% (Failed Resignation Gate)", "30% (10.0% Pool)", "<b>33.3% of Pool</b>", "66.7% to Treasury"],
        ["Scenario D: Disengagement", "50% (16.7% Pool)", "0% (No Commitment)", "0% (Zero Delivery)", "<b>16.7% of Pool</b>", "83.3% to Treasury"]
    ]
    story.append(build_data_table(sim_headers, sim_rows, [120, 80, 85, 80, 86, 80], styles))
    story.append(Spacer(1, 4))

    rev_headers = ["Governance Protocol", "Triggering Condition", "Procedural Mechanism", "Binding Authority"]
    rev_rows = [
        ["Periodic Milestone Audit", "End of 90-Day Phase Sprint", "Objective comparison of deliverables against rubric", "Founder & Lead Contributor"],
        ["Independent Verification", "Dispute on metric attribution", "External CA / Technical Auditor review", "Mutually Agreed Empanelled CA"],
        ["Grace Period & Cure", "Deliverable delayed by 3rd party", "14-Day cure extension granted by Board", "Managing Director Written Consent"],
        ["Final Pool Ratification", "Conclusion of cure window", "Formal Board Resolution passed under Sec 179", "Crucible Board of Directors"]
    ]
    story.append(build_data_table(rev_headers, rev_rows, [115, 125, 155, 136], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Benefits of Independent Clean-Slate Phase Scoring",
        [
            "<b>1. Total Psychological Safety:</b> Contributors know that an imperfect start does not ruin their long-term equity potential. Every phase is a fresh start.",
            "<b>2. Objective Milestone Verification:</b> Each tranche has binary, auditable gates. There is zero subjective negotiation or personal favoritism.",
            "<b>3. Complete Investor Clarity:</b> Cap table clean-up occurs continuously at the end of each phase, leaving no messy retroactive disputes."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Tranche milestones audited independently by Board at conclusion of each commercial phase.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 6: TRANCHE 1 DEEP DIVE: PRE-LAUNCH & COMMERCIAL PILOT
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 06 // TRANCHE 1 SPECIFICATION",
        "Tranche 1 Deep Dive: Pre-Launch, Commercial Pilot & Part-Time Validation",
        "33.33% of Contributor Pool | Zero Regulatory Risk | Part-Time Feasible | 90-Day Delivery Sprint",
        styles, CONTENT_WIDTH
    ))

    kpi_p6 = [
        {'label': "TRANCHE 1 ALLOCATION", 'stat': "33.33% Pool", 'sub': "Pre-Launch Pilot Pool<br/>Earned across Phase 1", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "WORK COMMITMENT", 'stat': "Part-Time OK", 'sub': "Retain day job permitted<br/>Execution measured on outputs", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "ACCEPTANCE CRITERIA", 'stat': "Working Pilot", 'sub': "Engine B UI + 5 Live HNIs<br/>Audited GitHub & Demat", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'}
    ]
    story.append(build_kpi_cards(kpi_p6, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("6. Tranche 1 Objectives: Validating Product-Market Fit Before Resignation", styles['SectionHead']))
    story.append(Paragraph(
        "Tranche 1 is deliberately structured to be <b>100% achievable while maintaining salaried employment</b>. Crucible recognizes that asking talented professionals to resign from corporate roles on Day 1 without proof of commercial viability is unreasonable. Therefore, Phase 1 tests execution capability with zero employment disruption.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    t1_headers = ["Deliverable Workstream", "Responsible Contributor", "Specific Technical / Commercial Milestone", "Acceptance Metric", "Pillar Weight"]
    t1_rows = [
        ["Engine B Frontend UI", "Tech Contributor (Sourav)", "Deploy Next.js Wealth Dashboard with RIA Copilot module", "GitHub PR Merged & Production URL Live", "25 Points"],
        ["Algo-Trading Integration", "Founder (Priyankit)", "Python-Rust execution bridge with Zerodha / Angel One API", "Paper-trading zero error run for 10 days", "35 Points"],
        ["Client Pilot Beta", "BD Contributor (Aaryan)", "Onboard 5 accredited HNI users into live sandbox", "Signed Pilot Feedback + Direct Demat connect", "40 Points"]
    ]
    story.append(build_data_table(t1_headers, t1_rows, [110, 95, 156, 110, 60], styles))
    story.append(Spacer(1, 4))

    t1_gov_headers = ["Governance Gate", "Verification Protocol", "Required Documentation", "Non-Compliance Action"]
    t1_gov_rows = [
        ["Code Quality Audit", "Automated SonarQube / Jest suite", ">80% test coverage, zero critical security flaws", "Code refactoring sprint (14-day cure)"],
        ["HNI KYC Verification", "Direct Broker Demat link check", "Verified PAN & Client Depository Master", "Unverified accounts disqualified"],
        ["Phase Sign-Off", "Joint Board Review at Day 90", "Audited Scorecard signed by all parties", "Unearned equity reverts to Treasury"]
    ]
    story.append(build_data_table(t1_gov_headers, t1_gov_rows, [110, 140, 151, 130], styles))
    story.append(Spacer(1, 4))

    t1_check_headers = ["Acceptance Item", "Technical / Commercial Standard", "Evidence Source", "Verification Sign-Off"]
    t1_check_rows = [
        ["Next.js Production Deployment", "Vercel / AWS staging deployment with SSL", "Live URL + Lighthouse Score > 90", "Priyankit Raj (Founder)"],
        ["Broker Execution Bridge", "Zero dropped orders across 50 simulated trades", "Execution logs in Postgres DB", "Joint Tech Lead Audit"],
        ["5 HNI Beta Onboardings", "Accredited investors with verified PAN cards", "Signed Demat Client Master Report", "Compliance Officer Sign-Off"],
        ["RIA Copilot Module", "Interactive rebalancing and tax-loss harvesting UI", "End-to-end sandbox execution demo", "Product Review Board"]
    ]
    story.append(build_data_table(t1_check_headers, t1_check_rows, [125, 140, 136, 130], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Tranche 1 Fiduciary Takeaways",
        [
            "<b>1. Zero Resignation Pressure:</b> Contributor tests their capability in a real startup environment without sacrificing their financial stability.",
            "<b>2. Real Product, Not Slides:</b> At the end of Phase 1, Crucible has a deployed software product and real pilot feedback, not theoretical slide decks.",
            "<b>3. Clean Gate for Phase 2:</b> Completing Tranche 1 provides the empirical confidence required to make the full-time leap in Tranche 2."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Tranche 1 deliverables evaluated objectively at conclusion of 90-day commercial sprint.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 7: TRANCHE 2 DEEP DIVE: FULL-TIME COMMITMENT GATE
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 07 // TRANCHE 2 SPECIFICATION",
        "Tranche 2 Deep Dive: Full-Time Commitment Gate & Resignation Cliff",
        "33.33% of Contributor Pool | Corporate Resignation | 4-Year Reverse Vesting | 1-Year Cliff",
        styles, CONTENT_WIDTH
    ))

    kpi_p7 = [
        {'label': "TRANCHE 2 ALLOCATION", 'stat': "33.33% Pool", 'sub': "Full-Time Commitment Pool<br/>Earned across Phase 2", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "MANDATORY GATE", 'stat': "Job Resignation", 'sub': "Relieving Letter from day job<br/>100% full-time dedication", 'bg_color': CORAL_BG, 'border_color': CORAL_WARN, 'stat_style': 'CardStatRed'},
        {'label': "VESTING STRUCTURE", 'stat': "4-Year Vesting", 'sub': "1-Year Cliff (25%) + Monthly<br/>Standard venture capital terms", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p7, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("7. The Resignation Cliff: Why Co-Founder Equity Demands Full-Time Dedication", styles['SectionHead']))
    story.append(Paragraph(
        "No venture-backed technology company can succeed with co-founders who treat the enterprise as an evening hobby while collecting executive paychecks from multinational corporations. <b>Tranche 2 unlocks co-founder scale equity, and therefore imposes standard co-founder commitment: corporate resignation.</b>",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "<b>Reverse Vesting Protection:</b> Upon resigning, the contributor receives their Tranche 2 equity subject to a <b>4-Year Reverse Vesting Agreement with a 1-Year Cliff</b>. If the contributor leaves after 6 months, 100% of unvested shares are clawed back at face value into the company treasury, preventing dead equity on the cap table.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    vest_headers = ["Vesting Milestone", "Time in Full-Time Service", "Vested Equity Percentage", "Corporate Legal Status", "Clawback Protection"]
    vest_rows = [
        ["Month 0 - 11", "Pre-Cliff Period", "<b>0.0% Vested</b>", "Probationary Executive Period", "100% clawback at par value"],
        ["Month 12 (1-Yr Cliff)", "Completed Year 1 Full-Time", "<b>25.0% Vested</b> (Lump sum)", "Formal Shareholder Confirmation", "75% unvested shares protected"],
        ["Months 13 - 48", "Linear Monthly Vesting", "<b>+2.083% per month</b>", "Cumulative Active Demat Credit", "Unvested balance subject to good leaver terms"],
        ["Month 48", "Completed 4 Full Years", "<b>100.0% Fully Vested</b>", "Permanent Equity Shareholder", "Zero clawback (Permanent ownership)"]
    ]
    story.append(build_data_table(vest_headers, vest_rows, [95, 115, 110, 111, 100], styles))
    story.append(Spacer(1, 4))

    res_headers = ["Statutory Verification Requirement", "Acceptable Evidence", "Verification Authority", "Legal Consequence of Failure"]
    res_rows = [
        ["Prior Employment Resignation", "Signed HR Relieving Letter & Form 16 Exit", "Crucible Board & Company Secretary", "Immediate disqualification from Tranche 2"],
        ["Exclusivity & Non-Compete", "Signed Full-Time Employment Deed", "Crucible Legal Counsel", "Injunctive relief and immediate share forfeiture"],
        ["Full-Time Attendance", "40+ hours/week active execution logs", "Weekly Sprint Standup Logs", "Reduction in Phase 2 scoring rubrics"],
        ["IP Assignment Confirmation", "Statutory Assignment Deed executed", "Company Secretary", "Zero equity allotment until IP confirmed"]
    ]
    story.append(build_data_table(res_headers, res_rows, [125, 140, 136, 130], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "The Fiduciary Reality of Tranche 2",
        [
            "<b>1. Equal Risk Parity:</b> Founder Priyankit has committed 100% of his time, career capital, and personal regulatory liability. Contributors seeking equal equity must match this commitment.",
            "<b>2. Protection for the Enterprise:</b> The 1-year cliff ensures that someone who resigns but leaves after 3 months does not walk away with 10% of the company.",
            "<b>3. Respect for Part-Time Reality:</b> If a contributor cannot resign, they simply choose Track B (Cash BD Partner) or earn Tranche 1 only, with zero hard feelings."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Reverse vesting deed drafted in compliance with Indian Companies Act and standard VC term sheets.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 8: TRANCHE 3 DEEP DIVE: COMMERCIAL SCALE & REVENUE GATE
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 08 // TRANCHE 3 SPECIFICATION",
        "Tranche 3 Deep Dive: Commercial Scale, AUM & Revenue Milestones",
        "33.33% of Contributor Pool | INR 10 Cr AUM / INR 50L ARR | Audited Bank Balance & Demat Registry",
        styles, CONTENT_WIDTH
    ))

    kpi_p8 = [
        {'label': "TRANCHE 3 ALLOCATION", 'stat': "33.33% Pool", 'sub': "Commercial Scale Pool<br/>Earned across Phase 3", 'bg_color': AMBER_BG, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "AUM BENCHMARK", 'stat': "INR 10 Crores", 'sub': "Live client assets under<br/>direct advisory custody", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "ANNUAL RECURRING REV", 'stat': "INR 50 Lakhs", 'sub': "Audited bank statements<br/>and verified GST invoices", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'}
    ]
    story.append(build_kpi_cards(kpi_p8, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("8. Tranche 3 Objectives: Transforming Code into a High-Cash-Flow Enterprise", styles['SectionHead']))
    story.append(Paragraph(
        "Tranche 3 represents the final maturity phase of the Contributor Performance Pool. Having built the software in Phase 1 and committed full-time in Phase 2, the team must now prove that Crucible Technologies can generate sustainable commercial revenue and institutional scale.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    t3_headers = ["Commercial Milestone Tier", "Benchmark Target", "Metric Verification Source", "Pool Unlock %", "Commercial Impact"]
    t3_rows = [
        ["Tier A: Early Revenue", "INR 15 Lakhs ARR", "Audited Bank Statements & GST filings", "10.0% of Pool", "Proves paid customer demand"],
        ["Tier B: Traction Scale", "INR 5 Crores Live AUM", "Depository Custody & Broker AUM Ledgers", "10.0% of Pool", "Achieves operational cash breakeven"],
        ["Tier C: Institutional Scale", "INR 10 Cr AUM / INR 50L ARR", "Statutory Auditor Certificate (UDIN Stamped)", "13.33% of Pool", "Full institutional self-sustainability"]
    ]
    story.append(build_data_table(t3_headers, t3_rows, [100, 110, 141, 80, 100], styles))
    story.append(Spacer(1, 4))

    demat_headers = ["Issuance Step", "Statutory Corporate Action", "Regulatory Authority", "Timeline & Completion"]
    demat_rows = [
        ["1. Valuation Audit", "Section 56(2)(viib) Valuation Report by Registered Valuer", "IBBI Registered Valuer", "Day 15 post-milestone"],
        ["2. Board Allotment", "Form PAS-3 filed with Registrar of Companies", "Ministry of Corporate Affairs (RoC)", "Within 30 days of Board Resolution"],
        ["3. Corporate Action ISIN", "Credit of equity shares directly to contributor Demat account", "NSDL / CDSL Depository", "Within 15 days of PAS-3 filing"]
    ]
    story.append(build_data_table(demat_headers, demat_rows, [95, 166, 140, 130], styles))
    story.append(Spacer(1, 4))

    hold_headers = ["Depository Metric", "Verification Source Document", "Audit Frequency", "Statutory Sign-Off"]
    hold_rows = [
        ["Direct Client Demat AUM", "CDSL / NSDL Client Master & Holding Statements", "Monthly Depository Pull", "Lead Operations Auditor"],
        ["Gross Advisory Fee Collections", "Statutory Bank Statements & GST 3B Filings", "Quarterly Financial Audit", "Independent Chartered Accountant"],
        ["Algo Execution Performance", "Broker STP Settlement Logs & Trade Files", "Bi-Weekly Quant Audit", "Quant Risk Committee"],
        ["Shareholder Register Update", "Form MGT-1 Statutory Register of Members", "Immediate upon allotment", "Company Secretary of Crucible"]
    ]
    story.append(build_data_table(hold_headers, hold_rows, [125, 140, 136, 130], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Tranche 3 Fiduciary Takeaways",
        [
            "<b>1. Objective Mathematical Proof:</b> AUM is verified via broker depository statements; revenue is verified via GST returns and bank balances. Zero room for dispute.",
            "<b>2. Real Wealth Creation:</b> Achieving INR 10 Cr AUM and INR 50L ARR elevates Crucible Technologies to an enterprise valuation of INR 15 - 25 Crores.",
            "<b>3. Complete Demat Security:</b> Contributors who hit these targets receive actual, unencumbered equity shares in their personal Demat accounts."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Tranche 3 equity credits executed via NSDL/CDSL corporate actions post-statutory audit.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 9: THE 4-PILLAR EVALUATION ENGINE
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 09 // EVALUATION ENGINE",
        "The 4-Pillar Evaluation Engine: Objective Performance Scoring",
        "100 Total Points | Distribution (40) | Commitment (30) | Tech & Architecture (20) | Scale (10)",
        styles, CONTENT_WIDTH
    ))

    kpi_p9 = [
        {'label': "PILLAR 1: DISTRIBUTION", 'stat': "40 Points", 'sub': "Live Clients, Direct AUM,<br/>SIP Flows, CA/RIA Channels", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "PILLAR 2: COMMITMENT", 'stat': "30 Points", 'sub': "Corporate Resignation,<br/>40+ hrs/wk, Risk Parity", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "PILLARS 3 & 4: TECH/SCALE", 'stat': "30 Points", 'sub': "Engine B UI, Zero-Burn Infra,<br/>Process Automation", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p9, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(create_four_pillars_diagram(CONTENT_WIDTH, 110))
    story.append(Spacer(1, 3))

    story.append(Paragraph("9. The 4 Pillars: Weighting Business Reality Over Theoretical Inputs", styles['SectionHead']))
    story.append(Paragraph(
        "The 4-Pillar framework aligns contributor incentives with enterprise value creation. In wealth tech, <b>Distribution is king (40 points)</b> because the best software in the world is worthless without client assets. <b>Commitment is the bedrock (30 points)</b> because part-time execution cannot build an enduring company.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 2.5))

    pillar_headers = ["Pillar Name", "Total Points", "Sub-Criteria 1 (Points)", "Sub-Criteria 2 (Points)", "Sub-Criteria 3 (Points)"]
    pillar_rows = [
        ["<a href=\"#page_10\" color=\"#0a1224\"><b>Pillar 1: Distribution ↗</b></a>", "<b>40 Points</b>", "Verified HNI Introductions (15)", "Active Demat AUM / SIP Setup (15)", "CA / RIA Channel Signups (10)"],
        ["<a href=\"#page_11\" color=\"#0a1224\"><b>Pillar 2: Commitment ↗</b></a>", "<b>30 Points</b>", "Full-Time Resignation (15)", "40+ hrs/wk Execution Logs (10)", "Board Standup Attendance (5)"],
        ["<a href=\"#page_12\" color=\"#0a1224\"><b>Pillar 3: Tech & Architecture ↗</b></a>", "<b>20 Points</b>", "Engine B Production UI (10)", "RIA Copilot & Bridge Testing (6)", "Security & Audit Cleanliness (4)"],
        ["<a href=\"#page_13\" color=\"#0a1224\"><b>Pillar 4: Scale & Efficiency ↗</b></a>", "<b>10 Points</b>", "Zero-Burn Infra Management (4)", "CAC Optimization < INR 1,500 (3)", "Ops Automation (3)"]
    ]
    story.append(build_data_table(pillar_headers, pillar_rows, [115, 75, 120, 115, 106], styles))
    story.append(Spacer(1, 3))

    cadence_headers = ["Review Milestone", "Evaluation Cadence", "Audit Mechanism", "Governing Body"]
    cadence_rows = [
        ["Weekly Standup Check-in", "Alternate Friday 6:00 PM IST", "Jira ticket velocity & GitHub PR review", "Workstream Leads"],
        ["Monthly Scorecard Review", "Last calendar day of month", "Verification of Demat AUM and production uptime", "Priyankit Raj (Founder)"],
        ["Phase Gate Audit & Allotment", "Day 90, Day 180, Day 270", "Full 100-point rubric compilation and MCA filing", "Crucible Board of Directors"]
    ]
    story.append(build_data_table(cadence_headers, cadence_rows, [125, 130, 145, 131], styles))
    story.append(Spacer(1, 3))

    story.append(build_takeaway_card(
        "Fiduciary Logic Behind the 4-Pillar Weights",
        [
            "<b>1. Commercial Grounding (70% Core):</b> Distribution (40) and Commitment (30) represent 70% of the entire evaluation, ensuring that commercial traction drives equity allocation.",
            "<b>2. Technical Pragmatism (20% Tech):</b> Technology is essential, but building features that clients do not use is penalized. Tech points are tied directly to production deployments.",
            "<b>3. Objective Scoring:</b> Every sub-criteria has predefined verification evidence, eliminating subjective debates during quarterly reviews."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 2.5))

    story.append(build_attestation_footer("4-Pillar scoring matrix adopted as official corporate evaluation standard under Board Resolution.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 10: PILLAR 1 BREAKDOWN: DISTRIBUTION & CLIENT TRACTION (40 PTS)
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 10 // PILLAR 1 SPECIFICATION",
        "Pillar 1 Breakdown: Distribution & Client Traction (40 Points)",
        "The Commercial Lifeblood: Direct Demat Onboarding, Channel Signups, and the CA 70:30 Partnership Tier",
        styles, CONTENT_WIDTH
    ))

    kpi_p10 = [
        {'label': "PILLAR 1 WEIGHT", 'stat': "40 Points", 'sub': "Single largest determinant<br/>of contributor equity earn-out", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "DIRECT DEMAT AUM", 'stat': "Direct Custody", 'sub': "Zero fund pooling; all assets<br/>held in client personal Demat", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "CA PARTNERSHIP TIER", 'stat': "70:30 Split", 'sub': "70% advisory fee retained;<br/>30% shared with CA channel", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p10, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("10. Distribution Architecture: Converting Wealth Network into Enterprise Value", styles['SectionHead']))
    story.append(Paragraph(
        "Pillar 1 rewards contributors who generate verifiable wealth distribution. In SEBI-regulated advisory, client funds are never pooled by the corporate entity—they reside in the client's own direct Demat account at registered depositories (CDSL/NSDL) through SEBI-registered brokers (Zerodha, Angel One, IIFL).",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    dist_headers = ["Lead Journey Stage", "Channel Partner Verification", "Regulatory Demat Safeguard", "Score Attribution Rule"]
    dist_rows = [
        ["Stage 1: Lead Capture", "CA / RIA Referral Form submission", "NISM Risk Profiler completed", "2 Points per verified HNI lead"],
        ["Stage 2: Demat Onboarding", "KYC & KRA Verification completed", "Direct Demat Account linking", "5 Points per active broker integration"],
        ["Stage 3: Capital Deployment", "Capital deployed into Crucible portfolios", "Broker STP / Trade confirmation ledger", "8 Points per INR 10 Lakhs deployed"],
        ["Stage 4: Recurring SIP", "Monthly algorithmic SIP established", "Automated Mandate confirmation", "5 Points per INR 50,000 monthly SIP"]
    ]
    story.append(build_data_table(dist_headers, dist_rows, [115, 140, 140, 136], styles))
    story.append(Spacer(1, 4))

    ca_headers = ["Channel / Client Segment", "Target AUM / Terms", "Regulatory SLA / Standard", "Pillar 1 Credit"]
    ca_rows = [
        ["Direct CA Referral Network", "70% Crucible / 30% CA Channel Partner", "Sub-broker / Referral Agreement signed", "5 Points per signed firm"],
        ["Master RIA Regional Distributor", "60% Crucible / 40% Master Distributor", "SEBI Registered RIA B2B Deed", "10 Points per distributor"],
        ["Mass Affluent & Factor Clients", "INR 10L - 25L deployed in Crucible Algo", "Direct Broker Demat Client Master Report", "3 Points per verified client"],
        ["Emerging HNI & Tactical Portfolios", "INR 25L - 1 Cr deployed in Wealth Models", "Multi-Asset Tactical Allocation Mandate", "6 Points per verified client"],
        ["Ultra HNI & Institutional Family Office", "Above INR 1 Cr (Direct Advisory Mandate)", "Discretionary Quantitative Strategy SLA", "12 Points per verified client"],
        ["Family Office Multi-Asset Mandate", "INR 5 Cr+ Discretionary Quant Allocation", "SEBI Regulated Mandate Deed", "15 Points per allocation"]
    ]
    story.append(build_data_table(ca_headers, ca_rows, [125, 135, 145, 126], styles))
    story.append(Spacer(1, 3.5))

    story.append(build_takeaway_card(
        "Pillar 1 Compliance & Fiduciary Standards",
        [
            "<b>1. Zero Money Laundering Risk:</b> Direct Demat custody guarantees 100% PMLA compliance. Crucible never handles client cash, eliminating operational fraud risk.",
            "<b>2. Scalable Partner Channels:</b> Partnering with CAs and RIAs leverages established trust networks, lowering client acquisition costs (CAC) below INR 1,500 per HNI.",
            "<b>3. Verifiable Credit:</b> Every rupee of AUM is tracked automatically via broker API webhooks, ensuring immediate and undisputed scoring attribution.",
            "<b>4. Complete Audit Trail:</b> Every allocation is mapped to real client Demats, ensuring zero ambiguity during scoring reviews."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Distribution models fully comply with SEBI (Investment Advisers) Regulations 2013 code of conduct.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 11: PILLAR 2 BREAKDOWN: COMMITMENT & OPPORTUNITY COST (30 PTS)
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 11 // PILLAR 2 SPECIFICATION",
        "Pillar 2 Breakdown: Commitment & Opportunity Cost (30 Points)",
        "The Full-Time Crucible: Corporate Resignation, 40+ Hours/Week, and Risk Parity with Founder",
        styles, CONTENT_WIDTH
    ))

    kpi_p11 = [
        {'label': "PILLAR 2 WEIGHT", 'stat': "30 Points", 'sub': "Measures full-time dedication<br/>and corporate opportunity cost", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "FOUNDER RISK PARITY", 'stat': "100% Risk", 'sub': "Priyankit gave up executive career<br/>and carries sole criminal liability", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "PART-TIME CEILING", 'stat': "Max 10 Pts", 'sub': "Retaining corporate job caps<br/>Pillar 2 score at 10/30 points", 'bg_color': CORAL_BG, 'border_color': CORAL_WARN, 'stat_style': 'CardStatRed'}
    ]
    story.append(build_kpi_cards(kpi_p11, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("11. Commitment & Opportunity Cost Parity", styles['SectionHead']))
    story.append(Paragraph(
        "In startup equity negotiations, contributors frequently compare their current corporate compensation to expected equity upside. However, <b>true equity value is earned by absorbing risk</b>. An individual who maintains a comfortable salaried position with health insurance and steady monthly income cannot expect equal equity with a founder who has staked their entire livelihood on the enterprise.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    risk_headers = ["Stakeholder Profile", "Day-Job Compensation", "Risk Borne for Crucible", "Statutory Exposure", "Equity Eligibility Ceiling"]
    risk_rows = [
        ["Founder & MD (Priyankit)", "Zero corporate salary (100% sweat)", "Entire net worth, personal reputation", "100% Personal & Criminal SEBI Liability", "<b>Promoter Ordinary Majority</b>"],
        ["Full-Time Contributor", "Resigns salaried corporate role", "Foregoes monthly corporate pay", "Corporate contractual obligations", "<b>Up to 100% of Contributor Pool</b>"],
        ["Part-Time Contributor", "Retains 100% of corporate salary", "Zero personal financial downside", "Zero fiduciary liability", "<b>Capped at Tranche 1 / Track B BD</b>"]
    ]
    story.append(build_data_table(risk_headers, risk_rows, [110, 110, 115, 105, 91], styles))
    story.append(Spacer(1, 4))

    p2_rubric_headers = ["Sub-Criteria", "Max Points", "Verification Source", "Fulfillment Condition"]
    p2_rubric_rows = [
        ["Corporate Resignation", "15 Points", "Signed Relieving Letter & Form 16 Exit", "Complete severance of outside employment"],
        ["Weekly Execution Hours", "10 Points", "GitHub Commits, Jira, CRM Logs", "40+ hours/week documented active work"],
        ["Board & Sprint Presence", "5 Points", "Daily Standup & Weekly Sprint attendance", "95%+ attendance across scheduled meetings"]
    ]
    story.append(build_data_table(p2_rubric_headers, p2_rubric_rows, [125, 75, 165, 166], styles))
    story.append(Spacer(1, 4))

    trans_headers = ["Transition Stage", "Required Legal Undertaking", "Verification Standard", "Corporate Action"]
    trans_rows = [
        ["Pre-Transition Moonlighting", "Formal Disclosure of Salaried Role", "Non-conflict undertaking signed", "Eligible for Tranche 1 only"],
        ["Resignation Tender", "Copy of resignation email to employer", "Proof of formal notice period start", "Conditional Tranche 2 qualification"],
        ["Formal Employment Exit", "Relieving Letter and Service Certificate", "Verification by Company Secretary", "Unlocks Tranche 2 reverse vesting"],
        ["Crucible Full-Time Service", "Execution of Director / Executive Deed", "Full-time payroll / statutory registration", "Formal Shareholder Confirmation"]
    ]
    story.append(build_data_table(trans_headers, trans_rows, [125, 140, 136, 130], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Pillar 2 Fiduciary Principles",
        [
            "<b>1. Fairness to Risk-Takers:</b> Rewarding part-time contributors equally with full-time executives is deeply unfair and destroys team morale.",
            "<b>2. Absolute Transparency:</b> Contributors know upfront that if they cannot resign, they will score 10/30 in Pillar 2. They can still earn equity in Pillar 1 and 3, but their ceiling is transparent.",
            "<b>3. The Cash Alternative:</b> For those who need immediate cash flow, Track B offers 15% - 30% cash commissions without any pressure to quit their day job."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Opportunity cost evaluation verified against documented proof of employment transition.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 12: PILLAR 3 BREAKDOWN: ARCHITECTURE & CORE IP (20 PTS)
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 12 // PILLAR 3 SPECIFICATION",
        "Pillar 3 Breakdown: Architecture, Core IP & Tech Execution (20 Points)",
        "Engine A (Algo IP) vs Engine B (Sapt Alpha UI), Technical Deliverables, and IP Ownership Protection",
        styles, CONTENT_WIDTH
    ))

    kpi_p12 = [
        {'label': "PILLAR 3 WEIGHT", 'stat': "20 Points", 'sub': "Architecture, frontend systems,<br/>and algorithmic bridge execution", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "CORE ALGO IP", 'stat': "100% Crucible", 'sub': "Engine A proprietary quant IP<br/>retained by company treasury", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "WORK-FOR-HIRE", 'stat': "Deed Required", 'sub': "All contributor code assigned<br/>to Crucible Technologies Pvt Ltd", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'}
    ]
    story.append(build_kpi_cards(kpi_p12, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("12. Technical Architecture & Intellectual Property Governance", styles['SectionHead']))
    story.append(Paragraph(
        "Crucible Technologies operates a dual-engine architecture. <b>Engine A</b> represents the proprietary quantitative algorithmic IP developed by Priyankit Raj. <b>Engine B (Sapt Alpha)</b> represents the client-facing wealth advisory interface and RIA Copilot. All software written by contributors is executed under formal <b>Work-for-Hire Assignment Agreements</b>.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    tech_headers = ["Architecture Component", "Tech Stack & Framework", "Compliance Standard", "IP Ownership Status", "Score Weight"]
    tech_rows = [
        ["Engine A Core (Algo IP)", "Python 3.12 / Rust Core / NumPy", "Encrypted Model Weights", "100% Crucible Sovereign IP", "Pre-existing IP"],
        ["Engine B Frontend UI", "Next.js 14 / TypeScript / Tailwind", "OWASP Top 10, Auth0 MFA", "Work-for-Hire Assigned to Crucible", "10 Points"],
        ["RIA Copilot & Backoffice", "FastAPI / Celery / PostgreSQL", "SEBI Audit Trail, ISO 27001", "Crucible Proprietary Asset", "6 Points"],
        ["Broker Execution Bridge", "Zerodha / Angel One API Bridge", "Zero-Loss Paper Trading", "Crucible Infrastructure", "4 Points"]
    ]
    story.append(build_data_table(tech_headers, tech_rows, [115, 120, 115, 115, 66], styles))
    story.append(Spacer(1, 4))

    qa_headers = ["Quality Metric", "Threshold Requirement", "Automated Tooling", "Acceptance Impact"]
    qa_rows = [
        ["Test Coverage", ">80% Unit & Integration Coverage", "Jest & PyTest CI Pipeline", "Mandatory for PR Merge"],
        ["Security Vulnerabilities", "Zero High / Critical CVEs", "SonarQube & Snyk Security Scanner", "Blocks production deployment"],
        ["API Latency", "<150ms P99 execution latency", "Datadog / Prometheus monitoring", "Requisite for algorithmic trading"],
        ["Disaster Recovery & Backup", "RPO < 5 mins, RTO < 15 mins", "Automated WAL archiving & S3 replicas", "Requisite for SEBI tech audit"]
    ]
    story.append(build_data_table(qa_headers, qa_rows, [115, 140, 136, 140], styles))
    story.append(Spacer(1, 3.5))

    repo_headers = ["Repository Asset", "Access Control Tier", "Branch Protection Rules", "IP Assignment Instrument"]
    repo_rows = [
        ["crucible-algo-core", "Founder & Lead Quant Only", "Signed commits, strict linear history", "Crucible Sole Proprietary Asset"],
        ["sapt-alpha-web", "Core Tech Contributors", "Require 2 approvals + CI passing", "Statutory Work-for-Hire Deed"],
        ["ria-copilot-api", "Core Backend Contributors", "Zero direct push to main; automated tests", "Crucible Software Assignment"],
        ["wealth-ops-infra", "DevOps & Lead Infrastructure", "Terraform state encrypted, IAM roles", "Corporate Infrastructure Asset"]
    ]
    story.append(build_data_table(repo_headers, repo_rows, [115, 130, 145, 141], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Pillar 3 IP & Governance Standards",
        [
            "<b>1. Absolute IP Assignment:</b> Under the Indian Copyright Act, 1957, every line of code written by contributors must be assigned to Crucible Technologies Private Limited via written deed.",
            "<b>2. Production Focus:</b> Tech points are awarded only when code is merged, tested, and running live in production—never for local prototypes or Figma mockups.",
            "<b>3. Zero Vendor Lock-In:</b> All architecture follows open standards and microservice boundaries, ensuring seamless team expansion."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("IP assignments executed via statutory deed under Section 19 of the Copyright Act, 1957.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 13: PILLAR 4 BREAKDOWN: SCALE & CAPITAL EFFICIENCY (10 PTS)
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 13 // PILLAR 4 SPECIFICATION",
        "Pillar 4 Breakdown: Operational Scale & Capital Efficiency (10 Points)",
        "Zero-Burn Infrastructure, Automated Back-Office, and Unit Economics Optimization",
        styles, CONTENT_WIDTH
    ))

    kpi_p13 = [
        {'label': "PILLAR 4 WEIGHT", 'stat': "10 Points", 'sub': "Rewards capital discipline,<br/>automation, and low-burn ops", 'bg_color': AMBER_BG, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "INFRASTRUCTURE BURN", 'stat': "Near Zero", 'sub': "Serverless & automated tooling<br/>saving INR 1.6L/month in ops", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "CLIENT ACQUISITION", 'stat': "< INR 1,500", 'sub': "Organic CA/RIA referral model<br/>delivering venture-tier payback", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'}
    ]
    story.append(build_kpi_cards(kpi_p13, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("13. Capital Efficiency: Building a Resilient, High-Margin Enterprise", styles['SectionHead']))
    story.append(Paragraph(
        "While many startups burn cash on bloated teams and expensive SaaS tools, Crucible Technologies prioritizes <b>extreme capital efficiency</b>. Pillar 4 rewards contributors who build automated systems that eliminate operational headcount, reduce client acquisition costs, and extend corporate runway without premature equity dilution.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    ops_headers = ["Operational Function", "Traditional Wealth Firm Cost", "Crucible Automated System", "Monthly Cash Saved", "Score Credit"]
    ops_rows = [
        ["Client Factsheet Reporting", "INR 45,000/mo (Manual Ops)", "Automated ReportLab PDF Pipeline", "INR 45,000/mo", "3 Points"],
        ["Portfolio Rebalancing", "INR 60,000/mo (Advisory Assoc)", "Algorithmic Drift Calculation Engine", "INR 60,000/mo", "3 Points"],
        ["Client KYC & Onboarding", "INR 30,000/mo (Agency Fee)", "API-integrated KRA Pipeline", "INR 30,000/mo", "2 Points"],
        ["Regulatory Audit Logging", "INR 25,000/mo (External Audit)", "Automated Immutable DB Audit Trail", "INR 25,000/mo", "2 Points"]
    ]
    story.append(build_data_table(ops_headers, ops_rows, [115, 120, 140, 96, 60], styles))
    story.append(Spacer(1, 4))

    margin_headers = ["Financial Metric", "Industry Average", "Crucible Target", "Strategic Advantage"]
    margin_rows = [
        ["Gross Advisory Margin", "55% - 65%", "<b>85% - 90%</b>", "Automated algorithmic delivery eliminates operational salaries"],
        ["Customer Acquisition Cost", "INR 8,000 - 15,000", "<b>< INR 1,500</b>", "CA/RIA channel partners provide warm HNI trust transfers"],
        ["Monthly Breakeven AUM", "INR 25 - 40 Crores", "<b>INR 5 Crores</b>", "Low infrastructure burn enables profitability at early scale"]
    ]
    story.append(build_data_table(margin_headers, margin_rows, [125, 115, 115, 176], styles))
    story.append(Spacer(1, 4))

    infra_headers = ["Cloud Service Layer", "Selected Stack / Provider", "Traditional Monthly Burn", "Crucible Optimized Cost"]
    infra_rows = [
        ["Web & Frontend Hosting", "Vercel Enterprise / Cloudflare Edge", "INR 18,000/mo", "<b>INR 0.00</b> (Optimized Tier)"],
        ["Database & Quant Engine", "AWS RDS Postgres + Hetzner Dedicated", "INR 45,000/mo", "<b>INR 8,500/mo</b> (Direct Baremetal)"],
        ["SMS & WhatsApp API Gateway", "Gupshup / MSG91 API Direct", "INR 15,000/mo", "<b>INR 2,200/mo</b> (Pay-as-you-go)"],
        ["Total Monthly Infrastructure", "Fully Scalable to 500 HNIs", "INR 78,000/mo", "<b>INR 10,700/mo</b> (86% Cash Saved)"]
    ]
    story.append(build_data_table(infra_headers, infra_rows, [125, 140, 136, 130], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Pillar 4 Fiduciary Principles",
        [
            "<b>1. Survival is Strategy:</b> High capital efficiency means Crucible does not rely on venture capital subsidies to survive. The company can operate indefinitely on retained earnings.",
            "<b>2. Scalability via Automation:</b> Automating client reporting and rebalancing allows the firm to service 500+ HNI accounts with zero additional back-office staff.",
            "<b>3. High Valuation Multiples:</b> Bootstrapped, profitable wealth-tech firms command premium valuation multiples (8x - 12x ARR) compared to cash-burning competitors."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Capital efficiency metrics audited via quarterly financial burn reviews.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 14: MATHEMATICAL SCORING ENGINE & WORKED SCENARIOS
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 14 // MATHEMATICAL MECHANICS",
        "Mathematical Mechanics: Scoring Engine & Contributor Equations",
        "Deterministic Formulas, Phase Unlock Calculations, and 3 Realistic Founder Scenarios",
        styles, CONTENT_WIDTH
    ))

    kpi_p14 = [
        {'label': "SCORING MAXIMUM", 'stat': "100 Points", 'sub': "Sum of all 4 evaluation pillars<br/>measured at phase conclusion", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "TRANCHE POOL SHARE", 'stat': "33.33% Pool", 'sub': "Each tranche represents exactly<br/>one-third of contributor pool", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "UNEARNED FORMULA", 'stat': "(100 - Score)%", 'sub': "Automatically reverts to corporate<br/>treasury to protect cap table", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p14, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("14. Mathematical Formulas Governing the Dynamic Performance Pool", styles['SectionHead']))
    story.append(Paragraph(
        "Equity earn-out is governed by a transparent mathematical equation. For each phase <i>i</i> (where <i>i</i> ∈ {1, 2, 3}), the equity percentage awarded to Contributor <i>k</i> is calculated as: "
        "<b>Equity Earned<sub>i,k</sub> = (Score<sub>i,k</sub> / 100) × 33.33% × Pool Weight<sub>k</sub></b>. "
        "Unearned equity: <b>Treasury Reversion<sub>i</sub> = [1 - (Total Score<sub>i</sub> / 100)] × 33.33%</b>.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    case_headers = ["Contributor Scenario", "P1 Score (Pilot)", "P2 Score (Full-Time)", "P3 Score (Scale)", "Total Pool Earned", "Treasury Reversion"]
    case_rows = [
        ["Scenario A: High-Growth Full-Time (Sourav)", "88 Pts (29.3%)", "92 Pts (30.7%)", "90 Pts (30.0%)", "<b>90.0% of Pool</b>", "10.0% to Treasury"],
        ["Scenario B: Part-Time Moonlighter", "70 Pts (23.3%)", "0 Pts (Failed Resignation Gate)", "25 Pts (8.3%)", "<b>31.6% of Pool</b>", "68.4% to Treasury"],
        ["Scenario C: Pure Cash BD Channel (Track B)", "N/A (Opted for Cash)", "N/A (No Resignation)", "N/A (Cash Fee)", "<b>0.0% Equity</b>", "100.0% to Treasury"]
    ]
    story.append(build_data_table(case_headers, case_rows, [140, 75, 85, 75, 80, 76], styles))
    story.append(Spacer(1, 4))

    step_headers = ["Phase Window", "Milestone Achievements", "Pillar Breakdown", "Tranche Unlock Result"]
    step_rows = [
        ["Phase 1: Pre-Launch", "Engine B UI live, 5 HNI beta users onboarded", "Dist: 32/40 | Comm: 10/30 | Tech: 18/20 | Scale: 8/10", "Score: 68 Pts -> Earns 22.7% of Pool"],
        ["Phase 2: Resignation", "Resigns corporate job, 45 hrs/wk, 4-yr reverse vesting", "Dist: 35/40 | Comm: 30/30 | Tech: 19/20 | Scale: 9/10", "Score: 93 Pts -> Earns 31.0% of Pool"],
        ["Phase 3: Revenue Scale", "Reaches INR 10 Cr AUM, INR 50L ARR milestone", "Dist: 38/40 | Comm: 30/30 | Tech: 20/20 | Scale: 10/10", "Score: 98 Pts -> Earns 32.7% of Pool"]
    ]
    story.append(build_data_table(step_headers, step_rows, [110, 160, 150, 111], styles))
    story.append(Spacer(1, 4))

    claw_headers = ["Departure Scenario", "Elapsed Full-Time Service", "Vested Equity Status", "Clawback / Reversion Effect"]
    claw_rows = [
        ["Early Exit at Month 6", "6 Months (Prior to 1-Yr Cliff)", "<b>0.0% Vested</b>", "100% of Tranche 2 clawed back to Treasury"],
        ["Exit at Month 18", "18 Months (Post 1-Yr Cliff)", "<b>37.5% Vested</b>", "62.5% of Tranche 2 clawed back; unearned forfeited"],
        ["Exit at Month 36", "36 Months (Linear Vesting)", "<b>75.0% Vested</b>", "25.0% of Tranche 2 clawed back; retains earned pool"],
        ["Normal Completion Month 48", "48 Months (Fully Vested)", "<b>100.0% Vested</b>", "Zero clawback; permanent registered shareholder"]
    ]
    story.append(build_data_table(claw_headers, claw_rows, [125, 130, 125, 151], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Mathematical Truth of the Crucible Engine",
        [
            "<b>1. 100% Deterministic:</b> There is zero room for political maneuvering, backroom promises, or subjective disputes. The mathematical equation decides the equity.",
            "<b>2. Generous to Deliverers:</b> A contributor who resigns and hits their numbers can earn over 90% of their target pool allocation.",
            "<b>3. Protective of Company:</b> A contributor who disappears after Phase 1 forfeits Tranches 2 and 3 automatically, leaving the cap table clean."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Mathematical scoring model verified for cap table mathematical integrity.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 15: THE DUAL-TRACK COMMERCIAL PATHWAY
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 15 // COMMERCIAL PATHWAYS",
        "The Dual-Track Commercial Pathway: Equity Partner vs. Cash BD Partner",
        "Aligning Career Realities: Track A (Long-Term Sweat Equity) vs. Track B (Instant Liquid Cash BD Commissions)",
        styles, CONTENT_WIDTH
    ))

    kpi_p15 = [
        {'label': "TRACK A: STRATEGIC EQUITY", 'stat': "Co-Builder Path", 'sub': "Requires corporate resignation<br/>and long-term reverse vesting", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "TRACK B: CASH BD PARTNER", 'stat': "Liquid Cash Path", 'sub': "15% - 30% recurring cash fees<br/>Zero corporate resignation required", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "PSYCHOLOGICAL HARMONY", 'stat': "Zero Friction", 'sub': "Every contributor selects the path<br/>matching their life situation", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p15, [173, 179, 179], styles))
    story.append(Spacer(1, 3))

    story.append(create_decision_tree_diagram(CONTENT_WIDTH, 120))
    story.append(Spacer(1, 3))

    story.append(Paragraph("15. Dual-Track Architecture: Respecting Diverse Career Realities", styles['SectionHead']))
    story.append(Paragraph(
        "Not every professional is in a financial position to resign from a high-paying corporate role to pursue startup equity. Crucible resolves this tension through the <b>Dual-Track Commercial Pathway</b>. Contributors choose either Track A (Equity Co-Builder) or Track B (Cash BD Distribution Partner).",
        styles['DocBody']
    ))
    story.append(Spacer(1, 2.5))

    dual_headers = ["Feature Dimension", "Track A: Strategic Equity Partner", "Track B: Cash BD Distribution Partner", "Optimal Contributor Fit"]
    dual_rows = [
        ["Compensation Vehicle", "Performance Equity Pool (Tranches 1-3)", "<b>15% - 30% Cash Commission</b> on fees", "Track B: Needs monthly liquid cash"],
        ["Employment Obligation", "Mandatory Resignation by Phase 2", "<b>Zero resignation needed (Moonlight OK)</b>", "Track B: Retains salaried MNC role"],
        ["Legal Agreement", "Shareholder Agreement + Demat Lock-In", "Simple Channel Partner Service SLA", "Track B: Zero legal complications"],
        ["Vesting / Clawback", "4-Year Reverse Vesting (1-Yr Cliff)", "<b>Zero vesting (Paid monthly on invoice)</b>", "Track B: Instant gratification"],
        ["Regulatory Demat Binding", "Subject to SEBI IA / SHA covenants", "Direct referral disclosure (Zero liability)", "Track B: Complete legal independence"],
        ["Upside Potential", "Long-term capital gains on exit / IPO", "Predictable recurring monthly cash flow", "Track A: High-risk appetite"]
    ]
    story.append(build_data_table(dual_headers, dual_rows, [110, 140, 140, 141], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Fiduciary Logic of the Dual-Track Pathway",
        [
            "<b>1. Zero Resentment:</b> Moonlighters are not pressured to quit jobs they need; full-timers are not diluted by part-timers. Both receive fair compensation.",
            "<b>2. Immediate Cash Distribution:</b> Track B BD partners earn 15% - 30% of gross advisory and SaaS revenue generated from their introductions, paid directly to their bank accounts.",
            "<b>3. Clean Governance:</b> Track B partners do not appear on the cap table, eliminating shareholder disputes and keeping the corporate registry lean.",
            "<b>4. Seamless Migration:</b> A Track B partner who later decides to resign their corporate role may transition into Track A equity pool upon formal Board approval."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Dual-track options formalised via bespoke bilateral engagement deeds.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 16: FINANCIAL PROJECTIONS & CASH BD ECONOMICS
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 16 // FINANCIAL ECONOMICS",
        "Concrete Financial Projections & Cash BD Commission Schedules",
        "AUM Economics: INR 5 Cr to INR 50 Cr Scaling Scenarios, Revenue Models, and BD Cash Payouts",
        styles, CONTENT_WIDTH
    ))

    kpi_p16 = [
        {'label': "ADVISORY FEE MODEL", 'stat': "1.0% of AUM", 'sub': "Industry-standard management<br/>and advisory fee benchmark", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "BD CASH COMMISSION", 'stat': "15% - 30%", 'sub': "Direct revenue share paid<br/>monthly to distribution partners", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "NET CORPORATE MARGIN", 'stat': "70% Retained", 'sub': "Crucible retains 70%+ of fees<br/>funding tech, algo, and profits", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p16, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("16. Commercial Unit Economics: Sustainable Wealth Generation", styles['SectionHead']))
    story.append(Paragraph(
        "Crucible's wealth advisory model operates on an institutional 1.0% annual management fee benchmark, paired with performance fees where applicable. For Track B Cash BD Partners, commissions are paid as a percentage of gross fees collected from introduced clients, creating a lucrative recurring revenue annuity.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    aum_headers = ["Firm Live AUM", "Gross Annual Fees (1.0%)", "Track B Commission Pool (30%)", "Crucible Retained (70%)", "Partner Payout per INR 1 Cr AUM"]
    aum_rows = [
        ["INR 5 Crores", "INR 5,00,000", "INR 1,50,000", "INR 3,50,000", "<b>INR 30,000 / year</b> (Recurring)"],
        ["INR 10 Crores", "INR 10,00,000", "INR 3,00,000", "INR 7,00,000", "<b>INR 30,000 / year</b> (Recurring)"],
        ["INR 25 Crores", "INR 25,00,000", "INR 7,50,000", "INR 17,50,000", "<b>INR 30,000 / year</b> (Recurring)"],
        ["INR 50 Crores", "INR 50,00,000", "INR 15,00,000", "INR 35,00,000", "<b>INR 30,000 / year</b> (Recurring)"]
    ]
    story.append(build_data_table(aum_headers, aum_rows, [95, 115, 115, 105, 101], styles))
    story.append(Spacer(1, 4))

    tier_headers = ["Distribution Tier", "Introduced AUM Volume", "Gross Commission %", "Monthly Payout Example", "Contractual Term"]
    tier_rows = [
        ["Tier 1: Associate Partner", "Up to INR 2 Crores", "15% of Advisory Fees", "INR 2,500 / month", "12 Months Renewable"],
        ["Tier 2: Senior BD Partner", "INR 2 Cr - INR 10 Crores", "22.5% of Advisory Fees", "INR 9,375 / month", "24 Months Renewable"],
        ["Tier 3: Master Distributor", "Above INR 10 Crores", "<b>30.0% of Advisory Fees</b>", "<b>INR 25,000+ / month</b>", "36 Months Renewable"]
    ]
    story.append(build_data_table(tier_headers, tier_rows, [110, 115, 105, 100, 101], styles))
    story.append(Spacer(1, 4))

    flow_headers = ["Billing Cycle Step", "Operational Action", "Accounting Verification", "Disbursement Timeline"]
    flow_rows = [
        ["1. AUM Value Capture", "Broker API pulls average monthly NAV", "Verified Depository statement", "Day 1 of following month"],
        ["2. Fee Invoice Raised", "Advisory fee debited via direct broker STP", "GST invoice issued to client", "Day 5 of following month"],
        ["3. BD Ledger Credit", "Track B partner account credited with 15-30%", "Internal commission sub-ledger", "Day 7 of following month"],
        ["4. Cash Disbursement", "Direct NEFT bank transfer to partner bank account", "Form 16A TDS certificate issued", "Day 10 of following month"]
    ]
    story.append(build_data_table(flow_headers, flow_rows, [110, 145, 140, 136], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Commercial Takeaways for BD Partners",
        [
            "<b>1. True Recurring Cash Flow:</b> As long as the client remains invested with Crucible, the partner receives their commission monthly without performing operational work.",
            "<b>2. Zero Capital Risk:</b> BD partners carry zero downside risk, invest zero capital, and incur zero liability for portfolio fluctuations.",
            "<b>3. Clear Regulatory Path:</b> All referral agreements are structured under SEBI compliant client introduction models."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Financial projections based on conservative 1.0% annual advisory fee model.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 17: FIDUCIARY SAFEGUARDS & REGULATORY COMPLIANCE
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 17 // REGULATORY COMPLIANCE",
        "Fiduciary Protection: Statutory Liability, SEBI & MCA Compliance",
        "SEBI (IA) Regulations 2013, Net Worth Capital Adequacy, Prevention of Money Laundering, and Personal Liability",
        styles, CONTENT_WIDTH
    ))

    kpi_p17 = [
        {'label': "SEBI REGISTRATION", 'stat': "IA Regs 2013", 'sub': "Strict fiduciary code of conduct<br/>and client suitability audits", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "STATUTORY LIABILITY", 'stat': "Priyankit Raj", 'sub': "Sole Principal Officer carrying<br/>personal regulatory liability", 'bg_color': CORAL_BG, 'border_color': CORAL_WARN, 'stat_style': 'CardStatRed'},
        {'label': "CLIENT ASSET CUSTODY", 'stat': "Direct Demat", 'sub': "Zero fund pooling; complete<br/>PMLA & SEBI safety adherence", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'}
    ]
    story.append(build_kpi_cards(kpi_p17, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("17. Regulatory Architecture & Criminal Liability Exposure", styles['SectionHead']))
    story.append(Paragraph(
        "Operating an algorithmic wealth-technology business in India is subject to strict regulatory supervision by the Securities and Exchange Board of India (SEBI). Violations of investment advisor regulations, fraudulent algorithmic practices, or mis-selling carry <b>both civil fines and criminal prosecution under Section 24 of the SEBI Act, 1992</b>.",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "Crucible's governance structure strictly protects the company and its contributors by placing compliance directly under the statutory Managing Director, ensuring that all marketing materials, advisory models, and client agreements meet institutional legal standards.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    sebi_headers = ["SEBI Regulation", "Statutory Requirement", "Liability Borne By", "Contributor Protection Mechanism"]
    sebi_rows = [
        ["SEBI (IA) Reg 7", "Net Worth Capital Adequacy (INR 50 Lakhs)", "Promoter / Corporate Entity", "Zero Contributor personal capital call"],
        ["SEBI (IA) Reg 13", "Fiduciary Code of Conduct & Suitability", "Principal Officer (Priyankit)", "Mandatory Risk-Profiling automation"],
        ["SEBI Fraud Regulations", "Strict Prohibition of Fraudulent Trade / Front-running", "Managing Director & Board", "Immutable algorithmic audit logging"],
        ["PMLA Act, 2002", "KYC Verification & Anti-Money Laundering", "Principal Officer & Compliance", "Direct Depository (CDSL/NSDL) custody"],
        ["FATCA & CRS Compliance", "Foreign Account Tax Compliance & Demat Due Diligence", "Compliance Officer & CS", "Statutory depository audit trail"]
    ]
    story.append(build_data_table(sebi_headers, sebi_rows, [110, 150, 131, 140], styles))
    story.append(Spacer(1, 4))

    mca_headers = ["Statutory Filing / Audit Item", "Governing Section / Rule", "Filing Instrument", "Statutory Responsibility"]
    mca_rows = [
        ["Annual IA Compliance Audit", "SEBI (IA) Reg 19", "Independent Practicing CA Report", "SEBI Inspection Division"],
        ["Cybersecurity Systems Audit", "SEBI Cyber Framework", "CERT-In Empanelled Auditor Report", "SEBI Tech Advisory Committee"],
        ["Register of Members & Shares", "Sec 88 Companies Act 2013", "Statutory Form MGT-1 Register", "Company Secretary / MD"],
        ["Annual RoC Return", "Sec 92 Companies Act 2013", "Form MGT-7 with MCA Portal", "Crucible Board of Directors"],
        ["Audited Financial Statements", "Sec 137 Companies Act 2013", "Form AOC-4 with Audit Report", "Statutory Independent Auditor"],
        ["Board Minutes Book (Form MGT-14)", "Sec 118 Companies Act 2013", "Signed Corporate Minutes Book", "Crucible Board of Directors"]
    ]
    story.append(build_data_table(mca_headers, mca_rows, [130, 120, 140, 141], styles))
    story.append(Spacer(1, 3.5))

    story.append(build_takeaway_card(
        "Fiduciary Principles of Regulatory Defense",
        [
            "<b>1. Liability Follows the Title:</b> Part-time contributors cannot bear SEBI criminal liability. Therefore, they cannot demand operational voting vetoes that could cause regulatory non-compliance.",
            "<b>2. Absolute Segregation of Funds:</b> By maintaining 100% direct Demat custody, Crucible eliminates any possibility of commingling client funds, providing bulletproof legal defense.",
            "<b>3. Institutional Fiduciary Duty:</b> Every algorithm is rigorously tested and backtested before live capital deployment to prevent reckless trading.",
            "<b>4. Complete Statutory Independence:</b> Operational control remains vested in the Managing Director to ensure uninterrupted compliance with MCA and SEBI statutes."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Governance architecture fully aligned with SEBI (Investment Advisers) Regulations, 2013.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 18: CORPORATE GOVERNANCE & BOARD RESERVED MATTERS
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 18 // BOARD GOVERNANCE",
        "Corporate Governance, Board Composition & Promoter Reserved Matters",
        "Articles of Association Governance, Board Powers, Casting Votes, and Minority Protection",
        styles, CONTENT_WIDTH
    ))

    kpi_p18 = [
        {'label': "BOARD COMPOSITION", 'stat': "Promoter Led", 'sub': "Priyankit Raj (Managing Director)<br/>with full operational authority", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "CASTING VOTE", 'stat': "MD Authority", 'sub': "Decisive casting vote in any<br/>board deadlock under AoA", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "RESERVED MATTERS", 'stat': "Sovereign Veto", 'sub': "Promoter veto on core IP,<br/>debt, and capital structure", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'}
    ]
    story.append(build_kpi_cards(kpi_p18, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("18. Board Governance & Articles of Association Structure", styles['SectionHead']))
    story.append(Paragraph(
        "Under the Companies Act, 2013, the Board of Directors manages the business of the company. To prevent shareholder deadlocks and ensure smooth operations, Crucible's Articles of Association (AoA) establish clear board guidelines, promoter reserved matters, and deadlock resolution mechanisms.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    board_headers = ["Governance Action", "Governing Section", "Promoter Reserved Authority", "Contributor Board Participation"]
    board_rows = [
        ["Managing Director Appointment / Removal", "Sec 196 CA 2013", "<b>Absolute Promoter Veto</b>", "Zero Contributor override"],
        ["Performance Pool Milestone Sign-Off", "Sec 62 CA 2013", "Signed off per documented rubric", "Full audit & review rights"],
        ["Incurring Corporate Debt > INR 5 Lakhs", "Sec 179 CA 2013", "<b>Promoter Reserved Approval</b>", "Advisory board input"],
        ["Intellectual Property Sale / License", "Sec 180 CA 2013", "<b>Absolute Promoter Veto (IP secured)</b>", "Zero third-party encumbrance"],
        ["Employee Stock Option Plan (ESOP)", "Sec 62(1)(b) CA 2013", "Promoter-approved pool creation", "Contributor pool beneficiary rights"]
    ]
    story.append(build_data_table(board_headers, board_rows, [130, 95, 150, 156], styles))
    story.append(Spacer(1, 4))

    aoa_headers = ["AoA Clause / Deadlock Rule", "Corporate Matter Covered", "Statutory Section", "Protective Function"]
    aoa_rows = [
        ["Clause 28 (Board Powers)", "Executive management of corporate business", "Sec 179 Companies Act 2013", "Affirms MD decisive authority"],
        ["Clause 42 (Casting Vote)", "Managing Director casting vote on deadlocks", "Table F Article 68 Model", "Prevents 50-50 operational deadlock"],
        ["Clause 55 (Share Transfer)", "Right of First Refusal (ROFR) on transfers", "Sec 58 Companies Act 2013", "Prevents unapproved 3rd-party transfers"],
        ["Clause 68 (Director Indemnity)", "Indemnification for bona fide corporate acts", "Sec 197 Companies Act 2013", "Protects Managing Director in legal defense"],
        ["Arbitration Protocol", "Dispute resolution seated in Mumbai, MH", "Arbitration Act 1996", "Fast-track 30-day binding resolution"]
    ]
    story.append(build_data_table(aoa_headers, aoa_rows, [125, 135, 135, 136], styles))
    story.append(Spacer(1, 3.5))

    story.append(build_takeaway_card(
        "Fiduciary Principles of Board Stability",
        [
            "<b>1. Decisive Leadership:</b> A startup in a dynamic market cannot be managed by committee. The Managing Director retains the authority to make critical operational decisions quickly.",
            "<b>2. Protection of Core Assets:</b> Crucible's algorithmic IP and proprietary trading models cannot be sold, mortgaged, or licensed away by minority shareholders.",
            "<b>3. Venture Capital Standard:</b> These governance protections mirror the standard Articles of Association required by Tier-1 venture funds (Sequoia, Accel, Matrix)."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Articles of Association drafted in compliance with Companies Act 2013 Schedule I Table F.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 19: OPERATIONAL EXECUTION ROADMAP: 90-DAY SPRINT
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 19 // EXECUTION ROADMAP",
        "Operational Execution Roadmap: 90-Day Sprint to Commercial Launch",
        "Structured Sprint Cycles, Bi-Weekly Milestones, Acceptance Gatekeepers, and Commercial Launch Gate",
        styles, CONTENT_WIDTH
    ))

    kpi_p19 = [
        {'label': "SPRINT DURATION", 'stat': "90 Days", 'sub': "Structured 12-week commercial<br/>sprint to live market pilot", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "CORE OBJECTIVE", 'stat': "Live Pilot", 'sub': "Working product, live broker API,<br/>and 5 verified HNI clients", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "GATE EVALUATION", 'stat': "Day 90 Review", 'sub': "Tranche 1 scoring audit<br/>and Phase 2 qualification", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p19, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("19. Execution Timeline: From Term Sheet Sign-Off to Commercial Traction", styles['SectionHead']))
    story.append(Paragraph(
        "Strategy without execution is a hallucination. Crucible establishes a rigorous <b>90-Day Operational Execution Roadmap</b> broken into bi-weekly sprints. Every sprint produces tangible code, client meetings, or regulatory documentation with clear accountability.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    sprint_headers = ["Sprint Window", "Core Focus Area", "Critical Deliverable Milestone", "Acceptance Gatekeeper", "Pillar Impact"]
    sprint_rows = [
        ["Weeks 1 - 2", "Governance Sign-Off", "Master Term Sheet execution & IP assignment deeds", "Priyankit Raj (Founder)", "Governance Anchor"],
        ["Weeks 3 - 5", "Tech Architecture Handshake", "Deploy Engine B UI with live mock portfolio data", "Sourav (Tech Contributor)", "Pillar 3 (Tech: 10 pts)"],
        ["Weeks 6 - 8", "Broker Execution Sandbox", "Zerodha / Angel One API bridge end-to-end test", "Joint Tech Review", "Pillar 3 (Tech: 10 pts)"],
        ["Weeks 9 - 10", "HNI Beta Pilot Onboarding", "Onboard 5 accredited HNI users into live sandbox", "Aaryan (BD Contributor)", "Pillar 1 (Dist: 20 pts)"],
        ["Weeks 11 - 12", "Commercial Go-Live", "Public pilot launch & Phase 1 scoring audit", "Joint Founder Board", "Tranche 1 Unlock"]
    ]
    story.append(build_data_table(sprint_headers, sprint_rows, [85, 110, 160, 105, 71], styles))
    story.append(Spacer(1, 4))

    cadence_headers = ["Sprint Event", "Schedule & Frequency", "Attendees & Format", "Required Output"]
    cadence_rows = [
        ["Sprint Planning", "Every alternate Monday (9:00 AM IST)", "All core contributors (Virtual)", "Committed Jira / GitHub milestone tickets"],
        ["Mid-Sprint Sync", "Every Thursday (8:00 PM IST)", "Tech & BD workstream leads", "Blocker identification and resolution"],
        ["Sprint Review & Demo", "Alternate Friday (7:00 PM IST)", "All stakeholders & Founder", "Live working software demo / Demat audit"]
    ]
    story.append(build_data_table(cadence_headers, cadence_rows, [110, 135, 140, 146], styles))
    story.append(Spacer(1, 4))

    risk_prot_headers = ["Operational Risk Factor", "Probability & Impact", "Pre-Emptive Mitigation Protocol", "Contingency Action"]
    risk_prot_rows = [
        ["Frontend UI Integration Delay", "Medium / Moderate", "Reusable component library in Shadcn/UI", "7-Day sprint extension; tech pairing"],
        ["Broker API Latency Spikes", "Low / High", "Automated rate limiting & circuit breakers", "Fallback to batch order queueing"],
        ["HNI Beta Onboarding Friction", "Medium / High", "Pre-configured paper trading sandbox", "Dedicated 1-on-1 concierge setup"],
        ["SEBI Regulatory Update", "Low / Critical", "Strict adherence to IA Regulations 2013", "Immediate legal counsel advisory review"]
    ]
    story.append(build_data_table(risk_prot_headers, risk_prot_rows, [125, 115, 145, 146], styles))
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Fiduciary Principles of the 90-Day Sprint",
        [
            "<b>1. Continuous Forward Momentum:</b> Bi-weekly reviews prevent months of wasted effort. Issues are identified and resolved within days.",
            "<b>2. Objective Progress Proof:</b> Working software and signed client agreements replace status reports and subjective claims.",
            "<b>3. Fast Phase 2 Qualification:</b> Contributors who hit their numbers in this sprint earn Tranche 1 equity and qualify immediately for full-time Tranche 2."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("90-day sprint execution governed by weekly agile sprint boards.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 20: STATUTORY EXECUTION PROTOCOL & COUNTER-SIGNATURE
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 20 // STATUTORY EXECUTION",
        "Execution Protocol, Statutory Sign-Off & Counter-Signature Acceptance",
        "Formal Undertaking, Bilateral Binding Terms, Dispute Resolution Jurisdiction, and Counter-Signatures",
        styles, CONTENT_WIDTH
    ))

    kpi_p20 = [
        {'label': "LEGAL INSTRUMENT", 'stat': "Master Dossier", 'sub': "Binding bilateral term sheet<br/>and milestone specification", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "GOVERNING LAW", 'stat': "Indian Law", 'sub': "Companies Act 2013 & SEBI<br/>Jurisdiction: Mumbai, MH", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "EXECUTION STATUS", 'stat': "Ready for Sign-Off", 'sub': "Formal acceptance by Founder<br/>and incoming contributors", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'}
    ]
    story.append(build_kpi_cards(kpi_p20, [173, 179, 179], styles))
    story.append(Spacer(1, 4))

    story.append(Paragraph("20. Formal Undertaking & Acceptance of Terms", styles['SectionHead']))
    story.append(Paragraph(
        "By executing this Master Counter-Term Sheet & Deliverables Dossier, all parties formally accept the governance architecture, cap table mechanics, and milestone specifications set forth herein. This document supersedes all prior verbal discussions, preliminary slide decks, and speculative spreadsheets.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    exec_headers = ["Execution Step", "Governing Legal Document", "Execution Status", "Governing Statutory Code"]
    exec_rows = [
        ["1. Sovereign Term Sheet Acceptance", "Bilateral Counter-Signature Dossier", "Ready for Execution", "Indian Contract Act, 1872"],
        ["2. Non-Disclosure & IP Assignment", "Comprehensive Work-for-Hire Deed", "Mandatory Condition Precedent", "Copyright Act, 1957 (Sec 19)"],
        ["3. SHA & Articles Amendment", "Amended SHA filed with RoC Mumbai", "Post-Phase 1 Unlock", "Companies Act, 2013 (Sec 14)"],
        ["4. Demat Depository Allotment", "NSDL / CDSL Corporate ISIN Credit", "Post-Phase 2 Vesting", "Depositories Act, 1996"]
    ]
    story.append(build_data_table(exec_headers, exec_rows, [130, 145, 120, 136], styles))
    story.append(Spacer(1, 4))

    cond_headers = ["Statutory Undertaking", "Statutory Representation", "Obligation Period", "Legal Enforceability"]
    cond_rows = [
        ["Zero Outside IP Infringement", "Contributor warrants all code is original & clean", "Perpetual warranty", "Full indemnification of Crucible"],
        ["Full Disclosure of Outside Roles", "Contributor discloses all existing employment contracts", "Duration of association", "Breach triggers immediate termination"],
        ["Direct Demat Custody Adherence", "Commitment to zero client fund handling", "Perpetual compliance", "SEBI Code of Conduct binding"],
        ["Dispute Resolution Seat", "Arbitration Act 1996; Sole Arbitrator in Mumbai", "Post-execution", "Exclusive jurisdiction of Mumbai courts"]
    ]
    story.append(build_data_table(cond_headers, cond_rows, [125, 140, 136, 130], styles))
    story.append(Spacer(1, 4))

    sig_p_title = Paragraph("<b>FOR CRUCIBLE TECHNOLOGIES PRIVATE LIMITED</b><br/>(CIN: U62011MH2026PTC475798)", styles['TableCellBold'])
    sig_p_founder = Paragraph(
        "<b>Priyankit Raj</b><br/>"
        "Founder & Managing Director<br/>"
        "Sole Statutory Principal Officer<br/>"
        "Date: 11th October 2026<br/>"
        "Place: Mumbai, Maharashtra<br/><br/>"
        "Signature: ___________________________",
        styles['TableCell']
    )

    sig_c_title = Paragraph("<b>FOR INCOMING CONTRIBUTOR / EXECUTIVE</b><br/>(Strategic Partner / Co-Builder)", styles['TableCellBold'])
    sig_c_contributor = Paragraph(
        "<b>Name: ___________________________</b><br/>"
        "Designation: ___________________________<br/>"
        "Track Selected: [  ] Track A (Equity)  [  ] Track B (Cash BD)<br/>"
        "Date: ___________________________<br/>"
        "Place: ___________________________<br/><br/>"
        "Signature: ___________________________",
        styles['TableCell']
    )

    sig_data = [
        [sig_p_title, sig_c_title],
        [sig_p_founder, sig_c_contributor]
    ]
    t_sig = Table(sig_data, colWidths=[265, 266])
    t_sig.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0a1224")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor("#f8fafc")),
        ('BOX', (0, 0), (-1, -1), 1.2, colors.HexColor("#cbd5e1")),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ('TOPPADDING', (0, 0), (-1, -1), 4.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_sig)
    story.append(Spacer(1, 4))

    story.append(build_takeaway_card(
        "Final Statutory Governance Declaration",
        [
            "<b>1. Legally Binding:</b> Upon execution, this dossier constitutes a binding agreement governing cap table allocations and milestone evaluations.",
            "<b>2. Fiduciary Primacy:</b> All equity grants remain subject to statutory compliance with the Companies Act, 2013, and SEBI regulations.",
            "<b>3. The Crucible Standard:</b> We build an enduring, profitable wealth-technology institution grounded in truth, execution, and shared value."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Master Dossier executed in duplicate originals. Governed by the Laws of the Republic of India.", styles, CONTENT_WIDTH))

    # Build the PDF using SovereignNumberedCanvas
    doc.build(story, canvasmaker=SovereignNumberedCanvas)
    print(f"Successfully generated Master 20-Page Dynamic Partnership Term Sheet at: {output_pdf_path.resolve()}")


if __name__ == "__main__":
    current_dir = Path(__file__).resolve().parent.parent
    output_paths = [
        current_dir / "Crucible_Technologies_Founder_Sovereign_Cap_Table_Term_Sheet.pdf",
        current_dir / "static" / "Crucible_Technologies_Founder_Sovereign_Cap_Table_Term_Sheet.pdf",
        Path("C:/Users/gupta/.gemini/antigravity-ide/brain/0e955b64-740d-446c-a094-4948efe5d8d2/Crucible_Technologies_Founder_Sovereign_Cap_Table_Term_Sheet.pdf")
    ]
    
    generate_master_dossier(output_paths[0])
    
    for p in output_paths[1:]:
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(output_paths[0], p)
        print(f"Copied to: {p.resolve()}")
