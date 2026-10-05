"""Fetch AMFI Direct-Growth NAVs and write the popular-MF peer parquet/JSON."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.backtest.mf_peer import (  # noqa: E402
    AMFI_BASE_URL,
    GILT_FUND,
    GILT_PARQUET,
    MF_DIR,
    MF_PEER_JSON,
    MF_PEER_PARQUET,
    POPULAR_MF_PEER,
    SHIELD_FUNDS_JSON,
    build_equal_weight_nav,
    write_nav_parquet,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("MFPeerIngest")


def fetch_nav_history(scheme_code: int, name: str) -> dict[str, float]:
    url = f"{AMFI_BASE_URL}/{scheme_code}"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    nav_map: dict[str, float] = {}
    for entry in data.get("data") or []:
        try:
            day = datetime.strptime(entry["date"], "%d-%m-%Y").strftime("%Y-%m-%d")
            nav = float(entry["nav"])
        except (ValueError, KeyError, TypeError):
            continue
        if nav > 0:
            nav_map[day] = nav
    logger.info("%s (%s): %s NAV points", name, scheme_code, len(nav_map))
    return nav_map


def main() -> None:
    fund_navs: dict[str, dict[str, float]] = {}
    constituents: list[dict] = []
    for row in POPULAR_MF_PEER:
        nav_map = fetch_nav_history(int(row["amfi_code"]), str(row["name"]))
        if len(nav_map) < 252:
            raise RuntimeError(f"Too few NAVs for {row['name']}: {len(nav_map)}")
        fund_navs[str(row["amfi_code"])] = nav_map
        write_nav_parquet(MF_DIR / f"{row['amfi_code']}.parquet", str(row["ticker"]), nav_map)
        dates = sorted(nav_map)
        constituents.append(
            {
                "amfi_code": row["amfi_code"],
                "ticker": row["ticker"],
                "name": row["name"],
                "weight": row["weight"],
                "first_nav": dates[0],
                "last_nav": dates[-1],
                "points": len(dates),
            }
        )

    gilt_nav = fetch_nav_history(int(GILT_FUND["amfi_code"]), str(GILT_FUND["name"]))
    if len(gilt_nav) < 252:
        raise RuntimeError(f"Too few gilt NAVs: {len(gilt_nav)}")
    write_nav_parquet(GILT_PARQUET, str(GILT_FUND["ticker"]), gilt_nav)
    gilt_dates = sorted(gilt_nav)

    composite = build_equal_weight_nav(fund_navs)
    write_nav_parquet(MF_PEER_PARQUET, "MF_PEER", composite)
    composite_dates = sorted(composite)

    payload = {
        "source": "AMFI India NAVs via https://api.mfapi.in/mf/{schemeCode}",
        "methodology": (
            "Equal-weight daily-return composite of the Direct Growth schemes below. "
            "A fund enters the average on the session after its first NAV."
        ),
        "asof_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "constituents": constituents,
        "gilt": {
            "amfi_code": GILT_FUND["amfi_code"],
            "ticker": GILT_FUND["ticker"],
            "name": GILT_FUND["name"],
            "first_nav": gilt_dates[0],
            "last_nav": gilt_dates[-1],
            "points": len(gilt_dates),
        },
        "composite_first": composite_dates[0],
        "composite_last": composite_dates[-1],
        "composite_points": len(composite_dates),
        "composite_nav": composite,
        "gilt_nav": gilt_nav,
    }
    MF_PEER_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(MF_PEER_JSON, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)
    logger.info(
        "Wrote %s (%s points %s → %s) and %s",
        MF_PEER_PARQUET,
        len(composite_dates),
        composite_dates[0],
        composite_dates[-1],
        MF_PEER_JSON,
    )
    ingest_shield_funds()


def ingest_shield_funds() -> None:
    published = ROOT / "data" / "sample_portfolio_published.json"
    with open(published, encoding="utf-8") as fh:
        baskets = json.load(fh)["baskets"]
    holdings = baskets.get("SHIELD", {}).get("holdings") or []
    funds: dict[str, dict] = {}
    for row in holdings:
        code = row.get("amfi_code")
        if not code:
            continue
        name = str(row.get("name") or code)
        nav_map = fetch_nav_history(int(code), name)
        if not nav_map:
            logger.warning("No AMFI NAVs for %s (%s)", name, code)
            continue
        write_nav_parquet(MF_DIR / f"{int(code)}.parquet", f"AMFI_{int(code)}", nav_map)
        dates = sorted(nav_map)
        funds[str(int(code))] = {
            "name": name,
            "amfi_code": int(code),
            "first_nav": dates[0],
            "last_nav": dates[-1],
            "points": len(dates),
            "nav": nav_map,
        }
    payload = {
        "source": "AMFI India NAVs via https://api.mfapi.in/mf/{schemeCode}",
        "asof_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "funds": funds,
    }
    SHIELD_FUNDS_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(SHIELD_FUNDS_JSON, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)
    logger.info("Wrote %s (%s SHIELD schemes)", SHIELD_FUNDS_JSON, len(funds))


if __name__ == "__main__":
    main()
