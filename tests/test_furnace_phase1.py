"""
Comprehensive Phase 1 verification tests for Furnace One (`src/furnace/`).

Covers:
  1. Strict Point-in-Time isolation (`PointInTimeStore` & `GraphStore`)
  2. Zero-fabrication schema validator & verbatim quote verifier
  3. Layer 1 quant math correctness (4-state regime, Ledoit-Wolf PSD cov, Jorda IRF, multi-factor ranker, stress test)
  4. Strict risk-attribution scorer (empty graph <= 5/30 causal, tail-risk IC, fabricated doc penalty)
  5. Ops auth gate + `/api/v1/furnace/xray-macro-report` with Sikka CAS lot schema
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.api.app import app
from src.furnace.agent.sikka_bridge import build_xray_macro_report
from src.furnace.benchmark.episodes import (
    generate_benchmark_episodes,
    get_forward_downside_drawdowns,
)
from src.furnace.benchmark.scorer import PredictionPayload, score_prediction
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
    forecast_sector_downside_risk,
    rank_sectors_multifactor,
    run_lagged_shock_irf,
    stress_test_portfolio,
)
from src.three_baskets.personalization.models import ExternalHoldingLot


@pytest.fixture(scope="module")
def pit_store() -> PointInTimeStore:
    return PointInTimeStore()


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

    assert gs.query_graph("ASIANPAINT", as_of_date=date(2025, 1, 1), verified_only=True) == []
    after = gs.query_graph("ASIANPAINT", as_of_date=date(2026, 6, 1), verified_only=True)
    assert len(after) == 1
    assert after[0].cost_drivers[0].cogs_share_pct == 22.0


def test_verified_filing_requires_citation_fields():
    with pytest.raises(ValidationError):
        EvidenceCitation(source_doc="", filing_date=date(2026, 5, 15), evidence_quote="q", verification_status="VERIFIED_FILING")
    with pytest.raises(ValidationError):
        EvidenceCitation(source_doc="d.pdf", filing_date=None, evidence_quote="q", verification_status="VERIFIED_FILING")
    with pytest.raises(ValidationError):
        EvidenceCitation(source_doc="d.pdf", filing_date=date(2026, 5, 15), evidence_quote="   ", verification_status="VERIFIED_FILING")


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


def test_detect_macro_regime_probs_and_pit_analogs(pit_store: PointInTimeStore):
    as_of = date(2022, 6, 15)
    res = detect_macro_regime(as_of_date=as_of, store=pit_store)
    assert abs(sum(res.probabilities.values()) - 1.0) < 1e-6
    assert res.effective_data_date <= as_of
    assert len(res.historical_analogs) == 3
    assert all(a.analog_date < as_of for a in res.historical_analogs)


def test_regime_covariance_is_psd(pit_store: PointInTimeStore):
    res = compute_regime_covariance(
        tickers=["HDFCBANK", "TCS", "ASIANPAINT", "GOLDBEES"],
        as_of_date=date(2023, 12, 1),
        store=pit_store,
    )
    assert np.all(np.linalg.eigvalsh(np.array(res.covariance_normal_annualized)) >= -1e-9)
    assert np.all(np.linalg.eigvalsh(np.array(res.covariance_stress_annualized)) >= -1e-9)


def test_jorda_irf_returns_finite_cis(pit_store: PointInTimeStore):
    res = run_lagged_shock_irf(
        shock_var="BRENT_CRUDE",
        shock_sigma=1.5,
        target_sectors=["NIFTY_BANK", "NIFTY_IT", "NIFTY_FMCG"],
        as_of_date=date(2023, 12, 1),
        store=pit_store,
    )
    for _, pts in res.sector_irfs.items():
        assert len(pts) == 4
        for pt in pts:
            assert np.isfinite(pt.point_estimate_pct)
            assert pt.ci_low_pct <= pt.point_estimate_pct <= pt.ci_high_pct


def test_multifactor_ranker_pit_and_calibrated_probs(pit_store: PointInTimeStore):
    res = rank_sectors_multifactor(as_of_date=date(2024, 6, 1), store=pit_store)
    assert len(res.ranking) == 8
    for _, sig in res.signals.items():
        assert 0.0 <= sig.prob_outperform_30d <= 1.0
        assert sig.n_train_obs > 100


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
    assert res.stabilizing_sleeve_value_inr == pytest.approx(60000.0)


def test_strict_causal_scorer_caps_empty_graph_at_5():
    # Standardized order: index 0 = #1 MOST VULNERABLE (-10.0) -> index N = MOST RESILIENT (-1.0)
    realized_dd = {"A": -10.0, "B": -6.0, "C": -3.0, "D": -1.0}
    pred_no_filings = PredictionPayload(
        sector_ranking=["A", "B", "C", "D"],
        sector_stress_probabilities={"A": 0.9, "B": 0.8, "C": 0.2, "D": 0.1},
        lag_window_days=30,
        regime_modifier="TIGHTENING_HIGH_INFLATION",
        transmission_mechanism="Crude derivative cost pressure flows to margins.",
        invalidation_trigger="Invalidate if Brent drops >10% within 20 trading days.",
        verified_source_docs=[],
        cited_numbers=[5.0],
    )
    # Empty graph trace -> MUST cap causal_score_30 at <= 5.0
    s_empty = score_prediction(
        pred_no_filings, realized_dd, realized_dd, tool_trace=[{"val": 5.0}], realized_downside_30d=realized_dd
    )
    assert s_empty.causal_score_30 <= 5.0
    assert s_empty.tail_risk_score_30 == pytest.approx(30.0)

    # Fabricated citation doc must be penalized
    pred_fake_doc = pred_no_filings.model_copy(update={"verified_source_docs": ["FAKE_DOC_2099.pdf"]})
    s_fake = score_prediction(
        pred_fake_doc, realized_dd, realized_dd, tool_trace=[{"val": 5.0}], realized_downside_30d=realized_dd
    )
    assert "FAKE_DOC_2099.pdf" in s_fake.fabricated_docs
    assert s_fake.grounding_score_20 < 20.0


def test_har_rv_downside_risk_and_calibrated_breach_probs(pit_store: PointInTimeStore):
    res = forecast_sector_downside_risk(as_of_date=date(2023, 6, 15), store=pit_store)
    assert len(res.vulnerability_ranking) == 8
    # Ranking must be strictly descending by forecast downside volatility (#1 most vulnerable first)
    vols = [res.forecasts[s].har_forecast_downside_vol_30d_pct for s in res.vulnerability_ranking]
    assert vols == sorted(vols, reverse=True)
    for s, p in res.calibrated_p_breach_30d.items():
        assert 0.05 <= p <= 0.90
        assert 0.05 <= res.empirical_base_rates[s] <= 0.90


def test_graph_store_excludes_historical_anecdotes(tmp_path: Path):
    gs = GraphStore(graph_dir=tmp_path)
    ent = SupplyChainEntity(
        entity_id="NSE:ASIANPAINT",
        display_name="Asian Paints",
        sector="PAINTS_CHEMICALS",
        effective_from=date(2023, 5, 1),
        cost_drivers=[
            CostDriverEdge(
                input_name="PAST_2022_ANECDOTE",
                proxy_series="BRENT_CRUDE",
                direction="NEGATIVE_MARGIN",
                is_historical_anecdote=True,
                applicable_fiscal_period="FY22",
                evidence=EvidenceCitation(
                    source_doc="FY23_Q4.pdf",
                    filing_date=date(2023, 5, 1),
                    evidence_quote="Looking back at 2022 inflation spike, margins were compressed.",
                    verification_status="VERIFIED_FILING",
                ),
            ),
            CostDriverEdge(
                input_name="ACTIVE_DRIVER",
                proxy_series="BRENT_CRUDE",
                direction="NEGATIVE_MARGIN",
                is_historical_anecdote=False,
                applicable_fiscal_period="Q4 FY23",
                evidence=EvidenceCitation(
                    source_doc="FY23_Q4.pdf",
                    filing_date=date(2023, 5, 1),
                    evidence_quote="Current crude softening is supporting gross margins this quarter.",
                    verification_status="VERIFIED_FILING",
                ),
            ),
        ],
        verification_status="VERIFIED_FILING",
    )
    gs.add_entity(ent)

    active = gs.query_graph("ASIANPAINT", as_of_date=date(2023, 6, 1), verified_only=True, exclude_anecdotes=True)
    assert len(active) == 1
    assert [d.input_name for d in active[0].cost_drivers] == ["ACTIVE_DRIVER"]

    with_anec = gs.query_graph("ASIANPAINT", as_of_date=date(2023, 6, 1), verified_only=True, exclude_anecdotes=False)
    assert len(with_anec[0].cost_drivers) == 2


def test_forward_downside_drawdowns_are_non_positive(pit_store: PointInTimeStore):
    dd = get_forward_downside_drawdowns(pit_store, date(2022, 6, 15), horizon=30)
    assert len(dd) == 8
    assert all(v <= 0.0 for v in dd.values())


def test_benchmark_episode_splits_non_overlapping(pit_store: PointInTimeStore):
    dev, hold = generate_benchmark_episodes(store=pit_store, dev_count=140, holdout_count=60)
    assert len(dev) == 140
    assert len(hold) == 60
    assert max(e.as_of_date for e in dev) <= date(2023, 12, 31)
    assert min(e.as_of_date for e in hold) >= date(2024, 1, 1)


def test_furnace_routes_fail_closed_and_xray_report(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SIKKA_OPS_ADMIN_KEY", "test-furnace-secret")
    client = TestClient(app)

    assert client.post("/api/v1/furnace/regime", json={"as_of_date": "2024-06-01"}).status_code == 401
    assert client.post(
        "/api/v1/furnace/regime",
        json={"as_of_date": "2024-06-01"},
        headers={"X-Sikka-Ops-Key": "wrong-key"},
    ).status_code == 403

    payload = {
        "as_of_date": "2024-06-01",
        "holdings": [
            {"isin": "INE040A01034", "symbol": "HDFCBANK", "name": "HDFC Bank", "asset_class": "EQUITY", "sector": "BANK", "current_value": 1000000},
            {"isin": "INE021A01026", "symbol": "ASIANPAINT", "name": "Asian Paints", "asset_class": "EQUITY", "sector": "PAINTS", "current_value": 750000},
            {"isin": "INE467B01029", "symbol": "TCS", "name": "TCS", "asset_class": "EQUITY", "sector": "IT", "current_value": 450000},
            {"isin": "INF204KB17I5", "symbol": "GOLDBEES", "name": "Gold ETF", "asset_class": "GOLD", "sector": "GOLD", "current_value": 300000},
        ],
    }
    r_ok = client.post(
        "/api/v1/furnace/xray-macro-report",
        json=payload,
        headers={"X-Sikka-Ops-Key": "test-furnace-secret"},
    )
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body["total_portfolio_value_inr"] == pytest.approx(2500000.0)
    assert body["stabilizing_sleeve_value_inr"] == pytest.approx(300000.0)
    assert "Not a return guarantee" in body["compliance_disclaimer"]


def test_grpo_reward_deterministic_and_penalizes_hallucinations():
    import json
    from src.furnace.benchmark.grpo_reward import compute_grpo_reward

    meta = {
        "har_ranking": ["NIFTY_BANK", "NIFTY_IT", "NIFTY_AUTO", "NIFTY_METAL", "NIFTY_ENERGY", "NIFTY_INFRA", "NIFTY_PHARMA", "NIFTY_FMCG"],
        "calibrated_p_breach_30d": {
            "NIFTY_BANK": 0.72, "NIFTY_IT": 0.61, "NIFTY_AUTO": 0.55, "NIFTY_METAL": 0.50,
            "NIFTY_ENERGY": 0.42, "NIFTY_INFRA": 0.35, "NIFTY_PHARMA": 0.25, "NIFTY_FMCG": 0.18,
        },
        "allowed_source_docs": ["HDFCBANK_2023-04-20.pdf", "TCS_2023-04-15.pdf"],
        "allowed_tool_numbers": [0.72, 0.61, 0.85, -4.2],
        "realized_downside_30d": {
            "NIFTY_BANK": -6.5, "NIFTY_IT": -5.2, "NIFTY_AUTO": -4.8, "NIFTY_METAL": -4.1,
            "NIFTY_ENERGY": -3.1, "NIFTY_INFRA": -2.5, "NIFTY_PHARMA": -1.4, "NIFTY_FMCG": -0.8,
        },
    }
    good = json.dumps({
        "sector_ranking": meta["har_ranking"],
        "sector_stress_probabilities": meta["calibrated_p_breach_30d"],
        "lag_window_days": 30,
        "regime_modifier": "TIGHTENING_HIGH_INFLATION",
        "transmission_mechanism": "Funding costs pressure bank NIMs while US BFSI slows IT billing.",
        "invalidation_trigger": "Invalidate if India 10Y drops >35 bps within 20 trading days.",
        "verified_source_docs": ["HDFCBANK_2023-04-20.pdf", "TCS_2023-04-15.pdf"],
        "cited_numbers": [0.85, -4.2],
        "reasoning_text": "Grounded synthesis.",
    })
    r_good = compute_grpo_reward(good, meta)
    assert r_good > 0.80

    # Empty cited_numbers penalized relative to good
    empty_cites = json.dumps({**json.loads(good), "cited_numbers": []})
    assert compute_grpo_reward(empty_cites, meta) < r_good

    # Hard -1.0 penalties for fabricated doc, ungrounded number, or invalid JSON
    fake_doc = json.dumps({**json.loads(good), "verified_source_docs": ["FAKE_2099.pdf"]})
    assert compute_grpo_reward(fake_doc, meta) == -1.0

    fake_num = json.dumps({**json.loads(good), "cited_numbers": [99.77]})
    assert compute_grpo_reward(fake_num, meta) == -1.0

    assert compute_grpo_reward("not json at all", meta) == -1.0


def test_training_dataset_disjoint_and_pit_safe():
    import json
    from pathlib import Path

    train_dir = Path("data/furnace_training")
    sft_train = train_dir / "sft_train.jsonl"
    sft_val = train_dir / "sft_val.jsonl"
    grpo_train = train_dir / "grpo_train.jsonl"
    holdout_path = Path("data/furnace_bench/holdout_2024_2026.jsonl")
    if not (sft_train.exists() and sft_val.exists() and grpo_train.exists()):
        pytest.skip("Phase 2 training JSONLs not generated yet")

    def _load(p: Path) -> list[dict]:
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

    tr = _load(sft_train)
    va = _load(sft_val)
    gr = _load(grpo_train)
    ho = _load(holdout_path)

    tr_dates = {r["as_of_date"] for r in tr}
    va_dates = {r["as_of_date"] for r in va}
    gr_dates = {r["as_of_date"] for r in gr}
    ho_dates = {r["as_of_date"] for r in ho}

    assert tr_dates.isdisjoint(va_dates), "sft_train overlaps sft_val dates!"
    assert tr_dates.isdisjoint(ho_dates), "sft_train overlaps holdout dates!"
    assert gr_dates.isdisjoint(va_dates), "grpo_train overlaps sft_val dates!"
    assert gr_dates.isdisjoint(ho_dates), "grpo_train overlaps holdout dates!"
    assert max(gr_dates) <= "2023-12-15"
    assert max(tr_dates) <= "2023-12-15"
    assert all(r["grounding_score_20"] == 20.0 and r["score_100"] >= 78.0 for r in tr)
