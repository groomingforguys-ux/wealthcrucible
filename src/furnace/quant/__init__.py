"""Layer 1: Deterministic Regime-Conditional Quant Engine for Furnace One."""

from src.furnace.quant.covariance import (
    RegimeCovarianceResult,
    compute_regime_covariance,
)
from src.furnace.quant.irf import (
    IRFHorizonPoint,
    IRFResult,
    run_lagged_shock_irf,
)
from src.furnace.quant.ranker import (
    MultiFactorRankResult,
    SectorRankSignal,
    rank_sectors_multifactor,
)
from src.furnace.quant.regime import (
    HistoricalAnalog,
    MacroRegimeResult,
    REGIME_LABELS,
    detect_macro_regime,
)
from src.furnace.quant.stress_test import (
    SCENARIO_DEFINITIONS,
    HoldingStressImpact,
    PortfolioStressTestResult,
    stress_test_portfolio,
)
from src.furnace.quant.volatility import (
    DownsideRiskForecastResult,
    SectorDownsideForecast,
    forecast_sector_downside_risk,
)

__all__ = [
    "HistoricalAnalog",
    "HoldingStressImpact",
    "IRFHorizonPoint",
    "IRFResult",
    "MacroRegimeResult",
    "MultiFactorRankResult",
    "PortfolioStressTestResult",
    "REGIME_LABELS",
    "RegimeCovarianceResult",
    "SCENARIO_DEFINITIONS",
    "SectorRankSignal",
    "DownsideRiskForecastResult",
    "SectorDownsideForecast",
    "compute_regime_covariance",
    "detect_macro_regime",
    "forecast_sector_downside_risk",
    "rank_sectors_multifactor",
    "run_lagged_shock_irf",
    "stress_test_portfolio",
]
