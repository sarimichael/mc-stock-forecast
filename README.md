# mc-stock-forecast

Probabilistic stock price forecasting with Monte Carlo simulation. The goal is
calibrated distributions of future prices, not point predictions of direction.

## Install

```bash
pip install -e ".[dev]"
```

## Usage

```bash
mcf forecast --ticker NVDA --horizon 5 20 60 --paths 10000 --strike 180
```

Defaults: ticker NVDA, model GARCH(1,1)-t, zero drift (a martingale: no view
on direction), horizons 5/20/60 trading days, fit on the last 500 daily log
returns, seed 42. `--drift historical` extrapolates the window's mean return,
a directional view estimated with large error (over 500 days, one standard
error is roughly ±30-40%/yr for NVDA); the forecast then prints that error. For each horizon it prints
percentile bands (5/25/50/75/95) of the price, P(S_T > K) with its Monte Carlo
standard error, and the 95% Value-at-Risk of holding one share. It writes a fan
chart and one terminal-price histogram per horizon to `outputs/`. Downloads
are cached in `data/`. Comparison tickers: AMD, SMH.

Prices are yfinance adjusted closes, so NVDA's 4:1 (2021) and 10:1 (2024)
splits are already folded in. A warning is raised if any one-day move looks
like an unadjusted split, if trading days are missing, or if fewer than 250
returns are available.

Options: `--model {gbm,gbm_t,jump,garch,garch_earn,fhs,bootstrap,block_bootstrap}` (default gbm), `--drift {historical,zero,risk_free}`, `--risk-free 0.04`,
`--window N` (0 = all history), `--seed`, `--asof YYYY-MM-DD` (forecast as of a
past date; only closes strictly before it are used), `--refresh` (ignore the
cache), `--no-plots`.

## Models

- **gbm**: geometric Brownian motion, constant volatility from the fit window.
- **gbm_t**: GBM with Student-t shocks scaled to the window's sample variance;
  the degrees of freedom are a profile maximum-likelihood fit (2.05 to 500).
- **jump**: Merton jump-diffusion. Window returns beyond 3 standard deviations
  (re-estimated iteratively on the remaining days) are jumps; their rate, mean
  and spread give Poisson-normal jumps on top of a Gaussian diffusion.
- **garch**: GARCH(1,1) with Student-t shocks (`--dist normal` for Gaussian,
  `--asymmetric` for GJR, where drops raise volatility more than rallies).
  Volatility starts from its current level and mean-reverts toward the
  long-run level. Heavy-tailed fits can blow up a few paths (AMD 2016 reached
  1e20 x S0), so for every fit the simulated variance is capped at 25 x
  max(sample variance, the conditional variance at the origin): post-crash
  volatility is kept in full on day one, and only runaway paths are stopped.
  The backtest records non-stationary and non-converged fits and how often the
  cap binds.
- **garch_earn**: `garch` plus a normal jump on every known earnings reaction
  day inside the horizon; the jump's variance is the average excess of past
  earnings-day squared returns (inside the fit window, so before the origin)
  over GARCH's conditional variance. Earnings dates come from
  `data/earnings/TICKER.csv`; without them it is plain `garch`.
- **fhs**: filtered historical simulation: GARCH(1,1)-t volatility (same fit,
  options and cap rule as `garch`) with shocks resampled from the window's
  standardized residuals, so their empirical skew and tails are kept.
- **bootstrap**: iid resampling of the fit window's daily log returns (keeps
  their fat tails and skew, not their volatility clustering).
- **block_bootstrap**: stationary block bootstrap (Politis & Romano) of the
  window returns, geometric block lengths with mean `--block-size` (default
  round(window^(1/3)), 8 days for 500), so short-range clustering is kept.

## Backtest

```bash
mcf backtest --ticker NVDA
```

Rolling-origin calibration check. Every `--step` trading days (default 5) a
fresh model is fit on the `--window` returns ending at that close (no
look-ahead), simulated forward, and scored against the realized price at each
horizon. Every combination of `--model` (default: gbm garch) and `--drift`
(default: historical) is compared, using the same random draws at every
origin (seeded by origin, so a forecast does not depend on which other origins
are run). With more than one model, a paired CRPS comparison against the first
model is printed: a Diebold-Mariano test over all origins with a Newey-West
(HAC) variance, since overlapping forecasts give autocorrelated differences.

Reported per horizon and model:

| column | meaning | target |
|---|---|---|
| cov50, cov90 | share of realized prices inside the 25–75 / 5–95 bands | 0.50, 0.90 |
| VaR95 | share of losses beyond the 95% VaR, all origins | 0.05 |
| VaR95ind | the same on the non-overlapping origins kupiec_p tests | 0.05 |
| kupiec_p | Kupiec test that the VaR rate is 5% | p-value (see below) |
| pit_mean, pit_sd | moments of the PIT values; sd above target = bands too narrow | 0.50, 0.289 |
| ks_p | KS test that PIT values are uniform | p-value (see below) |
| CRPS, CRPSmed | mean and median CRPS of log(S_T / S0), the overall score | lower is better |

A small p-value is evidence of miscalibration; p > 0.05 is only a failure to
reject, not evidence of calibration. With a 60-day horizon there are only about
100 non-overlapping NVDA origins, so these tests have little power, and a run
prints a dozen or more p-values with no multiple-testing adjustment. Read the
coverage and PIT columns as effect sizes alongside them.

Overlapping forecasts are correlated, so the tests (kupiec_p, ks_p) use only
origins at least one horizon apart (`n_ind`). For GARCH, the share of
non-stationary and non-converged fits and how often the variance cap bound are printed and
recorded per origin. Outputs: records and summary
CSVs, a PIT histogram grid and a calibration curve in `outputs/`.

## Study

```bash
mcf study
```

Runs every model with historical and zero drift on NVDA, AMD and SMH and
writes `outputs/study/tables.md` plus CSVs:

1. main results per ticker and horizon (window 500), with Diebold-Mariano
   CRPS comparisons against GBM-historical and a cross-ticker ranking;
2. NVDA and AMD split into forecast windows with and without an earnings
   reaction day (dates from yfinance, kept in the editable
   `data/earnings/TICKER.csv`, columns `date,time` in New York time; an
   announcement at or after 16:00 reacts the next trading day);
3. fit-window sensitivity (500/1000/2000) on the origins all windows share;
4. how often the GARCH volatility cap binds.

Rows resting on fewer than 150 non-overlapping origins are marked ⚠.
Results of the last run are written up in `RESULTS.md`.

## Tests

```bash
pytest
```
