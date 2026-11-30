import numpy as np
import pytest
from scipy.stats import kurtosis

from mcf.simulators import GBM, MertonJump, make_simulator

TRUE = dict(sigma=0.015, lam=0.02, mu_j=-0.10, s_j=0.03, mean=0.0004)


def merton_returns(n=6000, sigma=0.015, lam=0.02, mu_j=-0.10, s_j=0.03, mean=0.0004, seed=0):
    rng = np.random.default_rng(seed)
    N = rng.poisson(lam, n)
    return mean + sigma * rng.standard_normal(n) + N * mu_j + np.sqrt(N) * s_j * rng.standard_normal(n)


@pytest.fixture(scope="module")
def returns():
    return merton_returns()


def test_recovers_parameters(returns):
    m = MertonJump().fit(returns)
    assert m.sigma_d_ == pytest.approx(TRUE["sigma"], rel=0.05)
    assert m.lambda_ == pytest.approx(TRUE["lam"], rel=0.2)
    assert m.mu_j_ == pytest.approx(TRUE["mu_j"], abs=0.015)
    # ordinary days beyond 3 sigma (~0.27%) are counted as jumps and widen s_J: biased up
    assert TRUE["s_j"] <= m.s_j_ <= TRUE["s_j"] + 0.025
    assert np.all(np.abs(returns[m.is_jump_] - returns.mean()) > 0.03)


def test_no_jumps_in_gaussian_data():
    r = np.random.default_rng(1).standard_normal(5000) * 0.02
    m = MertonJump().fit(r)
    assert m.lambda_ < 0.005  # only the ~0.27% of normal days beyond 3 sigma
    assert m.sigma_d_ == pytest.approx(0.02, rel=0.03)


def test_simulated_moments_match_model(returns):
    m = MertonJump().fit(returns)
    p = m.simulate(1.0, 1, 400_000, np.random.default_rng(2))
    step = np.log(p[:, 1])
    var = m.sigma_d_**2 + m.lambda_ * (m.mu_j_**2 + m.s_j_**2)
    assert step.var() == pytest.approx(var, rel=0.03)
    assert step.mean() == pytest.approx(returns.mean(), abs=2e-4)  # historical drift
    assert kurtosis(step) > 3
    assert m.annual_volatility == pytest.approx(np.sqrt(var * 252))


def test_zero_and_risk_free_drift_are_martingales(returns):
    H, n = 20, 200_000
    ST = MertonJump(drift="zero").fit(returns).simulate(100.0, H, n, np.random.default_rng(3))[:, -1]
    assert ST.mean() == pytest.approx(100.0, rel=0.003)
    rf = MertonJump(drift="risk_free", risk_free_rate=0.05).fit(returns)
    ST = rf.simulate(100.0, H, n, np.random.default_rng(3))[:, -1]
    assert ST.mean() == pytest.approx(100 * np.exp(0.05 * H / 252), rel=0.003)


def test_contract_reproducible_and_common_random_numbers(returns):
    m = MertonJump().fit(returns[:500])
    a = m.simulate(100.0, 20, 2000, np.random.default_rng(4))
    np.testing.assert_array_equal(a, m.simulate(100.0, 20, 2000, np.random.default_rng(4)))
    assert a.shape == (2000, 21) and np.all(a[:, 0] == 100.0)
    g = GBM().fit(returns[:500]).simulate(100.0, 20, 2000, np.random.default_rng(4))
    assert np.corrcoef(np.log(a[:, -1]), np.log(g[:, -1]))[0, 1] > 0.6


def test_registry_and_errors(returns):
    assert make_simulator("jump", drift="zero", threshold=4).threshold == 4
    with pytest.raises(RuntimeError):
        MertonJump().simulate(1.0, 5, 10, np.random.default_rng(0))
    with pytest.raises(ValueError):
        MertonJump().fit(returns[:20])
    with pytest.raises(ValueError):
        MertonJump(threshold=0)
