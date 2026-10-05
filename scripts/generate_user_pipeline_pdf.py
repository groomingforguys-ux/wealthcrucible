"""
Generate Crucible Technologies Private Limited — End-to-End User Pipeline PDF (A to Z)
========================================================================================
Publication-grade document documenting the complete 8-Phase User Journey &
5 Cryptographic Authentication Gates under SEBI Registered Investment Adviser
(RIA) Non-Discretionary regulations.

Strict Guidelines Followed:
- ZERO personal names.
- ZERO internal task assignments or speculative role distributions.
- 100% focused on system architecture, user steps (A to Z), mathematical engines,
  cryptographic gates, and SEBI statutory compliance anchors.
"""

import os
import sys
import shutil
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


class PipelineNumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(PipelineNumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(PipelineNumberedCanvas, self).showPage()
        super(PipelineNumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#5f6a7d"))

        # Running Header
        self.drawString(36, 806, "CRUCIBLE TECHNOLOGIES PRIVATE LIMITED")
        self.setFont("Helvetica", 8)
        self.drawRightString(559, 806, "Institutional User Journey & 5-Gate Execution Pipeline (A to Z)")

        # Header Rule
        self.setStrokeColor(colors.HexColor("#dcdfe6"))
        self.setLineWidth(0.6)
        self.line(36, 798, 559, 798)

        # Footer Rule
        self.line(36, 36, 559, 36)

        # Running Footer
        self.drawString(36, 26, "SEBI NON-DISCRETIONARY RIA PIPELINE | 100% DIRECT DEMAT CUSTODY (CDSL / NSDL)")
        self.drawRightString(559, 26, f"Page {self._pageNumber} of {page_count}")

        self.restoreState()


def build_pipeline_pdf(output_paths):
    CONTENT_WIDTH = 523.0  # 595.27 - 72

    doc = SimpleDocTemplate(
        output_paths[0],
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=50,
        bottomMargin=46
    )

    # Color Palette - Quiet Luxury & Clean Technical Architecture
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
    BLUE_ACCENT = colors.HexColor("#1d4ed8")   # Deep Blue
    BLUE_BG = colors.HexColor("#eff6ff")       # Soft Blue Tint
    CARD_BG = colors.HexColor("#f8fafc")       # Subtle Card Background

    # Typography Styles
    style_super = ParagraphStyle('Super', fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=ACCENT_GOLD, spaceAfter=2)
    style_title = ParagraphStyle('Title', fontName='Helvetica-Bold', fontSize=15.5, leading=19, textColor=PRIMARY, spaceAfter=3)
    style_sub = ParagraphStyle('Sub', fontName='Helvetica', fontSize=8.2, leading=11.5, textColor=TEXT_MUTED, spaceAfter=7)

    style_h1 = ParagraphStyle('H1', fontName='Helvetica-Bold', fontSize=10, leading=13, textColor=PRIMARY, spaceBefore=5, spaceAfter=2)
    
    style_body = ParagraphStyle('Body', fontName='Helvetica', fontSize=7.4, leading=10, textColor=TEXT_BODY, spaceAfter=2.5)
    style_bullet = ParagraphStyle('Bullet', fontName='Helvetica', fontSize=7.4, leading=10, textColor=TEXT_BODY, leftIndent=9, firstLineIndent=-7, spaceAfter=1.5)

    style_td = ParagraphStyle('TD', fontName='Helvetica', fontSize=7, leading=9.2, textColor=TEXT_BODY)
    style_td_bold = ParagraphStyle('TDBold', fontName='Helvetica-Bold', fontSize=7, leading=9.2, textColor=TEXT_DARK)
    style_td_head = ParagraphStyle('TDHead', fontName='Helvetica-Bold', fontSize=7, leading=9.2, textColor=PRIMARY)

    story = []

    # =========================================================================
    # PAGE 1: PHASES 1 TO 4 (ONBOARDING, RISK, KYC, ADVISORY AGREEMENT)
    # =========================================================================
    story.append(Paragraph("CRUCIBLE TECHNOLOGIES PRIVATE LIMITED | TECHNICAL ARCHITECTURE SPECIFICATION", style_super))
    story.append(Paragraph("The Complete End-to-End User Pipeline: Phases 1 to 8 (A to Z)", style_title))
    story.append(Paragraph(
        "A formal engineering and regulatory specification of the full client lifecycle. Details the <b>8 Sequential Operational Phases</b> "
        "and <b>5 Cryptographic Authentication Gates</b> governing identity, SEBI suitability, depository ingestion, cvxpy integer synthesis, "
        "non-discretionary broker routing, and continuous IAASB audit logging.",
        style_sub
    ))

    # Top Metadata Banner
    meta_data = [
        [
            Paragraph("<b>REGULATED ENTITY</b><br/>Crucible Technologies Pvt Ltd", style_td),
            Paragraph("<b>LICENSING CLASS</b><br/>SEBI Non-Individual RIA", style_td),
            Paragraph("<b>EXECUTION CUSTODY</b><br/>100% Direct Demat (CDSL/NSDL)", style_td),
            Paragraph("<b>MATHEMATICAL SOLVER</b><br/>Mixed-Integer cvxpy (Zero-Math)", style_td)
        ]
    ]
    t_meta = Table(meta_data, colWidths=[130, 130, 130, 133])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), GOLD_LIGHT),
        ('BOX', (0,0), (-1,-1), 0.8, BORDER_GOLD),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_GOLD),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 4))

    # PIPELINE OVERVIEW BLOCK
    overview_data = [
        [
            Paragraph(
                "<b>PIPELINE ARCHITECTURE OVERVIEW (THE 4 MACRO STAGES):</b><br/>"
                "• <b>Stage 1: Identity & Mandate (Phases 1–2):</b> Mobile OTP authentication &rarr; Behavioral/capacity suitability profiling &rarr; Model mandate preview.<br/>"
                "• <b>Stage 2: Statutory Compliance & Ingestion (Phases 3–4):</b> CVL-KRA Central KYC validation &rarr; Account Aggregator portfolio sync &rarr; Aadhaar eSign contract.<br/>"
                "• <b>Stage 3: Quant Synthesis & 1-Tap Routing (Phases 5–6):</b> Integer knapsack allocation &rarr; Section 112A tax harvesting &rarr; Non-discretionary broker execution.<br/>"
                "• <b>Stage 4: Fiduciary Sentinel & Audit (Phases 7–8):</b> Continuous drift & volatility tracking &rarr; Smart SIP buy-only knapsack &rarr; BSE IAASB audit vault.",
                style_td
            )
        ]
    ]
    t_ov = Table(overview_data, colWidths=[CONTENT_WIDTH])
    t_ov.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BLUE_BG),
        ('BOX', (0,0), (-1,-1), 0.8, BLUE_ACCENT),
        ('TOPPADDING', (0,0), (-1,-1), 4.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4.5),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_ov)
    story.append(Spacer(1, 4))

    # PHASE 1
    story.append(Paragraph("Phase 1: Top-of-Funnel Onboarding & Account Creation <i>[AUTH GATE 1]</i>", style_h1))
    story.append(Paragraph(
        "• <b>Client Interaction:</b> Client inputs standard 10-digit Indian mobile number on web/mobile terminal and receives an SMS one-time password.<br/>"
        "• <b>Authentication Gate 1:</b> 6-digit phone verification code with a 300-second TTL and brute-force rate-limiting (maximum 5 attempts per window) managed in Redis.<br/>"
        "• <b>System Processing:</b> Generates a deterministic client identifier (<code>SAPT_&lt;SHA256(phone)[:10]&gt;</code>), provisions an ephemeral JWT session token, "
        "and writes the initial cryptographic audit event <code>AUTH_1_PHONE_VERIFIED</code> to the database.<br/>"
        "• <b>API Endpoints:</b> <code>POST /api/v1/pipeline/auth/request-otp</code> | <code>POST /api/v1/pipeline/auth/verify-otp</code>",
        style_body
    ))
    story.append(Spacer(1, 2))

    # PHASE 2
    story.append(Paragraph("Phase 2: Conversational Risk Profiling & Mandate Assignment (SEBI Suitability)", style_h1))
    story.append(Paragraph(
        "• <b>Client Interaction:</b> Client completes a 7-point conversational questionnaire evaluating investment runway (&lt;1Y to 5Y+), income stability (salaried, business, retired), "
        "emergency fund runway, drawdown behavioral reflex (panic, hold, aggressive buy), capital deployment size, and employer ESOP lockout requests.<br/>"
        "• <b>Quantitative Scoring Engine:</b> Deterministically partitions <b>Risk Capacity</b> (objective ability to absorb financial loss) from <b>Risk Tolerance</b> (psychological drawdown threshold). "
        "Maps the client to one of four institutional mandates:<br/>"
        "&nbsp;&nbsp;&ndash; <b>AKSH (Shield):</b> 50% Equity / 35% Debt / 15% Gold (&sigma; &le; 10.5% p.a.) &bull; Capital preservation focus.<br/>"
        "&nbsp;&nbsp;&ndash; <b>SAMANVAY (Core):</b> 70% Equity / 20% Debt / 10% Gold (&sigma; &le; 14.5% p.a.) &bull; Multi-factor systematic compounding.<br/>"
        "&nbsp;&nbsp;&ndash; <b>TEJAS (Edge):</b> 85% Equity / 10% Debt / 5% Gold (&sigma; &le; 22.0% p.a.) &bull; Relative strength momentum leadership.<br/>"
        "&nbsp;&nbsp;&ndash; <b>HNI SHIELD:</b> Institutional Target Volatility (&sigma; &le; 8.0% p.a.) &bull; Dedicated overlay for capital &ge; ₹5 Crores.<br/>"
        "• <b>SEBI Compliance Gating:</b> Under SEBI IA Regulations 16 & 17, exact stock tickers and integer quantities <b>remain locked</b> behind a compliance wall until statutory KYC and agreements are executed.<br/>"
        "• <b>API Endpoint:</b> <code>POST /api/v1/pipeline/mandate/preview</code>",
        style_body
    ))
    story.append(Spacer(1, 2))

    # PHASE 3
    story.append(Paragraph("Phase 3: Statutory Central KYC & Depository Ingestion <i>[AUTH GATES 2 & 3]</i>", style_h1))
    story.append(Paragraph(
        "• <b>Phase 3A — Central KYC Verification [Auth Gate 2]:</b> Client provides PAN and Date of Birth. The engine queries the central KRA registry (CVL-KRA / NDML / CSDL). "
        "Validates legal name matching, verifies PMLA compliance, checks Politically Exposed Person (PEP) clearance, and ensures active KRA registration status.<br/>"
        "• <b>Phase 3B — Depository Portfolio Sync [Auth Gate 3]:</b> Client provides mobile OTP consent to ingest existing depository holdings via the RBI-regulated Account Aggregator (AA) framework "
        "or secure electronic Consolidated Account Statement (eCAS) parser. Discovers live holdings across CDSL and NSDL.<br/>"
        "• <b>Tax-Lot Ledger Population:</b> Ingests historical purchase prices, transaction dates, and holding days into internal <code>ClientTaxLotRow</code> tables, laying the foundation for tax-loss harvesting.<br/>"
        "• <b>API Endpoints:</b> <code>POST /api/v1/pipeline/kyc/verify-pan</code> | <code>POST /api/v1/pipeline/depository/request-consent</code> | <code>POST /api/v1/pipeline/depository/verify-consent</code>",
        style_body
    ))
    story.append(Spacer(1, 2))

    # PHASE 4
    story.append(Paragraph("Phase 4: SEBI Regulation 19 Advisory Agreement Execution <i>[AUTH GATE 4]</i>", style_h1))
    story.append(Paragraph(
        "• <b>Statutory Mandate:</b> Regulation 19 of the SEBI (Investment Advisers) Regulations, 2013 mandates an executed digital agreement before providing fee-based advice.<br/>"
        "• <b>Authentication Gate 4:</b> Client reviews the standardized digital agreement, inputs the last 4 digits of their Aadhaar, and executes an <b>Aadhaar OTP eSign</b> valid under Section 3A of the Information Technology Act, 2000.<br/>"
        "• <b>Contractual Covenants Enforced:</b> (1) 100% Non-discretionary direct Demat execution; (2) Zero Power of Attorney / Zero custody; (3) Fee schedule strictly within SEBI ₹1,25,000/yr ceiling; (4) Explicit affirmation of zero broker commission kickbacks.<br/>"
        "• <b>Cryptographic Sealing:</b> Generates an immutable SHA-256 hash digest of the signed PDF, registers an audit entry, and protects against duplicate submissions via an <code>idempotency_key</code>.<br/>"
        "• <b>API Endpoints:</b> <code>GET /api/v1/pipeline/agreement/contract</code> | <code>POST /api/v1/pipeline/agreement/esign</code>",
        style_body
    ))

    # =========================================================================
    # PAGE 2: PHASES 5 TO 8 (SYNTHESIS, EXECUTION, SENTINEL, AUDIT VAULT)
    # =========================================================================
    story.append(PageBreak())

    story.append(Paragraph("CRUCIBLE TECHNOLOGIES PRIVATE LIMITED | EXECUTION & AUDIT SPECIFICATION", style_super))
    story.append(Paragraph("Phase 5: Discrete Integer Knapsack (cvxpy) & Tax-Lot Synthesis", style_h1))
    story.append(Paragraph(
        "• <b>Mathematical Formulation:</b> Continuous portfolio weights are converted into discrete whole shares via a Mixed-Integer Programming (MIP) solver using live NSE market prices.<br/>"
        "• <b>Constraint Resolution:</b> Enforces single-stock caps (&le; 20%), redistributes weights around employer ESOP lockouts, and allocates non-equity buffers to <code>GSEC10YETF</code> and <code>GOLDBEES</code>.<br/>"
        "• <b>Section 112A Tax Alpha Optimization:</b><br/>"
        "&nbsp;&nbsp;&ndash; <b>₹1,25,000 Annual Exemption Reset:</b> Identifies long-term holdings (&gt; 365 days) with unrealized gains and resets cost basis up to ₹1.25L, delivering up to ₹15,625 in statutory tax savings per client.<br/>"
        "&nbsp;&nbsp;&ndash; <b>335–365 Day Tax-Lock Warning:</b> Automatically detects positions aged 335–364 days and blocks execution to protect the client from the 20% STCG penalty, holding for the 12.5% LTCG threshold.<br/>"
        "&nbsp;&nbsp;&ndash; <b>Section 112A Grandfathering:</b> Automatically applies FMV as of Jan 31, 2018 for pre-Feb 2018 acquisitions.<br/>"
        "• <b>Output Manifest:</b> Emits a signed <code>AdvisoryProposal</code> containing exact scrips, quantities, cost estimates, and a statutory SEBI Suitability Rationale Report.<br/>"
        "• <b>API Endpoint:</b> <code>POST /api/v1/pipeline/optimization/synthesize</code>",
        style_body
    ))
    story.append(Spacer(1, 2))

    # PHASE 6
    story.append(Paragraph("Phase 6: Broker Gateway Authentication & Non-Discretionary 1-Tap Execution <i>[AUTH GATE 5]</i>", style_h1))
    story.append(Paragraph(
        "• <b>Non-Discretionary Compliance:</b> The client inspects the Proposal Card (order batch, target weights, tax impact, and SEBI rationale) and explicitly authorizes execution. "
        "The backend strictly requires <code>client_interactive_confirmation = True</code> to reject any autonomous algorithmic trading.<br/>"
        "• <b>Authentication Gate 5:</b> Client authenticates via their broker's dedicated OAuth 2.0 / TOTP / MPIN flow inside an isolated WebView (Zerodha Kite Connect, DhanHQ Basket API, Angel One SmartAPI, Smallcase Gateway). "
        "Crucible never handles or stores broker credentials.<br/>"
        "• <b>Exchange Routing & Market Hours:</b> Verifies live NSE/BSE trading session (9:15 AM – 3:30 PM IST). Dispatches CNC limit/market basket orders directly to the exchange.<br/>"
        "• <b>Fill Reconciliation:</b> Reconciles partial fills (typical 5–7% market friction), records exchange order IDs, and marks unfilled residuals for automated re-quote.<br/>"
        "• <b>API Endpoints:</b> <code>POST /api/v1/pipeline/broker/init-session</code> | <code>POST /api/v1/pipeline/broker/execute-basket</code>",
        style_body
    ))
    story.append(Spacer(1, 2))

    # PHASE 7
    story.append(Paragraph("Phase 7: Real-Time Sentinel Drift Tracking & Smart SIP Rebalance Loop", style_h1))
    story.append(Paragraph(
        "• <b>Continuous Monitoring:</b> Automated nightly batch routines calculate absolute portfolio drift against published factor weights and track realized 60-day volatility.<br/>"
        "• <b>Friction vs. Alpha Hurdle Gate:</b> Rebalancing is triggered only if projected factor alpha outweighs the sum of STCG/LTCG taxes, brokerage, and DP exit charges (₹15.93/scrip).<br/>"
        "• <b>Drift &lt; 2.50%:</b> Logs a formal 'Reviewed, No Action Required' record in the audit database, fulfilling statutory obligations of continuous portfolio oversight.<br/>"
        "• <b>Smart SIP Inflows (Buy-Only Knapsack):</b> When fresh capital is deposited, the engine executes a buy-only knapsack to purchase exclusively underweight assets. "
        "Zero sales ensures <b>zero capital gains tax liability</b> and <b>zero DP exit charges</b>.<br/>"
        "• <b>API Endpoint:</b> <code>GET /api/v1/pipeline/rebalance/drift-check/{client_id}</code>",
        style_body
    ))
    story.append(Spacer(1, 2))

    # PHASE 8
    story.append(Paragraph("Phase 8: Immutable Compliance Logging & BSE IAASB Audit Vault", style_h1))
    story.append(Paragraph(
        "• <b>Statutory Mandate:</b> Regulations 19(3) and 24 mandate that all risk assessments, suitability reports, contracts, and trade orders must be retained for <b>5 years</b>.<br/>"
        "• <b>Cryptographic Merkle Audit Chain:</b> Every pipeline transition from Phase 1 to Phase 7 generates an event record with a SHA-256 hash. The engine chains these into a tamper-proof master digest.<br/>"
        "• <b>BSE IAASB Standard Export:</b> Provides a 1-click export formatted to the <b>BSE IAASB Standard Inspection Schedule v2.4</b>, containing full timestamps, suitability justification, "
        "and client authorization records ready for statutory inspection.<br/>"
        "• <b>API Endpoints:</b> <code>GET /api/v1/pipeline/compliance/audit-vault/{client_id}</code> | <code>GET /api/v1/pipeline/compliance/export-iaasb/{client_id}</code>",
        style_body
    ))
    story.append(Spacer(1, 4))

    # AUTHENTICATION GATES SUMMARY TABLE
    story.append(Paragraph("Summary: The 5 Cryptographic Authentication Gates & Regulatory Anchors", style_h1))
    
    gates_data = [
        [
            Paragraph("<b>Gate</b>", style_td_head),
            Paragraph("<b>Pipeline Stage</b>", style_td_head),
            Paragraph("<b>Technology / Protocol</b>", style_td_head),
            Paragraph("<b>Cryptographic Security</b>", style_td_head),
            Paragraph("<b>SEBI Statutory Anchor</b>", style_td_head)
        ],
        [
            Paragraph("<b>Auth 1</b>", style_td_bold),
            Paragraph("Phase 1: Account Inception", style_td),
            Paragraph("Mobile SMS OTP", style_td),
            Paragraph("Redis rate-limited, SHA-256 client ID", style_td),
            Paragraph("Client Identity Establishment", style_td)
        ],
        [
            Paragraph("<b>Auth 2</b>", style_td_bold),
            Paragraph("Phase 3A: Central KYC", style_td),
            Paragraph("CVL-KRA / CKYC Match", style_td),
            Paragraph("PAN-DOB central registry cross-check", style_td),
            Paragraph("PMLA 2002 & SEBI KYC Norms", style_td)
        ],
        [
            Paragraph("<b>Auth 3</b>", style_td_bold),
            Paragraph("Phase 3B: Depository Sync", style_td),
            Paragraph("Account Aggregator OTP", style_td),
            Paragraph("Encrypted consent handle token", style_td),
            Paragraph("RBI AA & SEBI Data Consent", style_td)
        ],
        [
            Paragraph("<b>Auth 4</b>", style_td_bold),
            Paragraph("Phase 4: Advisory Contract", style_td),
            Paragraph("Aadhaar OTP eSign", style_td),
            Paragraph("IT Act Section 3A digital signature", style_td),
            Paragraph("SEBI IA Regulation 19", style_td)
        ],
        [
            Paragraph("<b>Auth 5</b>", style_td_bold),
            Paragraph("Phase 6: Order Execution", style_td),
            Paragraph("Broker 2FA / MPIN", style_td),
            Paragraph("OAuth 2.0 ephemeral broker session", style_td),
            Paragraph("SEBI Non-Discretionary Mandate", style_td)
        ]
    ]
    t_gates = Table(gates_data, colWidths=[50, 115, 110, 125, 123])
    t_gates.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), CARD_BG),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_gates)

    doc.build(story, canvasmaker=PipelineNumberedCanvas)
    
    # Copy to secondary paths
    for p in output_paths[1:]:
        shutil.copyfile(output_paths[0], p)
    print(f"[SUCCESS] Generated User Pipeline A-to-Z PDF at: {output_paths[0]}")


if __name__ == "__main__":
    target_paths = [
        os.path.abspath("Crucible_Technologies_End_to_End_User_Pipeline_A_to_Z.pdf"),
        os.path.abspath("static/Crucible_Technologies_End_to_End_User_Pipeline_A_to_Z.pdf")
    ]
    build_pipeline_pdf(target_paths)
