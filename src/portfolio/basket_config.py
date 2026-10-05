"""
Core-Satellite Basket Configuration
=====================================
Defines the per-basket universe restrictions, constraint overrides, and
rebalancing cadence that implement the Core-Satellite architecture.

Architecture:
  SHIELD (Core Layer)   → Nifty 500, conservative, 8-10 holdings, tight caps
  CORE   (Core Layer)   → Nifty 500, balanced, 10-15 holdings, standard caps
  EDGE   (Satellite)    → Nifty 50 ONLY, concentrated, 5-8 holdings, loose caps

The constraint IS the alpha — keeping the satellite restricted to Nifty 50
and ≤8 stocks prevents over-diversification that kills concentrated returns.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Literal


class UniverseFilter(str, Enum):
    """Which index universe to draw from for a basket."""
    NIFTY_50 = "NIFTY_50"       # Top 50 blue-chips — high liquidity, low impact cost
    NIFTY_100 = "NIFTY_100"     # Top 100 — large-caps
    NIFTY_200 = "NIFTY_200"     # Large + mid-caps
    NIFTY_500 = "NIFTY_500"     # Full universe — broad diversification


@dataclass(frozen=True)
class BasketConstraints:
    """
    Constraint set for a single basket.

    Frozen dataclass ensures these are immutable at runtime —
    no accidental loosening of risk limits.
    """
    # Universe restriction
    universe: UniverseFilter

    # Position limits
    max_position_weight: float       # Max single-stock weight (0-1)
    max_sector_weight: float         # Max sector concentration (0-1)
    max_holdings: int                # Maximum number of stocks in basket

    # Turnover control
    max_turnover_per_rebalance: float  # Max weight change per rebalance cycle
    hysteresis_delta_pct: float        # Replacement must beat incumbent by this %

    # Rebalance cadence (in days)
    rebalance_interval_days: int       # Minimum days between rebalances

    # Architecture role
    layer: Literal["core", "satellite"]  # Which layer this basket belongs to


# ═══════════════════════════════════════════════════════════════
#  BASKET CONFIGURATION — The Crucible Core-Satellite Defaults
# ═══════════════════════════════════════════════════════════════

BASKET_CONFIG: dict[str, BasketConstraints] = {
    # ── SHIELD — Conservative Core ──────────────────────────────
    # Low-volatility, quality-tilted holdings from the broad universe.
    # The "never lose sleep" layer for risk-averse capital.
    "SHIELD": BasketConstraints(
        universe=UniverseFilter.NIFTY_500,
        max_position_weight=0.08,      # Tight 8% cap — no single stock dominance
        max_sector_weight=0.25,        # Strict sector diversification
        max_holdings=10,               # Focused but diversified
        max_turnover_per_rebalance=0.20,
        hysteresis_delta_pct=15.0,     # Standard hysteresis
        rebalance_interval_days=30,    # Monthly — cost-efficient for India's STT
        layer="core",
    ),

    # ── CORE — Balanced Core ────────────────────────────────────
    # Full factor exposure (momentum + quality + value + low-vol).
    # The institutional backbone of the portfolio.
    "CORE": BasketConstraints(
        universe=UniverseFilter.NIFTY_500,
        max_position_weight=0.10,      # Standard 10% cap
        max_sector_weight=0.30,        # Moderate sector tolerance
        max_holdings=15,               # Diversification benefits plateau here
        max_turnover_per_rebalance=0.20,
        hysteresis_delta_pct=15.0,
        rebalance_interval_days=30,    # Monthly
        layer="core",
    ),

    # ── EDGE — Concentrated Satellite (High-Conviction Alpha Layer) ──
    # High-conviction, momentum-tilted picks from NIFTY 50 ONLY.
    # This is where concentrated alpha lives.
    #
    # CRITICAL: Universe is restricted to Nifty 50.
    # The moment you open this to Nifty 200+, you've recreated
    # the core with more risk. The constraint IS the alpha.
    "EDGE": BasketConstraints(
        universe=UniverseFilter.NIFTY_50,   # ← THE KEY RESTRICTION
        max_position_weight=0.15,      # Looser — allows meaningful conviction bets
        max_sector_weight=0.35,        # Slightly looser to capture sectoral momentum
        max_holdings=8,                # Hard cap — concentrated by design
        max_turnover_per_rebalance=0.25,
        hysteresis_delta_pct=20.0,     # Stricter — high bar to swap conviction names
        rebalance_interval_days=14,    # Bi-weekly — tighter cadence for liquid large-caps
        layer="satellite",
    ),
}


def get_basket_constraints(basket: str) -> BasketConstraints:
    """
    Get the constraint set for a basket.

    Parameters
    ----------
    basket : str
        One of "SHIELD", "CORE", "EDGE".

    Returns
    -------
    BasketConstraints
        Immutable constraint configuration for that basket.

    Raises
    ------
    ValueError
        If basket name is not recognized.
    """
    if basket not in BASKET_CONFIG:
        raise ValueError(
            f"Unknown basket '{basket}'. Valid baskets: {list(BASKET_CONFIG.keys())}"
        )
    return BASKET_CONFIG[basket]


def filter_universe_for_basket(
    universe: list[dict],
    basket: str,
    nifty_50_tickers: set[str] | None = None,
    nifty_100_tickers: set[str] | None = None,
    nifty_200_tickers: set[str] | None = None,
) -> list[dict]:
    """
    Filter the universe to only include stocks eligible for a given basket.

    For EDGE (satellite), this restricts to Nifty 50 constituents only.
    For SHIELD/CORE, the full Nifty 500 universe passes through.

    Parameters
    ----------
    universe : list[dict]
        Full universe of stock data dicts (must contain 'ticker' key).
    basket : str
        Target basket name.
    nifty_50_tickers : set[str], optional
        Current Nifty 50 constituent tickers. Required if basket uses NIFTY_50 filter.

    Returns
    -------
    list[dict]
        Filtered universe.
    """
    config = get_basket_constraints(basket)

    if config.universe == UniverseFilter.NIFTY_500:
        # Full universe — no filtering needed
        return universe

    if config.universe == UniverseFilter.NIFTY_50:
        if nifty_50_tickers is None:
            raise ValueError(
                f"Basket '{basket}' requires Nifty 50 constituents but nifty_50_tickers was not provided."
            )
        return [s for s in universe if s.get("ticker") in nifty_50_tickers]

    if config.universe == UniverseFilter.NIFTY_100:
        if nifty_100_tickers is None:
            raise ValueError(
                f"Basket '{basket}' requires Nifty 100 constituents but nifty_100_tickers was not provided."
            )
        return [s for s in universe if s.get("ticker") in nifty_100_tickers]

    if config.universe == UniverseFilter.NIFTY_200:
        if nifty_200_tickers is None:
            raise ValueError(
                f"Basket '{basket}' requires Nifty 200 constituents but nifty_200_tickers was not provided."
            )
        return [s for s in universe if s.get("ticker") in nifty_200_tickers]

    return universe
