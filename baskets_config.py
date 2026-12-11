"""
Sikka Wealth Basket Configuration
==================================
Python mirror of specs/sikka_v1/baskets_v1.json (schema sikka.baskets.v1,
weights as of 2026-11-26). Defines the 13 selected funds/sleeves and the
three model baskets with their equity targets, rebalance cadence, and
drift bands.

Basket policy (per mandate):
  - Aggressive   : 80% equity target, annual rebalance check, 5.0 pp drift band
  - Balanced     : 55% equity target, quarterly rebalance check, 3.0 pp drift band
  - Conservative : 35% equity target, monthly rebalance check, 2.0 pp drift band

Weights are percent of basket, direct-growth plans only. The separate
25-stock folio is excluded from basket weights.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# ─── Global backtest constants (deterministic) ──────────────────────────────

RISK_FREE_RATE_ANNUAL = 0.065        # 6.5% RBI 91d T-Bill
TRADING_DAYS_PER_YEAR = 252
INITIAL_CAPITAL_INR = 1_000_000.0    # ₹10 lakh notional for clean scaling

# Estimated transaction + statutory cost on one-way traded value.
# 10 bps market-impact/spread estimate + 0.5 bps stamp duty on purchases.
TRANSACTION_COST_BPS = 10.0
STATUTORY_BPS = 0.5

SLEEVES = [
    "core_equity",
    "small_cap_satellite",
    "ballast",
    "real_assets",
    "diversifier",
    "yield",
]


@dataclass(frozen=True)
class Fund:
    id: str
    name: str
    amc: str | None
    sleeve: str
    amfi_code: int | None          # None for the listed InvIT
    symbol: str                    # panel symbol: AMFI_<code> or NSE ticker
    expense_ratio_direct_pct: float | None
    exit_load_rate_pct: float | None = None
    exit_load_within_days: int | None = None
    weights_by_basket: dict = field(default_factory=dict)  # basket_id -> pct

    @property
    def exit_load(self) -> tuple[float, int] | None:
        if self.exit_load_rate_pct and self.exit_load_within_days:
            return self.exit_load_rate_pct, self.exit_load_within_days
        return None


# ─── The 13 selected funds / sleeves ────────────────────────────────────────
# AMFI scheme codes are Direct Plan - Growth options (verified via AMFI/mfapi.in).

FUNDS: dict[str, Fund] = {
    f.id: f
    for f in [
        Fund("old_bridge_focused", "Old Bridge Focused Fund", "Old Bridge Mutual Fund",
             "core_equity", 152358, "AMFI_152358", 0.79,
             weights_by_basket={"aggressive": 15.0, "balanced": 15.0, "conservative": 5.0}),
        Fund("bajaj_finserv_flexi_cap", "Bajaj Finserv Flexi Cap Fund", "Bajaj Finserv Mutual Fund",
             "core_equity", 151895, "AMFI_151895", 0.47,
             weights_by_basket={"aggressive": 12.5, "balanced": 10.0, "conservative": 7.5}),
        Fund("abakkus_flexi_cap", "Abakkus Flexi Cap Fund", "Abakkus Mutual Fund",
             "core_equity", 154043, "AMFI_154043", 0.41,
             weights_by_basket={"aggressive": 10.0, "balanced": 10.0, "conservative": 0.0}),
        Fund("parag_parikh_flexi_cap", "Parag Parikh Flexi Cap Fund", "PPFAS Mutual Fund",
             "core_equity", 122639, "AMFI_122639", 0.52,
             exit_load_rate_pct=2.0, exit_load_within_days=365,
             weights_by_basket={"aggressive": 10.0, "balanced": 7.5, "conservative": 7.5}),
        Fund("icici_prudential_dividend_yield", "ICICI Prudential Dividend Yield Fund",
             "ICICI Prudential Mutual Fund", "core_equity", 129312, "AMFI_129312", 0.57,
             weights_by_basket={"aggressive": 0.0, "balanced": 0.0, "conservative": 10.0}),
        Fund("dsp_small_cap", "DSP Small Cap Fund", "DSP Mutual Fund",
             "small_cap_satellite", 119212, "AMFI_119212", 0.66,
             weights_by_basket={"aggressive": 10.0, "balanced": 5.0, "conservative": 0.0}),
        Fund("bandhan_small_cap", "Bandhan Small Cap Fund", "Bandhan Mutual Fund",
             "small_cap_satellite", 147946, "AMFI_147946", 0.43,
             weights_by_basket={"aggressive": 10.0, "balanced": 7.5, "conservative": 0.0}),
        Fund("groww_small_cap", "Groww Small Cap Fund", "Groww Mutual Fund",
             "small_cap_satellite", 154063, "AMFI_154063", 1.02,
             weights_by_basket={"aggressive": 7.5, "balanced": 0.0, "conservative": 0.0}),
        Fund("kotak_arbitrage", "Kotak Arbitrage Fund", "Kotak Mahindra Mutual Fund",
             "ballast", 119771, "AMFI_119771", 0.33,
             weights_by_basket={"aggressive": 0.0, "balanced": 20.0, "conservative": 17.5}),
        Fund("axis_income_plus_arbitrage_passive_fof", "Axis Income Plus Arbitrage Passive FoF",
             "Axis Mutual Fund", "ballast", 153924, "AMFI_153924", 0.05,
             weights_by_basket={"aggressive": 0.0, "balanced": 0.0, "conservative": 15.0}),
        Fund("edelweiss_nifty_reits_and_realty_index", "Edelweiss Nifty REITs & Realty Index Fund",
             "Edelweiss Mutual Fund", "real_assets", 154548, "AMFI_154548", 0.30,
             weights_by_basket={"aggressive": 15.0, "balanced": 15.0, "conservative": 15.0}),
        Fund("mirae_asset_gold_silver_passive_fof", "Mirae Asset Gold Silver Passive FoF",
             "Mirae Asset Mutual Fund", "diversifier", 153812, "AMFI_153812", 0.09,
             weights_by_basket={"aggressive": 10.0, "balanced": 10.0, "conservative": 15.0}),
        Fund("raajmarg_invit", "Raajmarg InvIT", None, "yield", None, "RIIT", None,
             weights_by_basket={"aggressive": 0.0, "balanced": 0.0, "conservative": 7.5}),
    ]
}


@dataclass(frozen=True)
class Basket:
    id: str
    name: str
    equity_target_pct: float                 # look-through equity target
    rebalance_cadence: str                   # "annual" | "quarterly" | "monthly"
    drift_band_pct_points: float             # sleeve drift band that triggers rebalance
    sleeve_mix_pct: dict                     # sleeve -> target pct of basket
    fund_weights: dict                       # fund_id -> target pct of basket

    def sleeve_of(self, fund_id: str) -> str:
        return FUNDS[fund_id].sleeve


BASKETS: dict[str, Basket] = {
    b.id: b
    for b in [
        Basket(
            id="aggressive",
            name="Aggressive",
            equity_target_pct=80.0,
            rebalance_cadence="annual",
            drift_band_pct_points=5.0,
            sleeve_mix_pct={
                "core_equity": 47.5,
                "small_cap_satellite": 27.5,
                "ballast": 0.0,
                "real_assets": 15.0,
                "diversifier": 10.0,
                "yield": 0.0,
            },
            fund_weights={
                "old_bridge_focused": 15.0,
                "bajaj_finserv_flexi_cap": 12.5,
                "abakkus_flexi_cap": 10.0,
                "parag_parikh_flexi_cap": 10.0,
                "dsp_small_cap": 10.0,
                "bandhan_small_cap": 10.0,
                "groww_small_cap": 7.5,
                "edelweiss_nifty_reits_and_realty_index": 15.0,
                "mirae_asset_gold_silver_passive_fof": 10.0,
            },
        ),
        Basket(
            id="balanced",
            name="Balanced",
            equity_target_pct=55.0,
            rebalance_cadence="quarterly",
            drift_band_pct_points=3.0,
            sleeve_mix_pct={
                "core_equity": 42.5,
                "small_cap_satellite": 12.5,
                "ballast": 20.0,
                "real_assets": 15.0,
                "diversifier": 10.0,
                "yield": 0.0,
            },
            fund_weights={
                "old_bridge_focused": 15.0,
                "bajaj_finserv_flexi_cap": 10.0,
                "abakkus_flexi_cap": 10.0,
                "parag_parikh_flexi_cap": 7.5,
                "dsp_small_cap": 5.0,
                "bandhan_small_cap": 7.5,
                "kotak_arbitrage": 20.0,
                "edelweiss_nifty_reits_and_realty_index": 15.0,
                "mirae_asset_gold_silver_passive_fof": 10.0,
            },
        ),
        Basket(
            id="conservative",
            name="Conservative",
            equity_target_pct=35.0,
            rebalance_cadence="monthly",
            drift_band_pct_points=2.0,
            sleeve_mix_pct={
                "core_equity": 30.0,
                "small_cap_satellite": 0.0,
                "ballast": 32.5,
                "real_assets": 15.0,
                "diversifier": 15.0,
                "yield": 7.5,
            },
            fund_weights={
                "old_bridge_focused": 5.0,
                "bajaj_finserv_flexi_cap": 7.5,
                "parag_parikh_flexi_cap": 7.5,
                "icici_prudential_dividend_yield": 10.0,
                "kotak_arbitrage": 17.5,
                "axis_income_plus_arbitrage_passive_fof": 15.0,
                "edelweiss_nifty_reits_and_realty_index": 15.0,
                "mirae_asset_gold_silver_passive_fof": 15.0,
                "raajmarg_invit": 7.5,
            },
        ),
    ]
}


def validate() -> None:
    """Cross-check config invariants against the sikka.baskets.v1 spec."""
    assert len(FUNDS) == 13, "exactly 13 funds/sleeves required"
    assert set(BASKETS) == {"aggressive", "balanced", "conservative"}
    for basket in BASKETS.values():
        assert abs(sum(basket.fund_weights.values()) - 100.0) < 1e-9, (
            f"{basket.id} fund weights must total 100.0"
        )
        assert abs(sum(basket.sleeve_mix_pct.values()) - 100.0) < 1e-9, (
            f"{basket.id} sleeve mix must total 100.0"
        )
        # sleeve mix must equal the sum of member fund weights
        derived: dict[str, float] = {s: 0.0 for s in SLEEVES}
        for fid, w in basket.fund_weights.items():
            fund = FUNDS[fid]
            assert abs(fund.weights_by_basket[basket.id] - w) < 1e-9, (
                f"{basket.id}/{fid} weight mismatch vs fund.weights_by_basket"
            )
            derived[fund.sleeve] += w
        for s in SLEEVES:
            assert abs(derived[s] - basket.sleeve_mix_pct[s]) < 1e-9, (
                f"{basket.id} sleeve mix mismatch for {s}"
            )
        assert basket.rebalance_cadence in {"annual", "quarterly", "monthly"}
        assert basket.drift_band_pct_points > 0


if __name__ == "__main__":
    validate()
    for b in BASKETS.values():
        print(f"{b.id:<12} equity_target={b.equity_target_pct:>4.0f}%  "
              f"cadence={b.rebalance_cadence:<9} band={b.drift_band_pct_points}pp  "
              f"funds={len(b.fund_weights)}")
    print("baskets_config OK — 13 funds, 3 baskets, all invariants hold")
