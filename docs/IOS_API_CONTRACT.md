# iOS API Contract — WealthCrucible Institutional Engine

**Version:** 0.1.0  
**Base URL:** `https://api.sikkawealth.com` (production) / `http://localhost:8000` (dev)  
**Content-Type:** `application/json`  
**Auth:** None required for public endpoints; ops endpoints require OIDC session cookie.

---

## Common Error Response

All endpoints may return **503 Service Unavailable** when the database is unreachable:

```json
{
  "detail": "Database temporarily unreachable",
  "code": "DB_UNAVAILABLE"
}
```

Swift type:
```swift
struct APIError: Codable {
    let detail: String
    let code: String
}
```

---

## 1. Health Check

**GET** `/api/v1/health`

Lightweight deployment health probe. Reports whether pre-generated basket performance reports are present on disk.

### Response 200 OK

```json
{
  "status": "ok",
  "baskets_ready": true
}
```

### Swift Types

```swift
struct HealthResponse: Codable {
    let status: String           // "ok"
    let basketsReady: Bool       // true if all three basket reports exist
    
    enum CodingKeys: String, CodingKey {
        case status
        case basketsReady = "baskets_ready"
    }
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200  | Healthy |
| 503  | DB_UNAVAILABLE (database connection failure) |

---

## 2. Basket Performance

**GET** `/api/v1/baskets/{basket_id}/performance`

Returns pre-generated basket performance report (equity curve, drawdowns, rebalance log, summary metrics, rolling windows). Reports are generated offline via `scripts/generate_basket_reports.py`.

### Path Parameter

| Name | Type | Values |
|------|------|--------|
| `basket_id` | string | `"aggressive"`, `"balanced"`, `"conservative"` (case-insensitive) |

Maps internally to: `aggressive` → `EDGE`, `balanced` → `CORE`, `conservative` → `SHIELD`.

### Response 200 OK

```json
{
  "basket_id": "balanced",
  "as_of": "2026-10-05",
  "equity_curve": [
    { "date": "2024-01-31", "value": 100.0 },
    { "date": "2024-02-29", "value": 102.3 }
  ],
  "drawdown_series": [
    { "date": "2024-01-31", "drawdown_pct": 0.0 },
    { "date": "2024-02-29", "drawdown_pct": -1.2 }
  ],
  "rebalance_log": [
    { "date": "2024-03-31", "action": "rebalance", "turnover_pct": 8.5 }
  ],
  "summary_metrics": {
    "cagr_pct": 14.2,
    "volatility_pct": 11.8,
    "sharpe": 0.95,
    "sortino": 1.32,
    "max_drawdown_pct": -12.4,
    "calmar": 1.14,
    "win_rate_pct": 62.0,
    "avg_win_pct": 2.1,
    "avg_loss_pct": -1.4
  },
  "windows": {
    "1m": { "return_pct": 1.2, "volatility_pct": 9.8 },
    "3m": { "return_pct": 3.5, "volatility_pct": 10.2 },
    "6m": { "return_pct": 7.1, "volatility_pct": 11.0 },
    "1y": { "return_pct": 13.8, "volatility_pct": 11.5 },
    "3y": { "return_pct": 14.2, "volatility_pct": 11.8 }
  }
}
```

### Response 404 Not Found

```json
{
  "detail": "Unknown basket 'invalid'. Valid: aggressive, balanced, conservative"
}
```

### Response 404 (Report Missing)

```json
{
  "detail": "Performance report for 'balanced' not found. Run generate_basket_reports.py first."
}
```

### Swift Types

```swift
struct BasketPerformanceResponse: Codable {
    let basketId: String
    let asOf: String
    let equityCurve: [EquityPoint]
    let drawdownSeries: [DrawdownPoint]
    let rebalanceLog: [RebalanceLogEntry]
    let summaryMetrics: SummaryMetrics
    let windows: RollingWindows
    
    enum CodingKeys: String, CodingKey {
        case basketId = "basket_id"
        case asOf = "as_of"
        case equityCurve = "equity_curve"
        case drawdownSeries = "drawdown_series"
        case rebalanceLog = "rebalance_log"
        case summaryMetrics = "summary_metrics"
        case windows
    }
}

struct EquityPoint: Codable {
    let date: String
    let value: Double
}

struct DrawdownPoint: Codable {
    let date: String
    let drawdownPct: Double
    
    enum CodingKeys: String, CodingKey {
        case date
        case drawdownPct = "drawdown_pct"
    }
}

struct RebalanceLogEntry: Codable {
    let date: String
    let action: String
    let turnoverPct: Double
    
    enum CodingKeys: String, CodingKey {
        case date, action
        case turnoverPct = "turnover_pct"
    }
}

struct SummaryMetrics: Codable {
    let cagrPct: Double
    let volatilityPct: Double
    let sharpe: Double
    let sortino: Double
    let maxDrawdownPct: Double
    let calmar: Double
    let winRatePct: Double
    let avgWinPct: Double
    let avgLossPct: Double
    
    enum CodingKeys: String, CodingKey {
        case cagrPct = "cagr_pct"
        case volatilityPct = "volatility_pct"
        case sharpe, sortino
        case maxDrawdownPct = "max_drawdown_pct"
        case calmar
        case winRatePct = "win_rate_pct"
        case avgWinPct = "avg_win_pct"
        case avgLossPct = "avg_loss_pct"
    }
}

struct RollingWindows: Codable {
    let window1m: WindowMetrics
    let window3m: WindowMetrics
    let window6m: WindowMetrics
    let window1y: WindowMetrics
    let window3y: WindowMetrics
    
    enum CodingKeys: String, CodingKey {
        case window1m = "1m"
        case window3m = "3m"
        case window6m = "6m"
        case window1y = "1y"
        case window3y = "3y"
    }
}

struct WindowMetrics: Codable {
    let returnPct: Double
    let volatilityPct: Double
    
    enum CodingKeys: String, CodingKey {
        case returnPct = "return_pct"
        case volatilityPct = "volatility_pct"
    }
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200  | Success |
| 404  | Invalid basket_id or report not generated |
| 500  | Corrupted report file |
| 503  | DB_UNAVAILABLE |

---

## 3. Build Portfolio

**POST** `/api/v1/portfolio/build`

Deterministic portfolio construction from user profile. Maps risk appetite + horizon to base basket (CONSERVATIVE / BALANCED / AGGRESSIVE), applies horizon adjustment, outputs sleeve-level target weights, rupee amounts, and SIP splits.

### Request Body

```json
{
  "goal": "retirement",
  "horizon_years": 10,
  "risk_appetite": "moderate",
  "lump_sum": 1000000,
  "monthly_sip": 50000
}
```

### Field Constraints

| Field | Type | Constraints |
|-------|------|-------------|
| `goal` | string | Non-empty, trimmed, lowercased (e.g., "retirement", "wealth_creation", "child_education", "home_purchase", "emergency_fund", "tax_saving", "other") |
| `horizon_years` | integer | 1–40 |
| `risk_appetite` | string | Enum: `"conservative"`, `"moderate"`, `"aggressive"` |
| `lump_sum` | number | ≥ 0 (INR) |
| `monthly_sip` | number | ≥ 0 (INR) |

### Response 200 OK

```json
{
  "base_basket": "BALANCED",
  "horizon_adjustment": "Medium horizon (10Y): equity boosted by 5%",
  "equity_pct": 60.0,
  "debt_pct": 35.0,
  "gold_pct": 5.0,
  "total_capital_inr": 1000000,
  "total_monthly_sip_inr": 50000,
  "sleeves": [
    {
      "sleeve": "large_cap",
      "target_weight_pct": 24.0,
      "lump_sum_inr": 240000,
      "monthly_sip_inr": 12000
    },
    {
      "sleeve": "mid_cap",
      "target_weight_pct": 15.0,
      "lump_sum_inr": 150000,
      "monthly_sip_inr": 7500
    },
    {
      "sleeve": "small_cap",
      "target_weight_pct": 9.0,
      "lump_sum_inr": 90000,
      "monthly_sip_inr": 4500
    },
    {
      "sleeve": "flexi_cap",
      "target_weight_pct": 6.0,
      "lump_sum_inr": 60000,
      "monthly_sip_inr": 3000
    },
    {
      "sleeve": "international",
      "target_weight_pct": 6.0,
      "lump_sum_inr": 60000,
      "monthly_sip_inr": 3000
    },
    {
      "sleeve": "short_duration",
      "target_weight_pct": 17.5,
      "lump_sum_inr": 175000,
      "monthly_sip_inr": 8750
    },
    {
      "sleeve": "corporate_bond",
      "target_weight_pct": 10.5,
      "lump_sum_inr": 105000,
      "monthly_sip_inr": 5250
    },
    {
      "sleeve": "gilt",
      "target_weight_pct": 7.0,
      "lump_sum_inr": 70000,
      "monthly_sip_inr": 3500
    },
    {
      "sleeve": "gold_etf",
      "target_weight_pct": 5.0,
      "lump_sum_inr": 50000,
      "monthly_sip_inr": 2500
    }
  ],
  "disclaimer": "This is a model portfolio for research subscription under SEBI RA framework. Execution is non-discretionary and performed directly by the client in their own Demat. Past performance is not indicative of future results. Consult a SEBI-registered Investment Adviser before investing."
}
```

### Response 422 Unprocessable Entity

```json
{
  "detail": "goal cannot be empty"
}
```

### Swift Types

```swift
struct PortfolioBuildRequest: Codable {
    let goal: String
    let horizonYears: Int
    let riskAppetite: RiskAppetite
    let lumpSum: Double
    let monthlySip: Double
    
    enum CodingKeys: String, CodingKey {
        case goal
        case horizonYears = "horizon_years"
        case riskAppetite = "risk_appetite"
        case lumpSum = "lump_sum"
        case monthlySip = "monthly_sip"
    }
}

enum RiskAppetite: String, Codable, CaseIterable {
    case conservative
    case moderate
    case aggressive
}

struct PortfolioBuildResponse: Codable {
    let baseBasket: BaseBasket
    let horizonAdjustment: String
    let equityPct: Double
    let debtPct: Double
    let goldPct: Double
    let totalCapitalInr: Double
    let totalMonthlySipInr: Double
    let sleeves: [SleeveAllocation]
    let disclaimer: String
    
    enum CodingKeys: String, CodingKey {
        case baseBasket = "base_basket"
        case horizonAdjustment = "horizon_adjustment"
        case equityPct = "equity_pct"
        case debtPct = "debt_pct"
        case goldPct = "gold_pct"
        case totalCapitalInr = "total_capital_inr"
        case totalMonthlySipInr = "total_monthly_sip_inr"
        case sleeves, disclaimer
    }
}

enum BaseBasket: String, Codable {
    case conservative = "CONSERVATIVE"
    case balanced = "BALANCED"
    case aggressive = "AGGRESSIVE"
}

struct SleeveAllocation: Codable {
    let sleeve: String
    let targetWeightPct: Double
    let lumpSumInr: Double
    let monthlySipInr: Double
    
    enum CodingKeys: String, CodingKey {
        case sleeve
        case targetWeightPct = "target_weight_pct"
        case lumpSumInr = "lump_sum_inr"
        case monthlySipInr = "monthly_sip_inr"
    }
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200  | Success |
| 422  | Validation error (empty goal, horizon out of range, invalid risk_appetite, negative amounts) |
| 500  | Internal computation failure |
| 503  | DB_UNAVAILABLE |

---

## 4. Rebalance Portfolio

**POST** `/api/v1/portfolio/rebalance`

Smart cash-flow aware rebalancing for model baskets. Computes drift, allocates incoming SIP to underweight positions first (minimize sells/tax), generates structured BUY/SELL orders.

### Request Body

```json
{
  "target_weights": {
    "AMFI_152358": 15.0,
    "AMFI_151895": 12.5,
    "RELIANCE": 8.0,
    "HDFCBANK": 10.0,
    "ICICIBANK": 9.0,
    "TCS": 7.5,
    "INFY": 7.0,
    "GOLDBEES": 5.0,
    "BHARATBOND": 12.0,
    "SBIGILT": 8.0,
    "HDFCSHORT": 6.0
  },
  "current_holdings": [
    {
      "symbol": "AMFI_152358",
      "units": 12500,
      "avg_cost": 118.5,
      "current_price": 132.4
    },
    {
      "symbol": "AMFI_151895",
      "units": 9800,
      "avg_cost": 142.0,
      "current_price": 155.2
    }
    // ... all holdings
  ],
  "drift_band_pct": 5.0,
  "incoming_sip": 50000
}
```

### Field Constraints

| Field | Type | Constraints |
|-------|------|-------------|
| `target_weights` | object<string, number> | Must sum to 100.0% (±1e-6) |
| `current_holdings` | array | Each holding requires: `symbol` (string), `units` (≥0), `avg_cost` (≥0), `current_price` (>0) |
| `drift_band_pct` | number | >0, ≤50 (percentage points) |
| `incoming_sip` | number | ≥0 (INR), default 0 |

### Response 200 OK

```json
{
  "needs_rebalance": true,
  "orders": [
    {
      "symbol": "AMFI_152358",
      "action": "BUY",
      "amount_inr": 58000.0,
      "units": 438.0649,
      "current_weight_pct": 12.3,
      "target_weight_pct": 15.0
    },
    {
      "symbol": "BHARATBOND",
      "action": "SELL",
      "amount_inr": 8000.0,
      "units": 82.4742,
      "current_weight_pct": 13.5,
      "target_weight_pct": 12.0
    }
  ],
  "post_rebalance_weights": {
    "AMFI_152358": 15.0,
    "AMFI_151895": 12.5,
    "RELIANCE": 8.0,
    "HDFCBANK": 10.0,
    "ICICIBANK": 9.0,
    "TCS": 7.5,
    "INFY": 7.0,
    "GOLDBEES": 5.0,
    "BHARATBOND": 12.0,
    "SBIGILT": 8.0,
    "HDFCSHORT": 6.0
  },
  "total_portfolio_value": 12500000,
  "cash_deployed_inr": 50000,
  "cash_remaining_inr": 0,
  "estimated_turnover_pct": 0.53,
  "estimated_cost_bps": 10.3,
  "drift_details": {
    "AMFI_152358": {
      "current_weight_pct": 12.3,
      "target_weight_pct": 15.0,
      "drift_pct": -2.7,
      "within_band": true
    },
    "BHARATBOND": {
      "current_weight_pct": 13.5,
      "target_weight_pct": 12.0,
      "drift_pct": 1.5,
      "within_band": true
    }
  }
}
```

### Response 200 OK (No Rebalance Needed)

```json
{
  "needs_rebalance": false,
  "orders": [],
  "post_rebalance_weights": { "AMFI_152358": 15.0, "...": "..." },
  "total_portfolio_value": 12500000,
  "cash_deployed_inr": 0,
  "cash_remaining_inr": 50000,
  "estimated_turnover_pct": 0.0,
  "estimated_cost_bps": 0.0,
  "drift_details": { "...": { "current_weight_pct": 15.0, "target_weight_pct": 15.0, "drift_pct": 0.0, "within_band": true } }
}
```

### Response 422 Unprocessable Entity

```json
{
  "detail": "target_weights must sum to 100%, got 98.50%"
}
```

### Swift Types

```swift
struct RebalanceRequest: Codable {
    let targetWeights: [String: Double]
    let currentHoldings: [HoldingInput]
    let driftBandPct: Double
    let incomingSip: Double
    
    enum CodingKeys: String, CodingKey {
        case targetWeights = "target_weights"
        case currentHoldings = "current_holdings"
        case driftBandPct = "drift_band_pct"
        case incomingSip = "incoming_sip"
    }
}

struct HoldingInput: Codable {
    let symbol: String
    let units: Double
    let avgCost: Double
    let currentPrice: Double
    
    enum CodingKeys: String, CodingKey {
        case symbol, units
        case avgCost = "avg_cost"
        case currentPrice = "current_price"
    }
}

struct RebalanceResponse: Codable {
    let needsRebalance: Bool
    let orders: [Order]
    let postRebalanceWeights: [String: Double]
    let totalPortfolioValue: Double
    let cashDeployedInr: Double
    let cashRemainingInr: Double
    let estimatedTurnoverPct: Double
    let estimatedCostBps: Double
    let driftDetails: [String: DriftDetail]
    
    enum CodingKeys: String, CodingKey {
        case needsRebalance = "needs_rebalance"
        case orders
        case postRebalanceWeights = "post_rebalance_weights"
        case totalPortfolioValue = "total_portfolio_value"
        case cashDeployedInr = "cash_deployed_inr"
        case cashRemainingInr = "cash_remaining_inr"
        case estimatedTurnoverPct = "estimated_turnover_pct"
        case estimatedCostBps = "estimated_cost_bps"
        case driftDetails = "drift_details"
    }
}

struct Order: Codable {
    let symbol: String
    let action: OrderAction
    let amountInr: Double
    let units: Double
    let currentWeightPct: Double
    let targetWeightPct: Double
    
    enum CodingKeys: String, CodingKey {
        case symbol, action
        case amountInr = "amount_inr"
        case units
        case currentWeightPct = "current_weight_pct"
        case targetWeightPct = "target_weight_pct"
    }
}

enum OrderAction: String, Codable {
    case buy = "BUY"
    case sell = "SELL"
}

struct DriftDetail: Codable {
    let currentWeightPct: Double
    let targetWeightPct: Double
    let driftPct: Double
    let withinBand: Bool
    
    enum CodingKeys: String, CodingKey {
        case currentWeightPct = "current_weight_pct"
        case targetWeightPct = "target_weight_pct"
        case driftPct = "drift_pct"
        case withinBand = "within_band"
    }
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200  | Success (with or without rebalance needed) |
| 422  | Validation error (weights don't sum to 100%, invalid holdings, drift band out of range) |
| 500  | Internal computation failure |
| 503  | DB_UNAVAILABLE |

---

## 5. Daily Refresh Status

**GET** `/api/v1/ops/refresh-status`

Returns the latest daily refresh status from `logs/daily_refresh/status.jsonl`. Lightweight endpoint for ops dashboard / mobile monitoring.

### Response 200 OK (Success)

```json
{
  "status": "ok",
  "last_run": "2026-10-05T06:30:12Z",
  "stage": "completed",
  "details": "All pipelines completed successfully",
  "raw": {
    "timestamp": "2026-10-05T06:30:12Z",
    "stage": "completed",
    "details": "All pipelines completed successfully",
    "duration_seconds": 1423,
    "records_processed": 4821
  }
}
```

### Response 200 OK (Log Missing)

```json
{
  "status": "no_log",
  "message": "Daily refresh status log not found",
  "last_run": null,
  "stage": null,
  "details": null
}
```

### Response 200 OK (Empty Log)

```json
{
  "status": "empty_log",
  "message": "Status log exists but is empty",
  "last_run": null,
  "stage": null,
  "details": null
}
```

### Response 200 OK (Parse Error)

```json
{
  "status": "parse_error",
  "message": "Failed to parse last log entry as JSON",
  "last_run": null,
  "stage": null,
  "details": null
}
```

### Response 200 OK (Read Error)

```json
{
  "status": "error",
  "message": "Failed to read refresh status: [error details]",
  "last_run": null,
  "stage": null,
  "details": null
}
```

### Swift Types

```swift
struct RefreshStatusResponse: Codable {
    let status: RefreshStatus
    let message: String?
    let lastRun: String?
    let stage: String?
    let details: String?
    let raw: [String: AnyCodable]?
    
    enum CodingKeys: String, CodingKey {
        case status, message
        case lastRun = "last_run"
        case stage, details, raw
    }
}

enum RefreshStatus: String, Codable {
    case ok
    case noLog = "no_log"
    case emptyLog = "empty_log"
    case parseError = "parse_error"
    case error
}

// Helper for heterogeneous raw dict
struct AnyCodable: Codable {
    let value: Any
    
    init(_ value: Any) { self.value = value }
    
    init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        if let bool = try? container.decode(Bool.self) { value = bool }
        else if let int = try? container.decode(Int.self) { value = int }
        else if let double = try? container.decode(Double.self) { value = double }
        else if let string = try? container.decode(String.self) { value = string }
        else if let array = try? container.decode([AnyCodable].self) { value = array.map { $0.value } }
        else if let dict = try? container.decode([String: AnyCodable].self) { value = dict.mapValues { $0.value } }
        else { value = NSNull() }
    }
    
    func encode(to encoder: Encoder) throws {
        var container = encoder.singleValueContainer()
        switch value {
        case let bool as Bool: try container.encode(bool)
        case let int as Int: try container.encode(int)
        case let double as Double: try container.encode(double)
        case let string as String: try container.encode(string)
        case let array as [Any]: try container.encode(array.map(AnyCodable.init))
        case let dict as [String: Any]: try container.encode(dict.mapValues(AnyCodable.init))
        default: try container.encodeNil()
        }
    }
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200  | Always returns 200 (status in JSON body) |
| 503  | DB_UNAVAILABLE |

---

## Quick Reference: All 5 Endpoints

| Method | Path | Auth | Primary Use |
|--------|------|------|-------------|
| GET | `/api/v1/health` | None | App startup health check |
| GET | `/api/v1/baskets/{basket_id}/performance` | None | Performance charts screen |
| POST | `/api/v1/portfolio/build` | None | Onboarding / goal setup |
| POST | `/api/v1/portfolio/rebalance` | None | Rebalance preview / execute |
| GET | `/api/v1/ops/refresh-status` | OIDC cookie | Ops monitoring (staff only) |

---

## Notes for iOS Implementation

1. **No authentication** required for the first 4 endpoints — they are public read/write.
2. **`/ops/refresh-status`** requires the OIDC session cookie (staff only). Mobile app should not call this unless user is authenticated as ops staff.
3. All monetary values are in **INR** (Indian Rupees) as `Double` / `Decimal`.
4. Percentages are **basis-point precise** (e.g., `5.0` = 5%, not 0.05).
5. Dates are **ISO 8601** strings (`YYYY-MM-DD` or `YYYY-MM-DDTHH:mm:ssZ`).
6. The `503 DB_UNAVAILABLE` error is global — implement a retry-with-backoff + user-facing banner.
7. Portfolio build is **deterministic** — same input always yields same output. Cache aggressively.
8. Rebalance `target_weights` must come from a prior `/portfolio/build` call (sleeve-level) or manual model basket weights.