"""
Tool-Calling FurnaceAgent & BareBaselineAgent (`src/furnace/agent/orchestrator.py`).

Runs Phase 1 A/B evaluations using deterministic Layer 1/2 tools (with optional
configurable LLM backend via env: AWS Bedrock / OpenRouter / vLLM).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import date

import numpy as np

from src.furnace.benchmark.episodes import BENCH_SECTORS, BenchEpisode
from src.furnace.benchmark.scorer import PredictionPayload
from src.furnace.graph import GraphStore
from src.furnace.pit_store import PointInTimeStore
from src.furnace.quant import (
    detect_macro_regime,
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
            {"tool": "run_lagged_shock_irf", "output": irf.model_dump(mode="json")},
            {"tool": "stress_test_portfolio", "output": stress.model_dump(mode="json")},
            {
                "tool": "query_graph",
                "output": [g.model_dump(mode="json") for g in graph_hits[:2]],
            },
        ]

        # Derive deterministic ranked sectors & calibrated probabilities from IRF 30d/90d estimates
        scored_sectors: list[tuple[str, float, float]] = []
        for sec, pts in irf.sector_irfs.items():
            est30 = next((p.point_estimate_pct for p in pts if p.horizon_days == 30), 0.0)
            se30 = next((p.se_pct for p in pts if p.horizon_days == 30), 2.5)
            est90 = next((p.point_estimate_pct for p in pts if p.horizon_days == 90), 0.0)
            blended = 0.6 * est30 + 0.4 * est90
            scored_sectors.append((sec, blended, max(se30, 1.5)))

        scored_sectors.sort(key=lambda x: x[1], reverse=True)
        ranking = [s for s, _, _ in scored_sectors]
        # Calibrated sigmoid over signal-to-noise ratio (shrinks toward 0.5 when SE is wide)
        probs = {
            s: round(float(1.0 / (1.0 + np.exp(-0.55 * (est / se)))), 4)
            for s, est, se in scored_sectors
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
                f"Under {episode.primary_shock_var} ({episode.primary_shock_sigma:+.2f} sigma), "
                f"Jorda Local Projections favor {top_sec} relative to {bot_sec}. "
                f"Portfolio 30d stress impact={stress.expected_30d_pct:.2f}%."
            ),
            cited_numbers=cited,
        )
        return AgentRunResult(
            prediction=pred,
            tool_trace=tool_trace,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )
