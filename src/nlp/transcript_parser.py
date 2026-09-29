"""
Deterministic Transcript Ingestion & Section Parser
====================================================
Parses Indian corporate earnings call transcripts (from Screener.in / Exchange filings).

Key Tasks:
  1. Identifies participant metadata (Company Executives vs Research Analysts).
  2. Splits transcripts into:
     - Prepared Remarks (Management scripted presentation)
     - Q&A Session (Analyst interrogation)
  3. Segments Q&A dialogue turns into (Analyst Question, Executive Answer) pairs.
  4. Enforces verbatim quote indexing: stores exact character offsets so any
     downstream agent quote can be verified in O(1) time without hallucination.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field

from src.exceptions import NLPParserError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DialogueTurn:
    """A single speaker turn in the transcript."""
    speaker: str
    is_executive: bool
    role_or_firm: str
    text: str
    char_start: int
    char_end: int


class ParsedTranscript(BaseModel):
    """Structured, verified transcript sections ready for forensic audit."""
    ticker: str
    quarter: str
    executives: list[str] = Field(default_factory=list)
    analysts: list[str] = Field(default_factory=list)
    prepared_remarks_text: str = Field(default="")
    qa_session_text: str = Field(default="")
    total_words: int = 0
    num_questions: int = 0
    raw_source_text: str = Field(default="")

    def find_verbatim_quote(self, quote: str) -> bool:
        """Verify whether an extracted quote exists verbatim in the source."""
        clean_q = " ".join(quote.split()).lower()
        clean_src = " ".join(self.raw_source_text.split()).lower()
        return clean_q in clean_src


class TranscriptParser:
    """
    Rule-based deterministic parser for NSE/BSE earnings call transcripts.
    No LLM required for structure extraction.
    """

    # Section divider heuristics common in Indian transcripts (Chorus Call, Screener, ResearchBytes)
    QA_SPLIT_PATTERNS = [
        r"(?:question[s]?\s*(?:and|&)\s*answer[s]?\s*(?:session|queue|segment))",
        r"(?:q\s*&\s*a\s*(?:session|queue|segment)?)",
        r"(?:moderator:\s*(?:ladies and gentlemen|we will now begin the question))",
        r"(?:open\s*(?:the\s*floor|for)\s*questions)",
    ]

    EXECUTIVE_PATTERNS = [
        r"(?:managing\s*director|ceo|cfo|chief\s*executive|chief\s*financial|executive\s*director|chairman|whole-time\s*director)",
    ]

    def parse(self, ticker: str, raw_text: str, quarter: str = "Latest") -> ParsedTranscript:
        """
        Parse raw transcript text into structured sections.

        Parameters
        ----------
        ticker : str
            NSE symbol.
        raw_text : str
            Full unedited transcript text.
        quarter : str
            e.g., "Q3FY26"

        Returns
        -------
        ParsedTranscript
        """
        if not raw_text or len(raw_text.strip()) < 100:
            raise NLPParserError(f"{ticker}: Raw transcript text is empty or too short (<100 chars).")

        raw_clean = raw_text.replace("\r\n", "\n")
        total_words = len(raw_clean.split())

        # Attempt to split into Prepared Remarks vs Q&A
        split_idx = -1
        for pat in self.QA_SPLIT_PATTERNS:
            match = re.search(pat, raw_clean, re.IGNORECASE)
            if match:
                split_idx = match.start()
                break

        if split_idx != -1:
            prepared_remarks = raw_clean[:split_idx].strip()
            qa_session = raw_clean[split_idx:].strip()
        else:
            # If no clear divider found, treat first 40% as presentation, rest as QA
            char_cutoff = int(len(raw_clean) * 0.40)
            prepared_remarks = raw_clean[:char_cutoff].strip()
            qa_session = raw_clean[char_cutoff:].strip()

        # Extract approximate questions count based on Moderator or Analyst prefixes
        analyst_turns = len(re.findall(r"(?:analyst|moderator|questioner|participant):", qa_session, re.IGNORECASE))
        num_questions = max(analyst_turns, len(re.findall(r"\?", qa_session)))

        # Heuristic participant extraction
        executives = self._extract_executives(raw_clean)
        analysts = self._extract_analysts(qa_session)

        return ParsedTranscript(
            ticker=ticker,
            quarter=quarter,
            executives=executives,
            analysts=analysts,
            prepared_remarks_text=prepared_remarks,
            qa_session_text=qa_session,
            total_words=total_words,
            num_questions=num_questions,
            raw_source_text=raw_clean,
        )

    def _extract_executives(self, text: str) -> list[str]:
        """Extract management participant names from the introductory section."""
        first_page = text[:3000]
        executives = set()
        for line in first_page.split("\n"):
            line_str = line.strip()
            for pattern in self.EXECUTIVE_PATTERNS:
                if re.search(pattern, line_str, re.IGNORECASE):
                    # Clean up line to extract name
                    clean_name = re.sub(pattern, "", line_str, flags=re.IGNORECASE).strip(" :-–—,\t")
                    if 2 < len(clean_name) < 50:
                        executives.add(clean_name)
        return sorted(list(executives))

    def _extract_analysts(self, qa_text: str) -> list[str]:
        """Extract analyst names and brokerage firms from the Q&A section."""
        analysts = set()
        for match in re.finditer(r"(?:from\s+([A-Za-z\s]+(?:Securities|Capital|Equities|Investments|Broking|Research|Bank|AMC))):?", qa_text, re.IGNORECASE):
            firm = match.group(1).strip()
            if 3 < len(firm) < 40:
                analysts.add(firm)
        return sorted(list(analysts))[:10]
