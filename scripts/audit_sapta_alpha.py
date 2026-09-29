import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import polars as pl
from src.risk.covariance_engine import RollingCovarianceEngine
from src.risk.aladdin_stress_tester import run_aladdin_stress_test

holdings = [
    {"ticker": "SHRIRAMFIN", "weight": 17.0, "sector": "Financials"},
    {"ticker": "TITAN", "weight": 17.0, "sector": "Consumer"},
    {"ticker": "BAJAJ-AUTO", "weight": 17.0, "sector": "Automobile"},
    {"ticker": "HINDALCO", "weight": 14.0, "sector": "Capital Goods"},
    {"ticker": "BHARTIARTL", "weight": 13.0, "sector": "Telecom"},
    {"ticker": "ICICIBANK", "weight": 12.0, "sector": "Financials"},
    {"ticker": "SUNPHARMA", "weight": 10.0, "sector": "Healthcare"},
]

# 1. Rolling Covariance & Risk Decomposition
cov_engine = RollingCovarianceEngine()
risk_profile = cov_engine.compute_risk_analytics(
    holdings=holdings,
    lookback_days=504,  # Trailing 2-year lookback
    portfolio_name="Sapta Alpha (7-Stock Tactical)",
)

# 2. Aladdin Crisis Stress Test
stress_report = run_aladdin_stress_test(
    holdings=holdings,
    portfolio_name="Sapta Alpha",
)

# 3. 5-Year Backtest metrics from aligned parquet data
aligned_df, active_tickers = cov_engine.load_aligned_returns(
    [h["ticker"] for h in holdings],
    lookback_days=1260, # 5 years
)

weights = np.array([17, 17, 17, 14, 13, 12, 10], dtype=float) / 100.0
port_returns = aligned_df.select(active_tickers).to_numpy() @ weights
cum_nav = np.cumprod(1.0 + port_returns)

total_return = (cum_nav[-1] - 1.0) * 100
years = len(port_returns) / 252.0
cagr = ((cum_nav[-1]) ** (1.0 / years) - 1.0) * 100
ann_vol = np.std(port_returns) * np.sqrt(252) * 100
sharpe = (cagr - 6.5) / ann_vol

running_max = np.maximum.accumulate(cum_nav)
drawdowns = (cum_nav - running_max) / running_max * 100
max_dd = float(np.min(drawdowns))

output = {
    "name": "Sapta Alpha",
    "holdings_count": 7,
    "cagr_5yr_pct": round(cagr, 2),
    "total_return_5yr_pct": round(total_return, 2),
    "annualized_volatility_pct": round(ann_vol, 2),
    "sharpe_ratio": round(sharpe, 2),
    "max_drawdown_pct": round(max_dd, 2),
    "diversification_ratio": risk_profile.diversification_ratio,
    "highest_risk_driver": risk_profile.highest_risk_driver,
    "var_99_10day_pct": risk_profile.var_99_10day_pct,
    "cvar_99_expected_shortfall_pct": risk_profile.cvar_99_expected_shortfall_pct,
    "risk_warnings": risk_profile.risk_warnings,
    "gfc_2008_drawdown_pct": next(s.portfolio_simulated_drawdown_pct for s in stress_report.crises_simulations if s.regime == "GFC_2008"),
    "covid_2020_drawdown_pct": next(s.portfolio_simulated_drawdown_pct for s in stress_report.crises_simulations if s.regime == "COVID_2020"),
    "market_beta": stress_report.portfolio_market_beta,
    "crude_beta": stress_report.crude_oil_sensitivity_beta,
}

print(json.dumps(output, indent=2))
