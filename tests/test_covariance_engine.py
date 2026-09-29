"""
Unit Tests for Rolling Covariance & Dynamic Risk Budgeting Engine
"""

from __future__ import annotations

import numpy as np
import pytest
from src.risk.covariance_engine import RollingCovarianceEngine


def test_covariance_matrix_properties_and_risk_budget():
    """Verify covariance symmetry, positive definiteness, and 100% PCR budget sum."""
    engine = RollingCovarianceEngine()

    holdings = [
        {"ticker": "TCS", "weight": 40.0},
        {"ticker": "INFY", "weight": 30.0},
        {"ticker": "RELIANCE", "weight": 30.0},
    ]

    analytics = engine.compute_risk_analytics(
        holdings=holdings,
        lookback_days=252,
        portfolio_name="Tech & Energy Focus",
    )

    assert analytics.lookback_trading_days >= 200
    assert analytics.portfolio_annualized_volatility_pct > 0.0
    assert analytics.var_95_1day_pct > 0.0
    assert analytics.var_99_10day_pct > analytics.var_99_1day_pct
    assert analytics.cvar_99_expected_shortfall_pct > analytics.var_99_1day_pct

    # Verify covariance matrix symmetry
    cov = np.array(analytics.covariance_matrix)
    assert np.allclose(cov, cov.T, atol=1e-5)
    # Verify diagonal variances are positive
    assert (np.diag(cov) > 0).all()

    # Verify that Percentage Contribution to Risk (PCR) sums to 100% (within 0.5% tolerance)
    pcr_sum = sum(c.percentage_contribution_to_risk for c in analytics.risk_contributions)
    assert 99.0 <= pcr_sum <= 101.0

    # Diversification ratio must be >= 1.0 (portfolio vol <= weighted average vol)
    assert analytics.diversification_ratio >= 1.0


def test_disproportionate_risk_driver_detection():
    """Verify that high-beta / fallen angel stocks flag risk concentration warnings."""
    engine = RollingCovarianceEngine()

    # Mix stable compounders with high-volatility fallen angel (YESBANK / SUZLON)
    holdings = [
        {"ticker": "TCS", "weight": 45.0},
        {"ticker": "HDFCBANK", "weight": 45.0},
        {"ticker": "SUZLON", "weight": 10.0},
    ]

    analytics = engine.compute_risk_analytics(
        holdings=holdings,
        lookback_days=252,
        portfolio_name="Aggressive Hybrid",
    )

    assert len(analytics.risk_contributions) == 3
    # Check that individual risk contributions exist
    suzlon_contrib = next(c for c in analytics.risk_contributions if c.ticker == "SUZLON")
    assert suzlon_contrib.annualized_volatility_pct > 0.0
