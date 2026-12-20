"""
Portfolio Macro Stress Test (`src/furnace/quant/stress_test.py`).

Takes a client's normalized holdings list (directly compatible with Sikka
Wealth's `ExternalHoldingLot` / CAS X-Ray output), maps each holding to
sector/asset-class betas strictly `<= as_of_date`, and evaluates standardized
macro shock scenarios using Layer 1 IRF + historical analog drawdowns.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Sequence

import numpy as np
import pandas as pd
from pydantic import BaseModel

from src.furnace.pit_store import PointInTimeStore
from src.furnace.quant.irf import run_lagged_shock_irf
from src.furnace.quant.regime import detect_macro_regime

# Scenario definitions: shock components expressed in sigma units of trailing macro series
SCENARIO_DEFINITIONS: dict[str, dict[str, Any]] = {
    "BRENT_PLUS_2SIGMA_USDINR_SPIKE": {
        "label": "Brent Crude +2σ & USD/INR Depreciation Spike",
        "shocks": {"BRENT_CRUDE": 2.0, "USD_INR": 1.5},
        "market_baseline_30d_pct": -6.5,
        "market_baseline_60d_pct": -8.5,
    },
    "FII_OUTFLOW_SHOCK": {
        "label": "Foreign Outflow & Equity Volatility Surge (US VIX proxy)",
        "shocks": {"US_VIX": 2.0, "USD_INR": 1.2},
        "market_baseline_30d_pct": -7.5,
        "market_baseline_60d_pct": -9.0,
    },
    "RBI_RATE_HIKE_100BPS": {
        "label": "Rate Tightening Shock (+1.5σ India/US 10Y Yields)",
        "shocks": {"US_10Y": 1.5, "INDIA_10Y": 1.5},
        "market_baseline_30d_pct": -4.5,
        "market_baseline_60d_pct": -6.0,
    },
    "GLOBAL_RISK_OFF": {
        "label": "Global Risk-Off & Dollar Strength",
        "shocks": {"US_VIX": 2.5, "DXY": 1.8},
        "market_baseline_30d_pct": -9.5,
        "market_baseline_60d_pct": -12.0,
    },
}

# Mapping from generic sector names to canonical Layer 1 index keys
_SECTOR_TO_PROXY: dict[str, str] = {
    "BANK": "NIFTY_BANK",
    "BANKS": "NIFTY_BANK",
    "BANKING": "NIFTY_BANK",
    "FINANCIAL": "NIFTY_BANK",
    "FINANCIALS": "NIFTY_BANK",
    "NBFC": "NIFTY_BANK",
    "IT": "NIFTY_IT",
    "TECH": "NIFTY_IT",
    "TECHNOLOGY": "NIFTY_IT",
    "SOFTWARE": "NIFTY_IT",
    "PHARMA": "NIFTY_PHARMA",
    "HEALTHCARE": "NIFTY_PHARMA",
    "AUTO": "NIFTY_AUTO",
    "AUTOMOBILE": "NIFTY_AUTO",
    "FMCG": "NIFTY_FMCG",
    "CONSUMER": "NIFTY_FMCG",
    "PAINTS": "NIFTY_FMCG",
    "ENERGY": "NIFTY_ENERGY",
    "OIL": "NIFTY_ENERGY",
    "OMC": "NIFTY_ENERGY",
    "METAL": "NIFTY_METAL",
    "METALS": "NIFTY_METAL",
    "INFRA": "NIFTY_INFRA",
    "REALTY": "NIFTY_INFRA",
    "REAL_ESTATE": "NIFTY_INFRA",
    "GOLD": "GOLDBEES",
    "SILVER": "SILVERBEES",
    "DEBT": "GILT5YBEES",
    "GILT": "GILT5YBEES",
    "LIQUID": "LIQUIDBEES",
    "ARBITRAGE": "LIQUIDBEES",
    "REIT": "GILT5YBEES",
    "INVIT": "GILT5YBEES",
}


class HoldingStressImpact(BaseModel):
    symbol_or_name: str
    asset_class: str
    proxy_sector: str
    current_value_inr: float
    weight_pct: float
    est_30d_return_pct: float
    est_60d_return_pct: float
    est_30d_pnl_inr: float
    est_60d_pnl_inr: float
    is_stabilizer: bool


class PortfolioStressTestResult(BaseModel):
    as_of_date: date
    scenario_id: str
    scenario_label: str
    active_regime: str
    total_value_inr: float
    expected_30d_pnl_inr: float
    expected_30d_pct: float
    expected_60d_pnl_inr: float
    expected_60d_pct: float
    hidden_macro_cluster_pct: float
    stabilizing_sleeve_value_inr: float
    stabilizing_sleeve_offset_60d_inr: float
    holdings_impact: list[HoldingStressImpact]
    methodology_note: str


def _resolve_proxy(holding: dict[str, Any]) -> tuple[str, bool]:
    asset_class = str(holding.get("asset_class", "MF")).upper()
    if asset_class in ("GOLD",):
        return "GOLDBEES", True
    if asset_class in ("DEBT",):
        return "GILT5YBEES", True
    if asset_class in ("REIT", "INVIT"):
        return "GILT5YBEES", True

    sec = str(holding.get("sector") or "").upper().strip()
    name = str(holding.get("name") or "").upper()
    sym = str(holding.get("symbol") or "").upper()

    if "GOLD" in name or "GOLD" in sym:
        return "GOLDBEES", True
    if "SILVER" in name or "SILVER" in sym:
        return "SILVERBEES", True
    if "ARBITRAGE" in name or "LIQUID" in name or "GILT" in name:
        return "LIQUIDBEES", True

    for key, proxy in _SECTOR_TO_PROXY.items():
        if key in sec or (not sec and key in name):
            is_stab = proxy in ("GOLDBEES", "SILVERBEES", "GILT5YBEES", "LIQUIDBEES")
            return proxy, is_stab

    return "NIFTY50", False


def _normalize_holding(item: Any) -> dict[str, Any]:
    if hasattr(item, "model_dump"):
        return item.model_dump()
    if isinstance(item, dict):
        return dict(item)
    raise TypeError(f"Unsupported holding type: {type(item).__name__}")


def stress_test_portfolio(
    holdings: Sequence[Any],
    scenario_id: str,
    as_of_date: date,
    store: PointInTimeStore | None = None,
) -> PortfolioStressTestResult:
    """Stress-test a portfolio under a macro shock scenario strictly `<= as_of_date`."""
    sid = scenario_id.upper().strip()
    if sid not in SCENARIO_DEFINITIONS:
        raise ValueError(
            f"Unknown scenario_id '{scenario_id}'. Valid: {sorted(SCENARIO_DEFINITIONS)}"
        )
    if not holdings:
        raise ValueError("holdings must contain at least one position.")

    st = store or PointInTimeStore()
    spec = SCENARIO_DEFINITIONS[sid]
    regime_info = detect_macro_regime(as_of_date, store=st)

    # Pre-compute IRF excess return adjustments per proxy sector
    all_proxies = [
        "NIFTY_BANK",
        "NIFTY_IT",
        "NIFTY_PHARMA",
        "NIFTY_AUTO",
        "NIFTY_FMCG",
        "NIFTY_ENERGY",
        "NIFTY_METAL",
        "NIFTY_INFRA",
        "GOLDBEES",
        "SILVERBEES",
        "GILT5YBEES",
        "LIQUIDBEES",
    ]
    excess_30: dict[str, float] = {p: 0.0 for p in all_proxies}
    excess_60: dict[str, float] = {p: 0.0 for p in all_proxies}

    for shock_var, sigma in spec["shocks"].items():
        try:
            irf = run_lagged_shock_irf(
                shock_var=shock_var,
                shock_sigma=float(sigma),
                target_sectors=all_proxies,
                as_of_date=as_of_date,
                store=st,
                horizons=(30, 60),
            )
            for p, pts in irf.sector_irfs.items():
                for pt in pts:
                    if pt.horizon_days == 30:
                        excess_30[p] += pt.point_estimate_pct
                    elif pt.horizon_days == 60:
                        excess_60[p] += pt.point_estimate_pct
        except (KeyError, ValueError):
            continue

    base30 = float(spec["market_baseline_30d_pct"])
    base60 = float(spec["market_baseline_60d_pct"])

    norm_holdings = [_normalize_holding(h) for h in holdings]
    total_val = sum(float(h.get("current_value", 0.0)) for h in norm_holdings)
    if total_val <= 0:
        raise ValueError("Total portfolio current_value must be > 0.")

    impacts: list[HoldingStressImpact] = []
    tot_pnl_30 = 0.0
    tot_pnl_60 = 0.0
    stab_val = 0.0
    stab_offset_60 = 0.0
    negative_sensitive_val = 0.0

    for h in norm_holdings:
        val = float(h.get("current_value", 0.0))
        wt = (val / total_val) * 100.0
        proxy, is_stab = _resolve_proxy(h)

        if is_stab:
            # Stabilizing sleeves do not absorb full equity beta drawdown
            if proxy == "LIQUIDBEES":
                r30, r60 = 0.5, 1.0
            elif proxy == "GILT5YBEES":
                r30 = 0.4 + 0.25 * excess_30.get(proxy, 0.0)
                r60 = 0.9 + 0.25 * excess_60.get(proxy, 0.0)
            else:  # Gold / Silver
                r30 = max(-5.0, min(12.0, 2.0 + 0.35 * excess_30.get(proxy, 0.0)))
                r60 = max(-6.0, min(16.0, 3.5 + 0.35 * excess_60.get(proxy, 0.0)))
        else:
            r30 = base30 + float(np.clip(excess_30.get(proxy, 0.0), -12.0, 12.0))
            r60 = base60 + float(np.clip(excess_60.get(proxy, 0.0), -15.0, 15.0))

        pnl30 = val * (r30 / 100.0)
        pnl60 = val * (r60 / 100.0)
        tot_pnl_30 += pnl30
        tot_pnl_60 += pnl60

        if is_stab:
            stab_val += val
            stab_offset_60 += max(0.0, pnl60)
        elif r60 <= base60:
            negative_sensitive_val += val

        impacts.append(
            HoldingStressImpact(
                symbol_or_name=str(h.get("symbol") or h.get("name") or h.get("isin")),
                asset_class=str(h.get("asset_class", "MF")).upper(),
                proxy_sector=proxy,
                current_value_inr=round(val, 2),
                weight_pct=round(wt, 2),
                est_30d_return_pct=round(r30, 2),
                est_60d_return_pct=round(r60, 2),
                est_30d_pnl_inr=round(pnl30, 2),
                est_60d_pnl_inr=round(pnl60, 2),
                is_stabilizer=is_stab,
            )
        )

    return PortfolioStressTestResult(
        as_of_date=as_of_date,
        scenario_id=sid,
        scenario_label=spec["label"],
        active_regime=regime_info.regime_label,
        total_value_inr=round(total_val, 2),
        expected_30d_pnl_inr=round(tot_pnl_30, 2),
        expected_30d_pct=round((tot_pnl_30 / total_val) * 100.0, 2),
        expected_60d_pnl_inr=round(tot_pnl_60, 2),
        expected_60d_pct=round((tot_pnl_60 / total_val) * 100.0, 2),
        hidden_macro_cluster_pct=round((negative_sensitive_val / total_val) * 100.0, 2),
        stabilizing_sleeve_value_inr=round(stab_val, 2),
        stabilizing_sleeve_offset_60d_inr=round(stab_offset_60, 2),
        holdings_impact=impacts,
        methodology_note=(
            "Scenario drawdown combines standardized baseline market shock with PIT Jorda Local "
            "Projection excess-return sensitivities strictly <= as_of_date."
        ),
    )
