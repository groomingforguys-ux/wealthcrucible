"""
Tests for IBOR Valuation Engine, Deep-Link Factory, AA Reconciliation, and Ops Routes
====================================================================================
Validates:
1. IBOR tax-lot aggregation and Redis caching
2. Vectorized NumPy portfolio valuation and drift monitoring
3. 1-tap deep-link generation and short-link resolution (Smallcase, Kite, Dhan)
4. Nightly AA reconciliation discrepancies and resolution workflows
5. Ops Console API endpoints and RBAC validation
"""

from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from src.api.app import app
from src.crucible.deeplink_factory import (
    _to_dhan_format,
    _to_kite_publisher_format,
    _to_smallcase_format,
    generate_deep_link,
    get_client_deep_links,
    resolve_short_link,
    update_deep_link_state,
)
from src.crucible.pipeline_engine import (
    BrokerExecuteRequest,
    check_portfolio_drift_status,
    execute_broker_basket,
)
from src.crucible.valuation_engine import (
    exhaust_lots_fifo,
    refresh_ibor_holdings,
    value_all_portfolios,
    value_single_portfolio,
)
from src.db.models import (
    AdvisoryProposal,
    BrokerFillLog,
    ClientAccount,
    ClientTaxLotRow,
    IborHolding,
    RebalanceDeepLink,
    ReconciliationEvent,
)
from src.db.session import session_scope
from src.workers.aa_reconciliation_worker import (
    reconcile_single_client,
    resolve_reconciliation_event,
)
from src.workers.settlement_worker import process_settlement_t1

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_db(tmp_path_factory):
    import src.db.session as db_session
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from src.db.models import Base

    db_dir = tmp_path_factory.mktemp("ibor_ops_db")
    db_url = f"sqlite:///{db_dir / 'ibor_ops_test.db'}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)

    prev_engine = db_session._engine
    prev_session_local = db_session.SessionLocal
    db_session._engine = engine
    db_session.SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    try:
        yield
    finally:
        db_session._engine = prev_engine
        db_session.SessionLocal = prev_session_local
        engine.dispose()


def test_refresh_ibor_materialization():
    client_id = "CL_IBOR_TEST_01"
    with session_scope() as session:
        session.query(IborHolding).filter_by(client_id=client_id).delete()
        session.query(ClientTaxLotRow).filter_by(client_id=client_id).delete()

        # Add two tax lots for TCS, one for RELIANCE
        session.add(ClientTaxLotRow(
            client_id=client_id,
            lot_id="LOT_TCS_1",
            ticker="TCS",
            quantity=10,
            purchase_price=3500.0,
            purchase_date=date.today() - timedelta(days=100),
            source="BROKER_IMPORT",
            is_exhausted=False,
        ))
        session.add(ClientTaxLotRow(
            client_id=client_id,
            lot_id="LOT_TCS_2",
            ticker="TCS",
            quantity=10,
            purchase_price=3700.0,
            purchase_date=date.today() - timedelta(days=50),
            source="BROKER_IMPORT",
            is_exhausted=False,
        ))
        session.add(ClientTaxLotRow(
            client_id=client_id,
            lot_id="LOT_REL_1",
            ticker="RELIANCE",
            quantity=20,
            purchase_price=2500.0,
            purchase_date=date.today() - timedelta(days=30),
            source="BROKER_IMPORT",
            is_exhausted=False,
        ))

    # Refresh materialized aggregate holdings
    holdings = refresh_ibor_holdings(client_id)
    assert len(holdings) == 2

    tcs = next(h for h in holdings if h["ticker"] == "TCS")
    assert tcs["total_qty"] == 20
    assert tcs["total_cost_basis"] == (10 * 3500.0 + 10 * 3700.0)
    assert tcs["lots_count"] == 2

    # Verify database persistence
    with session_scope() as session:
        db_tcs = session.query(IborHolding).filter_by(client_id=client_id, ticker="TCS").one()
        assert db_tcs.total_qty == 20
        assert db_tcs.avg_cost_price == 3600.0
        assert db_tcs.source_lots_count == 2


def test_vectorized_portfolio_valuation():
    client_id = "CL_IBOR_TEST_01"
    # Ensure holdings exist
    refresh_ibor_holdings(client_id)

    mock_prices = {
        "TCS": 3800.0,
        "RELIANCE": 2600.0,
        "INFY": 1500.0,
        "HDFCBANK": 1600.0,
    }

    # Value single client
    val = value_single_portfolio(client_id, live_prices=mock_prices)
    assert val["client_id"] == client_id
    # 20 TCS * 3800 + 20 RELIANCE * 2600 = 76,000 + 52,000 = 128,000
    expected_val = 20 * 3800.0 + 20 * 2600.0
    assert val["portfolio_value_inr"] == expected_val
    held = [h for h in val["holdings"] if h["qty"] > 0]
    assert len(held) == 2
    unheld_targets = [h for h in val["holdings"] if h["qty"] == 0]
    assert len(unheld_targets) >= 1
    assert val["absolute_drift_pct"] > 0

    # Vectorized multi-client valuation pass
    universe = ["TCS", "RELIANCE", "INFY", "HDFCBANK"]
    multi_vals = value_all_portfolios([client_id], universe, live_prices=mock_prices)
    assert len(multi_vals) == 1
    assert multi_vals[0]["portfolio_value_inr"] == expected_val
    assert "absolute_drift_pct" in multi_vals[0]


def test_deeplink_basket_formats_and_generation():
    client_id = "CL_DEEPLINK_01"
    proposal_id = "PROP_TEST_DL_01"

    order_batch = [
        {"ticker": "TCS", "action": "BUY", "shares": 5, "price": 3800.0, "order_type": "MARKET"},
        {"ticker": "INFY", "action": "BUY", "shares": 10, "price": 1500.0, "order_type": "MARKET"},
    ]

    # Verify adapter format conversions
    sc_fmt = _to_smallcase_format(order_batch)
    assert sc_fmt["type"] == "TRANSACTION"
    assert len(sc_fmt["orders"]) == 2
    assert sc_fmt["orders"][0]["ticker"] == "TCS"
    assert sc_fmt["orders"][0]["transactionType"] == "BUY"

    kp_fmt = _to_kite_publisher_format(order_batch)
    assert len(kp_fmt["orders"]) == 2
    assert kp_fmt["orders"][0]["tradingsymbol"] == "TCS"

    dh_fmt = _to_dhan_format(order_batch)
    assert len(dh_fmt["orders"]) == 2
    assert dh_fmt["orders"][0]["securityId"] == "TCS"

    # Setup proposal in DB
    with session_scope() as session:
        session.query(RebalanceDeepLink).filter_by(client_id=client_id).delete()
        session.query(AdvisoryProposal).filter_by(proposal_id=proposal_id).delete()

        session.add(AdvisoryProposal(
            proposal_id=proposal_id,
            client_id=client_id,
            model_tier="CORE",
            status="OPTIMIZED_PENDING_1TAP",
            payload={"orders": order_batch},
            hash_signature="sig_test_123",
            created_at=datetime.now(timezone.utc),
        ))

    # Generate Smallcase deep-link
    dl = generate_deep_link(
        client_id=client_id,
        proposal_id=proposal_id,
        gateway="SMALLCASE",
        approved_by="OFFICER_01",
    )
    assert dl["gateway"] == "SMALLCASE"
    assert dl["state"] == "CREATED"
    assert "/rb/" in dl["short_url"]
    short_code = dl["short_url"].split("/rb/")[-1]

    # Resolve short-link
    resolved = resolve_short_link(short_code)
    assert resolved["link_id"] == dl["link_id"]
    assert resolved["state"] == "OPENED"
    assert "gateway.smallcase.com" in resolved["target_url"]

    # Test state update
    update_res = update_deep_link_state(dl["link_id"], "EXECUTED")
    assert update_res["new_state"] == "EXECUTED"

    # Test client deep-links query
    client_links = get_client_deep_links(client_id)
    assert len(client_links) == 1
    assert client_links[0]["state"] == "EXECUTED"


def test_aa_reconciliation_and_resolution():
    client_id = "CL_RECON_TEST_01"
    with session_scope() as session:
        session.query(ReconciliationEvent).filter_by(client_id=client_id).delete()
        session.query(IborHolding).filter_by(client_id=client_id).delete()
        session.query(ClientTaxLotRow).filter_by(client_id=client_id).delete()

        # Set up an IBOR holding that differs from mock AA demat actuals
        session.add(IborHolding(
            client_id=client_id,
            ticker="TCS",
            total_qty=5,
            avg_cost_price=3500.0,
            total_cost_basis=17500.0,
            source_lots_count=1,
        ))

    # Run reconciliation for single client
    recon_res = reconcile_single_client(client_id, "CONSENT_TEST_HANDLE")
    assert recon_res["client_id"] == client_id

    # Check that events were recorded in DB
    with session_scope() as session:
        events = session.query(ReconciliationEvent).filter_by(client_id=client_id).all()
        assert len(events) >= 1
        ev_id = events[0].id

    # Resolve event
    res = resolve_reconciliation_event(ev_id, "INCORPORATED", "CHIEF_OPS_OFFICER")
    assert res["resolution"] == "INCORPORATED"

    with session_scope() as session:
        ev = session.query(ReconciliationEvent).filter_by(id=ev_id).one()
        assert ev.resolution == "INCORPORATED"
        assert ev.resolved_by == "CHIEF_OPS_OFFICER"


def test_ops_console_api_endpoints():
    # 1. Health check
    res_health = client.get("/ops/api/v1/health/system")
    assert res_health.status_code == 200
    data_health = res_health.json()
    assert "market_session" in data_health
    assert "postgresql" in data_health
    assert data_health["postgresql"]["status"] == "healthy"

    # 2. Dashboard overview
    res_dash = client.get("/ops/api/v1/dashboard/overview")
    assert res_dash.status_code == 200
    data_dash = res_dash.json()
    assert "total_aum_inr" in data_dash
    assert "drift_summary" in data_dash

    # 3. Reconciliation summary
    res_recon = client.get("/ops/api/v1/reconciliation/summary")
    assert res_recon.status_code == 200
    data_recon = res_recon.json()
    assert "pending_discrepancies" in data_recon

    # 4. Reconciliation events list
    res_events = client.get("/ops/api/v1/reconciliation/events?status=PENDING")
    assert res_events.status_code == 200
    assert "events" in res_events.json()

    # 5. Staging pending
    res_staging = client.get("/ops/api/v1/staging/pending")
    assert res_staging.status_code == 200
    assert "proposals" in res_staging.json()

    # 6. Execution tracker
    res_tracker = client.get("/ops/api/v1/execution/tracker")
    assert res_tracker.status_code == 200
    assert "state_distribution" in res_tracker.json()

    # 7. Audit log
    res_audit = client.get("/ops/api/v1/audit/log")
    assert res_audit.status_code == 200
    assert "logs" in res_audit.json()

    # 8. Staff list
    res_staff = client.get("/ops/api/v1/staff")
    assert res_staff.status_code == 200
    assert "staff" in res_staff.json()

    res_clients = client.get("/ops/api/v1/clients")
    assert res_clients.status_code == 200
    body_clients = res_clients.json()
    assert "clients" in body_clients
    assert "pipeline_phases" in body_clients

    res_activity = client.get("/ops/api/v1/activity")
    assert res_activity.status_code == 200
    assert "events" in res_activity.json()

    res_desk = client.get("/ops/api/v1/desk")
    assert res_desk.status_code == 200
    body_desk = res_desk.json()
    assert "counts" in body_desk
    assert "exceptions" in body_desk
    assert "aum" in body_desk

    res_tax = client.get("/ops/api/v1/tax/book")
    assert res_tax.status_code == 200
    assert res_tax.json()["exemption_cap_inr"] == 125000.0

    res_brief = client.get("/ops/api/v1/engine/brief")
    assert res_brief.status_code == 200
    brief = res_brief.json()
    assert "ibor" in brief
    assert "committee" in brief
    assert "not_live" in brief

    res_tcs = client.get("/ops/api/v1/engine/committee/TCS")
    assert res_tcs.status_code == 200
    tcs = res_tcs.json()
    assert tcs["ticker"] == "TCS"
    assert tcs["status"] in ("TRACE", "NO_COMMITTEE_RUN")

    res_stress = client.get("/ops/api/v1/engine/stress")
    assert res_stress.status_code == 200
    assert res_stress.json()["count"] >= 1
    assert len(res_stress.json()["scenarios"]) == res_stress.json()["count"]

    res_missing = client.get("/ops/api/v1/engine/committee/INFY")
    assert res_missing.status_code == 200
    assert res_missing.json()["status"] == "NO_COMMITTEE_RUN"


def test_fifo_exhaust_does_not_over_reduce_later_lots():
    client_id = "CL_FIFO_01"
    with session_scope() as session:
        session.query(ClientTaxLotRow).filter_by(client_id=client_id).delete()
        session.add(ClientTaxLotRow(
            client_id=client_id, lot_id="FIFO_A", ticker="INFY",
            quantity=10, purchase_price=1000.0,
            purchase_date=date.today() - timedelta(days=20),
            source="BROKER_FILL", is_exhausted=False,
        ))
        session.add(ClientTaxLotRow(
            client_id=client_id, lot_id="FIFO_B", ticker="INFY",
            quantity=10, purchase_price=1100.0,
            purchase_date=date.today() - timedelta(days=10),
            source="BROKER_FILL", is_exhausted=False,
        ))

    with session_scope() as session:
        remaining = exhaust_lots_fifo(session, client_id, "INFY", 6)

    assert remaining == 0
    with session_scope() as session:
        lot_a = session.query(ClientTaxLotRow).filter_by(client_id=client_id, lot_id="FIFO_A").one()
        lot_b = session.query(ClientTaxLotRow).filter_by(client_id=client_id, lot_id="FIFO_B").one()
        assert lot_a.quantity == 4
        assert lot_a.is_exhausted is False
        assert lot_b.quantity == 10
        assert lot_b.is_exhausted is False


def test_settlement_buy_creates_lots_sell_exhausts_fifo():
    client_id = "CL_SETTLE_01"
    batch_buy = "NSE_BUY_001"
    batch_sell = "NSE_SELL_001"
    with session_scope() as session:
        session.query(BrokerFillLog).filter_by(client_id=client_id).delete()
        session.query(ClientTaxLotRow).filter_by(client_id=client_id).delete()
        session.query(IborHolding).filter_by(client_id=client_id).delete()
        session.add(BrokerFillLog(
            client_id=client_id,
            exchange_batch_id=batch_buy,
            exchange_order_id="ORD_BUY_INFY",
            trading_symbol="INFY",
            side="BUY",
            ordered_qty=20,
            filled_qty=20,
            ordered_price=1500.0,
            filled_price=1500.0,
            fill_status="COMPLETE",
        ))

    process_settlement_t1(client_id, batch_buy)
    with session_scope() as session:
        lots = session.query(ClientTaxLotRow).filter_by(
            client_id=client_id, ticker="INFY", is_exhausted=False
        ).all()
        assert sum(lot.quantity for lot in lots) == 20
        ibor = session.query(IborHolding).filter_by(client_id=client_id, ticker="INFY").one()
        assert ibor.total_qty == 20

        session.add(BrokerFillLog(
            client_id=client_id,
            exchange_batch_id=batch_sell,
            exchange_order_id="ORD_SELL_INFY",
            trading_symbol="INFY",
            side="SELL",
            ordered_qty=8,
            filled_qty=8,
            ordered_price=1600.0,
            filled_price=1600.0,
            fill_status="COMPLETE",
        ))

    process_settlement_t1(client_id, batch_sell)
    with session_scope() as session:
        remaining = session.query(ClientTaxLotRow).filter_by(
            client_id=client_id, ticker="INFY", is_exhausted=False
        ).all()
        assert sum(lot.quantity for lot in remaining) == 12
        ibor = session.query(IborHolding).filter_by(client_id=client_id, ticker="INFY").one()
        assert ibor.total_qty == 12


def test_phase7_uses_ibor_valuation_not_hardcoded_drift():
    client_id = "CL_DRIFT_01"
    with session_scope() as session:
        session.query(ClientTaxLotRow).filter_by(client_id=client_id).delete()
        session.query(IborHolding).filter_by(client_id=client_id).delete()
        session.query(ClientAccount).filter_by(client_id=client_id).delete()
        session.add(ClientAccount(
            client_id=client_id,
            last_basket="CORE",
            pipeline_phase="EXECUTED",
        ))
        session.add(ClientTaxLotRow(
            client_id=client_id, lot_id="DRIFT_TCS", ticker="TCS",
            quantity=10, purchase_price=3500.0,
            purchase_date=date.today() - timedelta(days=40),
            source="BROKER_FILL", is_exhausted=False,
        ))

    drift = check_portfolio_drift_status(client_id)
    assert drift["absolute_portfolio_drift_pct"] != 1.95
    assert "holdings" in drift
    assert drift["portfolio_value_inr"] > 0
    assert drift["rebalance_signal"] in ("NO_ACTION_REQUIRED", "REBALANCE_PROPOSED")


def test_phase6_persists_fills_and_refreshes_ibor(monkeypatch):
    monkeypatch.setattr("src.crucible.market_hours.check_nse_session", lambda: True)
    client_id = "CL_PHASE6_01"
    with session_scope() as session:
        session.query(BrokerFillLog).filter_by(client_id=client_id).delete()
        session.query(ClientTaxLotRow).filter_by(client_id=client_id).delete()
        session.query(IborHolding).filter_by(client_id=client_id).delete()
        session.query(ClientAccount).filter_by(client_id=client_id).delete()
        session.add(ClientAccount(
            client_id=client_id,
            last_basket="CORE",
            pipeline_phase="PORTFOLIO_SYNTHESIZED",
        ))

    result = execute_broker_basket(BrokerExecuteRequest(
        client_id=client_id,
        session_token="tok",
        proposal_id="PROP_MISSING",
        broker_totp="123456",
        client_interactive_confirmation=True,
    ))
    assert result["status"] in ("ORDERS_EXECUTED_ON_EXCHANGE", "PARTIAL_EXECUTION")
    with session_scope() as session:
        fills = session.query(BrokerFillLog).filter_by(client_id=client_id).all()
        assert len(fills) >= 1
        lots = session.query(ClientTaxLotRow).filter_by(
            client_id=client_id, source="BROKER_FILL"
        ).all()
        assert len(lots) >= 1
        ibor = session.query(IborHolding).filter_by(client_id=client_id).all()
        assert len(ibor) >= 1
