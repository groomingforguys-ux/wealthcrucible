"""
Real-Time Multi-Client Valuation Engine
========================================
Continuously values N client portfolios using a single centralized
market data feed. Zero broker API dependency.

Math: V(t) = H · p(t)
  H = N×M holdings matrix (from IBOR)
  p = M×1 price vector (from TrueData / Redis)
  V = N×1 portfolio values

Performance: < 1ms for 500 clients × 30 tickers (NumPy matmul)
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import numpy as np

from src.crucible.prices import load_latest_prices
from src.db.models import ClientAccount, ClientTaxLotRow, IborHolding
from src.db.session import session_scope

logger = logging.getLogger(__name__)

# ─── Mandate Target Weights ─────────────────────────────────────────
# Pulled from pipeline_engine.py MANDATE_DEFINITIONS target allocations.
# Keys are mandate internal_basket identifiers.

MANDATE_TARGET_WEIGHTS: dict[str, dict[str, float]] = {
    "SHIELD": {
        "TCS": 0.08, "INFY": 0.07, "HDFCBANK": 0.10, "RELIANCE": 0.10,
        "ITC": 0.08, "BHARTIARTL": 0.07, "GSEC10YETF": 0.35, "GOLDBEES": 0.15,
    },
    "CORE": {
        "TCS": 0.15, "INFY": 0.12, "RELIANCE": 0.18, "HDFCBANK": 0.18,
        "BHARTIARTL": 0.07, "GSEC10YETF": 0.20, "GOLDBEES": 0.10,
    },
    "EDGE": {
        "TCS": 0.15, "INFY": 0.15, "RELIANCE": 0.20, "HDFCBANK": 0.15,
        "BHARTIARTL": 0.10, "TITAN": 0.10, "GSEC10YETF": 0.10, "GOLDBEES": 0.05,
    },
}

# Mandate key → basket mapping (mirrors pipeline_engine.py MANDATE_DEFINITIONS)
MANDATE_KEY_TO_BASKET = {
    "AKSH": "SHIELD",
    "SAMANVAY": "CORE",
    "TEJAS": "EDGE",
    "HNI_SHIELD": "SHIELD",
}

DEFAULT_UNIVERSE = [
    "TCS", "INFY", "RELIANCE", "HDFCBANK", "ITC",
    "BHARTIARTL", "TITAN", "GSEC10YETF", "GOLDBEES",
    "SUNPHARMA", "ICICIBANK", "KOTAKBANK", "BAJFINANCE",
    "LT", "HINDUNILVR", "HCLTECH",
]


def resolve_mandate_basket(last_basket: str | None) -> str:
    """Map stored mandate (SHIELD/CORE/EDGE or AKSH/SAMANVAY/TEJAS) to target-weight key."""
    if not last_basket:
        return "CORE"
    key = last_basket.upper()
    if key in MANDATE_TARGET_WEIGHTS:
        return key
    return MANDATE_KEY_TO_BASKET.get(key, "CORE")


def refresh_ibor_holdings(client_id: str) -> list[dict]:
    """
    Materialize aggregate holdings from granular tax lots.
    Called after: fill settlement, AA sync, corporate action.

    Aggregates all non-exhausted ClientTaxLotRow entries per ticker
    into a single IborHolding row, then caches to Redis.
    """
    with session_scope() as session:
        lots = (
            session.query(ClientTaxLotRow)
            .filter_by(client_id=client_id, is_exhausted=False)
            .all()
        )

        aggregated: dict[str, dict] = {}
        for lot in lots:
            if lot.ticker not in aggregated:
                aggregated[lot.ticker] = {
                    "total_qty": 0,
                    "total_cost_basis": 0.0,
                    "lots_count": 0,
                }
            agg = aggregated[lot.ticker]
            agg["total_qty"] += lot.quantity
            agg["total_cost_basis"] += lot.quantity * lot.purchase_price
            agg["lots_count"] += 1

        # Upsert IborHolding rows
        for ticker, agg in aggregated.items():
            existing = (
                session.query(IborHolding)
                .filter_by(client_id=client_id, ticker=ticker)
                .one_or_none()
            )
            avg_cost = (
                agg["total_cost_basis"] / agg["total_qty"]
                if agg["total_qty"] > 0
                else 0
            )
            if existing:
                existing.total_qty = agg["total_qty"]
                existing.avg_cost_price = avg_cost
                existing.total_cost_basis = agg["total_cost_basis"]
                existing.source_lots_count = agg["lots_count"]
                existing.last_refreshed_at = datetime.now(timezone.utc)
            else:
                session.add(IborHolding(
                    client_id=client_id,
                    ticker=ticker,
                    total_qty=agg["total_qty"],
                    avg_cost_price=avg_cost,
                    total_cost_basis=agg["total_cost_basis"],
                    source_lots_count=agg["lots_count"],
                ))

        # Remove holdings for tickers no longer held
        current_tickers = set(aggregated.keys())
        if current_tickers:
            stale = (
                session.query(IborHolding)
                .filter_by(client_id=client_id)
                .filter(~IborHolding.ticker.in_(current_tickers))
                .all()
            )
        else:
            stale = (
                session.query(IborHolding)
                .filter_by(client_id=client_id)
                .all()
            )
        for s in stale:
            session.delete(s)

    # Cache to Redis
    _cache_ibor_to_redis(client_id, aggregated)

    logger.info(
        "[IBOR] Refreshed holdings for %s: %d tickers, %d total lots",
        client_id,
        len(aggregated),
        sum(a["lots_count"] for a in aggregated.values()),
    )
    return [
        {"ticker": t, **agg}
        for t, agg in aggregated.items()
    ]


def _cache_ibor_to_redis(client_id: str, aggregated: dict[str, dict]) -> None:
    """Push materialized holdings to Redis for sub-ms access."""
    try:
        from src.db.redis import _get_redis
        r = _get_redis()
        key = f"ibor:{client_id}"
        r.delete(key)
        if aggregated:
            mapping = {t: str(agg["total_qty"]) for t, agg in aggregated.items()}
            r.hset(key, mapping=mapping)
    except Exception as exc:
        logger.debug("[IBOR] Redis cache update skipped: %s", exc)


def safe_refresh_ibor_holdings(client_id: str) -> list[dict]:
    """Refresh IBOR without raising — used on ingest/settlement write paths."""
    try:
        return refresh_ibor_holdings(client_id)
    except Exception as exc:
        logger.warning("[IBOR] Refresh failed for %s: %s", client_id, exc)
        return []


def exhaust_lots_fifo(session: Any, client_id: str, ticker: str, qty_to_exhaust: int) -> int:
    """
    FIFO-exhaust non-exhausted tax lots for a ticker.
    Returns unmatched quantity (shortfall vs requested).
    """
    remaining = max(0, int(qty_to_exhaust))
    if remaining <= 0:
        return 0

    lots = (
        session.query(ClientTaxLotRow)
        .filter_by(client_id=client_id, ticker=ticker, is_exhausted=False)
        .order_by(ClientTaxLotRow.purchase_date.asc(), ClientTaxLotRow.id.asc())
        .all()
    )
    for lot in lots:
        if remaining <= 0:
            break
        if lot.quantity <= remaining:
            remaining -= lot.quantity
            lot.is_exhausted = True
        else:
            lot.quantity -= remaining
            remaining = 0
    return remaining


def load_ibor_from_redis(client_id: str) -> dict[str, int]:
    """Load cached holdings vector from Redis (fast path)."""
    try:
        from src.db.redis import _get_redis
        r = _get_redis()
        raw = r.hgetall(f"ibor:{client_id}")
        if raw:
            return {k: int(v) for k, v in raw.items()}
    except Exception:
        pass
    return {}


def build_holdings_matrix(
    client_ids: list[str],
    universe_tickers: list[str],
) -> np.ndarray:
    """
    Build sparse N×M holdings matrix from Redis ibor:{client_id} with Postgres fallback.
    Row i = client_ids[i], Col j = universe_tickers[j].
    """
    ticker_idx = {t: j for j, t in enumerate(universe_tickers)}
    cid_idx = {cid: i for i, cid in enumerate(client_ids)}
    N = len(client_ids)
    M = len(universe_tickers)
    H = np.zeros((N, M), dtype=np.float64)

    missing_ids: list[str] = []
    for cid in client_ids:
        cached = load_ibor_from_redis(cid)
        if cached:
            i = cid_idx[cid]
            for ticker, qty in cached.items():
                j = ticker_idx.get(ticker)
                if j is not None:
                    H[i, j] = float(qty)
        else:
            missing_ids.append(cid)

    if missing_ids:
        with session_scope() as session:
            holdings = (
                session.query(IborHolding)
                .filter(IborHolding.client_id.in_(missing_ids))
                .all()
            )
            for h in holdings:
                i = cid_idx.get(h.client_id)
                j = ticker_idx.get(h.ticker)
                if i is not None and j is not None:
                    H[i, j] = float(h.total_qty)

    return H


def get_client_mandate_basket(client_id: str) -> str | None:
    """Look up the client's assigned mandate basket (SHIELD/CORE/EDGE)."""
    try:
        with session_scope() as session:
            account = (
                session.query(ClientAccount)
                .filter_by(client_id=client_id)
                .one_or_none()
            )
            if account and account.last_basket:
                return resolve_mandate_basket(account.last_basket)
    except Exception:
        pass
    return None


def value_single_portfolio(
    client_id: str,
    live_prices: dict[str, float] | None = None,
) -> dict[str, Any]:
    """
    Compute full valuation snapshot for a single client.
    Returns portfolio value, per-ticker P&L, weights, and drift.
    """
    with session_scope() as session:
        db_holdings = (
            session.query(IborHolding)
            .filter_by(client_id=client_id)
            .all()
        )
        account = (
            session.query(ClientAccount)
            .filter_by(client_id=client_id)
            .one_or_none()
        )
        basket = resolve_mandate_basket(
            account.last_basket if account else None
        )
        holdings = [
            {
                "ticker": h.ticker,
                "total_qty": h.total_qty,
                "avg_cost_price": h.avg_cost_price,
                "total_cost_basis": h.total_cost_basis,
            }
            for h in db_holdings
        ]

    if not holdings:
        return {
            "client_id": client_id,
            "portfolio_value_inr": 0.0,
            "holdings": [],
            "absolute_drift_pct": 0.0,
            "rebalance_needed": False,
            "valued_at": datetime.now(timezone.utc).isoformat(),
        }

    tickers = [h["ticker"] for h in holdings]
    if not live_prices:
        live_prices, _ = load_latest_prices(tickers)

    # Determine mandate target weights
    target_weights = MANDATE_TARGET_WEIGHTS.get(basket, MANDATE_TARGET_WEIGHTS["CORE"])

    # Compute per-holding metrics
    portfolio_value = 0.0
    holding_snapshots = []
    for h in holdings:
        ltp = live_prices.get(h["ticker"], 0.0)
        current_value = h["total_qty"] * ltp
        portfolio_value += current_value
        holding_snapshots.append({
            "ticker": h["ticker"],
            "qty": h["total_qty"],
            "avg_cost": h["avg_cost_price"],
            "ltp": ltp,
            "current_value_inr": round(current_value, 2),
            "unrealized_pnl_inr": round(current_value - h["total_cost_basis"], 2),
            "unrealized_pnl_pct": round(
                ((current_value - h["total_cost_basis"]) / h["total_cost_basis"]) * 100, 2
            ) if h["total_cost_basis"] > 0 else 0.0,
        })

    # Drift includes unheld target names: |w_current - w*| over the full mandate.
    held_tickers = {snap["ticker"] for snap in holding_snapshots}
    total_drift = 0.0
    for snap in holding_snapshots:
        current_weight = snap["current_value_inr"] / portfolio_value if portfolio_value > 0 else 0
        target_weight = target_weights.get(snap["ticker"], 0.0)
        drift = abs(current_weight - target_weight)
        snap["current_weight_pct"] = round(current_weight * 100, 2)
        snap["target_weight_pct"] = round(target_weight * 100, 2)
        snap["drift_pct"] = round(drift * 100, 2)
        total_drift += drift

    for ticker, target_weight in target_weights.items():
        if ticker in held_tickers:
            continue
        total_drift += target_weight
        ltp = live_prices.get(ticker, 0.0)
        holding_snapshots.append({
            "ticker": ticker,
            "qty": 0,
            "avg_cost": 0.0,
            "ltp": ltp,
            "current_value_inr": 0.0,
            "unrealized_pnl_inr": 0.0,
            "unrealized_pnl_pct": 0.0,
            "current_weight_pct": 0.0,
            "target_weight_pct": round(target_weight * 100, 2),
            "drift_pct": round(target_weight * 100, 2),
        })

    return {
        "client_id": client_id,
        "mandate": basket,
        "portfolio_value_inr": round(portfolio_value, 2),
        "total_cost_basis_inr": round(sum(h["total_cost_basis"] for h in holdings), 2),
        "absolute_drift_pct": round(total_drift * 100, 2),
        "rebalance_needed": total_drift > 0.025,
        "holdings": holding_snapshots,
        "valued_at": datetime.now(timezone.utc).isoformat(),
    }


def value_all_portfolios(
    client_ids: list[str],
    universe_tickers: list[str],
    live_prices: dict[str, float] | None = None,
    prev_close_prices: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    """
    Compute portfolio values, day P&L, and drift for all clients
    in a single vectorized pass.

    V = H @ p  (matrix multiplication, < 1ms for 500×30)
    """
    if not client_ids:
        return []

    if not live_prices:
        live_prices, _ = load_latest_prices(universe_tickers)
    if not prev_close_prices:
        prev_close_prices = live_prices  # Fallback: no intraday P&L

    # Build price vectors aligned to universe_tickers order
    p_live = np.array(
        [live_prices.get(t, 0.0) for t in universe_tickers],
        dtype=np.float64,
    )
    p_prev = np.array(
        [prev_close_prices.get(t, 0.0) for t in universe_tickers],
        dtype=np.float64,
    )

    # Build N×M holdings matrix
    H = build_holdings_matrix(client_ids, universe_tickers)

    # Vectorized valuation: V = H @ p
    V = H @ p_live          # N×1 portfolio values
    V_prev = H @ p_prev     # N×1 previous close values
    day_pnl = V - V_prev    # N×1 day P&L

    # Load mandate assignments for drift computation
    mandate_map: dict[str, str] = {}
    try:
        with session_scope() as session:
            accounts = (
                session.query(ClientAccount)
                .filter(ClientAccount.client_id.in_(client_ids))
                .all()
            )
            for acc in accounts:
                mandate_map[acc.client_id] = resolve_mandate_basket(acc.last_basket)
    except Exception:
        pass

    # Build target weight vectors per mandate type
    mandate_target_vectors: dict[str, np.ndarray] = {}
    for mandate_key, weights in MANDATE_TARGET_WEIGHTS.items():
        w = np.array(
            [weights.get(t, 0.0) for t in universe_tickers],
            dtype=np.float64,
        )
        mandate_target_vectors[mandate_key] = w

    results = []
    for i, cid in enumerate(client_ids):
        portfolio_value = float(V[i])
        if portfolio_value <= 0:
            continue

        # Current weight vector
        ticker_values = H[i] * p_live
        current_weights = ticker_values / portfolio_value

        # Target weight vector for this client's mandate
        basket = mandate_map.get(cid, "CORE")
        target_w = mandate_target_vectors.get(basket, mandate_target_vectors["CORE"])

        # Absolute drift = sum of |current - target|
        drift = float(np.sum(np.abs(current_weights - target_w)))

        results.append({
            "client_id": cid,
            "mandate": basket,
            "portfolio_value_inr": round(portfolio_value, 2),
            "day_pnl_inr": round(float(day_pnl[i]), 2),
            "day_pnl_pct": round(
                float(day_pnl[i]) / float(V_prev[i]) * 100, 2
            ) if V_prev[i] > 0 else 0.0,
            "absolute_drift_pct": round(drift * 100, 2),
            "rebalance_needed": drift > 0.025,
            "valued_at": datetime.now(timezone.utc).isoformat(),
        })

    logger.info(
        "[ValEngine] Valued %d portfolios in single matmul pass. "
        "Drift alerts: %d",
        len(results),
        sum(1 for r in results if r["rebalance_needed"]),
    )
    return results
