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


from scipy.stats import norm

from mcf.metrics import central_coverage, crps_samples, kupiec_pof, pit


def test_pit():
    s = np.arange(100.0)
    assert pit(s, -1) == 0.0
    assert pit(s, 49.5) == 0.5
    assert pit(s, 1000) == 1.0


def test_pit_uniform_when_calibrated():
    rng = np.random.default_rng(0)
    pits = [pit(rng.normal(size=2000), rng.normal()) for _ in range(2000)]
    hist, _ = np.histogram(pits, bins=10, range=(0, 1))
    assert hist.min() > 150 and hist.max() < 250


def test_crps_matches_normal_closed_form():
    rng = np.random.default_rng(1)
    mu, sigma, y = 0.3, 1.7, 1.1
    z = (y - mu) / sigma
    exact = sigma * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))
    est = crps_samples(rng.normal(mu, sigma, 200_000), y)
    assert est == pytest.approx(exact, rel=0.01)


def test_crps_point_mass_is_absolute_error():
    assert crps_samples(np.full(10, 3.0), 5.0) == pytest.approx(2.0)


def test_crps_rewards_sharp_correct_forecasts():
    rng = np.random.default_rng(2)
    assert crps_samples(rng.normal(0, 1, 5000), 0.0) < crps_samples(rng.normal(0, 3, 5000), 0.0)
    assert crps_samples(rng.normal(0, 1, 5000), 0.0) < crps_samples(rng.normal(2, 1, 5000), 0.0)


def test_kupiec():
    lr, p = kupiec_pof(5, 100, 0.05)
    assert lr == pytest.approx(0.0) and p == pytest.approx(1.0)
    lr, p = kupiec_pof(20, 100, 0.05)
    assert p < 0.001
    # edge cases with no or all exceedances stay finite
    assert np.isfinite(kupiec_pof(0, 100, 0.05)[0])
    assert np.isfinite(kupiec_pof(100, 100, 0.05)[0])


def test_central_coverage():
    pits = np.linspace(0, 1, 100_001)
    cov = central_coverage(pits, np.array([0.5, 0.9]))
    np.testing.assert_allclose(cov, [0.5, 0.9], atol=1e-4)
