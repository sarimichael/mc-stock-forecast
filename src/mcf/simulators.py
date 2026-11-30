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
import pandas as pd

DRIFTS = ("historical", "zero", "risk_free")
MODELS = ("gbm", "gbm_t", "jump", "garch", "garch_earn", "fhs", "bootstrap", "block_bootstrap")
# Later variants: selectable by name, but not part of the study's default model list (which stays frozen).
VARIANTS = ("garch_pu", "garch_vov", "garch_earn_emp")
ALL_MODELS = MODELS + VARIANTS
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


def _drift_constant(drift: str, risk_free_rate: float, periods_per_year: int, mgf_minus_mean: float) -> float:
    """Per-step log drift c for a resampled, demeaned shock X with E[exp(X)] = ``mgf_minus_mean``.

    ``zero`` makes E[exp(c + X)] = 1; ``risk_free`` makes it exp(r / periods_per_year).
    """
    target = 0.0 if drift == "zero" else risk_free_rate / periods_per_year
    return target - float(np.log(mgf_minus_mean))


def _empirical_draws(sorted_values: np.ndarray, z: np.ndarray) -> np.ndarray:
    """iid draws from the empirical distribution of ``sorted_values``, driven by standard normals.

    floor(Phi(z) * n) is uniform on 0..n-1 when z ~ N(0, 1), so this is an
    exact iid bootstrap; using the shared normals keeps common random
    numbers with the parametric models.
    """
    from scipy.special import ndtr

    n = sorted_values.size
    idx = np.minimum((ndtr(z) * n).astype(np.int64), n - 1)
    return sorted_values[idx]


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
        """Arithmetic drift mu per year (E[S_T] grows at this rate)."""
        return self.mu_ * self.periods_per_year

    @property
    def annual_log_drift(self) -> float:
        """Log drift per year (the median price grows at this rate)."""
        return self.log_drift_ * self.periods_per_year

    @property
    def drift_standard_error(self) -> float:
        """Annualized standard error of the sample mean log return (iid approximation)."""
        return self.sigma_ / np.sqrt(self.n_obs_) * self.periods_per_year


class GBMT(GBM):
    """GBM with Student-t shocks scaled to the sample variance.

    sigma and the drift are exactly as in ``GBM``. The degrees of freedom
    ``nu_`` are the profile maximum-likelihood estimate for a Student-t
    whose mean and variance are fixed at the sample mean and variance
    (searched over [2.05, 500]). Each step's log return is
    (mu - sigma^2 / 2) + sigma * T, T unit-variance t_nu, built as
    z * sqrt((nu - 2) / chi2_nu) from the same normals GBM draws. For
    ``zero`` / ``risk_free`` drift the -sigma^2/2 correction is a close
    approximation (the t distribution has no exponential moment).
    """

    NU_BOUNDS = (2.05, 500.0)

    def fit(self, log_returns) -> "GBMT":
        from scipy.optimize import minimize_scalar
        from scipy.stats import t as student_t

        super().fit(log_returns)
        r = np.asarray(log_returns, dtype=float)
        r = r[np.isfinite(r)]
        loc, sd = self.mean_log_return_, self.sigma_
        lo, hi = self.NU_BOUNDS

        def nll(u):
            nu = 2.0 + np.exp(u)
            return -student_t.logpdf(r, nu, loc=loc, scale=sd * np.sqrt((nu - 2.0) / nu)).sum()

        res = minimize_scalar(nll, bounds=(np.log(lo - 2.0), np.log(hi - 2.0)), method="bounded",
                              options={"xatol": 1e-6})
        self.nu_ = float(2.0 + np.exp(res.x))
        return self

    def simulate(self, S0: float, horizon: int, n_paths: int, rng: np.random.Generator) -> np.ndarray:
        if not hasattr(self, "nu_"):
            raise RuntimeError("GBMT must be fit() before simulate()")
        _validate_sim_args(S0, horizon, n_paths, rng)
        n, H = int(n_paths), int(horizon)
        z = rng.standard_normal((n, H))
        w = rng.chisquare(self.nu_, (n, H))
        shocks = z * np.sqrt((self.nu_ - 2.0) / w)
        out = np.empty((n, H + 1))
        out[:, 0] = S0
        out[:, 1:] = S0 * np.exp(np.cumsum(self.log_drift_ + self.sigma_ * shocks, axis=1))
        return out


class MertonJump(Simulator):
    """Merton jump-diffusion with daily steps.

    Each step's log return is c + sigma_d * Z + sum_{k=1..N} J_k with
    N ~ Poisson(lambda), J_k ~ N(mu_J, s_J^2).

    Estimation from the window: returns more than ``threshold`` (3) standard
    deviations from the mean are jumps; the mean and sigma are re-estimated
    on the remaining days and the split is repeated until it no longer
    changes. sigma_d is corrected for the truncation at +-threshold sigma.
    lambda is the share of jump days; mu_J and s_J^2 are the mean and the
    excess variance (over sigma_d^2) of jump-day returns net of the
    diffusion mean. Jumps smaller than the threshold go undetected (lambda
    biased low, jump sizes biased large), and the ~0.27% of ordinary days
    beyond 3 sigma are counted as jumps, which biases s_J up.

    ``drift``: ``"historical"`` matches the window's mean log return;
    ``"zero"`` / ``"risk_free"`` set c = target - sigma_d^2/2 - lambda*k with
    k = exp(mu_J + s_J^2/2) - 1 (the exact Merton compensator), so E[S_T] =
    S0 (or S0 exp(rT)).
    """

    def __init__(self, drift: str = "historical", risk_free_rate: float = 0.04, threshold: float = 3.0,
                 periods_per_year: int = TRADING_DAYS_PER_YEAR):
        if drift not in DRIFTS:
            raise ValueError(f"drift must be one of {DRIFTS}, got {drift!r}")
        if not threshold > 0:
            raise ValueError("threshold must be > 0")
        self.drift = drift
        self.risk_free_rate = float(risk_free_rate)
        self.threshold = float(threshold)
        self.periods_per_year = int(periods_per_year)

    def fit(self, log_returns) -> "MertonJump":
        from scipy.stats import norm

        r = np.asarray(log_returns, dtype=float)
        r = r[np.isfinite(r)]
        if r.size < 50:
            raise ValueError("need at least 50 finite log returns to fit a jump-diffusion")
        c = self.threshold
        trunc = 1.0 - 2.0 * c * norm.pdf(c) / (2.0 * norm.cdf(c) - 1.0)  # var of N(0,1) truncated at +-c
        jump = np.zeros(r.size, dtype=bool)
        m_d, s_d = float(r.mean()), float(r.std(ddof=1))
        for _ in range(20):
            new = np.abs(r - m_d) > c * s_d
            if np.array_equal(new, jump):
                break
            jump = new
            body = r[~jump]
            m_d = float(body.mean())
            s_d = float(body.std(ddof=1) / np.sqrt(trunc))
        self.n_obs_ = int(r.size)
        self.mean_log_return_ = float(r.mean())
        self.sample_sigma_ = float(r.std(ddof=1))
        self.is_jump_ = jump
        self.n_jumps_ = int(jump.sum())
        self.sigma_d_ = s_d
        self.lambda_ = self.n_jumps_ / r.size
        sizes = r[jump] - m_d
        self.mu_j_ = float(sizes.mean()) if sizes.size else 0.0
        self.s_j_ = float(np.sqrt(max(sizes.var(ddof=1) - s_d**2, 0.0))) if sizes.size > 1 else 0.0
        k = np.exp(self.mu_j_ + 0.5 * self.s_j_**2) - 1.0
        if self.drift == "historical":
            self.c_ = self.mean_log_return_ - self.lambda_ * self.mu_j_
        else:
            target = 0.0 if self.drift == "zero" else self.risk_free_rate / self.periods_per_year
            self.c_ = target - 0.5 * s_d**2 - self.lambda_ * k
        return self

    def simulate(self, S0: float, horizon: int, n_paths: int, rng: np.random.Generator) -> np.ndarray:
        if not hasattr(self, "c_"):
            raise RuntimeError("MertonJump must be fit() before simulate()")
        _validate_sim_args(S0, horizon, n_paths, rng)
        n, H = int(n_paths), int(horizon)
        z = rng.standard_normal((n, H))
        N = rng.poisson(self.lambda_, (n, H))
        zj = rng.standard_normal((n, H))
        steps = self.c_ + self.sigma_d_ * z + N * self.mu_j_ + np.sqrt(N) * self.s_j_ * zj
        out = np.empty((n, H + 1))
        out[:, 0] = S0
        out[:, 1:] = S0 * np.exp(np.cumsum(steps, axis=1))
        return out

    @property
    def annual_volatility(self) -> float:
        """Total volatility: diffusion plus jumps."""
        var = self.sigma_d_**2 + self.lambda_ * (self.mu_j_**2 + self.s_j_**2)
        return float(np.sqrt(var * self.periods_per_year))

    @property
    def annual_log_drift(self) -> float:
        return (self.c_ + self.lambda_ * self.mu_j_) * self.periods_per_year

    @property
    def jumps_per_year(self) -> float:
        return self.lambda_ * self.periods_per_year

    @property
    def drift_standard_error(self) -> float:
        return self.sample_sigma_ / np.sqrt(self.n_obs_) * self.periods_per_year


class GARCH(Simulator):
    """GARCH(1,1) (optionally GJR) with Student-t or normal shocks, daily steps.

    Daily log returns are r_t = c_t + eps_t with eps_t = sigma_t * z_t, z_t
    standardized (unit variance) Student-t or normal, and

        sigma2_{t+1} = omega + (alpha + gamma * 1[eps_t < 0]) * eps_t^2 + beta * sigma2_t

    (gamma = 0 unless ``asymmetric``). Returns are demeaned by their sample
    mean before the variance model is fit with ``arch`` by maximum
    likelihood. Simulation starts from the one-step-ahead variance implied
    by the last fitted variance and residual, and uses only the passed
    ``rng``.

    The mean c_t follows ``drift`` like GBM:

    - ``"historical"``: c_t = sample mean of log returns.
    - ``"zero"``: c_t = -sigma2_t / 2, so E[S_{t+1} / S_t] ~= 1.
    - ``"risk_free"``: c_t = r / 252 - sigma2_t / 2.

    The -sigma2/2 correction is exact for normal shocks and a close
    approximation for Student-t at daily volatility levels.

    Safeguard: simulated variance is capped, for every fit, at
    ``max_vol_multiple``^2 x max(sample variance of the window, conditional
    variance for the day after the origin). Without it, heavy-tailed fits
    explode on a few paths, stationary or not: the AMD window around its
    +52% day (2016-04-22) fits at persistence 0.96 with alpha 0.46, and
    each redraw of that shock multiplies the variance by ~50 (paths reached
    1e20 x S0). Scaling the cap by the current conditional variance keeps
    the full post-crash starting volatility (the cap never binds on day
    one), so the cap only stops runaway paths. ``stationary_`` records
    whether persistence is below 0.999; ``cap_path_share_`` (after
    ``simulate``) the share of paths on which the cap bound.
    """

    def __init__(
        self,
        drift: str = "historical",
        risk_free_rate: float = 0.04,
        dist: str = "t",
        asymmetric: bool = False,
        max_vol_multiple: float = 5.0,
        periods_per_year: int = TRADING_DAYS_PER_YEAR,
    ):
        if drift not in DRIFTS:
            raise ValueError(f"drift must be one of {DRIFTS}, got {drift!r}")
        if not max_vol_multiple > 1:  # also rejects NaN
            raise ValueError("max_vol_multiple must be > 1")
        if dist not in ("t", "normal"):
            raise ValueError(f"dist must be 't' or 'normal', got {dist!r}")
        self.drift = drift
        self.risk_free_rate = float(risk_free_rate)
        self.dist = dist
        self.asymmetric = bool(asymmetric)
        self.max_vol_multiple = float(max_vol_multiple)
        self.periods_per_year = int(periods_per_year)

    # returns are scaled by 100 for the optimizer; parameters are stored unscaled
    _SCALE = 100.0

    def fit(self, log_returns) -> "GARCH":
        import warnings

        from arch import arch_model

        r = np.asarray(log_returns, dtype=float)
        r = r[np.isfinite(r)]
        if r.size < 50:
            raise ValueError("need at least 50 finite log returns to fit GARCH")
        self.n_obs_ = int(r.size)
        self.mean_log_return_ = float(r.mean())
        self.sample_sigma_ = float(r.std(ddof=1))
        x = (r - self.mean_log_return_) * self._SCALE

        am = arch_model(x, mean="Zero", vol="GARCH", p=1, o=int(self.asymmetric), q=1,
                        dist="t" if self.dist == "t" else "normal", rescale=False)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # convergence is recorded in converged_ instead
            res = am.fit(disp="off", show_warning=False)
        params = res.params
        s2 = self._SCALE**2
        self.omega_ = float(params["omega"]) / s2
        self.alpha_ = float(params["alpha[1]"])
        self.gamma_ = float(params["gamma[1]"]) if self.asymmetric else 0.0
        self.beta_ = float(params["beta[1]"])
        self.nu_ = float(params["nu"]) if self.dist == "t" else float("inf")
        self.converged_ = res.convergence_flag == 0
        self.stationary_ = self.persistence < 0.999

        self.std_resid_ = np.asarray(x / np.asarray(res.conditional_volatility), dtype=float)
        self.cond_var_ = np.asarray(res.conditional_volatility, dtype=float) ** 2 / s2  # sigma2_t per window day
        last_var = float(res.conditional_volatility[-1]) ** 2 / s2
        last_eps = float(x[-1]) / self._SCALE
        self.sigma2_next_ = self._next_var(last_eps, last_var)
        self.max_var_ = self.max_vol_multiple**2 * max(self.sample_sigma_**2, self.sigma2_next_)
        if self.drift == "risk_free":
            self.mu_ = self.risk_free_rate / self.periods_per_year
        elif self.drift == "zero":
            self.mu_ = 0.0
        else:
            self.mu_ = None  # historical: constant log-return mean
        return self

    def _next_var(self, eps, sigma2):
        return self.omega_ + (self.alpha_ + self.gamma_ * (eps < 0)) * eps**2 + self.beta_ * sigma2

    @property
    def persistence(self) -> float:
        """alpha + gamma/2 + beta; below 1 means volatility mean-reverts."""
        return self.alpha_ + 0.5 * self.gamma_ + self.beta_

    @property
    def long_run_variance(self) -> float:
        p = self.persistence
        return self.omega_ / (1.0 - p) if p < 1 else float("inf")

    @property
    def annual_volatility(self) -> float:
        """Annualized next-day conditional volatility."""
        return float(np.sqrt(self.sigma2_next_ * self.periods_per_year))

    @property
    def drift_standard_error(self) -> float:
        """Annualized standard error of the sample mean log return (iid approximation)."""
        return self.sample_sigma_ / np.sqrt(self.n_obs_) * self.periods_per_year

    @property
    def long_run_annual_volatility(self) -> float:
        return float(np.sqrt(self.long_run_variance * self.periods_per_year))

    def _shocks(self, rng, n, H):
        """Unit-variance shocks, shape (n, H).

        The normal draws come first and in the same (n_paths, horizon)
        layout as GBM's, so a GBM and a GARCH model given the same seed share
        their random numbers (common random numbers): with normal shocks the
        draws are identical; Student-t shocks are built from the same normals
        as z * sqrt(nu / chi2_nu), which is exactly t-distributed.
        """
        z = rng.standard_normal((n, H))
        if self.dist == "normal":
            return z
        w = rng.chisquare(self.nu_, (n, H))
        return z * np.sqrt((self.nu_ - 2.0) / w)  # t_nu scaled to unit variance

    def _jumps(self, rng, n, H):
        """Extra log-return jumps per step, shape (n, H), or None (plain GARCH)."""
        return None

    def simulate(self, S0: float, horizon: int, n_paths: int, rng: np.random.Generator) -> np.ndarray:
        if not hasattr(self, "sigma2_next_"):
            raise RuntimeError("GARCH must be fit() before simulate()")
        _validate_sim_args(S0, horizon, n_paths, rng)
        n, H = int(n_paths), int(horizon)
        z = self._shocks(rng, n, H)
        jumps = self._jumps(rng, n, H)  # drawn after z, so the shared shocks stay aligned with GARCH
        out, hit = self._run(S0, z, jumps)
        self.cap_path_share_ = float(hit.mean())  # share of paths where the cap bound at least once
        return out

    def _run(self, S0: float, z: np.ndarray, jumps=None, omega=None, event_steps=None, event_draws=None,
             event_scale: str = "raw", event_values=None):
        """Price paths from unit-variance shocks ``z`` (n, H); returns (paths, cap-hit flag per path).

        ``omega`` may be a per-path array (``garch_vov``); default the fitted omega.
        ``event_steps`` / ``event_draws`` (n, len(event_steps)): on those steps
        the price moves by the drawn value (times the path's volatility if
        ``event_scale == "vol"``) instead of the GARCH shock, which still
        drives the variance recursion (``garch_earn_emp``). With zero /
        risk_free drift the step's constant makes E[exp(move)] the drift
        target under the empirical distribution ``event_values``.
        """
        n, H = z.shape
        out = np.empty((n, H + 1))
        out[:, 0] = S0
        sigma2 = np.full(n, self.sigma2_next_)
        hit = np.zeros(n, dtype=bool)
        cum = np.zeros(n)
        omega = self.omega_ if omega is None else omega
        events = {} if event_steps is None else {int(s): j for j, s in enumerate(event_steps)}
        for t in range(H):
            eps = np.sqrt(sigma2) * z[:, t]
            if t in events:
                scale = np.sqrt(sigma2) if event_scale == "vol" else 1.0
                move = event_draws[:, events[t]] * scale
                if self.mu_ is None:
                    c = self.mean_log_return_
                else:  # log E[exp(value * scale)] over the empirical values, per path if scaled
                    s = np.atleast_1d(scale)[:, None]
                    c = self.mu_ - np.log(np.mean(np.exp(np.asarray(event_values)[None, :] * s), axis=1))
                    c = c if np.ndim(scale) else float(c[0])
                cum += c + move
                out[:, t + 1] = S0 * np.exp(cum)
                nxt = omega + (self.alpha_ + self.gamma_ * (eps < 0)) * eps**2 + self.beta_ * sigma2
                if t < H - 1:
                    hit |= nxt > self.max_var_
                sigma2 = np.minimum(nxt, self.max_var_)
                continue
            mean = self.mean_log_return_ if self.mu_ is None else self.mu_ - 0.5 * sigma2
            cum += mean + eps
            if jumps is not None:
                cum += jumps[:, t]
            out[:, t + 1] = S0 * np.exp(cum)
            nxt = omega + (self.alpha_ + self.gamma_ * (eps < 0)) * eps**2 + self.beta_ * sigma2
            if t < H - 1:  # the variance after the last step is never used
                hit |= nxt > self.max_var_
            sigma2 = np.minimum(nxt, self.max_var_)
        return out, hit

    def filtered_next_variance(self, log_returns) -> float:
        """sigma^2 for the day after ``log_returns`` under this model's parameters.

        Runs the variance recursion over the demeaned returns, started at
        their sample variance. Used to put re-estimated parameters on the
        actual window's current volatility state.
        """
        x = np.asarray(log_returns, dtype=float) - self.mean_log_return_
        s2 = float(np.var(x))
        for e in x:
            s2 = self._next_var(e, s2)
        return float(s2)


class GARCHEarn(GARCH):
    """GARCH(1,1)-t plus a jump on known earnings reaction days inside the horizon.

    The volatility model is exactly ``GARCH``. On every simulated day that
    is an earnings reaction day (``earnings_days``), the log return gets an
    extra independent jump J ~ N(0, s_J^2), with ``zero`` / ``risk_free``
    drift compensated by -s_J^2/2 so E[S_T] is unchanged. The jump does not
    enter the variance recursion.

    s_J^2 is estimated from the earnings days inside the fit window only
    (data strictly before the origin): the mean excess of the squared
    demeaned earnings-day return over GARCH's conditional variance for that
    day, floored at 0. fit() needs the returns as a pandas Series with a
    DatetimeIndex (the last date is the origin); simulated step k is the
    k-th day of ``trading_days`` after the origin, extended with weekdays
    past its end. With no earnings days the model is plain GARCH.
    """

    def __init__(self, *args, earnings_days=None, trading_days=None, **kw):
        super().__init__(*args, **kw)
        self.earnings_days = pd.DatetimeIndex([] if earnings_days is None else earnings_days).normalize()
        self.trading_days = None if trading_days is None else pd.DatetimeIndex(trading_days).normalize()

    def fit(self, log_returns) -> "GARCHEarn":
        if len(self.earnings_days) and not isinstance(getattr(log_returns, "index", None), pd.DatetimeIndex):
            raise ValueError("garch_earn needs log returns as a Series with a DatetimeIndex")
        super().fit(log_returns)
        if not len(self.earnings_days):
            self.origin_, self.n_events_, self.jump_var_ = None, 0, 0.0
            self.event_dates_ = pd.DatetimeIndex([])
            return self
        s = pd.Series(np.asarray(log_returns, dtype=float), index=pd.DatetimeIndex(log_returns.index).normalize())
        s = s[np.isfinite(s.to_numpy())]
        self.origin_ = s.index[-1]
        on = s.index.isin(self.earnings_days)  # window days only, so never after the origin
        self.event_dates_ = s.index[on]
        self.n_events_ = int(on.sum())
        if self.n_events_:
            x = s.to_numpy()[on] - self.mean_log_return_
            self.jump_var_ = float(max(np.mean(x**2 - self.cond_var_[on]), 0.0))
        else:
            self.jump_var_ = 0.0
        return self

    @property
    def jump_vol(self) -> float:
        """Standard deviation of the earnings-day jump in log returns."""
        return float(np.sqrt(self.jump_var_))

    def future_days(self, H: int) -> pd.DatetimeIndex:
        """The H trading days after the origin."""
        cal = self.trading_days if self.trading_days is not None else pd.DatetimeIndex([])
        days = cal[cal > self.origin_][:H]
        if len(days) < H:
            start = days[-1] if len(days) else self.origin_
            days = days.append(pd.bdate_range(start + pd.Timedelta(days=1), periods=H - len(days)))
        return days

    def event_steps(self, H: int) -> np.ndarray:
        """0-based step indices (step k moves the price to day k + 1) that are earnings reaction days."""
        if self.origin_ is None:
            return np.array([], dtype=int)
        return np.flatnonzero(self.future_days(H).isin(self.earnings_days))

    def _jumps(self, rng, n, H):
        steps = self.event_steps(H)
        if not steps.size or self.jump_var_ <= 0:
            return None
        j = np.zeros((n, H))
        j[:, steps] = self.jump_vol * rng.standard_normal((n, steps.size))
        if self.mu_ is not None:  # zero / risk_free: keep E[S_T] unchanged
            j[:, steps] -= 0.5 * self.jump_var_
        return j


class GARCHEarnEmpirical(GARCHEarn):
    """GARCH-t plus earnings-day moves drawn from the ticker's own past earnings days (``garch_earn_emp``).

    Like ``garch_earn``, the volatility model is ``GARCH`` and nothing changes
    on ordinary days. On a simulated earnings reaction day the price move is
    not the GARCH shock plus a normal jump: it is a draw from the ticker's
    own past earnings-day moves, and the GARCH shock of that day only feeds
    the variance recursion (so, as in ``garch_earn``, one earnings move does
    not inflate the simulated volatility afterwards).

    Past moves: every earnings reaction day E on or before the origin (the
    origin's close is known when the forecast is made) that has at least
    ``pre_days`` returns before it in ``history`` (the ticker's full,
    date-indexed log-return history, passed in the constructor). For each,
    e_E = r_E - mean and s_E = sd of the ``pre_days`` returns strictly before
    E. Only dates <= the origin are read, so later data cannot leak in.

    - ``scale="raw"``: the move is a draw of e_E as it was.
    - ``scale="vol"``: the move is u_E * sigma_t, with u_E = e_E / s_E and
      sigma_t the path's GARCH volatility that day, so a move from a calm
      era is scaled up in a volatile one and vice versa.

    With ``zero`` / ``risk_free`` drift the day's constant is chosen so
    that E[exp(move)] equals the drift target under the empirical draws.
    With fewer than ``min_events`` usable past events the model falls back
    to ``garch_earn``'s parametric jump. Draws use the shared normals
    through the inverse empirical CDF, after GARCH's shocks (common random
    numbers kept).
    """

    def __init__(self, *args, history=None, scale: str = "vol", min_events: int = 4, pre_days: int = 60, **kw):
        super().__init__(*args, **kw)
        if scale not in ("raw", "vol"):
            raise ValueError("scale must be 'raw' or 'vol'")
        if history is not None and not isinstance(getattr(history, "index", None), pd.DatetimeIndex):
            raise ValueError("history must be a log-return Series with a DatetimeIndex")
        self.history = None if history is None else pd.Series(
            np.asarray(history, dtype=float), index=pd.DatetimeIndex(history.index).normalize())
        self.scale, self.min_events, self.pre_days = scale, int(min_events), int(pre_days)

    def fit(self, log_returns) -> "GARCHEarnEmpirical":
        super().fit(log_returns)
        self.event_moves_ = np.array([])
        self.event_z_ = np.array([])
        self.event_days_used_ = pd.DatetimeIndex([])
        if self.origin_ is None:
            self.empirical_ = False
            return self
        hist = self.history
        if hist is None:  # no long history: the window itself
            hist = pd.Series(np.asarray(log_returns, dtype=float), index=pd.DatetimeIndex(log_returns.index).normalize())
        hist = hist[hist.index <= self.origin_]  # nothing after the origin, ever
        hist = hist[np.isfinite(hist.to_numpy())]
        pos = np.flatnonzero(hist.index.isin(self.earnings_days))
        moves, zs, used = [], [], []
        vals = hist.to_numpy()
        for i in pos:
            if i < self.pre_days:
                continue
            pre = vals[i - self.pre_days:i]
            s = pre.std(ddof=1)
            if not s > 0:
                continue
            e = vals[i] - pre.mean()
            moves.append(e)
            zs.append(e / s)
            used.append(hist.index[i])
        self.event_moves_ = np.asarray(moves)
        self.event_z_ = np.asarray(zs)
        self.event_days_used_ = pd.DatetimeIndex(used)
        self.empirical_ = len(moves) >= self.min_events
        self._sorted_draws = np.sort(self.event_z_ if self.scale == "vol" else self.event_moves_)
        return self

    @property
    def n_past_events(self) -> int:
        return int(self.event_moves_.size)

    def simulate(self, S0: float, horizon: int, n_paths: int, rng: np.random.Generator) -> np.ndarray:
        if not getattr(self, "empirical_", False):
            return super().simulate(S0, horizon, n_paths, rng)  # garch_earn fallback
        if not hasattr(self, "sigma2_next_"):
            raise RuntimeError("garch_earn_emp must be fit() before simulate()")
        _validate_sim_args(S0, horizon, n_paths, rng)
        n, H = int(n_paths), int(horizon)
        z = self._shocks(rng, n, H)
        steps = self.event_steps(H)
        if not steps.size:
            out, hit = self._run(S0, z)
            self.cap_path_share_ = float(hit.mean())
            return out
        draws = _empirical_draws(self._sorted_draws, rng.standard_normal((n, steps.size)))
        out, hit = self._run(S0, z, event_steps=steps, event_draws=draws, event_scale=self.scale,
                             event_values=self._sorted_draws)
        self.cap_path_share_ = float(hit.mean())
        return out


class FHS(GARCH):
    """Filtered historical simulation (Barone-Adesi et al.).

    Volatility follows the fitted GARCH(1,1) exactly as in ``GARCH``
    (t likelihood by default, optional GJR term, same cap rule), but the
    shocks are not drawn from a parametric distribution: they are resampled
    iid from the window's standardized residuals eps_t / sigma_t,
    re-standardized to mean 0 and variance 1. This keeps the residuals'
    empirical skew and tails while GARCH supplies the volatility clustering.
    """

    def fit(self, log_returns) -> "FHS":
        super().fit(log_returns)
        z = self.std_resid_
        z = (z - z.mean()) / z.std()
        self.residuals_ = z
        self.sorted_residuals_ = np.sort(z)
        return self

    def _shocks(self, rng, n, H):
        """Resampled standardized residuals, driven by the shared normals (common random numbers)."""
        return _empirical_draws(self.sorted_residuals_, rng.standard_normal((n, H)))


def stationary_bootstrap_indices(rng: np.random.Generator, n: int, mean_block: float) -> np.ndarray:
    """Politis-Romano stationary bootstrap: n indices into 0..n-1, blocks of geometric length (circular)."""
    starts = rng.random(n) < 1.0 / mean_block
    starts[0] = True
    new_pos = rng.integers(0, n, n)
    idx = np.empty(n, dtype=np.int64)
    pos = 0
    for i in range(n):
        pos = new_pos[i] if starts[i] else (pos + 1) % n
        idx[i] = pos
    return idx


class GARCHParamUncertainty(GARCH):
    """GARCH(1,1)-t with parameter uncertainty (``garch_pu``).

    The paths are split into ``n_batches`` batches. For each batch the
    GARCH parameters are re-estimated on a stationary block-bootstrap
    resample of the fit window (mean block length round(n^(1/3))), then put
    on the actual window's current state by running the variance recursion
    over the real returns (``filtered_next_variance``). The batch is then
    simulated exactly as ``GARCH``. The spread of the parameter estimates
    therefore widens the forecast. The resamples and refits happen in
    ``simulate`` and draw only from its ``rng`` (after the shared normal
    shocks, so common random numbers with ``garch`` are kept for the
    normals). The drift, cap rule and shock family are those of ``GARCH``.
    """

    def __init__(self, *args, n_batches: int = 10, block_size: float | None = None, **kw):
        super().__init__(*args, **kw)
        if n_batches < 1:
            raise ValueError("n_batches must be >= 1")
        self.n_batches = int(n_batches)
        self.block_size = block_size

    def fit(self, log_returns) -> "GARCHParamUncertainty":
        super().fit(log_returns)
        r = np.asarray(log_returns, dtype=float)
        self.window_ = r[np.isfinite(r)]
        self.block_size_ = float(self.block_size or max(1, round(self.window_.size ** (1 / 3))))
        return self

    def _refit(self, rng) -> GARCH:
        idx = stationary_bootstrap_indices(rng, self.window_.size, self.block_size_)
        m = GARCH(drift=self.drift, risk_free_rate=self.risk_free_rate, dist=self.dist,
                  asymmetric=self.asymmetric, max_vol_multiple=self.max_vol_multiple,
                  periods_per_year=self.periods_per_year)
        try:
            m.fit(self.window_[idx])
        except Exception:  # a degenerate resample: fall back to the point estimate
            return self
        m.mean_log_return_, m.mu_ = self.mean_log_return_, self.mu_  # drift from the real window
        m.sample_sigma_ = self.sample_sigma_
        m.sigma2_next_ = m.filtered_next_variance(self.window_)
        m.max_var_ = m.max_vol_multiple**2 * max(m.sample_sigma_**2, m.sigma2_next_)
        return m

    def simulate(self, S0: float, horizon: int, n_paths: int, rng: np.random.Generator) -> np.ndarray:
        if not hasattr(self, "window_"):
            raise RuntimeError("garch_pu must be fit() before simulate()")
        _validate_sim_args(S0, horizon, n_paths, rng)
        n, H = int(n_paths), int(horizon)
        z = rng.standard_normal((n, H))  # the same normals garch / gbm use
        out = np.empty((n, H + 1))
        hit = np.zeros(n, dtype=bool)
        self.batch_models_ = []
        for rows in np.array_split(np.arange(n), min(self.n_batches, n)):
            m = self._refit(rng)
            self.batch_models_.append(m)
            zb = z[rows]
            if m.dist == "t":
                zb = zb * np.sqrt((m.nu_ - 2.0) / rng.chisquare(m.nu_, zb.shape))
            out[rows], hit[rows] = m._run(S0, zb)
        self.cap_path_share_ = float(hit.mean())
        return out


class GARCHVolOfVol(GARCH):
    """GARCH(1,1)-t with an uncertain long-run volatility level (``garch_vov``).

    Each path gets its own omega_k = omega * exp(vov * xi_k - vov^2 / 2),
    xi_k ~ N(0, 1), so E[omega_k] = omega. Every path starts from the same
    current conditional variance (today's volatility is known) but mean-
    reverts to its own long-run level. This widens the distribution of
    future realized variance, mostly at long horizons: with persistence p,
    the weight of the long-run level in the h-day variance is about
    1 - (1 - p^h) / (h (1 - p)). ``vov`` was chosen on NVDA, AMD and SMH
    only (RESULTS.md, Stage 3). Everything else is ``GARCH``; xi is drawn
    after the shared shocks, so common random numbers with ``garch`` are kept.
    """

    def __init__(self, *args, vov: float = 0.5, **kw):
        super().__init__(*args, **kw)
        if not vov >= 0:
            raise ValueError("vov must be >= 0")
        self.vov = float(vov)

    def simulate(self, S0: float, horizon: int, n_paths: int, rng: np.random.Generator) -> np.ndarray:
        if not hasattr(self, "sigma2_next_"):
            raise RuntimeError("garch_vov must be fit() before simulate()")
        _validate_sim_args(S0, horizon, n_paths, rng)
        n, H = int(n_paths), int(horizon)
        z = self._shocks(rng, n, H)
        xi = rng.standard_normal(n)
        omega = self.omega_ * np.exp(self.vov * xi - 0.5 * self.vov**2)
        out, hit = self._run(S0, z, omega=omega)
        self.cap_path_share_ = float(hit.mean())
        return out


class Bootstrap(Simulator):
    """Resample the fit window's daily log returns.

    - ``block=False``: iid bootstrap; every step draws one window return
      uniformly at random. Keeps the window's fat tails and skew but no
      volatility clustering.
    - ``block=True``: stationary bootstrap (Politis & Romano 1994). Paths
      are built from blocks of consecutive window returns with geometric
      lengths of mean ``block_size`` (default round(n^(1/3))), wrapping
      around the window's end, so short-range clustering is kept.

    ``drift``: ``"historical"`` resamples the raw returns; ``"zero"`` and
    ``"risk_free"`` resample demeaned returns plus a constant chosen so that
    E[exp(step)] is 1 (or exp(r / 252)) under the window's empirical
    distribution: an exact martingale for the iid bootstrap.
    """

    def __init__(self, drift: str = "historical", risk_free_rate: float = 0.04, block: bool = False,
                 block_size: float | None = None, periods_per_year: int = TRADING_DAYS_PER_YEAR):
        if drift not in DRIFTS:
            raise ValueError(f"drift must be one of {DRIFTS}, got {drift!r}")
        if block_size is not None and not block_size >= 1:
            raise ValueError("block_size must be >= 1")
        self.drift = drift
        self.risk_free_rate = float(risk_free_rate)
        self.block = bool(block)
        self.block_size = None if block_size is None else float(block_size)
        self.periods_per_year = int(periods_per_year)

    def fit(self, log_returns) -> "Bootstrap":
        r = np.asarray(log_returns, dtype=float)
        r = r[np.isfinite(r)]
        if r.size < 20:
            raise ValueError("need at least 20 finite log returns to bootstrap")
        self.n_obs_ = int(r.size)
        self.mean_log_return_ = float(r.mean())
        self.sigma_ = float(r.std(ddof=1))
        if self.drift == "historical":
            self.returns_ = r.copy()
        else:
            x = r - self.mean_log_return_
            self.returns_ = x + _drift_constant(self.drift, self.risk_free_rate, self.periods_per_year,
                                                np.mean(np.exp(x)))
        self.sorted_returns_ = np.sort(self.returns_)
        self.block_size_ = (self.block_size if self.block_size is not None
                            else float(max(1, round(self.n_obs_ ** (1 / 3)))))
        return self

    def _block_indices(self, rng, n, H):
        m = self.n_obs_
        p_new = 1.0 / self.block_size_
        starts = rng.integers(0, m, size=(n, H))
        new = rng.random((n, H)) < p_new
        new[:, 0] = True
        idx = np.empty((n, H), dtype=np.int64)
        idx[:, 0] = starts[:, 0]
        for t in range(1, H):
            idx[:, t] = np.where(new[:, t], starts[:, t], (idx[:, t - 1] + 1) % m)
        return idx

    def simulate(self, S0: float, horizon: int, n_paths: int, rng: np.random.Generator) -> np.ndarray:
        if not hasattr(self, "returns_"):
            raise RuntimeError("Bootstrap must be fit() before simulate()")
        _validate_sim_args(S0, horizon, n_paths, rng)
        n, H = int(n_paths), int(horizon)
        if self.block:
            steps = self.returns_[self._block_indices(rng, n, H)]
        else:
            steps = _empirical_draws(self.sorted_returns_, rng.standard_normal((n, H)))
        out = np.empty((n, H + 1))
        out[:, 0] = S0
        out[:, 1:] = S0 * np.exp(np.cumsum(steps, axis=1))
        return out

    @property
    def annual_volatility(self) -> float:
        return self.sigma_ * np.sqrt(self.periods_per_year)

    @property
    def annual_log_drift(self) -> float:
        return float(self.returns_.mean()) * self.periods_per_year

    @property
    def drift_standard_error(self) -> float:
        return self.sigma_ / np.sqrt(self.n_obs_) * self.periods_per_year


def make_simulator(model: str, drift: str = "historical", risk_free_rate: float = 0.04, **kw) -> Simulator:
    """Build an unfitted simulator by name ("gbm" or "garch").

    Extra keyword arguments go to the simulator's constructor; an option the
    simulator does not take (e.g. ``dist`` for GBM) raises ``TypeError``.
    """
    if model == "gbm":
        return GBM(drift=drift, risk_free_rate=risk_free_rate, **kw)
    if model == "gbm_t":
        return GBMT(drift=drift, risk_free_rate=risk_free_rate, **kw)
    if model == "jump":
        return MertonJump(drift=drift, risk_free_rate=risk_free_rate, **kw)
    if model == "garch":
        return GARCH(drift=drift, risk_free_rate=risk_free_rate, **kw)
    if model == "garch_earn":
        return GARCHEarn(drift=drift, risk_free_rate=risk_free_rate, **kw)
    if model == "fhs":
        return FHS(drift=drift, risk_free_rate=risk_free_rate, **kw)
    if model == "bootstrap":
        return Bootstrap(drift=drift, risk_free_rate=risk_free_rate, block=False, **kw)
    if model == "block_bootstrap":
        return Bootstrap(drift=drift, risk_free_rate=risk_free_rate, block=True, **kw)
    if model == "garch_pu":
        return GARCHParamUncertainty(drift=drift, risk_free_rate=risk_free_rate, **kw)
    if model == "garch_vov":
        return GARCHVolOfVol(drift=drift, risk_free_rate=risk_free_rate, **kw)
    if model == "garch_earn_emp":
        return GARCHEarnEmpirical(drift=drift, risk_free_rate=risk_free_rate, **kw)
    raise ValueError(f"model must be one of {ALL_MODELS}, got {model!r}")
