"""Comprehensive tests for the Personalized Portfolio Pipeline (Step 5)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from src.api.app import app
from src.db.session import get_db
from src.three_baskets.db_models import BasketORM, BasketVersionORM, InstrumentORM, MarketPriceDailyORM, ThreeBasketsBase
from src.three_baskets.models import BasketConstituentModel, BasketModel, InstrumentMetadata, InstrumentModel
from src.three_baskets.personalization.models import (
    ClientPortfolioConstraintsModel,
    ExternalHoldingLot,
    HouseholdContext,
    PersonalizedTargetWeight,
    RiskQuestionnaireAnswers,
)
from src.three_baskets.personalization.overlay_solver import (
    compute_reit_distribution_reinvestment,
    solve_dynamic_sip_routing,
    solve_personalized_overlay,
)
from src.three_baskets.personalization.risk_ips import compute_risk_score_and_ips, evaluate_suitability
from src.three_baskets.personalization.tax_harvester import preview_q4_tax_harvest
from src.three_baskets.personalization.transition_planner import build_transition_plan
from src.three_baskets.personalization.xray import run_portfolio_xray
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


def _load_basket_ctx(db: Session, slug: str):
    b = db.query(BasketORM).filter(BasketORM.slug == slug).first()
    assert b is not None
    ver = db.query(BasketVersionORM).filter(BasketVersionORM.basket_id == b.id).first()
    assert ver is not None
    instruments = {}
    prices = {}
    price_series = {}
    for inst in db.query(InstrumentORM).all():
        instruments[inst.id] = InstrumentModel(
            id=inst.id,
            isin=inst.isin,
            symbol=inst.symbol,
            amfi_code=inst.amfi_code,
            name=inst.name,
            asset_class=inst.asset_class,
            execution_rail=inst.execution_rail,
            plan_type=inst.plan_type,
            metadata=InstrumentMetadata(**(inst.metadata_json or {})),
        )
        rows = (
            db.query(MarketPriceDailyORM)
            .filter(MarketPriceDailyORM.instrument_id == inst.id)
            .order_by(MarketPriceDailyORM.trade_date.asc())
            .all()
        )
        prices[inst.id] = float(rows[-1].raw_close) if rows else 100.0
        price_series[inst.id] = [(r.trade_date, float(r.raw_close), float(r.adjusted_tri_price)) for r in rows]

    c_models = [BasketConstituentModel.model_validate(c) for c in ver.constituents]
    return BasketModel.model_validate(b), c_models, instruments, prices, price_series


def test_xray_regular_ter_drag_and_overlap_concentration() -> None:
    lots = [
        ExternalHoldingLot(
            isin="INF879O01019",
            symbol="PPFCF-REG",
            name="Parag Parikh Flexi Cap Fund - Regular Growth",
            asset_class="MF",
            plan_type="REGULAR",
            purchase_date=date(2024, 1, 10),
            units=10000,
            cost_basis_per_unit=60.0,
            current_price=80.0,
            current_value=800000.0,
            ter_bps=135,
        ),
        ExternalHoldingLot(
            isin="INF109KA1TX4",
            symbol="HDFCTOP-REG",
            name="HDFC Top 100 Large Cap Fund - Regular Growth",
            asset_class="MF",
            plan_type="REGULAR",
            purchase_date=date(2024, 2, 10),
            units=2000,
            cost_basis_per_unit=90.0,
            current_price=100.0,
            current_value=200000.0,
            ter_bps=160,
        ),
        ExternalHoldingLot(
            isin="INE009A01021",
            symbol="INFY",
            name="Infosys Ltd",
            asset_class="EQUITY",
            plan_type="NA",
            purchase_date=date(2023, 5, 1),
            units=200,
            cost_basis_per_unit=1400.0,
            current_price=1850.0,
            current_value=370000.0,
        ),
    ]
    res = run_portfolio_xray(lots, household=HouseholdContext(employer_tickers=["INFY"]))
    assert res.regular_mf_value_inr == 1000000.0
    assert res.annual_commission_drag_inr > 5000.0
    assert res.five_year_compounded_drag_inr > res.annual_commission_drag_inr * 4.0
    assert any("Employer stock concentration" in a.reason for a in res.concentration_alerts)
    assert any("overlapping" in msg.lower() for msg in res.overlap_alerts)


def test_risk_ips_and_suitability_block_vs_override() -> None:
    conservative = compute_risk_score_and_ips(
        RiskQuestionnaireAnswers(
            horizon_years=2,
            max_drawdown_tolerance_pct=8,
            liquidity_need_12m_pct=60,
            income_stability="LOW",
            leverage_or_emi_pct=55,
            equity_experience_years=0,
        ),
        client_name="Test Client",
        regulatory_mode="ADVISORY",
    )
    assert conservative.risk_score < 40
    assert conservative.risk_tier == "CONSERVATIVE"
    assert "equity-core" not in conservative.allowed_baskets

    status_blk, _ = evaluate_suitability(
        conservative.risk_score,
        conservative.risk_tier,
        "equity-core",
        regulatory_mode="ADVISORY",
    )
    assert status_blk == "BLOCKED"

    status_ovr, _ = evaluate_suitability(
        conservative.risk_score,
        conservative.risk_tier,
        "equity-core",
        regulatory_mode="ADVISORY",
        allow_suitability_override=True,
        override_acknowledgement={"signed": True},
    )
    assert status_ovr == "OVERRIDE_LOGGED"


def test_equity_exclusions_do_not_sell_and_capital_adaptive_subset(db_session: Session) -> None:
    b, c_models, instruments, prices, price_series = _load_basket_ctx(db_session, "equity-core")
    solved = solve_personalized_overlay(
        b,
        c_models,
        instruments,
        prices,
        price_series,
        ClientPortfolioConstraintsModel(
            capital_inr=100000.0,
            excluded_isins=["INFY"],
            do_not_sell_isins=["HDFCBANK"],
            max_single_weight_bps=1200,
        ),
        risk_score=78,
        risk_tier="AGGRESSIVE",
        regulatory_mode="ADVISORY",
    )
    symbols = {tw.symbol for tw in solved.target_weights}
    assert "INFY" not in symbols
    assert sum(tw.target_weight_bps for tw in solved.target_weights) == 10000
    assert len(solved.target_weights) < 12  # Capital-adaptive subset triggered at ₹1,00,000
    assert solved.order_plan.max_weight_error_pct <= 1.5


def test_multi_asset_continuous_blend_household_tilts_glide_path_and_reit(db_session: Session) -> None:
    b, c_models, instruments, prices, price_series = _load_basket_ctx(db_session, "multi-asset-balanced")
    as_of = date(2026, 12, 16)
    solved = solve_personalized_overlay(
        b,
        c_models,
        instruments,
        prices,
        price_series,
        ClientPortfolioConstraintsModel(
            capital_inr=500000.0,
            glide_path_target_date=as_of + timedelta(days=365 * 2),  # 2 years left -> de-risks
        ),
        risk_score=80,
        risk_tier="AGGRESSIVE",
        regulatory_mode="ADVISORY",
        household=HouseholdContext(
            physical_real_estate_inr=5000000.0,  # >30% net worth -> trims REIT
            existing_sgb_gold_inr=1500000.0,     # >10% net worth -> trims Gold
        ),
        as_of=as_of,
    )
    assert sum(tw.target_weight_bps for tw in solved.target_weights) == 10000
    assert "household_real_estate_tilt" in solved.solver_notes
    assert "household_sgb_tilt" in solved.solver_notes
    assert "glide_path_derisk" in solved.solver_notes

    reit_legs = compute_reit_distribution_reinvestment(
        c_models,
        instruments,
        prices,
        {c.instrument_id: 10000.0 for c in c_models},
        distribution_cash_inr=2500.0,
    )
    assert len(reit_legs) == 1
    assert reit_legs[0].side == "BUY"


def test_mf_dynamic_sip_routing(db_session: Session) -> None:
    b, c_models, instruments, prices, _ = _load_basket_ctx(db_session, "mf-wealth-core")
    # Make first constituent heavily overweight, others empty -> 100% SIP goes to underweight
    holdings = {c_models[0].instrument_id: 500000.0}
    legs = solve_dynamic_sip_routing(b, c_models, instruments, prices, holdings, monthly_sip_inr=25000.0)
    assert len(legs) >= 1
    assert all(l.instrument_id != c_models[0].instrument_id for l in legs)
    assert all(l.execution_rail == "RTA_MF" for l in legs)


def test_transition_planner_and_q4_tax_harvester() -> None:
    as_of = date(2026, 12, 16)
    lots = [
        # Lot 1: <365d profitable -> STAGED_EXIT on exact 366d unlock
        ExternalHoldingLot(
            isin="INF999999999",
            name="Legacy Active Fund",
            asset_class="MF",
            plan_type="REGULAR",
            purchase_date=as_of - timedelta(days=300),
            units=1000,
            cost_basis_per_unit=100.0,
            current_price=125.0,
            current_value=125000.0,
            exit_load_days=365,
            exit_load_bps=100,
        ),
        # Lot 2: >365d profitable (₹90k gain) -> fits ₹1.25L budget -> SELL_NOW + Q4 harvestable
        ExternalHoldingLot(
            isin="INE040A01034",
            name="HDFC Bank Ltd",
            asset_class="EQUITY",
            plan_type="NA",
            purchase_date=as_of - timedelta(days=500),
            units=450,
            cost_basis_per_unit=1500.0,
            current_price=1700.0,
            current_value=765000.0,
            exit_load_days=0,
            exit_load_bps=0,
        ),
    ]
    target = [
        PersonalizedTargetWeight(
            instrument_id="inst-niftybees",
            isin="INF204KB14I2",
            symbol="NIFTYBEES",
            name="Nifty BeES",
            sleeve="CORE_EQUITY",
            execution_rail="DEMAT_EXCHANGE",
            base_weight_bps=10000,
            target_weight_bps=10000,
            delta_bps=0,
        )
    ]
    tp = build_transition_plan("c1", "a1", lots, target, as_of=as_of)
    actions = {l.isin: l.action for l in tp.legs}
    assert actions["INF999999999"] == "STAGED_EXIT"
    assert actions["INE040A01034"] == "SELL_NOW"
    assert tp.exit_load_saved_inr > 0

    th = preview_q4_tax_harvest(lots, as_of=as_of)
    assert th.harvestable_ltcg_gain_inr == pytest.approx(90000.0, abs=1.0)
    assert th.estimated_tax_saved_inr == pytest.approx(11250.0, abs=1.0)


def test_personalization_api_isolation_and_ops_fail_closed(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)

        # DISTRIBUTOR client blocked from equity-core (RA_MODEL)
        r_iso = client.post(
            "/api/v1/personalization/solve-target",
            json={
                "basket_slug": "equity-core",
                "regulatory_mode": "DISTRIBUTOR",
                "risk_score": 80,
                "risk_tier": "AGGRESSIVE",
                "constraints": {"capital_inr": 500000},
            },
        )
        assert r_iso.status_code == 403

        # Ops queue fails closed without X-Sikka-Ops-Key
        monkeypatch.setenv("SIKKA_OPS_ADMIN_KEY", "ops-key-123")
        assert client.get("/api/v1/personalization/ops/queue").status_code == 401
        assert (
            client.get("/api/v1/personalization/ops/queue", headers={"X-Sikka-Ops-Key": "bad"}).status_code
            == 403
        )
        assert (
            client.get("/api/v1/personalization/ops/queue", headers={"X-Sikka-Ops-Key": "ops-key-123"}).status_code
            == 200
        )
    finally:
        app.dependency_overrides.pop(get_db, None)
