import numpy as np
import pandas as pd
import pytest

from mcf import cli, data, metrics


def make_chain(S, expiries_T, vols, strikes, r=0.04):
    rows = []
    for (e, T), v in zip(expiries_T, vols):
        for kind in ("call", "put"):
            p = metrics.bs_price(S, strikes, T, v, r, kind)
            rows.append(pd.DataFrame({"expiry": pd.Timestamp(e), "kind": kind, "strike": strikes,
                                      "bid": p - 0.01, "ask": p + 0.01, "last": p, "iv_yahoo": v,
                                      "volume": 100.0, "open_interest": 100.0}))
    return pd.concat(rows, ignore_index=True)


def test_implied_vol_round_trip_and_bounds():
    for kind in ("call", "put"):
        p = float(metrics.bs_price(100.0, 95.0, 0.25, 0.6, 0.04, kind))
        assert metrics.implied_vol(p, 100.0, 95.0, 0.25, 0.04, kind) == pytest.approx(0.6, abs=1e-8)
    assert np.isnan(metrics.implied_vol(0.0, 100.0, 95.0, 0.25, 0.04, "call"))  # below intrinsic
    assert np.isnan(metrics.implied_vol(150.0, 100.0, 95.0, 0.25, 0.04, "call"))  # above the stock price


def test_atm_iv_interpolates_to_spot():
    strikes = np.arange(80.0, 121.0, 5.0)
    ch = make_chain(101.3, [("2027-01-15", 0.2)], [0.45], strikes)
    assert metrics.atm_implied_vol(ch, 101.3, 0.2, 0.04) == pytest.approx(0.45, abs=2e-3)
    ch.loc[ch["strike"] == 100.0, ["bid", "ask"]] = 0.0  # missing quotes at one strike are skipped
    assert metrics.atm_implied_vol(ch, 101.3, 0.2, 0.04) == pytest.approx(0.45, abs=2e-3)


def test_event_implied_move_recovers_jump():
    sd_d, jump, T_b, T_a = 0.5, 0.08, 0.20, 0.25
    iv_b, iv_a = sd_d, np.sqrt((sd_d**2 * T_a + jump**2) / T_a)
    assert metrics.event_implied_move(iv_b, T_b, iv_a, T_a) == pytest.approx(jump)
    assert np.isnan(metrics.event_implied_move(0.5, 0.2, 0.45, 0.25))  # no event premium


def test_trading_days_between_skips_weekends_and_holidays():
    assert data.trading_days_between("2026-11-27", "2026-12-04") == 5
    assert data.trading_days_between("2026-12-18", "2026-12-31") == 8  # Christmas Friday is closed
    assert data.trading_days_between("2026-12-31", "2027-01-04") == 1  # New Year's Day
    assert data.trading_days_between("2026-12-04", "2026-12-04") == 0


def test_iv_command(tmp_path, fake_download, monkeypatch, capsys):
    prices = data.load_prices("NVDA", cache_dir=tmp_path / "data")
    last = prices.index[-1]
    S = float(prices.iloc[-1])
    quoted = (last + pd.Timedelta(hours=20)).tz_localize(data.MARKET_TZ)
    exps = [last + pd.Timedelta(days=d) for d in (7, 28, 49, 56, 84)]
    T = [((e + pd.Timedelta(hours=16)).tz_localize(data.MARKET_TZ) - quoted).total_seconds() / (365 * 86400)
         for e in exps]
    event = last + pd.Timedelta(days=52)  # between the 49- and 56-day expiries
    sd_d, jump = 0.5, 0.07
    vols = [sd_d, sd_d, sd_d] + [np.sqrt((sd_d**2 * t + jump**2) / t) for t in T[3:]]
    chain = make_chain(S, list(zip(exps, T)), vols, np.round(np.linspace(0.7 * S, 1.3 * S, 41), 2))
    monkeypatch.setattr(data, "download_option_chains", lambda t: (chain, S, quoted))
    days = prices.index

    def fake_earnings(t):
        ann = days[20::63].append(pd.DatetimeIndex([event - pd.Timedelta(days=1)]))
        return pd.DataFrame({"date": ann.strftime("%Y-%m-%d"), "time": "16:05"})

    monkeypatch.setattr(data, "_download_earnings", fake_earnings)
    res = cli.run_iv(cli.build_parser().parse_args(
        ["iv", "--paths", "2000", "--cache-dir", str(tmp_path / "data"), "--outdir", str(tmp_path / "iv")]))
    tab = res["table"].set_index("target")
    assert tab.loc[5, "h"] == data.trading_days_between(last, exps[0])
    assert tab.loc[20, "h"] == data.trading_days_between(last, exps[1])  # nearest expiry to 20 sessions
    assert tab["atm_iv"].iloc[0] == pytest.approx(sd_d, abs=0.01)
    ev = res["event"]
    assert ev is not None and ev["implied_move"] == pytest.approx(jump, abs=0.01)
    md = (tmp_path / "iv" / "NVDA_iv.md").read_text()
    assert "ATM IV" in md and "implied event sd" in md


def test_forward_variance_event_move_with_sloping_term_structure():
    # forward variance declines with maturity; one event of sd 6% sits in the third segment
    T = np.array([0.05, 0.10, 0.20, 0.30, 0.40])
    fwd = np.array([0.40, 0.36, 0.32, 0.28, 0.24])  # per-segment base forward variance
    w = np.cumsum(fwd * np.diff(np.r_[0.0, T]))
    w[3:] += 0.06**2  # the event between expiry 2 and 3
    iv = np.sqrt(w / T)
    assert metrics.event_move_forward_variance(T, iv, 3) == pytest.approx(0.06, rel=0.05)
    assert np.isnan(metrics.event_move_forward_variance(T, np.sqrt(np.cumsum(fwd * 0.1) / T), 3))  # no bump


def test_charts_command_end_to_end(tmp_path, fake_download, monkeypatch, capsys):
    prices = data.load_prices("NVDA", cache_dir=tmp_path / "data")
    last, S = prices.index[-1], float(prices.iloc[-1])
    quoted = (last + pd.Timedelta(hours=20)).tz_localize(data.MARKET_TZ)
    exps = [last + pd.Timedelta(days=d) for d in (7, 28, 84)]
    T = [((e + pd.Timedelta(hours=16)).tz_localize(data.MARKET_TZ) - quoted).total_seconds() / (365 * 86400)
         for e in exps]
    chain = make_chain(S, list(zip(exps, T)), [0.5, 0.5, 0.5], np.round(np.linspace(0.7 * S, 1.3 * S, 41), 2))
    monkeypatch.setattr(data, "download_option_chains", lambda t: (chain, S, quoted))
    days = prices.index
    monkeypatch.setattr(data, "_download_earnings", lambda t: pd.DataFrame(
        {"date": days[20::63].strftime("%Y-%m-%d"), "time": "16:05"}))
    common = ["--cache-dir", str(tmp_path / "data")]
    cli.run_study(cli.build_parser().parse_args(
        ["study", "--tickers", "NVDA", "--model", "gbm", "garch", "garch_earn", "--drift", "zero",
         "--windows", "300", "--horizon", "5", "20", "60", "--step", "20", "--paths", "100", "--workers", "1",
         "--outdir", str(tmp_path / "study"), *common]))
    cli.run_iv(cli.build_parser().parse_args(["iv", "--paths", "500", "--outdir", str(tmp_path / "iv"), *common]))
    files = cli.run_charts(cli.build_parser().parse_args(
        ["charts", "--window", "300", "--paths", "500", "--study-dir", str(tmp_path / "study"),
         "--iv-dir", str(tmp_path / "iv"), "--outdir", str(tmp_path / "img"), *common]))
    assert sorted(f.name for f in files) == ["calibration.png", "crps_vs_gbm.png", "earnings_coverage.png",
                                             "forecast_fan.png", "iv_vs_garch.png"]
    assert all(f.stat().st_size > 5000 for f in files)
