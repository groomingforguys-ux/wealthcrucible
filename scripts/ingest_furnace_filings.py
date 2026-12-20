#!/usr/bin/env python3
"""
CLI to ingest real BSE/NSE annual report, investor presentation, or concall PDFs
into the Furnace One Layer 2 point-in-time supply-chain graph (`data/furnace_graph/`).

Usage:
  .venv\\Scripts\\python.exe scripts/ingest_furnace_filings.py ^
      --pdf path/to/ASIANPAINT_FY26_Q4_Concall.pdf ^
      --entity NSE:ASIANPAINT --name "Asian Paints" ^
      --sector PAINTS_CHEMICALS --filing-date 2026-05-15 ^
      --edges-json path/to/extracted_edges.json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.furnace.graph import GraphStore, extract_edges_from_pdf


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest real filing PDFs into Furnace Layer 2 graph.")
    parser.add_argument("--pdf", required=True, help="Path to source BSE/NSE filing PDF")
    parser.add_argument("--entity", required=True, help="Entity ID, e.g. NSE:ASIANPAINT")
    parser.add_argument("--name", required=True, help="Human-readable entity name")
    parser.add_argument(
        "--sector",
        required=True,
        choices=["PAINTS_CHEMICALS", "BANKS_NBFC", "IT_SERVICES", "AUTOS_OMC", "REAL_ESTATE_REITS"],
    )
    parser.add_argument("--filing-date", required=True, help="Exact publication date (YYYY-MM-DD)")
    parser.add_argument("--edges-json", help="Optional JSON file containing candidate extracted edges")
    parser.add_argument("--graph-dir", default=None, help="Override graph output directory")
    args = parser.parse_args()

    raw_edges: list[dict] = []
    if args.edges_json:
        raw_edges = json.loads(Path(args.edges_json).read_text(encoding="utf-8"))

    entity, rejected = extract_edges_from_pdf(
        pdf_path=args.pdf,
        entity_id=args.entity,
        display_name=args.name,
        sector=args.sector,  # type: ignore[arg-type]
        filing_date=date.fromisoformat(args.filing_date),
        extractor_fn=(lambda _txt: raw_edges) if raw_edges else None,
    )

    store = GraphStore(graph_dir=args.graph_dir)
    store.add_entity(entity)

    print(f"Saved {entity.entity_id} (status={entity.verification_status}, edges={len(entity.cost_drivers)})")
    for msg in rejected:
        print(f"  WARN: {msg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
