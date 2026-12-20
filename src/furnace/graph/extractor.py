"""
Real Filing / Concall PDF Extractor & Verbatim Quote Verifier (`src/furnace/graph/extractor.py`).

Uses PyMuPDF (`fitz`) to extract text from real BSE/NSE annual reports,
investor presentations, or earnings concall transcripts, and enforces a strict
verbatim quote verification pass before any edge may be marked `VERIFIED_FILING`.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Callable

from src.furnace.graph.schema import (
    CostDriverEdge,
    EvidenceCitation,
    StarterSector,
    SupplyChainEntity,
)


def _normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def verify_quote_in_text(quote: str, document_text: str) -> bool:
    """Return True iff the normalized `quote` appears verbatim inside `document_text`."""
    nq = _normalize_ws(quote)
    nd = _normalize_ws(document_text)
    if len(nq) < 8 or not nd:
        return False
    return nq in nd


def extract_text_from_pdf(pdf_path: Path | str) -> list[tuple[int, str]]:
    """Extract (1-based page_number, text) pairs from a real PDF using PyMuPDF."""
    import fitz  # PyMuPDF

    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"Filing PDF not found: {path}")

    pages: list[tuple[int, str]] = []
    with fitz.open(str(path)) as doc:
        for i, page in enumerate(doc, start=1):
            pages.append((i, page.get_text("text")))
    return pages


def verify_and_build_entity(
    entity_id: str,
    display_name: str,
    sector: StarterSector,
    filing_date: date,
    source_doc: str,
    document_text: str,
    raw_edges: list[dict],
    invalidation_trigger: str | None = None,
) -> tuple[SupplyChainEntity, list[str]]:
    """Verify every extracted edge's verbatim quote against `document_text`.

    Edges whose quotes fail verbatim verification are downgraded to `UNVERIFIED`
    with numeric fields stripped to `None` (never fabricated).
    """
    verified_edges: list[CostDriverEdge] = []
    rejected_reasons: list[str] = []

    for raw in raw_edges:
        quote = str(raw.get("evidence_quote") or "").strip()
        page_or_section = str(raw.get("page_or_section") or "").strip()
        input_name = str(raw.get("input_name") or "UNKNOWN_INPUT").upper().strip()
        proxy_series = str(raw.get("proxy_series") or "BRENT_CRUDE").upper().strip()
        direction = str(raw.get("direction") or "MIXED").upper().strip()
        if direction not in ("POSITIVE_MARGIN", "NEGATIVE_MARGIN", "MIXED"):
            direction = "MIXED"

        if verify_quote_in_text(quote, document_text):
            citation = EvidenceCitation(
                source_doc=source_doc,
                filing_date=filing_date,
                page_or_section=page_or_section,
                evidence_quote=quote,
                verification_status="VERIFIED_FILING",
            )
            verified_edges.append(
                CostDriverEdge(
                    input_name=input_name,
                    proxy_series=proxy_series,
                    direction=direction,  # type: ignore[arg-type]
                    cogs_share_pct=raw.get("cogs_share_pct"),
                    inventory_lag_days=raw.get("inventory_lag_days"),
                    pass_through_elasticity=raw.get("pass_through_elasticity"),
                    pass_through_or_hedge_mechanism=raw.get("pass_through_or_hedge_mechanism"),
                    lag_window_text=raw.get("lag_window_text"),
                    applicable_fiscal_period=raw.get("applicable_fiscal_period"),
                    is_historical_anecdote=bool(raw.get("is_historical_anecdote", False)),
                    fx_sensitivity=raw.get("fx_sensitivity"),
                    evidence=citation,
                )
            )
        else:
            rejected_reasons.append(
                f"Rejected quote for '{input_name}': quote not found verbatim in {source_doc}."
            )
            verified_edges.append(
                CostDriverEdge(
                    input_name=input_name,
                    proxy_series=proxy_series,
                    direction=direction,  # type: ignore[arg-type]
                    cogs_share_pct=None,
                    inventory_lag_days=None,
                    pass_through_elasticity=None,
                    evidence=EvidenceCitation(verification_status="UNVERIFIED"),
                )
            )

    all_verified = bool(verified_edges) and all(
        e.evidence.verification_status == "VERIFIED_FILING" for e in verified_edges
    )
    entity = SupplyChainEntity(
        entity_id=entity_id,
        display_name=display_name,
        sector=sector,
        effective_from=filing_date,
        cost_drivers=verified_edges,
        invalidation_trigger=invalidation_trigger,
        verification_status="VERIFIED_FILING" if all_verified else "UNVERIFIED",
    )
    return entity, rejected_reasons


def extract_edges_from_pdf(
    pdf_path: Path | str,
    entity_id: str,
    display_name: str,
    sector: StarterSector,
    filing_date: date,
    extractor_fn: Callable[[str], list[dict]] | None = None,
) -> tuple[SupplyChainEntity, list[str]]:
    """Read a real filing PDF, run optional `extractor_fn`, and strictly verify quotes."""
    path = Path(pdf_path)
    pages = extract_text_from_pdf(path)
    full_text = "\n\n".join(f"[Page {p}]\n{txt}" for p, txt in pages)

    raw_edges = extractor_fn(full_text) if extractor_fn is not None else []
    return verify_and_build_entity(
        entity_id=entity_id,
        display_name=display_name,
        sector=sector,
        filing_date=filing_date,
        source_doc=path.name,
        document_text=full_text,
        raw_edges=raw_edges,
    )
