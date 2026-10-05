"""
Generate Crucible Technologies Private Limited — SEBI RIA Regulatory Reference PDF
==================================================================================
Strictly regulatory, objective legal and compliance reference document for
Crucible Technologies Private Limited, its Statutory Auditor (CA), and CS.

Strict Guidelines Followed:
- ZERO personal names.
- ZERO task assignments or internal role distributions.
- 100% focused on SEBI Regulations: Permissible Activities (CAN DO),
  Statutory Prohibitions (CANNOT DO), Dec 16 2024 Gazette Amendments,
  Capital/Deposit rules, Execution (Reg 22A), Client Segregation (Reg 22),
  Fee Caps, and Compliance Mandates.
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


class StatutoryNumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(StatutoryNumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(StatutoryNumberedCanvas, self).showPage()
        super(StatutoryNumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#5f6a7d"))

        # Running Header
        self.drawString(36, 806, "CRUCIBLE TECHNOLOGIES PRIVATE LIMITED")
        self.setFont("Helvetica", 8)
        self.drawRightString(559, 806, "SEBI (Investment Advisers) Regulatory Framework & Statutory Reference")

        # Header Rule
        self.setStrokeColor(colors.HexColor("#dcdfe6"))
        self.setLineWidth(0.6)
        self.line(36, 798, 559, 798)

        # Footer Rule
        self.line(36, 36, 559, 36)

        # Running Footer
        self.drawString(36, 26, "STATUTORY LEGAL & COMPLIANCE REFERENCE | PREPARED FOR STATUTORY AUDITOR (CA) & CS")
        self.drawRightString(559, 26, f"Page {self._pageNumber} of {page_count}")

        self.restoreState()


def build_ria_statutory_reference_pdf(output_paths):
    CONTENT_WIDTH = 523.0  # 595.27 - 72

    doc = SimpleDocTemplate(
        output_paths[0],
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=50,
        bottomMargin=46
    )

    # Color Palette - Quiet Luxury & Clean Institutional Legal Aesthetic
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
    RED_ALERT = colors.HexColor("#b91c1c")     # Red Warning
    RED_BG = colors.HexColor("#fef2f2")        # Red Soft Tint
    CARD_BG = colors.HexColor("#f8fafc")       # Subtle Card Background

    # Typography Styles
    style_super = ParagraphStyle('Super', fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=ACCENT_GOLD, spaceAfter=2)
    style_title = ParagraphStyle('Title', fontName='Helvetica-Bold', fontSize=16, leading=20, textColor=PRIMARY, spaceAfter=3)
    style_sub = ParagraphStyle('Sub', fontName='Helvetica', fontSize=8.5, leading=12, textColor=TEXT_MUTED, spaceAfter=8)

    style_h1 = ParagraphStyle('H1', fontName='Helvetica-Bold', fontSize=10.5, leading=13.5, textColor=PRIMARY, spaceBefore=6, spaceAfter=3)
    
    style_body = ParagraphStyle('Body', fontName='Helvetica', fontSize=7.6, leading=10.5, textColor=TEXT_BODY, spaceAfter=3)
    style_bullet = ParagraphStyle('Bullet', fontName='Helvetica', fontSize=7.6, leading=10.5, textColor=TEXT_BODY, leftIndent=10, firstLineIndent=-8, spaceAfter=2)

    style_td = ParagraphStyle('TD', fontName='Helvetica', fontSize=7.2, leading=9.5, textColor=TEXT_BODY)
    style_td_bold = ParagraphStyle('TDBold', fontName='Helvetica-Bold', fontSize=7.2, leading=9.5, textColor=TEXT_DARK)
    style_td_head = ParagraphStyle('TDHead', fontName='Helvetica-Bold', fontSize=7.2, leading=9.5, textColor=PRIMARY)

    story = []

    # =========================================================================
    # PAGE 1: PERMISSIBLE VS PROHIBITED ACTIVITIES & 2024 GAZETTE REFORMS
    # =========================================================================
    story.append(Paragraph("CRUCIBLE TECHNOLOGIES PRIVATE LIMITED | STATUTORY LEGAL BRIEF", style_super))
    story.append(Paragraph("SEBI (Investment Advisers) Regulatory Reference & Compliance Matrix", style_title))
    story.append(Paragraph(
        "An objective, statutory compliance reference prepared for the <b>Statutory Auditor (CA), Company Secretary (CS), and Legal Counsel</b>. "
        "Formulated pursuant to SEBI (Investment Advisers) Regulations, 2013 and the Gazetted <b>Second Amendment Regulations (December 16, 2024)</b>.",
        style_sub
    ))

    # Top Metadata Banner
    meta_data = [
        [
            Paragraph("<b>REGULATED ENTITY</b><br/>Crucible Technologies Pvt Ltd", style_td),
            Paragraph("<b>APPLICANT CLASS</b><br/>Non-Individual (Corporate) RIA", style_td),
            Paragraph("<b>SUPERVISORY BODY</b><br/>IAASB (BSE BASL / SEBI)", style_td),
            Paragraph("<b>CAPITAL REGIME</b><br/>Tiered Deposit (Lien to IAASB)", style_td)
        ]
    ]
    t_meta = Table(meta_data, colWidths=[130, 130, 130, 133])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), GOLD_LIGHT),
        ('BOX', (0,0), (-1,-1), 0.8, BORDER_GOLD),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_GOLD),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 5))

    # SECTION 1: PERMISSIBLE VS PROHIBITED ACTIVITIES (CAN DO VS CANNOT DO)
    story.append(Paragraph("1. Statutory Scope of Operations: Permissible vs. Prohibited Activities", style_h1))
    story.append(Paragraph(
        "Under the SEBI (Investment Advisers) Regulations, the operational boundaries of a registered entity are strictly defined by law:",
        style_body
    ))

    scope_data = [
        [
            Paragraph("<b>PERMISSIBLE ACTIVITIES (WHAT A CORPORATE RIA CAN DO)</b>", style_td_head),
            Paragraph("<b>STATUTORY PROHIBITIONS (WHAT AN RIA CANNOT DO)</b>", style_td_head)
        ],
        [
            Paragraph(
                "• <b>Comprehensive Wealth & Investment Advice:</b> Provide advice regarding investing in, purchasing, selling, or dealing in securities and investment products.<br/>"
                "• <b>Direct Advisory Fee Charging:</b> Charge advisory fees under SEBI caps: either up to <b>2.5% p.a. of AUA</b> or up to <b>₹1,25,000 p.a. flat</b> per client family.<br/>"
                "• <b>Non-Discretionary Implementation (Reg 22A):</b> Provide 1-tap execution through direct schemes without handling custody.<br/>"
                "• <b>Unlimited Scale:</b> Corporate entities can onboard unlimited clients across India (not bound by individual 150-client cap).<br/>"
                "• <b>Dual Business at Group Level (Reg 22):</b> A corporate group can operate both Advisory and Distribution, subject to client-level segregation.",
                style_td
            ),
            Paragraph(
                "• <b>NO Discretionary Trading (PMS Prohibition):</b> Cannot trade on behalf of clients without explicit contemporaneous client authorization for each order.<br/>"
                "• <b>NO Custody or Fund Pooling:</b> Cannot hold or touch client cash or securities in any company bank or pool account.<br/>"
                "• <b>NO Commission from Advisory Clients:</b> Cannot receive any brokerage, trail fees, or consideration from AMCs or brokers for advisory clients.<br/>"
                "• <b>NO Assured Returns:</b> Strictly barred from guaranteeing returns, profit-sharing, or performance fees.<br/>"
                "• <b>NO Cross-Selling to Same Client:</b> The same client/family cannot receive both advisory and distribution services.",
                style_td
            )
        ]
    ]
    t_scope = Table(scope_data, colWidths=[261, 262])
    t_scope.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (0,0), EMERALD_BG),
        ('BACKGROUND', (1,0), (1,0), RED_BG),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_scope)
    story.append(Spacer(1, 5))

    # SECTION 2: GAZETTED DEC 16, 2024 AMENDMENTS TABLE
    story.append(Paragraph("2. Gazetted Regulatory Modernization: Dec 16, 2024 Amendments", style_h1))
    story.append(Paragraph(
        "The <i>SEBI (Investment Advisers) (Second Amendment) Regulations, 2024</i> (Gazetted Dec 16, 2024) significantly rationalized corporate advisory requirements:",
        style_body
    ))

    amend_data = [
        [
            Paragraph("<b>Regulatory Dimension</b>", style_td_head),
            Paragraph("<b>Pre-2024 Legacy Framework</b>", style_td_head),
            Paragraph("<b>Current Gazetted Regulation (Dec 2024 Onwards)</b>", style_td_head),
            Paragraph("<b>Statutory Reference / Clarification</b>", style_td_head)
        ],
        [
            Paragraph("<b>Capital Adequacy Mandate</b>", style_td_bold),
            Paragraph("Mandatory ₹50 Lakhs Net Worth locked in company balance sheet.", style_td),
            Paragraph("<b>REPLACED with Tiered Bank Deposit:</b><br/>• Up to 150 clients: <b>₹1,00,000</b><br/>• 151 to 300 clients: <b>₹2,00,000</b><br/>• 301 to 1,000 clients: <b>₹5,00,000</b><br/>• 1,001+ clients: <b>₹10,00,000</b>", style_td),
            Paragraph("Maintained as a fixed deposit with a scheduled bank, lien-marked in favor of <b>IAASB (BSE BASL)</b>. No dead equity lockup.", style_td)
        ],
        [
            Paragraph("<b>Work Experience Mandate</b>", style_td_bold),
            Paragraph("Mandatory 5 years institutional financial experience.", style_td),
            Paragraph("<b>COMPLETELY ELIMINATED</b> for both individual applicants and corporate Principal Officers.", style_td),
            Paragraph("Regulation 7 amended to remove prior experience prerequisite. Certification establishes competence.", style_td)
        ],
        [
            Paragraph("<b>Educational Qualification</b>", style_td_bold),
            Paragraph("Mandatory Post-Graduate degree or CA/CFA qualification.", style_td),
            Paragraph("<b>Relaxed to Graduate / Bachelor's Degree</b> in specified fields (finance, commerce, economics, banking, business).", style_td),
            Paragraph("Standard university graduate degree meets statutory baseline under amended Regulation 7(1).", style_td)
        ],
        [
            Paragraph("<b>Client Scale & Entity Cap</b>", style_td_bold),
            Paragraph("Individual RIAs strictly capped at 150 clients.", style_td),
            Paragraph("Corporate entities have <b>UNLIMITED client capacity</b> across India.", style_td),
            Paragraph("Mandatory conversion rule: Individual RIAs crossing 150 clients must convert to a corporate entity.", style_td)
        ]
    ]
    t_amend = Table(amend_data, colWidths=[105, 115, 155, 148])
    t_amend.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), CARD_BG),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_amend)
    story.append(Spacer(1, 5))

    # SECTION 3: STATUTORY PERSONNEL REQUIREMENTS
    story.append(Paragraph("3. Statutory Corporate Personnel Requirements (Regulation 7 & 20)", style_h1))
    story.append(Paragraph(
        "A Corporate RIA requires specific statutory designations to be formalized in company records:",
        style_body
    ))

    personnel_data = [
        [
            Paragraph("<b>Statutory Role</b>", style_td_head),
            Paragraph("<b>Legal Definition & Responsibilities</b>", style_td_head),
            Paragraph("<b>Mandatory Qualifications & Certifications</b>", style_td_head)
        ],
        [
            Paragraph("<b>Principal Officer (PO)</b>", style_td_bold),
            Paragraph("Designated director responsible for the overall investment advisory operations, fiduciary sign-offs, and compliance.", style_td),
            Paragraph("• Graduate / Bachelor's Degree in finance, commerce, economics, banking, or business.<br/>• <b>NISM Series X-A (Level 1)</b> and <b>NISM Series X-B (Level 2)</b>.", style_td)
        ],
        [
            Paragraph("<b>Persons Associated with Investment Advice (PAIA)</b>", style_td_bold),
            Paragraph("Employees or partners who directly formulate personalized advice or interact with clients to deliver financial plans.", style_td),
            Paragraph("• Graduate / Bachelor's degree in specified disciplines.<br/>• <b>NISM Series X-A & X-B</b> certification.<br/><i>(Pure technical, engineering, and data staff are exempt)</i>.", style_td)
        ],
        [
            Paragraph("<b>Compliance Officer (CO)</b>", style_td_bold),
            Paragraph("Monitors compliance with SEBI Act, regulations, and circulars. Dec 2024 rule permits appointing an <b>Independent Professional</b>.", style_td),
            Paragraph("• Independent practicing Chartered Accountant (ICAI) or Company Secretary (ICSI), OR internal officer with PO statutory undertaking.", style_td)
        ]
    ]
    t_pers = Table(personnel_data, colWidths=[120, 210, 193])
    t_pers.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), CARD_BG),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_pers)

    # =========================================================================
    # PAGE 2: EXECUTION, CONFLICT SEGREGATION, AI MANDATE & CHECKLIST
    # =========================================================================
    story.append(PageBreak())

    story.append(Paragraph("CRUCIBLE TECHNOLOGIES PRIVATE LIMITED | EXECUTION & CONFLICT ARCHITECTURE", style_super))
    story.append(Paragraph("4. Managing Conflict of Interest: Advisory vs. Distribution (Regulation 22)", style_h1))
    story.append(Paragraph(
        "Under SEBI Regulation 22, a corporate entity is legally permitted to run both Advisory and Distribution businesses, but must maintain strict <b>client-level segregation</b>:",
        style_body
    ))

    dual_data = [
        [
            Paragraph("<b>Client Classification</b>", style_td_head),
            Paragraph("<b>Permitted Revenue Model</b>", style_td_head),
            Paragraph("<b>Mandatory Product Architecture</b>", style_td_head),
            Paragraph("<b>SEBI Compliance Firewalls</b>", style_td_head)
        ],
        [
            Paragraph("<b>Pure Advisory Client</b>", style_td_bold),
            Paragraph("Direct Advisory Fee from Client:<br/>• Fixed Cap: Max ₹1,25,000/yr<br/>• AUA Cap: Max 2.5% p.a.", style_td),
            Paragraph("<b>Direct Plans Only</b><br/>• Direct Equity (NSE/BSE)<br/>• Direct Mutual Funds (0% trail)", style_td),
            Paragraph("<b>Zero Commission Mandate:</b> Firm cannot receive any distributor commission, rebate, or broker consideration directly or indirectly.", style_td)
        ],
        [
            Paragraph("<b>Distribution Client</b>", style_td_bold),
            Paragraph("Distribution Commission / Trail fees paid by AMCs.", style_td),
            Paragraph("<b>Regular Plans Only</b>", style_td),
            Paragraph("<b>No Advisory Fees:</b> Cannot charge advisory fees or provide personalized financial plans to this client.", style_td)
        ]
    ]
    t_dual = Table(dual_data, colWidths=[115, 125, 125, 158])
    t_dual.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), CARD_BG),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_dual)
    story.append(Spacer(1, 4))

    story.append(Paragraph(
        "<b>The Direct Advisory Advantage:</b> When operating exclusively with <b>Direct Plans</b>, the entity receives zero distributor commissions. "
        "This completely eliminates conflicts of interest, saves ~1.5% annually in intermediary bleed for the client, and keeps statutory CA/CS compliance audits clean.",
        style_body
    ))
    story.append(Spacer(1, 3))

    # SECTION 5: 1-TAP EXECUTION LEGALITY
    story.append(Paragraph("5. Non-Discretionary 1-Tap Execution Model (Regulation 22A)", style_h1))
    story.append(Paragraph(
        "SEBI Regulation 22A explicitly permits Investment Advisers to offer implementation/execution services under three statutory conditions:",
        style_body
    ))

    story.append(Paragraph("• <b>1. Strictly Non-Discretionary Execution:</b> The client must actively authorize every trade. The entity never holds Power of Attorney (POA) and never places orders without contemporaneous 1-tap client approval.", style_bullet))
    story.append(Paragraph("• <b>2. 100% Direct Demat Custody:</b> Assets remain inside the client's own brokerage accounts (Zerodha, Dhan, Angel One, Upstox) and direct AMC folios. The entity never pools or handles client capital.", style_bullet))
    story.append(Paragraph("• <b>3. Zero Brokerage Consideration:</b> The entity receives ₹0 from stock brokers or AMCs. Execution payloads are dispatched via official broker gateway SDKs (Smallcase Gateway, DhanHQ Basket API, Kite Connect) solely as a convenience tool.", style_bullet))
    story.append(Spacer(1, 4))

    # SECTION 6: SEBI AI DISCLOSURE MANDATE & ZERO-MATH INVARIANT
    story.append(Paragraph("6. Compliance with SEBI AI Mandate & The Zero-Math Invariant", style_h1))
    story.append(Paragraph(
        "Under the December 2024 regulatory circular, SEBI mandates that Investment Advisers <b>must explicitly disclose to clients the extent and manner in which Artificial Intelligence (AI) and automated tools are utilized</b> in providing advice.",
        style_body
    ))

    ai_box_data = [
        [
            Paragraph(
                "<b>STATUTORY AI DISCLOSURE FRAMEWORK:</b><br/>"
                "• <b>Zero-Math Generative AI Policy:</b> Generative AI (LLMs) is strictly restricted to qualitative natural language summarization, document parsing, and financial education. <b>LLMs are technically blocked from performing arithmetic or calculating portfolio weights.</b><br/>"
                "• <b>Deterministic Quantitative Formulation:</b> 100% of risk metrics, factor rankings (Z-scores), integer share rounding, and tax-loss harvesting calculations are executed deterministically via Python numerical solvers (SciPy, CVXPY, NumPy).<br/>"
                "• <b>Cryptographic Audit Trail:</b> Every rebalancing proposal produces an immutable SHA-256 hash linking the client ID, risk suitability profile, and exact mathematical justification, preserved for 5 years per SEBI rules.",
                style_td
            )
        ]
    ]
    t_ai = Table(ai_box_data, colWidths=[CONTENT_WIDTH])
    t_ai.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), EMERALD_BG),
        ('BOX', (0,0), (-1,-1), 0.8, EMERALD),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 7),
        ('RIGHTPADDING', (0,0), (-1,-1), 7),
    ]))
    story.append(t_ai)
    story.append(Spacer(1, 5))

    # SECTION 7: ACTION CHECKLIST FOR CA & CS
    story.append(Paragraph("7. Statutory Action Checklist & Licensing Roadmap for CA & CS", style_h1))
    
    checklist_data = [
        [
            Paragraph("<b>Statutory Milestone</b>", style_td_head),
            Paragraph("<b>Regulatory Authority</b>", style_td_head),
            Paragraph("<b>Statutory Deliverable / Requirement</b>", style_td_head),
            Paragraph("<b>Regulatory Timeline</b>", style_td_head)
        ],
        [
            Paragraph("<b>1. NISM Certifications</b>", style_td_bold),
            Paragraph("NISM / SEBI", style_td),
            Paragraph("Principal Officer clears NISM Series X-A (Level 1) and NISM Series X-B (Level 2).", style_td),
            Paragraph("Passing score: 60%. Valid for 3 years.", style_td)
        ],
        [
            Paragraph("<b>2. Corporate Board Resolution</b>", style_td_bold),
            Paragraph("MCA / Company Records", style_td),
            Paragraph("Board passes formal resolution approving SEBI Corporate RIA application and designating Principal Officer.", style_td),
            Paragraph("Standard statutory format.", style_td)
        ],
        [
            Paragraph("<b>3. IAASB Bank Deposit Setup</b>", style_td_bold),
            Paragraph("IAASB (BSE BASL)", style_td),
            Paragraph("Open ₹1,00,000 Scheduled Bank Fixed Deposit and mark lien in favor of IAASB. Obtain lien certificate.", style_td),
            Paragraph("Replaces former ₹50 Lakh net worth mandate.", style_td)
        ],
        [
            Paragraph("<b>4. Compliance Officer Appointment</b>", style_td_bold),
            Paragraph("SEBI / IAASB", style_td),
            Paragraph("Appoint Independent Professional (Practicing CA/CS) or designate officer with formal compliance undertaking.", style_td),
            Paragraph("Permitted under Dec 2024 SEBI amendments.", style_td)
        ],
        [
            Paragraph("<b>5. SEBI SIAM Portal Submission</b>", style_td_bold),
            Paragraph("SEBI", style_td),
            Paragraph("Submit Form A application on SEBI Intermediaries Portal along with Net Worth certificate, business plan, and algorithm disclosures.", style_td),
            Paragraph("Statutory processing: 6–8 weeks for grant of license.", style_td)
        ]
    ]
    t_check = Table(checklist_data, colWidths=[105, 115, 185, 118])
    t_check.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), CARD_BG),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_check)

    doc.build(story, canvasmaker=StatutoryNumberedCanvas)
    
    # Copy to secondary paths
    for p in output_paths[1:]:
        shutil.copyfile(output_paths[0], p)
    print(f"[SUCCESS] Generated SEBI RIA Statutory Reference PDF at: {output_paths[0]}")


if __name__ == "__main__":
    target_paths = [
        os.path.abspath("Crucible_Technologies_SEBI_Corporate_RIA_Compliance_Blueprint.pdf"),
        os.path.abspath("static/Crucible_Technologies_SEBI_Corporate_RIA_Compliance_Blueprint.pdf")
    ]
    build_ria_statutory_reference_pdf(target_paths)
