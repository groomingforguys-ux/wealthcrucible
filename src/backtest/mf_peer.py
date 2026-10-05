"""Equal-weight popular Direct-Growth peer, built from AMFI NAVs.

Six widely held large/flexi-cap Direct Growth schemes with history from 2013.
Composite return each day is the equal-weight average of funds that already
have a prior NAV (live names only). Not a published index; a transparent peer.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import polars as pl

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
BENCHMARKS_DIR = PROJECT_ROOT / "data" / "historical" / "benchmarks"
MF_DIR = BENCHMARKS_DIR / "mf"
MF_PEER_PARQUET = BENCHMARKS_DIR / "MF_PEER.parquet"
GILT_PARQUET = BENCHMARKS_DIR / "ICICI_GILT.parquet"
MF_PEER_JSON = BENCHMARKS_DIR / "mf_peer.json"

POPULAR_MF_PEER: tuple[dict[str, Any], ...] = (
    {
        "amfi_code": 122639,
        "ticker": "PPFAS_FLEXI",
        "weight": 1.0 / 6.0,
        "name": "Parag Parikh Flexi Cap Fund - Direct Plan - Growth",
    },
    {
        "amfi_code": 118955,
        "ticker": "HDFC_FLEXI",
        "weight": 1.0 / 6.0,
        "name": "HDFC Flexi Cap Fund - Direct Plan - Growth Option",
    },
    {
        "amfi_code": 120586,
        "ticker": "ICICI_LARGECAP",
        "weight": 1.0 / 6.0,
        "name": "ICICI Prudential Large Cap Fund - Direct Plan - Growth",
    },
    {
        "amfi_code": 119598,
        "ticker": "SBI_LARGECAP",
        "weight": 1.0 / 6.0,
        "name": "SBI Large Cap Fund - Direct Plan - Growth",
    },
    {
        "amfi_code": 118825,
        "ticker": "MIRAE_LARGECAP",
        "weight": 1.0 / 6.0,
        "name": "Mirae Asset Large Cap Fund - Direct Plan - Growth",
    },
    {
        "amfi_code": 120166,
        "ticker": "KOTAK_FLEXI",
        "weight": 1.0 / 6.0,
        "name": "Kotak Flexi Cap Fund - Direct Plan - Growth",
    },
)

GILT_FUND = {
    "amfi_code": 120590,
    "ticker": "ICICI_GILT",
    "name": "ICICI Prudential Gilt Fund - Direct Plan - Growth",
}

SHIELD_FUNDS_JSON = BENCHMARKS_DIR / "shield_funds.json"

AMFI_BASE_URL = "https://api.mfapi.in/mf"


def build_equal_weight_nav(fund_navs: dict[str, dict[str, float]]) -> dict[str, float]:
    """Equal-weight daily-return composite. Live funds only; first print = 100."""
    dates = sorted({d for series in fund_navs.values() for d in series})
    last: dict[str, float | None] = {name: None for name in fund_navs}
    prev: dict[str, float | None] = {name: None for name in fund_navs}
    level = 100.0
    out: dict[str, float] = {}
    for day in dates:
        rets: list[float] = []
        for name, series in fund_navs.items():
            if day in series:
                last[name] = series[day]
            nav = last[name]
            if nav is None or nav <= 0:
                continue
            prior = prev[name]
            if prior is not None and prior > 0:
                rets.append(nav / prior - 1.0)
            prev[name] = nav
        if rets:
            level *= 1.0 + (sum(rets) / len(rets))
        out[day] = round(level, 6)
    return out


def nav_map_to_close_map(nav_map: dict[str, float]) -> dict[str, tuple[float, float]]:
    return {day: (px, px) for day, px in nav_map.items() if px and px > 0}


def write_nav_parquet(path: Path, ticker: str, nav_map: dict[str, float]) -> None:
    rows = [
        {"date": day, "open": px, "high": px, "low": px, "close": px, "ticker": ticker}
        for day, px in sorted(nav_map.items())
        if px and px > 0
    ]
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows).write_parquet(path)


def _load_nav_parquet(path: Path) -> dict[str, float]:
    if not path.exists():
        return {}
    df = pl.read_parquet(path).select(["date", "close"]).drop_nulls()
    out: dict[str, float] = {}
    for row in df.iter_rows(named=True):
        close = row["close"]
        if close is None or close <= 0:
            continue
        out[str(row["date"])[:10]] = float(close)
    return out


def _load_peer_json() -> dict[str, Any]:
    if not MF_PEER_JSON.exists():
        return {}
    with open(MF_PEER_JSON, encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def load_mf_peer_nav() -> dict[str, float]:
    parquet = _load_nav_parquet(MF_PEER_PARQUET)
    if parquet:
        return parquet
    payload = _load_peer_json()
    raw = payload.get("composite_nav") or {}
    return {str(k)[:10]: float(v) for k, v in raw.items() if v and float(v) > 0}


@lru_cache(maxsize=1)
def load_gilt_nav() -> dict[str, float]:
    parquet = _load_nav_parquet(GILT_PARQUET)
    if parquet:
        return parquet
    payload = _load_peer_json()
    raw = payload.get("gilt_nav") or {}
    return {str(k)[:10]: float(v) for k, v in raw.items() if v and float(v) > 0}


def load_mf_peer_closes() -> dict[str, tuple[float, float]]:
    return nav_map_to_close_map(load_mf_peer_nav())


def load_gilt_closes() -> dict[str, tuple[float, float]]:
    return nav_map_to_close_map(load_gilt_nav())


@lru_cache(maxsize=32)
def load_amfi_nav(code: int) -> dict[str, float]:
    parquet = _load_nav_parquet(MF_DIR / f"{int(code)}.parquet")
    if parquet:
        return parquet
    if not SHIELD_FUNDS_JSON.exists():
        return {}
    with open(SHIELD_FUNDS_JSON, encoding="utf-8") as fh:
        payload = json.load(fh)
    fund = (payload.get("funds") or {}).get(str(int(code))) or {}
    raw = fund.get("nav") or {}
    return {str(k)[:10]: float(v) for k, v in raw.items() if v and float(v) > 0}


def load_amfi_closes(code: int) -> dict[str, tuple[float, float]]:
    return nav_map_to_close_map(load_amfi_nav(code))


def peer_methodology() -> str:
    names = "; ".join(f"{row['name']} ({row['amfi_code']})" for row in POPULAR_MF_PEER)
    return (
        "Popular MF average is an equal-weight daily-return composite of six "
        "Direct Growth schemes, AMFI NAVs via mfapi.in: " + names + ". "
        "Liquid / G-Sec is 50/50 Nippon India Liquid BeES and ICICI Prudential "
        f"Gilt Fund Direct Growth ({GILT_FUND['amfi_code']})."
    )
