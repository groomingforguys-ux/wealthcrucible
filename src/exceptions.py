"""
Custom Exception Hierarchy
===========================
Structured exceptions for every failure mode.
No silent failures. Every exception carries context.
"""

from __future__ import annotations


class WealthCrucibleError(Exception):
    """Base exception for all WealthCrucible errors."""
    pass


# ── Data Ingestion ───────────────────────────────────────────────

class DataIngestionError(WealthCrucibleError):
    """Failed to ingest market data from external source."""
    pass


class BhavcopyDownloadError(DataIngestionError):
    """NSE Bhavcopy download or parse failure."""
    pass


class CorporateActionError(DataIngestionError):
    """Corporate action adjustment failed (missing data, invalid ratio)."""
    pass


# ── Quant Engine ─────────────────────────────────────────────────

class FactorCalculationError(WealthCrucibleError):
    """Factor computation failed (insufficient data, division by zero)."""
    pass


class RegimeClassificationError(WealthCrucibleError):
    """Regime classifier received invalid or incomplete macro snapshot."""
    pass


class InsufficientHistoryError(FactorCalculationError):
    """Not enough historical data points for the requested lookback window."""

    def __init__(self, ticker: str, required: int, available: int):
        self.ticker = ticker
        self.required = required
        self.available = available
        super().__init__(
            f"{ticker}: requires {required} data points, has {available}"
        )


# ── Agent Pipeline ───────────────────────────────────────────────

class AgentError(WealthCrucibleError):
    """Base for all agent-related failures."""
    pass


class AgentSchemaViolation(AgentError):
    """LLM output failed Pydantic validation after all retries."""

    def __init__(self, agent_name: str, ticker: str, detail: str):
        self.agent_name = agent_name
        self.ticker = ticker
        super().__init__(f"[{agent_name}] {ticker}: schema violation — {detail}")


class QuoteVerificationFailure(AgentError):
    """One or more agent quotes are not verbatim substrings of the source."""

    def __init__(self, ticker: str, failed_quotes: list[str]):
        self.ticker = ticker
        self.failed_quotes = failed_quotes
        super().__init__(
            f"{ticker}: {len(failed_quotes)} fabricated quote(s) detected"
        )


class LLMRateLimitError(AgentError):
    """OpenRouter rate limit or credit exhaustion."""
    pass


class LLMCreditExhausted(LLMRateLimitError):
    """OpenRouter credits depleted — cannot make further API calls."""

    def __init__(self, remaining_tokens: int | None = None):
        self.remaining_tokens = remaining_tokens
        msg = "OpenRouter credits exhausted."
        if remaining_tokens is not None:
            msg += f" Remaining: {remaining_tokens} tokens."
        super().__init__(msg)


# ── Portfolio Optimization ───────────────────────────────────────

class PortfolioError(WealthCrucibleError):
    """Base for portfolio construction failures."""
    pass


class InfeasiblePortfolioError(PortfolioError):
    """Optimizer could not find a feasible solution under the given constraints."""

    def __init__(self, basket: str, binding_constraints: list[str]):
        self.basket = basket
        self.binding_constraints = binding_constraints
        super().__init__(
            f"{basket}: infeasible — binding constraints: {binding_constraints}"
        )


class TurnoverCapExceeded(PortfolioError):
    """Proposed rebalance exceeds the maximum allowed turnover."""

    def __init__(self, basket: str, proposed: float, cap: float):
        self.basket = basket
        self.proposed = proposed
        self.cap = cap
        super().__init__(
            f"{basket}: turnover {proposed:.1%} exceeds cap {cap:.1%}"
        )


class FractionalShareError(PortfolioError):
    """Attempted to allocate fractional shares (illegal on NSE/BSE)."""
    pass


# ── Database ─────────────────────────────────────────────────────

class DatabaseError(WealthCrucibleError):
    """Database connection or query failure."""
    pass


class SuitabilityError(WealthCrucibleError):
    """SEBI RIA suitability gate failed or assessment is missing/expired."""
    pass


# ── Knowledge Graph & Governance ────────────────────────────────

class GovernanceGraphError(WealthCrucibleError):
    """Base for knowledge graph and governance errors."""
    pass


class EntityResolutionError(GovernanceGraphError):
    """Failure to resolve MCA DIN, CIN, or ticker identity in graph."""

    def __init__(self, message: str, entity: str = "", details: dict | None = None):
        self.entity = entity
        self.details = details or {}
        super().__init__(f"{message} [Entity: {entity}]")


class InvalidUniverseError(WealthCrucibleError):
    """Universe definition or constituent listing is invalid or empty."""
    pass


# ── Trading & Execution Frictions ───────────────────────────────

class CircuitLimitViolationError(PortfolioError):
    """Order blocked by NSE price band / circuit limit (5%, 10%, or 20%)."""

    def __init__(self, ticker: str, price: float, circuit_limit: float, direction: str):
        self.ticker = ticker
        self.price = price
        self.circuit_limit = circuit_limit
        self.direction = direction
        super().__init__(
            f"{ticker}: {direction} order at {price:.2f} breaches circuit limit {circuit_limit:.2f}"
        )


# ── Backtest Engine ──────────────────────────────────────────────

class BacktestError(WealthCrucibleError):
    """Backtesting execution or simulation failure."""
    pass


class LookaheadBiasDetected(BacktestError):
    """Future information accessed during point-in-time backtesting simulation."""
    pass


# ── NLP & Transcript Parsing ────────────────────────────────────

class NLPParserError(WealthCrucibleError):
    """Transcript ingestion, PDF parsing, or speaker separation failure."""
    pass

