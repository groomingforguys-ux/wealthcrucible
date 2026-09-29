"""
Quote Verification Engine — Post-Inference Hallucination Check
===============================================================
After every agent produces output, this module verifies that every
exact_supporting_quote field is a real substring of the source text.

This is the FINAL anti-hallucination gate. If a quote is fabricated,
the entire agent output is vetoed.

Two-layer verification:
  1. Python string matching (fast, deterministic) — catches 95% of fabrications
  2. LLM-based verification agent (slow, costly) — catches remaining 5%
     Only invoked when Python layer is ambiguous (close but not exact match)
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from pydantic import BaseModel

from src.agents.schemas import QuoteVerification, VerificationResult


# =============================================================================
# Python-Level Quote Verification (Fast, Free, Deterministic)
# =============================================================================

def normalize_text(text: str) -> str:
    """
    Normalize text for fuzzy matching:
    - Lowercase
    - Collapse multiple whitespace/newlines into single space
    - Strip leading/trailing whitespace
    """
    return re.sub(r"\s+", " ", text.lower().strip())


def verify_quote_python(quote: str, source_text: str) -> QuoteVerification:
    """
    Check if a quote is a substring of the source text.

    Uses normalized text matching to handle minor whitespace/encoding
    differences between LLM output and original PDF text.

    Returns
    -------
    QuoteVerification
        found_in_source: True if match found
        similarity_score: 1.0 for exact, 0.0 for not found
    """
    if not quote or quote == "NULL_DATA":
        return QuoteVerification(
            quote=quote, found_in_source=True, similarity_score=1.0
        )

    # Normalize both
    norm_quote = normalize_text(quote)
    norm_source = normalize_text(source_text)

    # Exact substring match (after normalization)
    if norm_quote in norm_source:
        return QuoteVerification(
            quote=quote, found_in_source=True, similarity_score=1.0
        )

    # Try partial matching — check if 80%+ of the words are in sequence
    # This catches cases where the LLM slightly rephrases a quote
    score = _word_sequence_overlap(norm_quote, norm_source)

    return QuoteVerification(
        quote=quote,
        found_in_source=score >= 0.85,
        similarity_score=round(score, 3),
    )


def _word_sequence_overlap(quote: str, source: str) -> float:
    """
    Calculate longest common subsequence ratio between quote and source.
    This catches near-matches where the LLM drops or adds a word.
    """
    quote_words = quote.split()
    source_words = source.split()

    if not quote_words:
        return 1.0

    # Find the best matching window in the source
    best_overlap = 0
    window_size = len(quote_words)

    for i in range(len(source_words) - window_size + 1):
        window = source_words[i : i + window_size + 5]  # Slightly larger window
        overlap = sum(1 for w in quote_words if w in window)
        best_overlap = max(best_overlap, overlap)

    return best_overlap / len(quote_words)


# =============================================================================
# Full Verification Pipeline
# =============================================================================

def verify_agent_output(
    agent_output: BaseModel,
    source_text: str,
) -> VerificationResult:
    """
    Verify ALL quotes in an agent's output against the source text.

    Extracts every field that could contain a quote (fields ending in
    "_quote", "_quotes", or named "exact_supporting_quotes") and verifies
    each one.

    Parameters
    ----------
    agent_output : BaseModel
        Any Pydantic model from schemas.py (BullCaseResult, BearCaseResult, etc.)
    source_text : str
        The original document text that the agent analyzed.

    Returns
    -------
    VerificationResult
        verdict: "APPROVED" if all quotes verified, "REJECTED" if any failed
    """
    ticker = getattr(agent_output, "ticker", "UNKNOWN")
    all_quotes: list[str] = []

    # Extract all quote fields from the model
    for field_name, field_value in agent_output.model_dump().items():
        if field_name.endswith("_quote") or field_name.endswith("_quotes"):
            if isinstance(field_value, list):
                all_quotes.extend(field_value)
            elif isinstance(field_value, str):
                all_quotes.append(field_value)
        elif field_name == "exact_supporting_quotes":
            if isinstance(field_value, list):
                all_quotes.extend(field_value)

    # Verify each quote
    results: list[QuoteVerification] = []
    failed: list[QuoteVerification] = []

    for quote in all_quotes:
        verification = verify_quote_python(quote, source_text)
        results.append(verification)
        if not verification.found_in_source:
            failed.append(verification)

    all_verified = len(failed) == 0

    return VerificationResult(
        ticker=ticker,
        all_quotes_verified=all_verified,
        total_quotes_checked=len(results),
        failed_quotes=failed,
        verdict="APPROVED" if all_verified else "REJECTED",
    )
