"""
Unit & Integration Tests for Personalization Engine & Client Simulation
========================================================================
"""

from datetime import date, timedelta
import pytest
from src.personalization.models import (
    CapitalBand,
    ClientConstraint,
    ClientProfile,
    ConstraintType,
    RiskProfile,
    TaxLot,
)
from src.personalization.smart_sip import allocate_smart_sip
from src.personalization.solver import PersonalizationSolver
from src.personalization.tax_harvester import TaxHarvester
from src.personalization.simulator import SyntheticClientSimulator
from src.quant.transaction_costs import MarketCapTier


MODEL_WEIGHTS = {
    "TCS": 0.10,
    "INFY": 0.10,
    "RELIANCE": 0.10,
    "HDFCBANK": 0.10,
    "ICICIBANK": 0.10,
    "BHARTIARTL": 0.10,
    "ITC": 0.10,
    "LT": 0.10,
    "HINDUNILVR": 0.10,
    "KOTAKBANK": 0.09,
}

PRICES = {
    "TCS": 3500.0,
    "INFY": 1800.0,
    "RELIANCE": 2800.0,
    "HDFCBANK": 1600.0,
    "ICICIBANK": 1200.0,
    "BHARTIARTL": 1500.0,
    "ITC": 450.0,
    "LT": 3600.0,
    "HINDUNILVR": 2400.0,
    "KOTAKBANK": 1750.0,
}

SECTOR_MAP = {
    "TCS": "IT", "INFY": "IT",
    "RELIANCE": "Energy",
    "HDFCBANK": "Financials", "ICICIBANK": "Financials", "KOTAKBANK": "Financials",
    "BHARTIARTL": "Telecom",
    "ITC": "FMCG", "HINDUNILVR": "FMCG",
    "LT": "Capital Goods",
}


def test_personalization_solver_with_esop_exclusion():
    solver = PersonalizationSolver()

    # Client has ₹10 Lakhs, but works at Infosys -> excludes INFY
    client = ClientProfile(
        client_id="CL_TEST_01",
        capital_band=CapitalBand.AFFLUENT,
        portfolio_value=1_000_000.0,
        cash_balance=1_000_000.0,  # All cash initially
        constraints=[
            ClientConstraint(
                constraint_type=ConstraintType.EXCLUDE_BUY,
                ticker="INFY",
                reason="Employer ESOP lock",
            ),
            ClientConstraint(
                constraint_type=ConstraintType.HELD_AWAY_EXPOSURE,
                ticker="INFY",
                sector="IT",
                held_away_value_inr=500_000.0,
                reason="Holds ₹5L in outside employer stock",
            ),
        ],
    )

    proposal = solver.solve(
        client=client,
        model_weights=MODEL_WEIGHTS,
        prices=PRICES,
        sector_map=SECTOR_MAP,
    )

    # 1. Verification: INFY was NEVER bought
    bought_tickers = {t.ticker for t in proposal.proposed_trades if t.side == "BUY"}
    assert "INFY" not in bought_tickers

    # 2. Verification: All shares are integers
    for trade in proposal.proposed_trades:
        assert isinstance(trade.shares, int)
        assert trade.shares > 0

    # 3. Verification: Proposal has SHA-256 regulatory signature
    assert len(proposal.hash_signature) == 64
    assert len(proposal.broker_payload["orders"]) > 0


def test_tax_harvester_ltcg_exemption_and_fifo():
    harvester = TaxHarvester()
    today = date.today()

    # Client holds 20 shares of TCS bought 400 days ago at ₹2,500 (Current: ₹3,500)
    # Unrealized gain: (3500 - 2500) * 20 = ₹20,000 (LTCG)
    lot_1 = TaxLot(
        lot_id="LOT_01",
        ticker="TCS",
        quantity=20,
        purchase_price=2500.0,
        purchase_date=today - timedelta(days=400),  # LTCG
    )

    # Newer lot bought 50 days ago at ₹3,600 (Current: ₹3,500 -> Loss of ₹1,000)
    lot_2 = TaxLot(
        lot_id="LOT_02",
        ticker="TCS",
        quantity=10,
        purchase_price=3600.0,
        purchase_date=today - timedelta(days=50),   # STCG
    )

    client = ClientProfile(
        client_id="CL_TAX_TEST",
        portfolio_value=500_000.0,
        holdings={"TCS": 30},
        tax_lots=[lot_1, lot_2],
        ltcg_exemption_used_ytd=0.0,
    )

    opps = harvester.scan_client_tax_opportunities(client, PRICES)

    # Must harvest lot_1 under FIFO for ₹1.25L exemption reset!
    assert len(opps) > 0
    tcs_opp = next(o for o in opps if o.ticker == "TCS")
    assert tcs_opp.harvest_type == "LTCG_EXEMPTION_RESET"
    assert tcs_opp.shares_to_sell == 20
    assert tcs_opp.realized_gain_or_loss == 20_000.0
    assert tcs_opp.estimated_tax_benefit == 20_000.0 * 0.125  # 12.5% tax saved


def test_smart_sip_buy_only_allocation():
    # Client has portfolio where ITC and HDFCBANK are underweight
    client = ClientProfile(
        client_id="CL_SIP_TEST",
        portfolio_value=500_000.0,
        cash_balance=0.0,
        holdings={
            "TCS": 20,       # ₹70,000 (14% -> overweight)
            "RELIANCE": 20,  # ₹56,000 (11.2%)
            "ITC": 10,       # ₹4,500  (0.9% -> severely underweight)
        },
    )

    # Monthly SIP of ₹25,000 arrives
    trades = allocate_smart_sip(
        client=client,
        deposit_amount_inr=25_000.0,
        model_weights=MODEL_WEIGHTS,
        prices=PRICES,
    )

    # 1. Verification: Only BUY trades (no selling, zero DP charges)
    assert len(trades) > 0
    assert all(t.side == "BUY" for t in trades)

    # 2. Verification: Underweight scrips are bought; overweight scrips (TCS, RELIANCE) are NEVER bought
    bought_tickers = {t.ticker for t in trades}
    assert "TCS" not in bought_tickers
    assert "RELIANCE" not in bought_tickers
    assert len(bought_tickers) > 0


def test_synthetic_client_simulator_run():
    simulator = SyntheticClientSimulator(random_seed=42)
    # Generate 40 synthetic accounts across all 4 tiers for fast test run
    clients = simulator.generate_population(total_clients=40)
    assert len(clients) == 40

    report = simulator.run_simulation(
        clients=clients,
        model_weights=MODEL_WEIGHTS,
        prices=PRICES,
        sector_map=SECTOR_MAP,
    )

    assert report.total_clients_tested == 40
    assert report.overall_avg_solve_time_ms < 50.0  # Must solve in < 50 ms
    assert len(report.cohort_results) == 4
    assert report.account_size_floor_inr == 150_000.0
