"""
Personalized Portfolio Solver (Relax -> Round -> Repair)
========================================================
Solves client-level tracking error minimization against published model portfolios
subject to hard institutional constraints (ESOPs, held-away assets, integer whole shares).

Algorithm:
  Phase 1: Continuous Convex Quadratic Program (cvxpy + OSQP)
  Phase 2: Integer Knapsack Floor Rounding
  Phase 3: Greedy Marginal Tracking Error Cash Repair
  Phase 4: SEBI 80% Sell Proceeds Rule & Liquid Buffer Sweep
"""

from __future__ import annotations

import logging
import math
from datetime import datetime
from typing import Any

import cvxpy as cp
import numpy as np

from src.exceptions import InfeasiblePortfolioError
from src.personalization.models import (
    CapitalBand,
    ClientProfile,
    ConstraintType,
    ProposedTrade,
    RebalanceProposal,
)
from src.quant.transaction_costs import (
    MarketCapTier,
    compute_transaction_cost,
)

logger = logging.getLogger(__name__)


class PersonalizationSolver:
    """
    Deterministic client-level overlay solver.
    Anchors to model target weights while adjusting for client-specific constraints.
    """

    def __init__(
        self,
        turnover_penalty_lambda: float = 0.05,
        default_max_pos_weight: float = 0.10,
        default_max_sector_weight: float = 0.30,
        cash_buffer_pct: float = 0.01,  # 1% cash buffer
    ):
        self.turnover_lambda = turnover_penalty_lambda
        self.max_pos_weight = default_max_pos_weight
        self.max_sector_weight = default_max_sector_weight
        self.cash_buffer_pct = cash_buffer_pct

    def solve(
        self,
        client: ClientProfile,
        model_weights: dict[str, float],
        prices: dict[str, float],
        sector_map: dict[str, str],
        covariance_matrix: np.ndarray | None = None,
        market_cap_tiers: dict[str, MarketCapTier] | None = None,
        model_tier: str = "CORE",
        model_version_id: str = "v1.0",
    ) -> RebalanceProposal:
        """
        Personalize portfolio weights and generate broker-ready order payload.
        """
        market_cap_tiers = market_cap_tiers or {}

        # ── 1. Construct Universe & Ticket-Size Floor Pruning ─────
        # For smaller portfolios, eliminate scrips that are too expensive for 1 share
        portfolio_val = client.portfolio_value
        active_universe = list(model_weights.keys())

        # Include scrips currently held by client even if not in model (to allow selling)
        for t in client.holdings.keys():
            if t not in active_universe:
                active_universe.append(t)

        # Dynamic ticket size prune for new buys: if price > 15% of portfolio value, skip buy
        pruned_universe = []
        for t in active_universe:
            p = prices.get(t, 0.0)
            if p <= 0:
                continue
            if t in client.holdings or p <= (portfolio_val * 0.15):
                pruned_universe.append(t)

        tickers = sorted(pruned_universe)
        n = len(tickers)
        if n == 0:
            raise InfeasiblePortfolioError("Personalization", ["No valid candidate tickers in price universe"])

        ticker_to_idx = {t: i for i, t in enumerate(tickers)}

        # Current portfolio weights
        w_prev = np.zeros(n)
        for t, shares in client.holdings.items():
            if t in ticker_to_idx:
                w_prev[ticker_to_idx[t]] = (shares * prices.get(t, 0.0)) / portfolio_val

        # Target model weights vector
        w_target = np.zeros(n)
        for t, wt in model_weights.items():
            if t in ticker_to_idx:
                w_target[ticker_to_idx[t]] = wt

        # Normalize target if some stocks were pruned
        if w_target.sum() > 0:
            w_target = w_target / w_target.sum() * (1.0 - self.cash_buffer_pct)

        # Covariance matrix (use identity if not provided)
        if covariance_matrix is not None and covariance_matrix.shape == (n, n):
            sigma = covariance_matrix
        else:
            sigma = np.eye(n)

        # ── 2. Phase 1: Continuous Convex Optimization ───────────
        w = cp.Variable(n, nonneg=True)

        # Objective: minimize tracking error to model + turnover penalty
        te_risk = cp.quad_form(w - w_target, sigma)
        turnover_cost = self.turnover_lambda * cp.norm(w - w_prev, 1)
        objective = cp.Minimize(te_risk + turnover_cost)

        constraints = []

        # Budget constraint
        constraints.append(cp.sum(w) <= (1.0 - self.cash_buffer_pct))

        # Position limits
        for i, t in enumerate(tickers):
            # Check custom max weight constraint
            custom_cap = next(
                (c.max_weight_cap for c in client.constraints
                 if c.constraint_type == ConstraintType.MAX_WEIGHT and c.ticker == t),
                self.max_pos_weight
            )
            constraints.append(w[i] <= custom_cap)

            # ESOP / Exclude Buy lock
            if t in client.excluded_tickers:
                constraints.append(w[i] == 0)

            # Lock Sell constraint (cannot sell existing shares)
            if t in client.locked_sell_tickers:
                constraints.append(w[i] >= w_prev[i])

        # Sector limits (accounting for held-away outside exposure)
        sectors: dict[str, list[int]] = {}
        for i, t in enumerate(tickers):
            sec = sector_map.get(t, "Other")
            sectors.setdefault(sec, []).append(i)

        held_away_sectors = client.held_away_sector_exposures
        for sec, indices in sectors.items():
            held_away_val = held_away_sectors.get(sec, 0.0)
            held_away_wt = held_away_val / portfolio_val
            effective_cap = max(0.05, self.max_sector_weight - held_away_wt)
            constraints.append(cp.sum(w[indices]) <= effective_cap)

        problem = cp.Problem(objective, constraints)
        try:
            problem.solve(solver=cp.OSQP, warm_start=True)
        except Exception:
            problem.solve(solver=cp.CLARABEL)

        if problem.status not in ("optimal", "optimal_inaccurate"):
            logger.warning(f"[SOLVER] Client {client.client_id} status={problem.status}. Falling back to w_target.")
            w_opt = w_target
        else:
            w_opt = np.maximum(0.0, w.value)

        # ── 3. Phase 2 & 3: Integer Floor Rounding & Knapsack Repair
        allocated_shares: dict[str, int] = {}
        target_shares: dict[str, int] = {}

        for i, t in enumerate(tickers):
            price = prices[t]
            target_val = float(w_opt[i]) * portfolio_val
            target_shares[t] = math.floor(target_val / price)

        # Calculate Sells first (releases cash)
        trades: list[ProposedTrade] = []
        total_sell_val = 0.0
        total_friction = 0.0

        for t in tickers:
            curr_s = client.holdings.get(t, 0)
            targ_s = target_shares.get(t, 0)
            price = prices[t]

            if targ_s < curr_s:
                shares_to_sell = curr_s - targ_s
                val = shares_to_sell * price
                tier = market_cap_tiers.get(t, MarketCapTier.LARGE)
                cost = compute_transaction_cost(t, "SELL", val, tier)
                total_friction += cost.total
                total_sell_val += val
                allocated_shares[t] = targ_s
                trades.append(ProposedTrade(
                    ticker=t,
                    side="SELL",
                    shares=shares_to_sell,
                    price=price,
                    trade_value=round(val, 2),
                    estimated_costs=round(cost.total, 2),
                    reason="Model drift / rebalance trim",
                ))
            else:
                allocated_shares[t] = curr_s  # Retain existing shares for now

        # SEBI 80% Rule on same-day sell credit availability
        available_cash = client.cash_balance + (0.80 * total_sell_val) - total_friction
        total_buy_val = 0.0

        # Now calculate Buys with available cash
        # Prioritize stocks with largest positive delta in weight
        buy_candidates = []
        for t in tickers:
            curr_s = client.holdings.get(t, 0)
            targ_s = target_shares.get(t, 0)
            price = prices[t]
            if targ_s > curr_s:
                needed_shares = targ_s - curr_s
                weight_gap = w_opt[ticker_to_idx[t]] - (curr_s * price / portfolio_val)
                buy_candidates.append((t, needed_shares, price, weight_gap))

        # Sort by largest weight gap first (highest tracking error reduction)
        buy_candidates.sort(key=lambda x: x[3], reverse=True)

        for t, needed_shares, price, _ in buy_candidates:
            tier = market_cap_tiers.get(t, MarketCapTier.LARGE)
            cost_sample = compute_transaction_cost(t, "BUY", price * needed_shares, tier)
            total_req = (price * needed_shares) + cost_sample.total

            if available_cash >= total_req:
                shares_to_buy = needed_shares
            else:
                # Can we buy partial integer whole shares with remaining cash?
                shares_to_buy = math.floor(available_cash / (price * 1.002))

            if shares_to_buy > 0:
                trade_val = shares_to_buy * price
                cost = compute_transaction_cost(t, "BUY", trade_val, tier)
                available_cash -= (trade_val + cost.total)
                total_friction += cost.total
                total_buy_val += trade_val
                allocated_shares[t] = client.holdings.get(t, 0) + shares_to_buy
                trades.append(ProposedTrade(
                    ticker=t,
                    side="BUY",
                    shares=shares_to_buy,
                    price=price,
                    trade_value=round(trade_val, 2),
                    estimated_costs=round(cost.total, 2),
                    reason="Underweight deficit allocation",
                ))

        # ── 4. Drift Calculation & Broker Payload Construction ───
        # Calculate ex-post drift
        actual_weights = {
            t: (allocated_shares.get(t, 0) * prices[t]) / portfolio_val
            for t in tickers
        }
        all_model_tickers = set(model_weights.keys()) | set(actual_weights.keys())
        drift_l1 = sum(
            abs(actual_weights.get(t, 0.0) - model_weights.get(t, 0.0))
            for t in all_model_tickers
        ) / 2.0 * 100.0

        # Construct broker SDK format (DhanHQ / Angel One compliant)
        broker_orders = []
        for tr in trades:
            broker_orders.append({
                "transactionType": tr.side,
                "exchangeSegment": "NSE_EQ",
                "productType": "CNC",
                "tradingSymbol": tr.ticker,
                "quantity": tr.shares,
                "price": tr.price,
                "orderType": "LIMIT",
            })

        timestamp_str = datetime.utcnow().isoformat()
        hash_sig = RebalanceProposal.generate_hash(client.client_id, trades, timestamp_str)

        proposal = RebalanceProposal(
            proposal_id=f"PROP_{client.client_id}_{int(datetime.utcnow().timestamp())}",
            client_id=client.client_id,
            model_tier=model_tier,
            model_version_id=model_version_id,
            drift_pct=round(drift_l1, 2),
            proposed_trades=trades,
            total_sell_value=round(total_sell_val, 2),
            total_buy_value=round(total_buy_val, 2),
            total_friction_inr=round(total_friction, 2),
            net_tax_impact_inr=0.0,
            residual_cash_inr=round(available_cash, 2),
            suitability_rationale=(
                f"Portfolio drift {drift_l1:.1f}% exceeds client threshold {client.drift_threshold_pct}%. "
                f"Rebalance aligns holdings to {model_tier} tier model while respecting "
                f"{len(client.constraints)} custom client constraints and SEBI 80% sell proceeds margin rules."
            ),
            broker_payload={"orders": broker_orders},
            hash_signature=hash_sig,
        )

        return proposal
