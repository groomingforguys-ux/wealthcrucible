"""Canonical Sikka Wealth V1 contract and API boundary tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.app import app
from src.api.ops_auth import ops_staff_dep
from src.backtest.sikka_v1 import build_research_readiness
from src.db.models import OpsStaff
from src.sikka_v1.canonical import load_baskets_v1, load_methodology_v1

client = TestClient(app)


def test_canonical_v1_shape_and_totals() -> None:
    contract = load_baskets_v1()
    assert [basket.id for basket in contract.baskets] == [
        "aggressive",
        "balanced",
        "conservative",
    ]
    assert all(len(basket.fund_weights) == 9 for basket in contract.baskets)
    assert all(round(sum(basket.fund_weights.values()), 1) == 100.0 for basket in contract.baskets)
    assert len({fund.id for fund in contract.funds}) == 13
    assert contract.scope.separate_25_stock_folio.included_in_basket_weights is False


def test_canonical_funnel_is_exact() -> None:
    methodology = load_methodology_v1()
    assert methodology.funnel_display.counts == [1800, 650, 190, 20, 13, 3]
    assert [gate.gate for gate in methodology.gates] == list(range(1, 8))


def test_axis_tax_override_is_slab_regardless_of_holding_period() -> None:
    contract = load_baskets_v1()
    axis = next(
        fund
        for fund in contract.funds
        if fund.id == "axis_income_plus_arbitrage_passive_fof"
    )
    assert axis.tax_treatment.code == "specified_mutual_fund"
    assert axis.tax_treatment.investor_slab_rate_applies is True
    assert axis.tax_treatment.holding_period_independent is True
    assert axis.tax_treatment.all_holding_periods_rate_type == "investor_slab"
    assert axis.tax_treatment.override_applied is True


def test_public_baskets_do_not_leak_restricted_lineup() -> None:
    response = client.get("/api/v1/sikka/baskets")
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["baskets"]) == 3
    assert {basket["id"] for basket in payload["baskets"]} == {
        "aggressive",
        "balanced",
        "conservative",
    }
    serialized = response.text
    assert "fund_weights" not in serialized
    assert "appendix_d" not in serialized
    assert "Old Bridge Focused Fund" not in serialized
    assert "Mirae Asset Gold Silver Passive FoF" not in serialized


def test_public_funnel_preserves_approximation() -> None:
    response = client.get("/api/v1/sikka/funnel")
    assert response.status_code == 200
    payload = response.json()
    assert payload["counts"] == [1800, 650, 190, 20, 13, 3]
    assert payload["display_counts"] == ["~1800", "~650", "~190", "20", "13", "3"]


def test_restricted_api_requires_ops_authentication() -> None:
    response = client.get("/api/v1/sikka/internal/baskets")
    assert response.status_code == 401


def test_restricted_api_returns_exact_lineup_to_staff() -> None:
    previous = app.dependency_overrides.get(ops_staff_dep)
    app.dependency_overrides[ops_staff_dep] = lambda: OpsStaff(
        staff_id="TEST_V1",
        name="V1 Reviewer",
        email="v1-reviewer@ops.local",
        role="COMPLIANCE",
        is_active=True,
    )
    try:
        response = client.get("/api/v1/sikka/internal/baskets")
    finally:
        if previous is None:
            app.dependency_overrides.pop(ops_staff_dep, None)
        else:
            app.dependency_overrides[ops_staff_dep] = previous
    assert response.status_code == 200
    baskets = response.json()["baskets"]
    assert all(len(basket["funds"]) == 9 for basket in baskets)
    assert all(round(sum(fund["weight_pct"] for fund in basket["funds"]), 1) == 100.0 for basket in baskets)


def test_backtest_readiness_never_fabricates_missing_results() -> None:
    payload = build_research_readiness("aggressive")
    assert payload["status"] == "not_ready"
    assert payload["simulation"]["metrics"] is None
    assert payload["simulation"]["equity_curve"] is None
    assert payload["assumptions"]["holdings_lag_days"] == 40
    assert payload["gaps"]
    assert "not the performance of any product" in payload["disclaimer"]
