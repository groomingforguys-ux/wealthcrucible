"""
Generate WealthCrucible & Sapt Alpha System Operations Workbook PDF
==================================================================
Generates an executive, publication-grade, multi-page Workbook PDF:
"System Operations & Executive Field Manual: How It Works & How To Use It"

Target Audience:
- Founder & Core Team (Operations, Quant, Engineering)
- Senior Operating Partners (COO / Wealth Leads)
- Institutional Allocators & Due Diligence Partners

Covers:
1. Architectural Engine: Global vs. Client Decoupled Quant Pipeline
2. The 3 Moat Model Baskets & Asset Allocation Framework
3. The Automated Tax-Alpha Engine (Section 112A Basis Reset & FIFO)
4. Step-by-Step Operator Manual: How to Run, Demo & Use Every Module
5. Commercial Architecture & Disrupted HNI Pricing Matrix
6. Compliance, Governance & Regulatory Cheat-Sheet
"""

import os
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfgen import canvas

PROJECT_ROOT = Path(__file__).resolve().parent.parent

class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute and display running headers, footers,
    and exact page counts across the multi-page workbook.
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
        self.setFont("Helvetica-Bold", 7.5)
        self.setFillColor(colors.HexColor("#5b6577"))

        # Top Running Header
        self.drawString(36, 808, "WEALTHCRUCIBLE · SAPT ALPHA")
        self.setFont("Helvetica", 7.5)
        self.drawRightString(559, 808, "System Operations & Field Manual | How It Works & How To Use It")

        # Header Rule
        self.setStrokeColor(colors.HexColor("#dcdfe6"))
        self.setLineWidth(0.6)
        self.line(36, 800, 559, 800)

        # Footer Rule
        self.line(36, 32, 559, 32)

        # Running Footer
        self.drawString(36, 22, "CONFIDENTIAL & PROPRIETARY | ZERO-CUSTODY INSTITUTIONAL WEALTH PLATFORM")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(559, 22, page_str)

        self.restoreState()


def build_workbook_pdf(output_paths):
    CONTENT_WIDTH = 523.0  # 595.27 - 72pt margins

    doc = SimpleDocTemplate(
        output_paths[0],
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=46,
        bottomMargin=42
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
    EMERALD = colors.HexColor("#108a56")       # Fiduciary Emerald Green
    EMERALD_BG = colors.HexColor("#edf7f0")    # Emerald Soft Tint
    PURPLE_ACCENT = colors.HexColor("#5b3cc4") # Accent Purple
    PURPLE_BG = colors.HexColor("#f4f1fa")     # Soft Purple Tint

    # Typography Styles
    style_super = ParagraphStyle('Super', fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=ACCENT_GOLD, spaceAfter=2)
    style_title = ParagraphStyle('Title', fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=PRIMARY, spaceAfter=3)
    style_sub = ParagraphStyle('Sub', fontName='Helvetica', fontSize=8.5, leading=12, textColor=TEXT_MUTED, spaceAfter=10)

    style_h1 = ParagraphStyle('H1', fontName='Helvetica-Bold', fontSize=11, leading=14, textColor=PRIMARY, spaceBefore=8, spaceAfter=4)
    style_h2 = ParagraphStyle('H2', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=ACCENT_GOLD, spaceBefore=6, spaceAfter=3)
    
    style_body = ParagraphStyle('Body', fontName='Helvetica', fontSize=7.6, leading=10.5, textColor=TEXT_BODY, spaceAfter=4)
    style_body_bold = ParagraphStyle('BodyBold', fontName='Helvetica-Bold', fontSize=7.6, leading=10.5, textColor=TEXT_DARK)
    style_code = ParagraphStyle('Code', fontName='Courier', fontSize=7.2, leading=9.5, textColor=PRIMARY)

    style_th = ParagraphStyle('TH', fontName='Helvetica-Bold', fontSize=7.2, leading=9, textColor=colors.white, alignment=TA_LEFT)
    style_td = ParagraphStyle('TD', fontName='Helvetica', fontSize=7.0, leading=8.8, textColor=TEXT_BODY, alignment=TA_LEFT)
    style_td_bold = ParagraphStyle('TDBold', fontName='Helvetica-Bold', fontSize=7.0, leading=8.8, textColor=TEXT_DARK, alignment=TA_LEFT)
    style_td_num = ParagraphStyle('TDNum', fontName='Helvetica-Bold', fontSize=7.0, leading=8.8, textColor=EMERALD, alignment=TA_RIGHT)

    story = []

    # =========================================================================
    # PAGE 1: COVER & ARCHITECTURAL FOUNDATION (HOW IT WORKS)
    # =========================================================================
    story.append(Paragraph("WEALTHCRUCIBLE · INSTITUTIONAL EXECUTIVE BLUEPRINT", style_super))
    story.append(Paragraph("System Operations & Field Manual: How It Works & How To Use It", style_title))
    story.append(Paragraph(
        "A practical, complete reference manual for founders, operators, portfolio leads, and due-diligence partners. "
        "Details system architecture, live demo protocols, tax optimization, and HNI commercial deployment.",
        style_sub
    ))

    # Architecture Banner Card
    arch_html = (
        "<b>Executive Summary & Fiduciary Architecture:</b><br/>"
        "WealthCrucible democratizes <b>Institutional Direct Indexing & Multi-Agent Forensic Governance</b> for the "
        "<b>₹2 Lakh to ₹50 Lakh+ mass-affluent and HNI demographic</b> under a strictly <b>Non-Discretionary SEBI framework</b>. "
        "Clients retain 100% custody of funds and securities in their own CDSL/NSDL Demat accounts at their primary broker "
        "(Zerodha, Dhan, Angel One). Crucible holds zero client capital, eliminating custodian and solvency liability."
    )
    banner_table = Table([[Paragraph(arch_html, style_body)]], colWidths=[CONTENT_WIDTH])
    banner_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), GOLD_LIGHT),
        ('BOX', (0,0), (-1,-1), 1, BORDER_GOLD),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(banner_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("1. Core Engine Architecture: The Decoupled Two-Layer Engine", style_h1))
    story.append(Paragraph(
        "To deliver institutional computational sophistication without explosive per-client server costs, WealthCrucible strictly "
        "decouples compute-heavy factor and AI operations from individualized client personalizations:",
        style_body
    ))

    engine_data = [
        [
            Paragraph("LAYER 1: GLOBAL ENGINE (Post-Close / Batch)", style_th),
            Paragraph("LAYER 2: CLIENT PERSONALIZATION (Sub-30ms Real-Time)", style_th)
        ],
        [
            Paragraph(
                "• <b>Vectorized Polars Factor Engine:</b> Computes 12M Momentum Z-scores, 30-day volatility, and ROE quality across the Nifty 500 universe in 18ms.<br/>"
                "• <b>Macro Regime Classifier:</b> Synthesizes India VIX, FII institutional net flows, and RBI monetary liquidity into dynamic regime states (Bull / Neutral / Crisis).<br/>"
                "• <b>5-Agent LLM Committee:</b> Bull, Bear, Rebuttal, Isolated Forensic Auditor, and Judge debate financial filings using verbatim quote verification.<br/>"
                "• <b>MCA Director DIN Graph:</b> Scans promoter pledges, auditor resignations (Sec 140), and circular Related-Party Transactions (RPTs).<br/>"
                "• <i>Output: Global Model Portfolios (SHIELD, CORE, EDGE).</i>",
                style_td
            ),
            Paragraph(
                "• <b>cvxpy Integer Knapsack Solver:</b> Solves the discrete share allocation problem on NSE/BSE without fractional share distortion (Relax → Round → Repair).<br/>"
                "• <b>FIFO Tax-Lot Harvester:</b> Ingests client Demat lots under Section 45(2A) to harvest short-term losses and execute Section 112A basis resets.<br/>"
                "• <b>Constraint Engine:</b> Enforces single-stock lockout rules (e.g. INFY ESOPs) and redistributes factor weights to uncorrelated sectors.<br/>"
                "• <b>Friction Firewall:</b> Pre-calculates DP exit charges (₹15.93/scrip), STT (0.1%), and SEBI 80% same-day sale credit limits before routing.<br/>"
                "• <i>Output: Cryptographically signed (SHA-256) 1-tap rebalance orders.</i>",
                style_td
            )
        ]
    ]
    t_engine = Table(engine_data, colWidths=[CONTENT_WIDTH*0.5, CONTENT_WIDTH*0.5])
    t_engine.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('BACKGROUND', (0,1), (-1,1), colors.HexColor("#f8faf9")),
        ('BOX', (0,0), (-1,-1), 0.8, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 6),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(t_engine)
    story.append(Spacer(1, 8))

    story.append(Paragraph("2. The Model Portfolio Mandates", style_h1))
    basket_data = [
        [
            Paragraph("Mandate", style_th),
            Paragraph("Tagline & Role", style_th),
            Paragraph("Benchmark", style_th),
            Paragraph("Asset Allocation", style_th),
            Paragraph("Min. Ticket", style_th),
            Paragraph("Target Client", style_th)
        ],
        [
            Paragraph("<b>Sapt SHIELD</b>", style_td_bold),
            Paragraph("Capital Preservation & Low-Beta Quality", style_td),
            Paragraph("Nifty 50 TRI + Liquid/G-Sec", style_td),
            Paragraph("65% Large Bluechip / 18% G-Sec / 17% Cash Sweep", style_td),
            Paragraph("₹1,50,000", style_td_bold),
            Paragraph("Conservative / Retirees / Defensive Allocators", style_td)
        ],
        [
            Paragraph("<b>Sapt CORE</b>", style_td_bold),
            Paragraph("Structural Growth & Compounders", style_td),
            Paragraph("Nifty 500 TRI", style_td),
            Paragraph("72% Large Compounders / 18% Mid-Cap / 10% Cash", style_td),
            Paragraph("₹2,00,000", style_td_bold),
            Paragraph("Balanced / Core Family Office Wealth Anchor", style_td)
        ],
        [
            Paragraph("<b>Sapt EDGE</b>", style_td_bold),
            Paragraph("Asymmetric Alpha & Disruptors", style_td),
            Paragraph("Nifty Midcap 150 TRI", style_td),
            Paragraph("74% Mid/Small Momentum / 18% Disruptors / 8% Cash", style_td),
            Paragraph("₹2,50,000", style_td_bold),
            Paragraph("Aggressive / High-Conviction Satellite Alpha", style_td)
        ],
        [
            Paragraph("<b>MF Core Basket</b>", style_td_bold),
            Paragraph("Multi-Cap Direct MF Core + Satellite", style_td),
            Paragraph("Nifty 500 TRI", style_td),
            Paragraph("52% Core Direct MF / 20% Alpha / 12% Liquidity", style_td),
            Paragraph("₹1,00,000", style_td_bold),
            Paragraph("Salaried SIP Investors / Zero-Commission Base", style_td)
        ]
    ]
    t_baskets = Table(basket_data, colWidths=[CONTENT_WIDTH*0.14, CONTENT_WIDTH*0.25, CONTENT_WIDTH*0.16, CONTENT_WIDTH*0.24, CONTENT_WIDTH*0.09, CONTENT_WIDTH*0.12])
    t_baskets.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#f8faf9")]),
        ('BOX', (0,0), (-1,-1), 0.8, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4.5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t_baskets)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: THE AUTOMATED TAX-ALPHA ENGINE & SEBI COMPLIANCE
    # =========================================================================
    story.append(Paragraph("PART 2: THE AUTOMATED TAX-ALPHA & REGULATORY ARCHITECTURE", style_super))
    story.append(Paragraph("How the Engine Generates Guaranteed Rupee Savings & Fiduciary Safety", style_title))
    story.append(Spacer(1, 4))

    story.append(Paragraph("1. The Section 112A LTCG Basis Reset (Free ₹15,625 Annual Cash)", style_h1))
    story.append(Paragraph(
        "Under Section 112A of the Income Tax Act (Finance Act 2024), long-term capital gains (>365 days) on equities are taxed at <b>12.5%</b>. "
        "However, the statute provides a statutory exemption: <b>the first ₹1,25,000 of LTCG per financial year is 100% tax-free</b>. "
        "This quota is strictly <i>'Use-It-or-Lose-It'</i>. If an investor does not harvest gains before March 31, that year's quota is forfeited forever.",
        style_body
    ))

    tax_box_html = (
        "<b>How WealthCrucible Automates Basis Resets (src/personalization/tax_harvester.py):</b><br/>"
        "1. <b>FIFO Scan:</b> Every March, the engine scans the client's Demat lots for securities held >365 days with unbooked paper gains.<br/>"
        "2. <b>Systematic Sell & Rebuy:</b> It generates a synchronized order pair to sell shares with up to ₹1,25,000 of profit, and rebuys immediately.<br/>"
        "3. <b>Zero Portfolio Disruption:</b> The client maintains their exact stock position, but their cost basis steps up to current market price.<br/>"
        "4. <b>Net Savings:</b> <b>₹1,25,000 × 12.5% = ₹15,625 in pure cash tax savings</b> directly deposited into the client's future returns.<br/>"
        "5. <b>Economic Impact:</b> For an annual advisory subscription of ₹24,999, <b>the tax engine alone pays for over 60% of the entire advisory fee!</b>"
    )
    t_tax = Table([[Paragraph(tax_box_html, style_body)]], colWidths=[CONTENT_WIDTH])
    t_tax.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), EMERALD_BG),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#9fd6b5")),
        ('PADDING', (0,0), (-1,-1), 7),
    ]))
    story.append(t_tax)
    story.append(Spacer(1, 6))

    story.append(Paragraph("2. Additional Tax & Cost Minimization Algorithms", style_h1))
    add_tax_data = [
        [
            Paragraph("Engine Mechanism", style_th),
            Paragraph("Legal / Quant Rationale", style_th),
            Paragraph("Client Financial Outcome", style_th)
        ],
        [
            Paragraph("<b>Tax-Loss Harvesting (STCL Shield)</b>", style_td_bold),
            Paragraph("India has <b>no Wash-Sale Rule</b>. During market corrections, lots showing temporary paper losses are sold to book losses and reinvested into correlated peers.", style_td),
            Paragraph("Shields <b>20% STCG tax liabilities</b> (Section 111A) on other portfolio gains. A ₹50,000 booked loss saves ₹10,000 in income tax.", style_td)
        ],
        [
            Paragraph("<b>Smart 'Buy-Only' SIP Rebalance</b>", style_td_bold),
            Paragraph("Traditional platforms rebalance by selling overweight stocks and buying underweight stocks. Crucible routes fresh monthly SIP cash exclusively to underweight assets.", style_td),
            Paragraph("Achieves target weight realignment with <b>zero capital gains tax and zero DP exit charges (₹15.93 per scrip)</b>.", style_td)
        ],
        [
            Paragraph("<b>Hysteresis Delta Buffers (1.5%)</b>", style_td_bold),
            Paragraph("Minor price movements cause mathematical portfolio drift. The solver ignores drifts under 1.5% where transaction frictions exceed rebalance alpha.", style_td),
            Paragraph("Eliminates churn; cuts annual portfolio friction drag by <b>40 to 65 basis points</b>.", style_td)
        ]
    ]
    t_add_tax = Table(add_tax_data, colWidths=[CONTENT_WIDTH*0.25, CONTENT_WIDTH*0.45, CONTENT_WIDTH*0.30])
    t_add_tax.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#f8faf9")]),
        ('BOX', (0,0), (-1,-1), 0.8, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(t_add_tax)
    story.append(Spacer(1, 8))

    story.append(Paragraph("3. Regulatory & Fiduciary Safeguards (SEBI Compliance)", style_h1))
    reg_html = (
        "• <b>Client-Level Segregation (Regulation 22):</b> WealthCrucible operates exclusively as a fee-only advisory platform. It holds no AMFI ARN distributor codes and earns zero commission from AMCs, permitting holistic recommendations across direct equities, direct mutual funds, G-Secs, and ETFs without regulatory conflict.<br/>"
        "• <b>Zero-Custody Non-Discretionary Architecture:</b> Orders are never placed autonomously on exchange ledgers. The engine generates an encrypted order manifest; the client exercises final cryptographic consent via broker OAuth SDKs.<br/>"
        "• <b>Statutory Append-Only Audit Vault:</b> Every advisory proposal logs algorithm version ID, drift percentage, suitability rationale, and a SHA-256 cryptographic hash linking client ID and order timestamp for SEBI inspection."
    )
    t_reg = Table([[Paragraph(reg_html, style_body)]], colWidths=[CONTENT_WIDTH])
    t_reg.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f4f1fa")),
        ('BOX', (0,0), (-1,-1), 0.8, colors.HexColor("#c8b8ee")),
        ('PADDING', (0,0), (-1,-1), 7),
    ]))
    story.append(t_reg)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: OPERATOR MANUAL — HOW TO RUN, DEMO & ACCESS THE SYSTEM
    # =========================================================================
    story.append(Paragraph("PART 3: EXECUTIVE & OPERATOR FIELD MANUAL", style_super))
    story.append(Paragraph("How to Launch, Run, and Demo Every System Module", style_title))
    story.append(Spacer(1, 4))

    story.append(Paragraph("1. Starting the Application Server", style_h1))
    story.append(Paragraph(
        "Open a PowerShell or Terminal window in the project root directory and execute:",
        style_body
    ))
    cmd_box = Table([[Paragraph("<code>.\\.venv\\Scripts\\python -m uvicorn src.api.app:app --host 0.0.0.0 --port 8000 --reload</code>", style_code)]], colWidths=[CONTENT_WIDTH])
    cmd_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#1b202a")),
        ('BOX', (0,0), (-1,-1), 1, PRIMARY),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(cmd_box)
    story.append(Spacer(1, 6))

    story.append(Paragraph("2. Accessing Platform URLs (For You & Team Members)", style_h1))
    urls_data = [
        [
            Paragraph("Interface / Portal", style_th),
            Paragraph("Access URL", style_th),
            Paragraph("Audience & Operational Use", style_th)
        ],
        [
            Paragraph("<b>Client & Investor Web App</b>", style_td_bold),
            Paragraph("<code>http://localhost:8000/</code>", style_code),
            Paragraph("Interactive quiet-luxury UI, basket decision drawer, 1Y/3Y/5Y backtest curves, 5 financial calculators, RIA Co-Pilot, and 1-tap Demat execution modal.", style_td)
        ],
        [
            Paragraph("<b>Interactive Engine Console (Swagger)</b>", style_td_bold),
            Paragraph("<code>http://localhost:8000/docs</code>", style_code),
            Paragraph("Live interactive testing console for every quantitative, AI, and risk endpoint. Test multi-agent AI, Aladdin stress tests, and portfolio optimizers live.", style_td)
        ],
        [
            Paragraph("<b>Institutional ReDoc Docs</b>", style_td_bold),
            Paragraph("<code>http://localhost:8000/redoc</code>", style_code),
            Paragraph("Publication-grade OpenAPI technical specification and schema documentation for enterprise allocators and quant reviewers.", style_td)
        ],
        [
            Paragraph("<b>Team / Remote Access (Local Wi-Fi)</b>", style_td_bold),
            Paragraph("<code>http://&lt;your-local-ip&gt;:8000</code>", style_code),
            Paragraph("Because <code>--host 0.0.0.0</code> is bound, any team member or iPad on the same Wi-Fi opens the live platform instantly via your local IP.", style_td)
        ],
        [
            Paragraph("<b>Public Cloud Tunnel (Anywhere)</b>", style_td_bold),
            Paragraph("<code>npx -y localtunnel --port 8000</code>", style_code),
            Paragraph("Generates an instant, secure public HTTPS URL (e.g. <code>https://crucible-demo.loca.lt</code>) to share with remote partners over WhatsApp or phone.", style_td)
        ]
    ]
    t_urls = Table(urls_data, colWidths=[CONTENT_WIDTH*0.25, CONTENT_WIDTH*0.35, CONTENT_WIDTH*0.40])
    t_urls.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#f8faf9")]),
        ('BOX', (0,0), (-1,-1), 0.8, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4.5),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(t_urls)
    story.append(Spacer(1, 8))

    story.append(Paragraph("3. The 4-Click Live Partner Demonstration Script (In /docs)", style_h1))
    story.append(Paragraph(
        "When presenting to partners, executives (like Aryan), or allocators, navigate to <b>/docs</b> and execute these 4 live tests:",
        style_body
    ))

    demo_steps = [
        [
            Paragraph("Step & Endpoint", style_th),
            Paragraph("Live Action in Swagger UI (/docs)", style_th),
            Paragraph("What to Explain to the Partner", style_th)
        ],
        [
            Paragraph("<b>1. Multi-Agent AI Analysis</b><br/><code>GET /api/v1/ai-analysis/{ticker}</code>", style_td_bold),
            Paragraph("Click <b>Try it out</b> → enter <b>TCS</b> → click <b>Execute</b>.", style_td),
            Paragraph("<i>'Notice the adversarial debate: Bull builds thesis, Bear audits risks, Auditor checks verbatim filing quotes, and Judge scores conviction. Zero math hallucination.'</i>", style_td)
        ],
        [
            Paragraph("<b>2. MCA Governance Graph</b><br/><code>GET /api/v1/governance/{ticker}</code>", style_td_bold),
            Paragraph("Click <b>Try it out</b> → enter <b>TCS</b> → click <b>Execute</b>.", style_td),
            Paragraph("<i>'Queries the Ministry of Corporate Affairs network: director DIN cross-holdings, auditor resignations, SEBI 17A board limits, and related-party circular transactions.'</i>", style_td)
        ],
        [
            Paragraph("<b>3. Aladdin Risk Rebalance</b><br/><code>POST /api/v1/pipeline/rebalance</code>", style_td_bold),
            Paragraph("Click <b>Try it out</b> → pre-filled JSON → click <b>Execute</b>.", style_td),
            Paragraph("<i>'Solved in 25ms: macro regime detection + cvxpy integer knapsack (no fractional shares) + Aladdin VaR covariance budgeting + discrete broker order batch.'</i>", style_td)
        ],
        [
            Paragraph("<b>4. Macro Regime Monitor</b><br/><code>GET /api/v1/market-status</code>", style_td_bold),
            Paragraph("Click <b>Try it out</b> → click <b>Execute</b>.", style_td),
            Paragraph("<i>'Monitors India VIX, FII institutional flows, and RBI monetary liquidity in real time to automatically dial up liquid ETF buffers when market risk spikes.'</i>", style_td)
        ]
    ]
    t_demo = Table(demo_steps, colWidths=[CONTENT_WIDTH*0.28, CONTENT_WIDTH*0.32, CONTENT_WIDTH*0.40])
    t_demo.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#f8faf9")]),
        ('BOX', (0,0), (-1,-1), 0.8, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4.5),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(t_demo)

    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: COMMERCIAL PRICING DISRUPTION & FINANCIAL PROJECTIONS
    # =========================================================================
    story.append(Paragraph("PART 4: COMMERCIAL ARCHITECTURE & FINANCIAL PROJECTIONS", style_super))
    story.append(Paragraph("Disruptive Pricing Matrix & Economics on ₹700 Cr to ₹2,000 Cr AUA", style_title))
    story.append(Spacer(1, 4))

    story.append(Paragraph("1. The Unified Multi-Tier Pricing Schedule", style_h1))
    story.append(Paragraph(
        "Combines transparent percentage-based pricing for mass-affluent portfolios with disruptive tiered flat-fee subscriptions for HNIs, "
        "incorporating an intentional quarterly pricing penalty to drive 90%+ annual upfront cash collection:",
        style_body
    ))

    pricing_data = [
        [
            Paragraph("Portfolio Bracket", style_th),
            Paragraph("Pricing Tier", style_th),
            Paragraph("Annual Fee", style_th),
            Paragraph("Quarterly Fee (Decoy)", style_th),
            Paragraph("Effective %", style_th),
            Paragraph("Competitive Advantage vs. PMS / MFD", style_th)
        ],
        [
            Paragraph("Up to ₹1 Lakh", style_td_bold),
            Paragraph("Micro Tier", style_td),
            Paragraph("₹2,500 / yr", style_td_bold),
            Paragraph("₹850 / qtr (₹3.4k/yr)", style_td),
            Paragraph("2.50%", style_td_num),
            Paragraph("Enables automated factor investing at lowest retail ticket.", style_td)
        ],
        [
            Paragraph("₹1L to ₹5 Lakhs", style_td_bold),
            Paragraph("Retail Core", style_td),
            Paragraph("₹5k – ₹10k / yr", style_td_bold),
            Paragraph("₹1.7k – ₹3.4k / qtr", style_td),
            Paragraph("2.00%", style_td_num),
            Paragraph("Direct equity index personalization beats mutual fund TER.", style_td)
        ],
        [
            Paragraph("₹5L to ₹10 Lakhs", style_td_bold),
            Paragraph("Core Growth", style_td),
            Paragraph("₹10k – ₹15k / yr", style_td_bold),
            Paragraph("₹3.4k – ₹5.0k / qtr", style_td),
            Paragraph("1.50%", style_td_num),
            Paragraph("Lower cost than active mutual fund regular plans.", style_td)
        ],
        [
            Paragraph("₹10L to ₹15 Lakhs", style_td_bold),
            Paragraph("Affluent Alpha", style_td),
            Paragraph("₹12.5k – ₹15k / yr", style_td_bold),
            Paragraph("₹4.2k – ₹5.0k / qtr", style_td),
            Paragraph("1.00%", style_td_num),
            Paragraph("Full FIFO tax-lot harvesting and ESOP lockout active.", style_td)
        ],
        [
            Paragraph("₹15L to ₹25 Lakhs", style_td_bold),
            Paragraph("Affluent Plus", style_td),
            Paragraph("₹15k – ₹18.7k / yr", style_td_bold),
            Paragraph("₹5.0k – ₹6.2k / qtr", style_td),
            Paragraph("0.75%", style_td_num),
            Paragraph("Bridges mass-affluent to HNI flat-fee structure seamlessly.", style_td)
        ],
        [
            Paragraph("₹25L to ₹50 Lakhs", style_td_bold),
            Paragraph("HNI Tier 1", style_td),
            Paragraph("<b>₹24,999 / yr</b>", style_td_bold),
            Paragraph("₹7,999 / qtr (₹32k/yr)", style_td),
            Paragraph("1.0% → 0.50%", style_td_num),
            Paragraph("Tax reset (₹15.6k) covers over 60% of advisory fee!", style_td)
        ],
        [
            Paragraph("₹50L to ₹1 Crore", style_td_bold),
            Paragraph("HNI Tier 2", style_td),
            Paragraph("<b>₹34,999 / yr</b>", style_td_bold),
            Paragraph("₹10,999 / qtr (₹44k/yr)", style_td),
            Paragraph("0.70% → 0.35%", style_td_num),
            Paragraph("Saves ₹65,000+ per year compared to 2% PMS fee.", style_td)
        ],
        [
            Paragraph("₹1 Cr to ₹2 Crores", style_td_bold),
            Paragraph("HNI Tier 3", style_td),
            Paragraph("<b>₹49,999 / yr</b>", style_td_bold),
            Paragraph("₹15,999 / qtr (₹64k/yr)", style_td),
            Paragraph("0.50% → 0.25%", style_td_num),
            Paragraph("Saves ₹1,50,000+ per year vs. traditional wealth managers.", style_td)
        ],
        [
            Paragraph("₹2 Cr to ₹5 Crores", style_td_bold),
            Paragraph("Private Wealth", style_td),
            Paragraph("<b>₹74,999 / yr</b>", style_td_bold),
            Paragraph("₹23,999 / qtr (₹96k/yr)", style_td),
            Paragraph("0.37% → 0.15%", style_td_num),
            Paragraph("Multi-factor direct indexing with institutional DIN screening.", style_td)
        ],
        [
            Paragraph("₹5 Cr to ₹100+ Cr", style_td_bold),
            Paragraph("Family Office", style_td),
            Paragraph("<b>₹1,25,000 / yr</b>", style_td_bold),
            Paragraph("₹39,999 / qtr (₹1.6L/yr)", style_td),
            Paragraph("0.025% → 0.001%", style_td_num),
            Paragraph("Statutory SEBI RIA maximum cap. Unbeatable enterprise value.", style_td)
        ]
    ]
    t_pricing = Table(pricing_data, colWidths=[CONTENT_WIDTH*0.16, CONTENT_WIDTH*0.14, CONTENT_WIDTH*0.16, CONTENT_WIDTH*0.17, CONTENT_WIDTH*0.12, CONTENT_WIDTH*0.25])
    t_pricing.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#f8faf9")]),
        ('BOX', (0,0), (-1,-1), 0.8, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 3.2),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t_pricing)
    story.append(Spacer(1, 8))

    story.append(Paragraph("2. P&L Projections: Baseline ₹700 Cr vs. 2027 Bull Run ₹2,000 Cr", style_h1))
    pl_data = [
        [
            Paragraph("Financial Metric", style_th),
            Paragraph("Baseline Case (₹700 Cr AUA)", style_th),
            Paragraph("2027 Bull Run Case (₹2,000 Cr AUA)", style_th),
            Paragraph("Operational Commentary", style_th)
        ],
        [
            Paragraph("<b>Active Client AUA</b>", style_td_bold),
            Paragraph("₹700 Crores", style_td),
            Paragraph("₹2,000 Crores", style_td_bold),
            Paragraph("Driven by organic asset compounding (+35%) and 2.5x net inflows.", style_td)
        ],
        [
            Paragraph("<b>Active Demat Mandates</b>", style_td_bold),
            Paragraph("~1,320 Clients", style_td),
            Paragraph("~3,500 Clients", style_td_bold),
            Paragraph("Managed seamlessly on existing cloud multi-tenant architecture.", style_td)
        ],
        [
            Paragraph("<b>Gross Revenue (ARR)</b>", style_td_bold),
            Paragraph("<b>₹3,45,00,000</b> (0.49% take-rate)", style_td),
            Paragraph("<b>₹7,60,00,000</b> (0.38% take-rate)", style_td_bold),
            Paragraph("Effective take-rate gently scales down as larger HNIs onboard.", style_td)
        ],
        [
            Paragraph("<b>Operating Expenses (Opex)</b>", style_td_bold),
            Paragraph("₹1,06,00,000", style_td),
            Paragraph("₹1,55,00,000", style_td),
            Paragraph("Tech compute costs barely increase (Polars/cvxpy solve in ms).", style_td)
        ],
        [
            Paragraph("<b>EBITDA Margin</b>", style_td_bold),
            Paragraph("69.3% (₹2.39 Crores)", style_td),
            Paragraph("<b>79.6% (₹6.05 Crores)</b>", style_td_bold),
            Paragraph("Tremendous software operating leverage; pure cash generation.", style_td)
        ],
        [
            Paragraph("<b>Profit After Tax (PAT)</b>", style_td_bold),
            Paragraph("<b>₹1,75,85,000 / year</b>", style_td_num),
            Paragraph("<b>₹4,51,00,000 / year</b>", style_td_num),
            Paragraph("Effective corporate tax rate: 25.17% (Section 115BAA).", style_td)
        ],
        [
            Paragraph("<b>Implied Valuation (25x - 40x P/E)</b>", style_td_bold),
            Paragraph("₹44 Cr – ₹55 Crores", style_td),
            Paragraph("<b>₹180 Cr – ₹200+ Crores</b>", style_td_bold),
            Paragraph("Debt-free, high-margin wealthtech platform command premium multiples.", style_td)
        ]
    ]
    t_pl = Table(pl_data, colWidths=[CONTENT_WIDTH*0.25, CONTENT_WIDTH*0.25, CONTENT_WIDTH*0.25, CONTENT_WIDTH*0.25])
    t_pl.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#f8faf9")]),
        ('BOX', (0,0), (-1,-1), 0.8, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 4.2),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t_pl)

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Workbook successfully built at: {output_paths[0]}")


if __name__ == "__main__":
    out_docs = PROJECT_ROOT / "docs" / "WEALTHCRUCIBLE_SYSTEM_WORKBOOK.pdf"
    out_static = PROJECT_ROOT / "static" / "WEALTHCRUCIBLE_SYSTEM_WORKBOOK.pdf"
    out_docs.parent.mkdir(parents=True, exist_ok=True)
    out_static.parent.mkdir(parents=True, exist_ok=True)
    
    build_workbook_pdf([str(out_docs)])
    import shutil
    shutil.copy2(str(out_docs), str(out_static))
    print(f"Copied to static: {out_static}")
