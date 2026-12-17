"""Tests for canonical 3-basket Sikka Wealth engine, 4-regime tax math, backtester, and API."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from src.api.app import app
from src.backtest.sikka_baskets import run_canonical_backtest
from src.personalization.tax_harvester import (
    InstrumentTaxLot,
    InvitDistributionRecord,
    apply_invit_distribution,
    compute_fifo_sale_tax,
)
from src.sikka_v1.canonical import load_canonical_baskets

client = TestClient(app)


def test_canonical_baskets_weights_sum_strictly_to_100() -> None:
    contract = load_canonical_baskets()
    assert len(contract.instruments) == 13
    assert [b.id for b in contract.baskets] == ["aggressive", "balanced", "conservative"]

    for basket in contract.baskets:
        assert len(basket.allocations) == 9
        total = sum((Decimal(str(w)) for w in basket.allocations.values()), Decimal("0"))
        assert total == Decimal("100.0")

    inst_map = contract.instrument_map()
    assert inst_map["raajmarg_invit"].rail == "DEMAT_EXCHANGE"
    assert inst_map["raajmarg_invit"].nse_symbol == "RIIT"
    assert inst_map["raajmarg_invit"].tax_regime == "LISTED_INVIT_12M"
    assert inst_map["axis_income_plus_arbitrage_active_fof"].tax_regime == "NON_EQUITY_FOF_24M"
    assert inst_map["mirae_asset_gold_silver_passive_fof"].tax_regime == "NON_EQUITY_FOF_24M"


def test_fifo_lot_selection_and_shared_112a_exemption() -> None:
    lots = [
        InstrumentTaxLot(
            lot_id="LOT_OLD",
            instrument_id="parag_parikh_flexi_cap",
            purchase_date=date(2024, 1, 10),
            units=100.0,
            cost_per_unit=100.0,
            tax_regime="EQUITY_112A",
        ),
        InstrumentTaxLot(
            lot_id="LOT_NEW",
            instrument_id="parag_parikh_flexi_cap",
            purchase_date=date(2026, 6, 1),
            units=100.0,
            cost_per_unit=150.0,
            tax_regime="EQUITY_112A",
        ),
    ]
    # Sell 120 units -> consumes all 100 of LOT_OLD (LTCG) and 20 of LOT_NEW (STCG)
    preview = compute_fifo_sale_tax(
        lots,
        {"parag_parikh_flexi_cap": (120.0, 200.0)},
        sale_date=date(2026, 12, 15),
    )
    assert len(preview.lot_breakdowns) == 2
    assert preview.lot_breakdowns[0].lot_id == "LOT_OLD"
    assert preview.lot_breakdowns[0].gain_type == "LTCG"
    assert preview.lot_breakdowns[0].gross_gain_inr == 10_000.0
    assert preview.lot_breakdowns[0].exemption_applied_inr == 10_000.0
    assert preview.lot_breakdowns[0].tax_inr == 0.0

    assert preview.lot_breakdowns[1].lot_id == "LOT_NEW"
    assert preview.lot_breakdowns[1].gain_type == "STCG"
    assert preview.lot_breakdowns[1].gross_gain_inr == 1_000.0
    assert preview.lot_breakdowns[1].tax_inr == 200.0  # 20% STCG
    assert preview.exemption_112a_used_inr == 10_000.0
    assert preview.exemption_112a_remaining_inr == 115_000.0


def test_axis_fof_24m_boundary_and_zero_112a_exemption_leakage() -> None:
    purchase = date(2024, 6, 15)
    lot = InstrumentTaxLot(
        lot_id="AXIS_LOT_1",
        instrument_id="axis_income_plus_arbitrage_active_fof",
        purchase_date=purchase,
        units=1000.0,
        cost_per_unit=10.0,
        tax_regime="NON_EQUITY_FOF_24M",
    )

    # Exactly 24 months -> still STCG at investor slab rate (30%)
    at_24m = compute_fifo_sale_tax(
        [lot],
        {"axis_income_plus_arbitrage_active_fof": (1000.0, 20.0)},
        sale_date=date(2026, 6, 15),
        investor_slab_rate=0.30,
    )
    assert at_24m.lot_breakdowns[0].gain_type == "SLAB"
    assert at_24m.lot_breakdowns[0].exemption_applied_inr == 0.0
    assert at_24m.total_tax_inr == 3_000.0  # 10,000 * 30%

    # > 24 months (1 day later) -> LTCG @ 12.5% flat, ZERO 112A exemption leakage
    after_24m = compute_fifo_sale_tax(
        [lot],
        {"axis_income_plus_arbitrage_active_fof": (1000.0, 20.0)},
        sale_date=date(2026, 6, 16),
        investor_slab_rate=0.30,
    )
    assert after_24m.lot_breakdowns[0].gain_type == "LTCG"
    assert after_24m.lot_breakdowns[0].exemption_applied_inr == 0.0
    assert after_24m.exemption_112a_used_inr == 0.0
    assert after_24m.exemption_112a_remaining_inr == 125_000.0
    assert after_24m.total_tax_inr == 1_250.0  # 10,000 * 12.5%


def test_specified_debt_50aa_and_listed_invit_12m_with_distributions() -> None:
    debt_lot = InstrumentTaxLot(
        lot_id="DEBT_1",
        instrument_id="debt_fund",
        purchase_date=date(2022, 1, 1),
        units=100.0,
        cost_per_unit=100.0,
        tax_regime="SPECIFIED_DEBT_50AA",
    )
    debt_tax = compute_fifo_sale_tax(
        [debt_lot],
        {"debt_fund": (100.0, 130.0)},
        sale_date=date(2026, 12, 15),
        investor_slab_rate=0.30,
    )
    assert debt_tax.lot_breakdowns[0].gain_type == "SLAB"
    assert debt_tax.total_tax_inr == 900.0

    invit_lot = InstrumentTaxLot(
        lot_id="RIIT_1",
        instrument_id="raajmarg_invit",
        purchase_date=date(2026, 3, 24),
        units=100.0,
        cost_per_unit=100.0,
        tax_regime="LISTED_INVIT_12M",
    )
    dist_summary = apply_invit_distribution(
        [invit_lot],
        InvitDistributionRecord(
            instrument_id="raajmarg_invit",
            distribution_date=date(2026, 9, 30),
            interest_inr=500.0,
            dividend_inr=200.0,
            capital_repayment_inr=300.0,  # Reduces cost basis by 3.0 per unit (100 -> 97)
        ),
    )
    assert dist_summary["taxable_distribution_total_inr"] == 700.0
    assert dist_summary["cost_basis_reduction_inr"] == 300.0
    assert invit_lot.effective_cost_per_unit == 97.0

    invit_sale = compute_fifo_sale_tax(
        [invit_lot],
        {"raajmarg_invit": (100.0, 107.0)},
        sale_date=date(2026, 12, 15),  # <= 12m -> STCG @ 20%
    )
    assert invit_sale.lot_breakdowns[0].gain_type == "STCG"
    assert invit_sale.lot_breakdowns[0].gross_gain_inr == 1_000.0  # (107 - 97) * 100
    assert invit_sale.total_tax_inr == 200.0


def test_conservative_pre_march_2026_backtest_renormalizes_without_crashing() -> None:
    res = run_canonical_backtest(
        "conservative",
        start_date="2025-01-01",
        end_date="2026-12-10",
    )
    assert res["basket_id"] == "conservative"
    assert res["risk_free_rate_pct"] == 6.7
    assert 0.0 < res["effective_coverage_pct"] < 100.0
    assert res["latest_coverage_pct"] == 100.0
    assert len(res["reweighted_periods"]) >= 1
    assert any("raajmarg_invit" in p["missing_instruments"] for p in res["reweighted_periods"])
    assert len(res["equity_curve"]) > 200
    assert res["metrics"]["cagr_pct"] is not None
    assert res["metrics"]["max_drawdown_pct"] <= 0.0


def test_api_baskets_backtest_and_rebalance_preview_endpoints() -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    baskets_resp = client.get("/api/baskets")
    assert baskets_resp.status_code == 200
    baskets_json = baskets_resp.json()
    assert len(baskets_json["baskets"]) == 3
    assert "NON_EQUITY_FOF_24M" in baskets_json["tax_metadata"]

    bt_resp = client.post(
        "/api/baskets/backtest",
        json={"basket_id": "balanced", "start_date": "2024-01-01", "end_date": "2026-12-10"},
    )
    assert bt_resp.status_code == 200
    bt_json = bt_resp.json()
    assert bt_json["basket_id"] == "balanced"
    assert len(bt_json["stress_tests"]) == 3

    reb_resp = client.post(
        "/api/baskets/rebalance-preview",
        json={
            "basket_id": "conservative",
            "current_holdings_inr": {
                "old_bridge_focused": 150_000,  # 15% vs 5% target -> +10% drift!
                "bajaj_finserv_flexi_cap": 75_000,
                "parag_parikh_flexi_cap": 75_000,
                "icici_pru_dividend_yield": 100_000,
                "kotak_equity_arbitrage": 175_000,
                "axis_income_plus_arbitrage_active_fof": 150_000,
                "edelweiss_nifty_reits_realty_index": 150_000,
                "mirae_asset_gold_silver_passive_fof": 100_000,
                "raajmarg_invit": 25_000,  # 2.5% vs 7.5% target -> -5% drift
            },
            "sip_cash_flow_inr": 25_000,
            "sale_date": "2026-12-15",
            "unit_prices": {"old_bridge_focused": 150.0},
            "tax_lots": [
                {
                    "lot_id": "OBF_1",
                    "instrument_id": "old_bridge_focused",
                    "purchase_date": "2024-06-01",
                    "units": 1000.0,
                    "cost_per_unit": 100.0,
                }
            ],
        },
    )
    assert reb_resp.status_code == 200
    reb_json = reb_resp.json()
    assert reb_json["drift_triggered"] is True
    assert len(reb_json["mf_amfi_orders"]) >= 1
    assert len(reb_json["demat_exchange_orders"]) >= 1
    assert reb_json["tax_preview"]["total_ltcg_112a_inr"] > 0
