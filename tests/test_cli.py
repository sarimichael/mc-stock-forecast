import numpy as np
import pandas as pd
import pytest

from mcf import cli


def parse(*argv):
    return cli.build_parser().parse_args(["forecast", *argv])


def run(tmp_path, *extra):
    args = parse("--paths", "2000", "--cache-dir", str(tmp_path / "data"),
                 "--outdir", str(tmp_path / "out"), *extra)
    return cli.run_forecast(args)


def test_defaults_follow_project_spec():
    a = parse()
    assert a.ticker == "NVDA"
    assert a.horizon == [5, 20, 60]
    assert a.window == 500
    assert a.model == "garch" and a.drift == "zero"


def test_forecast_prints_and_saves(tmp_path, fake_download, capsys):
    res = run(tmp_path, "--strike", "55")
    out = capsys.readouterr().out
    for token in ("p5", "p25", "p50", "p75", "p95", "P(S_T > 55.00)", "95% VaR", "5d", "20d", "60d"):
        assert token in out
    names = sorted(f.name for f in res["files"])
    assert len(names) == 4  # one fan chart + a histogram per horizon
    assert sum(n.endswith("_fan.png") for n in names) == 1
    assert {n.split("_")[-2] for n in names if n.endswith("_hist.png")} == {"h5", "h20", "h60"}
    for f in res["files"]:
        assert f.exists() and f.stat().st_size > 0
    assert (tmp_path / "data" / "NVDA.csv").exists()


def test_single_horizon(tmp_path, fake_download, capsys):
    res = run(tmp_path, "--horizon", "20", "--no-plots")
    assert res["horizons"] == [20]
    assert res["bands"].index[-1] == 20


def test_horizons_read_from_one_path_set(tmp_path, fake_download, capsys):
    res = run(tmp_path, "--no-plots", "--strike", "60")
    # wider bands and lower confidence further out
    widths = [res["results"][h]["percentiles"]["p95"] - res["results"][h]["percentiles"]["p5"]
              for h in (5, 20, 60)]
    assert widths == sorted(widths)
    vars_ = [res["results"][h]["var"] for h in (5, 20, 60)]
    assert vars_[0] < vars_[1]


def test_fit_window(tmp_path, fake_download, capsys):
    assert len(run(tmp_path, "--no-plots")["returns"]) == 500
    assert len(run(tmp_path, "--no-plots", "--window", "300")["returns"]) == 300
    assert len(run(tmp_path, "--no-plots", "--window", "0")["returns"]) == 799  # all history


def test_forecast_is_reproducible(tmp_path, fake_download, capsys):
    a = run(tmp_path, "--no-plots", "--seed", "3")
    b = run(tmp_path, "--no-plots", "--seed", "3")
    pd.testing.assert_frame_equal(a["bands"], b["bands"])


def test_strike_defaults_to_spot(tmp_path, fake_download, capsys):
    res = run(tmp_path, "--no-plots")
    assert res["strike"] == res["S0"]


def test_asof_has_no_lookahead(tmp_path, fake_download, capsys):
    asof = "2024-06-03"
    res = run(tmp_path, "--no-plots", "--asof", asof)
    assert res["origin"] < pd.Timestamp(asof)
    assert res["returns"].index.max() < pd.Timestamp(asof)
    prices = pd.read_csv(tmp_path / "data" / "NVDA.csv", index_col=0, parse_dates=True).iloc[:, 0]
    assert res["S0"] == pytest.approx(prices[prices.index < asof].iloc[-1])


@pytest.mark.parametrize("drift", ["historical", "zero", "risk_free"])
def test_drift_options(tmp_path, fake_download, capsys, drift):
    res = run(tmp_path, "--no-plots", "--drift", drift)
    assert res["model"].drift == drift


@pytest.mark.parametrize("ticker", ["AMD", "SMH"])
def test_comparison_tickers(tmp_path, fake_download, capsys, ticker):
    rc = cli.main(["forecast", "--ticker", ticker, "--paths", "500", "--no-plots",
                   "--cache-dir", str(tmp_path / "data")])
    assert rc == 0
    assert ticker in capsys.readouterr().out


def test_backtest_command(tmp_path, fake_download, capsys):
    rc = cli.main(["backtest", "--window", "250", "--step", "20", "--paths", "200", "--model", "gbm",
                   "--drift", "historical", "zero", "risk_free",
                   "--cache-dir", str(tmp_path / "data"), "--outdir", str(tmp_path / "out")])
    assert rc == 0
    out = capsys.readouterr().out
    for token in ("NVDA backtest", "h = 5d", "h = 20d", "h = 60d", "gbm-historical", "gbm-zero",
                  "gbm-risk_free", "target"):
        assert token in out
    files = sorted(p.name for p in (tmp_path / "out").iterdir())
    assert any(f.endswith("_records.csv") for f in files)
    assert any(f.endswith("_summary.csv") for f in files)
    assert any(f.endswith("_pit.png") for f in files)
    assert any(f.endswith("_calibration.png") for f in files)
    summary = pd.read_csv(next((tmp_path / "out").glob("*_summary.csv")))
    assert set(summary["model"]) == {"gbm-historical", "gbm-zero", "gbm-risk_free"}
    assert len(summary) == 9


def test_backtest_defaults():
    a = cli.build_parser().parse_args(["backtest"])
    assert a.ticker == "NVDA" and a.window == 500 and a.horizon == [5, 20, 60]
    assert a.model == ["gbm", "garch"] and a.drift == ["zero"]
    assert a.dist == "t" and not a.asymmetric


def test_forecast_with_garch(tmp_path, fake_download, capsys):
    res = run(tmp_path, "--model", "garch", "--asymmetric", "--horizon", "5", "20")
    out = capsys.readouterr().out
    assert "GJR-GARCH(1,1)-t" in out and "long-run vol" in out and "persistence" in out
    assert res["model"].asymmetric and res["model"].dist == "t"
    assert any("_garch_" in f.name for f in res["files"])


def test_backtest_gbm_vs_garch(tmp_path, fake_download, capsys):
    rc = cli.main(["backtest", "--window", "250", "--step", "40", "--paths", "200", "--horizon", "5", "20",
                   "--no-plots", "--cache-dir", str(tmp_path / "data"), "--outdir", str(tmp_path / "out")])
    assert rc == 0
    out = capsys.readouterr().out
    assert "GBM, GARCH(1,1)-t" in out
    assert "CRPS vs gbm-zero" in out and "garch-zero" in out
    summary = pd.read_csv(next((tmp_path / "out").glob("*_summary.csv")))
    assert set(summary["model"]) == {"gbm-zero", "garch-zero"}


def test_forecast_prints_drift_uncertainty_and_mc_caveat(tmp_path, fake_download, capsys):
    res = run(tmp_path, "--no-plots", "--model", "gbm", "--drift", "historical")
    out = capsys.readouterr().out
    m = res["model"]
    assert "log drift" in out and "arithmetic mu" in out
    assert f"±{m.drift_standard_error:.1%}/yr" in out
    assert m.drift_standard_error == pytest.approx(m.sigma_ / np.sqrt(m.n_obs_) * 252)
    assert "excludes parameter and model uncertainty" in out
    assert "adjusted units" not in out  # only for --asof
    run(tmp_path, "--no-plots", "--model", "gbm", "--drift", "zero")
    assert "directional view" not in capsys.readouterr().out


def test_asof_forecast_warns_prices_are_adjusted(tmp_path, fake_download, capsys):
    run(tmp_path, "--no-plots", "--asof", "2024-06-03")
    assert "adjusted units" in capsys.readouterr().out


def test_garch_forecast_reports_drift_error(tmp_path, fake_download, capsys):
    res = run(tmp_path, "--no-plots", "--model", "garch", "--drift", "historical", "--horizon", "5")
    out = capsys.readouterr().out
    assert f"±{res['model'].drift_standard_error:.1%}/yr" in out


def test_backtest_does_not_present_p_above_005_as_a_target(tmp_path, fake_download, capsys):
    cli.main(["backtest", "--window", "250", "--step", "40", "--paths", "100", "--horizon", "5", "20",
              "--no-plots", "--cache-dir", str(tmp_path / "data"), "--outdir", str(tmp_path / "out")])
    out = capsys.readouterr().out
    assert ">0.05" not in out
    assert "not evidence of calibration" in out
    # 2 models x 2 horizons x (Kupiec, KS) + 2 CRPS comparisons
    assert "10 p-values are shown, none adjusted for multiple testing" in out


@pytest.mark.parametrize("model", ["bootstrap", "block_bootstrap"])
def test_forecast_with_bootstrap(tmp_path, fake_download, capsys, model):
    res = run(tmp_path, "--no-plots", "--model", model, "--block-size", "6", "--horizon", "5", "20")
    out = capsys.readouterr().out
    assert "bootstrap" in out and "p50" in out
    if model == "block_bootstrap":
        assert res["model"].block_size_ == 6 and "mean block 6 days" in out


def test_forecast_with_gbm_t(tmp_path, fake_download, capsys):
    res = run(tmp_path, "--no-plots", "--model", "gbm_t", "--horizon", "5")
    out = capsys.readouterr().out
    assert "GBM-t" in out and f"nu {res['model'].nu_:.1f}" in out


def test_forecast_with_jump(tmp_path, fake_download, capsys):
    run(tmp_path, "--no-plots", "--model", "jump", "--horizon", "5")
    out = capsys.readouterr().out
    assert "Merton jump-diffusion" in out and "jumps/yr" in out


def test_forecast_with_fhs(tmp_path, fake_download, capsys):
    res = run(tmp_path, "--no-plots", "--model", "fhs", "--horizon", "5")
    out = capsys.readouterr().out
    assert "FHS" in out and "standardized residuals" in out and "persistence" in out
    assert res["model"].dist == "t"


def test_all_models_available_in_cli():
    from mcf.simulators import MODELS

    assert set(MODELS) == {"gbm", "gbm_t", "jump", "garch", "garch_earn", "fhs", "bootstrap", "block_bootstrap"}
    for m in MODELS:
        assert parse("--model", m).model == m


def test_study_command_smoke(tmp_path, fake_download, monkeypatch, capsys):
    from mcf import data

    def fake_earnings(t):
        days = pd.bdate_range("2022-01-03", periods=800)[::63]
        return pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "time": "16:05"})

    monkeypatch.setattr(data, "_download_earnings", fake_earnings)
    res = cli.run_study(cli.build_parser().parse_args([
        "study", "--tickers", "NVDA", "SMH", "--model", "gbm", "bootstrap", "garch", "--drift", "historical",
        "--windows", "100", "200", "--horizon", "5", "20", "--step", "10", "--paths", "100", "--workers", "1",
        "--cache-dir", str(tmp_path / "data"), "--outdir", str(tmp_path / "study")]))
    md = (tmp_path / "study" / "tables.md").read_text()
    for token in ("## 1. Main results", "## 2. Ranking", "## 3. Earnings windows", "### NVDA, h = 5d",
                  "## 4. Fit-window sensitivity", "## 5. GARCH volatility cap", "⚠"):
        assert token in md
    assert "### SMH, h = 5d (" in md and "SMH, h = 5d (" not in md.split("## 3.")[1].split("## 4.")[0]
    assert set(res["records"]) == {("NVDA", 100), ("NVDA", 200), ("SMH", 100), ("SMH", 200)}
    assert (tmp_path / "study" / "cap_summary.csv").exists()
    # sensitivity runs start on the main run's origin grid
    a, b = res["records"][("NVDA", 100)], res["records"][("NVDA", 200)]
    assert set(b["origin_idx"]) <= set(a["origin_idx"])


def test_forecast_with_garch_earn(tmp_path, fake_download, monkeypatch, capsys):
    from mcf import data

    days = pd.bdate_range("2022-01-03", periods=800)

    def fake_earnings(t):
        ann = days[20::63].append(pd.DatetimeIndex([days[-1] + pd.Timedelta(days=10)]))  # one scheduled ahead
        return pd.DataFrame({"date": ann.strftime("%Y-%m-%d"), "time": "16:05"})

    monkeypatch.setattr(data, "_download_earnings", fake_earnings)
    res = run(tmp_path, "--no-plots", "--model", "garch_earn", "--horizon", "5", "20")
    out = capsys.readouterr().out
    m = res["model"]
    assert "earnings jumps" in out and "earnings jump ±" in out
    assert m.n_events_ >= 7 and m.event_steps(20).size == 1  # the scheduled date falls inside 20 days


def test_garch_earn_without_earnings_data_warns(tmp_path, fake_download, monkeypatch, capsys):
    from mcf import data

    def broken(t):
        raise ValueError("no data")

    monkeypatch.setattr(data, "_download_earnings", broken)
    with pytest.warns(UserWarning, match="without earnings jumps"):
        res = run(tmp_path, "--no-plots", "--model", "garch_earn", "--ticker", "SMH", "--horizon", "5")
    assert res["model"].n_events_ == 0


def test_report_charts(tmp_path):
    from mcf import plots

    rank = pd.DataFrame({"model": ["a", "b", "c"] * 2, "horizon": [5, 5, 5, 20, 20, 20],
                         "mean_diff_pct": [-1.0, 0.0, 0.5, -0.2, 0.1, 0.3]})
    split = pd.DataFrame([{"ticker": t, "horizon": h, "model": m, "earnings": e, "cov90": 0.8}
                          for t in ("NVDA", "AMD") for h in (5, 20) for m in ("g", "ge") for e in (True, False)])
    files = [plots.crps_skill_chart(rank, tmp_path / "a.png", "t", "a"),
             plots.earnings_coverage_chart(split, ["g", "ge"], ["GARCH", "GARCH+earn"], tmp_path / "b.png", "t"),
             plots.vol_term_chart([5, 20, 60], [0.1, 0.2, 0.3], np.arange(1, 61), np.sqrt(np.arange(1, 61)) * 0.04,
                                  tmp_path / "c.png", "t")]
    for f in files:
        assert f.exists() and f.stat().st_size > 5000


def _write_records(path, prices, names, window=250, seed=1):
    from mcf.backtest import run_backtest
    from mcf.simulators import GARCH, GBM

    kinds = {"gbm": lambda d: (lambda: GBM(drift=d)), "garch": lambda d: (lambda: GARCH(drift=d)),
             "garch_earn": lambda d: (lambda: GARCH(drift=d))}
    models = {n: kinds[n.rsplit("-", 1)[0]](n.rsplit("-", 1)[1]) for n in names}
    rec = run_backtest(prices, models, horizons=(5, 20), window=window, step=20, n_paths=200, seed=seed)
    rec.to_csv(path, index=False)


def test_multitest_adjusts_families_and_draws_chart(tmp_path):
    from conftest import make_prices
    from mcf import metrics

    sd, hd, cd = tmp_path / "study", tmp_path / "holdout", tmp_path / "img"
    sd.mkdir(); hd.mkdir()
    names = ["gbm-historical", "gbm-zero", "garch-zero", "garch_earn-zero"]
    for i, t in enumerate(["NVDA", "AMD"]):
        _write_records(sd / f"{t}_w250_records.csv.gz", make_prices(n=900, seed=i, name=t), names)
    for i, t in enumerate(["KO", "SPY"]):
        _write_records(hd / f"{t}_w250_records.csv.gz", make_prices(n=900, seed=10 + i, name=t), names[1:])
    res = cli.run_multitest(cli.build_parser().parse_args([
        "multitest", "--study-dir", str(sd), "--holdout-dir", str(hd), "--window", "250", "--step", "20",
        "--outdir", str(tmp_path / "mt"), "--chart-dir", str(cd)]))
    t = res["tests"]
    dev, hold = t[t.family == "dev"], t[t.family == "holdout"]
    assert len(dev) == 2 * 2 * 2  # (garch, garch_earn) x 2 tickers x 2 horizons vs gbm-zero
    assert len(hold) == 2 * 2 + 1 * 2  # KO: garch + garch_earn; SPY: garch only (garch_earn N/A)
    assert not ((hold.ticker == "SPY") & hold.model.str.startswith("garch_earn")).any()
    # Holm within each family only; BH across every test
    np.testing.assert_allclose(dev["p_holm"], metrics.holm_adjust(dev["p_value"].to_numpy()))
    np.testing.assert_allclose(hold["p_holm"], metrics.holm_adjust(hold["p_value"].to_numpy()))
    np.testing.assert_allclose(t["p_bh"], metrics.benjamini_hochberg_adjust(t["p_value"].to_numpy()))
    assert t.loc[t.family.isna(), "p_holm"].isna().all()
    assert set(t.group) >= {"main study vs gbm-historical", "garch_earn vs garch (holdout)"}
    # every test is counted once
    key = t[["sample", "ticker", "horizon", "window", "subset", "model", "baseline"]]
    assert not key.duplicated().any()
    assert (cd / "holdout_crps.png").exists() and (tmp_path / "mt" / "dm_tests.csv").exists()
