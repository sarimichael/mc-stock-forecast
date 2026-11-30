import numpy as np
import pandas as pd
import pytest

from mcf.backtest import run_backtest
from mcf.simulators import GARCH, GARCHEarn, make_simulator

JUMP = 0.08  # true earnings-day jump sd


def earnings_series(n=3000, jump=JUMP, every=63, first=30, seed=0, omega=4e-6, alpha=0.06, beta=0.90, nu=6.0):
    """GARCH-t returns plus N(0, jump^2) on every ``every``-th day; dated, with the event days."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2010-01-04", periods=n)
    events = days[first::every]
    z = rng.standard_t(nu, n) * np.sqrt((nu - 2) / nu)
    s2 = omega / (1 - alpha - beta)
    r = np.empty(n)
    on = days.isin(events)
    for t in range(n):
        eps = np.sqrt(s2) * z[t]
        r[t] = 0.0003 + eps + (jump * rng.standard_normal() if on[t] else 0.0)
        s2 = omega + alpha * eps**2 + beta * s2  # the jump does not feed the variance
    return pd.Series(r, index=days), events


@pytest.fixture(scope="module")
def series():
    return earnings_series()


def test_recovers_jump_size(series):
    r, ev = series
    m = GARCHEarn(earnings_days=ev, trading_days=r.index).fit(r)
    assert m.n_events_ == len(ev)
    assert m.jump_vol == pytest.approx(JUMP, rel=0.25)
    none = GARCHEarn(earnings_days=ev, trading_days=r.index).fit(earnings_series(jump=0.0)[0])
    assert none.jump_vol < 0.02  # no earnings effect: (near) zero jump


def test_jump_added_only_on_event_steps(series):
    r, ev = series
    origin = ev[-3] - pd.Timedelta(days=7)  # an origin a few days before an event
    w = r.loc[:origin].iloc[-500:]
    m = GARCHEarn(earnings_days=ev, trading_days=r.index).fit(w)
    g = GARCH().fit(w)
    steps = m.event_steps(20)
    assert steps.size == 1 and m.future_days(20)[steps[0]] == ev[-3]
    a = np.log(m.simulate(1.0, 20, 50_000, np.random.default_rng(1)))
    b = np.log(g.simulate(1.0, 20, 50_000, np.random.default_rng(1)))
    k = steps[0]
    np.testing.assert_allclose(a[:, :k + 1], b[:, :k + 1])  # identical (shared draws) before the event
    da, db = a[:, k + 1] - a[:, k], b[:, k + 1] - b[:, k]
    assert da.var() == pytest.approx(db.var() + m.jump_var_, rel=0.05)  # event day carries the jump
    assert np.allclose(np.diff(a[:, k + 1:], axis=1) - np.diff(b[:, k + 1:], axis=1), 0)  # jump is one-off


def test_zero_drift_martingale_with_jump(series):
    r, ev = series
    w = r.loc[:ev[-3] - pd.Timedelta(days=7)].iloc[-500:]
    m = GARCHEarn(drift="zero", earnings_days=ev, trading_days=r.index).fit(w)
    assert m.event_steps(20).size == 1
    ST = m.simulate(100.0, 20, 200_000, np.random.default_rng(2))[:, -1]
    assert ST.mean() == pytest.approx(100.0, rel=0.004)


def test_without_earnings_it_is_garch(series):
    r, _ = series
    w = r.iloc[-500:]
    a = GARCHEarn().fit(w).simulate(1.0, 20, 1000, np.random.default_rng(3))
    b = GARCH().fit(w).simulate(1.0, 20, 1000, np.random.default_rng(3))
    np.testing.assert_array_equal(a, b)


def test_jump_estimate_uses_only_events_before_the_origin(series):
    r, ev = series
    origin = ev[20] + pd.Timedelta(days=3)
    w = r.loc[:origin].iloc[-500:]
    m = GARCHEarn(earnings_days=ev, trading_days=r.index).fit(w)
    assert (m.event_dates_ <= origin).all()
    assert m.n_events_ == ((ev >= w.index[0]) & (ev <= origin)).sum()
    # changing every earnings move after the origin (and all later returns) changes nothing
    future = r.copy()
    future[future.index > origin] *= 5.0
    m2 = GARCHEarn(earnings_days=ev, trading_days=r.index).fit(future.loc[:origin].iloc[-500:])
    assert m2.jump_var_ == m.jump_var_


def test_event_on_origin_day_is_history_not_a_future_jump(series):
    r, ev = series
    w = r.loc[:ev[10]].iloc[-500:]  # the origin's own close is an earnings reaction
    m = GARCHEarn(earnings_days=ev, trading_days=r.index).fit(w)
    assert ev[10] in m.event_dates_
    assert 0 not in m.event_steps(5)  # step 0 is the day after the origin
    assert m.event_steps(5).size == 0


def test_backtest_no_look_ahead(series):
    r, ev = series
    prices = pd.Series(100 * np.exp(np.cumsum(r.to_numpy())), index=r.index)
    cut = 1500
    changed = prices.copy()
    changed.iloc[cut + 1:] *= np.exp(np.random.default_rng(4).normal(0, 0.2, len(prices) - cut - 1))
    models = {"ge": lambda: GARCHEarn(earnings_days=ev, trading_days=prices.index)}
    kw = dict(models=models, horizons=(5, 20), window=500, step=100, n_paths=200, seed=1)
    a, b = run_backtest(prices, **kw), run_backtest(changed, **kw)
    cols = ["origin", "horizon", "S0", "p5", "p50", "p95", "var"]
    pa = a[a.origin_idx <= cut][cols].reset_index(drop=True)
    pb = b[b.origin_idx <= cut][cols].reset_index(drop=True)
    assert len(pa) > 5
    pd.testing.assert_frame_equal(pa, pb)


def test_future_days_extend_past_the_calendar(series):
    r, ev = series
    m = GARCHEarn(earnings_days=ev.append(pd.DatetimeIndex(["2030-01-08"])), trading_days=r.index).fit(r.iloc[-500:])
    d = m.future_days(10)
    assert len(d) == 10 and d[0] > r.index[-1] and (d.dayofweek < 5).all()


def test_needs_dated_returns_and_registry(series):
    r, ev = series
    with pytest.raises(ValueError, match="DatetimeIndex"):
        GARCHEarn(earnings_days=ev).fit(r.to_numpy())
    m = make_simulator("garch_earn", drift="zero", earnings_days=ev, trading_days=r.index)
    assert isinstance(m, GARCHEarn) and m.dist == "t"
