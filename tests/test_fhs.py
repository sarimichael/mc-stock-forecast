import numpy as np
import pytest
from scipy.stats import skew

from mcf.simulators import FHS, GARCH, make_simulator


def garch_returns(n=3000, omega=4e-6, alpha=0.08, beta=0.90, mean=0.0005, seed=0, innov="t"):
    """GARCH(1,1) returns; innov "t" (nu=6) or "skew" (negatively skewed, unit variance)."""
    rng = np.random.default_rng(seed)
    if innov == "t":
        z = rng.standard_t(6, n) * np.sqrt(4 / 6)
    else:
        e = rng.chisquare(4, n)
        z = -(e - 4) / np.sqrt(8)  # mean 0, var 1, skew -sqrt(2)
    s2 = omega / (1 - alpha - beta)
    r = np.empty(n)
    for t in range(n):
        eps = np.sqrt(s2) * z[t]
        r[t] = mean + eps
        s2 = omega + alpha * eps**2 + beta * s2
    return r


@pytest.fixture(scope="module")
def returns():
    return garch_returns()


@pytest.fixture(scope="module")
def fitted(returns):
    return FHS().fit(returns)


def test_residuals_are_standardized_and_vol_matches_garch(fitted, returns):
    z = fitted.residuals_
    assert z.size == returns.size
    assert z.mean() == pytest.approx(0, abs=1e-12) and z.std() == pytest.approx(1, abs=1e-12)
    g = GARCH().fit(returns)
    assert fitted.sigma2_next_ == pytest.approx(g.sigma2_next_)
    assert fitted.persistence == pytest.approx(g.persistence)


def test_first_step_shocks_are_window_residuals(fitted):
    p = fitted.simulate(1.0, 1, 5000, np.random.default_rng(1))
    z = (np.log(p[:, 1]) - fitted.mean_log_return_) / np.sqrt(fitted.sigma2_next_)
    assert np.isin(np.round(z, 9), np.round(fitted.residuals_, 9)).all()


def test_variance_term_structure_matches_garch(fitted, returns):
    n, H = 40_000, 40
    a = np.diff(np.log(fitted.simulate(1.0, H, n, np.random.default_rng(2))), axis=1).var(axis=0)
    g = GARCH().fit(returns)
    b = np.diff(np.log(g.simulate(1.0, H, n, np.random.default_rng(2))), axis=1).var(axis=0)
    np.testing.assert_allclose(a, b, rtol=0.06)


def test_keeps_empirical_skew_that_garch_t_cannot():
    r = garch_returns(innov="skew", seed=3)
    f = FHS().fit(r)
    one = np.log(f.simulate(1.0, 1, 100_000, np.random.default_rng(4))[:, 1])
    assert skew(one) == pytest.approx(skew(f.residuals_), abs=0.1)
    assert skew(one) < -0.8
    g = np.log(GARCH().fit(r).simulate(1.0, 1, 100_000, np.random.default_rng(4))[:, 1])
    assert abs(skew(g)) < 0.3  # symmetric t shocks


def test_drifts_and_reproducibility(returns):
    H, n = 20, 100_000
    z = FHS(drift="zero").fit(returns)
    a = z.simulate(100.0, H, n, np.random.default_rng(5))
    assert a[:, -1].mean() == pytest.approx(100.0, rel=0.004)
    b = z.simulate(100.0, H, 500, np.random.default_rng(6))
    np.testing.assert_array_equal(b, z.simulate(100.0, H, 500, np.random.default_rng(6)))
    assert b.shape == (500, H + 1) and np.all(b[:, 0] == 100.0)


def test_shares_random_numbers_with_garch(returns):
    f = FHS().fit(returns).simulate(100.0, 20, 3000, np.random.default_rng(7))[:, -1]
    g = GARCH().fit(returns).simulate(100.0, 20, 3000, np.random.default_rng(7))[:, -1]
    assert np.corrcoef(np.log(f), np.log(g))[0, 1] > 0.8


def test_cap_rule_and_registry(fitted):
    assert fitted.stationary_ and np.isfinite(fitted.max_var_)
    m = make_simulator("fhs", drift="zero", asymmetric=True)
    assert isinstance(m, FHS) and m.asymmetric
