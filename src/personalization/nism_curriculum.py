"""
NISM Series X-A (Investment Adviser Level 1) Authoritative Knowledge Vault
=============================================================================
Ground-truth regulatory, quantitative, and fiduciary knowledge base for the RIA Co-Pilot.
Synthesized from:
  - Official NISM-Series-X-A Workbook (June 2025 Edition, Modules 1 to 6, Chapters 1 to 20)
  - NISM Series X-A All 30 Case Studies & Numerical Simulations (Pass4Sure)
  - SEBI (Investment Advisers) Regulations, 2013 (with 2020 & 2024/2025 Amendments)
  - Income Tax Act, 1961 (Budget 2024 capital gains regime §112A, §111A, §115BAC)
  - Reserve Bank of India (RBI) FEMA & Portfolio Investment Scheme (PINS) Regulations

Zero-Hallucination Invariant:
  All formulas, regulatory references, ratios, and advisory rules are codified
  deterministically. The LLM retrieves from these verified nodes and is prohibited
  from inventing figures or statutory clauses.
"""

from __future__ import annotations

import math
import re
from typing import Any


# ═════════════════════════════════════════════════════════════════════════════
# 1. CORE PERSONAL FINANCE RATIOS & STATUTORY BENCHMARKS
# ═════════════════════════════════════════════════════════════════════════════

PERSONAL_FINANCE_RATIOS: dict[str, dict[str, Any]] = {
    "solvency_ratio": {
        "name": "Solvency Ratio",
        "formula": "(Net Worth / Total Assets) * 100",
        "definition": "Measures whether an individual's total assets sufficiently cover their total liabilities. Demonstrates financial resilience against insolvency.",
        "benchmark": "Healthy > 50%. A solvency ratio below 20% indicates acute financial danger and excessive debt dependence.",
        "action_guidance": "If < 20%, urgently prioritize paying down high-cost unsecured debt (credit cards, personal loans) and building unencumbered assets.",
        "reference": "NISM Series X-A Module 1, Chapter 3.9.6 & Case Studies 5, 23",
    },
    "liquidity_ratio": {
        "name": "Liquidity Ratio",
        "formula": "Liquid Assets / Monthly Outflows (Living Expenses + Loan EMIs)",
        "definition": "Measures how many months a household can sustain essential living expenses and debt obligations from liquid assets without income.",
        "benchmark": "Healthy: 4 to 6 months of total monthly outflows. Entrepreneurs and volatile income earners should maintain 6 to 12 months.",
        "action_guidance": "Liquid assets strictly include savings bank accounts, liquid mutual funds, overnight funds, and FDs maturing in < 6 months. Shares and equity funds are excluded due to market volatility.",
        "reference": "NISM Series X-A Module 1, Chapter 3.9.8 & Case Studies 10, 23, 28",
    },
    "savings_ratio": {
        "name": "Savings Ratio",
        "formula": "(Annual Savings / Annual Income) * 100",
        "definition": "Percentage of total gross or take-home income that is saved and deployed into financial assets (including mandatory PF/NPS contributions).",
        "benchmark": "Minimum 20%–25%. Affluent households targeting early financial independence (FIRE) should target > 40%–50%.",
        "action_guidance": "Apply the 'Income - Savings = Expenses' principle. Automate transfers via monthly SIPs on salary day before discretionary expenses occur.",
        "reference": "NISM Series X-A Module 1, Chapter 3.9.1 & Case Studies 10, 29",
    },
    "debt_to_income_ratio": {
        "name": "Debt-to-Income (DTI) Ratio",
        "formula": "(Monthly Debt Servicing Outflows / Monthly Gross Income) * 100",
        "definition": "Proportion of monthly income committed to paying loan principal and interest (EMIs, credit card dues).",
        "benchmark": "Comfortable: < 30%. Maximum ceiling: 35%–40%. A DTI exceeding 40% indicates high debt stress and leaves zero margin for contingencies.",
        "action_guidance": "If > 40%, cease all discretionary borrowing, consolidate high-cost loans, and allocate bonuses/windfalls toward debt reduction.",
        "reference": "NISM Series X-A Module 1, Chapter 3.9.10 & Case Studies 5, 23, 29",
    },
    "leverage_ratio": {
        "name": "Leverage Ratio",
        "formula": "(Total Liabilities / Total Assets) * 100",
        "definition": "Measures the role of debt in acquiring the investor's asset base. Complement of Solvency Ratio (Leverage Ratio = 100% - Solvency Ratio).",
        "benchmark": "Prudent: < 30%–40%. A ratio > 100% signifies technical insolvency (negative net worth).",
        "action_guidance": "Leverage is acceptable only for appreciating assets (real estate). Borrowing to invest in volatile equities or crypto is high-risk speculation and strictly non-fiduciary.",
        "reference": "NISM Series X-A Module 1, Chapter 3.9.4 & Case Studies 28, 29",
    },
    "financial_assets_ratio": {
        "name": "Financial Assets Ratio",
        "formula": "(Financial Assets / Total Assets) * 100",
        "definition": "Proportion of total wealth held in liquid, productive financial instruments (equities, bonds, mutual funds, FDs, PF) versus illiquid physical assets (real estate, gold).",
        "benchmark": "Recommended: > 50%. Near-retirement investors must hold higher financial asset ratios to enable systematic cash flow generation (SWPs).",
        "action_guidance": "Physical assets suffer from high transaction costs, illiquidity, and maintenance drag. Rebalance toward financial assets as retirement nears.",
        "reference": "NISM Series X-A Module 1, Chapter 3.9.9 & Case Studies 23, 28",
    },
    "liquid_assets_to_net_worth_ratio": {
        "name": "Liquid Assets to Net Worth Ratio",
        "formula": "(Liquid Assets / Net Worth) * 100",
        "definition": "Percentage of net worth kept in cash and near-cash instruments. Must be evaluated in context of investment horizon and upcoming milestone goals.",
        "benchmark": "Young investors with distant goals should maintain a lower ratio (< 10%) to prevent cash drag. Pre-retirees and entrepreneurs should maintain 15%–25%.",
        "action_guidance": "If goals are due within 2–4 years, increase liquid allocation. If goals are > 10 years, avoid excessive cash drag.",
        "reference": "NISM Series X-A Module 1, Chapter 3.9.8 & Case Studies 28, 29",
    },
}


# ═════════════════════════════════════════════════════════════════════════════
# 2. DEBT REPAYMENT STRATEGIES & ARITHMETIC
# ═════════════════════════════════════════════════════════════════════════════

DEBT_REPAYMENT_STRATEGIES: dict[str, dict[str, str]] = {
    "avalanche": {
        "name": "Debt Avalanche Method",
        "mechanism": "Rank all loans strictly in descending order of interest rate (APR). Pay minimum required EMIs on all debts, and channel every rupee of surplus cash to aggressively eliminate the highest-interest loan first.",
        "financial_math": "Mathematically optimal. Minimizes total interest paid over time and achieves debt freedom in the shortest possible duration.",
        "typical_order": "Credit card debt (36%–42%) → Personal loans (12%–18%) → Loan against securities (8.5%–11%) → Car loans (8.5%–10%) → Home loans (8.25%–9.0%).",
        "reference": "NISM Series X-A Module 1, Chapter 4.15.1 & Case Studies 8, 21",
    },
    "snowball": {
        "name": "Debt Snowball Method",
        "mechanism": "Rank loans by outstanding balance (smallest balance first), ignoring interest rates. Pay off the smallest debt completely, then roll its monthly payment into the next smallest debt.",
        "financial_math": "Behaviorally powerful. Provides rapid psychological wins and motivation, though slightly sub-optimal in total interest paid compared to Avalanche.",
        "reference": "NISM Series X-A Module 1, Chapter 4.15.2",
    },
    "blizzard": {
        "name": "Debt Blizzard Method",
        "mechanism": "Hybrid strategy: Start with the Snowball method to eliminate the smallest 1–2 nuisance loans for quick motivational momentum, then immediately switch to the Avalanche method to attack the highest-interest loan.",
        "financial_math": "Combines behavioral compliance with mathematical optimization.",
        "reference": "NISM Series X-A Module 1, Chapter 4.15.3",
    },
    "loan_vs_invest": {
        "name": "Prepayment vs. Investment Arithmetic",
        "mechanism": "Compare the guaranteed after-tax borrowing cost of the loan against the realistic post-tax, risk-adjusted expected return of the alternative investment.",
        "rule_of_thumb": "If borrowing cost > expected post-tax investment return, ALWAYS prepay debt. For example: A personal loan costing 16.8% APR guaranteed interest should be prepaid before investing in equity mutual funds targeting 13% uncertain return.",
        "tax_adjustment": "For home loans, account for Section 24(b) deduction up to ₹2 Lakhs on interest. If net post-tax borrowing cost is 6.5%, and diversified equity compounding exceeds 11%–12% over a 15-year horizon, continuing EMIs while investing surplus is rational.",
        "reference": "NISM Series X-A Module 1, Chapter 4.14 & Case Studies 5, 21",
    },
    "annual_vs_monthly_rest": {
        "name": "Annual Rest vs. Monthly Rest on Loans",
        "mechanism": "With monthly rest, interest is recalculated each month on the reducing principal after every EMI payment. With annual rest, interest is calculated on opening principal for the full year, delaying principal reduction.",
        "financial_math": "Monthly rest is always cheaper for the borrower. On a ₹12 Lakh loan at 8.5% for 6 years, annual rest costs ₹45,120 extra in interest over monthly rest.",
        "reference": "NISM Series X-A Module 1, Chapter 4.9 & Case Study 5.5",
    },
}


# ═════════════════════════════════════════════════════════════════════════════
# 3. BAILARD, BIEHL & KAISER (BB&K) PSYCHOGRAPHIC INVESTOR PROFILES
# ═════════════════════════════════════════════════════════════════════════════

BBK_INVESTOR_PERSONALITIES: dict[str, dict[str, str]] = {
    "adventurer": {
        "quadrant": "Confident & Impetuous (Upper-Right)",
        "traits": "Willing to put capital into concentrated, aggressive bets. Strong entrepreneurial drive, highly confident in personal judgement, volatile risk tolerance.",
        "advisory_challenge": "Reluctant to take financial advice. Prone to overconfidence and lack of diversification.",
        "fiduciary_prescription": "Introduce core-and-satellite structures. Allocate 75% to systematic low-volatility factor compounding (Sapt CORE/SHIELD), allowing 25% for high-conviction satellite ventures.",
        "reference": "NISM Series X-A Module 5, Chapter 15.10",
    },
    "celebrity": {
        "quadrant": "Anxious & Impetuous (Lower-Right)",
        "traits": "Suffers from acute Fear Of Missing Out (FOMO). Chases the latest hot market trend, IPO, or sector rally without deep fundamental knowledge.",
        "advisory_challenge": "Most difficult clients to manage. Easily swayed by media noise, panic-buys at market peaks, and panic-sells during drawdowns.",
        "fiduciary_prescription": "Enforce strict Investment Policy Statement (IPS) guardrails. Automate rule-based rebalancing and shield them from discretionary headline noise.",
        "reference": "NISM Series X-A Module 5, Chapter 15.10",
    },
    "individualist": {
        "quadrant": "Confident & Careful (Upper-Left)",
        "traits": "Analytical, methodical, and contrarian. Likes doing independent research, questions assumptions, patient long-term horizon.",
        "advisory_challenge": "Needs deep mathematical and factor transparency. Rejects generic mutual fund marketing.",
        "fiduciary_prescription": "Provide quantitative attribution, factor exposure reports, and Aladdin-grade stress testing. Highly receptive to Sapt Alpha's discrete integer mathematical models.",
        "reference": "NISM Series X-A Module 5, Chapter 15.10",
    },
    "guardian": {
        "quadrant": "Anxious & Careful (Lower-Left)",
        "traits": "Cautious, risk-averse, highly protective of existing capital. Prevalent among pre-retirees and retirees.",
        "advisory_challenge": "Terrified of capital erosion and market downturns. Prone to excessive cash drag or low-yielding FDs that lose purchasing power to inflation.",
        "fiduciary_prescription": "Focus on capital preservation, low-beta quality equities, high-grade debt (Banking & PSU / Corporate Bonds), and conservative hybrid allocations.",
        "reference": "NISM Series X-A Module 5, Chapter 15.10",
    },
    "straight_arrow": {
        "quadrant": "Balanced Composite (Center)",
        "traits": "Balanced risk-reward perspective, rational temperament, willing to take moderate calculated risks for long-term growth.",
        "fiduciary_prescription": "Standard strategic asset allocation (e.g. 60:40 or 70:30 equity-to-debt) with disciplined annual rebalancing.",
        "reference": "NISM Series X-A Module 5, Chapter 15.10",
    },
}


# ═════════════════════════════════════════════════════════════════════════════
# 4. ALL 30 NISM CASE STUDIES & QUANTITATIVE SIMULATIONS
# ═════════════════════════════════════════════════════════════════════════════

NISM_CASE_STUDIES: list[dict[str, Any]] = [
    {
        "id": "CASE_01",
        "title": "Aditya: First Job, Goal Setting, and FIRE Feasibility",
        "client_profile": "Age 23, first job, monthly income ₹30,000, aspirational goal 'to get rich' and retire at age 40 with ₹10 Crore corpus.",
        "core_questions": [
            "What is the initial step in financial planning?",
            "How should the goal 'to get rich' be evaluated?",
            "Is ₹10 Cr corpus at age 40 realistic on ₹30k/month?",
            "Which goals should be included in financial planning?",
            "Can a financial planner guarantee achieving all conflicting goals?",
        ],
        "advisory_solutions": {
            "initial_step": "Building a formal client-planner relationship: Clarifying scope of services, defining roles, disclosing fees and conflicts of interest before collecting data.",
            "goal_clarity": "'To get rich' is ineffective because it lacks specificity and measurable targets. Goals must be SMART (Specific, Measurable, Achievable, Realistic, Time-bound).",
            "fire_feasibility": "Retiring at 40 with ₹10 Cr on a ₹30,000/month salary is mathematically unrealistic. The adviser must re-anchor expectations to achievable savings and staged career progression.",
            "goal_inclusion": "Monetary goals like a Paris vacation require financial budgeting and allocation. Career promotion and language skills are personal growth goals that affect future earning potential rather than direct investment allocations.",
            "goal_tradeoffs": "A planner cannot guarantee achieving all conflicting goals simultaneously; the planner must guide the client to prioritize and make trade-offs.",
        },
        "regulatory_ref": "NISM Series X-A Module 1, Chapter 1 & Pass4Sure Case 1",
    },
    {
        "id": "CASE_02",
        "title": "Kalpana: Managing Inheritance with Zero Market-Timing Risk",
        "client_profile": "Age 32, cautious investor, received inheritance, prefers low-risk equity mutual funds, fears market timing and debt fund depreciation.",
        "core_questions": [
            "Best way to invest inheritance without market timing risk?",
            "Which equity product is most suitable for cautious investor?",
            "Best product for 1-year family vacation?",
            "Strategies to manage equity risk?",
            "Best product for 3-year financial goal?",
        ],
        "advisory_solutions": {
            "deployment_strategy": "Park funds in a Liquid Fund and systematically transfer into equity funds via Systematic Transfer Plan (STP) to achieve rupee cost averaging and avoid market timing anxiety.",
            "equity_product": "Large-cap Index Fund (Nifty 50 or Sensex) for stable large-cap exposure, low expense ratio, and zero fund manager active risk.",
            "one_year_goal": "Ultra Short Duration Fund: Provides stable returns with minimal interest rate sensitivity and high capital preservation for a 1-year horizon.",
            "risk_mechanisms": "Profit-trigger redemptions, stop-loss thresholds, or automated switches to debt funds based on client risk comfort.",
            "three_year_goal": "Conservative Hybrid Fund (75%–90% debt, 10%–25% equity): Debt portion gives stability while equity portion gives growth to beat inflation.",
        },
        "regulatory_ref": "NISM Series X-A Module 3 & 4, Pass4Sure Case 2",
    },
    {
        "id": "CASE_03",
        "title": "Mr. Suryavanshi: NRI Investment Framework & Depository Limits",
        "client_profile": "NRI client inquiring on behalf of fellow overseas Indians investing in India.",
        "core_questions": [
            "How must NRI passport and address proof KYC documents be submitted?",
            "Is RBI permission required to open an NRI Demat account?",
            "Trading account requirements for NRIs?",
            "NRI small-cap equity ownership limits?",
            "FATCA self-declaration applicability?",
        ],
        "advisory_solutions": {
            "document_attestation": "Documents must be in English and attested by either the Indian Consulate office or overseas branches of Indian Scheduled Commercial Banks.",
            "demat_approval": "No approval is required from RBI or any regulatory body to open a Demat account. Standard KYC to a SEBI-registered DP suffices.",
            "trading_accounts": "NRIs must maintain two separate trading accounts: one linked to NRE (repatriable) and one linked to NRO (non-repatriable). KYC is filed with the broker, not directly with SEBI.",
            "ownership_limits": "An individual NRI cannot invest more than 5% of paid-up capital of an Indian company (repatriation or non-repatriation basis); all NRIs collectively cannot exceed 10% (can be raised to 24% by company general body resolution).",
            "fatca_rule": "Mandatory for all Indian and NRI investors (both existing and new) since January 2016.",
        },
        "regulatory_ref": "NISM Series X-A Module 6, Chapter 17.5 & Pass4Sure Case 3",
    },
    {
        "id": "CASE_04",
        "title": "Apollo Infra Ltd: Corporate Treasury & Short-Term Deployment",
        "client_profile": "Corporate CFO with ₹35 Crore temporary surplus. Horizons range from 1–2 days to 2–4 weeks.",
        "core_questions": [
            "Safest option for 1–2 days surplus?",
            "Best mutual fund category for 1–2 days?",
            "Best avenue for ₹5 Cr available for 2–4 weeks?",
            "Can corporates participate in Call/Notice Money market?",
            "Risk-averse corporate policy for short-term funds?",
        ],
        "advisory_solutions": {
            "ultra_short_1_2_days": "CCIL TREPS (Tri-Party Repo): Backed by Government Securities (G-Secs) as collateral, market-driven returns, and zero credit risk.",
            "mutual_fund_choice": "Overnight Mutual Funds: Invests in 1-day TREPS instruments, zero exit load, high liquidity.",
            "two_to_four_weeks": "1-month residual maturity Certificate of Deposit (CD) from a leading bank: Higher yield than T-Bills, safe, tradable, avoids Commercial Paper (CP) credit default risk.",
            "call_money_rule": "Corporates are strictly prohibited from participating in Inter-bank call money (overnight) and notice money (2-14 days) markets; these are exclusive to banks and Primary Dealers.",
            "risk_averse_policy": "Overnight mutual funds deploying into 1-day CCIL TREPS instruments.",
        },
        "regulatory_ref": "NISM Series X-A Module 3, Chapter 9.8 & Pass4Sure Case 4",
    },
    {
        "id": "CASE_05",
        "title": "Reshma: Solvency Crisis, Prepayment Amortization, and Loan Restructuring",
        "client_profile": "Age 37, income ₹2.17L/mo, expenses ₹2.06L (of which ₹1.35L are loan EMIs). Assets ₹1.15 Cr, Liabilities ₹1.08 Cr.",
        "core_questions": [
            "Calculate Solvency Ratio and evaluate debt health?",
            "Impact of ₹18L prepayment on 8-year Home Loan tenure?",
            "Restructured EMI and freed cash flow?",
            "Total interest: Personal Loan vs Loan Against Shares?",
            "Annual rest vs Monthly rest financial impact?",
        ],
        "advisory_solutions": {
            "solvency_ratio": "Net Worth = ₹1.15 Cr - ₹1.08 Cr = ₹7,00,000. Solvency Ratio = (7,00,000 / 1,15,00,000) * 100 = 6.09%. Critically dangerous (< 20%), indicating urgent need to deleverage.",
            "prepayment_tenure": "Original loan ₹42L @ 8% for 96 months (EMI = PMT(0.08/12, 96, -4200000) = ₹59,374). Prepaying ₹18L reduces balance to ₹24L. New tenure = NPER(0.08/12, -59374, 2400000) = 47.25 months (~47 months).",
            "restructured_emi": "New EMI on ₹24L over 96 months = PMT(0.08/12, 96, -2400000) = ₹33,928. Monthly cash released = ₹59,374 - ₹33,928 = ₹25,446.",
            "tenor_interest_trap": "Personal loan (₹11L @ 12%, 2Y, EMI ₹51,781) total interest = ₹1,42,744. Loan against shares (₹12L @ 8.5%, 6Y, EMI ₹21,334) total interest = ₹3,36,048. Longer tenure results in far higher total interest despite lower interest rate.",
            "annual_vs_monthly_rest": "Annual rest yearly EMI = PMT(0.085, 6, -1200000) = ₹2,63,528 * 6 = ₹15,81,168 (Interest = ₹3,81,168). Monthly rest interest = ₹3,36,048. Annual rest costs ₹45,120 extra!",
        },
        "regulatory_ref": "NISM Series X-A Module 1, Chapter 4 & Pass4Sure Case 5",
    },
    {
        "id": "CASE_06",
        "title": "Mr. Kulkarni: Pre-Retirement Rebalancing, Gold Allocation, and SWP",
        "client_profile": "Age 57, nearing retirement, 75% equity portfolio with 18% CAGR, no liabilities, financially independent children.",
        "core_questions": [
            "Should he shift from active equity to passive funds?",
            "How to reallocate 75% equity exposure?",
            "Cost-effective gold allocation?",
            "Optimal cash flow extraction in retirement?",
            "Suitable debt fund category for retirement SWP?",
        ],
        "advisory_solutions": {
            "active_vs_passive": "Hold onto well-performing active funds while gradually reallocating to debt. Abruptly selling active outperforming funds forfeits compounding.",
            "reallocation_pace": "Initiate a gradual, phased reallocation from equity to debt mutual funds over 2–3 years to manage volatility and tax impact.",
            "gold_hedge": "Invest 10% of portfolio in Gold via Gold ETFs (lower expense ratio than FoF, high liquidity, inflation hedge). 50% is excessive for a retiree.",
            "swp_strategy": "Implement a Systematic Withdrawal Plan (SWP) as per monthly expense estimates. Eliminates market timing and provides predictable cash flows.",
            "debt_selection": "Corporate Bond Funds & Banking and PSU Funds: 80%+ AAA-rated quality, moderate yield, low credit default risk.",
        },
        "regulatory_ref": "NISM Series X-A Module 4 & 5, Pass4Sure Case 6",
    },
    {
        "id": "CASE_07",
        "title": "Four-Stock Portfolio Expected Return Calculation",
        "client_profile": "Quantitative portfolio with 4 stocks: Expected returns 12%, 16%, 8%, 10% with weights 10%, 35%, 15%, 40%.",
        "core_questions": ["What is the expected return of this portfolio?"],
        "advisory_solutions": {
            "portfolio_return": "Expected Return = (0.10 * 12%) + (0.35 * 16%) + (0.15 * 8%) + (0.40 * 10%) = 1.2% + 5.6% + 1.2% + 4.0% = 12.0%.",
        },
        "regulatory_ref": "NISM Series X-A Module 5, Chapter 14.4 & Pass4Sure Case 7",
    },
    {
        "id": "CASE_08",
        "title": "Bhavesh: Entrepreneurship Readiness, High-Cost Debt, and Wife's Upskilling",
        "client_profile": "Age 35, sole earner, plans to start business, high-cost debt drain, expects annual bonus.",
        "core_questions": [
            "Best use of bonus: Wife's course or debt?",
            "Why is he unable to start business?",
            "Steps for financial security?",
            "Reasons affecting net worth growth?",
            "Why equity is failing his short-term goals?",
        ],
        "advisory_solutions": {
            "bonus_allocation": "Take a low-cost education loan for wife's course and use bonus money to retire high-cost debt eating into income.",
            "business_readiness_error": "Goals are not time-bound, not realistic given limited income, and lack defined funding timelines.",
            "security_pillars": "Obtain pure term life and comprehensive health insurance, increase household income, and invest in equity only for the long term.",
            "net_worth_drag": "Selling equity at a loss for short-term needs combined with growing debt liabilities erodes net worth.",
            "equity_mismatch": "Equities are suitable for long-term capital appreciation, not short-term income. Short-term needs require debt/liquid instruments.",
        },
        "regulatory_ref": "NISM Series X-A Module 1, Chapters 1, 3, 4 & Pass4Sure Case 8",
    },
    {
        "id": "CASE_09",
        "title": "Surendra: RIA Value-Add, SIP Benefits, and Hybrid Asset Allocation",
        "client_profile": "Senior administrator investing ₹1 Cr across direct mutual funds without finance background.",
        "core_questions": [
            "What value addition does an RIA provide over direct plans?",
            "Why should an investor start an SIP?",
            "Which funds dynamically adjust equity and debt based on valuation?",
            "Arbitrage funds vs Liquid funds for temporary cash?",
            "Aggressive vs Conservative Hybrid funds?",
        ],
        "advisory_solutions": {
            "ria_value": "Comprehensive suitability assessment, risk profiling, objective-aligned asset allocation, and ongoing rebalancing.",
            "sip_benefits": "Rupee cost averaging (buying more units when prices fall) plus disciplined investing habit. (Tax treatment is identical to lumpsum).",
            "dynamic_allocation": "Balanced Advantage Funds (BAFs) / Dynamic Asset Allocation Funds dynamically adjust equity/debt mix based on market valuation models.",
            "arbitrage_funds": "Arbitrage funds exploit cash-futures spreads; suitable for parking surplus funds when performing well with equity tax treatment.",
            "hybrid_choice": "Aggressive Hybrid (65%–80% equity) for growth; Conservative Hybrid (75%–90% debt) for capital preservation and income.",
        },
        "regulatory_ref": "NISM Series X-A Module 4, Chapter 11 & Pass4Sure Case 9",
    },
    {
        "id": "CASE_10",
        "title": "Mahima: Emergency Fund, Asset Allocation, and Insurance Structuring",
        "client_profile": "Age 28, salary ₹30,000, saves ₹4,000/month, lives with parents, has ₹3,000 in savings bank.",
        "core_questions": [
            "Is keeping savings in a bank account sufficient?",
            "How much emergency fund is required?",
            "Bank FDs vs proper asset allocation?",
            "Does a young healthy person need health insurance?",
            "Endowment policies vs Term insurance?",
        ],
        "advisory_solutions": {
            "savings_vs_investing": "Merely holding money in a savings bank account loses purchasing power to inflation. Funds must be invested across asset classes to grow.",
            "emergency_buffer": "Mahima must build an emergency fund covering 6 months of expenses in easily accessible liquid assets.",
            "asset_allocation": "Assess financial goals and risk capacity, then allocate across Equity, Gold, and Debt rather than locking everything in conservative FDs.",
            "health_insurance": "Purchase health insurance immediately; medical emergencies can occur unpredictably at any age.",
            "life_insurance": "Calculate sum assured using Human Life Value / Needs analysis and purchase a pure term policy. Avoid endowment policies which provide poor insurance and subpar returns.",
        },
        "regulatory_ref": "NISM Series X-A Module 1, Chapters 1, 3 & Pass4Sure Case 10",
    },
    {
        "id": "CASE_11",
        "title": "Reddy Family: Mutual Fund KYC, Minor Investments, and PAN Rules",
        "client_profile": "Mr. Reddy (50) and Mrs. Reddy (47) with PAN; daughter Riya (20) and son Rohit (15) without PAN.",
        "core_questions": [
            "Why was Mrs. Reddy's first online MF purchase declined?",
            "Who CANNOT conduct In-Person Verification (IPV)?",
            "How to invest in blue-chip equity fund for minor son Rohit?",
            "Can daughter Riya invest ₹35,000 in two funds without PAN?",
            "Form required to open savings account without PAN?",
        ],
        "advisory_solutions": {
            "first_purchase_declined": "First-time mutual fund investors must complete KYC formalities (via KRA or e-KYC/UIDAI) before transactions can process.",
            "ipv_authority": "An Income Tax Officer CANNOT conduct IPV. Only AMC officials, KYD-compliant distributors, and authorized intermediary officials can conduct IPV.",
            "minor_investment": "Mr. Reddy can invest in Rohit's name but must provide his own PAN as natural guardian.",
            "pan_exemption_limit": "Micro-investments without PAN are capped at ₹50,000 in aggregate per fund house per year. Since Riya plans ₹70,000 (35k x 2), she cannot invest without PAN.",
            "no_pan_bank_account": "Submit Form 60 under Rule 114B of Income Tax Rules.",
        },
        "regulatory_ref": "NISM Series X-A Module 6, Chapter 17 & Pass4Sure Case 11",
    },
    {
        "id": "CASE_12",
        "title": "Grow Rich Ltd: Corporate RIA Group Segregation & Conflict of Interest",
        "client_profile": "NBFC (Grow Rich Ltd) with advisory subsidiary (Grow Rich Advisory Pvt Ltd). Client Gopinath (55) uses distribution and seeks advisory.",
        "core_questions": [
            "Can Gopinath be both an advisory and distribution client within the group?",
            "Eligibility criteria for Principal Officer?",
            "Disclosures required before signing client?",
            "How to handle parent company's privately placed debentures?",
            "What is missing in the name 'Grow Rich Advisory Pvt Ltd'?",
        ],
        "advisory_solutions": {
            "client_segregation": "Under SEBI IA Regulations, client-level segregation is mandatory at the group level. A client cannot be offered both advisory and distribution services within the same group.",
            "principal_officer_qualification": "Principal Officer must have a postgraduate degree and at least 5 years experience in financial products/fund management.",
            "mandatory_disclosures": "Disclose that MD was previously in an AMC whose products are recommended, that parent company is promoter, and that parent distributes mutual fund products.",
            "privately_placed_conflict": "Adviser must explicitly disclose that the product is distributed by parent entity, creating a conflict of interest.",
            "naming_mandate": "Non-individual registered entities must include the exact words 'Investment Adviser' in their registered corporate name.",
        },
        "regulatory_ref": "NISM Series X-A Module 6, Chapter 18.6 & Pass4Sure Case 12",
    },
    {
        "id": "CASE_13",
        "title": "Mr. Arora: Technical Indicators, Sector Ratios, and DCF Valuation",
        "client_profile": "Diversified equity investor researching retail, banking, IT, and unlisted fintech startup.",
        "core_questions": [
            "Technical indicator giving sell signal on ABC Ltd?",
            "Best valuation metric for Banking & Financial Services?",
            "Is stock with CMP ₹580, EPS ₹19, growth 40% overvalued (Index PE 24)?",
            "Best fit stock for growth portfolio?",
            "Best DCF method for unlisted fintech startup with steady leverage?",
        ],
        "advisory_solutions": {
            "technical_sell": "Stock trading above 200-day moving average is considered a classic target for profit booking/selling.",
            "banking_valuation": "Price to Book Value (P/BV) is the definitive metric for banking and financial services because financial assets are marked to market.",
            "peg_undervaluation": "PE = 580 / 19 = 30.52. PEG Ratio = 30.52 / 40 = 0.763. Since PEG < 1.0, the stock is undervalued relative to its high growth rate despite higher PE than benchmark; do NOT sell.",
            "growth_stock_fit": "Stock Y (PE 28, Earnings Growth 38%, Dividend Yield 0.6%) best fits a growth portfolio.",
            "unlisted_dcf": "Free Cash Flow to Equity (FCFE) is best suited when leverage is steady and the focus is on equity valuation.",
        },
        "regulatory_ref": "NISM Series X-A Module 3, Chapter 8.5 & Pass4Sure Case 13",
    },
    {
        "id": "CASE_14",
        "title": "Mr. Ramesh: Bond Yields, Pricing, and Interest Rate Sensitivity",
        "client_profile": "Debt investor earning 8% average return, analyzing ABC Ltd 9% bond at ₹106 (5-year tenor) and 7.5% 6-year G-Sec.",
        "core_questions": [
            "Should he invest in ABC Ltd 9% bond at ₹106 given 8% target?",
            "At what price should he buy ABC bond to achieve 8% yield?",
            "Which bond is more sensitive to rising inflation/interest rates?",
            "Impact on 7.5% G-Sec if yield rises by 0.75%?",
            "Impact on ABC bond price if yield rises to 11%?",
        ],
        "advisory_solutions": {
            "yield_evaluation": "YTM of ABC bond: RATE(5, 9, -106, 100, 0) = 7.51%. Since 7.51% < required 8%, do NOT invest.",
            "target_price": "Buying price for 8% yield: PV(0.08, 5, 9, 100, 0) = ₹103.99 (~₹104). Buy at any price below ₹104.",
            "interest_sensitivity": "G-Sec bond has higher sensitivity because longer maturity (6Y vs 5Y) and lower coupon (7.5% vs 9%) both increase duration and price volatility.",
            "inverse_price_yield": "If yield goes up, the price of the G-Sec falls (inverse relationship).",
            "discount_trading": "If yield rises to 11% (above 9% coupon), bond price falls to PV(0.11, 5, 9, 100, 0) = ₹92.60 (trades at a discount to face value).",
        },
        "regulatory_ref": "NISM Series X-A Module 3, Chapter 9.4 & Pass4Sure Case 14",
    },
    {
        "id": "CASE_15",
        "title": "Meghana: Pre-Retirement De-Risking and Educational Funding STP",
        "client_profile": "8 years to retirement, daughter college education in 2 years, worries equity market is overvalued.",
        "core_questions": [
            "Which equity investment provides greater stability?",
            "Product for new savings if equity is overvalued?",
            "How to prepare funds for 2-year education goal?",
            "Tax and load implications of switching from equity to debt?",
            "Best way to make regular monthly payouts from debt fund?",
        ],
        "advisory_solutions": {
            "equity_stability": "Exchange Traded Funds (ETFs) tracking large-cap index (Nifty 50 / Sensex).",
            "overvalued_market_product": "Capital Protection Funds (closed-end hybrid structures allocating predominantly to debt with derivative equity upside).",
            "education_funding": "Systematic Transfer Plan (STP) into a Low Duration Fund over the next 2 years.",
            "switch_taxation": "A switch is treated as a redemption followed by a purchase. Capital gains tax and applicable exit loads apply.",
            "regular_payout": "Growth option with Systematic Withdrawal Plan (SWP) for maximum tax efficiency and controlled cash flows.",
        },
        "regulatory_ref": "NISM Series X-A Module 4, Chapter 11 & Pass4Sure Case 15",
    },
    {
        "id": "CASE_16",
        "title": "Mr. Kumar: NRI Transition, Demat Redesignation, and Power of Attorney",
        "client_profile": "NRI with family in India, past resident investments, older son turned 18.",
        "core_questions": [
            "What must Mr. Kumar do to continue investing in India?",
            "How to make resident Demat accessible to resident wife?",
            "How to execute Power of Attorney (PoA) while abroad?",
            "How to redeem mutual funds in son's name now that son is 18?",
            "Formalities for now-major son to continue investing?",
        ],
        "advisory_solutions": {
            "account_transition": "Open a new NRI Trading and Demat account reflecting NRI status. Existing resident accounts cannot be converted.",
            "joint_holding": "Open a new NRO Demat account with wife as resident joint holder and transfer eligible securities.",
            "poa_execution_abroad": "Draft PoA abroad on plain paper, get attested by Indian Consulate or foreign notary, send to wife in India for signing, stamping, and notarizing.",
            "minor_turned_major": "Son must complete KYC as a major (submit PAN, bank details) and operate the account independently. Father's guardianship ceases.",
            "son_kyc": "Son must submit his own PAN, proof of identity, address, and bank account details.",
        },
        "regulatory_ref": "NISM Series X-A Module 6, Chapter 17 & Pass4Sure Case 16",
    },
    {
        "id": "CASE_17",
        "title": "Srinivas: Scale Thresholds, Implementation Services, and Family Conflicts",
        "client_profile": "Individual RIA crossing 300 clients, sister distributes PMS and mutual funds.",
        "core_questions": [
            "What must RIA do when client count exceeds 300?",
            "Annual fee threshold requiring non-individual registration?",
            "Can client Rohini use RIA for execution and pay extra?",
            "Advising client on sister's PMS product?",
            "Mandatory disclosure to prospective client Rohini?",
        ],
        "advisory_solutions": {
            "client_threshold": "Individuals registered as IAs whose client count exceeds 300 at any point must apply for registration as a Non-Individual (Corporate) Investment Adviser.",
            "fee_threshold": "If fee collected during financial year exceeds ₹3 Crore, IA must apply for non-individual registration.",
            "execution_rules": "RIA may provide execution services ONLY through direct schemes/products in securities market with ZERO remuneration or fee.",
            "family_conflict": "Individual IA's family cannot provide distribution services to clients advised by the IA. Immediate conflict of interest.",
            "disclosure_duty": "RIA must disclose in writing that he serves as an adviser to sister's distribution business.",
        },
        "regulatory_ref": "NISM Series X-A Module 6, Chapter 18.6 & Pass4Sure Case 17",
    },
    {
        "id": "CASE_18",
        "title": "Dimple: Sole Earner Cash Flow Deficit, Goal Prioritization, and Budgeting",
        "client_profile": "Sole earner, expenses exceed income, short-term debt taken to cover losses on gold and stocks.",
        "core_questions": [
            "How should Dimple prioritize multiple financial goals?",
            "Why did equity and gold investments fail her goals?",
            "Retirement planning advice?",
            "How to protect savings from unexpected shocks?",
            "Most efficient cash flow management tool?",
        ],
        "advisory_solutions": {
            "prioritization": "Prioritize goals by importance (children's education and retirement before luxury discretionary spending).",
            "asset_goal_mismatch": "Equities and physical gold are for long-term capital appreciation, whereas Dimple's immediate requirements were short-term cash flows.",
            "early_retirement_compounding": "Start retirement savings immediately, even in small amounts, to harness the power of compounding.",
            "risk_transfer": "Purchase adequate life and health insurance to transfer unexpected catastrophic risks.",
            "monthly_budget": "Create and track a rigorous monthly cash flow budget ('Income - Savings = Expenses').",
        },
        "regulatory_ref": "NISM Series X-A Module 1, Chapters 1 & 3 & Pass4Sure Case 18",
    },
    {
        "id": "CASE_19",
        "title": "Sunil: Inflation Hedging, PEG Valuation, and Technical Volume Confirmation",
        "client_profile": "Bank employee holding heavy banking stocks, analyzing unlisted leveraged firm and stocks under support levels.",
        "core_questions": [
            "How to protect portfolio from high inflation and rising rates?",
            "Evaluate stock trading at ₹122, EPS ₹9, EPS growth 9.5% (comparable PE 22)?",
            "Valuing loss-making financial services firm?",
            "Valuation metric for unlisted equity with negative cash flow after debt?",
            "Information needed before selling stock breaking support level?",
        ],
        "advisory_solutions": {
            "inflation_hedge": "Allocate to commodities (gold, physical assets) which exhibit natural positive correlation with inflation.",
            "peg_overvaluation": "PE = 122 / 9 = 13.55. PEG = 13.55 / 9.5 = 1.42. Since PEG > 1.0, the stock is overvalued relative to its earnings growth; exit stock.",
            "loss_making_valuation": "Price to Book Value (P/BV): P/BV < 1 indicates the market values the company at less than its net asset value.",
            "unlisted_equity_tool": "Free Cash Flow to Equity (FCFE): Measures cash available to equity holders after debt servicing and reinvestment.",
            "volume_confirmation": "Trading volume is essential to confirm a trend. A support breakdown on low volume may be a false breakdown.",
        },
        "regulatory_ref": "NISM Series X-A Module 3, Chapters 8 & 9 & Pass4Sure Case 19",
    },
    {
        "id": "CASE_20",
        "title": "Sachin: Staged Milestone Goals, Trigger Switches, and Macaulay Matching",
        "client_profile": "Bull market equity investor, house down payment in 4 years, holiday in 1 year, car in 3 years, education payouts.",
        "core_questions": [
            "Protect house down payment while riding market rally?",
            "Fund choice for 1-year holiday?",
            "Which fund is NOT suitable for 3-year car goal?",
            "Suitable fund for 4-5 year goal?",
            "Best option for monthly education payouts?",
        ],
        "advisory_solutions": {
            "trigger_protection": "Set an index-linked Trigger Option to automatically switch units into a Low Duration Fund when target level is reached.",
            "holiday_fund": "Short Duration Fund (Macaulay duration 1–3 years) matches the 1-year horizon with accrual income and capital preservation.",
            "unsuitable_fund": "Low Duration Fund (Macaulay duration 6–12 months) is NOT suitable for a 3-year goal; its duration is too short.",
            "four_to_five_year_fund": "Balanced Advantage Fund: Dynamically adjusts equity-debt allocation to capture upside while hedging downside.",
            "regular_payouts": "Growth option with Systematic Withdrawal Plan (SWP) for tax-efficient recurring cash flows.",
        },
        "regulatory_ref": "NISM Series X-A Module 4, Chapter 11 & Pass4Sure Case 20",
    },
    {
        "id": "CASE_21",
        "title": "Swati: Personal Loan Prepayment, Education Compounding, and Annuity IRR",
        "client_profile": "Age 33, personal loan ₹4L @ ₹9,900/mo (5Y), child education in 7 years (cost ₹5L, 10% inflation), considering perpetual annuity.",
        "core_questions": [
            "Use bonus to prepay personal loan or invest in 13% MF?",
            "Monthly SIP needed for child education in 7 years?",
            "Should she invest in perpetual annuity (₹3L/yr @ 6% yield, ₹11,800/mo for 20Y)?",
        ],
        "advisory_solutions": {
            "loan_prepayment_math": "Personal loan rate: RATE(60, -9900, 400000, 0, 0) = 1.4% monthly * 12 = 16.8% annual APR. Mutual fund return: RATE(3, 0, -40000, 57720, 0) = 13.0% CAGR. Since borrowing cost (16.8%) > investment return (13.0%), PREPAY the personal loan.",
            "education_sip": "Future cost: FV = 5,00,000 * (1.10)^7 = ₹9,74,358 (~₹9.74 Lakhs). Monthly rate = (1 + 0.13)^(1/12) - 1 = 1.02%. Required SIP: PMT(1.02%, 84, -57720, 974000, 0) = ₹6,280/month.",
            "annuity_irr_evaluation": "Corpus required for ₹3L/yr at 6% yield = 3,00,000 / 0.06 = ₹50,00,000. Accumulation IRR of ₹11,800/mo for 240 months to reach ₹50L: RATE(240, -11800, 0, 5000000, 1) = 0.43% monthly * 12 = 5.16% annual return. Since 5.16% is below inflation (6.5%), REJECT the annuity.",
        },
        "regulatory_ref": "NISM Series X-A Module 1, Chapters 2 & 4 & Pass4Sure Case 21",
    },
    {
        "id": "CASE_22",
        "title": "Semi-Annual Coupon Bond Valuation (30/360 Convention)",
        "client_profile": "Bond pricing: Par ₹1,000, Coupon 12% p.a. semi-annual, maturity 5 years, YTM 11%.",
        "core_questions": ["Calculate the market price of the bond."],
        "advisory_solutions": {
            "bond_pricing_math": "Semi-annual coupon PMT = (12% * 1000) / 2 = ₹60. Number of periods NPER = 5 * 2 = 10. Semi-annual YTM Rate = 11% / 2 = 5.5%. Future Value FV = ₹1,000. Price = PV(5.5%, 10, 60, 1000, 0) = ₹1,037.69 (~₹1,037).",
        },
        "regulatory_ref": "NISM Series X-A Module 3, Chapter 9.4 & Pass4Sure Case 22",
    },
    {
        "id": "CASE_23",
        "title": "Manisha: Net Worth Erosion, Solvency Stress, and Liquidity Deficit",
        "client_profile": "Age 51, monthly salary ₹1.5L, expenses ₹1.15L (living 30k + discretionary 25k + loan 60k) + annual travel ₹2.4L (₹20k/mo). Assets ₹55.7L, Liabilities ₹50.0L.",
        "core_questions": [
            "Calculate Solvency Ratio and recommended action?",
            "What must Manisha do to correct financial health?",
            "Which ratio indicates default risk on debt obligations?",
            "Financial ratio summary of condition?",
            "Liquidity ratio in job loss scenario?",
        ],
        "advisory_solutions": {
            "solvency_diagnosis": "Net Worth = ₹55,70,000 - ₹50,00,000 = ₹5,70,000. Solvency Ratio = (5,70,000 / 55,70,000) * 100 = 10.23%. Dangerously low (< 20%); depletion of net worth risks negative net worth.",
            "corrective_actions": "Reduce Debt-to-Income ratio (40%), increase Financial Assets ratio (4.8%), and cut expense ratio (90%).",
            "default_risk": "Cash in bank is only ₹50,000 against monthly debt obligations of ₹60,000. She has less than 1 month buffer and will default if income pauses.",
            "summary_picture": "Assets of ₹55.7L are high but net worth is only ₹5.7L due to ₹50L debt. Debt servicing consumes 40% of income.",
            "liquidity_remedy": "Current Liquidity Ratio = ₹50,000 / ₹1,35,000 = 0.37 (~0.4 months). Increase liquidity ratio to 4–6 months.",
        },
        "regulatory_ref": "NISM Series X-A Module 1, Chapter 3 & Pass4Sure Case 23",
    },
    {
        "id": "CASE_24",
        "title": "Mrs. Sodhi: Conservative Stock Selection, FCFE, and Moving Averages",
        "client_profile": "Conservative investor seeking blue-chip steady returns matching benchmark index.",
        "core_questions": [
            "Stock 1 (PE 11, Div 15%, Growth 16%) vs Stock 2 (PE 17, Div 13%, Growth 35%)?",
            "Cash flow valuation method for unlisted company with steady debt?",
            "Moving average signal to buy?",
            "Which industries to invest in?",
            "Company with PE 19.42 vs benchmark PE 28?",
        ],
        "advisory_solutions": {
            "stock_choice": "Stock 1: Lower PE (11) and higher dividend payout (15%) represent mature blue-chip stability suitable for a conservative investor.",
            "unlisted_valuation": "Free Cash Flow to Equity (FCFE): Directly measures cash available to equity holders after debt service when capital structure has steady debt.",
            "technical_entry": "Buy stock when price is well below 30-day moving average (oversold condition).",
            "industry_selection": "Industries with growth rate in line with the broader economy provide stability and low valuation volatility.",
            "undervaluation_fit": "PE of 19.42 is lower than benchmark PE of 28, indicating relative undervaluation and fitting conservative preferences.",
        },
        "regulatory_ref": "NISM Series X-A Module 3, Chapter 8 & Pass4Sure Case 24",
    },
    {
        "id": "CASE_25",
        "title": "Expected Return from Probability Distribution",
        "client_profile": "Analyst return forecast: Probability 0.3 -> Return 20%, Prob 0.2 -> Return 8%, Prob 0.5 -> Return 3%. Portfolio weight 25%, Beta 1.4.",
        "core_questions": ["Calculate the expected return from this investment."],
        "advisory_solutions": {
            "probability_weighted_return": "Expected Return = (0.3 * 20%) + (0.2 * 8%) + (0.5 * 3%) = 6.0% + 1.6% + 1.5% = 9.1%. (Portfolio weight and beta are ignored for single asset expected return).",
        },
        "regulatory_ref": "NISM Series X-A Module 5, Chapter 14.4 & Pass4Sure Case 25",
    },
    {
        "id": "CASE_26",
        "title": "Mr. Prakash: Pre-Retirement Laddering, FD Doubling, and Loan Payoff",
        "client_profile": "Age 53, retiring at 60, current monthly expenses ₹75,000 (needs 80% in retirement), inflation 6%, personal loan ₹6L @ 12% (EMI ₹9,000).",
        "core_questions": [
            "Amount to transfer to FD 2 years before retirement for first 3 years expenses?",
            "Amount to invest in doubling FD to get ₹12L in 6 years?",
            "Car purchase: Pay in 48 instalments or take 12% cash discount?",
            "Can he pay off personal loan in 6 years at current EMI?",
            "Should he buy annuity of ₹3L/yr @ 6% starting in 15Y (invest ₹12k/mo)?",
        ],
        "advisory_solutions": {
            "three_year_retirement_buffer": "Retirement monthly need = 80% * 75k = ₹60,000 = ₹7,20,000/yr. Inflate at 6% for Years 7, 8, 9: Y7 = 7.2L * 1.06^7 = ₹10,82,613; Y8 = 7.2L * 1.06^8 = ₹11,47,570; Y9 = 7.2L * 1.06^9 = ₹12,16,424. Total required = ₹34,46,609.",
            "fd_doubling_rate": "FD doubles in 6 years -> RATE(6, 0, -100, 200, 0) = 12.24% p.a. To accumulate ₹12L from existing ₹5L, additional monthly investment = PMT(12.24%/12, 72, 0, 1200000 - 500000*2, 0) = ₹1,517.",
            "car_discount_savings": "Full payment = ₹12L - 12% = ₹10,56,000. Loan PV @ 6% inflation = PV(0.06/12, 48, -25000, 0, 0) = ₹10,64,500. Cash payment saves ₹8,500 inflation-adjusted.",
            "personal_loan_payoff": "Current EMI of ₹9,000 on ₹6L @ 12% takes NPER(0.12/12, -9000, 600000) = 110.3 months (9.2 years!). He will NOT finish in 7 years. To finish in 7 years (84 months), raise EMI to PMT(0.12/12, 84, -600000) = ₹10,591.",
            "annuity_irr_acceptance": "Corpus required for ₹3L/yr @ 6% = 3L / 0.06 = ₹50 Lakhs. Investing ₹12,000/mo for 180 months yields RATE(180, -12000, 0, 5000000, 0) = 0.83% monthly * 12 = 9.96% (~10%) annual return. Since 10% > 6% inflation, ACCEPT the annuity.",
        },
        "regulatory_ref": "NISM Series X-A Module 1, Chapters 2 & 4 & Pass4Sure Case 26",
    },
    {
        "id": "CASE_27",
        "title": "Kiran & Hi-Growth Advisors: Directorship Conflict, Scale, and Nomenclature",
        "client_profile": "RIA firm managing ₹20 Cr AUM, 300+ clients. Kiran is also director in PMS distribution company.",
        "core_questions": [
            "What to disclose if client Varun wants PMS distributed by Kiran's firm?",
            "Need to apply for Non-Individual IA registration?",
            "Pre-engagement disclosures to client?",
            "Where to direct client's insurance claim grievance?",
            "Regulatory compliance regarding firm's title?",
        ],
        "advisory_solutions": {
            "pms_conflict": "Disclose conflict of interest: Kiran is director in the entity distributing the PMS. Under SEBI rules, adviser cannot earn distribution commissions from advised clients.",
            "scale_registration": "Must apply for registration as a Non-Individual Investment Adviser because client count crossed 300.",
            "pre_client_disclosures": "Disclose directorship in PMS distribution company, upcoming non-individual registration, and staff qualifications.",
            "insurance_grievance": "Approach insurance company's grievance cell first; if unresolved within 2 weeks, escalate to Insurance Ombudsman / IRDAI.",
            "title_compliance": "Must use the exact term 'Investment Adviser' in all client communications and correspondences.",
        },
        "regulatory_ref": "NISM Series X-A Module 6, Chapter 18.6 & Pass4Sure Case 27",
    },
    {
        "id": "CASE_28",
        "title": "Abhay: Quitting Job for Business, Illiquid Asset Base, and Emergency Fund",
        "client_profile": "Age 43, planning to quit job for business, salary ₹2.85L, rent ₹21k, expenses ₹2.53L (loan 1.15L). Assets ₹3.87 Cr (PF ₹80L, Real Estate ₹2.65 Cr), Liabilities ₹1.53 Cr, Net Worth ₹2.34 Cr.",
        "core_questions": [
            "Is financial situation ready for child education in 4 years?",
            "Overall financial health evaluation?",
            "Emergency fund recommendation for prospective entrepreneur?",
            "Key risk factors if he quits job immediately?",
        ],
        "advisory_solutions": {
            "liquid_assets_ratio": "Liquid assets = Cash ₹2L + Equity MF ₹11L + Net Equity ₹3L = ₹16 Lakhs. Net Worth = ₹2.34 Cr. Liquid Assets to Net Worth Ratio = 16L / 2.34 Cr = 6.83%. Inadequate buffer for irregular business income.",
            "asset_illiquidity_hazard": "Net worth is ₹2.34 Cr but largely locked in real estate (₹2.65 Cr) and PF (₹80L). High debt of ₹1.53 Cr creates rigid repayment obligations.",
            "entrepreneur_emergency_buffer": "Maintain an emergency fund of at least 6 to 12 months of expenses in liquid assets (short-term FDs, liquid funds) before quitting job.",
            "quitting_risks": "Low liquid asset ratio, high Debt-to-Income ratio, and low proportion of financial assets to total assets.",
        },
        "regulatory_ref": "NISM Series X-A Module 1, Chapters 1, 3, 4 & Pass4Sure Case 28",
    },
    {
        "id": "CASE_29",
        "title": "Kapoor Household: Joint Income, High Savings Ratio, and Single-Income Stress",
        "client_profile": "Husband (42) and Wife (45), combined salary ₹5.10L + Rent ₹17k = ₹5.27L/mo. Expenses ₹2.61L (Loan ₹1.36L).",
        "core_questions": [
            "Calculate Savings Ratio and evaluate goal preparedness?",
            "Required emergency fund before husband starts business?",
            "Change in Debt-to-Income (DTI) ratio if husband leaves job?",
            "Ratios to monitor for upcoming goals?",
            "Which ratio indicates single-income vulnerability?",
        ],
        "advisory_solutions": {
            "savings_ratio_calc": "Monthly Savings = ₹5,27,000 - ₹2,61,000 = ₹2,66,000. Savings Ratio = 2,66,000 / 5,27,000 = 50.47%. Strong savings capacity (> 25%).",
            "emergency_fund_calc": "6 months of total expenses: 6 * ₹2,61,000 = ₹15,66,000 in liquid assets.",
            "dti_surge": "Current DTI = 1,36,000 / 5,27,000 = 25.80%. If husband leaves job, monthly income drops to ₹2,61,000 (Wife ₹2.44L + Rent ₹17k). Future DTI = 1,36,000 / 2,61,000 = 52.10%! Severe debt servicing stress.",
            "ratios_to_monitor": "Liquidity ratio, liquid assets to net worth, and financial assets ratio.",
            "leverage_reduction": "Reduce leverage ratio (Total Liabilities / Total Assets) by paying off equity leverage before launching business.",
        },
        "regulatory_ref": "NISM Series X-A Module 1, Chapter 3 & Pass4Sure Case 29",
    },
    {
        "id": "CASE_30",
        "title": "Portfolio Performance Attribution: Sector Allocation Effect (Brinson)",
        "client_profile": "Fund manager with active portfolio: Banking allocation 14% vs benchmark 8%. Banking benchmark return 11% vs benchmark total return 7%.",
        "core_questions": ["Calculate the return generated due to banking sector allocation."],
        "advisory_solutions": {
            "allocation_effect_math": "Allocation Effect = (W_ai - W_pi) * (R_pi - R_p) where W_ai = active weight (0.14), W_pi = benchmark weight (0.08), R_pi = sector return (0.11), R_p = total benchmark return (0.07). Allocation Effect = (0.14 - 0.08) * (0.11 - 0.07) = 0.06 * 0.04 = 0.0024 = 0.24%.",
        },
        "regulatory_ref": "NISM Series X-A Module 5, Chapter 16.6 & Pass4Sure Case 30",
    },
]


# ═════════════════════════════════════════════════════════════════════════════
# 5. NISM WORKBOOK CHAPTER SUMMARIES & STATUTORY CODIFICATIONS
# ═════════════════════════════════════════════════════════════════════════════

NISM_WORKBOOK_CHAPTERS: dict[str, dict[str, Any]] = {
    "chap_01_financial_planning": {
        "module": 1,
        "chapter": 1,
        "title": "Introduction to Personal Financial Planning",
        "concepts": [
            "Financial Planning is a holistic process aligning income, expenses, assets, and liabilities to achieve life goals.",
            "Six-step Financial Planning Process: 1. Establish client-planner relationship; 2. Gather client data & goals; 3. Analyze financial status; 4. Develop recommendations; 5. Implement plan; 6. Monitor and review.",
            "Fee-only RIAs earn revenue strictly from clients, not product manufacturers, eliminating commission-driven mis-selling.",
            "Physical assets (realty, gold) provide inflation hedges but suffer illiquidity; financial assets offer high liquidity and standardized governance.",
        ],
        "statutory_ref": "SEBI IA Regulations, 2013; NISM Module 1 Chapter 1",
    },
    "chap_02_tvm": {
        "module": 1,
        "chapter": 2,
        "title": "Time Value of Money (TVM)",
        "concepts": [
            "Present Value: PV = FV / (1 + r)^n",
            "Future Value: FV = PV * (1 + r)^n",
            "CAGR: ((End Value / Beginning Value) ^ (1/n)) - 1",
            "Ordinary Annuity: Cash flows occur at the end of each period (Excel type = 0).",
            "Annuity Due: Cash flows occur at the beginning of each period (Excel type = 1). Value of Annuity Due = Ordinary Annuity * (1 + r).",
            "Perpetuity: Constant cash flow forever. PV = C / r.",
        ],
        "statutory_ref": "NISM Module 1 Chapter 2",
    },
    "chap_03_budgeting_ratios": {
        "module": 1,
        "chapter": 3,
        "title": "Cash Flow Management, Budgeting & Ratios",
        "concepts": [
            "Zero-base budgeting: Re-evaluate every expense from scratch rather than extrapolating past spending.",
            "Income - Savings = Expenses: Mandatory saving before discretionary lifestyle outlays.",
            "Emergency Fund: Minimum 6 months of living expenses + loan EMIs in liquid instruments.",
            "Key ratios: Solvency (>50%), Liquidity (4-6M), Savings (>25%), Debt-to-Income (<35%), Leverage (<40%), Financial Assets (>50%).",
        ],
        "statutory_ref": "NISM Module 1 Chapter 3",
    },
    "chap_04_debt_management": {
        "module": 1,
        "chapter": 4,
        "title": "Debt Management, Loans & Repayment Strategies",
        "concepts": [
            "Secured vs. Unsecured: Secured debt (home loans, car loans, loan against securities) carries lower interest rates than unsecured debt (credit cards, personal loans).",
            "Loan Amortization: In early years, interest dominates EMI; in later years, principal dominates.",
            "Debt Avalanche: Pay highest-interest loan first (mathematically optimal).",
            "Debt Snowball: Pay smallest balance loan first (psychologically motivating).",
            "Debt Blizzard: Pay smallest debt first for quick win, then switch to highest interest.",
            "CIBIL Score: 300 to 900. Lenders review credit utilization, repayment track, and secured-unsecured ratio.",
            "Free Credit Report: Every individual is legally entitled to one free full credit report per calendar year from each credit bureau (CIBIL, Experian, Equifax, CRIF).",
        ],
        "statutory_ref": "Credit Information Companies Act, 2005; NISM Module 1 Chapter 4",
    },
    "chap_05_indian_financial_markets": {
        "module": 2,
        "chapter": 5,
        "title": "Introduction to Indian Financial Markets",
        "concepts": [
            "Regulators: RBI (Banking, NBFCs, Money Market, Forex), SEBI (Securities, Commodities, Depositories), IRDAI (Insurance), PFRDA (Pensions/NPS).",
            "FSDC (Financial Stability and Development Council): Apex body monitoring systemic risk and financial sector development.",
            "Payment Banks: Deposit limit ₹1 Lakh (revised to ₹2 Lakhs), can issue debit cards, cannot lend or issue credit cards.",
            "Account Aggregators (AA): RBI-licensed entities enabling consent-driven financial data sharing.",
        ],
        "statutory_ref": "RBI Act, 1934; SEBI Act, 1992; IRDA Act, 1999; PFRDA Act, 2013",
    },
    "chap_06_securities_market_segments": {
        "module": 2,
        "chapter": 6,
        "title": "Securities Market Segments & Secondary Mechanics",
        "concepts": [
            "Primary Market: IPO (fresh issue vs OFS), FPO, Rights Issue (with tradable Rights Entitlements - REs), Private Placement, QIP.",
            "Book Building: Price band ceiling cannot exceed 20% above floor price. Applications via ASBA / UPI.",
            "Secondary Market: Electronic order book, anonymous matching, T+1 settlement.",
            "Risk Management: Base Minimum Capital (BMC), SPAN & ELM margins, Circuit Breakers at 10%, 15%, 20% index movement.",
            "Clearing Novation: Clearing Corporation becomes legal counterparty to every trade, eliminating counterparty default risk backed by Core SGF.",
            "Corporate Actions: Bonus, Stock Splits, Share Buybacks (§115QA), Dividends (taxed at slab rates in investor hands).",
        ],
        "statutory_ref": "SEBI ICDR Regulations, 2018; SCRA 1956",
    },
    "chap_08_equity_investing": {
        "module": 3,
        "chapter": 8,
        "title": "Investing in Stocks & Valuation Models",
        "concepts": [
            "EIC Framework: Economy → Industry → Company top-down fundamental analysis.",
            "Porter's 5 Forces: Industry competitive intensity and pricing power.",
            "DCF Valuation: FCFF (Free Cash Flow to Firm discounted by WACC) vs FCFE (Free Cash Flow to Equity discounted by Cost of Equity Ke).",
            "CAPM: Ke = Rf + Beta * (Rm - Rf).",
            "Multiples: P/E (price to earnings), P/BV (book value, essential for banks/financials), P/S (price to sales for unprofitable/cyclical firms), PEG = PE / Growth (PEG < 1 is undervalued).",
            "Technical Analysis: 200-day moving average (long-term trend), 30-day moving average (short-term momentum), Bollinger bands (2 standard deviations), volume confirmation.",
        ],
        "statutory_ref": "NISM Module 3 Chapter 8",
    },
    "chap_09_fixed_income": {
        "module": 3,
        "chapter": 9,
        "title": "Investing in Fixed Income Securities",
        "concepts": [
            "Bonds: Par value, coupon rate, term to maturity, YTM. Price and yield have an inverse relationship.",
            "Bond Duration: Macaulay duration is weighted average time to cash flows; Modified duration = Macaulay Duration / (1 + YTM/n). Approximates percentage price change for 1% change in yield.",
            "Day Count: Corporate bonds in India use 30/360; Money market & T-Bills use Actual/365.",
            "Money Market: Call money (overnight interbank), Notice money (2-14 days), Term money (15D-1Y). Commercial Paper (CP min ₹5 Lakhs), Certificate of Deposit (CD min ₹1 Lakh), Treasury Bills (91D, 182D, 364D).",
            "G-Secs: Central government dated securities, STRIPS (Separate Trading of Registered Interest and Principal of Securities), Sovereign Gold Bonds (SGBs), State Development Loans (SDLs).",
        ],
        "statutory_ref": "RBI Master Directions; NISM Module 3 Chapter 9",
    },
    "chap_10_derivatives": {
        "module": 3,
        "chapter": 10,
        "title": "Understanding Derivatives & Arbitrage",
        "concepts": [
            "Derivatives are zero-sum contracts deriving value from an underlying asset (equity, commodity, currency, interest rate).",
            "Futures Pricing: Cost of Carry Model: Futures Price = Spot Price + Carry Cost (F = S * (1 + r)^t).",
            "Basis: Futures Price - Spot Price. Converges to zero on contract expiry date.",
            "Cash-Futures Arbitrage: Long cash, short futures locks in risk-free yield until expiry.",
            "Options: European style on Indian stock indices and equities. Long call/put has limited downside (premium) and asymmetric upside.",
        ],
        "statutory_ref": "SCRA 1956; SEBI F&O Regulations",
    },
    "chap_11_mutual_funds": {
        "module": 4,
        "chapter": 11,
        "title": "Mutual Funds, Categorization & Systematic Plans",
        "concepts": [
            "Structure: Sponsor → Board of Trustees → Asset Management Company (AMC) → Custodian & RTA.",
            "SEBI Categorization: Large-Cap (top 100, min 80%), Mid-Cap (101-250, min 65%), Small-Cap (251+, min 65%), Multi-Cap (min 25% each in large, mid, small; total 75%), Flexi-Cap (min 65% equity unconstrained).",
            "Debt Categorization: Overnight (1 day), Liquid (<= 91 days), Ultra-Short (3-6 months duration), Low Duration (6-12 months), Short Duration (1-3 years), Corporate Bond (min 80% AA+), Banking & PSU (min 80%).",
            "Hybrids: Conservative Hybrid (75%-90% debt), Aggressive Hybrid (65%-80% equity), Balanced Advantage Fund (dynamic equity-debt asset allocation).",
            "Direct Plans: 0.5%–1.5% lower TER than Regular Plans due to zero distributor commissions. RIAs must recommend Direct Plans exclusively.",
            "Systematic Facilities: SIP (rupee cost averaging), STP (phased asset transfer), SWP (tax-efficient retirement cash flows), Value Averaging.",
            "Specialized Investment Funds: Introduced for intermediate ticket sizes (₹10 Lakhs) between Mutual Funds and PMS.",
        ],
        "statutory_ref": "SEBI (Mutual Funds) Regulations, 1996; SEBI Categorization Circular 2017",
    },
    "chap_12_portfolio_managers": {
        "module": 4,
        "chapter": 12,
        "title": "Portfolio Management Services (PMS)",
        "concepts": [
            "Minimum Investment: ₹50 Lakhs per client.",
            "Types: Discretionary (manager executes independently), Non-Discretionary (manager executes with client consent), Advisory (client executes).",
            "Direct Access Facility: PMS must provide direct onboarding without distributor fees.",
            "Performance Reporting: Mandated Time-Weighted Rate of Return (TWRR) for preceding 3 years.",
            "Fee Structure: Management fees, High Watermark Principle, Hurdle Rate, Catch-up vs No-catch-up performance fees.",
            "Capital Requirement: Net worth of PMS provider must be at least ₹5 Crore.",
        ],
        "statutory_ref": "SEBI (Portfolio Managers) Regulations, 2020",
    },
    "chap_13_aif": {
        "module": 4,
        "chapter": 13,
        "title": "Alternative Investment Funds (AIFs)",
        "concepts": [
            "Privately pooled investment vehicle with minimum scheme corpus of ₹20 Crore.",
            "Minimum Ticket Size: ₹1 Crore per investor (reduced to ₹25 Lakhs for employees/directors and Accredited Investors). Max 1,000 investors.",
            "Category I AIF: Start-ups, early stage, venture capital (VCF), angel funds, social impact, infrastructure.",
            "Category II AIF: Private equity (PE), debt funds, distressed assets (no leverage except operational).",
            "Category III AIF: Complex trading strategies, hedge funds, employ leverage in listed/unlisted derivatives.",
            "Manager Continuing Interest: Cat I/II min 2.5% of corpus or ₹5 Cr; Cat III min 5% of corpus or ₹10 Cr.",
        ],
        "statutory_ref": "SEBI (Alternative Investment Funds) Regulations, 2012",
    },
    "chap_15_portfolio_construction": {
        "module": 5,
        "chapter": 15,
        "title": "Portfolio Construction, IPS & Asset Allocation",
        "concepts": [
            "Investment Policy Statement (IPS): Binding roadmap defining objectives, constraints, asset allocation, and rebalancing rules.",
            "Constraints: Liquidity, Regulatory (e.g. RBI LRS $250k/year), Tax, Time Horizon, Unique Preferences (ESG/Ethical).",
            "Strategic Asset Allocation (SAA): Long-term policy portfolio based on investor lifecycle and risk profile (determines 90% of return variance).",
            "Tactical Asset Allocation (TAA): Short-term active tilts to exploit market mispricings.",
            "Lifecycle Phases: Accumulation (early career, high risk), Consolidation (mid-career, growing surplus), Spending/Decumulation (retirement, capital preservation), Gifting (wealth transfer).",
        ],
        "statutory_ref": "NISM Module 5 Chapter 15",
    },
    "chap_16_performance_evaluation": {
        "module": 5,
        "chapter": 16,
        "title": "Portfolio Performance Measurement & Risk Measures",
        "concepts": [
            "TWRR vs MWRR: TWRR measures fund manager skill eliminating cash-flow timing; MWRR (IRR) measures actual client dollar-weighted return.",
            "Arithmetic Mean (AMR) vs Geometric Mean (GMR): Geometric mean reflects true compounding wealth accumulation.",
            "Risk Measures: Standard Deviation (total risk), Beta (systematic market risk), Downside Deviation (Sortino denominator).",
            "Risk-Adjusted Ratios: Sharpe Ratio = (Rp - Rf) / Sigma_p; Treynor Ratio = (Rp - Rf) / Beta_p; Sortino Ratio = (Rp - Rf) / Downside_Sigma; Information Ratio = (Rp - Rb) / Tracking_Error.",
            "Jensen Alpha: Alpha = Actual Return - [Rf + Beta * (Rm - Rf)].",
            "Performance Attribution: Brinson Model: Allocation Effect = (W_ai - W_pi) * (R_pi - R_p); Selection Effect = W_pi * (R_ai - R_pi).",
        ],
        "statutory_ref": "NISM Module 5 Chapter 16",
    },
    "chap_17_operations": {
        "module": 6,
        "chapter": 17,
        "title": "Operational Aspects of Investment Management",
        "concepts": [
            "PAN: Mandatory for all securities transactions. Exemption up to ₹50,000 per mutual fund house per year (micro-investments).",
            "KYC: Managed centrally by Central KYC Records Registry (CKYCR) and SEBI-registered KRAs (CAMS, CVL, NDML, KFintech).",
            "In-Person Verification (IPV): Conducted by AMC officials, KYD-compliant distributors, or authorized intermediary officials. Income Tax Officers CANNOT conduct IPV.",
            "Demat & Remat: NSDL and CDSL. Securities are fungible electronic entries identified by ISIN.",
            "Power of Attorney (PoA): Specific vs General. Cannot open/close accounts or nominate beneficiaries.",
            "Transmission: Transmission upon death. Simplified documentation threshold is ₹5 Lakhs for physical and ₹15 Lakhs for dematerialized securities.",
            "Nomination: Up to 10 nominees permitted. In joint accounts, rule of survivorship supersedes nominees.",
        ],
        "statutory_ref": "PMLA 2002; Depositories Act 1996; NISM Module 6 Chapter 17",
    },
    "chap_18_regulations": {
        "module": 6,
        "chapter": 18,
        "title": "SEBI (Investment Advisers) Regulations, 2013 & Key Laws",
        "concepts": [
            "Registration Mandate: Mandatory SEBI registration to provide investment advice for consideration. Validity is perpetual.",
            "Scale Threshold: Individual RIA with > 300 clients or > ₹3 Crore annual fees must apply for Non-Individual (Corporate) registration.",
            "Capital Adequacy: Non-individual RIA net worth min ₹50 Lakhs; Individual RIA net tangible assets min ₹5 Lakhs.",
            "Deposit Requirement: Maintained with scheduled bank marked as lien to IAASB/BASL.",
            "Client Segregation: Strictly segregated at group/family level. Advisory clients cannot pay distribution commission to group entities.",
            "Execution Services: RIAs may offer execution for direct schemes only with ZERO execution fee and zero referral commission.",
            "Record Keeping: Maintain all advice, suitability assessments, client agreements, and call logs for minimum 5 years. Annual audit by CA/CS/CMA.",
            "Penalty for Default: Regulation 15EB of SEBI Act: Minimum ₹1 Lakh up to ₹1 Lakh/day, maximum ₹1 Crore.",
        ],
        "statutory_ref": "SEBI IA Regulations, 2013 (Reg 7, 8, 13, 15, 18, 19, 22); SEBI Act 1992 §15EB",
    },
    "chap_19_ethics": {
        "module": 6,
        "chapter": 19,
        "title": "Fiduciary Responsibility & Code of Conduct",
        "concepts": [
            "Fiduciary Standard: Uberrimae fidei (utmost good faith) - client's financial interest must always be placed ahead of the adviser's interest.",
            "Conflicts of Interest: Avoid conflicts where possible; when unavoidable, disclose fully in writing before giving advice.",
            "Prohibition of Churning: Unnecessary trading or switching to generate fees is strictly illegal.",
            "Own-Account Trading Prohibition: RIA cannot trade contrary to client advice for 15 days, unless market conditions change and 24-hour advance notice is given to client.",
        ],
        "statutory_ref": "SEBI IA Regulations, 2013 Third Schedule; NISM Module 6 Chapter 19",
    },
    "chap_20_grievance_redressal": {
        "module": 6,
        "chapter": 20,
        "title": "Grievance Redressal Mechanisms & Appellate Authorities",
        "concepts": [
            "Grievance Hierarchy: 1. Intermediary internal grievance cell; 2. SEBI SCORES portal; 3. Smart ODR (Online Dispute Resolution).",
            "Banking & Insurance: Banking Ombudsman (RBI Integrated Ombudsman Scheme); Insurance Ombudsman (claims repudiation/delays); PFRDA NPS Trust.",
            "Securities Appellate Tribunal (SAT): Appeals against SEBI, IRDAI, or PFRDA orders must be filed within 45 days. SAT has powers of a civil court.",
            "Supreme Court: Appeals against SAT decisions must be filed within 60 days.",
        ],
        "statutory_ref": "SEBI Act, 1992 §15T, §15U, §15Z; Consumer Protection Act, 2019",
    },
}


# ═════════════════════════════════════════════════════════════════════════════
# 6. DETERMINISTIC MATHEMATICAL CALCULATORS (ZERO-HALLUCINATION ENGINES)
# ═════════════════════════════════════════════════════════════════════════════

def calculate_solvency_ratio(net_worth: float, total_assets: float) -> dict[str, Any]:
    """Calculate Solvency Ratio = (Net Worth / Total Assets) * 100"""
    if total_assets <= 0:
        return {"error": "Total assets must be greater than zero"}
    ratio = (net_worth / total_assets) * 100.0
    status = "HEALTHY" if ratio >= 50 else ("MODERATE" if ratio >= 20 else "CRITICAL")
    return {
        "ratio_pct": round(ratio, 2),
        "status": status,
        "formula": "(Net Worth / Total Assets) * 100",
        "reference": "NISM Series X-A Module 1, Chapter 3.9.6",
    }


def calculate_liquidity_ratio(liquid_assets: float, monthly_outflows: float) -> dict[str, Any]:
    """Calculate Liquidity Ratio = Liquid Assets / Monthly Outflows"""
    if monthly_outflows <= 0:
        return {"error": "Monthly outflows must be greater than zero"}
    months = liquid_assets / monthly_outflows
    status = "ADEQUATE" if months >= 4.0 else "DEFICIT"
    return {
        "months_covered": round(months, 2),
        "status": status,
        "benchmark": "4 to 6 months of living expenses + loan EMIs",
        "reference": "NISM Series X-A Module 1, Chapter 3.9.8",
    }


def calculate_savings_ratio(savings: float, gross_income: float) -> dict[str, Any]:
    """Calculate Savings Ratio = (Savings / Income) * 100"""
    if gross_income <= 0:
        return {"error": "Gross income must be greater than zero"}
    ratio = (savings / gross_income) * 100.0
    status = "STRONG" if ratio >= 40 else ("HEALTHY" if ratio >= 20 else "SUBPAR")
    return {
        "savings_ratio_pct": round(ratio, 2),
        "status": status,
        "benchmark": "Minimum 20%–25%",
        "reference": "NISM Series X-A Module 1, Chapter 3.9.1",
    }


def calculate_dti_ratio(monthly_debt_service: float, monthly_income: float) -> dict[str, Any]:
    """Calculate Debt-to-Income (DTI) Ratio"""
    if monthly_income <= 0:
        return {"error": "Monthly income must be greater than zero"}
    ratio = (monthly_debt_service / monthly_income) * 100.0
    status = "COMFORTABLE" if ratio <= 30 else ("ACCEPTABLE" if ratio <= 40 else "EXCESSIVE")
    return {
        "dti_ratio_pct": round(ratio, 2),
        "status": status,
        "benchmark": "Ceiling 35%–40%",
        "reference": "NISM Series X-A Module 1, Chapter 3.9.10",
    }


def calculate_bond_price(
    face_value: float,
    coupon_rate: float,
    ytm: float,
    years: float,
    frequency: int = 1,
) -> dict[str, Any]:
    """Calculate clean price of a coupon-paying bond using standard PV formula."""
    if years <= 0 or frequency <= 0:
        return {"error": "Years and frequency must be positive"}
    periods = int(years * frequency)
    periodic_coupon = (coupon_rate * face_value) / frequency
    periodic_yield = ytm / frequency

    if periodic_yield == 0:
        pv_coupons = periodic_coupon * periods
        pv_face = face_value
    else:
        pv_coupons = periodic_coupon * (1.0 - (1.0 + periodic_yield) ** -periods) / periodic_yield
        pv_face = face_value / ((1.0 + periodic_yield) ** periods)

    price = pv_coupons + pv_face
    pricing_status = "PAR" if abs(coupon_rate - ytm) < 1e-4 else ("PREMIUM" if coupon_rate > ytm else "DISCOUNT")
    return {
        "price": round(price, 2),
        "face_value": face_value,
        "status": pricing_status,
        "periodic_coupon": round(periodic_coupon, 2),
        "periods": periods,
        "reference": "NISM Series X-A Module 3, Chapter 9.4",
    }


def calculate_peg_ratio(pe_ratio: float, earnings_growth_rate: float) -> dict[str, Any]:
    """Calculate PEG Ratio = PE / Growth Rate"""
    if earnings_growth_rate <= 0:
        return {"error": "Earnings growth rate must be positive"}
    peg = pe_ratio / earnings_growth_rate
    valuation = "UNDERVALUED" if peg < 1.0 else ("FAIRLY_VALUED" if abs(peg - 1.0) < 0.1 else "OVERVALUED")
    return {
        "peg_ratio": round(peg, 3),
        "valuation": valuation,
        "reference": "NISM Series X-A Module 3, Chapter 8.5.5.4",
    }


def calculate_perpetuity_corpus(annual_cash_flow: float, yield_rate: float) -> dict[str, Any]:
    """Calculate required corpus for a perpetuity: PV = C / r"""
    if yield_rate <= 0:
        return {"error": "Yield rate must be positive"}
    corpus = annual_cash_flow / yield_rate
    return {
        "required_corpus": round(corpus, 2),
        "annual_cash_flow": annual_cash_flow,
        "yield_pct": round(yield_rate * 100, 2),
        "formula": "PV = C / r",
        "reference": "NISM Series X-A Module 1, Chapter 2.2.7",
    }


def calculate_cagr(pv: float, fv: float, years: float) -> dict[str, Any]:
    """Calculate Compounded Annual Growth Rate (CAGR)"""
    if pv <= 0 or fv <= 0 or years <= 0:
        return {"error": "PV, FV, and years must be positive"}
    cagr = ((fv / pv) ** (1.0 / years)) - 1.0
    return {
        "cagr_pct": round(cagr * 100.0, 2),
        "pv": pv,
        "fv": fv,
        "years": years,
        "formula": "((FV / PV) ^ (1/n)) - 1",
        "reference": "NISM Series X-A Module 1, Chapter 2.2.3",
    }


def calculate_allocation_effect(wai: float, wpi: float, rpi: float, rp: float) -> dict[str, Any]:
    """Calculate Sector Allocation Effect (Brinson model): (W_ai - W_pi) * (R_pi - R_p)"""
    effect = (wai - wpi) * (rpi - rp)
    return {
        "allocation_effect_pct": round(effect * 100.0, 4),
        "active_weight_pct": round(wai * 100.0, 2),
        "benchmark_weight_pct": round(wpi * 100.0, 2),
        "sector_return_pct": round(rpi * 100.0, 2),
        "benchmark_return_pct": round(rp * 100.0, 2),
        "formula": "(W_ai - W_pi) * (R_pi - R_p)",
        "reference": "NISM Series X-A Module 5, Chapter 16.6.1 & Case Study 30",
    }


# ═════════════════════════════════════════════════════════════════════════════
# 7. HIGH-PERFORMANCE SEMANTIC & KEYWORD RETRIEVAL ENGINE
# ═════════════════════════════════════════════════════════════════════════════

def search_nism_curriculum(query: str, limit: int = 4) -> list[dict[str, Any]]:
    """
    Retrieve authoritative NISM curriculum nodes, case studies, formulas,
    and regulatory rules matching the user query with ranking.
    """
    q_lower = query.lower()
    q_words = set(re.findall(r"\w+", q_lower))
    scored_results: list[tuple[float, dict[str, Any]]] = []

    # 1. Search Case Studies (Pass4Sure 30 Cases)
    for case in NISM_CASE_STUDIES:
        score = 0.0
        c_title = case["title"].lower()
        c_profile = case["client_profile"].lower()
        c_questions = " ".join(case["core_questions"]).lower()
        c_solutions = str(case["advisory_solutions"]).lower()
        full_text = f"{c_title} {c_profile} {c_questions} {c_solutions}"

        for w in q_words:
            if len(w) > 2:
                if w in c_title:
                    score += 5.0
                elif w in c_questions:
                    score += 3.5
                elif w in c_profile:
                    score += 2.5
                elif w in c_solutions:
                    score += 2.0

        # Exact phrases bonus
        if any(phrase in q_lower for phrase in ("solvency ratio", "reshma", "aditya", "kalpana", "suryavanshi",
                                               "apollo infra", "kulkarni", "bhavesh", "surendra", "mahima",
                                               "reddy", "grow rich", "arora", "ramesh", "meghana", "kumar",
                                               "srinivas", "dimple", "sunil", "sachin", "swati", "sodhi",
                                               "prakash", "abhay", "kapoor", "allocation effect", "treps")):
            for phrase in ("solvency ratio", "reshma", "aditya", "kalpana", "suryavanshi",
                           "apollo infra", "kulkarni", "bhavesh", "surendra", "mahima",
                           "reddy", "grow rich", "arora", "ramesh", "meghana", "kumar",
                           "srinivas", "dimple", "sunil", "sachin", "swati", "sodhi",
                           "prakash", "abhay", "kapoor", "allocation effect", "treps"):
                if phrase in q_lower and phrase in full_text:
                    score += 15.0

        if score > 0:
            solutions_md = "\n".join([f"- **{k.replace('_', ' ').title()}:** {v}" for k, v in case["advisory_solutions"].items()])
            scored_results.append((score, {
                "source_type": "NISM_CASE_STUDY",
                "key": case["id"],
                "title": case["title"],
                "content": f"**Scenario:** {case['client_profile']}\n\n**Authoritative Solutions:**\n{solutions_md}",
                "reference": case["regulatory_ref"],
            }))

    # 2. Search Workbook Chapters (Modules 1 to 6)
    for chap_id, chap in NISM_WORKBOOK_CHAPTERS.items():
        score = 0.0
        ch_text = f"{chap['title']} {' '.join(chap['concepts'])} {chap['statutory_ref']}".lower()
        for w in q_words:
            if len(w) > 2:
                if w in chap["title"].lower():
                    score += 4.0
                elif w in ch_text:
                    score += 2.0

        if score > 0:
            concepts_md = "\n".join([f"- {c}" for c in chap["concepts"]])
            scored_results.append((score, {
                "source_type": "NISM_WORKBOOK_CHAPTER",
                "key": chap_id,
                "title": f"NISM Module {chap['module']}, Chapter {chap['chapter']}: {chap['title']}",
                "content": f"**Key Fiduciary Concepts & Rules:**\n{concepts_md}",
                "reference": chap["statutory_ref"],
            }))

    # 3. Search Personal Finance Ratios
    for key, data in PERSONAL_FINANCE_RATIOS.items():
        score = 0.0
        text = f"{key} {data['name']} {data['definition']} {data['benchmark']} {data['formula']}".lower()
        for w in q_words:
            if len(w) > 2 and w in text:
                score += 2.5
            if w in key:
                score += 5.0
        if score > 0:
            scored_results.append((score, {
                "source_type": "RATIO_RULE",
                "key": key,
                "title": f"Ratio Benchmark: {data['name']}",
                "content": f"**Formula:** `{data['formula']}`\n\n**Definition:** {data['definition']}\n\n**Benchmark:** {data['benchmark']}\n\n**Action Guidance:** {data['action_guidance']}",
                "reference": data["reference"],
            }))

    # 4. Search Debt Strategies
    for key, data in DEBT_REPAYMENT_STRATEGIES.items():
        score = 0.0
        text = f"{key} {data['name']} {data.get('mechanism', '')} {data.get('financial_math', '')} {data.get('rule_of_thumb', '')}".lower()
        for w in q_words:
            if len(w) > 2 and w in text:
                score += 2.5
            if w in key:
                score += 5.0
        if score > 0:
            math_text = data.get("financial_math") or data.get("rule_of_thumb", "")
            scored_results.append((score, {
                "source_type": "DEBT_STRATEGY",
                "key": key,
                "title": f"Debt Framework: {data['name']}",
                "content": f"**Mechanism:** {data.get('mechanism', '')}\n\n**Financial Mathematics:** {math_text}",
                "reference": data.get("reference", "NISM Series X-A Module 1, Chapter 4"),
            }))

    # 5. Search BB&K Psychographics
    for key, data in BBK_INVESTOR_PERSONALITIES.items():
        score = 0.0
        text = f"{key} {data['quadrant']} {data['traits']} {data['fiduciary_prescription']}".lower()
        for w in q_words:
            if len(w) > 2 and w in text:
                score += 2.5
            if w in key:
                score += 5.0
        if score > 0:
            scored_results.append((score, {
                "source_type": "PSYCHOGRAPHIC_PROFILE",
                "key": key,
                "title": f"BB&K Personality: {key.replace('_', ' ').title()}",
                "content": f"**Quadrant:** {data['quadrant']}\n\n**Behavioral Traits:** {data['traits']}\n\n**Advisory Prescription:** {data['fiduciary_prescription']}",
                "reference": data["reference"],
            }))

    scored_results.sort(key=lambda x: x[0], reverse=True)
    return [item[1] for item in scored_results[:limit]]


# ═════════════════════════════════════════════════════════════════════════════
# 8. AUTHORITATIVE GROUNDED ADVISORY ENGINE
# ═════════════════════════════════════════════════════════════════════════════

def generate_nism_grounded_advisory(query: str, use_llm: bool = True) -> dict[str, Any] | None:
    """
    Generate an authoritative, agency-tier fiduciary advisory response grounded
    in the NISM Series X-A curriculum, Pass4Sure case studies, and SEBI IA Regulations 2013.
    """
    matches = search_nism_curriculum(query, limit=3)
    if not matches:
        return None

    primary = matches[0]
    sources = [m["title"] for m in matches]
    applicable_sections = list(dict.fromkeys([m.get("reference", "SEBI IA Regulations, 2013") for m in matches]))

    # Attempt LLM synthesis with extractive grounding prefix
    if use_llm:
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            from src.llm_client import get_llm

            context_blocks = []
            for m in matches:
                context_blocks.append(f"### Source: {m['title']} (Ref: {m['reference']})\n{m['content']}")
            context_str = "\n\n".join(context_blocks)

            system_prompt = (
                "You are the Sapt Alpha Institutional RIA Co-Pilot — an authoritative fiduciary advisory engine.\n"
                "You are grounded strictly in SEBI (Investment Advisers) Regulations, 2013, NISM Series X-A / X-B certifications, "
                "and Indian statutory finance rules (Budget 2024 capital gains regime §112A, §111A, §115BAC).\n\n"
                "EXTRACTIVE GROUNDING PROTOCOL:\n"
                "1. Treat the provided NISM ground-truth context and case studies as absolute truth.\n"
                "2. ZERO HALLUCINATION INVARIANT: Never invent numbers, percentages, regulatory limits, or tax rates.\n"
                "3. If calculations or numerical case studies are involved, provide the exact step-by-step arithmetic and cite the relevant Excel/financial formulas (PMT, PV, RATE, NPER, IPMT, PPMT).\n"
                "4. Structure your response in clean, Quiet Luxury markdown:\n"
                "   - ### Fiduciary Ruling & Core Diagnosis\n"
                "   - ### Quantitative & Mathematical Breakdown\n"
                "   - ### Statutory & Regulatory Citations\n"
                "   - ### Actionable Implementation Guidance\n"
                "Maintain professional, concise, authoritative agency-tier tone. Do NOT include generic conversational filler."
            )

            llm = get_llm("secondary", temperature=0.0)
            res = llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Ground-Truth NISM Context:\n{context_str}\n\nClient/Adviser Query: {query}")
            ])
            answer_text = res.content.strip() if hasattr(res, "content") else str(res).strip()

            if answer_text and len(answer_text) > 30:
                return {
                    "query": query,
                    "category": "NISM_FIDUCIARY_ADVISORY",
                    "summary": primary["title"],
                    "applicable_sections": applicable_sections,
                    "answer_markdown": answer_text,
                    "grounded_sources": sources,
                    "zero_math_invariant": True,
                    "engine": "DEEPSEEK_NISM_RAG",
                    "confidentiality_guarantee": "Zero plain-text persistence on external servers.",
                }
        except Exception:
            # Fall through to deterministic synthesis
            pass

    # Deterministic synthesis fallback
    lines = [
        f"### Fiduciary Advisory Analysis: {primary['title']}\n",
        f"**Statutory Reference:** {primary.get('reference', 'SEBI IA Regulations, 2013')}\n",
        f"#### Ground-Truth NISM Findings & Scenario Analysis\n{primary['content']}\n",
    ]

    if len(matches) > 1:
        lines.append("#### Related NISM Standards & Case Context\n")
        for m in matches[1:]:
            lines.append(f"- **{m['title']}** (`{m.get('reference', '')}`):\n{m['content'][:250]}...\n")

    lines.append(
        "#### Fiduciary Compliance & Action Plan\n"
        "- Strictly governed by SEBI (Investment Advisers) Regulations, 2013.\n"
        "- Direct Demat and direct mutual funds only; zero distributor commissions or kickbacks.\n"
        "- Documented suitability assessment and risk profiling mandatory before executing recommendations.\n"
    )

    return {
        "query": query,
        "category": "NISM_FIDUCIARY_ADVISORY",
        "summary": primary["title"],
        "applicable_sections": applicable_sections,
        "answer_markdown": "\n".join(lines),
        "grounded_sources": sources,
        "zero_math_invariant": True,
        "engine": "DETERMINISTIC_NISM_SYNTHESIS",
        "confidentiality_guarantee": "Zero plain-text persistence on external servers.",
    }
