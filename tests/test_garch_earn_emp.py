import numpy as np
import pandas as pd
import pytest

from mcf.simulators import GARCHEarn, GARCHEarnEmpirical, make_simulator

from test_garch import garch_returns

N = 1600
DAYS = pd.bdate_range("2015-01-02", periods=N + 1)


@pytest.fixture(scope="module")
def setup():
    r = garch_returns(n=N, seed=21)
    earn_idx = np.arange(40, N, 63)  # a report every quarter
    rng = np.random.default_rng(5)
    r = r.copy()
    r[earn_idx] += rng.choice([-1, 1], earn_idx.size) * rng.uniform(0.05, 0.15, earn_idx.size)
    hist = pd.Series(r, index=DAYS[1:])  # return i ends at close DAYS[i + 1]
    return hist, hist.index[earn_idx]


def model(hist, earn, **kw):
    return GARCHEarnEmpirical(drift="zero", earnings_days=earn, trading_days=DAYS, history=hist, **kw)


def window(hist, origin_pos, w=400):
    return hist.iloc[origin_pos - w + 1:origin_pos + 1]


def test_no_look_ahead(setup):
    hist, earn = setup
    o = 1000
    w = window(hist, o)
    origin = w.index[-1]
    a = model(hist, earn).fit(w)
    # rewrite every return after the origin, including all later earnings-day moves
    future = hist.copy()
    future.iloc[o + 1:] = np.random.default_rng(1).normal(0, 0.2, N - o - 1)
    b = model(future, earn).fit(w)
    assert a.event_days_used_.max() <= origin
    np.testing.assert_array_equal(a.event_moves_, b.event_moves_)
    np.testing.assert_array_equal(a.event_z_, b.event_z_)
    pa = a.simulate(100.0, 60, 500, np.random.default_rng(3))
    pb = b.simulate(100.0, 60, 500, np.random.default_rng(3))
    np.testing.assert_array_equal(pa, pb)


def test_origin_day_report_is_known(setup):
    hist, earn = setup
    o = int(np.flatnonzero(hist.index == earn[10])[0])  # the origin is an earnings reaction day
    m = model(hist, earn).fit(window(hist, o))
    assert m.event_days_used_[-1] == hist.index[o]  # its close is known at the origin


def test_uses_events_from_before_the_window(setup):
    hist, earn = setup
    o = 1400
    w = window(hist, o, w=300)
    m = model(hist, earn).fit(w)
    in_window = int(w.index.isin(earn).sum())
    assert m.n_past_events > 2 * in_window
    assert m.n_past_events == int(((earn <= w.index[-1]) & (earn >= hist.index[60])).sum())


def _event_step(m, H):
    steps = m.event_steps(H)
    assert steps.size >= 1
    return int(steps[0])


def test_raw_moves_are_past_moves(setup):
    hist, earn = setup
    o = int(np.flatnonzero(hist.index == earn[15])[0]) + 40  # next report about 23 days ahead
    m = model(hist, earn, scale="raw").fit(window(hist, o))
    k = _event_step(m, 60)
    p = m.simulate(100.0, 60, 3000, np.random.default_rng(2))
    inc = np.log(p[:, k + 1] / p[:, k])
    c = -np.log(np.mean(np.exp(m.event_moves_)))  # zero drift constant for raw draws
    moves = inc - c
    dist = np.min(np.abs(moves[:, None] - m.event_moves_[None, :]), axis=1)
    assert dist.max() < 1e-12  # every event-day move is one of the past moves
    assert len(np.unique(np.round(moves, 12))) > 0.5 * m.n_past_events


def test_vol_moves_scale_with_current_volatility(setup):
    hist, earn = setup
    o = int(np.flatnonzero(hist.index == earn[15])[0]) + 62  # next report is the first future day
    m = model(hist, earn, scale="vol").fit(window(hist, o))
    assert _event_step(m, 5) == 0
    p = m.simulate(100.0, 5, 3000, np.random.default_rng(2))
    sd = np.sqrt(m.sigma2_next_)
    c = -np.log(np.mean(np.exp(m.event_z_ * sd)))
    u = (np.log(p[:, 1] / 100.0) - c) / sd
    assert np.min(np.abs(u[:, None] - m.event_z_[None, :]), axis=1).max() < 1e-9


def test_zero_drift_is_a_martingale_across_an_event(setup):
    hist, earn = setup
    o = int(np.flatnonzero(hist.index == earn[15])[0]) + 40
    for scale in ("raw", "vol"):
        m = model(hist, earn, scale=scale).fit(window(hist, o))
        ST = m.simulate(100.0, 30, 200_000, np.random.default_rng(8))[:, -1]
        assert ST.mean() == pytest.approx(100.0, abs=4 * ST.std() / np.sqrt(ST.size))


def test_falls_back_to_garch_earn_with_too_few_events(setup):
    hist, earn = setup
    o = 300  # only a few reports with 60 days of history before them
    w = window(hist, o, w=250)
    m = model(hist, earn, min_events=50).fit(w)
    assert not m.empirical_
    g = GARCHEarn(drift="zero", earnings_days=earn, trading_days=DAYS).fit(w)
    np.testing.assert_array_equal(m.simulate(100.0, 60, 300, np.random.default_rng(4)),
                                  g.simulate(100.0, 60, 300, np.random.default_rng(4)))


def test_no_event_in_horizon_equals_garch(setup):
    from mcf.simulators import GARCH

    hist, earn = setup
    o = int(np.flatnonzero(hist.index == earn[15])[0]) + 2  # next report ~60 days ahead
    w = window(hist, o)
    m = model(hist, earn).fit(w)
    assert m.event_steps(5).size == 0
    np.testing.assert_array_equal(m.simulate(100.0, 5, 200, np.random.default_rng(6)),
                                  GARCH(drift="zero").fit(w).simulate(100.0, 5, 200, np.random.default_rng(6)))


def test_factory_and_errors(setup):
    hist, earn = setup
    assert isinstance(make_simulator("garch_earn_emp", drift="zero", earnings_days=earn, trading_days=DAYS,
                                     history=hist, scale="raw"), GARCHEarnEmpirical)
    with pytest.raises(ValueError):
        GARCHEarnEmpirical(scale="weird")
    with pytest.raises(ValueError):
        GARCHEarnEmpirical(history=np.zeros(10))
