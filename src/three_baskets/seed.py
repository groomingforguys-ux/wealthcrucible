"""Clean initial catalog and TRI price seeder for the Unified 3-Basket Engine."""

from __future__ import annotations

import math
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from src.three_baskets.db_models import (
    BasketConstituentORM,
    BasketORM,
    BasketVersionORM,
    InstrumentORM,
    MarketPriceDailyORM,
)
from src.three_baskets.models import (
    BasketConstituentModel,
    BasketModel,
    InstrumentMetadata,
    InstrumentModel,
    validate_version_publish_invariants,
)


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


SEED_INSTRUMENTS: list[dict[str, Any]] = [
    # --- Basket 1: Equity Core (12 liquid NSE Nifty 500 stocks) ---
    {"id": "inst-hdfcbank", "isin": "INE040A01034", "symbol": "HDFCBANK", "amfi_code": None, "name": "HDFC Bank Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 1760.0, "annual_drift": 0.14, "vol": 0.17, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    {"id": "inst-icicibank", "isin": "INE090A01021", "symbol": "ICICIBANK", "amfi_code": None, "name": "ICICI Bank Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 1295.0, "annual_drift": 0.16, "vol": 0.19, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    {"id": "inst-infy", "isin": "INE009A01021", "symbol": "INFY", "amfi_code": None, "name": "Infosys Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 1880.0, "annual_drift": 0.13, "vol": 0.21, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    {"id": "inst-tcs", "isin": "INE467B01029", "symbol": "TCS", "amfi_code": None, "name": "Tata Consultancy Services Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 4120.0, "annual_drift": 0.12, "vol": 0.18, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    {"id": "inst-reliance", "isin": "INE002A01018", "symbol": "RELIANCE", "amfi_code": None, "name": "Reliance Industries Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 1310.0, "annual_drift": 0.14, "vol": 0.20, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    {"id": "inst-lt", "isin": "INE018A01030", "symbol": "LT", "amfi_code": None, "name": "Larsen & Toubro Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 3640.0, "annual_drift": 0.17, "vol": 0.22, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    {"id": "inst-bhartiartl", "isin": "INE397D01024", "symbol": "BHARTIARTL", "amfi_code": None, "name": "Bharti Airtel Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 1610.0, "annual_drift": 0.18, "vol": 0.20, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    {"id": "inst-itc", "isin": "INE154A01025", "symbol": "ITC", "amfi_code": None, "name": "ITC Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 475.0, "annual_drift": 0.12, "vol": 0.15, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    {"id": "inst-sunpharma", "isin": "INE044A01036", "symbol": "SUNPHARMA", "amfi_code": None, "name": "Sun Pharmaceutical Industries Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 1820.0, "annual_drift": 0.15, "vol": 0.19, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    {"id": "inst-titan", "isin": "INE280A01028", "symbol": "TITAN", "amfi_code": None, "name": "Titan Company Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 3390.0, "annual_drift": 0.16, "vol": 0.22, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    {"id": "inst-bel", "isin": "INE263A01024", "symbol": "BEL", "amfi_code": None, "name": "Bharat Electronics Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 295.0, "annual_drift": 0.19, "vol": 0.24, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    {"id": "inst-trent", "isin": "INE849A01020", "symbol": "TRENT", "amfi_code": None, "name": "Trent Ltd", "asset_class": "EQUITY", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 6250.0, "annual_drift": 0.21, "vol": 0.26, "metadata": {"lot_size": 1, "is_growth_nav": True}},
    # --- Basket 2: Multi-Asset Balanced (100% NSE Demat Exchange Rail) ---
    {"id": "inst-niftybees", "isin": "INF204KB14I2", "symbol": "NIFTYBEES", "amfi_code": None, "name": "Nippon India ETF Nifty 50 BeES", "asset_class": "ETF", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 272.0, "annual_drift": 0.135, "vol": 0.15, "metadata": {"lot_size": 1, "ter_bps": 4, "is_growth_nav": True}},
    {"id": "inst-juniorbees", "isin": "INF204KB15I9", "symbol": "JUNIORBEES", "amfi_code": None, "name": "Nippon India ETF Nifty Next 50 Junior BeES", "asset_class": "ETF", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 745.0, "annual_drift": 0.165, "vol": 0.20, "metadata": {"lot_size": 1, "ter_bps": 15, "is_growth_nav": True}},
    {"id": "inst-goldbees", "isin": "INF204KB17I5", "symbol": "GOLDBEES", "amfi_code": None, "name": "Nippon India ETF Gold BeES", "asset_class": "ETF", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 64.5, "annual_drift": 0.115, "vol": 0.13, "metadata": {"lot_size": 1, "ter_bps": 79, "is_growth_nav": True}},
    {"id": "inst-silverietf", "isin": "INF109KC1Y54", "symbol": "SILVERIETF", "amfi_code": None, "name": "ICICI Prudential Silver ETF", "asset_class": "ETF", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 91.0, "annual_drift": 0.125, "vol": 0.23, "metadata": {"lot_size": 1, "ter_bps": 40, "is_growth_nav": True}},
    {"id": "inst-liquidcase", "isin": "INF0R8F01034", "symbol": "LIQUIDCASE", "amfi_code": None, "name": "Zerodha Nifty 1D Rate Liquid ETF (Growth)", "asset_class": "ETF", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 106.8, "annual_drift": 0.068, "vol": 0.005, "metadata": {"lot_size": 1, "ter_bps": 16, "is_growth_nav": True}},
    {"id": "inst-gilt5ybees", "isin": "INF204KC1030", "symbol": "GILT5YBEES", "amfi_code": None, "name": "Nippon India ETF Nifty 5 yr Benchmark G-Sec", "asset_class": "ETF", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 59.2, "annual_drift": 0.076, "vol": 0.035, "metadata": {"lot_size": 1, "ter_bps": 10, "is_growth_nav": True}},
    {"id": "inst-embassy", "isin": "INE041025011", "symbol": "EMBASSY", "amfi_code": None, "name": "Embassy Office Parks REIT", "asset_class": "REIT", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 382.0, "annual_drift": 0.065, "vol": 0.12, "quarterly_dist": 5.6, "metadata": {"lot_size": 1, "is_growth_nav": False}},
    {"id": "inst-mindspace", "isin": "INE0CCU25019", "symbol": "MINDSPACE", "amfi_code": None, "name": "Mindspace Business Parks REIT", "asset_class": "REIT", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 365.0, "annual_drift": 0.065, "vol": 0.12, "quarterly_dist": 5.1, "metadata": {"lot_size": 1, "is_growth_nav": False}},
    {"id": "inst-indigrid", "isin": "INE219X23014", "symbol": "INDIGRID", "amfi_code": None, "name": "IndiGrid Infrastructure Trust (InvIT)", "asset_class": "INVIT", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 144.0, "annual_drift": 0.045, "vol": 0.09, "quarterly_dist": 3.75, "metadata": {"lot_size": 1, "is_growth_nav": False}},
    # --- Basket 3A: MF Wealth Core (MFD_REGULAR) ---
    {"id": "inst-mf-ppfcf-reg", "isin": "INF879O01019", "symbol": "PPFCF-REG", "amfi_code": 122640, "name": "Parag Parikh Flexi Cap Fund - Regular Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "REGULAR", "base_price": 78.4, "annual_drift": 0.155, "vol": 0.13, "metadata": {"min_initial_amt": 1000, "min_additional_amt": 1000, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 200, "ter_bps": 133, "is_growth_nav": True}},
    {"id": "inst-mf-nippon-sc-reg", "isin": "INF204K01HY3", "symbol": "NIPSC-REG", "amfi_code": 113177, "name": "Nippon India Small Cap Fund - Regular Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "REGULAR", "base_price": 168.5, "annual_drift": 0.19, "vol": 0.21, "metadata": {"min_initial_amt": 5000, "min_additional_amt": 1000, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 100, "ter_bps": 141, "is_growth_nav": True}},
    {"id": "inst-mf-icici-div-reg", "isin": "INF109KA1TX4", "symbol": "ICICIDIV-REG", "amfi_code": 129310, "name": "ICICI Prudential Dividend Yield Fund - Regular Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "REGULAR", "base_price": 51.2, "annual_drift": 0.145, "vol": 0.14, "metadata": {"min_initial_amt": 5000, "min_additional_amt": 1000, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 100, "ter_bps": 182, "is_growth_nav": True}},
    {"id": "inst-mf-kotak-arb-reg", "isin": "INF174K01302", "symbol": "KOTAKARB-REG", "amfi_code": 105968, "name": "Kotak Arbitrage Fund - Regular Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "REGULAR", "base_price": 36.1, "annual_drift": 0.073, "vol": 0.012, "metadata": {"min_initial_amt": 5000, "min_additional_amt": 1000, "investment_multiples": 1, "exit_load_days": 30, "exit_load_bps": 25, "ter_bps": 102, "is_growth_nav": True}},
    {"id": "inst-mf-hdfc-gold-reg", "isin": "INF179K01LC5", "symbol": "HDFCGOLD-REG", "amfi_code": 115934, "name": "HDFC Gold ETF Fund of Fund - Regular Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "REGULAR", "base_price": 24.8, "annual_drift": 0.115, "vol": 0.13, "metadata": {"min_initial_amt": 100, "min_additional_amt": 100, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 100, "ter_bps": 50, "is_growth_nav": True}},
    # --- Basket 3B: MF Wealth Core (RIA_DIRECT parallel template) ---
    {"id": "inst-mf-ppfcf-dir", "isin": "INF879O01027", "symbol": "PPFCF-DIR", "amfi_code": 122639, "name": "Parag Parikh Flexi Cap Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 96.55, "annual_drift": 0.162, "vol": 0.13, "metadata": {"min_initial_amt": 1000, "min_additional_amt": 1000, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 200, "ter_bps": 63, "is_growth_nav": True}},
    {"id": "inst-mf-nippon-sc-dir", "isin": "INF204K01K15", "symbol": "NIPSC-DIR", "amfi_code": 118778, "name": "Nippon India Small Cap Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 189.2, "annual_drift": 0.198, "vol": 0.21, "metadata": {"min_initial_amt": 5000, "min_additional_amt": 1000, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 100, "ter_bps": 67, "is_growth_nav": True}},
    {"id": "inst-mf-icici-div-dir", "isin": "INF109KA1UA0", "symbol": "ICICIDIV-DIR", "amfi_code": 129312, "name": "ICICI Prudential Dividend Yield Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 60.87, "annual_drift": 0.154, "vol": 0.14, "metadata": {"min_initial_amt": 5000, "min_additional_amt": 1000, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 100, "ter_bps": 81, "is_growth_nav": True}},
    {"id": "inst-mf-kotak-arb-dir", "isin": "INF174K01LC6", "symbol": "KOTAKARB-DIR", "amfi_code": 119771, "name": "Kotak Arbitrage Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 43.86, "annual_drift": 0.078, "vol": 0.012, "metadata": {"min_initial_amt": 5000, "min_additional_amt": 1000, "investment_multiples": 1, "exit_load_days": 30, "exit_load_bps": 25, "ter_bps": 43, "is_growth_nav": True}},
    {"id": "inst-mf-hdfc-gold-dir", "isin": "INF179K01VX0", "symbol": "HDFCGOLD-DIR", "amfi_code": 119132, "name": "HDFC Gold ETF Fund of Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 26.4, "annual_drift": 0.120, "vol": 0.13, "metadata": {"min_initial_amt": 100, "min_additional_amt": 100, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 100, "ter_bps": 18, "is_growth_nav": True}},
    # --- Sikka Master Sheet Canonical MF Direct Instruments (specs/sikka_v1/baskets.json) ---
    {"id": "inst-mf-old-bridge-dir", "isin": "INF0R8701014", "symbol": "OBFF-DIR", "amfi_code": 152358, "name": "Old Bridge Focused Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 14.05, "annual_drift": 0.175, "vol": 0.17, "metadata": {"min_initial_amt": 5000, "min_additional_amt": 1000, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 100, "ter_bps": 85, "is_growth_nav": True}},
    {"id": "inst-mf-bajaj-flexi-dir", "isin": "INF0QA701292", "symbol": "BJFLEXI-DIR", "amfi_code": 151895, "name": "Bajaj Finserv Flexi Cap Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 17.37, "annual_drift": 0.168, "vol": 0.16, "metadata": {"min_initial_amt": 500, "min_additional_amt": 100, "investment_multiples": 1, "exit_load_days": 180, "exit_load_bps": 100, "ter_bps": 52, "is_growth_nav": True}},
    {"id": "inst-mf-abakkus-flexi-dir", "isin": "INF0Z5401012", "symbol": "ABKFLEXI-DIR", "amfi_code": 154043, "name": "Abakkus Flexi Cap Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 11.51, "annual_drift": 0.172, "vol": 0.18, "metadata": {"min_initial_amt": 500, "min_additional_amt": 100, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 100, "ter_bps": 68, "is_growth_nav": True}},
    {"id": "inst-mf-dsp-sc-dir", "isin": "INF740K01QD9", "symbol": "DSPSC-DIR", "amfi_code": 119212, "name": "DSP Small Cap Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 249.83, "annual_drift": 0.195, "vol": 0.22, "metadata": {"min_initial_amt": 100, "min_additional_amt": 100, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 100, "ter_bps": 88, "is_growth_nav": True}},
    {"id": "inst-mf-bandhan-sc-dir", "isin": "INF194KB1AJ8", "symbol": "BDHNSC-DIR", "amfi_code": 147946, "name": "Bandhan Small Cap Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 56.91, "annual_drift": 0.205, "vol": 0.22, "metadata": {"min_initial_amt": 1000, "min_additional_amt": 1000, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 100, "ter_bps": 42, "is_growth_nav": True}},
    {"id": "inst-mf-groww-sc-dir", "isin": "INF666M01JU9", "symbol": "GRWSC-DIR", "amfi_code": 154063, "name": "Groww Small Cap Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 13.05, "annual_drift": 0.190, "vol": 0.23, "metadata": {"min_initial_amt": 500, "min_additional_amt": 100, "investment_multiples": 1, "exit_load_days": 365, "exit_load_bps": 100, "ter_bps": 65, "is_growth_nav": True}},
    {"id": "inst-mf-axis-inc-arb-dir", "isin": "INF846K01Z44", "symbol": "AXISINC-DIR", "amfi_code": 153924, "name": "Axis Income Plus Arbitrage Active FoF - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 10.67, "annual_drift": 0.082, "vol": 0.025, "metadata": {"min_initial_amt": 100, "min_additional_amt": 100, "investment_multiples": 1, "exit_load_days": 30, "exit_load_bps": 25, "ter_bps": 35, "is_growth_nav": True}},
    {"id": "inst-mf-edel-reits-dir", "isin": "INF754K01UD3", "symbol": "EDELREIT-DIR", "amfi_code": 154548, "name": "Edelweiss Nifty REITs & Realty Index Fund - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 9.99, "annual_drift": 0.135, "vol": 0.19, "metadata": {"min_initial_amt": 100, "min_additional_amt": 100, "investment_multiples": 1, "exit_load_days": 30, "exit_load_bps": 10, "ter_bps": 40, "is_growth_nav": True}},
    {"id": "inst-mf-mirae-gold-sil-dir", "isin": "INF769K01MZ9", "symbol": "MIRAEGS-DIR", "amfi_code": 153812, "name": "Mirae Asset Gold & Silver Passive FoF - Direct Growth", "asset_class": "MF", "execution_rail": "RTA_MF", "plan_type": "DIRECT", "base_price": 12.93, "annual_drift": 0.125, "vol": 0.16, "metadata": {"min_initial_amt": 5000, "min_additional_amt": 1000, "investment_multiples": 1, "exit_load_days": 15, "exit_load_bps": 5, "ter_bps": 20, "is_growth_nav": True}},
    {"id": "inst-raajmarg-invit", "isin": "INE0U6V23015", "symbol": "RIIT", "amfi_code": None, "name": "Raajmarg InvIT (NSE Listed Yield)", "asset_class": "INVIT", "execution_rail": "DEMAT_EXCHANGE", "plan_type": "NA", "base_price": 118.7, "annual_drift": 0.085, "vol": 0.09, "quarterly_dist": 2.8, "metadata": {"lot_size": 1, "is_growth_nav": False}},
]


MULTI_ASSET_PRESETS: dict[str, dict[str, int]] = {
    "AGGRESSIVE": {
        "inst-niftybees": 4000,
        "inst-juniorbees": 2000,
        "inst-goldbees": 1000,
        "inst-silverietf": 500,
        "inst-embassy": 500,
        "inst-mindspace": 500,
        "inst-indigrid": 500,
        "inst-liquidcase": 500,
        "inst-gilt5ybees": 500,
    },
    "BALANCED": {
        "inst-niftybees": 3000,
        "inst-juniorbees": 1500,
        "inst-goldbees": 1000,
        "inst-silverietf": 500,
        "inst-embassy": 500,
        "inst-mindspace": 500,
        "inst-indigrid": 500,
        "inst-liquidcase": 1500,
        "inst-gilt5ybees": 1000,
    },
    "CONSERVATIVE": {
        "inst-niftybees": 2000,
        "inst-juniorbees": 500,
        "inst-goldbees": 1000,
        "inst-silverietf": 500,
        "inst-embassy": 700,
        "inst-mindspace": 600,
        "inst-indigrid": 700,
        "inst-liquidcase": 2000,
        "inst-gilt5ybees": 2000,
    },
}


SEED_BASKETS: list[dict[str, Any]] = [
    {
        "id": "basket-equity-core",
        "slug": "equity-core",
        "name": "Sikka Equity Core",
        "category": "EQUITY",
        "execution_rail": "DEMAT_EXCHANGE",
        "regulatory_mode": "RA_MODEL",
        "rebalance_drift_bps": 500,
        "rebalance_cadence": "QUARTERLY",
        "risk_profile": "AGGRESSIVE",
        "status": "ACTIVE",
        "preset_weights": None,
        "description": "12 liquid NSE Nifty 500 core compounding leaders, capped at 10% single-stock weight with quarterly rebalancing and direct Demat custody.",
        "constituents": [
            ("inst-hdfcbank", "CORE_EQUITY", 950, 500, 1000),
            ("inst-icicibank", "CORE_EQUITY", 950, 500, 1000),
            ("inst-reliance", "CORE_EQUITY", 950, 500, 1000),
            ("inst-infy", "CORE_EQUITY", 850, 400, 1000),
            ("inst-tcs", "CORE_EQUITY", 800, 400, 1000),
            ("inst-lt", "CORE_EQUITY", 900, 400, 1000),
            ("inst-bhartiartl", "CORE_EQUITY", 900, 400, 1000),
            ("inst-itc", "DEFENSIVE_EQUITY", 750, 300, 1000),
            ("inst-sunpharma", "DEFENSIVE_EQUITY", 800, 300, 1000),
            ("inst-titan", "CONSUMER_GROWTH", 750, 300, 1000),
            ("inst-bel", "INDUSTRIAL_GROWTH", 700, 300, 1000),
            ("inst-trent", "CONSUMER_GROWTH", 700, 300, 1000),
        ],
    },
    {
        "id": "basket-multi-asset-balanced",
        "slug": "multi-asset-balanced",
        "name": "Sikka Multi-Asset Allocation",
        "category": "MULTI_ASSET",
        "execution_rail": "DEMAT_EXCHANGE",
        "regulatory_mode": "RIA_DIRECT",
        "rebalance_drift_bps": 500,
        "rebalance_cadence": "QUARTERLY",
        "risk_profile": "BALANCED",
        "status": "ACTIVE",
        "preset_weights": MULTI_ASSET_PRESETS,
        "description": "Single-rail NSE Demat multi-asset architecture blending Nifty/Next-50 ETFs, Gold & Silver ETFs, listed REITs/InvITs, and Growth Liquid/G-Sec ETFs.",
        "constituents": [
            ("inst-niftybees", "CORE_EQUITY", 3000, 1500, 4500),
            ("inst-juniorbees", "CORE_EQUITY", 1500, 500, 2500),
            ("inst-goldbees", "GOLD_SILVER", 1000, 500, 2000),
            ("inst-silverietf", "GOLD_SILVER", 500, 0, 1000),
            ("inst-embassy", "REIT_INVIT", 500, 0, 1000),
            ("inst-mindspace", "REIT_INVIT", 500, 0, 1000),
            ("inst-indigrid", "REIT_INVIT", 500, 0, 1000),
            ("inst-liquidcase", "DEBT_CASH", 1500, 500, 3000),
            ("inst-gilt5ybees", "DEBT_CASH", 1000, 500, 2500),
        ],
    },
    {
        "id": "basket-mf-wealth-core",
        "slug": "mf-wealth-core",
        "name": "Sikka MF Wealth Core (Regular)",
        "category": "MF",
        "execution_rail": "RTA_MF",
        "regulatory_mode": "MFD_REGULAR",
        "rebalance_drift_bps": 500,
        "rebalance_cadence": "SEMI_ANNUAL",
        "risk_profile": "BALANCED",
        "status": "ACTIVE",
        "preset_weights": None,
        "description": "5-sleeve AMFI mutual fund portfolio combining Flexi-Cap, Small-Cap, Dividend Yield, Arbitrage, and Gold FoF with 365-day exit-load protection.",
        "constituents": [
            ("inst-mf-ppfcf-reg", "FLEXI_CAP", 3500, 2000, 5000),
            ("inst-mf-nippon-sc-reg", "SMALL_CAP", 1500, 500, 2500),
            ("inst-mf-icici-div-reg", "DIVIDEND_YIELD", 1500, 500, 2500),
            ("inst-mf-kotak-arb-reg", "ARBITRAGE", 2000, 1000, 3500),
            ("inst-mf-hdfc-gold-reg", "GOLD_SILVER", 1500, 500, 2500),
        ],
    },
    {
        "id": "basket-mf-wealth-core-direct",
        "slug": "mf-wealth-core-direct",
        "name": "Sikka MF Wealth Core (Direct)",
        "category": "MF",
        "execution_rail": "RTA_MF",
        "regulatory_mode": "RIA_DIRECT",
        "rebalance_drift_bps": 500,
        "rebalance_cadence": "SEMI_ANNUAL",
        "risk_profile": "BALANCED",
        "status": "ACTIVE",
        "preset_weights": None,
        "description": "Zero-commission Direct-plan 5-sleeve AMFI mutual fund portfolio for SEBI RIA advisory clients.",
        "constituents": [
            ("inst-mf-ppfcf-dir", "FLEXI_CAP", 3500, 2000, 5000),
            ("inst-mf-nippon-sc-dir", "SMALL_CAP", 1500, 500, 2500),
            ("inst-mf-icici-div-dir", "DIVIDEND_YIELD", 1500, 500, 2500),
            ("inst-mf-kotak-arb-dir", "ARBITRAGE", 2000, 1000, 3500),
            ("inst-mf-hdfc-gold-dir", "GOLD_SILVER", 1500, 500, 2500),
        ],
    },
    # --- Sikka Master Sheet Canonical 3 MF Direct Baskets (specs/sikka_v1/baskets.json) ---
    {
        "id": "basket-mf-aggressive-direct",
        "slug": "mf-aggressive-direct",
        "name": "Sikka MF Aggressive (Direct)",
        "category": "MF",
        "execution_rail": "RTA_MF",
        "regulatory_mode": "RIA_DIRECT",
        "rebalance_drift_bps": 500,
        "rebalance_cadence": "ANNUAL",
        "risk_profile": "AGGRESSIVE",
        "status": "ACTIVE",
        "preset_weights": None,
        "description": "80% Equity long-run compounding model (10+ yr horizon) across Focused, Flexi-Cap, Small-Cap, REITs/Realty, and Gold & Silver Passive FoF.",
        "constituents": [
            ("inst-mf-old-bridge-dir", "CORE_EQUITY", 1500, 500, 2500),
            ("inst-mf-bajaj-flexi-dir", "CORE_EQUITY", 1250, 500, 2000),
            ("inst-mf-abakkus-flexi-dir", "CORE_EQUITY", 1000, 500, 2000),
            ("inst-mf-ppfcf-dir", "CORE_EQUITY", 1000, 500, 2000),
            ("inst-mf-dsp-sc-dir", "SMALL_CAP_SATELLITE", 1000, 0, 1500),
            ("inst-mf-bandhan-sc-dir", "SMALL_CAP_SATELLITE", 1000, 0, 1500),
            ("inst-mf-groww-sc-dir", "SMALL_CAP_SATELLITE", 750, 0, 1500),
            ("inst-mf-edel-reits-dir", "REAL_ASSETS", 1500, 500, 2500),
            ("inst-mf-mirae-gold-sil-dir", "DIVERSIFIER", 1000, 500, 2000),
        ],
    },
    {
        "id": "basket-mf-balanced-direct",
        "slug": "mf-balanced-direct",
        "name": "Sikka MF Balanced (Direct)",
        "category": "MF",
        "execution_rail": "RTA_MF",
        "regulatory_mode": "RIA_DIRECT",
        "rebalance_drift_bps": 500,
        "rebalance_cadence": "QUARTERLY",
        "risk_profile": "BALANCED",
        "status": "ACTIVE",
        "preset_weights": None,
        "description": "55% Equity compounding model (7+ yr horizon) cushioned by 20% Kotak Arbitrage ballast, 15% REITs/Realty, and 10% Gold & Silver FoF.",
        "constituents": [
            ("inst-mf-old-bridge-dir", "CORE_EQUITY", 1500, 500, 2500),
            ("inst-mf-bajaj-flexi-dir", "CORE_EQUITY", 1000, 500, 2000),
            ("inst-mf-abakkus-flexi-dir", "CORE_EQUITY", 1000, 500, 2000),
            ("inst-mf-ppfcf-dir", "CORE_EQUITY", 750, 500, 2000),
            ("inst-mf-dsp-sc-dir", "SMALL_CAP_SATELLITE", 500, 0, 1500),
            ("inst-mf-bandhan-sc-dir", "SMALL_CAP_SATELLITE", 750, 0, 1500),
            ("inst-mf-kotak-arb-dir", "BALLAST", 2000, 1000, 3500),
            ("inst-mf-edel-reits-dir", "REAL_ASSETS", 1500, 500, 2500),
            ("inst-mf-mirae-gold-sil-dir", "DIVERSIFIER", 1000, 500, 2000),
        ],
    },
    {
        "id": "basket-mf-conservative-direct",
        "slug": "mf-conservative-direct",
        "name": "Sikka MF Conservative (Direct)",
        "category": "MF",
        "execution_rail": "RTA_MF",
        "regulatory_mode": "RIA_DIRECT",
        "rebalance_drift_bps": 500,
        "rebalance_cadence": "MONTHLY",
        "risk_profile": "CONSERVATIVE",
        "status": "ACTIVE",
        "preset_weights": None,
        "description": "35% Equity capital-preservation model (5+ yr horizon) with Arbitrage & Income+Arb ballast, Gold & Silver FoF, and REITs/Realty (7.5% RIIT Demat yield sleeve routed via Edelweiss REITs Index for pure-RTA MF execution).",
        "constituents": [
            ("inst-mf-old-bridge-dir", "CORE_EQUITY", 500, 0, 1500),
            ("inst-mf-bajaj-flexi-dir", "CORE_EQUITY", 750, 0, 1500),
            ("inst-mf-ppfcf-dir", "CORE_EQUITY", 750, 0, 1500),
            ("inst-mf-icici-div-dir", "CORE_EQUITY", 1000, 500, 2000),
            ("inst-mf-kotak-arb-dir", "BALLAST", 1750, 1000, 3000),
            ("inst-mf-axis-inc-arb-dir", "BALLAST", 1500, 500, 2500),
            ("inst-mf-edel-reits-dir", "REAL_ASSETS", 2250, 1000, 3000),
            ("inst-mf-mirae-gold-sil-dir", "DIVERSIFIER", 1500, 500, 2500),
        ],
    },
]


def _generate_trading_dates(num_days: int = 260, end_date: date | None = None) -> list[date]:
    end = end_date or date(2026, 12, 15)
    dates: list[date] = []
    cur = end
    while len(dates) < num_days:
        if cur.weekday() < 5:
            dates.append(cur)
        cur -= timedelta(days=1)
    dates.reverse()
    return dates


def seed_three_baskets_catalog(db: Session, *, seed_prices: bool = True) -> dict[str, int]:
    """Idempotently seed instruments, baskets, published v1 versions, and TRI price history."""
    inst_models: dict[str, InstrumentModel] = {}
    created_instruments = 0
    for row in SEED_INSTRUMENTS:
        model = InstrumentModel(
            id=row["id"],
            isin=row["isin"],
            symbol=row["symbol"],
            amfi_code=row["amfi_code"],
            name=row["name"],
            asset_class=row["asset_class"],
            execution_rail=row["execution_rail"],
            plan_type=row["plan_type"],
            metadata=InstrumentMetadata(**row["metadata"]),
        )
        inst_models[model.id] = model
        existing = db.get(InstrumentORM, model.id)
        if existing is None:
            db.add(
                InstrumentORM(
                    id=model.id,
                    isin=model.isin,
                    symbol=model.symbol,
                    amfi_code=model.amfi_code,
                    name=model.name,
                    asset_class=model.asset_class,
                    execution_rail=model.execution_rail,
                    plan_type=model.plan_type,
                    metadata_json=model.metadata.model_dump(),
                )
            )
            created_instruments += 1

    db.flush()

    created_baskets = 0
    for b_row in SEED_BASKETS:
        b_model = BasketModel(
            id=b_row["id"],
            slug=b_row["slug"],
            name=b_row["name"],
            category=b_row["category"],
            execution_rail=b_row["execution_rail"],
            regulatory_mode=b_row["regulatory_mode"],
            rebalance_drift_bps=b_row["rebalance_drift_bps"],
            rebalance_cadence=b_row["rebalance_cadence"],
            risk_profile=b_row["risk_profile"],
            status=b_row["status"],
            preset_weights=b_row["preset_weights"],
            description=b_row["description"],
        )
        c_models = [
            BasketConstituentModel(
                id=f"{b_model.id}-v1-{inst_id}",
                version_id=f"{b_model.id}-v1",
                instrument_id=inst_id,
                sleeve=sleeve,
                target_weight_bps=w_bps,
                min_weight_bps=min_bps,
                max_weight_bps=max_bps,
            )
            for inst_id, sleeve, w_bps, min_bps, max_bps in b_row["constituents"]
        ]
        validate_version_publish_invariants(b_model, c_models, inst_models)

        existing_basket = db.get(BasketORM, b_model.id)
        if existing_basket is None:
            db.add(
                BasketORM(
                    id=b_model.id,
                    slug=b_model.slug,
                    name=b_model.name,
                    category=b_model.category,
                    execution_rail=b_model.execution_rail,
                    regulatory_mode=b_model.regulatory_mode,
                    rebalance_drift_bps=b_model.rebalance_drift_bps,
                    rebalance_cadence=b_model.rebalance_cadence,
                    risk_profile=b_model.risk_profile,
                    status=b_model.status,
                    preset_weights=b_model.preset_weights,
                    description=b_model.description,
                )
            )
            ver_id = f"{b_model.id}-v1"
            db.add(
                BasketVersionORM(
                    id=ver_id,
                    basket_id=b_model.id,
                    version_number=1,
                    status="PUBLISHED",
                    rationale="Initial institutional Sikka Wealth v1 recipe",
                    effective_from=date(2026, 1, 1),
                    published_at=_now(),
                )
            )
            for cm in c_models:
                db.add(
                    BasketConstituentORM(
                        id=cm.id,
                        version_id=ver_id,
                        instrument_id=cm.instrument_id,
                        sleeve=cm.sleeve,
                        target_weight_bps=cm.target_weight_bps,
                        min_weight_bps=cm.min_weight_bps,
                        max_weight_bps=cm.max_weight_bps,
                    )
                )
            created_baskets += 1

    db.flush()

    created_prices = 0
    if seed_prices:
        dates = _generate_trading_dates(260)
        for idx, row in enumerate(SEED_INSTRUMENTS):
            inst_id = row["id"]
            existing_count = (
                db.query(MarketPriceDailyORM)
                .filter(MarketPriceDailyORM.instrument_id == inst_id)
                .count()
            )
            if existing_count > 0:
                continue

            base_price = float(row["base_price"])
            drift = float(row["annual_drift"]) / 252.0
            vol = float(row["vol"]) / math.sqrt(252.0)
            quarterly_dist = float(row.get("quarterly_dist", 0.0))

            raw = base_price / ((1.0 + drift) ** len(dates))
            tri = raw
            prev_raw = raw

            for day_i, d in enumerate(dates):
                wave = math.sin((day_i + idx * 7) * 0.23) * vol * 0.8 + math.cos((day_i + idx) * 0.11) * vol * 0.4
                raw = max(1.0, raw * (1.0 + drift + wave))
                dist_cash = quarterly_dist if (quarterly_dist > 0 and day_i > 0 and day_i % 63 == 0) else 0.0
                if day_i == 0:
                    tri = raw
                else:
                    tri = tri * ((raw + dist_cash) / prev_raw)
                prev_raw = raw

                db.add(
                    MarketPriceDailyORM(
                        instrument_id=inst_id,
                        trade_date=d,
                        raw_close=round(raw, 4),
                        distribution_cash=round(dist_cash, 4),
                        split_ratio=1.0,
                        adjusted_tri_price=round(tri, 4),
                        source="SEED",
                    )
                )
                created_prices += 1

    db.commit()
    return {
        "instruments_created": created_instruments,
        "baskets_created": created_baskets,
        "prices_created": created_prices,
    }
