"""Evidence-readiness adapter for canonical Sikka V1 basket research.

This module deliberately does not publish a partial basket curve as a complete
basket backtest. A result is only eligible when every exact line, proxy,
benchmark, cost model, point-in-time universe, and fixed evaluation period is
available. Missing evidence is reported explicitly and metrics remain null.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import polars as pl

from src.sikka_v1.canonical import load_baskets_v1, load_methodology_v1

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MF_NAV_DIR = PROJECT_ROOT / "data" / "historical" / "benchmarks" / "mf"

# Only exact, locally evidenced scheme identities are listed here. No peer or
# category proxy is substituted for a missing canonical fund.
EXACT_AMFI_CODES: dict[str, int] = {
    "bajaj_finserv_flexi_cap": 151895,
    "abakkus_flexi_cap": 154043,
    "parag_parikh_flexi_cap": 122639,
    "icici_prudential_dividend_yield": 129312,
    "dsp_small_cap": 119212,
    "bandhan_small_cap": 147946,
    "edelweiss_nifty_reits_and_realty_index": 154548,
}

MANDATORY_DISCLAIMER = (
    "This is a simulation on historical data, with these assumptions, and it is "
    "not the performance of any product."
)


@dataclass(frozen=True)
class NavSeriesEvidence:
    fund_id: str
    amfi_code: int | None
    source_path: str | None
    observation_count: int
    start_date: str | None
    end_date: str | None
    monthly_observations: int

    @property
    def has_exact_local_nav(self) -> bool:
        return self.observation_count > 0

    @property
    def meets_sixty_month_gate(self) -> bool:
        return self.monthly_observations >= 60


def _monthly_observation_count(frame: pl.DataFrame) -> int:
    if frame.is_empty():
        return 0
    return frame.select(pl.col("date").dt.strftime("%Y-%m").n_unique()).item()


def _load_evidence(fund_id: str) -> NavSeriesEvidence:
    amfi_code = EXACT_AMFI_CODES.get(fund_id)
    if amfi_code is None:
        return NavSeriesEvidence(fund_id, None, None, 0, None, None, 0)

    path = MF_NAV_DIR / f"{amfi_code}.parquet"
    if not path.exists():
        return NavSeriesEvidence(fund_id, amfi_code, str(path), 0, None, None, 0)

    frame = pl.read_parquet(path).select(
        pl.col("date").cast(pl.Date),
        pl.col("close").cast(pl.Float64),
    ).drop_nulls()
    if frame.is_empty():
        return NavSeriesEvidence(fund_id, amfi_code, str(path), 0, None, None, 0)

    return NavSeriesEvidence(
        fund_id=fund_id,
        amfi_code=amfi_code,
        source_path=str(path.relative_to(PROJECT_ROOT)),
        observation_count=frame.height,
        start_date=str(frame["date"].min()),
        end_date=str(frame["date"].max()),
        monthly_observations=_monthly_observation_count(frame),
    )


def _line_gaps(fund_id: str, evidence: NavSeriesEvidence, weights_as_of: date) -> list[str]:
    gaps: list[str] = []
    if evidence.amfi_code is None:
        gaps.append(
            f"{fund_id}: exact AMFI scheme identity and local NAV series are unavailable."
        )
    elif not evidence.has_exact_local_nav:
        gaps.append(f"{fund_id}: local AMFI NAV parquet is unavailable.")
    elif not evidence.meets_sixty_month_gate:
        gaps.append(
            f"{fund_id}: {evidence.monthly_observations} monthly observations; "
            "the mechanical eligibility gate requires 60."
        )
    if evidence.end_date and date.fromisoformat(evidence.end_date) < weights_as_of:
        gaps.append(
            f"{fund_id}: local series ends {evidence.end_date}, before the canonical "
            f"weights-as-of date {weights_as_of.isoformat()}."
        )
    return gaps


def _benchmark_gaps() -> list[str]:
    return [
        "No approved point-in-time benchmark series is fixed per sleeve for the "
        "canonical V1 evaluation period."
    ]


def _universe_gaps() -> list[str]:
    return [
        "The point-in-time eligible-fund universe and dead-fund register are not "
        "available as a versioned local dataset."
    ]


def _cost_gaps() -> list[str]:
    return [
        "The canonical V1 contract does not fix the complete rebalance cost schedule "
        "or the investor-specific tax inputs used by a research run."
    ]


def build_research_readiness(
    basket_id: str,
    *,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """Return a deterministic, non-fabricated research readiness payload."""

    contract = load_baskets_v1()
    methodology = load_methodology_v1()
    basket = next((item for item in contract.baskets if item.id == basket_id), None)
    if basket is None:
        raise ValueError(f"Unknown canonical V1 basket: {basket_id}")

    evidence = {
        fund_id: _load_evidence(fund_id)
        for fund_id in basket.fund_weights
    }
    gaps: list[str] = []
    for fund_id, item in evidence.items():
        gaps.extend(_line_gaps(fund_id, item, contract.weights_as_of))
    gaps.extend(_benchmark_gaps())
    gaps.extend(_universe_gaps())
    gaps.extend(_cost_gaps())

    if start_date and end_date and start_date >= end_date:
        raise ValueError("start_date must be earlier than end_date")

    proxy_ids = set(contract.backtest_proxy_map.ids())
    proxy_payload = {
        fund_id: contract.backtest_proxy_map.model_dump()[fund_id]
        for fund_id in sorted(proxy_ids)
    }

    exact_evidence_count = sum(
        1 for item in evidence.values() if item.has_exact_local_nav
    )
    eligible_evidence_count = sum(
        1 for item in evidence.values() if item.meets_sixty_month_gate
    )
    complete = not gaps and exact_evidence_count == basket.fund_count

    return {
        "schema_version": "sikka.backtest.readiness.v1",
        "basket_id": basket.id,
        "status": "ready" if complete else "not_ready",
        "public_visibility": "internal_research",
        "simulation": {
            "metrics": None,
            "equity_curve": None,
            "benchmark_metrics": None,
        },
        "assumptions": {
            "period": {
                "start_date": start_date,
                "end_date": end_date,
                "fixed_before_run": False,
            },
            "universe": None,
            "weights": {
                fund_id: weight for fund_id, weight in basket.fund_weights.items()
            },
            "costs": None,
            "benchmark": None,
            "proxies": proxy_payload,
            "out_of_sample_split": None,
            "holdings_lag_days": methodology.testing_rules.holdings_lag_days,
        },
        "coverage": {
            "fund_count": basket.fund_count,
            "exact_local_nav_count": exact_evidence_count,
            "sixty_month_gate_pass_count": eligible_evidence_count,
            "funds": {
                fund_id: {
                    "amfi_code": item.amfi_code,
                    "source_path": item.source_path,
                    "observation_count": item.observation_count,
                    "monthly_observations": item.monthly_observations,
                    "start_date": item.start_date,
                    "end_date": item.end_date,
                    "exact_local_nav": item.has_exact_local_nav,
                    "meets_sixty_month_gate": item.meets_sixty_month_gate,
                }
                for fund_id, item in evidence.items()
            },
        },
        "gaps": gaps,
        "disclaimer": MANDATORY_DISCLAIMER,
        "evidence_level": None,
    }


__all__ = [
    "EXACT_AMFI_CODES",
    "MANDATORY_DISCLAIMER",
    "MF_NAV_DIR",
    "build_research_readiness",
]
