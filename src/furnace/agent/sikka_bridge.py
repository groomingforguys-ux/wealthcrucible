"""
Sikka Wealth CAS X-Ray -> Furnace One Macro Vulnerability Bridge (`src/furnace/agent/sikka_bridge.py`).

Accepts Sikka Wealth's exact `ExternalHoldingLot` structure, runs:
  - `detect_macro_regime`
  - `stress_test_portfolio` (`BRENT_PLUS_2SIGMA_USDINR_SPIKE` + `FII_OUTFLOW_SHOCK`)
  - `GraphStore.query_graph` (strict PIT verified filing citations)

Returns a crisp, SEBI-safe **Macro Vulnerability Summary** (risk attribution &
stabilizing-sleeve offset only — never autonomous stock tips or return promises).
"""

from __future__ import annotations

from datetime import date
from typing import Any, Sequence

from pydantic import BaseModel

from src.furnace.graph import GraphStore
from src.furnace.pit_store import PointInTimeStore
from src.furnace.quant import detect_macro_regime, stress_test_portfolio


class FilingCitationSummary(BaseModel):
    entity_id: str
    input_name: str
    proxy_series: str
    source_doc: str
    filing_date: str | None
    page_or_section: str
    evidence_quote: str


class XRayMacroReport(BaseModel):
    as_of_date: date
    active_regime: str
    regime_probability: float
    total_portfolio_value_inr: float
    hidden_macro_cluster_pct: float
    brent_fx_stress_60d_pct: float
    brent_fx_stress_60d_pnl_inr: float
    fii_outflow_stress_60d_pct: float
    fii_outflow_stress_60d_pnl_inr: float
    stabilizing_sleeve_value_inr: float
    stabilizing_sleeve_offset_60d_inr: float
    summary_headline: str
    plain_english_diagnosis: str
    verified_citations: list[FilingCitationSummary]
    compliance_disclaimer: str


def build_xray_macro_report(
    holdings: Sequence[Any],
    as_of_date: date,
    store: PointInTimeStore | None = None,
    graph_store: GraphStore | None = None,
) -> XRayMacroReport:
    st = store or PointInTimeStore()
    gs = graph_store or GraphStore()

    regime = detect_macro_regime(as_of_date=as_of_date, store=st)
    brent_stress = stress_test_portfolio(
        holdings=holdings,
        scenario_id="BRENT_PLUS_2SIGMA_USDINR_SPIKE",
        as_of_date=as_of_date,
        store=st,
    )
    fii_stress = stress_test_portfolio(
        holdings=holdings,
        scenario_id="FII_OUTFLOW_SHOCK",
        as_of_date=as_of_date,
        store=st,
    )

    # Pull verified PIT filing citations matching symbols in the portfolio
    citations: list[FilingCitationSummary] = []
    seen_keys: set[tuple[str, str]] = set()
    for h in holdings:
        d = h.model_dump() if hasattr(h, "model_dump") else dict(h)
        sym = str(d.get("symbol") or "").upper().strip()
        sec = str(d.get("sector") or "").upper().strip()
        query_keys = [k for k in (sym, sec) if k]
        for qk in query_keys:
            for ent in gs.query_graph(qk, as_of_date=as_of_date, verified_only=True):
                for cd in ent.cost_drivers:
                    ev = cd.evidence
                    key = (ent.entity_id, cd.input_name)
                    if ev.verification_status == "VERIFIED_FILING" and key not in seen_keys:
                        seen_keys.add(key)
                        citations.append(
                            FilingCitationSummary(
                                entity_id=ent.entity_id,
                                input_name=cd.input_name,
                                proxy_series=cd.proxy_series,
                                source_doc=ev.source_doc,
                                filing_date=ev.filing_date.isoformat() if ev.filing_date else None,
                                page_or_section=ev.page_or_section,
                                evidence_quote=ev.evidence_quote,
                            )
                        )
                        if len(citations) >= 5:
                            break
                if len(citations) >= 5:
                    break
            if len(citations) >= 5:
                break

    total_val = brent_stress.total_value_inr
    stab_pct = (brent_stress.stabilizing_sleeve_value_inr / total_val * 100.0) if total_val > 0 else 0.0
    headline = (
        f"{brent_stress.hidden_macro_cluster_pct:.1f}% of your portfolio shares "
        f"downside sensitivity to a Brent + USD/INR tightening shock."
    )
    diagnosis = (
        f"Under the current {regime.regime_label.replace('_', ' ').title()} regime "
        f"(confidence {regime.probabilities[regime.regime_label]*100:.0f}%), "
        f"a +2σ Brent Crude & USD/INR spike projects an estimated 60-day stress move of "
        f"{brent_stress.expected_60d_pct:.1f}% (₹{brent_stress.expected_60d_pnl_inr:,.0f}), "
        f"while an FII outflow surge projects {fii_stress.expected_60d_pct:.1f}% "
        f"(₹{fii_stress.expected_60d_pnl_inr:,.0f}). "
        f"Your Gold/Gilt/Liquid/REIT stabilizers represent {stab_pct:.1f}% of assets "
        f"(₹{brent_stress.stabilizing_sleeve_value_inr:,.0f}), cushioning ~₹{brent_stress.stabilizing_sleeve_offset_60d_inr:,.0f}."
    )

    return XRayMacroReport(
        as_of_date=as_of_date,
        active_regime=regime.regime_label,
        regime_probability=round(regime.probabilities[regime.regime_label], 4),
        total_portfolio_value_inr=total_val,
        hidden_macro_cluster_pct=brent_stress.hidden_macro_cluster_pct,
        brent_fx_stress_60d_pct=brent_stress.expected_60d_pct,
        brent_fx_stress_60d_pnl_inr=brent_stress.expected_60d_pnl_inr,
        fii_outflow_stress_60d_pct=fii_stress.expected_60d_pct,
        fii_outflow_stress_60d_pnl_inr=fii_stress.expected_60d_pnl_inr,
        stabilizing_sleeve_value_inr=brent_stress.stabilizing_sleeve_value_inr,
        stabilizing_sleeve_offset_60d_inr=brent_stress.stabilizing_sleeve_offset_60d_inr,
        summary_headline=headline,
        plain_english_diagnosis=diagnosis,
        verified_citations=citations,
        compliance_disclaimer=(
            "Analytical risk-stress illustration based on historical point-in-time relationships "
            "and verified corporate filings. Not a return guarantee or personalized stock tip."
        ),
    )
