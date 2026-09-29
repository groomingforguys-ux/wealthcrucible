"""
Barra-Style Rolling Covariance & Dynamic Risk Budgeting Engine
==============================================================
Computes rolling multi-asset covariance matrices, Marginal Contribution
to Risk (MCR), Value-at-Risk (VaR), and Conditional Value-at-Risk (CVaR)
directly from 25-year historical Parquet market data.

Zero-Math Invariant:
  All returns alignment, covariance shrinkage, risk attribution, and
  parametric/historical tail-risk metrics execute deterministically in
  Python using NumPy, SciPy, and Polars.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
from pydantic import BaseModel, Field

logger = logging.getLogger("CovarianceEngine")

HISTORICAL_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "historical"
STOCKS_DIR = HISTORICAL_DIR / "stocks"


class RiskContribution(BaseModel):
    """Constituent-level risk decomposition."""
    ticker: str
    weight_pct: float
    annualized_volatility_pct: float
    marginal_contribution_to_risk: float   # MCR = (Sigma * w)_i / sigma_p
    percentage_contribution_to_risk: float # PCR = (w_i * MCR_i) / sigma_p * 100
    risk_to_weight_ratio: float            # PCR / Weight (>1.2 means stock adds disproportionate risk)


class PortfolioRiskAnalytics(BaseModel):
    """Institutional portfolio risk profile computed over rolling lookback."""
    portfolio_name: str
    lookback_trading_days: int
    analyzed_date_range: tuple[str, str]
    portfolio_annualized_volatility_pct: float
    var_95_1day_pct: float                 # 95% 1-day Value-at-Risk
    var_99_1day_pct: float                 # 99% 1-day Value-at-Risk
    var_99_10day_pct: float                # 99% 10-day Basel regulatory VaR
    cvar_99_expected_shortfall_pct: float  # Expected loss in worst 1% tail events
    diversification_ratio: float           # Weighted average vol / Portfolio vol (>1.0 = diversified)
    highest_risk_driver: str
    risk_contributions: list[RiskContribution]
    covariance_matrix: list[list[float]]   # N x N covariance matrix
    correlation_matrix: list[list[float]]  # N x N correlation matrix
    tickers: list[str]
    risk_warnings: list[str]


class RollingCovarianceEngine:
    """Computes robust covariance matrices and risk budgets from Parquet files."""

    def __init__(self, stocks_dir: Path = STOCKS_DIR):
        self.stocks_dir = stocks_dir

    def load_aligned_returns(
        self,
        tickers: list[str],
        lookback_days: int = 252,
    ) -> tuple[pl.DataFrame, list[str]]:
        """
        Load and align daily percentage returns across multiple stocks.
        Performs inner join on trading dates to eliminate non-trading days.
        """
        valid_dfs = []
        valid_tickers = []

        for t in tickers:
            parquet_file = self.stocks_dir / f"{t.upper()}.parquet"
            if not parquet_file.exists():
                logger.warning(f"Historical Parquet data missing for {t}")
                continue

            try:
                df = pl.read_parquet(parquet_file)
                if "date" in df.columns and "daily_return" in df.columns:
                    # Select date and daily_return, drop nulls
                    sub = df.select([
                        pl.col("date"),
                        pl.col("daily_return").fill_null(0.0).alias(t.upper()),
                    ]).drop_nulls()
                    valid_dfs.append(sub)
                    valid_tickers.append(t.upper())
            except Exception as e:
                logger.error(f"Error reading Parquet for {t}: {e}")

        if len(valid_tickers) < 2:
            raise ValueError(f"Need at least 2 valid stocks to compute covariance. Found: {valid_tickers}")

        # Align on date via iterative inner joins
        aligned = valid_dfs[0]
        for next_df in valid_dfs[1:]:
            aligned = aligned.join(next_df, on="date", how="inner")

        aligned = aligned.sort("date")

        # Slice to the trailing lookback window
        if len(aligned) > lookback_days:
            aligned = aligned.tail(lookback_days)

        return aligned, valid_tickers

    def compute_risk_analytics(
        self,
        holdings: list[dict[str, Any]],
        lookback_days: int = 252,
        portfolio_name: str = "Portfolio Risk Profile",
        shrinkage_intensity: float = 0.10,
    ) -> PortfolioRiskAnalytics:
        """
        Compute institutional risk analytics and risk budgeting.

        Parameters
        ----------
        holdings : list[dict]
            List containing 'ticker' and 'weight'.
            Example: [{"ticker": "TCS", "weight": 20.0}, {"ticker": "INFY", "weight": 20.0}]
        lookback_days : int
            Trailing days (default 252 for 1 year).
        """
        input_weights = {h["ticker"].upper(): float(h["weight"]) for h in holdings}
        raw_tickers = list(input_weights.keys())

        # Load aligned returns
        aligned_df, active_tickers = self.load_aligned_returns(raw_tickers, lookback_days=lookback_days)
        n_obs = len(aligned_df)
        n_assets = len(active_tickers)

        if n_obs < 30:
            raise ValueError(f"Insufficient aligned trading days ({n_obs}). Need at least 30.")

        # Extract return matrix as NumPy array (T x N)
        return_matrix = aligned_df.select(active_tickers).to_numpy()

        # Re-normalize weights for active tickers
        w_raw = np.array([input_weights[t] for t in active_tickers], dtype=float)
        w = w_raw / np.sum(w_raw)

        # 1. Sample Covariance Matrix (annualized by 252)
        sample_cov = np.cov(return_matrix, rowvar=False) * 252.0

        # 2. Ledoit-Wolf Style Shrinkage toward identity to guarantee positive semi-definiteness
        prior_diag = np.diag(np.diag(sample_cov))
        shrunk_cov = (1.0 - shrinkage_intensity) * sample_cov + shrinkage_intensity * prior_diag

        # Asset volatilities
        asset_vols = np.sqrt(np.diag(shrunk_cov)) * 100.0

        # Correlation matrix
        inv_std = np.diag(1.0 / np.sqrt(np.diag(shrunk_cov)))
        corr_matrix = inv_std @ shrunk_cov @ inv_std
        np.fill_diagonal(corr_matrix, 1.0)

        # 3. Portfolio Volatility: sigma_p = sqrt(w^T * Sigma * w)
        port_variance = float(w.T @ shrunk_cov @ w)
        port_vol = math.sqrt(max(1e-8, port_variance))
        port_vol_pct = port_vol * 100.0

        # 4. Marginal Contribution to Risk (MCR) & Percentage Contribution to Risk (PCR)
        mcr = (shrunk_cov @ w) / port_vol  # shape: (N,)
        pcr = (w * mcr) / port_vol * 100.0 # Percentage of total risk

        # 5. Value-at-Risk & Tail Risk Metrics
        daily_port_vol = port_vol / math.sqrt(252.0)
        var_95_1d = 1.645 * daily_port_vol * 100.0
        var_99_1d = 2.326 * daily_port_vol * 100.0
        var_99_10d = var_99_1d * math.sqrt(10.0)

        # Historical CVaR (Expected Shortfall) of portfolio daily returns
        portfolio_daily_returns = return_matrix @ w
        cutoff_idx = max(1, int(len(portfolio_daily_returns) * 0.01))
        sorted_daily = np.sort(portfolio_daily_returns)
        cvar_99 = float(-np.mean(sorted_daily[:cutoff_idx])) * 100.0

        # 6. Diversification Ratio = (Weighted Average Asset Vol) / Portfolio Vol
        weighted_avg_vol = float(np.sum(w * (asset_vols / 100.0)))
        diversification_ratio = round(weighted_avg_vol / port_vol, 2) if port_vol > 0 else 1.0

        # 7. Construct Risk Contributions List
        contributions: list[RiskContribution] = []
        highest_pcr = -1.0
        highest_risk_ticker = active_tickers[0]
        warnings = []

        for i, t in enumerate(active_tickers):
            pcr_val = float(pcr[i])
            w_pct = float(w[i] * 100.0)
            ratio = round(pcr_val / w_pct, 2) if w_pct > 0 else 1.0

            if pcr_val > highest_pcr:
                highest_pcr = pcr_val
                highest_risk_ticker = t

            if ratio >= 1.5 and w_pct >= 5.0:
                warnings.append(
                    f"Disproportionate Risk Concentration: {t} carries {w_pct:.1f}% weight but drives {pcr_val:.1f}% of total portfolio volatility."
                )

            contributions.append(
                RiskContribution(
                    ticker=t,
                    weight_pct=round(w_pct, 1),
                    annualized_volatility_pct=round(float(asset_vols[i]), 1),
                    marginal_contribution_to_risk=round(float(mcr[i]), 4),
                    percentage_contribution_to_risk=round(pcr_val, 1),
                    risk_to_weight_ratio=ratio,
                )
            )

        if port_vol_pct > 22.0:
            warnings.append(f"Elevated Portfolio Volatility: Annualized volatility is {port_vol_pct:.1f}% (above institutional benchmark cap of 20%).")

        date_min = str(aligned_df["date"][0])
        date_max = str(aligned_df["date"][-1])

        return PortfolioRiskAnalytics(
            portfolio_name=portfolio_name,
            lookback_trading_days=n_obs,
            analyzed_date_range=(date_min, date_max),
            portfolio_annualized_volatility_pct=round(port_vol_pct, 2),
            var_95_1day_pct=round(var_95_1d, 2),
            var_99_1day_pct=round(var_99_1d, 2),
            var_99_10day_pct=round(var_99_10d, 2),
            cvar_99_expected_shortfall_pct=round(cvar_99, 2),
            diversification_ratio=diversification_ratio,
            highest_risk_driver=highest_risk_ticker,
            risk_contributions=contributions,
            covariance_matrix=[[round(float(x), 6) for x in row] for row in shrunk_cov],
            correlation_matrix=[[round(float(x), 4) for x in row] for row in corr_matrix],
            tickers=active_tickers,
            risk_warnings=warnings,
        )
