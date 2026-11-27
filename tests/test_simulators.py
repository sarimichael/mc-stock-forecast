import numpy as np
import pytest

from mcf.simulators import GBM

SIGMA = 0.02
MEAN = 0.001


@pytest.fixture
def returns():
    rng = np.random.default_rng(123)
    r = rng.standard_normal(5000)
    r = (r - r.mean()) / r.std(ddof=1)  # exact sample moments
    return MEAN + SIGMA * r


@pytest.mark.parametrize("drift", ["historical", "zero", "risk_free"])
def test_shape_and_initial_column(returns, drift):
    m = GBM(drift=drift).fit(returns)
    paths = m.simulate(100.0, 20, 500, np.random.default_rng(0))
    assert paths.shape == (500, 21)
    assert np.all(paths[:, 0] == 100.0)
    assert np.all(paths > 0)


def test_fit_moments(returns):
    m = GBM().fit(returns)
    assert m.sigma_ == pytest.approx(SIGMA)
    assert m.mean_log_return_ == pytest.approx(MEAN)
    assert m.n_obs_ == 5000


def test_reproducible_with_same_seed(returns):
    m = GBM().fit(returns)
    a = m.simulate(50.0, 10, 100, np.random.default_rng(7))
    b = m.simulate(50.0, 10, 100, np.random.default_rng(7))
    c = m.simulate(50.0, 10, 100, np.random.default_rng(8))
    np.testing.assert_array_equal(a, b)
    assert not np.array_equal(a, c)


def test_historical_drift_matches_mean_log_return(returns):
    m = GBM(drift="historical").fit(returns)
    assert m.log_drift_ == pytest.approx(MEAN)
    H, n = 20, 200_000
    logret = np.log(m.simulate(100.0, H, n, np.random.default_rng(1))[:, -1] / 100.0)
    se = SIGMA * np.sqrt(H / n)
    assert logret.mean() == pytest.approx(MEAN * H, abs=4 * se)
    assert logret.std() == pytest.approx(SIGMA * np.sqrt(H), rel=0.01)


def test_zero_drift_is_martingale(returns):
    m = GBM(drift="zero").fit(returns)
    assert m.mu_ == 0.0
    assert m.log_drift_ == pytest.approx(-0.5 * SIGMA**2)
    ST = m.simulate(100.0, 20, 200_000, np.random.default_rng(2))[:, -1]
    se = ST.std() / np.sqrt(ST.size)
    assert ST.mean() == pytest.approx(100.0, abs=4 * se)


def test_risk_free_drift_grows_at_rate(returns):
    r, H = 0.05, 60
    m = GBM(drift="risk_free", risk_free_rate=r).fit(returns)
    assert m.mu_ == pytest.approx(r / 252)
    assert m.annual_drift == pytest.approx(r)
    ST = m.simulate(100.0, H, 200_000, np.random.default_rng(3))[:, -1]
    se = ST.std() / np.sqrt(ST.size)
    assert ST.mean() == pytest.approx(100.0 * np.exp(r * H / 252), abs=4 * se)


def test_drift_choice_does_not_change_volatility(returns):
    sig = {d: GBM(drift=d).fit(returns).sigma_ for d in ("historical", "zero", "risk_free")}
    assert len(set(sig.values())) == 1


def test_fit_ignores_nan(returns):
    r = np.concatenate([[np.nan], returns])
    assert GBM().fit(r).n_obs_ == returns.size


def test_errors(returns):
    with pytest.raises(ValueError):
        GBM(drift="momentum")
    with pytest.raises(RuntimeError):
        GBM().simulate(100.0, 5, 5, np.random.default_rng(0))
    with pytest.raises(ValueError):
        GBM().fit([0.01])
    m = GBM().fit(returns)
    with pytest.raises(TypeError):
        m.simulate(100.0, 5, 5, 42)
    with pytest.raises(ValueError):
        m.simulate(-1.0, 5, 5, np.random.default_rng(0))
    with pytest.raises(ValueError):
        m.simulate(100.0, 0, 5, np.random.default_rng(0))
