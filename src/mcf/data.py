"""Price download, caching and return computation.

Prices come from yfinance as *adjusted* closes (splits and dividends folded
in, e.g. NVDA's 4:1 split in 2021 and 10:1 split in 2024) and are cached per
ticker as CSV under ``data/`` so repeated runs do not hit the network.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_CACHE_DIR = Path("data")
MIN_OBSERVATIONS = 250
DEFAULT_WINDOW = 500  # trading days of returns used for fitting

# A one-day price ratio this extreme that also sits on a whole split ratio
# (1/2, 1/4, 1/10, ... or 2, 3, ...) almost certainly means unadjusted prices.
SPLIT_MOVE_THRESHOLD = 1.8
SPLIT_RATIO_TOLERANCE = 0.03


# A daily bar dated today is only a final close once the US session is over
# (16:00 New York time, plus a buffer for late prints).
MARKET_TZ = "America/New_York"
CLOSE_CUTOFF = pd.Timedelta(hours=16, minutes=30)


# Unscheduled multi-day or special NYSE closures. Together with at most one
# regular holiday between two bars, these explain every legitimate gap; any
# other missing weekday means bars are missing from the source data.
SPECIAL_CLOSURES = pd.DatetimeIndex([
    "2001-09-11", "2001-09-12", "2001-09-13", "2001-09-14",  # 9/11
    "2004-06-11",  # Reagan funeral
    "2007-01-02",  # Ford funeral
    "2012-10-29", "2012-10-30",  # Hurricane Sandy
    "2018-12-05",  # G.H.W. Bush funeral
    "2025-01-09",  # Carter funeral
])


class InsufficientHistoryWarning(UserWarning):
    """Fewer return observations than are needed for a stable fit."""


class DataGapWarning(UserWarning):
    """Missing trading days: a multi-day move is being counted as one return."""


class SuspectedSplitWarning(UserWarning):
    """A one-day move that looks like an unadjusted stock split."""


class StaleCacheWarning(UserWarning):
    """The download failed, so an out-of-date cached series is used."""


def _download(ticker: str) -> pd.Series:
    """Download the full adjusted-close history for ``ticker`` from yfinance.

    The returned series carries the source's split history (date -> ratio,
    e.g. 4.0 for 4:1) in ``attrs["splits"]``, used to check the adjustment.
    """
    import yfinance as yf

    df = yf.download(
        ticker,
        period="max",
        interval="1d",
        auto_adjust=False,
        actions=True,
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
    adj = df["Adj Close"].copy()
    splits = df["Stock Splits"] if "Stock Splits" in df.columns else pd.Series(dtype=float)
    splits = splits[splits.fillna(0) > 0].astype(float)
    # rows that exist only to carry an action (no bar that day) are not missing closes
    action = splits.reindex(adj.index).notna()
    if "Dividends" in df.columns:
        action |= df["Dividends"].fillna(0) != 0
    adj = adj[~(adj.isna() & action)]
    adj.attrs["splits"] = splits
    return adj


def drop_incomplete_bar(prices: pd.Series, now: pd.Timestamp | None = None) -> pd.Series:
    """Drop a bar dated today (New York) if the session has not yet closed.

    During market hours yfinance reports the live price as today's close;
    using or caching it would treat an intraday quote as a closing price.
    """
    now = _market_now(now)
    today = now.tz_localize(None).normalize()
    if now.tz_localize(None) - today < CLOSE_CUTOFF:
        prices = prices[prices.index < today]
    return prices


def _market_now(now: pd.Timestamp | None = None) -> pd.Timestamp:
    """``now`` (default: the current time) in New York time; a naive time is taken as New York."""
    if now is None:
        return pd.Timestamp.now(tz=MARKET_TZ)
    now = pd.Timestamp(now)
    return now.tz_localize(MARKET_TZ) if now.tzinfo is None else now.tz_convert(MARKET_TZ)


def last_close_cutoff(now: pd.Timestamp | None = None) -> pd.Timestamp:
    """The most recent weekday ``CLOSE_CUTOFF`` (New York) at or before ``now``."""
    now = _market_now(now)
    cut = now.normalize() + CLOSE_CUTOFF
    if cut > now:
        cut -= pd.Timedelta(days=1)
    while cut.weekday() >= 5:
        cut -= pd.Timedelta(days=1)
    return cut


def cache_is_fresh(path: Path, max_age_hours: float, now: pd.Timestamp | None = None) -> bool:
    """A cache file is fresh if younger than ``max_age_hours`` and written after the last close.

    A file written during a session (when today's bar was dropped as
    incomplete) goes stale once that session's close is final.
    """
    path = Path(path)
    if not path.exists():
        return False
    now = _market_now(now)
    written = pd.Timestamp(path.stat().st_mtime, unit="s", tz="UTC").tz_convert(MARKET_TZ)
    return (now - written) < pd.Timedelta(hours=max_age_hours) and written >= last_close_cutoff(now)


def _clean(prices: pd.Series, ticker: str) -> pd.Series:
    s = pd.Series(prices, dtype=float).copy()
    s.index = pd.DatetimeIndex(pd.to_datetime(s.index)).tz_localize(None).normalize()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    good = np.isfinite(s) & (s > 0)
    if good.any():
        pos = np.flatnonzero(good.to_numpy())
        interior = ~good.iloc[pos[0]:pos[-1] + 1]
        if interior.any():
            bad = interior.index[interior.to_numpy()]
            shown = ", ".join(f"{d:%Y-%m-%d}" for d in bad[:5])
            warnings.warn(
                f"{ticker}: {len(bad)} bar(s) with a missing or non-positive close dropped ({shown}); "
                "each joins two trading days into one return",
                DataGapWarning,
                stacklevel=3,
            )
    s = s[good]
    s.index.name = "Date"
    s.name = ticker
    return s


def cache_path(ticker: str, cache_dir: str | Path = DEFAULT_CACHE_DIR) -> Path:
    return Path(cache_dir) / f"{ticker.upper()}.csv"


def splits_path(ticker: str, cache_dir: str | Path = DEFAULT_CACHE_DIR) -> Path:
    return Path(cache_dir) / f"{ticker.upper()}_splits.csv"


def _normalize_splits(splits) -> pd.Series:
    s = pd.Series(splits, dtype=float)
    s.index = pd.DatetimeIndex(pd.to_datetime(s.index)).tz_localize(None).normalize()
    s.index.name = "Date"
    return s[s > 0].sort_index().rename("ratio")


def find_unadjusted_splits(prices: pd.Series, splits: pd.Series) -> list[tuple[pd.Timestamp, float]]:
    """Known splits that the price series has not absorbed.

    For each split (date, ratio R; R = 4 for 4:1, 0.1 for a 1:10 reverse
    split), an unadjusted series moves by about 1/R that day. The split is
    reported when the day's price ratio x is closer to 1/R than to 1 in log
    terms, |log x + log R| < |log x|. Unlike ``find_suspected_splits`` this
    catches 3:2 splits and splits on days with a large genuine move; it is
    only fooled if the genuine move on the split day itself exceeds a factor
    sqrt(R) (-29% for a 2:1 split).
    """
    hits = []
    for date, R in _normalize_splits(splits).items():
        if date not in prices.index or R == 1:
            continue
        i = prices.index.get_loc(date)
        if i == 0:
            continue
        lx = float(np.log(prices.iloc[i] / prices.iloc[i - 1]))
        if abs(lx + np.log(R)) < abs(lx):
            hits.append((date, float(R)))
    return hits


def _warn_unadjusted_splits(prices: pd.Series, splits: pd.Series, ticker: str) -> None:
    hits = find_unadjusted_splits(prices, splits)
    if hits:
        shown = ", ".join(f"{d:%Y-%m-%d} ({r:g}:1)" for d, r in hits)
        warnings.warn(f"{ticker}: prices are not adjusted for known splits: {shown}; "
                      "prices must be split-adjusted", SuspectedSplitWarning, stacklevel=3)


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
    fresh = cache_is_fresh(path, max_age_hours)

    spath = splits_path(ticker, cache_dir)

    def read_cache() -> pd.Series:
        cached = _clean(pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0], ticker)
        if spath.exists():
            _warn_unadjusted_splits(cached, pd.read_csv(spath, index_col=0, parse_dates=True).iloc[:, 0], ticker)
        return cached

    if fresh and not refresh:
        prices = read_cache()
    else:
        try:
            raw = _download(ticker)
        except Exception as exc:
            if refresh or not path.exists():
                raise
            warnings.warn(f"{ticker}: download failed ({exc}); using the cached prices in {path}, "
                          "which may be out of date", StaleCacheWarning, stacklevel=2)
            prices = read_cache()
            return prices[prices.index >= pd.Timestamp(start)] if start is not None else prices
        splits = _normalize_splits(raw.attrs.get("splits", pd.Series(dtype=float)))
        prices = drop_incomplete_bar(_clean(raw, ticker))
        if prices.empty:
            raise ValueError(f"no usable adjusted-close data for {ticker!r}")
        _warn_unadjusted_splits(prices, splits, ticker)
        path.parent.mkdir(parents=True, exist_ok=True)
        prices.rename("adj_close").to_csv(path)
        splits.to_csv(spath)
        # serve exactly what later cache reads will serve: the CSV round trip changes the last digit,
        # which is enough to move a GARCH fit
        prices = _clean(pd.read_csv(path, index_col=0, parse_dates=True).iloc[:, 0], ticker)

    if start is not None:
        prices = prices[prices.index >= pd.Timestamp(start)]
    return prices


def history_before(prices: pd.Series, asof: str | pd.Timestamp | None) -> pd.Series:
    """Prices dated strictly before the day ``asof`` (no look-ahead). ``None`` keeps everything.

    ``asof`` is a date: a time of day is ignored, so the close of that day is
    never included, even for an intraday ``asof`` such as "2024-06-03 10:00".
    """
    if asof is None:
        return prices
    return prices[prices.index < pd.Timestamp(asof).normalize()]


def find_gaps(prices: pd.Series, max_missing: int = 1) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """(previous, next) bar pairs with more than ``max_missing`` weekdays between them.

    Weekdays that are known special closures are not counted, so a regular
    holiday (one missing weekday) passes but a run of missing bars does not.
    """
    idx = prices.index
    if len(idx) < 2:
        return []
    days = idx.values.astype("datetime64[D]")
    weekdays_between = np.busday_count(days[:-1] + np.timedelta64(1, "D"), days[1:])
    gaps = []
    for i in np.flatnonzero(weekdays_between > max_missing):
        a, b = idx[i], idx[i + 1]
        missing = pd.bdate_range(a + pd.Timedelta(days=1), b - pd.Timedelta(days=1))
        if len(missing.difference(SPECIAL_CLOSURES)) > max_missing:
            gaps.append((a, b))
    return gaps


def find_suspected_splits(prices: pd.Series) -> list[tuple[pd.Timestamp, float]]:
    """Dates whose one-day price ratio looks like an unadjusted N:1 split.

    A heuristic from prices alone: it cannot see 3:2 splits or a split on a
    day with a large genuine move (NVDA 2000-06-27). ``load_prices`` also
    checks the source's own split history with ``find_unadjusted_splits``.

    Returns (date, ratio) pairs where ratio = P_t / P_{t-1} is at least
    ``SPLIT_MOVE_THRESHOLD`` away from 1 and within ``SPLIT_RATIO_TOLERANCE``
    of a whole number n or 1/n (n >= 2).
    """
    ratio = (prices / prices.shift(1)).dropna()
    big = ratio[(ratio >= SPLIT_MOVE_THRESHOLD) | (ratio <= 1 / SPLIT_MOVE_THRESHOLD)]
    hits = []
    for date, x in big.items():
        n = x if x > 1 else 1 / x
        if abs(n / round(n) - 1) <= SPLIT_RATIO_TOLERANCE:
            hits.append((date, float(x)))
    return hits


def log_returns(
    prices: pd.Series,
    window: int | None = None,
    min_obs: int = MIN_OBSERVATIONS,
) -> pd.Series:
    """Daily log returns ln(P_t / P_{t-1}), optionally only the last ``window``.

    Warns if fewer than ``min_obs`` returns, if the prices used have gaps
    longer than a normal market holiday (those returns span several days),
    or if any one-day move looks like an unadjusted split.
    """
    if window is not None:
        if window < 1:
            raise ValueError("window must be a positive number of returns")
        prices = prices.iloc[-(window + 1):]
    r = np.log(prices / prices.shift(1)).dropna()
    r.name = prices.name
    label = prices.name or "series"

    gaps = find_gaps(prices)
    if gaps:
        shown = ", ".join(f"{a:%Y-%m-%d} -> {b:%Y-%m-%d}" for a, b in gaps[:5])
        more = f" (+{len(gaps) - 5} more)" if len(gaps) > 5 else ""
        warnings.warn(
            f"{label}: {len(gaps)} gap(s) in the price data: {shown}{more}; "
            "each spans several trading days but is counted as one daily return",
            DataGapWarning,
            stacklevel=2,
        )
    splits = find_suspected_splits(prices)
    if splits:
        shown = ", ".join(f"{d:%Y-%m-%d} (x{x:.3f})" for d, x in splits[:5])
        warnings.warn(
            f"{label}: one-day moves that look like unadjusted splits: {shown}; "
            "prices must be split-adjusted",
            SuspectedSplitWarning,
            stacklevel=2,
        )
    if len(r) < min_obs:
        warnings.warn(
            f"{label}: only {len(r)} return observations "
            f"(< {min_obs}); volatility and drift estimates will be noisy",
            InsufficientHistoryWarning,
            stacklevel=2,
        )
    return r


# --- earnings dates -----------------------------------------------------------

EARNINGS_SUBDIR = "earnings"


def earnings_path(ticker: str, cache_dir: str | Path = DEFAULT_CACHE_DIR) -> Path:
    return Path(cache_dir) / EARNINGS_SUBDIR / f"{ticker.upper()}.csv"


def _download_earnings(ticker: str) -> pd.DataFrame:
    """Announcement timestamps from yfinance (New York time), as columns date, time."""
    import yfinance as yf

    e = yf.Ticker(ticker).get_earnings_dates(limit=100)  # Yahoo's maximum
    if e is None or len(e) == 0:
        raise ValueError(f"yfinance returned no earnings dates for {ticker!r}")
    idx = pd.DatetimeIndex(e.index)
    idx = idx.tz_convert(MARKET_TZ).tz_localize(None) if idx.tz is not None else idx
    return pd.DataFrame({"date": idx.strftime("%Y-%m-%d"), "time": idx.strftime("%H:%M")})


def _parse_earnings(df: pd.DataFrame) -> pd.Series:
    """Announcement timestamps (naive New York time); a missing time becomes NaT-free 23:59."""
    dates = pd.to_datetime(df["date"])
    times = df["time"] if "time" in df else pd.Series("", index=df.index)
    times = times.fillna("").astype(str).str.strip().replace("", "23:59")
    ts = pd.to_datetime(dates.dt.strftime("%Y-%m-%d") + " " + times)
    return pd.Series(sorted(set(ts)), name="announcement", dtype="datetime64[ns]")


def load_earnings_dates(ticker: str, cache_dir: str | Path = DEFAULT_CACHE_DIR, refresh: bool = False) -> pd.Series:
    """Earnings announcement timestamps for ``ticker`` (naive New York time), sorted.

    ``data/earnings/TICKER.csv`` (columns ``date`` YYYY-MM-DD and ``time``
    HH:MM New York, time optional) is the editable source: when it exists
    it is used as is. Otherwise, or with ``refresh``, dates are downloaded
    from yfinance and written there. A missing time is treated as after the
    close.
    """
    path = earnings_path(ticker, cache_dir)
    if path.exists() and not refresh:
        return _parse_earnings(pd.read_csv(path, dtype=str))
    try:
        df = _download_earnings(ticker)
    except Exception as exc:
        if path.exists():
            warnings.warn(f"{ticker}: earnings download failed ({exc}); using {path}", StaleCacheWarning,
                          stacklevel=2)
            return _parse_earnings(pd.read_csv(path, dtype=str))
        raise ValueError(f"{ticker}: no earnings dates (download failed: {exc}); "
                         f"create {path} with columns date,time") from exc
    df = df.drop_duplicates().sort_values(["date", "time"])
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return _parse_earnings(df)


def earnings_reaction_days(announcements: pd.Series, trading_days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """First trading day on which each announcement can move the close.

    Before 16:00 New York it is that day (or the next trading day if the
    market is closed); at or after 16:00 it is the next trading day.
    """
    days = pd.DatetimeIndex(trading_days)
    ann = pd.DatetimeIndex(announcements)
    day = ann.normalize()
    after_close = (ann - day) >= pd.Timedelta(hours=16)
    pos = np.where(after_close, days.searchsorted(day, side="right"), days.searchsorted(day, side="left"))
    pos = pos[pos < len(days)]
    return pd.DatetimeIndex(sorted(set(days[pos])))


# --- option chains --------------------------------------------------------------


def download_option_chains(ticker: str, max_expiries: int | None = None) -> tuple[pd.DataFrame, float, pd.Timestamp]:
    """Current option quotes from yfinance: (chains, spot, quote time in New York).

    ``chains`` has one row per contract: expiry, kind ("call"/"put"),
    strike, bid, ask, last, iv_yahoo, volume, open_interest. Not cached:
    quotes are a snapshot.
    """
    import yfinance as yf

    t = yf.Ticker(ticker)
    expiries = list(t.options)[:max_expiries] if max_expiries else list(t.options)
    if not expiries:
        raise ValueError(f"yfinance returned no option expiries for {ticker!r}")
    parts, spot = [], None
    for e in expiries:
        oc = t.option_chain(e)
        u = getattr(oc, "underlying", None) or {}
        spot = spot or u.get("regularMarketPrice")
        for kind, df in (("call", oc.calls), ("put", oc.puts)):
            parts.append(pd.DataFrame({
                "expiry": pd.Timestamp(e), "kind": kind, "strike": df["strike"].astype(float),
                "bid": df["bid"].astype(float), "ask": df["ask"].astype(float),
                "last": df["lastPrice"].astype(float), "iv_yahoo": df["impliedVolatility"].astype(float),
                "volume": df["volume"].astype(float), "open_interest": df["openInterest"].astype(float)}))
    if spot is None:
        raise ValueError(f"no underlying price for {ticker!r}")
    return pd.concat(parts, ignore_index=True), float(spot), pd.Timestamp.now(tz=MARKET_TZ)


def trading_days_between(start: pd.Timestamp, end: pd.Timestamp) -> int:
    """NYSE sessions after ``start`` up to and including ``end`` (weekdays minus US federal holidays)."""
    from pandas.tseries.holiday import USFederalHolidayCalendar

    start, end = pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize()
    if end <= start:
        return 0
    hol = USFederalHolidayCalendar().holidays(start, end)
    days = pd.bdate_range(start + pd.Timedelta(days=1), end)
    return int(len(days.difference(hol)))
