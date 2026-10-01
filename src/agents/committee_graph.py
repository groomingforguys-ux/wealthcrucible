"""
Investment Committee — LangGraph Multi-Agent Debate Engine
==========================================================
Orchestrates the 5-agent adversarial debate as a deterministic
state machine with the following flow:

  ┌─────────────┐
  │ QUANT DATA  │ (pre-computed factors, immutable JSON)
  │ + TRANSCRIPT│ (raw earnings call text)
  └──────┬──────┘
         │
    ┌────▼────┐   ┌────────────┐   ┌──────────────┐
    │  BULL   │   │    BEAR    │   │   FORENSIC   │
    │ (Growth)│   │   (Risk)   │   │  (Auditor)   │
    └────┬────┘   └─────┬──────┘   └──────┬───────┘
         │              │                 │
         └──────┬───────┘                 │
                │                         │
           ┌────▼────┐                    │
           │  JUDGE  │◄───────────────────┘
           │ (PM)    │
           └────┬────┘
                │
           ┌────▼────────┐
           │ VERIFICATION│ (quote check)
           └────┬────────┘
                │
           ┌────▼────┐
           │  FINAL  │ (approved / rejected)
           └─────────┘

Key design decisions:
  - Forensic agent is ISOLATED — never sees bull/bear output
  - Judge has hardcoded forensic override rules
  - Verification agent vetoes fabricated quotes
  - All agent outputs are Pydantic-validated JSON
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Literal

import instructor
from langgraph.graph import StateGraph, END
from openai import OpenAI, AzureOpenAI
from pydantic import BaseModel

from src.agents.prompts import (
    GROWTH_ANALYST_SYSTEM,
    RISK_OFFICER_SYSTEM,
    BULL_REBUTTAL_SYSTEM,
    FORENSIC_AUDITOR_SYSTEM,
    PORTFOLIO_JUDGE_SYSTEM,
    VERIFICATION_AGENT_SYSTEM,
    TRIAGE_SCREENER_SYSTEM,
)
from src.agents.schemas import (
    BullCaseResult,
    BearCaseResult,
    ForensicAuditResult,
    ConvictionScore,
    RebuttalResult,
    TriageResult,
    VerificationResult,
)
from src.agents.verification import verify_agent_output
from src.config import get_settings

logger = logging.getLogger(__name__)


# =============================================================================
# State Definition (shared across all nodes in the graph)
# =============================================================================

class CommitteeState(BaseModel):
    """
    Shared state for the Investment Committee debate.
    Each node reads from and writes to this state.
    """

    # --- Inputs (set before graph execution) ---
    ticker: str = ""
    quant_data: dict[str, Any] = {}       # Pre-computed factor scores (GROUND TRUTH)
    transcript_text: str = ""              # Raw earnings call transcript
    announcement_summary: str = ""         # Brief corporate announcement text (for triage)

    # --- Triage output ---
    triage_result: dict[str, Any] | None = None
    passes_triage: bool = True

    # --- Round 1: Thesis ---
    bull_case: dict[str, Any] | None = None
    bear_case: dict[str, Any] | None = None

    # --- Round 2: Rebuttal ---
    rebuttal: dict[str, Any] | None = None
    debate_round: int = 0  # Tracks current round (max 3)

    # --- Round 3: Verdict ---
    forensic_result: dict[str, Any] | None = None
    conviction: dict[str, Any] | None = None

    # --- Verification ---
    bull_verified: bool = False
    bear_verified: bool = False
    rebuttal_verified: bool = False
    forensic_verified: bool = False
    all_verified: bool = False
    verification_result: dict[str, Any] | None = None

    # --- Final output ---
    final_decision: Literal["APPROVED", "REJECTED", "TRIAGE_FAILED"] | None = None
    error: str | None = None


# =============================================================================
# Instructor Client (structured output from OpenRouter)
# =============================================================================

def _get_instructor_client(tier: Literal["primary", "secondary", "triage"]) -> tuple[instructor.Instructor, str]:
    """
    Create an Instructor-patched client (routed through Azure OpenAI or OpenRouter).
    Instructor forces the LLM to output valid Pydantic models.
    """
    settings = get_settings()

    if settings.llm_provider == "azure_openai":
        deployment_map = {
            "primary": settings.azure_openai_primary_deployment,
            "secondary": settings.azure_openai_secondary_deployment,
            "triage": settings.azure_openai_triage_deployment,
        }
        model_or_deployment = deployment_map[tier]

        # Azure AI Foundry Project endpoint (OpenAI compatible)
        if "services.ai.azure.com" in settings.azure_openai_endpoint or settings.azure_openai_endpoint.rstrip("/").endswith("/v1"):
            client = OpenAI(
                api_key=settings.azure_openai_api_key,
                base_url=settings.azure_openai_endpoint,
            )
            return instructor.from_openai(client), model_or_deployment

        client = AzureOpenAI(
            api_key=settings.azure_openai_api_key,
            azure_endpoint=settings.azure_openai_endpoint,
            api_version=settings.azure_openai_api_version,
        )
        return instructor.from_openai(client), model_or_deployment

    tier_models = {
        "primary": settings.llm_primary_model,
        "secondary": settings.llm_secondary_model,
        "triage": settings.llm_triage_model,
    }

    client = OpenAI(
        api_key=settings.openrouter_api_key,
        base_url=settings.openrouter_base_url,
    )

    return instructor.from_openai(client), tier_models[tier]


logger = logging.getLogger(__name__)


def _call_agent(
    system_prompt: str,
    user_message: str,
    response_model: type[BaseModel],
    tier: Literal["primary", "secondary", "triage"] = "secondary",
    max_retries: int = 2,
    max_tokens: int = 2048,
) -> BaseModel:
    """
    Call an LLM agent via Instructor and return a validated Pydantic model.

    Implements automatic self-healing multi-tier fallback:
      1. Primary Azure model (Grok-4.6 / DeepSeek-V4-Pro)
      2. Secondary Azure model (DeepSeek-V4-Pro / Kimi-K2.7-Code)
      3. Tertiary Azure model (Kimi-K2.7-Code / Grok-4.6)
      4. OpenRouter gateway (last resort fallback)

    If a model hits rate limits or capacity constraints, it automatically
    cascades to the next model in the priority list.
    """
    settings = get_settings()

    # Determine candidate order based on tier
    if tier == "primary":
        azure_models = [
            settings.azure_openai_primary_deployment,     # grok-4.6
            settings.azure_openai_secondary_deployment,   # deepseek-v4-pro
            settings.azure_openai_tertiary_deployment,    # kimi-k2.7-code
        ]
        openrouter_model = settings.llm_primary_model
    elif tier == "secondary":
        azure_models = [
            settings.azure_openai_secondary_deployment,   # deepseek-v4-pro
            settings.azure_openai_tertiary_deployment,    # kimi-k2.7-code
            settings.azure_openai_primary_deployment,     # grok-4.6
        ]
        openrouter_model = settings.llm_secondary_model
    else:  # triage
        azure_models = [
            settings.azure_openai_triage_deployment,      # deepseek-v4-pro
            settings.azure_openai_primary_deployment,     # grok-4.6
            settings.azure_openai_tertiary_deployment,    # kimi-k2.7-code
        ]
        openrouter_model = settings.llm_triage_model

    candidates: list[tuple[Literal["azure", "openrouter"], str]] = []

    # Azure AI Foundry models (Preferred — burns $5k startup credits)
    if settings.azure_openai_api_key and settings.azure_openai_endpoint:
        for m in azure_models:
            if m:
                candidates.append(("azure", m))

    # OpenRouter fallback
    if settings.openrouter_api_key:
        candidates.append(("openrouter", openrouter_model))

    if settings.llm_provider == "openrouter":
        # Invert priority if openrouter explicitly selected
        candidates.reverse()

    if not candidates:
        raise RuntimeError("No LLM providers configured in .env (Azure and OpenRouter both missing)")

    errors: list[str] = []

    for provider, model_name in candidates:
        try:
            if provider == "azure":
                if "services.ai.azure.com" in settings.azure_openai_endpoint or settings.azure_openai_endpoint.rstrip("/").endswith("/v1"):
                    raw = OpenAI(
                        api_key=settings.azure_openai_api_key,
                        base_url=settings.azure_openai_endpoint,
                    )
                else:
                    raw = AzureOpenAI(
                        api_key=settings.azure_openai_api_key,
                        azure_endpoint=settings.azure_openai_endpoint,
                        api_version=settings.azure_openai_api_version,
                    )
                client = instructor.from_openai(raw)
                return client.chat.completions.create(
                    model=model_name,
                    response_model=response_model,
                    max_retries=max_retries,
                    temperature=0.0,
                    max_tokens=max_tokens,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                )
            else:
                raw = OpenAI(
                    api_key=settings.openrouter_api_key,
                    base_url=settings.openrouter_base_url,
                )
                client = instructor.from_openai(raw)
                return client.chat.completions.create(
                    model=model_name,
                    response_model=response_model,
                    max_retries=max_retries,
                    temperature=0.0,
                    max_tokens=max_tokens,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                    extra_headers={
                        "HTTP-Referer": "https://wealthcrucible.in",
                        "X-Title": "WealthCrucible",
                    },
                )
        except Exception as e:
            err_msg = f"{provider}:{model_name} -> {type(e).__name__}: {str(e)[:150]}"
            logger.warning("Agent execution on %s failed. Cascading to next fallback candidate... (%s)", model_name, err_msg)
            errors.append(err_msg)

    raise RuntimeError(f"All LLM agent providers and fallbacks exhausted: {'; '.join(errors)}")


# =============================================================================
# User Message Builders (inject quant data + transcript into prompts)
# =============================================================================

def _build_analyst_prompt(state: CommitteeState) -> str:
    """Build the user message for Growth/Bear analysts."""
    return (
        f"## Stock Under Analysis: {state.ticker}\n\n"
        f"### Pre-Computed Quantitative Data (GROUND TRUTH — do not recalculate):\n"
        f"```json\n{json.dumps(state.quant_data, indent=2)}\n```\n\n"
        f"### Earnings Call Transcript:\n"
        f"---\n{state.transcript_text}\n---\n\n"
        f"Analyze the above and provide your assessment."
    )


def _build_forensic_prompt(state: CommitteeState) -> str:
    """Build the user message for the Forensic Auditor (no quant data — text only)."""
    nlp_section = ""
    try:
        from src.nlp import TranscriptParser, DeceptionDetector
        if state.transcript_text and len(state.transcript_text.strip()) > 100:
            parser = TranscriptParser()
            parsed = parser.parse(state.ticker, state.transcript_text)
            detector = DeceptionDetector()
            nlp_rep = detector.analyze(parsed)
            nlp_section = (
                f"### Deterministic Forensic NLP Signals (GROUND TRUTH):\n"
                f"- Linguistic Deception Risk Score: {nlp_rep.deception_risk_score}/100\n"
                f"- Evasion Density in Q&A: {nlp_rep.evasion_density_per_1k:.2f} per 1k words ({nlp_rep.evasion_count} evasive phrases)\n"
                f"- Tone Divergence Delta: {nlp_rep.tone_divergence_delta:.2f} (Prepared remarks net sentiment vs Q&A)\n"
                f"- Superlative Density: {nlp_rep.superlative_density_per_1k:.2f} per 1k words\n"
                f"- Numeric Specificity Ratio: {nlp_rep.numeric_specificity_ratio:.1%}\n"
                f"- Evasive Excerpts: {nlp_rep.flagged_evasion_snippets[:3]}\n\n"
            )
    except Exception as e:
        logger.warning(f"[FORENSIC] Failed to compute NLP signals for {state.ticker}: {e}")

    return (
        f"## Company: {state.ticker}\n\n"
        f"### Quantitative Red Flag Check:\n"
        f"- Debt to Equity: {state.quant_data.get('debt_to_equity', 'N/A')}\n"
        f"- ROCE: {state.quant_data.get('roce_current', 'N/A')}\n\n"
        f"{nlp_section}"
        f"### Document to Audit:\n"
        f"---\n{state.transcript_text}\n---\n\n"
        f"Conduct your forensic analysis on the above text."
    )


def _build_judge_prompt(state: CommitteeState) -> str:
    """Build the user message for the Judge with all debate evidence."""
    rebuttal_block = ""
    if state.rebuttal:
        rebuttal_block = (
            f"### Growth Analyst Rebuttal (Round 2):\n"
            f"```json\n{json.dumps(state.rebuttal, indent=2)}\n```\n\n"
        )

    return (
        f"## Investment Committee Debate Summary for: {state.ticker}\n\n"
        f"### Quantitative Scores (GROUND TRUTH):\n"
        f"```json\n{json.dumps(state.quant_data, indent=2)}\n```\n\n"
        f"### Growth Analyst (Bull Case - Round 1):\n"
        f"```json\n{json.dumps(state.bull_case, indent=2)}\n```\n\n"
        f"### Credit & Risk Officer (Bear Case - Round 1):\n"
        f"```json\n{json.dumps(state.bear_case, indent=2)}\n```\n\n"
        f"{rebuttal_block}"
        f"### Forensic Auditor (Independent Assessment):\n"
        f"```json\n{json.dumps(state.forensic_result, indent=2)}\n```\n\n"
        f"Synthesize the above debate and provide your conviction score."
    )


# =============================================================================
# Graph Nodes (each node = one agent execution)
# =============================================================================

def triage_node(state: CommitteeState) -> dict:
    """Stage 1: Quick NLP triage (GPT-4o-mini). Pass/fail gate."""
    logger.info(f"[TRIAGE] Screening {state.ticker}...")

    user_msg = (
        f"## Stock: {state.ticker}\n\n"
        f"### Quantitative Scores:\n"
        f"```json\n{json.dumps(state.quant_data, indent=2)}\n```\n\n"
        f"### Recent Announcements:\n{state.announcement_summary or 'No recent announcements available.'}\n"
    )

    result = _call_agent(
        system_prompt=TRIAGE_SCREENER_SYSTEM,
        user_message=user_msg,
        response_model=TriageResult,
        tier="triage",
    )

    logger.info(f"[TRIAGE] {state.ticker}: pass={result.passes_nlp_screen}, "
                f"flags={result.red_flags_detected}, confidence={result.confidence}")

    return {
        "triage_result": result.model_dump(),
        "passes_triage": result.passes_nlp_screen,
    }


def bull_node(state: CommitteeState) -> dict:
    """Growth Analyst: finds the bull case (DeepSeek)."""
    logger.info(f"[BULL] Analyzing {state.ticker}...")

    result = _call_agent(
        system_prompt=GROWTH_ANALYST_SYSTEM,
        user_message=_build_analyst_prompt(state),
        response_model=BullCaseResult,
        tier="secondary",
    )

    logger.info(f"[BULL] {state.ticker}: confidence={result.confidence}, "
                f"revenue_accel={result.revenue_acceleration}")

    return {"bull_case": result.model_dump()}


def bear_node(state: CommitteeState) -> dict:
    """Credit & Risk Officer: destroys the bull case (DeepSeek)."""
    logger.info(f"[BEAR] Analyzing {state.ticker}...")

    result = _call_agent(
        system_prompt=RISK_OFFICER_SYSTEM,
        user_message=_build_analyst_prompt(state),
        response_model=BearCaseResult,
        tier="secondary",
    )

    logger.info(f"[BEAR] {state.ticker}: confidence={result.confidence}, "
                f"debt_risk={result.debt_maturity_risk}")

    return {"bear_case": result.model_dump(), "debate_round": 1}


def rebuttal_node(state: CommitteeState) -> dict:
    """Round 2: Bull analyst responds to Bear's objections (DeepSeek)."""
    logger.info(f"[REBUTTAL] Bull responding to Bear for {state.ticker}...")

    user_msg = (
        f"## Stock Under Analysis: {state.ticker}\n\n"
        f"### Your Original Bull Case:\n"
        f"```json\n{json.dumps(state.bull_case, indent=2)}\n```\n\n"
        f"### The Bear Case Against You:\n"
        f"```json\n{json.dumps(state.bear_case, indent=2)}\n```\n\n"
        f"### Original Transcript (for quote verification):\n"
        f"---\n{state.transcript_text}\n---\n\n"
        f"Respond to the bear case. Concede legitimate points. Counter weak ones."
    )

    result = _call_agent(
        system_prompt=BULL_REBUTTAL_SYSTEM,
        user_message=user_msg,
        response_model=RebuttalResult,
        tier="secondary",
    )

    logger.info(f"[REBUTTAL] {state.ticker}: revised_confidence={result.revised_confidence}, "
                f"conceded={len(result.concedes_bear_points)}, "
                f"countered={len(result.counter_arguments)}")

    return {"rebuttal": result.model_dump(), "debate_round": 2}


def forensic_node(state: CommitteeState) -> dict:
    """Forensic Auditor: isolated fraud detection (DeepSeek + few-shot)."""
    logger.info(f"[FORENSIC] Auditing {state.ticker}...")

    result = _call_agent(
        system_prompt=FORENSIC_AUDITOR_SYSTEM,
        user_message=_build_forensic_prompt(state),
        response_model=ForensicAuditResult,
        tier="secondary",
    )

    logger.info(f"[FORENSIC] {state.ticker}: severity={result.risk_severity}, "
                f"labels={result.deception_labels}")

    return {"forensic_result": result.model_dump(), "debate_round": 3}


def judge_node(state: CommitteeState) -> dict:
    """Portfolio Manager / Judge: final conviction scoring (Claude)."""
    logger.info(f"[JUDGE] Deliberating on {state.ticker}...")

    result = _call_agent(
        system_prompt=PORTFOLIO_JUDGE_SYSTEM,
        user_message=_build_judge_prompt(state),
        response_model=ConvictionScore,
        tier="primary",
    )

    logger.info(f"[JUDGE] {state.ticker}: conviction={result.conviction}, "
                f"basket={result.target_basket}")

    return {"conviction": result.model_dump()}


def verification_node(state: CommitteeState) -> dict:
    """
    Verification Agent: cross-check all quotes against source text.
    Uses Python string matching first (free), then LLM only if ambiguous.
    """
    logger.info(f"[VERIFY] Checking quotes for {state.ticker}...")

    source_text = state.transcript_text
    failed_agents = []

    # Verify bull case quotes
    if state.bull_case:
        bull_obj = BullCaseResult(**state.bull_case)
        bull_check = verify_agent_output(bull_obj, source_text)
        bull_ok = bull_check.all_quotes_verified
        if not bull_ok:
            failed_agents.append(f"BULL: {[q.quote[:50] for q in bull_check.failed_quotes]}")
    else:
        bull_ok = True

    # Verify bear case quotes
    if state.bear_case:
        bear_obj = BearCaseResult(**state.bear_case)
        bear_check = verify_agent_output(bear_obj, source_text)
        bear_ok = bear_check.all_quotes_verified
        if not bear_ok:
            failed_agents.append(f"BEAR: {[q.quote[:50] for q in bear_check.failed_quotes]}")
    else:
        bear_ok = True

    # Verify rebuttal quotes
    if state.rebuttal:
        rebuttal_obj = RebuttalResult(**state.rebuttal)
        rebuttal_check = verify_agent_output(rebuttal_obj, source_text)
        rebuttal_ok = rebuttal_check.all_quotes_verified
        if not rebuttal_ok:
            failed_agents.append(f"REBUTTAL: {[q.quote[:50] for q in rebuttal_check.failed_quotes]}")
    else:
        rebuttal_ok = True

    # Verify forensic quotes
    if state.forensic_result:
        forensic_obj = ForensicAuditResult(**state.forensic_result)
        forensic_check = verify_agent_output(forensic_obj, source_text)
        forensic_ok = forensic_check.all_quotes_verified
        if not forensic_ok:
            failed_agents.append(f"FORENSIC: {[q.quote[:50] for q in forensic_check.failed_quotes]}")
    else:
        forensic_ok = True

    all_ok = bull_ok and bear_ok and rebuttal_ok and forensic_ok

    logger.info(f"[VERIFY] {state.ticker}: all_verified={all_ok}, "
                f"failures={failed_agents}")

    return {
        "bull_verified": bull_ok,
        "bear_verified": bear_ok,
        "rebuttal_verified": rebuttal_ok,
        "forensic_verified": forensic_ok,
        "all_verified": all_ok,
        "verification_result": {
            "all_quotes_verified": all_ok,
            "failed_agents": failed_agents,
        },
        "final_decision": "APPROVED" if all_ok else "REJECTED",
    }


# =============================================================================
# Routing Logic
# =============================================================================

def after_triage(state: CommitteeState) -> str:
    """Route after triage: proceed to debate or reject."""
    if state.passes_triage:
        return "debate"
    return "reject"


def after_verification(state: CommitteeState) -> str:
    """Route after verification: approve or reject."""
    if state.all_verified:
        return "approved"
    return "rejected"


# =============================================================================
# Build the LangGraph State Machine
# =============================================================================

def build_committee_graph() -> StateGraph:
    """
    Construct the Investment Committee state machine.

    Returns a compiled LangGraph that can be invoked with:
        result = graph.invoke(initial_state)
    """
    graph = StateGraph(CommitteeState)

    # Add nodes
    graph.add_node("triage", triage_node)
    graph.add_node("bull_analyst", bull_node)
    graph.add_node("bear_analyst", bear_node)
    graph.add_node("forensic_auditor", forensic_node)
    graph.add_node("judge", judge_node)
    graph.add_node("verification", verification_node)

    # Set entry point
    graph.set_entry_point("triage")

    # Triage → either debate or reject
    graph.add_conditional_edges(
        "triage",
        after_triage,
        {
            "debate": "bull_analyst",  # Passes → start debate
            "reject": END,             # Fails → stop
        },
    )

    # 3-Round Debate Structure (hardcoded, no infinite loops):
    #   Round 1: Bull Thesis + Bear Thesis (independent, sequential)
    #   Round 2: Bull Rebuttal (sees Bear's objections)
    #   Round 3: Forensic (isolated) + Judge Verdict
    graph.add_node("rebuttal", rebuttal_node)

    # Round 1: Thesis
    graph.add_edge("bull_analyst", "bear_analyst")

    # Round 2: Rebuttal (Bull responds to Bear)
    graph.add_edge("bear_analyst", "rebuttal")

    # Round 3: Forensic (isolated) + Judge Verdict
    graph.add_edge("rebuttal", "forensic_auditor")
    graph.add_edge("forensic_auditor", "judge")

    # Post-verdict: Quote Verification
    graph.add_edge("judge", "verification")

    # Terminal
    graph.add_edge("verification", END)

    return graph.compile()


# =============================================================================
# High-Level API
# =============================================================================

def analyze_stock(
    ticker: str,
    quant_data: dict[str, Any],
    transcript_text: str,
    announcement_summary: str = "",
    skip_triage: bool = False,
) -> CommitteeState:
    """
    Run the full Investment Committee analysis on a single stock.

    Parameters
    ----------
    ticker : str
        Stock symbol (e.g., "TCS", "RELIANCE").
    quant_data : dict
        Pre-computed factor scores from the quant engine.
        AI receives this as GROUND TRUTH — it does not recalculate.
    transcript_text : str
        Raw earnings call transcript text.
    announcement_summary : str
        Brief summary of recent corporate announcements (for triage).
    skip_triage : bool
        If True, skip the triage gate and go straight to full debate.

    Returns
    -------
    CommitteeState
        Full state with all agent outputs, conviction score, and verification result.
    """
    logger.info(f"{'='*60}")
    logger.info(f"INVESTMENT COMMITTEE SESSION: {ticker}")
    logger.info(f"{'='*60}")

    graph = build_committee_graph()

    initial_state = CommitteeState(
        ticker=ticker,
        quant_data=quant_data,
        transcript_text=transcript_text,
        announcement_summary=announcement_summary,
        passes_triage=skip_triage,  # If skip_triage=True, bypass triage
    )

    result = graph.invoke(initial_state)

    # LangGraph returns a dict; convert back to our state model
    if isinstance(result, dict):
        final_state = CommitteeState(**result)
    else:
        final_state = result

    logger.info(f"[RESULT] {ticker}: decision={final_state.final_decision}, "
                f"conviction={final_state.conviction}")
    logger.info(f"{'='*60}")

    return final_state
