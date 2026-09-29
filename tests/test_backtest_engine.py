"""
Unit tests for Institutional Backtesting Engine.
================================================
Verifies execution realism: friction deductions, integer share floor,
circuit limit execution blocks, and performance metric calculations.
"""

from datetime import date, timedelta
import numpy as np
import polars as pl
import pytest

from src.backtest.engine import BacktestEngine
from src.quant.transaction_costs import MarketCapTier


def generate_synthetic_prices(n_days: int = 100) -> pl.DataFrame:
    """Generate realistic OHLCV daily price series for two scrips."""
    start_date = date(2025, 1, 1)
    dates = [start_date + timedelta(days=i) for i in range(n_days)]

    records = []
    price_tcs = 3500.0
    price_infy = 1800.0

    for d in dates:
        # TCS drifts upwards +0.1% daily
        price_tcs *= (1.0 + 0.001)
        # INFY drifts slightly downwards -0.05% daily
        price_infy *= (1.0 - 0.0005)

        records.append({
            "date": d.isoformat(),
            "ticker": "TCS",
            "open": round(price_tcs * 0.999, 2),
            "high": round(price_tcs * 1.005, 2),
            "low": round(price_tcs * 0.995, 2),
            "close": round(price_tcs, 2),
        })
        records.append({
            "date": d.isoformat(),
            "ticker": "INFY",
            "open": round(price_infy * 0.999, 2),
            "high": round(price_infy * 1.005, 2),
            "low": round(price_infy * 0.995, 2),
            "close": round(price_infy, 2),
        })

    return pl.DataFrame(records)


def test_backtest_execution_and_frictions():
    price_df = generate_synthetic_prices(n_days=60)
    engine = BacktestEngine(
        initial_capital=1_000_000.0,  # ₹10 Lakhs
        rebalance_interval_days=14,
    )

    # Strategy: 60% TCS, 40% INFY
    def strategy_rebalance(date_str, trailing_prices, curr_weights):
        return {"TCS": 0.60, "INFY": 0.40}

    result = engine.run(
        price_history=price_df,
        rebalance_fn=strategy_rebalance,
        market_cap_tiers={"TCS": MarketCapTier.LARGE, "INFY": MarketCapTier.LARGE},
    )

    assert result.final_nav > 0
    assert len(result.daily_nav) == 60
    assert result.total_friction_inr > 0  # STT and exchange fees were deducted
    assert len(result.trade_log) > 0

    # Verify no fractional shares were ever bought
    for trade in result.trade_log:
        assert isinstance(trade["shares"], int)
        assert trade["shares"] > 0

    # Verify metrics
    metrics = result.metrics
    assert metrics.initial_nav == 1_000_000.0
    assert metrics.friction_drag_pct > 0.0
    assert -100.0 <= metrics.max_drawdown_pct <= 0.0


def test_circuit_limit_blocking():
    """Verify that a stock hitting upper circuit blocks buy execution."""
    price_df = pl.DataFrame([
        {"date": "2025-01-01", "ticker": "CIRCUIT_STOCK", "open": 100.0, "high": 120.0, "low": 100.0, "close": 120.0},
        {"date": "2025-01-02", "ticker": "CIRCUIT_STOCK", "open": 100.0, "high": 120.0, "low": 100.0, "close": 120.0},
    ])

    engine = BacktestEngine(initial_capital=100_000.0, rebalance_interval_days=1)

    # Strategy attempts to buy CIRCUIT_STOCK when it is +20% locked in upper circuit
    def strategy(date_str, trailing, curr):
        return {"CIRCUIT_STOCK": 1.0}

    result = engine.run(
        price_history=price_df,
        rebalance_fn=strategy,
        circuit_limits={"CIRCUIT_STOCK": 0.15},  # 15% circuit limit
    )

    # Order should have been blocked because price moved 20% > 15% circuit limit
    assert len(result.trade_log) == 0
