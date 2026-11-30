import numpy as np
import pandas as pd
import pytest

from mcf import data
from mcf.backtest import (LOW_N_INDEP, cap_summary, flag_event_windows, run_backtest, split_summary,
                          window_sensitivity)
from mcf.simulators import GARCH, GBM

from conftest import make_prices


# --- earnings dates -----------------------------------------------------------

def test_earnings_csv_is_the_editable_source(tmp_path, monkeypatch):
    path = data.earnings_path("NVDA", tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text("date,time\n2024-05-22,16:20\n2024-02-21,\n2024-02-21,\n")
    monkeypatch.setattr(data, "_download_earnings", lambda t: pytest.fail("must not download"))
    e = data.load_earnings_dates("nvda", cache_dir=tmp_path)
    assert list(e) == [pd.Timestamp("2024-02-21 23:59"), pd.Timestamp("2024-05-22 16:20")]  # deduped, sorted


def test_earnings_downloaded_and_written_when_missing(tmp_path, monkeypatch):
    calls = []

    def fake(t):
        calls.append(t)
        return pd.DataFrame({"date": ["2024-05-22", "2024-02-21", "2024-02-21"], "time": ["16:20", "16:20", "16:20"]})

    monkeypatch.setattr(data, "_download_earnings", fake)
    e = data.load_earnings_dates("AMD", cache_dir=tmp_path)
    assert len(e) == 2 and data.earnings_path("AMD", tmp_path).exists()
    data.load_earnings_dates("AMD", cache_dir=tmp_path)
    assert calls == ["AMD"]  # second call reads the CSV


def test_earnings_download_failure(tmp_path, monkeypatch):
    def broken(t):
        raise ConnectionError("offline")

    monkeypatch.setattr(data, "_download_earnings", broken)
    with pytest.raises(ValueError, match="create .*AMD.csv"):
        data.load_earnings_dates("AMD", cache_dir=tmp_path)
    path = data.earnings_path("AMD", tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text("date,time\n2024-05-22,16:20\n")
    with pytest.warns(data.StaleCacheWarning):
        assert len(data.load_earnings_dates("AMD", cache_dir=tmp_path, refresh=True)) == 1


def test_download_earnings_parses_yfinance(monkeypatch):
    import yfinance

    idx = pd.DatetimeIndex(["2024-05-22 16:20", "2024-02-21 08:00"]).tz_localize("America/New_York")

    class FakeTicker:
        def __init__(self, t):
            pass

        def get_earnings_dates(self, limit):
            assert limit <= 100
            return pd.DataFrame({"EPS Estimate": [1.0, 2.0]}, index=idx)

    monkeypatch.setattr(yfinance, "Ticker", FakeTicker)
    df = data._download_earnings("NVDA")
    assert list(df["date"]) == ["2024-05-22", "2024-02-21"] and list(df["time"]) == ["16:20", "08:00"]


def test_reaction_days():
    days = pd.bdate_range("2024-05-20", "2024-05-31")  # Mon 20 .. Fri 31
    ann = pd.Series(pd.to_datetime([
        "2024-05-21 08:00",   # before the open: reacts the same day
        "2024-05-22 16:20",   # after the close: next day (Thu 23)
        "2024-05-25 12:00",   # Saturday: next trading day (Mon 27)
        "2024-05-28 23:59",   # time unknown: treated as after the close (Wed 29)
        "2024-05-31 16:05",   # after the last close in the index: no reaction day yet
    ]))
    rd = data.earnings_reaction_days(ann, days)
    assert list(rd.strftime("%m-%d")) == ["05-21", "05-23", "05-27", "05-29"]


# --- event windows -------------------------------------------------------------

def _records(origins, horizon, **cols):
    df = pd.DataFrame({"model": "m", "origin_idx": origins, "horizon": horizon})
    for k, v in cols.items():
        df[k] = v
    return df


def test_event_window_is_origin_exclusive_target_inclusive():
    days = pd.bdate_range("2024-01-01", periods=40)
    ev = pd.DatetimeIndex([days[10]])
    rec = _records([10, 9, 5, 4, 15], 5)
    out = flag_event_windows(rec, days, ev, covered=(days[0], days[-1]))
    # event at origin (already in S0) is excluded; event at origin + h is included
    assert list(out["earnings"]) == [False, True, True, False, False]


def test_event_windows_outside_coverage_are_unknown():
    days = pd.bdate_range("2024-01-01", periods=40)
    ev = pd.DatetimeIndex([days[12], days[30]])
    out = flag_event_windows(_records([2, 12, 28], 5), days, ev)  # coverage: first to last event
    assert out["earnings"].isna().tolist() == [True, False, True]
    assert not out["earnings"].iloc[1]  # (12, 17]: the day-12 event is already in S0


def test_split_summary_on_backtest(prices):
    rec = run_backtest(prices, {"gbm": GBM}, horizons=(5, 20), window=200, step=5, n_paths=200)
    ev = prices.index[220::63]  # a "quarterly" event
    rec = flag_event_windows(rec, prices.index, ev, covered=(prices.index[0], prices.index[-1]))
    s = split_summary(rec, step=5).set_index(["horizon", "earnings"])
    assert s.loc[(5, True), "n"] + s.loc[(5, False), "n"] == (rec.horizon == 5).sum()
    # roughly 5/63 of 5-day windows and 20/63 of 20-day windows contain an event
    assert s.loc[(5, True), "n"] / (rec.horizon == 5).sum() == pytest.approx(5 / 63, abs=0.03)
    assert s.loc[(20, True), "n"] / (rec.horizon == 20).sum() == pytest.approx(20 / 63, abs=0.05)
    assert (s["n_indep"] <= s["n"]).all()
    assert s["low_n"].all() == (s["n_indep"] < LOW_N_INDEP).all()
    for c in ("cov90", "var_rate"):
        assert s[c].between(0, 1).all()


def test_window_sensitivity_uses_common_origins():
    p = make_prices(n=900)
    recs = {w: run_backtest(p, {"gbm": GBM}, horizons=(5,), window=w, step=10, n_paths=100) for w in (200, 400)}
    assert recs[200]["origin_idx"].min() < recs[400]["origin_idx"].min()
    s = window_sensitivity(recs, step=10)
    assert set(s["window"]) == {200, 400}
    assert s.groupby("window")["n"].first().nunique() == 1  # same origins for each window
    assert s["low_n"].all()


# --- volatility cap -----------------------------------------------------------

def test_cap_path_share_recorded():
    r = np.random.default_rng(7).standard_normal(500) * 0.02
    m = GARCH().fit(r)
    m.simulate(1.0, 20, 500, np.random.default_rng(0))
    assert m.cap_path_share_ == 0.0  # ordinary stationary fit: the cap never binds
    m.omega_, m.alpha_, m.beta_, m.nu_ = 1e-6, 0.2, 0.8, 3.4
    m.stationary_ = False
    m.simulate(1.0, 60, 5000, np.random.default_rng(1))
    assert 0 < m.cap_path_share_ < 1


def test_cap_summary_counts_per_origin():
    rec = pd.DataFrame({
        "model": ["garch"] * 6 + ["gbm"] * 2,
        "origin_idx": [1, 1, 2, 2, 3, 3, 1, 2],
        "horizon": [5, 20] * 4,
        "stationary": [False, False, True, True, False, False, None, None],
        "cap_path_share": [0.02, 0.02, 0.0, 0.0, 0.005, 0.005, None, None],
    })
    s = cap_summary(rec).set_index("model")
    assert list(s.index) == ["garch"]
    assert s.loc["garch", "origins"] == 3
    assert s.loc["garch", "nonstationary_fits"] == pytest.approx(2 / 3)
    assert s.loc["garch", "paths_hit"] == pytest.approx(0.025 / 3)
    assert s.loc["garch", "origins_gt1pct"] == pytest.approx(1 / 3)


def test_backtest_records_cap_columns(prices):
    rec = run_backtest(prices, {"garch": GARCH, "gbm": GBM}, horizons=(5,), window=200, step=100, n_paths=50)
    g = rec[rec.model == "garch"]
    assert g["stationary"].notna().all() and g["cap_path_share"].between(0, 1).all()
    assert rec.loc[rec.model == "gbm", "cap_path_share"].isna().all()


def test_compare_windows_paired_on_common_origins():
    from mcf.backtest import compare_windows

    # true vol is constant: a longer window estimates it better, so it should not score worse
    p = make_prices(n=1600, sigma=0.02, mu=0.0, seed=3)
    recs = {w: run_backtest(p, {"gbm": lambda: GBM(drift="zero")}, horizons=(5, 20), window=w, step=5,
                            n_paths=300, seed=1) for w in (100, 400)}
    c = compare_windows(recs, step=5, baseline=100).set_index("horizon")
    common = set(recs[100].origin_idx) & set(recs[400].origin_idx)
    assert c.loc[5, "n"] == len({o for o in common if o + 5 < len(p)})
    assert (c["window"] == 400).all() and (c["baseline_window"] == 100).all()
    assert c.loc[5, "diff_pct"] < 0.5
    same = compare_windows({100: recs[100], 101: recs[100]}, step=5, baseline=100)
    assert (same["diff_pct"] == 0).all()


# --- holdout run (RESULTS.md, "Holdout tickers") ---------------------------------

def test_holdout_uses_the_main_study_config():
    from mcf import cli

    main = cli.build_parser().parse_args(["study"])
    hold = cli.holdout_args(cli.build_parser().parse_args(["study", "--holdout"]))
    # every setting that shapes a forecast or a score is identical to the main study
    for key in vars(main):
        if key not in cli.HOLDOUT_OVERRIDES:
            assert getattr(hold, key) == getattr(main, key), key
    assert hold.model == main.model and len(hold.model) == 8
    assert hold.horizon == [5, 20, 60] and hold.step == 5 and hold.paths == 2000 and hold.seed == 42
    assert hold.dist == "t" and not hold.asymmetric and hold.block_size is None
    # the overrides are only what the protocol fixes: holdout tickers, zero drift, the main window
    assert hold.windows == [main.windows[0]] == [500]
    assert hold.drift == ["zero"] and "zero" in main.drift
    assert hold.start == "2001-01-16"
    assert hold.tickers == ["INTC", "QCOM", "MU", "TXN", "JPM", "KO", "XOM", "SPY"]
    assert "SPY" not in hold.earnings_tickers and set(hold.earnings_tickers) < set(hold.tickers)
    assert not set(hold.tickers) & set(main.tickers)  # disjoint from the development tickers


def test_holdout_flag_reaches_run_study(monkeypatch):
    from mcf import cli

    seen = {}
    monkeypatch.setattr(cli, "run_study", lambda a: seen.setdefault("args", a))
    cli.main(["study", "--holdout", "--workers", "1"])
    a = seen["args"]
    assert a.tickers == list(cli.HOLDOUT_TICKERS) and a.outdir == "outputs/holdout" and a.workers == 1


def test_study_start_sets_first_origin_and_no_earnings_for_etfs(tmp_path, fake_download, monkeypatch):
    from mcf import cli

    monkeypatch.setattr(data, "_download_earnings", lambda t: pytest.fail("ETF earnings must not be fetched"))
    res = cli.run_study(cli.build_parser().parse_args([
        "study", "--tickers", "SPY", "--earnings-tickers", "--model", "garch", "garch_earn", "--drift", "zero",
        "--windows", "300", "--horizon", "5", "--step", "20", "--paths", "100", "--workers", "1",
        "--start", "2023-06-01", "--cache-dir", str(tmp_path / "data"), "--outdir", str(tmp_path / "out")]))
    rec = res["records"][("SPY", 300)]
    assert rec["origin"].min() >= pd.Timestamp("2023-06-01")
    g = rec.pivot(index="origin_idx", columns="model", values="crps_log")
    np.testing.assert_allclose(g["garch_earn-zero"], g["garch-zero"])  # no events -> identical to garch
