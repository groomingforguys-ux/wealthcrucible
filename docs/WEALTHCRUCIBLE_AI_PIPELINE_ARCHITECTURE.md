# WealthCrucible — End-to-End AI & Quantitative Pipeline Architecture
**Confidential | System Architecture & Technical Specifications**  
**Version:** 2.0 (Institutional Production Release)

---

## 🏛️ Executive Architecture Diagram

```mermaid
flowchart TD
    subgraph INGESTION ["1. MULTI-SOURCE INGESTION LAYER"]
        D1["NSE / BSE Official Bhavcopy<br/>(Daily EOD & Intraday Candles)"]
        D2["Earnings Conference Calls<br/>(Full Transcripts: Speech & Q&A)"]
        D3["MCA Director DIN Registry<br/>(SEBI LODR 17A Overboarding)"]
        D4["Macroeconomic Signals<br/>(India VIX, FII Flows, RBI Repo)"]
    end

    subgraph QUANT ["2. DETERMINISTIC QUANT ENGINE (POLARS)"]
        Q1["Vectorized Factor Engine<br/>• 6M & 12M Price Momentum<br/>• 30d Realized Volatility<br/>• ROCE / ROE / Sloan Accruals"]
        Q2["Macro Regime Classifier<br/>• Bull / Bear / Volatile / Sideways<br/>• Dynamic Factor Weights & Cash Buffer"]
        Q3["Cross-Sectional Z-Score Ranking<br/>Top Eligible Universe Filtered"]
    end

    subgraph COMMITTEE ["3. 5-AGENT ADVERSARIAL COMMITTEE (LANGGRAPH)"]
        A1["Agent 1: Growth Bull<br/>(Analyzes Deal Pipeline & Margins)"]
        A2["Agent 2: Risk Bear<br/>(Hunts Downside & Debt Risk)"]
        A3["Agent 3: Dialectical Rebuttal<br/>(Concession & Defense Clash)"]
        A4["Agent 4: Forensic Auditor<br/>(Isolated Deception & RPT Analysis)"]
        A5["Agent 5: Portfolio Judge<br/>(0-100 Conviction Score Synthesis)"]
    end

    subgraph FIREWALL ["4. ANTI-HALLUCINATION VERIFICATION FIREWALL"]
        V1["Deterministic Quote Matcher<br/>• Strict Substring Search in Official Transcripts<br/>• Automatic Veto if Quote Fabricated<br/>• Zero Mathematical Hallucination Guarantee"]
    end

    subgraph RISK ["5. ALADDIN-GRADE CRISIS STRESS-TESTING"]
        R1["Multi-Decade Crisis Library<br/>• 2008 Lehman GFC (-59.9%)<br/>• 2013 Taper Tantrum (-18.4%)<br/>• 2018 IL&FS Credit Freeze (-14.8%)<br/>• 2020 COVID Flash Crash (-38.4%)"]
        R2["Factor Sensitivities<br/>• Market Beta | Crude Oil Beta<br/>• USD/INR Beta | RBI Rate Hike Beta<br/>• CVaR 99% Expected Shortfall"]
    end

    subgraph PERSONALIZATION ["6. SEBI RIA CLIENT PERSONALIZATION OVERLAY"]
        P1["cvxpy Discrete Solver (Sub-30ms)<br/>• Whole Shares Only (Knapsack Optimization)<br/>• Employer ESOP Lockout & Factor Rebalance<br/>• SEBI 80% Same-Day Sell Haircut"]
        P2["FIFO Tax-Lot Harvester<br/>• Section 112A ₹1.25L LTCG Exemption Reset<br/>• Saves ₹15,625/yr Tax-Free<br/>• Smart SIP (Buy-Only Zero Friction Inflow)"]
        P3["Cryptographic SHA-256 Audit Trail<br/>1-Tap Broker Order Manifest (Zerodha / Dhan)"]
    end

    INGESTION --> QUANT
    QUANT --> COMMITTEE
    COMMITTEE --> FIREWALL
    FIREWALL --> RISK
    RISK --> PERSONALIZATION
```

---

## 🔍 Stage-by-Stage Breakdown

### Stage 1: Multi-Source Data Ingestion
* **Exchange Market Feeds:** Official corporate-action-adjusted price, volume, and deliverable trade data from the National Stock Exchange (NSE).
* **Earnings Conference Calls:** Complete transcripts of quarterly earnings calls, segmented into management opening remarks and analyst Q&A.
* **Corporate Governance Registry:** Ministry of Corporate Affairs (MCA) Director Identification Numbers (DINs) mapped into a NetworkX knowledge graph to detect SEBI LODR overboarding (>7 listed boards), auditor resignations, and circular Related-Party Transactions (RPTs).
* **Macroeconomic Regime Signals:** Real-time monitoring of India VIX, daily FII/DII net flows, and RBI monetary policy repo rates.

---

### Stage 2: Deterministic Quantitative Engine (Zero-Math Invariant)
* **LLMs Never Compute:** In our architecture, Large Language Models are strictly prohibited from performing arithmetic or calculating returns, position sizes, or correlations.
* **Vectorized Polars LazyFrames:** Computes 6-month & 12-month momentum, 30-day realized volatility, Sloan accrual anomalies, and cross-sectional trailing Z-scores.
* **Macro Regime Tilt:** Dynamically adjusts factor weights:
  * *Bull Regime (Low VIX, Positive FII):* 40% Momentum, 25% Quality, 100% Equity.
  * *High Volatility (VIX > 22):* 40% Low-Vol, 30% Quality, 20% Liquid BeES Cash Buffer.
  * *Crisis / Bear (Negative FII, High Rates):* 35% Quality, 35% Value, 30% Liquid BeES Cash Buffer.

---

### Stage 3: The 5-Agent Adversarial Committee (LangGraph)
Before any stock is admitted into an approved model, it must face a simulated trial across 5 specialized AI roles:
1. **Growth Analyst (Bull):** Analyzes operating leverage, market share expansion, order book TCV, and margin sustainability.
2. **Credit & Risk Officer (Bear):** Challenges debt maturity profiles, raw material inflation, customer concentration, and valuation multiples.
3. **Dialectical Rebuttal Round:** The Bull is forced to concede genuine weaknesses identified by the Bear and present structural defenses.
4. **Isolated Forensic Auditor:** Examines financial notes to accounts, management evasion density during analyst Q&A, and cash flow vs profit divergences. *(Crucial: This agent is isolated and never sees Bull/Bear arguments to prevent confirmation bias).*
5. **Portfolio Judge:** Weighs all evidence, checks governance flags, and assigns an immutable conviction score (0 to 100) and target basket allocation.

---

### Stage 4: Anti-Hallucination Verification Firewall
* **Automated Quote Cross-Referencing:** Every qualitative quote asserted by an agent must match character-by-character against the official exchange transcript.
* **Deterministic Veto:** If an AI agent hallucinates, fabricates, or inaccurately paraphrases a quote, the verification firewall automatically fails the agent and vetoes the stock from entering the portfolio.

---

### Stage 5: Aladdin-Grade Crisis Stress-Testing
Every candidate portfolio is stressed against 7 historical Indian market crises calibrated from 2000 to 2025:
* **2008 Lehman Global Financial Crisis:** Nifty 50 dropped -59.9%; verifies whether defensive anchors (FMCG, low-debt, cash buffer) preserve capital.
* **2013 Taper Tantrum:** Tests balance sheet resilience against sudden 18.5% Rupee depreciation and foreign capital flight.
* **2018 IL&FS NBFC Credit Freeze:** Tests liquidity against domestic credit spreads and shadow-banking contagion.
* **2020 COVID Flash Crash:** Stresses portfolio against a 38.4% liquidity crash in 22 trading sessions.
* **Factor Sensitivity Betas:** Evaluates Market Beta, Crude Oil Beta ($100+ shock), USD/INR Beta, and RBI Rate Hike Beta (+150 bps).

---

### Stage 6: SEBI RIA Client Personalization Overlay (Sub-30ms)
Instead of forcing thousands of clients into identical static baskets (like Smallcase or mutual funds):
* **Discrete Mixed-Integer Solver (`cvxpy`):** Solves the whole-share integer knapsack problem in **20 milliseconds per client account** (no fractional shares exist on NSE/BSE).
* **Employer ESOP Lockout:** If an employee holds company shares (e.g. Infosys or TCS), the system locks that ticker and dynamically reallocates capital across uncorrelated defensive sectors.
* **FIFO Tax-Lot Harvester:** Matches trade lots under Section 45(2A). Automatically utilizes the **Section 112A ₹1,25,000 annual LTCG tax exemption**, resetting the client's cost basis tax-free and delivering up to **₹15,625 in pure annual cash savings**.
* **SEBI 80% Margin Realism:** Incorporates SEBI's peak margin rule (only 80% of same-day sale proceeds available for immediate buys).
* **Fiduciary 1-Tap Execution:** Generates an immutable, SHA-256 cryptographically signed order proposal sent to the client's device for 1-tap authorization via Zerodha / Dhan / Angel One OAuth SDKs.

---

## 🎯 90-Second Google Meet Walkthrough Script

*When presenting this diagram to your team on the call, speak to these key points:*

1. **"The Core Architecture Philosophy:** We have strictly separated the **heavy math** from the **AI language models**. The AI never does arithmetic; all numbers, factor scores, taxes, and share quantities are mathematically proven in Python using Polars and cvxpy."
2. **"The Autonomous Committee:** Instead of asking a single prompt to pick stocks, we run a 5-agent courtroom debate. The Bull and Bear challenge each other, an isolated auditor inspects the books, and an anti-hallucination firewall verifies that every quoted word actually exists in official regulatory filings."
3. **"Aladdin-Grade Stress Testing:** Before any portfolio is deployed, our risk engine tests it against 2008 Lehman, 2020 COVID, and 2013 currency crashes, proving how much capital is protected in extreme market drawdowns."
4. **"The Client Personalization Superpower:** At the client level, our solver runs in 20 milliseconds per account. It locks out company ESOPs, rounds to integer whole shares, and resets ₹1.25 Lakhs of capital gains tax-free every year under Section 112A, saving clients up to ₹15,625 in taxes with one-tap broker authorization."
