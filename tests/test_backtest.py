import numpy as np
import pandas as pd
import pytest

from mcf.backtest import independent_subsample, run_backtest, summarize
from mcf.simulators import GBM

from conftest import make_prices


@pytest.fixture(scope="module")
def gbm_prices():
    # true process is GBM with constant volatility: a GBM forecast should be calibrated
    return make_prices(n=3000, start="2010-01-04", mu=0.0, sigma=0.02, seed=11)


class ScaledGBM(GBM):
    """GBM with volatility deliberately scaled (miscalibrated on purpose)."""

    def __init__(self, scale, **kw):
        super().__init__(**kw)
        self.scale = scale

    def fit(self, log_returns):
        super().fit(log_returns)
        self.sigma_ *= self.scale
        self.log_drift_ = self.mu_ - 0.5 * self.sigma_**2
        return self


class SpyGBM(GBM):
    seen = []

    def fit(self, log_returns):
        SpyGBM.seen.append(np.asarray(log_returns).copy())
        return super().fit(log_returns)


def test_calibrated_model_is_calibrated(gbm_prices):
    rec = run_backtest(gbm_prices, {"gbm": lambda: GBM(drift="zero")}, horizons=(5, 20),
                       window=250, step=5, n_paths=1000, seed=1)
    s = summarize(rec, step=5).set_index("horizon")
    for h in (5, 20):
        assert s.loc[h, "cov90"] == pytest.approx(0.90, abs=0.04)
        assert s.loc[h, "cov50"] == pytest.approx(0.50, abs=0.07)
        assert s.loc[h, "var_rate"] == pytest.approx(0.05, abs=0.03)
        assert s.loc[h, "pit_sd"] == pytest.approx(1 / np.sqrt(12), abs=0.03)
    assert s.loc[5, "ks_p"] > 0.01


def test_too_narrow_model_is_caught(gbm_prices):
    models = {"good": lambda: GBM(drift="zero"), "narrow": lambda: ScaledGBM(0.5, drift="zero")}
    rec = run_backtest(gbm_prices, models, horizons=(5,), window=250, step=5, n_paths=1000, seed=1)
    s = summarize(rec, step=5).set_index("model")
    assert s.loc["narrow", "cov90"] < 0.65
    assert s.loc["narrow", "pit_sd"] > 0.35
    assert s.loc["narrow", "var_rate"] > 0.15
    assert s.loc["narrow", "kupiec_p"] < 0.001
    assert s.loc["narrow", "crps"] > s.loc["good", "crps"]


def test_fit_uses_only_returns_up_to_origin(prices):
    SpyGBM.seen = []
    rec = run_backtest(prices, {"spy": SpyGBM}, horizons=(5,), window=100, step=50, n_paths=50)
    logp = np.log(prices.to_numpy())
    origins = rec["origin_idx"].to_numpy()
    assert len(SpyGBM.seen) == len(origins)
    for t, r in zip(origins, SpyGBM.seen):
        assert len(r) == 100
        np.testing.assert_allclose(r, np.diff(logp[t - 100:t + 1]))  # last return ends at close t


def test_future_prices_cannot_change_past_forecasts(prices):
    cut = 450
    changed = prices.copy()
    changed.iloc[cut + 1:] *= np.exp(np.linspace(0, 1, len(prices) - cut - 1))
    kw = dict(models={"gbm": GBM}, horizons=(5, 20), window=200, step=10, n_paths=200, seed=3)
    a = run_backtest(prices, **kw)
    b = run_backtest(changed, **kw)
    cols = ["origin", "horizon", "S0", "p5", "p50", "p95", "var"]
    pa = a[a["origin_idx"] <= cut][cols].reset_index(drop=True)
    pb = b[b["origin_idx"] <= cut][cols].reset_index(drop=True)
    assert len(pa) > 0
    pd.testing.assert_frame_equal(pa, pb)


def test_reproducible_and_common_random_numbers(prices):
    kw = dict(horizons=(5,), window=200, step=20, n_paths=200, seed=9)
    a = run_backtest(prices, {"x": GBM, "y": GBM}, **kw)
    b = run_backtest(prices, {"x": GBM, "y": GBM}, **kw)
    pd.testing.assert_frame_equal(a, b)
    ax = a[a.model == "x"].drop(columns="model").reset_index(drop=True)
    ay = a[a.model == "y"].drop(columns="model").reset_index(drop=True)
    pd.testing.assert_frame_equal(ax, ay)  # same draws for every model at an origin


def test_origin_selection(prices):
    rec = run_backtest(prices, {"gbm": GBM}, horizons=(5, 60), window=200, step=7, n_paths=20,
                       start="2024-01-02", end="2025-03-31")
    o = rec["origin"]
    assert o.min() >= pd.Timestamp("2024-01-02") and o.max() <= pd.Timestamp("2025-03-31")
    assert set(np.diff(np.unique(rec["origin_idx"]))) == {7}
    assert (rec["origin_idx"] >= 200).all()
    # every row has a realized value at origin + horizon
    assert (rec["origin_idx"] + rec["horizon"] < len(prices)).all()


def test_near_end_origins_keep_short_horizons_only(prices):
    rec = run_backtest(prices, {"gbm": GBM}, horizons=(5, 60), window=200, step=1, n_paths=20,
                       start=prices.index[-30])
    assert set(rec["horizon"]) == {5}


def test_errors(prices):
    with pytest.raises(ValueError):
        run_backtest(prices.iloc[:100], {"gbm": GBM}, window=500)
    with pytest.raises(ValueError):
        run_backtest(prices, {"gbm": GBM}, horizons=(0,))


def test_independent_subsample_spacing(prices):
    rec = run_backtest(prices, {"gbm": GBM}, horizons=(5, 20), window=200, step=5, n_paths=20)
    ind = independent_subsample(rec, step=5)
    for h, g in ind.groupby("horizon"):
        assert np.diff(np.sort(g["origin_idx"])).min() >= h
    s = summarize(rec, step=5).set_index("horizon")
    assert s.loc[20, "n_indep"] == pytest.approx(s.loc[20, "n"] / 4, abs=1)


def test_compare_crps(gbm_prices):
    from mcf.backtest import compare_crps

    models = {"good": lambda: GBM(drift="zero"), "narrow": lambda: ScaledGBM(0.5, drift="zero"),
              "same": lambda: GBM(drift="zero")}
    rec = run_backtest(gbm_prices, models, horizons=(5, 20), window=250, step=5, n_paths=500, seed=1)
    c = compare_crps(rec, step=5, baseline="good").set_index(["model", "horizon"])
    assert c.loc[("narrow", 5), "diff_pct"] > 0
    assert c.loc[("narrow", 5), "p_value"] < 0.001
    assert c.loc[("same", 5), "diff_pct"] == 0.0  # identical model and draws
    # every origin is used; the HAC lag grows with the overlap ceil(h / step) - 1
    assert c.loc[("narrow", 20), "n"] == pytest.approx(c.loc[("narrow", 5), "n"], abs=4)
    assert c.loc[("narrow", 20), "hac_lag"] == c.loc[("narrow", 5), "hac_lag"] + 3


def test_diebold_mariano_size_with_overlapping_differentials():
    # h=20 forecasts every 5 days: loss differentials are MA(3) under the null
    from scipy.stats import ttest_1samp

    from mcf.metrics import diebold_mariano

    rng = np.random.default_rng(0)
    n, q, sims = 400, 3, 1000
    lag = q + int(4 * (n / 100) ** (2 / 9))
    dm = tt = 0
    for _ in range(sims):
        e = rng.standard_normal(n + q)
        d = np.convolve(e, np.ones(q + 1), mode="valid")  # mean zero, autocorrelated
        dm += diebold_mariano(d, lag)[1] < 0.05
        tt += ttest_1samp(d, 0.0).pvalue < 0.05
    assert dm / sims < 0.09  # near the nominal 5%
    assert tt / sims > 0.25  # the naive t-test badly over-rejects


def test_diebold_mariano_detects_a_real_difference():
    from mcf.metrics import diebold_mariano

    d = np.random.default_rng(1).standard_normal(500) + 0.3
    stat, p = diebold_mariano(d, 5)
    assert stat > 0 and p < 1e-6
    assert np.isnan(diebold_mariano(np.zeros(10), 2)[1])  # zero variance


def test_records_fit_flags(prices):
    from mcf.simulators import GARCH

    rec = run_backtest(prices, {"gbm": GBM, "garch": GARCH}, horizons=(5,), window=200, step=50, n_paths=50)
    g = rec[rec.model == "garch"]
    assert g["stationary"].map(type).eq(bool).all() and g["converged"].map(type).eq(bool).all()
    assert rec.loc[rec.model == "gbm", "stationary"].isna().all()
    s = summarize(rec, step=50).set_index("model")
    assert 0.0 <= s.loc["garch", "nonstationary"] <= 1.0
    assert np.isnan(s.loc["gbm", "nonstationary"])


def test_origin_forecast_does_not_depend_on_other_origins(prices):
    kw = dict(models={"gbm": GBM}, horizons=(5,), window=200, step=5, n_paths=100, seed=3)
    a = run_backtest(prices, **kw)
    b = run_backtest(prices, start=prices.index[215], **kw)  # shares the 5-day grid with a
    m = a.merge(b, on="origin_idx", suffixes=("_a", "_b"))
    assert len(m) > 10
    np.testing.assert_array_equal(m["pit_a"], m["pit_b"])
    np.testing.assert_array_equal(m["p50_a"], m["p50_b"])


def test_var_rate_shown_next_to_kupiec_is_the_tested_one(prices):
    from mcf.metrics import kupiec_pof

    rec = run_backtest(prices, {"gbm": GBM}, horizons=(20,), window=200, step=5, n_paths=200)
    s = summarize(rec, step=5).iloc[0]
    gi = independent_subsample(rec, step=5)
    assert s["var_rate_indep"] == pytest.approx(gi["var_exceeded"].mean())
    assert s["kupiec_p"] == pytest.approx(kupiec_pof(int(gi["var_exceeded"].sum()), len(gi), 0.05)[1])


def test_crps_is_scored_on_log_returns_with_median(prices):
    from mcf.metrics import crps_samples

    rec = run_backtest(prices, {"gbm": GBM}, horizons=(5,), window=200, step=50, n_paths=300, seed=2)
    row = rec.iloc[0]
    t = int(row["origin_idx"])
    paths = GBM().fit(np.diff(np.log(prices.to_numpy()))[t - 200:t]).simulate(
        row["S0"], 5, 300, np.random.default_rng([2, t]))
    expect = crps_samples(np.log(paths[:, 5] / row["S0"]), np.log(row["realized"] / row["S0"]))
    assert row["crps_log"] == pytest.approx(expect)
    s = summarize(rec, step=50).iloc[0]
    assert s["crps"] == pytest.approx(rec["crps_log"].mean())
    assert s["crps_median"] == pytest.approx(rec["crps_log"].median())


def test_log_crps_is_bounded_by_an_exploding_path():
    # one absurd path dominates CRPS on S_T/S0 but barely moves CRPS on log(S_T/S0)
    from mcf.metrics import crps_samples

    rng = np.random.default_rng(0)
    x = np.exp(0.1 * rng.standard_normal(2000))
    bad = x.copy()
    bad[0] = 1e20
    assert crps_samples(bad, 1.0) > 1e12
    assert crps_samples(np.log(bad), 0.0) < crps_samples(np.log(x), 0.0) + 0.05


def test_summarize_reports_christoffersen_on_time_ordered_independent_origins():
    # 5-day horizon, step 5: every origin is independent. Breaches come in runs.
    n = 400
    hits = np.zeros(n, dtype=bool)
    for s in range(20, n, 40):
        hits[s:s + 4] = True  # 10% rate, in clusters of 4
    rec = pd.DataFrame({"model": "m", "horizon": 5, "origin_idx": np.arange(n) * 5, "var_exceeded": hits,
                        "pit": 0.5, "realized": 1.0, "p5": 0.9, "p25": 0.95, "p75": 1.05, "p95": 1.1,
                        "crps_log": 0.01})
    shuffled = rec.sample(frac=1.0, random_state=0)  # input order must not matter
    s = summarize(shuffled, step=5).iloc[0]
    assert s["breach_after_breach"] == 3 * 10
    assert s["christ_ind_p"] < 1e-6 and s["christ_cc_p"] < 1e-6
    spread = rec.copy()
    spread["var_exceeded"] = (np.arange(n) % 20) == 0  # 5%, evenly spaced: no clustering
    s2 = summarize(spread, step=5).iloc[0]
    assert s2["breach_after_breach"] == 0 and s2["christ_cc_p"] > 0.05
