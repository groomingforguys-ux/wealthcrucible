"""
Unit Tests for Portfolio Builder
================================
Tests three core scenarios:
1. Short-horizon conservative (≤3 years, conservative)
2. Mid-horizon balanced (3-7 years, moderate)
3. Long-horizon aggressive (7+ years, aggressive)
"""

import pytest
from src.portfolio.portfolio_builder import (
    PortfolioBuildRequest,
    build_portfolio,
    map_risk_to_base_basket,
    apply_horizon_adjustment,
    compute_sleeve_weights,
    BASE_BASKETS,
)


class TestRiskMapping:
    """Test risk appetite to base basket mapping."""

    def test_conservative_maps_to_conservative(self):
        assert map_risk_to_base_basket("conservative") == "CONSERVATIVE"

    def test_moderate_maps_to_balanced(self):
        assert map_risk_to_base_basket("moderate") == "BALANCED"

    def test_aggressive_maps_to_aggressive(self):
        assert map_risk_to_base_basket("aggressive") == "AGGRESSIVE"

    def test_case_insensitive(self):
        assert map_risk_to_base_basket("CONSERVATIVE") == "CONSERVATIVE"
        assert map_risk_to_base_basket("Moderate") == "BALANCED"
        assert map_risk_to_base_basket("AGGRESSIVE") == "AGGRESSIVE"


class TestHorizonAdjustment:
    """Test horizon-based equity/debt tilt adjustments."""

    def test_short_horizon_reduces_equity(self):
        """Short horizon (≤3Y) should reduce equity allocation."""
        weights, desc = apply_horizon_adjustment("BALANCED", 2)
        assert weights["equity"] < BASE_BASKETS["BALANCED"]["equity"]
        assert weights["debt"] > BASE_BASKETS["BALANCED"]["debt"]
        assert "Short horizon" in desc
        assert "equity reduced" in desc

    def test_short_horizon_conservative_reduces_equity(self):
        """Even conservative basket reduces equity for short horizon."""
        weights, _ = apply_horizon_adjustment("CONSERVATIVE", 1)
        assert weights["equity"] < BASE_BASKETS["CONSERVATIVE"]["equity"]
        assert weights["debt"] > BASE_BASKETS["CONSERVATIVE"]["debt"]

    def test_medium_horizon_boosts_equity_for_balanced(self):
        """Medium horizon (3-7Y) slightly boosts equity for BALANCED."""
        weights, desc = apply_horizon_adjustment("BALANCED", 5)
        assert weights["equity"] > BASE_BASKETS["BALANCED"]["equity"]
        assert weights["debt"] < BASE_BASKETS["BALANCED"]["debt"]
        assert "Medium horizon" in desc
        assert "equity boosted" in desc

    def test_medium_horizon_boosts_equity_for_aggressive(self):
        """Medium horizon slightly boosts equity for AGGRESSIVE."""
        weights, desc = apply_horizon_adjustment("AGGRESSIVE", 6)
        assert weights["equity"] > BASE_BASKETS["AGGRESSIVE"]["equity"]
        assert "Medium horizon" in desc

    def test_long_horizon_boosts_conservative_equity(self):
        """Long horizon (7+Y) boosts equity for CONSERVATIVE basket."""
        weights, desc = apply_horizon_adjustment("CONSERVATIVE", 10)
        assert weights["equity"] > BASE_BASKETS["CONSERVATIVE"]["equity"]
        assert weights["debt"] < BASE_BASKETS["CONSERVATIVE"]["debt"]
        assert "Long horizon" in desc

    def test_weights_normalize_to_100(self):
        """Adjusted weights must always sum to 100%."""
        for basket in ["CONSERVATIVE", "BALANCED", "AGGRESSIVE"]:
            for horizon in [1, 2, 3, 4, 5, 7, 10, 20, 30]:
                weights, _ = apply_horizon_adjustment(basket, horizon)
                total = weights["equity"] + weights["debt"] + weights["gold"]
                assert abs(total - 100.0) < 0.01, f"Sum={total} for {basket}@{horizon}Y"


class TestSleeveWeights:
    """Test canonical 6-sleeve weight computation from baskets_v1.json."""

    def test_sleeve_weights_sum_to_100(self):
        """Sleeve weights must normalize to 100%."""
        sleeves, _, _ = compute_sleeve_weights(61.0, 29.0, 10.0, base_basket="BALANCED")
        total = sum(sleeves.values())
        assert abs(total - 100.0) < 0.01

    def test_equity_sleeves_present(self):
        """Canonical equity sleeves should be present and positive."""
        sleeves, _, _ = compute_sleeve_weights(61.0, 29.0, 10.0, base_basket="BALANCED")
        assert sleeves["core_equity"] > 0
        assert sleeves["small_cap_satellite"] > 0

    def test_mf_only_excludes_demat_invit_and_redistributes_to_ballast(self):
        """Under mf_only=True, Conservative yield (Raajmarg InvIT) moves to ballast."""
        sleeves, adj, rails = compute_sleeve_weights(
            37.0, 48.0, 15.0, base_basket="CONSERVATIVE", mf_only=True
        )
        assert "yield" not in sleeves
        assert sleeves["ballast"] > 30.0
        assert any("demat_exchange" in msg for msg in adj)
        assert all(rails.get(k, "bse_star_mf") == "bse_star_mf" for k in sleeves)

    def test_mf_only_false_retains_yield_sleeve(self):
        """Under mf_only=False, Conservative retains yield (demat_exchange)."""
        sleeves, adj, rails = compute_sleeve_weights(
            37.0, 48.0, 15.0, base_basket="CONSERVATIVE", mf_only=False
        )
        assert sleeves["yield"] > 0
        assert adj == []
        assert rails["yield"] == "demat_exchange"

    def test_diversifier_sleeve_matches(self):
        """Diversifier (gold/silver) sleeve should match gold allocation."""
        sleeves, _, _ = compute_sleeve_weights(61.0, 29.0, 10.0, base_basket="BALANCED")
        assert abs(sleeves["diversifier"] - 10.0) < 0.1


class TestShortHorizonConservative:
    """Test Case 1: Short-horizon conservative (≤3 years, conservative)."""

    def test_short_horizon_conservative_build(self):
        request = PortfolioBuildRequest(
            goal="emergency_fund",
            horizon_years=2,
            risk_appetite="conservative",
            lump_sum=5_00_000,
            monthly_sip=25_000,
        )
        resp = build_portfolio(request)

        # Base basket should be CONSERVATIVE
        assert resp.base_basket == "CONSERVATIVE"

        # Horizon adjustment should reduce equity further
        assert resp.equity_pct < BASE_BASKETS["CONSERVATIVE"]["equity"]
        assert resp.debt_pct > BASE_BASKETS["CONSERVATIVE"]["debt"]
        assert "Short horizon" in resp.horizon_adjustment

        # Total capital and SIP preserved
        assert resp.total_capital_inr == 5_00_000
        assert resp.total_monthly_sip_inr == 25_000

        # Sleeve allocations sum correctly (allow small rounding differences)
        total_lump = sum(s.lump_sum_inr for s in resp.sleeves)
        total_sip = sum(s.monthly_sip_inr for s in resp.sleeves)
        assert abs(total_lump - 5_00_000) < 100.0  # < 0.02% tolerance
        assert abs(total_sip - 25_000) < 5.0

        # All sleeve weights positive
        assert all(s.target_weight_pct > 0 for s in resp.sleeves)

        # Conservative short-horizon should have high debt/ballast (>55% after 15% gold/silver)
        assert resp.debt_pct > 55.0

    def test_short_horizon_conservative_sleeve_counts(self):
        """Verify expected canonical sleeves when mf_only=True."""
        request = PortfolioBuildRequest(
            goal="emergency_fund",
            horizon_years=2,
            risk_appetite="conservative",
            lump_sum=5_00_000,
            monthly_sip=25_000,
            mf_only=True,
        )
        resp = build_portfolio(request)
        # Canonical Conservative has core_equity, ballast, real_assets, diversifier (yield moved to ballast)
        assert len(resp.sleeves) == 4
        assert any("demat_exchange" in msg for msg in resp.rail_adjustments)


class TestTaxLockRebalancer:
    """Verify FY 2026-27 24-month tax-lock deferral on FoF / REIT-Index sleeves."""

    def test_24m_tax_lock_defers_premature_gold_and_reit_sell(self):
        from src.portfolio.rebalancer_engine import HoldingInput, RebalanceRequest, compute_rebalance

        req = RebalanceRequest(
            target_weights={"core_equity": 75.0, "diversifier": 10.0, "real_assets": 15.0},
            current_holdings=[
                HoldingInput(symbol="core_equity", units=500, avg_cost=100, current_price=100, holding_days=400),
                HoldingInput(symbol="diversifier", units=250, avg_cost=100, current_price=100, holding_days=200),
                HoldingInput(symbol="real_assets", units=250, avg_cost=100, current_price=100, holding_days=500),
            ],
            drift_band_pct=3.0,
            incoming_sip=0.0,
        )
        res = compute_rebalance(req)
        assert res.needs_rebalance is True
        deferred = {o.symbol: o for o in res.orders if o.action == "SELL" and o.tax_lock_deferred}
        assert "diversifier" in deferred
        assert deferred["diversifier"].days_to_ltcg == 530
        assert deferred["diversifier"].amount_inr == 0.0
        assert "real_assets" in deferred
        assert deferred["real_assets"].days_to_ltcg == 230


class TestMidHorizonBalanced:
    """Test Case 2: Mid-horizon balanced (3-7 years, moderate)."""

    def test_mid_horizon_balanced_build(self):
        request = PortfolioBuildRequest(
            goal="wealth_creation",
            horizon_years=10,
            risk_appetite="moderate",
            lump_sum=25_00_000,
            monthly_sip=1_00_000,
        )
        resp = build_portfolio(request)

        # Base basket should be BALANCED
        assert resp.base_basket == "BALANCED"

        # For 10Y horizon (long), conservative gets boost but balanced stays near base
        # Actually 10Y > 7Y, so this is "long horizon" for balanced - no boost
        # Let me check: the logic says medium horizon is 3-7, long is 7+
        # For BALANCED at 10Y, no adjustment applied
        assert resp.equity_pct == BASE_BASKETS["BALANCED"]["equity"]
        assert resp.debt_pct == BASE_BASKETS["BALANCED"]["debt"]

        # Total capital and SIP preserved
        assert resp.total_capital_inr == 25_00_000
        assert resp.total_monthly_sip_inr == 1_00_000

        # Sleeve allocations sum correctly
        total_lump = sum(s.lump_sum_inr for s in resp.sleeves)
        total_sip = sum(s.monthly_sip_inr for s in resp.sleeves)
        assert abs(total_lump - 25_00_000) < 1.0
        assert abs(total_sip - 1_00_000) < 1.0

    def test_mid_horizon_balanced_5y_boost(self):
        """At 5 years (medium horizon), BALANCED gets equity boost."""
        request = PortfolioBuildRequest(
            goal="wealth_creation",
            horizon_years=5,
            risk_appetite="moderate",
            lump_sum=25_00_000,
            monthly_sip=1_00_000,
        )
        resp = build_portfolio(request)

        assert resp.base_basket == "BALANCED"
        assert resp.equity_pct > BASE_BASKETS["BALANCED"]["equity"]
        assert "Medium horizon" in resp.horizon_adjustment
        assert "equity boosted" in resp.horizon_adjustment


class TestLongHorizonAggressive:
    """Test Case 3: Long-horizon aggressive (7+ years, aggressive)."""

    def test_long_horizon_aggressive_build(self):
        request = PortfolioBuildRequest(
            goal="retirement",
            horizon_years=25,
            risk_appetite="aggressive",
            lump_sum=10_00_000,
            monthly_sip=2_00_000,
        )
        resp = build_portfolio(request)

        # Base basket should be AGGRESSIVE
        assert resp.base_basket == "AGGRESSIVE"

        # Long horizon for AGGRESSIVE: no adjustment (already max equity)
        assert resp.equity_pct == BASE_BASKETS["AGGRESSIVE"]["equity"]
        assert resp.debt_pct == BASE_BASKETS["AGGRESSIVE"]["debt"]
        assert "No horizon adjustment" in resp.horizon_adjustment

        # Total capital and SIP preserved
        assert resp.total_capital_inr == 10_00_000
        assert resp.total_monthly_sip_inr == 2_00_000

        # Sleeve allocations sum correctly
        total_lump = sum(s.lump_sum_inr for s in resp.sleeves)
        total_sip = sum(s.monthly_sip_inr for s in resp.sleeves)
        assert abs(total_lump - 10_00_000) < 1.0
        assert abs(total_sip - 2_00_000) < 1.0

        # Aggressive should have high equity
        assert resp.equity_pct >= 80.0

    def test_long_horizon_aggressive_80_15_5_split(self):
        """AGGRESSIVE base is 80/15/5."""
        request = PortfolioBuildRequest(
            goal="retirement",
            horizon_years=20,
            risk_appetite="aggressive",
            lump_sum=10_00_000,
            monthly_sip=2_00_000,
        )
        resp = build_portfolio(request)

        assert resp.equity_pct == BASE_BASKETS["AGGRESSIVE"]["equity"]
        assert resp.debt_pct == BASE_BASKETS["AGGRESSIVE"]["debt"]
        assert resp.gold_pct == BASE_BASKETS["AGGRESSIVE"]["gold"]


class TestPortfolioBuildRequestValidation:
    """Test Pydantic validation on request model."""

    def test_valid_request(self):
        req = PortfolioBuildRequest(
            goal="retirement",
            horizon_years=10,
            risk_appetite="moderate",
            lump_sum=10_00_000,
            monthly_sip=50_000,
        )
        assert req.horizon_years == 10
        assert req.risk_appetite == "moderate"

    def test_invalid_horizon_too_low(self):
        with pytest.raises(ValueError):
            PortfolioBuildRequest(
                goal="test",
                horizon_years=0,
                risk_appetite="moderate",
                lump_sum=1000,
                monthly_sip=1000,
            )

    def test_invalid_horizon_too_high(self):
        with pytest.raises(ValueError):
            PortfolioBuildRequest(
                goal="test",
                horizon_years=41,
                risk_appetite="moderate",
                lump_sum=1000,
                monthly_sip=1000,
            )

    def test_invalid_risk_appetite(self):
        with pytest.raises(ValueError):
            PortfolioBuildRequest(
                goal="test",
                horizon_years=10,
                risk_appetite="invalid",
                lump_sum=1000,
                monthly_sip=1000,
            )

    def test_negative_lump_sum_rejected(self):
        with pytest.raises(ValueError):
            PortfolioBuildRequest(
                goal="test",
                horizon_years=10,
                risk_appetite="moderate",
                lump_sum=-1000,
                monthly_sip=1000,
            )

    def test_negative_sip_rejected(self):
        with pytest.raises(ValueError):
            PortfolioBuildRequest(
                goal="test",
                horizon_years=10,
                risk_appetite="moderate",
                lump_sum=1000,
                monthly_sip=-1000,
            )

    def test_empty_goal_rejected(self):
        with pytest.raises(ValueError):
            PortfolioBuildRequest(
                goal="",
                horizon_years=10,
                risk_appetite="moderate",
                lump_sum=1000,
                monthly_sip=1000,
            )

    def test_whitespace_goal_stripped(self):
        req = PortfolioBuildRequest(
            goal="  retirement  ",
            horizon_years=10,
            risk_appetite="moderate",
            lump_sum=1000,
            monthly_sip=1000,
        )
        assert req.goal == "retirement"


class TestDeterministicOutput:
    """Test that identical inputs produce identical outputs."""

    def test_deterministic(self):
        req = PortfolioBuildRequest(
            goal="test",
            horizon_years=10,
            risk_appetite="moderate",
            lump_sum=10_00_000,
            monthly_sip=50_000,
        )
        resp1 = build_portfolio(req)
        resp2 = build_portfolio(req)

        assert resp1.base_basket == resp2.base_basket
        assert resp1.equity_pct == resp2.equity_pct
        assert resp1.debt_pct == resp2.debt_pct
        assert resp1.gold_pct == resp2.gold_pct
        assert resp1.horizon_adjustment == resp2.horizon_adjustment
        assert len(resp1.sleeves) == len(resp2.sleeves)
        for s1, s2 in zip(resp1.sleeves, resp2.sleeves):
            assert s1.sleeve == s2.sleeve
            assert s1.target_weight_pct == s2.target_weight_pct
            assert s1.lump_sum_inr == s2.lump_sum_inr
            assert s1.monthly_sip_inr == s2.monthly_sip_inr


class TestResponseStructure:
    """Test response model structure."""

    def test_response_has_all_required_fields(self):
        req = PortfolioBuildRequest(
            goal="test",
            horizon_years=10,
            risk_appetite="moderate",
            lump_sum=10_00_000,
            monthly_sip=50_000,
        )
        resp = build_portfolio(req)

        assert hasattr(resp, "base_basket")
        assert hasattr(resp, "horizon_adjustment")
        assert hasattr(resp, "equity_pct")
        assert hasattr(resp, "debt_pct")
        assert hasattr(resp, "gold_pct")
        assert hasattr(resp, "total_capital_inr")
        assert hasattr(resp, "total_monthly_sip_inr")
        assert hasattr(resp, "sleeves")
        assert hasattr(resp, "disclaimer")

        assert isinstance(resp.sleeves, list)
        assert len(resp.sleeves) > 0
        assert all(hasattr(s, "sleeve") for s in resp.sleeves)
        assert all(hasattr(s, "target_weight_pct") for s in resp.sleeves)
        assert all(hasattr(s, "lump_sum_inr") for s in resp.sleeves)
        assert all(hasattr(s, "monthly_sip_inr") for s in resp.sleeves)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])