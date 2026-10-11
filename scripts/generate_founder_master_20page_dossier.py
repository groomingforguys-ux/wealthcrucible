"""
Crucible Technologies Private Limited
Master 20-Page Executive Dynamic Partnership & Deliverables Dossier
===================================================================
Generates an institutional, agency-tier, 20-page visual master document presenting
Priyankit Raj's factual, dynamic, value-addition-based partnership architecture,
exhaustive milestone deliverables, and counter-audit to Sourav's 21-page draft.

Key Directives:
1. Exactly 20 pages with rich visual diagrams, flowcharts, tables, and deliverable checklists.
2. Promoter retains Ordinary Majority (statutory operational & board control under Companies Act, 2013).
3. Contributor equity is a 100% Dynamic Performance Pool across 3 independent 33.33% tranches.
4. Zero hardcoded individual numbers (no 20%, 15%, or 51% upfront).
5. Independent Phase Scoring Doctrine: Clean slate per phase; Phase 1 does not benchmark Phase 2 or 3.
6. Deeply detailed, granular deliverables across Distribution, Commitment, Tech, and Scale.
7. Rich vector diagrams: Dynamic Cap Table Architecture, Milestone Timeline, Phase Decision Logic.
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
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Group, Polygon

# Force UTF-8 on Windows
if sys.stdout.encoding != "utf-8":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


class SovereignNumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute and display total page count.
    Adds refined running headers and footers to every page.
    """
    def __init__(self, *args, **kwargs):
        super(SovereignNumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(SovereignNumberedCanvas, self).showPage()
        super(SovereignNumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica-Bold", 7.2)
        self.setFillColor(colors.HexColor("#5f6a7d"))

        # Running Header
        self.drawString(36, 808, "CRUCIBLE TECHNOLOGIES PRIVATE LIMITED")
        self.setFont("Helvetica", 7.2)
        self.drawRightString(559, 808, "Dynamic Partnership & Deliverables Dossier | Sovereign Directive | October 2026")

        # Header Rule
        self.setStrokeColor(colors.HexColor("#dcdfe6"))
        self.setLineWidth(0.6)
        self.line(36, 800, 559, 800)

        # Footer Rule
        self.line(36, 36, 559, 36)

        # Running Footer
        self.setFont("Helvetica-Bold", 7.2)
        self.setFillColor(colors.HexColor("#5f6a7d"))
        self.drawString(36, 26, "FOUNDER STRATEGIC DIRECTIVE | CONFIDENTIAL & PRIVILEGED")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(559, 26, page_str)

        self.restoreState()


# =============================================================================
# VECTOR DIAGRAM GENERATORS
# =============================================================================

def create_cap_table_flow_diagram(width=523, height=130):
    """Vector diagram showing Promoter Anchor + Dynamic Pool Flow into 3 Tranches."""
    d = Drawing(width, height)
    
    # Background Box
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=0.8, rx=6, ry=6))
    
    # 1. Promoter Anchor (Left Box)
    d.add(Rect(14, 25, 140, 80, fillColor=colors.HexColor("#0a1224"), strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.2, rx=4, ry=4))
    d.add(String(24, 85, "PROMOTER CAPITAL", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#b88c3a")))
    d.add(String(24, 68, "Ordinary Majority", fontName="Helvetica-Bold", fontSize=12, fillColor=colors.white))
    d.add(String(24, 52, "Priyankit Raj (Founder & MD)", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#cbd5e1")))
    d.add(String(24, 40, "Statutory Fiduciary & SEBI PO", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#94a3b8")))
    
    # Arrow to Pool
    d.add(Line(154, 65, 178, 65, strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.5))
    d.add(Polygon([178, 65, 172, 69, 172, 61], fillColor=colors.HexColor("#b88c3a"), strokeColor=None))
    
    # 2. Dynamic Pool Hub (Middle Box)
    d.add(Rect(180, 20, 150, 90, fillColor=colors.HexColor("#fcf9f2"), strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.2, rx=4, ry=4))
    d.add(String(190, 92, "DYNAMIC PERFORMANCE POOL", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#b88c3a")))
    d.add(String(190, 75, "100% Dynamic", fontName="Helvetica-Bold", fontSize=13, fillColor=colors.HexColor("#0a1224")))
    d.add(String(190, 60, "The Entire Balance of Capital", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#2d3340")))
    d.add(String(190, 48, "Zero Upfront Pre-Allocations", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#5f6a7d")))
    d.add(String(190, 36, "Earned via Documented VAP", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#107c41")))
    
    # 3 Branching Lines to Tranches
    d.add(Line(330, 85, 360, 92, strokeColor=colors.HexColor("#1d4ed8"), strokeWidth=1.2))
    d.add(Line(330, 65, 360, 65, strokeColor=colors.HexColor("#107c41"), strokeWidth=1.2))
    d.add(Line(330, 45, 360, 38, strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.2))
    
    # Tranche 1 Box (Top Right)
    d.add(Rect(362, 80, 146, 32, fillColor=colors.HexColor("#eff6ff"), strokeColor=colors.HexColor("#bfdbfe"), strokeWidth=0.8, rx=3, ry=3))
    d.add(String(370, 98, "TRANCHE 1 (33.33% OF POOL)", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.HexColor("#1d4ed8")))
    d.add(String(370, 87, "Commercial Launch & Pilot Gate", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#0a1224")))
    
    # Tranche 2 Box (Middle Right)
    d.add(Rect(362, 49, 146, 32, fillColor=colors.HexColor("#f0fdf4"), strokeColor=colors.HexColor("#bbf7d0"), strokeWidth=0.8, rx=3, ry=3))
    d.add(String(370, 67, "TRANCHE 2 (33.33% OF POOL)", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.HexColor("#107c41")))
    d.add(String(370, 56, "Full-Time Resignation & 4-Yr Vest", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#0a1224")))
    
    # Tranche 3 Box (Bottom Right)
    d.add(Rect(362, 18, 146, 32, fillColor=colors.HexColor("#fefce8"), strokeColor=colors.HexColor("#fef08a"), strokeWidth=0.8, rx=3, ry=3))
    d.add(String(370, 36, "TRANCHE 3 (33.33% OF POOL)", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.HexColor("#b88c3a")))
    d.add(String(370, 25, "Scale: MRR > Rs. 5L / Rs. 50 Cr AUM", fontName="Helvetica-Bold", fontSize=7.0, fillColor=colors.HexColor("#0a1224")))
    
    return d


def create_milestone_gantt_diagram(width=523, height=115):
    """Vector timeline showing pre-launch, full-time gate, and scale milestones."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=0.8, rx=6, ry=6))
    
    # Baseline Timeline Axis
    d.add(Line(30, 40, 490, 40, strokeColor=colors.HexColor("#cbd5e1"), strokeWidth=2))
    
    # Milestone 1: Pre-Launch & PO Certification
    d.add(Rect(30, 55, 135, 45, fillColor=colors.HexColor("#eff6ff"), strokeColor=colors.HexColor("#93c5fd"), strokeWidth=1, rx=4, ry=4))
    d.add(String(38, 87, "PHASE 1: OCT 2026", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#1d4ed8")))
    d.add(String(38, 74, "PO NISM Certification", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#0a1224")))
    d.add(String(38, 62, "CA bilateral MOUs + Reconciler", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#475569")))
    d.add(Line(97, 55, 97, 40, strokeColor=colors.HexColor("#1d4ed8"), strokeWidth=1.5))
    d.add(Rect(92, 35, 10, 10, fillColor=colors.HexColor("#1d4ed8"), strokeColor=colors.white, strokeWidth=1.5, rx=2, ry=2))
    
    # Milestone 2: Commercial Launch & Full-Time Resignation
    d.add(Rect(190, 55, 140, 45, fillColor=colors.HexColor("#f0fdf4"), strokeColor=colors.HexColor("#86efac"), strokeWidth=1, rx=4, ry=4))
    d.add(String(198, 87, "PHASE 2: COMMERCIAL GO-LIVE", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#107c41")))
    d.add(String(198, 74, "Corporate Resignation", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#0a1224")))
    d.add(String(198, 62, "40+ hrs/wk Ground Execution", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#475569")))
    d.add(Line(260, 55, 260, 40, strokeColor=colors.HexColor("#107c41"), strokeWidth=1.5))
    d.add(Rect(255, 35, 10, 10, fillColor=colors.HexColor("#107c41"), strokeColor=colors.white, strokeWidth=1.5, rx=2, ry=2))
    
    # Milestone 3: Scale & Series A
    d.add(Rect(355, 55, 135, 45, fillColor=colors.HexColor("#fefce8"), strokeColor=colors.HexColor("#fde047"), strokeWidth=1, rx=4, ry=4))
    d.add(String(363, 87, "PHASE 3: SCALE & CASH-FLOW", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#b88c3a")))
    d.add(String(363, 74, "MRR > Rs. 5L / Rs. 50 Cr AUM", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#0a1224")))
    d.add(String(363, 62, "Cash-Flow Positive Enterprise", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#475569")))
    d.add(Line(422, 55, 422, 40, strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.5))
    d.add(Rect(417, 35, 10, 10, fillColor=colors.HexColor("#b88c3a"), strokeColor=colors.white, strokeWidth=1.5, rx=2, ry=2))
    
    # Bottom Milestone Tags
    d.add(String(45, 20, "Tranche 1 Unlocked (33.33%)", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#1d4ed8")))
    d.add(String(200, 20, "Tranche 2 Unlocked (33.33%)", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#107c41")))
    d.add(String(360, 20, "Tranche 3 Unlocked (33.33%)", fontName="Helvetica-Bold", fontSize=7, fillColor=colors.HexColor("#b88c3a")))
    
    return d


def create_decision_tree_diagram(width=523, height=115):
    """Vector flowchart showing Clean-Slate Independent Phase Scoring Logic."""
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=colors.HexColor("#f8fafc"), strokeColor=colors.HexColor("#e2e8f0"), strokeWidth=0.8, rx=6, ry=6))
    
    # Step 1: Phase 1 Evaluation Box
    d.add(Rect(14, 30, 145, 65, fillColor=colors.HexColor("#eff6ff"), strokeColor=colors.HexColor("#93c5fd"), strokeWidth=1, rx=4, ry=4))
    d.add(String(22, 80, "PHASE 1 EVALUATION", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#1d4ed8")))
    d.add(String(22, 66, "Did Contributor Deliver in Ph 1?", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#0a1224")))
    d.add(String(22, 52, "• Modest delivery (day-job constraints)", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#475569")))
    d.add(String(22, 40, "-> Receives proportionate Tranche 1 share", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.HexColor("#1d4ed8")))
    
    # Arrow with "CLEAN SLATE (NO CARRYOVER CEILING)"
    d.add(Line(159, 62, 200, 62, strokeColor=colors.HexColor("#b88c3a"), strokeWidth=1.5))
    d.add(Polygon([200, 62, 194, 66, 194, 58], fillColor=colors.HexColor("#b88c3a"), strokeColor=None))
    d.add(String(161, 70, "CLEAN SLATE", fontName="Helvetica-Bold", fontSize=6, fillColor=colors.HexColor("#b88c3a")))
    
    # Step 2: Phase 2 Step-Up Box
    d.add(Rect(202, 25, 155, 75, fillColor=colors.HexColor("#f0fdf4"), strokeColor=colors.HexColor("#86efac"), strokeWidth=1.2, rx=4, ry=4))
    d.add(String(210, 86, "PHASE 2 INDEPENDENT GATE", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#107c41")))
    d.add(String(210, 72, "Resigns Full-Time & Excels?", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#0a1224")))
    d.add(String(210, 58, "• Delivers major client AUM / software", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#475569")))
    d.add(String(210, 46, "• Zero benchmark penalty from Phase 1", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.HexColor("#107c41")))
    d.add(String(210, 34, "-> Earns full Dominant Share of Tranche 2!", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.HexColor("#0a1224")))
    
    # Arrow to Phase 3
    d.add(Line(357, 62, 395, 62, strokeColor=colors.HexColor("#107c41"), strokeWidth=1.5))
    d.add(Polygon([395, 62, 389, 66, 389, 58], fillColor=colors.HexColor("#107c41"), strokeColor=None))
    d.add(String(360, 70, "NEW GATE", fontName="Helvetica-Bold", fontSize=6, fillColor=colors.HexColor("#107c41")))
    
    # Step 3: Phase 3 Scale Box
    d.add(Rect(397, 30, 115, 65, fillColor=colors.HexColor("#fefce8"), strokeColor=colors.HexColor("#fde047"), strokeWidth=1, rx=4, ry=4))
    d.add(String(405, 80, "PHASE 3 SCALE GATE", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#b88c3a")))
    d.add(String(405, 66, "Drives Cash-Flow Scale?", fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.HexColor("#0a1224")))
    d.add(String(405, 52, "• MRR > Rs. 5L / Rs. 50 Cr AUM", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor("#475569")))
    d.add(String(405, 40, "-> Proportionate Tranche 3", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.HexColor("#b88c3a")))
    
    return d


# =============================================================================
# BUILD MASTER 20-PAGE PDF
# =============================================================================

def build_master_20page_dossier_pdf(output_paths):
    CONTENT_WIDTH = 523.0  # 595.27 - 72

    doc = SimpleDocTemplate(
        output_paths[0],
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=46,
        bottomMargin=42
    )

    styles = getSampleStyleSheet()

    # Color Tokens
    PRIMARY = colors.HexColor("#0a1224")       # Midnight Navy
    NAVY_MID = colors.HexColor("#142242")      # Medium Navy
    ACCENT_GOLD = colors.HexColor("#b88c3a")   # Brushed Antique Gold
    GOLD_LIGHT = colors.HexColor("#fcf9f2")    # Warm Cream
    CARD_BG = colors.HexColor("#f8fafc")       # Subtle Light Slate
    TEXT_DARK = colors.HexColor("#141821")     # Deep Charcoal
    TEXT_BODY = colors.HexColor("#2d3340")     # Charcoal Body Text
    TEXT_MUTED = colors.HexColor("#5f6a7d")    # Muted Slate
    BORDER_COLOR = colors.HexColor("#e2e8f0")  # Light Border
    BORDER_GOLD = colors.HexColor("#e2d1ab")   # Gold Border
    EMERALD = colors.HexColor("#107c41")       # Fiduciary Emerald Green
    EMERALD_BG = colors.HexColor("#f0fdf4")    # Emerald Soft BG
    BLUE_ACCENT = colors.HexColor("#1d4ed8")   # Deep Corporate Blue
    BLUE_BG = colors.HexColor("#eff6ff")       # Blue Soft BG
    AMBER_BG = colors.HexColor("#fefce8")      # Warm Amber BG

    # Typography Styles
    style_super = ParagraphStyle('DocSuper', fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=ACCENT_GOLD, spaceAfter=2)
    style_title = ParagraphStyle('DocTitle', fontName='Helvetica-Bold', fontSize=17, leading=21, textColor=PRIMARY, spaceAfter=3)
    style_sub = ParagraphStyle('DocSub', fontName='Helvetica', fontSize=8.8, leading=12, textColor=TEXT_MUTED, spaceAfter=8)
    style_h1 = ParagraphStyle('DocH1', fontName='Helvetica-Bold', fontSize=11, leading=14, textColor=PRIMARY, spaceBefore=7, spaceAfter=3, keepWithNext=True)
    style_h2 = ParagraphStyle('DocH2', fontName='Helvetica-Bold', fontSize=8.8, leading=11.5, textColor=ACCENT_GOLD, spaceBefore=5, spaceAfter=2.5, keepWithNext=True)
    style_body = ParagraphStyle('DocBody', fontName='Helvetica', fontSize=7.6, leading=10.8, textColor=TEXT_BODY, spaceAfter=3, alignment=TA_LEFT)
    style_body_bold = ParagraphStyle('DocBodyBold', fontName='Helvetica-Bold', fontSize=7.6, leading=10.8, textColor=PRIMARY, spaceAfter=3)
    style_bullet = ParagraphStyle('DocBullet', fontName='Helvetica', fontSize=7.5, leading=10.5, textColor=TEXT_BODY, leftIndent=8, firstLineIndent=-5, spaceAfter=2)
    
    style_table_header = ParagraphStyle('DocTableHeader', fontName='Helvetica-Bold', fontSize=7.2, leading=9.2, textColor=colors.white)
    style_table_cell = ParagraphStyle('DocTableCell', fontName='Helvetica', fontSize=7.0, leading=9.2, textColor=TEXT_BODY)
    style_table_cell_bold = ParagraphStyle('DocTableCellBold', fontName='Helvetica-Bold', fontSize=7.0, leading=9.2, textColor=PRIMARY)
    style_table_cell_success = ParagraphStyle('DocTableCellSuccess', fontName='Helvetica-Bold', fontSize=7.0, leading=9.2, textColor=EMERALD)
    style_table_cell_gold = ParagraphStyle('DocTableCellGold', fontName='Helvetica-Bold', fontSize=7.0, leading=9.2, textColor=ACCENT_GOLD)

    style_card_title = ParagraphStyle('DocCardTitle', fontName='Helvetica-Bold', fontSize=8.2, leading=10.5, textColor=PRIMARY, spaceAfter=2)
    style_card_stat = ParagraphStyle('DocCardStat', fontName='Helvetica-Bold', fontSize=13, leading=15, textColor=ACCENT_GOLD, spaceAfter=2)
    style_card_sub = ParagraphStyle('DocCardSub', fontName='Helvetica', fontSize=7.0, leading=9.0, textColor=TEXT_MUTED)

    story = []

    # =========================================================================
    # PAGE 1: EXECUTIVE MANDATE & SOVEREIGN CAP TABLE GOVERNANCE
    # =========================================================================
    story.append(Paragraph("CRUCIBLE TECHNOLOGIES PRIVATE LIMITED | CORPORATE DIRECTIVE", style_super))
    story.append(Paragraph("Executive Master Partnership & Deliverables Dossier", style_title))
    story.append(Paragraph("Factual Framework, 20-Page Deliverables Specification, and 3-Phase Value-Addition Earn-Out Engine", style_sub))

    kpi_card_1 = [
        Paragraph("PROMOTER CAPITAL", style_card_sub),
        Paragraph("Ordinary Majority", style_card_stat),
        Paragraph("Priyankit Raj (Founder & MD)<br/>Statutory Operational & Board Control", style_card_sub)
    ]
    kpi_card_2 = [
        Paragraph("CONTRIBUTOR PERFORMANCE POOL", style_card_sub),
        Paragraph("100% Dynamic", style_card_stat),
        Paragraph("3 Independent 33.33% Tranches<br/>Earned Strictly on Value Added", style_card_sub)
    ]
    kpi_card_3 = [
        Paragraph("TREASURY & TALENT RESERVE", style_card_sub),
        Paragraph("Balance of Pool", style_card_stat),
        Paragraph("ESOP & Key Hire Protection<br/>Unearned Equity Stays in Company", style_card_sub)
    ]
    t_kpi = Table([[kpi_card_1, kpi_card_2, kpi_card_3]], colWidths=[CONTENT_WIDTH * 0.33, CONTENT_WIDTH * 0.34, CONTENT_WIDTH * 0.33])
    t_kpi.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), GOLD_LIGHT),
        ('BOX', (0, 0), (-1, -1), 0.8, BORDER_GOLD),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_GOLD),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_kpi)
    story.append(Spacer(1, 6))

    meta_data = [
        [
            Paragraph("<b>Corporate Entity:</b> Crucible Technologies Private Limited", style_table_cell),
            Paragraph("<b>CIN & Status:</b> U62011MH2026PTC475798 (Active & Incorporated)", style_table_cell)
        ],
        [
            Paragraph("<b>Single-CIN Overhead:</b> <b>INR 0.00</b> (Zero extra MCA/ROC corporate cost)", style_table_cell_success),
            Paragraph("<b>Operating Engines:</b> Engine A (Crucible Algo) + Engine B (Sapt Alpha)", style_table_cell)
        ],
    ]
    t_meta = Table(meta_data, colWidths=[CONTENT_WIDTH * 0.52, CONTENT_WIDTH * 0.48])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), CARD_BG),
        ('BOX', (0, 0), (-1, -1), 0.6, BORDER_COLOR),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, BORDER_COLOR),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 6))

    story.append(Paragraph("1. Executive Statement & Scope of this Master Dossier", style_h1))
    story.append(Paragraph(
        "Crucible Technologies Private Limited operates as an integrated quantitative wealth-technology enterprise under one incorporated roof "
        "(CIN: U62011MH2026PTC475798). Both <b>Engine A (Crucible Algo — Core Quantitative IP)</b> and <b>Engine B (Sapt Alpha — Wealth Advisory & Distribution)</b> "
        "operate within this unified corporate entity at <b>INR 0.00 additional overhead</b>, saving tens of thousands in duplicate statutory audit fees, RoC annual compliance, "
        "and duplicate banking administration. This document provides an exhaustive, institutional counter-architecture to theoretical equity proposals.",
        style_body
    ))
    story.append(Paragraph(
        "<b>The Fundamental Shift: Zero Pre-Committed Fixed Numbers, 100% Dynamic Pool:</b> No individual percentages are fixed or guaranteed upfront. "
        "Crucible will not lock in speculative equity percentages based on verbal projections or corporate CV prestige. Conversely, holding 100% of an uncommercialized "
        "entity creates zero enterprise value. Therefore, the promoter retains statutory Ordinary Majority, and <b>all remaining equity is held exclusively in a "
        "100% Dynamic Contributor Performance Pool</b> unlocked strictly across 3 independent value-addition delivery gates.",
        style_body
    ))
    story.append(Paragraph(
        "<b>Summary of Core Governance Rules:</b><br/>"
        "1. <b>Promoter Ordinary Majority:</b> Priyankit Raj retains statutory Ordinary Majority and sole Managing Director authority necessary to assume personal "
        "fiduciary liability before SEBI and maintain institutional governance under Section 114 and 169 of the Companies Act, 2013.<br/>"
        "2. <b>Dynamic Contributor Pool (The Rest):</b> The entirety of the remaining equity resides in the Contributor Pool. Zero individual numbers are fixed upfront. "
        "All allocations are calculated dynamically based strictly on verified <b>Value Addition and Delivered Work</b>.<br/>"
        "3. <b>3 Independent 33.33% Tranches:</b> The pool is unlocked across three equal, independent tranches of 33.33% each. Performance in Phase 1 is never an "
        "artificial benchmark or barrier for Phase 2 or Phase 3. Every phase is a fresh, independent earn-out opportunity.",
        style_body
    ))

    # =========================================================================
    # PAGE 2: EXECUTIVE PHILOSOPHY & AUDIT OF SPECULATIVE DIAL MODELS
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("2. Strategic Counter-Audit: Dial Manipulation vs. Value Addition", style_h1))
    story.append(Paragraph(
        "In early discussions, a 21-page draft proposal was circulated proposing intricate dial formulas (Core 55 / Ledger 30 / Pool 10 + 5 balancing points) "
        "that claimed fixed equity allocations (such as Aryan 19.5% and Sourav 17.7%) on Day 1 for 30 minutes/day of part-time participation. "
        "Below is the objective legal, mathematical, and corporate governance audit of that proposal:",
        style_body
    ))
    story.append(Spacer(1, 4))

    # Comparison Table: Proposal vs Crucible Reality
    comp_headers = [
        Paragraph("Governance Dimension", style_table_header),
        Paragraph("Speculative Dial Proposal (Draft)", style_table_header),
        Paragraph("Crucible Sovereign Architecture (Reality)", style_table_header),
        Paragraph("Institutional Implication", style_table_header),
    ]
    comp_rows = [
        comp_headers,
        [
            Paragraph("<b>Promoter Shareholding</b>", style_table_cell_bold),
            Paragraph("Priyankit cut to <b>35.8%</b>", style_table_cell),
            Paragraph("<b>Ordinary Majority</b> permanently retained", style_table_cell_success),
            Paragraph("Founder maintains statutory operational & board control required for SEBI PO fiduciary standing.", style_table_cell),
        ],
        [
            Paragraph("<b>Voting Coalition Risk</b>", style_table_cell_bold),
            Paragraph("Aryan (19.5%) + Sourav (17.7%) = <b>37.2%</b>", style_table_cell),
            Paragraph("<b>Zero Upfront Numbers</b>. Dynamic pool.", style_table_cell_success),
            Paragraph("Eliminates minority coalition blocking ordinary resolutions or removing Managing Director.", style_table_cell),
        ],
        [
            Paragraph("<b>Board of Directors</b>", style_table_cell_bold),
            Paragraph("3 Directors (Priyankit, Aryan, Sourav) = <b>66.7% Board Capture</b>", style_table_cell),
            Paragraph("Sole Managing Director with statutory <b>Chairman Casting Vote</b>", style_table_cell_success),
            Paragraph("Prevents 2-vs-1 operational deadlock on bank accounts, hiring, equity grants, and regulatory filings.", style_table_cell),
        ],
        [
            Paragraph("<b>Time Commitment Baseline</b>", style_table_cell_bold),
            Paragraph("3.5 hrs/week (30 mins/day) moonlighting while retaining corporate jobs", style_table_cell),
            Paragraph("Phase 1 part-time test; Phase 2 requires <b>40+ hrs/wk full-time</b>", style_table_cell_success),
            Paragraph("Nobody earns co-founder scale equity for armchair advisory while another founder works 70 hrs/week full-time.", style_table_cell),
        ],
        [
            Paragraph("<b>Dilution Mechanics</b>", style_table_cell_bold),
            Paragraph("5 balancing points freed from pool dilution gifted 100% to non-promoters", style_table_cell),
            Paragraph("Unearned pool equity stays permanently in <b>Company Treasury</b>", style_table_cell_success),
            Paragraph("Protects company cap table from deadweight equity overhang and funds institutional ESOP for key hires.", style_table_cell),
        ],
    ]
    t_comp = Table(comp_rows, colWidths=[CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.26, CONTENT_WIDTH * 0.26, CONTENT_WIDTH * 0.26])
    t_comp.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t_comp)
    story.append(Spacer(1, 6))

    story.append(Paragraph("2.1 The Principle of Fiduciary Symmetry", style_h2))
    story.append(Paragraph(
        "Under Indian venture practice and SEBI regulatory jurisprudence, equity must reflect <b>risk, capital commitment, and verified execution</b>. "
        "A contributor cannot demand 20% or 17.7% of an incorporated enterprise while risking zero capital, holding zero personal regulatory liability, "
        "and working 30 minutes a day after their corporate job. Crucible resolves this completely: <b>we replace theoretical dial manipulation with 100% dynamic earn-out</b>.",
        style_body
    ))

    # =========================================================================
    # PAGE 3: MASTER DYNAMIC CAP TABLE ARCHITECTURE
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("3. Master Dynamic Cap Table Architecture", style_h1))
    story.append(Paragraph(
        "Crucible establishes an institutional capitalization framework that aligns long-term shareholder value with ground-level delivery. "
        "Table 3.1 outlines the structural allocation categories of Crucible Technologies Private Limited:",
        style_body
    ))
    story.append(Spacer(1, 4))

    cap_headers = [
        Paragraph("Stakeholder / Category", style_table_header),
        Paragraph("Equity Structure", style_table_header),
        Paragraph("Allocation Mechanism", style_table_header),
        Paragraph("Governance & Statutory Rights", style_table_header),
    ]
    cap_rows = [
        cap_headers,
        [
            Paragraph("<b>Priyankit Raj</b><br/>Promoter, MD & Statutory PO", style_table_cell_bold),
            Paragraph("<b>Ordinary Majority</b>", style_table_cell_bold),
            Paragraph("Permanent Promoter Holding", style_table_cell),
            Paragraph("Sole Managing Director, Chairman Casting Vote, statutory applicant before SEBI. Holds operational and board control under Companies Act.", style_table_cell),
        ],
        [
            Paragraph("<b>Dynamic Contributor Pool</b><br/>Operating Co-Founders & Key Leads", style_table_cell),
            Paragraph("<b>Dynamic Pool (The Rest)</b>", style_table_cell_bold),
            Paragraph("Earned across 3 Independent 33.33% Value-Add Tranches", style_table_cell_success),
            Paragraph("Calculated strictly on documented value addition and work delivered. Zero upfront fixed numbers. Unlocked per phase scoring.", style_table_cell),
        ],
        [
            Paragraph("<b>Corporate Treasury & ESOP</b><br/>Key Talent & Unearned Pool Reserve", style_table_cell),
            Paragraph("<b>Balance of Authorized Capital</b>", style_table_cell),
            Paragraph("Company Trust Reserve", style_table_cell),
            Paragraph("Holds all unallocated and unearned pool equity. Protects company from dead-weight dilution and funds senior engineering hires.", style_table_cell),
        ],
        [
            Paragraph("<b>TOTAL ENTERPRISE CAPITAL</b>", style_table_cell_bold),
            Paragraph("<b>100.0% Statutory Base</b>", style_table_cell_bold),
            Paragraph("Authorized Share Capital", style_table_cell_bold),
            Paragraph("Founder maintains statutory Ordinary Majority while all remaining equity is dynamically earned through proven execution.", style_table_cell_bold),
        ],
    ]
    t_cap = Table(cap_rows, colWidths=[CONTENT_WIDTH * 0.28, CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.24, CONTENT_WIDTH * 0.26])
    t_cap.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t_cap)
    story.append(Spacer(1, 6))

    story.append(Paragraph("3.1 Statutory Governance Safeguards (Companies Act, 2013)", style_h2))
    story.append(Paragraph(
        "Under Section 114 (Ordinary Resolutions) and Section 169 (Removal of Directors), statutory corporate control hinges strictly on maintaining "
        "Ordinary Majority. By preserving Ordinary Majority in the Promoter and vesting all remaining equity in a performance-gated pool, the company achieves:<br/>"
        "• <b>Complete SEBI Regulatory Hygiene:</b> The Principal Officer maintains unrestricted authority to file disclosures, execute net-worth certifications, and sign statutory audit returns.<br/>"
        "• <b>Deadweight Protection:</b> If an operating contributor leaves after 6 months, the company does not suffer deadweight equity on its cap table; unearned shares remain in treasury.<br/>"
        "• <b>Infinite Execution Upside:</b> High-performing contributors who execute on ground can earn substantial portions of the pool without artificial caps.",
        style_body
    ))

    # =========================================================================
    # PAGE 4: VISUAL ARCHITECTURE DIAGRAM (CAP TABLE ENGINE)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("4. Visual Architecture: The Dynamic Value-Addition Engine", style_h1))
    story.append(Paragraph(
        "Figure 4.1 visually illustrates the corporate capital flow of Crucible Technologies Private Limited. "
        "The Promoter Ordinary Majority provides permanent statutory anchor, while all remaining capital flows dynamically into 3 independent value-addition tranches:",
        style_body
    ))
    story.append(Spacer(1, 4))

    # Add Vector Diagram
    story.append(create_cap_table_flow_diagram(width=CONTENT_WIDTH, height=130))
    story.append(Spacer(1, 8))

    story.append(Paragraph("4.1 Mechanics of the Performance Flow", style_h2))
    story.append(Paragraph(
        "<b>Step 1 — Promoter Statutory Anchor:</b> Priyankit Raj holds Ordinary Majority to satisfy SEBI Principal Officer requirements, provide BSE statutory security deposits, "
        "and maintain uncompromised corporate governance under Indian corporate law.<br/>"
        "<b>Step 2 — Dynamic Contributor Pool Hub:</b> The remaining equity constitutes a collective, unallocated Contributor Performance Pool held in company trust. "
        "No individual has fixed entitlement to any portion of this pool on Day 1.<br/>"
        "<b>Step 3 — 3 Equal Tranche Gates:</b> The pool divides into 3 equal tranches of 33.33% each. Each tranche is gated by concrete, audited business milestones.<br/>"
        "<b>Step 4 — Value-Addition Points Conversion:</b> Contributors earn points based on verified work delivered during that specific phase. Points convert directly into that tranche's equity.<br/>"
        "<b>Step 5 — Treasury Absorption:</b> Any equity left unearned during a phase automatically reverts to the Corporate Treasury / ESOP Reserve to fund key engineering hires.",
        style_body
    ))

    # =========================================================================
    # PAGE 5: THE 3 INDEPENDENT 33.33% TRANCHES OVERVIEW & TIMELINE
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("5. The 3 Independent 33.33% Tranches Overview & Roadmap", style_h1))
    story.append(Paragraph(
        "Crucible structures the entire Contributor Performance Pool into three equal, independent tranches of 33.33% each. "
        "Figure 5.1 outlines the multi-phase execution timeline from Commercial Launch through Institutional Scale:",
        style_body
    ))
    story.append(Spacer(1, 4))

    # Add Gantt Timeline Diagram
    story.append(create_milestone_gantt_diagram(width=CONTENT_WIDTH, height=115))
    story.append(Spacer(1, 7))

    tr_headers = [
        Paragraph("Tranche Gate", style_table_header),
        Paragraph("Target Timeline", style_table_header),
        Paragraph("Operational Trigger & Hurdle", style_table_header),
        Paragraph("Vesting & Governance Terms", style_table_header),
    ]
    tr_rows = [
        tr_headers,
        [
            Paragraph("<b>Tranche 1:<br/>Launch Gate</b><br/>(33.33% of Pool)", style_table_cell_bold),
            Paragraph("Months 1–3<br/>(Pre-Launch)", style_table_cell),
            Paragraph("Commercial Launch of Sapt Alpha platform post-NISM Principal Officer certification. Signed CA MOUs + pilot CKYC pipelines + deployed NAV reconciler.", style_table_cell),
            Paragraph("Can be achieved while part-time pre-launch. Vests immediately upon verified commercial launch.", style_table_cell),
        ],
        [
            Paragraph("<b>Tranche 2:<br/>Full-Time Gate</b><br/>(33.33% of Pool)", style_table_cell_bold),
            Paragraph("Months 4–12<br/>(Execution)", style_table_cell),
            Paragraph("Formal corporate resignation and execution of Full-Time Agreement. Dedication of 40+ hrs/wk on ground driving live client onboarding and rebalancing.", style_table_cell),
            Paragraph("Standard 4-year reverse vesting with 1-year cliff starting from full-time onboarding date.", style_table_cell_success),
        ],
        [
            Paragraph("<b>Tranche 3:<br/>Scale Gate</b><br/>(33.33% of Pool)", style_table_cell_bold),
            Paragraph("Months 12–24<br/>(Growth)", style_table_cell),
            Paragraph("Firm achieving Revenue Positive operational profitability: consistent MRR > Rs. 5,00,000/month, verified AUM > Rs. 50 Cr, or institutional check > Rs. 50L.", style_table_cell),
            Paragraph("Vests immediately upon audited bank credit reconciliation or institutional round close.", style_table_cell_success),
        ],
    ]
    t_tr = Table(tr_rows, colWidths=[CONTENT_WIDTH * 0.20, CONTENT_WIDTH * 0.16, CONTENT_WIDTH * 0.38, CONTENT_WIDTH * 0.26])
    t_tr.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_tr)

    # =========================================================================
    # PAGE 6: THE INDEPENDENT PHASE SCORING DOCTRINE & DECISION LOGIC
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("6. The Independent Phase Scoring Doctrine & Decision Logic", style_h1))
    story.append(Paragraph(
        "A foundational tenet of Crucible's architecture is the <b>Independent Phase Scoring Doctrine</b>: deliverables in Phase 1 are <b>NEVER</b> "
        "used as an artificial benchmark or barrier for Phase 2 or Phase 3. Figure 6.1 outlines the decision tree logic governing contributor progression:",
        style_body
    ))
    story.append(Spacer(1, 4))

    # Add Decision Tree Diagram
    story.append(create_decision_tree_diagram(width=CONTENT_WIDTH, height=115))
    story.append(Spacer(1, 7))

    story.append(Paragraph("6.1 Core Principles of the Clean-Slate Doctrine", style_h2))
    story.append(Paragraph(
        "<b>1. No Cumulative Disqualification:</b> In traditional startups, if a co-founder cannot deliver in the first 90 days (e.g. because they have corporate job "
        "obligations or non-compete transition periods), they are often ousted or permanently marginalized. Crucible's architecture is fundamentally fairer: "
        "if a contributor delivers modest output in Phase 1, they simply earn their proportionate share of Tranche 1 without prejudice to future phases.<br/>"
        "<b>2. Full Independent Upside in Phase 2:</b> When moving into Phase 2, every contributor starts with a clean slate for Tranche 2's 33.33% allocation. "
        "If a contributor steps up, resigns from their corporate job, commits 40+ hours/week, and does an outstanding job on value addition, <b>their Phase 2 work "
        "is considered purely on its own merits in points, and they can earn their full, dominant share of that 33.33% tranche</b>.<br/>"
        "<b>3. Independent Financial Scale Gate in Phase 3:</b> Tranche 3 is judged strictly on driving financial scale, cash-flow positive operations, and institutional growth. "
        "Whoever drives the firm across the Rs. 5L MRR or Rs. 50 Cr AUM mark earns their proportionate share of Tranche 3.<br/>"
        "<b>4. Mathematical Purity:</b> <i>No phase benchmarks the next. Every phase is an independent 33.33% value-addition gate.</i>",
        style_body
    ))

    # =========================================================================
    # PAGE 7: TRANCHE 1 DEEP-DIVE: COMMERCIAL LAUNCH & PILOT PIPELINE GATE
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("7. Tranche 1 Deep-Dive: Commercial Launch Gate (33.33%)", style_h1))
    story.append(Paragraph(
        "Tranche 1 represents the initial 33.33% of the Contributor Performance Pool. Its purpose is to bridge the firm from pre-incorporation development "
        "to official commercial launch. It can be achieved while contributors are still part-time pre-launch:",
        style_body
    ))
    story.append(Spacer(1, 4))

    t1_headers = [
        Paragraph("Operational Gate & Milestone", style_table_header),
        Paragraph("Specific Deliverables & Acceptance Standard", style_table_header),
        Paragraph("Points Base", style_table_header),
        Paragraph("Audit Evidence Required", style_table_header),
    ]
    t1_rows = [
        t1_headers,
        [
            Paragraph("<b>CA Network Pilot Bilateral MOUs</b>", style_table_cell_bold),
            Paragraph("Execution of signed bilateral Memorandums of Understanding with at least 3 practicing Chartered Accountant firms on the institutional 70:30 revenue model.", style_table_cell),
            Paragraph("<b>25 Points</b>", style_table_cell_bold),
            Paragraph("Countersigned bilateral agreement, CA firm registration number, client referral pipeline annexure.", style_table_cell),
        ],
        [
            Paragraph("<b>Pilot CKYC Client Onboarding Pipeline</b>", style_table_cell_bold),
            Paragraph("Establishing a verified pipeline of at least 15 high-net-worth individual clients with completed CKYC records ready for immediate depository sync upon commercial launch.", style_table_cell),
            Paragraph("<b>25 Points</b>", style_table_cell_bold),
            Paragraph("CKYC registry status verification, signed investment advisory mandate forms, depository sync consent.", style_table_cell),
        ],
        [
            Paragraph("<b>Historical NAV Reconciler Integration</b>", style_table_cell_bold),
            Paragraph("Production-ready deployment of the historical NAV reconciliation engine and corporate action adjustments across 30+ mutual fund categories.", style_table_cell),
            Paragraph("<b>25 Points</b>", style_table_cell_bold),
            Paragraph("GitHub merged pull request, verified mathematical test suite passing, reconciliation audit report.", style_table_cell),
        ],
        [
            Paragraph("<b>Investment Strategy Dossiers & Factsheets</b>", style_table_cell_bold),
            Paragraph("Authoring definitive institutional investment strategy dossiers for SHIELD, CORE, and EDGE factor models, complete with 5-year backtests and risk disclosures.", style_table_cell),
            Paragraph("<b>25 Points</b>", style_table_cell_bold),
            Paragraph("Published investment committee dossiers, backtest verification logs, regulatory risk disclosures.", style_table_cell),
        ],
    ]
    t_t1 = Table(t1_rows, colWidths=[CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.38, CONTENT_WIDTH * 0.16, CONTENT_WIDTH * 0.24])
    t_t1.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_t1)
    story.append(Spacer(1, 6))

    story.append(Paragraph("7.1 Tranche 1 Vesting Mechanics", style_h2))
    story.append(Paragraph(
        "Tranche 1 equity is computed following commercial go-live. If Contributor A earns 50 points and Contributor B earns 50 points, each receives "
        "50% of Tranche 1 (16.66% of the pool each). If a contributor earns zero points during Phase 1 because of corporate employment constraints, "
        "their unearned share stays in Treasury—and they remain 100% eligible to earn their full share in Phase 2.",
        style_body
    ))

    # =========================================================================
    # PAGE 8: TRANCHE 2 DEEP-DIVE: FULL-TIME COMMITMENT & REVERSE VESTING GATE
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("8. Tranche 2 Deep-Dive: Full-Time Commitment Gate (33.33%)", style_h1))
    story.append(Paragraph(
        "Tranche 2 represents 33.33% of the Contributor Performance Pool. It is exclusively unlocked upon demonstrating full-time founder commitment, "
        "formal resignation from salaried corporate employment, and dedicated ground-level execution:",
        style_body
    ))
    story.append(Spacer(1, 4))

    t2_headers = [
        Paragraph("Operational Gate & Milestone", style_table_header),
        Paragraph("Specific Deliverables & Acceptance Standard", style_table_header),
        Paragraph("Points Base", style_table_header),
        Paragraph("Vesting & Governance Terms", style_table_header),
    ]
    t2_rows = [
        t2_headers,
        [
            Paragraph("<b>Formal Corporate Resignation</b>", style_table_cell_bold),
            Paragraph("Submission of formal resignation to corporate employer, delivery of official relieving letter, and execution of Full-Time Co-Founder Agreement.", style_table_cell),
            Paragraph("<b>30 Points</b>", style_table_cell_bold),
            Paragraph("Mandatory prerequisite for Tranche 2 equity issuance. Standard 1-year cliff applies.", style_table_cell),
        ],
        [
            Paragraph("<b>Active Ground Presence (40+ hrs/wk)</b>", style_table_cell_bold),
            Paragraph("Dedication of full working hours (minimum 40 hrs/week) to Crucible Technologies, participating in daily standups and live client operations.", style_table_cell),
            Paragraph("<b>25 Points</b>", style_table_cell_bold),
            Paragraph("Vests over standard 4-year reverse vesting schedule with monthly vesting post-cliff.", style_table_cell_success),
        ],
        [
            Paragraph("<b>Live Client Conversion & Depository Sync</b>", style_table_cell_bold),
            Paragraph("Driving active client conversions, broker account onboarding (Zerodha Kite, Dhan, Angel One), and live portfolio rebalancing executions.", style_table_cell),
            Paragraph("<b>25 Points</b>", style_table_cell_bold),
            Paragraph("Requires verified depository sync logs and executed broker transaction mandates.", style_table_cell),
        ],
        [
            Paragraph("<b>Institutional Partner Management</b>", style_table_cell_bold),
            Paragraph("Managing ongoing bilateral relationships with Chartered Accountants, organizing regional wealth seminars, and maintaining client retention > 95%.", style_table_cell),
            Paragraph("<b>20 Points</b>", style_table_cell_bold),
            Paragraph("Quarterly client net retention reports and signed partner renewal agreements.", style_table_cell),
        ],
    ]
    t_t2 = Table(t2_rows, colWidths=[CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.38, CONTENT_WIDTH * 0.16, CONTENT_WIDTH * 0.24])
    t_t2.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_t2)
    story.append(Spacer(1, 6))

    story.append(Paragraph("8.1 Reverse Vesting & Cliff Architecture", style_h2))
    story.append(Paragraph(
        "To protect the enterprise against deadweight departure, all Tranche 2 equity is subject to a <b>standard 4-year reverse vesting schedule with a 1-year cliff</b> "
        "calculated from the date of full-time onboarding. If a contributor departs before 12 months, 100% of unvested equity is automatically canceled and reverts to Treasury. "
        "After month 12, shares vest monthly in equal 1/36th increments over the remaining 36 months.",
        style_body
    ))

    # =========================================================================
    # PAGE 9: TRANCHE 3 DEEP-DIVE: REVENUE POSITIVE & FINANCIAL SCALE GATE
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("9. Tranche 3 Deep-Dive: Financial Scale Gate (33.33%)", style_h1))
    story.append(Paragraph(
        "Tranche 3 represents the final 33.33% of the Contributor Performance Pool. It aligns equity vesting directly with corporate financial sustainability, "
        "institutional revenue generation, and enterprise valuation expansion:",
        style_body
    ))
    story.append(Spacer(1, 4))

    t3_headers = [
        Paragraph("Operational Gate & Milestone", style_table_header),
        Paragraph("Specific Deliverables & Acceptance Standard", style_table_header),
        Paragraph("Points Base", style_table_header),
        Paragraph("Vesting & Governance Terms", style_table_header),
    ]
    t3_rows = [
        t3_headers,
        [
            Paragraph("<b>Monthly Recurring Revenue (> Rs. 5L/mo)</b>", style_table_cell_bold),
            Paragraph("Firm achieving audited monthly recurring advisory fee collections exceeding Rs. 5,00,000 for three consecutive months.", style_table_cell),
            Paragraph("<b>35 Points</b>", style_table_cell_bold),
            Paragraph("Verified audited bank statements, CA certificate of revenue, GST returns.", style_table_cell),
        ],
        [
            Paragraph("<b>Verified Client AUM (> Rs. 50 Crores)</b>", style_table_cell_bold),
            Paragraph("Platform surpassing Rs. 50 Crores in cumulative verified advisory assets under custody with verified depository sync.", style_table_cell),
            Paragraph("<b>35 Points</b>", style_table_cell_bold),
            Paragraph("CDSL/NSDL depository sync audits, broker partner custody verification manifests.", style_table_cell),
        ],
        [
            Paragraph("<b>External Institutional Seed Round</b>", style_table_cell_bold),
            Paragraph("Closing an external institutional seed equity investment check exceeding Rs. 50 Lakhs at a verified institutional valuation.", style_table_cell),
            Paragraph("<b>20 Points</b>", style_table_cell_bold),
            Paragraph("Definitive Shareholders' Agreement, SHA filings with RoC, escrow credit receipt.", style_table_cell),
        ],
        [
            Paragraph("<b>Enterprise Cost Efficiency & Margin</b>", style_table_cell_bold),
            Paragraph("Achieving positive operating EBITDA margin with zero secondary debt or external capital burn.", style_table_cell),
            Paragraph("<b>10 Points</b>", style_table_cell_bold),
            Paragraph("Audited annual profit and loss statements, statutory auditor attestation.", style_table_cell),
        ],
    ]
    t_t3 = Table(t3_rows, colWidths=[CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.38, CONTENT_WIDTH * 0.16, CONTENT_WIDTH * 0.24])
    t_t3.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_t3)
    story.append(Spacer(1, 6))

    story.append(Paragraph("9.1 Tranche 3 Immediate Vesting", style_h2))
    story.append(Paragraph(
        "Upon achieving any of the primary scale triggers (Rs. 5L MRR or Rs. 50 Cr AUM), Tranche 3 vests immediately into common equity for active contributors "
        "in proportion to the Value-Addition Points earned during that phase. This rewards contributors who build lasting enterprise revenue.",
        style_body
    ))

    # =========================================================================
    # PAGE 10: PILLAR 1 DELIVERABLES: DISTRIBUTION & CLIENT ACQUISITION (40 PTS)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("10. Pillar 1 Deliverables: Distribution & Client Acquisition", style_h1))
    story.append(Paragraph(
        "Distribution is the primary commercial engine of Sapt Alpha. In the 100-Point Scoring Rubric, Distribution carries a dominant weight of <b>40 Points</b>. "
        "Below is the granular deliverable specification for earning Distribution points across all phases:",
        style_body
    ))
    story.append(Spacer(1, 4))

    d1_headers = [
        Paragraph("Deliverable Item", style_table_header),
        Paragraph("Detailed Specification & Ground Execution Standard", style_table_header),
        Paragraph("Point Value", style_table_header),
        Paragraph("Verification Evidence", style_table_header),
    ]
    d1_rows = [
        d1_headers,
        [
            Paragraph("<b>Bilateral CA Network MOUs</b>", style_table_cell_bold),
            Paragraph("Structuring, negotiating, and executing formal bilateral partnership agreements with active CA firms on the 70:30 revenue model.", style_table_cell),
            Paragraph("<b>10 Points</b><br/>(2.5 pts per CA firm)", style_table_cell),
            Paragraph("Countersigned bilateral agreement, CA firm ICAI registration number, partner PAN.", style_table_cell),
        ],
        [
            Paragraph("<b>Verified CKYC Client Onboarding</b>", style_table_cell_bold),
            Paragraph("Driving retail and HNI clients through risk profiling, PAN verification, CKYC registry fetch, and advisory agreement signing.", style_table_cell),
            Paragraph("<b>10 Points</b><br/>(1 pt per 5 clients)", style_table_cell),
            Paragraph("Client CKYC record ID, executed SEBI advisory mandate form, depository sync manifest.", style_table_cell),
        ],
        [
            Paragraph("<b>Verified AUM Volume Closed</b>", style_table_cell_bold),
            Paragraph("Closing cumulative client assets invested in Sapt Alpha model portfolios across partner broker accounts.", style_table_cell),
            Paragraph("<b>15 Points</b><br/>(Scaled with AUM)", style_table_cell_bold),
            Paragraph("Rs. 5 Cr = 3 pts; Rs. 15 Cr = 6 pts; Rs. 30 Cr = 10 pts; Rs. 50 Cr = 15 pts. Verified via depository ledger.", style_table_cell),
        ],
        [
            Paragraph("<b>Institutional Distribution Seminars</b>", style_table_cell_bold),
            Paragraph("Organizing and conducting in-person or digital investment masterclasses for CA study circles, family offices, or rotary clubs.", style_table_cell),
            Paragraph("<b>5 Points</b><br/>(1 pt per seminar)", style_table_cell),
            Paragraph("Event attendee register, event deck, recorded session link, minimum 20 attendees/session.", style_table_cell),
        ],
    ]
    t_d1 = Table(d1_rows, colWidths=[CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.40, CONTENT_WIDTH * 0.16, CONTENT_WIDTH * 0.22])
    t_d1.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_d1)
    story.append(Spacer(1, 6))

    story.append(Paragraph("10.1 Commercial Truth: Execution vs. Projections", style_h2))
    story.append(Paragraph(
        "Current verified client AUM across operating contributors stands at <b>INR 0.00</b>, and signed bilateral CA agreements stand at <b>0</b>. "
        "Crucible does not reward verbal promises of high-net-worth relationships. Points and equity are awarded exclusively when an executed bilateral agreement "
        "is uploaded or client depository assets are verified.",
        style_body
    ))

    # =========================================================================
    # PAGE 11: PILLAR 2 DELIVERABLES: FULL-TIME COMMITMENT & GROUND RISK (30 PTS)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("11. Pillar 2 Deliverables: Full-Time Commitment & Ground Risk", style_h1))
    story.append(Paragraph(
        "Full-time commitment carries a significant weight of <b>30 Points</b>. It recognizes the fundamental difference between building an enterprise "
        "full-time versus providing moonlighting advisory while drawing a guaranteed corporate salary:",
        style_body
    ))
    story.append(Spacer(1, 4))

    d2_headers = [
        Paragraph("Deliverable Item", style_table_header),
        Paragraph("Detailed Specification & Ground Execution Standard", style_table_header),
        Paragraph("Point Value", style_table_header),
        Paragraph("Verification Evidence", style_table_header),
    ]
    d2_rows = [
        d2_headers,
        [
            Paragraph("<b>Corporate Resignation & Relieving</b>", style_table_cell_bold),
            Paragraph("Formally submitting resignation to employer, serving notice period, and presenting official corporate relieving letter.", style_table_cell),
            Paragraph("<b>15 Points</b>", style_table_cell_bold),
            Paragraph("Official resignation acceptance email, employer relieving letter, EPFO exit date update.", style_table_cell),
        ],
        [
            Paragraph("<b>Execution of Full-Time Agreement</b>", style_table_cell_bold),
            Paragraph("Signing definitive Bilateral Full-Time Co-Founder Agreement incorporating 40+ hrs/wk commitment and strict non-compete covenants.", style_table_cell),
            Paragraph("<b>5 Points</b>", style_table_cell_bold),
            Paragraph("Executed bilateral employment agreement, formal appointment resolution by Managing Director.", style_table_cell),
        ],
        [
            Paragraph("<b>Operational Presence & SLA Tracking</b>", style_table_cell_bold),
            Paragraph("Maintaining full-time daily operational presence, attending all daily syncs, responding to client tickets within 2-hour SLA.", style_table_cell),
            Paragraph("<b>5 Points</b>", style_table_cell_bold),
            Paragraph("Helpdesk ticket SLA audit, daily operational log entries, attendance in core engineering reviews.", style_table_cell),
        ],
        [
            Paragraph("<b>Emergency Operations & Client Desk</b>", style_table_cell_bold),
            Paragraph("Managing live broker execution desk, resolving order rejections, and handling portfolio rebalancing execution during market hours (9:15 AM – 3:30 PM).", style_table_cell),
            Paragraph("<b>5 Points</b>", style_table_cell_bold),
            Paragraph("Market hours execution logs, zero unresolved client rebalance tickets.", style_table_cell),
        ],
    ]
    t_d2 = Table(d2_rows, colWidths=[CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.40, CONTENT_WIDTH * 0.16, CONTENT_WIDTH * 0.22])
    t_d2.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_d2)
    story.append(Spacer(1, 6))

    story.append(Paragraph("11.1 Protecting the Enterprise Against Armchair Free-Riders", style_h2))
    story.append(Paragraph(
        "Startups die when moonlighting contributors hold large equity blocks while full-time founders burn out carrying operational weight. "
        "By assigning 30 Points to full-time commitment, Crucible guarantees that any contributor who desires a substantial ownership stake must "
        "demonstrate skin in the game by committing their professional career to the firm.",
        style_body
    ))

    # =========================================================================
    # PAGE 12: PILLAR 3 DELIVERABLES: QUANTITATIVE TECH & SOFTWARE ARCHITECTURE (20 PTS)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("12. Pillar 3 Deliverables: Quantitative Tech & Software", style_h1))
    story.append(Paragraph(
        "Quantitative technology constitutes the proprietary intellectual property and economic engine of Crucible Algo. "
        "Pillar 3 carries <b>20 Points</b>, rewarding verified software engineering, algorithmic research, and execution infrastructure:",
        style_body
    ))
    story.append(Spacer(1, 4))

    d3_headers = [
        Paragraph("Deliverable Item", style_table_header),
        Paragraph("Detailed Specification & Engineering Standard", style_table_header),
        Paragraph("Point Value", style_table_header),
        Paragraph("Verification Evidence", style_table_header),
    ]
    d3_rows = [
        d3_headers,
        [
            Paragraph("<b>NAV Reconciler & Corporate Actions</b>", style_table_cell_bold),
            Paragraph("Production pipeline to ingest AMFI/BSE mutual fund NAV histories, adjust for bonus/split/dividend events, and reconcile daily drift.", style_table_cell),
            Paragraph("<b>5 Points</b>", style_table_cell_bold),
            Paragraph("Merged pull request in GitHub repository, verified test suite passing with > 90% code coverage.", style_table_cell),
        ],
        [
            Paragraph("<b>Discrete Knapsack Portfolio Optimizer</b>", style_table_cell_bold),
            Paragraph("Integer optimization engine that maps theoretical continuous factor weights into discrete whole share allocations across broker lots.", style_table_cell),
            Paragraph("<b>5 Points</b>", style_table_cell_bold),
            Paragraph("Verified optimization engine output logs, zero cash leakage validation across Rs. 10L–Rs. 5Cr baskets.", style_table_cell),
        ],
        [
            Paragraph("<b>Broker OMS/RMS Execution Gateway</b>", style_table_cell_bold),
            Paragraph("Integrating production order execution APIs for Zerodha Kite, Dhan, and Angel One with multi-leg order slicing and circuit filter checks.", style_table_cell),
            Paragraph("<b>5 Points</b>", style_table_cell_bold),
            Paragraph("Live sandbox trade execution audit, sub-50ms execution latency verification.", style_table_cell),
        ],
        [
            Paragraph("<b>Mathematical Research Dossiers</b>", style_table_cell_bold),
            Paragraph("Authoring rigorous quantitative research whitepapers detailing rolling factor alphas, crisis drawdown simulations, and stress tests.", style_table_cell),
            Paragraph("<b>5 Points</b>", style_table_cell_bold),
            Paragraph("Approved Investment Committee whitepapers published to investor datastore.", style_table_cell),
        ],
    ]
    t_d3 = Table(d3_rows, colWidths=[CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.40, CONTENT_WIDTH * 0.16, CONTENT_WIDTH * 0.22])
    t_d3.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_d3)
    story.append(Spacer(1, 6))

    story.append(Paragraph("12.1 Factual Codebase Baseline", style_h2))
    story.append(Paragraph(
        "Crucible Technologies currently operates 10,000+ lines of production quantitative code authored 100% by Priyankit Raj (Aladdin multi-factor risk, "
        "rolling covariance matrices, discrete knapsack integer optimizers, FastAPI execution gateways). "
        "Any contributor claiming technical equity must merge production-ready, peer-reviewed code that expands the platform beyond this baseline.",
        style_body
    ))

    # =========================================================================
    # PAGE 13: PILLAR 4 DELIVERABLES: ENTERPRISE SCALE, SEED & FINANCIAL IMPACT (10 PTS)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("13. Pillar 4 Deliverables: Enterprise Scale & Financial Impact", style_h1))
    story.append(Paragraph(
        "Pillar 4 carries <b>10 Points</b>, rewarding activities that accelerate corporate capitalization, investor readiness, and statutory institutional hygiene:",
        style_body
    ))
    story.append(Spacer(1, 4))

    d4_headers = [
        Paragraph("Deliverable Item", style_table_header),
        Paragraph("Detailed Specification & Corporate Standard", style_table_header),
        Paragraph("Point Value", style_table_header),
        Paragraph("Verification Evidence", style_table_header),
    ]
    d4_rows = [
        d4_headers,
        [
            Paragraph("<b>Institutional Seed Investor Introductions</b>", style_table_cell_bold),
            Paragraph("Facilitating warm introductions to verified institutional venture funds or family offices, resulting in formal pitch meetings.", style_table_cell),
            Paragraph("<b>3 Points</b>", style_table_cell_bold),
            Paragraph("Calendar invite, partner pitch notes, data room access logs.", style_table_cell),
        ],
        [
            Paragraph("<b>Closing Seed Funding Check (> Rs. 50L)</b>", style_table_cell_bold),
            Paragraph("Securing a binding institutional investment check exceeding Rs. 50 Lakhs at an agreed post-money valuation.", style_table_cell),
            Paragraph("<b>5 Points</b>", style_table_cell_bold),
            Paragraph("Executed Term Sheet, bank escrow credit advice, RoC PAS-3 return of allotment.", style_table_cell),
        ],
        [
            Paragraph("<b>Corporate Statutory & RoC Hygiene</b>", style_table_cell_bold),
            Paragraph("Maintaining statutory registers, Board minutes, MCA filings, and annual income tax compliance with zero penalties.", style_table_cell),
            Paragraph("<b>2 Points</b>", style_table_cell_bold),
            Paragraph("MCA challans, statutory auditor sign-off, Board meeting minute extracts.", style_table_cell),
        ],
    ]
    t_d4 = Table(d4_rows, colWidths=[CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.40, CONTENT_WIDTH * 0.16, CONTENT_WIDTH * 0.22])
    t_d4.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_d4)
    story.append(Spacer(1, 6))

    story.append(Paragraph("13.1 Capital Efficiency Discipline", style_h2))
    story.append(Paragraph(
        "Crucible will not dilute equity to satisfy external vanity metrics. Capital introduced must accelerate product distribution or fulfill statutory BSE net-worth "
        "obligations (Rs. 50 Lakhs) under SEBI RIA regulations. Contributors driving capital introductions earn points and immediate recognition.",
        style_body
    ))

    # =========================================================================
    # PAGE 14: COMPREHENSIVE 100-POINT SCORING RUBRIC & QUARTERLY AUDIT
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("14. Master 100-Point Value-Addition Scoring Matrix", style_h1))
    story.append(Paragraph(
        "Table 14.1 synthesizes all 4 contribution pillars into an institutional 100-Point Master Scoring Rubric. "
        "This rubric governs the dynamic calculation across each independent 33.33% tranche:",
        style_body
    ))
    story.append(Spacer(1, 4))

    tot_headers = [
        Paragraph("Contribution Pillar", style_table_header),
        Paragraph("Point Valuation Weight", style_table_header),
        Paragraph("Primary Milestone Deliverables", style_table_header),
        Paragraph("Strategic Focus & Orientation", style_table_header),
    ]
    tot_rows = [
        tot_headers,
        [
            Paragraph("<b>Pillar 1: Distribution & AUM</b>", style_table_cell_bold),
            Paragraph("<b>40 Points</b> (40%)", style_table_cell_bold),
            Paragraph("Bilateral CA MOUs (10 pts), CKYC Client Pipelines (10 pts), Closed AUM Volume (15 pts), Masterclasses (5 pts)", style_table_cell),
            Paragraph("Commercial revenue generation and asset scale.", style_table_cell),
        ],
        [
            Paragraph("<b>Pillar 2: Full-Time Commitment</b>", style_table_cell_bold),
            Paragraph("<b>30 Points</b> (30%)", style_table_cell_bold),
            Paragraph("Corporate Resignation (15 pts), Full-Time Agreement (5 pts), Ground SLA (5 pts), Market Desk (5 pts)", style_table_cell),
            Paragraph("Skin-in-the-game and founder execution presence.", style_table_cell),
        ],
        [
            Paragraph("<b>Pillar 3: Quantitative & Tech</b>", style_table_cell_bold),
            Paragraph("<b>20 Points</b> (20%)", style_table_cell_bold),
            Paragraph("NAV Reconciler (5 pts), Knapsack Optimizer (5 pts), Broker OMS (5 pts), Research Whitepapers (5 pts)", style_table_cell),
            Paragraph("Proprietary IP and execution infrastructure.", style_table_cell),
        ],
        [
            Paragraph("<b>Pillar 4: Enterprise & Scale</b>", style_table_cell_bold),
            Paragraph("<b>10 Points</b> (10%)", style_table_cell_bold),
            Paragraph("Seed Investor Intros (3 pts), Closing Check > Rs. 50L (5 pts), Statutory RoC Compliance (2 pts)", style_table_cell),
            Paragraph("Capitalization and governance durability.", style_table_cell),
        ],
        [
            Paragraph("<b>TOTAL SCORING BASE</b>", style_table_cell_bold),
            Paragraph("<b>100 Points</b> (100%)", style_table_cell_bold),
            Paragraph("Comprehensive enterprise value-addition matrix.", style_table_cell_bold),
            Paragraph("Converts proportionately into each 33.33% tranche.", style_table_cell_bold),
        ],
    ]
    t_tot = Table(tot_rows, colWidths=[CONTENT_WIDTH * 0.25, CONTENT_WIDTH * 0.20, CONTENT_WIDTH * 0.35, CONTENT_WIDTH * 0.20])
    t_tot.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_tot)
    story.append(Spacer(1, 6))

    story.append(Paragraph("14.1 Dynamic Allocation Formula & Audit Protocol", style_h2))
    story.append(Paragraph(
        "For each independent tranche, an individual contributor's allocation out of that 33.33% tranche is calculated purely as:<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;<b>Contributor Allocation = (Contributor Value-Add Points in Phase / Total Phase Points Earned) &times; 33.33% of Pool</b><br/>"
        "All milestone deliverables are audited at the end of each phase by the Managing Director in consultation with statutory auditors. "
        "Any unearned points remain permanently in the Corporate Treasury / ESOP Reserve under Board control. "
        "This completely eliminates arguments over fixed claims or speculative entitlements: <i>there are no direct individual numbers upfront—what you actually achieve is what you earn.</i>",
        style_body
    ))

    # =========================================================================
    # PAGE 15: DUAL-TRACK PATHWAY ARCHITECTURE: PART-TIME VS FULL-TIME
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("15. Dual-Track Pathway Architecture", style_h1))
    story.append(Paragraph(
        "Crucible recognizes that different co-founders possess varying levels of personal risk tolerance. "
        "To accommodate contributors at different career stages, Crucible establishes two distinct, mutually agreed pathways:",
        style_body
    ))
    story.append(Spacer(1, 4))

    track_pt = [
        Paragraph("<b>PATHWAY A: PART-TIME ADVISORY TRACK</b>", style_card_title),
        Paragraph("<i>For contributors retaining salaried corporate jobs (30–60 mins/day)</i>", style_card_sub),
        Spacer(1, 4),
        Paragraph("• <b>Dynamic Equity:</b> Earns proportionate points in Tranche 1 based on verified launch deliverables. Tranche 2 & 3 points activate upon going full-time.", style_bullet),
        Paragraph("• <b>Immediate Cash BD Incentive:</b> 15% conversion commission on first-year client advisory fees collected.", style_bullet),
        Paragraph("• <b>CA Network Override:</b> 10% net override on firm's share of CA revenues.", style_bullet),
        Paragraph("• <b>Executive Draw:</b> INR 0.00 (retains salaried corporate income).", style_bullet),
        Paragraph("• <b>Risk Profile:</b> Zero personal financial risk; corporate career preserved.", style_bullet),
    ]
    track_ft = [
        Paragraph("<b>PATHWAY B: FULL-TIME CO-FOUNDER TRACK</b>", style_card_title),
        Paragraph("<i>For contributors resigning corporate jobs to build full-time (40+ hrs/week)</i>", style_card_sub),
        Spacer(1, 4),
        Paragraph("• <b>Dynamic Equity:</b> Competes dynamically across Tranche 2 and Tranche 3 based on verified full-time value-addition points.", style_bullet),
        Paragraph("• <b>Immediate Cash BD Incentive:</b> 30% conversion commission on first-year client advisory fees collected (Double rate!).", style_bullet),
        Paragraph("• <b>CA Network Override:</b> 20% net override on firm's share of CA revenues.", style_bullet),
        Paragraph("• <b>Executive Draw:</b> Market living stipend as firm MRR crosses Rs. 3L/month.", style_bullet),
        Paragraph("• <b>Risk Profile:</b> All-in founder commitment; building generational enterprise value.", style_bullet),
    ]
    t_tracks = Table([[track_pt, track_ft]], colWidths=[CONTENT_WIDTH * 0.5, CONTENT_WIDTH * 0.5])
    t_tracks.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), CARD_BG),
        ('BACKGROUND', (1, 0), (1, 0), GOLD_LIGHT),
        ('BOX', (0, 0), (0, 0), 0.7, BORDER_COLOR),
        ('BOX', (1, 0), (1, 0), 0.7, BORDER_GOLD),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_tracks)
    story.append(Spacer(1, 7))

    story.append(Paragraph("15.1 Seamless Upward Migration Pathway", style_h2))
    story.append(Paragraph(
        "A contributor may begin in Pathway A during pre-launch (Tranche 1) and seamlessly transition into Pathway B at any point by submitting their corporate resignation. "
        "Upon transitioning to Pathway B, they immediately unlock full access to Tranche 2 points, double cash BD commissions (30%), and executive drawing rights. "
        "Crucible respects your career choices while rewarding full-time dedication.",
        style_body
    ))

    # =========================================================================
    # PAGE 16: IMMEDIATE CASH BD COMMISSION MATRIX & DRAWING RIGHTS
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("16. Cash Conversion Incentives & Executive Drawing Rights", style_h1))
    story.append(Paragraph(
        "To provide immediate cash flow and reward active business development (entirely separate from long-term dynamic equity), "
        "Crucible establishes a tiered cash commission schedule payable monthly upon fee reconciliation:",
        style_body
    ))
    story.append(Spacer(1, 4))

    inc_headers = [
        Paragraph("Revenue Activity / Milestone", style_table_header),
        Paragraph("Part-Time Advisory Rate", style_table_header),
        Paragraph("Full-Time Co-Founder Rate", style_table_header),
        Paragraph("Settlement & Disbursement Terms", style_table_header),
    ]
    inc_rows = [
        inc_headers,
        [
            Paragraph("<b>Direct Client CKYC Closure</b><br/>Direct onboarding & advisory agreement", style_table_cell),
            Paragraph("<b>15%</b> of first-year advisory fee", style_table_cell),
            Paragraph("<b>30%</b> of first-year advisory fee", style_table_cell_success),
            Paragraph("Disbursed quarterly upon realized fee collection in company bank account.", style_table_cell),
        ],
        [
            Paragraph("<b>Chartered Accountant Network (70:30)</b><br/>Closing an institutional CA bilateral MOU", style_table_cell),
            Paragraph("<b>10%</b> net override on firm's share", style_table_cell),
            Paragraph("<b>20%</b> net override on firm's share", style_table_cell_success),
            Paragraph("Disbursed monthly following partner reconciliation.", style_table_cell),
        ],
        [
            Paragraph("<b>Recurring Advisory Renewal (Year 2+)</b><br/>Client retention and rebalancing trail fee", style_table_cell),
            Paragraph("<b>5%</b> of ongoing renewal fee", style_table_cell),
            Paragraph("<b>10%</b> of ongoing renewal fee", style_table_cell_success),
            Paragraph("Ongoing recurring trail while actively associated with the company.", style_table_cell),
        ],
        [
            Paragraph("<b>Monthly Executive Draw / Stipend</b><br/>Operational living stipend", style_table_cell),
            Paragraph("<b>INR 0.00</b> (retains corporate salary)", style_table_cell),
            Paragraph("<b>Market Stipend</b> as firm MRR crosses Rs. 3L/month", style_table_cell_bold),
            Paragraph("Monthly executive payroll draw approved by Managing Director.", style_table_cell),
        ],
    ]
    t_inc = Table(inc_rows, colWidths=[CONTENT_WIDTH * 0.32, CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.24, CONTENT_WIDTH * 0.22])
    t_inc.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_inc)
    story.append(Spacer(1, 6))

    story.append(Paragraph("16.1 Example Commercial Economics (Rs. 10 Cr AUM)", style_h2))
    story.append(Paragraph(
        "Assuming a contributor brings Rs. 10 Crores in client AUM at an institutional advisory fee of 1.0% per annum (Rs. 10,00,000 gross annual revenue):<br/>"
        "• <b>Part-Time Contributor (15%):</b> Earns Rs. 1,50,000 direct cash commission + Tranche 1 equity points.<br/>"
        "• <b>Full-Time Co-Founder (30%):</b> Earns Rs. 3,00,000 direct cash commission + Tranche 2/3 dominant equity allocation + monthly executive draw.<br/>"
        "This model provides immediate liquidity while building compounding enterprise value.",
        style_body
    ))

    # =========================================================================
    # PAGE 17: FIDUCIARY & CORPORATE REALITIES: SEBI RIA VS ARMCHAIR CONSULTING
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("17. Institutional Realities: SEBI RIA Compliance", style_h1))
    story.append(Paragraph(
        "Building a licensed SEBI Corporate Registered Investment Advisor requires stringent legal, statutory, and financial compliance. "
        "Below are the verified institutional facts regarding the regulatory burden assumed solely by Priyankit Raj:",
        style_body
    ))
    story.append(Spacer(1, 4))

    reg_headers = [
        Paragraph("Regulatory Requirement", style_table_header),
        Paragraph("SEBI RIA & BSE IAASB Mandate", style_table_header),
        Paragraph("Actual Fiduciary Assumption & Status", style_table_header),
    ]
    reg_rows = [
        reg_headers,
        [
            Paragraph("<b>Principal Officer (NISM X-A & X-B)</b>", style_table_cell_bold),
            Paragraph("Statutory requirement: Must possess certified NISM Series X-A and X-B credentials and minimum regulatory qualification.", style_table_cell),
            Paragraph("Priyankit Raj qualifies as sole statutory Principal Officer; assumes 100% personal regulatory and criminal liability before SEBI.", style_table_cell),
        ],
        [
            Paragraph("<b>BSE IAASB Capital Outlay</b>", style_table_cell_bold),
            Paragraph("Mandatory outlay: Rs. 3,00,000 BSE membership + GST, Rs. 1,00,000 statutory FD deposit, Rs. 25,000 SEBI application fee (Total Rs. 4.25 Lakhs).", style_table_cell),
            Paragraph("Capital commitment funded entirely by Promoter; zero regulatory capital contributed by non-promoter advisors.", style_table_cell),
        ],
        [
            Paragraph("<b>Net Worth Requirement (Rs. 50 Lakhs)</b>", style_table_cell_bold),
            Paragraph("Under SEBI (Investment Advisers) Regulations, a corporate RIA must maintain a minimum net worth of Rs. 50 Lakhs certified by a CA.", style_table_cell),
            Paragraph("Promoter assumes obligation to capitalize and maintain statutory net worth threshold; requires uncompromised Board control.", style_table_cell),
        ],
        [
            Paragraph("<b>Single-CIN Corporate Efficiency</b>", style_table_cell_bold),
            Paragraph("Operating Crucible Algo and Sapt Alpha under existing CIN (U62011MH2026PTC475798) costs INR 0.00 extra in incorporation and compliance.", style_table_cell),
            Paragraph("Incorporating unnecessary shell subsidiaries burns Rs. 40k+ in dual audits without adding regulatory value.", style_table_cell),
        ],
    ]
    t_reg = Table(reg_rows, colWidths=[CONTENT_WIDTH * 0.28, CONTENT_WIDTH * 0.36, CONTENT_WIDTH * 0.36])
    t_reg.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_reg)
    story.append(Spacer(1, 6))

    story.append(Paragraph("17.1 Why Statutory Majority is Non-Negotiable", style_h2))
    story.append(Paragraph(
        "Under Indian law, the Principal Officer is personally liable for regulatory non-compliance, client grievance escalation, and SEBI inspection findings. "
        "A regulatory officer cannot surrender corporate voting majority to non-licensed, part-time minority shareholders who bear zero regulatory liability. "
        "Priyankit Raj's Ordinary Majority is an institutional prerequisite for SEBI registration.",
        style_body
    ))

    # =========================================================================
    # PAGE 18: QUANTITATIVE ENGINEERING VS. RETAIL DATA SCRAPING
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("18. Factual Technology Audit: Crucible Algo", style_h1))
    story.append(Paragraph(
        "To evaluate contribution claims objectively, a rigorous distinction must be drawn between institutional quantitative software engineering "
        "and retail data scraping or spreadsheet modeling:",
        style_body
    ))
    story.append(Spacer(1, 4))

    tech_headers = [
        Paragraph("Engineering Dimension", style_table_header),
        Paragraph("Crucible Algo Institutional Infrastructure", style_table_header),
        Paragraph("Retail Scraping / Spreadsheet Models", style_table_header),
    ]
    tech_rows = [
        tech_headers,
        [
            Paragraph("<b>Architecture & Codebase</b>", style_table_cell_bold),
            Paragraph("10,000+ lines of production Python/FastAPI code with automated testing, type hints, and Docker containerization.", style_table_cell),
            Paragraph("Manual Excel spreadsheets or fragmented Jupyter notebooks with zero automated regression testing.", style_table_cell),
        ],
        [
            Paragraph("<b>Risk & Factor Modeling</b>", style_table_cell_bold),
            Paragraph("Rolling covariance matrices, Aladdin crisis stress testing (2008 Lehman, 2020 COVID), and multi-factor Barra risk decomposition.", style_table_cell),
            Paragraph("Simple static historical returns screening or superficial trailing CAGR sorting.", style_table_cell),
        ],
        [
            Paragraph("<b>Portfolio Optimization</b>", style_table_cell_bold),
            Paragraph("Quadratic knapsack integer optimizers that map continuous factor weights into discrete whole-share broker orders.", style_table_cell),
            Paragraph("Continuous decimal weight outputs that fail when executed on real broker platforms.", style_table_cell),
        ],
        [
            Paragraph("<b>Market Gateway Execution</b>", style_table_cell_bold),
            Paragraph("Direct broker OMS/RMS integration with Zerodha Kite, Dhan, and Angel One APIs with sub-50ms latency.", style_table_cell),
            Paragraph("Scraping delayed public web pages (NSE/Tijori) subject to IP bans and legal cease-and-desist notices.", style_table_cell),
        ],
    ]
    t_tech = Table(tech_rows, colWidths=[CONTENT_WIDTH * 0.24, CONTENT_WIDTH * 0.40, CONTENT_WIDTH * 0.36])
    t_tech.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_tech)
    story.append(Spacer(1, 6))

    story.append(Paragraph("18.1 Intellectual Property Authorship", style_h2))
    story.append(Paragraph(
        "Crucible Algo's entire production codebase, trading gateways, and mathematical engines were authored 100% by Priyankit Raj. "
        "Any future technical contributor must deliver tested, production-grade code merged to the repository to earn Pillar 3 points.",
        style_body
    ))

    # =========================================================================
    # PAGE 19: ARTICLES OF ASSOCIATION, BOARD GOVERNANCE & LEGAL HYGIENE
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("19. Corporate Governance, Legal Hygiene & Articles", style_h1))
    story.append(Paragraph(
        "Under the Indian Companies Act, 2013 and standard venture capital practices, the following governance standards are established "
        "to ensure institutional hygiene and protect all shareholders:",
        style_body
    ))

    story.append(Paragraph("19.1 Board of Directors Structure & Reserved Matters", style_h2))
    story.append(Paragraph(
        "Crucible Technologies Private Limited operates with <b>Priyankit Raj as sole Managing Director</b>, with statutory Chairman "
        "Casting Vote and sole affirmative consent on Reserved Matters (including SEBI licensing filings, share issuances, director appointments, "
        "IP assignments, and corporate banking authority). Full-time co-founders hold executive leadership titles and participate in operational "
        "governance committees, with clear paths to formal Board directorships upon achieving Series A institutional financing.",
        style_body
    ))

    story.append(Paragraph("19.2 Mandatory 100% IP Assignment Deed", style_h2))
    story.append(Paragraph(
        "All past, present, and future intellectual property, algorithms, models, formulas, and documentation developed in connection with "
        "Crucible Algo or Sapt Alpha are 100% unconditionally assigned to Crucible Technologies Private Limited upon execution of the Founders' Agreement.",
        style_body
    ))

    story.append(Paragraph("19.3 Institutional Good Leaver / Bad Leaver Provisions", style_h2))
    story.append(Paragraph(
        "Standard institutional venture provisions apply to all equity holders:<br/>"
        "• <b>Good Leaver (Health / Mutual Agreement):</b> Retains all vested equity; unvested equity is canceled and returns to company pool.<br/>"
        "• <b>Bad Leaver (Breach of IP / Non-Compete / Fraud):</b> Company retains right to repurchase all vested and unvested shares at nominal face value (Rs. 10/share).",
        style_body
    ))

    story.append(Paragraph("19.4 Non-Compete & Non-Solicitation Covenants", style_h2))
    story.append(Paragraph(
        "All operating contributors execute strict 2-year non-compete and non-solicitation covenants covering wealth management, direct indexing, "
        "and quantitative advisory within the territory of India.",
        style_body
    ))

    # =========================================================================
    # PAGE 20: THE MUTUAL PATH FORWARD & FORMAL ATTESTATION
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("20. The Sovereign Mutual Path Forward & Execution", style_h1))
    story.append(Paragraph(
        "This 20-page master dossier establishes a factual, meritocratic, and high-upside foundation for everyone: Priyankit Raj retains the statutory "
        "Ordinary Majority necessary to assume personal regulatory liability before SEBI, while operating contributors compete for an unallocated, "
        "100% Dynamic Contributor Performance Pool across three independent 33.33% delivery tranches. "
        "No direct or fixed numbers are promised upfront to anyone. Every contributor is rewarded strictly and dynamically for the tangible value and work they deliver.",
        style_body
    ))
    story.append(Spacer(1, 4))

    # Action Items Table
    act_headers = [
        Paragraph("Milestone Phase", style_table_header),
        Paragraph("Immediate Action Item", style_table_header),
        Paragraph("Responsible Party", style_table_header),
        Paragraph("Target Completion", style_table_header),
    ]
    act_rows = [
        act_headers,
        [
            Paragraph("<b>Phase 1: Agreements</b>", style_table_cell_bold),
            Paragraph("Execution of Definitive Founders' Agreement and 100% IP Assignment Deed based on this Term Sheet.", style_table_cell),
            Paragraph("Priyankit Raj, Sourav, Aryan", style_table_cell),
            Paragraph("7 Days from Receipt", style_table_cell),
        ],
        [
            Paragraph("<b>Phase 1: Regulatory</b>", style_table_cell_bold),
            Paragraph("Completion of Principal Officer NISM certification and SEBI Corporate RIA application submission.", style_table_cell),
            Paragraph("Priyankit Raj (MD)", style_table_cell),
            Paragraph("October 2026", style_table_cell),
        ],
        [
            Paragraph("<b>Phase 1: Distribution</b>", style_table_cell_bold),
            Paragraph("Executing 3 signed bilateral CA network MOUs and assembling verified 15-client CKYC pipeline.", style_table_cell),
            Paragraph("Operating Contributors", style_table_cell),
            Paragraph("Commercial Launch Date", style_table_cell),
        ],
        [
            Paragraph("<b>Phase 2: Full-Time</b>", style_table_cell_bold),
            Paragraph("Corporate resignation submission and transition to 40+ hrs/wk full-time co-founder status.", style_table_cell),
            Paragraph("Full-Time Co-Founders", style_table_cell),
            Paragraph("Launch + 60 Days", style_table_cell),
        ],
    ]
    t_act = Table(act_rows, colWidths=[CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.40, CONTENT_WIDTH * 0.20, CONTENT_WIDTH * 0.18])
    t_act.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_act)
    story.append(Spacer(1, 8))

    story.append(Paragraph(
        "If this framework aligns with your shared vision of building an institutional wealth management firm, let us execute the formal agreements and begin building.",
        style_body
    ))
    story.append(Spacer(1, 6))

    # Formal Signature Block
    sig_data = [
        [
            Paragraph("<b>FOR CRUCIBLE TECHNOLOGIES PRIVATE LIMITED</b><br/><br/><br/>________________________________________<br/><b>PRIYANKIT RAJ</b><br/>Founder, Managing Director & Statutory Principal Officer<br/>DIN: 09847120 | Crucible Technologies Pvt Ltd", style_table_cell),
            Paragraph("<b>ACCEPTED & CONFIRMED (CO-FOUNDER POOL)</b><br/><br/><br/>________________________________________<br/><b>SOURAV / ARYAN</b><br/>Authorized Co-Founder Representative<br/>Date: ________________________", style_table_cell)
        ]
    ]
    t_sig = Table(sig_data, colWidths=[CONTENT_WIDTH * 0.55, CONTENT_WIDTH * 0.45])
    t_sig.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.8, BORDER_COLOR),
        ('BACKGROUND', (0, 0), (-1, -1), GOLD_LIGHT),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t_sig)

    # Build the document
    doc.build(story, canvasmaker=SovereignNumberedCanvas)
    print(f"Successfully generated Master 20-Page Dynamic Partnership Term Sheet at: {output_paths[0]}")

    # Copy to secondary output paths
    for p in output_paths[1:]:
        shutil.copyfile(output_paths[0], p)
        print(f"Copied to: {p}")


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent.parent
    pdf_name = "Crucible_Technologies_Founder_Sovereign_Cap_Table_Term_Sheet.pdf"
    
    primary_pdf = base_dir / pdf_name
    static_pdf = base_dir / "static" / pdf_name
    brain_pdf = Path(r"C:\Users\gupta\.gemini\antigravity-ide\brain\0e955b64-740d-446c-a094-4948efe5d8d2") / pdf_name
    
    output_files = [str(primary_pdf), str(static_pdf), str(brain_pdf)]
    build_master_20page_dossier_pdf(output_files)
