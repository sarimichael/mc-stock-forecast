"""Summary statistics of simulated price distributions."""

from __future__ import annotations

import numpy as np
import pandas as pd

DEFAULT_PERCENTILES = (5, 25, 50, 75, 95)


def percentile_bands(paths: np.ndarray, percentiles=DEFAULT_PERCENTILES) -> pd.DataFrame:
    """Per-step percentiles of ``paths`` (n_paths, horizon+1).

    Rows are steps 0..horizon; columns are ``p5``, ``p25``, ...
    """
    q = np.percentile(paths, percentiles, axis=0).T
    return pd.DataFrame(q, columns=[f"p{p:g}" for p in percentiles], index=pd.RangeIndex(paths.shape[1], name="step"))


def prob_above(terminal: np.ndarray, strike: float) -> tuple[float, float]:
    """P(S_T > strike) and its Monte Carlo standard error."""
    terminal = np.asarray(terminal)
    p = float(np.mean(terminal > strike))
    return p, float(np.sqrt(p * (1.0 - p) / terminal.size))


def value_at_risk(terminal: np.ndarray, S0: float, level: float = 0.95) -> tuple[float, float]:
    """VaR at ``level`` for a long position of one share held to the horizon.

    Returns (loss in price units, loss as a fraction of S0): the ``level``
    quantile of the loss S0 - S_T. Positive means a loss.
    """
    if not 0.0 < level < 1.0:
        raise ValueError("level must be in (0, 1)")
    loss = S0 - float(np.quantile(np.asarray(terminal), 1.0 - level))
    return loss, loss / S0


# --- forecast evaluation (calibration and scoring) ---------------------------


def pit(samples: np.ndarray, realized: float) -> float:
    """Probability integral transform: share of simulated values <= realized.

    For a calibrated forecast, PIT values over many origins are Uniform(0, 1).
    """
    return float(np.mean(np.asarray(samples) <= realized))


def crps_samples(samples: np.ndarray, realized: float) -> float:
    """Continuous ranked probability score of an ensemble (lower is better).

    CRPS = E|X - y| - E|X - X'| / 2, computed exactly for the empirical
    distribution of ``samples`` in O(n log n).
    """
    x = np.sort(np.asarray(samples, dtype=float))
    n = x.size
    i = np.arange(1, n + 1)
    return float(np.mean(np.abs(x - realized)) - np.sum((2 * i - n - 1) * x) / n**2)


def kupiec_pof(exceedances: int, n: int, p: float) -> tuple[float, float]:
    """Kupiec proportion-of-failures test for a VaR exceedance rate.

    H0: the true exceedance probability is ``p``. Returns (LR statistic,
    p-value from chi-square with 1 degree of freedom). Assumes independent
    observations.
    """
    from scipy.stats import chi2

    if n <= 0:
        return float("nan"), float("nan")
    x = int(exceedances)
    phat = x / n

    def loglik(q):
        a = (n - x) * np.log1p(-q) if x < n else 0.0
        b = x * np.log(q) if x > 0 else 0.0
        return a + b

    lr = max(-2.0 * (loglik(p) - loglik(phat)), 0.0)
    return float(lr), float(chi2.sf(lr, df=1))


def _xlogp(n: float, q: float) -> float:
    """n * log(q) with the convention 0 * log(0) = 0."""
    return float(n * np.log(q)) if n > 0 else 0.0


def breach_transitions(hits) -> dict:
    """Counts n_ij of a breach indicator moving from state i to state j on consecutive observations."""
    h = np.asarray(hits, dtype=bool)
    a, b = h[:-1], h[1:]
    return {"n00": int(np.sum(~a & ~b)), "n01": int(np.sum(~a & b)),
            "n10": int(np.sum(a & ~b)), "n11": int(np.sum(a & b))}


def christoffersen_independence(hits) -> tuple[float, float, dict]:
    """Christoffersen (1998) test that VaR breaches are independent over time.

    ``hits`` is the breach indicator in time order (on non-overlapping
    forecasts). Under the alternative, breaches follow a two-state Markov
    chain with P(breach | no breach yesterday) = pi01 and P(breach | breach
    yesterday) = pi11; under H0 both equal pi. With transition counts n_ij,

        LR_ind = -2 [ln L(pi) - ln L(pi01, pi11)] ~ chi2(1),

    where L(pi) = (1-pi)^(n00+n10) pi^(n01+n11) and L(pi01, pi11) =
    (1-pi01)^n00 pi01^n01 (1-pi11)^n10 pi11^n11. A small p-value means
    breaches cluster (or alternate). Returns (LR, p-value, counts); NaN if
    there are fewer than 2 observations or no breaches / no non-breaches.
    """
    from scipy.stats import chi2

    c = breach_transitions(hits)
    n00, n01, n10, n11 = c["n00"], c["n01"], c["n10"], c["n11"]
    n = n00 + n01 + n10 + n11
    if n == 0 or n01 + n11 == 0 or n00 + n10 == 0:
        return float("nan"), float("nan"), c
    pi = (n01 + n11) / n
    pi01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    pi11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    ll0 = _xlogp(n00 + n10, 1 - pi) + _xlogp(n01 + n11, pi)
    ll1 = _xlogp(n00, 1 - pi01) + _xlogp(n01, pi01) + _xlogp(n10, 1 - pi11) + _xlogp(n11, pi11)
    lr = max(-2.0 * (ll0 - ll1), 0.0)
    return float(lr), float(chi2.sf(lr, df=1)), c


def christoffersen_cc(hits, p: float) -> tuple[float, float]:
    """Christoffersen conditional-coverage test: correct breach rate *and* independence.

    LR_cc = LR_pof (Kupiec, on all observations) + LR_ind ~ chi2(2).
    Returns (LR_cc, p-value); NaN when the independence test is undefined.
    """
    from scipy.stats import chi2

    h = np.asarray(hits, dtype=bool)
    lr_pof, _ = kupiec_pof(int(h.sum()), h.size, p)
    lr_ind, _, _ = christoffersen_independence(h)
    if not np.isfinite(lr_ind):
        return float("nan"), float("nan")
    lr = lr_pof + lr_ind
    return float(lr), float(chi2.sf(lr, df=2))


def central_coverage(pits: np.ndarray, levels: np.ndarray) -> np.ndarray:
    """Empirical coverage of central intervals implied by PIT values.

    A realized value falls in the central ``level`` interval when
    |PIT - 0.5| <= level / 2.
    """
    d = np.abs(np.asarray(pits)[:, None] - 0.5)
    return np.mean(d <= np.asarray(levels)[None, :] / 2 + 1e-12, axis=0)


def diebold_mariano(d: np.ndarray, lag: int) -> tuple[float, float]:
    """Diebold-Mariano test that the mean loss differential ``d`` is zero.

    The variance of the mean uses a Newey-West (Bartlett) HAC estimate with
    ``lag`` autocovariances, so serially correlated differentials (e.g. from
    overlapping h-step forecasts) do not inflate the significance. Returns
    (statistic, two-sided p-value from Student-t with n - 1 df).
    """
    from scipy.stats import t as student_t

    d = np.asarray(d, dtype=float)
    n = d.size
    if n < 2:
        return float("nan"), float("nan")
    u = d - d.mean()
    lag = int(min(max(lag, 0), n - 1))
    s = u @ u / n
    for k in range(1, lag + 1):
        s += 2.0 * (1.0 - k / (lag + 1.0)) * (u[k:] @ u[:-k]) / n
    if not s > 0:
        return float("nan"), float("nan")
    stat = d.mean() / np.sqrt(s / n)
    return float(stat), float(2.0 * student_t.sf(abs(stat), df=n - 1))


def holm_adjust(pvalues) -> np.ndarray:
    """Holm (1979) step-down adjusted p-values, controlling the family-wise error rate.

    With the m finite p-values sorted ascending, p_(1) <= ... <= p_(m), the
    adjusted value is max over j <= i of min(1, (m - j + 1) p_(j)). Reject
    at level a when the adjusted p-value is <= a. NaN inputs stay NaN and do
    not count towards m. Returned in the input order.
    """
    p = np.asarray(pvalues, dtype=float)
    out = np.full(p.shape, np.nan)
    ok = np.flatnonzero(np.isfinite(p))
    m = ok.size
    if m == 0:
        return out
    order = ok[np.argsort(p[ok], kind="stable")]
    adj = np.minimum(1.0, (m - np.arange(m)) * p[order])
    out[order] = np.maximum.accumulate(adj)
    return out


def benjamini_hochberg_adjust(pvalues) -> np.ndarray:
    """Benjamini-Hochberg (1995) adjusted p-values (q-values), controlling the false discovery rate.

    With the m finite p-values sorted ascending, the adjusted value is min
    over j >= i of min(1, m p_(j) / j). Rejecting where it is <= q keeps the
    expected share of false discoveries at or below q (for independent or
    positively dependent tests). NaN inputs stay NaN and do not count
    towards m. Returned in the input order.
    """
    p = np.asarray(pvalues, dtype=float)
    out = np.full(p.shape, np.nan)
    ok = np.flatnonzero(np.isfinite(p))
    m = ok.size
    if m == 0:
        return out
    order = ok[np.argsort(p[ok], kind="stable")]
    adj = np.minimum(1.0, m * p[order] / np.arange(1, m + 1))
    out[order] = np.minimum.accumulate(adj[::-1])[::-1]
    return out


# --- options ----------------------------------------------------------------------


def bs_price(S: float, K, T: float, sigma, r: float = 0.0, kind: str = "call"):
    """Black-Scholes price (no dividends); T in years, r continuously compounded."""
    from scipy.stats import norm

    K, sigma = np.asarray(K, dtype=float), np.asarray(sigma, dtype=float)
    sd = sigma * np.sqrt(T)
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / sd
    d2 = d1 - sd
    if kind == "call":
        return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def implied_vol(price: float, S: float, K: float, T: float, r: float = 0.0, kind: str = "call") -> float:
    """Black-Scholes implied volatility by Brent's method; NaN if the price is outside no-arbitrage bounds."""
    from scipy.optimize import brentq

    intrinsic = max(S - K * np.exp(-r * T), 0.0) if kind == "call" else max(K * np.exp(-r * T) - S, 0.0)
    upper = S if kind == "call" else K * np.exp(-r * T)
    if not (np.isfinite(price) and T > 0 and intrinsic < price < upper):
        return float("nan")
    f = lambda v: float(bs_price(S, K, T, v, r, kind)) - price  # noqa: E731
    try:
        return float(brentq(f, 1e-4, 20.0, xtol=1e-10))
    except ValueError:
        return float("nan")


def atm_implied_vol(chain: pd.DataFrame, S: float, T: float, r: float = 0.0) -> float:
    """At-the-money implied vol of one expiry from bid/ask mids.

    Call and put IVs are averaged at each of the two listed strikes around
    ``S`` and interpolated linearly in strike to ``S``. Quotes without a
    positive bid or ask are ignored.
    """
    c = chain[(chain["bid"] > 0) & (chain["ask"] >= chain["bid"])].copy()
    c["mid"] = 0.5 * (c["bid"] + c["ask"])
    strikes = np.sort(c["strike"].unique())
    below, above = strikes[strikes <= S], strikes[strikes >= S]
    if not len(below) or not len(above):
        return float("nan")
    pts = []
    for K in sorted({below[-1], above[0]}):
        ivs = [implied_vol(m, S, K, T, r, kind) for kind, m in c.loc[c["strike"] == K, ["kind", "mid"]].itertuples(index=False)]
        ivs = [v for v in ivs if np.isfinite(v)]
        if ivs:
            pts.append((K, float(np.mean(ivs))))
    if not pts:
        return float("nan")
    if len(pts) == 1:
        return pts[0][1]
    (k0, v0), (k1, v1) = pts
    return float(v0 + (v1 - v0) * (S - k0) / (k1 - k0))


def event_implied_move(iv_before: float, T_before: float, iv_after: float, T_after: float) -> float:
    """Standard deviation of a one-off event's log move from the IV term structure.

    With constant non-event variance (taken from the expiry before the
    event) the after-expiry total variance is iv_before^2 * T_after +
    sigma_E^2, so sigma_E = sqrt(T_after * (iv_after^2 - iv_before^2)).
    NaN if the term structure shows no event premium.
    """
    x = T_after * (iv_after**2 - iv_before**2)
    return float(np.sqrt(x)) if x > 0 else float("nan")


def event_move_forward_variance(T, iv, i_after: int) -> float:
    """Event log-move sd from the forward-variance bump in an IV term structure.

    ``T`` (years) and ``iv`` are sorted by expiry; the event falls between
    expiry ``i_after - 1`` and ``i_after``. Forward variance f_k = (w_k -
    w_{k-1}) / (T_k - T_{k-1}) with total variance w = iv^2 T. The event
    variance is the event segment's excess over the mean of its neighbouring
    segments, times its length; this allows for a sloping term structure.
    NaN if there is no excess or no neighbour.
    """
    T, iv = np.asarray(T, dtype=float), np.asarray(iv, dtype=float)
    w = iv**2 * T
    f = np.full(T.size, np.nan)
    f[1:] = np.diff(w) / np.diff(T)
    j = int(i_after)
    if j < 1 or j >= T.size:
        return float("nan")
    neigh = [f[k] for k in (j - 1, j + 1) if 1 <= k < T.size]
    if not neigh:
        return float("nan")
    excess = (f[j] - np.mean(neigh)) * (T[j] - T[j - 1])
    return float(np.sqrt(excess)) if excess > 0 else float("nan")
