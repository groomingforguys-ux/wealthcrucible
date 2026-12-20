"""
Comprehensive Phase 1 verification tests for Furnace One (`src/furnace/`).

Covers:
  1. Strict Point-in-Time isolation (`PointInTimeStore` & `GraphStore`)
  2. Zero-fabrication schema validator & verbatim quote verifier
  3. Layer 1 quant math correctness (4-state regime, Ledoit-Wolf PSD cov, Jorda IRF, stress test)
  4. FurnaceBench-India-200 scorer (Spearman IC, Brier, grounding penalty) & non-overlapping split
  5. Ops auth gate (fail-closed 401/403 on `/api/v1/furnace/*`)
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.api.app import app
from src.furnace.benchmark import (
    PredictionPayload,
    generate_benchmark_episodes,
    score_prediction,
)
from src.furnace.graph import (
    CostDriverEdge,
    EvidenceCitation,
    GraphStore,
    SupplyChainEntity,
    verify_quote_in_text,
)
from src.furnace.graph.extractor import verify_and_build_entity
from src.furnace.pit_store import PointInTimeStore
from src.furnace.quant import (
    compute_regime_covariance,
    detect_macro_regime,
    rank_sectors_multifactor,
    run_lagged_shock_irf,
    stress_test_portfolio,
)
from src.three_baskets.personalization.models import ExternalHoldingLot


@pytest.fixture(scope="module")
def pit_store() -> PointInTimeStore:
    return PointInTimeStore()


# ── 1. Strict PIT Isolation ───────────────────────────────────────────────────
def test_pit_store_never_leaks_future_rows(pit_store: PointInTimeStore):
    cutoff = date(2020, 3, 23)
    prices = pit_store.get_prices(["NIFTY50", "ASIANPAINT"], as_of_date=cutoff)
    assert not prices.empty
    assert prices.index.max().date() <= cutoff

    mac = pit_store.get_macro_series(["BRENT_CRUDE", "USD_INR", "US_10Y"], as_of_date=cutoff)
    assert not mac.empty
    assert mac.index.max().date() <= cutoff

    rets = pit_store.get_sector_returns(as_of_date=cutoff, sectors=["NIFTY_BANK", "NIFTY_IT"])
    assert not rets.empty
    assert rets.index.max().date() <= cutoff


def test_graph_store_enforces_effective_from_pit(tmp_path: Path):
    gs = GraphStore(graph_dir=tmp_path)
    future_ent = SupplyChainEntity(
        entity_id="NSE:ASIANPAINT",
        display_name="Asian Paints",
        sector="PAINTS_CHEMICALS",
        effective_from=date(2026, 5, 15),
        cost_drivers=[
            CostDriverEdge(
                input_name="TITANIUM_DIOXIDE",
                proxy_series="BRENT_CRUDE",
                direction="NEGATIVE_MARGIN",
                cogs_share_pct=22.0,
                inventory_lag_days=65,
                evidence=EvidenceCitation(
                    source_doc="FY26_Q4_Concall.pdf",
                    filing_date=date(2026, 5, 15),
                    page_or_section="Page 4",
                    evidence_quote="Titanium dioxide represents roughly 22% of raw material cost.",
                    verification_status="VERIFIED_FILING",
                ),
            )
        ],
        verification_status="VERIFIED_FILING",
    )
    gs.add_entity(future_ent)

    before = gs.query_graph("ASIANPAINT", as_of_date=date(2025, 1, 1), verified_only=True)
    assert before == []

    after = gs.query_graph("ASIANPAINT", as_of_date=date(2026, 6, 1), verified_only=True)
    assert len(after) == 1
    assert after[0].cost_drivers[0].cogs_share_pct == 22.0


# ── 2. Zero-Fabrication Guard & Verbatim Quote Verifier ───────────────────────
def test_verified_filing_requires_citation_fields():
    with pytest.raises(ValidationError):
        EvidenceCitation(
            source_doc="",
            filing_date=date(2026, 5, 15),
            evidence_quote="Some quote",
            verification_status="VERIFIED_FILING",
        )
    with pytest.raises(ValidationError):
        EvidenceCitation(
            source_doc="doc.pdf",
            filing_date=None,
            evidence_quote="Some quote",
            verification_status="VERIFIED_FILING",
        )
    with pytest.raises(ValidationError):
        EvidenceCitation(
            source_doc="doc.pdf",
            filing_date=date(2026, 5, 15),
            evidence_quote="   ",
            verification_status="VERIFIED_FILING",
        )


def test_unverified_edge_forbids_numeric_fabrication():
    with pytest.raises(ValidationError):
        CostDriverEdge(
            input_name="BRENT",
            proxy_series="BRENT_CRUDE",
            cogs_share_pct=30.0,
            evidence=EvidenceCitation(verification_status="UNVERIFIED"),
        )


def test_quote_verifier_rejects_altered_quotes():
    doc_text = "During Q4 FY26, raw material inventory averaged 65 days across domestic plants."
    assert verify_quote_in_text("raw material inventory averaged 65 days", doc_text) is True
    assert verify_quote_in_text("raw material inventory averaged 90 days", doc_text) is False

    ent, rejected = verify_and_build_entity(
        entity_id="NSE:ASIANPAINT",
        display_name="Asian Paints",
        sector="PAINTS_CHEMICALS",
        filing_date=date(2026, 5, 15),
        source_doc="FY26_Q4.pdf",
        document_text=doc_text,
        raw_edges=[
            {
                "input_name": "MONOMERS",
                "proxy_series": "BRENT_CRUDE",
                "inventory_lag_days": 90,
                "evidence_quote": "raw material inventory averaged 90 days",
            }
        ],
    )
    assert ent.verification_status == "UNVERIFIED"
    assert ent.cost_drivers[0].inventory_lag_days is None
    assert len(rejected) == 1


# ── 3. Layer 1 Quant Tools Correctness ────────────────────────────────────────
def test_detect_macro_regime_probs_and_pit_analogs(pit_store: PointInTimeStore):
    as_of = date(2022, 6, 15)
    res = detect_macro_regime(as_of_date=as_of, store=pit_store)
    assert abs(sum(res.probabilities.values()) - 1.0) < 1e-6
    assert res.effective_data_date <= as_of
    assert len(res.historical_analogs) == 3
    for a in res.historical_analogs:
        assert a.analog_date < as_of


def test_regime_covariance_is_psd(pit_store: PointInTimeStore):
    res = compute_regime_covariance(
        tickers=["HDFCBANK", "TCS", "ASIANPAINT", "GOLDBEES"],
        as_of_date=date(2023, 12, 1),
        store=pit_store,
    )
    cov_n = np.array(res.covariance_normal_annualized)
    cov_s = np.array(res.covariance_stress_annualized)
    assert np.all(np.linalg.eigvalsh(cov_n) >= -1e-9)
    assert np.all(np.linalg.eigvalsh(cov_s) >= -1e-9)
    assert set(res.tail_beta_shift.keys()) == set(res.tickers)


def test_jorda_irf_returns_finite_cis(pit_store: PointInTimeStore):
    res = run_lagged_shock_irf(
        shock_var="BRENT_CRUDE",
        shock_sigma=1.5,
        target_sectors=["NIFTY_BANK", "NIFTY_IT", "NIFTY_FMCG"],
        as_of_date=date(2023, 12, 1),
        store=pit_store,
    )
    for sec, pts in res.sector_irfs.items():
        assert len(pts) == 4
        for pt in pts:
            assert np.isfinite(pt.point_estimate_pct)
            assert pt.ci_low_pct <= pt.point_estimate_pct <= pt.ci_high_pct


def test_multifactor_ranker_pit_and_calibrated_probs(pit_store: PointInTimeStore):
    res = rank_sectors_multifactor(as_of_date=date(2024, 6, 1), store=pit_store)
    assert len(res.ranking) == 8
    for sec, sig in res.signals.items():
        assert 0.0 <= sig.prob_outperform_30d <= 1.0
        assert sig.n_train_obs > 100
        assert np.isfinite(sig.blended_score_pct)


def test_stress_test_accepts_sikka_external_holding_lot(pit_store: PointInTimeStore):
    holdings = [
        ExternalHoldingLot(
            isin="INE040A01034",
            symbol="HDFCBANK",
            name="HDFC Bank",
            asset_class="EQUITY",
            sector="BANK",
            purchase_date=date(2022, 1, 10),
            units=100,
            cost_basis_per_unit=1500.0,
            current_price=1650.0,
            current_value=165000.0,
        ),
        ExternalHoldingLot(
            isin="INF204KB17I5",
            symbol="GOLDBEES",
            name="Gold ETF",
            asset_class="GOLD",
            sector="GOLD",
            purchase_date=date(2022, 6, 1),
            units=1000,
            cost_basis_per_unit=50.0,
            current_price=60.0,
            current_value=60000.0,
        ),
    ]
    res = stress_test_portfolio(
        holdings=holdings,
        scenario_id="BRENT_PLUS_2SIGMA_USDINR_SPIKE",
        as_of_date=date(2024, 6, 1),
        store=pit_store,
    )
    assert res.total_value_inr == pytest.approx(225000.0)
    assert len(res.holdings_impact) == 2
    assert res.stabilizing_sleeve_value_inr == pytest.approx(60000.0)


# ── 4. Benchmark Scorer & Split Isolation ─────────────────────────────────────
def test_benchmark_scorer_exact_metrics():
    realized = {"A": 5.0, "B": 2.0, "C": -1.0, "D": -4.0}
    pred = PredictionPayload(
        sector_ranking=["A", "B", "C", "D"],
        sector_up_probabilities={"A": 0.9, "B": 0.8, "C": 0.2, "D": 0.1},
        lag_window_days=30,
        regime_modifier="TIGHTENING_HIGH_INFLATION",
        invalidation_trigger="Invalidate if Brent drops >10% within 20 trading days.",
        reasoning_text="Lag adjusted transmission across margins.",
        cited_numbers=[5.0, 999.99],  # 999.99 is hallucinated
    )
    score = score_prediction(pred, realized, realized, tool_trace=[{"val": 5.0}])
    assert score.rank_ic_30d == pytest.approx(1.0)
    assert score.rank_score_35 == pytest.approx(35.0)
    assert score.brier_score < 0.03
    assert score.causal_score_25 == pytest.approx(25.0)
    assert 999.99 in score.ungrounded_numbers
    assert score.grounding_score_15 == pytest.approx(10.0)  # 1 hallucinated -> -5 penalty


def test_benchmark_episode_splits_non_overlapping(pit_store: PointInTimeStore):
    dev, hold = generate_benchmark_episodes(store=pit_store, dev_count=140, holdout_count=60)
    assert len(dev) == 140
    assert len(hold) == 60
    assert max(e.as_of_date for e in dev) <= date(2023, 12, 31)
    assert min(e.as_of_date for e in hold) >= date(2024, 1, 1)


# ── 5. Ops Auth Gate (Fail-Closed) ────────────────────────────────────────────
def test_furnace_routes_fail_closed(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SIKKA_OPS_ADMIN_KEY", "test-furnace-secret")
    client = TestClient(app)

    r_unauth = client.post("/api/v1/furnace/regime", json={"as_of_date": "2024-06-01"})
    assert r_unauth.status_code == 401

    r_bad = client.post(
        "/api/v1/furnace/regime",
        json={"as_of_date": "2024-06-01"},
        headers={"X-Sikka-Ops-Key": "wrong-key"},
    )
    assert r_bad.status_code == 403

    r_ok = client.post(
        "/api/v1/furnace/regime",
        json={"as_of_date": "2024-06-01"},
        headers={"X-Sikka-Ops-Key": "test-furnace-secret"},
    )
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert abs(sum(body["probabilities"].values()) - 1.0) < 1e-5
