# Crucible Wealth — Frontend Engineering Handbook
**Confidential | Technical Specification for Web & Mobile UI Integration**

This document outlines how to integrate and build the client-facing UI/Web application against the Crucible Wealth Python backend.

---

## 1. Quickstart: Running the Local Backend

From the project root:
```bash
# 1. Activate virtualenv
.venv\Scripts\activate

# 2. Start FastAPI development server with auto-reload
uvicorn src.api.app:app --host 0.0.0.0 --port 8000 --reload
```
- **Live Interactive API Documentation (Swagger UI):** `http://localhost:8000/docs`
- **Alternative ReDoc Documentation:** `http://localhost:8000/redoc`

### Environment Variables

**Backend (`src/api/app.py`)**

| Variable | Default | Purpose |
| --- | --- | --- |
| `ALLOWED_ORIGINS` | `http://localhost:3000,https://sikkawealth.com,https://www.sikkawealth.com` | Comma-separated CORS allow-list. Set this on the AWS task/instance to the real frontend origins. |

**Frontend (`web/`)**

| Variable | Default | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000` | Origin of the FastAPI backend used by the Next.js bundle. Set it at build time on AWS (e.g. `https://sikkawealth.com`). See `web/.env.example`. |

---

## 2. API Endpoints & Data Contracts

### A. Health & System Status
- **Endpoint:** `GET /api/v1/health`
- **Response:**
```json
{
  "status": "ok",
  "baskets_ready": true
}
```
- `baskets_ready` is `true` when all three pre-generated basket performance
  reports exist under `data/output/basket_performance/`.

- **Endpoint:** `GET /api/v1/health/details`
- **Response:**
```json
{
  "status": "healthy",
  "service": "WealthCrucible Institutional Quant & Agent Engine",
  "primary_model": "anthropic/claude-3.5-sonnet",
  "secondary_model": "deepseek/deepseek-chat",
  "triage_model": "openai/gpt-4o-mini",
  "zero_math_invariant": true
}
```

### A2. Basket Performance Reports (Pre-Generated)
- **Endpoint:** `GET /api/v1/baskets/{basket_id}/performance`
- `basket_id` ∈ `aggressive` | `balanced` | `conservative` (case-insensitive).
- The response is the pre-generated JSON document under
  `data/output/basket_performance/` — the endpoint does **not** run a live
  backtest. Payload includes `equity_curve`, `drawdown_series`, `rebalance_log`,
  `summary_metrics`, `windows` and `methodology_note`.

**Freshness:** these documents are regenerated after market close by
`python scripts/daily_refresh.py` (see §4). Each report is written to a `.tmp`
file and then atomically renamed, so this endpoint never returns a partially
written document — it always returns either the previous or the new complete
report. Poll `generated_at` in the payload if you need to display a "data as
of" stamp.

### B. Sample Model Portfolios (For Web Embedding)
- **Endpoint:** `GET /sample-portfolio`
- **Output:** Contains published model portfolios for **SHIELD**, **CORE**, and **EDGE** baskets, holdings, target weights, sector allocations, and historical backtest metrics (Inception: 1st Oct 2026).
- **Physical File:** `data/sample_portfolio_published.json`

### C. Execute Client Rebalance Proposal
- **Endpoint:** `POST /api/v1/pipeline/rebalance`
- **Request Payload:**
```json
{
  "universe": [
    {"ticker": "TCS", "composite_score": 88.5, "sector": "Information Technology"}
  ],
  "transcripts": {
    "TCS": "Full earnings call transcript text..."
  },
  "macro_snapshot": {
    "india_vix": 14.2,
    "fii_net_flow_cr": 1250.0,
    "rbi_repo_rate": 6.5,
    "market_phase": "BULL_MOMENTUM"
  },
  "portfolio_value": 1000000.0,
  "dry_run": true
}
```

### D. Corporate Governance Knowledge Graph Lookup
- **Endpoint:** `GET /api/v1/governance/{ticker}`
- **Example:** `GET /api/v1/governance/TCS`
- **Response:**
```json
{
  "ticker": "TCS",
  "governance_score": 100,
  "risk_level": "LOW",
  "promoter_pledge_pct": 0.0,
  "busy_directors_count": 0,
  "auditor_risk": "CLEAN",
  "circular_rpt_detected": false,
  "total_rpt_exposure_cr": 0.0,
  "flagged_issues": []
}
```

---

## 3. SEBI RIA 1-Tap Broker SDK Integration (Dhan / Angel One / Kite)

Because Crucible operates under a **SEBI Non-Discretionary RIA model**, the backend does NOT execute orders autonomously on the exchange. Instead, it generates an authorization payload.

### The Rebalance Payload Format
When a rebalance is triggered, the backend emits `broker_payload` containing limit/market orders:
```json
{
  "correlationId": "CRUCIBLE_REBAL_1727600000",
  "ordersCount": 2,
  "orders": [
    {
      "transactionType": "SELL",
      "exchangeSegment": "NSE_EQ",
      "productType": "CNC",
      "tradingSymbol": "WIPRO",
      "quantity": 15,
      "price": 540.0,
      "orderType": "LIMIT"
    },
    {
      "transactionType": "BUY",
      "exchangeSegment": "NSE_EQ",
      "productType": "CNC",
      "tradingSymbol": "TCS",
      "quantity": 2,
      "price": 3520.0,
      "orderType": "LIMIT"
    }
  ]
}
```

### Frontend Flow:
1. Display the **Proposal Card**:
   - Show drift %, estimated tax impact, and transaction costs.
   - Show suitability rationale generated by the fiduciary engine.
2. User taps **"Authorize & Execute"**:
   - Call the broker gateway (e.g., Smallcase Gateway SDK, DhanHQ `/orders/basket`, or Angel One SmartAPI batch orders).
   - If broker token is expired, trigger OAuth re-auth modal.

---

## 4. Daily Data Refresh (Ops)

The backend serves **pre-generated** basket performance reports. They are
refreshed after market close by a single idempotent script:

```bash
python scripts/daily_refresh.py
```

| Step | What happens |
| :--- | :--- |
| Ingest | Fetches the market-date NSE Bhavcopy (if not cached), refreshes stale AMFI NAV parquet caches, then runs `src/ingestion/data_loader.py` to rebuild the unified Parquet cache (`data/processed/unified/`). |
| Reports | Runs `scripts/generate_basket_reports.py` to regenerate the three reports in `data/output/basket_performance/` — each written `.tmp` then atomically renamed. |
| Status | Emits one line of JSON on stdout (appended to `logs/daily_refresh/status.jsonl`). |

Status line contract:

```json
{"timestamp":"2026-12-11T11:12:44Z","rows_loaded":80600,"rebalance_alerts":30,"duration_sec":14.59,"status":"ok"}
```

| Field | Meaning |
| :--- | :--- |
| `timestamp` | UTC ISO-8601 timestamp of the summary |
| `rows_loaded` | Rows in the unified Parquet cache after the refresh |
| `rebalance_alerts` | Total rebalance events across the three regenerated basket reports |
| `duration_sec` | Wall-clock duration of the run |
| `status` | `ok` / `partial` (optional step degraded) / `failed` / `skipped` (lock held by a concurrent run) |

Exit code is `1` only when `status` is `failed`. Schedule it via cron
(`30 18 * * *`, Asia/Kolkata) or an AWS EventBridge Scheduler target.

**Frontend impact:** none. The API contract is unchanged and the refresh is
atomic, so the UI never sees a partially updated report.
