import numpy as np
import pytest
from scipy.stats import kurtosis

from mcf.simulators import GBM, GBMT, make_simulator


def t_returns(nu, n=4000, sigma=0.02, mean=0.0005, seed=0):
    rng = np.random.default_rng(seed)
    return mean + sigma * rng.standard_t(nu, n) * np.sqrt((nu - 2) / nu)


@pytest.mark.parametrize("nu", [3.5, 5.0, 8.0])
def test_recovers_degrees_of_freedom(nu):
    m = GBMT().fit(t_returns(nu))
    assert m.nu_ == pytest.approx(nu, rel=0.3)


def test_normal_data_gives_large_nu():
    r = np.random.default_rng(1).standard_normal(4000) * 0.02
    assert GBMT().fit(r).nu_ > 30


def test_scaled_to_sample_variance_and_fat_tailed():
    r = t_returns(4.0, n=500, seed=2)
    m = GBMT().fit(r)
    assert m.sigma_ == pytest.approx(r.std(ddof=1))
    p = m.simulate(100.0, 1, 200_000, np.random.default_rng(3))
    step = np.log(p[:, 1] / 100)
    assert step.std() == pytest.approx(r.std(ddof=1), rel=0.03)
    assert step.mean() == pytest.approx(r.mean(), abs=3e-4)  # historical log drift
    assert kurtosis(step) > 2  # fat tails, unlike GBM


def test_tails_wider_than_gbm_at_same_variance():
    r = t_returns(3.5, n=500, seed=4)
    t = np.log(GBMT().fit(r).simulate(1.0, 1, 200_000, np.random.default_rng(5))[:, 1])
    g = np.log(GBM().fit(r).simulate(1.0, 1, 200_000, np.random.default_rng(5))[:, 1])
    assert np.quantile(t, 0.001) < np.quantile(g, 0.001)
    assert np.quantile(np.abs(t), 0.5) < np.quantile(np.abs(g), 0.5)  # more mass near the centre


def test_zero_and_risk_free_drift():
    r = t_returns(5.0, n=500, seed=6)
    H, n = 20, 100_000
    ST = GBMT(drift="zero").fit(r).simulate(100.0, H, n, np.random.default_rng(7))[:, -1]
    assert ST.mean() == pytest.approx(100.0, rel=0.003)
    ST = GBMT(drift="risk_free", risk_free_rate=0.05).fit(r).simulate(100.0, H, n, np.random.default_rng(7))[:, -1]
    assert ST.mean() == pytest.approx(100 * np.exp(0.05 * H / 252), rel=0.003)


def test_shares_random_numbers_with_gbm_and_reproducible():
    r = t_returns(5.0, n=500, seed=8)
    m = GBMT().fit(r)
    a = m.simulate(100.0, 20, 3000, np.random.default_rng(9))
    np.testing.assert_array_equal(a, m.simulate(100.0, 20, 3000, np.random.default_rng(9)))
    g = GBM().fit(r).simulate(100.0, 20, 3000, np.random.default_rng(9))
    assert np.corrcoef(np.log(a[:, -1]), np.log(g[:, -1]))[0, 1] > 0.8
    assert a.shape == (3000, 21) and np.all(a[:, 0] == 100.0)


def test_registry_and_errors():
    assert isinstance(make_simulator("gbm_t", drift="zero"), GBMT)
    with pytest.raises(RuntimeError):
        GBMT().simulate(1.0, 5, 10, np.random.default_rng(0))
