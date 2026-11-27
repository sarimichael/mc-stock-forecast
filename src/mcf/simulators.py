"""Price-path simulators.

Every simulator follows the same contract:

    fit(log_returns) -> self
    simulate(S0, horizon, n_paths, rng) -> ndarray of shape (n_paths, horizon + 1)

Column 0 of the simulated array is ``S0``. All randomness comes from the
``np.random.Generator`` passed in, so a seeded generator gives reproducible
paths. Time is measured in trading days (one step = one daily return).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

DRIFTS = ("historical", "zero", "risk_free")
TRADING_DAYS_PER_YEAR = 252


class Simulator(ABC):
    @abstractmethod
    def fit(self, log_returns) -> "Simulator": ...

    @abstractmethod
    def simulate(self, S0: float, horizon: int, n_paths: int, rng: np.random.Generator) -> np.ndarray: ...


def _validate_sim_args(S0, horizon, n_paths, rng) -> None:
    if not np.isfinite(S0) or S0 <= 0:
        raise ValueError(f"S0 must be a positive finite price, got {S0!r}")
    if int(horizon) != horizon or horizon < 1:
        raise ValueError(f"horizon must be a positive integer, got {horizon!r}")
    if int(n_paths) != n_paths or n_paths < 1:
        raise ValueError(f"n_paths must be a positive integer, got {n_paths!r}")
    if not isinstance(rng, np.random.Generator):
        raise TypeError("rng must be a seeded np.random.Generator (np.random.default_rng(seed))")


class GBM(Simulator):
    """Geometric Brownian motion, dS = mu S dt + sigma S dW, with daily steps.

    sigma is the sample standard deviation of daily log returns. The
    arithmetic drift ``mu`` (per day) depends on ``drift``:

    - ``"historical"``: mu = mean(log r) + sigma^2 / 2, so the simulated
      log-return drift equals the historical mean log return.
    - ``"zero"``: mu = 0, a martingale: E[S_T] = S0.
    - ``"risk_free"``: mu = r / 252 for a continuously compounded annual
      rate r, so E[S_T] = S0 * exp(r * T / 252).

    Each step's log return is (mu - sigma^2 / 2) + sigma * Z, Z ~ N(0, 1).
    """

    def __init__(
        self,
        drift: str = "historical",
        risk_free_rate: float = 0.04,
        periods_per_year: int = TRADING_DAYS_PER_YEAR,
    ):
        if drift not in DRIFTS:
            raise ValueError(f"drift must be one of {DRIFTS}, got {drift!r}")
        self.drift = drift
        self.risk_free_rate = float(risk_free_rate)
        self.periods_per_year = int(periods_per_year)

    def fit(self, log_returns) -> "GBM":
        r = np.asarray(log_returns, dtype=float)
        r = r[np.isfinite(r)]
        if r.size < 2:
            raise ValueError("need at least 2 finite log returns to fit GBM")
        self.n_obs_ = int(r.size)
        self.sigma_ = float(r.std(ddof=1))
        self.mean_log_return_ = float(r.mean())
        if self.drift == "historical":
            self.mu_ = self.mean_log_return_ + 0.5 * self.sigma_**2
        elif self.drift == "zero":
            self.mu_ = 0.0
        else:
            self.mu_ = self.risk_free_rate / self.periods_per_year
        self.log_drift_ = self.mu_ - 0.5 * self.sigma_**2
        return self

    def simulate(self, S0: float, horizon: int, n_paths: int, rng: np.random.Generator) -> np.ndarray:
        if not hasattr(self, "sigma_"):
            raise RuntimeError("GBM must be fit() before simulate()")
        _validate_sim_args(S0, horizon, n_paths, rng)
        z = rng.standard_normal((int(n_paths), int(horizon)))
        log_paths = np.cumsum(self.log_drift_ + self.sigma_ * z, axis=1)
        out = np.empty((int(n_paths), int(horizon) + 1))
        out[:, 0] = S0
        out[:, 1:] = S0 * np.exp(log_paths)
        return out

    @property
    def annual_volatility(self) -> float:
        return self.sigma_ * np.sqrt(self.periods_per_year)

    @property
    def annual_drift(self) -> float:
        return self.mu_ * self.periods_per_year
