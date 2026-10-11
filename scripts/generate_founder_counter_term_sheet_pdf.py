"""
Crucible Technologies Private Limited
Executive Dynamic Partnership & Milestone Cap Table Framework
=============================================================
Generates an institutional, agency-tier, visually rich PDF presenting Priyankit Raj's
factual, dynamic, value-addition-based partnership roadmap.

Key Highlights:
1. NO HARDCODED INDIVIDUAL EQUITY PERCENTAGES:
   - Zero direct or pre-fixed numbers assigned to individuals upfront.
   - Promoter retains statutory Ordinary Majority under Indian corporate law.
   - All remaining equity resides in a 100% DYNAMIC CONTRIBUTOR PERFORMANCE POOL.
2. THE 3 INDEPENDENT 33.33% VALUE-ADD TRANCHES:
   - Tranche 1 (33.33% of Pool): Post-Commercial Launch & Pilot Pipeline Value-Add.
   - Tranche 2 (33.33% of Pool): Full-Time Commitment & Dedicated Execution Value-Add.
   - Tranche 3 (33.33% of Pool): Revenue Positive & Financial Scale Value-Add.
3. INDEPENDENT PHASE SCORING DOCTRINE:
   - Each phase is evaluated independently based on value added in that specific phase.
   - Underperformance in Phase 1 does not disqualify a contributor from earning their share
     in Phase 2 or Phase 3 if they do an outstanding job.
4. OBJECTIVE POINTS & VALUE-ADDITION RUBRIC:
   - Clear criteria for measuring distribution, technical delivery, and revenue impact.
5. SINGLE CORPORATE ENTITY (CIN: U62011MH2026PTC475798):
   - Engine A (Crucible Algo) & Engine B (Sapt Alpha) operate under 1 corporate roof at Rs. 0.00 extra cost.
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
        self.setFont("Helvetica-Bold", 7.5)
        self.setFillColor(colors.HexColor("#5f6a7d"))

        # Running Header
        self.drawString(36, 808, "CRUCIBLE TECHNOLOGIES PRIVATE LIMITED")
        self.setFont("Helvetica", 7.5)
        self.drawRightString(559, 808, "Dynamic Partnership & Milestone Cap Table Framework | October 2026")

        # Header Rule
        self.setStrokeColor(colors.HexColor("#dcdfe6"))
        self.setLineWidth(0.6)
        self.line(36, 800, 559, 800)

        # Footer Rule
        self.line(36, 36, 559, 36)

        # Running Footer
        self.setFont("Helvetica-Bold", 7.5)
        self.setFillColor(colors.HexColor("#5f6a7d"))
        self.drawString(36, 26, "FOUNDER STRATEGIC DIRECTIVE | PRIVATE & CONFIDENTIAL")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(559, 26, page_str)

        self.restoreState()


def build_dynamic_partnership_pdf(output_paths):
    CONTENT_WIDTH = 523.0  # 595.27 - 72

    doc = SimpleDocTemplate(
        output_paths[0],
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=48,
        bottomMargin=44
    )

    styles = getSampleStyleSheet()

    # Color Palette - Quiet Luxury & High-Craft Institutional Agency Aesthetic
    PRIMARY = colors.HexColor("#0a1224")       # Midnight Navy
    NAVY_MID = colors.HexColor("#142242")      # Medium Navy
    ACCENT_GOLD = colors.HexColor("#b88c3a")   # Brushed Antique Gold
    GOLD_LIGHT = colors.HexColor("#fcf9f2")    # Soft Warm Gold / Cream
    CARD_BG = colors.HexColor("#f8fafc")       # Subtle Light Slate
    TEXT_DARK = colors.HexColor("#141821")     # Deep Charcoal
    TEXT_BODY = colors.HexColor("#2d3340")     # Charcoal Body Text
    TEXT_MUTED = colors.HexColor("#5f6a7d")    # Muted Slate
    BORDER_COLOR = colors.HexColor("#e2e8f0")  # Light Border
    BORDER_GOLD = colors.HexColor("#e2d1ab")   # Gold Border
    EMERALD = colors.HexColor("#107c41")       # Fiduciary Emerald Green
    EMERALD_BG = colors.HexColor("#f0fdf4")    # Emerald Soft Background
    BLUE_ACCENT = colors.HexColor("#1d4ed8")   # Deep Corporate Blue
    BLUE_BG = colors.HexColor("#eff6ff")       # Blue Soft Background

    # Typography Styles
    style_super = ParagraphStyle(
        'DocSuper',
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        textColor=ACCENT_GOLD,
        alignment=TA_LEFT,
        spaceAfter=3
    )

    style_title = ParagraphStyle(
        'DocTitle',
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=PRIMARY,
        alignment=TA_LEFT,
        spaceAfter=3
    )

    style_sub = ParagraphStyle(
        'DocSub',
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=TEXT_MUTED,
        alignment=TA_LEFT,
        spaceAfter=9
    )

    style_h1 = ParagraphStyle(
        'DocH1',
        fontName='Helvetica-Bold',
        fontSize=11.5,
        leading=14.5,
        textColor=PRIMARY,
        spaceBefore=9,
        spaceAfter=3.5,
        keepWithNext=True
    )

    style_h2 = ParagraphStyle(
        'DocH2',
        fontName='Helvetica-Bold',
        fontSize=9.2,
        leading=12.5,
        textColor=ACCENT_GOLD,
        spaceBefore=6,
        spaceAfter=3,
        keepWithNext=True
    )

    style_body = ParagraphStyle(
        'DocBody',
        fontName='Helvetica',
        fontSize=7.8,
        leading=11.2,
        textColor=TEXT_BODY,
        spaceAfter=3.5,
        alignment=TA_LEFT
    )

    style_body_bold = ParagraphStyle(
        'DocBodyBold',
        fontName='Helvetica-Bold',
        fontSize=7.8,
        leading=11.2,
        textColor=PRIMARY,
        spaceAfter=3.5,
        alignment=TA_LEFT
    )

    style_bullet = ParagraphStyle(
        'DocBullet',
        fontName='Helvetica',
        fontSize=7.8,
        leading=11.2,
        textColor=TEXT_BODY,
        leftIndent=10,
        firstLineIndent=-6,
        spaceAfter=2.5
    )

    style_table_header = ParagraphStyle(
        'DocTableHeader',
        fontName='Helvetica-Bold',
        fontSize=7.6,
        leading=9.8,
        textColor=colors.white,
        alignment=TA_LEFT
    )

    style_table_cell = ParagraphStyle(
        'DocTableCell',
        fontName='Helvetica',
        fontSize=7.3,
        leading=9.8,
        textColor=TEXT_BODY,
        alignment=TA_LEFT
    )

    style_table_cell_bold = ParagraphStyle(
        'DocTableCellBold',
        fontName='Helvetica-Bold',
        fontSize=7.3,
        leading=9.8,
        textColor=PRIMARY,
        alignment=TA_LEFT
    )

    style_table_cell_success = ParagraphStyle(
        'DocTableCellSuccess',
        fontName='Helvetica-Bold',
        fontSize=7.3,
        leading=9.8,
        textColor=EMERALD,
        alignment=TA_LEFT
    )

    style_card_title = ParagraphStyle(
        'DocCardTitle',
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=PRIMARY,
        alignment=TA_LEFT,
        spaceAfter=2
    )

    style_card_stat = ParagraphStyle(
        'DocCardStat',
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=15,
        textColor=ACCENT_GOLD,
        alignment=TA_LEFT,
        spaceAfter=2
    )

    style_card_sub = ParagraphStyle(
        'DocCardSub',
        fontName='Helvetica',
        fontSize=7.2,
        leading=9.5,
        textColor=TEXT_MUTED,
        alignment=TA_LEFT
    )

    story = []

    # =========================================================================
    # PAGE 1: EXECUTIVE OVERVIEW & DYNAMIC CAP TABLE ARCHITECTURE
    # =========================================================================
    story.append(Paragraph("CRUCIBLE TECHNOLOGIES PRIVATE LIMITED | CORPORATE DIRECTIVE", style_super))
    story.append(Paragraph("Dynamic Partnership & Milestone Cap Table Framework", style_title))
    story.append(Paragraph(
        "Factual Analysis, Single-CIN Operating Structure, and The 3-Phase Value-Addition Earn-Out Engine",
        style_sub
    ))

    # Top KPI Cards Box (3-Column Visual Layout)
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
    story.append(Spacer(1, 7))

    # Corporate Context Box
    meta_data = [
        [
            Paragraph("<b>Corporate Entity:</b> Crucible Technologies Private Limited", style_table_cell),
            Paragraph("<b>CIN & Status:</b> U62011MH2026PTC475798 (Active & Incorporated)", style_table_cell)
        ],
        [
            Paragraph("<b>Single-CIN Overhead:</b> <b>Rs. 0.00</b> (Zero extra MCA/ROC cost)", style_table_cell_success),
            Paragraph("<b>Governance Model:</b> Value-Addition Scoring Across 3 Tranches", style_table_cell)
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
    story.append(Spacer(1, 7))

    story.append(Paragraph("1. Executive Philosophy: The Dynamic Value-Addition Engine", style_h1))
    story.append(Paragraph(
        "Crucible Technologies Private Limited operates as an integrated quantitative wealth-technology enterprise under one single "
        "incorporated corporate roof (CIN: U62011MH2026PTC475798). Both <b>Engine A (Crucible Algo — Proprietary Quantitative Tech)</b> "
        "and <b>Engine B (Sapt Alpha — Wealth Advisory & Distribution)</b> function within this entity at <b>Rs. 0.00 extra corporate overhead</b>, "
        "saving tens of thousands in dual audit fees and ensuring every rupee powers commercial execution.",
        style_body
    ))
    story.append(Paragraph(
        "<b>The Fundamental Shift: Zero Pre-Committed Fixed Numbers, 100% Dynamic Pool:</b> "
        "No individual percentage numbers are fixed or promised upfront. Crucible will not lock in "
        "speculative equity percentages based on verbal projections or past CVs. Conversely, holding equity in a company that does not commercialize creates zero enterprise value. "
        "Therefore, the promoter retains statutory Ordinary Majority, and <b>all remaining equity is held in an unallocated, 100% Dynamic Contributor Performance Pool</b>.",
        style_body
    ))
    story.append(Paragraph(
        "<b>Core Architectural Rules:</b><br/>"
        "1. <b>Promoter Ordinary Majority:</b> Priyankit Raj retains statutory Ordinary Majority and sole Managing Director authority "
        "necessary to assume personal fiduciary liability before SEBI and maintain institutional governance.<br/>"
        "2. <b>Dynamic Contributor Pool (The Rest):</b> The entirety of the remaining equity resides in the Contributor Pool. Zero individual numbers are fixed upfront. All allocations are calculated dynamically based strictly on verified <b>Value Addition and Delivered Work</b>.<br/>"
        "3. <b>3 Independent 33.33% Tranches:</b> The pool is structured into three equal, independent tranches of 33.33% each. "
        "Under the Independent Phase Doctrine, performance in Phase 1 is never an artificial benchmark or barrier for Phase 2 or Phase 3. Each phase is judged fresh on work delivered.",
        style_body
    ))
    story.append(Spacer(1, 4))

    # Dynamic Cap Table Architecture Table
    story.append(Paragraph("<b>Table 1.1: Dynamic Master Cap Table Architecture</b>", style_h2))
    cap_headers = [
        Paragraph("Stakeholder / Category", style_table_header),
        Paragraph("Equity Structure", style_table_header),
        Paragraph("Allocation Mechanism", style_table_header),
        Paragraph("Governance & Rights", style_table_header),
    ]
    cap_rows = [
        cap_headers,
        [
            Paragraph("<b>Priyankit Raj</b><br/>Promoter, MD & Statutory PO", style_table_cell_bold),
            Paragraph("<b>Ordinary Majority</b>", style_table_cell_bold),
            Paragraph("Permanent Promoter Holding", style_table_cell),
            Paragraph("Sole Managing Director, Chairman Casting Vote, statutory applicant before SEBI. Holds operational and board control.", style_table_cell),
        ],
        [
            Paragraph("<b>Dynamic Contributor Pool</b><br/>Operating Co-Founders & Key Leads", style_table_cell),
            Paragraph("<b>Dynamic Pool (The Rest)</b>", style_table_cell_bold),
            Paragraph("Earned across 3 Independent 33.33% Value-Add Tranches", style_table_cell_success),
            Paragraph("Calculated strictly on documented value addition and work delivered. Zero upfront fixed numbers.", style_table_cell),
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
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t_cap)

    # =========================================================================
    # PAGE 2: THE 3 INDEPENDENT 33.33% TRANCHES & NON-CUMULATIVE DOCTRINE
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("2. The 3 Independent 33.33% Tranches & Scoring Doctrine", style_h1))
    story.append(Paragraph(
        "Crucible structures the entire Contributor Performance Pool into three equal, independent tranches of 33.33% each. "
        "All calculations and allocations are conducted dynamically based on actual value addition and deliverables achieved in each respective phase:",
        style_body
    ))
    story.append(Spacer(1, 4))

    # Independent Phase Callout Box
    phase_box_1 = [
        Paragraph("TRANCHE 1 (33.33% OF POOL)", style_card_sub),
        Paragraph("Commercial Launch", style_card_title),
        Paragraph("<b>Launch & Pilot Pipeline Gate:</b> Evaluates verified CA network MOUs, pilot CKYC pipelines, reconciler integration, and launch execution.", style_card_sub)
    ]
    phase_box_2 = [
        Paragraph("TRANCHE 2 (33.33% OF POOL)", style_card_sub),
        Paragraph("Full-Time Onboarding", style_card_title),
        Paragraph("<b>Commitment & Ground Execution Gate:</b> Evaluates formal corporate resignation, 40+ hrs/wk active ground commitment, and full-time delivery.", style_card_sub)
    ]
    phase_box_3 = [
        Paragraph("TRANCHE 3 (33.33% OF POOL)", style_card_sub),
        Paragraph("Revenue Positive Scale", style_card_title),
        Paragraph("<b>Financial Scale Gate:</b> Evaluates operational profitability, achieving consistent MRR > Rs. 5L/month, or crossing Rs. 50 Cr verified AUM.", style_card_sub)
    ]
    t_phases = Table([[phase_box_1, phase_box_2, phase_box_3]], colWidths=[CONTENT_WIDTH * 0.33, CONTENT_WIDTH * 0.34, CONTENT_WIDTH * 0.33])
    t_phases.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), BLUE_BG),
        ('BOX', (0, 0), (-1, -1), 0.8, colors.HexColor("#bfdbfe")),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#bfdbfe")),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(t_phases)
    story.append(Spacer(1, 7))

    story.append(Paragraph("2.1 The Independent Phase Scoring Doctrine", style_h2))
    story.append(Paragraph(
        "<b>Zero Benchmark Carryover (Clean-Slate Phase Opportunity):</b> "
        "A foundational tenet of this dynamic architecture is that <b>deliverables in Phase 1 are NEVER used as an artificial benchmark or barrier for Phase 2 or Phase 3</b>:<br/>"
        "• <b>Independent Phase Evaluation:</b> If a contributor has not done anything significant in the first phase (e.g., because they were occupied in their day job), they are <i>not</i> disqualified or penalized in later phases.<br/>"
        "• <b>Full Independent Upside in Phase 2:</b> If that contributor does a really great job on value addition in Phase 2 (resigns full-time and executes on ground), <b>that work is considered purely on its own merits in points, and they get allocated their full proportionate share of that 33.33% tranche</b>.<br/>"
        "• <b>Independent Financial Gate in Phase 3:</b> Likewise, Phase 3 is judged strictly on driving financial scale, cash-flow positive operations, and institutional growth.<br/>"
        "• <i>Every phase is an independent 33.33% value-addition gate. No prior phase limits or benchmarks a contributor's upside.</i>",
        style_body
    ))
    story.append(Spacer(1, 4))

    # Detailed Tranche Breakdown Table
    tr_headers = [
        Paragraph("Tranche Allocation", style_table_header),
        Paragraph("Operational Trigger & Gating Hurdle", style_table_header),
        Paragraph("Evaluation Metric & Value Addition", style_table_header),
        Paragraph("Vesting & Governance Terms", style_table_header),
    ]
    tr_rows = [
        tr_headers,
        [
            Paragraph("<b>Tranche 1:<br/>Launch Gate</b><br/>(33.33% of Pool)", style_table_cell_bold),
            Paragraph("Commercial Launch of Sapt Alpha platform post-NISM Principal Officer certification.", style_table_cell),
            Paragraph("• Distribution: Signed bilateral CA network MOUs + verified CKYC-ready client pipeline.<br/>• Quant/Tech: Deployed historical NAV reconciler + strategy dossiers.", style_table_cell),
            Paragraph("Can be achieved while part-time pre-launch. Vests upon verified delivery at Commercial Launch.", style_table_cell),
        ],
        [
            Paragraph("<b>Tranche 2:<br/>Full-Time Gate</b><br/>(33.33% of Pool)", style_table_cell_bold),
            Paragraph("Formal submission of corporate resignation & execution of Full-Time Employment Agreement.", style_table_cell),
            Paragraph("• Dedication of 40+ hours/week on ground.<br/>• Driving live client onboarding, broker executions, and operational portfolio rebalancing.", style_table_cell),
            Paragraph("Standard 4-year reverse vesting with 1-year cliff starting from full-time onboarding date.", style_table_cell_success),
        ],
        [
            Paragraph("<b>Tranche 3:<br/>Scale Gate</b><br/>(33.33% of Pool)", style_table_cell_bold),
            Paragraph("Firm achieving Revenue Positive operational profitability or enterprise scale.", style_table_cell),
            Paragraph("• Consistent firm MRR exceeding Rs. 5,00,000/month, OR<br/>• Verified client AUM exceeding Rs. 50 Crores, OR<br/>• Closing institutional Seed round > Rs. 50 Lakhs.", style_table_cell),
            Paragraph("Vests immediately upon bank credit reconciliation or closing of institutional round.", style_table_cell_success),
        ],
    ]
    t_tr = Table(tr_rows, colWidths=[CONTENT_WIDTH * 0.20, CONTENT_WIDTH * 0.26, CONTENT_WIDTH * 0.32, CONTENT_WIDTH * 0.22])
    t_tr.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 3.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_tr)

    # =========================================================================
    # PAGE 3: THE VALUE-ADDITION & POINTS SCORING RUBRIC
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("3. The Value-Addition & Points Scoring Rubric", style_h1))
    story.append(Paragraph(
        "To make dynamic allocation mathematically objective and free of subjective bias, each tranche's 33.33% allocation "
        "is distributed based on verified <b>Value-Addition Points (VAP)</b> earned during that phase:",
        style_body
    ))
    story.append(Spacer(1, 4))

    # Scoring Rubric Table
    score_headers = [
        Paragraph("Contribution Pillar", style_table_header),
        Paragraph("Measurable Deliverable / Value Addition", style_table_header),
        Paragraph("Point Valuation Weight", style_table_header),
        Paragraph("Verification Evidence Required", style_table_header),
    ]
    score_rows = [
        score_headers,
        [
            Paragraph("<b>Distribution & AUM</b><br/>(Client Acquisition)", style_table_cell_bold),
            Paragraph("• Verified CKYC client onboarding & depository sync.<br/>• Executing institutional CA bilateral MOUs on 70:30 model.", style_table_cell),
            Paragraph("<b>40 Points</b><br/>(Scales with verified AUM volume)", style_table_cell),
            Paragraph("Depository sync confirmation, signed client mandate, realized advisory fee credit.", style_table_cell),
        ],
        [
            Paragraph("<b>Full-Time Risk & Presence</b><br/>(Founder Commitment)", style_table_cell_bold),
            Paragraph("• Resigning from corporate employment.<br/>• Full-time on ground active execution (40+ hrs/wk).", style_table_cell),
            Paragraph("<b>30 Points</b><br/>(Exclusive dedication score)", style_table_cell),
            Paragraph("Resignation acceptance letter, signed full-time bilateral agreement, physical/operational presence.", style_table_cell),
        ],
        [
            Paragraph("<b>Quantitative & Tech</b><br/>(Software & Research)", style_table_cell_bold),
            Paragraph("• Reconciler integration & zero-drift rebalance engine.<br/>• Written mathematical research dossiers & strategy audits.<br/>• Production broker OMS/RMS gateway deployment.", style_table_cell),
            Paragraph("<b>20 Points</b><br/>(Technical milestone score)", style_table_cell),
            Paragraph("Tested code merged to repository, verified backtest logs, published investment committee dossiers.", style_table_cell),
        ],
        [
            Paragraph("<b>Financial & Scale Impact</b><br/>(Enterprise Growth)", style_table_cell_bold),
            Paragraph("• Driving firm to cash-flow positive MRR (>Rs. 5L/mo).<br/>• Facilitating external institutional seed funding checks.", style_table_cell),
            Paragraph("<b>10 Points</b><br/>(Scale acceleration score)", style_table_cell),
            Paragraph("Audited bank statements, CA certificate of revenue, definitive investment agreements.", style_table_cell),
        ],
        [
            Paragraph("<b>TOTAL SCORING BASE</b>", style_table_cell_bold),
            Paragraph("Comprehensive enterprise value-addition matrix.", style_table_cell_bold),
            Paragraph("<b>100 Points</b>", style_table_cell_bold),
            Paragraph("Points convert directly to proportionate share of each 33.33% tranche.", style_table_cell_bold),
        ],
    ]
    t_score = Table(score_rows, colWidths=[CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.32, CONTENT_WIDTH * 0.20, CONTENT_WIDTH * 0.26])
    t_score.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 3.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_score)
    story.append(Spacer(1, 6))

    story.append(Paragraph("3.1 Dynamic Allocation Formula", style_h2))
    story.append(Paragraph(
        "For each independent tranche, an individual contributor's allocation out of that 33.33% tranche is calculated purely as:<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;<b>Contributor Allocation = (Contributor Value-Add Points in Phase / Total Phase Points Earned) &times; 33.33% of Pool</b><br/>"
        "Unearned equity in any phase remains permanently in the Corporate Treasury / ESOP Reserve under Board control. "
        "This completely eliminates arguments over fixed claims or speculative entitlements: <i>there are no direct individual numbers upfront—what you actually achieve is what you earn.</i>",
        style_body
    ))

    # =========================================================================
    # PAGE 4: CASH CONVERSION INCENTIVES & EXECUTIVE DRAWING RIGHTS
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("4. Cash Conversion Incentives & Executive Drawing Rights", style_h1))
    story.append(Paragraph(
        "To provide immediate cash compensation and reward active business development (entirely separate from long-term dynamic equity), "
        "Crucible establishes a tiered client revenue commission model. Full-time contributors receive double the conversion commission rate to reflect their dedicated focus:",
        style_body
    ))
    story.append(Spacer(1, 4))

    # Pathway Comparison Cards (2-Column Table)
    track_pt = [
        Paragraph("<b>PATHWAY A: PART-TIME ADVISORY TRACK</b>", style_card_title),
        Paragraph("<i>For contributors retaining salaried corporate jobs (30–60 mins/day)</i>", style_card_sub),
        Spacer(1, 4),
        Paragraph("• <b>Dynamic Equity:</b> Earns proportionate points in Tranche 1 based on verified launch deliverables. Tranche 2 & 3 points activate upon going full-time.", style_bullet),
        Paragraph("• <b>Immediate Cash BD Incentive:</b> 15% conversion commission on first-year client advisory fees collected.", style_bullet),
        Paragraph("• <b>CA Network Override:</b> 10% net override on firm's share of CA revenues.", style_bullet),
        Paragraph("• <b>Executive Draw:</b> Rs. 0.00 (retains corporate salary).", style_bullet),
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

    story.append(Paragraph("4.1 Revenue Incentive Schedule", style_h2))
    story.append(Paragraph(
        "All cash incentives are calculated from net advisory fees received by Crucible Technologies Private Limited and paid following monthly reconciliation:",
        style_body
    ))

    # Incentive Matrix Table
    inc_headers = [
        Paragraph("Revenue Activity / Milestone", style_table_header),
        Paragraph("Part-Time Advisory Rate", style_table_header),
        Paragraph("Full-Time Co-Founder Rate", style_table_header),
        Paragraph("Settlement & Disbursement Terms", style_table_header),
    ]
    inc_rows = [
        inc_headers,
        [
            Paragraph("<b>Direct Client CKYC Closure</b><br/>Direct client onboarding & advisory sign-up", style_table_cell),
            Paragraph("<b>15%</b> of first-year advisory fee", style_table_cell),
            Paragraph("<b>30%</b> of first-year advisory fee", style_table_cell_success),
            Paragraph("Disbursed quarterly upon realized fee collection.", style_table_cell),
        ],
        [
            Paragraph("<b>Chartered Accountant Network (70:30)</b><br/>Closing an institutional CA bilateral agreement", style_table_cell),
            Paragraph("<b>10%</b> net override on firm's share", style_table_cell),
            Paragraph("<b>20%</b> net override on firm's share", style_table_cell_success),
            Paragraph("Disbursed monthly following depository fee sync.", style_table_cell),
        ],
        [
            Paragraph("<b>Recurring Advisory Renewal (Year 2+)</b><br/>Client retention and rebalancing advisory fee", style_table_cell),
            Paragraph("<b>5%</b> of ongoing renewal fee", style_table_cell),
            Paragraph("<b>10%</b> of ongoing renewal fee", style_table_cell_success),
            Paragraph("Ongoing recurring trail while actively associated.", style_table_cell),
        ],
        [
            Paragraph("<b>Monthly Executive Draw / Stipend</b><br/>Operational living stipend", style_table_cell),
            Paragraph("<b>Rs. 0.00</b> (retains corporate salary)", style_table_cell),
            Paragraph("<b>Market Stipend</b> as firm MRR crosses Rs. 3L/month", style_table_cell_bold),
            Paragraph("Monthly executive payroll draw.", style_table_cell),
        ],
    ]
    t_inc = Table(inc_rows, colWidths=[CONTENT_WIDTH * 0.32, CONTENT_WIDTH * 0.22, CONTENT_WIDTH * 0.24, CONTENT_WIDTH * 0.22])
    t_inc.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY_MID),
        ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 3.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_inc)

    # =========================================================================
    # PAGE 5: TECHNICAL & REGULATORY DIVISION REALITIES (OBJECTIVE FACTS)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("5. Technical & Regulatory Division Realities", style_h1))
    story.append(Paragraph(
        "To build an institutional wealth-tech firm, corporate reality and regulatory compliance must be aligned. "
        "Below are the verified facts regarding the firm's architecture, regulatory liability, and engineering requirements:",
        style_body
    ))
    story.append(Spacer(1, 4))

    # Engineering & Regulatory Comparison Table
    tech_headers = [
        Paragraph("Dimension", style_table_header),
        Paragraph("Institutional Fact & Architecture", style_table_header),
        Paragraph("Strategic Implication for the Firm", style_table_header),
    ]
    tech_rows = [
        tech_headers,
        [
            Paragraph("<b>SEBI Corporate RIA Compliance</b>", style_table_cell_bold),
            Paragraph("Priyankit Raj qualifies as the sole statutory Principal Officer under NISM X-A and X-B regulations. Personal fiduciary and regulatory liability rests entirely on Priyankit.", style_table_cell),
            Paragraph("Corporate governance must reflect sole Managing Director control to satisfy SEBI compliance audits and net worth obligations.", style_table_cell),
        ],
        [
            Paragraph("<b>BSE IAASB Capital Requirements</b>", style_table_cell_bold),
            Paragraph("Total initial regulatory outlay: Rs. 4,25,000 (Rs. 3.0L BSE membership + GST, Rs. 1.0L statutory FD deposit, Rs. 25k SEBI application). Net worth requirement: Rs. 50 Lakhs.", style_table_cell),
            Paragraph("Operating under a single CIN preserves corporate capital; incorporating unnecessary subsidiaries burns capital without regulatory benefit.", style_table_cell),
        ],
        [
            Paragraph("<b>Quantitative Infrastructure (Crucible Algo)</b>", style_table_cell_bold),
            Paragraph("10,000+ lines of production code: rolling covariance risk engines, Aladdin crisis stress testing, discrete knapsack integer optimizers, and automated broker order pipelines.", style_table_cell),
            Paragraph("Enterprise-grade quantitative software authored 100% by Priyankit; represents core enterprise valuation asset.", style_table_cell),
        ],
        [
            Paragraph("<b>Wealth Management Platform (Sapt Alpha)</b>", style_table_cell_bold),
            Paragraph("Client-facing advisory brand: risk suitability profiling, RBI Account Aggregator depository sync, discrete integer portfolio baskets, and tax-loss harvesting.", style_table_cell),
            Paragraph("Distribution and advisory vehicle powered by Crucible Algo; prime monetization and client acquisition channel.", style_table_cell),
        ],
        [
            Paragraph("<b>Distribution Baseline Reality</b>", style_table_cell_bold),
            Paragraph("Current verified CKYC advisory AUM: <b>Rs. 0.00</b>. Current signed CA bilateral MOUs: <b>0</b>. Contributors operate under corporate employment contracts with non-compete clauses.", style_table_cell),
            Paragraph("Equity must be earned through real client execution and signed agreements, rather than past corporate employment prestige.", style_table_cell),
        ],
    ]
    t_tech = Table(tech_rows, colWidths=[CONTENT_WIDTH * 0.25, CONTENT_WIDTH * 0.40, CONTENT_WIDTH * 0.35])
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
    story.append(Spacer(1, 8))

    story.append(Paragraph("5.1 Factual Note on Institutional Systems vs. Consumer Scraping", style_h2))
    story.append(Paragraph(
        "Modern institutional wealth management platforms require microsecond-latency APIs, direct broker OMS/RMS integration (Zerodha Kite, "
        "Dhan, Angel One), and mathematically verified risk models. Consumer-grade solutions such as scraping delayed data from public websites "
        "(NSE/Tijori) or generic retail mutual fund distributors cannot support fiduciary wealth advisory. "
        "Crucible's proprietary technology is built to institutional standards, ensuring full compliance with SEBI's strict audit trails and risk mandates.",
        style_body
    ))

    # =========================================================================
    # PAGE 6: CORPORATE GOVERNANCE, LEGAL HYGIENE & NEXT STEPS
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("6. Corporate Governance, Legal Hygiene & Next Steps", style_h1))
    story.append(Paragraph(
        "Under the Indian Companies Act, 2013 and SEBI regulations, the following governance standards are established "
        "to ensure absolute institutional hygiene and protect all shareholders:",
        style_body
    ))

    story.append(Paragraph("6.1 Board of Directors Structure & Voting Control", style_h2))
    story.append(Paragraph(
        "Crucible Technologies Private Limited operates with <b>Priyankit Raj as sole Managing Director</b>, with statutory Chairman "
        "Casting Vote and sole affirmative consent on Reserved Matters (including SEBI licensing filings, share issuances, director appointments, "
        "IP assignments, and corporate banking authority). Full-time co-founders hold executive leadership titles and participate in operational "
        "governance committees, with clear paths to formal Board directorships upon achieving Series A institutional financing.",
        style_body
    ))

    story.append(Paragraph("6.2 Mandatory 100% IP Assignment Deed", style_h2))
    story.append(Paragraph(
        "All past, present, and future intellectual property, algorithms, models, formulas, and documentation developed in connection with "
        "Crucible or Sapt Alpha are 100% unconditionally assigned to Crucible Technologies Private Limited upon execution of the Founders' Agreement.",
        style_body
    ))

    story.append(Paragraph("6.3 Good Leaver / Bad Leaver Provisions", style_h2))
    story.append(Paragraph(
        "Standard institutional venture provisions apply to all equity holders:<br/>"
        "• <b>Good Leaver (Health / Mutual Agreement):</b> Retains all vested equity; unvested equity is canceled and returns to company pool.<br/>"
        "• <b>Bad Leaver (Breach of IP / Non-Compete / Fraud):</b> Company retains right to repurchase all vested and unvested shares at nominal face value (Rs. 10/share).",
        style_body
    ))

    story.append(Paragraph("6.4 The Mutual Path Forward", style_h2))
    story.append(Paragraph(
        "This dynamic framework establishes a meritocratic, transparent, and high-upside partnership: Priyankit Raj retains statutory "
        "Ordinary Majority necessary to assume personal regulatory liability before SEBI, while all remaining equity forms an unallocated, "
        "100% Dynamic Contributor Performance Pool across three independent 33.33% delivery tranches. "
        "No direct or fixed numbers are promised upfront to anyone. Every contributor is rewarded strictly and dynamically for the tangible value and work they deliver.",
        style_body
    ))
    story.append(Paragraph(
        "If this framework aligns with your shared vision, let us execute the formal Founders' Agreement and begin building.",
        style_body
    ))
    story.append(Spacer(1, 10))

    # Signature Block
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
    print(f"Successfully generated Master Dynamic Partnership Term Sheet at: {output_paths[0]}")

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
    build_dynamic_partnership_pdf(output_files)
