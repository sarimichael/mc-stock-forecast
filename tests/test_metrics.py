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


# --- Christoffersen tests (hand-computed examples) --------------------------------

from mcf.metrics import breach_transitions, christoffersen_cc, christoffersen_independence


def test_christoffersen_no_dependence_gives_zero():
    # 0110010000: pairs 01 11 10 00 01 10 00 00 00 -> n00=4 n01=2 n10=2 n11=1
    # pi01 = 2/6 = pi11 = 1/3 = pi, so both likelihoods are equal: LR = 0, p = 1
    lr, p, c = christoffersen_independence([0, 1, 1, 0, 0, 1, 0, 0, 0, 0])
    assert c == {"n00": 4, "n01": 2, "n10": 2, "n11": 1}
    assert lr == pytest.approx(0.0, abs=1e-12) and p == pytest.approx(1.0)


def test_christoffersen_clustered_example_by_hand():
    # 0000111000: pairs 00 00 00 01 11 11 10 00 00 -> n00=5 n01=1 n10=1 n11=2
    # pi = 3/9 = 1/3, pi01 = 1/6, pi11 = 2/3
    # lnL0 = 6 ln(2/3) + 3 ln(1/3)                         = -5.728627
    # lnL1 = 5 ln(5/6) + ln(1/6) + ln(1/3) + 2 ln(2/3)     = -4.612909
    # LR_ind = -2 (lnL0 - lnL1) = 2.231436
    hits = [0, 0, 0, 0, 1, 1, 1, 0, 0, 0]
    lr, p, c = christoffersen_independence(hits)
    assert c == {"n00": 5, "n01": 1, "n10": 1, "n11": 2}
    assert lr == pytest.approx(2.231436, abs=1e-6)
    assert p == pytest.approx(0.135228, abs=1e-6)
    # Kupiec, 3 breaches in 10 at p = 0.05:
    # -2 [7 ln .95 + 3 ln .05 - 7 ln .7 - 3 ln .3] = -2 [-9.346250 + 6.108643] = 6.475214
    # LR_cc = 6.475214 + 2.231436 = 8.706650; chi2(2) survival is exp(-LR/2) = 0.012864
    lr_cc, p_cc = christoffersen_cc(hits, 0.05)
    assert lr_cc == pytest.approx(8.706650, abs=1e-5)
    assert p_cc == pytest.approx(np.exp(-8.706650 / 2), abs=1e-6)
    assert p_cc == pytest.approx(0.012864, abs=1e-6)


def test_christoffersen_edge_cases():
    assert np.isnan(christoffersen_independence([0] * 20)[1])  # no breaches: undefined
    assert np.isnan(christoffersen_independence([1] * 20)[1])  # only breaches: undefined
    assert np.isnan(christoffersen_cc([0] * 20, 0.05)[1])
    # a single breach at the very end: n11 = n10 = 0, pi11 terms vanish (0 log 0 = 0)
    # pi01 = 1/19 = pi, so LR = 0
    lr, p, c = christoffersen_independence([0] * 19 + [1])
    assert c == {"n00": 18, "n01": 1, "n10": 0, "n11": 0}
    assert lr == pytest.approx(0.0, abs=1e-12)
    assert breach_transitions([1, 1, 0]) == {"n00": 0, "n01": 0, "n10": 1, "n11": 1}


def test_christoffersen_size_and_power():
    rng = np.random.default_rng(0)
    # iid breaches at the right rate: rejections near the nominal 5%
    rej = [christoffersen_independence(rng.random(1000) < 0.05)[1] < 0.05 for _ in range(400)]
    assert 0.02 <= np.mean(rej) <= 0.09
    # clustered breaches (a calm/volatile regime chain), same overall rate: detected
    state, hits = 0, []
    for _ in range(1000):
        state = state if rng.random() < 0.97 else 1 - state
        hits.append(rng.random() < (0.01 if state == 0 else 0.09))
    assert christoffersen_independence(hits)[1] < 0.05


# --- multiple-testing adjustments (hand-computed examples) ------------------------

from mcf.metrics import benjamini_hochberg_adjust, holm_adjust


def test_holm_by_hand():
    # p = [0.01, 0.04, 0.03, 0.005], m = 4. Sorted: 0.005, 0.01, 0.03, 0.04
    # times (m - j + 1) = 4, 3, 2, 1:     0.020, 0.030, 0.060, 0.040
    # running max:                         0.020, 0.030, 0.060, 0.060
    # back in input order -> [0.03, 0.06, 0.06, 0.02]
    np.testing.assert_allclose(holm_adjust([0.01, 0.04, 0.03, 0.005]), [0.03, 0.06, 0.06, 0.02])


def test_bh_by_hand():
    # same p. Sorted: 0.005, 0.01, 0.03, 0.04; m p / j = 0.020, 0.020, 0.040, 0.040
    # running min from the largest down: 0.020, 0.020, 0.040, 0.040
    # back in input order -> [0.02, 0.04, 0.04, 0.02]
    np.testing.assert_allclose(benjamini_hochberg_adjust([0.01, 0.04, 0.03, 0.005]), [0.02, 0.04, 0.04, 0.02])


def test_bh_step_up_monotonicity_by_hand():
    # p = [0.04, 0.045, 0.01], m = 3. Sorted 0.01, 0.04, 0.045 -> m p / j = 0.03, 0.06, 0.045
    # running min from the top: 0.045 (j=3), min(0.06, 0.045) = 0.045 (j=2), 0.03 (j=1)
    np.testing.assert_allclose(benjamini_hochberg_adjust([0.04, 0.045, 0.01]), [0.045, 0.045, 0.03])
    # Holm on the same: sorted 0.01*3 = 0.03, 0.04*2 = 0.08, 0.045*1 = 0.045 -> running max 0.03, 0.08, 0.08
    np.testing.assert_allclose(holm_adjust([0.04, 0.045, 0.01]), [0.08, 0.08, 0.03])


def test_adjustments_edge_cases():
    # capped at 1, NaN ignored (m counts finite values only), empty input
    np.testing.assert_allclose(holm_adjust([0.6, 0.7]), [1.0, 1.0])
    h = holm_adjust([0.01, np.nan, 0.02])  # m = 2: 0.02, then max(0.02, 0.02) = 0.02
    assert np.isnan(h[1]) and np.allclose(h[[0, 2]], [0.02, 0.02])
    b = benjamini_hochberg_adjust([np.nan, 0.03, 0.01])  # m = 2: 0.02, 0.03
    assert np.isnan(b[0]) and np.allclose(b[1:], [0.03, 0.02])
    assert holm_adjust([]).size == 0 and benjamini_hochberg_adjust([]).size == 0
    # a single test is unadjusted
    assert holm_adjust([0.03])[0] == pytest.approx(0.03) == benjamini_hochberg_adjust([0.03])[0]


def test_adjustment_ordering_properties():
    rng = np.random.default_rng(0)
    p = rng.uniform(0, 0.2, 50)
    h, b = holm_adjust(p), benjamini_hochberg_adjust(p)
    assert np.all(b <= h + 1e-15) and np.all(b >= p - 1e-15) and np.all(h >= p - 1e-15)
    order = np.argsort(p)  # both preserve the ordering of the raw p-values
    assert np.all(np.diff(h[order]) >= -1e-15) and np.all(np.diff(b[order]) >= -1e-15)
