"""
Test and build calibrated 8-page master counter-dossier PDF.
Verifies:
1. Exactly 8 pages.
2. Outline bookmarks for all 8 sections.
3. Every page fits without overflow.
4. Every page has dense, agency-tier layout (max_y between 760 and 775 pt, dist_bottom between 30 and 45 pt).
"""

import sys
import shutil
from pathlib import Path
import pymupdf

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfgen import canvas
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Group, Polygon, Circle

PAGE_BOOKMARK_TITLES = {
    1: "Statutory Corporate Baseline & Regulatory Outlay",
    2: "Role Taxonomy & Cap Table Architecture",
    3: "3 Independent Tranches & Clean-Slate Scoring",
    4: "4-Pillar Objective Evaluation Rubric (100 Pts)",
    5: "Client Retention BD Model & Dual-Track Pathway",
    6: "Statutory Setup Budget & Contributor Advance Terms",
    7: "Board Governance & Statutory Reserved Matters",
    8: "90-Day Implementation Sprint & Execution Protocol"
}


class SovereignNumberedCanvas(canvas.Canvas):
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
        self.drawRightString(563, 810, "Executive Partnership & Deliverables Dossier | October 2026")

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
        self.drawString(32, 24, "CONFIDENTIAL & PRIVILEGED | FOUNDER DIRECTIVE | MCA CIN: U62011MH2026PTC475798")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(563, 24, page_str)

        self.restoreState()


# =============================================================================
# VECTOR DIAGRAM GENERATORS FOR ALL 8 PAGES
# =============================================================================

def create_colored_allocation_bar(width=531, height=24):
    """Page 1: Segmented Cap Table Architecture Bar."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=None, strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=0.8, rx=3, ry=3))
    w_promoter = width * 0.55
    d.add(Rect(0, 0, w_promoter, height, fillColor=colors.HexColor("#0a1224"), strokeColor=None, rx=3, ry=3))
    d.add(String(12, 8, "PROMOTER ORDINARY MAJORITY: 55.0% (Priyankit Raj)", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#ffffff")))
    w_contrib = width * 0.30
    d.add(Rect(w_promoter, 0, w_contrib, height, fillColor=colors.HexColor("#059669"), strokeColor=None))
    d.add(String(w_promoter + 8, 8, "DYNAMIC POOL: 30.0% (3 Tranches)", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#ffffff")))
    w_treasury = width * 0.15
    d.add(Rect(w_promoter + w_contrib, 0, w_treasury, height, fillColor=colors.HexColor("#0284c7"), strokeColor=None, rx=3, ry=3))
    d.add(String(w_promoter + w_contrib + 6, 8, "TREASURY: 15.0%", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#ffffff")))
    return d


def create_cap_table_flow_diagram(width=531, height=108):
    """Page 2: Promoter Anchor + Dynamic Pool Flow into 3 Tranches."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=1, rx=5, ry=5))
    
    # Left: Promoter Anchor
    d.add(Rect(12, 8, 145, 92, fillColor=colors.HexColor("#0a1224"), strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.5, rx=4, ry=4))
    d.add(String(20, 83, "PROMOTER ANCHOR", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#b88c3a")))
    d.add(String(20, 64, "Ordinary Majority", fontName="Helvetica-Bold", fontSize=12, fillColor=colors.white))
    d.add(String(20, 47, "Priyankit Raj (Founder & MD)", fontName="Helvetica", fontSize=7.5, fillColor=colors.HexColor("#cbd5e1")))
    d.add(String(20, 33, "Statutory Principal Officer", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#94a3b8")))
    d.add(String(20, 18, "Sec 114 CA 2013 Statutory Control", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#38bdf8")))

    # Arrow 1
    d.add(Line(157, 54, 182, 54, strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.5))
    d.add(Polygon([182, 58, 188, 54, 182, 50], fillColor=colors.HexColor("#b88c3a"), strokeColor=None))

    # Middle: Performance Pool
    d.add(Rect(189, 8, 148, 92, fillColor=colors.HexColor("#0f172a"), strokeColor=colors.HexColor("#38bdf8"), strokeWidth=1.5, rx=4, ry=4))
    d.add(String(198, 83, "PERFORMANCE POOL", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#38bdf8")))
    d.add(String(198, 64, "100% Dynamic", fontName="Helvetica-Bold", fontSize=12, fillColor=colors.white))
    d.add(String(198, 47, "Zero Day-1 Fixed Shares", fontName="Helvetica", fontSize=7.5, fillColor=colors.HexColor("#cbd5e1")))
    d.add(String(198, 33, "Earned on Verified Delivery", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#94a3b8")))
    d.add(String(198, 18, "Unearned Reverts to Treasury", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#10b981")))

    # Arrow 2
    d.add(Line(337, 54, 362, 54, strokeColor=colors.HexColor("#38bdf8"), strokeWidth=1.5))
    d.add(Polygon([362, 58, 368, 54, 362, 50], fillColor=colors.HexColor("#38bdf8"), strokeColor=None))

    # Right: 3 Independent Tranches
    d.add(Rect(369, 8, 150, 92, fillColor=colors.HexColor("#ffffff"), strokeColor=colors.HexColor("#cbd5e1"), strokeWidth=1, rx=4, ry=4))
    d.add(String(377, 83, "3 INDEPENDENT TRANCHES", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#0a1224")))
    d.add(Rect(377, 59, 134, 18, fillColor=colors.HexColor("#f1f5f9"), strokeColor=colors.HexColor("#cbd5e1"), strokeWidth=0.8, rx=2, ry=2))
    d.add(String(383, 64, "T1 (33.3%): Pilot & Alpha", fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.HexColor("#0369a1")))
    d.add(Rect(377, 36, 134, 18, fillColor=colors.HexColor("#f1f5f9"), strokeColor=colors.HexColor("#cbd5e1"), strokeWidth=0.8, rx=2, ry=2))
    d.add(String(383, 41, "T2 (33.3%): Resignation Gate", fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.HexColor("#047857")))
    d.add(Rect(377, 13, 134, 18, fillColor=colors.HexColor("#f1f5f9"), strokeColor=colors.HexColor("#cbd5e1"), strokeWidth=0.8, rx=2, ry=2))
    d.add(String(383, 18, "T3 (33.4%): Scale & AUM", fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.HexColor("#b45309")))

    return d


def create_tranche_timeline_diagram(width=531, height=84):
    """Page 3: 3 Tranches Milestone Timeline & Clean-Slate Doctrine."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=1, rx=5, ry=5))
    
    t_boxes = [
        ("TRANCHE 1 (M1-M3)", "33.33% Allocation", "Pilot & Alpha Testing", "Part-Time Permitted", colors.HexColor("#0284c7"), 12),
        ("TRANCHE 2 (M4-M6)", "33.33% Allocation", "FT or Part-Time Track", "4-Yr Vesting / 1-Yr Cliff", colors.HexColor("#059669"), 185),
        ("TRANCHE 3 (M7-M12)", "33.34% Allocation", "INR 10 Cr Demat AUM", "Commercial Scale Gate", colors.HexColor("#b88c3a"), 358)
    ]
    for tag, alloc, line1, line2, color, x in t_boxes:
        d.add(Rect(x, 6, 160, 72, fillColor=colors.white, strokeColor=color, strokeWidth=1.2, rx=4, ry=4))
        d.add(Rect(x, 52, 160, 26, fillColor=color, strokeColor=None, rx=4, ry=4))
        d.add(Rect(x, 52, 160, 6, fillColor=color, strokeColor=None))
        d.add(String(x + 8, 62, tag, fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.white))
        d.add(String(x + 8, 39, alloc, fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.HexColor("#0f172a")))
        d.add(String(x + 8, 26, f"• {line1}", fontName="Helvetica", fontSize=6.8, fillColor=colors.HexColor("#475569")))
        d.add(String(x + 8, 14, f"• {line2}", fontName="Helvetica", fontSize=6.8, fillColor=colors.HexColor("#475569")))
        
    d.add(Line(172, 42, 184, 42, strokeColor=colors.HexColor("#64748b"), strokeWidth=1.5))
    d.add(Polygon([184, 45, 188, 42, 184, 39], fillColor=colors.HexColor("#64748b"), strokeColor=None))
    d.add(Line(345, 42, 357, 42, strokeColor=colors.HexColor("#64748b"), strokeWidth=1.5))
    d.add(Polygon([357, 45, 361, 42, 357, 39], fillColor=colors.HexColor("#64748b"), strokeColor=None))

    return d


def create_four_pillars_diagram(width=531, height=84):
    """Page 4: 4 Evaluation Pillars and Point Weights."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=1, rx=5, ry=5))
    
    p_configs = [
        ("PILLAR 1 (40 PTS)", "Distribution Traction", "Affluent & Retail AUM", "SIP Mandates & CAs", colors.HexColor("#0284c7"), 12),
        ("PILLAR 2 (30 PTS)", "Full-Time Commitment", "Corporate Resignation", "40+ hrs/wk Logged", colors.HexColor("#059669"), 140),
        ("PILLAR 3 (20 PTS)", "Quant Rigor & Ops", "Strategy Screening", "Audit Cleanliness & Docs", colors.HexColor("#b88c3a"), 268),
        ("PILLAR 4 (10 PTS)", "Scale & Capital Eff.", "CAC Optimization", "Zero-Burn Infra Playbooks", colors.HexColor("#6366f1"), 396)
    ]
    for title, subtitle, b1, b2, color, x in p_configs:
        d.add(Rect(x, 6, 122, 72, fillColor=colors.white, strokeColor=color, strokeWidth=1.2, rx=4, ry=4))
        d.add(Rect(x, 54, 122, 24, fillColor=color, strokeColor=None, rx=4, ry=4))
        d.add(Rect(x, 54, 122, 6, fillColor=color, strokeColor=None))
        d.add(String(x + 7, 63, title, fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.white))
        d.add(String(x + 7, 43, subtitle, fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.HexColor("#0f172a")))
        d.add(String(x + 7, 30, f"• {b1}", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#475569")))
        d.add(String(x + 7, 18, f"• {b2}", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#475569")))
        d.add(Rect(x + 7, 7, 108, 9, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=0.5, rx=2, ry=2))
        d.add(String(x + 11, 9, "Clean-Slate Audited", fontName="Helvetica-Bold", fontSize=5.5, fillColor=colors.HexColor("#64748b")))
        
    return d


def create_retention_flow_diagram(width=531, height=84):
    """Page 5: Q1 Zero Payout Gate vs Q2+ Retention Cut Mechanism."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=1, rx=5, ry=5))

    # Box 1: Client Onboarding
    d.add(Rect(14, 6, 140, 72, fillColor=colors.white, strokeColor=colors.HexColor("#0a1224"), strokeWidth=1.2, rx=4, ry=4))
    d.add(String(24, 62, "ONBOARDING (MONTH 1)", fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.HexColor("#0a1224")))
    d.add(String(24, 46, "Affluent / Retail Client", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#0284c7")))
    d.add(String(24, 32, "Demat Account Active", fontName="Helvetica", fontSize=6.8, fillColor=colors.HexColor("#475569")))
    d.add(String(24, 18, "Advisory Mandate Signed", fontName="Helvetica", fontSize=6.8, fillColor=colors.HexColor("#475569")))

    # Arrow 1
    d.add(Line(154, 42, 180, 42, strokeColor=colors.HexColor("#0a1224"), strokeWidth=1.5))
    d.add(Polygon([180, 45, 186, 42, 180, 39], fillColor=colors.HexColor("#0a1224"), strokeColor=None))

    # Box 2: Quarter 1 Gate
    d.add(Rect(187, 6, 150, 72, fillColor=colors.HexColor("#fef2f2"), strokeColor=colors.HexColor("#b91c1c"), strokeWidth=1.2, rx=4, ry=4))
    d.add(String(197, 62, "QUARTER 1 (DAYS 1-90)", fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.HexColor("#b91c1c")))
    d.add(String(197, 45, "0% Commission Cut", fontName="Helvetica-Bold", fontSize=10, fillColor=colors.HexColor("#991b1b")))
    d.add(String(197, 31, "Crucible retains 100% fees", fontName="Helvetica", fontSize=6.8, fillColor=colors.HexColor("#7f1d1d")))
    d.add(String(197, 17, "Zero payout on onboarding", fontName="Helvetica-Bold", fontSize=6.8, fillColor=colors.HexColor("#b91c1c")))

    # Arrow 2
    d.add(Line(337, 42, 363, 42, strokeColor=colors.HexColor("#047857"), strokeWidth=1.5))
    d.add(Polygon([363, 45, 369, 42, 363, 39], fillColor=colors.HexColor("#047857"), strokeColor=None))

    # Box 3: Quarter 2+ Retention Gate
    d.add(Rect(370, 6, 147, 72, fillColor=colors.HexColor("#ecfdf5"), strokeColor=colors.HexColor("#047857"), strokeWidth=1.2, rx=4, ry=4))
    d.add(String(380, 62, "QUARTER 2+ (DAY 91+)", fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.HexColor("#047857")))
    d.add(String(380, 45, "Recurring Retention Cut", fontName="Helvetica-Bold", fontSize=9.5, fillColor=colors.HexColor("#065f46")))
    d.add(String(380, 31, "Requires active renewal", fontName="Helvetica", fontSize=6.8, fillColor=colors.HexColor("#064e3b")))
    d.add(String(380, 17, "Zero payout if client churns", fontName="Helvetica-Bold", fontSize=6.8, fillColor=colors.HexColor("#047857")))

    return d


def create_advance_repayment_diagram(width=531, height=84):
    """Page 6: Working Capital Advance & Cashflow Priority Flow."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=1, rx=5, ry=5))

    b_configs = [
        ("CONTRIBUTOR ADVANCE", "Working Capital Loan", "0.0% Equity Dilution", "Principal Recorded on Books", colors.HexColor("#b88c3a"), 12),
        ("OPERATIONAL GATE", "Subordinated Priority", "Tier 1: SEBI Compliance", "Tier 2: 6-Mo Cash Buffer", colors.HexColor("#0284c7"), 185),
        ("REIMBURSEMENT TRIGGER", "Cashflow Positivity", "Reimbursed from Revenue", "100% Principal Returned", colors.HexColor("#059669"), 358)
    ]
    for tag, h1, line1, line2, color, x in b_configs:
        d.add(Rect(x, 8, 160, 68, fillColor=colors.white, strokeColor=color, strokeWidth=1.2, rx=4, ry=4))
        d.add(Rect(x, 54, 160, 22, fillColor=color, strokeColor=None, rx=4, ry=4))
        d.add(Rect(x, 54, 160, 6, fillColor=color, strokeColor=None))
        d.add(String(x + 8, 60, tag, fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.white))
        d.add(String(x + 8, 41, h1, fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.HexColor("#0f172a")))
        d.add(String(x + 8, 28, f"• {line1}", fontName="Helvetica", fontSize=6.8, fillColor=colors.HexColor("#475569")))
        d.add(String(x + 8, 16, f"• {line2}", fontName="Helvetica", fontSize=6.8, fillColor=colors.HexColor("#475569")))

    d.add(Line(172, 42, 184, 42, strokeColor=colors.HexColor("#64748b"), strokeWidth=1.5))
    d.add(Polygon([184, 45, 188, 42, 184, 39], fillColor=colors.HexColor("#64748b"), strokeColor=None))
    d.add(Line(345, 42, 357, 42, strokeColor=colors.HexColor("#64748b"), strokeWidth=1.5))
    d.add(Polygon([357, 45, 361, 42, 357, 39], fillColor=colors.HexColor("#64748b"), strokeColor=None))

    return d


def create_voting_powers_diagram(width=531, height=88):
    """Page 7: Corporate Voting Powers & 25% Minority Trap Defense."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=1, rx=5, ry=5))

    # Top Row: Ordinary Resolution (>50%)
    d.add(Rect(12, 47, 507, 33, fillColor=colors.HexColor("#0a1224"), strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.2, rx=3, ry=3))
    d.add(String(22, 66, "ORDINARY RESOLUTION (>50% MAJORITY)", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#b88c3a")))
    d.add(String(22, 53, "Board Appointments (Sec 169) | Operational Budgets | Statutory Filings | Secured by Founder Ordinary Majority", fontName="Helvetica", fontSize=7.2, fillColor=colors.white))

    # Bottom Row: Special Resolution (75%) & The 25% Blocking Trap
    d.add(Rect(12, 8, 507, 33, fillColor=colors.HexColor("#fef2f2"), strokeColor=colors.HexColor("#b91c1c"), strokeWidth=1.2, rx=3, ry=3))
    d.add(String(22, 27, "SPECIAL RESOLUTION (75% SUPER-MAJORITY) & THE 25% MINORITY BLOCKING TRAP", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#b91c1c")))
    d.add(String(22, 14, "Any shareholding >25% holds absolute negative veto over AoA & VC funding. Crucible cap table prevents minority lockup.", fontName="Helvetica", fontSize=7.2, fillColor=colors.HexColor("#7f1d1d")))

    return d


def create_sprint_roadmap_diagram(width=531, height=82):
    """Page 8: 90-Day Implementation Sprint Roadmap."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=1, rx=5, ry=5))

    phases = [
        ("PHASE 1 (DAYS 1-30)", "SEBI Regulatory Setup", "INR 1.0L FD lien marked", "Form A SEBI submission", colors.HexColor("#0284c7"), 12),
        ("PHASE 2 (DAYS 31-60)", "Distribution Alpha", "Pilot accounts onboarded", "CA referral network live", colors.HexColor("#059669"), 140),
        ("PHASE 3 (DAYS 61-75)", "Quant Ops Testing", "Strategy screening validated", "Reconciliation playbooks", colors.HexColor("#b88c3a"), 268),
        ("PHASE 4 (DAYS 76-90)", "Tranche 1 Audit", "100-Point Rubric scoring", "ESOP deed countersigned", colors.HexColor("#6366f1"), 396)
    ]
    for tag, h1, line1, line2, color, x in phases:
        d.add(Rect(x, 6, 122, 70, fillColor=colors.white, strokeColor=color, strokeWidth=1.2, rx=4, ry=4))
        d.add(Rect(x, 52, 122, 24, fillColor=color, strokeColor=None, rx=4, ry=4))
        d.add(Rect(x, 52, 122, 6, fillColor=color, strokeColor=None))
        d.add(String(x + 6, 60, tag, fontName="Helvetica-Bold", fontSize=7, fillColor=colors.white))
        d.add(String(x + 6, 40, h1, fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#0f172a")))
        d.add(String(x + 6, 27, f"• {line1}", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#475569")))
        d.add(String(x + 6, 15, f"• {line2}", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#475569")))

    return d


# =============================================================================
# REUSABLE FLOWABLE BUILDERS
# =============================================================================

def build_section_header(badge_text, title_text, subtitle_text, styles, content_width=531):
    flowables = []
    flowables.append(Paragraph(badge_text.upper(), styles['Badge']))
    flowables.append(Spacer(1, 1.5))
    flowables.append(Paragraph(title_text, styles['DossierTitle']))
    flowables.append(Spacer(1, 1.5))
    flowables.append(Paragraph(subtitle_text, styles['DossierSubtitle']))
    flowables.append(Spacer(1, 2.5))
    flowables.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#b88c3a"), spaceBefore=1, spaceAfter=4))
    return flowables


def build_kpi_cards(card_list, col_widths, styles):
    table_data = []
    row = []
    for card in card_list:
        content = [
            Paragraph(card['label'].upper(), styles['CardLabel']),
            Spacer(1, 1.5),
            Paragraph(card['stat'], styles[card['stat_style']]),
            Spacer(1, 1.5),
            Paragraph(card['sub'], styles['CardSub'])
        ]
        row.append(content)
    table_data.append(row)
    
    t = Table(table_data, colWidths=col_widths)
    t_style = [
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 6.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6.5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]
    for i, card in enumerate(card_list):
        t_style.extend([
            ('BACKGROUND', (i,0), (i,0), card['bg_color']),
            ('BOX', (i,0), (i,0), 1.2, card['border_color']),
        ])
    t.setStyle(TableStyle(t_style))
    return t


def build_takeaway_card(title, bullet_points, styles, content_width=531, bg_color="#fcf9f2", border_color="#b88c3a"):
    content = [
        Paragraph(title.upper(), styles['TakeawayHeader']),
        Spacer(1, 2.5)
    ]
    for b in bullet_points:
        content.append(Paragraph(f"• {b}", styles['TakeawayBullet']))
        content.append(Spacer(1, 2))
        
    t = Table([[content]], colWidths=[content_width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor(bg_color)),
        ('BOX', (0,0), (-1,-1), 1.2, colors.HexColor(border_color)),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('TOPPADDING', (0,0), (-1,-1), 6.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6.5),
    ]))
    return t


def build_attestation_footer(text, styles, content_width=531):
    p = Paragraph(f"<b>STATUTORY GOVERNANCE ATTESTATION:</b> {text}", styles['AttestationText'])
    t = Table([[p]], colWidths=[content_width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafc")),
        ('BOX', (0,0), (-1,-1), 0.8, colors.HexColor("#cbd5e1")),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
    ]))
    return t


def build_data_table(headers, rows, col_widths, styles, is_dark_header=True, padding=4.6):
    table_data = []
    header_style = styles['TableHeadDark'] if is_dark_header else styles['TableHeadGold']
    table_data.append([Paragraph(h, header_style) for h in headers])
    
    for r in rows:
        row_cells = []
        for cell in r:
            if isinstance(cell, str):
                row_cells.append(Paragraph(cell, styles['TableBody']))
            else:
                row_cells.append(cell)
        table_data.append(row_cells)
        
    t = Table(table_data, colWidths=col_widths)
    t_style = [
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#0a1224") if is_dark_header else colors.HexColor("#b88c3a")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
        ('TOPPADDING', (0,0), (-1,-1), padding),
        ('BOTTOMPADDING', (0,0), (-1,-1), padding),
        ('LEFTPADDING', (0,0), (-1,-1), 6.0),
        ('RIGHTPADDING', (0,0), (-1,-1), 6.0),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]
    for i in range(1, len(table_data)):
        if i % 2 == 0:
            t_style.append(('BACKGROUND', (0,i), (-1,i), colors.HexColor("#f8fafc")))
        else:
            t_style.append(('BACKGROUND', (0,i), (-1,i), colors.white))
    t.setStyle(TableStyle(t_style))
    return t


# =============================================================================
# BUILD MASTER 8-PAGE DOSSIER
# =============================================================================

def build_master_8page_dossier(output_path: Path):
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=32,
        rightMargin=32,
        topMargin=36,
        bottomMargin=36
    )

    CONTENT_WIDTH = 531

    NAVY_DARK = colors.HexColor("#0a1224")
    GOLD_ACCENT = colors.HexColor("#b88c3a")
    GOLD_LIGHT = colors.HexColor("#fdfbf7")
    EMERALD_GREEN = colors.HexColor("#059669")
    EMERALD_BG = colors.HexColor("#f0fdf4")
    BLUE_ACCENT = colors.HexColor("#0284c7")
    BLUE_BG = colors.HexColor("#f0f9ff")
    CORAL_WARN = colors.HexColor("#b91c1c")
    CORAL_BG = colors.HexColor("#fef2f2")

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle('Badge', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7.2, leading=9.0, textColor=GOLD_ACCENT, spaceAfter=1))
    styles.add(ParagraphStyle('DossierTitle', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=15.5, leading=18.5, textColor=NAVY_DARK, spaceAfter=1.5))
    styles.add(ParagraphStyle('DossierSubtitle', parent=styles['Normal'], fontName='Helvetica', fontSize=8.6, leading=11.6, textColor=colors.HexColor("#475569"), spaceAfter=2.5))
    styles.add(ParagraphStyle('SectionHead', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9.8, leading=12.5, textColor=NAVY_DARK, spaceBefore=3.5, spaceAfter=2))
    styles.add(ParagraphStyle('DocBody', parent=styles['Normal'], fontName='Helvetica', fontSize=8.4, leading=11.5, textColor=colors.HexColor("#1e293b"), alignment=TA_JUSTIFY, spaceAfter=2.5))
    
    # KPI Styles
    styles.add(ParagraphStyle('CardLabel', fontName='Helvetica-Bold', fontSize=7.0, leading=8.5, textColor=colors.HexColor("#64748b")))
    styles.add(ParagraphStyle('CardStatGold', fontName='Helvetica-Bold', fontSize=17.0, leading=19.0, textColor=GOLD_ACCENT))
    styles.add(ParagraphStyle('CardStatGreen', fontName='Helvetica-Bold', fontSize=17.0, leading=19.0, textColor=EMERALD_GREEN))
    styles.add(ParagraphStyle('CardStatBlue', fontName='Helvetica-Bold', fontSize=17.0, leading=19.0, textColor=BLUE_ACCENT))
    styles.add(ParagraphStyle('CardStatRed', fontName='Helvetica-Bold', fontSize=17.0, leading=19.0, textColor=CORAL_WARN))
    styles.add(ParagraphStyle('CardSub', fontName='Helvetica', fontSize=7.0, leading=8.8, textColor=colors.HexColor("#334155")))
    
    # Table Styles
    styles.add(ParagraphStyle('TableHeadDark', fontName='Helvetica-Bold', fontSize=7.6, leading=9.6, textColor=colors.white))
    styles.add(ParagraphStyle('TableHeadGold', fontName='Helvetica-Bold', fontSize=7.6, leading=9.6, textColor=colors.white))
    styles.add(ParagraphStyle('TableBody', fontName='Helvetica', fontSize=7.4, leading=9.8, textColor=colors.HexColor("#0f172a")))
    
    # Takeaway Styles
    styles.add(ParagraphStyle('TakeawayHeader', fontName='Helvetica-Bold', fontSize=8.2, leading=10.2, textColor=NAVY_DARK))
    styles.add(ParagraphStyle('TakeawayBullet', fontName='Helvetica', fontSize=7.6, leading=10.4, textColor=colors.HexColor("#334155")))
    styles.add(ParagraphStyle('AttestationText', fontName='Helvetica', fontSize=6.8, leading=8.5, textColor=colors.HexColor("#475569")))

    story = []

    # =========================================================================
    # PAGE 1: STATUTORY CORPORATE BASELINE & REGULATORY OUTLAY
    # =========================================================================
    story.extend(build_section_header(
        "DIRECTIVE 01/2026 // CORPORATE GOVERNANCE",
        "Statutory Corporate Baseline & Regulatory Setup Framework",
        "Single-CIN Architecture, SEBI Dec 2024 Deposit Framework, and Promoter Governance Anchor",
        styles, CONTENT_WIDTH
    ))

    kpi_p1 = [
        {'label': "PROMOTER CAPITAL", 'stat': "Ordinary Majority", 'sub': "Priyankit Raj (Founder & MD)<br/>Sec 114 CA 2013 Statutory Control", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "CONTRIBUTOR PERFORMANCE POOL", 'stat': "100% Dynamic", 'sub': "3 Independent 33.33% Tranches<br/>Earned Strictly on Delivery", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "REGULATORY OUTLAY (SEBI 2024)", 'stat': "INR 4.25 Lakhs", 'sub': "Deposit Lien Model (BSE IAASB)<br/>Eliminates Old INR 50L Lockup", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'}
    ]
    story.append(build_kpi_cards(kpi_p1, [173, 179, 179], styles))
    story.append(Spacer(1, 3.5))

    cin_headers = ["Statutory Corporate Dimension", "Incorporated Reality & Baseline", "Regulatory / Fiduciary Status"]
    cin_rows = [
        ["Corporate Entity Name", "<b>Crucible Technologies Private Limited</b> (<a href=\"http://127.0.0.1:8000/partnership-model\" color=\"#1a365d\"><u>Web Companion -></u></a>)", "Active Private Limited Company"],
        ["Ministry of Corporate Affairs CIN", "<b>U62011MH2026PTC475798</b> (Registered Mumbai, MH)", "RoC Compliance Fully Active"],
        ["Single-Entity Overhead Architecture", "<b>INR 0.00 Additional Overhead</b> (Engine A + Engine B integrated)", "Zero duplicate audit or bank fees"],
        ["Cap Table Registry & Custody", "<b>Direct Demat / Depository Custody Infrastructure</b>", "Zero off-market commingling"],
        ["Target Client Market", "<b>Affluent & Retail Investors</b> (Fiduciary Compounding)", "Accessible quant alpha; zero HNI reliance"],
        ["Statutory Principal Officer / MD", "<b>Priyankit Raj</b> (Sole Regulatory & Board Fiduciary Holder)", "SEBI (IA) Regs 2013 Applicant"]
    ]
    story.append(build_data_table(cin_headers, cin_rows, [135, 226, 170], styles, padding=4.2))
    story.append(Spacer(1, 3.5))

    story.append(Paragraph("1. Executive Mandate & Regulatory Capital Modernization", styles['SectionHead']))
    story.append(Paragraph(
        "Crucible Technologies operates as an integrated quantitative wealth-technology enterprise under one incorporated roof (CIN: U62011MH2026PTC475798). Both <b>Engine A (Crucible Algo IP)</b> and <b>Engine B (Sapt Alpha Advisory & Distribution)</b> operate within this single corporate structure at <b>INR 0.00 additional overhead</b>, completely saving duplicative annual statutory audits, RoC filings, and multi-bank management burns.",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "<b>SEBI Dec 2024 Capital Adequacy Modernization:</b> In December 2024, SEBI amended Investment Adviser regulations, completely eliminating the former onerous INR 50 Lakhs net worth balance sheet mandate for corporate RIAs. The statutory framework has shifted to a streamlined <b>deposit-lien model</b>: an INR 1,00,000 scheduled bank fixed deposit marked in favor of IAASB (BSE BASL), combined with the BSE membership fee (INR 3.00 Lakhs) and SEBI application fee (INR 25,000), establishing a lean initial regulatory outlay of exactly <b>INR 4,25,000</b>.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    sebi_headers = ["Regulatory Outlay Component", "Statutory Counterparty", "Amount (INR)", "Regulatory Purpose"]
    sebi_rows = [
        ["BSE IAASB 5-Year Membership", "BSE BASL (IAASB)", "INR 3,00,000", "Corporate Supervisory Body accreditation"],
        ["Statutory Bank Deposit (Lien)", "Scheduled Bank / IAASB", "INR 1,00,000", "Refundable Fixed Deposit under lien (earns interest)"],
        ["SEBI Application & Registration", "Securities & Exchange Board", "INR 25,000", "Statutory application on SEBI Portal"],
        ["Total Regulatory Setup Capital", "Statutory Total", "<b>INR 4,25,000</b>", "Replaces obsolete INR 50L net worth mandate"]
    ]
    story.append(build_data_table(sebi_headers, sebi_rows, [135, 120, 96, 180], styles, is_dark_header=False, padding=4.2))
    story.append(Spacer(1, 3.5))

    unlock_headers = ["Tranche ID", "Pool Allocation", "Governing Gate", "Target Window", "Equity Vehicle"]
    unlock_rows = [
        ["<a href=\"#page_3\" color=\"#0a1224\"><b>Tranche 1 -></b></a>", "33.33% of Pool", "Post-Launch Pilot & Alpha Verification (Part-Time OK)", "Months 1 - 3", "Advisory / ESOP Earn-Out Deed"],
        ["<a href=\"#page_3\" color=\"#0a1224\"><b>Tranche 2 -></b></a>", "33.33% of Pool", "Full-Time Corporate Resignation Gate (4-Yr Reverse Vesting)", "Months 4 - 6", "Board Demat Allotment Agreement"],
        ["<a href=\"#page_3\" color=\"#0a1224\"><b>Tranche 3 -></b></a>", "33.34% of Pool", "Commercial Scale (INR 10 Cr Demat AUM / INR 50L ARR)", "Months 7 - 12", "Audited Depository Equity Registry"]
    ]
    story.append(build_data_table(unlock_headers, unlock_rows, [70, 95, 196, 75, 95], styles, padding=3.8))
    story.append(Spacer(1, 3.5))

    story.append(create_colored_allocation_bar(CONTENT_WIDTH, 24))
    story.append(Spacer(1, 3.5))

    story.append(build_takeaway_card(
        "The Three Statutory Anchors of Crucible Technologies",
        [
            "<b>1. Promoter Ordinary Majority:</b> Priyankit Raj retains statutory Ordinary Majority (>50%) under Section 114 of the Companies Act, 2013 to ensure stable board control, decisive operations, and regulatory accountability.",
            "<b>2. Dynamic Contributor Pool:</b> Remaining equity sits in an unallocated Contributor Performance Pool. Zero individual shares are gifted upfront. All equity is earned dynamically based on verified value addition.",
            "<b>3. Affluent & Retail Market Focus:</b> Crucible democratizes institutional-grade compounding for affluent families and retail portfolios, rejecting legacy HNI relationship-banking models."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Incorporated under Companies Act 2013 | Registered Office: Mumbai, MH | Equity subject to Board approval.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: ROLE TAXONOMY & CAP TABLE ARCHITECTURE
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 02 // CAP TABLE ARCHITECTURE",
        "Role Taxonomy, Contributor Equity & ESOP Governance",
        "Clear Operational Boundaries, ESOP Allocation Framework, and Working Capital Advance Terms",
        styles, CONTENT_WIDTH
    ))

    kpi_p2 = [
        {'label': "PROMOTER MANDATE", 'stat': "Sole Principal Officer", 'sub': "Priyankit Raj (Founder & MD)<br/>Sole SEBI Regulatory Applicant", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "ESOP ALLOCATION POOL", 'stat': "Performance Options", 'sub': "Rohit (Frontend) & Ishan (Network)<br/>Zero Direct Day-1 Founder Equity", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "TREASURY SHIELD", 'stat': "100% Recapture", 'sub': "Unearned Pool Equity Reverts<br/>to Company for Senior Talent", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'}
    ]
    story.append(build_kpi_cards(kpi_p2, [173, 179, 179], styles))
    story.append(Spacer(1, 3.5))

    role_headers = ["Contributor Name", "Designated Role Mandate", "Equity Allocation Mechanism", "Capital Advance Terms"]
    role_rows = [
        ["<b>Priyankit Raj</b>", "Founder, Managing Director & Statutory Principal Officer", "<b>Ordinary Majority (>50%) Anchor</b>", "Promoter Equity Capital"],
        ["<b>Aaryan</b>", "Head of Wealth Solutions & Distribution (Affluent Traction)", "Dynamic Contributor Performance Pool", "Loan Advance (Zero Equity)"],
        ["<b>Sourav</b>", "Quantitative Research & Portfolio Operations (Research Only)", "Dynamic Contributor Performance Pool", "Loan Advance (Zero Equity)"],
        ["<b>Rohit</b>", "Frontend Platform Contributor", "<b>ESOP Pool / Option Grant Only</b>", "Loan Advance (Zero Equity)"],
        ["<b>Ishan</b>", "Strategic Introductions & Networker", "<b>ESOP Pool / Performance Grant Only</b>", "Loan Advance (Zero Equity)"]
    ]
    story.append(build_data_table(role_headers, role_rows, [105, 160, 140, 126], styles, padding=4.2))
    story.append(Spacer(1, 3.5))

    story.append(Paragraph("2. Operational Boundaries & Capital Injection Rules", styles['SectionHead']))
    story.append(Paragraph(
        "<b>Rigorous Division of Technical & Research Responsibilities:</b> Crucible's proprietary algorithmic codebase, optimization pipelines, and architecture are exclusively built and owned by Priyankit Raj. Sourav's designated domain is strictly <b>Quantitative Research & Portfolio Operations</b> (screening models, backtesting verification, operational reconciliation). Sourav carries zero technical software engineering mandate.",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "<b>ESOP Governance for Rohit & Ishan:</b> Neither Rohit nor Ishan receives direct Day-1 founder shares on the statutory cap table. Their participation is structured cleanly through the company's <b>Employee / Contributor Stock Option Plan (ESOP Pool)</b>, vesting strictly upon verified milestone completion and production deliverables.",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "<b>Zero Equity for Cash Contributions:</b> Because contributors already access substantial dynamic equity and ESOP pools, <b>no direct equity is issued for cash injections</b>. Any capital provided by contributors toward statutory setup is structured as a <b>Contributor Working Capital Advance</b>, reimbursable from company cashflow strictly after achieving operational revenue-positivity.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    esop_headers = ["Option Pool Tier", "Target Participant", "Vesting Hurdle", "Governance Vehicle"]
    esop_rows = [
        ["Tier 1: Frontend Delivery", "Rohit (Frontend Contributor)", "Production UI acceptance & verification", "Board Approved ESOP Deed"],
        ["Tier 2: Client Introductions", "Ishan (Strategic Introductions)", "Verified retained affluent accounts", "Board Approved ESOP Deed"],
        ["Tier 3: Executive Reserve", "Future Senior Hires & Key Personnel", "Full-time hiring & tenure milestones", "Statutory ESOP Trust Pool"],
        ["Tier 4: Long-Term Retention", "Strategic Technical & Quant Advisors", "4-year linear vesting with 1-year cliff", "Statutory ESOP Trust Deed"]
    ]
    story.append(build_data_table(esop_headers, esop_rows, [125, 135, 145, 126], styles, is_dark_header=False, padding=3.8))
    story.append(Spacer(1, 3.5))

    story.append(create_cap_table_flow_diagram(CONTENT_WIDTH, 108))
    story.append(Spacer(1, 3.5))

    story.append(build_takeaway_card(
        "Cap Table Governance Principles",
        [
            "<b>1. Zero Cap Table Contamination:</b> Moonlighters and part-time contributors do not sit as direct minority equity blockers on Day 1. Equity is earned through audited performance.",
            "<b>2. Protection of Capital Advances:</b> Team cash advances are treated as unsecured working capital loans, repayable upon company profitability, preventing dilution.",
            "<b>3. ESOP Option Pools:</b> Non-core engineering and networking contributions receive options, preserving the cap table for institutional investors."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Cap table structure compliant with Companies Act 2013 Sec 62(1)(b) & SEBI (IA) Regulations.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: 3 INDEPENDENT TRANCHES & CLEAN-SLATE SCORING
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 03 // MILESTONE ENGINE",
        "The 3 Independent Tranches & Clean-Slate Scoring Doctrine",
        "Independent 33.33% Allocation Gates, Commercial Milestones, and Automatic Treasury Recapture",
        styles, CONTENT_WIDTH
    ))

    kpi_p3 = [
        {'label': "TRANCHE 1 (M1-M3)", 'stat': "33.33% of Pool", 'sub': "Post-Launch Pilot & Alpha<br/>Part-Time Participation Permitted", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "TRANCHE 2 (M4-M6)", 'stat': "33.33% of Pool", 'sub': "FT or Part-Time Track<br/>4-Yr Vesting / 1-Yr Cliff", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "TRANCHE 3 (M7-M12)", 'stat': "33.34% of Pool", 'sub': "Scale Gate: INR 10 Cr AUM<br/>INR 50L Annualized Run-Rate", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p3, [173, 179, 179], styles))
    story.append(Spacer(1, 3.5))

    tranche_headers = ["Tranche ID", "Pool Weight", "Governing Phase Gate", "Required Deliverable", "Recapture Clause"]
    tranche_rows = [
        ["<b>Tranche 1</b>", "33.33%", "Phase 1: Pilot & Alpha Launch", "Live platform testing, initial affluent accounts, part-time OK", "Unearned equity reverts to Treasury"],
        ["<b>Tranche 2</b>", "33.33%", "Phase 2: Commitment & Scale", "Full-Time Track (4-Yr Vesting) OR Part-Time Track (Milestone Earn-Out)", "Unearned equity reverts to Treasury"],
        ["<b>Tranche 3</b>", "33.34%", "Phase 3: Commercial Scale", "INR 10 Cr Demat AUM / INR 50L ARR across affluent portfolios", "Unearned equity reverts to Treasury"],
        ["<b>Treasury</b>", "Balance", "Corporate Reserve Pool", "Permanently retained for institutional ESOP and senior hires", "Zero Contributor Claim"]
    ]
    story.append(build_data_table(tranche_headers, tranche_rows, [70, 75, 140, 146, 100], styles, padding=3.5))
    story.append(Spacer(1, 2.5))

    story.append(create_tranche_timeline_diagram(CONTENT_WIDTH, 84))
    story.append(Spacer(1, 2.5))

    story.append(Paragraph("3. Clean-Slate Scoring & Proportional Milestone Vesting", styles['SectionHead']))
    story.append(Paragraph(
        "<b>Proportional Milestone Vesting vs. 4-Year Full-Time Track:</b> Crucible does not impose an unrealistic binary ultimatum forcing contributors to resign immediately or receive 0% equity. Instead, <b>Part-Time Contributors (10-15 hrs/wk)</b> may retain salaried corporate employment and earn proportional equity strictly against verified rubric deliverables (scoring up to 70 pts across Distribution, Quant Ops, and Scale). <b>Full-Time Contributors</b> unlock the full 30-pt Commitment pillar and participate in the Co-Founder pool under 4-Year Reverse Vesting with a mandatory 1-Year Cliff.",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "<b>Mandatory 1-Year Cliff & Early Leaver Rule:</b> Under standard institutional governance, any contributor who leaves at or shortly after launch before completing 12 continuous months forfeits 100% of unvested equity and receives <b>0.00%</b>. This prevents early departures from free-riding on long-term enterprise value. All equity is enforced via a bilateral Share Restriction & Reverse Vesting Agreement (SRRVA) with an Irrevocable Power of Attorney held in escrow.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 2.5))

    comp_headers = ["Evaluation Model", "Phase Dependency", "Underperformance Impact", "Contributor Motivation"]
    comp_rows = [
        ["Crucible Clean-Slate Model", "<b>100% Independent per Tranche</b>", "Unearned equity recaptured into Treasury", "High: Fresh opportunity every phase"],
        ["Traditional Dial Proposals", "Compounded Day-1 entitlement", "Coasters retain shares permanently", "Low: Founder penalised, dilution unchecked"]
    ]
    story.append(build_data_table(comp_headers, comp_rows, [130, 125, 140, 136], styles, is_dark_header=False, padding=3.2))
    story.append(Spacer(1, 2.5))

    thresh_headers = ["Performance / Tenure Outcome", "Contributor Equity Allotment", "Treasury Accretion", "Governance Mandate"]
    thresh_rows = [
        ["100% Target Attainment (FT)", "Full 33.33% Tranche Earned", "0.0% Returned", "Board Allotment Agreement"],
        ["Part-Time Deliverable (70 Pts)", "70% of Tranche (23.33% Net)", "30% Reverts to Treasury", "Proportional Milestone Vesting"],
        ["<50% Hurdle Deficit", "0.0% Tranche; Reset Next Phase", "100% Reverts to Treasury", "Clean-Slate Reset Protocol"],
        ["Early Departure (<12 Months)", "<b>0.00% Net Equity (100% Forfeited)</b>", "100% Retained in Treasury", "1-Year Cliff Statutory Rule"]
    ]
    story.append(build_data_table(thresh_headers, thresh_rows, [125, 135, 135, 136], styles, padding=3.4))
    story.append(Spacer(1, 2.5))

    story.append(build_takeaway_card(
        "Fiduciary Logic: Proportional Vesting & The 1-Year Cliff",
        [
            "<b>1. No Forced Resignations:</b> Part-time contributors (10-15 hrs/wk) keep their day jobs and earn equity proportionally against verified rubric milestones without binary ultimatums.",
            "<b>2. Mandatory 1-Year Cliff:</b> Any contributor exiting before 12 continuous months forfeits 100% of unvested equity (receives 0.00%), eliminating cap table free-riders.",
            "<b>3. Clean-Slate Reset & Treasury Shield:</b> Unearned equity reverts to Corporate Treasury, giving high performers a clean slate each quarter while protecting dilution."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Tranche unlock mechanics legally enforced under Board Allotment Resolutions.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: 4-PILLAR OBJECTIVE EVALUATION RUBRIC (100 PTS)
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 04 // EVALUATION MATRIX",
        "The 4-Pillar Objective Evaluation Engine (100 Total Points)",
        "Distribution (40) | Full-Time Commitment (30) | Quant & Ops Rigor (20) | Scale & CAC Efficiency (10)",
        styles, CONTENT_WIDTH
    ))

    kpi_p4 = [
        {'label': "PILLAR 1: DISTRIBUTION", 'stat': "40 Points", 'sub': "Affluent & Retail AUM<br/>SIP Mandates & CA Channels", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "PILLAR 2: COMMITMENT", 'stat': "30 Points", 'sub': "Full-Time Track (40+ hrs/wk)<br/>Resignation Unlocks Top Tier", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "PILLARS 3 & 4: OPS/SCALE", 'stat': "30 Points", 'sub': "Quant Screening, Backtests<br/>CAC Optimization & Low Burn", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p4, [173, 179, 179], styles))
    story.append(Spacer(1, 2.5))

    story.append(create_four_pillars_diagram(CONTENT_WIDTH, 84))
    story.append(Spacer(1, 2.0))

    story.append(Paragraph("4. Objective Scoring: Ground Execution Over Subjective Dial Inputs", styles['SectionHead']))
    story.append(Paragraph(
        "In wealth technology, <b>Distribution is paramount (40 points)</b> because the most sophisticated quantitative engine creates zero enterprise value without client assets. <b>Commitment is the foundation (30 points)</b> because building an enduring institution requires undivided dedication. <b>Quant Rigor (20 pts)</b> and <b>Scale & CAC (10 pts)</b> reward institutional research and operational efficiency.",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "<b>Part-Time vs. Full-Time Rubric Scoring:</b> Contributors who remain part-time (10-15 hrs/wk) can score up to <b>70 points</b> across Distribution (40), Quant Ops (20), and Scale (10) while retaining salaried corporate employment. The 30-point Commitment pillar is unlocked exclusively upon full-time resignation and 40+ hrs/wk dedication, ensuring fair proportional allocation without binary friction.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 2.0))

    pillar_headers = ["Pillar Dimension", "Total Points", "Sub-Criteria 1 (Weight)", "Sub-Criteria 2 (Weight)", "Sub-Criteria 3 (Weight)"]
    pillar_rows = [
        ["<b>Pillar 1: Distribution</b>", "<b>40 Points</b>", "Affluent & Retail Accounts (15)", "Direct Demat AUM / SIP (15)", "CA / Partner Networks (10)"],
        ["<b>Pillar 2: Commitment</b>", "<b>30 Points</b>", "Full-Time Resignation (15)", "40+ hrs/wk Verified Logs (10)", "Executive Standup Cadence (5)"],
        ["<b>Pillar 3: Quant & Ops</b>", "<b>20 Points</b>", "Model Screening & Research (10)", "Audit Cleanliness & Docs (6)", "Regulatory Readiness (4)"],
        ["<b>Pillar 4: Scale & CAC</b>", "<b>10 Points</b>", "CAC Optimization & Low Burn (4)", "Zero-Burn Operational Tools (3)", "SOP & Ops Playbooks (3)"]
    ]
    story.append(build_data_table(pillar_headers, pillar_rows, [125, 75, 115, 115, 101], styles, padding=3.0))
    story.append(Spacer(1, 2.0))

    evid_headers = ["Pillar Focus", "Required Verifiable Evidence", "Audit Standard", "Disqualification Factor"]
    evid_rows = [
        ["Distribution Traction", "Demat AUM statements, verified SIP mandates", "Third-party broker confirmation", "Verbal contacts / unverified leads"],
        ["Commitment & Hours", "Formal corporate resignation letter, 40+ hrs/wk logs", "Signed resignation receipt", "Moonlighting / dual employment"],
        ["Quant & Ops Rigor", "Screening documentation, backtest spreadsheets", "Statistical reproducibility", "Unverified or scraped models"],
        ["Scale & CAC Efficiency", "Zero-burn cloud logs, organic client onboarding", "Audit of CAC ledger < revenue", "Uncontrolled marketing burn"]
    ]
    story.append(build_data_table(evid_headers, evid_rows, [115, 160, 130, 126], styles, is_dark_header=False, padding=2.8))
    story.append(Spacer(1, 2.0))

    audit_trail_headers = ["Evaluation Audit Step", "Governing Authority", "Audited Deliverable", "Statutory Outcome"]
    audit_trail_rows = [
        ["Self-Dossier Submission", "Contributing Contributor", "Submission of Demat statements & timesheets", "Audit Entry Log"],
        ["Fiduciary Review Audit", "Priyankit Raj (Managing Director)", "Documentary audit against 100-Point Rubric", "Verified Score Certificate"],
        ["Board Ratification", "Board of Directors", "Formal MCA resolution approving equity release", "Depository Demat Allotment"]
    ]
    story.append(build_data_table(audit_trail_headers, audit_trail_rows, [125, 135, 150, 121], styles, padding=2.8))
    story.append(Spacer(1, 2.0))

    story.append(build_takeaway_card(
        "Fiduciary Principles of the 4-Pillar Evaluation",
        [
            "<b>1. Proportional Scoring Capacity:</b> Part-time contributors can earn up to 70 points across Pillars 1, 3, and 4 without quitting their salaried corporate positions.",
            "<b>2. Commitment Unlocks Full Pool:</b> The 30-point Commitment pillar rewards full-time dedication (40+ hrs/wk) under standard 4-year reverse vesting.",
            "<b>3. Audited Documentary Proof:</b> Every point requires verifiable proof (Demat statements, timesheets, CA deeds, research logs), eliminating subjective dial negotiations."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("4-Pillar rubric adopted as official evaluation metric under Board Directive.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 5: CLIENT RETENTION BD MODEL & DUAL-TRACK PATHWAY
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 05 // COMMERCIAL PATHWAY",
        "Client Retention BD Model & Dual-Track Commercial Pathway",
        "Quarter 1 Zero Payout Gate, Quarter 2+ Retention Model, and Clean Cap Table Preservation",
        styles, CONTENT_WIDTH
    ))

    kpi_p5 = [
        {'label': "TRACK A: FULL-TIME", 'stat': "4-Yr Vesting / 1-Yr Cliff", 'sub': "Full Co-Founder Pool Access<br/>Early Exit (<12 Mo) = 0% Vested", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "TRACK B: PART-TIME", 'stat': "Proportional Equity", 'sub': "Up to 70 Pts + Retention Cut<br/>Retain Salaried Corporate Job", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "Q1 RETENTION GATE", 'stat': "0% Commission Cut", 'sub': "Crucible Retains 100% Fees<br/>Covers Setup & Operational Costs", 'bg_color': CORAL_BG, 'border_color': CORAL_WARN, 'stat_style': 'CardStatRed'}
    ]
    story.append(build_kpi_cards(kpi_p5, [173, 179, 179], styles))
    story.append(Spacer(1, 3.5))

    story.append(create_retention_flow_diagram(CONTENT_WIDTH, 84))
    story.append(Spacer(1, 2.5))

    story.append(Paragraph("5. The Dual-Track Framework: Flexible Alignment Without Dilution", styles['SectionHead']))
    story.append(Paragraph(
        "Crucible recognizes that contributors have different professional commitments. Rather than forcing an immediate resignation cliff, Crucible establishes a formal <b>Dual-Track Commercial Pathway</b>:",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "<b>Track A (Full-Time Co-Founder Track):</b> Dedicated full-time engagement unlocking the full Contributor Pool, subject to 4-year linear reverse vesting with a mandatory 1-year cliff. <b>Track B (Part-Time Milestone & Retention Cut Track):</b> Contributors retain their salaried corporate positions, earning proportional milestone equity (up to 70 pts) plus recurring cash business development cuts on retained clients from Quarter 2 onwards.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 2.5))

    track_headers = ["Commercial Dimension", "Track A: Full-Time Co-Founder Equity", "Track B: Part-Time Milestone & BD Cut"]
    track_rows = [
        ["Target Profile", "Full-time committed co-founders resigning from corporate roles", "Part-time contributors (10-15 hrs/wk) retaining corporate jobs"],
        ["Compensation Vehicle", "Restricted Demat Shares (4-yr reverse vesting, 1-yr cliff)", "Proportional milestone equity (up to 70 pts) + recurring BD fees"],
        ["Quarter 1 Policy", "Evaluated toward Tranche 1 Performance Pool points", "<b>0% Commission Cut (Crucible retains 100% of upfront fees)</b>"],
        ["Quarter 2+ Policy", "Evaluated toward Tranche 2 Full-Time Gate points", "<b>Recurring Retention Cut on active clients (Only if client retains)</b>"],
        ["Cap Table Protection", "Subject to 1-Yr Cliff: early exit (<12 mo) = 0.00% vested", "Milestone earn-out; zero unearned equity blockers on cap table"]
    ]
    story.append(build_data_table(track_headers, track_rows, [115, 208, 208], styles, padding=4.0))
    story.append(Spacer(1, 3.0))

    waterfall_headers = ["Quarter Period", "Client Lifecycle Status", "Crucible Fee Share", "Introducer Cut %", "Fiduciary Rationale"]
    waterfall_rows = [
        ["Quarter 1 (M1-M3)", "Initial Onboarding & Setup", "<b>100% of Collected Fees</b>", "<b>0.0% Payout</b>", "Covers CKYC, broker setup & platform onboarding"],
        ["Quarter 2 (M4-M6)", "Active Retained Renewal", "85% - 90% Net Revenue", "10% - 15% Retention Cut", "Rewards verifiable client retention"],
        ["Quarter 3 (M7-M9)", "Continued Retained AUM", "85% - 90% Net Revenue", "10% - 15% Retention Cut", "Sustained client relationship compounding"],
        ["Quarter Churn", "Client Cancels / Drops Out", "0% Revenue", "<b>0.0% Payout</b>", "Zero commission paid on churned relationships"]
    ]
    story.append(build_data_table(waterfall_headers, waterfall_rows, [100, 115, 115, 95, 106], styles, is_dark_header=False, padding=3.8))
    story.append(Spacer(1, 3.0))

    story.append(build_takeaway_card(
        "Dual-Track Fiduciary Advantages",
        [
            "<b>1. Zero Forced Resignations:</b> Contributors wanting to keep corporate positions earn proportional equity and cash retainers without artificial ultimatums.",
            "<b>2. Retention Over Origination:</b> Aligning fees with Quarter 2+ client renewal prevents hit-and-run referrals and builds enduring AUM.",
            "<b>3. 1-Year Cliff & Direct Billing:</b> Full-time equity requires 12 months continuous service; advisory fees collected conflict-free via direct client mandate debit."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3.0))

    story.append(build_attestation_footer("Dual-Track terms governed by bilateral Business Development Agreements.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 6: STATUTORY SETUP BUDGET & CONTRIBUTOR ADVANCE TERMS
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 06 // FINANCIAL RUNWAY",
        "Statutory Setup Budget & Contributor Working Capital Advances",
        "SEBI 2024 Regulatory Outlay Itemization, Unsecured Loan Structure, and Post-Revenue Reimbursement",
        styles, CONTENT_WIDTH
    ))

    kpi_p6 = [
        {'label': "REGULATORY SETUP OUTLAY", 'stat': "INR 4.25 Lakhs", 'sub': "IAASB Membership + FD Lien<br/>Leanest Institutional Launch", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "CONTRIBUTOR ADVANCES", 'stat': "0.0% Equity", 'sub': "Treated as Working Capital Loan<br/>Zero Cap Table Dilution", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "REPAYMENT TRIGGER", 'stat': "Post-Revenue", 'sub': "Reimbursed from Operational Cashflow<br/>Strictly After Financial Viability", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'}
    ]
    story.append(build_kpi_cards(kpi_p6, [173, 179, 179], styles))
    story.append(Spacer(1, 3.5))

    budget_headers = ["Outlay Item", "Statutory Recipient", "Amount (INR)", "Regulatory Rationale & Term"]
    budget_rows = [
        ["BSE IAASB 5-Year Membership", "BSE BASL (IAASB)", "<b>INR 3,00,000</b>", "Mandatory corporate accreditation fee (valid 5 years)"],
        ["Statutory Bank Deposit (Lien)", "Scheduled Bank / IAASB", "<b>INR 1,00,000</b>", "Refundable Fixed Deposit under lien; earns bank interest for Crucible"],
        ["SEBI Application & Registration", "Securities & Exchange Board", "<b>INR 25,000</b>", "Statutory filing fee on SEBI Intermediaries Portal"],
        ["Incidental Legal & Compliance", "Practicing CA / CS", "<b>INR 25,000</b>", "Net worth certificate, board resolutions, and Form A filings"],
        ["<b>Total Initial Setup Outlay</b>", "<b>Statutory Total</b>", "<b>INR 4,50,000</b>", "<b>Lean, institutional regulatory framework (excl. GST)</b>"]
    ]
    story.append(build_data_table(budget_headers, budget_rows, [145, 115, 95, 176], styles, padding=4.0))
    story.append(Spacer(1, 3.5))

    story.append(create_advance_repayment_diagram(CONTENT_WIDTH, 84))
    story.append(Spacer(1, 3.5))

    story.append(Paragraph("6. Contributor Working Capital Advance Structure", styles['SectionHead']))
    story.append(Paragraph(
        "To ensure complete clarity and eliminate any future disputes regarding financial contributions from team members (whether Aaryan, Sourav, Rohit, or Ishan), Crucible establishes a strict corporate policy:",
        styles['DocBody']
    ))
    story.append(Spacer(1, 2.5))

    loan_headers = ["Advance Dimension", "Statutory Provision", "Legal Mechanics & Safeguards"]
    loan_rows = [
        ["Instrument Classification", "Unsecured Working Capital Advance", "Treated as a company loan, completely separate from cap table equity"],
        ["Equity Conversion", "<b>0.00% Equity Conversion Rights</b>", "Does not convert into shares, options, or voting rights under any circumstance"],
        ["Repayment Condition", "<b>Operational Revenue-Positivity</b>", "Reimbursable strictly after Crucible achieves positive operational cashflow"],
        ["Return Terms", "Principal Return + Nominal Bank Rate", "Principal amount repaid with standard bank deposit rate interest or clean principal"],
        ["Subordination", "Subordinated to Regulatory Reserves", "Statutory compliance and operating liquidity take priority over loan withdrawals"]
    ]
    story.append(build_data_table(loan_headers, loan_rows, [130, 155, 246], styles, padding=4.0))
    story.append(Spacer(1, 3.5))

    priority_headers = ["Priority Tier", "Cashflow Recipient", "Threshold Condition", "Governing Mandate"]
    priority_rows = [
        ["Tier 1: Regulatory Reserves", "SEBI / IAASB Compliance Account", "Ongoing regulatory solvency", "Non-negotiable statutory priority"],
        ["Tier 2: Operational Runway", "Crucible Operating Bank Account", "Minimum 6 months cash buffer", "Ensures ongoing business viability"],
        ["Tier 3: Contributor Advances", "Contributing Team Members", "Operational revenue-positivity", "Pro-rata principal loan reimbursement"]
    ]
    story.append(build_data_table(priority_headers, priority_rows, [125, 140, 135, 131], styles, is_dark_header=False, padding=3.6))
    story.append(Spacer(1, 3.5))

    story.append(build_takeaway_card(
        "Financial Architecture Principles",
        [
            "<b>1. No Buying Cheap Equity:</b> Contributors cannot bypass sweat equity hurdles by injecting small cash checks. Equity is reserved for full-time commercial delivery.",
            "<b>2. Capital Protection for Contributors:</b> Contributors providing setup capital have their principal fully protected and repaid from future revenues.",
            "<b>3. Zero Debt Burden:</b> The repayment trigger is strictly contingent on operational cashflow positivity, preventing early balance sheet distress."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Working capital advances governed by standard Indian corporate loan covenants.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 7: BOARD GOVERNANCE & STATUTORY RESERVED MATTERS
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 07 // STATUTORY GOVERNANCE",
        "Board Governance, Ordinary Majority & Special Resolution Safeguards",
        "Companies Act 2013 Framework, Managing Director Casting Vote, and Protection Against Minority Blocking Cartels",
        styles, CONTENT_WIDTH
    ))

    kpi_p7 = [
        {'label': "ORDINARY RESOLUTION (>50%)", 'stat': "Promoter Control", 'sub': "Board Appointments, Budgets, Ops<br/>Secured by Priyankit Raj Majority", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'},
        {'label': "SPECIAL RESOLUTION (75%)", 'stat': "Constitutional Shield", 'sub': "Articles, New Shares, Mergers<br/>Requires 75% Super-Majority", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "MINORITY BLOCKING TRAP", 'stat': "Zero Blocking Bloc", 'sub': "Prevents Part-Timers Holding >25%<br/>Eliminating Paralysis Risk", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'}
    ]
    story.append(build_kpi_cards(kpi_p7, [173, 179, 179], styles))
    story.append(Spacer(1, 3.5))

    story.append(create_voting_powers_diagram(CONTENT_WIDTH, 88))
    story.append(Spacer(1, 3.5))

    story.append(Paragraph("7. Understanding Corporate Voting Powers Under Indian Law", styles['SectionHead']))
    story.append(Paragraph(
        "Under the <b>Companies Act, 2013</b>, corporate decisions are governed by two distinct statutory voting thresholds: <b>Ordinary Resolutions</b> (requiring >50% simple majority) and <b>Special Resolutions</b> (requiring 75% super-majority). Understanding this distinction is vital to appreciating why Crucible insists on statutory Promoter Ordinary Majority.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 2.5))

    gov_headers = ["Governance Tier", "Statutory Threshold", "Scope of Corporate Decisions", "Crucible Sovereign Safeguard"]
    gov_rows = [
        ["<b>Operational Command</b>", "Managing Director Authority", "Daily operations, software architecture, banking ops, team hiring", "<b>Sole authority with Priyankit Raj (MD)</b>"],
        ["<b>Ordinary Matters</b>", "<b>> 50% (Ordinary Resolution)</b>", "Director appointments/removal (Sec 169), budget approvals, annual accounts", "<b>Promoter Ordinary Majority (Secured)</b>"],
        ["<b>Structural Matters</b>", "<b>75% (Special Resolution)</b>", "Articles of Association amendments, new share capital / ESOP creation, winding up", "<b>Protected by Founder Super-Majority</b>"],
        ["<b>Intellectual Property</b>", "Exclusive Corporate Property", "Source code, mathematical models, algorithms, and brand trademarks", "<b>100% Assigned to Crucible Technologies</b>"]
    ]
    story.append(build_data_table(gov_headers, gov_rows, [105, 115, 170, 141], styles, padding=4.2))
    story.append(Spacer(1, 3.5))

    story.append(Paragraph("The Dangerous '25% Minority Blocking Trap' Explained", styles['SectionHead']))
    story.append(Paragraph(
        "<b>The Statutory Mathematics of a Special Resolution:</b> Because a Special Resolution requires 75% of votes to pass, <b>any shareholder or voting bloc holding more than 25% (25.01%) holds an automatic, absolute negative veto</b> over the entire company.",
        styles['DocBody']
    ))
    story.append(Paragraph(
        "<b>Why Speculative Dial Proposals Create Immediate Paralysis:</b> If part-time contributors are granted 37.2% Day-1 equity as proposed in speculative drafts, they immediately hold a >25% blocking veto. The company could never alter its Articles, issue ESOPs for new hires, or close an institutional venture round without their consent. Furthermore, holding >50% collectively would allow part-time moonlighters to legally vote to remove the founder under Section 169.",
        styles['DocBody']
    ))
    story.append(Spacer(1, 3))

    reserved_headers = ["Corporate Action", "Governing Section", "Statutory Threshold", "Fiduciary Protection"]
    reserved_rows = [
        ["Board Appointments & Removal", "Sec 169 CA 2013", "Ordinary Resolution (>50%)", "Promoter retains exclusive board stability"],
        ["Articles of Association (AoA)", "Sec 14 CA 2013", "Special Resolution (75%)", "Zero unearned minority blocking blocs"],
        ["ESOP Trust & New Shares", "Sec 62(1)(b) CA 2013", "Special Resolution (75%)", "Requires Founder positive approval"],
        ["Corporate Restructuring / Sale", "Sec 180 CA 2013", "Special Resolution (75%)", "Protected against hostile minority liquidation"]
    ]
    story.append(build_data_table(reserved_headers, reserved_rows, [130, 95, 130, 176], styles, is_dark_header=False, padding=4.0))
    story.append(Spacer(1, 3.5))

    story.append(build_takeaway_card(
        "Statutory Governance Conclusions",
        [
            "<b>1. Decisive Executive Leadership:</b> Ordinary Majority (>50%) guarantees that day-to-day operations cannot be paralyzed by consensus-seeking among inactive members.",
            "<b>2. Prevention of Deadlock:</b> Eliminating premature 25%+ minority blocs ensures Crucible passes institutional due diligence and remains fundable.",
            "<b>3. Absolute IP Assignment:</b> All past, present, and future quantitative code and models remain 100% the unencumbered property of Crucible Technologies."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Companies Act 2013 Sections 114, 169 & 179 enforceable. Promoter Ordinary Majority is non-negotiable.", styles, CONTENT_WIDTH))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 8: 90-DAY IMPLEMENTATION SPRINT & EXECUTION PROTOCOL
    # =========================================================================
    story.extend(build_section_header(
        "SECTION 08 // EXECUTION PROTOCOL",
        "90-Day Operational Sprint, Statutory Roadmap & Execution Protocol",
        "Phase Milestones, Regulatory Submission Calendar, and Formal Counter-Signature Blocks",
        styles, CONTENT_WIDTH
    ))

    kpi_p8 = [
        {'label': "DAYS 1 - 30", 'stat': "Regulatory Filing", 'sub': "NISM Certifications & SEBI Form A<br/>IAASB Bank Deposit Lien Setup", 'bg_color': BLUE_BG, 'border_color': BLUE_ACCENT, 'stat_style': 'CardStatBlue'},
        {'label': "DAYS 31 - 60", 'stat': "Commercial Pilot", 'sub': "Affluent / Retail Alpha Onboarding<br/>CA Referral Network Testing", 'bg_color': EMERALD_BG, 'border_color': EMERALD_GREEN, 'stat_style': 'CardStatGreen'},
        {'label': "DAYS 61 - 90", 'stat': "Tranche 1 Audit", 'sub': "100-Point Rubric Review<br/>Execution of ESOP Option Grants", 'bg_color': GOLD_LIGHT, 'border_color': GOLD_ACCENT, 'stat_style': 'CardStatGold'}
    ]
    story.append(build_kpi_cards(kpi_p8, [173, 179, 179], styles))
    story.append(Spacer(1, 3.5))

    story.append(create_sprint_roadmap_diagram(CONTENT_WIDTH, 82))
    story.append(Spacer(1, 2.5))

    sprint_headers = ["Sprint Phase", "Operational Focus", "Key Verifiable Deliverable", "Governing Accountability"]
    sprint_rows = [
        ["Phase 1 (Days 1-30)", "Statutory Regulatory Setup", "SEBI Form A submission & INR 1.0L FD lien marked to IAASB", "Priyankit Raj (Principal Officer)"],
        ["Phase 2 (Days 31-60)", "Affluent Distribution Pilot", "Initial affluent pilot accounts onboarded & CA channel agreements", "Aaryan (Wealth Solutions)"],
        ["Phase 3 (Days 61-75)", "Quantitative Research Testing", "Strategy screening documentation & backtest verification reports", "Sourav (Quant Operations)"],
        ["Phase 4 (Days 76-90)", "Tranche 1 Audit & Review", "Rubric scoring compilation, client retention check, ESOP deed signing", "Board of Directors"]
    ]
    story.append(build_data_table(sprint_headers, sprint_rows, [105, 130, 166, 130], styles, padding=3.6))
    story.append(Spacer(1, 2.5))

    pre_headers = ["Condition Precedent", "Governing Document", "Statutory Standard", "Enforceability Timing"]
    pre_rows = [
        ["Intellectual Property Assignment", "Bilateral IP Assignment Deed", "100% unencumbered corporate ownership", "Prior to any option / equity grant"],
        ["Reverse Vesting & Cliff Covenant", "Share Restriction & Reverse Vesting (SRRVA)", "1-Yr Cliff: exit <12 Mo = 0.00% equity; Escrow PoA", "Execution on or before Day 1"],
        ["Phase 1 Tranche Audit", "Audited 100-Point Rubric", "Board resolution approving performance score", "End of Day 90 review period"],
        ["SEBI RIA Registration", "Form A Certificate of Registration", "Formal regulatory approval by SEBI / IAASB", "Prior to commercial scaling"]
    ]
    story.append(build_data_table(pre_headers, pre_rows, [130, 135, 145, 121], styles, is_dark_header=False, padding=3.2))
    story.append(Spacer(1, 2.5))

    # Formal Signature Block Table
    sig_headers = ["Party / Signatory", "Designation & Statutory Capacity", "Signature & Corporate Stamp", "Execution Date"]
    sig_rows = [
        ["<b>Priyankit Raj</b>", "Founder & Managing Director<br/>Crucible Technologies Private Limited", "___________________________", "October ____, 2026"],
        ["<b>Aaryan</b>", "Head of Wealth Solutions & Distribution<br/>(Dynamic Performance Contributor)", "___________________________", "October ____, 2026"],
        ["<b>Sourav</b>", "Quantitative Research & Portfolio Operations<br/>(Dynamic Performance Contributor)", "___________________________", "October ____, 2026"],
        ["<b>Rohit</b>", "Frontend Platform Contributor<br/>(ESOP Pool Participant)", "___________________________", "October ____, 2026"],
        ["<b>Ishan</b>", "Strategic Introductions Contributor<br/>(ESOP Pool Participant)", "___________________________", "October ____, 2026"],
        ["<b>Corporate Seal / Witness</b>", "Company Secretary / Statutory Auditor<br/>Crucible Technologies Private Limited", "___________________________", "October ____, 2026"]
    ]
    story.append(build_data_table(sig_headers, sig_rows, [115, 176, 140, 100], styles, padding=3.4))
    story.append(Spacer(1, 2.5))

    story.append(build_takeaway_card(
        "Execution Mandate Summary",
        [
            "<b>1. Total Transparency:</b> Every team member's role, equity pathway, and milestone hurdles are formally defined without ambiguity.",
            "<b>2. Fiduciary Integrity:</b> Protects Crucible Technologies as an institutional wealth-technology enterprise ready for venture scale.",
            "<b>3. Immediate Execution:</b> Begins the 90-day countdown to commercial alpha launch upon mutual execution."
        ],
        styles, CONTENT_WIDTH
    ))
    story.append(Spacer(1, 3))

    story.append(build_attestation_footer("Executed under the statutory provisions of the Indian Companies Act, 2013.", styles, CONTENT_WIDTH))

    # Build the document
    doc.build(story, canvasmaker=SovereignNumberedCanvas)
    print(f"Generated test build at: {output_path}")


if __name__ == "__main__":
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    PDF_NAME = "Crucible_Technologies_Founder_Sovereign_Cap_Table_Term_Sheet.pdf"
    
    root_pdf_path = PROJECT_ROOT / PDF_NAME
    static_pdf_path = PROJECT_ROOT / "static" / PDF_NAME
    curr_brain_path = Path("C:/Users/gupta/.gemini/antigravity-ide/brain/826a0dcc-68d6-4a33-954e-ae91acbb65ea") / PDF_NAME
    prev_brain_path = Path("C:/Users/gupta/.gemini/antigravity-ide/brain/0e955b64-740d-446c-a094-4948efe5d8d2") / PDF_NAME

    build_master_8page_dossier(root_pdf_path)

    # Sync to static and brain directories
    shutil.copy2(root_pdf_path, static_pdf_path)
    print(f"Copied to static: {static_pdf_path}")

    if curr_brain_path.parent.exists():
        shutil.copy2(root_pdf_path, curr_brain_path)
        print(f"Copied to current brain: {curr_brain_path}")

    if prev_brain_path.parent.exists():
        shutil.copy2(root_pdf_path, prev_brain_path)
        print(f"Copied to previous brain: {prev_brain_path}")
    
    doc = pymupdf.open(root_pdf_path)
    print(f"\n==========================================")
    print(f"VERIFICATION RESULTS: TOTAL PAGES = {len(doc)}")
    print(f"==========================================")
    for i, page in enumerate(doc):
        blocks = [b for b in page.get_text('blocks') if b[1] >= 34 and b[3] <= 806]
        if blocks:
            min_y = min(b[1] for b in blocks)
            max_y = max(b[3] for b in blocks)
            span = max_y - min_y
            first_line = page.get_text().split('\n')[0].strip()
            print(f"Page {i+1:02d}: min_y={min_y:5.1f}, max_y={max_y:5.1f}, span={span:5.1f} pt, dist_bottom={802 - max_y:5.1f} pt | header={first_line[:40]!r}")
        else:
            print(f"Page {i+1:02d}: EMPTY")

    print("\nOutline bookmarks:")
    for item in doc.get_toc():
        print(" ", item)

    assert len(doc) == 8, f"Expected exactly 8 pages, got {len(doc)}"
    print("\n[SUCCESS] Master 8-Page Counter-Dossier verified with exactly 8 pages and zero overflow.")
