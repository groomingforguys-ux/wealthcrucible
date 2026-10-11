"""
Quantitative Performance & Risk Metrics
========================================
Vectorized calculation of institutional performance and drawdown statistics.
Zero-Math Invariant:
  All metrics are computed deterministically using NumPy and SciPy.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
import polars as pl
from pydantic import BaseModel, Field


class PerformanceMetrics(BaseModel):
    """Institutional portfolio risk and return statistics."""
    initial_nav: float
    final_nav: float
    total_return_pct: float
    cagr_pct: float
    annualized_volatility_pct: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    max_drawdown_pct: float
    max_drawdown_duration_days: int
    win_rate_pct: float
    profit_factor: float
    total_trades_count: int
    total_friction_inr: float
    friction_drag_pct: float
    risk_free_rate_pct: float = 6.5  # RBI 91-day T-Bill benchmark

    def model_dump(self, **kwargs):
        """Override to ensure infinity values are serialized safely.
        
        Float('inf') cannot be serialized to JSON directly, so we cap it
        to 99.99 (clearly distinguishable from any realistic ratio).
        We also attach a sentinel flag so downstream code knows the true value was infinite.
        """
        data = super().model_dump(**kwargs)
        if data.get('sortino_ratio') == float('inf'):
            data['sortino_ratio'] = 99.99
            data['sortino_infinity'] = True
        if data.get('sharpe_ratio') == float('inf'):
            data['sharpe_ratio'] = 99.99
            data['sharpe_infinity'] = True
        return data


def calculate_performance_metrics(
    daily_nav: list[float],
    daily_dates: list[str],
    trade_pnls: list[float] | None = None,
    total_friction_inr: float = 0.0,
    risk_free_rate: float = 0.065,  # 6.5% Indian risk-free rate
    initial_capital: float | None = None,
) -> PerformanceMetrics:
    """
    Calculate full suite of institutional performance metrics from daily NAV history.

    Parameters
    ----------
    daily_nav : list[float]
        Time series of daily portfolio net asset value.
    daily_dates : list[str]
        Corresponding dates (YYYY-MM-DD).
    trade_pnls : list[float], optional
        List of individual closed trade net PnLs for win rate / profit factor.
    total_friction_inr : float
        Cumulative STT, brokerage, SEBI fees, and impact costs deducted.
    risk_free_rate : float
        Annualized risk-free rate (default 6.5% for Indian 91-day T-Bills).
    initial_capital : float, optional
        Starting portfolio capital before trade execution.

    Returns
    -------
    PerformanceMetrics
    """
    if len(daily_nav) < 2:
        init_nav = initial_capital if initial_capital is not None else (daily_nav[0] if daily_nav else 0.0)
        return PerformanceMetrics(
            initial_nav=init_nav,
            final_nav=daily_nav[-1] if daily_nav else 0.0,
            total_return_pct=0.0,
            cagr_pct=0.0,
            annualized_volatility_pct=0.0,
            sharpe_ratio=0.0,
            sortino_ratio=0.0,
            calmar_ratio=0.0,
            max_drawdown_pct=0.0,
            max_drawdown_duration_days=0,
            win_rate_pct=0.0,
            profit_factor=0.0,
            total_trades_count=0,
            total_friction_inr=total_friction_inr,
            friction_drag_pct=0.0,
        )

    navs = np.array(daily_nav, dtype=np.float64)
    returns = np.diff(navs) / navs[:-1]

    initial_nav = float(initial_capital) if initial_capital is not None else float(navs[0])
    final_nav = float(navs[-1])
    total_return = (final_nav / initial_nav) - 1.0

    # Trading days elapsed (assume 252 trading days per year in India)
    n_days = len(returns)
    years = max(n_days / 252.0, 1.0 / 252.0)

    # CAGR: (End / Start) ** (1 / years) - 1
    if final_nav > 0 and initial_nav > 0:
        cagr = (final_nav / initial_nav) ** (1.0 / years) - 1.0
    else:
        cagr = -1.0

    # Annualized Volatility
    daily_vol = float(np.std(returns, ddof=1)) if len(returns) > 1 else 0.0
    ann_vol = daily_vol * np.sqrt(252.0)

    # Sharpe Ratio: (CAGR - Rf) / Annualized Vol
    sharpe = (cagr - risk_free_rate) / ann_vol if ann_vol > 1e-6 else 0.0

    # Downside Volatility for Sortino Ratio
    downside_returns = returns[returns < 0]
    if len(downside_returns) > 0:
        downside_vol = float(np.std(downside_returns, ddof=1)) * np.sqrt(252.0)
        sortino = (cagr - risk_free_rate) / downside_vol if downside_vol > 1e-6 else 0.0
    else:
        # Zero downside deviation: all days are non-negative returns.
        # CAGR > risk-free rate → sortino approaches infinity.
        # CAGR <= risk-free rate → sortino = 0 (no upside over risk-free).
        sortino = float('inf') if cagr > risk_free_rate else 0.0

    # Maximum Drawdown (Peak-to-Trough)
    peaks = np.maximum.accumulate(navs)
    drawdowns = (navs - peaks) / peaks
    max_dd = float(np.min(drawdowns))  # negative float

    # Max Drawdown Duration (trading days)
    peak_idx = 0
    max_duration = 0
    current_duration = 0
    for i in range(len(navs)):
        if navs[i] >= peaks[i]:
            peak_idx = i
            current_duration = 0
        else:
            current_duration = i - peak_idx
            if current_duration > max_duration:
                max_duration = current_duration

    # Calmar Ratio: CAGR / |Max DD|
    abs_mdd = abs(max_dd)
    calmar = cagr / abs_mdd if abs_mdd > 1e-4 else 0.0

    # Trade statistics
    trade_pnls = trade_pnls or []
    trades_count = len(trade_pnls)
    if trades_count > 0:
        pnl_arr = np.array(trade_pnls, dtype=np.float64)
        wins = pnl_arr[pnl_arr > 0]
        losses = pnl_arr[pnl_arr < 0]
        win_rate = (len(wins) / trades_count) * 100.0
        total_gains = float(np.sum(wins)) if len(wins) > 0 else 0.0
        total_losses = abs(float(np.sum(losses))) if len(losses) > 0 else 1e-6
        profit_factor = total_gains / total_losses if total_losses > 0 else 0.0
    else:
        win_rate = 0.0
        profit_factor = 0.0

    # Friction drag
    friction_drag = (total_friction_inr / initial_nav) * 100.0 if initial_nav > 0 else 0.0

    return PerformanceMetrics(
        initial_nav=round(initial_nav, 2),
        final_nav=round(final_nav, 2),
        total_return_pct=round(total_return * 100.0, 2),
        cagr_pct=round(cagr * 100.0, 2),
        annualized_volatility_pct=round(ann_vol * 100.0, 2),
        sharpe_ratio=round(sharpe, 3),
        sortino_ratio=round(sortino, 3),
        calmar_ratio=round(calmar, 3),
        max_drawdown_pct=round(max_dd * 100.0, 2),
        max_drawdown_duration_days=max_duration,
        win_rate_pct=round(win_rate, 2),
        profit_factor=round(profit_factor, 3),
        total_trades_count=trades_count,
        total_friction_inr=round(total_friction_inr, 2),
        friction_drag_pct=round(friction_drag, 2),
        risk_free_rate_pct=round(risk_free_rate * 100.0, 2),
    )
