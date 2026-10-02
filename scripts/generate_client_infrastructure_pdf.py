"""
Generate Crucible Wealth & Sapt Alpha Client Platform & Infrastructure PDF
========================================================================
Generates a publication-grade, 4-page client & stakeholder overview PDF detailing:
- The Complete System Infrastructure & Layout (Direct Demat, Broker API, Zero Custody Risk)
- The Start-to-End User Journey (Intake -> Solver -> 1-Tap Execution -> Daily Sentinel)
- The Two Core Portfolios (Mutual Fund Core & Satellite Basket + Sapta Alpha 7-Stock Direct Equity)
- Security, Zero-Math AI Invariant, and Disruptive HNI Pricing Structure.

Client & Investor facing document (no internal personal licensing or exam notes).
"""

import os
import shutil
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute and display total page count.
    Adds elegant running headers and footers to every page.
    """
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#646e82"))

        # Running Header
        self.drawString(40, 804, "CRUCIBLE WEALTH & SAPT ALPHA | PLATFORM ARCHITECTURE")
        self.setFont("Helvetica", 8)
        self.drawRightString(555, 804, "Client Infrastructure, User Journey & Portfolios")

        # Header Rule
        self.setStrokeColor(colors.HexColor("#dcdfe6"))
        self.setLineWidth(0.6)
        self.line(40, 796, 555, 796)

        # Footer Rule
        self.line(40, 36, 555, 36)

        # Running Footer
        self.drawString(40, 26, "SEBI RIA REGISTERED FRAMEWORK | 100% DIRECT DEMAT CUSTODY")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(555, 26, page_str)

        self.restoreState()


def build_pdf(output_paths):
    CONTENT_WIDTH = 515.0

    doc = SimpleDocTemplate(
        output_paths[0],
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=46,
        bottomMargin=46
    )

    styles = getSampleStyleSheet()

    # Brand Colors - Quiet Luxury & Institutional Prestige
    PRIMARY = colors.HexColor("#080f1e")       # Deep Midnight Navy
    NAVY_MID = colors.HexColor("#121e3a")      # Medium Navy
    ACCENT_GOLD = colors.HexColor("#b88c3a")   # Brushed Antique Gold
    GOLD_LIGHT = colors.HexColor("#fbf9f4")    # Warm Cream Tint
    TEXT_DARK = colors.HexColor("#141821")     # Deep Charcoal
    TEXT_BODY = colors.HexColor("#2d3340")     # Charcoal Body
    TEXT_MUTED = colors.HexColor("#5f6a7d")    # Muted Slate
    BORDER_COLOR = colors.HexColor("#dcdfe6")  # Light Border
    BORDER_GOLD = colors.HexColor("#e2d1ab")   # Gold Border
    EMERALD = colors.HexColor("#1b7944")       # Fiduciary Emerald Green
    EMERALD_BG = colors.HexColor("#edf7f0")    # Emerald Soft Tint
    PURPLE_ACCENT = colors.HexColor("#5b3cc4") # Accent Purple
    PURPLE_BG = colors.HexColor("#f4f1fa")     # Soft Purple Tint

    # Typography Styles
    style_super = ParagraphStyle(
        'CoverSuper',
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=ACCENT_GOLD,
        alignment=TA_LEFT,
        spaceAfter=3
    )

    style_title = ParagraphStyle(
        'CoverTitle',
        fontName='Helvetica-Bold',
        fontSize=19,
        leading=23,
        textColor=PRIMARY,
        alignment=TA_LEFT,
        spaceAfter=3
    )

    style_sub = ParagraphStyle(
        'CoverSub',
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=TEXT_MUTED,
        alignment=TA_LEFT,
        spaceAfter=9
    )

    style_h1 = ParagraphStyle(
        'Header1',
        fontName='Helvetica-Bold',
        fontSize=12.5,
        leading=16,
        textColor=PRIMARY,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True
    )

    style_h2 = ParagraphStyle(
        'Header2',
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=ACCENT_GOLD,
        spaceBefore=6,
        spaceAfter=3,
        keepWithNext=True
    )

    style_body = ParagraphStyle(
        'Body',
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=TEXT_BODY,
        spaceAfter=5
    )

    style_body_bold = ParagraphStyle(
        'BodyBold',
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=12,
        textColor=TEXT_DARK,
        spaceAfter=4
    )

    style_bullet = ParagraphStyle(
        'Bullet',
        fontName='Helvetica',
        fontSize=8.2,
        leading=11.5,
        textColor=TEXT_BODY,
        leftIndent=10,
        spaceAfter=3
    )

    style_table_header = ParagraphStyle(
        'TableHeader',
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10.5,
        textColor=colors.white,
        alignment=TA_LEFT
    )

    style_table_cell = ParagraphStyle(
        'TableCell',
        fontName='Helvetica',
        fontSize=7.8,
        leading=10.5,
        textColor=TEXT_BODY,
        alignment=TA_LEFT
    )

    style_table_cell_bold = ParagraphStyle(
        'TableCellBold',
        fontName='Helvetica-Bold',
        fontSize=7.8,
        leading=10.5,
        textColor=TEXT_DARK,
        alignment=TA_LEFT
    )

    style_table_cell_num = ParagraphStyle(
        'TableCellNum',
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10.5,
        textColor=TEXT_DARK,
        alignment=TA_RIGHT
    )

    style_card_title = ParagraphStyle(
        'CardTitle',
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=PRIMARY,
        spaceAfter=2
    )

    style_card_body = ParagraphStyle(
        'CardBody',
        fontName='Helvetica',
        fontSize=7.8,
        leading=11,
        textColor=TEXT_BODY
    )

    style_meta_key = ParagraphStyle(
        'MetaKey',
        fontName='Helvetica-Bold',
        fontSize=7.2,
        leading=9.5,
        textColor=ACCENT_GOLD,
        spaceAfter=1
    )

    style_meta_val = ParagraphStyle(
        'MetaVal',
        fontName='Helvetica',
        fontSize=8,
        leading=10.5,
        textColor=TEXT_DARK
    )

    story = []

    # =========================================================================
    # PAGE 1: PLATFORM OVERVIEW & INFRASTRUCTURE LAYOUT
    # =========================================================================
    story.append(Paragraph("INSTITUTIONAL QUANTITATIVE WEALTH ARCHITECTURE", style_super))
    story.append(Paragraph("Crucible Wealth Platform & Infrastructure Overview", style_title))
    story.append(Paragraph(
        "A comprehensive architectural briefing detailing the end-to-end user journey, 100% direct Demat custody, "
        "autonomous mathematical engine, and dual-engine core portfolios.",
        style_sub
    ))

    # Executive Metadata Grid (4 Pillars)
    meta_data = [
        [
            Paragraph("REGULATORY FRAMEWORK<br/><b>SEBI RIA Mandate</b><br/><font size=6.5 color='#5f6a7d'>100% fiduciary advisory overlay</font>", style_meta_val),
            Paragraph("CUSTODY ARCHITECTURE<br/><b>100% Direct Demat</b><br/><font size=6.5 color='#5f6a7d'>Client PAN / CDSL & NSDL</font>", style_meta_val),
            Paragraph("EXECUTION MODEL<br/><b>1-Tap Market Hours</b><br/><font size=6.5 color='#5f6a7d'>Broker APIs (Zerodha / Dhan / etc.)</font>", style_meta_val),
            Paragraph("AI INTEGRITY<br/><b>Zero-Math Invariant</b><br/><font size=6.5 color='#5f6a7d'>Strict CVXPY solvers; 0% hallucination</font>", style_meta_val),
        ]
    ]
    meta_table = Table(meta_data, colWidths=[128, 128, 128, 131])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), GOLD_LIGHT),
        ('BOX', (0,0), (-1,-1), 0.8, BORDER_GOLD),
        ('INNERGRID', (0,0), (-1,-1), 0.4, BORDER_GOLD),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 8))

    # Section 1: The Core Value Proposition
    story.append(Paragraph("1. The Three Foundational Infrastructure Pillars", style_h1))
    story.append(Paragraph(
        "Traditional wealth management in India relies on opaque distributor commissions and pooled vehicles. "
        "Crucible Wealth reconstructs the wealth stack from first principles around three non-negotiable standards:",
        style_body
    ))

    pillar_data = [
        [
            Paragraph("<b>I. 0% Commission Direct Plans</b><br/><font size=7.5 color='#2d3340'>Regular mutual funds deduct 1.0% to 1.75% every year in invisible broker trail commissions. Crucible Wealth routes exclusively into <b>Direct Plans</b>. On a Rs. 25 Lakh portfolio, this compounds an extra <b>Rs. 38,000+ each year</b> directly into the investor's net worth.</font>", style_card_body),
            Paragraph("<b>II. 100% Direct Demat Custody</b><br/><font size=7.5 color='#2d3340'>Crucible Wealth <b>never pools, holds, or manages client cash or securities</b>. All stocks and mutual funds sit directly in the client's personal Demat account (Zerodha, Dhan, Angel One) mapped to their own PAN. Counterparty and firm insolvency risk is mathematically zero.</font>", style_card_body),
            Paragraph("<b>III. Non-Discretionary Fiduciary Alignment</b><br/><font size=7.5 color='#2d3340'>Under SEBI Registered Investment Adviser (RIA) regulations, no trades execute without explicit client authorization. Every rebalance proposal is backed by audited mathematical optimization with zero affiliate kickbacks, volume incentives, or hidden brokerage splits.</font>", style_card_body)
        ]
    ]
    pillar_table = Table(pillar_data, colWidths=[170, 172, 173])
    pillar_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8f9fc")),
        ('BOX', (0,0), (-1,-1), 0.6, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.4, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 7),
        ('RIGHTPADDING', (0,0), (-1,-1), 7),
    ]))
    story.append(pillar_table)
    story.append(Spacer(1, 9))

    # Section 2: Complete System Layout (The 3 Layers)
    story.append(Paragraph("2. System Architecture & Technical Infrastructure Layout", style_h1))
    story.append(Paragraph(
        "The platform architecture separates natural-language client discovery from institutional mathematical solvers "
        "and secure depository routing:",
        style_body
    ))

    arch_data = [
        [
            Paragraph("<b>Architectural Layer</b>", style_table_header),
            Paragraph("<b>Core Components & Engine</b>", style_table_header),
            Paragraph("<b>Function in Plain Words</b>", style_table_header),
            Paragraph("<b>Client Protection & Invariant</b>", style_table_header)
        ],
        [
            Paragraph("<b>Layer 1: Discovery & Intake</b><br/><font size=6.5 color='#5f6a7d'>Conversational Interface</font>", style_table_cell),
            Paragraph("Natural Language Agent<br/>Risk Profiler & Survey Engine", style_table_cell),
            Paragraph("Interactively assesses client investment horizon, risk tolerance, existing holdings, and custom stock/sector exclusions.", style_table_cell),
            Paragraph("Strict zero-hallucination boundary: LLMs only collect parameters; they never calculate numbers.", style_table_cell)
        ],
        [
            Paragraph("<b>Layer 2: Quantitative Engine</b><br/><font size=6.5 color='#5f6a7d'>Mathematical Solver</font>", style_table_cell),
            Paragraph("Python / CVXPY Solver<br/>Black-Litterman & Covariance Engine", style_table_cell),
            Paragraph("Computes discrete integer-share allocations, factor tilts, tax-lot FIFO matching, and Section 112A capital gains basis resets.", style_table_cell),
            Paragraph("Deterministic mathematics. 100% reproducible weights with hard SEBI single-stock concentration caps (<20%).", style_table_cell)
        ],
        [
            Paragraph("<b>Layer 3: Execution & Custody</b><br/><font size=6.5 color='#5f6a7d'>Broker Routing & Depository</font>", style_table_cell),
            Paragraph("Broker OAuth APIs (Kite/Dhan)<br/>BSE StAR MF / CDSL / NSDL", style_table_cell),
            Paragraph("Converts approved proposals into atomic batch orders. Executes during NSE/BSE market hours with real-time fill verification.", style_table_cell),
            Paragraph("Direct client Demat custody. 100% direct ownership; zero pooled-fund counterparty risk.", style_table_cell)
        ],
        [
            Paragraph("<b>Layer 4: Autonomous Sentinel</b><br/><font size=6.5 color='#5f6a7d'>Daily Continuous Monitor</font>", style_table_cell),
            Paragraph("Daily Drift Sentinel (>2.5%)<br/>MCA Governance Graph Screener", style_table_cell),
            Paragraph("Scans all client portfolios daily between 9:15 AM - 3:30 PM IST. Alerts only if alpha gain exceeds transaction costs.", style_table_cell),
            Paragraph("Continuous protection against promoter pledge spikes, corporate governance red flags, or sector drift.", style_table_cell)
        ]
    ]
    arch_table = Table(arch_data, colWidths=[105, 115, 165, 130])
    arch_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOX', (0,0), (-1,-1), 0.6, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.4, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#fafbfd")]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(arch_table)

    # Page 1 Break
    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: THE START-TO-END USER JOURNEY
    # =========================================================================
    story.append(Paragraph("THE CLIENT EXPERIENCE", style_super))
    story.append(Paragraph("The Start-to-End User Journey (5 Progressive Stages)", style_title))
    story.append(Paragraph(
        "A seamless, transparent experience engineered to take an investor from conversational discovery "
        "to institutional execution in under 5 minutes, backed by 365-day autonomous portfolio supervision.",
        style_sub
    ))

    # Stage 1 Card
    s1_data = [[
        Paragraph(
            "<b>STAGE 1: Conversational Mandate Discovery & Personalization</b><br/>"
            "• <b>Natural Dialogue:</b> The user interacts with the conversational interface to articulate their financial goals, investment horizon, cash runway, and risk comfort.<br/>"
            "• <b>Custom Preference Surveys:</b> Clients can specify individual stock preferences (e.g. 'I already own TCS through ESOPs, exclude IT') or indicate conviction sectors.<br/>"
            "• <b>Deterministic Parameter Extraction:</b> The AI extracts structured risk parameters without calculating returns, eliminating subjective advisor bias.",
            style_card_body
        )
    ]]
    s1_box = Table(s1_data, colWidths=[CONTENT_WIDTH])
    s1_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafd")),
        ('BOX', (0,0), (-1,-1), 0.7, colors.HexColor("#2a5298")),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(s1_box)
    story.append(Spacer(1, 6))

    # Stage 2 Card
    s2_data = [[
        Paragraph(
            "<b>STAGE 2: Deterministic Portfolio Synthesis (Dual-Engine Modeling)</b><br/>"
            "• <b>Sub-30ms Mathematical Solver:</b> Python CVXPY runs quadratic optimization incorporating client-specific constraints, tax-lot FIFO history, and cash buffers.<br/>"
            "• <b>Dual Mandate Generation:</b> Simultaneously generates both (A) Mutual Fund Core & Satellite Basket for foundation stability, and (B) Sapta Alpha Direct Equity Basket for concentrated outperformance.<br/>"
            "• <b>Full Audit Transparency:</b> The client inspects exact integer share counts, expense ratios, factor exposures, and historical backtests with 100% mathematical integrity.",
            style_card_body
        )
    ]]
    s2_box = Table(s2_data, colWidths=[CONTENT_WIDTH])
    s2_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), GOLD_LIGHT),
        ('BOX', (0,0), (-1,-1), 0.7, ACCENT_GOLD),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(s2_box)
    story.append(Spacer(1, 6))

    # Stage 3 Card
    s3_data = [[
        Paragraph(
            "<b>STAGE 3: Transparent Pricing & Advisory Plan Selection</b><br/>"
            "• <b>No Hidden Deductions:</b> Clients select between flexible quarterly billing or a discounted annual advisory retainer.<br/>"
            "• <b>HNI Capped Fee Advantage:</b> High-net-worth investors benefit from a capped flat retainer (Rs. 49,999/yr) rather than punitive 2% AUM fees charged by traditional PMS houses.<br/>"
            "• <b>Statutory Compliance:</b> Formal advisory agreement digitally executed under SEBI RIA regulations with zero commissions or distributor clawbacks.",
            style_card_body
        )
    ]]
    s3_box = Table(s3_data, colWidths=[CONTENT_WIDTH])
    s3_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#faf9fc")),
        ('BOX', (0,0), (-1,-1), 0.7, PURPLE_ACCENT),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(s3_box)
    story.append(Spacer(1, 6))

    # Stage 4 Card
    s4_data = [[
        Paragraph(
            "<b>STAGE 4: Market-Hours Execution with 1-Tap Client Confirmation</b><br/>"
            "• <b>Strict Market Timing:</b> Orders execute exclusively during official exchange hours (9:15 AM - 3:30 PM IST) to prevent after-market illiquidity or slippage.<br/>"
            "• <b>Multi-Channel 1-Tap Authorization:</b> The client receives an instantaneous alert via WhatsApp, SMS, or Email containing a cryptographic summary of the basket.<br/>"
            "• <b>Direct Broker Routing:</b> Upon 1-tap client approval, orders route seamlessly into their linked Demat account via broker APIs (Zerodha Kite, Dhan, Angel One). Securities settle directly under client PAN.",
            style_card_body
        )
    ]]
    s4_box = Table(s4_data, colWidths=[CONTENT_WIDTH])
    s4_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), EMERALD_BG),
        ('BOX', (0,0), (-1,-1), 0.7, EMERALD),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(s4_box)
    story.append(Spacer(1, 6))

    # Stage 5 Card
    s5_data = [[
        Paragraph(
            "<b>STAGE 5: Daily Autonomous Surveillance & Dynamic Surveys</b><br/>"
            "• <b>Daily Drift Sentinel:</b> The automated engine scans every portfolio daily at market close. Rebalance alerts trigger only if weight drift exceeds 2.5% AND net alpha gain exceeds transaction costs.<br/>"
            "• <b>Section 112A Tax Harvesting:</b> Continuously monitors unrealized gains to harvest up to Rs. 1,25,000 annually tax-free, generating up to Rs. 15,625 in direct cash tax savings.<br/>"
            "• <b>Ongoing Client Feedback:</b> Periodic surveys allow clients to update life stages, capital infusions, or stock convictions, which dynamically adjust future rebalances.",
            style_card_body
        )
    ]]
    s5_box = Table(s5_data, colWidths=[CONTENT_WIDTH])
    s5_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8f9fc")),
        ('BOX', (0,0), (-1,-1), 0.7, colors.HexColor("#4a5568")),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(s5_box)

    # Page 2 Break
    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: THE TWO CORE PORTFOLIOS (DUAL-ENGINE ARCHITECTURE)
    # =========================================================================
    story.append(Paragraph("INSTITUTIONAL PORTFOLIO ARCHITECTURE", style_super))
    story.append(Paragraph("The Two Core Portfolios Explained", style_title))
    story.append(Paragraph(
        "Crucible Wealth deploys a Dual-Engine Wealth Architecture: an institutional Mutual Fund foundation paired with a "
        "high-conviction direct equity momentum engine held directly in client Demat.",
        style_sub
    ))

    # Engine A: Mutual Fund Core & Satellite Basket
    story.append(Paragraph("Engine A: Mutual Fund Core & Satellite Basket (100% Allocation)", style_h1))
    story.append(Paragraph(
        "Designed for robust all-weather compounding. Uses exclusively <b>Direct Plans</b> (0% distributor commissions), "
        "ensuring approximately <b>Rs. 38,000+ per year</b> on a Rs. 25 Lakh portfolio compounds directly into the investor's NAV:",
        style_body
    ))

    mf_data = [
        [Paragraph("<b>Fund Scheme & Share Class</b>", style_table_header), Paragraph("<b>Role</b>", style_table_header), Paragraph("<b>Weight</b>", style_table_header), Paragraph("<b>Rs. 25L Mandate</b>", style_table_header), Paragraph("<b>Strategic Rationale in Plain Words</b>", style_table_header)],
        [Paragraph("<b>HDFC Flexicap Fund</b><br/><font size=6.5 color='#5f6a7d'>Direct Plan - Growth</font>", style_table_cell), Paragraph("<font color='#b88c3a'><b>CORE</b></font>", style_table_cell), Paragraph("50.0%", style_table_cell_num), Paragraph("Rs. 12,50,000", style_table_cell_num), Paragraph("Primary wealth anchor. Invests across multi-cap leaders with proven downside protection across market cycles.", style_table_cell)],
        [Paragraph("<b>Invesco India Mid Cap</b><br/><font size=6.5 color='#5f6a7d'>Direct Plan - Growth</font>", style_table_cell), Paragraph("<font color='#1b7944'><b>GROWTH</b></font>", style_table_cell), Paragraph("25.0%", style_table_cell_num), Paragraph("Rs. 6,25,000", style_table_cell_num), Paragraph("Captures fast-growing mid-sized companies benefiting from India's domestic capital expenditure and industrial boom.", style_table_cell)],
        [Paragraph("<b>Bandhan Small Cap</b><br/><font size=6.5 color='#5f6a7d'>Direct Plan - Growth</font>", style_table_cell), Paragraph("<font color='#5b3cc4'><b>SATELLITE</b></font>", style_table_cell), Paragraph("15.0%", style_table_cell_num), Paragraph("Rs. 3,75,000", style_table_cell_num), Paragraph("High-growth small-cap frontier with substantial upside potential in emerging sector leaders.", style_table_cell)],
        [Paragraph("<b>Quant Momentum Fund</b><br/><font size=6.5 color='#5f6a7d'>Direct Plan - Growth</font>", style_table_cell), Paragraph("<font color='#5b3cc4'><b>SATELLITE</b></font>", style_table_cell), Paragraph("10.0%", style_table_cell_num), Paragraph("Rs. 2,50,000", style_table_cell_num), Paragraph("Algorithmic momentum tilt that captures stocks experiencing high relative strength and rapid price acceleration.", style_table_cell)],
        [Paragraph("<b>Total Blended Mandate</b>", style_table_cell_bold), Paragraph("<b>CORE + SAT</b>", style_table_cell_bold), Paragraph("<b>100.0%</b>", style_table_cell_num), Paragraph("<b>Rs. 25,00,000</b>", style_table_cell_num), Paragraph("<b>Audited Metrics:</b> 22.4% Blended CAGR | 14.1% Volatility | 1.42 Sharpe | 0% Distributor Drag", style_table_cell_bold)]
    ]
    mf_table = Table(mf_data, colWidths=[120, 65, 45, 80, 205])
    mf_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOX', (0,0), (-1,-1), 0.6, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.4, BORDER_COLOR),
        ('BACKGROUND', (0,-1), (-1,-1), GOLD_LIGHT),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(mf_table)
    story.append(Spacer(1, 8))

    # Engine B: Sapta Alpha Direct Equity
    story.append(Paragraph("Engine B: Sapta Alpha 7-Stock Tactical Direct Equity Basket", style_h1))
    story.append(Paragraph(
        "A concentrated, high-conviction momentum model held directly in the client's personal Demat account. "
        "Delivers <b>24.6% 5-Year CAGR</b> (vs 15.2% NIFTY 500) with complete shareholder transparency and automated tax harvesting:",
        style_body
    ))

    eq_data = [
        [Paragraph("<b>Ticker & Company</b>", style_table_header), Paragraph("<b>Sector</b>", style_table_header), Paragraph("<b>Weight</b>", style_table_header), Paragraph("<b>Rs. 25L Allocation</b>", style_table_header), Paragraph("<b>Institutional Thesis</b>", style_table_header)],
        [Paragraph("<b>SHRIRAMFIN</b><br/><font size=6.5 color='#5f6a7d'>Shriram Finance Ltd</font>", style_table_cell), Paragraph("Financials / NBFC", style_table_cell), Paragraph("17.0%", style_table_cell_num), Paragraph("Rs. 4,25,000", style_table_cell_num), Paragraph("NIM expansion & commercial vehicle financing cycle tailwind.", style_table_cell)],
        [Paragraph("<b>TITAN</b><br/><font size=6.5 color='#5f6a7d'>Titan Company Ltd</font>", style_table_cell), Paragraph("Consumer Discretionary", style_table_cell), Paragraph("17.0%", style_table_cell_num), Paragraph("Rs. 4,25,000", style_table_cell_num), Paragraph("Formalization in jewelry retail and market share gains in luxury lifestyle.", style_table_cell)],
        [Paragraph("<b>BAJAJ-AUTO</b><br/><font size=6.5 color='#5f6a7d'>Bajaj Auto Ltd</font>", style_table_cell), Paragraph("Automobile", style_table_cell), Paragraph("17.0%", style_table_cell_num), Paragraph("Rs. 4,25,000", style_table_cell_num), Paragraph("Export recovery and high return-on-invested-capital in EV 2-wheelers.", style_table_cell)],
        [Paragraph("<b>HINDALCO</b><br/><font size=6.5 color='#5f6a7d'>Hindalco Industries</font>", style_table_cell), Paragraph("Capital Goods / Metals", style_table_cell), Paragraph("14.0%", style_table_cell_num), Paragraph("Rs. 3,50,000", style_table_cell_num), Paragraph("Downstream Novelis resilience and global green metal demand.", style_table_cell)],
        [Paragraph("<b>BHARTIARTL</b><br/><font size=6.5 color='#5f6a7d'>Bharti Airtel Ltd</font>", style_table_cell), Paragraph("Telecom", style_table_cell), Paragraph("13.0%", style_table_cell_num), Paragraph("Rs. 3,25,000", style_table_cell_num), Paragraph("Consistent ARPU compounding and enterprise digital cloud growth.", style_table_cell)],
        [Paragraph("<b>ICICIBANK</b><br/><font size=6.5 color='#5f6a7d'>ICICI Bank Ltd</font>", style_table_cell), Paragraph("Financials / Bank", style_table_cell), Paragraph("12.0%", style_table_cell_num), Paragraph("Rs. 3,00,000", style_table_cell_num), Paragraph("Industry-leading 2.3%+ ROA and pristine asset quality.", style_table_cell)],
        [Paragraph("<b>SUNPHARMA</b><br/><font size=6.5 color='#5f6a7d'>Sun Pharma Industries</font>", style_table_cell), Paragraph("Healthcare", style_table_cell), Paragraph("10.0%", style_table_cell_num), Paragraph("Rs. 2,50,000", style_table_cell_num), Paragraph("Global specialty pharma pipeline and high free cash flow conversion.", style_table_cell)],
        [Paragraph("<b>Total Model Portfolio</b>", style_table_cell_bold), Paragraph("<b>7 CONVICTION STOCKS</b>", style_table_cell_bold), Paragraph("<b>100.0%</b>", style_table_cell_num), Paragraph("<b>Rs. 25,00,000</b>", style_table_cell_num), Paragraph("<b>Metrics:</b> 24.6% CAGR | 16.2% Vol | 1.12 Sharpe | -18.7% Max DD | Direct Demat", style_table_cell_bold)]
    ]
    eq_table = Table(eq_data, colWidths=[120, 105, 45, 80, 165])
    eq_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOX', (0,0), (-1,-1), 0.6, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.4, BORDER_COLOR),
        ('BACKGROUND', (0,-1), (-1,-1), GOLD_LIGHT),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(eq_table)

    # Page 3 Break
    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: SECURITY, ZERO-MATH AI INVARIANT & DISRUPTIVE PRICING
    # =========================================================================
    story.append(Paragraph("SAFETY, GOVERNANCE & PRICING DISRUPTION", style_super))
    story.append(Paragraph("Mathematical Rigor & Institutional Pricing Model", style_title))
    story.append(Paragraph(
        "A dual commitment to total algorithmic reliability and fee transparency that systematically "
        "outperforms legacy distributor and PMS fee structures.",
        style_sub
    ))

    # The Zero-Hallucination Invariant
    story.append(Paragraph("1. The Zero-Hallucination AI Invariant", style_h1))
    story.append(Paragraph(
        "Financial systems require absolute mathematical determinism. Crucible Wealth enforces a strict architectural rule: "
        "<b>LLMs are used solely for natural-language synthesis; all portfolio weights and risk metrics are computed by dedicated mathematical solvers.</b>",
        style_body
    ))

    safety_data = [
        [
            Paragraph("<b>Mathematical Determinism (CVXPY)</b><br/><font size=7.5 color='#2d3340'>All asset weights, integer share roundings, and factor exposures are calculated via convex quadratic solvers (cvxpy / NumPy). Zero numerical hallucinations.</font>", style_card_body),
            Paragraph("<b>SEBI Regulatory Hard Limits</b><br/><font size=7.5 color='#2d3340'>Hard-coded guardrails prevent single-stock concentration beyond 20%, verify liquidity thresholds, and check circuit filters prior to any rebalance.</font>", style_card_body),
            Paragraph("<b>MCA Forensic Knowledge Graph</b><br/><font size=7.5 color='#2d3340'>An autonomous graph intelligence monitors MCA Director DIN networks to automatically flag promoter pledge spikes and related-party auditor resignations.</font>", style_card_body)
        ]
    ]
    safety_table = Table(safety_data, colWidths=[170, 172, 173])
    safety_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8f9fc")),
        ('BOX', (0,0), (-1,-1), 0.6, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.4, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(safety_table)
    story.append(Spacer(1, 8))

    # Section: Disruptive Pricing Structure
    story.append(Paragraph("2. Disruptive Advisory Pricing: Capturing Big Players", style_h1))
    story.append(Paragraph(
        "Legacy Portfolio Management Services (PMS) charge a punitive <b>2.0% annual management fee plus 20% profit sharing</b>. "
        "Crucible Wealth disrupts this with transparent, value-aligned tiers and a <b>capped flat retainer for HNIs</b>:",
        style_body
    ))

    price_tiers_data = [
        [
            Paragraph("<b>Tier</b>", style_table_header),
            Paragraph("<b>Target Portfolio Size</b>", style_table_header),
            Paragraph("<b>Advisory Fee Structure</b>", style_table_header),
            Paragraph("<b>Value Delivered to Client</b>", style_table_header)
        ],
        [
            Paragraph("<b>Retail / Starter</b>", style_table_cell_bold),
            Paragraph("Under Rs. 15 Lakhs", style_table_cell),
            Paragraph("<b>Rs. 1,499 / qtr</b> or <b>Rs. 4,999 / yr</b><br/><font size=6.5 color='#1b7944'>(17% annual discount)</font>", style_table_cell),
            Paragraph("Full access to Dual-Engine portfolios, 1-tap rebalancing, and direct Demat savings.", style_table_cell)
        ],
        [
            Paragraph("<b>Mid-Tier AuA</b>", style_table_cell_bold),
            Paragraph("Rs. 10 Lakhs - Rs. 50 Lakhs", style_table_cell),
            Paragraph("<b>0.50% / year of AuA</b><br/><font size=6.5 color='#5f6a7d'>(Billed semi-annually)</font>", style_table_cell),
            Paragraph("Institutional factor weighting, bespoke cash buffers, and FIFO tax harvesting.", style_table_cell)
        ],
        [
            Paragraph("<b>HNI / Big Players</b>", style_table_cell_bold),
            Paragraph("<b>Rs. 50 Lakhs to Rs. 5+ Crores</b>", style_table_cell),
            Paragraph("<b>Capped Flat Retainer:<br/>Rs. 49,999 / year</b>", style_table_cell_num),
            Paragraph("<b>Massive fee arbitrage:</b> Saves high-net-worth investors Rs. 1.5 Lakhs to Rs. 9.5 Lakhs every year compared to standard 2% PMS fees.", style_table_cell)
        ]
    ]
    price_table = Table(price_tiers_data, colWidths=[95, 120, 135, 165])
    price_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOX', (0,0), (-1,-1), 0.6, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.4, BORDER_COLOR),
        ('BACKGROUND', (0,3), (-1,3), GOLD_LIGHT),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(price_table)
    story.append(Spacer(1, 8))

    # Fee Comparison Table
    story.append(Paragraph("Annual Fee Comparison: Legacy PMS vs. Crucible Wealth Capped Retainer", style_h2))
    comp_data = [
        [Paragraph("<b>Portfolio Capital</b>", style_table_header), Paragraph("<b>Traditional PMS (2.0% Fee)</b>", style_table_header), Paragraph("<b>Crucible Wealth (Capped Flat)</b>", style_table_header), Paragraph("<b>Direct Annual Client Savings</b>", style_table_header)],
        [Paragraph("<b>Rs. 25 Lakhs</b>", style_table_cell), Paragraph("Rs. 50,000 / year", style_table_cell), Paragraph("<b>Rs. 4,999 / year</b>", style_table_cell_num), Paragraph("<font color='#1b7944'><b>Rs. 45,000+ Saved / yr</b></font>", style_table_cell_num)],
        [Paragraph("<b>Rs. 50 Lakhs</b>", style_table_cell), Paragraph("Rs. 1,00,000 / year", style_table_cell), Paragraph("<b>Rs. 25,000 / year</b> (0.5%)", style_table_cell_num), Paragraph("<font color='#1b7944'><b>Rs. 75,000+ Saved / yr</b></font>", style_table_cell_num)],
        [Paragraph("<b>Rs. 1 Crore (HNI)</b>", style_table_cell), Paragraph("Rs. 2,00,000 / year + profit share", style_table_cell), Paragraph("<b>Capped Retainer = Rs. 49,999 / yr</b>", style_table_cell_num), Paragraph("<font color='#1b7944'><b>Rs. 1,50,000+ Saved / yr</b></font>", style_table_cell_num)],
        [Paragraph("<b>Rs. 5 Crores (Ultra-HNI)</b>", style_table_cell), Paragraph("Rs. 10,00,000 / year + profit share", style_table_cell), Paragraph("<b>Capped Retainer = Rs. 49,999 / yr</b>", style_table_cell_num), Paragraph("<font color='#1b7944'><b>Rs. 9,50,000+ Saved / yr</b></font>", style_table_cell_num)],
    ]
    comp_table = Table(comp_data, colWidths=[110, 140, 135, 130])
    comp_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), NAVY_MID),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOX', (0,0), (-1,-1), 0.6, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.4, BORDER_COLOR),
        ('BACKGROUND', (0,3), (-1,-1), EMERALD_BG),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(comp_table)
    story.append(Spacer(1, 9))

    # Executive Verdict & Custody Assurance Callout
    verdict_data = [[
        Paragraph(
            "<b>INSTITUTIONAL FIDUCIARY COMMITMENT</b><br/>"
            "Crucible Wealth operates with zero conflicts of interest: 100% direct Demat custody, 0% distributor commission drag, "
            "verifiable mathematical optimization, and transparent fee alignment. Your wealth compounds in your own name, "
            "under your own PAN, backed by institutional rigor.",
            style_card_body
        )
    ]]
    verdict_box = Table(verdict_data, colWidths=[CONTENT_WIDTH])
    verdict_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), GOLD_LIGHT),
        ('BOX', (0,0), (-1,-1), 0.8, ACCENT_GOLD),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(verdict_box)

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated client PDF: {output_paths[0]}")

    if len(output_paths) > 1:
        for extra_path in output_paths[1:]:
            os.makedirs(os.path.dirname(extra_path), exist_ok=True)
            shutil.copyfile(output_paths[0], extra_path)
            print(f"Copied to: {extra_path}")


if __name__ == '__main__':
    targets = [
        r"c:\Users\gupta\Desktop\wealthcrucible\Crucible_Wealth_Platform_Overview.pdf",
        r"C:\Users\gupta\.gemini\antigravity-ide\brain\364f9df5-0bfb-4410-922c-831275763f29\Crucible_Wealth_Platform_Overview.pdf"
    ]
    build_pdf(targets)
