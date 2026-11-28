"""Tests for Crucible-powered 4th AI Portfolio Maker, Backtester, and Goal Rebalancer."""

from __future__ import annotations

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from src.api.app import app
from src.backtest.custom_portfolio_backtest import (
    load_returns_dataframe,
    run_custom_portfolio_backtest,
)
from src.portfolio.crucible_allocator import (
    OptimizationMethod,
    compute_optimal_weights,
)
from src.portfolio.rebalance_policies import (
    RebalanceGoal,
    RebalanceMethod,
    select_personalized_policy,
)

client = TestClient(app)


def test_crucible_optimizers_sum_to_one_and_respect_bounds():
    rng = np.random.default_rng(42)
    tickers = ["TCS", "HDFCBANK", "RELIANCE", "ITC", "GOLDBEES"]
    rets = pd.DataFrame(
        rng.normal(0.0005, 0.015, size=(120, len(tickers))),
        columns=tickers,
    )
    for method in OptimizationMethod:
        weights = compute_optimal_weights(
            tickers=tickers,
            returns_df=rets,
            method=method,
            min_weight=0.05,
            max_weight=0.45,
        )
        assert set(weights.keys()) == set(tickers)
        assert abs(sum(weights.values()) - 1.0) < 1e-4
        for w in weights.values():
            assert 0.049 <= w <= 0.451


def test_goal_based_policy_selection():
    protect = select_personalized_policy("CONSERVATIVE", RebalanceGoal.PROTECT, horizon_years=2.0)
    assert protect.optimizer == OptimizationMethod.MIN_VARIANCE
    assert protect.method == RebalanceMethod.RISK_BASED
    assert protect.target_equity_pct <= 45.0

    growth = select_personalized_policy("AGGRESSIVE", RebalanceGoal.GROWTH, horizon_years=8.0)
    assert growth.optimizer == OptimizationMethod.MAX_SHARPE
    assert growth.target_equity_pct == 85.0

    cash_flow = select_personalized_policy("BALANCED", RebalanceGoal.CASH_FLOW, horizon_years=5.0)
    assert cash_flow.optimizer == OptimizationMethod.RISK_PARITY
    assert cash_flow.method == RebalanceMethod.CASH_FLOW


def test_custom_portfolio_backtest_with_local_parquet():
    weights = {"TCS": 0.25, "HDFCBANK": 0.25, "RELIANCE": 0.25, "ITC": 0.25}
    df = load_returns_dataframe(list(weights.keys()), lookback_days=252)
    assert not df.empty

    res = run_custom_portfolio_backtest(
        target_weights=weights,
        initial_capital=1_000_000.0,
        rebalance_interval_days=30,
        drift_corridor_pct=4.0,
        windows=("1Y",),
    )
    assert res["status"] == "OK"
    assert "1Y" in res["windows"]
    w1y = res["windows"]["1Y"]
    assert w1y["final_nav"] > 0
    assert w1y["rebalance_events"] >= 1
    assert len(w1y["equity_curve"]) > 5


def test_api_custom_portfolio_backtest_and_goal_rebalance():
    # 1. Build 4th Custom AI Portfolio
    payload = {
        "client_id": "TEST_CUSTOM_001",
        "age": "35_50",
        "income": "₹25L – ₹50L",
        "buffer": "YES_6M",
        "horizon": "7Y_PLUS",
        "reflex": "BALANCED",
        "objective": "GROWTH",
        "knowledge": "INTERMEDIATE",
        "dependents": "SOME",
        "capital": 1_500_000.0,
        "broker": "ZERODHA",
        "excluded_sectors": [],
        "excluded_tickers": ["RELIANCE"],
        "client_consent": True,
        "goal": "TAX_AWARE",
        "horizon_years": 7.0,
        "optimizer_override": "HRP",
        "run_backtest": True,
    }
    resp = client.post("/api/v1/crucible/custom-portfolio", json=payload)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["offering"] == "CUSTOM_AI_PORTFOLIO"
    assert data["policy"]["optimizer"] == "HRP"
    assert "RELIANCE" not in data["target_weights"]
    assert data["backtest"]["status"] == "OK"
    assert "1Y" in data["backtest"]["windows"]

    # 2. Backtest endpoint (both custom & published basket)
    bt_resp = client.post(
        "/api/v1/crucible/backtest-portfolio",
        json={"basket": "CORE", "windows": ["1Y"]},
    )
    assert bt_resp.status_code == 200, bt_resp.text
    assert bt_resp.json()["mode"] == "PUBLISHED_BASKET"

    # 3. Goal-based Cash-Flow Rebalance (new SIP deposit)
    reb_resp = client.post(
        "/api/v1/crucible/goal-rebalance",
        json={
            "client_id": "TEST_CUSTOM_001",
            "goal": "CASH_FLOW",
            "horizon_years": 6.0,
            "target_weights": {"TCS": 0.4, "HDFCBANK": 0.3, "ITC": 0.3},
            "holdings": {"TCS": 50, "HDFCBANK": 50, "ITC": 50},
            "new_deposit_inr": 50_000.0,
            "client_consent": True,
        },
    )
    assert reb_resp.status_code == 200, reb_resp.text
    reb_data = reb_resp.json()
    assert reb_data["policy"]["method"] == "CASH_FLOW"
    assert reb_data["execution_requires_client_confirmation"] is True

    # 4. Ops Console policy metadata endpoint
    ops_resp = client.get("/ops/api/v1/engine/custom-policies")
    assert ops_resp.status_code == 200
    assert "HRP" in ops_resp.json()["optimizers"]
