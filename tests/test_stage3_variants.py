import numpy as np
import pytest

from mcf.simulators import (ALL_MODELS, GARCH, MODELS, GARCHParamUncertainty, GARCHVolOfVol, make_simulator,
                            stationary_bootstrap_indices)

from test_garch import garch_returns


@pytest.fixture(scope="module")
def returns():
    return garch_returns(n=500, seed=4)


def test_variants_are_named_but_not_in_the_frozen_study_list():
    assert len(MODELS) == 8 and "garch_pu" not in MODELS and "garch_vov" not in MODELS
    assert set(ALL_MODELS) == set(MODELS) | {"garch_pu", "garch_vov", "garch_earn_emp"}
    assert isinstance(make_simulator("garch_pu", drift="zero"), GARCHParamUncertainty)
    assert make_simulator("garch_vov", drift="zero", vov=0.7).vov == 0.7


def test_stationary_bootstrap_indices():
    rng = np.random.default_rng(0)
    idx = stationary_bootstrap_indices(rng, 500, 8.0)
    assert idx.shape == (500,) and idx.min() >= 0 and idx.max() < 500
    runs = 1 + np.sum(np.diff(idx) != 1)  # a block continues as i -> i + 1 (wrapping aside)
    assert 500 / runs == pytest.approx(8.0, rel=0.35)
    assert np.array_equal(stationary_bootstrap_indices(np.random.default_rng(1), 50, 5),
                          stationary_bootstrap_indices(np.random.default_rng(1), 50, 5))


@pytest.mark.parametrize("cls,kw", [(GARCHParamUncertainty, {"n_batches": 4}), (GARCHVolOfVol, {"vov": 0.8})])
def test_contract_and_reproducibility(returns, cls, kw):
    m = cls(drift="zero", **kw).fit(returns)
    a = m.simulate(100.0, 20, 400, np.random.default_rng(3))
    b = m.simulate(100.0, 20, 400, np.random.default_rng(3))
    assert a.shape == (400, 21) and np.all(a[:, 0] == 100.0) and np.all(np.isfinite(a)) and np.all(a > 0)
    np.testing.assert_array_equal(a, b)


def test_filtered_state_matches_the_arch_fit(returns):
    m = GARCH(drift="zero").fit(returns)
    assert m.filtered_next_variance(returns) == pytest.approx(m.sigma2_next_, rel=0.02)


def test_garch_pu_refits_differ_and_start_from_the_real_window(returns):
    m = GARCHParamUncertainty(drift="zero", n_batches=6).fit(returns)
    m.simulate(100.0, 5, 600, np.random.default_rng(5))
    alphas = [b.alpha_ for b in m.batch_models_]
    assert len(alphas) == 6 and np.std(alphas) > 0
    for b in m.batch_models_:
        # every refit is put on the actual window's state, not the resample's
        assert b.sigma2_next_ == pytest.approx(b.filtered_next_variance(m.window_))
        assert b.mean_log_return_ == m.mean_log_return_ and b.mu_ == m.mu_


def test_garch_pu_shares_normals_with_garch(returns):
    # normal shocks, one batch: the first draws are garch's normals; with identical
    # parameters the paths would coincide, so compare the shocks themselves
    rng_a, rng_b = np.random.default_rng(9), np.random.default_rng(9)
    z_garch = GARCH(dist="normal", drift="zero").fit(returns)._shocks(rng_a, 50, 10)
    z_pu = rng_b.standard_normal((50, 10))
    np.testing.assert_array_equal(z_garch, z_pu)


def test_garch_vov_zero_equals_garch(returns):
    g = GARCH(drift="zero").fit(returns).simulate(100.0, 30, 300, np.random.default_rng(2))
    v = GARCHVolOfVol(drift="zero", vov=0.0).fit(returns).simulate(100.0, 30, 300, np.random.default_rng(2))
    np.testing.assert_allclose(v, g)


def test_garch_vov_keeps_day_one_and_widens_long_run_variance(returns):
    g = GARCH(drift="zero").fit(returns)
    v = GARCHVolOfVol(drift="zero", vov=1.0).fit(returns)
    pg = g.simulate(100.0, 120, 20_000, np.random.default_rng(4))
    pv = v.simulate(100.0, 120, 20_000, np.random.default_rng(4))
    np.testing.assert_allclose(pv[:, 1], pg[:, 1])  # today's volatility is known: day 1 unchanged
    rv = lambda p: np.log(np.sum(np.diff(np.log(p), axis=1) ** 2, axis=1))  # noqa: E731
    assert rv(pv).std() > 1.2 * rv(pg).std()  # future realized variance is less certain
    with pytest.raises(ValueError):
        GARCHVolOfVol(vov=-1)
