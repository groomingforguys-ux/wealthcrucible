# WealthCrucible (Crucible Wealth)
### Institutional Quantitative Engine & Multi-Agent Forensic Architecture for Indian Equities
**Operating Model:** SEBI Registered Research Analyst (RA) Model-Basket Direct Indexing

---

## 🏛️ Executive Overview

**WealthCrucible** is an institutional-grade investment platform specifically engineered for Indian capital markets (NSE/BSE). It shifts the paradigm from static retail baskets (e.g., Smallcase, mutual funds) to **dynamically personalized, tax-aware direct indexing** under a **SEBI Registered Research Analyst (RA)** framework.

Clients retain 100% custody of their assets inside their own brokerage demat accounts (Zerodha, Dhan, Angel One). WealthCrucible computes individualized, integer-share rebalancing proposals incorporating:
- **FIFO Tax-Lot Accounting** (Section 45(2A) of the Income Tax Act)
- **LTCG Exemption Basis Resets** (Section 112A ₹1,25,000 annual exemption = ₹15,625 direct cash savings)
- **Single-Stock & ESOP Lockout Constraints** (with automatic factor redistribution)
- **SEBI 80% Same-Day Sale Proceeds Haircut** & DP exit fee (₹15.93) friction buffers
- **Adversarial Multi-Agent Forensic Committee** with MCA Director DIN Knowledge Graph screening

---

## 👥 Institutional Architecture & Role Specifications

The technical and regulatory documentation is partitioned into specialized handbooks in the `docs/` directory:

| Functional Domain | Domain Scope | Strategic Handbook Link | Focus Areas |
| :--- | :--- | :--- | :--- |
| **Frontend Engineering** | Web & Mobile UI | [docs/FOR_FRONTEND_TEAM.md](file:///c:/Users/gupta/Desktop/wealthcrucible/docs/FOR_FRONTEND_TEAM.md) | FastAPI schema, Swagger docs, Broker OAuth 1-tap rebalance integration, UI widgets |
| **Quantitative Research** | Factors & Risk Models | [docs/FOR_QUANT_TEAM.md](file:///c:/Users/gupta/Desktop/wealthcrucible/docs/FOR_QUANT_TEAM.md) | Factor definitions, Polars Z-scores, cvxpy formulation, backtest harness, `data/sample_portfolio_published.json` |
| **Advisory & Compliance** | SEBI Regulatory | [docs/FOR_ADVISORY_TEAM.md](file:///c:/Users/gupta/Desktop/wealthcrucible/docs/FOR_ADVISORY_TEAM.md) | SEBI RA vs PMS compliance, SHA-256 audit logs, research model baskets, capital tier thresholds |
| **Investor Relations** | Capital & Partnerships | [docs/FOR_INVESTOR_RELATIONS.md](file:///c:/Users/gupta/Desktop/wealthcrucible/docs/FOR_INVESTOR_RELATIONS.md) | Investor whitepaper, 4 uncopyable moats, 500-client empirical simulation proof, pitch Q&A defense |

---

## 🏗️ Core Architecture: Decoupled Global vs. Client Layer

To achieve institutional scale without explosive cloud compute costs, the system strictly decouples the heavy quantitative/LLM workloads from per-client personalizations:

```
┌────────────────────────────────────────────────────────────────────────┐
│  GLOBAL LAYER (Post-Market Close, Computed Once Globally)              │
│  • Nifty 500 Factor Scoring (Momentum, Volatility, Quality in Polars)  │
│  • Macro Regime Classifier (India VIX, FII Outflows, Repo Rate)        │
│  • MCA Director Graph & Forensic Anomaly Screener                      │
│  • 5-Agent Adversarial Committee (LangGraph + Zero-Math Invariant)     │
│  OUTPUT: Published Model Portfolios (SHIELD, CORE, EDGE)               │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│  CLIENT PERSONALIZATION LAYER (Sub-30ms Per Client, On-Demand)         │
│  • Discrete Integer Optimization: Relax → Round → Repair (cvxpy)       │
│  • Tax-Lot Harvester (FIFO Matching, STCG vs LTCG, ₹1.25L Basis Reset) │
│  • Constraint Resolution: ESOP Locks, Cash Allocation, Blacklists      │
│  • SEBI 80% T-Day Margin Haircut & Transaction Friction Deduplication  │
│  OUTPUT: Cryptographically Signed (SHA-256) 1-Tap Rebalance Proposal   │
└────────────────────────────────────────────────────────────────────────┘
```

---

## ⚡ Quickstart & Local Setup

### 1. Prerequisites
- Python 3.11 or 3.12
- Node.js (for optional localtunnel or frontend toolchains)
- Git

### 2. Environment Configuration
Create a `.env` file in the root directory (do **NOT** commit this file):
```bash
cp .env.example .env
```
Fill in your credentials:
```env
OPENROUTER_API_KEY=sk-or-v1-...
DATABASE_URL=sqlite:///./wealthcrucible.db
ENVIRONMENT=development
```

### 3. Virtual Environment & Dependencies
```bash
# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # On Windows PowerShell
# source .venv/bin/activate    # On Linux/macOS

# Install dependencies
pip install -e .
```

### 4. Run Test Suite
Verify that all 14 quantitative and structural unit tests pass:
```bash
pytest tests/
```
Expected output:
```
tests/test_backtest.py ..
tests/test_committee.py ..
tests/test_deception.py .
tests/test_factors.py ..
tests/test_governance.py .
tests/test_optimizer.py ..
tests/test_personalization.py ...
tests/test_regime.py .
============================== 14 passed in 3.45s ==============================
```

### 5. Launch the Application Server
```bash
uvicorn src.api.app:app --host 0.0.0.0 --port 8000 --reload
```

- **Interactive Dashboard:** `http://localhost:8000/`
- **Swagger API Documentation:** `http://localhost:8000/docs`
- **Sample Portfolio JSON:** `http://localhost:8000/sample-portfolio`
- **Simulation Benchmark Data:** `data/simulation_results.json`

### 6. Daily Post-Market Refresh (cron / AWS EventBridge)
```bash
python scripts/daily_refresh.py
```
A single idempotent orchestrator that runs after the close (recommended
**18:30 IST**, matching the NSE Bhavcopy publication window):

1. **Ingest** — fetches the market-date NSE Bhavcopy (if not already cached),
   refreshes stale AMFI NAV parquet caches, then runs `src/ingestion/data_loader.py`
   to rebuild the unified Parquet cache under `data/processed/unified/`.
2. **Reports** — runs `scripts/generate_basket_reports.py` to regenerate the three
   basket reports in `data/output/basket_performance/`. Each report is written to a
   `.tmp` file and then **atomically renamed**, so the live endpoint
   `GET /api/v1/baskets/{basket_id}/performance` never reads a half-written file.
3. **Status** — emits one line of JSON on stdout (also appended to
   `logs/daily_refresh/status.jsonl`):

```json
{"timestamp":"2026-12-11T12:00:00Z","rows_loaded":0,"rebalance_alerts":0,"duration_sec":0.0,"status":"ok"}
```

| Field | Meaning |
| :--- | :--- |
| `timestamp` | UTC ISO-8601 timestamp of the summary |
| `rows_loaded` | Rows in the unified Parquet cache after the refresh |
| `rebalance_alerts` | Total rebalance events across the three regenerated basket reports |
| `duration_sec` | Wall-clock duration of the run |
| `status` | `ok` / `partial` (optional step degraded) / `failed` / `skipped` (lock held) |

Exit code is `1` only when `status` is `failed`. Sample cron entry:

```cron
30 18 * * * cd /srv/wealthcrucible && python scripts/daily_refresh.py >> logs/daily_refresh/cron.log 2>&1
```

For AWS EventBridge Scheduler, point the target at the same command (e.g. via
ECS/Fargate or an EC2 task) with a schedule of `cron(30 18 * * ? *)` and the
timezone `Asia/Kolkata`.

---

## 📊 Key API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Service health status and environment check |
| `GET` | `/api/v1/regime` | Current macroeconomic market regime and factor tilt |
| `GET` | `/api/v1/portfolios` | Published baseline model portfolios (SHIELD, CORE, EDGE) |
| `POST`| `/api/v1/personalize`| Personalized rebalancing proposal for a client profile |
| `POST`| `/api/v1/smart-sip` | Buy-only knapsack capital allocation for fresh cash deposits |
| `POST`| `/api/v1/tax-harvest`| FIFO tax-loss harvesting and Section 112A basis reset |
| `GET` | `/sample-portfolio` | Public JSON endpoint for front-end integration (published models) |

---

## 🛡️ The Zero-Math Invariant (Antigravity Mandate)
WealthCrucible adheres strictly to institutional software safety:
1. **LLMs Never Compute:** Large Language Models are strictly prohibited from calculating returns, volatilities, ratios, or weights.
2. **Deterministic Mathematics:** All numerical operations are computed via Polars, NumPy, and cvxpy.
3. **Verbatim Quote Verification:** Every qualitative thesis asserted by an LLM agent must be cross-referenced against official regulatory filings before a stock is approved.

---

## 🔒 Confidentiality & License
Copyright © 2026 WealthCrucible Technologies Pvt Ltd. All rights reserved.  
Confidential and proprietary. Unauthorized copying, reverse engineering, or distribution is strictly prohibited.
