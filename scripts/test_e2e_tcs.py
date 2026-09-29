"""
End-to-End Test: Run the Investment Committee on TCS
=====================================================
Uses mock quant data and a realistic (abbreviated) earnings transcript
to test the full pipeline: Triage -> Bull -> Bear -> Forensic -> Judge -> Verify.
"""

import json
import logging
import os
import sys

# Force UTF-8 output on Windows
sys.stdout.reconfigure(encoding="utf-8")

# Configure logging to see the debate flow
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(message)s",
    datefmt="%H:%M:%S",
    stream=sys.stdout,
)

from src.agents.committee_graph import analyze_stock

# =============================================================================
# Mock Quant Data (what the Python factor engine would produce)
# =============================================================================

TCS_QUANT_DATA = {
    "ticker": "TCS",
    "sector": "IT Services",
    "market_cap_cr": 1350000,
    "roce_current": 52.3,
    "roce_5yr_avg": 48.1,
    "debt_to_equity": 0.03,
    "pe_ratio": 29.5,
    "pb_ratio": 13.2,
    "fcf_yield_pct": 3.2,
    "momentum_6m_pct": 8.7,
    "momentum_12m_pct": 15.2,
    "volatility_30d_annualized": 16.3,
    "composite_score": 1.42,
    "composite_rank": 12,
    "regime": "NEUTRAL",
    "promoter_holding_pct": 72.3,
    "promoter_pledge_pct": 0.0,
    "revenue_growth_yoy_pct": 5.2,
    "operating_margin_pct": 24.8,
    "operating_cash_flow_cr": 42500,
    "reported_pat_cr": 38200,
}

# =============================================================================
# Mock Earnings Transcript (abbreviated but realistic)
# =============================================================================

TCS_TRANSCRIPT = """
TCS Q1 FY26 Earnings Conference Call Transcript
Date: July 10, 2025

MANAGEMENT PARTICIPANTS:
- K. Krithivasan, CEO & Managing Director
- Samir Seksaria, Chief Financial Officer
- Milind Lakkad, Chief HR Officer

OPENING REMARKS (K. Krithivasan, CEO):

Good evening, everyone. Thank you for joining us. We are pleased to report our Q1 FY26 results.

Our revenue for the quarter stood at Rs 62,613 crore, representing a growth of 5.2% year-on-year on a constant currency basis. In dollar terms, revenue was $7.49 billion, a sequential growth of 0.6%.

Our operating margin for the quarter came in at 24.8%, an expansion of 40 basis points sequentially, driven by operational efficiencies and our continued focus on automation.

We signed deals worth $8.3 billion in TCV during the quarter, the second highest ever. Our order book continues to be broad-based across geographies and verticals.

Our client metrics remain strong. We added 1 client in the $100 million+ band, bringing the total to 62. Clients in the $50 million+ band increased to 148.

Free cash flow for the quarter was Rs 10,625 crore, which is a conversion of approximately 112% of net income.

We continue to invest in Generative AI capabilities. Our AI.Cloud suite has seen strong traction with over 270 engagements this quarter, up from 190 in the previous quarter. We believe GenAI will be a significant growth driver in FY27 and beyond.

FINANCIAL HIGHLIGHTS (Samir Seksaria, CFO):

Operating cash flow stood at Rs 14,167 crore. Free cash flow conversion remains robust at 112% of net income. Our cash and investments balance is Rs 56,822 crore.

Our Days Sales Outstanding improved to 66 days from 68 days in the previous quarter, reflecting disciplined receivable management.

We recommend an interim dividend of Rs 10 per share. Our attrition rate continued to trend down, reaching 12.3%, the lowest in 3 years.

Headcount was 601,546, a net addition of 5,726 in the quarter, reflecting cautious hiring in line with demand visibility.

ANALYST Q&A:

Analyst (Goldman Sachs): K., can you elaborate on the deal pipeline? Are you seeing any delays in decision-making from large clients?

K. Krithivasan: We are not seeing any meaningful delays in decision-making. In fact, the pipeline is the strongest it has been in the last 4 quarters. The BFSI vertical has shown particular strength, with clients accelerating their cloud transformation programs. However, I want to be transparent -- discretionary spending in the retail vertical remains soft, and we expect this to continue for at least one more quarter.

Analyst (Morgan Stanley): Samir, operating margins expanded this quarter. Is 25%+ sustainable through the year?

Samir Seksaria: We are targeting a 25% operating margin band for the full year. We have levers including pyramid optimization, subcontractor reduction, and automation gains through our TCS Pace framework. That said, wage hikes effective October will create some headwind in Q3.

Analyst (CLSA): Are you seeing any impact from the rupee depreciation on your competitiveness?

K. Krithivasan: The rupee depreciation is a tailwind for us. Every 100 basis point movement in the rupee-dollar rate translates to approximately 40 basis points of margin benefit, all else being equal. However, we do not manage the business for currency; we focus on operational excellence.

Analyst (Jefferies): Can you comment on the competitive landscape in GenAI services? Are you losing deals to Accenture or Infosys in this space?

K. Krithivasan: We are not losing share. In fact, our win rate in AI-related deals has improved to 58% this quarter from 52% last quarter. Our TCS AI.Cloud platform gives us a differentiated proposition. That said, the market is evolving rapidly, and we are investing significantly -- about 2.1% of revenue -- in building AI-native talent and platforms.
"""

# =============================================================================
# Run the Analysis
# =============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("  WEALTHCRUCIBLE -- INVESTMENT COMMITTEE SESSION")
    print("  Stock: TCS (Tata Consultancy Services)")
    print("=" * 70 + "\n")

    result = analyze_stock(
        ticker="TCS",
        quant_data=TCS_QUANT_DATA,
        transcript_text=TCS_TRANSCRIPT,
        announcement_summary="No adverse announcements. Regular quarterly results filing.",
        skip_triage=False,
    )

    # Save full JSON output first (before any print errors)
    os.makedirs("data", exist_ok=True)
    with open("data/tcs_analysis.json", "w", encoding="utf-8") as f:
        json.dump(result.model_dump(), f, indent=2, default=str, ensure_ascii=False)

    print("\n" + "=" * 70)
    print("  FINAL RESULTS")
    print("=" * 70)

    print(f"\n>> Decision: {result.final_decision}")

    if result.triage_result:
        print(f"\n[TRIAGE] {'PASS' if result.passes_triage else 'FAIL'}")
        print(f"   Reason: {result.triage_result.get('reason', 'N/A')}")

    if result.bull_case:
        print(f"\n[BULL] Confidence: {result.bull_case.get('confidence', 'N/A')}")
        print(f"   {result.bull_case.get('bull_thesis_summary', 'N/A')}")

    if result.bear_case:
        print(f"\n[BEAR] Confidence: {result.bear_case.get('confidence', 'N/A')}")
        print(f"   {result.bear_case.get('bear_thesis_summary', 'N/A')}")

    if result.forensic_result:
        print(f"\n[FORENSIC] Severity: {result.forensic_result.get('risk_severity', 'N/A')}")
        print(f"   Labels: {result.forensic_result.get('deception_labels', [])}")

    if result.conviction:
        print(f"\n[JUDGE] CONVICTION SCORE: {result.conviction.get('conviction', 'N/A')}/100")
        print(f"   Target Basket: {result.conviction.get('target_basket', 'N/A')}")
        print(f"   Position Size:  {result.conviction.get('position_size_suggestion_pct', 'N/A')}%")
        print(f"   Rationale:      {result.conviction.get('rationale', 'N/A')}")
        print(f"   Dissent:        {result.conviction.get('dissenting_opinion', 'N/A')}")
        print(f"   Key Risk:       {result.conviction.get('key_risk', 'N/A')}")
        print(f"   Catalyst:       {result.conviction.get('catalyst', 'N/A')}")

    if result.verification_result:
        v = result.verification_result
        if result.all_verified:
            print(f"\n[VERIFY] ALL QUOTES VERIFIED")
        else:
            print(f"\n[VERIFY] QUOTE VERIFICATION FAILED")
            for f_item in v.get("failed_agents", []):
                print(f"   >> {f_item}")

    print("\n" + "=" * 70)
    print(f"Full JSON output saved to: data/tcs_analysis.json")
    print("=" * 70 + "\n")
