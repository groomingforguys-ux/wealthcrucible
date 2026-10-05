"""Published SHIELD / CORE / EDGE catalog helpers."""

from __future__ import annotations

from typing import Any

from src.backtest.basket_harness import (
    holding_instrument_id,
    load_published_basket,
    resolve_ticker,
)

SECTOR_EXCLUSION_MAP: dict[str, tuple[str, ...]] = {
    "IT": ("information technology", "specialty tech", "consumer tech", "it & tech"),
    "FINANCIALS": ("financials", "banks", "nbfc"),
    "AUTO": ("automobile", "auto"),
    "METALS": ("metals", "mining", "hindalco"),
}

CASH_TICKERS = {"LIQUIDBEES"}


def basket_holdings(basket: str) -> list[dict[str, Any]]:
    published = load_published_basket(basket)
    return list(published.get("holdings") or [])


def model_weights_and_sectors(
    basket: str,
    excluded_sectors: list[str] | None = None,
    excluded_tickers: list[str] | None = None,
) -> tuple[dict[str, float], dict[str, str], dict[str, str]]:
    """Return (weights 0-1, sector_map, name_map) after client exclusions."""
    excluded_tickers_u = {resolve_ticker(t) for t in (excluded_tickers or [])}
    excluded_secs = {s.upper() for s in (excluded_sectors or []) if s and s.upper() != "NONE"}
    weights: dict[str, float] = {}
    sectors: dict[str, str] = {}
    names: dict[str, str] = {}

    for row in basket_holdings(basket):
        if row.get("listed") is False:
            continue
        ticker = holding_instrument_id(row)
        if not ticker:
            continue
        sector = str(row.get("sector") or row.get("category") or "Other")
        if ticker in excluded_tickers_u:
            continue
        if ticker in CASH_TICKERS:
            continue
        if _sector_excluded(sector, excluded_secs):
            continue
        wt = float(row.get("weight_pct") or 0.0) / 100.0
        if wt <= 0:
            continue
        weights[ticker] = weights.get(ticker, 0.0) + wt
        sectors[ticker] = sector
        names[ticker] = str(row.get("name") or ticker)

    total = sum(weights.values())
    if total <= 0:
        return {}, sectors, names
    weights = {t: w / total for t, w in weights.items()}
    return weights, sectors, names


def published_metrics(basket: str) -> dict[str, Any]:
    published = load_published_basket(basket)
    metrics = dict(published.get("metrics") or {})
    metrics["label"] = (
        f"Backtested published {basket} model. Not a return guarantee. "
        "Past performance is not indicative of future results."
    )
    metrics["rebalance_frequency"] = published.get("rebalance_frequency")
    metrics["benchmark"] = published.get("benchmark")
    metrics["min_investment_inr"] = published.get("min_investment_inr")
    return metrics


def _sector_excluded(sector: str, excluded: set[str]) -> bool:
    hay = sector.lower()
    for key in excluded:
        aliases = SECTOR_EXCLUSION_MAP.get(key, (key.lower(),))
        if any(alias in hay for alias in aliases):
            return True
    return False
