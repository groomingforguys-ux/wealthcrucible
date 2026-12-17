"""FIFO Exit-Load & Near-LTCG Tax Guard for India-aware Rebalancing."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from src.three_baskets.models import ClientTaxLotModel, InstrumentModel


@dataclass(frozen=True)
class SellTaxEvaluation:
    instrument_id: str
    requested_sell_inr: float
    exit_load_inr: float
    suppress_sell: bool
    warnings: list[str]


def evaluate_sell_tax_and_exit_load(
    instrument: InstrumentModel,
    sell_amount_inr: float,
    unit_price: float,
    lots: list[ClientTaxLotModel],
    *,
    as_of: date,
    suppress_below_inr: float = 0.0,
    near_ltcg_window_days: int = 30,
) -> SellTaxEvaluation:
    """Scan FIFO tax lots before emitting a SELL/REDEEM leg.

    Flags:
    - Sells incurring < exit_load_days (default 365 days) AMC exit load.
    - Sells incurring STCG when a lot is within `near_ltcg_window_days` (30d) of crossing into LTCG (365d).
    - Optionally suppresses small sells below `suppress_below_inr` if exit load or near-LTCG applies.
    """
    if sell_amount_inr <= 0 or unit_price <= 0:
        return SellTaxEvaluation(instrument.id, 0.0, 0.0, False, [])

    inst_lots = sorted(
        [l for l in lots if l.instrument_id == instrument.id and l.remaining_units > 0],
        key=lambda l: l.purchase_date,
    )
    if not inst_lots:
        return SellTaxEvaluation(instrument.id, sell_amount_inr, 0.0, False, [])

    units_needed = sell_amount_inr / unit_price
    exit_load_days = instrument.metadata.exit_load_days
    exit_load_bps = instrument.metadata.exit_load_bps
    ltcg_days = 730 if instrument.asset_class == "MF" and "GOLD" in instrument.symbol.upper() else 365

    total_exit_load = 0.0
    warnings: list[str] = []
    has_exit_load_hit = False
    has_near_ltcg_hit = False

    remaining_to_sell = units_needed
    for lot in inst_lots:
        if remaining_to_sell <= 1e-9:
            break
        consume = min(remaining_to_sell, lot.remaining_units)
        holding_days = (as_of - lot.purchase_date).days
        lot_value = consume * unit_price

        if exit_load_days > 0 and exit_load_bps > 0 and holding_days < exit_load_days:
            fee = lot_value * (exit_load_bps / 10000.0)
            total_exit_load += fee
            has_exit_load_hit = True
            warnings.append(
                f"{instrument.symbol}: lot {lot.id} held {holding_days}d (<{exit_load_days}d) incurs ~₹{fee:,.0f} exit load ({exit_load_bps} bps)"
            )

        days_to_ltcg = ltcg_days - holding_days
        if 0 < days_to_ltcg <= near_ltcg_window_days:
            has_near_ltcg_hit = True
            warnings.append(
                f"{instrument.symbol}: lot {lot.id} is {days_to_ltcg}d away from LTCG threshold ({ltcg_days}d); deferring sell avoids STCG"
            )

        remaining_to_sell -= consume

    suppress = (has_exit_load_hit or has_near_ltcg_hit) and sell_amount_inr <= suppress_below_inr
    return SellTaxEvaluation(
        instrument_id=instrument.id,
        requested_sell_inr=round(sell_amount_inr, 2),
        exit_load_inr=round(total_exit_load, 2),
        suppress_sell=suppress,
        warnings=warnings,
    )
