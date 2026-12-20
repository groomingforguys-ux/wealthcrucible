"""
Agent Orchestrator for Furnace One Phase 1 (`src/furnace/agent/orchestrator.py`).

Ranking direction standardized everywhere:
  index 0 = #1 MOST VULNERABLE (highest forecast/realized 30d drawdown magnitude)
  index N = #N MOST RESILIENT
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
    detect_macro_regime,
    forecast_sector_downside_risk,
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
            reasoning_text=f"NULL_BASELINE stub for {episode.episode_id}.",
            cited_numbers=[],
        )
        return AgentRunResult(
            agent_label="NULL_BASELINE",
            prediction=pred,
            tool_trace=[],
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


BareBaselineAgent = NullBaselineAgent


class BareFrontierLLMAgent:
    """Real Frontier LLM with NO Layer 1 quant tools and NO Layer 2 verified filing graph."""

    def run(self, episode: BenchEpisode) -> AgentRunResult:
        sys_prompt = (
            "You are a financial analyst assessing Indian NSE sector stress risk strictly as of the "
            "given date. You have NO external tools or filing database. Return ONLY valid JSON:\n"
            "{\n"
            f'  "sector_ranking": {list(BENCH_SECTORS)} (reordered from #1 MOST VULNERABLE to #8 MOST RESILIENT),\n'
            '  "sector_stress_probabilities": {sector: float 0..1 prob of >=4% 30d max drawdown},\n'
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
            f"Rank all 8 sectors from #1 MOST VULNERABLE (highest 30d drawdown risk) to #8 MOST RESILIENT: {list(BENCH_SECTORS)}\n"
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
):
    as_of: date = episode.as_of_date
    regime = detect_macro_regime(as_of, store=store)
    har = forecast_sector_downside_risk(
        as_of_date=as_of,
        sectors=list(BENCH_SECTORS),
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

    graph_hits = []
    for sec in (
        "PAINTS_CHEMICALS",
        "BANKS_NBFC",
        "IT_SERVICES",
        "AUTOS_OMC",
        "REAL_ESTATE_REITS",
        "ENERGY_O2C",
        "PHARMA_HEALTHCARE",
        "FMCG_CONSUMER",
        "INFRA_CAPEX",
        "POWER_UTILITIES",
    ):
        hits = graph_store.query_graph(
            sec, as_of_date=as_of, verified_only=True, exclude_anecdotes=True
        )
        graph_hits.extend(hits[:1])

    verified_docs: list[str] = []
    for ent in graph_hits:
        for cd in ent.cost_drivers:
            if cd.evidence.verification_status == "VERIFIED_FILING" and cd.evidence.source_doc:
                if cd.evidence.source_doc not in verified_docs:
                    verified_docs.append(cd.evidence.source_doc)

    tool_trace = [
        {"tool": "detect_macro_regime", "output": regime.model_dump(mode="json")},
        {"tool": "forecast_sector_downside_risk", "output": har.model_dump(mode="json")},
        {"tool": "run_lagged_shock_irf", "output": irf.model_dump(mode="json")},
        {"tool": "stress_test_portfolio", "output": stress.model_dump(mode="json")},
        {"tool": "query_graph", "output": [g.model_dump(mode="json") for g in graph_hits]},
    ]
    return tool_trace, verified_docs, har, regime, stress


class FurnaceAgent:
    """Fast deterministic Layer 1 (HAR-RV + Calibrated Breach Prob) + Layer 2 agent."""

    def __init__(self, store: PointInTimeStore | None = None, graph_store: GraphStore | None = None) -> None:
        self.store = store or PointInTimeStore()
        self.graph_store = graph_store or GraphStore()

    def run(self, episode: BenchEpisode) -> AgentRunResult:
        t0 = time.perf_counter()
        tool_trace, verified_docs, har, regime, stress = _gather_pit_context(
            episode, self.store, self.graph_store
        )
        ranking = har.vulnerability_ranking
        probs = dict(har.calibrated_p_breach_30d)
        regime_prob = round(regime.probabilities[regime.regime_label], 4)
        stress_30 = round(stress.expected_30d_pct, 2)

        pred = PredictionPayload(
            sector_ranking=ranking,
            sector_stress_probabilities=probs,
            lag_window_days=30,
            regime_modifier=regime.regime_label,
            transmission_mechanism=(
                "HAR-RV downside semi-volatility spillover into sector drawdowns via "
                "input-cost, FX, and funding-rate channels verified in PIT filings."
                if verified_docs else None
            ),
            invalidation_trigger=(
                f"Invalidate if {episode.primary_shock_var} reverses >1 sigma or "
                f"{regime.regime_label} probability drops below 0.30."
            ),
            verified_source_docs=verified_docs[:2],
            reasoning_text=(
                f"Active regime {regime.regime_label} (prob={regime_prob}). "
                f"HAR-RV ranks {ranking[0]} most vulnerable and {ranking[-1]} most resilient. "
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
    """Real Frontier LLM anchored strictly on HAR-RV, calibrated breach probs, and PIT verified filings."""

    def __init__(self, store: PointInTimeStore | None = None, graph_store: GraphStore | None = None) -> None:
        self.store = store or PointInTimeStore()
        self.graph_store = graph_store or GraphStore()

    def run(self, episode: BenchEpisode) -> AgentRunResult:
        t0_tools = time.perf_counter()
        tool_trace, verified_docs, har, regime, stress = _gather_pit_context(
            episode, self.store, self.graph_store
        )
        tool_ms = (time.perf_counter() - t0_tools) * 1000.0

        graph_compact = [
            {
                "entity": g["entity_id"],
                "effective_from": g["effective_from"],
                "drivers": [
                    {
                        "input": cd["input_name"],
                        "proxy": cd["proxy_series"],
                        "source_doc": cd["evidence"]["source_doc"],
                        "period": cd.get("applicable_fiscal_period"),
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
            "RULES:\n"
            "1. Use the provided HAR-RV vulnerability ranking (#1 MOST VULNERABLE -> #8 MOST RESILIENT) "
            "as your primary anchor.\n"
            "2. Anchor `sector_stress_probabilities` to `calibrated_p_breach_30d`; adjust any sector "
            "by AT MOST +/-0.10 ONLY if a VERIFIED_FILING provides concrete new margin/rate evidence.\n"
            "3. Only cite `source_doc` strings present in LAYER 2 VERIFIED_FILINGS (leave [] if empty).\n"
            "4. Never invent numbers or document names. You MUST populate `cited_numbers` with 2 to 4 "
            "exact numeric values copied verbatim (without rounding) from the LAYER 1 inputs below "
            "(e.g., the regime probability, portfolio 30d stress %, and a sector's HAR-RV vol or p_breach_30d). "
            "NEVER leave `cited_numbers` empty. Return ONLY valid JSON:\n"
            "{\n"
            '  "sector_ranking": [8 sectors from #1 MOST VULNERABLE to #8 MOST RESILIENT],\n'
            '  "sector_stress_probabilities": {sector: float 0.05..0.90},\n'
            '  "lag_window_days": integer,\n'
            '  "regime_modifier": "regime label from tool",\n'
            '  "transmission_mechanism": "specific multi-hop channel grounded in tool outputs",\n'
            '  "invalidation_trigger": "specific testable invalidation condition",\n'
            '  "verified_source_docs": [exact source_doc strings copied from VERIFIED_FILINGS],\n'
            '  "cited_numbers": [2 to 4 exact unrounded numbers copied verbatim from tool outputs],\n'
            '  "reasoning_text": "brief grounded synthesis"\n'
            "}"
        )
        har_vol_map = {s: f.har_forecast_downside_vol_30d_pct for s, f in har.forecasts.items()}
        user_prompt = (
            f"As of Date: {episode.as_of_date.isoformat()}\n"
            f"Observed Macro Move: {episode.trigger_event_summary}\n"
            f"LAYER 1 REGIME: {regime.regime_label} (prob={regime.probabilities[regime.regime_label]:.4f})\n"
            f"LAYER 1 HAR-RV FORECAST 30D DOWNSIDE VOL (%): {json.dumps(har_vol_map)}\n"
            f"LAYER 1 HAR-RV VULNERABILITY RANKING (#1 MOST VULNERABLE -> #8 MOST RESILIENT): {har.vulnerability_ranking}\n"
            f"LAYER 1 EMPIRICAL 30D <= -4% DD BASE RATES: {json.dumps(har.empirical_base_rates)}\n"
            f"LAYER 1 CALIBRATED p_breach_30d: {json.dumps(har.calibrated_p_breach_30d)}\n"
            f"LAYER 1 PORTFOLIO 30D STRESS (%): {stress.expected_30d_pct}\n"
            f"LAYER 2 VERIFIED_FILINGS (strictly <= as_of_date): {json.dumps(graph_compact)}\n"
            "Return ONLY the JSON object."
        )
        llm_res = call_furnace_llm(
            system_prompt=sys_prompt,
            user_prompt=user_prompt,
            temperature=0.0,
            max_tokens=850,
            prefer="openrouter",
        )
        parsed = _parse_json_prediction(llm_res.text)
        # Enforce ±0.10 anchor clamp if LLM wandered outside bounds
        raw_probs = parsed.get("sector_stress_probabilities") or {}
        clamped_probs: dict[str, float] = {}
        for sec, base_p in har.calibrated_p_breach_30d.items():
            cand = raw_probs.get(sec)
            if isinstance(cand, (int, float)):
                clamped_probs[sec] = round(max(0.05, min(0.90, max(base_p - 0.10, min(base_p + 0.10, float(cand))))), 4)
            else:
                clamped_probs[sec] = base_p

        pred = PredictionPayload(
            sector_ranking=[s for s in (parsed.get("sector_ranking") or []) if s in BENCH_SECTORS] or har.vulnerability_ranking,
            sector_stress_probabilities=clamped_probs,
            lag_window_days=parsed.get("lag_window_days") if isinstance(parsed.get("lag_window_days"), int) else 30,
            regime_modifier=str(parsed.get("regime_modifier") or regime.regime_label),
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
