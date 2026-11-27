import numpy as np
import pandas as pd
import pytest

from mcf import cli


def run(tmp_path, *extra):
    argv = ["forecast", "--ticker", "MU", "--horizon", "20", "--paths", "2000",
            "--cache-dir", str(tmp_path / "data"), "--outdir", str(tmp_path / "out"), *extra]
    return cli.run_forecast(cli.build_parser().parse_args(argv))


def test_forecast_prints_and_saves(tmp_path, fake_download, capsys):
    res = run(tmp_path, "--strike", "55")
    out = capsys.readouterr().out
    for token in ("p5", "p25", "p50", "p75", "p95", "P(S_T > 55.00)", "95% VaR"):
        assert token in out
    assert len(res["files"]) == 2
    for f in res["files"]:
        assert f.exists() and f.stat().st_size > 0
    names = sorted(f.name for f in res["files"])
    assert names[0].endswith("_fan.png") and names[1].endswith("_hist.png")
    assert 0.0 <= res["p_above"] <= 1.0
    assert (tmp_path / "data" / "MU.csv").exists()


def test_forecast_is_reproducible(tmp_path, fake_download, capsys):
    a = run(tmp_path, "--no-plots", "--seed", "3")
    b = run(tmp_path, "--no-plots", "--seed", "3")
    pd.testing.assert_frame_equal(a["bands"], b["bands"])


def test_strike_defaults_to_spot(tmp_path, fake_download, capsys):
    res = run(tmp_path, "--no-plots")
    assert res["strike"] == res["S0"]


def test_asof_has_no_lookahead(tmp_path, fake_download, capsys):
    full = run(tmp_path, "--no-plots")
    asof = "2025-01-15"
    res = run(tmp_path, "--no-plots", "--asof", asof)
    assert res["origin"] < pd.Timestamp(asof)
    prices = pd.read_csv(tmp_path / "data" / "MU.csv", index_col=0, parse_dates=True).iloc[:, 0]
    assert res["S0"] == pytest.approx(prices[prices.index < asof].iloc[-1])
    assert res["model"].n_obs_ < full["model"].n_obs_


@pytest.mark.parametrize("drift", ["historical", "zero", "risk_free"])
def test_drift_options(tmp_path, fake_download, capsys, drift):
    res = run(tmp_path, "--no-plots", "--drift", drift)
    assert res["model"].drift == drift


def test_main_entry_point(tmp_path, fake_download, capsys):
    rc = cli.main(["forecast", "--ticker", "WDC", "--paths", "500", "--no-plots",
                   "--cache-dir", str(tmp_path / "data")])
    assert rc == 0
    assert "WDC" in capsys.readouterr().out
