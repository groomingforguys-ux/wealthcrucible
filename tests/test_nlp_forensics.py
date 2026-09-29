"""
Unit tests for deterministic transcript parser and deception detector.
======================================================================
"""

import pytest
from src.nlp.transcript_parser import TranscriptParser
from src.nlp.deception_detector import DeceptionDetector


SAMPLE_TRANSCRIPT = """
Tata Consultancy Services Limited
Q3 FY26 Earnings Conference Call
January 15, 2026

Management Participants:
K. Krithivasan - Chief Executive Officer and Managing Director
Samir Seksaria - Chief Financial Officer

Prepared Remarks:
Good afternoon everyone. We are pleased to report a resilient quarter with robust growth.
Our revenue for the quarter stood at Rs 65,000 crore, representing a year-on-year expansion of 6.2%.
Operating margins expanded by 40 basis points to 25.1%. We saw solid deal wins across BFSI and Healthcare.
Our order book remains healthy at $10.2 billion. We are confident in our execution capabilities.

Questions and Answers Session:
Moderator: We will now begin the question and answer session. The first question is from Amit Chandra of HDFC Securities.
Amit Chandra: Could you give us more color on the discretionary tech spend in North America?
K. Krithivasan: As you know, the macro environment has uncertainty, but our clients are investing in cloud and AI. We saw 14 large deal signings this quarter.
Amit Chandra: What about operating margin guidance for Q4?
Samir Seksaria: We expect margins to remain in the 26% to 28% aspirational band supported by operational efficiencies.
"""

EVASIVE_TRANSCRIPT = """
Shady Corp Ltd
Q3 FY26 Earnings Conference Call

Prepared Remarks:
We had an extraordinary, unprecedented, tremendous, best-in-class, stellar quarter with stupendous milestones!
The opportunities are immense and phenomenally expansive across all horizons.

Questions and Answers Session:
Moderator: First question from Analyst.
Analyst: Sir, why did free cash flow decline by 80% while debt increased?
Executive: As you are well aware, there is lumpiness in the business and seasonal factors. It is too early to tell how the contracts will settle.
Analyst: Can you give the exact EBITDA margin for this division?
Executive: We do not give specific guidance on individual divisions. Market dynamics are volatile and we will wait and watch how it goes.
"""


def test_transcript_parsing():
    parser = TranscriptParser()
    parsed = parser.parse("TCS", SAMPLE_TRANSCRIPT, "Q3FY26")

    assert parsed.ticker == "TCS"
    assert "Rs 65,000 crore" in parsed.prepared_remarks_text
    assert "Amit Chandra" in parsed.qa_session_text
    assert parsed.find_verbatim_quote("order book remains healthy at $10.2 billion") is True
    assert parsed.find_verbatim_quote("completely made up fake text") is False


def test_deception_detector_clean_vs_evasive():
    parser = TranscriptParser()
    detector = DeceptionDetector()

    clean_parsed = parser.parse("TCS", SAMPLE_TRANSCRIPT)
    clean_report = detector.analyze(clean_parsed)

    evasive_parsed = parser.parse("SHADY", EVASIVE_TRANSCRIPT)
    evasive_report = detector.analyze(evasive_parsed)

    # Clean transcript should have low deception score
    assert clean_report.deception_risk_score < 40
    assert clean_report.evasion_count <= 1

    # Evasive transcript should have high deception score
    assert evasive_report.deception_risk_score > 60
    assert evasive_report.evasion_count >= 2
    assert evasive_report.superlative_count >= 4
    assert len(evasive_report.flagged_evasion_snippets) >= 2
