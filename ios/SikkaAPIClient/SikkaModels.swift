// SikkaModels.swift
// WealthCrucible iOS API Client — Codable Models
// Generated from docs/IOS_API_CONTRACT.md

import Foundation

// MARK: - Common Error

public struct APIError: Codable, Error, LocalizedError {
    public let detail: String
    public let code: String

    public var errorDescription: String? {
        "\(code): \(detail)"
    }

    public var isDBUnavailable: Bool {
        code == "DB_UNAVAILABLE"
    }
}

// MARK: - 1. Health Check

public struct HealthResponse: Codable, Sendable {
    public let status: String
    public let basketsReady: Bool

    enum CodingKeys: String, CodingKey {
        case status
        case basketsReady = "baskets_ready"
    }
}

// MARK: - 2. Basket Performance

public struct BasketPerformanceResponse: Codable, Sendable {
    public let basketId: String
    public let asOf: String
    public let equityCurve: [EquityPoint]
    public let drawdownSeries: [DrawdownPoint]
    public let rebalanceLog: [RebalanceLogEntry]
    public let summaryMetrics: SummaryMetrics
    public let windows: RollingWindows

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

public struct EquityPoint: Codable, Sendable {
    public let date: String
    public let value: Double
}

public struct DrawdownPoint: Codable, Sendable {
    public let date: String
    public let drawdownPct: Double

    enum CodingKeys: String, CodingKey {
        case date
        case drawdownPct = "drawdown_pct"
    }
}

public struct RebalanceLogEntry: Codable, Sendable {
    public let date: String
    public let action: String
    public let turnoverPct: Double

    enum CodingKeys: String, CodingKey {
        case date, action
        case turnoverPct = "turnover_pct"
    }
}

public struct SummaryMetrics: Codable, Sendable {
    public let cagrPct: Double
    public let volatilityPct: Double
    public let sharpe: Double
    public let sortino: Double
    public let maxDrawdownPct: Double
    public let calmar: Double
    public let winRatePct: Double
    public let avgWinPct: Double
    public let avgLossPct: Double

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

public struct RollingWindows: Codable, Sendable {
    public let window1m: WindowMetrics
    public let window3m: WindowMetrics
    public let window6m: WindowMetrics
    public let window1y: WindowMetrics
    public let window3y: WindowMetrics

    enum CodingKeys: String, CodingKey {
        case window1m = "1m"
        case window3m = "3m"
        case window6m = "6m"
        case window1y = "1y"
        case window3y = "3y"
    }
}

public struct WindowMetrics: Codable, Sendable {
    public let returnPct: Double
    public let volatilityPct: Double

    enum CodingKeys: String, CodingKey {
        case returnPct = "return_pct"
        case volatilityPct = "volatility_pct"
    }
}

public enum BasketID: String, Codable, CaseIterable, Sendable {
    case aggressive
    case balanced
    case conservative
}

// MARK: - 3. Build Portfolio

public struct PortfolioBuildRequest: Codable, Sendable {
    public let goal: String
    public let horizonYears: Int
    public let riskAppetite: RiskAppetite
    public let lumpSum: Double
    public let monthlySip: Double

    public init(
        goal: String,
        horizonYears: Int,
        riskAppetite: RiskAppetite,
        lumpSum: Double,
        monthlySip: Double
    ) {
        self.goal = goal.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        self.horizonYears = horizonYears
        self.riskAppetite = riskAppetite
        self.lumpSum = max(0, lumpSum)
        self.monthlySip = max(0, monthlySip)
    }

    enum CodingKeys: String, CodingKey {
        case goal
        case horizonYears = "horizon_years"
        case riskAppetite = "risk_appetite"
        case lumpSum = "lump_sum"
        case monthlySip = "monthly_sip"
    }
}

public enum RiskAppetite: String, Codable, CaseIterable, Sendable {
    case conservative
    case moderate
    case aggressive
}

public struct PortfolioBuildResponse: Codable, Sendable {
    public let baseBasket: BaseBasket
    public let horizonAdjustment: String
    public let equityPct: Double
    public let debtPct: Double
    public let goldPct: Double
    public let totalCapitalInr: Double
    public let totalMonthlySipInr: Double
    public let sleeves: [SleeveAllocation]
    public let disclaimer: String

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

public enum BaseBasket: String, Codable, Sendable {
    case conservative = "CONSERVATIVE"
    case balanced = "BALANCED"
    case aggressive = "AGGRESSIVE"
}

public struct SleeveAllocation: Codable, Sendable {
    public let sleeve: String
    public let targetWeightPct: Double
    public let lumpSumInr: Double
    public let monthlySipInr: Double

    enum CodingKeys: String, CodingKey {
        case sleeve
        case targetWeightPct = "target_weight_pct"
        case lumpSumInr = "lump_sum_inr"
        case monthlySipInr = "monthly_sip_inr"
    }
}

// MARK: - 4. Rebalance Portfolio

public struct RebalanceRequest: Codable, Sendable {
    public let targetWeights: [String: Double]
    public let currentHoldings: [HoldingInput]
    public let driftBandPct: Double
    public let incomingSip: Double

    public init(
        targetWeights: [String: Double],
        currentHoldings: [HoldingInput],
        driftBandPct: Double,
        incomingSip: Double = 0
    ) {
        self.targetWeights = targetWeights
        self.currentHoldings = currentHoldings
        self.driftBandPct = driftBandPct
        self.incomingSip = max(0, incomingSip)
    }

    enum CodingKeys: String, CodingKey {
        case targetWeights = "target_weights"
        case currentHoldings = "current_holdings"
        case driftBandPct = "drift_band_pct"
        case incomingSip = "incoming_sip"
    }
}

public struct HoldingInput: Codable, Sendable {
    public let symbol: String
    public let units: Double
    public let avgCost: Double
    public let currentPrice: Double

    public init(symbol: String, units: Double, avgCost: Double, currentPrice: Double) {
        self.symbol = symbol
        self.units = max(0, units)
        self.avgCost = max(0, avgCost)
        self.currentPrice = max(0, currentPrice)
    }

    enum CodingKeys: String, CodingKey {
        case symbol, units
        case avgCost = "avg_cost"
        case currentPrice = "current_price"
    }
}

public struct RebalanceResponse: Codable, Sendable {
    public let needsRebalance: Bool
    public let orders: [Order]
    public let postRebalanceWeights: [String: Double]
    public let totalPortfolioValue: Double
    public let cashDeployedInr: Double
    public let cashRemainingInr: Double
    public let estimatedTurnoverPct: Double
    public let estimatedCostBps: Double
    public let driftDetails: [String: DriftDetail]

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

public struct Order: Codable, Sendable {
    public let symbol: String
    public let action: OrderAction
    public let amountInr: Double
    public let units: Double
    public let currentWeightPct: Double
    public let targetWeightPct: Double

    enum CodingKeys: String, CodingKey {
        case symbol, action
        case amountInr = "amount_inr"
        case units
        case currentWeightPct = "current_weight_pct"
        case targetWeightPct = "target_weight_pct"
    }
}

public enum OrderAction: String, Codable, Sendable {
    case buy = "BUY"
    case sell = "SELL"
}

public struct DriftDetail: Codable, Sendable {
    public let currentWeightPct: Double
    public let targetWeightPct: Double
    public let driftPct: Double
    public let withinBand: Bool

    enum CodingKeys: String, CodingKey {
        case currentWeightPct = "current_weight_pct"
        case targetWeightPct = "target_weight_pct"
        case driftPct = "drift_pct"
        case withinBand = "within_band"
    }
}

// MARK: - 5. Daily Refresh Status

public struct RefreshStatusResponse: Codable, Sendable {
    public let status: RefreshStatus
    public let message: String?
    public let lastRun: String?
    public let stage: String?
    public let details: String?
    public let raw: [String: AnyCodable]?

    enum CodingKeys: String, CodingKey {
        case status, message
        case lastRun = "last_run"
        case stage, details, raw
    }
}

public enum RefreshStatus: String, Codable, Sendable {
    case ok
    case noLog = "no_log"
    case emptyLog = "empty_log"
    case parseError = "parse_error"
    case error
}

// Heterogeneous dictionary support for `raw` field
public struct AnyCodable: Codable, Sendable, @unchecked Sendable {
    public let value: Any

    public init(_ value: Any) { self.value = value }

    public init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        if let bool = try? container.decode(Bool.self) { value = bool }
        else if let int = try? container.decode(Int.self) { value = int }
        else if let double = try? container.decode(Double.self) { value = double }
        else if let string = try? container.decode(String.self) { value = string }
        else if let array = try? container.decode([AnyCodable].self) { value = array.map { $0.value } }
        else if let dict = try? container.decode([String: AnyCodable].self) { value = dict.mapValues { $0.value } }
        else { value = NSNull() }
    }

    public func encode(to encoder: Encoder) throws {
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

// MARK: - HTTP Error Wrapper (for non-2xx responses)

public struct HTTPError: Error, LocalizedError {
    public let statusCode: Int
    public let data: Data?
    public let apiError: APIError?

    public var errorDescription: String? {
        if let apiError {
            return "HTTP \(statusCode): \(apiError.detail) (\(apiError.code))"
        }
        return "HTTP \(statusCode): \(String(data: data ?? Data(), encoding: .utf8) ?? "Unknown error")"
    }

    public var isDBUnavailable: Bool {
        apiError?.isDBUnavailable ?? false
    }
}

private extension APIError {
    var isDBUnavailable: Bool { code == "DB_UNAVAILABLE" }
}