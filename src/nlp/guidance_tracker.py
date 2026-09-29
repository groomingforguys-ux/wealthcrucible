"""
CEO Earnings Guidance vs Reality Engine (Forensic NLP Track Record)
===================================================================
Tracks multi-year CEO guidance from earnings calls, correlates it with
audited quarterly financial reports, and evaluates actual subsequent stock
performance (90-day and 180-day drawdowns).

Zero-Math Invariant:
  All guidance gaps, realized margins, historical return correlations, and
  credibility penalties are computed deterministically in Python/Polars.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
from pydantic import BaseModel, Field

logger = logging.getLogger("GuidanceTracker")

HISTORICAL_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "historical"
STOCKS_DIR = HISTORICAL_DIR / "stocks"


class GuidanceCategory(str, Enum):
    REVENUE_GROWTH = "REVENUE_GROWTH"
    OPERATING_MARGIN = "OPERATING_MARGIN"
    ORDER_BOOK_TCV = "ORDER_BOOK_TCV"
    DEBT_REDUCTION = "DEBT_REDUCTION"
    CAPEX_EXPANSION = "CAPEX_EXPANSION"


class GuidanceStatus(str, Enum):
    BEAT = "BEAT"                  # Exceeded CEO promised target
    MET = "MET"                    # Delivered within ±100 bps of target
    MISSED = "MISSED"              # Failed to deliver promised target
    SEVERE_MISS = "SEVERE_MISS"    # Collapsed >300 bps below promise


class QuarterlyGuidanceRecord(BaseModel):
    """Extracted CEO promise from a specific earnings conference call."""
    ticker: str
    quarter: str
    call_date: str
    executive_name: str
    guidance_category: GuidanceCategory
    promised_metric_pct: float
    verbatim_quote: str
    evasion_density_score: float = Field(ge=0.0, le=1.0)
    superlative_count: int = 0


class RealizedOutcomeRecord(BaseModel):
    """Actual audited numbers and market reaction 90-180 days later."""
    ticker: str
    target_quarter: str
    audited_metric_pct: float
    guidance_gap_pct: float             # Actual - Promised
    status: GuidanceStatus
    stock_return_90d_pct: float         # Subsequent 90-day return
    stock_return_180d_pct: float        # Subsequent 180-day return
    max_drawdown_subsequent_pct: float  # Max pain experienced by investors


class CeoCredibilityDossier(BaseModel):
    """Multi-year management credibility score for risk management."""
    ticker: str
    analyzed_quarters_count: int
    guidance_beat_count: int
    guidance_met_count: int
    guidance_miss_count: int
    historical_credibility_score: float  # 0.0 to 1.0 (Higher = pristine credibility)
    average_guidance_gap_pct: float
    overpromising_risk_flag: bool
    risk_discount_penalty_pct: float     # Percentage to haircut conviction score
    historical_pre_crash_pattern: str | None


class GuidanceTrackerEngine:
    """Evaluates multi-year CEO guidance against reality and stock performance."""

    def __init__(self, stocks_dir: Path = STOCKS_DIR):
        self.stocks_dir = stocks_dir

    def calculate_subsequent_stock_performance(
        self,
        ticker: str,
        event_date_str: str,
    ) -> tuple[float, float, float]:
        """
        Query the stock's actual 25-year Parquet file to measure the real
        subsequent 90-day return, 180-day return, and maximum drawdown.
        """
        parquet_file = self.stocks_dir / f"{ticker.upper()}.parquet"
        if not parquet_file.exists():
            return (0.0, 0.0, 0.0)

        df = pl.read_parquet(parquet_file)
        df_after = df.filter(pl.col("date") >= event_date_str).sort("date")

        if len(df_after) < 10:
            return (0.0, 0.0, 0.0)

        entry_price = float(df_after["close"][0])

        # 90 trading days (~1 quarter)
        idx_90 = min(len(df_after) - 1, 63)
        price_90 = float(df_after["close"][idx_90])
        ret_90d = ((price_90 / entry_price) - 1.0) * 100

        # 180 trading days (~2 quarters)
        idx_180 = min(len(df_after) - 1, 126)
        price_180 = float(df_after["close"][idx_180])
        ret_180d = ((price_180 / entry_price) - 1.0) * 100

        # Max drawdown in the 180-day window
        window_closes = df_after["close"][:idx_180].to_numpy()
        running_max = np.maximum.accumulate(window_closes)
        drawdowns = (window_closes - running_max) / running_max * 100.0
        max_dd = float(np.min(drawdowns))

        return (round(ret_90d, 2), round(ret_180d, 2), round(max_dd, 2))

    def evaluate_guidance_event(
        self,
        guidance: QuarterlyGuidanceRecord,
        audited_actual_pct: float,
    ) -> RealizedOutcomeRecord:
        """Deterministically compare promise vs audited reality and market drawdown."""
        gap = audited_actual_pct - guidance.promised_metric_pct

        if gap >= 1.0:
            status = GuidanceStatus.BEAT
        elif gap >= -1.0:
            status = GuidanceStatus.MET
        elif gap >= -3.0:
            status = GuidanceStatus.MISSED
        else:
            status = GuidanceStatus.SEVERE_MISS

        # Query actual stock performance from our 25-year Parquet database
        ret_90d, ret_180d, max_dd = self.calculate_subsequent_stock_performance(
            ticker=guidance.ticker,
            event_date_str=guidance.call_date,
        )

        return RealizedOutcomeRecord(
            ticker=guidance.ticker,
            target_quarter=guidance.quarter,
            audited_metric_pct=audited_actual_pct,
            guidance_gap_pct=round(gap, 2),
            status=status,
            stock_return_90d_pct=ret_90d,
            stock_return_180d_pct=ret_180d,
            max_drawdown_subsequent_pct=max_dd,
        )

    def synthesize_credibility_dossier(
        self,
        ticker: str,
        events: list[tuple[QuarterlyGuidanceRecord, float]],
    ) -> CeoCredibilityDossier:
        """
        Aggregate multi-year track record into an institutional credibility score.
        """
        if not events:
            return CeoCredibilityDossier(
                ticker=ticker,
                analyzed_quarters_count=0,
                guidance_beat_count=0,
                guidance_met_count=0,
                guidance_miss_count=0,
                historical_credibility_score=0.50,
                average_guidance_gap_pct=0.0,
                overpromising_risk_flag=False,
                risk_discount_penalty_pct=0.0,
                historical_pre_crash_pattern=None,
            )

        beats = 0
        mets = 0
        misses = 0
        severe_misses = 0
        gaps = []

        for g, actual in events:
            outcome = self.evaluate_guidance_event(g, actual)
            gaps.append(outcome.guidance_gap_pct)
            if outcome.status == GuidanceStatus.BEAT:
                beats += 1
            elif outcome.status == GuidanceStatus.MET:
                mets += 1
            elif outcome.status == GuidanceStatus.MISSED:
                misses += 1
            else:
                severe_misses += 1

        total = len(events)
        avg_gap = float(np.mean(gaps))

        # Credibility formula: Beats (1.0) + Mets (0.8) - Misses (0.5) - SevereMisses (1.0)
        raw_score = (beats * 1.0 + mets * 0.8 - misses * 0.5 - severe_misses * 1.0) / total
        credibility_score = max(0.05, min(1.0, (raw_score + 0.5) / 1.5))

        overpromising_flag = (misses + severe_misses) >= (total * 0.40) or (avg_gap < -2.0)

        # Risk discount penalty (up to 30% reduction in portfolio conviction)
        if credibility_score < 0.40:
            penalty = 25.0
            pattern = "CHRONIC_OVERPROMISER_HIGH_COLLAPSE_RISK"
        elif overpromising_flag:
            penalty = 15.0
            pattern = "MANAGEMENT_GUIDANCE_DEGRADATION"
        elif credibility_score >= 0.80:
            penalty = 0.0
            pattern = "CONSERVATIVE_COMPOUNDER_BEAT_AND_RAISE"
        else:
            penalty = 5.0
            pattern = "MODERATE_RELIABILITY"

        return CeoCredibilityDossier(
            ticker=ticker,
            analyzed_quarters_count=total,
            guidance_beat_count=beats,
            guidance_met_count=mets,
            guidance_miss_count=misses + severe_misses,
            historical_credibility_score=round(credibility_score, 2),
            average_guidance_gap_pct=round(avg_gap, 2),
            overpromising_risk_flag=overpromising_flag,
            risk_discount_penalty_pct=penalty,
            historical_pre_crash_pattern=pattern,
        )
