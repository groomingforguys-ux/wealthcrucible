"""
Generate Crucible Wealth & Sapt Alpha Executive One-Pager PDF
============================================================
Generates a publication-grade, exactly 1-page executive summary PDF for clients,
investors, and partners. 

Covers:
- Core Value Proposition & Direct Demat Custody
- 5-Step Start-to-End User Journey
- Dual-Engine Portfolios (Mutual Fund Basket + Sapta Alpha 7-Stock Equity)
- Disruptive Pricing Architecture (including Capped Flat Retainer for HNIs)
- Zero-Math AI Invariant & Fiduciary Protection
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

class SinglePageCanvas(canvas.Canvas):
    """
    Precision canvas for a single-page executive document with crisp headers and footers.
    """
    def __init__(self, *args, **kwargs):
        super(SinglePageCanvas, self).__init__(*args, **kwargs)

    def showPage(self):
        self.saveState()
        self.setFont("Helvetica-Bold", 7.5)
        self.setFillColor(colors.HexColor("#5f6a7d"))

        # Top Running Header
        self.drawString(32, 814, "CRUCIBLE WEALTH & SAPT ALPHA")
        self.setFont("Helvetica", 7.5)
        self.drawRightString(563, 814, "Executive Platform Factsheet | Direct Demat Fiduciary Architecture")

        # Header Rule
        self.setStrokeColor(colors.HexColor("#dcdfe6"))
        self.setLineWidth(0.6)
        self.line(32, 808, 563, 808)

        # Footer Rule
        self.line(32, 28, 563, 28)

        # Running Footer
        self.drawString(32, 19, "NON-DISCRETIONARY SEBI RIA ADVISORY OVERLAY | 100% DIRECT DEMAT CUSTODY (CDSL / NSDL)")
        self.drawRightString(563, 19, "Executive Brief | Confidential & Proprietary")

        self.restoreState()
        super(SinglePageCanvas, self).showPage()


def build_one_page_pdf(output_paths):
    # Page size: 595.27 x 841.89 pt. Printable width = 595.27 - 64 = 531.27 pt
    CONTENT_WIDTH = 531.0

    doc = SimpleDocTemplate(
        output_paths[0],
        pagesize=A4,
        leftMargin=32,
        rightMargin=32,
        topMargin=38,
        bottomMargin=34
    )

    # Color Palette - Quiet Luxury & Institutional Prestige
    PRIMARY = colors.HexColor("#080f1e")       # Deep Midnight Navy
    NAVY_MID = colors.HexColor("#121e3a")      # Medium Navy
    ACCENT_GOLD = colors.HexColor("#b88c3a")   # Brushed Antique Gold
    GOLD_LIGHT = colors.HexColor("#faf8f3")    # Warm Cream Tint
    TEXT_DARK = colors.HexColor("#141821")     # Deep Charcoal
    TEXT_BODY = colors.HexColor("#2d3340")     # Charcoal Body
    TEXT_MUTED = colors.HexColor("#5f6a7d")    # Muted Slate
    BORDER_COLOR = colors.HexColor("#dcdfe6")  # Light Border
    BORDER_GOLD = colors.HexColor("#e2d1ab")   # Gold Border
    EMERALD = colors.HexColor("#1b7944")       # Fiduciary Emerald Green
    EMERALD_BG = colors.HexColor("#edf7f0")    # Emerald Soft Tint
    PURPLE_ACCENT = colors.HexColor("#5b3cc4") # Accent Purple
    PURPLE_BG = colors.HexColor("#f4f1fa")     # Soft Purple Tint

    # Typography
    style_super = ParagraphStyle('Super', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=ACCENT_GOLD, spaceAfter=2)
    style_title = ParagraphStyle('Title', fontName='Helvetica-Bold', fontSize=15, leading=18, textColor=PRIMARY, spaceAfter=2)
    style_sub = ParagraphStyle('Sub', fontName='Helvetica', fontSize=8, leading=11, textColor=TEXT_MUTED, spaceAfter=6)
    
    style_section_heading = ParagraphStyle('SecHeading', fontName='Helvetica-Bold', fontSize=9, leading=11.5, textColor=PRIMARY, spaceBefore=4, spaceAfter=3)
    style_body_text = ParagraphStyle('BodyText', fontName='Helvetica', fontSize=7.5, leading=10, textColor=TEXT_BODY)
    style_body_bold = ParagraphStyle('BodyBold', fontName='Helvetica-Bold', fontSize=7.5, leading=10, textColor=TEXT_DARK)
    
    style_card_title = ParagraphStyle('CardTitle', fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=PRIMARY, spaceAfter=1)
    style_card_body = ParagraphStyle('CardBody', fontName='Helvetica', fontSize=6.8, leading=8.8, textColor=TEXT_BODY)
    
    style_th = ParagraphStyle('TH', fontName='Helvetica-Bold', fontSize=6.8, leading=8.5, textColor=colors.white, alignment=TA_LEFT)
    style_td = ParagraphStyle('TD', fontName='Helvetica', fontSize=6.6, leading=8.2, textColor=TEXT_BODY, alignment=TA_LEFT)
    style_td_bold = ParagraphStyle('TDBold', fontName='Helvetica-Bold', fontSize=6.6, leading=8.2, textColor=TEXT_DARK, alignment=TA_LEFT)
    style_td_num = ParagraphStyle('TDNum', fontName='Helvetica-Bold', fontSize=6.6, leading=8.2, textColor=TEXT_DARK, alignment=TA_RIGHT)
    
    story = []

    # Title & Metadata
    story.append(Paragraph("INSTITUTIONAL QUANTITATIVE WEALTH ARCHITECTURE", style_super))
    story.append(Paragraph("Crucible Wealth & Sapt Alpha | Executive Factsheet", style_title))
    story.append(Paragraph(
        "A fiduciary direct-indexing architecture delivering 100% direct Demat custody, 0% commission drag, "
        "deterministic mathematical optimization, and daily autonomous portfolio supervision.",
        style_sub
    ))

    # 4-Pillars Strip
    strip_data = [[
        Paragraph("<b>CUSTODY MODEL</b><br/><b>100% Direct Demat</b><br/><font size=5.5 color='#5f6a7d'>Client PAN / CDSL & NSDL</font>", style_td_bold),
        Paragraph("<b>COMMISSION DRAG</b><br/><b>0% Direct Plans</b><br/><font size=5.5 color='#1b7944'>Saves ~Rs. 38k/yr on Rs. 25L</font>", style_td_bold),
        Paragraph("<b>EXECUTION TIMING</b><br/><b>1-Tap Market Hours</b><br/><font size=5.5 color='#5f6a7d'>Broker APIs (9:15 - 3:30 PM)</font>", style_td_bold),
        Paragraph("<b>AI INTEGRITY</b><br/><b>Zero-Math Invariant</b><br/><font size=5.5 color='#5f6a7d'>CVXPY solver; 0% hallucination</font>", style_td_bold),
    ]]
    strip_table = Table(strip_data, colWidths=[132, 133, 133, 133])
    strip_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), GOLD_LIGHT),
        ('BOX', (0,0), (-1,-1), 0.6, BORDER_GOLD),
        ('INNERGRID', (0,0), (-1,-1), 0.4, BORDER_GOLD),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(strip_table)
    story.append(Spacer(1, 5))

    # SECTION 1: THE 5-STEP START-TO-END USER JOURNEY
    story.append(Paragraph("<b>1. The End-to-End Client Lifecycle (5 Seamless Stages)</b>", style_section_heading))
    journey_data = [[
        Paragraph("<b>1. Discovery</b><br/>Natural conversational chat assessing horizon, risk comfort, and stock/sector exclusions.", style_card_body),
        Paragraph("<b>2. Synthesis</b><br/>Sub-30ms CVXPY solver generates discrete integer-share dual mandates with zero math error.", style_card_body),
        Paragraph("<b>3. Transparent Plan</b><br/>Select quarterly/yearly subscription or capped flat retainer. Digital advisory agreement.", style_card_body),
        Paragraph("<b>4. 1-Tap Execution</b><br/>Orders route during market hours (9:15-3:30) via 1-tap WhatsApp/SMS/Email approval.", style_card_body),
        Paragraph("<b>5. Daily Sentinel</b><br/>Autonomous monitoring: alerts on drift >2.5%, MCA red flags, and Sec 112A tax harvesting.", style_card_body),
    ]]
    journey_table = Table(journey_data, colWidths=[106, 106, 106, 106, 107])
    journey_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafd")),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#b8c7db")),
        ('INNERGRID', (0,0), (-1,-1), 0.4, colors.HexColor("#dcdfe6")),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(journey_table)
    story.append(Spacer(1, 5))

    # SECTION 2: DUAL-ENGINE PORTFOLIO BASKETS (SIDE-BY-SIDE TABLES)
    story.append(Paragraph("<b>2. Dual-Engine Portfolio Architecture (Foundation Stability + Alpha Momentum)</b>", style_section_heading))

    # Table Left: Engine A (Mutual Fund Basket)
    mf_subdata = [
        [Paragraph("<b>Mutual Fund Scheme (Direct Plan)</b>", style_th), Paragraph("<b>Role</b>", style_th), Paragraph("<b>Weight</b>", style_th), Paragraph("<b>Rs. 25L Value</b>", style_th)],
        [Paragraph("<b>HDFC Flexicap Fund</b> (Direct - Growth)", style_td), Paragraph("<font color='#b88c3a'><b>CORE</b></font>", style_td), Paragraph("50.0%", style_td_num), Paragraph("Rs. 12,50,000", style_td_num)],
        [Paragraph("<b>Invesco India Mid Cap</b> (Direct - Growth)", style_td), Paragraph("<font color='#1b7944'><b>GROWTH</b></font>", style_td), Paragraph("25.0%", style_td_num), Paragraph("Rs. 6,25,000", style_td_num)],
        [Paragraph("<b>Bandhan Small Cap</b> (Direct - Growth)", style_td), Paragraph("<font color='#5b3cc4'><b>SAT</b></font>", style_td), Paragraph("15.0%", style_td_num), Paragraph("Rs. 3,75,000", style_td_num)],
        [Paragraph("<b>Quant Momentum Fund</b> (Direct - Growth)", style_td), Paragraph("<font color='#5b3cc4'><b>SAT</b></font>", style_td), Paragraph("10.0%", style_td_num), Paragraph("Rs. 2,50,000", style_td_num)],
        [Paragraph("<b>Blended Foundation Total</b>", style_td_bold), Paragraph("<b>100%</b>", style_td_bold), Paragraph("<b>100.0%</b>", style_td_num), Paragraph("<b>Rs. 25,00,000</b>", style_td_num)],
        [Paragraph("<b>Metrics:</b> 22.4% Blended CAGR | 14.1% Vol | 1.42 Sharpe | 0% Commission Drag", style_td_bold), Paragraph("", style_td), Paragraph("", style_td), Paragraph("", style_td)]
    ]
    t_mf = Table(mf_subdata, colWidths=[124, 42, 35, 59])
    t_mf.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('BOX', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.3, BORDER_COLOR),
        ('BACKGROUND', (0,5), (-1,5), GOLD_LIGHT),
        ('SPAN', (0,6), (-1,6)),
        ('BACKGROUND', (0,6), (-1,6), colors.HexColor("#f0f4f9")),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('LEFTPADDING', (0,0), (-1,-1), 3),
        ('RIGHTPADDING', (0,0), (-1,-1), 3),
    ]))

    # Table Right: Engine B (Sapta Alpha Direct Equity)
    eq_subdata = [
        [Paragraph("<b>Conviction Stock (Direct Demat)</b>", style_th), Paragraph("<b>Sector</b>", style_th), Paragraph("<b>Weight</b>", style_th), Paragraph("<b>Rs. 25L Value</b>", style_th)],
        [Paragraph("<b>SHRIRAMFIN</b> (Shriram Finance)", style_td), Paragraph("NBFC / CV", style_td), Paragraph("17.0%", style_td_num), Paragraph("Rs. 4,25,000", style_td_num)],
        [Paragraph("<b>TITAN</b> (Titan Company Ltd)", style_td), Paragraph("Luxury / Cons", style_td), Paragraph("17.0%", style_td_num), Paragraph("Rs. 4,25,000", style_td_num)],
        [Paragraph("<b>BAJAJ-AUTO</b> (Bajaj Auto Ltd)", style_td), Paragraph("Auto / EV", style_td), Paragraph("17.0%", style_td_num), Paragraph("Rs. 4,25,000", style_td_num)],
        [Paragraph("<b>HINDALCO</b> (Hindalco Industries)", style_td), Paragraph("Metals / Novelis", style_td), Paragraph("14.0%", style_td_num), Paragraph("Rs. 3,50,000", style_td_num)],
        [Paragraph("<b>BHARTIARTL</b> (Bharti Airtel Ltd)", style_td), Paragraph("Telecom / ARPU", style_td), Paragraph("13.0%", style_td_num), Paragraph("Rs. 3,25,000", style_td_num)],
        [Paragraph("<b>ICICIBANK</b> (ICICI Bank Ltd)", style_td), Paragraph("Bank / Quality", style_td), Paragraph("12.0%", style_td_num), Paragraph("Rs. 3,00,000", style_td_num)],
        [Paragraph("<b>SUNPHARMA</b> (Sun Pharma Ind)", style_td), Paragraph("Pharma Specialty", style_td), Paragraph("10.0%", style_td_num), Paragraph("Rs. 2,50,000", style_td_num)],
        [Paragraph("<b>Sapta Alpha Model Total</b>", style_td_bold), Paragraph("<b>7 Stocks</b>", style_td_bold), Paragraph("<b>100.0%</b>", style_td_num), Paragraph("<b>Rs. 25,00,000</b>", style_td_num)],
        [Paragraph("<b>Metrics:</b> 24.6% 5-Yr CAGR | 16.2% Vol | 1.12 Sharpe | -18.7% Max DD | Demat", style_td_bold), Paragraph("", style_td), Paragraph("", style_td), Paragraph("", style_td)]
    ]
    t_eq = Table(eq_subdata, colWidths=[118, 57, 30, 56])
    t_eq.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('BOX', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.3, BORDER_COLOR),
        ('BACKGROUND', (0,8), (-1,8), GOLD_LIGHT),
        ('SPAN', (0,9), (-1,9)),
        ('BACKGROUND', (0,9), (-1,9), colors.HexColor("#f0f4f9")),
        ('TOPPADDING', (0,0), (-1,-1), 1.6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.6),
        ('LEFTPADDING', (0,0), (-1,-1), 3),
        ('RIGHTPADDING', (0,0), (-1,-1), 3),
    ]))

    # Side by side container table
    side_by_side = Table([[t_mf, t_eq]], colWidths=[260, 271])
    side_by_side.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(side_by_side)
    story.append(Spacer(1, 5))

    # SECTION 3: DISRUPTIVE PRICING & HNI ARBITRAGE
    story.append(Paragraph("<b>3. Disruptive Advisory Pricing & The High-Net-Worth Edge</b>", style_section_heading))

    # Pricing Grid: 3 Tiers + PMS Fee Comparison Table Side-by-Side
    tiers_subdata = [
        [Paragraph("<b>Client Tier</b>", style_th), Paragraph("<b>Target Capital</b>", style_th), Paragraph("<b>Advisory Fee</b>", style_th)],
        [Paragraph("<b>Retail / Starter</b>", style_td_bold), Paragraph("Under Rs. 15 Lakhs", style_td), Paragraph("<b>Rs. 1,499 / qtr</b> or <b>Rs. 4,999 / yr</b>", style_td_num)],
        [Paragraph("<b>Mid-Tier AuA</b>", style_td_bold), Paragraph("Rs. 10L - Rs. 50 Lakhs", style_td), Paragraph("<b>0.50% / year of AuA</b>", style_td_num)],
        [Paragraph("<b>HNI / Big Players</b>", style_td_bold), Paragraph("<b>Rs. 50L to Rs. 5+ Crores</b>", style_td), Paragraph("<b>Capped Flat: Rs. 49,999 / yr</b>", style_td_num)],
    ]
    t_tiers = Table(tiers_subdata, colWidths=[70, 92, 98])
    t_tiers.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), NAVY_MID),
        ('BOX', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.3, BORDER_COLOR),
        ('BACKGROUND', (0,3), (-1,3), GOLD_LIGHT),
        ('TOPPADDING', (0,0), (-1,-1), 2.2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.2),
        ('LEFTPADDING', (0,0), (-1,-1), 3),
        ('RIGHTPADDING', (0,0), (-1,-1), 3),
    ]))

    comp_subdata = [
        [Paragraph("<b>Portfolio Capital</b>", style_th), Paragraph("<b>Traditional PMS (2%)</b>", style_th), Paragraph("<b>Crucible Wealth</b>", style_th), Paragraph("<b>Annual Client Savings</b>", style_th)],
        [Paragraph("Rs. 50 Lakhs", style_td), Paragraph("Rs. 1,00,000 / yr", style_td), Paragraph("Rs. 25,000 / yr", style_td_num), Paragraph("<font color='#1b7944'><b>Rs. 75,000 Saved/yr</b></font>", style_td_num)],
        [Paragraph("Rs. 1 Crore (HNI)", style_td), Paragraph("Rs. 2,00,000 / yr + carry", style_td), Paragraph("<b>Rs. 49,999 / yr (Cap)</b>", style_td_num), Paragraph("<font color='#1b7944'><b>Rs. 1,50,000+ Saved</b></font>", style_td_num)],
        [Paragraph("Rs. 5 Crores (Ultra)", style_td), Paragraph("Rs. 10,00,000 / yr + carry", style_td), Paragraph("<b>Rs. 49,999 / yr (Cap)</b>", style_td_num), Paragraph("<font color='#1b7944'><b>Rs. 9,50,000+ Saved</b></font>", style_td_num)],
    ]
    t_comp = Table(comp_subdata, colWidths=[66, 76, 68, 61])
    t_comp.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), NAVY_MID),
        ('BOX', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.3, BORDER_COLOR),
        ('BACKGROUND', (0,2), (-1,-1), EMERALD_BG),
        ('TOPPADDING', (0,0), (-1,-1), 2.2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.2),
        ('LEFTPADDING', (0,0), (-1,-1), 3),
        ('RIGHTPADDING', (0,0), (-1,-1), 3),
    ]))

    price_side_by_side = Table([[t_tiers, t_comp]], colWidths=[260, 271])
    price_side_by_side.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(price_side_by_side)
    story.append(Spacer(1, 5))

    # SECTION 4: FIDUCIARY & ARCHITECTURAL GUARANTEE STRIP
    verdict_data = [[
        Paragraph(
            "<b>THE INSTITUTIONAL INVARIANT:</b> "
            "1. <b>Zero-Math Hallucinations:</b> Large language models synthesize conversations; strict CVXPY solvers compute 100% of portfolio weights. "
            "2. <b>100% Direct Demat Custody:</b> No pooled fund risk. All securities sit in client PAN Demat accounts (Zerodha, Dhan, Angel One). "
            "3. <b>True Alignment:</b> 0% commission drag, Section 112A tax harvesting, and flat capped retainers for HNIs.",
            style_card_body
        )
    ]]
    verdict_box = Table(verdict_data, colWidths=[CONTENT_WIDTH])
    verdict_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), GOLD_LIGHT),
        ('BOX', (0,0), (-1,-1), 0.7, ACCENT_GOLD),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(verdict_box)

    doc.build(story, canvasmaker=SinglePageCanvas)
    print(f"Successfully generated 1-page executive summary: {output_paths[0]}")

    if len(output_paths) > 1:
        for extra_path in output_paths[1:]:
            os.makedirs(os.path.dirname(extra_path), exist_ok=True)
            shutil.copyfile(output_paths[0], extra_path)
            print(f"Copied to: {extra_path}")


if __name__ == '__main__':
    targets = [
        r"c:\Users\gupta\Desktop\wealthcrucible\Crucible_Wealth_Executive_Summary.pdf",
        r"c:\Users\gupta\Desktop\wealthcrucible\Crucible_Wealth_One_Pager.pdf",
        r"C:\Users\gupta\.gemini\antigravity-ide\brain\364f9df5-0bfb-4410-922c-831275763f29\Crucible_Wealth_Executive_Summary.pdf"
    ]
    build_one_page_pdf(targets)
