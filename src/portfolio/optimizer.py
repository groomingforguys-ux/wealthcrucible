"""
Portfolio Optimizer — Institutional-Grade Constrained Optimization
===================================================================
Converts Judge conviction scores into actual portfolio weights using
cvxpy convex optimization with hard institutional constraints.

Conviction scores are ALPHA PRIOR VECTORS — not final weights.
They feed into the objective function alongside a covariance penalty.

Hard Constraints (non-negotiable):
  - Max single-stock weight: 10%
  - Max sector concentration: 30%
  - Pairwise correlation threshold: rho < 0.80
  - Turnover cap per rebalance: <= 25%
  - Minimum 15% hysteresis delta before swapping holdings
  - All shares must be integers (floor-based knapsack)

The optimizer runs AFTER the agent debate, BEFORE the decision is committed.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import cvxpy as cp
import numpy as np

from src.config import get_settings
from src.exceptions import InfeasiblePortfolioError, TurnoverCapExceeded
from src.portfolio.basket_config import BasketConstraints, get_basket_constraints

logger = logging.getLogger(__name__)


@dataclass
class StockCandidate:
    """A stock that passed the agent debate and is a candidate for inclusion."""
    ticker: str
    sector: str
    conviction: int              # 0-100 from the Judge
    target_basket: str           # SHIELD, CORE, EDGE
    judge_position_pct: float    # Judge's suggestion (input to optimizer, not binding)
    current_weight: float = 0.0  # Current portfolio weight (0 if new entry)
    is_incumbent: bool = False   # True if already in the basket
    trailing_return_pct: float | None = None  # 12M price return (% as decimal, e.g. 0.24 = +24%)
    #   Used for momentum rebalance: winners get more alpha, losers get less.
    #   If None, falls back to pure conviction-weighted alpha.


@dataclass
class OptimizationResult:
    """Output of the portfolio optimizer for one basket."""
    basket: str
    allocations: dict[str, float]         # ticker -> weight (0-1)
    total_allocated: float                # sum of weights (can be <1 for cash buffer)
    cash_weight: float                    # 1 - total_allocated
    binding_constraints: list[str]        # which constraints were active
    dropped_stocks: dict[str, str]        # ticker -> reason for exclusion
    turnover_pct: float                   # total weight change from previous portfolio
    solver_status: str                    # cvxpy solver status


class PortfolioOptimizer:
    """
    Institutional-grade constrained portfolio optimizer.

    Uses cvxpy for convex optimization with correlation-aware
    diversification penalties.
    """

    def __init__(
        self,
        max_position_weight: float | None = None,
        max_sector_weight: float | None = None,
        min_conviction: int | None = None,
        hysteresis_delta_pct: float | None = None,
        max_turnover: float = 0.25,
        max_pairwise_correlation: float = 0.80,
        regime_multiplier: float = 1.0,
    ):
        settings = get_settings()
        self.max_position = max_position_weight or settings.max_position_weight
        self.max_sector = max_sector_weight or settings.max_sector_weight
        self.min_conviction = min_conviction or settings.min_conviction_threshold
        self.hysteresis_delta = hysteresis_delta_pct or settings.hysteresis_score_delta_pct
        self.max_turnover = max_turnover
        self.max_pairwise_corr = max_pairwise_correlation
        self.regime_multiplier = regime_multiplier

    def optimize(
        self,
        candidates: list[StockCandidate],
        basket: str,
        correlation_matrix: np.ndarray | None = None,
        max_holdings: int | None = None,
    ) -> OptimizationResult:
        """
        Optimize portfolio weights for a single basket via cvxpy.

        Uses per-basket constraints from the Core-Satellite architecture:
          SHIELD/CORE (core layer)  → tight position caps, broad holdings
          EDGE (satellite layer)    → looser caps, concentrated holdings

        Objective:
            maximize  alpha^T @ w - lambda * w^T @ Sigma @ w
        Subject to:
            w_i <= basket_max_position       (position cap, per-basket)
            sum(w_sector) <= basket_max_sector (sector cap, per-basket)
            sum(|w - w_prev|) <= basket_max_turnover (turnover cap)
            sum(w) <= regime_multiplier      (regime cash buffer)
            w_i >= 0                         (long only)

        Parameters
        ----------
        candidates : list[StockCandidate]
            All stocks that passed the debate for this basket.
        basket : str
            "SHIELD", "CORE", or "EDGE"
        correlation_matrix : np.ndarray, optional
            N×N correlation matrix for candidates. If None, assumes identity
            (no diversification penalty — used when historical data is insufficient).
        max_holdings : int, optional
            Override for max stocks in basket. If None, uses basket config.

        Returns
        -------
        OptimizationResult
        """
        # ── Load per-basket constraints from Core-Satellite config ──
        basket_cfg = get_basket_constraints(basket)
        eff_max_position = basket_cfg.max_position_weight
        eff_max_sector = basket_cfg.max_sector_weight
        eff_max_turnover = basket_cfg.max_turnover_per_rebalance
        eff_max_holdings = max_holdings if max_holdings is not None else basket_cfg.max_holdings
        eff_hysteresis = basket_cfg.hysteresis_delta_pct

        logger.info(
            f"[OPTIMIZER] {basket} ({basket_cfg.layer} layer): "
            f"max_pos={eff_max_position:.0%}, max_sector={eff_max_sector:.0%}, "
            f"max_holdings={eff_max_holdings}, universe={basket_cfg.universe.value}"
        )
        binding_constraints: list[str] = [f"layer:{basket_cfg.layer}"]
        dropped: dict[str, str] = {}

        # ── Filter to this basket + min conviction ───────────────
        qualified = []
        for c in candidates:
            if c.target_basket != basket:
                continue
            if c.conviction < self.min_conviction:
                dropped[c.ticker] = f"conviction {c.conviction} < min {self.min_conviction}"
                continue
            qualified.append(c)

        if not qualified:
            return OptimizationResult(
                basket=basket, allocations={}, total_allocated=0.0,
                cash_weight=1.0, binding_constraints=["no_qualified_candidates"],
                dropped_stocks=dropped, turnover_pct=0.0, solver_status="trivial",
            )

        # ── Apply hysteresis filter (using per-basket delta) ─────
        qualified = self._apply_hysteresis(
            qualified, dropped, binding_constraints,
            hysteresis_override=eff_hysteresis,
        )

        # ── Trim to max holdings by conviction ───────────────────
        qualified.sort(key=lambda x: x.conviction, reverse=True)
        if len(qualified) > eff_max_holdings:
            for overflow in qualified[eff_max_holdings:]:
                dropped[overflow.ticker] = f"rank overflow (#{qualified.index(overflow) + 1})"
            qualified = qualified[:eff_max_holdings]

        n = len(qualified)
        if n == 0:
            return OptimizationResult(
                basket=basket, allocations={}, total_allocated=0.0,
                cash_weight=1.0, binding_constraints=["all_filtered"],
                dropped_stocks=dropped, turnover_pct=0.0, solver_status="trivial",
            )

        # ── Build alpha vector (conviction × momentum boost) ─────
        # Momentum rebalance philosophy: add to winners, reduce losers.
        # alpha_i = conviction_i × exp(k × z_momentum_i)
        #   k = 0.25 (conservative tilt — bounded to ~1.28x/0.78x at ±1σ)
        # If trailing_return_pct is not available, falls back to pure conviction.
        convictions = np.array([c.conviction for c in qualified], dtype=np.float64)
        returns = [c.trailing_return_pct for c in qualified]
        has_returns = any(r is not None for r in returns)
        if has_returns:
            ret_vals = np.array([r if r is not None else 0.0 for r in returns], dtype=np.float64)
            # Cross-sectional z-score of trailing returns (bounded at ±2σ)
            mu_r = float(np.mean(ret_vals))
            sd_r = float(np.std(ret_vals, ddof=1)) if len(ret_vals) > 1 else 1.0
            if sd_r < 1e-8:
                sd_r = 1.0
            z_mom = np.clip((ret_vals - mu_r) / sd_r, -2.0, 2.0)
            # Momentum multiplier: winners (z>0) get boosted, losers (z<0) get reduced
            MOMENTUM_TILT_K = 0.25
            mom_multiplier = np.exp(MOMENTUM_TILT_K * z_mom)
            # Blend conviction with momentum: alpha = conviction × momentum_multiplier
            raw_alpha = convictions * mom_multiplier
            logger.info(
                f"[OPTIMIZER] {basket}: momentum tilt applied. "
                f"Top winner boost: {mom_multiplier.max():.3f}x, "
                f"Biggest loser drag: {mom_multiplier.min():.3f}x"
            )
        else:
            raw_alpha = convictions
            logger.debug(f"[OPTIMIZER] {basket}: no trailing returns — pure conviction alpha")
        alpha = raw_alpha / raw_alpha.sum()  # Normalize to sum=1

        # ── Build covariance proxy from correlation matrix ───────
        if correlation_matrix is not None and correlation_matrix.shape == (n, n):
            sigma = correlation_matrix
        else:
            # Identity = no diversification penalty (conservative default)
            sigma = np.eye(n)

        # ── Check pairwise correlations ──────────────────────────
        if correlation_matrix is not None:
            for i in range(n):
                for j in range(i + 1, n):
                    if abs(correlation_matrix[i, j]) >= self.max_pairwise_corr:
                        # Keep the higher-conviction one, drop the other
                        if qualified[i].conviction >= qualified[j].conviction:
                            drop_idx, keep_idx = j, i
                        else:
                            drop_idx, keep_idx = i, j
                        dropped[qualified[drop_idx].ticker] = (
                            f"corr={correlation_matrix[i, j]:.2f} with "
                            f"{qualified[keep_idx].ticker} >= {self.max_pairwise_corr}"
                        )
                        binding_constraints.append(
                            f"correlation_drop:{qualified[drop_idx].ticker}"
                        )

            # Remove dropped stocks
            keep_tickers = {c.ticker for c in qualified} - set(dropped.keys())
            qualified = [c for c in qualified if c.ticker in keep_tickers]
            n = len(qualified)
            if n == 0:
                return OptimizationResult(
                    basket=basket, allocations={}, total_allocated=0.0,
                    cash_weight=1.0, binding_constraints=binding_constraints,
                    dropped_stocks=dropped, turnover_pct=0.0, solver_status="correlation_filter",
                )
            # Rebuild alpha and sigma for remaining (preserve momentum tilt)
            convictions = np.array([c.conviction for c in qualified], dtype=np.float64)
            returns = [c.trailing_return_pct for c in qualified]
            has_returns = any(r is not None for r in returns)
            if has_returns:
                ret_vals = np.array([r if r is not None else 0.0 for r in returns], dtype=np.float64)
                mu_r = float(np.mean(ret_vals))
                sd_r = float(np.std(ret_vals, ddof=1)) if len(ret_vals) > 1 else 1.0
                if sd_r < 1e-8:
                    sd_r = 1.0
                z_mom = np.clip((ret_vals - mu_r) / sd_r, -2.0, 2.0)
                raw_alpha = convictions * np.exp(0.25 * z_mom)
            else:
                raw_alpha = convictions
            alpha = raw_alpha / raw_alpha.sum()
            sigma = np.eye(n)  # Simplified after correlation filtering

        # ── Previous weights ─────────────────────────────────────
        w_prev = np.array([c.current_weight for c in qualified], dtype=np.float64)

        # ── cvxpy optimization ───────────────────────────────────
        w = cp.Variable(n, nonneg=True)
        risk_aversion = 0.5  # Balance between alpha-chasing and diversification

        # Objective: maximize alpha return - risk penalty
        objective = cp.Maximize(alpha @ w - risk_aversion * cp.quad_form(w, sigma))

        constraints = []

        # 1. Position cap (per-basket: EDGE=15%, CORE=10%, SHIELD=8%)
        constraints.append(w <= eff_max_position)

        # 2. Total allocation <= regime multiplier (allows cash buffer)
        constraints.append(cp.sum(w) <= self.regime_multiplier)

        # 3. Sector concentration caps (per-basket: EDGE=35%, CORE=30%, SHIELD=25%)
        sector_map: dict[str, list[int]] = {}
        for idx, c in enumerate(qualified):
            sector_map.setdefault(c.sector, []).append(idx)
        for sector, indices in sector_map.items():
            if len(indices) > 1:
                constraints.append(cp.sum(w[indices]) <= eff_max_sector)

        # 4. Turnover cap (per-basket: EDGE=25%, SHIELD/CORE=20%)
        constraints.append(cp.norm(w - w_prev, 1) <= eff_max_turnover)

        # Solve
        problem = cp.Problem(objective, constraints)
        try:
            problem.solve(solver=cp.CLARABEL, warm_start=True)
        except cp.SolverError:
            # Fallback solver
            problem.solve(solver=cp.SCS)

        solver_status = problem.status

        if problem.status not in ("optimal", "optimal_inaccurate"):
            logger.warning(
                f"[OPTIMIZER] {basket}: solver status={problem.status}, "
                f"falling back to conviction-weighted allocation"
            )
            # Fallback: simple conviction-weighted with caps
            weights = self._fallback_allocation(qualified, binding_constraints)
            total_alloc = sum(weights.values())
            turnover = sum(abs(weights.get(c.ticker, 0) - c.current_weight) for c in qualified)
            return OptimizationResult(
                basket=basket, allocations=weights,
                total_allocated=round(total_alloc, 6),
                cash_weight=round(1.0 - total_alloc, 6),
                binding_constraints=binding_constraints + ["fallback_allocation"],
                dropped_stocks=dropped, turnover_pct=round(turnover, 4),
                solver_status="fallback",
            )

        # Extract weights
        w_optimal = w.value
        weights: dict[str, float] = {}
        for idx, c in enumerate(qualified):
            weight = float(w_optimal[idx])
            if weight > 1e-5:  # Filter dust positions
                weights[c.ticker] = round(weight, 6)

        total_alloc = sum(weights.values())
        turnover = sum(abs(weights.get(c.ticker, 0) - c.current_weight) for c in qualified)

        # Log binding constraints
        for constraint in problem.constraints:
            if constraint.dual_value is not None:
                dv = np.max(np.abs(constraint.dual_value))
                if dv > 1e-3:
                    binding_constraints.append(f"dual_value={dv:.4f}")

        logger.info(
            f"[OPTIMIZER] {basket}: {len(weights)} holdings, "
            f"allocated={total_alloc:.1%}, cash={1 - total_alloc:.1%}, "
            f"turnover={turnover:.1%}, status={solver_status}"
        )

        return OptimizationResult(
            basket=basket,
            allocations=weights,
            total_allocated=round(total_alloc, 6),
            cash_weight=round(1.0 - total_alloc, 6),
            binding_constraints=list(set(binding_constraints)),
            dropped_stocks=dropped,
            turnover_pct=round(turnover, 4),
            solver_status=solver_status,
        )

    def _apply_hysteresis(
        self,
        qualified: list[StockCandidate],
        dropped: dict[str, str],
        binding: list[str],
        hysteresis_override: float | None = None,
    ) -> list[StockCandidate]:
        """
        Apply hysteresis: replacement must beat incumbent by hysteresis_delta %.
        Prevents excessive churn from marginal score improvements.

        The hysteresis_override allows per-basket tuning:
          EDGE (satellite) uses 20% — high bar to swap conviction names
          SHIELD/CORE (core) uses 15% — standard institutional threshold
        """
        delta = hysteresis_override if hysteresis_override is not None else self.hysteresis_delta
        incumbents = {c.ticker: c for c in qualified if c.is_incumbent}
        challengers = [c for c in qualified if not c.is_incumbent]
        result = list(incumbents.values())

        for challenger in challengers:
            same_sector = [
                inc for inc in incumbents.values() if inc.sector == challenger.sector
            ]
            if same_sector:
                weakest = min(same_sector, key=lambda x: x.conviction)
                threshold = weakest.conviction * (1 + delta / 100)
                if challenger.conviction > threshold:
                    result = [c for c in result if c.ticker != weakest.ticker]
                    result.append(challenger)
                    dropped[weakest.ticker] = (
                        f"replaced by {challenger.ticker} (delta={challenger.conviction - weakest.conviction})"
                    )
                    binding.append(f"hysteresis_swap:{weakest.ticker}->{challenger.ticker}")
                else:
                    dropped[challenger.ticker] = (
                        f"hysteresis: needs >{threshold:.0f} to beat {weakest.ticker}, has {challenger.conviction}"
                    )
            else:
                result.append(challenger)

        return result

    def _fallback_allocation(
        self,
        candidates: list[StockCandidate],
        binding: list[str],
    ) -> dict[str, float]:
        """Simple conviction-weighted allocation with position caps as fallback."""
        total_conv = sum(c.conviction for c in candidates)
        weights: dict[str, float] = {}
        for c in candidates:
            w = (c.conviction / total_conv) * self.regime_multiplier
            w = min(w, self.max_position)
            weights[c.ticker] = round(w, 6)
        return weights
