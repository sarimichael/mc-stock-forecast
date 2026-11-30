# Results: model comparison on NVDA, AMD and SMH

Produced by `mcf study`: 8 models (gbm, gbm_t, jump, garch, garch_earn, fhs, bootstrap,
block_bootstrap) × historical and zero drift; origins every 5 trading days; 2,000 paths; seed 42;
fit window 500 for the main results; prices through 2026-11-27. CRPS is scored on log(S_T/S0),
and both mean and median CRPS over origins are reported. Raw records are in `outputs/study/`
(gitignored); the tables below are copied from `outputs/study/tables.md`. **⚠ marks any result
resting on fewer than 150 non-overlapping (independent) origins.** That covers every 60-day result
for NVDA (108) and SMH (102), every earnings-window subgroup (96–98), and the "no earnings" 60-day
subgroups (5–7).

## Holdout tickers (out-of-sample)

### Frozen holdout list (written 2026-11-30, before any holdout run)

This list and the protocol below were committed before any holdout backtest was run or any
holdout earnings dates were downloaded. Nothing in the models, settings or metrics may be changed
because of holdout results.

| ticker | why it is in the holdout |
|---|---|
| INTC | semiconductor without NVDA's run (long decline since 2020) |
| QCOM | semiconductor without NVDA's run |
| MU | semiconductor without NVDA's run (memory cycle) |
| TXN | semiconductor without NVDA's run (analog, lower volatility) |
| JPM | non-tech: bank, a different volatility level, 2008 crisis |
| KO | non-tech: low-volatility consumer staple |
| XOM | non-tech: energy, commodity-driven volatility |
| SPY | index ETF: no single-company earnings |

Protocol, fixed in advance:
- Same study as the main run: `mcf study` with all 8 models, horizons 5/20/60, fit window 500,
  origins every 5 trading days, 2,000 paths, seed 42 (shared draws), GARCH-t symmetric, default
  block length, same cap. Drift: **zero** only (the default), so the baseline is gbm-zero.
- History from about 2001, like the main study: first origin 2001-01-16 (NVDA's first origin),
  prices through the latest close.
- Same metrics: mean and median CRPS of log(S_T/S0), 50/90% coverage, PIT, 95% VaR with Kupiec,
  Diebold-Mariano with Newey-West variance against gbm-zero, ⚠ when there are fewer than 150
  non-overlapping origins.
- Earnings dates come from the same source as NVDA/AMD (yfinance, up to 100 reports), written
  unedited to `data/earnings/`. SPY has no earnings, so `garch_earn` is N/A there and no dates are
  invented.
- Later stages may evaluate a new variant on these tickers **once**, after it has been chosen on
  NVDA/AMD/SMH only.
- Disclosure: a price file for MU was downloaded once in this repo's first session (when MU was a
  comparison ticker for SNDK), for a CLI smoke test only. No model or setting was chosen with it.

## Decisions made

- Bootstrap is two model names: `bootstrap` (iid) and `block_bootstrap` (stationary bootstrap of Politis & Romano, geometric block lengths). Default mean block length is round(n^(1/3)) of the fit window (8 for 500 days), set with `--block-size`.
- iid bootstrap draws each return through the inverse empirical CDF of the same standard normals GBM uses (sorted returns[floor(Phi(z) * n)]). That is exactly uniform resampling, and it keeps common random numbers with GBM/GARCH. The block bootstrap cannot share draws (its draws are block starts), so it has independent noise against the other models.
- Drift for resampling models: `historical` resamples the raw returns; `zero` and `risk_free` demean them and add the constant c that makes E[exp(step)] = 1 (or exp(r/252)) under the empirical distribution, so `zero` is an exact martingale for the iid bootstrap and an approximate one for the block bootstrap.
- gbm_t: the mean and variance are fixed at the sample mean and variance; the degrees of freedom ν are the profile maximum-likelihood estimate of a unit-variance-scaled Student-t, searched over 2.05 ≤ ν ≤ 500 (the same lower bound arch uses). Shocks are z·sqrt((ν−2)/χ²_ν), built from the same normals as GBM. `zero`/`risk_free` use the −σ²/2 correction. That is only approximate for t shocks, whose exponential moment is formally infinite, the same as GARCH-t.
- jump (Merton): "beyond 3 sigma" is applied iteratively. Days with |r − mean| > 3σ are jumps; σ and the mean are re-estimated on the other days, and the loop repeats (at most 20 passes) until the set stops changing. The diffusion σ is corrected for truncation at ±3σ (dividing the variance by 0.9733). Jump sizes are N(μ_J, s_J²), with μ_J = mean(jump-day r − diffusion mean) and s_J² = max(var(jump-day r) − σ_d², 0); λ = jump days / window days. Known biases, left as asked: jumps smaller than 3σ are missed (λ biased low), and about 0.27% of ordinary days are misclassified as jumps. Drift uses the exact Merton compensator, so `zero` is a martingale.
- fhs: the volatility comes from the same GARCH(1,1) fit as `garch` (t likelihood by default; `--dist` and `--asymmetric` apply). The standardized residuals ε_t/σ_t are re-standardized to mean 0 and variance 1, so the simulated variance follows the GARCH forecast exactly, and they are resampled iid through the inverse empirical CDF of the shared normals (common random numbers kept). The volatility cap rule is unchanged: it applies only to non-stationary fits. `zero` drift uses −σ_t²/2 per step, which is approximate for empirical shocks.
- Earnings dates: `data/earnings/TICKER.csv` (columns `date,time`, New York time) is the editable source of truth. If it exists it is used; otherwise yfinance `get_earnings_dates(limit=100)` (Yahoo's maximum, about 25 years back to 2002) is downloaded and written there. `refresh` re-downloads. `.gitignore` now ignores `data/*` but keeps `data/earnings/`, so the curated CSVs are committed while price caches stay out of git.
- Earnings reaction day: an announcement before 16:00 New York reacts that trading day; at or after 16:00, or with no time given, it reacts the next trading day (NVDA and AMD report after the close). A forecast window (origin, origin + h] "has earnings" if a reaction day falls inside it. Windows outside the span of known earnings dates (before the first listed announcement, or after the last one when no later announcement is scheduled) are left unclassified and excluded from the split.
- The earnings flag is assigned after the fact for evaluation only; the forecasts themselves don't use it. Earnings dates are scheduled in advance, so conditioning on them is not look-ahead.
- The study is a new CLI command, `mcf study`, kept in cli.py (no new module, to stay within the CLAUDE.md layout). It runs each (ticker, window) backtest in its own process (4 workers) and writes records, summary CSVs and `tables.md` to `outputs/study/`.
- Settings: all seven models × {historical, zero} drift = 14 variants; origins every 5 trading days; 2,000 paths; seed 42; GARCH options at their defaults (t shocks, symmetric); block bootstrap at its default block length.
- Window sensitivity compares windows 500/1000/2000 only on the origins all three share. Origins start once 2,000 days of history exist, so the 500-day numbers in that table cover a shorter, later span than the main 500-day results.
- "Best model" at a horizon is the variant with the lowest CRPS relative to GBM-historical, averaged with equal weight over NVDA, AMD and SMH (window 500, all origins). CRPS is the proper scoring rule for the whole distribution. Coverage and VaR rates are reported next to it as calibration checks.
- Low-sample flag: any row resting on fewer than 150 non-overlapping origins is marked "⚠".

### Follow-up: cap fix, garch_earn, defaults, implied vol, README

- Variance cap (Part 1): "current conditional variance" means the one-step-ahead GARCH variance at the origin (σ²_{T+1|T}). The cap is 25 × max(sample variance, σ²_{T+1|T}) for every GARCH and FHS fit, stationary or not, so it never binds on day one. This replaces the "non-stationary fits only" rule, which let AMD 2016–17 explode.
- The AMD regression test uses a committed fixture, `tests/data/amd_returns_2013_2017.csv`: 1,000 real AMD daily log returns from Yahoo, 2013-08-19 to 2017-08-07, which contain the +52% day. It replays the backtest's exact draws for the two worst origins (fhs, window 500, 2016-08-23; garch, window 1000, 2017-08-07). The pass condition is max S_60/S0 < 100 and 99th percentile < 5. Before the fix these were 1.6·10²⁰ and 2.5·10¹¹; after it, 64 and 39.
- CRPS is now scored on log(S_T/S0) everywhere (records column `crps_log`; the old `crps_rel` on S_T/S0 is gone), and the median over origins is reported next to the mean. A simulated price that underflows to 0 is floored at the smallest positive float before the log. Numbers from the first study (S_T/S0 scale) are not comparable with the new ones.
- garch_earn (Part 2): GARCH-t (same fit, options and cap as `garch`) plus an independent N(0, s_J²) log-return jump on every known earnings reaction day inside the horizon. s_J² = max(mean over past earnings days of (r_E − mean)² − σ²_E, 0), where σ²_E is GARCH's conditional variance for that day. Only earnings days inside the fit window are used, so the estimate uses data strictly before the origin and fits the fit(log_returns) contract. That is about 8 events for a 500-day window and 16 for 1,000.
- The GARCH part is fit on the full window, earnings days included. I did not strip earnings days out (that would break the recursion), so GARCH already reacts somewhat after an earnings spike; the jump adds variance on the event day itself. The jump does not feed into the variance recursion, so a single earnings move does not inflate the simulated post-event volatility. With `zero`/`risk_free` drift the jump step carries −s_J²/2, which makes it an exact martingale for normal jumps.
- Context: earnings reaction days and the trading calendar are passed to the constructor (`earnings_days`, `trading_days`), and fit() reads dates from the returns' DatetimeIndex. The backtest now passes date-indexed returns. Future steps are mapped to dates with the price index (the exchange calendar, known in advance), extended with weekdays beyond the last price, so live forecasts treat holidays as trading days. Future earnings dates come from the published schedule (yfinance lists announced and estimated dates); using them is not look-ahead, because they are scheduled before the origin, though a 60-day-ahead date may only be an estimate at the time.
- Tickers with no earnings data (SMH is an ETF): garch_earn has no events and is identical to garch.
- Defaults (Part 3): `mcf forecast` now defaults to `--model garch --drift zero`. `mcf backtest` defaults to `--drift zero` but keeps `--model gbm garch`, because a backtest needs a baseline to compare against. `mcf study` still runs both drifts.
- Window rule (Part 3): GARCH-t with zero drift, windows 500/1000/2000 on NVDA, AMD and SMH, compared on the origins all three windows share (the same draws, because seeds depend only on the origin). "1000 is no worse at 5 days" means the mean CRPS change averaged over the three tickers is at most +0.25%, and no ticker is significantly worse (Diebold-Mariano p < 0.05 with a positive difference). "Better at 20/60" means the ticker-averaged mean CRPS change is negative at both horizons. Mean CRPS on log(S_T/S0) is the deciding score; median CRPS, cov90 and VaR rates are reported alongside it.
- Implied vol (Part 5): ATM IV comes from my own Black-Scholes inversion of bid/ask mid prices (Brent root-finding; r = 4% continuous; no dividends, since NVDA's yield is about 0.02%), not Yahoo's `impliedVolatility` field. For each expiry, the call and put IVs at the two strikes around spot are averaged, then interpolated linearly in strike to spot. Quotes with no bid, or a mid below intrinsic value, are skipped.
- Horizons and units: an expiry's trading-day horizon is the number of NYSE sessions from the last close to expiry (weekdays minus US federal holidays; between December and February these are the same as NYSE holidays). For each target (5, 20, 60) I use the expiry with the nearest horizon. Options and GARCH are compared on the standard deviation of log(S_T/S0) to expiry, which needs no annualization convention: IV·sqrt(T), with T in calendar years (ACT/365) from the quote time to 16:00 New York on the expiry date, against the simulated sd over h trading days. Both are also shown annualized in their own convention (IV on 365 calendar days, GARCH on 252 trading days).
- Earnings implied move: take the expiry just before and the one just after the next earnings reaction day. Assuming constant non-event variance, the event's sd is σ_E = sqrt(IV_after²·T_after − IV_before²·T_after), the term-structure method. It is compared with garch_earn's fitted earnings jump sd. The after-expiry ATM straddle (mid call + mid put) / S0 is also reported. The model side uses the default model (GARCH-t, zero drift, window 500) and garch_earn, 50,000 paths, seed 42.
- **Window decision (Part 3): keep 500 days.** The run was GARCH-t with zero drift on NVDA, AMD and SMH, on origins where 2,000 days of history exist (NVDA from 2007, AMD from 1988, SMH from 2008). Paired mean CRPS of window 1000 against 500, averaged over tickers: +0.12% at 5 days, −0.07% at 20 and −0.13% at 60.
  - The 5-day condition fails. The average is within the +0.25% tolerance, but AMD is significantly worse (+0.3%, DM p = 0.007).
  - The 20/60-day gains do meet "better on average", but they are a tenth of a percent, and no ticker's gain is significant (smallest p = 0.14).
  - Window 2000 is similar: +0.07%, −0.06% and −0.23%, nothing significant.
  - So 500 stays the default and CLAUDE.md is unchanged. The full tables are in `outputs/window_garch/tables.md` and summarized in RESULTS.md.
- Earnings implied move, revised after seeing the data (Part 5). NVDA's IV term structure falls with maturity: 57.9% at Feb-19 against 56.6% at Mar-19. So the constant-vol method has no solution (IV_after < IV_before). The primary estimate is now the forward-variance excess: σ_E² = ΔT · (f_event − ½(f_prev + f_next)). Here f is the forward variance between consecutive expiries, f_event is the segment that contains the reaction day, and f_prev and f_next are the segments either side (one neighbour is used if only one exists). This allows for a sloping term structure. The constant-vol estimate is still shown and is blank when it has no solution.
- Study rerun (Part 4): the same settings as the first study plus `garch_earn`, so 8 models × {historical, zero} = 16 variants, all scored on log(S_T/S0) with the new cap. `garch_earn` uses each ticker's earnings reaction days; SMH has none, so its `garch_earn` rows are identical to `garch`. The ranking baseline is still gbm-historical (the first model × first drift); the README chart re-bases the zero-drift variants on gbm-zero.
- "Best model" is now reported twice: overall, and among zero-drift variants (the new default). Historical drift wins some CRPS comparisons only because NVDA, AMD and SMH all rose strongly over the sample, which is a hindsight effect.
- README (Part 6): it compares zero-drift models against GBM with zero drift. That is like for like, and avoids crediting historical drift's hindsight gains. The DM p-values for that comparison are in "Zero-drift models vs GBM with zero drift" below. Charts are regenerated by `mcf charts` and committed in `docs/img/`. They use only the first three categorical palette slots, which were run through the colour-vision validator; orange and aqua fall below 3:1 contrast on white, so those charts carry value labels, or have their numbers in the README and RESULTS.md tables. Bar charts start at zero.


## What failed

1. **Fixed: the AMD 2016–17 explosion.** In the first study, GARCH and FHS paths reached 10²⁰ × S0
   on AMD windows containing its +52% day, because stationary fits were not capped. Every fit is
   now capped at 25 × max(sample variance, conditional variance at the origin), and CRPS is scored
   on log returns. The largest mean CRPS in the rerun is 0.19 (AMD, 60 days). A regression test
   replays the backtest's exact draws on the real AMD window.
2. **Earnings still hurt on AMD, though much less.** `garch_earn` lifts 5-day coverage of the 90%
   band in earnings windows from 0.65 to 0.85 on AMD, but its 95% VaR is still breached 10.2% of
   the time against a target of 5%. On NVDA it is 4.2%, which is fine. Eight earnings days per
   500-day window are a thin base for the jump size. These earnings subgroups have 96–98
   independent origins (⚠).
3. **All models are too narrow at 60 days.** Mean cov90 is 0.872 and cov50 0.466. With historical
   drift the 60-day VaR breach rate is 7–9%; with zero drift it is about 4%.
4. **The 60-day comparisons still can't rank the models.** Mean CRPS differences are within 0.5%,
   and n_ind is 102–187 (⚠ for NVDA and SMH). Only 2 of the 45 per-ticker DM tests are below 0.05
   (bootstrap-historical on NVDA, −0.3%, p = 0.011; jump-historical on AMD, −0.25%, p < 0.001).
   That is about what chance alone gives at 5% (2.25 expected).
5. **A longer fit window did not clear the bar to become the default.** See the window decision
   under Decisions made: 1000 days is significantly worse at 5 days on AMD and only negligibly
   better at 20/60.
6. The "no earnings" 60-day subgroup has only 5–7 independent origins and tells us nothing.

## Headline: best model per horizon

Mean CRPS change vs gbm-historical, averaged over NVDA, AMD and SMH (window 500). Per-ticker
Diebold-Mariano p-values are unadjusted; the study prints well over 100 of them.

| horizon | best overall | CRPS vs GBM-hist | best zero-drift (default) | CRPS vs GBM-hist | per-ticker DM p (best zero-drift) |
|---|---|---:|---|---:|---|
| 5d | garch_earn-historical | −1.67% | garch_earn-zero | −1.31% | NVDA 0.072, AMD <0.001, SMH 0.027 |
| 20d | garch_earn-historical | −0.78% | fhs-zero (garch_earn-zero −0.27%) | −0.34% | none below 0.05 |
| 60d ⚠ | fhs-historical | −0.48% | block_bootstrap-zero | −0.10% | none below 0.05 |

Calibration for garch_earn-zero (mean over the three tickers): cov90 0.902 / 0.893 / 0.875 and
VaR95 breach rate 4.7% / 4.2% / 4.1% at 5 / 20 / 60 days.

## Zero-drift models vs GBM with zero drift (the README's comparison)

Paired CRPS change against gbm-zero (window 500, all origins, Diebold-Mariano HAC p-value):

| ticker | h | garch_earn-zero | garch-zero | fhs-zero | block_bootstrap-zero |
|---|---:|---|---|---|---|
| NVDA | 5 | −1.65% (p<0.001) | −1.28% (p<0.001) | −1.17% (p=0.004) | −0.34% (p=0.16) |
| AMD | 5 | −1.49% (p<0.001) | −0.87% (p<0.001) | −0.89% (p<0.001) | −0.40% (p=0.006) |
| SMH | 5 | −1.60% (p<0.001) | −1.60% (p<0.001) | −1.85% (p<0.001) | −0.79% (p=0.001) |
| NVDA | 20 | −0.16% (p=0.71) | −0.14% (p=0.78) | −0.11% (p=0.85) | −0.40% (p=0.15) |
| AMD | 20 | −0.45% (p=0.14) | −0.30% (p=0.32) | −0.29% (p=0.37) | −0.20% (p=0.19) |
| SMH | 20 | −1.27% (p=0.009) | −1.27% (p=0.009) | −1.67% (p=0.001) | −1.04% (p=0.002) |
| NVDA ⚠ | 60 | +0.84% (p=0.19) | +0.59% (p=0.44) | +0.50% (p=0.54) | −0.13% (p=0.69) |
| AMD | 60 | +0.14% (p=0.66) | −0.05% (p=0.88) | −0.02% (p=0.95) | −0.16% (p=0.46) |
| SMH ⚠ | 60 | −0.80% (p=0.26) | −0.80% (p=0.26) | −1.42% (p=0.053) | −0.70% (p=0.10) |

## Does garch_earn fix the earnings windows?

At 5 days, every model without earnings dates covers only 0.62–0.73 of outcomes with its 90% band
in windows that contain an earnings day. Window 500, all origins (⚠: 96–98 independent origins per
earnings subgroup):

| ticker | h | model | cov90 earnings | cov90 no earnings | VaR95 earnings | VaR95 no earnings | CRPS earnings | CRPS med earnings |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| NVDA | 5 | garch-zero | 0.667 | 0.908 | 0.125 | 0.046 | 0.066 | 0.044 |
| NVDA | 5 | **garch_earn-zero** | **0.896** | 0.908 | **0.042** | 0.046 | 0.064 | 0.048 |
| NVDA | 20 | garch-zero | 0.804 | 0.904 | 0.047 | 0.037 | 0.091 | 0.063 |
| NVDA | 20 | **garch_earn-zero** | **0.877** | 0.904 | **0.024** | 0.037 | 0.091 | 0.066 |
| AMD | 5 | garch-zero | 0.653 | 0.912 | 0.194 | 0.034 | 0.083 | 0.053 |
| AMD | 5 | **garch_earn-zero** | **0.847** | 0.912 | **0.102** | 0.034 | 0.077 | 0.052 |
| AMD | 20 | garch-zero | 0.811 | 0.884 | 0.077 | 0.046 | 0.106 | 0.074 |
| AMD | 20 | **garch_earn-zero** | **0.883** | 0.884 | **0.048** | 0.046 | 0.106 | 0.076 |

**Mostly yes.** At 5 days the 90% band now covers 0.90 of outcomes on NVDA and 0.85 on AMD
(against 0.67 and 0.65 before), and NVDA's VaR breach rate is back to target. Windows without
earnings are unchanged by construction. Mean CRPS improves in earnings windows, but median CRPS
gets slightly worse (0.044 → 0.048 on NVDA). The jump widens every earnings forecast, and that
costs a little on quiet reports. AMD's 5-day VaR is still breached about twice as often as it
should be.

## Window decision (Part 3): GARCH-t, zero drift

Ticker-averaged paired CRPS change of window 1000 vs 500: +0.12% at 5 days, −0.07% at 20, −0.13%
at 60. The rule ("no worse at 5, better at 20 and 60") fails at 5 days because AMD is
significantly worse (+0.3%, p = 0.007), so **500 stays the default**. Full table from
`outputs/window_garch/tables.md`:

#### Windows vs 500 days: paired CRPS (common origins, Diebold-Mariano HAC)

Negative = the longer window scores better than the main window.

| model | h | window | ticker | n | CRPS vs w500 | DM p |
|---|---:|---:|---|---:|---:|---:|
| garch-zero | 5 | 1000 | AMD | 1954 | +0.3% | 0.007 |
| garch-zero | 5 | 1000 | NVDA | 1001 | +0.1% | 0.548 |
| garch-zero | 5 | 1000 | SMH | 932 | -0.1% | 0.542 |
| garch-zero | 5 | 2000 | AMD | 1954 | +0.1% | 0.541 |
| garch-zero | 5 | 2000 | NVDA | 1001 | +0.1% | 0.571 |
| garch-zero | 5 | 2000 | SMH | 932 | +0.0% | 0.796 |
| garch-zero | 20 | 1000 | AMD | 1951 | +0.0% | 0.864 |
| garch-zero | 20 | 1000 | NVDA | 998 | -0.0% | 0.814 |
| garch-zero | 20 | 1000 | SMH | 929 | -0.2% | 0.142 |
| garch-zero | 20 | 2000 | AMD | 1951 | -0.1% | 0.621 |
| garch-zero | 20 | 2000 | NVDA | 998 | +0.0% | 0.993 |
| garch-zero | 20 | 2000 | SMH | 929 | -0.1% | 0.543 |
| garch-zero | 60 | 1000 | AMD | 1943 | -0.3% | 0.369 |
| garch-zero | 60 | 1000 | NVDA | 990 | -0.0% | 0.923 |
| garch-zero | 60 | 1000 | SMH | 921 | -0.1% | 0.685 |
| garch-zero | 60 | 2000 | AMD | 1943 | -0.4% | 0.139 |
| garch-zero | 60 | 2000 | NVDA | 990 | -0.3% | 0.552 |
| garch-zero | 60 | 2000 | SMH | 921 | +0.0% | 0.867 |


## Implied volatility vs GARCH-t (NVDA, `mcf iv`)

NVDA implied vs GARCH-t forecast volatility (quotes 2026-11-29 20:48 New York, spot 150.49; model fit on 500 returns to 2026-11-27, zero drift, 50,000 paths)

| target h | expiry | trading days | ATM IV (ann.) | IV sd to expiry | GARCH-t sd | garch_earn sd | GARCH-t ann. vol | GARCH/IV | garch_earn/IV |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 2026-12-04 | 5 | 1.022 | 0.117 | 0.161 | 0.161 | 1.140 | 1.370 | 1.370 |
| 20 | 2026-12-24 | 19 | 0.695 | 0.181 | 0.239 | 0.239 | 0.871 | 1.319 | 1.319 |
| 60 | 2027-02-19 | 56 | 0.579 | 0.274 | 0.308 | 0.308 | 0.653 | 1.123 | 1.123 |

Next earnings reaction day 2027-02-25 (60 trading days ahead):

| expiry before | IV before | expiry after | IV after | implied event sd (fwd var) | implied event sd (flat vol) | straddle / S | garch_earn jump sd | mean |move|, last 8 | rms move, last 8 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 2027-02-19 | 0.579 | 2027-03-19 | 0.566 | 0.057 |  | 0.245 | 0.044 | 0.043 | 0.052 |

How to read this:
- **sd to expiry:** the standard deviation of log(S_T/S0) from the option's ATM implied vol
  (IV·sqrt(T), calendar time) and from the model's simulated paths (h trading days). It needs no
  annualization convention.
- **GARCH-t is above the market:** its forecast vol is 1.37× the ATM IV at 5 days, 1.32× at 20 and
  1.12× at 60. NVDA's large recent moves push GARCH's conditional vol to 127%/yr for the next day,
  and it mean-reverts toward its 48%/yr long-run level more slowly than the market's term structure
  (102% → 58%).
- **garch_earn equals GARCH-t here:** the next earnings reaction day (2027-02-25) falls after the
  56-trading-day expiry, so no jump enters any of the three horizons.
- **Earnings move:** the options price the move at about 5.7% (one sd, from the forward-variance
  bump in the Feb-19 → Mar-19 segment). That compares with garch_earn's 4.4%, fitted from the 8
  earnings days in its 500-day window, and NVDA's realized rms of 5.2% over its last 8 reports. The
  flat-vol method gives no answer because IV falls with maturity. The straddle (24.5% of spot)
  prices the whole 76 trading days to the Mar-19 expiry, not just the event.
- **Caveat:** this is a single snapshot of Friday 2026-11-27's closing quotes (pulled Sunday
  evening; Friday was a half-day session). It is one comparison, not a backtest.

## Tables

Models: gbm, gbm_t, jump, garch, garch_earn, fhs, bootstrap, block_bootstrap; drifts: historical, zero; origins every 5 trading days; 2,000 paths; seed 42. ⚠ = fewer than 150 non-overlapping origins.

### 1. Main results (window 500, all origins)

Targets: cov50 0.50, cov90 0.90, VaR95 0.05, pit_mean 0.50, pit_sd 0.289. `vs` is the mean CRPS difference against gbm-historical (negative = better); DM p is the Diebold-Mariano HAC p-value. CRPS is scored on log(S_T / S0); CRPS med is the median over origins.

#### NVDA, h = 5d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch_earn-historical | 1301 |  | 0.503 | 0.912 | 0.058 | 0.216 | 0.504 | 0.286 | 0.230 | 0.0394 | 0.0268 | -1.9% | 0.000 |
| fhs-historical | 1301 |  | 0.483 | 0.888 | 0.066 | 0.011 | 0.506 | 0.295 | 0.050 | 0.0396 | 0.0262 | -1.5% | 0.000 |
| garch-historical | 1301 |  | 0.486 | 0.892 | 0.065 | 0.021 | 0.505 | 0.293 | 0.072 | 0.0396 | 0.0263 | -1.4% | 0.000 |
| garch_earn-zero | 1301 |  | 0.490 | 0.909 | 0.045 | 0.361 | 0.544 | 0.287 | 0.000 | 0.0397 | 0.0284 | -1.1% | 0.072 |
| garch-zero | 1301 |  | 0.470 | 0.892 | 0.051 | 0.904 | 0.545 | 0.293 | 0.000 | 0.0399 | 0.0277 | -0.7% | 0.225 |
| jump-historical | 1301 |  | 0.534 | 0.911 | 0.055 | 0.455 | 0.507 | 0.281 | 0.013 | 0.0399 | 0.0268 | -0.6% | 0.000 |
| fhs-zero | 1301 |  | 0.457 | 0.889 | 0.051 | 0.805 | 0.546 | 0.295 | 0.000 | 0.0399 | 0.0275 | -0.6% | 0.348 |
| bootstrap-historical | 1301 |  | 0.536 | 0.912 | 0.054 | 0.534 | 0.506 | 0.280 | 0.012 | 0.0399 | 0.0269 | -0.6% | 0.000 |
| block_bootstrap-historical | 1301 |  | 0.522 | 0.897 | 0.060 | 0.110 | 0.504 | 0.286 | 0.179 | 0.0400 | 0.0272 | -0.5% | 0.035 |
| gbm_t-historical | 1301 |  | 0.533 | 0.913 | 0.052 | 0.709 | 0.506 | 0.280 | 0.019 | 0.0400 | 0.0269 | -0.4% | 0.000 |
| gbm-historical | 1301 |  | 0.576 | 0.921 | 0.049 | 0.893 | 0.505 | 0.269 | 0.001 | 0.0402 | 0.0278 | +0.0% |  |
| block_bootstrap-zero | 1301 |  | 0.501 | 0.903 | 0.044 | 0.296 | 0.545 | 0.287 | 0.000 | 0.0402 | 0.0283 | +0.2% | 0.639 |
| gbm_t-zero | 1301 |  | 0.519 | 0.911 | 0.042 | 0.148 | 0.546 | 0.280 | 0.000 | 0.0402 | 0.0283 | +0.2% | 0.591 |
| bootstrap-zero | 1301 |  | 0.524 | 0.915 | 0.042 | 0.148 | 0.546 | 0.280 | 0.000 | 0.0403 | 0.0282 | +0.2% | 0.617 |
| jump-zero | 1301 |  | 0.515 | 0.914 | 0.041 | 0.114 | 0.548 | 0.281 | 0.000 | 0.0403 | 0.0280 | +0.3% | 0.565 |
| gbm-zero | 1301 |  | 0.562 | 0.924 | 0.037 | 0.023 | 0.543 | 0.268 | 0.000 | 0.0404 | 0.0288 | +0.6% | 0.185 |

#### NVDA, h = 20d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 325 |  | 0.507 | 0.890 | 0.063 | 0.356 | 0.502 | 0.288 | 0.921 | 0.0826 | 0.0577 | -0.5% | 0.092 |
| garch_earn-historical | 325 |  | 0.512 | 0.901 | 0.058 | 0.661 | 0.502 | 0.286 | 0.836 | 0.0827 | 0.0584 | -0.4% | 0.258 |
| fhs-historical | 325 |  | 0.475 | 0.878 | 0.063 | 0.164 | 0.504 | 0.298 | 0.650 | 0.0827 | 0.0564 | -0.4% | 0.388 |
| bootstrap-historical | 325 |  | 0.536 | 0.898 | 0.059 | 0.495 | 0.503 | 0.281 | 0.670 | 0.0827 | 0.0571 | -0.4% | 0.015 |
| jump-historical | 325 |  | 0.533 | 0.907 | 0.055 | 0.661 | 0.505 | 0.280 | 0.775 | 0.0827 | 0.0573 | -0.3% | 0.008 |
| garch-historical | 325 |  | 0.475 | 0.876 | 0.066 | 0.164 | 0.504 | 0.297 | 0.595 | 0.0829 | 0.0572 | -0.1% | 0.825 |
| gbm_t-historical | 325 |  | 0.524 | 0.898 | 0.059 | 0.495 | 0.504 | 0.282 | 0.684 | 0.0830 | 0.0576 | -0.1% | 0.308 |
| gbm-historical | 325 |  | 0.550 | 0.902 | 0.057 | 0.495 | 0.503 | 0.277 | 0.534 | 0.0830 | 0.0580 | +0.0% |  |
| block_bootstrap-zero | 325 |  | 0.492 | 0.887 | 0.040 | 0.558 | 0.580 | 0.281 | 0.000 | 0.0838 | 0.0596 | +0.9% | 0.594 |
| garch_earn-zero | 325 |  | 0.495 | 0.896 | 0.035 | 0.392 | 0.578 | 0.279 | 0.000 | 0.0840 | 0.0607 | +1.2% | 0.505 |
| garch-zero | 325 |  | 0.470 | 0.874 | 0.042 | 0.850 | 0.580 | 0.290 | 0.000 | 0.0840 | 0.0590 | +1.2% | 0.503 |
| bootstrap-zero | 325 |  | 0.512 | 0.892 | 0.040 | 0.392 | 0.580 | 0.275 | 0.000 | 0.0840 | 0.0604 | +1.2% | 0.492 |
| fhs-zero | 325 |  | 0.465 | 0.876 | 0.044 | 0.949 | 0.580 | 0.291 | 0.000 | 0.0840 | 0.0589 | +1.2% | 0.507 |
| gbm-zero | 325 |  | 0.523 | 0.898 | 0.040 | 0.258 | 0.579 | 0.270 | 0.000 | 0.0841 | 0.0608 | +1.3% | 0.431 |
| gbm_t-zero | 325 |  | 0.505 | 0.891 | 0.040 | 0.392 | 0.581 | 0.275 | 0.000 | 0.0841 | 0.0601 | +1.3% | 0.434 |
| jump-zero | 325 |  | 0.510 | 0.900 | 0.039 | 0.392 | 0.582 | 0.273 | 0.000 | 0.0842 | 0.0605 | +1.4% | 0.418 |

#### NVDA, h = 60d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| bootstrap-historical | 108 | ⚠ | 0.460 | 0.880 | 0.077 | 0.498 | 0.511 | 0.301 | 0.643 | 0.1612 | 0.1154 | -0.3% | 0.011 |
| block_bootstrap-historical | 108 | ⚠ | 0.440 | 0.872 | 0.081 | 0.795 | 0.510 | 0.307 | 0.814 | 0.1613 | 0.1156 | -0.2% | 0.461 |
| jump-historical | 108 | ⚠ | 0.464 | 0.889 | 0.072 | 0.498 | 0.512 | 0.299 | 0.730 | 0.1615 | 0.1178 | -0.1% | 0.258 |
| fhs-historical | 108 | ⚠ | 0.409 | 0.848 | 0.098 | 0.068 | 0.514 | 0.315 | 0.654 | 0.1617 | 0.1134 | -0.0% | 0.989 |
| gbm-historical | 108 | ⚠ | 0.466 | 0.877 | 0.078 | 0.282 | 0.511 | 0.300 | 0.772 | 0.1617 | 0.1167 | +0.0% |  |
| gbm_t-historical | 108 | ⚠ | 0.455 | 0.879 | 0.077 | 0.498 | 0.511 | 0.303 | 0.797 | 0.1618 | 0.1160 | +0.0% | 0.695 |
| garch_earn-historical | 108 | ⚠ | 0.448 | 0.881 | 0.080 | 0.068 | 0.512 | 0.303 | 0.695 | 0.1620 | 0.1159 | +0.2% | 0.666 |
| garch-historical | 108 | ⚠ | 0.400 | 0.850 | 0.095 | 0.068 | 0.514 | 0.316 | 0.643 | 0.1626 | 0.1154 | +0.5% | 0.296 |
| block_bootstrap-zero | 108 | ⚠ | 0.422 | 0.844 | 0.036 | 0.858 | 0.637 | 0.285 | 0.000 | 0.1653 | 0.1209 | +2.2% | 0.611 |
| bootstrap-zero | 108 | ⚠ | 0.439 | 0.862 | 0.036 | 0.858 | 0.633 | 0.280 | 0.000 | 0.1653 | 0.1223 | +2.2% | 0.609 |
| gbm-zero | 108 | ⚠ | 0.443 | 0.864 | 0.038 | 0.795 | 0.632 | 0.279 | 0.000 | 0.1655 | 0.1230 | +2.3% | 0.588 |
| gbm_t-zero | 108 | ⚠ | 0.437 | 0.861 | 0.036 | 0.795 | 0.634 | 0.280 | 0.000 | 0.1657 | 0.1224 | +2.4% | 0.572 |
| jump-zero | 108 | ⚠ | 0.443 | 0.874 | 0.035 | 0.858 | 0.635 | 0.276 | 0.000 | 0.1662 | 0.1243 | +2.8% | 0.528 |
| fhs-zero | 108 | ⚠ | 0.398 | 0.819 | 0.048 | 0.498 | 0.636 | 0.294 | 0.000 | 0.1663 | 0.1191 | +2.8% | 0.517 |
| garch-zero | 108 | ⚠ | 0.406 | 0.823 | 0.049 | 0.498 | 0.636 | 0.294 | 0.000 | 0.1665 | 0.1201 | +2.9% | 0.496 |
| garch_earn-zero | 108 | ⚠ | 0.424 | 0.863 | 0.039 | 0.498 | 0.634 | 0.283 | 0.000 | 0.1669 | 0.1225 | +3.2% | 0.457 |

#### AMD, h = 5d (origins 1982-03-10 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch_earn-zero | 2254 |  | 0.516 | 0.901 | 0.041 | 0.050 | 0.522 | 0.285 | 0.004 | 0.0447 | 0.0300 | -1.7% | 0.000 |
| garch_earn-historical | 2254 |  | 0.513 | 0.903 | 0.045 | 0.294 | 0.501 | 0.286 | 0.896 | 0.0449 | 0.0296 | -1.5% | 0.000 |
| fhs-zero | 2254 |  | 0.502 | 0.894 | 0.044 | 0.177 | 0.520 | 0.290 | 0.010 | 0.0450 | 0.0297 | -1.1% | 0.001 |
| garch-zero | 2254 |  | 0.506 | 0.892 | 0.045 | 0.294 | 0.521 | 0.289 | 0.007 | 0.0450 | 0.0297 | -1.1% | 0.001 |
| fhs-historical | 2254 |  | 0.499 | 0.894 | 0.050 | 0.946 | 0.499 | 0.291 | 0.911 | 0.0451 | 0.0298 | -0.9% | 0.000 |
| garch-historical | 2254 |  | 0.504 | 0.896 | 0.049 | 0.793 | 0.500 | 0.290 | 0.974 | 0.0451 | 0.0295 | -0.8% | 0.000 |
| jump-zero | 2254 |  | 0.520 | 0.892 | 0.046 | 0.395 | 0.520 | 0.285 | 0.005 | 0.0452 | 0.0297 | -0.7% | 0.016 |
| bootstrap-zero | 2254 |  | 0.525 | 0.894 | 0.045 | 0.250 | 0.519 | 0.283 | 0.004 | 0.0452 | 0.0299 | -0.7% | 0.012 |
| block_bootstrap-zero | 2254 |  | 0.510 | 0.889 | 0.048 | 0.719 | 0.520 | 0.288 | 0.003 | 0.0452 | 0.0300 | -0.6% | 0.030 |
| gbm_t-zero | 2254 |  | 0.520 | 0.894 | 0.045 | 0.250 | 0.520 | 0.284 | 0.003 | 0.0453 | 0.0297 | -0.5% | 0.040 |
| jump-historical | 2254 |  | 0.518 | 0.893 | 0.050 | 0.946 | 0.498 | 0.286 | 0.348 | 0.0453 | 0.0295 | -0.5% | 0.000 |
| bootstrap-historical | 2254 |  | 0.527 | 0.894 | 0.050 | 0.946 | 0.498 | 0.284 | 0.238 | 0.0453 | 0.0298 | -0.5% | 0.000 |
| block_bootstrap-historical | 2254 |  | 0.512 | 0.887 | 0.053 | 0.546 | 0.499 | 0.289 | 0.759 | 0.0453 | 0.0296 | -0.4% | 0.002 |
| gbm_t-historical | 2254 |  | 0.527 | 0.893 | 0.049 | 0.793 | 0.500 | 0.285 | 0.349 | 0.0454 | 0.0297 | -0.3% | 0.000 |
| gbm-zero | 2254 |  | 0.568 | 0.899 | 0.043 | 0.147 | 0.519 | 0.273 | 0.000 | 0.0454 | 0.0307 | -0.2% | 0.355 |
| gbm-historical | 2254 |  | 0.564 | 0.901 | 0.046 | 0.395 | 0.500 | 0.274 | 0.002 | 0.0455 | 0.0305 | +0.0% |  |

#### AMD, h = 20d (origins 1982-03-10 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch_earn-zero | 563 |  | 0.492 | 0.873 | 0.050 | 0.723 | 0.542 | 0.292 | 0.001 | 0.0966 | 0.0653 | -1.5% | 0.092 |
| garch-zero | 563 |  | 0.478 | 0.861 | 0.055 | 0.466 | 0.540 | 0.297 | 0.002 | 0.0967 | 0.0652 | -1.4% | 0.125 |
| fhs-zero | 563 |  | 0.476 | 0.860 | 0.056 | 0.587 | 0.539 | 0.298 | 0.004 | 0.0967 | 0.0653 | -1.4% | 0.132 |
| block_bootstrap-zero | 563 |  | 0.498 | 0.865 | 0.057 | 0.145 | 0.537 | 0.294 | 0.002 | 0.0968 | 0.0641 | -1.3% | 0.155 |
| bootstrap-zero | 563 |  | 0.503 | 0.867 | 0.056 | 0.273 | 0.538 | 0.292 | 0.002 | 0.0969 | 0.0649 | -1.2% | 0.171 |
| jump-zero | 563 |  | 0.506 | 0.874 | 0.052 | 0.361 | 0.539 | 0.291 | 0.002 | 0.0969 | 0.0648 | -1.2% | 0.202 |
| gbm_t-zero | 563 |  | 0.499 | 0.865 | 0.057 | 0.273 | 0.540 | 0.292 | 0.001 | 0.0970 | 0.0644 | -1.1% | 0.217 |
| gbm-zero | 563 |  | 0.517 | 0.870 | 0.054 | 0.273 | 0.539 | 0.288 | 0.001 | 0.0970 | 0.0652 | -1.1% | 0.226 |
| garch_earn-historical | 563 |  | 0.479 | 0.870 | 0.064 | 0.201 | 0.502 | 0.298 | 0.771 | 0.0976 | 0.0668 | -0.5% | 0.051 |
| fhs-historical | 563 |  | 0.464 | 0.856 | 0.071 | 0.020 | 0.500 | 0.303 | 0.702 | 0.0978 | 0.0655 | -0.3% | 0.285 |
| jump-historical | 563 |  | 0.484 | 0.867 | 0.066 | 0.145 | 0.500 | 0.296 | 0.852 | 0.0978 | 0.0650 | -0.2% | 0.005 |
| garch-historical | 563 |  | 0.467 | 0.857 | 0.070 | 0.047 | 0.501 | 0.303 | 0.771 | 0.0979 | 0.0663 | -0.2% | 0.439 |
| bootstrap-historical | 563 |  | 0.487 | 0.862 | 0.068 | 0.047 | 0.500 | 0.297 | 0.757 | 0.0979 | 0.0653 | -0.2% | 0.092 |
| block_bootstrap-historical | 563 |  | 0.480 | 0.860 | 0.068 | 0.031 | 0.498 | 0.299 | 0.787 | 0.0979 | 0.0650 | -0.2% | 0.301 |
| gbm_t-historical | 563 |  | 0.484 | 0.860 | 0.068 | 0.102 | 0.501 | 0.298 | 0.869 | 0.0980 | 0.0649 | -0.0% | 0.656 |
| gbm-historical | 563 |  | 0.501 | 0.865 | 0.068 | 0.070 | 0.501 | 0.294 | 0.827 | 0.0981 | 0.0656 | +0.0% |  |

#### AMD, h = 60d (origins 1982-03-10 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 187 |  | 0.473 | 0.834 | 0.057 | 0.829 | 0.561 | 0.302 | 0.013 | 0.1833 | 0.1236 | -3.2% | 0.146 |
| bootstrap-zero | 187 |  | 0.471 | 0.835 | 0.058 | 0.906 | 0.562 | 0.302 | 0.009 | 0.1834 | 0.1233 | -3.1% | 0.152 |
| garch-zero | 187 |  | 0.449 | 0.829 | 0.059 | 0.906 | 0.563 | 0.307 | 0.013 | 0.1835 | 0.1241 | -3.1% | 0.158 |
| fhs-zero | 187 |  | 0.454 | 0.835 | 0.057 | 0.906 | 0.562 | 0.307 | 0.012 | 0.1835 | 0.1245 | -3.1% | 0.164 |
| jump-zero | 187 |  | 0.474 | 0.843 | 0.055 | 0.643 | 0.563 | 0.299 | 0.009 | 0.1836 | 0.1246 | -3.1% | 0.167 |
| gbm-zero | 187 |  | 0.474 | 0.840 | 0.058 | 0.643 | 0.562 | 0.301 | 0.006 | 0.1836 | 0.1241 | -3.1% | 0.162 |
| gbm_t-zero | 187 |  | 0.469 | 0.837 | 0.058 | 0.906 | 0.563 | 0.302 | 0.006 | 0.1837 | 0.1234 | -3.0% | 0.171 |
| garch_earn-zero | 187 |  | 0.462 | 0.841 | 0.056 | 0.410 | 0.564 | 0.302 | 0.010 | 0.1839 | 0.1257 | -2.9% | 0.182 |
| fhs-historical | 187 |  | 0.434 | 0.821 | 0.089 | 0.042 | 0.497 | 0.317 | 0.541 | 0.1888 | 0.1288 | -0.3% | 0.382 |
| garch_earn-historical | 187 |  | 0.441 | 0.833 | 0.083 | 0.145 | 0.498 | 0.313 | 0.775 | 0.1889 | 0.1296 | -0.3% | 0.358 |
| jump-historical | 187 |  | 0.457 | 0.838 | 0.081 | 0.145 | 0.498 | 0.311 | 0.644 | 0.1889 | 0.1283 | -0.3% | 0.000 |
| garch-historical | 187 |  | 0.424 | 0.823 | 0.090 | 0.042 | 0.498 | 0.318 | 0.550 | 0.1891 | 0.1292 | -0.2% | 0.624 |
| bootstrap-historical | 187 |  | 0.448 | 0.827 | 0.086 | 0.145 | 0.498 | 0.313 | 0.740 | 0.1892 | 0.1279 | -0.1% | 0.263 |
| block_bootstrap-historical | 187 |  | 0.450 | 0.823 | 0.089 | 0.246 | 0.497 | 0.314 | 0.481 | 0.1892 | 0.1272 | -0.1% | 0.671 |
| gbm-historical | 187 |  | 0.455 | 0.829 | 0.087 | 0.145 | 0.499 | 0.312 | 0.656 | 0.1894 | 0.1284 | +0.0% |  |
| gbm_t-historical | 187 |  | 0.444 | 0.826 | 0.088 | 0.246 | 0.499 | 0.314 | 0.687 | 0.1895 | 0.1284 | +0.0% | 0.371 |

#### SMH, h = 5d (origins 2002-06-05 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-historical | 1232 |  | 0.507 | 0.903 | 0.059 | 0.147 | 0.508 | 0.287 | 0.210 | 0.0221 | 0.0156 | -1.7% | 0.000 |
| garch-historical | 1232 |  | 0.507 | 0.902 | 0.062 | 0.052 | 0.511 | 0.288 | 0.081 | 0.0221 | 0.0158 | -1.6% | 0.000 |
| garch_earn-historical | 1232 |  | 0.507 | 0.902 | 0.062 | 0.052 | 0.511 | 0.288 | 0.081 | 0.0221 | 0.0158 | -1.6% | 0.000 |
| fhs-zero | 1232 |  | 0.497 | 0.899 | 0.051 | 0.855 | 0.535 | 0.288 | 0.000 | 0.0222 | 0.0160 | -1.4% | 0.004 |
| garch_earn-zero | 1232 |  | 0.489 | 0.897 | 0.054 | 0.486 | 0.538 | 0.288 | 0.000 | 0.0223 | 0.0161 | -1.1% | 0.027 |
| garch-zero | 1232 |  | 0.489 | 0.897 | 0.054 | 0.486 | 0.538 | 0.288 | 0.000 | 0.0223 | 0.0161 | -1.1% | 0.027 |
| block_bootstrap-historical | 1232 |  | 0.511 | 0.887 | 0.067 | 0.011 | 0.507 | 0.286 | 0.437 | 0.0224 | 0.0154 | -0.6% | 0.006 |
| block_bootstrap-zero | 1232 |  | 0.500 | 0.889 | 0.056 | 0.342 | 0.535 | 0.287 | 0.000 | 0.0224 | 0.0158 | -0.3% | 0.362 |
| bootstrap-historical | 1232 |  | 0.552 | 0.905 | 0.064 | 0.029 | 0.509 | 0.274 | 0.016 | 0.0225 | 0.0161 | -0.2% | 0.011 |
| jump-historical | 1232 |  | 0.550 | 0.902 | 0.067 | 0.008 | 0.509 | 0.275 | 0.018 | 0.0225 | 0.0161 | -0.2% | 0.039 |
| gbm_t-historical | 1232 |  | 0.542 | 0.901 | 0.066 | 0.015 | 0.511 | 0.276 | 0.013 | 0.0225 | 0.0160 | -0.2% | 0.019 |
| gbm-historical | 1232 |  | 0.569 | 0.905 | 0.066 | 0.015 | 0.510 | 0.270 | 0.002 | 0.0225 | 0.0162 | +0.0% |  |
| bootstrap-zero | 1232 |  | 0.537 | 0.908 | 0.054 | 0.486 | 0.536 | 0.275 | 0.000 | 0.0226 | 0.0163 | +0.2% | 0.545 |
| jump-zero | 1232 |  | 0.536 | 0.906 | 0.057 | 0.282 | 0.536 | 0.275 | 0.000 | 0.0226 | 0.0164 | +0.2% | 0.536 |
| gbm_t-zero | 1232 |  | 0.534 | 0.904 | 0.057 | 0.282 | 0.538 | 0.276 | 0.000 | 0.0226 | 0.0163 | +0.3% | 0.332 |
| gbm-zero | 1232 |  | 0.554 | 0.911 | 0.054 | 0.486 | 0.537 | 0.271 | 0.000 | 0.0226 | 0.0165 | +0.5% | 0.157 |

#### SMH, h = 20d (origins 2002-06-05 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-historical | 308 |  | 0.510 | 0.919 | 0.053 | 0.520 | 0.509 | 0.283 | 0.573 | 0.0432 | 0.0313 | -1.5% | 0.001 |
| garch-historical | 308 |  | 0.504 | 0.919 | 0.054 | 0.520 | 0.512 | 0.284 | 0.477 | 0.0433 | 0.0311 | -1.4% | 0.001 |
| garch_earn-historical | 308 |  | 0.504 | 0.919 | 0.054 | 0.520 | 0.512 | 0.284 | 0.477 | 0.0433 | 0.0311 | -1.4% | 0.001 |
| fhs-zero | 308 |  | 0.491 | 0.910 | 0.038 | 0.356 | 0.564 | 0.281 | 0.001 | 0.0435 | 0.0320 | -0.9% | 0.475 |
| block_bootstrap-historical | 308 |  | 0.510 | 0.902 | 0.056 | 0.520 | 0.507 | 0.285 | 0.845 | 0.0436 | 0.0305 | -0.8% | 0.023 |
| garch-zero | 308 |  | 0.490 | 0.910 | 0.039 | 0.226 | 0.566 | 0.281 | 0.000 | 0.0437 | 0.0320 | -0.5% | 0.716 |
| garch_earn-zero | 308 |  | 0.490 | 0.910 | 0.039 | 0.226 | 0.566 | 0.281 | 0.000 | 0.0437 | 0.0320 | -0.5% | 0.716 |
| block_bootstrap-zero | 308 |  | 0.487 | 0.891 | 0.039 | 0.132 | 0.564 | 0.284 | 0.001 | 0.0438 | 0.0316 | -0.2% | 0.845 |
| gbm_t-historical | 308 |  | 0.559 | 0.928 | 0.047 | 0.226 | 0.510 | 0.269 | 0.189 | 0.0439 | 0.0323 | -0.1% | 0.077 |
| bootstrap-historical | 308 |  | 0.566 | 0.929 | 0.046 | 0.226 | 0.509 | 0.268 | 0.208 | 0.0439 | 0.0323 | -0.1% | 0.226 |
| jump-historical | 308 |  | 0.571 | 0.930 | 0.046 | 0.226 | 0.508 | 0.267 | 0.172 | 0.0439 | 0.0326 | -0.0% | 0.659 |
| gbm-historical | 308 |  | 0.570 | 0.928 | 0.048 | 0.226 | 0.510 | 0.267 | 0.169 | 0.0439 | 0.0326 | +0.0% |  |
| bootstrap-zero | 308 |  | 0.542 | 0.925 | 0.037 | 0.071 | 0.562 | 0.266 | 0.000 | 0.0442 | 0.0326 | +0.6% | 0.613 |
| jump-zero | 308 |  | 0.547 | 0.925 | 0.036 | 0.071 | 0.562 | 0.264 | 0.000 | 0.0442 | 0.0330 | +0.6% | 0.601 |
| gbm_t-zero | 308 |  | 0.533 | 0.930 | 0.036 | 0.071 | 0.564 | 0.266 | 0.000 | 0.0442 | 0.0326 | +0.8% | 0.556 |
| gbm-zero | 308 |  | 0.546 | 0.928 | 0.037 | 0.071 | 0.562 | 0.264 | 0.000 | 0.0442 | 0.0326 | +0.8% | 0.528 |

#### SMH, h = 60d (origins 2002-06-05 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-historical | 102 | ⚠ | 0.512 | 0.914 | 0.058 | 0.604 | 0.515 | 0.283 | 0.645 | 0.0767 | 0.0530 | -1.1% | 0.088 |
| garch-historical | 102 | ⚠ | 0.514 | 0.909 | 0.063 | 0.604 | 0.518 | 0.283 | 0.648 | 0.0767 | 0.0528 | -1.1% | 0.065 |
| garch_earn-historical | 102 | ⚠ | 0.514 | 0.909 | 0.063 | 0.604 | 0.518 | 0.283 | 0.648 | 0.0767 | 0.0528 | -1.1% | 0.065 |
| block_bootstrap-historical | 102 | ⚠ | 0.518 | 0.894 | 0.069 | 0.964 | 0.516 | 0.289 | 0.459 | 0.0773 | 0.0537 | -0.3% | 0.497 |
| gbm_t-historical | 102 | ⚠ | 0.566 | 0.926 | 0.056 | 0.604 | 0.517 | 0.271 | 0.353 | 0.0776 | 0.0564 | -0.0% | 0.646 |
| bootstrap-historical | 102 | ⚠ | 0.562 | 0.925 | 0.054 | 0.604 | 0.517 | 0.270 | 0.376 | 0.0776 | 0.0563 | -0.0% | 0.739 |
| fhs-zero | 102 | ⚠ | 0.454 | 0.917 | 0.028 | 0.024 | 0.611 | 0.272 | 0.001 | 0.0776 | 0.0564 | -0.0% | 0.998 |
| gbm-historical | 102 | ⚠ | 0.565 | 0.930 | 0.053 | 0.604 | 0.517 | 0.270 | 0.328 | 0.0776 | 0.0566 | +0.0% |  |
| jump-historical | 102 | ⚠ | 0.568 | 0.932 | 0.049 | 0.303 | 0.516 | 0.268 | 0.311 | 0.0776 | 0.0567 | +0.1% | 0.312 |
| garch_earn-zero | 102 | ⚠ | 0.447 | 0.920 | 0.028 | 0.024 | 0.613 | 0.272 | 0.001 | 0.0781 | 0.0573 | +0.6% | 0.861 |
| garch-zero | 102 | ⚠ | 0.447 | 0.920 | 0.028 | 0.024 | 0.613 | 0.272 | 0.001 | 0.0781 | 0.0573 | +0.6% | 0.861 |
| block_bootstrap-zero | 102 | ⚠ | 0.453 | 0.892 | 0.037 | 0.110 | 0.616 | 0.276 | 0.002 | 0.0781 | 0.0550 | +0.7% | 0.840 |
| bootstrap-zero | 102 | ⚠ | 0.502 | 0.935 | 0.027 | 0.110 | 0.609 | 0.258 | 0.000 | 0.0786 | 0.0580 | +1.3% | 0.707 |
| gbm_t-zero | 102 | ⚠ | 0.502 | 0.941 | 0.025 | 0.024 | 0.610 | 0.258 | 0.000 | 0.0787 | 0.0583 | +1.4% | 0.687 |
| jump-zero | 102 | ⚠ | 0.510 | 0.940 | 0.025 | 0.110 | 0.609 | 0.256 | 0.000 | 0.0787 | 0.0584 | +1.4% | 0.681 |
| gbm-zero | 102 | ⚠ | 0.504 | 0.939 | 0.027 | 0.110 | 0.609 | 0.257 | 0.000 | 0.0787 | 0.0581 | +1.4% | 0.684 |

### 2. Ranking across tickers

Mean over NVDA, AMD, SMH of the CRPS difference vs gbm-historical (equal weight), with mean cov90 and VaR95 rate.

#### h = 5d

| model | CRPS vs gbm-historical | cov90 | VaR95 | min n_ind |  |
|---|---:|---:|---:|---:|---|
| garch_earn-historical | -1.7% | 0.906 | 0.055 | 1232 |  |
| fhs-historical | -1.4% | 0.895 | 0.058 | 1232 |  |
| garch_earn-zero | -1.3% | 0.902 | 0.047 | 1232 |  |
| garch-historical | -1.3% | 0.897 | 0.059 | 1232 |  |
| fhs-zero | -1.0% | 0.894 | 0.049 | 1232 |  |
| garch-zero | -1.0% | 0.894 | 0.050 | 1232 |  |
| block_bootstrap-historical | -0.5% | 0.890 | 0.060 | 1232 |  |
| jump-historical | -0.4% | 0.902 | 0.057 | 1232 |  |
| bootstrap-historical | -0.4% | 0.904 | 0.056 | 1232 |  |
| gbm_t-historical | -0.3% | 0.902 | 0.056 | 1232 |  |
| block_bootstrap-zero | -0.2% | 0.894 | 0.049 | 1232 |  |
| bootstrap-zero | -0.1% | 0.905 | 0.047 | 1232 |  |
| jump-zero | -0.1% | 0.904 | 0.048 | 1232 |  |
| gbm-historical | +0.0% | 0.909 | 0.054 | 1232 |  |
| gbm_t-zero | +0.0% | 0.903 | 0.048 | 1232 |  |
| gbm-zero | +0.3% | 0.911 | 0.045 | 1232 |  |

#### h = 20d

| model | CRPS vs gbm-historical | cov90 | VaR95 | min n_ind |  |
|---|---:|---:|---:|---:|---|
| garch_earn-historical | -0.8% | 0.897 | 0.059 | 308 |  |
| fhs-historical | -0.7% | 0.884 | 0.062 | 308 |  |
| garch-historical | -0.6% | 0.884 | 0.063 | 308 |  |
| block_bootstrap-historical | -0.5% | 0.884 | 0.063 | 308 |  |
| fhs-zero | -0.3% | 0.882 | 0.046 | 308 |  |
| garch_earn-zero | -0.3% | 0.893 | 0.042 | 308 |  |
| garch-zero | -0.2% | 0.882 | 0.046 | 308 |  |
| bootstrap-historical | -0.2% | 0.896 | 0.058 | 308 |  |
| jump-historical | -0.2% | 0.901 | 0.056 | 308 |  |
| block_bootstrap-zero | -0.2% | 0.881 | 0.045 | 308 |  |
| gbm_t-historical | -0.1% | 0.895 | 0.058 | 308 |  |
| gbm-historical | +0.0% | 0.898 | 0.058 | 308 |  |
| bootstrap-zero | +0.2% | 0.895 | 0.044 | 308 |  |
| jump-zero | +0.3% | 0.900 | 0.043 | 308 |  |
| gbm_t-zero | +0.3% | 0.895 | 0.044 | 308 |  |
| gbm-zero | +0.4% | 0.899 | 0.044 | 308 |  |

#### h = 60d

| model | CRPS vs gbm-historical | cov90 | VaR95 | min n_ind |  |
|---|---:|---:|---:|---:|---|
| fhs-historical | -0.5% | 0.861 | 0.082 | 102 | ⚠ |
| garch_earn-historical | -0.4% | 0.875 | 0.075 | 102 | ⚠ |
| garch-historical | -0.2% | 0.861 | 0.083 | 102 | ⚠ |
| block_bootstrap-historical | -0.2% | 0.863 | 0.079 | 102 | ⚠ |
| bootstrap-historical | -0.1% | 0.877 | 0.072 | 102 | ⚠ |
| jump-historical | -0.1% | 0.886 | 0.067 | 102 | ⚠ |
| block_bootstrap-zero | -0.1% | 0.857 | 0.043 | 102 | ⚠ |
| fhs-zero | -0.1% | 0.857 | 0.044 | 102 | ⚠ |
| gbm-historical | +0.0% | 0.878 | 0.073 | 102 | ⚠ |
| gbm_t-historical | +0.0% | 0.877 | 0.074 | 102 | ⚠ |
| bootstrap-zero | +0.1% | 0.878 | 0.040 | 102 | ⚠ |
| garch-zero | +0.1% | 0.857 | 0.045 | 102 | ⚠ |
| gbm-zero | +0.2% | 0.881 | 0.041 | 102 | ⚠ |
| gbm_t-zero | +0.3% | 0.880 | 0.040 | 102 | ⚠ |
| garch_earn-zero | +0.3% | 0.875 | 0.041 | 102 | ⚠ |
| jump-zero | +0.4% | 0.886 | 0.038 | 102 | ⚠ |

### 3. Earnings windows (window 500)

Forecast windows (origin, origin + h] that contain an earnings reaction day vs those that do not.

#### NVDA, h = 5d (97 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 96 | 1125 | ⚠ | 0.688 | 0.911 | 0.135 | 0.055 | 0.0662 | 0.0355 | 0.0365 | 0.0248 |
| block_bootstrap-zero | 96 | 1125 | ⚠ | 0.708 | 0.917 | 0.115 | 0.039 | 0.0662 | 0.0358 | 0.0435 | 0.0258 |
| bootstrap-historical | 96 | 1125 | ⚠ | 0.677 | 0.929 | 0.135 | 0.048 | 0.0658 | 0.0355 | 0.0369 | 0.0251 |
| bootstrap-zero | 96 | 1125 | ⚠ | 0.698 | 0.931 | 0.115 | 0.036 | 0.0658 | 0.0358 | 0.0432 | 0.0260 |
| fhs-historical | 96 | 1125 | ⚠ | 0.615 | 0.907 | 0.156 | 0.061 | 0.0666 | 0.0351 | 0.0406 | 0.0245 |
| fhs-zero | 96 | 1125 | ⚠ | 0.656 | 0.905 | 0.125 | 0.047 | 0.0663 | 0.0355 | 0.0437 | 0.0255 |
| garch-historical | 96 | 1125 | ⚠ | 0.625 | 0.911 | 0.146 | 0.060 | 0.0664 | 0.0351 | 0.0415 | 0.0246 |
| garch-zero | 96 | 1125 | ⚠ | 0.667 | 0.908 | 0.125 | 0.046 | 0.0661 | 0.0355 | 0.0439 | 0.0255 |
| garch_earn-historical | 96 | 1125 | ⚠ | 0.885 | 0.911 | 0.052 | 0.060 | 0.0636 | 0.0351 | 0.0458 | 0.0246 |
| garch_earn-zero | 96 | 1125 | ⚠ | 0.896 | 0.908 | 0.042 | 0.046 | 0.0640 | 0.0355 | 0.0484 | 0.0255 |
| gbm-historical | 96 | 1125 | ⚠ | 0.708 | 0.937 | 0.125 | 0.044 | 0.0653 | 0.0358 | 0.0372 | 0.0258 |
| gbm-zero | 96 | 1125 | ⚠ | 0.729 | 0.940 | 0.104 | 0.032 | 0.0653 | 0.0360 | 0.0416 | 0.0266 |
| gbm_t-historical | 96 | 1125 | ⚠ | 0.688 | 0.931 | 0.135 | 0.046 | 0.0658 | 0.0355 | 0.0369 | 0.0249 |
| gbm_t-zero | 96 | 1125 | ⚠ | 0.708 | 0.926 | 0.115 | 0.036 | 0.0658 | 0.0358 | 0.0430 | 0.0260 |
| jump-historical | 96 | 1125 | ⚠ | 0.677 | 0.928 | 0.135 | 0.049 | 0.0657 | 0.0355 | 0.0372 | 0.0249 |
| jump-zero | 96 | 1125 | ⚠ | 0.688 | 0.932 | 0.125 | 0.035 | 0.0658 | 0.0359 | 0.0428 | 0.0259 |

#### NVDA, h = 20d (97 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 96 | 209 | ⚠ | 0.843 | 0.909 | 0.065 | 0.060 | 0.0882 | 0.0736 | 0.0611 | 0.0514 |
| block_bootstrap-zero | 96 | 209 | ⚠ | 0.825 | 0.914 | 0.042 | 0.036 | 0.0903 | 0.0743 | 0.0634 | 0.0546 |
| bootstrap-historical | 96 | 209 | ⚠ | 0.846 | 0.921 | 0.065 | 0.053 | 0.0883 | 0.0738 | 0.0608 | 0.0528 |
| bootstrap-zero | 96 | 209 | ⚠ | 0.830 | 0.919 | 0.042 | 0.036 | 0.0905 | 0.0746 | 0.0616 | 0.0549 |
| fhs-historical | 96 | 209 | ⚠ | 0.814 | 0.908 | 0.068 | 0.054 | 0.0889 | 0.0732 | 0.0607 | 0.0502 |
| fhs-zero | 96 | 209 | ⚠ | 0.804 | 0.906 | 0.047 | 0.039 | 0.0909 | 0.0742 | 0.0625 | 0.0531 |
| garch-historical | 96 | 209 | ⚠ | 0.806 | 0.909 | 0.076 | 0.055 | 0.0893 | 0.0735 | 0.0614 | 0.0504 |
| garch-zero | 96 | 209 | ⚠ | 0.804 | 0.904 | 0.047 | 0.037 | 0.0911 | 0.0742 | 0.0625 | 0.0534 |
| garch_earn-historical | 96 | 209 | ⚠ | 0.893 | 0.909 | 0.047 | 0.055 | 0.0883 | 0.0735 | 0.0642 | 0.0504 |
| garch_earn-zero | 96 | 209 | ⚠ | 0.877 | 0.904 | 0.024 | 0.037 | 0.0911 | 0.0742 | 0.0660 | 0.0534 |
| gbm-historical | 96 | 209 | ⚠ | 0.851 | 0.925 | 0.063 | 0.051 | 0.0885 | 0.0741 | 0.0610 | 0.0533 |
| gbm-zero | 96 | 209 | ⚠ | 0.840 | 0.922 | 0.042 | 0.036 | 0.0906 | 0.0748 | 0.0623 | 0.0555 |
| gbm_t-historical | 96 | 209 | ⚠ | 0.840 | 0.923 | 0.068 | 0.051 | 0.0886 | 0.0739 | 0.0610 | 0.0525 |
| gbm_t-zero | 96 | 209 | ⚠ | 0.825 | 0.919 | 0.042 | 0.036 | 0.0908 | 0.0747 | 0.0623 | 0.0547 |
| jump-historical | 96 | 209 | ⚠ | 0.869 | 0.923 | 0.058 | 0.051 | 0.0884 | 0.0738 | 0.0610 | 0.0524 |
| jump-zero | 96 | 209 | ⚠ | 0.843 | 0.925 | 0.039 | 0.036 | 0.0908 | 0.0747 | 0.0621 | 0.0551 |

#### NVDA, h = 60d (97 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 94 | 7 | ⚠ | 0.879 | 0.890 | 0.071 | 0.068 | 0.1497 | 0.1317 | 0.1109 | 0.0982 |
| block_bootstrap-zero | 94 | 7 | ⚠ | 0.843 | 0.877 | 0.032 | 0.014 | 0.1540 | 0.1536 | 0.1137 | 0.1292 |
| bootstrap-historical | 94 | 7 | ⚠ | 0.881 | 0.918 | 0.072 | 0.041 | 0.1499 | 0.1310 | 0.1095 | 0.0965 |
| bootstrap-zero | 94 | 7 | ⚠ | 0.863 | 0.877 | 0.032 | 0.014 | 0.1543 | 0.1546 | 0.1145 | 0.1292 |
| fhs-historical | 94 | 7 | ⚠ | 0.853 | 0.918 | 0.090 | 0.027 | 0.1499 | 0.1333 | 0.1080 | 0.0951 |
| fhs-zero | 94 | 7 | ⚠ | 0.815 | 0.849 | 0.047 | 0.014 | 0.1543 | 0.1574 | 0.1110 | 0.1315 |
| garch-historical | 94 | 7 | ⚠ | 0.853 | 0.918 | 0.088 | 0.027 | 0.1508 | 0.1336 | 0.1093 | 0.1003 |
| garch-zero | 94 | 7 | ⚠ | 0.819 | 0.877 | 0.047 | 0.014 | 0.1549 | 0.1574 | 0.1114 | 0.1341 |
| garch_earn-historical | 94 | 7 | ⚠ | 0.888 | 0.918 | 0.071 | 0.027 | 0.1501 | 0.1336 | 0.1104 | 0.1003 |
| garch_earn-zero | 94 | 7 | ⚠ | 0.864 | 0.877 | 0.036 | 0.014 | 0.1553 | 0.1574 | 0.1144 | 0.1341 |
| gbm-historical | 94 | 7 | ⚠ | 0.879 | 0.904 | 0.073 | 0.041 | 0.1504 | 0.1321 | 0.1110 | 0.0994 |
| gbm-zero | 94 | 7 | ⚠ | 0.864 | 0.890 | 0.034 | 0.014 | 0.1545 | 0.1554 | 0.1142 | 0.1312 |
| gbm_t-historical | 94 | 7 | ⚠ | 0.881 | 0.904 | 0.072 | 0.041 | 0.1504 | 0.1321 | 0.1109 | 0.1001 |
| gbm_t-zero | 94 | 7 | ⚠ | 0.860 | 0.877 | 0.034 | 0.014 | 0.1546 | 0.1558 | 0.1132 | 0.1270 |
| jump-historical | 94 | 7 | ⚠ | 0.892 | 0.918 | 0.067 | 0.041 | 0.1502 | 0.1326 | 0.1108 | 0.1002 |
| jump-zero | 94 | 7 | ⚠ | 0.872 | 0.904 | 0.032 | 0.014 | 0.1551 | 0.1564 | 0.1156 | 0.1330 |

#### AMD, h = 5d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 98 | 1140 | ⚠ | 0.684 | 0.911 | 0.184 | 0.039 | 0.0846 | 0.0427 | 0.0529 | 0.0287 |
| block_bootstrap-zero | 98 | 1140 | ⚠ | 0.694 | 0.911 | 0.173 | 0.035 | 0.0828 | 0.0428 | 0.0517 | 0.0297 |
| bootstrap-historical | 98 | 1140 | ⚠ | 0.673 | 0.914 | 0.194 | 0.040 | 0.0848 | 0.0428 | 0.0520 | 0.0290 |
| bootstrap-zero | 98 | 1140 | ⚠ | 0.684 | 0.912 | 0.184 | 0.034 | 0.0830 | 0.0429 | 0.0518 | 0.0300 |
| fhs-historical | 98 | 1140 | ⚠ | 0.663 | 0.915 | 0.204 | 0.037 | 0.0850 | 0.0424 | 0.0543 | 0.0287 |
| fhs-zero | 98 | 1140 | ⚠ | 0.643 | 0.913 | 0.204 | 0.032 | 0.0834 | 0.0425 | 0.0543 | 0.0293 |
| garch-historical | 98 | 1140 | ⚠ | 0.663 | 0.917 | 0.204 | 0.036 | 0.0849 | 0.0424 | 0.0545 | 0.0284 |
| garch-zero | 98 | 1140 | ⚠ | 0.653 | 0.912 | 0.194 | 0.034 | 0.0832 | 0.0425 | 0.0527 | 0.0292 |
| garch_earn-historical | 98 | 1140 | ⚠ | 0.837 | 0.917 | 0.122 | 0.036 | 0.0782 | 0.0424 | 0.0517 | 0.0284 |
| garch_earn-zero | 98 | 1140 | ⚠ | 0.847 | 0.912 | 0.102 | 0.034 | 0.0767 | 0.0425 | 0.0516 | 0.0292 |
| gbm-historical | 98 | 1140 | ⚠ | 0.684 | 0.918 | 0.194 | 0.038 | 0.0840 | 0.0430 | 0.0516 | 0.0298 |
| gbm-zero | 98 | 1140 | ⚠ | 0.684 | 0.918 | 0.184 | 0.033 | 0.0822 | 0.0431 | 0.0500 | 0.0308 |
| gbm_t-historical | 98 | 1140 | ⚠ | 0.673 | 0.912 | 0.194 | 0.039 | 0.0850 | 0.0428 | 0.0530 | 0.0286 |
| gbm_t-zero | 98 | 1140 | ⚠ | 0.684 | 0.911 | 0.184 | 0.035 | 0.0832 | 0.0429 | 0.0507 | 0.0294 |
| jump-historical | 98 | 1140 | ⚠ | 0.673 | 0.911 | 0.194 | 0.040 | 0.0850 | 0.0427 | 0.0528 | 0.0289 |
| jump-zero | 98 | 1140 | ⚠ | 0.684 | 0.909 | 0.184 | 0.036 | 0.0831 | 0.0429 | 0.0524 | 0.0299 |

#### AMD, h = 20d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 98 | 211 | ⚠ | 0.827 | 0.885 | 0.084 | 0.053 | 0.1091 | 0.0919 | 0.0782 | 0.0621 |
| block_bootstrap-zero | 98 | 211 | ⚠ | 0.829 | 0.886 | 0.069 | 0.046 | 0.1069 | 0.0918 | 0.0751 | 0.0624 |
| bootstrap-historical | 98 | 211 | ⚠ | 0.827 | 0.891 | 0.089 | 0.052 | 0.1089 | 0.0921 | 0.0769 | 0.0619 |
| bootstrap-zero | 98 | 211 | ⚠ | 0.834 | 0.890 | 0.071 | 0.046 | 0.1069 | 0.0920 | 0.0734 | 0.0621 |
| fhs-historical | 98 | 211 | ⚠ | 0.821 | 0.883 | 0.087 | 0.056 | 0.1089 | 0.0918 | 0.0772 | 0.0624 |
| fhs-zero | 98 | 211 | ⚠ | 0.816 | 0.886 | 0.074 | 0.045 | 0.1066 | 0.0918 | 0.0748 | 0.0616 |
| garch-historical | 98 | 211 | ⚠ | 0.816 | 0.880 | 0.089 | 0.058 | 0.1089 | 0.0919 | 0.0766 | 0.0623 |
| garch-zero | 98 | 211 | ⚠ | 0.811 | 0.884 | 0.077 | 0.046 | 0.1065 | 0.0916 | 0.0743 | 0.0616 |
| garch_earn-historical | 98 | 211 | ⚠ | 0.890 | 0.880 | 0.056 | 0.058 | 0.1074 | 0.0919 | 0.0776 | 0.0623 |
| garch_earn-zero | 98 | 211 | ⚠ | 0.883 | 0.884 | 0.048 | 0.046 | 0.1057 | 0.0916 | 0.0755 | 0.0616 |
| gbm-historical | 98 | 211 | ⚠ | 0.834 | 0.892 | 0.082 | 0.053 | 0.1088 | 0.0922 | 0.0767 | 0.0623 |
| gbm-zero | 98 | 211 | ⚠ | 0.834 | 0.891 | 0.071 | 0.045 | 0.1067 | 0.0921 | 0.0745 | 0.0620 |
| gbm_t-historical | 98 | 211 | ⚠ | 0.829 | 0.883 | 0.084 | 0.053 | 0.1092 | 0.0920 | 0.0767 | 0.0614 |
| gbm_t-zero | 98 | 211 | ⚠ | 0.819 | 0.888 | 0.082 | 0.045 | 0.1070 | 0.0918 | 0.0742 | 0.0612 |
| jump-historical | 98 | 211 | ⚠ | 0.834 | 0.890 | 0.084 | 0.051 | 0.1088 | 0.0919 | 0.0764 | 0.0618 |
| jump-zero | 98 | 211 | ⚠ | 0.834 | 0.894 | 0.071 | 0.043 | 0.1069 | 0.0920 | 0.0735 | 0.0624 |

#### AMD, h = 60d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 98 | 5 | ⚠ | 0.844 | 0.820 | 0.070 | 0.082 | 0.1814 | 0.1858 | 0.1242 | 0.1284 |
| block_bootstrap-zero | 98 | 5 | ⚠ | 0.846 | 0.836 | 0.041 | 0.066 | 0.1765 | 0.1949 | 0.1199 | 0.1333 |
| bootstrap-historical | 98 | 5 | ⚠ | 0.846 | 0.820 | 0.065 | 0.082 | 0.1814 | 0.1861 | 0.1248 | 0.1266 |
| bootstrap-zero | 98 | 5 | ⚠ | 0.852 | 0.820 | 0.042 | 0.066 | 0.1767 | 0.1954 | 0.1200 | 0.1339 |
| fhs-historical | 98 | 5 | ⚠ | 0.840 | 0.836 | 0.069 | 0.082 | 0.1814 | 0.1860 | 0.1248 | 0.1357 |
| fhs-zero | 98 | 5 | ⚠ | 0.839 | 0.852 | 0.047 | 0.049 | 0.1771 | 0.1956 | 0.1222 | 0.1353 |
| garch-historical | 98 | 5 | ⚠ | 0.836 | 0.852 | 0.075 | 0.066 | 0.1815 | 0.1862 | 0.1249 | 0.1386 |
| garch-zero | 98 | 5 | ⚠ | 0.833 | 0.836 | 0.048 | 0.066 | 0.1767 | 0.1953 | 0.1209 | 0.1335 |
| garch_earn-historical | 98 | 5 | ⚠ | 0.857 | 0.852 | 0.062 | 0.066 | 0.1810 | 0.1862 | 0.1266 | 0.1386 |
| garch_earn-zero | 98 | 5 | ⚠ | 0.856 | 0.836 | 0.041 | 0.066 | 0.1774 | 0.1953 | 0.1233 | 0.1335 |
| gbm-historical | 98 | 5 | ⚠ | 0.846 | 0.820 | 0.069 | 0.082 | 0.1814 | 0.1861 | 0.1253 | 0.1267 |
| gbm-zero | 98 | 5 | ⚠ | 0.854 | 0.820 | 0.044 | 0.066 | 0.1765 | 0.1949 | 0.1191 | 0.1334 |
| gbm_t-historical | 98 | 5 | ⚠ | 0.842 | 0.820 | 0.070 | 0.082 | 0.1814 | 0.1859 | 0.1249 | 0.1216 |
| gbm_t-zero | 98 | 5 | ⚠ | 0.851 | 0.820 | 0.044 | 0.066 | 0.1765 | 0.1954 | 0.1183 | 0.1319 |
| jump-historical | 98 | 5 | ⚠ | 0.860 | 0.820 | 0.057 | 0.082 | 0.1810 | 0.1848 | 0.1245 | 0.1264 |
| jump-zero | 98 | 5 | ⚠ | 0.858 | 0.836 | 0.040 | 0.066 | 0.1768 | 0.1949 | 0.1205 | 0.1376 |

### 4. Fit-window sensitivity (common origins)

#### NVDA: CRPS by horizon / window (origins from 2007-01-05; h5: n_ind 1001, h20: n_ind 250, h60: n_ind 83 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.0362 | 0.0363 | 0.0363 | 0.0741 | 0.0733 | 0.0730 | 0.1428 | 0.1349 | 0.1340 |
| block_bootstrap-zero | 0.0366 | 0.0367 | 0.0368 | 0.0751 | 0.0758 | 0.0757 | 0.1474 | 0.1491 | 0.1484 |
| bootstrap-historical | 0.0363 | 0.0363 | 0.0365 | 0.0743 | 0.0734 | 0.0734 | 0.1433 | 0.1349 | 0.1343 |
| bootstrap-zero | 0.0366 | 0.0368 | 0.0369 | 0.0756 | 0.0762 | 0.0763 | 0.1479 | 0.1493 | 0.1490 |
| fhs-historical | 0.0359 | 0.0358 | 0.0358 | 0.0738 | 0.0725 | 0.0724 | 0.1429 | 0.1340 | 0.1336 |
| fhs-zero | 0.0363 | 0.0363 | 0.0363 | 0.0752 | 0.0754 | 0.0755 | 0.1479 | 0.1488 | 0.1487 |
| garch-historical | 0.0359 | 0.0358 | 0.0358 | 0.0741 | 0.0725 | 0.0723 | 0.1436 | 0.1339 | 0.1332 |
| garch-zero | 0.0362 | 0.0363 | 0.0363 | 0.0752 | 0.0752 | 0.0752 | 0.1482 | 0.1481 | 0.1477 |
| garch_earn-historical | 0.0357 | 0.0357 | 0.0358 | 0.0739 | 0.0725 | 0.0724 | 0.1429 | 0.1336 | 0.1329 |
| garch_earn-zero | 0.0361 | 0.0362 | 0.0362 | 0.0752 | 0.0752 | 0.0753 | 0.1481 | 0.1480 | 0.1477 |
| gbm-historical | 0.0364 | 0.0364 | 0.0367 | 0.0746 | 0.0735 | 0.0737 | 0.1435 | 0.1349 | 0.1344 |
| gbm-zero | 0.0366 | 0.0368 | 0.0372 | 0.0756 | 0.0761 | 0.0765 | 0.1478 | 0.1489 | 0.1491 |
| gbm_t-historical | 0.0363 | 0.0363 | 0.0364 | 0.0745 | 0.0733 | 0.0734 | 0.1436 | 0.1349 | 0.1343 |
| gbm_t-zero | 0.0366 | 0.0368 | 0.0369 | 0.0756 | 0.0760 | 0.0763 | 0.1479 | 0.1492 | 0.1493 |
| jump-historical | 0.0362 | 0.0363 | 0.0365 | 0.0743 | 0.0733 | 0.0735 | 0.1432 | 0.1347 | 0.1342 |
| jump-zero | 0.0366 | 0.0368 | 0.0369 | 0.0755 | 0.0760 | 0.0764 | 0.1480 | 0.1491 | 0.1492 |

#### NVDA: median CRPS by horizon / window (origins from 2007-01-05; h5: n_ind 1001, h20: n_ind 250, h60: n_ind 83 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.0236 | 0.0232 | 0.0239 | 0.0496 | 0.0484 | 0.0500 | 0.1015 | 0.0906 | 0.0931 |
| block_bootstrap-zero | 0.0250 | 0.0244 | 0.0245 | 0.0510 | 0.0511 | 0.0521 | 0.1038 | 0.1024 | 0.1038 |
| bootstrap-historical | 0.0241 | 0.0241 | 0.0246 | 0.0504 | 0.0489 | 0.0506 | 0.1020 | 0.0909 | 0.0939 |
| bootstrap-zero | 0.0252 | 0.0247 | 0.0251 | 0.0525 | 0.0517 | 0.0523 | 0.1024 | 0.1031 | 0.1057 |
| fhs-historical | 0.0239 | 0.0241 | 0.0240 | 0.0501 | 0.0488 | 0.0491 | 0.1022 | 0.0906 | 0.0915 |
| fhs-zero | 0.0254 | 0.0252 | 0.0254 | 0.0527 | 0.0519 | 0.0517 | 0.1043 | 0.1043 | 0.1041 |
| garch-historical | 0.0243 | 0.0242 | 0.0242 | 0.0502 | 0.0485 | 0.0495 | 0.1025 | 0.0916 | 0.0919 |
| garch-zero | 0.0253 | 0.0252 | 0.0254 | 0.0521 | 0.0517 | 0.0519 | 0.1033 | 0.1032 | 0.1020 |
| garch_earn-historical | 0.0246 | 0.0250 | 0.0254 | 0.0509 | 0.0501 | 0.0509 | 0.1025 | 0.0923 | 0.0929 |
| garch_earn-zero | 0.0259 | 0.0259 | 0.0259 | 0.0531 | 0.0531 | 0.0539 | 0.1055 | 0.1044 | 0.1045 |
| gbm-historical | 0.0246 | 0.0248 | 0.0259 | 0.0509 | 0.0496 | 0.0515 | 0.1018 | 0.0916 | 0.0940 |
| gbm-zero | 0.0255 | 0.0253 | 0.0261 | 0.0526 | 0.0515 | 0.0532 | 0.1033 | 0.1031 | 0.1062 |
| gbm_t-historical | 0.0239 | 0.0241 | 0.0246 | 0.0507 | 0.0488 | 0.0505 | 0.1022 | 0.0911 | 0.0932 |
| gbm_t-zero | 0.0251 | 0.0249 | 0.0252 | 0.0524 | 0.0512 | 0.0520 | 0.1029 | 0.1043 | 0.1054 |
| jump-historical | 0.0240 | 0.0240 | 0.0245 | 0.0507 | 0.0493 | 0.0509 | 0.1026 | 0.0909 | 0.0937 |
| jump-zero | 0.0253 | 0.0247 | 0.0250 | 0.0525 | 0.0513 | 0.0525 | 0.1038 | 0.1045 | 0.1061 |

#### NVDA: cov90 by horizon / window (origins from 2007-01-05; h5: n_ind 1001, h20: n_ind 250, h60: n_ind 83 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.886 | 0.888 | 0.900 | 0.875 | 0.891 | 0.905 | 0.865 | 0.870 | 0.899 |
| block_bootstrap-zero | 0.893 | 0.885 | 0.906 | 0.873 | 0.878 | 0.894 | 0.823 | 0.816 | 0.841 |
| bootstrap-historical | 0.906 | 0.896 | 0.912 | 0.889 | 0.900 | 0.917 | 0.873 | 0.878 | 0.913 |
| bootstrap-zero | 0.908 | 0.897 | 0.916 | 0.886 | 0.891 | 0.904 | 0.849 | 0.841 | 0.867 |
| fhs-historical | 0.890 | 0.890 | 0.886 | 0.887 | 0.889 | 0.893 | 0.861 | 0.873 | 0.872 |
| fhs-zero | 0.893 | 0.884 | 0.888 | 0.882 | 0.881 | 0.878 | 0.823 | 0.828 | 0.821 |
| garch-historical | 0.890 | 0.887 | 0.893 | 0.880 | 0.888 | 0.898 | 0.859 | 0.871 | 0.878 |
| garch-zero | 0.888 | 0.887 | 0.897 | 0.878 | 0.885 | 0.881 | 0.819 | 0.834 | 0.828 |
| garch_earn-historical | 0.909 | 0.901 | 0.910 | 0.902 | 0.908 | 0.919 | 0.884 | 0.895 | 0.900 |
| garch_earn-zero | 0.904 | 0.900 | 0.912 | 0.894 | 0.899 | 0.903 | 0.853 | 0.863 | 0.868 |
| gbm-historical | 0.913 | 0.907 | 0.921 | 0.894 | 0.900 | 0.920 | 0.871 | 0.874 | 0.911 |
| gbm-zero | 0.917 | 0.908 | 0.925 | 0.886 | 0.892 | 0.904 | 0.849 | 0.843 | 0.867 |
| gbm_t-historical | 0.904 | 0.895 | 0.907 | 0.890 | 0.899 | 0.914 | 0.872 | 0.875 | 0.906 |
| gbm_t-zero | 0.902 | 0.897 | 0.913 | 0.883 | 0.886 | 0.902 | 0.845 | 0.841 | 0.858 |
| jump-historical | 0.905 | 0.898 | 0.904 | 0.898 | 0.905 | 0.916 | 0.883 | 0.879 | 0.910 |
| jump-zero | 0.907 | 0.893 | 0.910 | 0.891 | 0.891 | 0.907 | 0.858 | 0.842 | 0.868 |

#### NVDA: VaR95 rate by horizon / window (origins from 2007-01-05; h5: n_ind 1001, h20: n_ind 250, h60: n_ind 83 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.067 | 0.062 | 0.058 | 0.070 | 0.053 | 0.052 | 0.082 | 0.062 | 0.053 |
| block_bootstrap-zero | 0.049 | 0.051 | 0.038 | 0.043 | 0.036 | 0.034 | 0.036 | 0.034 | 0.020 |
| bootstrap-historical | 0.059 | 0.063 | 0.054 | 0.062 | 0.057 | 0.046 | 0.079 | 0.061 | 0.049 |
| bootstrap-zero | 0.046 | 0.051 | 0.038 | 0.041 | 0.038 | 0.032 | 0.036 | 0.033 | 0.020 |
| fhs-historical | 0.067 | 0.067 | 0.069 | 0.058 | 0.057 | 0.054 | 0.087 | 0.072 | 0.065 |
| fhs-zero | 0.050 | 0.060 | 0.055 | 0.039 | 0.041 | 0.041 | 0.043 | 0.039 | 0.039 |
| garch-historical | 0.069 | 0.070 | 0.066 | 0.062 | 0.059 | 0.050 | 0.084 | 0.072 | 0.063 |
| garch-zero | 0.054 | 0.058 | 0.051 | 0.039 | 0.040 | 0.038 | 0.044 | 0.040 | 0.037 |
| garch_earn-historical | 0.061 | 0.062 | 0.058 | 0.054 | 0.049 | 0.042 | 0.074 | 0.058 | 0.053 |
| garch_earn-zero | 0.047 | 0.051 | 0.044 | 0.032 | 0.033 | 0.032 | 0.036 | 0.034 | 0.024 |
| gbm-historical | 0.056 | 0.055 | 0.050 | 0.060 | 0.054 | 0.046 | 0.078 | 0.064 | 0.051 |
| gbm-zero | 0.042 | 0.044 | 0.035 | 0.041 | 0.039 | 0.034 | 0.037 | 0.033 | 0.020 |
| gbm_t-historical | 0.060 | 0.062 | 0.058 | 0.061 | 0.055 | 0.047 | 0.078 | 0.063 | 0.053 |
| gbm_t-zero | 0.047 | 0.051 | 0.040 | 0.041 | 0.041 | 0.032 | 0.037 | 0.034 | 0.022 |
| jump-historical | 0.060 | 0.062 | 0.058 | 0.058 | 0.052 | 0.045 | 0.073 | 0.061 | 0.052 |
| jump-zero | 0.046 | 0.053 | 0.042 | 0.040 | 0.040 | 0.031 | 0.035 | 0.035 | 0.018 |

#### AMD: CRPS by horizon / window (origins from 1988-02-12; h5: n_ind 1954, h20: n_ind 488, h60: n_ind 162)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.0464 | 0.0464 | 0.0464 | 0.0994 | 0.0986 | 0.0979 | 0.1942 | 0.1884 | 0.1853 |
| block_bootstrap-zero | 0.0463 | 0.0465 | 0.0464 | 0.0984 | 0.0984 | 0.0983 | 0.1884 | 0.1880 | 0.1871 |
| bootstrap-historical | 0.0464 | 0.0464 | 0.0464 | 0.0994 | 0.0984 | 0.0979 | 0.1941 | 0.1880 | 0.1856 |
| bootstrap-zero | 0.0463 | 0.0464 | 0.0464 | 0.0985 | 0.0983 | 0.0983 | 0.1885 | 0.1878 | 0.1875 |
| fhs-historical | 0.0461 | 0.0462 | 0.0460 | 0.0991 | 0.0982 | 0.0976 | 0.1935 | 0.1874 | 0.1852 |
| fhs-zero | 0.0460 | 0.0462 | 0.0461 | 0.0983 | 0.0983 | 0.0982 | 0.1886 | 0.1881 | 0.1877 |
| garch-historical | 0.0462 | 0.0462 | 0.0460 | 0.0992 | 0.0982 | 0.0976 | 0.1938 | 0.1875 | 0.1851 |
| garch-zero | 0.0460 | 0.0462 | 0.0461 | 0.0982 | 0.0983 | 0.0982 | 0.1885 | 0.1881 | 0.1877 |
| garch_earn-historical | 0.0458 | 0.0459 | 0.0458 | 0.0989 | 0.0980 | 0.0975 | 0.1935 | 0.1875 | 0.1852 |
| garch_earn-zero | 0.0457 | 0.0459 | 0.0459 | 0.0981 | 0.0981 | 0.0981 | 0.1889 | 0.1886 | 0.1883 |
| gbm-historical | 0.0466 | 0.0466 | 0.0466 | 0.0995 | 0.0985 | 0.0980 | 0.1943 | 0.1880 | 0.1856 |
| gbm-zero | 0.0465 | 0.0466 | 0.0466 | 0.0986 | 0.0984 | 0.0984 | 0.1887 | 0.1877 | 0.1875 |
| gbm_t-historical | 0.0464 | 0.0464 | 0.0464 | 0.0995 | 0.0984 | 0.0979 | 0.1943 | 0.1881 | 0.1857 |
| gbm_t-zero | 0.0463 | 0.0464 | 0.0464 | 0.0986 | 0.0984 | 0.0984 | 0.1887 | 0.1879 | 0.1876 |
| jump-historical | 0.0463 | 0.0464 | 0.0464 | 0.0993 | 0.0984 | 0.0978 | 0.1937 | 0.1879 | 0.1854 |
| jump-zero | 0.0463 | 0.0464 | 0.0464 | 0.0985 | 0.0985 | 0.0983 | 0.1886 | 0.1879 | 0.1876 |

#### AMD: median CRPS by horizon / window (origins from 1988-02-12; h5: n_ind 1954, h20: n_ind 488, h60: n_ind 162)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.0306 | 0.0302 | 0.0299 | 0.0669 | 0.0655 | 0.0656 | 0.1302 | 0.1266 | 0.1258 |
| block_bootstrap-zero | 0.0305 | 0.0301 | 0.0300 | 0.0661 | 0.0657 | 0.0656 | 0.1271 | 0.1263 | 0.1246 |
| bootstrap-historical | 0.0308 | 0.0304 | 0.0300 | 0.0664 | 0.0656 | 0.0661 | 0.1318 | 0.1262 | 0.1249 |
| bootstrap-zero | 0.0308 | 0.0303 | 0.0302 | 0.0664 | 0.0664 | 0.0654 | 0.1270 | 0.1262 | 0.1241 |
| fhs-historical | 0.0309 | 0.0306 | 0.0305 | 0.0674 | 0.0661 | 0.0669 | 0.1320 | 0.1260 | 0.1256 |
| fhs-zero | 0.0306 | 0.0306 | 0.0306 | 0.0669 | 0.0671 | 0.0668 | 0.1290 | 0.1283 | 0.1280 |
| garch-historical | 0.0307 | 0.0307 | 0.0307 | 0.0678 | 0.0661 | 0.0671 | 0.1322 | 0.1263 | 0.1260 |
| garch-zero | 0.0306 | 0.0306 | 0.0308 | 0.0668 | 0.0669 | 0.0665 | 0.1297 | 0.1279 | 0.1282 |
| garch_earn-historical | 0.0310 | 0.0311 | 0.0310 | 0.0688 | 0.0669 | 0.0677 | 0.1329 | 0.1271 | 0.1266 |
| garch_earn-zero | 0.0309 | 0.0309 | 0.0313 | 0.0670 | 0.0674 | 0.0667 | 0.1308 | 0.1297 | 0.1290 |
| gbm-historical | 0.0314 | 0.0309 | 0.0307 | 0.0670 | 0.0661 | 0.0661 | 0.1321 | 0.1261 | 0.1255 |
| gbm-zero | 0.0314 | 0.0311 | 0.0309 | 0.0669 | 0.0663 | 0.0654 | 0.1287 | 0.1259 | 0.1245 |
| gbm_t-historical | 0.0308 | 0.0301 | 0.0300 | 0.0666 | 0.0658 | 0.0657 | 0.1318 | 0.1257 | 0.1254 |
| gbm_t-zero | 0.0307 | 0.0304 | 0.0301 | 0.0662 | 0.0657 | 0.0652 | 0.1275 | 0.1259 | 0.1248 |
| jump-historical | 0.0306 | 0.0302 | 0.0299 | 0.0666 | 0.0658 | 0.0655 | 0.1318 | 0.1264 | 0.1258 |
| jump-zero | 0.0306 | 0.0302 | 0.0301 | 0.0670 | 0.0661 | 0.0650 | 0.1281 | 0.1258 | 0.1251 |

#### AMD: cov90 by horizon / window (origins from 1988-02-12; h5: n_ind 1954, h20: n_ind 488, h60: n_ind 162)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.887 | 0.892 | 0.894 | 0.863 | 0.874 | 0.885 | 0.822 | 0.847 | 0.854 |
| block_bootstrap-zero | 0.887 | 0.888 | 0.890 | 0.863 | 0.876 | 0.883 | 0.827 | 0.836 | 0.843 |
| bootstrap-historical | 0.893 | 0.897 | 0.896 | 0.863 | 0.873 | 0.882 | 0.822 | 0.834 | 0.840 |
| bootstrap-zero | 0.891 | 0.892 | 0.893 | 0.866 | 0.873 | 0.879 | 0.828 | 0.830 | 0.823 |
| fhs-historical | 0.892 | 0.890 | 0.889 | 0.858 | 0.871 | 0.870 | 0.818 | 0.834 | 0.835 |
| fhs-zero | 0.892 | 0.888 | 0.886 | 0.860 | 0.861 | 0.867 | 0.827 | 0.822 | 0.821 |
| garch-historical | 0.895 | 0.888 | 0.892 | 0.859 | 0.868 | 0.870 | 0.819 | 0.837 | 0.840 |
| garch-zero | 0.890 | 0.888 | 0.891 | 0.859 | 0.864 | 0.869 | 0.821 | 0.826 | 0.826 |
| garch_earn-historical | 0.903 | 0.898 | 0.899 | 0.873 | 0.881 | 0.884 | 0.832 | 0.848 | 0.852 |
| garch_earn-zero | 0.900 | 0.899 | 0.898 | 0.873 | 0.875 | 0.883 | 0.835 | 0.841 | 0.840 |
| gbm-historical | 0.899 | 0.903 | 0.904 | 0.866 | 0.878 | 0.886 | 0.824 | 0.837 | 0.838 |
| gbm-zero | 0.898 | 0.902 | 0.900 | 0.868 | 0.876 | 0.884 | 0.833 | 0.834 | 0.829 |
| gbm_t-historical | 0.891 | 0.895 | 0.893 | 0.860 | 0.869 | 0.880 | 0.819 | 0.830 | 0.833 |
| gbm_t-zero | 0.892 | 0.890 | 0.889 | 0.862 | 0.869 | 0.877 | 0.829 | 0.828 | 0.824 |
| jump-historical | 0.891 | 0.892 | 0.892 | 0.866 | 0.879 | 0.884 | 0.833 | 0.840 | 0.842 |
| jump-zero | 0.889 | 0.886 | 0.887 | 0.871 | 0.878 | 0.885 | 0.836 | 0.836 | 0.834 |

#### AMD: VaR95 rate by horizon / window (origins from 1988-02-12; h5: n_ind 1954, h20: n_ind 488, h60: n_ind 162)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.053 | 0.055 | 0.052 | 0.067 | 0.061 | 0.055 | 0.087 | 0.068 | 0.059 |
| block_bootstrap-zero | 0.049 | 0.050 | 0.050 | 0.057 | 0.048 | 0.047 | 0.056 | 0.047 | 0.046 |
| bootstrap-historical | 0.051 | 0.049 | 0.048 | 0.070 | 0.063 | 0.058 | 0.085 | 0.075 | 0.066 |
| bootstrap-zero | 0.047 | 0.047 | 0.045 | 0.057 | 0.050 | 0.048 | 0.057 | 0.052 | 0.053 |
| fhs-historical | 0.052 | 0.052 | 0.052 | 0.071 | 0.068 | 0.067 | 0.089 | 0.081 | 0.074 |
| fhs-zero | 0.046 | 0.047 | 0.050 | 0.057 | 0.058 | 0.051 | 0.057 | 0.057 | 0.055 |
| garch-historical | 0.050 | 0.051 | 0.051 | 0.071 | 0.070 | 0.067 | 0.090 | 0.081 | 0.072 |
| garch-zero | 0.047 | 0.048 | 0.046 | 0.056 | 0.056 | 0.053 | 0.059 | 0.056 | 0.054 |
| garch_earn-historical | 0.046 | 0.046 | 0.046 | 0.064 | 0.064 | 0.060 | 0.082 | 0.076 | 0.067 |
| garch_earn-zero | 0.042 | 0.042 | 0.042 | 0.051 | 0.051 | 0.047 | 0.055 | 0.051 | 0.050 |
| gbm-historical | 0.048 | 0.047 | 0.045 | 0.069 | 0.063 | 0.057 | 0.088 | 0.074 | 0.070 |
| gbm-zero | 0.045 | 0.044 | 0.043 | 0.056 | 0.050 | 0.046 | 0.058 | 0.052 | 0.055 |
| gbm_t-historical | 0.051 | 0.052 | 0.049 | 0.069 | 0.067 | 0.059 | 0.090 | 0.078 | 0.072 |
| gbm_t-zero | 0.047 | 0.048 | 0.046 | 0.059 | 0.054 | 0.049 | 0.057 | 0.053 | 0.056 |
| jump-historical | 0.052 | 0.052 | 0.049 | 0.068 | 0.062 | 0.057 | 0.081 | 0.072 | 0.068 |
| jump-zero | 0.048 | 0.049 | 0.047 | 0.054 | 0.048 | 0.047 | 0.054 | 0.049 | 0.050 |

#### SMH: CRPS by horizon / window (origins from 2008-05-20; h5: n_ind 932, h20: n_ind 233, h60: n_ind 77 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.0220 | 0.0219 | 0.0219 | 0.0431 | 0.0422 | 0.0421 | 0.0773 | 0.0716 | 0.0711 |
| block_bootstrap-zero | 0.0221 | 0.0221 | 0.0221 | 0.0435 | 0.0436 | 0.0436 | 0.0793 | 0.0793 | 0.0790 |
| bootstrap-historical | 0.0221 | 0.0220 | 0.0220 | 0.0434 | 0.0425 | 0.0424 | 0.0773 | 0.0722 | 0.0720 |
| bootstrap-zero | 0.0222 | 0.0222 | 0.0222 | 0.0439 | 0.0439 | 0.0439 | 0.0796 | 0.0796 | 0.0795 |
| fhs-historical | 0.0218 | 0.0217 | 0.0217 | 0.0428 | 0.0419 | 0.0418 | 0.0766 | 0.0709 | 0.0709 |
| fhs-zero | 0.0219 | 0.0219 | 0.0219 | 0.0433 | 0.0433 | 0.0433 | 0.0788 | 0.0787 | 0.0788 |
| garch-historical | 0.0218 | 0.0217 | 0.0217 | 0.0429 | 0.0419 | 0.0418 | 0.0768 | 0.0711 | 0.0712 |
| garch-zero | 0.0220 | 0.0220 | 0.0220 | 0.0436 | 0.0435 | 0.0435 | 0.0795 | 0.0794 | 0.0795 |
| garch_earn-historical | 0.0218 | 0.0217 | 0.0217 | 0.0429 | 0.0419 | 0.0418 | 0.0768 | 0.0711 | 0.0712 |
| garch_earn-zero | 0.0220 | 0.0220 | 0.0220 | 0.0436 | 0.0435 | 0.0435 | 0.0795 | 0.0794 | 0.0795 |
| gbm-historical | 0.0222 | 0.0220 | 0.0220 | 0.0434 | 0.0426 | 0.0425 | 0.0774 | 0.0723 | 0.0721 |
| gbm-zero | 0.0223 | 0.0223 | 0.0223 | 0.0440 | 0.0440 | 0.0440 | 0.0797 | 0.0797 | 0.0796 |
| gbm_t-historical | 0.0221 | 0.0220 | 0.0220 | 0.0434 | 0.0425 | 0.0425 | 0.0774 | 0.0723 | 0.0721 |
| gbm_t-zero | 0.0223 | 0.0222 | 0.0223 | 0.0440 | 0.0439 | 0.0440 | 0.0797 | 0.0798 | 0.0797 |
| jump-historical | 0.0221 | 0.0220 | 0.0220 | 0.0434 | 0.0425 | 0.0424 | 0.0774 | 0.0722 | 0.0720 |
| jump-zero | 0.0222 | 0.0222 | 0.0222 | 0.0439 | 0.0439 | 0.0439 | 0.0796 | 0.0796 | 0.0794 |

#### SMH: median CRPS by horizon / window (origins from 2008-05-20; h5: n_ind 932, h20: n_ind 233, h60: n_ind 77 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.0144 | 0.0144 | 0.0141 | 0.0291 | 0.0291 | 0.0292 | 0.0508 | 0.0464 | 0.0474 |
| block_bootstrap-zero | 0.0148 | 0.0145 | 0.0145 | 0.0308 | 0.0304 | 0.0299 | 0.0542 | 0.0542 | 0.0535 |
| bootstrap-historical | 0.0152 | 0.0149 | 0.0149 | 0.0312 | 0.0305 | 0.0309 | 0.0547 | 0.0492 | 0.0506 |
| bootstrap-zero | 0.0156 | 0.0152 | 0.0152 | 0.0318 | 0.0314 | 0.0313 | 0.0575 | 0.0561 | 0.0562 |
| fhs-historical | 0.0153 | 0.0153 | 0.0153 | 0.0307 | 0.0307 | 0.0313 | 0.0519 | 0.0483 | 0.0496 |
| fhs-zero | 0.0158 | 0.0158 | 0.0159 | 0.0320 | 0.0318 | 0.0320 | 0.0566 | 0.0567 | 0.0566 |
| garch-historical | 0.0156 | 0.0154 | 0.0153 | 0.0304 | 0.0307 | 0.0314 | 0.0525 | 0.0489 | 0.0495 |
| garch-zero | 0.0159 | 0.0159 | 0.0158 | 0.0319 | 0.0319 | 0.0320 | 0.0575 | 0.0571 | 0.0569 |
| garch_earn-historical | 0.0156 | 0.0154 | 0.0153 | 0.0304 | 0.0307 | 0.0314 | 0.0525 | 0.0489 | 0.0495 |
| garch_earn-zero | 0.0159 | 0.0159 | 0.0158 | 0.0319 | 0.0319 | 0.0320 | 0.0575 | 0.0571 | 0.0569 |
| gbm-historical | 0.0156 | 0.0150 | 0.0152 | 0.0316 | 0.0306 | 0.0309 | 0.0548 | 0.0496 | 0.0507 |
| gbm-zero | 0.0158 | 0.0154 | 0.0154 | 0.0318 | 0.0314 | 0.0313 | 0.0576 | 0.0566 | 0.0567 |
| gbm_t-historical | 0.0152 | 0.0148 | 0.0148 | 0.0312 | 0.0303 | 0.0304 | 0.0541 | 0.0495 | 0.0504 |
| gbm_t-zero | 0.0156 | 0.0153 | 0.0152 | 0.0315 | 0.0313 | 0.0312 | 0.0575 | 0.0563 | 0.0565 |
| jump-historical | 0.0152 | 0.0148 | 0.0149 | 0.0312 | 0.0303 | 0.0306 | 0.0550 | 0.0495 | 0.0504 |
| jump-zero | 0.0156 | 0.0151 | 0.0151 | 0.0320 | 0.0314 | 0.0313 | 0.0579 | 0.0564 | 0.0563 |

#### SMH: cov90 by horizon / window (origins from 2008-05-20; h5: n_ind 932, h20: n_ind 233, h60: n_ind 77 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.872 | 0.881 | 0.881 | 0.891 | 0.890 | 0.892 | 0.875 | 0.882 | 0.881 |
| block_bootstrap-zero | 0.876 | 0.874 | 0.878 | 0.875 | 0.870 | 0.868 | 0.869 | 0.853 | 0.849 |
| bootstrap-historical | 0.893 | 0.906 | 0.910 | 0.921 | 0.926 | 0.933 | 0.910 | 0.928 | 0.928 |
| bootstrap-zero | 0.899 | 0.899 | 0.899 | 0.916 | 0.917 | 0.918 | 0.923 | 0.913 | 0.898 |
| fhs-historical | 0.901 | 0.907 | 0.901 | 0.920 | 0.930 | 0.926 | 0.909 | 0.929 | 0.923 |
| fhs-zero | 0.898 | 0.897 | 0.896 | 0.909 | 0.922 | 0.916 | 0.906 | 0.909 | 0.896 |
| garch-historical | 0.902 | 0.908 | 0.902 | 0.919 | 0.926 | 0.928 | 0.900 | 0.931 | 0.925 |
| garch-zero | 0.896 | 0.899 | 0.900 | 0.909 | 0.922 | 0.916 | 0.910 | 0.913 | 0.900 |
| garch_earn-historical | 0.902 | 0.908 | 0.902 | 0.919 | 0.926 | 0.928 | 0.900 | 0.931 | 0.925 |
| garch_earn-zero | 0.896 | 0.899 | 0.900 | 0.909 | 0.922 | 0.916 | 0.910 | 0.913 | 0.900 |
| gbm-historical | 0.894 | 0.909 | 0.913 | 0.918 | 0.922 | 0.941 | 0.916 | 0.927 | 0.928 |
| gbm-zero | 0.900 | 0.898 | 0.903 | 0.920 | 0.921 | 0.922 | 0.926 | 0.912 | 0.900 |
| gbm_t-historical | 0.888 | 0.901 | 0.903 | 0.918 | 0.922 | 0.942 | 0.912 | 0.925 | 0.929 |
| gbm_t-zero | 0.892 | 0.899 | 0.896 | 0.921 | 0.917 | 0.919 | 0.928 | 0.913 | 0.895 |
| jump-historical | 0.888 | 0.900 | 0.899 | 0.922 | 0.927 | 0.939 | 0.919 | 0.931 | 0.931 |
| jump-zero | 0.895 | 0.892 | 0.900 | 0.916 | 0.919 | 0.919 | 0.928 | 0.916 | 0.899 |

#### SMH: VaR95 rate by horizon / window (origins from 2008-05-20; h5: n_ind 932, h20: n_ind 233, h60: n_ind 77 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.075 | 0.065 | 0.062 | 0.062 | 0.055 | 0.043 | 0.078 | 0.061 | 0.055 |
| block_bootstrap-zero | 0.061 | 0.058 | 0.055 | 0.041 | 0.041 | 0.030 | 0.038 | 0.025 | 0.028 |
| bootstrap-historical | 0.074 | 0.061 | 0.055 | 0.051 | 0.046 | 0.033 | 0.063 | 0.046 | 0.045 |
| bootstrap-zero | 0.059 | 0.055 | 0.049 | 0.038 | 0.034 | 0.027 | 0.028 | 0.022 | 0.023 |
| fhs-historical | 0.059 | 0.056 | 0.058 | 0.054 | 0.043 | 0.043 | 0.061 | 0.048 | 0.047 |
| fhs-zero | 0.049 | 0.052 | 0.050 | 0.033 | 0.032 | 0.032 | 0.027 | 0.025 | 0.027 |
| garch-historical | 0.064 | 0.060 | 0.060 | 0.055 | 0.047 | 0.045 | 0.068 | 0.050 | 0.051 |
| garch-zero | 0.055 | 0.053 | 0.049 | 0.036 | 0.034 | 0.036 | 0.027 | 0.027 | 0.029 |
| garch_earn-historical | 0.064 | 0.060 | 0.060 | 0.055 | 0.047 | 0.045 | 0.068 | 0.050 | 0.051 |
| garch_earn-zero | 0.055 | 0.053 | 0.049 | 0.036 | 0.034 | 0.036 | 0.027 | 0.027 | 0.029 |
| gbm-historical | 0.076 | 0.061 | 0.055 | 0.054 | 0.051 | 0.033 | 0.062 | 0.048 | 0.047 |
| gbm-zero | 0.061 | 0.059 | 0.050 | 0.039 | 0.034 | 0.027 | 0.029 | 0.024 | 0.024 |
| gbm_t-historical | 0.076 | 0.064 | 0.062 | 0.053 | 0.050 | 0.033 | 0.065 | 0.049 | 0.046 |
| gbm_t-zero | 0.064 | 0.057 | 0.054 | 0.038 | 0.034 | 0.027 | 0.027 | 0.023 | 0.025 |
| jump-historical | 0.078 | 0.063 | 0.060 | 0.051 | 0.046 | 0.032 | 0.058 | 0.045 | 0.042 |
| jump-zero | 0.063 | 0.058 | 0.049 | 0.037 | 0.034 | 0.026 | 0.026 | 0.022 | 0.023 |

#### Windows vs 500 days: paired CRPS (common origins, Diebold-Mariano HAC)

Negative = the longer window scores better than the main window.

| model | h | window | ticker | n | CRPS vs w500 | DM p |
|---|---:|---:|---|---:|---:|---:|
| block_bootstrap-historical | 5 | 1000 | AMD | 1954 | +0.2% | 0.437 |
| block_bootstrap-historical | 5 | 1000 | NVDA | 1001 | +0.2% | 0.526 |
| block_bootstrap-historical | 5 | 1000 | SMH | 932 | -0.3% | 0.280 |
| block_bootstrap-historical | 5 | 2000 | AMD | 1954 | -0.0% | 0.994 |
| block_bootstrap-historical | 5 | 2000 | NVDA | 1001 | +0.3% | 0.458 |
| block_bootstrap-historical | 5 | 2000 | SMH | 932 | -0.3% | 0.462 |
| block_bootstrap-historical | 20 | 1000 | AMD | 1951 | -0.8% | 0.162 |
| block_bootstrap-historical | 20 | 1000 | NVDA | 998 | -1.1% | 0.252 |
| block_bootstrap-historical | 20 | 1000 | SMH | 929 | -2.0% | 0.015 |
| block_bootstrap-historical | 20 | 2000 | AMD | 1951 | -1.5% | 0.037 |
| block_bootstrap-historical | 20 | 2000 | NVDA | 998 | -1.4% | 0.191 |
| block_bootstrap-historical | 20 | 2000 | SMH | 929 | -2.4% | 0.006 |
| block_bootstrap-historical | 60 | 1000 | AMD | 1943 | -3.0% | 0.046 |
| block_bootstrap-historical | 60 | 1000 | NVDA | 990 | -5.6% | 0.036 |
| block_bootstrap-historical | 60 | 1000 | SMH | 921 | -7.3% | 0.001 |
| block_bootstrap-historical | 60 | 2000 | AMD | 1943 | -4.6% | 0.009 |
| block_bootstrap-historical | 60 | 2000 | NVDA | 990 | -6.2% | 0.019 |
| block_bootstrap-historical | 60 | 2000 | SMH | 921 | -8.0% | 0.001 |
| block_bootstrap-zero | 5 | 1000 | AMD | 1954 | +0.4% | 0.012 |
| block_bootstrap-zero | 5 | 1000 | NVDA | 1001 | +0.4% | 0.065 |
| block_bootstrap-zero | 5 | 1000 | SMH | 932 | +0.1% | 0.671 |
| block_bootstrap-zero | 5 | 2000 | AMD | 1954 | +0.3% | 0.124 |
| block_bootstrap-zero | 5 | 2000 | NVDA | 1001 | +0.6% | 0.134 |
| block_bootstrap-zero | 5 | 2000 | SMH | 932 | +0.2% | 0.615 |
| block_bootstrap-zero | 20 | 1000 | AMD | 1951 | +0.0% | 0.979 |
| block_bootstrap-zero | 20 | 1000 | NVDA | 998 | +0.9% | 0.011 |
| block_bootstrap-zero | 20 | 1000 | SMH | 929 | +0.1% | 0.733 |
| block_bootstrap-zero | 20 | 2000 | AMD | 1951 | -0.1% | 0.728 |
| block_bootstrap-zero | 20 | 2000 | NVDA | 998 | +0.8% | 0.226 |
| block_bootstrap-zero | 20 | 2000 | SMH | 929 | +0.1% | 0.850 |
| block_bootstrap-zero | 60 | 1000 | AMD | 1943 | -0.2% | 0.598 |
| block_bootstrap-zero | 60 | 1000 | NVDA | 990 | +1.2% | 0.033 |
| block_bootstrap-zero | 60 | 1000 | SMH | 921 | +0.1% | 0.839 |
| block_bootstrap-zero | 60 | 2000 | AMD | 1943 | -0.7% | 0.202 |
| block_bootstrap-zero | 60 | 2000 | NVDA | 990 | +0.7% | 0.493 |
| block_bootstrap-zero | 60 | 2000 | SMH | 921 | -0.4% | 0.704 |
| bootstrap-historical | 5 | 1000 | AMD | 1954 | +0.1% | 0.718 |
| bootstrap-historical | 5 | 1000 | NVDA | 1001 | +0.2% | 0.476 |
| bootstrap-historical | 5 | 1000 | SMH | 932 | -0.5% | 0.091 |
| bootstrap-historical | 5 | 2000 | AMD | 1954 | +0.0% | 0.897 |
| bootstrap-historical | 5 | 2000 | NVDA | 1001 | +0.6% | 0.192 |
| bootstrap-historical | 5 | 2000 | SMH | 932 | -0.5% | 0.268 |
| bootstrap-historical | 20 | 1000 | AMD | 1951 | -1.0% | 0.102 |
| bootstrap-historical | 20 | 1000 | NVDA | 998 | -1.3% | 0.207 |
| bootstrap-historical | 20 | 1000 | SMH | 929 | -2.0% | 0.009 |
| bootstrap-historical | 20 | 2000 | AMD | 1951 | -1.5% | 0.033 |
| bootstrap-historical | 20 | 2000 | NVDA | 998 | -1.2% | 0.274 |
| bootstrap-historical | 20 | 2000 | SMH | 929 | -2.2% | 0.015 |
| bootstrap-historical | 60 | 1000 | AMD | 1943 | -3.1% | 0.038 |
| bootstrap-historical | 60 | 1000 | NVDA | 990 | -5.8% | 0.028 |
| bootstrap-historical | 60 | 1000 | SMH | 921 | -6.6% | 0.001 |
| bootstrap-historical | 60 | 2000 | AMD | 1943 | -4.4% | 0.013 |
| bootstrap-historical | 60 | 2000 | NVDA | 990 | -6.3% | 0.016 |
| bootstrap-historical | 60 | 2000 | SMH | 921 | -6.9% | 0.003 |
| bootstrap-zero | 5 | 1000 | AMD | 1954 | +0.3% | 0.041 |
| bootstrap-zero | 5 | 1000 | NVDA | 1001 | +0.5% | 0.019 |
| bootstrap-zero | 5 | 1000 | SMH | 932 | -0.1% | 0.634 |
| bootstrap-zero | 5 | 2000 | AMD | 1954 | +0.3% | 0.104 |
| bootstrap-zero | 5 | 2000 | NVDA | 1001 | +0.9% | 0.034 |
| bootstrap-zero | 5 | 2000 | SMH | 932 | -0.0% | 0.953 |
| bootstrap-zero | 20 | 1000 | AMD | 1951 | -0.1% | 0.557 |
| bootstrap-zero | 20 | 1000 | NVDA | 998 | +0.7% | 0.015 |
| bootstrap-zero | 20 | 1000 | SMH | 929 | -0.1% | 0.796 |
| bootstrap-zero | 20 | 2000 | AMD | 1951 | -0.2% | 0.574 |
| bootstrap-zero | 20 | 2000 | NVDA | 998 | +1.0% | 0.125 |
| bootstrap-zero | 20 | 2000 | SMH | 929 | +0.0% | 0.962 |
| bootstrap-zero | 60 | 1000 | AMD | 1943 | -0.4% | 0.310 |
| bootstrap-zero | 60 | 1000 | NVDA | 990 | +0.9% | 0.053 |
| bootstrap-zero | 60 | 1000 | SMH | 921 | +0.0% | 0.961 |
| bootstrap-zero | 60 | 2000 | AMD | 1943 | -0.5% | 0.321 |
| bootstrap-zero | 60 | 2000 | NVDA | 990 | +0.8% | 0.452 |
| bootstrap-zero | 60 | 2000 | SMH | 921 | -0.1% | 0.908 |
| fhs-historical | 5 | 1000 | AMD | 1954 | +0.1% | 0.715 |
| fhs-historical | 5 | 1000 | NVDA | 1001 | -0.1% | 0.697 |
| fhs-historical | 5 | 1000 | SMH | 932 | -0.4% | 0.063 |
| fhs-historical | 5 | 2000 | AMD | 1954 | -0.2% | 0.303 |
| fhs-historical | 5 | 2000 | NVDA | 1001 | -0.1% | 0.657 |
| fhs-historical | 5 | 2000 | SMH | 932 | -0.4% | 0.136 |
| fhs-historical | 20 | 1000 | AMD | 1951 | -1.0% | 0.125 |
| fhs-historical | 20 | 1000 | NVDA | 998 | -1.8% | 0.070 |
| fhs-historical | 20 | 1000 | SMH | 929 | -2.2% | 0.006 |
| fhs-historical | 20 | 2000 | AMD | 1951 | -1.5% | 0.037 |
| fhs-historical | 20 | 2000 | NVDA | 998 | -1.9% | 0.065 |
| fhs-historical | 20 | 2000 | SMH | 929 | -2.4% | 0.003 |
| fhs-historical | 60 | 1000 | AMD | 1943 | -3.1% | 0.041 |
| fhs-historical | 60 | 1000 | NVDA | 990 | -6.2% | 0.018 |
| fhs-historical | 60 | 1000 | SMH | 921 | -7.4% | 0.001 |
| fhs-historical | 60 | 2000 | AMD | 1943 | -4.3% | 0.017 |
| fhs-historical | 60 | 2000 | NVDA | 990 | -6.4% | 0.017 |
| fhs-historical | 60 | 2000 | SMH | 921 | -7.5% | 0.001 |
| fhs-zero | 5 | 1000 | AMD | 1954 | +0.3% | 0.026 |
| fhs-zero | 5 | 1000 | NVDA | 1001 | +0.1% | 0.355 |
| fhs-zero | 5 | 1000 | SMH | 932 | -0.0% | 0.799 |
| fhs-zero | 5 | 2000 | AMD | 1954 | +0.1% | 0.659 |
| fhs-zero | 5 | 2000 | NVDA | 1001 | +0.1% | 0.448 |
| fhs-zero | 5 | 2000 | SMH | 932 | +0.1% | 0.502 |
| fhs-zero | 20 | 1000 | AMD | 1951 | +0.0% | 0.937 |
| fhs-zero | 20 | 1000 | NVDA | 998 | +0.3% | 0.208 |
| fhs-zero | 20 | 1000 | SMH | 929 | -0.2% | 0.197 |
| fhs-zero | 20 | 2000 | AMD | 1951 | -0.1% | 0.629 |
| fhs-zero | 20 | 2000 | NVDA | 998 | +0.4% | 0.111 |
| fhs-zero | 20 | 2000 | SMH | 929 | -0.0% | 0.948 |
| fhs-zero | 60 | 1000 | AMD | 1943 | -0.3% | 0.363 |
| fhs-zero | 60 | 1000 | NVDA | 990 | +0.6% | 0.170 |
| fhs-zero | 60 | 1000 | SMH | 921 | -0.1% | 0.754 |
| fhs-zero | 60 | 2000 | AMD | 1943 | -0.5% | 0.171 |
| fhs-zero | 60 | 2000 | NVDA | 990 | +0.5% | 0.367 |
| fhs-zero | 60 | 2000 | SMH | 921 | +0.1% | 0.872 |
| garch-historical | 5 | 1000 | AMD | 1954 | +0.1% | 0.724 |
| garch-historical | 5 | 1000 | NVDA | 1001 | -0.3% | 0.456 |
| garch-historical | 5 | 1000 | SMH | 932 | -0.4% | 0.049 |
| garch-historical | 5 | 2000 | AMD | 1954 | -0.3% | 0.204 |
| garch-historical | 5 | 2000 | NVDA | 1001 | -0.2% | 0.481 |
| garch-historical | 5 | 2000 | SMH | 932 | -0.4% | 0.127 |
| garch-historical | 20 | 1000 | AMD | 1951 | -1.1% | 0.098 |
| garch-historical | 20 | 1000 | NVDA | 998 | -2.2% | 0.040 |
| garch-historical | 20 | 1000 | SMH | 929 | -2.1% | 0.007 |
| garch-historical | 20 | 2000 | AMD | 1951 | -1.6% | 0.025 |
| garch-historical | 20 | 2000 | NVDA | 998 | -2.4% | 0.023 |
| garch-historical | 20 | 2000 | SMH | 929 | -2.3% | 0.002 |
| garch-historical | 60 | 1000 | AMD | 1943 | -3.3% | 0.036 |
| garch-historical | 60 | 1000 | NVDA | 990 | -6.8% | 0.012 |
| garch-historical | 60 | 1000 | SMH | 921 | -7.3% | 0.001 |
| garch-historical | 60 | 2000 | AMD | 1943 | -4.5% | 0.013 |
| garch-historical | 60 | 2000 | NVDA | 990 | -7.2% | 0.009 |
| garch-historical | 60 | 2000 | SMH | 921 | -7.3% | 0.001 |
| garch-zero | 5 | 1000 | AMD | 1954 | +0.3% | 0.007 |
| garch-zero | 5 | 1000 | NVDA | 1001 | +0.1% | 0.548 |
| garch-zero | 5 | 1000 | SMH | 932 | -0.1% | 0.542 |
| garch-zero | 5 | 2000 | AMD | 1954 | +0.1% | 0.541 |
| garch-zero | 5 | 2000 | NVDA | 1001 | +0.1% | 0.571 |
| garch-zero | 5 | 2000 | SMH | 932 | +0.0% | 0.796 |
| garch-zero | 20 | 1000 | AMD | 1951 | +0.0% | 0.864 |
| garch-zero | 20 | 1000 | NVDA | 998 | -0.0% | 0.814 |
| garch-zero | 20 | 1000 | SMH | 929 | -0.2% | 0.142 |
| garch-zero | 20 | 2000 | AMD | 1951 | -0.1% | 0.621 |
| garch-zero | 20 | 2000 | NVDA | 998 | +0.0% | 0.993 |
| garch-zero | 20 | 2000 | SMH | 929 | -0.1% | 0.543 |
| garch-zero | 60 | 1000 | AMD | 1943 | -0.3% | 0.369 |
| garch-zero | 60 | 1000 | NVDA | 990 | -0.0% | 0.923 |
| garch-zero | 60 | 1000 | SMH | 921 | -0.1% | 0.685 |
| garch-zero | 60 | 2000 | AMD | 1943 | -0.4% | 0.139 |
| garch-zero | 60 | 2000 | NVDA | 990 | -0.3% | 0.552 |
| garch-zero | 60 | 2000 | SMH | 921 | +0.0% | 0.867 |
| garch_earn-historical | 5 | 1000 | AMD | 1954 | +0.1% | 0.498 |
| garch_earn-historical | 5 | 1000 | NVDA | 1001 | -0.1% | 0.832 |
| garch_earn-historical | 5 | 1000 | SMH | 932 | -0.4% | 0.049 |
| garch_earn-historical | 5 | 2000 | AMD | 1954 | -0.0% | 0.843 |
| garch_earn-historical | 5 | 2000 | NVDA | 1001 | +0.0% | 0.961 |
| garch_earn-historical | 5 | 2000 | SMH | 932 | -0.4% | 0.127 |
| garch_earn-historical | 20 | 1000 | AMD | 1951 | -1.0% | 0.117 |
| garch_earn-historical | 20 | 1000 | NVDA | 998 | -2.0% | 0.066 |
| garch_earn-historical | 20 | 1000 | SMH | 929 | -2.1% | 0.007 |
| garch_earn-historical | 20 | 2000 | AMD | 1951 | -1.5% | 0.041 |
| garch_earn-historical | 20 | 2000 | NVDA | 998 | -2.1% | 0.046 |
| garch_earn-historical | 20 | 2000 | SMH | 929 | -2.3% | 0.002 |
| garch_earn-historical | 60 | 1000 | AMD | 1943 | -3.1% | 0.038 |
| garch_earn-historical | 60 | 1000 | NVDA | 990 | -6.5% | 0.013 |
| garch_earn-historical | 60 | 1000 | SMH | 921 | -7.3% | 0.001 |
| garch_earn-historical | 60 | 2000 | AMD | 1943 | -4.3% | 0.014 |
| garch_earn-historical | 60 | 2000 | NVDA | 990 | -7.0% | 0.009 |
| garch_earn-historical | 60 | 2000 | SMH | 921 | -7.3% | 0.001 |
| garch_earn-zero | 5 | 1000 | AMD | 1954 | +0.4% | 0.004 |
| garch_earn-zero | 5 | 1000 | NVDA | 1001 | +0.2% | 0.370 |
| garch_earn-zero | 5 | 1000 | SMH | 932 | -0.1% | 0.542 |
| garch_earn-zero | 5 | 2000 | AMD | 1954 | +0.3% | 0.031 |
| garch_earn-zero | 5 | 2000 | NVDA | 1001 | +0.3% | 0.315 |
| garch_earn-zero | 5 | 2000 | SMH | 932 | +0.0% | 0.796 |
| garch_earn-zero | 20 | 1000 | AMD | 1951 | +0.1% | 0.794 |
| garch_earn-zero | 20 | 1000 | NVDA | 998 | +0.1% | 0.788 |
| garch_earn-zero | 20 | 1000 | SMH | 929 | -0.2% | 0.142 |
| garch_earn-zero | 20 | 2000 | AMD | 1951 | +0.0% | 0.816 |
| garch_earn-zero | 20 | 2000 | NVDA | 998 | +0.2% | 0.481 |
| garch_earn-zero | 20 | 2000 | SMH | 929 | -0.1% | 0.543 |
| garch_earn-zero | 60 | 1000 | AMD | 1943 | -0.2% | 0.537 |
| garch_earn-zero | 60 | 1000 | NVDA | 990 | -0.1% | 0.852 |
| garch_earn-zero | 60 | 1000 | SMH | 921 | -0.1% | 0.685 |
| garch_earn-zero | 60 | 2000 | AMD | 1943 | -0.4% | 0.280 |
| garch_earn-zero | 60 | 2000 | NVDA | 990 | -0.3% | 0.603 |
| garch_earn-zero | 60 | 2000 | SMH | 921 | +0.0% | 0.867 |
| gbm-historical | 5 | 1000 | AMD | 1954 | +0.0% | 0.943 |
| gbm-historical | 5 | 1000 | NVDA | 1001 | +0.2% | 0.652 |
| gbm-historical | 5 | 1000 | SMH | 932 | -0.5% | 0.097 |
| gbm-historical | 5 | 2000 | AMD | 1954 | -0.0% | 0.863 |
| gbm-historical | 5 | 2000 | NVDA | 1001 | +1.0% | 0.065 |
| gbm-historical | 5 | 2000 | SMH | 932 | -0.5% | 0.282 |
| gbm-historical | 20 | 1000 | AMD | 1951 | -1.1% | 0.064 |
| gbm-historical | 20 | 1000 | NVDA | 998 | -1.5% | 0.159 |
| gbm-historical | 20 | 1000 | SMH | 929 | -2.0% | 0.009 |
| gbm-historical | 20 | 2000 | AMD | 1951 | -1.6% | 0.023 |
| gbm-historical | 20 | 2000 | NVDA | 998 | -1.2% | 0.301 |
| gbm-historical | 20 | 2000 | SMH | 929 | -2.1% | 0.016 |
| gbm-historical | 60 | 1000 | AMD | 1943 | -3.2% | 0.030 |
| gbm-historical | 60 | 1000 | NVDA | 990 | -6.0% | 0.027 |
| gbm-historical | 60 | 1000 | SMH | 921 | -6.6% | 0.001 |
| gbm-historical | 60 | 2000 | AMD | 1943 | -4.5% | 0.010 |
| gbm-historical | 60 | 2000 | NVDA | 990 | -6.3% | 0.017 |
| gbm-historical | 60 | 2000 | SMH | 921 | -6.9% | 0.003 |
| gbm-zero | 5 | 1000 | AMD | 1954 | +0.2% | 0.135 |
| gbm-zero | 5 | 1000 | NVDA | 1001 | +0.5% | 0.030 |
| gbm-zero | 5 | 1000 | SMH | 932 | -0.2% | 0.560 |
| gbm-zero | 5 | 2000 | AMD | 1954 | +0.3% | 0.203 |
| gbm-zero | 5 | 2000 | NVDA | 1001 | +1.4% | 0.003 |
| gbm-zero | 5 | 2000 | SMH | 932 | -0.1% | 0.845 |
| gbm-zero | 20 | 1000 | AMD | 1951 | -0.2% | 0.311 |
| gbm-zero | 20 | 1000 | NVDA | 998 | +0.6% | 0.054 |
| gbm-zero | 20 | 1000 | SMH | 929 | -0.1% | 0.768 |
| gbm-zero | 20 | 2000 | AMD | 1951 | -0.2% | 0.494 |
| gbm-zero | 20 | 2000 | NVDA | 998 | +1.2% | 0.061 |
| gbm-zero | 20 | 2000 | SMH | 929 | -0.0% | 0.989 |
| gbm-zero | 60 | 1000 | AMD | 1943 | -0.5% | 0.217 |
| gbm-zero | 60 | 1000 | NVDA | 990 | +0.8% | 0.105 |
| gbm-zero | 60 | 1000 | SMH | 921 | +0.0% | 0.952 |
| gbm-zero | 60 | 2000 | AMD | 1943 | -0.6% | 0.260 |
| gbm-zero | 60 | 2000 | NVDA | 990 | +0.9% | 0.366 |
| gbm-zero | 60 | 2000 | SMH | 921 | -0.1% | 0.904 |
| gbm_t-historical | 5 | 1000 | AMD | 1954 | -0.0% | 0.874 |
| gbm_t-historical | 5 | 1000 | NVDA | 1001 | +0.1% | 0.707 |
| gbm_t-historical | 5 | 1000 | SMH | 932 | -0.5% | 0.059 |
| gbm_t-historical | 5 | 2000 | AMD | 1954 | -0.1% | 0.688 |
| gbm_t-historical | 5 | 2000 | NVDA | 1001 | +0.5% | 0.319 |
| gbm_t-historical | 5 | 2000 | SMH | 932 | -0.5% | 0.244 |
| gbm_t-historical | 20 | 1000 | AMD | 1951 | -1.1% | 0.069 |
| gbm_t-historical | 20 | 1000 | NVDA | 998 | -1.6% | 0.113 |
| gbm_t-historical | 20 | 1000 | SMH | 929 | -2.0% | 0.007 |
| gbm_t-historical | 20 | 2000 | AMD | 1951 | -1.6% | 0.022 |
| gbm_t-historical | 20 | 2000 | NVDA | 998 | -1.6% | 0.160 |
| gbm_t-historical | 20 | 2000 | SMH | 929 | -2.1% | 0.016 |
| gbm_t-historical | 60 | 1000 | AMD | 1943 | -3.2% | 0.031 |
| gbm_t-historical | 60 | 1000 | NVDA | 990 | -6.1% | 0.025 |
| gbm_t-historical | 60 | 1000 | SMH | 921 | -6.6% | 0.001 |
| gbm_t-historical | 60 | 2000 | AMD | 1943 | -4.5% | 0.011 |
| gbm_t-historical | 60 | 2000 | NVDA | 990 | -6.4% | 0.016 |
| gbm_t-historical | 60 | 2000 | SMH | 921 | -6.8% | 0.003 |
| gbm_t-zero | 5 | 1000 | AMD | 1954 | +0.2% | 0.145 |
| gbm_t-zero | 5 | 1000 | NVDA | 1001 | +0.5% | 0.019 |
| gbm_t-zero | 5 | 1000 | SMH | 932 | -0.1% | 0.526 |
| gbm_t-zero | 5 | 2000 | AMD | 1954 | +0.2% | 0.245 |
| gbm_t-zero | 5 | 2000 | NVDA | 1001 | +0.9% | 0.023 |
| gbm_t-zero | 5 | 2000 | SMH | 932 | -0.1% | 0.844 |
| gbm_t-zero | 20 | 1000 | AMD | 1951 | -0.2% | 0.369 |
| gbm_t-zero | 20 | 1000 | NVDA | 998 | +0.5% | 0.089 |
| gbm_t-zero | 20 | 1000 | SMH | 929 | -0.1% | 0.696 |
| gbm_t-zero | 20 | 2000 | AMD | 1951 | -0.2% | 0.502 |
| gbm_t-zero | 20 | 2000 | NVDA | 998 | +0.9% | 0.152 |
| gbm_t-zero | 20 | 2000 | SMH | 929 | +0.0% | 0.960 |
| gbm_t-zero | 60 | 1000 | AMD | 1943 | -0.5% | 0.230 |
| gbm_t-zero | 60 | 1000 | NVDA | 990 | +0.9% | 0.065 |
| gbm_t-zero | 60 | 1000 | SMH | 921 | +0.1% | 0.868 |
| gbm_t-zero | 60 | 2000 | AMD | 1943 | -0.6% | 0.259 |
| gbm_t-zero | 60 | 2000 | NVDA | 990 | +1.0% | 0.348 |
| gbm_t-zero | 60 | 2000 | SMH | 921 | -0.1% | 0.959 |
| jump-historical | 5 | 1000 | AMD | 1954 | +0.1% | 0.561 |
| jump-historical | 5 | 1000 | NVDA | 1001 | +0.2% | 0.521 |
| jump-historical | 5 | 1000 | SMH | 932 | -0.5% | 0.079 |
| jump-historical | 5 | 2000 | AMD | 1954 | +0.1% | 0.761 |
| jump-historical | 5 | 2000 | NVDA | 1001 | +0.6% | 0.198 |
| jump-historical | 5 | 2000 | SMH | 932 | -0.6% | 0.161 |
| jump-historical | 20 | 1000 | AMD | 1951 | -0.9% | 0.137 |
| jump-historical | 20 | 1000 | NVDA | 998 | -1.4% | 0.171 |
| jump-historical | 20 | 1000 | SMH | 929 | -2.0% | 0.010 |
| jump-historical | 20 | 2000 | AMD | 1951 | -1.5% | 0.037 |
| jump-historical | 20 | 2000 | NVDA | 998 | -1.1% | 0.307 |
| jump-historical | 20 | 2000 | SMH | 929 | -2.2% | 0.013 |
| jump-historical | 60 | 1000 | AMD | 1943 | -3.0% | 0.042 |
| jump-historical | 60 | 1000 | NVDA | 990 | -5.9% | 0.023 |
| jump-historical | 60 | 1000 | SMH | 921 | -6.7% | 0.001 |
| jump-historical | 60 | 2000 | AMD | 1943 | -4.3% | 0.014 |
| jump-historical | 60 | 2000 | NVDA | 990 | -6.3% | 0.017 |
| jump-historical | 60 | 2000 | SMH | 921 | -7.0% | 0.003 |
| jump-zero | 5 | 1000 | AMD | 1954 | +0.3% | 0.035 |
| jump-zero | 5 | 1000 | NVDA | 1001 | +0.5% | 0.031 |
| jump-zero | 5 | 1000 | SMH | 932 | -0.1% | 0.655 |
| jump-zero | 5 | 2000 | AMD | 1954 | +0.4% | 0.098 |
| jump-zero | 5 | 2000 | NVDA | 1001 | +1.0% | 0.024 |
| jump-zero | 5 | 2000 | SMH | 932 | -0.2% | 0.665 |
| jump-zero | 20 | 1000 | AMD | 1951 | -0.1% | 0.799 |
| jump-zero | 20 | 1000 | NVDA | 998 | +0.7% | 0.031 |
| jump-zero | 20 | 1000 | SMH | 929 | -0.1% | 0.859 |
| jump-zero | 20 | 2000 | AMD | 1951 | -0.2% | 0.543 |
| jump-zero | 20 | 2000 | NVDA | 998 | +1.2% | 0.068 |
| jump-zero | 20 | 2000 | SMH | 929 | -0.0% | 0.985 |
| jump-zero | 60 | 1000 | AMD | 1943 | -0.3% | 0.398 |
| jump-zero | 60 | 1000 | NVDA | 990 | +0.7% | 0.138 |
| jump-zero | 60 | 1000 | SMH | 921 | +0.0% | 0.932 |
| jump-zero | 60 | 2000 | AMD | 1943 | -0.5% | 0.335 |
| jump-zero | 60 | 2000 | NVDA | 990 | +0.8% | 0.443 |
| jump-zero | 60 | 2000 | SMH | 921 | -0.2% | 0.867 |

### 5. GARCH volatility cap

The cap (variance <= 25 x max(sample variance, conditional variance at the origin)) applies to every fit. Per forecast origin: share of non-stationary fits (persistence >= 0.999), mean share of simulated paths on which the cap bound, and share of origins where it bound on more than 1% of paths.

| ticker | window | model | origins | non-stationary fits | paths hit | origins >1% hit |
|---|---:|---|---:|---:|---:|---:|
| AMD | 500 | fhs-historical | 2254 | 0.050 | 0.006 | 0.097 |
| AMD | 500 | fhs-zero | 2254 | 0.050 | 0.006 | 0.097 |
| AMD | 500 | garch-historical | 2254 | 0.050 | 0.006 | 0.133 |
| AMD | 500 | garch-zero | 2254 | 0.050 | 0.006 | 0.133 |
| AMD | 500 | garch_earn-historical | 2254 | 0.050 | 0.006 | 0.133 |
| AMD | 500 | garch_earn-zero | 2254 | 0.050 | 0.006 | 0.133 |
| AMD | 1000 | fhs-historical | 1954 | 0.022 | 0.009 | 0.143 |
| AMD | 1000 | fhs-zero | 1954 | 0.022 | 0.009 | 0.143 |
| AMD | 1000 | garch-historical | 1954 | 0.022 | 0.008 | 0.147 |
| AMD | 1000 | garch-zero | 1954 | 0.022 | 0.008 | 0.147 |
| AMD | 1000 | garch_earn-historical | 1954 | 0.022 | 0.008 | 0.147 |
| AMD | 1000 | garch_earn-zero | 1954 | 0.022 | 0.008 | 0.147 |
| AMD | 2000 | fhs-historical | 1954 | 0.050 | 0.007 | 0.189 |
| AMD | 2000 | fhs-zero | 1954 | 0.050 | 0.007 | 0.189 |
| AMD | 2000 | garch-historical | 1954 | 0.050 | 0.006 | 0.183 |
| AMD | 2000 | garch-zero | 1954 | 0.050 | 0.006 | 0.183 |
| AMD | 2000 | garch_earn-historical | 1954 | 0.050 | 0.006 | 0.183 |
| AMD | 2000 | garch_earn-zero | 1954 | 0.050 | 0.006 | 0.183 |
| NVDA | 500 | fhs-historical | 1301 | 0.039 | 0.002 | 0.068 |
| NVDA | 500 | fhs-zero | 1301 | 0.039 | 0.002 | 0.068 |
| NVDA | 500 | garch-historical | 1301 | 0.039 | 0.003 | 0.088 |
| NVDA | 500 | garch-zero | 1301 | 0.039 | 0.003 | 0.088 |
| NVDA | 500 | garch_earn-historical | 1301 | 0.039 | 0.003 | 0.088 |
| NVDA | 500 | garch_earn-zero | 1301 | 0.039 | 0.003 | 0.088 |
| NVDA | 1000 | fhs-historical | 1001 | 0.007 | 0.003 | 0.100 |
| NVDA | 1000 | fhs-zero | 1001 | 0.007 | 0.003 | 0.100 |
| NVDA | 1000 | garch-historical | 1001 | 0.007 | 0.004 | 0.131 |
| NVDA | 1000 | garch-zero | 1001 | 0.007 | 0.004 | 0.131 |
| NVDA | 1000 | garch_earn-historical | 1001 | 0.007 | 0.004 | 0.131 |
| NVDA | 1000 | garch_earn-zero | 1001 | 0.007 | 0.004 | 0.131 |
| NVDA | 2000 | fhs-historical | 1001 | 0.133 | 0.001 | 0.004 |
| NVDA | 2000 | fhs-zero | 1001 | 0.133 | 0.001 | 0.004 |
| NVDA | 2000 | garch-historical | 1001 | 0.133 | 0.001 | 0.003 |
| NVDA | 2000 | garch-zero | 1001 | 0.133 | 0.001 | 0.003 |
| NVDA | 2000 | garch_earn-historical | 1001 | 0.133 | 0.001 | 0.003 |
| NVDA | 2000 | garch_earn-zero | 1001 | 0.133 | 0.001 | 0.003 |
| SMH | 500 | fhs-historical | 1232 | 0.016 | 0.000 | 0.000 |
| SMH | 500 | fhs-zero | 1232 | 0.016 | 0.000 | 0.000 |
| SMH | 500 | garch-historical | 1232 | 0.016 | 0.000 | 0.003 |
| SMH | 500 | garch-zero | 1232 | 0.016 | 0.000 | 0.003 |
| SMH | 500 | garch_earn-historical | 1232 | 0.016 | 0.000 | 0.003 |
| SMH | 500 | garch_earn-zero | 1232 | 0.016 | 0.000 | 0.003 |
| SMH | 1000 | fhs-historical | 932 | 0.006 | 0.000 | 0.000 |
| SMH | 1000 | fhs-zero | 932 | 0.006 | 0.000 | 0.000 |
| SMH | 1000 | garch-historical | 932 | 0.006 | 0.001 | 0.000 |
| SMH | 1000 | garch-zero | 932 | 0.006 | 0.001 | 0.000 |
| SMH | 1000 | garch_earn-historical | 932 | 0.006 | 0.001 | 0.000 |
| SMH | 1000 | garch_earn-zero | 932 | 0.006 | 0.001 | 0.000 |
| SMH | 2000 | fhs-historical | 932 | 0.000 | 0.001 | 0.000 |
| SMH | 2000 | fhs-zero | 932 | 0.000 | 0.001 | 0.000 |
| SMH | 2000 | garch-historical | 932 | 0.000 | 0.001 | 0.000 |
| SMH | 2000 | garch-zero | 932 | 0.000 | 0.001 | 0.000 |
| SMH | 2000 | garch_earn-historical | 932 | 0.000 | 0.001 | 0.000 |
| SMH | 2000 | garch_earn-zero | 932 | 0.000 | 0.001 | 0.000 |

## Summary in plain English

- **5 days:** GARCH-t with an earnings jump (`garch_earn`) is the best model, about 1.3–1.7% lower
  CRPS than plain GBM averaged over the three stocks. The gain over GBM is highly significant on
  AMD and significant on SMH (where it is just GARCH-t), and borderline on NVDA (p = 0.07) with zero
  drift. Its bands are well calibrated (90% band covers 0.90; VaR breached 4.7% against a 5%
  target).
- **20 days:** GARCH-type models with fat tails (garch_earn, fhs, garch) are marginally ahead, but by
  less than 1%, and mostly not significantly. In practice it is a tie, and garch_earn has the best
  calibration.
- **60 days:** no model is reliably better. Everything is a little too narrow (90% band covers about
  0.87), and there are too few independent 60-day periods to tell the models apart (⚠).
- **Earnings:** ordinary models miss earnings weeks badly (90% bands cover only about two thirds of
  outcomes). Adding a jump on known earnings dates fixes most of that on NVDA and halves the
  problem on AMD.
- **Fit window:** 1000 or 2000 days calibrates a little better at 20 and 60 days, but it does not
  improve the score meaningfully and is slightly worse on AMD at 5 days, so 500 stays the default.
- **Options:** today GARCH-t forecasts 12–37% more volatility than NVDA's options imply. The market
  prices the next earnings move at about 5.7%; the model's 4.4% is a little low.
- **What failed:** the earlier AMD explosion is fixed. Still open: AMD's earnings-week VaR (breached
  10% against a 5% target), narrow 60-day bands, and too little 60-day data to rank the models.
