# mc-stock-forecast

**How wide should the range for NVIDIA's share price be 5, 20 and 60 trading days from now, and
which model gets that range right?**

This project forecasts the *distribution* of future stock prices with Monte Carlo simulation and
then tests, honestly, whether those distributions were right. It runs eight models through a
walk-forward backtest on 25 years of NVDA, AMD and SMH (a semiconductor ETF). Each model is scored
with proper scoring rules and calibration tests, and compared against what the options market
prices. The conclusions were then checked **once, out of sample**, on 8 held-out tickers frozen in
advance (INTC, QCOM, MU, TXN, JPM, KO, XOM, SPY).

## Key findings

- **Out of sample, GARCH wins at 5 days.** On 8 held-out tickers, frozen before they were tested,
  GARCH-type models beat GBM's CRPS by about **2.6%** (1.3–1.6% on NVDA, AMD and SMH). That is
  significant on 7 of 8 even after a Holm correction for multiple tests; XOM passes only the looser
  false-discovery-rate test. Their VaR breaches don't cluster either: constant-volatility models
  fail the Christoffersen independence test on 5–6 of 11 tickers, GARCH-type models on 1–2.
- **Longer horizons are weaker than they first looked.** At 20 days GARCH-type models are better
  on average on the holdout (about 1.6–2%), but at most 2 of 8 tickers survive Holm (4–5 survive
  the false-discovery-rate test). The main study's "60-day bands are too narrow" did not replicate on
  the holdout (the 90% band covers 0.91 there). It came from NVDA, AMD and SMH out-running a
  zero-drift median, and the two widening fixes I tried made the holdout scores worse.
- **Earnings weeks are the open problem.** On the holdout, plain GARCH-t's 90% band caught 0.71 of
  outcomes in weeks with an earnings report. `garch_earn` (a jump on scheduled earnings days) lifts
  that to 0.86 (NVDA/AMD: 0.66 → 0.87). But the 95% VaR is still breached about 7% of the time
  (AMD 10%, target 5%), and drawing the jumps from 25 years of past reports did not fix it.

![NVDA 60-day forecast fan chart](docs/img/forecast_fan.png)

*Default model (GARCH(1,1) with Student-t shocks, zero drift): the median, 25–75% and 5–95% bands
for the next 60 trading days, with 30 sample paths and the last 120 days of history.*

## The question, and what this is not

It is **not** a "will NVDA go up?" model. The goal is calibrated uncertainty: a 90% band should
contain the outcome 90% of the time, and a 5% Value-at-Risk should be breached 5% of the time. Not
more and not less. That is what risk limits, option pricing and position sizing need.

## Why Monte Carlo can't predict direction

A simulation returns only what it is given. The one directional input is the drift, the expected
daily return, and it cannot be estimated usefully:

- NVDA's daily volatility is about 3%. Over a 500-day window, the standard error of the sample mean
  is 3%/√500, which is **about ±35% a year**. That is larger than any plausible true drift, so the
  "historical drift" is mostly noise. Extrapolating it states a confident view on direction that
  the data cannot support.
- Volatility, by contrast, *is* forecastable: big moves cluster, and GARCH models exploit that.

So the default is **zero drift** (a martingale: today's price is the expected future price), and
the forecast prints the drift's standard error whenever `--drift historical` is chosen. In the
backtest, historical drift sometimes scores better. That happens only because NVDA, AMD and SMH
were picked after they had already risen enormously (see Limitations).

## Models

All eight share one contract, `fit(log_returns) -> self` and
`simulate(S0, horizon, n_paths, rng) -> (n_paths, horizon + 1)` prices, and are built by
`make_simulator`.

| model | idea | fitted from (the 500 daily returns before the forecast date) |
|---|---|---|
| `gbm` | geometric Brownian motion: constant volatility, normal returns | sample sd |
| `gbm_t` | GBM with fat-tailed Student-t shocks | sd + degrees of freedom by profile maximum likelihood |
| `jump` | Merton jump-diffusion | returns beyond 3σ become Poisson jumps (iterative, truncation-corrected) |
| `garch` | GARCH(1,1)-t: volatility clusters and mean-reverts | maximum likelihood (`arch`) |
| `garch_earn` | `garch` + a jump on scheduled earnings days | jump size from past earnings-day moves in the window |
| `fhs` | filtered historical simulation: GARCH volatility, empirical shocks | GARCH fit + resampled standardized residuals |
| `bootstrap` | resample past daily returns | the window itself |
| `block_bootstrap` | resample blocks of consecutive days (stationary bootstrap) | the window itself |

GARCH-type paths have their simulated variance capped at 25 × max(sample variance, today's
conditional variance), to stop rare runaway paths (see Limitations).

## How the backtest works

- **Walk-forward, no look-ahead.** Every 5 trading days (e.g. 1,301 dates for NVDA since 2001), each
  model is re-fit on the 500 daily returns ending at that day's close. It simulates 2,000 paths and
  is scored against the realized price 5, 20 and 60 days later. Tests change every price after a
  cut-off and assert that no forecast made before it moves. The earnings jump uses only earnings
  days already inside the fit window.
- **Shared draws.** At each date every model is driven by the same random numbers (common random
  numbers), so differences between models are not simulation noise.
- **Scoring.**
  - **CRPS** of log(S_T/S0): a proper scoring rule for the whole distribution. Lower is better;
    mean and median are reported.
  - **Coverage** of the 50% and 90% bands.
  - **PIT** histograms.
  - The **95% VaR** breach rate, with a Kupiec test.
- **Diebold-Mariano with HAC variance.** Forecasts made 5 days apart with a 20-day horizon overlap,
  so their score differences are autocorrelated. A plain t-test would overstate significance, so
  model comparisons use a Diebold-Mariano test with Newey-West variance over all dates.
- **Independent origins.** Calibration tests use only non-overlapping forecasts. Any result built on
  fewer than 150 independent forecasts is marked ⚠ in [RESULTS.md](RESULTS.md).

## Results

![CRPS vs GBM, development vs holdout](docs/img/holdout_crps.png)

*The bars are the mean CRPS change against GBM (zero drift) over the development tickers (blue)
and the 8 held-out tickers (orange); each dot is one ticker. Filled dots are significant after a
Holm correction. The 5-day gain is bigger out of sample and survives the correction almost
everywhere. At 20 days most tickers lose significance, and at 60 days there is nothing to claim.*

![CRPS vs GBM by model and horizon](docs/img/crps_vs_gbm.png)

All differences below are CRPS against GBM with zero drift, averaged over NVDA, AMD and SMH (zero
drift throughout; negative = better):

| horizon | best model | CRPS vs GBM | runners-up | can we tell them apart? |
|---|---|---:|---|---|
| 5 days | `garch_earn` | −1.6% | `fhs` −1.3%, `garch` −1.2% | yes: GARCH-type gains are significant on all three tickers |
| 20 days | `fhs`, `garch_earn`, `garch` | −0.6% to −0.7% | `block_bootstrap` −0.5% | barely: significant on SMH only |
| 60 days ⚠ | none | within ±0.3% | | no: about 100 independent periods per ticker |

Calibration, averaged over the three tickers (targets: cov50 0.50, cov90 0.90, VaR 0.05):

| model | 5d cov50 / cov90 / VaR | 20d cov50 / cov90 / VaR | 60d cov50 / cov90 / VaR |
|---|---|---|---|
| `gbm` | 0.56 / 0.91 / 4.5% | 0.53 / 0.90 / 4.4% | 0.47 / 0.88 / 4.1% |
| `garch` | 0.49 / 0.89 / 5.0% | 0.48 / 0.88 / 4.6% | 0.43 / 0.86 / 4.5% |
| `garch_earn` | 0.50 / 0.90 / 4.7% | 0.49 / 0.89 / 4.2% | 0.44 / 0.88 / 4.1% |

At 5 days GBM's bands are too wide in calm periods (its 50% band holds 56% of outcomes), while
GARCH adapts to the current volatility level. Everything is somewhat too narrow at 60 days on these
three tickers, but not on the held-out ones (GARCH-t's 60-day 90% band covers 0.91 there): the
shortfall here is NVDA, AMD and SMH out-running a zero-drift median. See
[RESULTS.md](RESULTS.md), Stages 1 and 3.

![Interval calibration for NVDA](docs/img/calibration.png)

## The earnings finding

Quarterly earnings move NVDA and AMD about 3.5× more than an ordinary day (mean absolute move of
7.6% and 8.2% on reaction days, against 2.2% and 2.5%). No standard model knows when earnings are
coming. In 5-day windows that contain an earnings day, their 90% bands caught only **0.62–0.73** of
outcomes, and the 95% VaR was breached 12–20% of the time.

`garch_earn` adds one jump on each scheduled earnings day. Its size is estimated only from earnings
days already in the fit window:

![90% coverage with and without earnings](docs/img/earnings_coverage.png)

| 5-day windows with earnings | 90% band coverage | VaR breaches (target 5%) |
|---|---|---|
| NVDA: GARCH-t → `garch_earn` | 0.67 → **0.90** | 12.5% → **4.2%** |
| AMD: GARCH-t → `garch_earn` | 0.65 → **0.85** | 19.4% → **10.2%** |

This fixes NVDA and halves the problem on AMD. Each subgroup has only about 97 independent
forecasts (⚠), but the effect is far larger than the noise.

## Options market vs the model

`mcf iv` pulls the live NVDA option chain. It inverts Black-Scholes on bid/ask mids to get
at-the-money implied vol, and compares the implied spread of returns with the model's:

![Options vs GARCH-t](docs/img/iv_vs_garch.png)

| horizon (expiry) | options: sd of log return | GARCH-t | ratio |
|---|---:|---:|---:|
| 5 days (Dec 4) | 11.7% | 16.1% | 1.37 |
| 19 days (Dec 24) | 18.1% | 23.9% | 1.32 |
| 56 days (Feb 19) | 27.4% | 30.8% | 1.12 |

After NVDA's recent sharp drop, GARCH-t expects roughly a third more short-term volatility than the
market does, converging at longer horizons. For the next earnings report (2027-02-25) the
term-structure bump implies a **5.7%** one-sd move. That compares with `garch_earn`'s 4.4%, fitted
from past reports, and a realized 5.2% rms over NVDA's last eight. The table is a single snapshot of
the 2026-11-27 closing quotes, not a backtest.

## Limitations

- **NVDA was chosen in hindsight.** It, AMD and SMH are among the best-performing stocks of the
  period, which is why historical drift sometimes "wins" the backtest.
- **Survivorship.** The holdout is 8 large caps that survived from 2001 to today. Neither sample
  contains a stock that collapsed or was delisted, which is exactly where volatility models are
  most tested. A fair test would use a universe chosen at each date.
- **The 60-day narrowness didn't replicate.** On NVDA, AMD and SMH, GARCH-t's 60-day 90% bands
  covered only about 0.86; on the holdout they covered 0.91. The shortfall was those three stocks' run
  against a zero-drift median, not the variance model. Every 60-day result also rests on only
  100–190 independent periods per ticker.
- **The drift is noise.** Its standard error over 500 days is about ±35% a year for NVDA. The
  default zero drift avoids the problem rather than solving it.
- **Many tests.** The project reports 822 Diebold-Mariano tests. RESULTS.md gives Holm and
  Benjamini-Hochberg adjusted p-values. The claims above are stated after adjustment, but the
  per-table p-values are raw.
- **The variance cap is a safeguard, not a model.** Heavy-tailed GARCH fits can send a few
  simulated paths to absurd prices. AMD in 2016 reached 10²⁰ × S0 before the cap was extended to
  every fit. The cap binds on 0.6% of paths on average, but on more than 1% of paths at up to 13% of
  AMD forecast dates, and it trims the most extreme tail by design.
- **Earnings data** come from Yahoo (about 100 reports per ticker back to 2002, kept unedited in
  CSVs). `garch_earn` estimates the jump size from only about 8 past reports per window. Earnings-week
  VaR is still breached about 7% of the time out of sample (AMD 10%). Using every past report
  instead (`garch_earn_emp`) did not help, so the tail of earnings moves is fatter than a ticker's
  own history suggests.
- **`garch_earn` was designed in-sample**, after the earnings-week failure showed up on NVDA and
  AMD. The holdout confirms its coverage gain out of sample (7 of 7 tickers). But its overall 5-day
  lead over plain GARCH-t shrinks there to a small edge, which after adjustment is significant
  only on INTC and QCOM.
- **Optional models that failed out of sample** (`garch_pu`, `garch_vov`, `garch_earn_emp`) are kept
  for reproducibility and documented in RESULTS.md. They are not recommended.
- **`garch_earn` assumes earnings dates are known in advance.** That holds for scheduled reports,
  but not for unscheduled news.
- Also: daily closes only, yfinance data quality, and no trading costs or strategy. This measures
  forecast quality, not profit.

## Run it

```bash
pip install -e ".[dev]"
```

```bash
mcf forecast --ticker NVDA --horizon 5 20 60
```

```bash
mcf backtest --ticker NVDA --model gbm garch garch_earn
```

```bash
mcf study
```

```bash
mcf study --holdout
```

```bash
mcf multitest
```

```bash
mcf iv --ticker NVDA
```

```bash
mcf charts
```

```bash
pytest
```

- `forecast`: percentile bands, P(S_T > K) and VaR for each horizon, plus a fan chart and
  histograms. Options: `--model`, `--drift {zero,historical,risk_free}`, `--window`, `--asof
  YYYY-MM-DD` (only data strictly before that date), `--strike`, `--seed`.
- `backtest`: the walk-forward evaluation for chosen models and drifts.
- `study`: every model × drift on NVDA, AMD and SMH. It adds the earnings split, fit-window
  sensitivity (500/1000/2000 days) and cap statistics, writing them to `outputs/study/`. The full
  write-up, including every table and the decisions made along the way, is in
  [RESULTS.md](RESULTS.md).
- `study --holdout`: the same study, once, on the frozen held-out tickers (`outputs/holdout/`).
- `multitest`: Holm and Benjamini-Hochberg adjustment of every reported Diebold-Mariano test, plus
  the development-vs-holdout chart.
- `iv`: the options comparison above.
- `charts`: regenerates `docs/img/` from the study and iv outputs.

Prices are split-adjusted Yahoo closes (NVDA split 4:1 in 2021 and 10:1 in 2024), cached in
`data/`. The adjustment is checked against Yahoo's own split history. Everything is seeded and
reproducible.

## Layout

```
src/mcf/
  data.py        prices, splits, gaps, earnings dates, option chains
  simulators.py  the eight models
  metrics.py     CRPS, PIT, Kupiec, coverage, Diebold-Mariano, Black-Scholes / implied vol
  backtest.py    walk-forward engine, calibration summaries, earnings split, window comparison
  plots.py       fan chart, histograms, calibration and report charts
  cli.py         mcf forecast | backtest | study | iv | charts
tests/           pytest suite on synthetic data (plus one real-AMD regression fixture)
```
