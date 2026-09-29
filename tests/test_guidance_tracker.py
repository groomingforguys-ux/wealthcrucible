"""
Unit Tests for CEO Guidance vs Reality Forensic Engine
"""

from __future__ import annotations

import pytest
from src.nlp.guidance_tracker import (
    CeoCredibilityDossier,
    GuidanceCategory,
    GuidanceStatus,
    GuidanceTrackerEngine,
    QuarterlyGuidanceRecord,
)


def test_guidance_evaluation_beat_and_miss():
    """Verify deterministic comparison of promised vs audited results."""
    engine = GuidanceTrackerEngine()

    # Case 1: Conservative compounder beating guidance
    g_beat = QuarterlyGuidanceRecord(
        ticker="TCS",
        quarter="Q1_FY24",
        call_date="2023-07-12",
        executive_name="CEO",
        guidance_category=GuidanceCategory.OPERATING_MARGIN,
        promised_metric_pct=24.0,
        verbatim_quote="We aim to maintain margins around 24 percent.",
        evasion_density_score=0.10,
    )
    outcome_beat = engine.evaluate_guidance_event(g_beat, audited_actual_pct=25.5)
    assert outcome_beat.status == GuidanceStatus.BEAT
    assert outcome_beat.guidance_gap_pct == 1.5

    # Case 2: Distressed firm severe miss
    g_miss = QuarterlyGuidanceRecord(
        ticker="YESBANK",
        quarter="Q2_FY19",
        call_date="2018-10-26",
        executive_name="MD & CEO",
        guidance_category=GuidanceCategory.OPERATING_MARGIN,
        promised_metric_pct=28.0,
        verbatim_quote="Asset quality remains stable and pristine.",
        evasion_density_score=0.65,
    )
    outcome_miss = engine.evaluate_guidance_event(g_miss, audited_actual_pct=18.0)
    assert outcome_miss.status == GuidanceStatus.SEVERE_MISS
    assert outcome_miss.guidance_gap_pct == -10.0


def test_ceo_credibility_dossier_synthesis():
    """Verify credibility dossier and automatic risk penalty haircut."""
    engine = GuidanceTrackerEngine()

    events = [
        (
            QuarterlyGuidanceRecord(
                ticker="TCS",
                quarter=f"Q{i}_FY23",
                call_date="2023-01-10",
                executive_name="CEO",
                guidance_category=GuidanceCategory.REVENUE_GROWTH,
                promised_metric_pct=10.0,
                verbatim_quote="Growth will be in double digits.",
                evasion_density_score=0.05,
            ),
            11.5,  # Beat
        )
        for i in range(1, 5)
    ]

    dossier = engine.synthesize_credibility_dossier("TCS", events)
    assert dossier.ticker == "TCS"
    assert dossier.analyzed_quarters_count == 4
    assert dossier.guidance_beat_count == 4
    assert dossier.historical_credibility_score >= 0.80
    assert dossier.risk_discount_penalty_pct == 0.0
    assert dossier.historical_pre_crash_pattern == "CONSERVATIVE_COMPOUNDER_BEAT_AND_RAISE"
