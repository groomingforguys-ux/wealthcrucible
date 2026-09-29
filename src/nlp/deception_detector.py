"""
Linguistic Deception & Forensic NLP Marker Detector
===================================================
Deterministic calculation of cognitive deception markers in earnings call transcripts.
Adheres strictly to the Zero-Math Invariant:
  All linguistic counts, ratios, tone divergence metrics, and evasion scores
  are calculated deterministically in Python using vectorized string operations
  and regex patterns.

Outputs an immutable ForensicNLPScore that feeds directly into the
Forensic Auditor agent as empirical evidence.
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field

from src.nlp.transcript_parser import ParsedTranscript

logger = logging.getLogger(__name__)


# =============================================================================
# Forensic Lexicons (tailored for Indian Corporate Earnings Calls)
# =============================================================================

# Phrases used by executives to avoid giving direct operational or margin guidance
EVASION_PHRASES = [
    r"too early to (?:call|say|tell|predict|comment)",
    r"as you (?:are|all) aware",
    r"do not give (?:quarterly|forward-looking|specific) guidance",
    r"lumpiness in (?:the\s+)?(?:business|revenue|orders|execution)",
    r"nature of (?:this|the) (?:industry|contract|project)",
    r"seasonal (?:factors|nature|impact|variation)",
    r"market (?:dynamics|headwinds|uncertainty|volatility)",
    r"wait and watch",
    r"we will see how it goes",
    r"broadly in line with what we thought",
    r"let us not jump to conclusions",
]

# Unbacked superlatives indicating promotional or hyperbolic management tone
SUPERLATIVE_WORDS = [
    "unprecedented", "tremendous", "phenomenal", "record-breaking",
    "stupendous", "world-class", "best-in-class", "immense",
    "spectacular", "exponential", "extraordinary", "unmatched",
    "stellar", "miraculous", "flawless",
]

# Hedging words indicating lack of conviction or obfuscation
HEDGE_WORDS = [
    "maybe", "perhaps", "somewhat", "conceivably", "presumably",
    "supposedly", "hopefully", "roughly", "approximate",
    "more or less", "to some extent", "in some ways",
]

# Positive sentiment dictionary
POSITIVE_WORDS = [
    "growth", "expand", "profit", "gain", "strong", "robust", "healthy",
    "solid", "outperform", "momentum", "opportunity", "cash", "dividend",
    "efficient", "upside", "win", "milestone", "accelerate", "improve",
]

# Negative sentiment dictionary
NEGATIVE_WORDS = [
    "loss", "decline", "drop", "pressure", "headwind", "delay", "challenge",
    "adversity", "impairment", "write-off", "litigation", "default",
    "dispute", "deterioration", "slowdown", "contraction", "drag",
    "inflationary", "compression", "weakness",
]


class ForensicNLPReport(BaseModel):
    """Deterministic forensic NLP evaluation of transcript text."""
    ticker: str
    deception_risk_score: int = Field(
        ge=0, le=100,
        description="0-100 risk score (100 = extreme deception/obfuscation risk)."
    )
    evasion_count: int = Field(
        description="Number of evasive phrases detected in Q&A session."
    )
    evasion_density_per_1k: float = Field(
        description="Evasive statements per 1,000 words in Q&A."
    )
    superlative_count: int = Field(
        description="Count of promotional superlatives used."
    )
    superlative_density_per_1k: float
    tone_divergence_delta: float = Field(
        description="Sentiment shift: (Prepared Remarks Net Tone) - (Q&A Net Tone). High positive value means scripted optimism masking unscripted distress."
    )
    numeric_specificity_ratio: float = Field(
        description="Proportion of sentences containing verifiable numerical data."
    )
    distancing_pronoun_ratio: float = Field(
        description="Ratio of passive/distancing pronouns to direct first-person pronouns."
    )
    flagged_evasion_snippets: list[str] = Field(
        default_factory=list,
        description="Exact evasive excerpts found in the transcript."
    )


class DeceptionDetector:
    """
    Deterministic rule-based analyzer for corporate deception and obfuscation.
    """

    def analyze(self, transcript: ParsedTranscript) -> ForensicNLPReport:
        """
        Analyze a parsed transcript for forensic deception markers.
        """
        qa_text = transcript.qa_session_text
        remarks_text = transcript.prepared_remarks_text
        full_text = transcript.raw_source_text

        # ── 1. Evasion Detection in Q&A ───────────────────────────
        evasion_matches: list[str] = []
        for pat in EVASION_PHRASES:
            for m in re.finditer(pat, qa_text, re.IGNORECASE):
                # Grab a snippet of 15 words around the evasion phrase
                start = max(0, m.start() - 60)
                end = min(len(qa_text), m.end() + 60)
                snippet = "..." + qa_text[start:end].replace("\n", " ").strip() + "..."
                evasion_matches.append(snippet)

        evasion_count = len(evasion_matches)
        qa_words = max(len(qa_text.split()), 1)
        evasion_density = (evasion_count / qa_words) * 1000.0

        # ── 2. Superlatives & Promotion ───────────────────────────
        superlative_count = 0
        for word in SUPERLATIVE_WORDS:
            superlative_count += len(re.findall(rf"\b{word}\b", full_text, re.IGNORECASE))
        total_words = max(len(full_text.split()), 1)
        superlative_density = (superlative_count / total_words) * 1000.0

        # ── 3. Tone Divergence (Prepared Remarks vs Q&A) ──────────
        remarks_words = max(len(remarks_text.split()), 1)

        pos_remarks = sum(len(re.findall(rf"\b{w}\b", remarks_text, re.IGNORECASE)) for w in POSITIVE_WORDS)
        neg_remarks = sum(len(re.findall(rf"\b{w}\b", remarks_text, re.IGNORECASE)) for w in NEGATIVE_WORDS)
        net_tone_remarks = (pos_remarks - neg_remarks) / remarks_words * 100.0

        pos_qa = sum(len(re.findall(rf"\b{w}\b", qa_text, re.IGNORECASE)) for w in POSITIVE_WORDS)
        neg_qa = sum(len(re.findall(rf"\b{w}\b", qa_text, re.IGNORECASE)) for w in NEGATIVE_WORDS)
        net_tone_qa = (pos_qa - neg_qa) / qa_words * 100.0

        # Tone Divergence: If remarks are much more positive than Q&A
        tone_divergence = net_tone_remarks - net_tone_qa

        # ── 4. Numeric Specificity Ratio ──────────────────────────
        sentences = [s.strip() for s in re.split(r"[.!?]", qa_text) if len(s.strip()) > 15]
        total_sentences = max(len(sentences), 1)
        numeric_sentences = sum(1 for s in sentences if re.search(r"\b\d+(?:\.\d+)?%?|\bcrore|\blakh|\bmillion|\bbillion", s, re.IGNORECASE))
        numeric_ratio = numeric_sentences / total_sentences

        # ── 5. Distancing Pronoun Ratio ───────────────────────────
        # "we", "our", "I" vs "the company", "the management"
        direct_pronouns = len(re.findall(r"\b(?:we|our|ours|I|my)\b", qa_text, re.IGNORECASE))
        distancing = len(re.findall(r"\b(?:the company|the management|the business|the board)\b", qa_text, re.IGNORECASE))
        pronoun_ratio = (distancing / max(direct_pronouns, 1))

        # ── 6. Composite Deception Score (0-100) ──────────────────
        deception_score = 0  # Clean baseline

        # Evasion penalties
        if evasion_density > 2.0:
            deception_score += 35
        elif evasion_density > 1.0:
            deception_score += 15

        # Tone divergence penalty (scripted euphoria vs unscripted defense)
        # Apply when both sections have meaningful length (>100 words)
        if remarks_words > 100 and qa_words > 100:
            if tone_divergence > 1.5:
                deception_score += 25
            elif tone_divergence > 0.8:
                deception_score += 12
        elif tone_divergence > 5.0:
            deception_score += 15

        # Superlative spam penalty
        if superlative_density > 3.0:
            deception_score += 15
        elif superlative_density > 1.5:
            deception_score += 8

        # Vague non-numeric answers penalty
        if numeric_ratio < 0.20:
            deception_score += 15
        elif numeric_ratio < 0.35:
            deception_score += 5

        # Distancing language penalty
        if pronoun_ratio > 0.40:
            deception_score += 10

        deception_score = max(0, min(100, deception_score))

        return ForensicNLPReport(
            ticker=transcript.ticker,
            deception_risk_score=deception_score,
            evasion_count=evasion_count,
            evasion_density_per_1k=round(evasion_density, 3),
            superlative_count=superlative_count,
            superlative_density_per_1k=round(superlative_density, 3),
            tone_divergence_delta=round(tone_divergence, 3),
            numeric_specificity_ratio=round(numeric_ratio, 3),
            distancing_pronoun_ratio=round(pronoun_ratio, 3),
            flagged_evasion_snippets=evasion_matches[:5],
        )
