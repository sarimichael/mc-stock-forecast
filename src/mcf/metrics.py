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
