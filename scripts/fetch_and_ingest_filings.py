#!/usr/bin/env python3
"""
Fetch real NSE corporate filings (Investor Presentations / Earnings Call Transcripts /
Press Releases / Financial Results) for 15 flagship Indian companies across our 5 starter
sectors, extract real supply-chain / macro transmission edges via LLM, strictly verify
every quote verbatim against parsed PDF text (`fitz`), and append passing edges to
`data/furnace_graph/verified_edges.jsonl`.

ZERO FABRICATION GUARANTEE:
  - Raw PDFs are saved in gitignored `data/furnace_filings_raw/`.
  - Every candidate edge MUST pass `verify_quote_in_text(evidence_quote, pdf_text)`.
  - Numeric fields not explicitly stated in the PDF remain `null`.
"""

from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.furnace.graph.extractor import extract_text_from_pdf, verify_and_build_entity
from src.furnace.graph.graph_store import GraphStore
from src.furnace.llm_backend import call_furnace_llm

RAW_DIR = REPO_ROOT / "data" / "furnace_filings_raw"
GRAPH_DIR = REPO_ROOT / "data" / "furnace_graph"

# 15 Flagship Companies across 5 Starter Sectors
TARGET_COMPANIES: list[tuple[str, str, str]] = [
    # Paints & Specialty Chemicals
    ("ASIANPAINT", "Asian Paints", "PAINTS_CHEMICALS"),
    ("BERGEPAINT", "Berger Paints", "PAINTS_CHEMICALS"),
    ("SRF", "SRF Limited", "PAINTS_CHEMICALS"),
    # Banks & NBFCs
    ("HDFCBANK", "HDFC Bank", "BANKS_NBFC"),
    ("ICICIBANK", "ICICI Bank", "BANKS_NBFC"),
    ("BAJFINANCE", "Bajaj Finance", "BANKS_NBFC"),
    # IT Services
    ("TCS", "TCS", "IT_SERVICES"),
    ("INFY", "Infosys", "IT_SERVICES"),
    ("HCLTECH", "HCL Technologies", "IT_SERVICES"),
    # Autos & OMCs
    ("MARUTI", "Maruti Suzuki", "AUTOS_OMC"),
    ("M&M", "Mahindra & Mahindra", "AUTOS_OMC"),
    ("BPCL", "BPCL", "AUTOS_OMC"),
    # Real Estate & REITs
    ("DLF", "DLF Limited", "REAL_ESTATE_REITS"),
    ("EMBASSY", "Embassy Office Parks REIT", "REAL_ESTATE_REITS"),
    ("MINDSPACE", "Mindspace Business Parks REIT", "REAL_ESTATE_REITS"),
]

PREFERRED_KEYWORDS = (
    "transcript",
    "earnings call",
    "investor presentation",
    "concall",
    "financial results",
    "press release",
    "presentation",
    "quarterly",
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
}


def _make_nse_session() -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    s.get("https://www.nseindia.com/", timeout=15)
    return s


def _parse_nse_date(dt_str: str):
    for fmt in ("%d-%b-%Y %H:%M:%S", "%d-%b-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(dt_str.strip(), fmt).date()
        except ValueError:
            continue
    return None


def _pick_best_announcement(rows: list[dict]) -> dict | None:
    scored: list[tuple[int, dict]] = []
    for row in rows:
        att = str(row.get("attchmntFile") or "").strip()
        if not att.lower().endswith(".pdf"):
            continue
        desc = f"{row.get('desc', '')} {row.get('attchmntText', '')}".lower()
        # Skip pure trading window / ESG / postal ballot notices
        if any(skip in desc for skip in ("trading window", "postal ballot", "newspaper", "loss of share")):
            continue
        score = 0
        if "transcript" in desc or "concall" in desc or "earnings call" in desc:
            score += 10
        elif "investor presentation" in desc or "presentation" in desc:
            score += 8
        elif "press release" in desc or "outcome of board meeting" in desc:
            score += 5
        elif "financial results" in desc:
            score += 4
        if score > 0 or any(kw in desc for kw in PREFERRED_KEYWORDS):
            scored.append((score, row))

    if not scored:
        return None
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1]


def _extract_relevant_chunks(pages: list[tuple[int, str]], max_chars: int = 18000) -> str:
    """Prioritize pages discussing margins, raw materials, FX, NIM, credit cost, yields, demand."""
    keywords = (
        "raw material", "margin", "nim", "net interest", "credit cost", "gross margin",
        "crude", "brent", "commodity", "inflation", "fx", "currency", "rupee", "usd",
        "bfsi", "client spend", "pricing", "inventory", "demand", "occupancy", "distribution",
        "interest rate", "repo", "yield", "hedge", "cost", "ebitda", "guidance", "outlook",
        "input cost", "pass through", "pass-through", "gross refining", "grm",
    )
    ranked: list[tuple[int, int, str]] = []
    for pno, txt in pages:
        low = txt.lower()
        hits = sum(low.count(k) for k in keywords)
        if len(txt.strip()) >= 120:
            ranked.append((hits, pno, f"[Page {pno}]\n{txt.strip()}"))
    ranked.sort(key=lambda x: x[0], reverse=True)

    chunks: list[str] = []
    total = 0
    for _, _, block in ranked:
        if total + len(block) > max_chars:
            remain = max_chars - total
            if remain > 600:
                chunks.append(block[:remain])
            break
        chunks.append(block)
        total += len(block) + 2
    return "\n\n".join(chunks)


def _extract_edges_via_llm(symbol: str, company_name: str, sector: str, excerpt: str) -> list[dict]:
    system_prompt = (
        "You extract REAL, VERIFIABLE supply-chain, raw-material, FX, interest-rate, NIM, "
        "credit-cost, US-BFSI demand, or distribution-yield transmission facts from official "
        "Indian corporate filing excerpts.\n"
        "STRICT RULES:\n"
        "1. Return ONLY a JSON array of 1 to 4 objects (no markdown fences, no prose).\n"
        "2. Every `evidence_quote` MUST be copied CHARACTER-FOR-CHARACTER VERBATIM from the excerpt "
        "(15 to 35 words, exact punctuation & numbers).\n"
        "3. NEVER invent percentages, days, or elasticities. Leave numeric fields `null` unless "
        "explicitly stated in the excerpt.\n"
        "4. Valid `proxy_series`: BRENT_CRUDE, USD_INR, US_10Y, INDIA_10Y, COPPER, GOLD, SP500, DXY.\n"
        "5. Valid `direction`: POSITIVE_MARGIN, NEGATIVE_MARGIN, MIXED.\n"
        "Schema per item:\n"
        "{\n"
        '  "input_name": "SHORT_UPPER_SNAKE_NAME",\n'
        '  "proxy_series": "BRENT_CRUDE|USD_INR|US_10Y|INDIA_10Y|COPPER|GOLD|SP500|DXY",\n'
        '  "direction": "POSITIVE_MARGIN|NEGATIVE_MARGIN|MIXED",\n'
        '  "cogs_share_pct": null or number (0-100),\n'
        '  "inventory_lag_days": null or integer (0-365),\n'
        '  "lag_window_text": "e.g. 60-90 days or 1 quarter or null",\n'
        '  "pass_through_or_hedge_mechanism": "short factual summary or null",\n'
        '  "page_or_section": "Page X",\n'
        '  "evidence_quote": "exact verbatim quote copied from excerpt"\n'
        "}"
    )
    user_prompt = (
        f"Company: {company_name} ({symbol}), Sector: {sector}\n\n"
        f"OFFICIAL FILING EXCERPT:\n{excerpt}\n\n"
        "Return ONLY the JSON array."
    )
    res = call_furnace_llm(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.0,
        max_tokens=1100,
        prefer="openrouter",
    )
    raw = res.text.strip()
    # Strip optional markdown code fences
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    match = re.search(r"\[.*\]", raw, flags=re.DOTALL)
    if not match:
        return []
    try:
        arr = json.loads(match.group(0))
        return arr if isinstance(arr, list) else []
    except json.JSONDecodeError:
        return []


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    GRAPH_DIR.mkdir(parents=True, exist_ok=True)

    # Start clean verified_edges.jsonl on full batch ingest
    verified_out = GRAPH_DIR / "verified_edges.jsonl"
    if verified_out.exists():
        verified_out.unlink()

    store = GraphStore(graph_dir=GRAPH_DIR)
    session = _make_nse_session()

    sector_stats: dict[str, dict[str, int]] = {}
    sample_edges: list[tuple[str, str, str, str, str]] = []

    for symbol, company_name, sector in TARGET_COMPANIES:
        sector_stats.setdefault(sector, {"pdfs": 0, "verified_edges": 0, "rejected": 0})
        print(f"[{symbol}] Fetching NSE announcements...")
        try:
            r = session.get(
                f"https://www.nseindia.com/api/corporate-announcements?index=equities&symbol={requests.utils.quote(symbol)}",
                timeout=15,
                headers={"Referer": "https://www.nseindia.com/companies-listing/corporate-filings-announcements"},
            )
            if r.status_code != 200:
                print(f"  SKIP: NSE HTTP {r.status_code}")
                continue
            rows = r.json() if isinstance(r.json(), list) else []
        except Exception as exc:
            print(f"  SKIP: NSE fetch error: {exc}")
            continue

        ann = _pick_best_announcement(rows)
        if not ann:
            print("  SKIP: No suitable PDF announcement found")
            continue

        pdf_url = str(ann["attchmntFile"]).strip()
        fdate = _parse_nse_date(str(ann.get("an_dt") or "")) or datetime.today().date()
        fname = f"{symbol}_{fdate.isoformat()}.pdf".replace("&", "_")
        pdf_path = RAW_DIR / fname

        try:
            pr = session.get(pdf_url, timeout=25)
            pr.raise_for_status()
            if len(pr.content) < 2000:
                print("  SKIP: PDF too small")
                continue
            pdf_path.write_bytes(pr.content)
        except Exception as exc:
            print(f"  SKIP: PDF download failed: {exc}")
            continue

        sector_stats[sector]["pdfs"] += 1
        try:
            pages = extract_text_from_pdf(pdf_path)
            full_text = "\n\n".join(f"[Page {p}]\n{txt}" for p, txt in pages)
            if len(full_text.strip()) < 300:
                print(f"  WARN: Scanned/empty PDF text ({fname})")
                continue
            excerpt = _extract_relevant_chunks(pages)
            candidates = _extract_edges_via_llm(symbol, company_name, sector, excerpt)
        except Exception as exc:
            print(f"  WARN: Extraction failed for {fname}: {exc}")
            continue

        ent, rejected = verify_and_build_entity(
            entity_id=f"NSE:{symbol}",
            display_name=company_name,
            sector=sector,  # type: ignore[arg-type]
            filing_date=fdate,
            source_doc=fname,
            document_text=full_text,
            raw_edges=candidates,
        )

        # Keep only VERIFIED_FILING edges in verified_edges.jsonl
        verified_only_edges = [
            e for e in ent.cost_drivers if e.evidence.verification_status == "VERIFIED_FILING"
        ]
        sector_stats[sector]["rejected"] += len(rejected)

        if verified_only_edges:
            ent_clean = ent.model_copy(
                update={
                    "cost_drivers": verified_only_edges,
                    "verification_status": "VERIFIED_FILING",
                }
            )
            store.add_entity(ent_clean)
            sector_stats[sector]["verified_edges"] += len(verified_only_edges)
            print(f"  OK: {len(verified_only_edges)} VERIFIED_FILING edges saved ({fname}, rejected={len(rejected)})")
            if len(sample_edges) < 3:
                e0 = verified_only_edges[0]
                sample_edges.append(
                    (
                        ent_clean.entity_id,
                        e0.input_name,
                        fname,
                        e0.evidence.page_or_section,
                        e0.evidence.evidence_quote,
                    )
                )
        else:
            print(f"  WARN: 0 edges passed verbatim verification ({fname}, rejected={len(rejected)})")

        time.sleep(0.4)

    print("\n=== Layer 2 Verified Filing Coverage ===")
    print(f"{'Sector':<22} {'PDFs':>6} {'Verified':>10} {'Rejected':>10}")
    print("-" * 52)
    tot_p = tot_v = tot_r = 0
    for sec, st in sector_stats.items():
        print(f"{sec:<22} {st['pdfs']:>6} {st['verified_edges']:>10} {st['rejected']:>10}")
        tot_p += st["pdfs"]
        tot_v += st["verified_edges"]
        tot_r += st["rejected"]
    print("-" * 52)
    print(f"{'TOTAL':<22} {tot_p:>6} {tot_v:>10} {tot_r:>10}")

    if sample_edges:
        print("\n=== Sample Verified Edges (Verbatim Quotes) ===")
        for eid, inp, doc, pg, q in sample_edges:
            print(f"- {eid} | {inp} | {doc} ({pg})")
            print(f'  "{q}"')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
