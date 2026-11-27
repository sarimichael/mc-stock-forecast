"""Price download, caching and return computation.

Prices come from yfinance as *adjusted* closes (dividends and splits folded in)
and are cached per ticker as CSV under ``data/`` so repeated runs do not hit the
network.
"""

from __future__ import annotations

import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_CACHE_DIR = Path("data")
MIN_OBSERVATIONS = 250

# Earliest date a ticker's series may start. The current SNDK listing began
# trading on 2025-02-24; pre-2016 SanDisk Corp. data under the same symbol is
# a different company and must never be spliced in.
FIRST_TRADING_DATE: dict[str, pd.Timestamp] = {
    "SNDK": pd.Timestamp("2025-02-24"),
}


class InsufficientHistoryWarning(UserWarning):
    """Fewer return observations than are needed for a stable fit."""


def _download(ticker: str) -> pd.Series:
    """Download the full adjusted-close history for ``ticker`` from yfinance."""
    import yfinance as yf

    df = yf.download(
        ticker,
        period="max",
        interval="1d",
        auto_adjust=False,
        actions=False,
        progress=False,
        threads=False,
    )
    if df is None or df.empty:
        raise ValueError(f"yfinance returned no data for {ticker!r}")
    if isinstance(df.columns, pd.MultiIndex):
        # single-ticker download: (field, ticker) columns -> field
        df.columns = df.columns.get_level_values(0)
    if "Adj Close" not in df.columns:
        raise ValueError(f"yfinance data for {ticker!r} has no 'Adj Close' column")
    return df["Adj Close"]


def _clean(prices: pd.Series, ticker: str) -> pd.Series:
    s = pd.Series(prices, dtype=float).copy()
    s.index = pd.DatetimeIndex(pd.to_datetime(s.index)).tz_localize(None).normalize()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    s = s[np.isfinite(s) & (s > 0)]
    first = FIRST_TRADING_DATE.get(ticker)
    if first is not None:
        s = s[s.index >= first]
    s.index.name = "Date"
    s.name = ticker
    return s


def cache_path(ticker: str, cache_dir: str | Path = DEFAULT_CACHE_DIR) -> Path:
    return Path(cache_dir) / f"{ticker.upper()}.csv"


def load_prices(
    ticker: str,
    start: str | pd.Timestamp | None = None,
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
    refresh: bool = False,
    max_age_hours: float = 12.0,
) -> pd.Series:
    """Return the adjusted-close series for ``ticker``, using the CSV cache.

    The cache holds the full available history and is re-downloaded when
    ``refresh`` is set or the file is older than ``max_age_hours``. ``start``
    (inclusive) filters the returned series only.
    """
    ticker = ticker.upper()
    path = cache_path(ticker, cache_dir)
    fresh = path.exists() and (time.time() - path.stat().st_mtime) < max_age_hours * 3600

    if fresh and not refresh:
        cached = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0]
        prices = _clean(cached, ticker)
    else:
        prices = _clean(_download(ticker), ticker)
        if prices.empty:
            raise ValueError(f"no usable adjusted-close data for {ticker!r}")
        path.parent.mkdir(parents=True, exist_ok=True)
        prices.rename("adj_close").to_csv(path)

    if start is not None:
        prices = prices[prices.index >= pd.Timestamp(start)]
    return prices


def history_before(prices: pd.Series, asof: str | pd.Timestamp | None) -> pd.Series:
    """Prices strictly before ``asof`` (no look-ahead). ``None`` keeps everything."""
    if asof is None:
        return prices
    return prices[prices.index < pd.Timestamp(asof)]


def log_returns(prices: pd.Series, min_obs: int = MIN_OBSERVATIONS) -> pd.Series:
    """Daily log returns ln(P_t / P_{t-1}); warns if fewer than ``min_obs``."""
    r = np.log(prices / prices.shift(1)).dropna()
    r.name = prices.name
    if len(r) < min_obs:
        warnings.warn(
            f"{prices.name or 'series'}: only {len(r)} return observations "
            f"(< {min_obs}); volatility and drift estimates will be noisy",
            InsufficientHistoryWarning,
            stacklevel=2,
        )
    return r
