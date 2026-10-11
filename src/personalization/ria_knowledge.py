"""
SEBI RIA Knowledge Base — Financial Terms Glossary & Regulatory Framework
=========================================================================
Authoritative reference for the RIA Co-Pilot. Prevents AI hallucination by
providing vetted definitions for every financial term. The LLM layer NEVER
invents definitions; it routes to named keys from this module.

Sources:
  - SEBI (Investment Advisers) Regulations, 2013
  - SEBI (Research Analysts) Regulations, 2014
  - NISM X-A & X-B Investment Adviser Level 1 & 2 Certification
  - Income Tax Act, 1961 (as amended)
  - Finance Acts 2024, 2025, 2026
  - RBI Master Directions
  - AMFI Best Practice Guidelines
"""

from __future__ import annotations

from typing import Any, Literal

# ═════════════════════════════════════════════════════════════════════════════
# 1. COMPREHENSIVE FINANCIAL TERMS GLOSSARY
# ═════════════════════════════════════════════════════════════════════════════
# Each entry: definition, regulatory reference, products involved, advisory notes

RIA_GLOSSARY: dict[str, dict[str, str]] = {
    # ── Equity & Securities ──
    "equity share": {
        "definition": "An ownership unit in a company, carrying voting rights and residual claim on assets and earnings. Listed equity shares trade on NSE/BSE under SEBI (LODR) Regulations, 2015.",
        "reference": "Companies Act, 2013 §2(84); SEBI LODR Regulations, 2015",
        "advisory_note": "RIAs may advise on equity allocation within suitability. Stock-specific recommendations require SEBI RA registration. Direct equity held in client Demat — no pooled custody.",
        "risk_level": "HIGH",
        "category": "equity",
    },
    "preference share": {
        "definition": "A hybrid security with fixed dividend priority over equity but typically no voting rights. Redeemable preference shares have a maturity date; non-redeemable do not.",
        "reference": "Companies Act, 2013 §43, §55",
        "advisory_note": "RIAs may assess allocation suitability. Not a common retail instrument.",
        "risk_level": "MODERATE",
        "category": "hybrid",
    },
    "bonus share": {
        "definition": "Fully paid-up shares issued to existing shareholders without consideration, capitalizing reserves. No cash outflow for the shareholder; cost basis adjusts proportionally for tax purposes.",
        "reference": "Companies Act, 2013 §63; Income Tax Act §55(2)",
        "advisory_note": "Tax-neutral event at issuance. RIA adjusts cost basis in portfolio tracking. LTCG clock resets for bonus shares if sold.",
        "risk_level": "NONE",
        "category": "corporate_action",
    },
    "stock split": {
        "definition": "Subdivision of existing shares into multiple shares of lower face value. No change in paid-up capital or proportionate ownership. 10:1 split means 1 share becomes 10.",
        "reference": "Companies Act, 2013 §61(1)(d)",
        "advisory_note": "Purely cosmetic — zero economic impact. RIA tracks adjusted cost basis and share count in portfolio ledger.",
        "risk_level": "NONE",
        "category": "corporate_action",
    },
    "buyback": {
        "definition": "Company repurchases its own shares from existing shareholders, typically via tender offer or open market. Reduces outstanding float; can signal undervaluation or capital inefficiency.",
        "reference": "SEBI (Buy-Back of Securities) Regulations, 2018; Companies Act §68-70",
        "advisory_note": "Buyback tax (Section 115QA, 23.296% effective rate) paid by company since Budget 2019 — tax-free in shareholder hands since 2024 (Finance Act 2024). RIA evaluates signal quality: promoter participation vs. open market vs. tender.",
        "risk_level": "MODERATE",
        "category": "corporate_action",
    },
    "rights issue": {
        "definition": "Offer of new shares to existing shareholders in proportion to their holding, at a discount to market price. Rights are renounceable (can be sold) unless stated otherwise.",
        "reference": "Companies Act, 2013 §62(1); SEBI (ICDR) Regulations, 2018",
        "advisory_note": "RIA evaluates dilution impact and capital deployment rationale. Missed rights = wealth transfer. Cost basis of rights shares = subscription price for tax.",
        "risk_level": "MODERATE",
        "category": "corporate_action",
    },
    "ipo": {
        "definition": "Initial Public Offering — first sale of shares by a private company to the public. SEBI ICDR Regulations govern disclosure, pricing (book-built or fixed-price), and allotment.",
        "reference": "SEBI (ICDR) Regulations, 2018",
        "advisory_note": "RIAs may not solicit IPO applications (that is distribution, requiring AMFI registration). May provide analytical commentary under RA registration. Liquidity and lock-in periods must be disclosed.",
        "risk_level": "HIGH",
        "category": "primary_market",
    },
    "fpo": {
        "definition": "Follow-on Public Offering — additional share issuance by an already-listed company. Can be dilutive or an offer-for-sale (OFS) by existing shareholders.",
        "reference": "SEBI (ICDR) Regulations, 2018",
        "advisory_note": "OFS by promoters may signal reduced skin-in-the-game. RIA flags dilution and use-of-proceeds quality.",
        "risk_level": "MODERATE",
        "category": "primary_market",
    },

    # ── Mutual Funds ──
    "mutual fund": {
        "definition": "A trust that pools money from multiple investors to invest in securities per SEBI MF Regulations. Unit-holders own proportionate NAV. Structure: Sponsor → Trustee → AMC → Custodian.",
        "reference": "SEBI (Mutual Funds) Regulations, 1996; AMFI Code of Conduct",
        "advisory_note": "RIAs recommend Direct Plans only (SEBI circular SEBI/HO/IMD/DF3/CIR/P/2018/100). Zero commission, lower TER by 0.5-1.2% vs Regular Plans. Execution via BSE StAR MF or RTA (CAMS/KFintech).",
        "risk_level": "VARIES",
        "category": "mutual_fund",
    },
    "direct plan": {
        "definition": "Mutual fund plan purchased directly from the AMC without distributor intermediation. Identical portfolio to Regular Plan but lower expense ratio (no trail commission). Mandated by SEBI since January 2013.",
        "reference": "SEBI circular CIR/IMD/DF/21/2012; SEBI/HO/IMD/DF3/CIR/P/2018/100",
        "advisory_note": "RIAs MUST recommend Direct Plans only as fiduciaries. The TER difference compounds materially: 1% lower TER on ₹1 Cr over 20 years = approximately ₹32 lakh in saved costs.",
        "risk_level": "NONE",
        "category": "mutual_fund",
    },
    "regular plan": {
        "definition": "Mutual fund plan sold through distributors with embedded trail commission (0.5-1.5% of AUM annually) paid from the expense ratio. Identical portfolio to Direct Plan but higher TER.",
        "reference": "SEBI circular CIR/IMD/DF/21/2012",
        "advisory_note": "RIAs do NOT recommend Regular Plans — this would constitute a conflict of interest. Fee-only RIA model eliminates distributor bias.",
        "risk_level": "NONE",
        "category": "mutual_fund",
    },
    "nav": {
        "definition": "Net Asset Value — market value of all scheme assets minus liabilities, divided by outstanding units. Declared daily for open-ended schemes. Transaction price for purchases and redemptions.",
        "reference": "SEBI (MF) Regulations, 1996, Chapter VI",
        "advisory_note": "NAV ≠ stock price. Lower NAV does not mean 'cheaper.' RIA evaluates on post-tax CAGR and risk metrics, not NAV level.",
        "risk_level": "NONE",
        "category": "mutual_fund",
    },
    "ter": {
        "definition": "Total Expense Ratio — annual charge as a percentage of scheme AUM covering fund management, administration, and distribution. SEBI caps TER by AUM slab; Direct Plan TER is ~0.5-1.2% lower than Regular.",
        "reference": "SEBI (MF) Regulations, Regulation 52; SEBI circular on TER rationalization",
        "advisory_note": "TER directly reduces returns. RIA compares TER across comparable schemes. A 0.5% TER difference is material over a decade. Direct Plan TER always preferred.",
        "risk_level": "NONE",
        "category": "mutual_fund",
    },
    "sip": {
        "definition": "Systematic Investment Plan — automated periodic investment (typically monthly) into a mutual fund scheme at prevailing NAV. Rupee-cost-averages entry price. Not a product; it is a facility on any open-ended scheme.",
        "reference": "SEBI (MF) Regulations; AMFI SIP registration guidelines",
        "advisory_note": "SIP is a cash-flow discipline tool, not a guarantee of returns. RIA sizes SIP based on goal-based planning (retirement corpus, child education) with realistic return assumptions. Step-up SIP recommended to counter inflation.",
        "risk_level": "VARIES",
        "category": "mutual_fund",
    },
    "stp": {
        "definition": "Systematic Transfer Plan — automated periodic transfer from one scheme (typically liquid/ultra-short) to another (typically equity) to stagger entry and earn debt-market returns on parked capital.",
        "reference": "SEBI (MF) Regulations",
        "advisory_note": "Useful for deploying lump sums with reduced timing risk. Each leg is a switch transaction; capital gains apply on the source leg.",
        "risk_level": "MODERATE",
        "category": "mutual_fund",
    },
    "swp": {
        "definition": "Systematic Withdrawal Plan — automated periodic redemption of units to generate regular cash flow. Principal and gains are withdrawn proportionally; tax applies based on holding period.",
        "reference": "SEBI (MF) Regulations",
        "advisory_note": "RIA models SWP for retirement income. Withdrawal rate must consider longevity risk and sequence-of-returns risk. SWP ≠ guaranteed income.",
        "risk_level": "MODERATE",
        "category": "mutual_fund",
    },
    "index fund": {
        "definition": "Passively managed mutual fund tracking a benchmark index (Nifty 50, Nifty Next 50, etc.) with minimal tracking error. TER typically 0.06-0.30% — lowest in the industry.",
        "reference": "SEBI circular on passive funds (CIR/IMD/DF/12/2017)",
        "advisory_note": "RIA recommends index funds for the core allocation where alpha generation is statistically difficult (large-cap, post-tax). Lower TER = higher net return, all else equal.",
        "risk_level": "MARKET",
        "category": "mutual_fund",
    },
    "etf": {
        "definition": "Exchange-Traded Fund — passively managed basket listed on NSE/BSE. Trades intraday like a stock. Typically lower TER than index funds but liquidity and iNAV tracking must be checked.",
        "reference": "SEBI circular on ETFs (CIR/IMD/DF/6/2011)",
        "advisory_note": "ETF bid-ask spreads and iNAV deviation are hidden costs. RIA prefers direct index funds for SIP investors due to fractional unit constraints in ETFs. ETF useful for lump-sum tactical allocation.",
        "risk_level": "MARKET",
        "category": "mutual_fund",
    },
    "debt fund": {
        "definition": "Mutual fund investing in fixed-income instruments (government securities, corporate bonds, T-bills, CDs, CPs). Categories: liquid, ultra-short, short, medium, long duration, gilt, corporate bond, credit risk.",
        "reference": "SEBI categorization circular (2017); SEBI (MF) Regulations",
        "advisory_note": "Post-April 2023, debt fund capital gains taxed at slab rate (no indexation benefit). Held >24 months: 12.5% LTCG if specified debt mutual fund. RIA models post-tax yield. Credit risk funds carry default risk — not 'safe' because it says 'debt.'",
        "risk_level": "LOW_TO_MODERATE",
        "category": "mutual_fund",
    },
    "elss": {
        "definition": "Equity Linked Savings Scheme — diversified equity mutual fund with 3-year statutory lock-in. Eligible for Section 80C deduction up to ₹1,50,000. Only tax-saving instrument with shortest lock-in among 80C options.",
        "reference": "Section 80C, Income Tax Act; SEBI (MF) Regulations",
        "advisory_note": "ELSS lock-in is 3 years (shortest 80C option). RIA evaluates ELSS within the client's overall equity allocation, not in isolation. Tax benefit limited to ₹1.5L — do not over-allocate purely for tax saving.",
        "risk_level": "HIGH",
        "category": "mutual_fund",
    },

    # ── Fixed Income & Debt ──
    "government security": {
        "definition": "G-Sec — sovereign debt issued by RBI on behalf of the Government of India. Zero default risk (sovereign guarantee). Traded on NDS-OM. Types: dated securities, T-bills, SDLs (State Development Loans).",
        "reference": "RBI Act, 1934; Government Securities Act, 2006",
        "advisory_note": "Risk-free rate benchmark. RIA uses 10-year G-Sec yield as the base discount rate in goal planning. Direct G-Sec investment requires RBI Retail Direct or gilt mutual funds for retail investors.",
        "risk_level": "VERY_LOW",
        "category": "fixed_income",
    },
    "corporate bond": {
        "definition": "Debt security issued by a corporation with a fixed coupon and maturity. Rated by CRISIL/ICRA/CARE/IND-RA. Higher yield than G-Sec to compensate for credit risk. Listed on NSE/BSE debt segment.",
        "reference": "SEBI (Issue and Listing of Debt Securities) Regulations, 2008",
        "advisory_note": "RIA evaluates credit rating, yield-to-maturity, and liquidity. 'AAA' ≠ zero risk (IL&FS was AAA-rated before default). Individual bonds carry concentration risk; debt mutual funds preferred for diversification.",
        "risk_level": "MODERATE",
        "category": "fixed_income",
    },
    "fd": {
        "definition": "Fixed Deposit — bank term deposit with guaranteed interest rate and insured up to ₹5 lakh per bank per depositor under DICGC. Premature withdrawal penalty applies. Interest fully taxable at slab rate.",
        "reference": "Banking Regulation Act, 1949; DICGC Act, 1961",
        "advisory_note": "FD is NOT 'safe' in real terms — post-tax returns often trail inflation. RIA recommends FDs only for the emergency corpus with sweep-in facility. Excess FD allocation = guaranteed real wealth erosion.",
        "risk_level": "VERY_LOW",
        "category": "fixed_income",
    },
    "ppf": {
        "definition": "Public Provident Fund — 15-year government-backed small savings scheme with EEE tax status. Current interest rate declared quarterly by Ministry of Finance. Contributions ₹500-₹1.5L/year. Partial withdrawal from year 7.",
        "reference": "Public Provident Fund Act, 1968; Section 80C",
        "advisory_note": "PPF is EEE (Exempt-Exempt-Exempt) — tax-free at all three stages. Effective post-tax yield often beats bank FDs. 15-year lock-in limits liquidity. RIA models PPF as the debt allocation cornerstone for salaried clients in accumulation phase.",
        "risk_level": "VERY_LOW",
        "category": "fixed_income",
    },
    "nps": {
        "definition": "National Pension System — defined-contribution pension managed by PFRDA. Tier-I (locked till 60) and Tier-II (liquid). Asset allocation across E (equity, max 75%), C (corporate bonds), G (government securities). Tax benefits: §80CCD(1), §80CCD(1B), §80CCD(2).",
        "reference": "PFRDA Act, 2013; Income Tax Act §§80CCD(1), (1B), (2)",
        "advisory_note": "NPS is the lowest-cost pension vehicle in India (TER ~0.03-0.09%). 60% of corpus must be annuitized at maturity — this is the key design constraint. RIA recommends NPS for the tax-advantaged debt allocation, not as sole retirement vehicle.",
        "risk_level": "MODERATE",
        "category": "fixed_income",
    },
    "epf": {
        "definition": "Employees' Provident Fund — mandatory retirement scheme for organizations with 20+ employees. 12% of basic + DA contributed by both employee and employer. EPFO declares annual interest rate. EEE tax status.",
        "reference": "Employees' Provident Funds and Miscellaneous Provisions Act, 1952",
        "advisory_note": "EPF is forced savings with sovereign-backed interest — treat as the bedrock debt allocation for salaried clients. RIA does NOT recommend VPF (Voluntary PF) beyond the tax-free interest threshold of ₹2.5L/year (Budget 2021).",
        "risk_level": "VERY_LOW",
        "category": "fixed_income",
    },
    "yield to maturity": {
        "definition": "YTM — the total return anticipated on a bond if held to maturity, accounting for coupon payments, reinvestment, and redemption at par. Expressed as annualized percentage.",
        "reference": "Fixed Income Money Market and Derivatives Association (FIMMDA) valuation methodology",
        "advisory_note": "YTM ≠ guaranteed return unless held to maturity and coupons reinvested at same rate. RIA uses YTM for debt fund comparison, not as a promise.",
        "risk_level": "NONE",
        "category": "fixed_income_concept",
    },
    "duration": {
        "definition": "Modified Duration — measure of bond price sensitivity to interest rate changes. A duration of 3 means a 1% rate rise causes ~3% price fall. Longer maturity/higher duration = more interest rate risk.",
        "reference": "FIMMDA; SEBI (MF) categorization circular on duration-based fund classification",
        "advisory_note": "RIA must match duration to client's investment horizon. Holding a 10-year duration fund for a 2-year goal = significant interest-rate risk. Immunization principle: hold duration ≤ investment horizon.",
        "risk_level": "NONE",
        "category": "fixed_income_concept",
    },

    # ── Insurance ──
    "term insurance": {
        "definition": "Pure life insurance providing a death benefit to nominees if the insured dies during the policy term. No maturity/survival benefit. Lowest-cost life insurance. Premiums eligible for §80C deduction.",
        "reference": "Insurance Act, 1938; IRDAI (Protection of Policyholders' Interests) Regulations, 2017",
        "advisory_note": "RIA recommends term insurance as the ONLY form of life insurance for income replacement. Coverage: 15-20× annual income + outstanding debt. Avoid ULIPs and endowment plans — they mix insurance and investment with opaque costs. Crucible does NOT sell insurance.",
        "risk_level": "NONE",
        "category": "insurance",
    },
    "health insurance": {
        "definition": "Indemnity policy covering hospitalization and medical treatment costs. Base policy + super top-up for high coverage at lower premium. Premium eligible for §80D deduction (₹25,000 self/family, ₹50,000 senior citizen parents).",
        "reference": "IRDAI (Health Insurance) Regulations, 2016; Section 80D, Income Tax Act",
        "advisory_note": "RIA recommends minimum ₹10-25 lakh base cover + super top-up, NOT ₹5 lakh corporate/floater plans. Crucible does not sell insurance — coverage-gap analysis only.",
        "risk_level": "NONE",
        "category": "insurance",
    },
    "ulip": {
        "definition": "Unit Linked Insurance Plan — combines life cover with market-linked investment. Charges: premium allocation, mortality, fund management, policy administration, and surrender charges. Lock-in: 5 years. Tax: §10(10D) maturity proceeds tax-free if sum assured ≥ 10× annual premium.",
        "reference": "IRDAI (ULIP) Regulations; Section 10(10D), Income Tax Act",
        "advisory_note": "RIA generally advises AGAINST ULIPs. The cost structure is opaque with 5-7 charge types. A pure term plan + direct mutual fund SIP outperforms ULIP on cost, liquidity, and transparency. Post-2021: ULIPs with >₹2.5L annual premium taxed as equity funds on gains.",
        "risk_level": "HIGH",
        "category": "insurance",
    },
    "endowment plan": {
        "definition": "Traditional life insurance policy paying a lump sum on maturity or death. Guaranteed additions + bonuses. Typical IRR: 4-6% pre-tax. Low liquidity and high agent commission.",
        "reference": "Insurance Act, 1938",
        "advisory_note": "RIA does NOT recommend endowment plans. The implicit return is sub-inflation with 10-20 year lock-in. Term insurance + PPF/debt fund provides higher return with comparable risk.",
        "risk_level": "MODERATE",
        "category": "insurance",
    },

    # ── Taxation (India) ──
    "ltcg": {
        "definition": "Long-Term Capital Gains — profit on sale of listed equity shares/equity mutual funds held >12 months, taxed at 12.5% under §112A with ₹1,25,000 annual exemption. For debt MFs acquired on/after 1 April 2023: taxed at slab rate regardless of holding period.",
        "reference": "Section 112A, Income Tax Act; Finance Act 2024 (rate increase from 10% to 12.5%)",
        "advisory_note": "RIA implements annual Section 112A tax-loss harvesting: sell and rebuy to reset cost basis up to ₹1.25L exemption. Grandfathering provision applies for gains accrued up to 31 Jan 2018. FY 2024-25 onward: LTCG rate is 12.5%, not 10%.",
        "risk_level": "NONE",
        "category": "taxation",
    },
    "stcg": {
        "definition": "Short-Term Capital Gains — profit on sale of listed equity shares/equity MFs held ≤12 months, taxed at 20% under §111A. For debt MFs: now taxed at slab rate (surcharge + cess apply).",
        "reference": "Section 111A, Income Tax Act; Section 50AA (debt MFs post-April 2023)",
        "advisory_note": "STCG at 20% is lower than the 30%+ slab for high-income earners — short-term trading is not automatically tax-inefficient. RIA weighs post-tax return vs. holding period economics, not just tax labels.",
        "risk_level": "NONE",
        "category": "taxation",
    },
    "grandfathering": {
        "definition": "Tax provision (Finance Act 2018) that exempts capital gains accrued on equity shares/units up to 31 January 2018 from LTCG tax under §112A. Cost basis for future gains = higher of actual cost or FMV on 31 Jan 2018.",
        "reference": "Section 112A(4), Income Tax Act; CBDT notification on grandfathering FMV",
        "advisory_note": "RIA maintains grandfathering cost basis in portfolio ledger. This is a one-time benefit — post-31 Jan 2018 appreciation is fully taxable.",
        "risk_level": "NONE",
        "category": "taxation",
    },
    "capital gains account scheme": {
        "definition": "CGAS — account with authorized banks to park unutilized capital gains from property sale before reinvesting under §54/§54F. Must be opened before the ITR due date. Funds withdrawn from CGAS must be used within the statutory reinvestment period.",
        "reference": "Capital Gains Accounts Scheme, 1988; Sections 54, 54F",
        "advisory_note": "RIA reminds clients of CGAS deadline. Failure to deposit in CGAS before ITR filing = LTCG becomes taxable in that year. Not an advisory product — administrative compliance tool.",
        "risk_level": "NONE",
        "category": "taxation",
    },
    "tax loss harvesting": {
        "definition": "Strategic realization of capital losses to offset gains and reduce tax liability. Section 112A exemption (₹1.25L/year) creates a 'use it or lose it' annual benefit. Sell positions with unrealized gains up to exemption limit, then repurchase to reset cost basis.",
        "reference": "Section 112A, Income Tax Act; SEBI circular on investor risk management",
        "advisory_note": "Core SEBI RIA service. RIA runs FIFO lot-level tax harvest across the client's Demat. Each harvest generates an audit manifest. Wash-sale rules do not exist in India (unlike US) — sell-and-rebuy same day is valid.",
        "risk_level": "NONE",
        "category": "taxation",
    },
    "section 80c": {
        "definition": "Income Tax deduction up to ₹1,50,000 for specified investments/expenses: PPF, ELSS, EPF, LIC premium, tuition fees, home loan principal repayment, NSC, SCSS, 5-year bank FD, Sukanya Samriddhi.",
        "reference": "Section 80C, Income Tax Act",
        "advisory_note": "RIA allocates 80C limit across instruments based on client's liquidity needs and risk profile. EPF contribution may auto-consume most of the limit for salaried clients — do not double-count.",
        "risk_level": "NONE",
        "category": "taxation",
    },
    "section 80d": {
        "definition": "Deduction for health insurance premium and preventive health check-up: ₹25,000 for self/spouse/children (₹50,000 if senior citizen), extra ₹25,000 for parents (₹50,000 if senior citizen). Preventive check-up capped at ₹5,000 within overall limit.",
        "reference": "Section 80D, Income Tax Act; enhanced limits from Finance Act 2018",
        "advisory_note": "Old regime only. RIA flags 80D as one of the few pure deductions available. Senior citizen parents' premium is an additional ₹50,000 — maximizing this is high-priority tax planning.",
        "risk_level": "NONE",
        "category": "taxation",
    },
    "advance tax": {
        "definition": "Pay-as-you-earn tax payment system. Due when estimated net tax liability after TDS exceeds ₹10,000. Four instalments: 15 June (15%), 15 Sept (45%), 15 Dec (75%), 15 March (100%). Interest under §234B/234C for shortfall.",
        "reference": "Section 208, 211, 234B, 234C, Income Tax Act",
        "advisory_note": "RIA calculates advance tax liability from realized capital gains data. Particularly relevant post-tax-harvest quarter. Not filing advance tax = 1% per month interest penalty.",
        "risk_level": "NONE",
        "category": "taxation",
    },

    # ── Real Estate ──
    "section 54": {
        "definition": "LTCG exemption on sale of a residential house property if gains are reinvested in another residential house in India. Purchase: 1 year before or 2 years after sale. Construction: within 3 years. CAP of ₹10 crore on reinvestment from AY2024-25.",
        "reference": "Section 54, Income Tax Act; Finance Act 2023 (₹10 crore cap)",
        "advisory_note": "RIA highlights the ₹10 crore cap — clients selling >₹10 crore properties cannot get full exemption. Unutilized gains must be in CGAS before ITR due date. One residential property only (not commercial, not land).",
        "risk_level": "NONE",
        "category": "real_estate",
    },
    "section 54f": {
        "definition": "LTCG exemption on sale of ANY long-term capital asset (not being a residential house) if net consideration is reinvested in a residential house. Seller must not own more than one residential house on the sale date.",
        "reference": "Section 54F, Income Tax Act",
        "advisory_note": "54F is stricter than 54: the seller must not own >1 residential house before the sale. The exemption is proportional to reinvestment ratio. Full consideration, not just gains, must be reinvested.",
        "risk_level": "NONE",
        "category": "real_estate",
    },

    # ── Retirement & Pension ──
    "pension": {
        "definition": "Regular income stream post-retirement. Sources: NPS annuity, EPF, PPF withdrawals, SWP from mutual funds, rental income, senior citizen savings scheme (SCSS), RBI floating rate bonds.",
        "reference": "Multiple: PFRDA, EPFO, Income Tax Act",
        "advisory_note": "RIA models multiple income streams for retirement. Annuity products (NPS-mandated) offer low yields (~5-6%) — minimize annuitization, maximize SWP from equity and debt corpus. Sequence-of-returns risk is the #1 retirement planning variable.",
        "risk_level": "MODERATE",
        "category": "retirement",
    },
    "annuity": {
        "definition": "Insurance product providing guaranteed periodic payments for life (or a specified term) in exchange for a lump sum premium. Immediate annuity (starts immediately) or deferred annuity (starts after accumulation phase).",
        "reference": "IRDAI regulations on annuity products",
        "advisory_note": "RIAs generally view annuities skeptically due to low implicit returns (5-7% pre-tax), illiquidity, and inflation erosion. Only NPS-mandated minimum annuitization (40%) is unavoidable. For voluntary annuitization, SWP from balanced portfolio typically dominates.",
        "risk_level": "MODERATE",
        "category": "retirement",
    },

    # ── SEBI RIA Regulatory Concepts ──
    "fiduciary duty": {
        "definition": "Legal obligation of an RIA to act in the client's best interest at all times, placing the client's interests above the RIA's own. Codified in SEBI IA Regulation 15. Includes: suitability assessment, full disclosure, conflict management, and fair fee structure.",
        "reference": "SEBI (Investment Advisers) Regulations, 2013, Regulation 15",
        "advisory_note": "Fiduciary duty is absolute. RIA cannot earn any consideration other than advisory fees from the client. No product commissions, no distributor trails, no referral fees, no revenue sharing from platforms. Fee-only model.",
        "risk_level": "NONE",
        "category": "ria_regulation",
    },
    "suitability assessment": {
        "definition": "Mandatory evaluation of client's risk profile, financial situation, investment objectives, and knowledge/experience before any advice is given. Required by SEBI IA Regulations 16 and 17.",
        "reference": "SEBI IA Regulations 2013, Regulations 16 & 17",
        "advisory_note": "Investment advice without a documented suitability assessment = regulatory violation. RIA must assess: age, income, expenses, assets, liabilities, investment horizon, risk tolerance, risk capacity, and investment knowledge. Updated at least annually. Retained for 5 years (Regulation 20).",
        "risk_level": "NONE",
        "category": "ria_regulation",
    },
    "investment advisory agreement": {
        "definition": "Formal contract between RIA and client (SEBI IA Regulation 19). Must include: scope of advice, fee structure, termination terms, confidentiality, dispute resolution, and explicit acknowledgement that advice is non-binding and execution is by the client.",
        "reference": "SEBI IA Regulations 2013, Regulation 19",
        "advisory_note": "Mandatory before any advisory relationship. Must be signed and retained. RIA liability is limited to fee refund — NOT portfolio performance. Crucible executes eSign via Aadhaar for Regulation 19 compliance.",
        "risk_level": "NONE",
        "category": "ria_regulation",
    },
    "non-discretionary advisory": {
        "definition": "The RIA provides advice/recommendations, but the CLIENT makes the final investment decision and executes trades. The RIA does NOT have trading authority or Power of Attorney over the client's Demat/bank account.",
        "reference": "SEBI IA Regulations 2013, Regulation 22; SEBI (Portfolio Managers) Regulations, 2020 distinction",
        "advisory_note": "Crucible is strictly non-discretionary. If the RIA wants discretion (PMS-like), it needs SEBI PMS registration, not just IA. Non-discretionary = client places every order after reviewing the recommendation. This is a core structural differentiator.",
        "risk_level": "NONE",
        "category": "ria_regulation",
    },
    "fee-only ria": {
        "definition": "RIA business model where the ONLY revenue source is fees paid directly by clients. Zero commissions, zero product manufacturer payments, zero revenue sharing. SEBI IA Regulation 15 mandates this or fee disclosure if any other revenue exists.",
        "reference": "SEBI IA Regulations 2013, Regulation 15(3) & (4)",
        "advisory_note": "Crucible is fee-only. Fee structures permitted: flat annual retainer, AUM-based fee (subject to SEBI caps), hourly fee, or per-plan fee. Profit-sharing from portfolio returns is PROHIBITED for RIAs (that is PMS territory).",
        "risk_level": "NONE",
        "category": "ria_regulation",
    },
    "sebi ria registration": {
        "definition": "Mandatory registration with SEBI to act as an Investment Adviser in India. Requires: NISM X-A + X-B certification, net worth ≥ ₹5 lakh (individual) / ₹50 lakh (corporate), fit and proper person criteria, and compliance infrastructure.",
        "reference": "SEBI IA Regulations 2013, Chapter II (Registration); SEBI circular on net worth requirements",
        "advisory_note": "Operating without SEBI RIA registration = violation of Section 12(1) of SEBI Act, 1992. Clients should verify SEBI registration number on the SEBI website before engaging any adviser. Registration is NOT an endorsement by SEBI.",
        "risk_level": "NONE",
        "category": "ria_regulation",
    },
    "nism x-a": {
        "definition": "NISM Series X-A: Investment Adviser (Level 1) Certification. 150 marks, 2 hours. Covers: personal financial planning, investment products, regulatory framework, ethics, and compliance. Passing score: 50%. Validity: 3 years.",
        "reference": "SEBI (Certification of Associated Persons in Securities Markets) Regulations, 2007",
        "advisory_note": "Mandatory for all RIAs and their associated persons. Must be renewed every 3 years. NISM X-B (Level 2) also required within 2 years of NISM X-A.",
        "risk_level": "NONE",
        "category": "ria_certification",
    },
    "nism x-b": {
        "definition": "NISM Series X-B: Investment Adviser (Level 2) Certification. Advanced case-study based exam. 150 marks, 2 hours. Covers: comprehensive financial planning, advanced products, behavioral finance, and case analysis. Passing: 50%. Validity: 3 years.",
        "reference": "SEBI (Certification of Associated Persons in Securities Markets) Regulations, 2007",
        "advisory_note": "Required within 2 years of passing NISM X-A. Tests practical application of advisory knowledge through comprehensive case studies. Must be current for the RIA to be compliant.",
        "risk_level": "NONE",
        "category": "ria_certification",
    },
    "nism xv": {
        "definition": "NISM Series XV: Research Analyst Certification. Required for SEBI RA registration. Covers: economic analysis, industry analysis, company analysis, valuation, and report writing.",
        "reference": "SEBI (Research Analysts) Regulations, 2014",
        "advisory_note": "Crucible team holds NISM XV for the SEBI RA arm. RA registration enables model portfolio publication and stock-specific research. RIA + RA dual registration provides full advisory coverage.",
        "risk_level": "NONE",
        "category": "ria_certification",
    },
    "cfp certification": {
        "definition": "Certified Financial Planner — globally recognized certification by FPSB India. Covers: financial planning principles, risk management & insurance, retirement, investment, tax, and estate planning. 6-module exam. Continuing education required.",
        "reference": "FPSB India; SEBI recognizes CFP for RIA competency requirements",
        "advisory_note": "CFP is a professional credential, not a regulatory requirement. SEBI accepts CFP as meeting the qualification requirement for RIA. Adds credibility but is not a substitute for NISM X-A/X-B.",
        "risk_level": "NONE",
        "category": "ria_certification",
    },

    # ── Portfolio & Risk Concepts ──
    "asset allocation": {
        "definition": "Strategic distribution of investments across asset classes (equity, debt, gold, real estate, cash) based on risk profile, goals, and time horizon. The single most important driver of portfolio returns (>90% of return variation per Brinson et al.).",
        "reference": "SEBI IA Regulations — suitability; modern portfolio theory (Markowitz)",
        "advisory_note": "RIA's primary value-add. Asset allocation is client-specific, not market-timing. Rebalanced annually or on threshold breach. Target allocation derived from risk capacity (what can you afford to lose) and risk tolerance (what lets you sleep).",
        "risk_level": "NONE",
        "category": "portfolio_concept",
    },
    "rebalancing": {
        "definition": "Realigning portfolio weights back to target asset allocation by selling overweight assets and buying underweight assets. Enforces buy-low-sell-high discipline. May generate capital gains tax.",
        "reference": "SEBI IA Regulations — ongoing suitability monitoring",
        "advisory_note": "RIA rebalances on a threshold basis (±5% absolute or ±20% relative drift). Tax-aware rebalancing: harvest losses, defer gains. Automated via Crucible's 1-tap broker integration.",
        "risk_level": "NONE",
        "category": "portfolio_concept",
    },
    "drawdown": {
        "definition": "Maximum Drawdown (MDD) — peak-to-trough decline in portfolio value before a new peak is reached. Measures worst-case historical loss. Essential risk metric alongside volatility.",
        "reference": "Risk management — standard industry metric",
        "advisory_note": "RIA communicates MDD for every mandate. Client's drawdown reflex (panic-sell vs. hold-steady vs. buy-more) must be assessed during suitability. A 50% drawdown mathematically requires a 100% gain to recover.",
        "risk_level": "NONE",
        "category": "portfolio_concept",
    },
    "cagr": {
        "definition": "Compound Annual Growth Rate — geometric average annual return over a multi-year period. Smoothes returns to a constant annual rate. CAGR = (Ending Value / Beginning Value)^(1/n) - 1.",
        "reference": "Standard financial mathematics",
        "advisory_note": "RIA uses XIRR for irregular cash flows and CAGR for lump sum periods. CAGR ≠ guarantee. Past CAGR ≠ future return. Always present CAGR alongside volatility and MDD — never in isolation.",
        "risk_level": "NONE",
        "category": "portfolio_concept",
    },
    "xirr": {
        "definition": "Extended Internal Rate of Return — annualized return for investments with irregular cash flows (multiple SIPs, lump sums, redemptions). Accounts for exact dates and amounts. The correct metric for portfolio return with cash flows.",
        "reference": "Standard financial mathematics; SEBI circular on performance disclosure",
        "advisory_note": "RIA reports portfolio performance in XIRR, not simple return or CAGR. XIRR is mandatory for SEBI IA performance reporting where cash flows exist. Money-weighted, not time-weighted.",
        "risk_level": "NONE",
        "category": "portfolio_concept",
    },
    "alpha": {
        "definition": "Excess return of a portfolio over its benchmark. Positive alpha = outperformance. Jensen's alpha is risk-adjusted; simple alpha is raw outperformance. SEBI requires benchmark-relative performance disclosure.",
        "reference": "SEBI IA Regulations — performance disclosure; Capital Asset Pricing Model",
        "advisory_note": "RIA reports alpha net of fees and taxes. Gross alpha is misleading — what matters is what the client keeps. Alpha claims must be benchmarked to the appropriate index (Nifty 50 TRI for large-cap, not the Sensex PR).",
        "risk_level": "NONE",
        "category": "portfolio_concept",
    },
    "beta": {
        "definition": "Measure of systematic risk — sensitivity of a stock/portfolio to market movements. Beta of 1 = moves with the market, >1 = amplifies market moves, <1 = dampens market moves. CAPM: Expected Return = Rf + β(Rm - Rf).",
        "reference": "Capital Asset Pricing Model (Sharpe, Lintner); SEBI RA disclosure requirements",
        "advisory_note": "RIA uses beta in portfolio construction for the systematic risk budget. High-beta portfolios amplify both returns AND losses — not 'better,' just more sensitive.",
        "risk_level": "NONE",
        "category": "portfolio_concept",
    },
    "sharpe ratio": {
        "definition": "Risk-adjusted return metric: (Portfolio Return - Risk-Free Rate) / Portfolio Standard Deviation. Higher Sharpe = better return per unit of risk. Typical range: 0.3-1.0 for diversified portfolios.",
        "reference": "Standard risk-adjusted performance metric",
        "advisory_note": "RIA uses Sharpe for peer comparison across similar mandates. Negative Sharpe (return < risk-free rate) is a red flag. Sharpe penalizes upside volatility — Sortino ratio may complement for asymmetric strategies.",
        "risk_level": "NONE",
        "category": "portfolio_concept",
    },
    "sortino ratio": {
        "definition": "Downside risk-adjusted return: (Portfolio Return - Minimum Acceptable Return) / Downside Deviation. Only penalizes negative volatility, unlike Sharpe which penalizes all volatility.",
        "reference": "Frank Sortino; standard performance measurement",
        "advisory_note": "More relevant for clients with asymmetric loss aversion (most clients). RIA may report Sortino alongside Sharpe for mandates with downside protection mandates (SHIELD).",
        "risk_level": "NONE",
        "category": "portfolio_concept",
    },

    # ── Market Infrastructure ──
    "demat": {
        "definition": "Dematerialized account — electronic holding of securities at a depository (CDSL or NSDL). Mandatory for holding listed securities since SEBI mandated dematerialization. BO ID uniquely identifies the account. Jointly operated by DP (Depository Participant).",
        "reference": "Depositories Act, 1996; SEBI (Depositories and Participants) Regulations, 2018",
        "advisory_note": "Crucible clients hold securities in their OWN Demat account — NO pooled custody, NO PoA to the RIA. The DP (Zerodha, Dhan, Angel One) is the custodian. Crucible reads holdings via broker API (read-only) and sends trade recommendations that the client executes.",
        "risk_level": "NONE",
        "category": "market_infrastructure",
    },
    "cdsl": {
        "definition": "Central Depository Services (India) Limited — one of two SEBI-registered depositories. Holds ~70% of retail Demat accounts. Competitor to NSDL. BO ID format: 16 digits numeric.",
        "reference": "Depositories Act, 1996; SEBI registration",
        "advisory_note": "Both CDSL and NSDL are SEBI-regulated and equivalent. Client chooses DP (broker), not depository — the DP is affiliated with one depository.",
        "risk_level": "NONE",
        "category": "market_infrastructure",
    },
    "dp": {
        "definition": "Depository Participant — SEBI-registered intermediary (broker, bank) acting as an agent of CDSL/NSDL. Opens and maintains Demat accounts, processes corporate actions, and executes delivery instructions.",
        "reference": "SEBI (Depositories and Participants) Regulations, 2018",
        "advisory_note": "Client chooses their own DP. Crucible is not a DP and does not hold client securities. This is a core fiduciary architecture: separation of advice from custody.",
        "risk_level": "NONE",
        "category": "market_infrastructure",
    },
    "broker": {
        "definition": "SEBI-registered stock broker providing trading access to NSE/BSE. Full-service (ICICI Direct, HDFC Securities) vs. discount (Zerodha, Dhan, Angel One, Groww). Discount brokers charge flat fee per trade; full-service charge percentage-based brokerage.",
        "reference": "SEBI (Stock Brokers) Regulations, 1992",
        "advisory_note": "RIA is neutral on broker selection but recommends discount brokers for cost efficiency. The broker is the client's choice. Crucible integrates with broker APIs (read-only) to track holdings and generate trade instructions. No PoA to Crucible.",
        "risk_level": "NONE",
        "category": "market_infrastructure",
    },

    # ── Commodities & Alternatives ──
    "gold": {
        "definition": "Precious metal acting as inflation hedge and portfolio diversifier. Investment forms: physical (jewelry, bars — making charges and storage risk), SGB (discontinued since 2024), Gold ETFs, Gold Mutual Funds, and digital gold (not SEBI-regulated).",
        "reference": "RBI gold import policy; SEBI (MF) Regulations for gold ETFs",
        "advisory_note": "RIA recommends SGB (if held from earlier tranches) or Gold ETFs/MFs (most liquid, lowest cost). Physical gold has 3-10% making charges + storage risk + GST. Gold allocation: 5-15% of portfolio for diversification; not a wealth-creation engine. Gold generates zero cash flow — it is a store of value, not a productive asset.",
        "risk_level": "MODERATE",
        "category": "commodities",
    },
    "sgb": {
        "definition": "Sovereign Gold Bond — RBI-issued bond denominated in grams of gold with 2.5% annual interest and redemption at prevailing gold price. 8-year tenor with exit option from 5th year. Tax-free on redemption (no capital gains tax if held to maturity). DISCONTINUED by Government of India in 2024.",
        "reference": "Government of India notification; RBI SGB scheme guidelines",
        "advisory_note": "No new SGB tranches are being issued. Existing SGBs remain valid. If the client holds SGBs, they are the best gold investment vehicle due to 2.5% interest + tax-free maturity. RIA retains SGB in the portfolio — do not sell prematurely. Secondary market SGBs may trade at premium/discount.",
        "risk_level": "LOW",
        "category": "commodities",
    },
    "reit": {
        "definition": "Real Estate Investment Trust — SEBI-registered trust owning income-generating real estate (commercial offices, malls, warehouses). Mandatorily distributes 90% of net distributable cash flow. Listed on NSE/BSE. Minimum investment: ₹10,000-15,000 per unit.",
        "reference": "SEBI (REIT) Regulations, 2014",
        "advisory_note": "RIAs may recommend REITs for real estate exposure without liquidity and concentration risk of physical property. REIT income is taxed: interest component at slab rate, dividend at slab rate, capital gains per holding period. Embassy, Mindspace, Brookfield are the three listed REITs.",
        "risk_level": "MODERATE",
        "category": "alternatives",
    },
    "invit": {
        "definition": "Infrastructure Investment Trust — REIT equivalent for operational infrastructure assets (roads, power transmission, telecom towers, gas pipelines). Distributions include interest, dividend, and return of capital (tax-deferred).",
        "reference": "SEBI (InvIT) Regulations, 2014",
        "advisory_note": "InvITs offer infrastructure yield (7-9% pre-tax distribution) with price volatility. Tax treatment is complex — return of capital component reduces cost basis. RIA may recommend for income-oriented portfolios seeking infrastructure exposure.",
        "risk_level": "MODERATE",
        "category": "alternatives",
    },
    "aif": {
        "definition": "Alternative Investment Fund — privately pooled investment vehicle for sophisticated investors. Categories: Cat I (VC, SME, infra, social venture), Cat II (private equity, debt funds), Cat III (hedge funds, long-short). Minimum investment: ₹1 crore.",
        "reference": "SEBI (Alternative Investment Funds) Regulations, 2012",
        "advisory_note": "RIAs may NOT solicit AIF investments (distribution). May provide analytical commentary on AIF merits under RA registration. AIFs are for UHNI/institutional clients only. Illiquidity and fee structures (2/20 model) must be clearly disclosed.",
        "risk_level": "HIGH",
        "category": "alternatives",
    },
    "pms": {
        "definition": "Portfolio Management Service — SEBI-registered service where the PMS manager has discretionary authority over a separately managed account. Minimum investment: ₹50 lakh. Fee typically 1.5-2.5% fixed + 10-20% performance fee.",
        "reference": "SEBI (Portfolio Managers) Regulations, 2020",
        "advisory_note": "PMS is an ALTERNATIVE to RIA advisory, not a complement. Crucible is non-discretionary RIA — we do NOT manage PMS. If a client asks about PMS, RIA provides comparative analysis: PMS (discretionary, pooled in some cases, high fees) vs. RIA (non-discretionary, Demat custody, transparent flat fees).",
        "risk_level": "HIGH",
        "category": "alternatives",
    },
    "p2p lending": {
        "definition": "Peer-to-peer lending — NBFC-P2P platform matching lenders with borrowers without bank intermediation. RBI-regulated since 2017. Lender exposure capped at ₹50 lakh across platforms. No guaranteed returns; default risk borne by lender.",
        "reference": "RBI Master Directions — NBFC-P2P Lending Platform (2017)",
        "advisory_note": "RIA generally does NOT recommend P2P lending for core portfolios due to: unsecured lending risk, platform concentration risk, zero liquidity, and no DICGC/deposit insurance. If client insists, treat as speculative allocation <5%.",
        "risk_level": "HIGH",
        "category": "alternatives",
    },

    # ── Banking & Liquidity ──
    "savings account": {
        "definition": "Demand deposit account with scheduled commercial bank. Interest up to ₹10,000 deductible under §80TTA (₹50,000 for senior citizens under §80TTB). No lock-in. DICGC insurance: ₹5 lakh per bank per depositor.",
        "reference": "Banking Regulation Act, 1949; Section 80TTA/TTB, Income Tax Act",
        "advisory_note": "Emergency fund should be in a high-interest savings account (6-7% currently) or sweep-in FD, not a 3% regular savings account. RIA flags idle cash drag in savings account.",
        "risk_level": "VERY_LOW",
        "category": "banking",
    },
    "overdraft": {
        "definition": "Credit facility allowing withdrawal beyond account balance, typically against FD or securities collateral. Interest charged only on utilized amount. Overdraft against FDs: limit typically 75-90% of FD value at FD rate + 1-2%.",
        "reference": "RBI guidelines on loans and advances",
        "advisory_note": "RIA prefers OD against FD over breaking FDs prematurely for short-term needs. OD interest is lower than premature withdrawal penalty + loss of interest. Emergency liquidity without destroying the emergency fund.",
        "risk_level": "LOW",
        "category": "banking",
    },

    # ── ESOP & Compensation ──
    "esop": {
        "definition": "Employee Stock Option Plan — right to purchase company shares at a predetermined exercise price after vesting. Tax event at exercise (perquisite — difference between FMV and exercise price added to salary income). Further LTCG/STCG on sale based on FMV as cost basis.",
        "reference": "Section 17(2)(vi), Income Tax Act; Companies Act, 2013 §62(1)(b)",
        "advisory_note": "RIA treats ESOPs as concentrated single-stock risk. Standard advice: exercise and sell progressively post-vesting to diversify. Never hold >10-15% of net worth in employer stock. Tax at exercise is at slab rate — factor this into exercise timing.",
        "risk_level": "HIGH",
        "category": "compensation",
    },
    "rsu": {
        "definition": "Restricted Stock Unit — promise to deliver shares upon vesting (typically time-based or performance-based). No exercise price; shares are granted at zero cost. Tax at vesting: FMV of shares taxed as perquisite at slab rate. Sale triggers capital gains from vesting-date FMV.",
        "reference": "Section 17(2)(vi), Income Tax Act",
        "advisory_note": "RSUs are better than ESOPs (no exercise cost) but same concentration risk applies. Sell-to-cover for taxes + systematic diversification schedule post-vesting. Crucible tracks vesting schedules in client portfolio.",
        "risk_level": "HIGH",
        "category": "compensation",
    },

    # ── Account Aggregator ──
    "account aggregator": {
        "definition": "AA — RBI-regulated NBFC-AA enabling consent-based financial data sharing between FIPs (banks, MFs, insurers) and FIUs (advisers, lenders). Data is encrypted and shared only with explicit client consent. Consent token valid for up to 1 year.",
        "reference": "RBI Master Directions — NBFC-Account Aggregator (2016); ReBIT technical specifications",
        "advisory_note": "AA is the future of RIA fact-finding. Instead of manual statement uploads, the client grants consent through an AA app (Finvu, OneMoney) and all financial data flows digitally. Crucible integrates AA for automated factbase population. Not a product — a consent infrastructure.",
        "risk_level": "NONE",
        "category": "infrastructure",
    },
}


# ═════════════════════════════════════════════════════════════════════════════
# 2. ADVISORY BOUNDARIES — What an RIA CAN and CANNOT do
# ═════════════════════════════════════════════════════════════════════════════

RIA_PERMITTED_ADVICE: dict[str, dict[str, Any]] = {
    "investment_advice": {
        "permitted": True,
        "description": "Financial goal planning, asset allocation, product selection within suitability, portfolio construction, rebalancing, and ongoing monitoring.",
        "regulatory_basis": "SEBI IA Regulations 2013, Regulation 2(1)(l) — 'investment advice' definition",
    },
    "tax_planning": {
        "permitted": True,
        "description": "Tax-efficient investment selection, Section 112A harvesting, capital gains management, regime selection (old vs. new), deduction optimization (80C, 80D, 80CCD). Not tax filing or CA services.",
        "regulatory_basis": "SEBI IA Regulations 2013; Income Tax Act",
        "limitation": "RIA may advise on tax implications of investments but NOT prepare or file tax returns (that requires a Chartered Accountant). Crucible generates tax-harvest manifests for the client's CA.",
    },
    "retirement_planning": {
        "permitted": True,
        "description": "Corpus estimation, retirement income modeling, NPS allocation, PPF strategy, SWP design, longevity risk analysis.",
        "regulatory_basis": "SEBI IA Regulations 2013",
    },
    "estate_planning": {
        "permitted": False,
        "description": "Will drafting, trust formation, succession planning, probate. These require legal qualifications, not RIA registration.",
        "regulatory_basis": "Indian Succession Act, 1925; Bar Council of India rules",
        "referral": "Refer to a qualified estate lawyer. RIA may flag the need for estate planning but cannot draft documents.",
    },
    "insurance_sales": {
        "permitted": False,
        "description": "Selling insurance policies, earning insurance commission, or soliciting insurance products. RIA may analyze coverage gaps (protection-gap analysis) but cannot sell or distribute insurance.",
        "regulatory_basis": "IRDAI regulations; SEBI IA Regulation 15 (fiduciary — no commissions)",
        "referral": "Client must purchase term/health insurance directly or through a licensed insurance agent. Crucible provides coverage-gap analysis only.",
    },
    "mutual_fund_distribution": {
        "permitted": False,
        "description": "Executing mutual fund transactions, earning trail commissions, or acting as a distributor. RIA recommends Direct Plans; client executes via BSE StAR MF or AMC website.",
        "regulatory_basis": "SEBI IA Regulation 15(3) — no consideration other than advisory fees; AMFI registration required for distribution",
        "referral": "Crucible recommends Direct Plans and the client transacts directly. No ARN code used.",
    },
    "stock_broking": {
        "permitted": False,
        "description": "Executing trades, holding client securities, or providing trading platforms. Requires SEBI stock broker registration.",
        "regulatory_basis": "SEBI (Stock Brokers) Regulations, 1992",
        "referral": "Client maintains their own Demat/trading account with a SEBI-registered broker. Crucible sends trade recommendations; client executes.",
    },
    "pms_management": {
        "permitted": False,
        "description": "Discretionary portfolio management, taking Power of Attorney over client Demat, or pooling client funds. Requires SEBI PMS registration.",
        "regulatory_basis": "SEBI (Portfolio Managers) Regulations, 2020",
        "limitation": "Crucible is strictly non-discretionary. Every trade requires client confirmation.",
    },
    "banking_and_lending": {
        "permitted": False,
        "description": "Accepting deposits, lending money, providing guarantees, or acting as a bank/NBFC.",
        "regulatory_basis": "Banking Regulation Act, 1949; RBI Act, 1934",
    },
    "legal_advice": {
        "permitted": False,
        "description": "Legal interpretation, contract review, litigation strategy, regulatory representation.",
        "regulatory_basis": "Bar Council of India rules; Advocates Act, 1961",
    },
    "crypto_advice": {
        "permitted": False,
        "description": "Advising on cryptocurrency, tokens, NFTs, or unregulated digital assets. SEBI-regulated entities may not advise on unregulated products.",
        "regulatory_basis": "SEBI IA Regulations 2013 — advice limited to 'securities' as defined under SCRA, 1956; crypto is not a security in India",
    },
}


RIA_DISCLOSURE_REQUIREMENTS: list[str] = [
    "SEBI registration number and validity displayed prominently in all client communications.",
    "Fee structure clearly disclosed before engagement — no hidden charges.",
    "Any conflict of interest disclosed in writing before advice.",
    "All direct/indirect remuneration sources disclosed annually (Regulation 15).",
    "Investment advice is non-binding — client must exercise own judgment.",
    "Past performance does not guarantee future results.",
    "Mutual fund investments are subject to market risks — read all scheme-related documents carefully.",
    "No guaranteed returns — all investments carry risk of principal loss.",
    "RIA/RA registration does not constitute SEBI endorsement.",
    "Grievance redressal: SEBI SCORES portal (scores.gov.in) or SEBI toll-free helpline 1800-227-575.",
    "Client data privacy maintained per IT Act, 2000 and DPDP Act, 2023.",
    "Audit trail retained for minimum 5 years (SEBI IA Regulation 20).",
]


# ═════════════════════════════════════════════════════════════════════════════
# 3. PRODUCT REGULATORY LANDSCAPE
# ═════════════════════════════════════════════════════════════════════════════

PRODUCT_REGULATORY_MAP: dict[str, dict[str, str]] = {
    "equity_shares": {
        "regulator": "SEBI",
        "exchange": "NSE / BSE",
        "custody": "CDSL / NSDL Demat",
        "ria_advice_allowed": "Yes — asset allocation and suitability",
        "ria_execution_allowed": "No — client executes via own broker",
        "distribution_commission": "N/A — direct equity",
        "key_regulation": "SEBI (LODR) Regulations, 2015; SCRA, 1956",
    },
    "mutual_funds": {
        "regulator": "SEBI",
        "exchange": "BSE StAR MF / AMC / RTA (CAMS, KFintech)",
        "custody": "SOA (Statement of Account) — not Demat (unless MF units are dematerialized)",
        "ria_advice_allowed": "Yes — Direct Plans only",
        "ria_execution_allowed": "No — client transacts via BSE StAR MF or AMC",
        "distribution_commission": "Zero in Direct Plans; 0.5-1.5% in Regular Plans — RIA must not earn this",
        "key_regulation": "SEBI (MF) Regulations, 1996",
    },
    "etfs": {
        "regulator": "SEBI",
        "exchange": "NSE / BSE (intraday trading)",
        "custody": "CDSL / NSDL Demat",
        "ria_advice_allowed": "Yes",
        "ria_execution_allowed": "No — client executes via own broker",
        "distribution_commission": "N/A",
        "key_regulation": "SEBI (MF) Regulations, 1996",
    },
    "bonds_ncds": {
        "regulator": "SEBI (listed) / RBI (G-Sec)",
        "exchange": "NSE / BSE debt segment",
        "custody": "CDSL / NSDL Demat",
        "ria_advice_allowed": "Yes — suitability and credit assessment",
        "ria_execution_allowed": "No — client executes via own broker",
        "distribution_commission": "May carry brokerage — not earned by RIA",
        "key_regulation": "SEBI (Issue and Listing of Debt Securities) Regulations, 2008",
    },
    "insurance": {
        "regulator": "IRDAI",
        "exchange": "N/A — direct purchase or agent",
        "custody": "Policy document",
        "ria_advice_allowed": "Limited — coverage-gap analysis only",
        "ria_execution_allowed": "No — requires IRDAI license",
        "distribution_commission": "Agent commission — RIA cannot earn this",
        "key_regulation": "Insurance Act, 1938; IRDAI regulations",
    },
    "fixed_deposits": {
        "regulator": "RBI",
        "exchange": "N/A — bank/post office",
        "custody": "Bank account / FD receipt",
        "ria_advice_allowed": "Yes — liquidity and allocation advice",
        "ria_execution_allowed": "N/A — client's bank relationship",
        "distribution_commission": "N/A",
        "key_regulation": "Banking Regulation Act, 1949",
    },
    "ppf_nsc_scss": {
        "regulator": "Ministry of Finance / Department of Economic Affairs",
        "exchange": "N/A — post office / authorized banks",
        "custody": "Passbook / certificate",
        "ria_advice_allowed": "Yes — tax and allocation advice",
        "ria_execution_allowed": "N/A — client's own account",
        "distribution_commission": "N/A",
        "key_regulation": "Government Savings Promotion Act, 1873; PPF Act, 1968",
    },
    "nps": {
        "regulator": "PFRDA",
        "exchange": "N/A — PoP (Point of Presence) or online (eNPS)",
        "custody": "PRAN (Permanent Retirement Account Number)",
        "ria_advice_allowed": "Yes — allocation between E/C/G and tax strategy",
        "ria_execution_allowed": "No — client opens NPS account directly",
        "distribution_commission": "PoP charges apply — RIA should not route through commissioned PoP",
        "key_regulation": "PFRDA Act, 2013",
    },
    "gold": {
        "regulator": "SEBI (ETF/MF) / RBI (SGB) / No regulator (physical)",
        "exchange": "NSE / BSE (ETF)",
        "custody": "CDSL/NSDL Demat (ETF) / RBI (SGB) / Physical (own custody)",
        "ria_advice_allowed": "Yes — allocation within portfolio",
        "ria_execution_allowed": "No — client purchases directly",
        "distribution_commission": "Physical gold: making charges + GST. ETF/MF: zero commission in direct plans.",
        "key_regulation": "SEBI (MF) Regulations; SGB scheme guidelines",
    },
    "aif_pms": {
        "regulator": "SEBI",
        "exchange": "N/A — privately placed",
        "custody": "Custodian appointed by AIF/PMS",
        "ria_advice_allowed": "Limited — analytical commentary; not solicitation",
        "ria_execution_allowed": "No",
        "distribution_commission": "May carry placement fees — RIA must disclose if any received",
        "key_regulation": "SEBI (AIF) Regulations, 2012 / SEBI (PMS) Regulations, 2020",
    },
    "crypto": {
        "regulator": "None — unregulated in India",
        "exchange": "Crypto exchanges (offshore)",
        "custody": "Exchange wallet / self-custody wallet",
        "ria_advice_allowed": "No — not a 'security' under SCRA",
        "ria_execution_allowed": "No",
        "distribution_commission": "N/A",
        "key_regulation": "Unregulated. SEBI-registered entities must not advise.",
    },
}


# ═════════════════════════════════════════════════════════════════════════════
# 4. INTENT CLASSIFICATION — EXPANDED ROUTING
# ═════════════════════════════════════════════════════════════════════════════

RIA_INTENT_ROUTES: dict[str, list[str]] = {
    "emergency": ["emergency fund", "emergency corpus", "runway", "liquid buffer",
                  "6 months expenses", "12 months expenses", "rainy day fund"],
    "retirement": ["retirement corpus", "FIRE", "corpus", "compound", "SIP",
                   "step-up SIP", "retirement planning", "pension"],
    "debt_prepay": ["prepay home loan", "prepayment", "home loan vs invest",
                    "debt repayment", "outstanding loan"],
    "insurance_gap": ["term insurance", "term cover", "HLV", "human life value",
                      "health cover", "insurance gap", "protection gap"],
    "tax_regime": ["new vs old", "regime comparison", "115BAC", "tax slab",
                   "income tax slab", "which regime"],
    "capital_gains": ["ltcg", "stcg", "112a", "111a", "capital gain tax",
                      "stock tax", "mutual fund tax", "tax harvesting"],
    "advance_tax": ["advance tax", "234b", "234c", "tax deadline", "tax instalment"],
    "real_estate": ["real estate", "section 54", "54f", "property tax",
                    "indexation", "house property"],
    "hra": ["hra", "house rent allowance", "10(13a)", "rent exemption"],
    "household": ["household plan", "financial plan", "net worth", "asset mix",
                  "cfo for personal finance", "overall plan"],
    "ria_compliance": ["sebi ria", "investment adviser", "fiduciary", "advisory agreement",
                       "registration", "nism", "compliance", "regulation"],
    "product_info": ["mutual fund", "etf", "ppf", "nps", "sgb", "gold bond",
                     "reit", "invit", "debt fund", "elss"],
    "market_infra": ["demat", "cdsl", "nsdl", "broker", "dp", "trading account"],
    "esop_rsu": ["esop", "rsu", "stock option", "employee stock", "vesting"],
    "fiduciary": [],  # fallback
}

# Alias map: common misspellings/variants → canonical term
TERM_ALIASES: dict[str, str] = {
    "s.i.p.": "sip",
    "s.i.p": "sip",
    "n.a.v.": "nav",
    "n.a.v": "nav",
    "l.t.c.g.": "ltcg",
    "l.t.c.g": "ltcg",
    "s.t.c.g.": "stcg",
    "s.t.c.g": "stcg",
    "p.p.f.": "ppf",
    "p.p.f": "ppf",
    "n.p.s.": "nps",
    "n.p.s": "nps",
    "e.p.f.": "epf",
    "e.p.f": "epf",
    "e.l.s.s.": "elss",
    "e.l.s.s": "elss",
    "f.d.": "fd",
    "fixed deposit": "fd",
    "term deposit": "fd",
    "s.g.b.": "sgb",
    "s.g.b": "sgb",
    "r.e.i.t.": "reit",
    "r.e.i.t": "reit",
    "e.t.f.": "etf",
    "e.t.f": "etf",
    "u.l.i.p.": "ulip",
    "u.l.i.p": "ulip",
    "demat account": "demat",
    "dematerialised account": "demat",
    "stock broker": "broker",
    "share broker": "broker",
}


# ═════════════════════════════════════════════════════════════════════════════
# 5. LOOKUP FUNCTIONS
# ═════════════════════════════════════════════════════════════════════════════

# Minimum term length for substring matching to avoid spurious matches.
# 3-char terms (SIP, ETF, NPS, NAV, FD, TER, DP, RSU) need word-boundary
# matching; for general substring, require 4+ chars to avoid false positives
# like "ter" matching inside "better".
_MIN_WORD_MATCH_LEN = 3
_MIN_SUBSTRING_MATCH_LEN = 4


def resolve_term(query: str) -> str | None:
    """
    Resolve a user query to the canonical glossary term.

    Matching order:
    1. Exact match against glossary term keys
    2. Alias lookup
    3. Word-boundary substring match (prefer longest, min 3 chars)
    4. General substring match (fallback, prefer longest, min 4 chars)
    """
    q = query.lower().strip().rstrip("?").rstrip(".")

    # 1. Direct exact match on the cleaned query
    if q in RIA_GLOSSARY:
        return q

    # 2. Alias lookup
    if q in TERM_ALIASES:
        canonical = TERM_ALIASES[q]
        if canonical in RIA_GLOSSARY:
            return canonical

    # Try alias extraction: if the query contains an alias keyword as a whole word,
    # use that mapping (e.g., "what is fixed deposit" → "fd")
    for alias, canonical in TERM_ALIASES.items():
        if len(alias) >= 3 and f" {alias} " in f" {q} ":
            if canonical in RIA_GLOSSARY:
                return canonical

    # 3. Word-boundary match: term appears as a whole word/phrase in the query
    best: tuple[int, str] | None = None
    for term in RIA_GLOSSARY:
        if len(term) < _MIN_WORD_MATCH_LEN:
            continue
        if f" {term} " in f" {q} ":
            score = len(term)
            if best is None or score > best[0]:
                best = (score, term)
    if best:
        return best[1]

    # 4. General substring match (fallback — prefer longest, min 4 chars)
    best = None
    for term in RIA_GLOSSARY:
        if len(term) < _MIN_SUBSTRING_MATCH_LEN:
            continue
        if term in q:
            score = len(term)
            if best is None or score > best[0]:
                best = (score, term)
    if best:
        return best[1]

    return None


def lookup_term(term: str) -> dict[str, str] | None:
    """Return the full glossary entry for a canonical term."""
    canonical = resolve_term(term)
    if canonical:
        return RIA_GLOSSARY[canonical]
    return None


def get_term_definition(term: str) -> str | None:
    """Return just the definition paragraph for a term."""
    entry = lookup_term(term)
    if entry:
        return entry.get("definition")
    return None


def check_advisory_boundary(activity: str) -> dict[str, Any]:
    """Check whether a proposed advisory activity is permitted for an RIA."""
    q = activity.lower().strip()
    for key, info in RIA_PERMITTED_ADVICE.items():
        if key.replace("_", " ") in q or key in q:
            return {
                "activity": key,
                "permitted": info["permitted"],
                "description": info["description"],
                "regulatory_basis": info["regulatory_basis"],
                "referral": info.get("referral"),
                "limitation": info.get("limitation"),
            }
    return {
        "activity": activity,
        "permitted": None,  # uncertain — needs human review
        "description": "This activity does not match any pre-classified advisory boundary. A Principal Officer should review.",
        "regulatory_basis": "SEBI IA Regulations 2013",
    }


def get_product_regulatory_info(product: str) -> dict[str, str] | None:
    """Return the regulatory framework for a financial product category."""
    q = product.lower().replace(" ", "_")
    for key in PRODUCT_REGULATORY_MAP:
        if key in q or q in key:
            return PRODUCT_REGULATORY_MAP[key]
    return None


def format_glossary_response(term: str) -> dict[str, Any]:
    """Build a complete RIA Co-Pilot glossary response for a term query."""
    entry = lookup_term(term)
    if not entry:
        return {
            "found": False,
            "query": term,
            "answer_markdown": (
                f"### Term not found: '{term}'\n\n"
                "This financial term is not in the RIA knowledge base. "
                "The AI layer is forbidden from inventing definitions. "
                "A Principal Officer should review and add this term to the glossary.\n\n"
                "Try rephrasing or searching for related terms (e.g., 'LTCG', 'SIP', 'NPS', 'ESOP')."
            ),
            "category": "UNKNOWN_TERM",
        }
    
    md = (
        f"### {term.upper().replace('_', ' ').title()}\n\n"
        f"**Definition:** {entry['definition']}\n\n"
        f"**Advisory Note:** {entry['advisory_note']}\n\n"
        f"**Regulatory Reference:** {entry['reference']}\n\n"
        f"**Category:** {entry['category'].replace('_', ' ').title()}"
        f"  \u00b7  **Risk Level:** {entry['risk_level']}"
    )
    
    return {
        "found": True,
        "term": term,
        "definition": entry["definition"],
        "advisory_note": entry["advisory_note"],
        "reference": entry["reference"],
        "category": entry["category"],
        "risk_level": entry["risk_level"],
        "answer_markdown": md,
        "response_category": "RIA_GLOSSARY_LOOKUP",
    }


def format_boundary_response(activity: str) -> dict[str, Any]:
    """Build a complete RIA Co-Pilot boundary check response."""
    result = check_advisory_boundary(activity)
    
    if result["permitted"] is True:
        status = "✅ **Permitted** — within SEBI RIA scope."
    elif result["permitted"] is False:
        status = "❌ **Not Permitted** — outside SEBI RIA scope."
    else:
        status = "⚠️ **Uncertain** — requires Principal Officer review."
    
    md = (
        f"### Advisory Boundary Check: {activity}\n\n"
        f"{status}\n\n"
        f"**What the regulations say:** {result['description']}\n\n"
        f"**Regulatory basis:** {result['regulatory_basis']}\n"
    )
    if result.get("limitation"):
        md += f"\n**Limitation:** {result['limitation']}\n"
    if result.get("referral"):
        md += f"\n**Referral:** {result['referral']}\n"
    
    return {
        "activity": activity,
        "permitted": result["permitted"],
        "description": result["description"],
        "regulatory_basis": result["regulatory_basis"],
        "referral": result.get("referral"),
        "limitation": result.get("limitation"),
        "answer_markdown": md,
        "response_category": "RIA_BOUNDARY_CHECK",
    }


def format_product_regulatory_response(product: str) -> dict[str, Any]:
    """Build a response describing the regulatory framework for a product."""
    info = get_product_regulatory_info(product)
    if not info:
        return {
            "found": False,
            "query": product,
            "answer_markdown": (
                f"### Product regulatory info not found: '{product}'\n\n"
                "The AI layer cannot invent regulatory classifications. "
                "Please try a recognized product category: equity shares, mutual funds, "
                "ETFs, bonds, insurance, PPF/NSC/SCSS, NPS, gold, AIF/PMS, or crypto."
            ),
            "category": "UNKNOWN_PRODUCT",
        }
    
    md = (
        f"### Product Regulatory Framework: {product}\n\n"
        f"| Aspect | Detail |\n|---|---|\n"
        f"| Regulator | {info['regulator']} |\n"
        f"| Exchange / Platform | {info['exchange']} |\n"
        f"| Custody | {info['custody']} |\n"
        f"| RIA Advice Allowed? | {info['ria_advice_allowed']} |\n"
        f"| RIA Execution Allowed? | {info['ria_execution_allowed']} |\n"
        f"| Distribution Commission | {info['distribution_commission']} |\n"
        f"| Key Regulation | {info['key_regulation']} |\n"
    )
    
    return {
        "found": True,
        "product": product,
        "regulatory_info": info,
        "answer_markdown": md,
        "response_category": "PRODUCT_REGULATORY_INFO",
    }


def get_disclosure_text() -> str:
    """Return the full RIA disclosure boilerplate as markdown."""
    lines = ["### SEBI RIA Mandatory Disclosures\n"]
    for i, d in enumerate(RIA_DISCLOSURE_REQUIREMENTS, 1):
        lines.append(f"{i}. {d}")
    lines.append("\n*Registered with SEBI as an Investment Adviser. Registration No: [To be assigned].*")
    lines.append("*Validity: Perpetual, subject to compliance with SEBI IA Regulations.*")
    return "\n".join(lines)


def search_glossary(query: str, limit: int = 5) -> list[dict[str, str]]:
    """Search the glossary for terms matching the query. Returns up to `limit` matches."""
    q = query.lower()
    matches: list[tuple[int, dict[str, str]]] = []
    for term, entry in RIA_GLOSSARY.items():
        score = 0
        if q in term:
            score += 100
        if q in entry.get("definition", "").lower():
            score += 50
        if q in entry.get("category", "").lower():
            score += 30
        if q in entry.get("advisory_note", "").lower():
            score += 20
        if score > 0:
            matches.append((score, {"term": term, **entry}))
    matches.sort(key=lambda x: x[0], reverse=True)
    return [m[1] for m in matches[:limit]]


def classify_expanded_intent(query: str) -> str:
    """
    Expanded intent classification covering RIA compliance, product
    information, market infrastructure, and ESOP queries. Falls back
    to the original financial_planner.classify_advisory_intent if
    no RIA-specific match is found.
    """
    q = query.lower()
    for intent, keywords in RIA_INTENT_ROUTES.items():
        for kw in keywords:
            if kw in q:
                return intent
    return "fiduciary"