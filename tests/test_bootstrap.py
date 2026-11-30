import numpy as np
import pytest
from scipy.stats import kurtosis, ks_2samp

from mcf.simulators import GBM, Bootstrap, make_simulator


@pytest.fixture(scope="module")
def returns():
    # fat-tailed, skewed daily returns with a known mean
    rng = np.random.default_rng(0)
    r = 0.02 * rng.standard_t(4, 500) / np.sqrt(2) + 0.001
    r[::50] -= 0.05  # occasional drops: negative skew
    return r


def test_contract_and_reproducibility(returns):
    for block in (False, True):
        m = Bootstrap(block=block).fit(returns)
        a = m.simulate(100.0, 20, 300, np.random.default_rng(1))
        b = m.simulate(100.0, 20, 300, np.random.default_rng(1))
        assert a.shape == (300, 21) and np.all(a[:, 0] == 100.0)
        np.testing.assert_array_equal(a, b)


def test_iid_steps_are_window_returns_drawn_uniformly(returns):
    m = Bootstrap().fit(returns)
    p = m.simulate(1.0, 50, 4000, np.random.default_rng(2))
    steps = np.diff(np.log(p), axis=1).ravel()
    assert np.isin(np.round(steps, 12), np.round(returns, 12)).all()  # only window values appear
    # every window return is equally likely: counts are uniform
    counts = np.unique(np.round(steps, 12), return_counts=True)[1]
    assert counts.size == np.unique(returns).size
    assert counts.std() / counts.mean() < 0.1
    assert ks_2samp(steps, returns).pvalue > 0.01
    assert kurtosis(steps) > 1  # keeps the window's fat tails, unlike GBM


def test_block_bootstrap_keeps_consecutive_runs(returns):
    m = Bootstrap(block=True, block_size=10).fit(returns)
    p = m.simulate(1.0, 60, 2000, np.random.default_rng(3))
    steps = np.diff(np.log(p), axis=1)
    pos = {round(v, 12): i for i, v in enumerate(returns)}
    idx = np.vectorize(lambda v: pos[round(v, 12)])(steps)
    cont = (idx[:, 1:] == (idx[:, :-1] + 1) % len(returns)).mean()
    assert cont == pytest.approx(1 - 1 / 10, abs=0.02)  # geometric blocks of mean 10
    assert Bootstrap(block=True).fit(returns).block_size_ == round(500 ** (1 / 3))


def test_block_bootstrap_keeps_volatility_clustering():
    # returns whose volatility switches regime every 50 days
    rng = np.random.default_rng(4)
    vol = np.repeat(np.tile([0.005, 0.04], 5), 50)
    r = vol * rng.standard_normal(500)

    def abs_acf1(model):
        p = model.fit(r).simulate(1.0, 60, 3000, np.random.default_rng(5))
        a = np.abs(np.diff(np.log(p), axis=1))
        a = a - a.mean(axis=1, keepdims=True)
        return float((a[:, 1:] * a[:, :-1]).mean() / (a * a).mean())

    assert abs_acf1(Bootstrap(block=True, block_size=20)) > 0.2
    assert abs(abs_acf1(Bootstrap(block=False))) < 0.05


@pytest.mark.parametrize("block", [False, True])
def test_drifts(returns, block):
    H, n = 20, 40_000
    hist = Bootstrap(block=block).fit(returns).simulate(100.0, H, n, np.random.default_rng(6))
    assert np.log(hist[:, -1] / 100).mean() == pytest.approx(H * returns.mean(), abs=0.004)
    zero = Bootstrap(drift="zero", block=block).fit(returns).simulate(100.0, H, n, np.random.default_rng(6))
    assert zero[:, -1].mean() == pytest.approx(100.0, rel=0.004)
    rf = Bootstrap(drift="risk_free", risk_free_rate=0.05, block=block).fit(returns)
    ST = rf.simulate(100.0, H, n, np.random.default_rng(6))[:, -1]
    assert ST.mean() == pytest.approx(100 * np.exp(0.05 * H / 252), rel=0.004)


def test_iid_bootstrap_shares_random_numbers_with_gbm(returns):
    a = GBM().fit(returns).simulate(100.0, 20, 3000, np.random.default_rng(7))[:, -1]
    b = Bootstrap().fit(returns).simulate(100.0, 20, 3000, np.random.default_rng(7))[:, -1]
    assert np.corrcoef(np.log(a), np.log(b))[0, 1] > 0.8


def test_fit_uses_only_given_returns_and_errors(returns):
    m = Bootstrap().fit(returns)
    assert m.n_obs_ == 500 and set(np.round(m.returns_, 12)) == set(np.round(returns, 12))
    with pytest.raises(RuntimeError):
        Bootstrap().simulate(1.0, 5, 10, np.random.default_rng(0))
    with pytest.raises(ValueError):
        Bootstrap().fit(returns[:10])
    with pytest.raises(ValueError):
        Bootstrap(block_size=0.5)
    with pytest.raises(ValueError):
        Bootstrap(drift="up")


def test_make_simulator_names():
    assert not make_simulator("bootstrap").block
    m = make_simulator("block_bootstrap", drift="zero", block_size=5)
    assert m.block and m.block_size == 5 and m.drift == "zero"
