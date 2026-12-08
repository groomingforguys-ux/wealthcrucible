"""Canonical Indian Broker Instrument Registry.

Ported from quant-algo-saas/brokers/instrument_registry.py and expanded with
SikkaWealth Shield/Core/Edge core equities and ETFs.
"""

from __future__ import annotations

from typing import Dict


class InstrumentResolutionError(ValueError):
    """Raised when a broker-specific instrument cannot be resolved safely."""


DHAN_NSE_SECURITY_IDS: Dict[str, str] = {
    "NIFTY": "13",
    "NIFTY50": "13",
    "BANKNIFTY": "25",
    "RELIANCE": "2885",
    "HDFCBANK": "1333",
    "ICICIBANK": "4963",
    "KOTAKBANK": "1922",
    "BAJFINANCE": "317",
    "TCS": "11536",
    "INFY": "1594",
    "HCLTECH": "7229",
    "SBIN": "3045",
    "BHARTIARTL": "10604",
    "ITC": "1660",
    "HINDUNILVR": "1394",
    "TITAN": "3506",
    "LT": "11483",
    "SUNPHARMA": "3351",
    "BAJAJ-AUTO": "16669",
    "SHRIRAMFIN": "4306",
    "GOLDBEES": "14428",
    "LIQUIDBEES": "11735",
    "NIFTYBEES": "10576",
    "GSEC10YETF": "17957",
}

UPSTOX_INSTRUMENT_KEYS: Dict[str, str] = {
    "RELIANCE": "NSE_EQ|INE002A01018",
    "HDFCBANK": "NSE_EQ|INE040A01034",
    "ICICIBANK": "NSE_EQ|INE090A01021",
    "KOTAKBANK": "NSE_EQ|INE237A01028",
    "BAJFINANCE": "NSE_EQ|INE296A01024",
    "TCS": "NSE_EQ|INE467B01029",
    "INFY": "NSE_EQ|INE009A01021",
    "HCLTECH": "NSE_EQ|INE860A01027",
    "SBIN": "NSE_EQ|INE062A01020",
    "BHARTIARTL": "NSE_EQ|INE397D01024",
    "ITC": "NSE_EQ|INE154A01025",
    "HINDUNILVR": "NSE_EQ|INE030A01027",
    "TITAN": "NSE_EQ|INE280A01028",
    "LT": "NSE_EQ|INE018A01030",
    "SUNPHARMA": "NSE_EQ|INE044A01036",
    "BAJAJ-AUTO": "NSE_EQ|INE917I01010",
    "SHRIRAMFIN": "NSE_EQ|INE721A01013",
    "GOLDBEES": "NSE_EQ|INF204KB17I5",
    "LIQUIDBEES": "NSE_EQ|INF732E01037",
    "NIFTYBEES": "NSE_EQ|INF204KB14I2",
}

ANGELONE_TOKENS: Dict[str, str] = {
    "RELIANCE": "2885",
    "HDFCBANK": "1333",
    "ICICIBANK": "4963",
    "TCS": "11536",
    "INFY": "1594",
    "SBIN": "3045",
    "ITC": "1660",
    "TITAN": "3506",
    "LT": "11483",
}


def clean_symbol(symbol: str) -> str:
    clean = str(symbol or "").strip().upper()
    for prefix in ("NSE:", "BSE:", "INDEX:"):
        if clean.startswith(prefix):
            clean = clean[len(prefix) :]
    if clean.startswith(("NSE_EQ|", "NSE_INDEX|", "NSE_FO|")):
        return clean
    return clean.replace("^", "").replace(".NS", "").replace(".BO", "").replace("-EQ", "").strip()


def resolve_dhan_security_id(symbol: str, *, strict: bool = False) -> str:
    raw = str(symbol or "").strip()
    if raw.isdigit():
        return raw
    clean = clean_symbol(raw)
    sec_id = DHAN_NSE_SECURITY_IDS.get(clean)
    if sec_id:
        return sec_id
    if strict:
        raise InstrumentResolutionError(
            f"Dhan security ID not verified for {symbol!r}; load broker instrument master."
        )
    return clean


def normalize_symbol_for_broker(symbol: str, broker_name: str, *, strict: bool = False) -> str:
    broker = str(broker_name or "").upper().strip()
    clean = clean_symbol(symbol)
    if broker == "DHAN":
        return resolve_dhan_security_id(symbol, strict=strict)
    if broker == "UPSTOX":
        if clean.startswith(("NSE_EQ|", "NSE_INDEX|", "NSE_FO|")):
            return clean
        key = UPSTOX_INSTRUMENT_KEYS.get(clean)
        if key:
            return key
        if strict:
            raise InstrumentResolutionError(f"Upstox instrument key not verified for {symbol!r}.")
        return f"NSE_EQ|{clean}"
    if broker in ("FYERS", "SHOONYA"):
        return clean if clean.startswith("NSE:") else f"NSE:{clean}-EQ"
    if broker == "ANGELONE":
        tok = ANGELONE_TOKENS.get(clean)
        if tok:
            return tok
        if strict:
            raise InstrumentResolutionError(f"Angel One token not verified for {symbol!r}.")
        return clean
    return clean
