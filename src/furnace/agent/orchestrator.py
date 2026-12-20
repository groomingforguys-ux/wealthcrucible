"""
Tool-Calling FurnaceAgent & BareBaselineAgent (`src/furnace/agent/orchestrator.py`).

Runs Phase 1 A/B evaluations using deterministic Layer 1/2 tools:
  - `detect_macro_regime`
  - `rank_sectors_multifactor` (recency-weighted Ridge + calibrated Logistic)
  - `run_lagged_shock_irf` (Jorda Local Projections for shock attribution)
  - `stress_test_portfolio`
  - `query_graph` (strict PIT Layer 2 supply-chain graph)
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import date

from src.furnace.benchmark.episodes import BENCH_SECTORS, BenchEpisode
from src.furnace.benchmark.scorer import PredictionPayload
from src.furnace.graph import GraphStore
from src.furnace.pit_store import PointInTimeStore
from src.furnace.quant import (
    detect_macro_regime,
    rank_sectors_multifactor,
    run_lagged_shock_irf,
    stress_test_portfolio,
)


@dataclass
class AgentRunResult:
    prediction: PredictionPayload
    tool_trace: list[dict]
    latency_ms: float


class BareBaselineAgent:
    """No Layer 1/2 tool baseline (naive uncalibrated neutral ranking)."""

    def run(self, episode: BenchEpisode) -> AgentRunResult:
        t0 = time.perf_counter()
        ranking = list(BENCH_SECTORS)
        probs = {s: 0.5 for s in BENCH_SECTORS}
        pred = PredictionPayload(
            sector_ranking=ranking,
            sector_up_probabilities=probs,
            lag_window_days=None,
            regime_modifier=None,
            invalidation_trigger=None,
            reasoning_text=f"Baseline assessment without quant tools for {episode.trigger_event_summary}",
            cited_numbers=[],
        )
        return AgentRunResult(
            prediction=pred,
            tool_trace=[],
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


class FurnaceAgent:
    """Phase 1 Neuro-Symbolic Agent executing Layer 1 + Layer 2 tools strictly `<= as_of_date`."""

    def __init__(
        self,
        store: PointInTimeStore | None = None,
        graph_store: GraphStore | None = None,
    ) -> None:
        self.store = store or PointInTimeStore()
        self.graph_store = graph_store or GraphStore()

    def run(self, episode: BenchEpisode) -> AgentRunResult:
        t0 = time.perf_counter()
        as_of: date = episode.as_of_date

        # Layer 1 tool calls (strictly PIT)
        regime = detect_macro_regime(as_of, store=self.store)
        mf_rank = rank_sectors_multifactor(
            as_of_date=as_of,
            sectors=list(BENCH_SECTORS),
            store=self.store,
        )
        irf = run_lagged_shock_irf(
            shock_var=episode.primary_shock_var,
            shock_sigma=episode.primary_shock_sigma,
            target_sectors=list(BENCH_SECTORS),
            as_of_date=as_of,
            store=self.store,
            horizons=(15, 30, 60, 90),
        )
        stress = stress_test_portfolio(
            holdings=episode.sample_portfolio,
            scenario_id="BRENT_PLUS_2SIGMA_USDINR_SPIKE",
            as_of_date=as_of,
            store=self.store,
        )

        # Layer 2 tool call (strictly PIT)
        graph_hits = self.graph_store.query_graph("PAINTS_CHEMICALS", as_of_date=as_of)

        tool_trace = [
            {"tool": "detect_macro_regime", "output": regime.model_dump(mode="json")},
            {"tool": "rank_sectors_multifactor", "output": mf_rank.model_dump(mode="json")},
            {"tool": "run_lagged_shock_irf", "output": irf.model_dump(mode="json")},
            {"tool": "stress_test_portfolio", "output": stress.model_dump(mode="json")},
            {
                "tool": "query_graph",
                "output": [g.model_dump(mode="json") for g in graph_hits[:2]],
            },
        ]

        ranking = mf_rank.ranking
        probs = {
            sec: mf_rank.signals[sec].prob_outperform_30d
            for sec in ranking
            if sec in mf_rank.signals
        }

        top_sec = ranking[0] if ranking else "NIFTY_PHARMA"
        bot_sec = ranking[-1] if ranking else "NIFTY_AUTO"
        cited = [round(regime.probabilities[regime.regime_label], 4), round(stress.expected_30d_pct, 2)]

        pred = PredictionPayload(
            sector_ranking=ranking,
            sector_up_probabilities=probs,
            lag_window_days=30,
            regime_modifier=regime.regime_label,
            invalidation_trigger=(
                f"Invalidate thesis if {episode.primary_shock_var} reverses >1 sigma or "
                f"{regime.regime_label} probability drops below 0.30."
            ),
            reasoning_text=(
                f"Active regime {regime.regime_label} (prob={regime.probabilities[regime.regime_label]:.4f}). "
                f"Multi-factor recency-weighted ridge under {episode.primary_shock_var} "
                f"({episode.primary_shock_sigma:+.2f} sigma) favors {top_sec} over {bot_sec}. "
                f"Portfolio 30d stress impact={stress.expected_30d_pct:.2f}%."
            ),
            cited_numbers=cited,
        )
        return AgentRunResult(
            prediction=pred,
            tool_trace=tool_trace,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )
