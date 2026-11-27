import os
import time
import warnings

import numpy as np
import pandas as pd
import pytest

from mcf import data
from mcf.data import InsufficientHistoryWarning, history_before, load_prices, log_returns


def test_load_prices_downloads_then_uses_cache(tmp_path, fake_download):
    p1 = load_prices("MU", cache_dir=tmp_path)
    assert (tmp_path / "MU.csv").exists()
    p2 = load_prices("mu", cache_dir=tmp_path)
    assert fake_download == ["MU"]  # second call served from cache
    pd.testing.assert_series_equal(p1, p2, check_freq=False)
    assert p1.name == "MU" and p1.index.is_monotonic_increasing


def test_refresh_and_stale_cache_redownload(tmp_path, fake_download):
    load_prices("WDC", cache_dir=tmp_path)
    load_prices("WDC", cache_dir=tmp_path, refresh=True)
    assert len(fake_download) == 2
    old = time.time() - 48 * 3600
    os.utime(tmp_path / "WDC.csv", (old, old))
    load_prices("WDC", cache_dir=tmp_path)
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


def test_sndk_never_includes_pre_listing_data(tmp_path, fake_download):
    # fake download starts in 2024; SNDK must be cut at its 2025-02-24 listing
    s = load_prices("SNDK", cache_dir=tmp_path)
    assert s.index.min() >= pd.Timestamp("2025-02-24")
    other = load_prices("MU", cache_dir=tmp_path)
    assert other.index.min() < pd.Timestamp("2025-01-01")


def test_start_filter(tmp_path, fake_download):
    s = load_prices("MU", start="2024-06-03", cache_dir=tmp_path)
    assert s.index.min() >= pd.Timestamp("2024-06-03")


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
    # missing bars (the 2026-11-20..25 hole in Yahoo's SNDK feed)
    s = pd.Series(1.0, index=pd.DatetimeIndex(["2026-11-19", "2026-11-27"]))
    assert find_gaps(s) == [(pd.Timestamp("2026-11-19"), pd.Timestamp("2026-11-27"))]
    holed = prices.drop(prices.index[300:304])
    gaps = find_gaps(holed)
    assert gaps == [(prices.index[299], prices.index[304])]
    with pytest.warns(DataGapWarning, match="1 gap"):
        log_returns(holed)
