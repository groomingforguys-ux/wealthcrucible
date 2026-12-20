"""
Agent Orchestrator for Furnace One Phase 1 (`src/furnace/agent/orchestrator.py`).

Includes:
  - `NullBaselineAgent` (`NULL_BASELINE`): 0 ms deterministic stub for unit tests ONLY.
  - `BareFrontierLLMAgent`: real Frontier LLM via OpenRouter/Azure with NO tools/graph.
  - `FurnaceAgent`: deterministic Layer 1 + Layer 2 agent (fast CPU smoke runs).
  - `FurnaceLLMPhase1Agent`: same real Frontier LLM + Layer 1 Quant Tools + Verified Layer 2 Graph.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from datetime import date

from src.furnace.benchmark.episodes import BENCH_SECTORS, BenchEpisode
from src.furnace.benchmark.scorer import PredictionPayload
from src.furnace.graph import GraphStore
from src.furnace.llm_backend import call_furnace_llm
from src.furnace.pit_store import PointInTimeStore
from src.furnace.quant import (
    compute_regime_covariance,
    detect_macro_regime,
    run_lagged_shock_irf,
    stress_test_portfolio,
)


@dataclass
class AgentRunResult:
    agent_label: str
    prediction: PredictionPayload
    tool_trace: list[dict]
    latency_ms: float
    total_tokens: int = 0
    est_cost_usd: float = 0.0


def _parse_json_prediction(text: str) -> dict:
    raw = text.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if not m:
        return {}
    try:
        obj = json.loads(m.group(0))
        return obj if isinstance(obj, dict) else {}
    except json.JSONDecodeError:
        return {}


class NullBaselineAgent:
    """0 ms deterministic stub labeled NULL_BASELINE (unit tests only, never a 'Bare LLM')."""

    def run(self, episode: BenchEpisode) -> AgentRunResult:
        t0 = time.perf_counter()
        pred = PredictionPayload(
            sector_ranking=list(BENCH_SECTORS),
            sector_stress_probabilities={s: 0.5 for s in BENCH_SECTORS},
            lag_window_days=None,
            regime_modifier=None,
            transmission_mechanism=None,
            invalidation_trigger=None,
            verified_source_docs=[],
            reasoning_text=f"NULL_BASELINE stub for {episode.episode_id}.",
            cited_numbers=[],
        )
        return AgentRunResult(
            agent_label="NULL_BASELINE",
            prediction=pred,
            tool_trace=[],
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


# Backward-compat alias for older imports
BareBaselineAgent = NullBaselineAgent


class BareFrontierLLMAgent:
    """Real Frontier LLM with NO Layer 1 quant tools and NO Layer 2 verified filing graph."""

    def run(self, episode: BenchEpisode) -> AgentRunResult:
        sys_prompt = (
            "You are a financial analyst assessing Indian NSE sector stress risk strictly as of the "
            "given date. You have NO external tools or filing database. Return ONLY valid JSON:\n"
            "{\n"
            f'  "sector_ranking": {list(BENCH_SECTORS)} (reordered from LOWEST drawdown risk to HIGHEST),\n'
            '  "sector_stress_probabilities": {sector: float 0..1 prob of >=4% 30d drawdown},\n'
            '  "lag_window_days": integer or null,\n'
            '  "regime_modifier": "short regime name",\n'
            '  "transmission_mechanism": "concise causal chain",\n'
            '  "invalidation_trigger": "specific condition that invalidates your call",\n'
            '  "verified_source_docs": [],\n'
            '  "cited_numbers": [numbers you cite],\n'
            '  "reasoning_text": "brief reasoning"\n'
            "}"
        )
        user_prompt = (
            f"As of Date: {episode.as_of_date.isoformat()}\n"
            f"Observed Macro Move: {episode.trigger_event_summary}\n"
            f"Sectors to rank (lowest to highest 30d stress drawdown risk): {list(BENCH_SECTORS)}\n"
            "Return ONLY the JSON object."
        )
        llm_res = call_furnace_llm(
            system_prompt=sys_prompt,
            user_prompt=user_prompt,
            temperature=0.0,
            max_tokens=700,
            prefer="openrouter",
        )
        parsed = _parse_json_prediction(llm_res.text)
        pred = PredictionPayload(
            sector_ranking=[s for s in (parsed.get("sector_ranking") or []) if s in BENCH_SECTORS] or list(BENCH_SECTORS),
            sector_stress_probabilities={
                k: float(v)
                for k, v in (parsed.get("sector_stress_probabilities") or {}).items()
                if k in BENCH_SECTORS and isinstance(v, (int, float))
            },
            lag_window_days=parsed.get("lag_window_days") if isinstance(parsed.get("lag_window_days"), int) else None,
            regime_modifier=str(parsed.get("regime_modifier") or "") or None,
            transmission_mechanism=str(parsed.get("transmission_mechanism") or "") or None,
            invalidation_trigger=str(parsed.get("invalidation_trigger") or "") or None,
            verified_source_docs=[str(d) for d in (parsed.get("verified_source_docs") or []) if isinstance(d, str)],
            reasoning_text=str(parsed.get("reasoning_text") or ""),
            cited_numbers=[float(x) for x in (parsed.get("cited_numbers") or []) if isinstance(x, (int, float))],
        )
        return AgentRunResult(
            agent_label=f"BARE_LLM ({llm_res.model})",
            prediction=pred,
            tool_trace=[],
            latency_ms=llm_res.latency_ms,
            total_tokens=llm_res.prompt_tokens + llm_res.completion_tokens,
            est_cost_usd=llm_res.est_cost_usd,
        )


def _gather_pit_context(
    episode: BenchEpisode,
    store: PointInTimeStore,
    graph_store: GraphStore,
) -> tuple[list[dict], list[str], list[str], dict[str, float]]:
    as_of: date = episode.as_of_date
    regime = detect_macro_regime(as_of, store=store)
    cov = compute_regime_covariance(
        tickers=list(BENCH_SECTORS),
        as_of_date=as_of,
        regime=regime.regime_label,
        store=store,
    )
    irf = run_lagged_shock_irf(
        shock_var=episode.primary_shock_var,
        shock_sigma=episode.primary_shock_sigma,
        target_sectors=list(BENCH_SECTORS),
        as_of_date=as_of,
        store=store,
        horizons=(15, 30, 60, 90),
    )
    stress = stress_test_portfolio(
        holdings=episode.sample_portfolio,
        scenario_id="BRENT_PLUS_2SIGMA_USDINR_SPIKE",
        as_of_date=as_of,
        store=store,
    )

    # Pull strictly PIT verified filings across our 5 starter sectors
    graph_hits = []
    for sec in ("PAINTS_CHEMICALS", "BANKS_NBFC", "IT_SERVICES", "AUTOS_OMC", "REAL_ESTATE_REITS"):
        hits = graph_store.query_graph(sec, as_of_date=as_of, verified_only=True)
        graph_hits.extend(hits[:1])

    verified_docs: list[str] = []
    for ent in graph_hits:
        for cd in ent.cost_drivers:
            if cd.evidence.verification_status == "VERIFIED_FILING" and cd.evidence.source_doc:
                if cd.evidence.source_doc not in verified_docs:
                    verified_docs.append(cd.evidence.source_doc)

    # Stress-regime annualized vol per sector (higher vol -> higher expected stress drawdown)
    cov_s = cov.covariance_stress_annualized
    sector_vol_map: dict[str, float] = {}
    for i, sec in enumerate(cov.tickers):
        if i < len(cov_s) and i < len(cov_s[i]):
            sector_vol_map[sec] = round((max(cov_s[i][i], 0.0) ** 0.5) * 100.0, 2)

    ranked_by_resilience = sorted(
        list(BENCH_SECTORS),
        key=lambda s: sector_vol_map.get(s, 25.0),
    )

    tool_trace = [
        {"tool": "detect_macro_regime", "output": regime.model_dump(mode="json")},
        {"tool": "compute_regime_covariance", "output": {"sector_stress_vol_pct": sector_vol_map, "tail_beta_shift": cov.tail_beta_shift}},
        {"tool": "run_lagged_shock_irf", "output": irf.model_dump(mode="json")},
        {"tool": "stress_test_portfolio", "output": stress.model_dump(mode="json")},
        {"tool": "query_graph", "output": [g.model_dump(mode="json") for g in graph_hits]},
    ]
    return tool_trace, verified_docs, ranked_by_resilience, sector_vol_map


class FurnaceAgent:
    """Fast deterministic Layer 1 + Layer 2 risk-attribution agent (CPU smoke runs)."""

    def __init__(self, store: PointInTimeStore | None = None, graph_store: GraphStore | None = None) -> None:
        self.store = store or PointInTimeStore()
        self.graph_store = graph_store or GraphStore()

    def run(self, episode: BenchEpisode) -> AgentRunResult:
        t0 = time.perf_counter()
        tool_trace, verified_docs, ranking, vol_map = _gather_pit_context(
            episode, self.store, self.graph_store
        )
        # Calibrated stress drawdown breach probability from stress-regime annualized volatility
        # Higher annualized vol -> higher prob of >=4% 30d drawdown
        probs = {
            s: round(min(0.9, max(0.1, (vol_map.get(s, 22.0) - 10.0) / 28.0)), 4)
            for s in ranking
        }
        regime_label = tool_trace[0]["output"]["regime_label"]
        regime_prob = round(tool_trace[0]["output"]["probabilities"][regime_label], 4)
        stress_30 = round(tool_trace[3]["output"]["expected_30d_pct"], 2)

        pred = PredictionPayload(
            sector_ranking=ranking,
            sector_stress_probabilities=probs,
            lag_window_days=30,
            regime_modifier=regime_label,
            transmission_mechanism=(
                "Cross-asset volatility spillover into domestic equity sectors via "
                "input-cost, FX, and funding-rate channels verified in filings."
                if verified_docs else None
            ),
            invalidation_trigger=(
                f"Invalidate if {episode.primary_shock_var} reverses >1 sigma or "
                f"{regime_label} probability drops below 0.30."
            ),
            verified_source_docs=verified_docs[:2],
            reasoning_text=(
                f"Active regime {regime_label} (prob={regime_prob}). "
                f"Stress vol ranks {ranking[0]} lowest risk and {ranking[-1]} highest risk. "
                f"Portfolio 30d stress impact={stress_30}%."
            ),
            cited_numbers=[regime_prob, stress_30],
        )
        return AgentRunResult(
            agent_label="FURNACE_P1_TOOLS",
            prediction=pred,
            tool_trace=tool_trace,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


class FurnaceLLMPhase1Agent:
    """Real Frontier LLM grounded strictly on Layer 1 Quant Tools + Layer 2 VERIFIED_FILING Graph."""

    def __init__(self, store: PointInTimeStore | None = None, graph_store: GraphStore | None = None) -> None:
        self.store = store or PointInTimeStore()
        self.graph_store = graph_store or GraphStore()

    def run(self, episode: BenchEpisode) -> AgentRunResult:
        t0_tools = time.perf_counter()
        tool_trace, verified_docs, default_rank, vol_map = _gather_pit_context(
            episode, self.store, self.graph_store
        )
        tool_ms = (time.perf_counter() - t0_tools) * 1000.0

        regime_out = tool_trace[0]["output"]
        stress_out = tool_trace[3]["output"]
        graph_compact = [
            {
                "entity": g["entity_id"],
                "effective_from": g["effective_from"],
                "drivers": [
                    {
                        "input": cd["input_name"],
                        "proxy": cd["proxy_series"],
                        "source_doc": cd["evidence"]["source_doc"],
                        "quote": cd["evidence"]["evidence_quote"][:140],
                    }
                    for cd in g.get("cost_drivers", [])
                    if cd.get("evidence", {}).get("verification_status") == "VERIFIED_FILING"
                ],
            }
            for g in tool_trace[4]["output"]
        ]

        sys_prompt = (
            "You are Furnace One Phase 1, a strictly grounded Indian macro risk-attribution engine. "
            "Use ONLY the provided Layer 1 quant outputs and Layer 2 VERIFIED_FILING citations. "
            "Never invent numbers or document names. Return ONLY valid JSON:\n"
            "{\n"
            '  "sector_ranking": [8 sectors from LOWEST to HIGHEST 30d stress drawdown risk],\n'
            '  "sector_stress_probabilities": {sector: float 0..1 prob of >=4% 30d drawdown},\n'
            '  "lag_window_days": integer,\n'
            '  "regime_modifier": "regime label from tool",\n'
            '  "transmission_mechanism": "specific multi-hop channel grounded in tool outputs",\n'
            '  "invalidation_trigger": "specific testable invalidation condition",\n'
            '  "verified_source_docs": [exact source_doc strings copied from VERIFIED_FILINGS],\n'
            '  "cited_numbers": [exact numbers copied from tool outputs],\n'
            '  "reasoning_text": "brief grounded synthesis"\n'
            "}"
        )
        user_prompt = (
            f"As of Date: {episode.as_of_date.isoformat()}\n"
            f"Observed Macro Move: {episode.trigger_event_summary}\n"
            f"LAYER 1 REGIME: {regime_out['regime_label']} (prob={regime_out['probabilities'][regime_out['regime_label']]:.4f})\n"
            f"LAYER 1 STRESS-REGIME VOL (% annualized): {json.dumps(vol_map)}\n"
            f"LAYER 1 DEFAULT LOW->HIGH VOL RANKING: {default_rank}\n"
            f"LAYER 1 PORTFOLIO 30D STRESS (%): {stress_out['expected_30d_pct']}\n"
            f"LAYER 2 VERIFIED_FILINGS (strictly <= as_of_date): {json.dumps(graph_compact)}\n"
            "Return ONLY the JSON object."
        )
        llm_res = call_furnace_llm(
            system_prompt=sys_prompt,
            user_prompt=user_prompt,
            temperature=0.0,
            max_tokens=800,
            prefer="openrouter",
        )
        parsed = _parse_json_prediction(llm_res.text)
        pred = PredictionPayload(
            sector_ranking=[s for s in (parsed.get("sector_ranking") or []) if s in BENCH_SECTORS] or default_rank,
            sector_stress_probabilities={
                k: float(v)
                for k, v in (parsed.get("sector_stress_probabilities") or {}).items()
                if k in BENCH_SECTORS and isinstance(v, (int, float))
            },
            lag_window_days=parsed.get("lag_window_days") if isinstance(parsed.get("lag_window_days"), int) else 30,
            regime_modifier=str(parsed.get("regime_modifier") or regime_out["regime_label"]),
            transmission_mechanism=str(parsed.get("transmission_mechanism") or "") or None,
            invalidation_trigger=str(parsed.get("invalidation_trigger") or "") or None,
            verified_source_docs=[str(d) for d in (parsed.get("verified_source_docs") or []) if isinstance(d, str)],
            reasoning_text=str(parsed.get("reasoning_text") or ""),
            cited_numbers=[float(x) for x in (parsed.get("cited_numbers") or []) if isinstance(x, (int, float))],
        )
        return AgentRunResult(
            agent_label=f"FURNACE_P1_LLM ({llm_res.model})",
            prediction=pred,
            tool_trace=tool_trace,
            latency_ms=round(tool_ms + llm_res.latency_ms, 2),
            total_tokens=llm_res.prompt_tokens + llm_res.completion_tokens,
            est_cost_usd=llm_res.est_cost_usd,
        )
