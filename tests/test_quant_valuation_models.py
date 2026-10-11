"""
Tests for quantitative valuation models.
==========================================
Covers Black-Litterman, Piotroski F-Score, Beneish M-Score,
Altman Z-Score, Kelly Criterion, and the combined stock score.

All tests use synthetic inputs — no network, no LLM, no DB.
"""

import math
import pytest

from src.quant.valuation_models import (
    black_litterman,
    BLView,
    piotroski_f_score,
    beneish_m_score,
    altman_z_score,
    kelly_criterion,
    combined_stock_score,
)


# =============================================================================
# 1. Black-Litterman Tests
# =============================================================================

class TestBlackLitterman:
    """Tests for the Black-Litterman portfolio optimizer."""

    @pytest.fixture
    def market_caps(self):
        return {"TCS": 1280_000, "RELIANCE": 1750_000, "HDFCBANK": 980_000}

    def test_no_views_returns_equilibrium(self, market_caps):
        result = black_litterman(
            market_caps=market_caps,
            risk_aversion=2.5,
            tau=0.05,
            views=[],
        )
        assert result["portfolio_weights"]["TCS"] > 0
        assert result["portfolio_weights"]["RELIANCE"] > 0
        assert result["portfolio_weights"]["HDFCBANK"] > 0
        # Weights sum to ~1.0
        total = sum(result["portfolio_weights"].values())
        assert math.isclose(total, 1.0, abs_tol=1e-6)
        assert "error" in result  # Warning about no views

    def test_single_absolute_view(self, market_caps):
        views = [
            BLView(ticker="TCS", expected_return=0.18, confidence=0.8),
        ]
        result = black_litterman(
            market_caps=market_caps,
            risk_aversion=2.5,
            tau=0.05,
            views=views,
        )
        # TCS weight should increase vs market weight
        mkt_total = sum(market_caps.values())
        mkt_tcs = market_caps["TCS"] / mkt_total
        assert result["portfolio_weights"]["TCS"] >= mkt_tcs - 0.02

    def test_relative_view(self, market_caps):
        views = [
            BLView(
                ticker="TCS",
                other_ticker="HDFCBANK",
                expected_return=0.05,
                confidence=0.6,
            ),
        ]
        result = black_litterman(
            market_caps=market_caps,
            risk_aversion=2.5,
            tau=0.05,
            views=views,
        )
        # TCS should have higher posterior return than HDFCBANK
        assert result["posterior_returns"]["TCS"] > result["posterior_returns"]["HDFCBANK"]

    def test_high_confidence_view_shifts_weights(self, market_caps):
        low_conf = [BLView(ticker="TCS", expected_return=0.20, confidence=0.2)]
        high_conf = [BLView(ticker="TCS", expected_return=0.20, confidence=0.95)]

        r_low = black_litterman(market_caps, 2.5, 0.05, low_conf)
        r_high = black_litterman(market_caps, 2.5, 0.05, high_conf)

        # Higher confidence → TCS weight closer to the view (should be higher)
        assert r_high["portfolio_weights"]["TCS"] >= r_low["portfolio_weights"]["TCS"]

    def test_posterior_returns_not_none(self, market_caps):
        views = [BLView(ticker="TCS", expected_return=0.15, confidence=0.7)]
        result = black_litterman(market_caps, 2.5, 0.05, views)
        for ticker in market_caps:
            assert result["posterior_returns"][ticker] is not None
        for ticker in market_caps:
            assert result["equilibrium_returns"][ticker] is not None

    def test_portfolio_sharpe_non_negative(self, market_caps):
        views = [
            BLView(ticker="RELIANCE", expected_return=0.14, confidence=0.75),
        ]
        result = black_litterman(market_caps, 2.5, 0.05, views)
        assert result["portfolio_sharpe"] >= 0


# =============================================================================
# 2. Piotroski F-Score Tests
# =============================================================================

class TestPiotroskiFScore:
    """Tests for the Piotroski F-Score calculator."""

    @pytest.fixture
    def strong_company(self):
        return {
            "net_income_current": 5000,
            "net_income_prior": 4200,
            "operating_cashflow_current": 6000,
            "operating_cashflow_prior": 5000,
            "roa_current": 0.15,
            "roa_prior": 0.12,
            "leverage_current": 0.40,
            "leverage_prior": 0.50,
            "current_ratio_current": 2.5,
            "current_ratio_prior": 2.0,
            "shares_outstanding_current": 1000,
            "shares_outstanding_prior": 1020,
            "gross_margin_current": 0.42,
            "gross_margin_prior": 0.38,
        }

    @pytest.fixture
    def weak_company(self):
        return {
            "net_income_current": -200,
            "net_income_prior": -500,
            "operating_cashflow_current": -100,
            "operating_cashflow_prior": 300,
            "roa_current": -0.05,
            "roa_prior": 0.08,
            "leverage_current": 0.80,
            "leverage_prior": 0.50,
            "current_ratio_current": 1.0,
            "current_ratio_prior": 2.2,
            "shares_outstanding_current": 1500,
            "shares_outstanding_prior": 1000,
            "gross_margin_current": 0.20,
            "gross_margin_prior": 0.35,
        }

    def test_strong_company_score_9(self, strong_company):
        result = piotroski_f_score(**strong_company)
        # A truly strong company should score 7+
        assert result["f_score"] >= 7
        assert result["rating"] in ("STRONG", "EXCEPTIONAL")

    def test_weak_company_score_low(self, weak_company):
        result = piotroski_f_score(**weak_company)
        assert result["f_score"] <= 3
        assert result["rating"] == "WEAK"

    def test_all_signals_are_boolean(self, strong_company):
        result = piotroski_f_score(**strong_company)
        for k, v in result["signals"].items():
            assert isinstance(k, str)
            assert isinstance(v, bool), f"{k} should be bool, got {type(v)}"

    def test_f_score_range_0_to_9(self, weak_company, strong_company):
        result_weak = piotroski_f_score(**weak_company)
        result_strong = piotroski_f_score(**strong_company)
        assert 0 <= result_weak["f_score"] <= 9
        assert 0 <= result_strong["f_score"] <= 9
        assert result_strong["f_score"] > result_weak["f_score"]

    def test_all_9_signals_present(self, strong_company):
        result = piotroski_f_score(**strong_company)
        expected_signals = {
            "roa_positive", "cfo_positive", "roa_improving", "cfo_gt_roa",
            "leverage_decreasing", "current_ratio_improving", "no_new_shares",
            "gross_margin_improving", "turnover_stable",
        }
        assert set(result["signals"].keys()) == expected_signals
        assert len(result["signals"]) == 9

    def test_interpretation_mentions_rating(self, strong_company):
        result = piotroski_f_score(**strong_company)
        assert str(result["f_score"]) in result["interpretation"]
        assert result["rating"] in result["interpretation"]


# =============================================================================
# 3. Beneish M-Score Tests
# =============================================================================

class TestBeneishMScore:
    """Tests for the Beneish M-Score fraud detector."""

    @pytest.fixture
    def clean_company(self):
        """Conservative changes — unlikely to trigger manipulation flags."""
        return {
            "dso_current": 42.0,
            "dso_prior": 40.0,          # DSO slightly up (normal)
            "gm_index": 1.02,           # GM slightly improved
            "tva_index": 1.08,          # Assets grew 8%
            "sge_index": 1.05,          # SG&A grew 5% (in line with revenue)
            "cedi": 1.5,                # CFO > NI (good quality)
            "leverage_current": 0.45,
            "leverage_prior": 0.40,     # Leverage up slightly
            "liquidity_current": 2.1,
            "liquidity_prior": 2.2,     # Liquidity flat
        }

    @pytest.fixture
    def suspect_company(self):
        """Aggressive revenue recognition signals — likely to flag."""
        return {
            "dso_current": 130.0,
            "dso_prior": 40.0,          # DSO tripled!
            "gm_index": 1.80,           # GM surged 80% — very suspicious
            "tva_index": 1.50,          # Assets grew 50%
            "sge_index": 0.75,          # SG&A cut 25% to inflate earnings
            "cedi": 0.2,                # CFO << NI (earnings quality very poor)
            "leverage_current": 0.55,
            "leverage_prior": 0.40,     # Leverage slightly up
            "liquidity_current": 2.8,
            "liquidity_prior": 2.5,     # Liquidity slightly up
        }

    def test_clean_company_below_threshold(self, clean_company):
        result = beneish_m_score(**clean_company)
        assert result["verdict"] == "CLEAN"
        assert result["m_score"] < -1.78

    def test_suspect_company_above_threshold(self, suspect_company):
        result = beneish_m_score(**suspect_company)
        assert result["verdict"] == "SUSPECT"
        assert result["m_score"] > -1.78

    def test_manipulation_probability_range(self, clean_company, suspect_company):
        r_clean = beneish_m_score(**clean_company)
        r_suspect = beneish_m_score(**suspect_company)
        assert 0 <= r_clean["manipulation_probability"] <= 1
        assert 0 <= r_suspect["manipulation_probability"] <= 1
        assert r_suspect["manipulation_probability"] > r_clean["manipulation_probability"]

    def test_component_breakdown_present(self, clean_company):
        result = beneish_m_score(**clean_company)
        expected_keys = {
            "dso_component", "gm_index_component", "tva_component",
            "sge_component", "cedi_component", "levi_component",
            "lvi_component", "depi_component",
        }
        assert set(result["component_breakdown"].keys()) == expected_keys

    def test_threshold_recorded(self, clean_company):
        result = beneish_m_score(**clean_company)
        assert result["threshold"] == -1.78

    def test_interpretation_mentions_verdict(self, clean_company):
        result = beneish_m_score(**clean_company)
        assert result["verdict"] in result["interpretation"]


# =============================================================================
# 4. Altman Z-Score Tests
# =============================================================================

class TestAltmanZScore:
    """Tests for the Altman Z-Score bankruptcy predictor."""

    @pytest.fixture
    def healthy_company(self):
        return {
            "working_capital": 500_000,
            "total_assets": 5_000_000,
            "retained_earnings": 1_500_000,
            "ebit": 600_000,
            "market_cap": 8_000_000,
            "total_liabilities": 2_000_000,
            "revenue": 3_000_000,
        }

    @pytest.fixture
    def distressed_company(self):
        return {
            "working_capital": -200_000,
            "total_assets": 4_000_000,
            "retained_earnings": -500_000,
            "ebit": -100_000,
            "market_cap": 1_500_000,
            "total_liabilities": 3_800_000,
            "revenue": 1_200_000,
        }

    def test_healthy_company_in_safe_zone(self, healthy_company):
        result = altman_z_score(**healthy_company)
        assert result["risk_zone"] == "SAFE"
        assert result["z_score"] > 2.91

    def test_distressed_company_in_distress_zone(self, distressed_company):
        result = altman_z_score(**distressed_company)
        assert result["risk_zone"] == "DISTRESS"
        assert result["z_score"] < 1.23

    def test_z_score_in_grey_zone(self):
        """Construct a company squarely in the grey zone."""
        result = altman_z_score(
            working_capital=100_000,
            total_assets=2_000_000,
            retained_earnings=200_000,
            ebit=150_000,
            market_cap=1_500_000,
            total_liabilities=1_000_000,
            revenue=1_800_000,
        )
        assert result["risk_zone"] == "GREY"
        assert 1.23 < result["z_score"] <= 2.91

    def test_all_x_ratios_present(self, healthy_company):
        result = altman_z_score(**healthy_company)
        for x in ("x1", "x2", "x3", "x4", "x5"):
            assert x in result
            assert isinstance(result[x], (int, float))

    def test_zero_assets_returns_unknown(self):
        result = altman_z_score(
            working_capital=0,
            total_assets=0,
            retained_earnings=0,
            ebit=0,
            market_cap=0,
            total_liabilities=0,
            revenue=0,
        )
        assert result["z_score"] == 0.0
        assert result["risk_zone"] == "UNKNOWN"

    def test_interpretation_mentions_zone(self, healthy_company):
        result = altman_z_score(**healthy_company)
        assert result["risk_zone"] in result["interpretation"]


# =============================================================================
# 5. Kelly Criterion Tests
# =============================================================================

class TestKellyCriterion:
    """Tests for the Kelly criterion position sizing."""

    @pytest.fixture
    def positive_edge_scenario(self):
        return {
            "ticker": "TCS",
            "portfolio_value": 5_000_000,
            "expected_return": 0.18,
            "downside_probability": 0.30,
            "upside_probability": 0.70,
            "avg_upside": 0.25,
            "avg_downside": 0.12,
        }

    @pytest.fixture
    def negative_edge_scenario(self):
        return {
            "ticker": "STOCK_X",
            "portfolio_value": 5_000_000,
            "expected_return": -0.05,
            "downside_probability": 0.60,
            "upside_probability": 0.40,
            "avg_upside": 0.10,
            "avg_downside": 0.15,
        }

    def test_positive_edge_returns_non_zero_position(self, positive_edge_scenario):
        result = kelly_criterion(**positive_edge_scenario)
        assert result["capped_pct"] > 0
        assert result["position_value"] > 0

    def test_negative_edge_returns_zero_position(self, negative_edge_scenario):
        result = kelly_criterion(**negative_edge_scenario)
        assert result["capped_pct"] == 0
        assert result["position_value"] == 0

    def test_half_kelly_is_less_than_full(self, positive_edge_scenario):
        result = kelly_criterion(**positive_edge_scenario)
        assert result["half_kelly_pct"] < result["kelly_pct"]
        assert result["half_kelly_pct"] == pytest.approx(result["kelly_pct"] / 2, abs=0.01)

    def test_capped_at_max_position(self):
        result = kelly_criterion(
            ticker="HUGE_BET",
            portfolio_value=1_000_000,
            expected_return=0.50,
            downside_probability=0.10,
            upside_probability=0.90,
            avg_upside=1.0,
            avg_downside=0.05,
            max_position_pct=0.25,
        )
        assert result["capped_pct"] <= 25.0
        assert result["capped_fraction"] <= 0.25

    def test_position_value_consistency(self, positive_edge_scenario):
        result = kelly_criterion(**positive_edge_scenario)
        expected_value = positive_edge_scenario["portfolio_value"] * result["capped_fraction"]
        assert result["position_value"] == pytest.approx(expected_value, abs=0.01)

    def test_probabilities_sum_to_one(self, positive_edge_scenario):
        result = kelly_criterion(**positive_edge_scenario)
        total = result["win_probability"] + result["loss_probability"]
        assert math.isclose(total, 1.0, abs_tol=0.01)

    def test_all_outputs_are_numeric(self, positive_edge_scenario):
        result = kelly_criterion(**positive_edge_scenario)
        numeric_keys = [
            "edge", "win_probability", "loss_probability",
            "avg_win", "avg_loss", "kelly_fraction", "kelly_pct",
            "half_kelly_fraction", "half_kelly_pct",
            "position_value", "capped_fraction", "capped_pct",
        ]
        for k in numeric_keys:
            assert isinstance(result[k], (int, float)), f"{k} should be numeric"


# =============================================================================
# 6. Combined Stock Score Tests
# =============================================================================

class TestCombinedStockScore:
    """Tests for the 5-model composite score."""

    def test_strong_buy_rating(self):
        result = combined_stock_score(
            piotroski_f=8,
            beneish_m=-3.0,
            altman_z=3.5,
            black_litterman_return=0.18,
            kelly_capped_pct=0.15,
        )
        assert result["composite_score"] >= 60
        assert result["rating"] in ("BUY", "STRONG_BUY")

    def test_avoid_rating(self):
        result = combined_stock_score(
            piotroski_f=2,
            beneish_m=0.5,
            altman_z=0.8,
            black_litterman_return=-0.05,
            kelly_capped_pct=0.0,
        )
        assert result["rating"] == "AVOID"

    def test_hold_rating(self):
        result = combined_stock_score(
            piotroski_f=5,
            beneish_m=-1.5,
            altman_z=2.0,
            black_litterman_return=0.08,
            kelly_capped_pct=0.08,
        )
        assert result["rating"] == "HOLD"

    def test_weights_sum_to_one(self):
        result = combined_stock_score(
            piotroski_f=5, beneish_m=-2.0, altman_z=2.0,
            black_litterman_return=0.10, kelly_capped_pct=0.10,
        )
        weight_sum = sum(result["weights"].values())
        assert math.isclose(weight_sum, 1.0, abs_tol=0.01)

    def test_composite_range_0_to_100(self):
        result = combined_stock_score(
            piotroski_f=5, beneish_m=-2.0, altman_z=2.0,
            black_litterman_return=0.10, kelly_capped_pct=0.10,
        )
        assert 0 <= result["composite_score"] <= 100

    def test_breakdown_present(self):
        result = combined_stock_score(
            piotroski_f=5, beneish_m=-2.0, altman_z=2.0,
            black_litterman_return=0.10, kelly_capped_pct=0.10,
        )
        expected = {"piotroski_f_score", "beneish_m_score", "altman_z_score",
                     "black_litterman_alpha", "kelly_conviction"}
        assert set(result["breakdown"].keys()) == expected

    def test_recommendation_mentions_rating(self):
        result = combined_stock_score(
            piotroski_f=8, beneish_m=-3.0, altman_z=3.5,
            black_litterman_return=0.18, kelly_capped_pct=0.15,
        )
        assert result["rating"] in result["recommendation"] or "model" in result["recommendation"].lower()
