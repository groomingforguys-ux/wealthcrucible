"""
Point-in-Time Data Store for Furnace One (`src/furnace/pit_store.py`).

Loads cached NSE, US, MF, and Global/India macro parquets (originally synced
from `s3://crucible-market-data-439865637077/furnace-india-wealth/`).

STRICT ZERO-LOOKAHEAD INVARIANT:
Every public query method requires `as_of_date: date` and hard-slices
`index <= pd.Timestamp(as_of_date)`. Forward realized returns are NEVER
exposed on this class — they live strictly inside `src/furnace/benchmark/`.
"""

from __future__ import annotations

import json
import os
import subprocess
from datetime import date
from pathlib import Path
from typing import Iterable, Sequence

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CACHE_DIR = REPO_ROOT / "data" / "furnace_cache"
DEFAULT_S3_BUCKET = os.getenv("FURNACE_S3_BUCKET", "crucible-market-data-439865637077")

CACHE_FILES: dict[str, str] = {
    "nse": "nse_universe_v4.parquet",
    "us": "us_universe_v4.parquet",
    "mf": "mf_universe_v4.parquet",
    "mf_meta": "mf_metadata_v4.json",
    "macro": "global_india_macro_v3.parquet",
}

S3_KEYS: dict[str, str] = {
    "nse": "furnace-india-wealth/data_v4/raw_v4/nse_universe_v4.parquet",
    "us": "furnace-india-wealth/data_v4/raw_v4/us_universe_v4.parquet",
    "mf": "furnace-india-wealth/data_v4/raw_v4/mf_universe_v4.parquet",
    "mf_meta": "furnace-india-wealth/data_v4/raw_v4/mf_metadata_v4.json",
    "macro": "furnace-india-wealth/raw_v3/global_india_macro_v3.parquet",
}

# Canonical Indian sector columns available in `nse_universe_v4.parquet` / `global_india_macro_v3.parquet`
SECTOR_COLUMN_MAP: dict[str, tuple[str, str]] = {
    "NIFTY50": ("nse", "NIFTY50"),
    "NIFTY_BANK": ("nse", "NSEBANK"),
    "NIFTY_IT": ("nse", "NIFTY_IT"),
    "NIFTY_PHARMA": ("nse", "NIFTY_PHARMA"),
    "NIFTY_AUTO": ("nse", "NIFTY_AUTO"),
    "NIFTY_FMCG": ("nse", "NIFTY_FMCG"),
    "NIFTY_ENERGY": ("nse", "NIFTY_ENERGY"),
    "NIFTY_METAL": ("nse", "NIFTY_METAL"),
    "NIFTY_INFRA": ("nse", "NIFTY_INFRA"),
    "GOLDBEES": ("nse", "GOLDBEES"),
    "SILVERBEES": ("nse", "SILVERBEES"),
    "GILT5YBEES": ("nse", "GILT5YBEES"),
    "LIQUIDBEES": ("nse", "LIQUIDBEES"),
}

# Alias normalization for macro shock variables
MACRO_ALIAS_MAP: dict[str, list[str]] = {
    "BRENT_CRUDE": ["CRUDE_BRENT", "FRED_DCOILBRENTEU", "CRUDE_WTI"],
    "WTI_CRUDE": ["CRUDE_WTI", "FRED_DCOILWTICO"],
    "USD_INR": ["USD_INR", "FRED_DEXINUS"],
    "DXY": ["DXY", "FRED_DTWEXBGS"],
    "US_10Y": ["FRED_DGS10", "US_10Y_YIELD"],
    "US_2Y": ["FRED_DGS2"],
    "US_T10Y2Y": ["FRED_T10Y2Y"],
    "US_FED_FUNDS": ["FRED_DFF"],
    "INDIA_10Y": ["FRED_INDIRLTLT01STM"],
    "INDIA_SHORT_RATE": ["IRSTCI01INM156N", "INTDSRINM193N"],
    "INDIA_CPI": ["CPALTT01INM659N"],
    "INDIA_FX_RESERVES": ["TRESEGINM052N"],
    "GOLD": ["GOLD_FUT", "IN_GOLD", "US_GOLD"],
    "SILVER": ["SILVER_FUT"],
    "COPPER": ["COPPER_FUT"],
    "NATGAS": ["NATGAS_FUT"],
    "INDIA_VIX": ["INDIA_VIX"],
    "US_VIX": ["US_VIX", "FRED_VIXCLS"],
    "HY_OAS": ["FRED_BAMLH0A0HYM2"],
    "SP500": ["SP500", "US_BROAD"],
}


def _normalize_date_index(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    idx = pd.to_datetime(out.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    out.index = idx.normalize()
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out


def _as_timestamp(as_of_date: date) -> pd.Timestamp:
    if not isinstance(as_of_date, date):
        raise TypeError(f"as_of_date must be a datetime.date, got {type(as_of_date).__name__}")
    return pd.Timestamp(as_of_date).normalize()


class PointInTimeStore:
    """Strictly point-in-time reader over cached S3 market & macro parquets."""

    def __init__(
        self,
        cache_dir: Path | str | None = None,
        auto_download: bool = False,
        s3_bucket: str = DEFAULT_S3_BUCKET,
    ) -> None:
        self.cache_dir = Path(cache_dir) if cache_dir is not None else DEFAULT_CACHE_DIR
        self.auto_download = auto_download
        self.s3_bucket = s3_bucket
        self._frames: dict[str, pd.DataFrame] = {}
        self._mf_meta: dict | None = None

    def _ensure_file(self, key: str) -> Path:
        path = self.cache_dir / CACHE_FILES[key]
        if path.exists():
            return path
        if not self.auto_download:
            raise FileNotFoundError(
                f"Furnace cache file missing: {path}. Sync from s3://{self.s3_bucket}/{S3_KEYS[key]}"
            )
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        cmd = ["aws", "s3", "cp", f"s3://{self.s3_bucket}/{S3_KEYS[key]}", str(path), "--quiet"]
        subprocess.run(cmd, check=True)
        return path

    def _load_frame(self, key: str) -> pd.DataFrame:
        if key not in self._frames:
            path = self._ensure_file(key)
            df = pd.read_parquet(path)
            self._frames[key] = _normalize_date_index(df)
        return self._frames[key]

    def get_mf_metadata(self) -> dict:
        if self._mf_meta is None:
            path = self._ensure_file("mf_meta")
            self._mf_meta = json.loads(path.read_text(encoding="utf-8"))
        return dict(self._mf_meta)

    def available_symbols(self, dataset: str = "nse") -> list[str]:
        return list(self._load_frame(dataset).columns)

    def get_prices(
        self,
        tickers: Sequence[str],
        as_of_date: date,
        start_date: date | None = None,
        dataset: str = "nse",
    ) -> pd.DataFrame:
        """Return closing prices strictly filtered to `index <= as_of_date`."""
        cutoff = _as_timestamp(as_of_date)
        df = self._load_frame(dataset)
        sliced = df.loc[df.index <= cutoff]
        if start_date is not None:
            sliced = sliced.loc[sliced.index >= _as_timestamp(start_date)]

        selected: list[str] = []
        missing: list[str] = []
        for t in tickers:
            col = t.upper().strip()
            if col in sliced.columns:
                selected.append(col)
            else:
                missing.append(t)

        if not selected:
            raise KeyError(f"None of requested tickers {list(tickers)} found in dataset '{dataset}'.")

        result = sliced[selected].copy()
        if not result.empty and result.index.max() > cutoff:
            raise AssertionError("PIT violation detected in get_prices")
        return result

    def get_multi_market_prices(
        self,
        tickers: Sequence[str],
        as_of_date: date,
        start_date: date | None = None,
    ) -> pd.DataFrame:
        """Lookup tickers across NSE, US, MF, and Macro datasets strictly `<= as_of_date`."""
        cutoff = _as_timestamp(as_of_date)
        start_ts = _as_timestamp(start_date) if start_date is not None else None
        series_map: dict[str, pd.Series] = {}

        for raw in tickers:
            sym = raw.upper().strip()
            found: pd.Series | None = None
            for ds in ("nse", "macro", "us", "mf"):
                df = self._load_frame(ds)
                if sym in df.columns:
                    found = df[sym]
                    break
            if found is not None:
                s = found.loc[found.index <= cutoff]
                if start_ts is not None:
                    s = s.loc[s.index >= start_ts]
                series_map[sym] = s

        if not series_map:
            return pd.DataFrame()
        out = pd.DataFrame(series_map).sort_index()
        return out.loc[out.index <= cutoff]

    def get_macro_series(
        self,
        series_names: Iterable[str] | None,
        as_of_date: date,
        start_date: date | None = None,
    ) -> pd.DataFrame:
        """Return macro series strictly filtered to `index <= as_of_date`."""
        cutoff = _as_timestamp(as_of_date)
        df = self._load_frame("macro")
        sliced = df.loc[df.index <= cutoff]
        if start_date is not None:
            sliced = sliced.loc[sliced.index >= _as_timestamp(start_date)]

        if series_names is None:
            return sliced.copy()

        out_cols: dict[str, pd.Series] = {}
        for name in series_names:
            key = name.upper().strip()
            if key in sliced.columns:
                out_cols[key] = sliced[key]
                continue
            candidates = MACRO_ALIAS_MAP.get(key, [])
            for c in candidates:
                if c in sliced.columns:
                    out_cols[key] = sliced[c]
                    break

        if not out_cols:
            return pd.DataFrame(index=sliced.index)
        result = pd.DataFrame(out_cols, index=sliced.index)
        return result.loc[result.index <= cutoff]

    def get_sector_returns(
        self,
        as_of_date: date,
        sectors: Sequence[str] | None = None,
        start_date: date | None = None,
        log_returns: bool = False,
    ) -> pd.DataFrame:
        """Return daily sector returns strictly filtered to `index <= as_of_date`."""
        cutoff = _as_timestamp(as_of_date)
        keys = list(sectors) if sectors is not None else list(SECTOR_COLUMN_MAP.keys())

        cols: dict[str, pd.Series] = {}
        for k in keys:
            uk = k.upper().strip()
            if uk in SECTOR_COLUMN_MAP:
                ds, col = SECTOR_COLUMN_MAP[uk]
                df = self._load_frame(ds)
                if col in df.columns:
                    cols[uk] = df[col].loc[df.index <= cutoff]
            else:
                df_nse = self._load_frame("nse")
                if uk in df_nse.columns:
                    cols[uk] = df_nse[uk].loc[df_nse.index <= cutoff]

        if not cols:
            return pd.DataFrame()
        prices = pd.DataFrame(cols).sort_index()
        if start_date is not None:
            prices = prices.loc[prices.index >= _as_timestamp(start_date)]

        prices = prices.ffill(limit=3)
        if log_returns:
            import numpy as np
            rets = np.log(prices / prices.shift(1))
        else:
            rets = prices.pct_change()
        rets = rets.dropna(how="all")
        return rets.loc[rets.index <= cutoff]

    def get_trading_dates(
        self,
        as_of_date: date,
        start_date: date | None = None,
        dataset: str = "nse",
    ) -> list[date]:
        cutoff = _as_timestamp(as_of_date)
        idx = self._load_frame(dataset).index
        idx = idx[idx <= cutoff]
        if start_date is not None:
            idx = idx[idx >= _as_timestamp(start_date)]
        return [ts.date() for ts in idx]
