"""
Tests for Aladdin-Grade Crisis Stress-Testing Engine
"""

from __future__ import annotations

import pytest
from src.risk.aladdin_stress_tester import (
    CrisisRegime,
    HISTORICAL_CRISIS_LIBRARY,
    run_aladdin_stress_test,
)


def test_historical_crisis_library_integrity():
    """Verify that all major historical Indian market crises are calibrated."""
    assert CrisisRegime.GFC_2008 in HISTORICAL_CRISIS_LIBRARY
    assert CrisisRegime.COVID_2020 in HISTORICAL_CRISIS_LIBRARY
    assert CrisisRegime.TAPER_TANTRUM_2013 in HISTORICAL_CRISIS_LIBRARY
    assert CrisisRegime.ILFS_CRISIS_2018 in HISTORICAL_CRISIS_LIBRARY

    gfc = HISTORICAL_CRISIS_LIBRARY[CrisisRegime.GFC_2008]
    assert gfc.nifty50_drawdown_pct == -59.9
    assert gfc.vix_peak == 85.0


def test_aladdin_stress_test_execution():
    """Verify portfolio stress-testing calculation across all crises."""
    holdings = [
        {"ticker": "TCS", "weight": 25.0, "sector": "IT"},
        {"ticker": "HINDUNILVR", "weight": 25.0, "sector": "FMCG"},
        {"ticker": "HDFCBANK", "weight": 25.0, "sector": "Financials"},
        {"ticker": "LIQUIDBEES", "weight": 25.0, "sector": "Cash Buffer"},
    ]

    report = run_aladdin_stress_test(holdings, portfolio_name="Conservative Shield")

    assert report.analyzed_holdings_count == 4
    assert 0.0 < report.portfolio_market_beta < 1.0  # Defensive mix
    assert len(report.crises_simulations) == len(HISTORICAL_CRISIS_LIBRARY)
    assert 0 <= report.resilience_score_out_of_100 <= 100

    # In 2008 GFC (-59.9%), this defensive 25% cash + FMCG portfolio must outperform benchmark
    gfc_sim = next(s for s in report.crises_simulations if s.regime == "GFC_2008")
    assert abs(gfc_sim.portfolio_simulated_drawdown_pct) < abs(gfc_sim.benchmark_drawdown_pct)
    assert gfc_sim.alpha_preservation_pct > 0.0
    assert gfc_sim.stress_status in ["RESILIENT", "MODERATE_STRESS"]


def test_aladdin_stress_test_zero_weight_error():
    """Ensure zero weight gracefully raises ValueError."""
    with pytest.raises(ValueError):
        run_aladdin_stress_test([{"ticker": "TCS", "weight": 0.0, "sector": "IT"}])
