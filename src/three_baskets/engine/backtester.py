"""TRI-Aware Backtester for the Unified 3-Basket Engine."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

from src.three_baskets.models import BasketConstituentModel


@dataclass(frozen=True)
class BacktestPoint:
    trade_date: date
    tri_value: float
    raw_value: float


@dataclass(frozen=True)
class BacktestResult:
    start_date: date
    end_date: date
    cagr_pct: float
    max_drawdown_pct: float
    volatility_pct: float
    sharpe_ratio: float
    sortino_ratio: float
    rolling_1y_pct: float | None
    rolling_3y_pct: float | None
    curve: list[BacktestPoint]


def run_tri_backtest(
    constituents: list[BasketConstituentModel],
    price_series: dict[str, list[tuple[date, float, float]]],
    *,
    target_override_bps: dict[str, int] | None = None,
    initial_capital: float = 100.0,
    rf_annual: float = 0.065,
) -> BacktestResult:
    """Compute distribution-adjusted TRI vs raw-price backtest metrics.

    `price_series[instrument_id]` is a sorted list of `(trade_date, raw_close, adjusted_tri_price)`.
    """
    weights: dict[str, float] = {}
    for c in constituents:
        w_bps = (
            target_override_bps[c.instrument_id]
            if (target_override_bps and c.instrument_id in target_override_bps)
            else c.target_weight_bps
        )
        if w_bps > 0:
            weights[c.instrument_id] = w_bps / 10000.0

    # Find common dates across weighted instruments
    date_maps: dict[str, dict[date, tuple[float, float]]] = {}
    common_dates: set[date] | None = None
    for inst_id in weights:
        series = price_series.get(inst_id, [])
        dmap = {d: (raw, tri) for d, raw, tri in series}
        date_maps[inst_id] = dmap
        dset = set(dmap.keys())
        common_dates = dset if common_dates is None else (common_dates & dset)

    if not common_dates or len(common_dates) < 2:
        today = date.today()
        return BacktestResult(
            start_date=today,
            end_date=today,
            cagr_pct=0.0,
            max_drawdown_pct=0.0,
            volatility_pct=0.0,
            sharpe_ratio=0.0,
            sortino_ratio=0.0,
            rolling_1y_pct=None,
            rolling_3y_pct=None,
            curve=[],
        )

    sorted_dates = sorted(common_dates)
    tri_val = initial_capital
    raw_val = initial_capital
    curve: list[BacktestPoint] = [BacktestPoint(sorted_dates[0], round(tri_val, 4), round(raw_val, 4))]
    daily_returns: list[float] = []

    for i in range(1, len(sorted_dates)):
        d_prev = sorted_dates[i - 1]
        d_cur = sorted_dates[i]
        port_tri_ret = 0.0
        port_raw_ret = 0.0
        for inst_id, w in weights.items():
            prev_raw, prev_tri = date_maps[inst_id][d_prev]
            cur_raw, cur_tri = date_maps[inst_id][d_cur]
            port_tri_ret += w * ((cur_tri / prev_tri) - 1.0)
            port_raw_ret += w * ((cur_raw / prev_raw) - 1.0)

        tri_val *= 1.0 + port_tri_ret
        raw_val *= 1.0 + port_raw_ret
        daily_returns.append(port_tri_ret)
        curve.append(BacktestPoint(d_cur, round(tri_val, 4), round(raw_val, 4)))

    n_days = len(daily_returns)
    years = max(n_days / 252.0, 1.0 / 252.0)
    cagr = ((tri_val / initial_capital) ** (1.0 / years) - 1.0) * 100.0

    # Max drawdown on TRI curve
    peak = curve[0].tri_value
    max_dd = 0.0
    for pt in curve:
        if pt.tri_value > peak:
            peak = pt.tri_value
        dd = (pt.tri_value / peak - 1.0) * 100.0
        if dd < max_dd:
            max_dd = dd

    mean_ret = sum(daily_returns) / n_days
    var = sum((r - mean_ret) ** 2 for r in daily_returns) / max(1, n_days - 1)
    ann_vol = math.sqrt(var) * math.sqrt(252.0) * 100.0

    rf_daily = rf_annual / 252.0
    excess = [r - rf_daily for r in daily_returns]
    mean_ex = sum(excess) / n_days
    std_ex = math.sqrt(sum((e - mean_ex) ** 2 for e in excess) / max(1, n_days - 1))
    sharpe = (mean_ex / std_ex) * math.sqrt(252.0) if std_ex > 1e-12 else 0.0

    downside = [min(0.0, e) ** 2 for e in excess]
    downside_dev = math.sqrt(sum(downside) / max(1, n_days))
    sortino = (mean_ex / downside_dev) * math.sqrt(252.0) if downside_dev > 1e-12 else 0.0

    rolling_1y: float | None = None
    if len(curve) >= 252:
        rolling_1y = round(((curve[-1].tri_value / curve[-252].tri_value) - 1.0) * 100.0, 2)

    rolling_3y: float | None = None
    if len(curve) >= 756:
        rolling_3y = round((((curve[-1].tri_value / curve[-756].tri_value) ** (1.0 / 3.0)) - 1.0) * 100.0, 2)

    return BacktestResult(
        start_date=sorted_dates[0],
        end_date=sorted_dates[-1],
        cagr_pct=round(cagr, 2),
        max_drawdown_pct=round(max_dd, 2),
        volatility_pct=round(ann_vol, 2),
        sharpe_ratio=round(sharpe, 2),
        sortino_ratio=round(sortino, 2),
        rolling_1y_pct=rolling_1y,
        rolling_3y_pct=rolling_3y,
        curve=curve,
    )
