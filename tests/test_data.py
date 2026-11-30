import os
import time
import warnings

import numpy as np
import pandas as pd
import pytest

from mcf import data
from mcf.data import InsufficientHistoryWarning, history_before, load_prices, log_returns


def test_load_prices_downloads_then_uses_cache(tmp_path, fake_download):
    p1 = load_prices("NVDA", cache_dir=tmp_path)
    assert (tmp_path / "NVDA.csv").exists()
    p2 = load_prices("nvda", cache_dir=tmp_path)
    assert fake_download == ["NVDA"]  # second call served from cache
    pd.testing.assert_series_equal(p1, p2, check_freq=False)
    assert p1.name == "NVDA" and p1.index.is_monotonic_increasing


def test_refresh_and_stale_cache_redownload(tmp_path, fake_download):
    load_prices("AMD", cache_dir=tmp_path)
    load_prices("AMD", cache_dir=tmp_path, refresh=True)
    assert len(fake_download) == 2
    old = time.time() - 48 * 3600
    os.utime(tmp_path / "AMD.csv", (old, old))
    load_prices("AMD", cache_dir=tmp_path)
    assert len(fake_download) == 3


def test_uses_adjusted_close_column(monkeypatch):
    idx = pd.bdate_range("2024-01-02", periods=3)
    df = pd.DataFrame({"Close": [10.0, 11.0, 12.0], "Adj Close": [9.0, 10.0, 11.0]}, index=idx)

    import yfinance

    monkeypatch.setattr(yfinance, "download", lambda *a, **k: df)
    s = data._download("XYZ")
    assert list(s) == [9.0, 10.0, 11.0]


def test_adjusted_close_from_multiindex(monkeypatch):
    idx = pd.bdate_range("2024-01-02", periods=2)
    cols = pd.MultiIndex.from_product([["Close", "Adj Close"], ["XYZ"]])
    df = pd.DataFrame([[10.0, 9.0], [11.0, 10.0]], index=idx, columns=cols)

    import yfinance

    monkeypatch.setattr(yfinance, "download", lambda *a, **k: df)
    assert list(data._download("XYZ")) == [9.0, 10.0]


def test_start_filter(tmp_path, fake_download):
    s = load_prices("NVDA", start="2023-06-01", cache_dir=tmp_path)
    assert s.index.min() >= pd.Timestamp("2023-06-01")


def test_log_returns_values(prices):
    r = log_returns(prices)
    assert len(r) == len(prices) - 1
    np.testing.assert_allclose(r.iloc[0], np.log(prices.iloc[1] / prices.iloc[0]))
    np.testing.assert_allclose(np.exp(r.sum()), prices.iloc[-1] / prices.iloc[0])


def test_log_returns_warns_when_short(prices):
    with pytest.warns(InsufficientHistoryWarning, match="only 99"):
        log_returns(prices.iloc[:100])


def test_log_returns_no_warning_with_enough_data(prices):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        log_returns(prices.iloc[:251])  # 250 returns


def test_log_returns_window(prices):
    full = log_returns(prices)
    r = log_returns(prices, window=500)
    assert len(r) == 500
    pd.testing.assert_series_equal(r, full.iloc[-500:])
    assert len(log_returns(prices, window=10_000)) == len(full)  # window longer than history
    with pytest.warns(InsufficientHistoryWarning):
        log_returns(prices, window=100)
    with pytest.raises(ValueError):
        log_returns(prices, window=0)


def test_split_adjusted_series_passes(prices):
    from mcf.data import find_suspected_splits

    assert find_suspected_splits(prices) == []
    # a genuine -35% day (NVDA 2004-08-06) is not a split
    crash = prices.copy()
    crash.iloc[300:] *= 0.65
    assert find_suspected_splits(crash) == []


@pytest.mark.parametrize("ratio", [4, 10, 2])
def test_unadjusted_split_is_flagged(prices, ratio):
    from mcf.data import SuspectedSplitWarning, find_suspected_splits

    flat = prices.copy()
    flat.iloc[400:] *= prices.iloc[399] / prices.iloc[400]  # no genuine move on the split day
    raw = flat.copy()
    raw.iloc[400:] /= ratio  # what an unadjusted N:1 split looks like
    hits = find_suspected_splits(raw)
    assert [d for d, _ in hits] == [prices.index[400]]
    with pytest.warns(SuspectedSplitWarning, match="unadjusted"):
        log_returns(raw)


def test_history_before_is_strict(prices):
    asof = prices.index[200]
    h = history_before(prices, asof)
    assert h.index.max() < asof
    assert len(h) == 200
    assert history_before(prices, None) is prices


def test_drop_incomplete_bar():
    idx = pd.DatetimeIndex(["2026-11-25", "2026-11-26", "2026-11-27"])
    s = pd.Series([1.0, 2.0, 3.0], index=idx)
    intraday = pd.Timestamp("2026-11-27 12:00", tz="America/New_York")
    after_close = pd.Timestamp("2026-11-27 17:00", tz="America/New_York")
    assert list(data.drop_incomplete_bar(s, intraday).index) == list(idx[:2])
    assert list(data.drop_incomplete_bar(s, after_close).index) == list(idx)
    # earlier days are never touched
    next_morning = pd.Timestamp("2026-11-28 09:00", tz="America/New_York")
    assert len(data.drop_incomplete_bar(s, next_morning)) == 3


def test_gap_warning(prices):
    from mcf.data import DataGapWarning, find_gaps

    assert find_gaps(prices) == []  # business days only, max gap Fri -> Mon
    # a single holiday is fine; known special closures are fine
    for a, b in [("2026-11-25", "2026-11-27"), ("2001-09-10", "2001-09-17"),
                 ("2012-10-26", "2012-10-31"), ("2006-12-29", "2007-01-03")]:
        assert find_gaps(pd.Series(1.0, index=pd.DatetimeIndex([a, b]))) == []
    # missing bars (Yahoo's SNDK feed had a 2026-11-20..25 hole)
    s = pd.Series(1.0, index=pd.DatetimeIndex(["2026-11-19", "2026-11-27"]))
    assert find_gaps(s) == [(pd.Timestamp("2026-11-19"), pd.Timestamp("2026-11-27"))]
    holed = prices.drop(prices.index[300:304])
    gaps = find_gaps(holed)
    assert gaps == [(prices.index[299], prices.index[304])]
    with pytest.warns(DataGapWarning, match="1 gap"):
        log_returns(holed)


def test_cache_written_during_session_goes_stale_after_close(tmp_path):
    f = tmp_path / "X.csv"
    f.write_text("x")
    written = pd.Timestamp("2026-11-24 11:00", tz=data.MARKET_TZ)  # a Tuesday, mid-session
    os.utime(f, (written.timestamp(), written.timestamp()))
    assert data.cache_is_fresh(f, 12, now=pd.Timestamp("2026-11-24 15:00", tz=data.MARKET_TZ))
    assert not data.cache_is_fresh(f, 12, now=pd.Timestamp("2026-11-24 17:00", tz=data.MARKET_TZ))
    # written after Friday's close: still fresh on Saturday morning
    fri = pd.Timestamp("2026-11-27 18:00", tz=data.MARKET_TZ)
    os.utime(f, (fri.timestamp(), fri.timestamp()))
    assert data.cache_is_fresh(f, 24, now=pd.Timestamp("2026-11-28 09:00", tz=data.MARKET_TZ))


def test_asof_with_time_of_day_excludes_that_days_close(prices):
    day = prices.index[200]
    h = history_before(prices, f"{day:%Y-%m-%d} 10:00")
    assert h.index.max() < day
    pd.testing.assert_series_equal(h, history_before(prices, day))


def test_interior_missing_bar_warns(prices):
    raw = prices.copy()
    raw.iloc[100] = np.nan
    raw.iloc[0] = np.nan  # a leading NaN is harmless and does not warn about gaps
    with pytest.warns(data.DataGapWarning, match="1 bar"):
        s = data._clean(raw, "X")
    assert len(s) == len(prices) - 2


def test_stale_cache_used_when_download_fails(tmp_path, fake_download, monkeypatch):
    first = load_prices("NVDA", cache_dir=tmp_path)
    old = time.time() - 48 * 3600
    os.utime(tmp_path / "NVDA.csv", (old, old))

    def broken(ticker):
        raise ConnectionError("offline")

    monkeypatch.setattr("mcf.data._download", broken)
    with pytest.warns(data.StaleCacheWarning, match="offline"):
        again = load_prices("NVDA", cache_dir=tmp_path)
    pd.testing.assert_series_equal(first, again, check_freq=False)
    with pytest.raises(ConnectionError):
        load_prices("NVDA", cache_dir=tmp_path, refresh=True)  # an explicit refresh must not fall back
    with pytest.raises(ConnectionError):
        load_prices("AMD", cache_dir=tmp_path)  # no cache to fall back on


def test_naive_now_is_new_york_time(prices):
    today = prices.index[-1]
    before = data.drop_incomplete_bar(prices, now=today + pd.Timedelta(hours=12))
    after = data.drop_incomplete_bar(prices, now=today + pd.Timedelta(hours=17))
    assert before.index[-1] < today and after.index[-1] == today


def _unadjusted(prices, day, ratio, move=0.0):
    """Unadjusted series with an N:1 split on ``day`` and a genuine log move ``move`` that day."""
    raw = prices.copy()
    raw.iloc[day:] *= np.exp(move) * prices.iloc[day - 1] / prices.iloc[day]
    raw.iloc[day:] /= ratio
    return raw


def test_known_splits_catch_what_the_heuristic_misses(prices):
    from mcf.data import find_suspected_splits, find_unadjusted_splits

    d1, d2 = prices.index[300], prices.index[500]
    splits = pd.Series({d1: 1.5, d2: 2.0})
    # a 3:2 split, and a 2:1 split on a day the stock also fell 14% (NVDA 2000-06-27)
    raw = _unadjusted(_unadjusted(prices, 300, 1.5), 500, 2.0, move=np.log(0.86))
    assert find_suspected_splits(raw) == []  # the price-only heuristic misses both
    assert find_unadjusted_splits(raw, splits) == [(d1, 1.5), (d2, 2.0)]
    # correctly adjusted prices, including a genuine -20% crash on a split date, pass
    adjusted = prices.copy()
    adjusted.iloc[500:] *= 0.80 * prices.iloc[499] / prices.iloc[500]
    assert find_unadjusted_splits(adjusted, splits) == []
    # a reverse 1:10 split is ratio 0.1: unadjusted prices jump 10x
    assert find_unadjusted_splits(_unadjusted(prices, 300, 0.1), pd.Series({d1: 0.1})) == [(d1, 0.1)]


def test_download_keeps_split_history(monkeypatch):
    idx = pd.bdate_range("2024-06-06", periods=4)
    df = pd.DataFrame({"Adj Close": [120.0, 121.0, 122.0, np.nan], "Close": [1200.0, 1210.0, 122.0, np.nan],
                       "Dividends": [0.0, 0.0, 0.0, 0.01], "Stock Splits": [0.0, 0.0, 10.0, 0.0]}, index=idx)

    import yfinance

    monkeypatch.setattr(yfinance, "download", lambda *a, **k: df)
    s = data._download("XYZ")
    assert list(s) == [120.0, 121.0, 122.0]  # the dividend-only row is not a missing close
    assert s.attrs["splits"].to_dict() == {idx[2]: 10.0}


def test_load_prices_warns_on_unadjusted_known_split(tmp_path, monkeypatch, prices):
    raw = _unadjusted(prices, 400, 4.0, move=0.08)
    raw.attrs["splits"] = pd.Series({prices.index[400]: 4.0})
    monkeypatch.setattr("mcf.data._download", lambda t: raw.copy())
    from mcf.data import SuspectedSplitWarning

    with pytest.warns(SuspectedSplitWarning, match="known splits"):
        load_prices("NVDA", cache_dir=tmp_path)
    assert data.splits_path("NVDA", tmp_path).exists()
    with pytest.warns(SuspectedSplitWarning, match="known splits"):
        load_prices("NVDA", cache_dir=tmp_path)  # served from cache: still checked


def test_load_prices_adjusted_known_split_is_quiet(tmp_path, monkeypatch, prices):
    adj = prices.copy()
    adj.attrs["splits"] = pd.Series({prices.index[400]: 4.0})
    monkeypatch.setattr("mcf.data._download", lambda t: adj.copy())
    with warnings.catch_warnings():
        warnings.simplefilter("error", data.SuspectedSplitWarning)
        load_prices("NVDA", cache_dir=tmp_path)
        load_prices("NVDA", cache_dir=tmp_path)


def test_fresh_download_and_cache_serve_identical_prices(tmp_path, fake_download):
    a = load_prices("NVDA", cache_dir=tmp_path)  # downloaded
    b = load_prices("NVDA", cache_dir=tmp_path)  # from the CSV cache
    np.testing.assert_array_equal(a.to_numpy(), b.to_numpy())
