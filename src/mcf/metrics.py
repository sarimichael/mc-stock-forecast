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
