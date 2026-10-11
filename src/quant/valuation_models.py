"""
Quantitative Valuation Models
==============================
Deterministic mathematical models for stock scoring, portfolio construction,
and risk assessment. All formulas are implemented with explicit inputs so
that every number can be audited against primary sources.

Formulas:
  1. Black-Litterman — Posterior expected returns with investor views
  2. Piotroski F-Score — 9-point fundamental strength score (0–9)
  3. Beneish M-Score  — Probability of earnings manipulation (accounting fraud detection)
  4. Altman Z-Score   — Bankruptcy / financial distress prediction
  5. Kelly Criterion  — Optimal fractional bet sizing

All functions accept plain dicts — no ORM models, no LLM calls, no network.
They are pure math that can be unit-tested with synthetic inputs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from scipy import stats as sp_stats

# ---------------------------------------------------------------------------
# 1. Black-Litterman (Black & Litterman, 1992)
# ---------------------------------------------------------------------------

@dataclass
class BLView:
    """A single absolute or relative view held by the investor."""
    ticker: str               # or "" for relative (see below)
    expected_return: float    # decimal, e.g. 0.12 = 12%
    other_ticker: str | None = None  # None for absolute view
    confidence: float = 1.0   # 0–1; maps to omega diagonal via tau * var


def black_litterman(
    market_caps: dict[str, float],
    risk_aversion: float,
    tau: float,
    views: list[BLView],
    market_vol: float = 0.18,  # Annualised equity volatility
    risk_free_rate: float = 0.065,
) -> dict[str, Any]:
    """
    Compute posterior expected returns via the Black-Litterman model.

    Parameters
    ----------
    market_caps : dict[str, float]
        Ticker -> market capitalisation in ₹.
    risk_aversion : float
        Investor risk-aversion coefficient (lambda).
    tau : float
        Uncertainty scaling factor (e.g. 0.05 = market equilibrium variance scaled down).
    views : list[BLView]
        Investor's subjective views on returns.
    market_vol : float
        Annualised market portfolio volatility.
    risk_free_rate : float
        Risk-free rate (decimal).

    Returns
    -------
    dict with:
        - posterior_returns : dict[str, float]  ticker -> posterior expected return
        - equilibrium_returns : dict[str, float]
        - portfolio_weights : dict[str, float]  optimal weights
        - portfolio_sharpe : float
    """
    tickers = sorted(market_caps.keys())
    n = len(tickers)
    total_cap = sum(market_caps.values())
    w_mkt = np.array([market_caps[t] / total_cap for t in tickers])

    # Market-implied equilibrium excess returns: pi = delta * Sigma * w_mkt
    sigma = market_vol ** 2 * np.eye(n)  # Simplified: diagonal covariance
    pi = risk_aversion * sigma @ w_mkt    # Implied excess returns

    # Build pick matrix P and view returns Q
    k = len(views)
    if k == 0:
        # No views — return equilibrium weights
        return {
            "posterior_returns": dict(zip(tickers, pi)),
            "equilibrium_returns": dict(zip(tickers, pi)),
            "portfolio_weights": dict(zip(tickers, w_mkt)),
            "portfolio_sharpe": 0.0,
            "error": "No views provided — returns equilibrium allocation.",
        }

    P = np.zeros((k, n))
    Q = np.zeros(k)
    omega_diag = np.zeros(k)

    for i, view in enumerate(views):
        if view.other_ticker is not None:
            # Relative view: return(a) - return(b) = expected_return
            P[i, tickers.index(view.ticker)] = 1.0
            P[i, tickers.index(view.other_ticker)] = -1.0
        else:
            P[i, tickers.index(view.ticker)] = 1.0
        Q[i] = view.expected_return

        # Omega: uncertainty proportional to confidence (lower confidence → higher omega)
        omega_diag[i] = (1.0 - view.confidence) / max(view.confidence, 0.01) * tau * \
                        (P[i] @ sigma @ P[i].T)

    Omega = np.diag(omega_diag)

    # Black-Litterman posterior
    # tau * Sigma inverse + P' * Omega^{-1} * P
    tau_sigma_inv = (1.0 / tau) * np.linalg.inv(sigma)
    p_omega_inv_p = P.T @ np.linalg.inv(Omega) @ P
    posterior_precision = tau_sigma_inv + p_omega_inv_p

    # Posterior mean
    bl_mean = np.linalg.inv(posterior_precision) @ (
        tau_sigma_inv @ pi + P.T @ np.linalg.inv(Omega) @ Q
    )

    # Posterior excess returns + risk-free rate
    posterior_returns = bl_mean + risk_free_rate

    # Optimal weights: w = (1 / lambda) * Sigma^{-1} * mu
    w_opt = (1.0 / risk_aversion) * np.linalg.inv(sigma) @ bl_mean
    w_opt = np.maximum(w_opt, 0)  # Long-only constraint
    w_opt = w_opt / w_opt.sum()   # Normalise

    port_return = w_opt @ posterior_returns
    port_vol = math.sqrt(w_opt @ sigma @ w_opt)
    sharpe = (port_return - risk_free_rate) / port_vol if port_vol > 0 else 0.0

    return {
        "posterior_returns": dict(zip(tickers, posterior_returns)),
        "equilibrium_returns": dict(zip(tickers, pi + risk_free_rate)),
        "portfolio_weights": dict(zip(tickers, w_opt)),
        "portfolio_expected_return": float(port_return),
        "portfolio_volatility": float(port_vol),
        "portfolio_sharpe": float(sharpe),
    }


# ---------------------------------------------------------------------------
# 2. Piotroski F-Score (Piotroski, 2000)
# ---------------------------------------------------------------------------

def piotroski_f_score(
    net_income_current: float,
    net_income_prior: float,
    operating_cashflow_current: float,
    operating_cashflow_prior: float,
    roa_current: float,
    roa_prior: float,
    leverage_current: float,
    leverage_prior: float,
    current_ratio_current: float,
    current_ratio_prior: float,
    shares_outstanding_current: float,
    shares_outstanding_prior: float,
    gross_margin_current: float,
    gross_margin_prior: float,
) -> dict[str, Any]:
    """
    Compute the Piotroski F-Score (0–9 scale) for a single company.

    Nine binary signals:
      Profitability (4): ROA > 0, CFO > 0, ROA improves, CFO > ROA
      Leverage/Liquidity (3): LEV decreases, CR increases, no new shares
      Operating Efficiency (2): GM improves, turnover stable

    Parameters
    ----------
    All values are raw accounting figures or ratios.
    Current/prior refer to fiscal years ending in the current and prior year.

    Returns
    -------
    dict with:
        - f_score : int (0–9)
        - signals : dict[str, bool] individual binary signals
    """
    signals: dict[str, bool] = {}

    # Profitability
    signals["roa_positive"] = net_income_current > 0
    signals["cfo_positive"] = operating_cashflow_current > 0
    signals["roa_improving"] = roa_current > roa_prior
    signals["cfo_gt_roa"] = operating_cashflow_current > net_income_current  # CFO > NPAT

    # Leverage / Liquidity
    signals["leverage_decreasing"] = leverage_current < leverage_prior
    signals["current_ratio_improving"] = current_ratio_current > current_ratio_prior
    signals["no_new_shares"] = shares_outstanding_current <= shares_outstanding_prior

    # Operating Efficiency
    signals["gross_margin_improving"] = gross_margin_current > gross_margin_prior
    # Asset turnover: revenue / total_assets; stable if current >= prior
    # We approximate: if GM improves, turnover is assumed stable (simplified)
    signals["turnover_stable"] = gross_margin_current >= gross_margin_prior * 0.95

    f_score = sum(1 for v in signals.values() if v)

    rating: Literal["WEAK", "MODERATE", "STRONG", "EXCEPTIONAL"]
    if f_score <= 3:
        rating = "WEAK"
    elif f_score <= 5:
        rating = "MODERATE"
    elif f_score <= 7:
        rating = "STRONG"
    else:
        rating = "EXCEPTIONAL"

    return {
        "ticker": "COMPUTED",
        "f_score": f_score,
        "rating": rating,
        "signals": signals,
        "interpretation": f"F-Score {f_score}/9 ({rating}). "
                           "7+ suggests strong financial health with upside potential.",
    }


# ---------------------------------------------------------------------------
# 3. Beneish M-Score (Beneish, 1999)
# ---------------------------------------------------------------------------

def beneish_m_score(
    dso_current: float,        # Days Sales Outstanding (current year)
    dso_prior: float,          # Days Sales Outstanding (prior year)
    gm_index: float,           # Gross Margin Index = GM current / GM prior
    tva_index: float,          # Total Assets Index = TA current / TA prior
    sge_index: float,          # Sales-Generators Expense Index = SGE current / SGE prior
    cedi: float,               # Current Earnings Deficit Index = abs(CFO / TA) / abs(NI / TA)
    leverage_current: float,   # Debt-to-equity ratio (current)
    leverage_prior: float,     # Debt-to-equity ratio (prior)
    liquidity_current: float,  # Current ratio (current)
    liquidity_prior: float,    # Current ratio (prior)
) -> dict[str, Any]:
    """
    Compute the Beneish M-Score to detect earnings manipulation.

    Formula:
      M = -4.84 + 0.92*DSO + 0.528*GMIndex - 0.401*TVA + 0.892*SGEIndex
          + 0.11*CEDI - 0.172*LEVI - 0.178*LVI + 0.241*DEPI

    Where:
      DSO  = Δ(Receivables / Revenue) — increase in DSO suggests revenue inflation
      GMIndex = Gross Margin current / Gross Margin prior — sudden improvement is suspicious
      TVA  = Δ(Total Assets / Prior TA) — asset growth spurts
      SGEIndex = SG&A current / SG&A prior — spending cuts to inflate earnings
      CEDI = abs(CFO/TA) / abs(NI/TA) — earnings quality flag
      LEVI = Leverage Index — Δ(DE / prior DE)
      LVI  = Liquidity Index — Δ(Current Ratio / prior CR)
      DEPI = Depreciation Index — Δ(depreciation / prior TA)

    Interpretation:
      M < -1.78 : Unlikely manipulator (clean)
      M > -1.78 : Potential manipulator (red flag)

    Returns
    -------
    dict with:
        - m_score : float
        - manipulation_probability : float (logistic transform)
        - verdict : "CLEAN" | "SUSPECT"
        - component_breakdown : dict
    """
    # DSO component: change in days sales outstanding
    dso_change = (dso_current / dso_prior) if dso_prior > 0 else 1.0

    # Leverage index: change in debt-to-equity
    levi = (leverage_current / leverage_prior) if leverage_prior > 0 else 1.0

    # Liquidity index: change in current ratio
    lvi = (liquidity_current / liquidity_prior) if liquidity_prior > 0 else 1.0

    # DEPI approximation: assume depreciation scales with assets
    depi = tva_index  # Simplified — depreciation typically tracks asset base

    # Component breakdown
    components = {
        "dso_component": 0.92 * dso_change,
        "gm_index_component": 0.528 * gm_index,
        "tva_component": -0.401 * tva_index,
        "sge_component": 0.892 * sge_index,
        "cedi_component": 0.11 * cedi,
        "levi_component": -0.172 * levi,
        "lvi_component": -0.178 * lvi,
        "depi_component": 0.241 * depi,
    }

    m_score = (
        -4.84
        + 0.92 * dso_change
        + 0.528 * gm_index
        - 0.401 * tva_index
        + 0.892 * sge_index
        + 0.11 * cedi
        - 0.172 * levi
        - 0.178 * lvi
        + 0.241 * depi
    )

    # Logistic probability of manipulation (Beneish, 1999)
    # P = 1 / (1 + exp(-z)) where z = 1.1595 + 0.9517 * M
    z = 1.1595 + 0.9517 * m_score
    manipulation_prob = 1.0 / (1.0 + math.exp(-z))

    verdict = "SUSPECT" if m_score > -1.78 else "CLEAN"

    return {
        "m_score": round(m_score, 4),
        "manipulation_probability": round(manipulation_prob, 4),
        "verdict": verdict,
        "component_breakdown": {k: round(v, 4) for k, v in components.items()},
        "threshold": -1.78,
        "interpretation": (
            f"M-Score = {m_score:.4f} ({verdict}). "
            f"{'Red flag: elevated probability of earnings manipulation.' if verdict == 'SUSPECT' else 'No significant red flags detected.'}"
        ),
    }


# ---------------------------------------------------------------------------
# 4. Altman Z-Score (Altman, 1968 — adapted for Indian companies)
# ---------------------------------------------------------------------------

def altman_z_score(
    working_capital: float,
    total_assets: float,
    retained_earnings: float,
    ebit: float,
    market_cap: float,
    total_liabilities: float,
    revenue: float,
) -> dict[str, Any]:
    """
    Compute the Altman Z-Score for Indian publicly-listed companies.

    Formula:
      Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5

    Where:
      X1 = Working Capital / Total Assets      (liquidity)
      X2 = Retained Earnings / Total Assets     (cumulative profitability)
      X3 = EBIT / Total Assets                  (asset efficiency)
      X4 = Market Cap / Total Liabilities       (solvency)
      X5 = Revenue / Total Assets               (asset turnover)

    Interpretation (Indian threshold adjustments):
      Z > 2.91 : Safe zone (low bankruptcy risk)
      1.23 < Z < 2.91 : Grey zone
      Z < 1.23 : Distress zone (high bankruptcy risk)

    Parameters
    ----------
    working_capital : float    Current assets - current liabilities
    total_assets : float
    retained_earnings : float
    ebit : float              Earnings before interest and tax
    market_cap : float        Equity market capitalisation
    total_liabilities : float
    revenue : float

    Returns
    -------
    dict with:
        - z_score : float
        - risk_zone : "SAFE" | "GREY" | "DISTRESS"
        - x1 .. x5 : individual ratios
        - interpretation : str
    """
    if total_assets == 0:
        return {
            "z_score": 0.0,
            "risk_zone": "UNKNOWN",
            "x1": 0.0, "x2": 0.0, "x3": 0.0, "x4": 0.0, "x5": 0.0,
            "interpretation": "Cannot compute: total_assets is zero.",
        }

    x1 = working_capital / total_assets
    x2 = retained_earnings / total_assets
    x3 = ebit / total_assets
    x4 = market_cap / total_liabilities if total_liabilities > 0 else 10.0
    x5 = revenue / total_assets

    z_score = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5

    if z_score > 2.91:
        risk_zone = "SAFE"
    elif z_score > 1.23:
        risk_zone = "GREY"
    else:
        risk_zone = "DISTRESS"

    return {
        "z_score": round(z_score, 4),
        "risk_zone": risk_zone,
        "x1": round(x1, 4),
        "x2": round(x2, 4),
        "x3": round(x3, 4),
        "x4": round(x4, 4),
        "x5": round(x5, 4),
        "interpretation": (
            f"Z-Score = {z_score:.4f} ({risk_zone} zone). "
            f"{'Low bankruptcy risk. Financially healthy.' if risk_zone == 'SAFE' else 'Moderate risk — monitor closely.' if risk_zone == 'GREY' else 'High bankruptcy risk — exercise extreme caution.'}"
        ),
    }


# ---------------------------------------------------------------------------
# 5. Kelly Criterion (Kelly, 1956)
# ---------------------------------------------------------------------------

@dataclass
class KellyResult:
    """Optimal bet sizing via the Kelly criterion."""
    ticker: str
    edge: float             # Expected excess return (decimal)
    win_probability: float  # Probability of positive return
    loss_probability: float # Probability of negative return
    avg_win: float          # Average win as fraction of stake
    avg_loss: float         # Average loss as fraction of stake (positive number)
    kelly_fraction: float   # Optimal fraction of bankroll (decimal)
    kelly_pct: float        # Kelly fraction as percentage
    half_kelly_fraction: float  # Conservative half-Kelly
    half_kelly_pct: float
    position_value: float   # Position value given portfolio size
    capped_fraction: float  # Kelly capped at 25% for diversification
    capped_pct: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "ticker": self.ticker,
            "edge": round(self.edge, 4),
            "win_probability": round(self.win_probability, 4),
            "loss_probability": round(self.loss_probability, 4),
            "avg_win": round(self.avg_win, 4),
            "avg_loss": round(self.avg_loss, 4),
            "kelly_fraction": round(self.kelly_fraction, 4),
            "kelly_pct": round(self.kelly_pct, 2),
            "half_kelly_fraction": round(self.half_kelly_fraction, 4),
            "half_kelly_pct": round(self.half_kelly_pct, 2),
            "position_value": round(self.position_value, 2),
            "capped_fraction": round(self.capped_fraction, 4),
            "capped_pct": round(self.capped_pct, 2),
        }


def kelly_criterion(
    ticker: str,
    portfolio_value: float,
    expected_return: float,       # Decimal, e.g. 0.15 = 15%
    downside_probability: float,  # Probability of loss
    upside_probability: float,    # Probability of gain
    avg_upside: float,            # Average upside as fraction (e.g. 0.20 = 20%)
    avg_downside: float,          # Average downside as fraction (positive number)
    max_position_pct: float = 0.25,  # Hard cap on any single position
) -> dict[str, Any]:
    """
    Compute optimal position sizing via the Kelly criterion.

    Kelly formula:
      f* = (p * b - q) / b
      where:
        p = probability of winning
        q = probability of losing = 1 - p
        b = average win / average loss (net win per unit risked)

    Practical guardrails:
      - Use half-Kelly (f*/2) for real-world implementation (reduces volatility drag)
      - Cap at max_position_pct for diversification
      - If Kelly is negative, position = 0

    Parameters
    ----------
    ticker : str
    portfolio_value : float
    expected_return : float
    downside_probability : float
    upside_probability : float
    avg_upside : float
    avg_downside : float
    max_position_pct : float

    Returns
    -------
    dict with full Kelly analysis.
    """
    win_prob = upside_probability
    loss_prob = downside_probability
    b = avg_upside / avg_downside if avg_downside > 0 else 10.0  # payoff ratio
    q = 1.0 - win_prob

    # Standard Kelly
    kelly_fraction = (win_prob * b - q) / b if b > 0 else 0.0

    # Half-Kelly (recommended for implementation)
    half_kelly = kelly_fraction / 2.0

    # Apply cap
    capped = min(half_kelly, max_position_pct)
    capped = max(0.0, capped)  # No shorting

    position_value = capped * portfolio_value

    return {
        "ticker": ticker,
        "edge": round(expected_return, 4),
        "win_probability": round(win_prob, 4),
        "loss_probability": round(loss_prob, 4),
        "avg_win": round(avg_upside, 4),
        "avg_loss": round(avg_downside, 4),
        "kelly_fraction": round(kelly_fraction, 4),
        "kelly_pct": round(kelly_fraction * 100, 2),
        "half_kelly_fraction": round(half_kelly, 4),
        "half_kelly_pct": round(half_kelly * 100, 2),
        "position_value": round(position_value, 2),
        "capped_fraction": round(capped, 4),
        "capped_pct": round(capped * 100, 2),
    }


# ---------------------------------------------------------------------------
# Combined Score — integrate all 5 models into a single stock score
# ---------------------------------------------------------------------------

def combined_stock_score(
    piotroski_f: int,
    beneish_m: float,
    altman_z: float,
    black_litterman_return: float,
    kelly_capped_pct: float,
) -> dict[str, Any]:
    """
    Aggregate 5 quantitative models into a composite stock score (0–100).

    Weighting:
      Piotroski F-Score  : 25%  (fundamental health)
      Beneish M-Score    : 15%  (fraud detection; inverted — lower is better)
      Altman Z-Score     : 20%  (bankruptcy risk; inverted — higher is better)
      Black-Litterman    : 20%  (expected return alpha)
      Kelly Criterion    : 20%  (optimal sizing as conviction signal)

    Returns
    -------
    dict with:
        - composite_score : float (0–100)
        - breakdown : dict[str, float]  individual model scores
        - rating : str
        - recommendation : str
    """
    # Normalize each component to 0–100

    # Piotroski: 0–9 → 0–100
    piotroski_norm = (piotroski_f / 9.0) * 100

    # Beneish: M < -1.78 is clean; convert to 0–100
    # M = -3.0 → clean (100), M = 0.0 → manipulator (0)
    beneish_norm = max(0.0, min(100.0, (1.78 - beneish_m) / (1.78 + 3.0) * 100))

    # Altman Z: Z > 2.91 safe (100), Z < 1.23 distress (0)
    altman_norm = max(0.0, min(100.0, (altman_z - 1.23) / (2.91 - 1.23) * 100))

    # Black-Litterman: convert return to score
    # BL return > 0.20 → 100, BL return < 0 → 0
    bl_norm = max(0.0, min(100.0, (black_litterman_return + 0.05) / 0.25 * 100))

    # Kelly: capped fraction directly maps to conviction
    kelly_norm = kelly_capped_pct * 100  # e.g. 0.15 → 15

    # Weighted composite
    composite = (
        0.25 * piotroski_norm
        + 0.15 * beneish_norm
        + 0.20 * altman_norm
        + 0.20 * bl_norm
        + 0.20 * kelly_norm
    )

    if composite >= 75:
        rating = "STRONG_BUY"
        recommendation = "All five models align. High conviction — position per Kelly sizing."
    elif composite >= 60:
        rating = "BUY"
        recommendation = "Strong fundamental backing with favorable risk metrics."
    elif composite >= 40:
        rating = "HOLD"
        recommendation = "Mixed signals — maintain current position, monitor for upgrades."
    elif composite >= 25:
        rating = "REDUCE"
        recommendation = "Some red flags — consider trimming position size."
    else:
        rating = "AVOID"
        recommendation = "Multiple models flag distress. Avoid or reduce to cash."

    return {
        "composite_score": round(composite, 2),
        "rating": rating,
        "recommendation": recommendation,
        "breakdown": {
            "piotroski_f_score": round(piotroski_norm, 2),
            "beneish_m_score": round(beneish_norm, 2),
            "altman_z_score": round(altman_norm, 2),
            "black_litterman_alpha": round(bl_norm, 2),
            "kelly_conviction": round(kelly_norm, 2),
        },
        "weights": {
            "piotroski": 0.25,
            "beneish": 0.15,
            "altman_z": 0.20,
            "black_litterman": 0.20,
            "kelly": 0.20,
        },
    }
