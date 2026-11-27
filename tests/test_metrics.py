import numpy as np
import pytest

from mcf.metrics import percentile_bands, prob_above, value_at_risk


def test_percentile_bands_shape_and_order():
    rng = np.random.default_rng(0)
    paths = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, (2000, 11)), axis=1))
    paths[:, 0] = 100
    b = percentile_bands(paths)
    assert list(b.columns) == ["p5", "p25", "p50", "p75", "p95"]
    assert len(b) == 11
    assert np.allclose(b.iloc[0], 100)
    assert (b.diff(axis=1).iloc[:, 1:] >= 0).all().all()
    np.testing.assert_allclose(b["p50"].iloc[-1], np.median(paths[:, -1]))


def test_prob_above():
    t = np.arange(1, 101, dtype=float)  # 1..100
    p, se = prob_above(t, 80)
    assert p == pytest.approx(0.20)
    assert se == pytest.approx(np.sqrt(0.2 * 0.8 / 100))
    assert prob_above(t, 1000)[0] == 0.0


def test_value_at_risk():
    t = np.linspace(80, 120, 100_001)
    loss, pct = value_at_risk(t, 100.0, 0.95)
    assert loss == pytest.approx(100 - 82.0, abs=1e-6)  # 5th pct of U(80,120) = 82
    assert pct == pytest.approx(0.18, abs=1e-8)
    with pytest.raises(ValueError):
        value_at_risk(t, 100.0, 1.5)
