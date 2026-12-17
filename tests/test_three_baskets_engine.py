"""Comprehensive tests for the Unified 3-Basket Engine (Steps 1-5)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from src.api.app import app
from src.three_baskets.db_models import (
    BasketORM,
    BasketVersionORM,
    ClientPortfolioORM,
    ThreeBasketsBase,
)
from src.db.session import get_db
from src.three_baskets.engine.backtester import run_tri_backtest
from src.three_baskets.engine.solver import (
    compute_dynamic_min_ticket_inr,
    solve_initial_investment,
    solve_rebalance_plan,
)
from src.three_baskets.execution.base import ApprovalGateError
from src.three_baskets.execution.demat_adapter import DematBrokerAdapter
from src.three_baskets.execution.mf_adapter import MfRailAdapter
from src.three_baskets.ingestion.amfi_nav import parse_amfi_nav_text
from src.three_baskets.ingestion.exchange_tri import compute_adjusted_tri_price
from src.three_baskets.ingestion.master_sheet import create_draft_version_from_csv
from src.three_baskets.models import (
    BasketConstituentModel,
    BasketModel,
    ClientPortfolioModel,
    ClientTaxLotModel,
    InstrumentMetadata,
    InstrumentModel,
    ProposedLeg,
    RebalanceProposalModel,
    validate_version_publish_invariants,
)
from src.three_baskets.seed import seed_three_baskets_catalog


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    ThreeBasketsBase.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSession()
    seed_three_baskets_catalog(session, seed_prices=True)
    try:
        yield session
    finally:
        session.close()


def _demat_inst(idx: str, symbol: str, asset_class: str = "ETF") -> InstrumentModel:
    return InstrumentModel(
        id=idx,
        isin=f"INF0000000{idx[-2:]}",
        symbol=symbol,
        name=symbol,
        asset_class=asset_class,  # type: ignore[arg-type]
        execution_rail="DEMAT_EXCHANGE",
        plan_type="NA",
    )


def _mf_inst(idx: str, symbol: str, plan: str = "REGULAR", amfi: int = 100001) -> InstrumentModel:
    return InstrumentModel(
        id=idx,
        isin=f"INF1111111{idx[-2:]}",
        symbol=symbol,
        amfi_code=amfi,
        name=symbol,
        asset_class="MF",
        execution_rail="RTA_MF",
        plan_type=plan,  # type: ignore[arg-type]
        metadata=InstrumentMetadata(
            min_initial_amt=5000.0,
            min_additional_amt=1000.0,
            investment_multiples=500.0,
            exit_load_days=365,
            exit_load_bps=100,
        ),
    )


def test_weight_sum_10000_bps_and_rail_plan_isolation() -> None:
    basket = BasketModel(
        id="b1",
        slug="test-demat",
        name="Test Demat",
        category="MULTI_ASSET",
        execution_rail="DEMAT_EXCHANGE",
        regulatory_mode="RIA_DIRECT",
    )
    i1 = _demat_inst("inst-01", "NIFTYBEES")
    i2 = _demat_inst("inst-02", "GOLDBEES")
    i_mf = _mf_inst("inst-03", "PPFCF-DIR", plan="DIRECT")

    # 1. Sum != 10000 must fail
    with pytest.raises(ValueError, match="10000"):
        validate_version_publish_invariants(
            basket,
            [
                BasketConstituentModel(instrument_id="inst-01", sleeve="CORE", target_weight_bps=6000),
                BasketConstituentModel(instrument_id="inst-02", sleeve="GOLD", target_weight_bps=3500),
            ],
            {"inst-01": i1, "inst-02": i2},
        )

    # 2. Mixing DEMAT_EXCHANGE and RTA_MF must fail
    with pytest.raises(ValueError, match="never mix DEMAT_EXCHANGE and RTA_MF"):
        validate_version_publish_invariants(
            basket,
            [
                BasketConstituentModel(instrument_id="inst-01", sleeve="CORE", target_weight_bps=5000),
                BasketConstituentModel(instrument_id="inst-03", sleeve="MF", target_weight_bps=5000),
            ],
            {"inst-01": i1, "inst-03": i_mf},
        )

    # 3. Mixing REGULAR and DIRECT inside RTA_MF basket must fail
    mf_basket = BasketModel(
        id="b2",
        slug="test-mf-reg",
        name="Test MF Reg",
        category="MF",
        execution_rail="RTA_MF",
        regulatory_mode="MFD_REGULAR",
    )
    i_reg = _mf_inst("inst-04", "PPFCF-REG", plan="REGULAR", amfi=100002)
    with pytest.raises(ValueError, match="never mix REGULAR and DIRECT"):
        validate_version_publish_invariants(
            mf_basket,
            [
                BasketConstituentModel(instrument_id="inst-04", sleeve="FLEXI", target_weight_bps=5000),
                BasketConstituentModel(instrument_id="inst-03", sleeve="FLEXI", target_weight_bps=5000),
            ],
            {"inst-04": i_reg, "inst-03": i_mf},
        )


def test_sebi_distributor_vs_advisory_isolation(db_session: Session) -> None:
    # Pydantic level
    with pytest.raises(ValueError, match="SEBI isolation error"):
        ClientPortfolioModel(
            id="cp-1",
            client_id="cli-1",
            basket_id="basket-multi-asset-balanced",
            regulatory_mode="DISTRIBUTOR",
            basket_regulatory_mode="RIA_DIRECT",
        )

    with pytest.raises(ValueError, match="SEBI isolation error"):
        ClientPortfolioModel(
            id="cp-2",
            client_id="cli-2",
            basket_id="basket-mf-wealth-core",
            regulatory_mode="ADVISORY",
            basket_regulatory_mode="MFD_REGULAR",
        )

    # Database CheckConstraint level
    db_session.add(
        ClientPortfolioORM(
            id="cp-bad-db",
            client_id="cli-bad",
            basket_id="basket-equity-core",
            regulatory_mode="DISTRIBUTOR",
            basket_regulatory_mode="RA_MODEL",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_reit_invit_distribution_adjusted_tri_math() -> None:
    # Day 0: raw=100, tri=100
    tri0 = compute_adjusted_tri_price(None, None, raw_close=100.0)
    assert tri0 == 100.0

    # Day 1: raw drops to 98 on ex-date, distribution_cash = 5.0 -> total return = (98 + 5) / 100 = 1.03
    tri1 = compute_adjusted_tri_price(tri0, 100.0, raw_close=98.0, distribution_cash=5.0)
    assert tri1 == pytest.approx(103.0, rel=1e-5)

    # Backtester reflects TRI > Raw when distributions exist
    c = [BasketConstituentModel(instrument_id="reit-1", sleeve="REIT", target_weight_bps=10000)]
    series = {
        "reit-1": [
            (date(2026, 1, 1), 100.0, 100.0),
            (date(2026, 4, 1), 98.0, 103.0),
            (date(2026, 7, 1), 100.0, 108.5),
        ]
    }
    bt = run_tri_backtest(c, series)
    assert bt.curve[-1].tri_value > bt.curve[-1].raw_value


def test_demat_integer_share_solver_buffer_and_min_ticket() -> None:
    basket = BasketModel(
        id="b-demat",
        slug="demat-test",
        name="Demat Test",
        category="MULTI_ASSET",
        execution_rail="DEMAT_EXCHANGE",
        regulatory_mode="RIA_DIRECT",
    )
    i1 = _demat_inst("inst-01", "NIFTYBEES")
    i2 = _demat_inst("inst-02", "EMBASSY", asset_class="REIT")
    instruments = {"inst-01": i1, "inst-02": i2}
    constituents = [
        BasketConstituentModel(instrument_id="inst-01", sleeve="CORE", target_weight_bps=7000),
        BasketConstituentModel(instrument_id="inst-02", sleeve="REIT", target_weight_bps=3000),
    ]
    prices = {"inst-01": 270.0, "inst-02": 380.0}

    min_ticket = compute_dynamic_min_ticket_inr(
        constituents, instruments, prices, execution_rail="DEMAT_EXCHANGE"
    )
    assert min_ticket >= 25000.0

    plan = solve_initial_investment(
        basket, constituents, instruments, prices, amount_inr=100000.0, cash_buffer_pct=0.015
    )
    assert plan.deployed_amount_inr <= 100000.0
    assert plan.cash_buffer_inr >= 0.0
    for leg in plan.legs:
        assert leg.quantity_or_amount == int(leg.quantity_or_amount)
        assert leg.limit_price == pytest.approx(prices[leg.instrument_id] * 1.003, abs=0.02)


def test_rta_mf_snapping_and_dust_skipping() -> None:
    basket = BasketModel(
        id="b-mf",
        slug="mf-test",
        name="MF Test",
        category="MF",
        execution_rail="RTA_MF",
        regulatory_mode="MFD_REGULAR",
    )
    i1 = _mf_inst("inst-01", "PPFCF-REG", plan="REGULAR", amfi=122640)
    i2 = _mf_inst("inst-02", "NIPSC-REG", plan="REGULAR", amfi=113177)
    instruments = {"inst-01": i1, "inst-02": i2}
    constituents = [
        BasketConstituentModel(instrument_id="inst-01", sleeve="FLEXI", target_weight_bps=9500),
        BasketConstituentModel(instrument_id="inst-02", sleeve="SMALL", target_weight_bps=500),
    ]
    prices = {"inst-01": 80.0, "inst-02": 170.0}

    # With ₹20,000, 5% = ₹1,000 which is < min_initial_amt (₹5,000) -> dust leg skipped!
    # 95% = ₹19,000 -> snapped to ₹500 multiple = ₹19,000
    plan = solve_initial_investment(basket, constituents, instruments, prices, amount_inr=20000.0)
    assert len(plan.legs) == 1
    assert plan.legs[0].symbol == "PPFCF-REG"
    assert plan.legs[0].quantity_or_amount % 500.0 == 0.0


def test_cash_inflow_first_and_exit_load_near_ltcg_guard() -> None:
    basket = BasketModel(
        id="b-mf",
        slug="mf-test",
        name="MF Test",
        category="MF",
        execution_rail="RTA_MF",
        regulatory_mode="MFD_REGULAR",
        rebalance_drift_bps=500,
    )
    i1 = _mf_inst("inst-01", "PPFCF-REG", plan="REGULAR", amfi=122640)
    i2 = _mf_inst("inst-02", "NIPSC-REG", plan="REGULAR", amfi=113177)
    instruments = {"inst-01": i1, "inst-02": i2}
    constituents = [
        BasketConstituentModel(instrument_id="inst-01", sleeve="FLEXI", target_weight_bps=5000),
        BasketConstituentModel(instrument_id="inst-02", sleeve="SMALL", target_weight_bps=5000),
    ]
    prices = {"inst-01": 100.0, "inst-02": 100.0}
    holdings = {"inst-01": 60000.0, "inst-02": 40000.0}  # 60/40 vs 50/50 -> 10% drift

    # 1. Cash-inflow-first: ₹20,000 inflow brings 60k/60k = 50/50 -> ZERO sells emitted!
    inflow_plan = solve_rebalance_plan(
        basket, constituents, instruments, prices, holdings, inflow_cash_inr=20000.0
    )
    assert all(leg.side == "BUY" for leg in inflow_plan.legs)

    # 2. Without inflow, sell is needed; lot held 350 days triggers both <365d exit load AND near-LTCG warning
    as_of = date(2026, 12, 16)
    lots = [
        ClientTaxLotModel(
            id="lot-1",
            portfolio_id="p-1",
            instrument_id="inst-01",
            purchase_date=as_of - timedelta(days=350),
            units=600.0,
            cost_basis_per_unit=90.0,
            remaining_units=600.0,
        )
    ]
    sell_plan = solve_rebalance_plan(
        basket,
        constituents,
        instruments,
        prices,
        holdings,
        inflow_cash_inr=0.0,
        tax_lots=lots,
        as_of=as_of,
        suppress_exit_load_below_inr=1000.0,
    )
    assert sell_plan.estimated_exit_load_inr > 0
    assert any("LTCG threshold" in w for w in sell_plan.tax_warnings)
    # Sell-before-buy ordering
    sides = [l.side for l in sell_plan.legs]
    assert sides[0] == "REDEEM" and sides[-1] == "BUY"


def test_execution_adapter_rejects_unapproved_proposals() -> None:
    leg = ProposedLeg(
        instrument_id="inst-01",
        symbol="NIFTYBEES",
        name="Nifty BeES",
        side="BUY",
        execution_rail="DEMAT_EXCHANGE",
        quantity_or_amount=10,
        estimated_value_inr=2700.0,
        limit_price=270.81,
        sequence_order=0,
    )
    unapproved = RebalanceProposalModel(
        id="prop-1",
        portfolio_id="port-1",
        basket_version_id="v1",
        current_weights={"inst-01": 0.0},
        target_weights={"inst-01": 1.0},
        proposed_legs=[leg],
        status="PENDING_APPROVAL",
        approval_meta=None,
    )
    demat = DematBrokerAdapter("DHAN")
    assert demat.dry_run is True

    with pytest.raises(ApprovalGateError):
        demat.place_batch(unapproved, {"client_id": "c1"})

    approved_no_meta = unapproved.model_copy(update={"status": "APPROVED", "approval_meta": None})
    with pytest.raises(ApprovalGateError):
        demat.place_batch(approved_no_meta, {"client_id": "c1"})

    approved = unapproved.model_copy(
        update={
            "status": "APPROVED",
            "approved_at": datetime.now(UTC).replace(tzinfo=None),
            "approval_meta": {"otp_verified": True, "ip": "127.0.0.1"},
        }
    )
    orders = demat.place_batch(approved, {"client_id": "c1"})
    assert len(orders) == 1
    assert orders[0].status == "DRY_RUN_SUBMITTED"
    assert orders[0].external_order_id and orders[0].external_order_id.startswith("DRY-DEMAT-")

    mf_adapter = MfRailAdapter("BSE_STAR_MF")
    assert mf_adapter.dry_run is True


def test_amfi_nav_parser_and_master_sheet_draft_import(db_session: Session) -> None:
    sample_amfi = (
        "122640;INF879O01019;-;Parag Parikh Flexi Cap Fund - Regular Growth;81.25;15-Dec-2026\n"
        "999999;INF000000000;-;Unrelated Scheme;10.00;15-Dec-2026\n"
    )
    recs = parse_amfi_nav_text(sample_amfi, target_isins={"INF879O01019"})
    assert len(recs) == 1
    assert recs[0].nav == 81.25

    csv_text = (
        "isin,sleeve,target_weight_bps\n"
        "INF879O01019,FLEXI_CAP,4000\n"
        "INF204K01HY3,SMALL_CAP,1500\n"
        "INF109KA1TX4,DIVIDEND_YIELD,1500\n"
        "INF174K01302,ARBITRAGE,1500\n"
        "INF179K01LC5,GOLD_SILVER,1500\n"
    )
    draft = create_draft_version_from_csv(db_session, "mf-wealth-core", csv_text)
    assert draft.status == "DRAFT"
    assert draft.version_number == 2


def test_three_baskets_api_endpoints(db_session: Session) -> None:
    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        resp = client.get("/api/v1/three-baskets")
        assert resp.status_code == 200
        baskets = resp.json()["baskets"]
        slugs = {b["slug"] for b in baskets}
        assert {"equity-core", "multi-asset-balanced", "mf-wealth-core", "mf-wealth-core-direct"} <= slugs

        # Multi-asset preset switch
        ma = client.get("/api/v1/three-baskets/multi-asset-balanced?preset=AGGRESSIVE")
        assert ma.status_code == 200
        weights = {c["symbol"]: c["target_weight_bps"] for c in ma.json()["active_version"]["constituents"]}
        assert weights["NIFTYBEES"] == 4000
        assert "LIQUIDCASE" in weights
        assert "LIQUIDBEES" not in weights

        # Investment simulation
        sim = client.post(
            "/api/v1/three-baskets/multi-asset-balanced/simulate-investment",
            json={"amount_inr": 150000, "risk_preset": "BALANCED"},
        )
        assert sim.status_code == 200
        assert sim.json()["deployed_amount_inr"] > 0

        # Backtest
        bt = client.post("/api/v1/three-baskets/equity-core/backtest")
        assert bt.status_code == 200
        assert len(bt.json()["curve"]) > 100
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_ops_admin_endpoints_fail_closed(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        draft_payload = {
            "rationale": "Security test draft",
            "csv_text": (
                "isin,sleeve,target_weight_bps\n"
                "INF879O01019,FLEXI_CAP,4000\n"
                "INF204K01HY3,SMALL_CAP,1500\n"
                "INF109KA1TX4,DIVIDEND_YIELD,1500\n"
                "INF174K01302,ARBITRAGE,1500\n"
                "INF179K01LC5,GOLD_SILVER,1500\n"
            ),
        }

        # 1. No credentials -> 401
        monkeypatch.setenv("SIKKA_OPS_ADMIN_KEY", "super-secret-ops-key")
        assert client.post("/api/v1/three-baskets/mf-wealth-core/drafts", json=draft_payload).status_code == 401
        assert client.post("/api/v1/three-baskets/mf-wealth-core/versions/v1/publish").status_code == 401

        # 2. Unset SIKKA_OPS_ADMIN_KEY -> 403 (fail closed)
        monkeypatch.delenv("SIKKA_OPS_ADMIN_KEY", raising=False)
        r_unset = client.post(
            "/api/v1/three-baskets/mf-wealth-core/drafts",
            json=draft_payload,
            headers={"X-Sikka-Ops-Key": "anything"},
        )
        assert r_unset.status_code == 403

        # 3. Wrong key -> 403
        monkeypatch.setenv("SIKKA_OPS_ADMIN_KEY", "super-secret-ops-key")
        r_wrong = client.post(
            "/api/v1/three-baskets/mf-wealth-core/drafts",
            json=draft_payload,
            headers={"X-Sikka-Ops-Key": "wrong-key"},
        )
        assert r_wrong.status_code == 403

        # 4. Valid key -> 200 for draft and publish
        r_ok = client.post(
            "/api/v1/three-baskets/mf-wealth-core/drafts",
            json=draft_payload,
            headers={"X-Sikka-Ops-Key": "super-secret-ops-key"},
        )
        assert r_ok.status_code == 200
        ver_id = r_ok.json()["version"]["id"]
        r_pub = client.post(
            f"/api/v1/three-baskets/mf-wealth-core/versions/{ver_id}/publish",
            headers={"X-Sikka-Ops-Key": "super-secret-ops-key"},
        )
        assert r_pub.status_code == 200
        assert r_pub.json()["version"]["status"] == "PUBLISHED"
    finally:
        app.dependency_overrides.pop(get_db, None)
