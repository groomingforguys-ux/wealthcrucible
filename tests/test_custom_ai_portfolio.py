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


def test_api_custom_portfolio_backtest_and_goal_rebalance(monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from src.db import session as db_session
    from src.db.models import Base

    # Use local in-memory SQLite so full end-to-end DB + webhook flow runs deterministically offline
    mem_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(mem_engine)
    mem_factory = sessionmaker(bind=mem_engine, autoflush=False, autocommit=False)
    monkeypatch.setattr(db_session, "_engine", mem_engine)
    monkeypatch.setattr(db_session, "SessionLocal", mem_factory)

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
    assert "GOLDBEES" in data["target_weights"]
    assert "LIQUIDBEES" in data["target_weights"]
    assert abs(sum(data["target_weights"].values()) - 1.0) < 1e-3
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

    # 4. Goal rebalance without explicit target_weights loads persisted CUSTOM_AI targets
    auto_reb = client.post(
        "/api/v1/crucible/goal-rebalance",
        json={
            "client_id": "TEST_CUSTOM_001",
            "goal": "TAX_AWARE",
            "horizon_years": 7.0,
            "holdings": {"TCS": 30, "GOLDBEES": 500},
            "new_deposit_inr": 0.0,
            "force": True,
            "client_consent": True,
        },
    )
    assert auto_reb.status_code == 200, auto_reb.text
    auto_data = auto_reb.json()
    assert "GOLDBEES" in auto_data["target_weights"]

    # 5. Deep-link generation & Broker Fill Webhook reconciliation on CUSTOM_AI proposal
    proposal_id = data["proposal"]["proposal_id"]
    from src.crucible.deeplink_factory import generate_deep_link
    from src.db.models import AdvisoryProposal, RebalanceDeepLink
    from src.db.session import session_scope

    dl = generate_deep_link(
        client_id="TEST_CUSTOM_001",
        proposal_id=proposal_id,
        gateway="SMALLCASE",
        approved_by="TEST_OPS",
    )
    assert dl["orders_count"] > 0

    fill_resp = client.post(
        "/api/v1/webhooks/broker/zerodha/fills",
        json={
            "client_id": "TEST_CUSTOM_001",
            "proposal_id": proposal_id,
            "link_id": dl["link_id"],
            "tradingsymbol": "GOLDBEES",
            "transaction_type": "BUY",
            "quantity": 10,
            "filled_quantity": 10,
            "price": 65.0,
            "average_price": 65.0,
            "status": "COMPLETE",
        },
    )
    assert fill_resp.status_code == 200
    assert fill_resp.json()["fills_recorded"] == 1

    with session_scope() as session:
        prop_row = session.query(AdvisoryProposal).filter_by(proposal_id=proposal_id).one()
        dl_row = session.query(RebalanceDeepLink).filter_by(link_id=dl["link_id"]).one()
        assert prop_row.status == "EXECUTED_CONFIRMED"
        assert dl_row.state == "EXECUTED"


def test_alert_worker_suppression_and_delivery():
    from src.workers.alert_worker import send_rebalance_alert

    suppressed = send_rebalance_alert("C1", 3.5, 200.0, 450.0, "High friction")
    assert suppressed["status"] == "SUPPRESSED"

    notified = send_rebalance_alert("C1", 4.5, 2500.0, 450.0, "Drift breach")
    assert notified["status"] == "NOTIFIED"
    assert notified["delivery"] == "LOGGED_ONLY"


def test_factor_ranked_selection_and_shrunk_max_sharpe():
    import numpy as np
    from src.crucible.custom_portfolio_service import _select_custom_tickers
    from src.personalization.models import RiskProfile
    from src.portfolio.crucible_allocator import optimize_max_sharpe

    selected, sector_map = _select_custom_tickers(
        RiskProfile.BALANCED,
        excluded_sectors=[],
        excluded_tickers=["TCS"],
        include_tickers=[],
    )
    assert len(selected) <= 15
    assert "TCS" not in selected
    counts = {}
    for t in selected:
        sec = sector_map[t]
        counts[sec] = counts.get(sec, 0) + 1
    assert max(counts.values()) <= 4

    mu = np.array([0.45, 0.08, 0.12, 0.10, 0.14, 0.09])
    cov = np.eye(6) * 0.04
    w = optimize_max_sharpe(mu, cov, min_w=0.04, max_w=0.25)
    assert abs(float(np.sum(w)) - 1.0) < 1e-6
    assert float(np.min(w)) >= 0.04 - 1e-6
    assert float(np.max(w)) <= 0.25 + 1e-6


def test_offline_custom_portfolio_db_fallback(monkeypatch):
    monkeypatch.setenv("DISABLE_DB_PERSISTENCE", "true")
    resp = client.post(
        "/api/v1/crucible/custom-portfolio",
        json={
            "client_id": "OFFLINE_TEST_001",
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
            "run_backtest": True,
        },
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["offering"] == "CUSTOM_AI_PORTFOLIO"
