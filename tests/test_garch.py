from pathlib import Path

import numpy as np
import pytest
from scipy.stats import kurtosis

from mcf.simulators import GARCH, GBM, make_simulator

TRUE = dict(omega=4e-6, alpha=0.08, beta=0.90, nu=6.0)


def garch_returns(n=4000, omega=4e-6, alpha=0.08, gamma=0.0, beta=0.90, nu=6.0, mean=0.0005, seed=0):
    """Simulate a GARCH(1,1)-t return series with known parameters."""
    rng = np.random.default_rng(seed)
    z = rng.standard_t(nu, n) * np.sqrt((nu - 2) / nu)
    s2 = omega / (1 - alpha - gamma / 2 - beta)
    r = np.empty(n)
    for t in range(n):
        eps = np.sqrt(s2) * z[t]
        r[t] = mean + eps
        s2 = omega + (alpha + gamma * (eps < 0)) * eps**2 + beta * s2
    return r


@pytest.fixture(scope="module")
def returns():
    return garch_returns()


@pytest.fixture(scope="module")
def fitted(returns):
    return GARCH().fit(returns)


def test_recovers_parameters(fitted):
    m = fitted
    assert m.converged_
    assert m.alpha_ == pytest.approx(TRUE["alpha"], abs=0.03)
    assert m.beta_ == pytest.approx(TRUE["beta"], abs=0.04)
    assert m.nu_ == pytest.approx(TRUE["nu"], abs=2.0)
    assert m.persistence < 1
    true_lr = TRUE["omega"] / (1 - TRUE["alpha"] - TRUE["beta"])
    assert m.long_run_variance == pytest.approx(true_lr, rel=0.35)


def test_recovers_asymmetry():
    r = garch_returns(alpha=0.02, gamma=0.12, beta=0.88, seed=3)
    m = GARCH(asymmetric=True).fit(r)
    assert m.gamma_ == pytest.approx(0.12, abs=0.05)
    assert m.gamma_ > m.alpha_
    assert GARCH().fit(r).gamma_ == 0.0


def test_next_variance_matches_arch_forecast(returns):
    from arch import arch_model

    m = GARCH().fit(returns)
    x = (returns - returns.mean()) * 100
    res = arch_model(x, mean="Zero", vol="GARCH", p=1, q=1, dist="t", rescale=False).fit(disp="off")
    arch_next = res.forecast(horizon=1).variance.to_numpy()[-1, 0] / 1e4
    assert m.sigma2_next_ == pytest.approx(arch_next, rel=1e-6)


def test_contract_shape_reproducibility(fitted):
    a = fitted.simulate(100.0, 20, 300, np.random.default_rng(5))
    b = fitted.simulate(100.0, 20, 300, np.random.default_rng(5))
    assert a.shape == (300, 21)
    assert np.all(a[:, 0] == 100.0) and np.all(a > 0)
    np.testing.assert_array_equal(a, b)


def test_one_step_distribution(fitted):
    p = fitted.simulate(100.0, 1, 400_000, np.random.default_rng(1))
    r1 = np.log(p[:, 1] / 100.0)
    assert r1.std() == pytest.approx(np.sqrt(fitted.sigma2_next_), rel=0.02)
    assert kurtosis(r1) > 1.0  # Student-t: fat tails (normal would be ~0)
    pn = GARCH(dist="normal").fit(garch_returns()).simulate(100.0, 1, 400_000, np.random.default_rng(1))
    assert abs(kurtosis(np.log(pn[:, 1] / 100))) < 0.1


def test_volatility_clustering_in_simulation(returns):
    calm = GARCH().fit(np.concatenate([returns, np.full(5, 0.0)]))
    shocked = GARCH().fit(np.concatenate([returns, [0.0, 0.0, 0.0, 0.0, -0.15]]))
    assert shocked.sigma2_next_ > 3 * calm.sigma2_next_
    for m in (calm, shocked):  # bands mean-revert toward the long-run level over time
        p = m.simulate(100.0, 250, 20_000, np.random.default_rng(2))
        step_sd = np.diff(np.log(p), axis=1).std(axis=0)
        assert step_sd[-1] == pytest.approx(np.sqrt(m.long_run_variance), rel=0.15)


def test_drifts(returns):
    H, n = 20, 200_000
    hist = GARCH(drift="historical").fit(returns)
    lr = np.log(hist.simulate(100.0, H, n, np.random.default_rng(3))[:, -1] / 100)
    assert lr.mean() == pytest.approx(hist.mean_log_return_ * H, abs=4 * lr.std() / np.sqrt(n))

    zero = GARCH(drift="zero").fit(returns)
    ST = zero.simulate(100.0, H, n, np.random.default_rng(4))[:, -1]
    assert ST.mean() == pytest.approx(100.0, rel=0.003)

    rf = GARCH(drift="risk_free", risk_free_rate=0.05).fit(returns)
    ST = rf.simulate(100.0, H, n, np.random.default_rng(4))[:, -1]
    assert ST.mean() == pytest.approx(100.0 * np.exp(0.05 * H / 252), rel=0.003)


def _set_params(m, omega, alpha, beta, nu, gamma=0.0, last_var=None, last_eps=0.0):
    """Overwrite a fitted model's parameters and recompute the derived state."""
    m.omega_, m.alpha_, m.beta_, m.nu_, m.gamma_ = omega, alpha, beta, nu, gamma
    m.stationary_ = m.persistence < 0.999
    last_var = m.sample_sigma_**2 if last_var is None else last_var
    m.sigma2_next_ = m._next_var(last_eps, last_var)
    m.max_var_ = m.max_vol_multiple**2 * max(m.sample_sigma_**2, m.sigma2_next_)
    return m


def _uncapped(m, *args):
    cap = m.max_var_
    m.max_var_ = float("inf")
    try:
        return m.simulate(*args)
    finally:
        m.max_var_ = cap


def test_variance_cap_binds_on_boundary_fit():
    # persistence 1.0 with nu ~ 3.4: variance can explode on some paths
    r = np.random.default_rng(7).standard_normal(500) * 0.02
    m = _set_params(GARCH().fit(r), omega=1e-6, alpha=0.2, beta=0.8, nu=3.4)
    assert not m.stationary_ and np.isfinite(m.max_var_)
    capped = m.simulate(4.0, 60, 20_000, np.random.default_rng(8))
    assert m.cap_path_share_ > 0
    free = _uncapped(m, 4.0, 60, 20_000, np.random.default_rng(8))
    assert not np.array_equal(capped, free)  # the cap is actually exercised
    lc = np.log(capped[:, -1] / 4.0)
    assert np.all(np.isfinite(capped))
    assert lc.std() < np.log(free[:, -1] / 4.0).std()
    assert np.abs(np.diff(np.log(capped), axis=1)).max() < 60 * np.sqrt(m.max_var_)


def test_cap_applies_to_every_fit_and_scales_with_current_variance(fitted):
    assert fitted.stationary_
    k2 = fitted.max_vol_multiple**2
    assert fitted.max_var_ == pytest.approx(k2 * max(fitted.sample_sigma_**2, fitted.sigma2_next_))


def test_cap_keeps_post_crash_starting_volatility():
    # stationary GJR fit, last day -20%: day-one volatility is not truncated, and the tail is kept
    r = garch_returns(n=1500, omega=2e-6, alpha=0.04, gamma=0.12, beta=0.85, nu=6.0, seed=0)
    r[-1] = -0.20
    m = GARCH(asymmetric=True).fit(r)
    assert m.sigma2_next_ > (m.max_vol_multiple * m.sample_sigma_) ** 2  # a sample-vol-only cap would bind
    assert m.max_var_ == pytest.approx(m.max_vol_multiple**2 * m.sigma2_next_)
    a = m.simulate(100.0, 20, 5000, np.random.default_rng(2))
    b = _uncapped(m, 100.0, 20, 5000, np.random.default_rng(2))
    np.testing.assert_array_equal(a[:, 1], b[:, 1])  # first step identical
    qa, qb = np.quantile(np.log(a[:, -1] / 100), 0.01), np.quantile(np.log(b[:, -1] / 100), 0.01)
    assert qa == pytest.approx(qb, abs=0.02)


AMD = Path(__file__).parent / "data" / "amd_returns_2013_2017.csv"


@pytest.mark.parametrize("model,origin,window,seed_idx", [
    ("fhs", "2016-08-23", 500, 9190),     # paths reached 1.6e20 x S0 before the fix
    ("garch", "2017-08-07", 1000, 9430),  # paths reached 2.5e11 x S0 before the fix
])
def test_amd_2016_window_no_longer_explodes(model, origin, window, seed_idx):
    import pandas as pd

    from mcf.simulators import make_simulator

    r = pd.read_csv(AMD, parse_dates=["date"]).set_index("date")["log_return"].loc[:origin].iloc[-window:]
    assert len(r) == window and r.max() > 0.4  # the window contains AMD's +52% day (2016-04-22)
    m = make_simulator(model).fit(r.to_numpy())
    assert m.stationary_  # a stationary fit: the old rule left it uncapped
    S = m.simulate(1.0, 60, 2000, np.random.default_rng([42, seed_idx]))[:, -1]  # the backtest's draws
    assert np.all(np.isfinite(S))
    assert S.max() < 100  # no exploding paths
    assert np.quantile(S, 0.99) < 5


def test_rejects_nan_cap():
    with pytest.raises(ValueError):
        GARCH(max_vol_multiple=float("nan"))


def test_errors(returns):
    with pytest.raises(ValueError):
        GARCH(dist="skewt")
    with pytest.raises(ValueError):
        GARCH(max_vol_multiple=0.5)
    with pytest.raises(ValueError):
        GARCH(drift="momentum")
    with pytest.raises(RuntimeError):
        GARCH().simulate(100.0, 5, 5, np.random.default_rng(0))
    with pytest.raises(ValueError):
        GARCH().fit(returns[:20])
    with pytest.raises(TypeError):
        GARCH().fit(returns).simulate(100.0, 5, 5, 1)


def test_make_simulator():
    assert isinstance(make_simulator("gbm", drift="zero"), GBM)
    g = make_simulator("garch", drift="zero", asymmetric=True)
    assert isinstance(g, GARCH) and g.asymmetric and g.drift == "zero"
    with pytest.raises(ValueError):
        make_simulator("heston")


@pytest.mark.parametrize("dist", ["normal", "t"])
def test_common_random_numbers_with_gbm(returns, dist):
    # the same seed must give GBM and GARCH the same underlying draws
    gbm = GBM(drift="zero").fit(returns)
    garch = GARCH(drift="zero", dist=dist).fit(returns)
    a = np.log(gbm.simulate(100.0, 20, 4000, np.random.default_rng(5))[:, -1])
    b = np.log(garch.simulate(100.0, 20, 4000, np.random.default_rng(5))[:, -1])
    assert np.corrcoef(a, b)[0, 1] > 0.8


def test_t_shocks_are_unit_variance_student_t(fitted):
    from scipy.stats import kstest, t

    z = fitted._shocks(np.random.default_rng(0), 20_000, 3).ravel()
    assert z.var() == pytest.approx(1.0, rel=0.05)
    scale = np.sqrt((fitted.nu_ - 2) / fitted.nu_)
    assert kstest(z / scale, t(fitted.nu_).cdf).pvalue > 0.01


def test_make_simulator_rejects_and_forwards_options():
    with pytest.raises(TypeError):
        make_simulator("gbm", dist="t")
    assert make_simulator("gbm", periods_per_year=365).periods_per_year == 365
    assert make_simulator("garch", periods_per_year=365).periods_per_year == 365
