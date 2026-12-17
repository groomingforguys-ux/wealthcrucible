"""Daily Drift Scanner for the 3-Basket Engine."""

from __future__ import annotations

from dataclasses import dataclass

from src.three_baskets.models import BasketConstituentModel


@dataclass(frozen=True)
class SleeveDrift:
    sleeve: str
    current_bps: int
    target_bps: int
    drift_bps: int
    breached: bool


@dataclass(frozen=True)
class DriftScanResult:
    total_value_inr: float
    current_weights_bps: dict[str, int]
    target_weights_bps: dict[str, int]
    max_drift_bps: int
    drift_breached: bool
    sleeve_drifts: list[SleeveDrift]


def scan_portfolio_drift(
    holdings_inr: dict[str, float],
    constituents: list[BasketConstituentModel],
    rebalance_drift_bps: int = 500,
    target_override_bps: dict[str, int] | None = None,
) -> DriftScanResult:
    """Compute live portfolio weights vs target weights and flag sleeve/constituent drift breaches."""
    total_value = sum(max(0.0, v) for v in holdings_inr.values())
    target_map: dict[str, int] = {}
    sleeve_map: dict[str, str] = {}
    for c in constituents:
        w = target_override_bps[c.instrument_id] if (target_override_bps and c.instrument_id in target_override_bps) else c.target_weight_bps
        target_map[c.instrument_id] = w
        sleeve_map[c.instrument_id] = c.sleeve

    current_bps: dict[str, int] = {}
    if total_value <= 0:
        for inst_id in target_map:
            current_bps[inst_id] = 0
        max_drift = max(target_map.values(), default=0)
    else:
        for inst_id in target_map:
            val = max(0.0, holdings_inr.get(inst_id, 0.0))
            current_bps[inst_id] = round((val / total_value) * 10000)
        max_drift = max(
            (abs(current_bps[inst_id] - target_map[inst_id]) for inst_id in target_map),
            default=0,
        )

    sleeve_cur: dict[str, int] = {}
    sleeve_tgt: dict[str, int] = {}
    for inst_id, tgt_w in target_map.items():
        sl = sleeve_map[inst_id]
        sleeve_tgt[sl] = sleeve_tgt.get(sl, 0) + tgt_w
        sleeve_cur[sl] = sleeve_cur.get(sl, 0) + current_bps.get(inst_id, 0)

    sleeve_drifts: list[SleeveDrift] = []
    any_sleeve_breach = False
    for sl, tgt in sleeve_tgt.items():
        cur = sleeve_cur.get(sl, 0)
        diff = cur - tgt
        breached = abs(diff) >= rebalance_drift_bps
        if breached:
            any_sleeve_breach = True
        sleeve_drifts.append(
            SleeveDrift(
                sleeve=sl,
                current_bps=cur,
                target_bps=tgt,
                drift_bps=diff,
                breached=breached,
            )
        )

    return DriftScanResult(
        total_value_inr=round(total_value, 2),
        current_weights_bps=current_bps,
        target_weights_bps=target_map,
        max_drift_bps=max_drift,
        drift_breached=(max_drift >= rebalance_drift_bps) or any_sleeve_breach,
        sleeve_drifts=sleeve_drifts,
    )
