"""Legacy Canonical 3-Basket Sikka Wealth API routes (/api/baskets*).

DEPRECATED SHIM: Retained for backward compatibility with existing tests and
legacy clients. New integrations should use `/api/v1/three-baskets/*`
(`src/api/three_baskets_routes.py`), which is backed by the unified 3-Basket
Engine (`src/three_baskets/`).
"""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from specs.sikka_v1.schemas.canonical_baskets import CanonicalBasketId, TaxRegime
from src.backtest.sikka_baskets import (
    MANDATORY_SIMULATION_DISCLOSURE,
    run_canonical_backtest,
)
from src.personalization.tax_harvester import (
    InstrumentTaxLot,
    compute_fifo_sale_tax,
)
from src.sikka_v1.canonical import SLEEVE_LABELS, load_canonical_baskets

router = APIRouter(prefix="/api/baskets", tags=["canonical-baskets"])

TAX_REGIME_METADATA: dict[TaxRegime, dict[str, Any]] = {
    "EQUITY_112A": {
        "label": "Equity-Oriented (Sec 111A / 112A)",
        "stcg_threshold_months": 12,
        "stcg_rate_pct": 20.0,
        "ltcg_rate_pct": 12.5,
        "annual_exemption_inr": 125_000,
        "indexation": False,
        "notes": "Shared ₹1,25,000 annual LTCG exemption across all 112A lots.",
    },
    "NON_EQUITY_FOF_24M": {
        "label": "Non-Equity / Commodity / Income+Arb FoF (24M)",
        "stcg_threshold_months": 24,
        "stcg_rate_type": "investor_slab",
        "ltcg_rate_pct": 12.5,
        "annual_exemption_inr": 0,
        "indexation": False,
        "notes": "STCG <= 24m taxed at investor slab rate; LTCG > 24m @ 12.5% flat with no 112A exemption.",
    },
    "SPECIFIED_DEBT_50AA": {
        "label": "Specified Debt Mutual Fund (Sec 50AA)",
        "stcg_threshold_months": None,
        "rate_type": "investor_slab",
        "annual_exemption_inr": 0,
        "indexation": False,
        "notes": "All gains taxed at investor slab rate regardless of holding period.",
    },
    "LISTED_INVIT_12M": {
        "label": "Listed InvIT Units (12M)",
        "stcg_threshold_months": 12,
        "stcg_rate_pct": 20.0,
        "ltcg_rate_pct": 12.5,
        "annual_exemption_inr": 0,
        "indexation": False,
        "notes": "Capital gains <= 12m @ 20%, > 12m @ 12.5%. Cash distributions tracked separately as interest/dividend vs. basis-reducing capital repayment.",
    },
}


class BacktestRequest(BaseModel):
    basket_id: CanonicalBasketId
    start_date: str | None = None
    end_date: str | None = None
    initial_capital_inr: float = Field(default=1_000_000.0, gt=0)
    rf_rate: float | None = Field(default=None, ge=0, le=0.25)


class RebalanceTaxLotInput(BaseModel):
    lot_id: str = Field(min_length=1)
    instrument_id: str = Field(min_length=1)
    purchase_date: date
    units: float = Field(gt=0)
    cost_per_unit: float = Field(ge=0)
    capital_repayment_per_unit: float = Field(default=0.0, ge=0)


class RebalancePreviewRequest(BaseModel):
    basket_id: CanonicalBasketId
    current_holdings_inr: dict[str, float] = Field(default_factory=dict)
    sip_cash_flow_inr: float = Field(default=0.0, ge=0)
    drift_band_pct_points: float = Field(default=5.0, gt=0, le=25.0)
    investor_slab_rate: float = Field(default=0.30, ge=0, le=0.50)
    ltcg_112a_exemption_used_ytd: float = Field(default=0.0, ge=0)
    sale_date: date | None = None
    unit_prices: dict[str, float] = Field(default_factory=dict)
    tax_lots: list[RebalanceTaxLotInput] = Field(default_factory=list)


@router.get("")
def get_canonical_baskets() -> dict[str, Any]:
    """Return the canonical 3 baskets, 6-sleeve rollups, 9 instruments per basket, and tax metadata."""
    contract = load_canonical_baskets()
    instruments = contract.instrument_map()

    baskets_payload = []
    for basket in contract.baskets:
        sleeve_totals: dict[str, float] = {}
        instrument_rows = []
        for inst_id, weight_pct in basket.allocations.items():
            inst = instruments[inst_id]
            sleeve_totals[inst.sleeve] = round(sleeve_totals.get(inst.sleeve, 0.0) + weight_pct, 2)
            instrument_rows.append(
                {
                    "id": inst.id,
                    "name": inst.name,
                    "sleeve": inst.sleeve,
                    "sleeve_label": SLEEVE_LABELS.get(inst.sleeve, inst.sleeve),
                    "weight_pct": weight_pct,
                    "amfi_code": inst.amfi_code,
                    "nse_symbol": inst.nse_symbol,
                    "rail": inst.rail,
                    "tax_regime": inst.tax_regime,
                    "inception_date": inst.inception_date.isoformat(),
                }
            )

        sleeves_payload = [
            {
                "id": sleeve_id,
                "label": SLEEVE_LABELS.get(sleeve_id, sleeve_id),
                "weight_pct": weight_pct,
            }
            for sleeve_id, weight_pct in sleeve_totals.items()
            if weight_pct > 0
        ]

        baskets_payload.append(
            {
                "id": basket.id,
                "name": basket.name,
                "purpose": basket.purpose,
                "equity_target_pct": basket.equity_target_pct,
                "typical_holding_period_years_min": basket.typical_holding_period_years_min,
                "rebalance_cadence": basket.rebalance_cadence,
                "drift_band_pct_points": basket.drift_band_pct_points,
                "total_weight_pct": 100.0,
                "sleeves": sleeves_payload,
                "instruments": instrument_rows,
            }
        )

    return {
        "schema_version": contract.schema_version,
        "methodology_version": contract.methodology_version,
        "as_of": contract.as_of.isoformat(),
        "baskets": baskets_payload,
        "tax_metadata": TAX_REGIME_METADATA,
        "disclosure": MANDATORY_SIMULATION_DISCLOSURE,
    }


@router.post("/backtest")
def post_canonical_backtest(req: BacktestRequest) -> dict[str, Any]:
    """Run local NAV + NSE bhav-copy backtest and stress tests for a canonical basket."""
    try:
        return run_canonical_backtest(
            req.basket_id,
            start_date=req.start_date,
            end_date=req.end_date,
            initial_capital_inr=req.initial_capital_inr,
            rf_rate=req.rf_rate,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/rebalance-preview")
def post_rebalance_preview(req: RebalancePreviewRequest) -> dict[str, Any]:
    """
    Compute +/-5% drift rebalance preview:
      1. Route incoming SIP cash flow to underweight instruments first (zero sells).
      2. Check post-SIP drift against +/-drift_band_pct_points.
      3. Separate execution orders into MF_AMFI vs DEMAT_EXCHANGE rails.
      4. Compute exact 4-regime FIFO STCG/LTCG tax preview on any SELL trades.
    """
    contract = load_canonical_baskets()
    basket = contract.get_basket(req.basket_id)
    instruments = contract.instrument_map()
    effective_date = req.sale_date or date.today()

    current_vals = {
        inst_id: max(0.0, float(req.current_holdings_inr.get(inst_id, 0.0)))
        for inst_id in basket.allocations
    }
    total_before_sip = sum(current_vals.values())
    total_after_sip = total_before_sip + req.sip_cash_flow_inr

    if total_after_sip <= 0:
        raise HTTPException(
            status_code=422,
            detail="Portfolio value plus SIP cash flow must be greater than zero.",
        )

    target_inr = {
        inst_id: total_after_sip * (weight_pct / 100.0)
        for inst_id, weight_pct in basket.allocations.items()
    }

    # Step 1: Cash-flow SIP routing first to underweight instruments
    deficits = {
        inst_id: max(0.0, target_inr[inst_id] - current_vals[inst_id])
        for inst_id in basket.allocations
    }
    total_deficit = sum(deficits.values())
    sip_allocations: dict[str, float] = {inst_id: 0.0 for inst_id in basket.allocations}
    if req.sip_cash_flow_inr > 0:
        if total_deficit > 0:
            for inst_id, deficit in deficits.items():
                sip_allocations[inst_id] = req.sip_cash_flow_inr * (deficit / total_deficit)
        else:
            for inst_id, weight_pct in basket.allocations.items():
                sip_allocations[inst_id] = req.sip_cash_flow_inr * (weight_pct / 100.0)

    post_sip_vals = {
        inst_id: current_vals[inst_id] + sip_allocations[inst_id]
        for inst_id in basket.allocations
    }

    # Step 2: Drift check (+/-5% band by default)
    drift_summary: list[dict[str, Any]] = []
    max_drift_pp = 0.0
    breached_ids: list[str] = []
    for inst_id, target_pct in basket.allocations.items():
        actual_pct = (post_sip_vals[inst_id] / total_after_sip) * 100.0
        drift_pp = actual_pct - target_pct
        abs_drift = abs(drift_pp)
        max_drift_pp = max(max_drift_pp, abs_drift)
        breached = abs_drift >= req.drift_band_pct_points
        if breached:
            breached_ids.append(inst_id)
        drift_summary.append(
            {
                "instrument_id": inst_id,
                "name": instruments[inst_id].name,
                "target_weight_pct": target_pct,
                "post_sip_weight_pct": round(actual_pct, 2),
                "drift_pct_points": round(drift_pp, 2),
                "band_breached": breached,
            }
        )

    drift_triggered = len(breached_ids) > 0

    mf_amfi_orders: list[dict[str, Any]] = []
    demat_exchange_orders: list[dict[str, Any]] = []
    sale_orders: dict[str, tuple[float, float]] = {}

    for inst_id in basket.allocations:
        inst = instruments[inst_id]
        sip_buy = sip_allocations[inst_id]
        rebalance_delta = (target_inr[inst_id] - post_sip_vals[inst_id]) if drift_triggered else 0.0
        net_trade_inr = sip_buy + rebalance_delta
        if abs(net_trade_inr) < 1.0:
            continue

        side: Literal["BUY", "SELL"] = "BUY" if net_trade_inr > 0 else "SELL"
        amount_inr = round(abs(net_trade_inr), 2)
        price = float(req.unit_prices.get(inst_id, 100.0))
        if price <= 0:
            price = 100.0
        units = round(amount_inr / price, 6)

        order = {
            "instrument_id": inst.id,
            "name": inst.name,
            "rail": inst.rail,
            "amfi_code": inst.amfi_code,
            "nse_symbol": inst.nse_symbol,
            "tax_regime": inst.tax_regime,
            "side": side,
            "amount_inr": amount_inr,
            "estimated_units": units,
            "unit_price": price,
            "source": "sip_cash_flow" if (side == "BUY" and not drift_triggered) else "sip_and_drift_rebalance",
        }
        if inst.rail == "MF_AMFI":
            mf_amfi_orders.append(order)
        else:
            demat_exchange_orders.append(order)

        if side == "SELL":
            sale_orders[inst_id] = (units, price)

    # Step 4: Exact 4-regime FIFO tax preview on SELL orders
    tax_lots_domain: list[InstrumentTaxLot] = [
        InstrumentTaxLot(
            lot_id=lot.lot_id,
            instrument_id=lot.instrument_id,
            purchase_date=lot.purchase_date,
            units=lot.units,
            cost_per_unit=lot.cost_per_unit,
            tax_regime=instruments[lot.instrument_id].tax_regime,
            capital_repayment_per_unit=lot.capital_repayment_per_unit,
        )
        for lot in req.tax_lots
        if lot.instrument_id in instruments
    ]

    tax_preview = compute_fifo_sale_tax(
        tax_lots_domain,
        sale_orders,
        sale_date=effective_date,
        investor_slab_rate=req.investor_slab_rate,
        ltcg_112a_exemption_used_ytd=req.ltcg_112a_exemption_used_ytd,
    )

    return {
        "basket_id": basket.id,
        "drift_band_pct_points": req.drift_band_pct_points,
        "max_drift_pct_points": round(max_drift_pp, 2),
        "drift_triggered": drift_triggered,
        "sip_cash_flow_inr": round(req.sip_cash_flow_inr, 2),
        "sip_allocations_inr": {k: round(v, 2) for k, v in sip_allocations.items() if v > 0},
        "mf_amfi_orders": mf_amfi_orders,
        "demat_exchange_orders": demat_exchange_orders,
        "drift_summary": drift_summary,
        "tax_preview": {
            "total_stcg_inr": tax_preview.total_stcg_inr,
            "total_ltcg_112a_inr": tax_preview.total_ltcg_112a_inr,
            "total_ltcg_non_112a_inr": tax_preview.total_ltcg_non_112a_inr,
            "total_slab_gain_inr": tax_preview.total_slab_gain_inr,
            "exemption_112a_used_inr": tax_preview.exemption_112a_used_inr,
            "exemption_112a_remaining_inr": tax_preview.exemption_112a_remaining_inr,
            "total_tax_inr": tax_preview.total_tax_inr,
            "lot_breakdowns": [
                {
                    "lot_id": b.lot_id,
                    "instrument_id": b.instrument_id,
                    "tax_regime": b.tax_regime,
                    "units_sold": b.units_sold,
                    "purchase_date": b.purchase_date.isoformat(),
                    "sale_date": b.sale_date.isoformat(),
                    "holding_days": b.holding_days,
                    "gain_type": b.gain_type,
                    "gross_gain_inr": b.gross_gain_inr,
                    "exemption_applied_inr": b.exemption_applied_inr,
                    "taxable_gain_inr": b.taxable_gain_inr,
                    "tax_rate_pct": round(b.tax_rate * 100.0, 2),
                    "tax_inr": b.tax_inr,
                }
                for b in tax_preview.lot_breakdowns
            ],
        },
    }
