#!/usr/bin/env python3
"""
Pre-Phase-2 Layer 2 Filing Expansion (`scripts/fetch_and_ingest_filings.py`).

Closes the 2024-2025 filing gap across our existing 13 companies, adds REAL_ESTATE_REITS
fallbacks (`GODREJPROP`, `OBEROIRLTY`) alongside `DLF`/`EMBASSY`/`MINDSPACE`, and expands
to 5 core Nifty MF heavyweights (`RELIANCE`, `SUNPHARMA`, `HINDUNILVR`, `LT`, `NTPC`)
across 2021-2026.

Every single edge MUST pass verbatim substring verification against parsed PDF text.
"""

from __future__ import annotations

import json
import re
import sys
import time
from datetime import date, datetime
from pathlib import Path

import requests

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.furnace.graph.extractor import extract_text_from_pdf, verify_and_build_entity
from src.furnace.graph.graph_store import GraphStore
from src.furnace.llm_backend import call_furnace_llm

RAW_DIR = REPO_ROOT / "data" / "furnace_filings_raw"
GRAPH_DIR = REPO_ROOT / "data" / "furnace_graph"

# (symbol, company_name, sector, windows)
BACKFILL_2024_2026 = [
    ("01-01-2024", "31-12-2024", "2024"),
    ("01-01-2025", "30-09-2026", "2025-2026"),
]
BACKFILL_2021_2026 = [
    ("01-01-2021", "31-12-2022", "2021-2022"),
    ("01-01-2023", "31-12-2024", "2023-2024"),
    ("01-01-2025", "30-09-2026", "2025-2026"),
]

TARGET_PLAN: list[tuple[str, str, str, list[tuple[str, str, str]]]] = [
    # Existing 13 companies -> fill 2024-2025 (+2026 gap)
    ("ASIANPAINT", "Asian Paints", "PAINTS_CHEMICALS", BACKFILL_2024_2026),
    ("BERGEPAINT", "Berger Paints", "PAINTS_CHEMICALS", BACKFILL_2024_2026),
    ("SRF", "SRF Limited", "PAINTS_CHEMICALS", BACKFILL_2024_2026),
    ("HDFCBANK", "HDFC Bank", "BANKS_NBFC", BACKFILL_2024_2026),
    ("ICICIBANK", "ICICI Bank", "BANKS_NBFC", BACKFILL_2024_2026),
    ("BAJFINANCE", "Bajaj Finance", "BANKS_NBFC", BACKFILL_2024_2026),
    ("TCS", "TCS", "IT_SERVICES", BACKFILL_2024_2026),
    ("INFY", "Infosys", "IT_SERVICES", BACKFILL_2024_2026),
    ("HCLTECH", "HCL Technologies", "IT_SERVICES", BACKFILL_2024_2026),
    ("MARUTI", "Maruti Suzuki", "AUTOS_OMC", BACKFILL_2024_2026),
    ("M&M", "Mahindra & Mahindra", "AUTOS_OMC", BACKFILL_2024_2026),
    ("BPCL", "BPCL", "AUTOS_OMC", BACKFILL_2024_2026),
    ("DLF", "DLF Limited", "REAL_ESTATE_REITS", BACKFILL_2024_2026),
    # Real estate fallbacks (BSE 403 / NSE invits empty for EMBASSY & MINDSPACE)
    ("GODREJPROP", "Godrej Properties", "REAL_ESTATE_REITS", BACKFILL_2021_2026),
    ("OBEROIRLTY", "Oberoi Realty", "REAL_ESTATE_REITS", BACKFILL_2021_2026),
    # 5 Core Nifty Heavyweights across 2021-2026
    ("RELIANCE", "Reliance Industries", "ENERGY_O2C", BACKFILL_2021_2026),
    ("SUNPHARMA", "Sun Pharmaceutical", "PHARMA_HEALTHCARE", BACKFILL_2021_2026),
    ("HINDUNILVR", "Hindustan Unilever", "FMCG_CONSUMER", BACKFILL_2021_2026),
    ("LT", "Larsen & Toubro", "INFRA_CAPEX", BACKFILL_2021_2026),
    ("NTPC", "NTPC Limited", "POWER_UTILITIES", BACKFILL_2021_2026),
]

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


def _parse_nse_date(dt_str: str) -> date | None:
    for fmt in ("%d-%b-%Y %H:%M:%S", "%d-%b-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(dt_str.strip(), fmt).date()
        except ValueError:
            continue
    return None


def _pick_best_announcements(rows: list[dict], max_per_window: int = 2) -> list[dict]:
    scored: list[tuple[int, dict]] = []
    for row in rows:
        att = str(row.get("attchmntFile") or "").strip()
        if not att.lower().endswith(".pdf"):
            continue
        desc = f"{row.get('desc', '')} {row.get('attchmntText', '')}".lower()
        if any(skip in desc for skip in ("trading window", "postal ballot", "newspaper", "loss of share", "agm notice")):
            continue
        score = 0
        if "transcript" in desc or "concall" in desc or "earnings call" in desc:
            score += 10
        elif "investor presentation" in desc or "presentation" in desc:
            score += 8
        elif "press release" in desc:
            score += 5
        elif "financial results" in desc or "outcome of board meeting" in desc:
            score += 4
        if score > 0:
            scored.append((score, row))

    scored.sort(key=lambda x: x[0], reverse=True)
    picked: list[dict] = []
    picked_dates: list[date] = []
    for _, row in scored:
        dt = _parse_nse_date(str(row.get("an_dt") or ""))
        if dt and any(abs((dt - p).days) < 110 for p in picked_dates):
            continue
        picked.append(row)
        if dt:
            picked_dates.append(dt)
        if len(picked) >= max_per_window:
            break
    return picked


def _extract_relevant_chunks(pages: list[tuple[int, str]], max_chars: int = 16000) -> str:
    keywords = (
        "raw material", "margin", "nim", "net interest", "credit cost", "gross margin",
        "crude", "brent", "commodity", "inflation", "fx", "currency", "rupee", "usd",
        "bfsi", "client spend", "pricing", "inventory", "demand", "occupancy", "distribution",
        "interest rate", "repo", "yield", "hedge", "cost", "ebitda", "guidance", "outlook",
        "input cost", "pass through", "pass-through", "gross refining", "grm", "palm oil",
        "rural", "order book", "capex", "plf", "coal", "tariff", "usfda", "specialty",
        "pre-sales", "o2c", "petrochemical", "refining", "debt", "borrowing",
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
            rem = max_chars - total
            if rem > 600:
                chunks.append(block[:rem])
            break
        chunks.append(block)
        total += len(block) + 2
    return "\n\n".join(chunks)


def _extract_edges_via_llm(symbol: str, company_name: str, sector: str, filing_date: date, excerpt: str) -> list[dict]:
    system_prompt = (
        "Extract REAL, VERIFIABLE supply-chain, raw-material, FX, rate, NIM, credit-cost, "
        "US demand, palm-oil/rural, order-book/capex, O2C/refining, power-tariff, or leasing "
        "transmission facts from official Indian corporate filings.\n"
        "STRICT RULES:\n"
        "1. Return ONLY a JSON array of 1 to 3 objects.\n"
        "2. `evidence_quote` MUST be copied CHARACTER-FOR-CHARACTER VERBATIM from the excerpt (15-35 words).\n"
        "3. NEVER invent percentages/days/elasticities; leave numeric fields null unless explicitly stated.\n"
        "4. Set `is_historical_anecdote`: true ONLY if the quote is reminiscing about a past prior-year crisis.\n"
        "5. Valid `proxy_series`: BRENT_CRUDE, USD_INR, US_10Y, INDIA_10Y, COPPER, GOLD, SP500, DXY.\n"
        "6. Valid `direction`: POSITIVE_MARGIN, NEGATIVE_MARGIN, MIXED.\n"
        "Schema:\n"
        '{"input_name":"UPPER_SNAKE","proxy_series":"...","direction":"...","cogs_share_pct":null,'
        '"inventory_lag_days":null,"lag_window_text":"...","applicable_fiscal_period":"e.g. Q2 FY25",'
        '"is_historical_anecdote":false,"pass_through_or_hedge_mechanism":"...","page_or_section":"Page X",'
        '"evidence_quote":"exact verbatim quote"}'
    )
    user_prompt = (
        f"Company: {company_name} ({symbol}), Sector: {sector}, Filing Date: {filing_date.isoformat()}\n\n"
        f"OFFICIAL FILING EXCERPT:\n{excerpt}\n\nReturn ONLY the JSON array."
    )
    res = call_furnace_llm(system_prompt=system_prompt, user_prompt=user_prompt, temperature=0.0, max_tokens=950, prefer="openrouter")
    raw = re.sub(r"^```(?:json)?\s*", "", res.text.strip())
    raw = re.sub(r"\s*```$", "", raw)
    m = re.search(r"\[.*\]", raw, flags=re.DOTALL)
    if not m:
        return []
    try:
        arr = json.loads(m.group(0))
        return arr if isinstance(arr, list) else []
    except json.JSONDecodeError:
        return []


def _year_bucket_4(d: date) -> str:
    if d.year <= 2021:
        return "2020-2021"
    if d.year <= 2023:
        return "2022-2023"
    if d.year <= 2025:
        return "2024-2025"
    return "2026"


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    GRAPH_DIR.mkdir(parents=True, exist_ok=True)

    store = GraphStore(graph_dir=GRAPH_DIR)
    session = _make_nse_session()

    existing_docs: set[str] = set()
    if store.verified_path.exists():
        for line in store.verified_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            for cd in obj.get("cost_drivers") or []:
                doc = (cd.get("evidence") or {}).get("source_doc")
                if doc:
                    existing_docs.add(doc)

    added_edges = 0
    for symbol, company_name, sector, windows in TARGET_PLAN:
        for from_dt, to_dt, label in windows:
            url = (
                f"https://www.nseindia.com/api/corporate-announcements?"
                f"index=equities&symbol={requests.utils.quote(symbol)}&from_date={from_dt}&to_date={to_dt}"
            )
            try:
                r = session.get(
                    url,
                    timeout=15,
                    headers={"Referer": "https://www.nseindia.com/companies-listing/corporate-filings-announcements"},
                )
                if r.status_code != 200:
                    continue
                rows = r.json() if isinstance(r.json(), list) else []
            except Exception:
                continue

            picks = _pick_best_announcements(rows, max_per_window=2)
            for ann in picks:
                pdf_url = str(ann["attchmntFile"]).strip()
                fdate = _parse_nse_date(str(ann.get("an_dt") or ""))
                if not fdate:
                    continue
                fname = f"{symbol}_{fdate.isoformat()}.pdf".replace("&", "_")
                if fname in existing_docs:
                    continue
                pdf_path = RAW_DIR / fname
                try:
                    if not pdf_path.exists():
                        pr = session.get(pdf_url, timeout=25)
                        pr.raise_for_status()
                        if len(pr.content) < 2000:
                            continue
                        pdf_path.write_bytes(pr.content)
                    pages = extract_text_from_pdf(pdf_path)
                    full_text = "\n\n".join(f"[Page {p}]\n{txt}" for p, txt in pages)
                    if len(full_text.strip()) < 300:
                        continue
                    excerpt = _extract_relevant_chunks(pages)
                    candidates = _extract_edges_via_llm(symbol, company_name, sector, fdate, excerpt)
                except Exception as exc:
                    print(f"  WARN [{symbol} {label}]: {exc}", flush=True)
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
                verified_only = [
                    e for e in ent.cost_drivers if e.evidence.verification_status == "VERIFIED_FILING"
                ]
                if verified_only:
                    store.add_entity(
                        ent.model_copy(
                            update={"cost_drivers": verified_only, "verification_status": "VERIFIED_FILING"}
                        )
                    )
                    existing_docs.add(fname)
                    added_edges += len(verified_only)
                    print(f"  OK [{sector} | {label}] {fname}: +{len(verified_only)} verified (rej={len(rejected)})", flush=True)
            time.sleep(0.15)

    buckets = ("2020-2021", "2022-2023", "2024-2025", "2026")
    table: dict[str, dict[str, int]] = {}
    if store.verified_path.exists():
        for line in store.verified_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            sec = obj["sector"]
            fdt = date.fromisoformat(obj["effective_from"])
            b = _year_bucket_4(fdt)
            table.setdefault(sec, {k: 0 for k in buckets})
            table[sec][b] += len(obj.get("cost_drivers") or [])

    print(f"\n=== Layer 2 Verified Coverage (Added this run: {added_edges}) ===")
    print(f"{'Sector':<22} {'2020-2021':>10} {'2022-2023':>10} {'2024-2025':>10} {'2026':>8} {'TOTAL':>8}")
    print("-" * 74)
    gt = {k: 0 for k in buckets}
    for sec in sorted(table.keys()):
        row = table[sec]
        tot = sum(row.values())
        for k in buckets:
            gt[k] += row[k]
        print(f"{sec:<22} {row['2020-2021']:>10} {row['2022-2023']:>10} {row['2024-2025']:>10} {row['2026']:>8} {tot:>8}")
    print("-" * 74)
    print(f"{'TOTAL':<22} {gt['2020-2021']:>10} {gt['2022-2023']:>10} {gt['2024-2025']:>10} {gt['2026']:>8} {sum(gt.values()):>8}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
