// SikkaAPIClient.swift
// WealthCrucible iOS API Client — async/await URLSession Client
// Generated from docs/IOS_API_CONTRACT.md

import Foundation

/// Async/await HTTP client for WealthCrucible API v1
///
/// ```swift
/// let client = SikkaAPIClient(baseURL: "https://api.sikkawealth.com")
/// let health = try await client.checkHealth()
/// print(health.status, health.basketsReady)
/// ```
public final class SikkaAPIClient: @unchecked Sendable {
    public let baseURL: URL
    public let session: URLSession
    public let decoder: JSONDecoder
    public let encoder: JSONEncoder

    /// Create a client with custom base URL and URLSession
    /// - Parameters:
    ///   - baseURL: Base API URL (default: `https://sikkawealth.com`)
    ///   - session: URLSession for network requests (default: `.shared`)
    ///   - timeout: Request timeout in seconds (default: 30)
    public init(
        baseURL: String = "https://sikkawealth.com",
        session: URLSession = .shared,
        timeout: TimeInterval = 30
    ) {
        guard let url = URL(string: baseURL) else {
            fatalError("Invalid baseURL: \(baseURL)")
        }
        self.baseURL = url
        self.session = session

        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        decoder.dateDecodingStrategy = .iso8601
        self.decoder = decoder

        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        encoder.dateEncodingStrategy = .iso8601
        self.encoder = encoder

        // Configure session timeout
        session.configuration.timeoutIntervalForRequest = timeout
        session.configuration.timeoutIntervalForResource = timeout * 2
    }

    // MARK: - Internal Request Helpers

    private func request<T: Decodable>(
        _ path: String,
        method: String = "GET",
        body: (some Encodable)? = nil,
        queryItems: [URLQueryItem] = [],
        as type: T.Type = T.self
    ) async throws -> T {
        var components = URLComponents(url: baseURL.appendingPathComponent(path), resolvingAgainstBaseURL: false)!
        if !queryItems.isEmpty {
            components.queryItems = queryItems
        }

        var request = URLRequest(url: components.url!)
        request.httpMethod = method
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("WealthCrucible-iOS/1.0", forHTTPHeaderField: "User-Agent")

        if let body {
            request.httpBody = try encoder.encode(body)
        }

        let (data, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse else {
            throw URLError(.badServerResponse)
        }

        // Handle non-2xx responses
        guard (200...299).contains(http.statusCode) else {
            let apiError = try? decoder.decode(APIError.self, from: data)
            throw HTTPError(statusCode: http.statusCode, data: data, apiError: apiError)
        }

        // 204 No Content
        if http.statusCode == 204, T.self == EmptyResponse.self {
            return EmptyResponse() as! T
        }

        return try decoder.decode(T.self, from: data)
    }

    private struct EmptyResponse: Decodable {}
}

// MARK: - Public API Methods

public extension SikkaAPIClient {

    // MARK: 1. Health Check

    /// GET `/api/v1/health`
    /// Lightweight deployment health probe. Reports whether pre-generated basket performance reports are present on disk.
    ///
    /// - Returns: `HealthResponse` with status and `basketsReady` flag
    /// - Throws: `HTTPError` (503 DB_UNAVAILABLE on database failure)
    func checkHealth() async throws -> HealthResponse {
        try await request("api/v1/health", as: HealthResponse.self)
    }

    // MARK: 2. Basket Performance

    /// GET `/api/v1/baskets/{basket_id}/performance`
    /// Returns pre-generated basket performance report (equity curve, drawdowns, rebalance log, summary metrics, rolling windows).
    ///
    /// - Parameter basketId: One of `"aggressive"`, `"balanced"`, `"conservative"` (case-insensitive)
    /// - Returns: `BasketPerformanceResponse` with full performance data
    /// - Throws: `HTTPError` (404 if invalid basket or report not generated, 503 DB_UNAVAILABLE)
    func fetchBasketPerformance(basketId: BasketID) async throws -> BasketPerformanceResponse {
        try await request("api/v1/baskets/\(basketId.rawValue)/performance", as: BasketPerformanceResponse.self)
    }

    /// Convenience overload accepting raw string
    func fetchBasketPerformance(basketId: String) async throws -> BasketPerformanceResponse {
        try await request("api/v1/baskets/\(basketId.lowercased())/performance", as: BasketPerformanceResponse.self)
    }

    // MARK: 3. Build Portfolio

    /// POST `/api/v1/portfolio/build`
    /// Deterministic portfolio construction from user profile. Maps risk appetite + horizon to base basket,
    /// applies horizon adjustment, outputs sleeve-level target weights, rupee amounts, and SIP splits.
    ///
    /// - Parameter request: `PortfolioBuildRequest` with goal, horizon, risk appetite, lump sum, and monthly SIP
    /// - Returns: `PortfolioBuildResponse` with base basket, allocations, sleeves, and disclaimer
    /// - Throws: `HTTPError` (422 validation error, 500 computation failure, 503 DB_UNAVAILABLE)
    func buildPortfolio(request: PortfolioBuildRequest) async throws -> PortfolioBuildResponse {
        try await request(
            "api/v1/portfolio/build",
            method: "POST",
            body: request,
            as: PortfolioBuildResponse.self
        )
    }

    // MARK: 4. Rebalance Portfolio

    /// POST `/api/v1/portfolio/rebalance`
    /// Smart cash-flow aware rebalancing for model baskets. Computes drift, allocates incoming SIP to
    /// underweight positions first (minimize sells/tax), generates structured BUY/SELL orders.
    ///
    /// - Parameter request: `RebalanceRequest` with target weights, current holdings, drift band, and incoming SIP
    /// - Returns: `RebalanceResponse` with orders, post-rebalance weights, turnover/cost estimates, and drift details
    /// - Throws: `HTTPError` (422 validation error, 500 computation failure, 503 DB_UNAVAILABLE)
    func computeRebalance(request: RebalanceRequest) async throws -> RebalanceResponse {
        try await request(
            "api/v1/portfolio/rebalance",
            method: "POST",
            body: request,
            as: RebalanceResponse.self
        )
    }

    // MARK: 5. Daily Refresh Status

    /// GET `/api/v1/ops/refresh-status`
    /// Returns the latest daily refresh status from `logs/daily_refresh/status.jsonl`.
    /// Lightweight endpoint for ops dashboard / mobile monitoring.
    ///
    /// - Note: Requires OIDC session cookie (staff only). Mobile app should not call this unless user is authenticated as ops staff.
    /// - Returns: `RefreshStatusResponse` with status enum, message, last run, stage, details, and raw dict
    /// - Throws: `HTTPError` (503 DB_UNAVAILABLE)
    func fetchRefreshStatus() async throws -> RefreshStatusResponse {
        try await request("api/v1/ops/refresh-status", as: RefreshStatusResponse.self)
    }
}

// MARK: - Convenience Extensions

public extension SikkaAPIClient {

    /// Quick health check returning a simple boolean
    func isHealthy() async -> Bool {
        do {
            let response = try await checkHealth()
            return response.status == "ok" && response.basketsReady
        } catch {
            return false
        }
    }

    /// Build portfolio with simplified parameters
    func buildPortfolio(
        goal: String,
        horizonYears: Int,
        riskAppetite: RiskAppetite,
        lumpSum: Double,
        monthlySip: Double
    ) async throws -> PortfolioBuildResponse {
        let request = PortfolioBuildRequest(
            goal: goal,
            horizonYears: horizonYears,
            riskAppetite: riskAppetite,
            lumpSum: lumpSum,
            monthlySip: monthlySip
        )
        return try await buildPortfolio(request: request)
    }

    /// Rebalance with simplified parameters
    func computeRebalance(
        targetWeights: [String: Double],
        currentHoldings: [HoldingInput],
        driftBandPct: Double,
        incomingSip: Double = 0
    ) async throws -> RebalanceResponse {
        let request = RebalanceRequest(
            targetWeights: targetWeights,
            currentHoldings: currentHoldings,
            driftBandPct: driftBandPct,
            incomingSip: incomingSip
        )
        return try await computeRebalance(request: request)
    }
}

// MARK: - Retry Helper (for DB_UNAVAILABLE)

public extension SikkaAPIClient {

    /// Execute a request with exponential backoff retry on 503 DB_UNAVAILABLE
    /// - Parameters:
    ///   - maxAttempts: Maximum retry attempts (default: 3)
    ///   - baseDelay: Initial delay in seconds (default: 1.0)
    ///   - operation: The async operation to execute
    /// - Returns: The operation's result
    /// - Throws: The last error if all retries exhausted
    func withRetry<T>(
        maxAttempts: Int = 3,
        baseDelay: TimeInterval = 1.0,
        operation: @escaping () async throws -> T
    ) async throws -> T {
        var lastError: Error?
        for attempt in 1...maxAttempts {
            do {
                return try await operation()
            } catch let error as HTTPError where error.isDBUnavailable {
                lastError = error
                if attempt < maxAttempts {
                    let delay = baseDelay * pow(2.0, Double(attempt - 1))
                    try await Task.sleep(nanoseconds: UInt64(delay * 1_000_000_000))
                    continue
                }
                throw error
            } catch {
                throw error
            }
        }
        throw lastError!
    }
}