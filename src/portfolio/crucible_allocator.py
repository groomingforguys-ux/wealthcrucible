"""
Crucible Institutional Portfolio Optimizers
============================================
Ported and adapted from Crucible Quant SaaS (Master_Engine_Fleet/backend/routers/allocator.py)
for Sikka Wealth / WealthCrucible's 4th Personalized AI Portfolio Maker.

Supports 5 deterministic optimization methods:
  1. EQUAL_WEIGHT  - Naive 1/N allocation
  2. MIN_VARIANCE  - Markowitz Minimum Variance (SLSQP QP with bounds & turnover cap)
  3. MAX_SHARPE    - Tangency Portfolio (Rf = 6.5% India G-Sec)
  4. RISK_PARITY   - Equal Risk Contribution (ERC)
  5. HRP           - Hierarchical Risk Parity (Lopez de Prado, 2016)
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage, to_tree
from scipy.optimize import minimize
from scipy.spatial.distance import squareform


INDIA_RISK_FREE_RATE = 0.065  # 6.5% India 10Y G-Sec / Liquid benchmark


class OptimizationMethod(str, Enum):
    EQUAL_WEIGHT = "EQUAL_WEIGHT"
    MIN_VARIANCE = "MIN_VARIANCE"
    MAX_SHARPE = "MAX_SHARPE"
    RISK_PARITY = "RISK_PARITY"
    HRP = "HRP"


def _clean_cov_corr(
    returns_matrix: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Compute annualized mean returns, covariance matrix (with shrinkage ridge),
    and correlation matrix from a (T, N) daily returns array.
    """
    arr = np.nan_to_num(np.asarray(returns_matrix, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
    n_obs, n_assets = arr.shape
    if n_obs < 2:
        cov = np.eye(n_assets, dtype=float) * 0.04
        corr = np.eye(n_assets, dtype=float)
        mu = np.full(n_assets, 0.12, dtype=float)
        return mu, cov, corr

    mu = np.mean(arr, axis=0) * 252.0
    cov = np.cov(arr, rowvar=False) * 252.0
    if cov.ndim == 0:
        cov = np.array([[float(cov)]], dtype=float)

    # Light ridge regularization for numerical stability on small samples
    ridge = 1e-6 * np.eye(n_assets, dtype=float)
    cov = cov + ridge

    std = np.sqrt(np.clip(np.diag(cov), 1e-10, None))
    corr = cov / np.outer(std, std)
    corr = np.clip(np.nan_to_num(corr, nan=0.0), -1.0, 1.0)
    np.fill_diagonal(corr, 1.0)
    return mu, cov, corr


def _slsqp_optimize(
    objective_fn,
    n: int,
    min_w: float = 0.0,
    max_w: float = 1.0,
    current_weights: Optional[np.ndarray] = None,
    max_turnover: Optional[float] = None,
) -> np.ndarray:
    """Solve bounded simplex optimization with optional L1 turnover constraint."""
    eff_min = min(min_w, 1.0 / n) if n > 0 else 0.0
    eff_max = max(max_w, 1.0 / n) if n > 0 else 1.0
    bounds = tuple((eff_min, eff_max) for _ in range(n))
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]

    if max_turnover is not None and current_weights is not None:
        constraints.append({
            "type": "ineq",
            "fun": lambda w: max_turnover - 0.5 * float(np.sum(np.abs(w - current_weights))),
        })

    w0 = (
        np.clip(current_weights, eff_min, eff_max)
        if current_weights is not None and len(current_weights) == n
        else np.full(n, 1.0 / n, dtype=float)
    )
    if np.sum(w0) > 0:
        w0 = w0 / np.sum(w0)
    else:
        w0 = np.full(n, 1.0 / n, dtype=float)

    res = minimize(
        objective_fn,
        w0,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"ftol": 1e-9, "maxiter": 500},
    )
    if not res.success or np.any(np.isnan(res.x)):
        return w0
    w = np.clip(res.x, 0.0, 1.0)
    total = float(np.sum(w))
    return w / total if total > 0 else np.full(n, 1.0 / n, dtype=float)


def optimize_equal_weight(n: int) -> np.ndarray:
    if n <= 0:
        return np.array([], dtype=float)
    return np.full(n, 1.0 / n, dtype=float)


def optimize_min_variance(
    cov: np.ndarray,
    min_w: float = 0.0,
    max_w: float = 1.0,
    current_weights: Optional[np.ndarray] = None,
    max_turnover: Optional[float] = None,
    turnover_penalty: float = 0.0,
) -> np.ndarray:
    n = cov.shape[0]
    if n <= 1:
        return np.ones(n, dtype=float)

    def obj(w: np.ndarray) -> float:
        var = float(w.T @ cov @ w)
        pen = 0.0
        if turnover_penalty > 0 and current_weights is not None:
            pen = turnover_penalty * float(np.sum(np.abs(w - current_weights)))
        return var + pen

    return _slsqp_optimize(obj, n, min_w, max_w, current_weights, max_turnover)


def _shrink_mu_bayes_stein(mu: np.ndarray, cov: np.ndarray, n_obs: int = 504) -> np.ndarray:
    """
    Bayes-Stein / James-Stein shrinkage of sample expected returns toward
    the cross-sectional grand mean to prevent noisy Max-Sharpe corner solutions.
    """
    n = len(mu)
    if n <= 2:
        return mu
    grand_mean = float(np.mean(mu))
    diff = mu - grand_mean
    # Regularized inverse covariance for shrinkage intensity
    diag_var = np.clip(np.diag(cov), 1e-6, None)
    quad = float(np.sum((diff ** 2) / diag_var))
    # Shrinkage intensity w in [0.25, 0.85]
    raw_alpha = (n + 2.0) / max((n + 2.0) + max(n_obs, 20) * quad / 252.0, 1e-6)
    alpha = float(np.clip(raw_alpha, 0.25, 0.85))
    return (1.0 - alpha) * mu + alpha * grand_mean


def _shrink_cov_diagonal(cov: np.ndarray, shrinkage: float = 0.20) -> np.ndarray:
    """Convex shrinkage toward diagonal variance matrix (Ledoit-Wolf-style stabilization)."""
    n = cov.shape[0]
    if n <= 1:
        return cov
    target = np.diag(np.diag(cov))
    return (1.0 - shrinkage) * cov + shrinkage * target + 1e-6 * np.eye(n, dtype=float)


def optimize_max_sharpe(
    mu: np.ndarray,
    cov: np.ndarray,
    rf: float = INDIA_RISK_FREE_RATE,
    min_w: float = 0.0,
    max_w: float = 1.0,
    current_weights: Optional[np.ndarray] = None,
    max_turnover: Optional[float] = None,
    turnover_penalty: float = 0.0,
) -> np.ndarray:
    n = cov.shape[0]
    if n <= 1:
        return np.ones(n, dtype=float)

    reg_cov = _shrink_cov_diagonal(cov, shrinkage=0.20)
    shrunk_mu = _shrink_mu_bayes_stein(mu, reg_cov)

    def obj(w: np.ndarray) -> float:
        ret = float(w @ shrunk_mu)
        vol = float(np.sqrt(max(w.T @ reg_cov @ w, 1e-10)))
        sharpe = (ret - rf) / vol
        pen = 0.0
        if turnover_penalty > 0 and current_weights is not None:
            pen = turnover_penalty * float(np.sum(np.abs(w - current_weights)))
        return -sharpe + pen

    return _slsqp_optimize(obj, n, min_w, max_w, current_weights, max_turnover)


def optimize_risk_parity(
    cov: np.ndarray,
    min_w: float = 0.0,
    max_w: float = 1.0,
    current_weights: Optional[np.ndarray] = None,
    max_turnover: Optional[float] = None,
    turnover_penalty: float = 0.0,
) -> np.ndarray:
    n = cov.shape[0]
    if n <= 1:
        return np.ones(n, dtype=float)

    def obj(w: np.ndarray) -> float:
        port_var = float(w.T @ cov @ w)
        if port_var <= 1e-12:
            return 0.0
        rc = (w * (cov @ w)) / port_var
        pen = 0.0
        if turnover_penalty > 0 and current_weights is not None:
            pen = turnover_penalty * float(np.sum(np.abs(w - current_weights)))
        return float(np.sum((rc - 1.0 / n) ** 2)) + pen

    return _slsqp_optimize(obj, n, min_w, max_w, current_weights, max_turnover)


def optimize_hrp(
    cov: np.ndarray,
    corr: np.ndarray,
    min_w: float = 0.0,
    max_w: float = 1.0,
    current_weights: Optional[np.ndarray] = None,
    max_turnover: Optional[float] = None,
    turnover_penalty: float = 0.0,
) -> np.ndarray:
    """Hierarchical Risk Parity (Lopez de Prado, 2016)."""
    n = cov.shape[0]
    if n <= 1:
        return np.ones(n, dtype=float)

    clean_corr = np.nan_to_num(corr, nan=0.0, posinf=1.0, neginf=-1.0)
    dist = np.sqrt(np.clip(0.5 * (1.0 - clean_corr), 0.0, 1.0))
    np.fill_diagonal(dist, 0.0)
    condensed_dist = squareform(dist, checks=False)
    link = linkage(condensed_dist, method="single")

    def get_quasi_diag(root) -> list[int]:
        nodes = [root]
        res: list[int] = []
        while nodes:
            curr = nodes.pop(0)
            if curr.is_leaf():
                res.append(int(curr.id))
            else:
                nodes.insert(0, curr.right)
                nodes.insert(0, curr.left)
        return res

    sort_ix = get_quasi_diag(to_tree(link, rd=False))
    w = pd.Series(1.0, index=sort_ix, dtype=float)
    cluster_items = [sort_ix]

    while cluster_items:
        cluster_items = [
            item[j:k]
            for item in cluster_items
            for j, k in ((0, len(item) // 2), (len(item) // 2, len(item)))
            if len(item) > 1
        ]
        for i in range(0, len(cluster_items), 2):
            c1 = cluster_items[i]
            c2 = cluster_items[i + 1]

            def cluster_var(items: list[int]) -> float:
                sub_cov = cov[np.ix_(items, items)]
                diag = np.diag(sub_cov)
                if np.any(diag <= 0):
                    inv_diag = (diag <= 0).astype(float)
                else:
                    inv_diag = np.min(diag) / diag
                w_sub = inv_diag / np.sum(inv_diag)
                return max(float(w_sub.T @ sub_cov @ w_sub), 0.0)

            v1 = cluster_var(c1)
            v2 = cluster_var(c2)
            alpha = v2 / (v1 + v2) if (v1 + v2) > 0 else 0.5
            w[c1] *= alpha
            w[c2] *= 1.0 - alpha

    weights = np.zeros(n, dtype=float)
    for orig_idx, w_val in w.items():
        weights[int(orig_idx)] = float(w_val)

    total = float(np.sum(weights))
    weights = weights / total if total > 0 else np.full(n, 1.0 / n, dtype=float)

    # Enforce per-asset bounds or turnover cap if needed
    if np.any(weights < min_w - 1e-6) or np.any(weights > max_w + 1e-6) or (
        current_weights is not None and max_turnover is not None
    ):
        target = weights.copy()

        def project_obj(w_vec: np.ndarray) -> float:
            dist_sq = float(np.sum((w_vec - target) ** 2))
            pen = 0.0
            if turnover_penalty > 0 and current_weights is not None:
                pen = turnover_penalty * float(np.sum(np.abs(w_vec - current_weights)))
            return dist_sq + pen

        weights = _slsqp_optimize(
            project_obj, n, min_w, max_w, current_weights, max_turnover
        )

    return weights


def compute_optimal_weights(
    tickers: list[str],
    returns_df: Optional[pd.DataFrame] = None,
    method: OptimizationMethod = OptimizationMethod.HRP,
    min_weight: float = 0.02,
    max_weight: float = 0.25,
    current_weights: Optional[dict[str, float]] = None,
    max_turnover: Optional[float] = None,
    turnover_penalty: float = 0.0,
) -> dict[str, float]:
    """
    Compute optimal normalized portfolio weights for `tickers` using the
    requested Crucible institutional optimization method.
    """
    if not tickers:
        return {}
    n = len(tickers)
    if n == 1:
        return {tickers[0]: 1.0}

    if method == OptimizationMethod.EQUAL_WEIGHT or returns_df is None or returns_df.empty:
        w = optimize_equal_weight(n)
        return {t: round(float(val), 6) for t, val in zip(tickers, w)}

    aligned = returns_df.reindex(columns=tickers).fillna(0.0)
    mu, cov, corr = _clean_cov_corr(aligned.to_numpy(dtype=float))

    curr_arr = None
    if current_weights:
        curr_arr = np.array([float(current_weights.get(t, 0.0)) for t in tickers], dtype=float)
        if np.sum(curr_arr) > 0:
            curr_arr = curr_arr / np.sum(curr_arr)

    if method == OptimizationMethod.MIN_VARIANCE:
        w = optimize_min_variance(cov, min_weight, max_weight, curr_arr, max_turnover, turnover_penalty)
    elif method == OptimizationMethod.MAX_SHARPE:
        w = optimize_max_sharpe(mu, cov, INDIA_RISK_FREE_RATE, min_weight, max_weight, curr_arr, max_turnover, turnover_penalty)
    elif method == OptimizationMethod.RISK_PARITY:
        w = optimize_risk_parity(cov, min_weight, max_weight, curr_arr, max_turnover, turnover_penalty)
    else:
        w = optimize_hrp(cov, corr, min_weight, max_weight, curr_arr, max_turnover, turnover_penalty)

    total = float(np.sum(w))
    if total <= 0:
        w = optimize_equal_weight(n)
    else:
        w = w / total

    return {t: round(float(val), 6) for t, val in zip(tickers, w)}
