# Results: model comparison on NVDA, AMD and SMH

Produced by `mcf study` (all seven models × historical and zero drift, origins every 5 trading days,
2,000 paths, seed 42, fit window 500 for the main results; prices through 2026-11-27).
Raw records and CSVs are in `outputs/study/` (gitignored); the tables below are copied from
`outputs/study/tables.md`. **⚠ marks any result resting on fewer than 150 non-overlapping
(independent) origins.** That covers every 60-day result for NVDA (108) and SMH (102), all
earnings-window subgroups (94–98), and the "no earnings" 60-day subgroups (5–7).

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


## What failed

1. **[Fixed in the follow-up: every fit is now capped; see Decisions made. The tables below predate the fix.] GARCH-family forecasts explode on AMD 2016–17 (stationary fits are not capped).** Fit windows
   containing AMD's +52% day (2016-04-22) come out *stationary* (e.g. 2016-08-23: persistence 0.963,
   α = 0.46, ν = 3.6), so the volatility cap, which since the earlier review in this session only applies to
   non-stationary fits, does not apply. Repeatedly drawing that +10σ shock multiplies the next-day
   variance by about 50, and a few paths reach 10²⁰ × S0.
   - FHS is hit hardest because it resamples that exact residual. fhs-historical's mean CRPS on AMD is
     3.46 at 20 days and 1.8·10¹⁰ at 60 days, against a median of 0.07 and 0.13. That is the +1,122% and
     +3·10¹²% in the ranking.
   - garch-historical explodes on AMD with the 1000-day window (h = 60 mean CRPS 37.8; worst origin
     63,149 on 2017-08-07).
   - With zero drift the −σ²/2 term drags exploding paths to zero instead, so fhs-zero and garch-zero
     look normal. The defect is still there.
   - The median and 99th-percentile forecasts are unaffected. Only the mean CRPS and anything else that
     averages raw price levels is broken.
   - This is a regression from the cap change made earlier in this session: the original 5× cap existed
     for exactly this AMD 2016 case.
   - **Recommended fix (not applied; needs a decision):** cap every GARCH/FHS fit at a multiple of
     max(sample σ, current conditional σ). That keeps post-crash tails and stops runaway paths. Then
     rerun `mcf study`.
2. **Every model misses earnings moves.** At h = 5 days on windows containing an earnings day, every
   model's 90% band covers only 0.63–0.71 of outcomes, and the 95% VaR is breached 12–20% of the time
   (target 5%). On AMD the breach rate is 19–20%. None of the models knows when earnings are due. These
   subgroups have 94–98 independent origins, so they are ⚠-flagged, but the effect is far too large to be
   noise.
3. **All models are too narrow at 60 days.** Mean cov90 is 0.871 against a target of 0.90, and cov50
   is 0.468. With historical drift the 60-day VaR breach rate is 7–8%.
4. **The 60-day comparisons can't separate the models.** CRPS differences are within ±3.4%, with every
   DM p-value above 0.12 and n_ind of 102–187 (⚠ for NVDA and SMH).
5. The "no earnings" 60-day subgroup has only 5–7 independent origins and tells us nothing: nearly every
   60-day window contains a quarterly report.

## Headline: best model per horizon (window 500, mean CRPS vs GBM-historical over the 3 tickers)

| horizon | best | CRPS vs GBM-hist | per-ticker DM p | calibration (cov90 / VaR95, mean) |
|---|---|---:|---|---|
| 5d | garch-historical (fhs-historical tied) | −1.3% | 0.000 on NVDA, AMD and SMH | 0.897 / 0.059 |
| 20d | garch-historical ≈ block_bootstrap-historical | −0.5% | block bootstrap: NVDA 0.039, SMH 0.024, AMD 0.40; GARCH: SMH 0.001 only | 0.884 / 0.063 |
| 60d | no clear winner (block_bootstrap-zero, fhs-zero, gbm-zero within 0.3%) ⚠ | −0.3% | all > 0.12 | 0.857–0.881 / 0.040–0.044 |

"Best" means lowest mean CRPS. The p-values are unadjusted, and the study prints well over 100 of them.

Models: gbm, gbm_t, jump, garch, fhs, bootstrap, block_bootstrap; drifts: historical, zero; origins every 5 trading days; 2,000 paths; seed 42. ⚠ = fewer than 150 non-overlapping origins.

## Tables

### 1. Main results (window 500, all origins)

Targets: cov50 0.50, cov90 0.90, VaR95 0.05, pit_mean 0.50, pit_sd 0.289. `vs` is the mean CRPS difference against gbm-historical (negative = better); DM p is the Diebold-Mariano HAC p-value.

### NVDA, h = 5d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-historical | 1301 |  | 0.483 | 0.888 | 0.066 | 0.011 | 0.506 | 0.295 | 0.050 | 0.0396 | -1.5% | 0.000 |
| garch-historical | 1301 |  | 0.486 | 0.892 | 0.065 | 0.021 | 0.505 | 0.293 | 0.072 | 0.0397 | -1.4% | 0.000 |
| garch-zero | 1301 |  | 0.470 | 0.892 | 0.051 | 0.904 | 0.545 | 0.293 | 0.000 | 0.0399 | -0.7% | 0.224 |
| fhs-zero | 1301 |  | 0.457 | 0.889 | 0.051 | 0.805 | 0.546 | 0.295 | 0.000 | 0.0400 | -0.6% | 0.353 |
| jump-historical | 1301 |  | 0.534 | 0.911 | 0.055 | 0.455 | 0.507 | 0.281 | 0.013 | 0.0400 | -0.6% | 0.000 |
| bootstrap-historical | 1301 |  | 0.536 | 0.912 | 0.054 | 0.534 | 0.506 | 0.280 | 0.012 | 0.0400 | -0.6% | 0.000 |
| block_bootstrap-historical | 1301 |  | 0.522 | 0.897 | 0.060 | 0.110 | 0.504 | 0.286 | 0.179 | 0.0400 | -0.5% | 0.034 |
| gbm_t-historical | 1301 |  | 0.533 | 0.913 | 0.052 | 0.709 | 0.506 | 0.280 | 0.019 | 0.0400 | -0.4% | 0.000 |
| gbm-historical | 1301 |  | 0.576 | 0.921 | 0.049 | 0.893 | 0.505 | 0.269 | 0.001 | 0.0402 | +0.0% |  |
| gbm_t-zero | 1301 |  | 0.519 | 0.911 | 0.042 | 0.148 | 0.546 | 0.280 | 0.000 | 0.0403 | +0.2% | 0.648 |
| bootstrap-zero | 1301 |  | 0.524 | 0.915 | 0.042 | 0.148 | 0.546 | 0.280 | 0.000 | 0.0403 | +0.2% | 0.654 |
| block_bootstrap-zero | 1301 |  | 0.501 | 0.903 | 0.044 | 0.296 | 0.545 | 0.287 | 0.000 | 0.0403 | +0.2% | 0.661 |
| jump-zero | 1301 |  | 0.515 | 0.914 | 0.041 | 0.114 | 0.548 | 0.281 | 0.000 | 0.0403 | +0.3% | 0.598 |
| gbm-zero | 1301 |  | 0.562 | 0.924 | 0.037 | 0.023 | 0.543 | 0.268 | 0.000 | 0.0404 | +0.5% | 0.241 |

### NVDA, h = 20d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 325 |  | 0.507 | 0.890 | 0.063 | 0.356 | 0.502 | 0.288 | 0.921 | 0.0839 | -0.6% | 0.039 |
| fhs-historical | 325 |  | 0.475 | 0.878 | 0.063 | 0.164 | 0.504 | 0.298 | 0.650 | 0.0841 | -0.4% | 0.424 |
| bootstrap-historical | 325 |  | 0.536 | 0.898 | 0.059 | 0.495 | 0.503 | 0.281 | 0.670 | 0.0841 | -0.4% | 0.012 |
| jump-historical | 325 |  | 0.533 | 0.907 | 0.055 | 0.661 | 0.505 | 0.280 | 0.775 | 0.0842 | -0.3% | 0.021 |
| garch-historical | 325 |  | 0.475 | 0.876 | 0.066 | 0.164 | 0.504 | 0.297 | 0.595 | 0.0843 | -0.1% | 0.859 |
| gbm_t-historical | 325 |  | 0.524 | 0.898 | 0.059 | 0.495 | 0.504 | 0.282 | 0.684 | 0.0844 | -0.1% | 0.353 |
| gbm-historical | 325 |  | 0.550 | 0.902 | 0.057 | 0.495 | 0.503 | 0.277 | 0.534 | 0.0844 | +0.0% |  |
| block_bootstrap-zero | 325 |  | 0.492 | 0.887 | 0.040 | 0.558 | 0.580 | 0.281 | 0.000 | 0.0850 | +0.7% | 0.692 |
| bootstrap-zero | 325 |  | 0.512 | 0.892 | 0.040 | 0.392 | 0.580 | 0.275 | 0.000 | 0.0852 | +1.0% | 0.580 |
| gbm-zero | 325 |  | 0.523 | 0.898 | 0.040 | 0.258 | 0.579 | 0.270 | 0.000 | 0.0853 | +1.1% | 0.533 |
| garch-zero | 325 |  | 0.470 | 0.874 | 0.042 | 0.850 | 0.580 | 0.290 | 0.000 | 0.0853 | +1.1% | 0.549 |
| gbm_t-zero | 325 |  | 0.505 | 0.891 | 0.040 | 0.392 | 0.581 | 0.275 | 0.000 | 0.0854 | +1.1% | 0.514 |
| fhs-zero | 325 |  | 0.465 | 0.876 | 0.044 | 0.949 | 0.580 | 0.291 | 0.000 | 0.0854 | +1.1% | 0.548 |
| jump-zero | 325 |  | 0.510 | 0.900 | 0.039 | 0.392 | 0.582 | 0.273 | 0.000 | 0.0854 | +1.2% | 0.496 |

### NVDA, h = 60d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 108 | ⚠ | 0.440 | 0.872 | 0.081 | 0.795 | 0.510 | 0.307 | 0.814 | 0.1698 | -0.5% | 0.085 |
| bootstrap-historical | 108 | ⚠ | 0.460 | 0.880 | 0.077 | 0.498 | 0.511 | 0.301 | 0.643 | 0.1701 | -0.3% | 0.008 |
| jump-historical | 108 | ⚠ | 0.464 | 0.889 | 0.072 | 0.498 | 0.512 | 0.299 | 0.730 | 0.1705 | -0.1% | 0.417 |
| gbm-historical | 108 | ⚠ | 0.466 | 0.877 | 0.078 | 0.282 | 0.511 | 0.300 | 0.772 | 0.1707 | +0.0% |  |
| gbm_t-historical | 108 | ⚠ | 0.455 | 0.879 | 0.077 | 0.498 | 0.511 | 0.303 | 0.797 | 0.1707 | +0.0% | 0.671 |
| garch-historical | 108 | ⚠ | 0.400 | 0.850 | 0.095 | 0.068 | 0.514 | 0.315 | 0.643 | 0.1714 | +0.4% | 0.438 |
| fhs-historical | 108 | ⚠ | 0.410 | 0.848 | 0.098 | 0.068 | 0.514 | 0.315 | 0.654 | 0.1722 | +0.9% | 0.414 |
| bootstrap-zero | 108 | ⚠ | 0.439 | 0.862 | 0.036 | 0.858 | 0.633 | 0.280 | 0.000 | 0.1738 | +1.8% | 0.672 |
| block_bootstrap-zero | 108 | ⚠ | 0.422 | 0.844 | 0.036 | 0.858 | 0.637 | 0.285 | 0.000 | 0.1738 | +1.8% | 0.674 |
| gbm-zero | 108 | ⚠ | 0.443 | 0.864 | 0.038 | 0.795 | 0.632 | 0.279 | 0.000 | 0.1739 | +1.9% | 0.659 |
| gbm_t-zero | 108 | ⚠ | 0.437 | 0.861 | 0.036 | 0.795 | 0.634 | 0.280 | 0.000 | 0.1742 | +2.1% | 0.632 |
| jump-zero | 108 | ⚠ | 0.443 | 0.874 | 0.035 | 0.858 | 0.635 | 0.276 | 0.000 | 0.1746 | +2.3% | 0.599 |
| fhs-zero | 108 | ⚠ | 0.398 | 0.819 | 0.048 | 0.498 | 0.636 | 0.294 | 0.000 | 0.1751 | +2.6% | 0.564 |
| garch-zero | 108 | ⚠ | 0.406 | 0.824 | 0.048 | 0.498 | 0.636 | 0.294 | 0.000 | 0.1752 | +2.7% | 0.545 |

### AMD, h = 5d (origins 1982-03-10 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-zero | 2254 |  | 0.502 | 0.894 | 0.044 | 0.177 | 0.520 | 0.290 | 0.010 | 0.0452 | -1.1% | 0.001 |
| garch-zero | 2254 |  | 0.506 | 0.892 | 0.045 | 0.294 | 0.521 | 0.289 | 0.009 | 0.0452 | -1.1% | 0.001 |
| fhs-historical | 2254 |  | 0.499 | 0.894 | 0.050 | 0.946 | 0.499 | 0.291 | 0.911 | 0.0453 | -0.9% | 0.000 |
| garch-historical | 2254 |  | 0.504 | 0.896 | 0.049 | 0.793 | 0.500 | 0.290 | 0.974 | 0.0453 | -0.8% | 0.000 |
| jump-zero | 2254 |  | 0.520 | 0.892 | 0.046 | 0.395 | 0.520 | 0.285 | 0.005 | 0.0454 | -0.7% | 0.012 |
| bootstrap-zero | 2254 |  | 0.525 | 0.894 | 0.045 | 0.250 | 0.519 | 0.283 | 0.004 | 0.0454 | -0.7% | 0.009 |
| block_bootstrap-zero | 2254 |  | 0.510 | 0.889 | 0.048 | 0.719 | 0.520 | 0.288 | 0.003 | 0.0454 | -0.6% | 0.028 |
| gbm_t-zero | 2254 |  | 0.520 | 0.894 | 0.045 | 0.250 | 0.520 | 0.284 | 0.003 | 0.0454 | -0.6% | 0.032 |
| jump-historical | 2254 |  | 0.518 | 0.893 | 0.050 | 0.946 | 0.498 | 0.286 | 0.348 | 0.0455 | -0.5% | 0.000 |
| bootstrap-historical | 2254 |  | 0.527 | 0.894 | 0.050 | 0.946 | 0.498 | 0.284 | 0.238 | 0.0455 | -0.5% | 0.000 |
| block_bootstrap-historical | 2254 |  | 0.512 | 0.887 | 0.053 | 0.546 | 0.499 | 0.289 | 0.759 | 0.0455 | -0.4% | 0.003 |
| gbm_t-historical | 2254 |  | 0.527 | 0.893 | 0.049 | 0.793 | 0.500 | 0.285 | 0.349 | 0.0456 | -0.3% | 0.000 |
| gbm-zero | 2254 |  | 0.568 | 0.899 | 0.043 | 0.147 | 0.519 | 0.273 | 0.000 | 0.0456 | -0.3% | 0.244 |
| gbm-historical | 2254 |  | 0.564 | 0.901 | 0.046 | 0.395 | 0.500 | 0.274 | 0.002 | 0.0457 | +0.0% |  |

### AMD, h = 20d (origins 1982-03-10 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch-zero | 563 |  | 0.478 | 0.861 | 0.055 | 0.466 | 0.540 | 0.297 | 0.002 | 0.0983 | -1.4% | 0.122 |
| fhs-zero | 563 |  | 0.477 | 0.860 | 0.056 | 0.587 | 0.539 | 0.298 | 0.003 | 0.0983 | -1.4% | 0.129 |
| block_bootstrap-zero | 563 |  | 0.498 | 0.865 | 0.057 | 0.145 | 0.537 | 0.294 | 0.002 | 0.0984 | -1.3% | 0.137 |
| bootstrap-zero | 563 |  | 0.503 | 0.867 | 0.056 | 0.273 | 0.538 | 0.292 | 0.002 | 0.0984 | -1.3% | 0.136 |
| jump-zero | 563 |  | 0.506 | 0.874 | 0.052 | 0.361 | 0.539 | 0.291 | 0.002 | 0.0984 | -1.3% | 0.160 |
| gbm-zero | 563 |  | 0.517 | 0.870 | 0.054 | 0.273 | 0.539 | 0.288 | 0.001 | 0.0985 | -1.2% | 0.167 |
| gbm_t-zero | 563 |  | 0.499 | 0.865 | 0.057 | 0.273 | 0.540 | 0.292 | 0.001 | 0.0985 | -1.2% | 0.182 |
| jump-historical | 563 |  | 0.484 | 0.867 | 0.066 | 0.145 | 0.500 | 0.296 | 0.852 | 0.0995 | -0.2% | 0.006 |
| bootstrap-historical | 563 |  | 0.487 | 0.862 | 0.068 | 0.047 | 0.500 | 0.297 | 0.757 | 0.0996 | -0.2% | 0.094 |
| block_bootstrap-historical | 563 |  | 0.480 | 0.860 | 0.068 | 0.031 | 0.498 | 0.299 | 0.787 | 0.0996 | -0.1% | 0.398 |
| garch-historical | 563 |  | 0.467 | 0.857 | 0.070 | 0.047 | 0.501 | 0.303 | 0.771 | 0.0996 | -0.1% | 0.644 |
| gbm_t-historical | 563 |  | 0.484 | 0.860 | 0.068 | 0.102 | 0.501 | 0.298 | 0.869 | 0.0997 | -0.0% | 0.850 |
| gbm-historical | 563 |  | 0.501 | 0.865 | 0.068 | 0.070 | 0.501 | 0.294 | 0.827 | 0.0997 | +0.0% |  |
| fhs-historical | 563 |  | 0.464 | 0.857 | 0.071 | 0.020 | 0.500 | 0.303 | 0.702 | 3.4569 | +3367.1% | 0.316 |

### AMD, h = 60d (origins 1982-03-10 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 187 |  | 0.473 | 0.834 | 0.057 | 0.829 | 0.561 | 0.302 | 0.013 | 0.1946 | -3.4% | 0.122 |
| bootstrap-zero | 187 |  | 0.471 | 0.835 | 0.058 | 0.906 | 0.562 | 0.302 | 0.009 | 0.1947 | -3.4% | 0.118 |
| jump-zero | 187 |  | 0.474 | 0.843 | 0.055 | 0.643 | 0.563 | 0.299 | 0.009 | 0.1947 | -3.3% | 0.123 |
| gbm-zero | 187 |  | 0.474 | 0.840 | 0.058 | 0.643 | 0.562 | 0.301 | 0.006 | 0.1948 | -3.3% | 0.121 |
| garch-zero | 187 |  | 0.449 | 0.829 | 0.059 | 0.906 | 0.563 | 0.307 | 0.013 | 0.1949 | -3.3% | 0.136 |
| fhs-zero | 187 |  | 0.454 | 0.835 | 0.057 | 0.906 | 0.562 | 0.307 | 0.012 | 0.1949 | -3.3% | 0.141 |
| gbm_t-zero | 187 |  | 0.469 | 0.837 | 0.058 | 0.906 | 0.563 | 0.302 | 0.006 | 0.1950 | -3.2% | 0.140 |
| jump-historical | 187 |  | 0.457 | 0.838 | 0.081 | 0.145 | 0.498 | 0.311 | 0.644 | 0.2010 | -0.2% | 0.001 |
| bootstrap-historical | 187 |  | 0.448 | 0.827 | 0.086 | 0.145 | 0.498 | 0.313 | 0.740 | 0.2013 | -0.1% | 0.286 |
| block_bootstrap-historical | 187 |  | 0.450 | 0.823 | 0.089 | 0.246 | 0.497 | 0.314 | 0.481 | 0.2014 | -0.1% | 0.725 |
| gbm-historical | 187 |  | 0.455 | 0.829 | 0.087 | 0.145 | 0.499 | 0.312 | 0.656 | 0.2015 | +0.0% |  |
| gbm_t-historical | 187 |  | 0.444 | 0.826 | 0.088 | 0.246 | 0.499 | 0.314 | 0.687 | 0.2016 | +0.1% | 0.176 |
| garch-historical | 187 |  | 0.424 | 0.823 | 0.090 | 0.042 | 0.498 | 0.318 | 0.550 | 0.2050 | +1.7% | 0.365 |
| fhs-historical | 187 |  | 0.434 | 0.821 | 0.089 | 0.042 | 0.497 | 0.317 | 0.534 | 17835614446.7145 | +8852129029260.1% | 0.315 |

### SMH, h = 5d (origins 2002-06-05 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-historical | 1232 |  | 0.507 | 0.903 | 0.059 | 0.147 | 0.508 | 0.287 | 0.210 | 0.0221 | -1.7% | 0.000 |
| garch-historical | 1232 |  | 0.507 | 0.902 | 0.062 | 0.052 | 0.511 | 0.288 | 0.081 | 0.0221 | -1.6% | 0.000 |
| fhs-zero | 1232 |  | 0.497 | 0.899 | 0.051 | 0.855 | 0.535 | 0.288 | 0.000 | 0.0222 | -1.4% | 0.005 |
| garch-zero | 1232 |  | 0.489 | 0.897 | 0.054 | 0.486 | 0.538 | 0.288 | 0.000 | 0.0222 | -1.1% | 0.029 |
| block_bootstrap-historical | 1232 |  | 0.511 | 0.887 | 0.067 | 0.011 | 0.507 | 0.286 | 0.437 | 0.0223 | -0.6% | 0.007 |
| block_bootstrap-zero | 1232 |  | 0.500 | 0.889 | 0.056 | 0.342 | 0.535 | 0.287 | 0.000 | 0.0224 | -0.3% | 0.384 |
| bootstrap-historical | 1232 |  | 0.552 | 0.905 | 0.064 | 0.029 | 0.509 | 0.274 | 0.016 | 0.0224 | -0.2% | 0.013 |
| jump-historical | 1232 |  | 0.550 | 0.902 | 0.067 | 0.008 | 0.509 | 0.275 | 0.018 | 0.0224 | -0.2% | 0.041 |
| gbm_t-historical | 1232 |  | 0.542 | 0.901 | 0.066 | 0.015 | 0.511 | 0.276 | 0.013 | 0.0224 | -0.2% | 0.021 |
| gbm-historical | 1232 |  | 0.569 | 0.905 | 0.066 | 0.015 | 0.510 | 0.270 | 0.002 | 0.0225 | +0.0% |  |
| bootstrap-zero | 1232 |  | 0.537 | 0.908 | 0.054 | 0.486 | 0.536 | 0.275 | 0.000 | 0.0225 | +0.2% | 0.562 |
| jump-zero | 1232 |  | 0.536 | 0.906 | 0.057 | 0.282 | 0.536 | 0.275 | 0.000 | 0.0225 | +0.2% | 0.553 |
| gbm_t-zero | 1232 |  | 0.534 | 0.904 | 0.057 | 0.282 | 0.538 | 0.276 | 0.000 | 0.0226 | +0.3% | 0.346 |
| gbm-zero | 1232 |  | 0.554 | 0.911 | 0.054 | 0.486 | 0.537 | 0.271 | 0.000 | 0.0226 | +0.4% | 0.173 |

### SMH, h = 20d (origins 2002-06-05 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-historical | 308 |  | 0.510 | 0.919 | 0.053 | 0.520 | 0.509 | 0.283 | 0.573 | 0.0434 | -1.5% | 0.001 |
| garch-historical | 308 |  | 0.504 | 0.919 | 0.054 | 0.520 | 0.512 | 0.284 | 0.477 | 0.0435 | -1.4% | 0.001 |
| fhs-zero | 308 |  | 0.491 | 0.910 | 0.038 | 0.356 | 0.564 | 0.281 | 0.001 | 0.0437 | -0.9% | 0.466 |
| block_bootstrap-historical | 308 |  | 0.510 | 0.902 | 0.056 | 0.520 | 0.507 | 0.285 | 0.845 | 0.0438 | -0.8% | 0.024 |
| garch-zero | 308 |  | 0.490 | 0.910 | 0.039 | 0.226 | 0.567 | 0.281 | 0.000 | 0.0439 | -0.5% | 0.705 |
| block_bootstrap-zero | 308 |  | 0.487 | 0.891 | 0.039 | 0.132 | 0.564 | 0.284 | 0.001 | 0.0440 | -0.3% | 0.831 |
| gbm_t-historical | 308 |  | 0.559 | 0.928 | 0.047 | 0.226 | 0.510 | 0.269 | 0.189 | 0.0441 | -0.1% | 0.093 |
| bootstrap-historical | 308 |  | 0.566 | 0.929 | 0.046 | 0.226 | 0.509 | 0.268 | 0.208 | 0.0441 | -0.1% | 0.229 |
| jump-historical | 308 |  | 0.571 | 0.930 | 0.046 | 0.226 | 0.508 | 0.267 | 0.172 | 0.0441 | -0.0% | 0.701 |
| gbm-historical | 308 |  | 0.570 | 0.928 | 0.048 | 0.226 | 0.510 | 0.267 | 0.169 | 0.0441 | +0.0% |  |
| bootstrap-zero | 308 |  | 0.542 | 0.925 | 0.037 | 0.071 | 0.562 | 0.266 | 0.000 | 0.0443 | +0.5% | 0.679 |
| jump-zero | 308 |  | 0.547 | 0.925 | 0.036 | 0.071 | 0.562 | 0.264 | 0.000 | 0.0443 | +0.5% | 0.669 |
| gbm_t-zero | 308 |  | 0.533 | 0.930 | 0.036 | 0.071 | 0.564 | 0.266 | 0.000 | 0.0444 | +0.6% | 0.615 |
| gbm-zero | 308 |  | 0.546 | 0.928 | 0.037 | 0.071 | 0.562 | 0.264 | 0.000 | 0.0444 | +0.7% | 0.595 |

### SMH, h = 60d (origins 2002-06-05 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | vs gbm-historical | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-historical | 102 | ⚠ | 0.512 | 0.914 | 0.058 | 0.604 | 0.515 | 0.283 | 0.645 | 0.0787 | -1.2% | 0.102 |
| garch-historical | 102 | ⚠ | 0.514 | 0.909 | 0.063 | 0.604 | 0.518 | 0.283 | 0.656 | 0.0787 | -1.1% | 0.077 |
| fhs-zero | 102 | ⚠ | 0.454 | 0.917 | 0.028 | 0.024 | 0.611 | 0.272 | 0.001 | 0.0794 | -0.3% | 0.939 |
| block_bootstrap-historical | 102 | ⚠ | 0.518 | 0.894 | 0.069 | 0.964 | 0.516 | 0.289 | 0.459 | 0.0794 | -0.3% | 0.567 |
| bootstrap-historical | 102 | ⚠ | 0.562 | 0.925 | 0.054 | 0.604 | 0.517 | 0.270 | 0.376 | 0.0796 | -0.0% | 0.761 |
| gbm_t-historical | 102 | ⚠ | 0.566 | 0.926 | 0.056 | 0.604 | 0.517 | 0.271 | 0.353 | 0.0796 | -0.0% | 0.759 |
| gbm-historical | 102 | ⚠ | 0.565 | 0.930 | 0.053 | 0.604 | 0.517 | 0.270 | 0.328 | 0.0796 | +0.0% |  |
| jump-historical | 102 | ⚠ | 0.568 | 0.932 | 0.049 | 0.303 | 0.516 | 0.268 | 0.311 | 0.0797 | +0.1% | 0.238 |
| garch-zero | 102 | ⚠ | 0.447 | 0.920 | 0.028 | 0.024 | 0.613 | 0.272 | 0.001 | 0.0799 | +0.4% | 0.918 |
| block_bootstrap-zero | 102 | ⚠ | 0.453 | 0.892 | 0.037 | 0.110 | 0.616 | 0.276 | 0.002 | 0.0800 | +0.6% | 0.876 |
| bootstrap-zero | 102 | ⚠ | 0.502 | 0.935 | 0.027 | 0.110 | 0.609 | 0.258 | 0.000 | 0.0803 | +0.9% | 0.803 |
| jump-zero | 102 | ⚠ | 0.510 | 0.940 | 0.025 | 0.110 | 0.609 | 0.256 | 0.000 | 0.0804 | +1.0% | 0.783 |
| gbm-zero | 102 | ⚠ | 0.504 | 0.939 | 0.027 | 0.110 | 0.609 | 0.257 | 0.000 | 0.0804 | +1.0% | 0.782 |
| gbm_t-zero | 102 | ⚠ | 0.502 | 0.941 | 0.025 | 0.024 | 0.610 | 0.258 | 0.000 | 0.0804 | +1.0% | 0.779 |

### 2. Ranking across tickers

Mean over NVDA, AMD, SMH of the CRPS difference vs gbm-historical (equal weight), with mean cov90 and VaR95 rate.

### h = 5d

| model | CRPS vs gbm-historical | cov90 | VaR95 | min n_ind |  |
|---|---:|---:|---:|---:|---|
| fhs-historical | -1.3% | 0.895 | 0.058 | 1232 |  |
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
| gbm_t-zero | -0.0% | 0.903 | 0.048 | 1232 |  |
| gbm-historical | +0.0% | 0.909 | 0.054 | 1232 |  |
| gbm-zero | +0.2% | 0.911 | 0.045 | 1232 |  |

### h = 20d

| model | CRPS vs gbm-historical | cov90 | VaR95 | min n_ind |  |
|---|---:|---:|---:|---:|---|
| garch-historical | -0.5% | 0.884 | 0.063 | 308 |  |
| block_bootstrap-historical | -0.5% | 0.884 | 0.063 | 308 |  |
| fhs-zero | -0.4% | 0.882 | 0.046 | 308 |  |
| block_bootstrap-zero | -0.3% | 0.881 | 0.045 | 308 |  |
| garch-zero | -0.3% | 0.882 | 0.046 | 308 |  |
| bootstrap-historical | -0.2% | 0.896 | 0.058 | 308 |  |
| jump-historical | -0.2% | 0.901 | 0.056 | 308 |  |
| gbm_t-historical | -0.1% | 0.895 | 0.058 | 308 |  |
| gbm-historical | +0.0% | 0.898 | 0.058 | 308 |  |
| bootstrap-zero | +0.1% | 0.895 | 0.044 | 308 |  |
| jump-zero | +0.2% | 0.900 | 0.043 | 308 |  |
| gbm-zero | +0.2% | 0.899 | 0.044 | 308 |  |
| gbm_t-zero | +0.2% | 0.895 | 0.044 | 308 |  |
| fhs-historical | +1121.7% | 0.884 | 0.062 | 308 |  |

### h = 60d

| model | CRPS vs gbm-historical | cov90 | VaR95 | min n_ind |  |
|---|---:|---:|---:|---:|---|
| block_bootstrap-zero | -0.3% | 0.857 | 0.043 | 102 | ⚠ |
| fhs-zero | -0.3% | 0.857 | 0.044 | 102 | ⚠ |
| block_bootstrap-historical | -0.3% | 0.863 | 0.079 | 102 | ⚠ |
| bootstrap-zero | -0.2% | 0.878 | 0.040 | 102 | ⚠ |
| gbm-zero | -0.2% | 0.881 | 0.041 | 102 | ⚠ |
| bootstrap-historical | -0.1% | 0.877 | 0.072 | 102 | ⚠ |
| garch-zero | -0.1% | 0.858 | 0.045 | 102 | ⚠ |
| jump-historical | -0.1% | 0.886 | 0.067 | 102 | ⚠ |
| gbm_t-zero | -0.0% | 0.880 | 0.040 | 102 | ⚠ |
| jump-zero | -0.0% | 0.886 | 0.038 | 102 | ⚠ |
| gbm-historical | +0.0% | 0.878 | 0.073 | 102 | ⚠ |
| gbm_t-historical | +0.0% | 0.877 | 0.074 | 102 | ⚠ |
| garch-historical | +0.3% | 0.861 | 0.083 | 102 | ⚠ |
| fhs-historical | +2950709676420.0% | 0.861 | 0.082 | 102 | ⚠ |

### 3. Earnings windows (window 500)

Forecast windows (origin, origin + h] that contain an earnings reaction day vs those that do not.

### NVDA, h = 5d (97 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 96 | 1125 | ⚠ | 0.688 | 0.911 | 0.135 | 0.055 | 0.0664 | 0.0355 |
| block_bootstrap-zero | 96 | 1125 | ⚠ | 0.708 | 0.917 | 0.115 | 0.039 | 0.0665 | 0.0359 |
| bootstrap-historical | 96 | 1125 | ⚠ | 0.677 | 0.929 | 0.135 | 0.048 | 0.0660 | 0.0355 |
| bootstrap-zero | 96 | 1125 | ⚠ | 0.698 | 0.931 | 0.115 | 0.036 | 0.0661 | 0.0359 |
| fhs-historical | 96 | 1125 | ⚠ | 0.615 | 0.907 | 0.156 | 0.061 | 0.0670 | 0.0351 |
| fhs-zero | 96 | 1125 | ⚠ | 0.656 | 0.905 | 0.125 | 0.047 | 0.0668 | 0.0355 |
| garch-historical | 96 | 1125 | ⚠ | 0.625 | 0.911 | 0.146 | 0.060 | 0.0668 | 0.0352 |
| garch-zero | 96 | 1125 | ⚠ | 0.667 | 0.908 | 0.125 | 0.046 | 0.0665 | 0.0355 |
| gbm-historical | 96 | 1125 | ⚠ | 0.708 | 0.937 | 0.125 | 0.044 | 0.0655 | 0.0358 |
| gbm-zero | 96 | 1125 | ⚠ | 0.729 | 0.940 | 0.104 | 0.032 | 0.0656 | 0.0361 |
| gbm_t-historical | 96 | 1125 | ⚠ | 0.688 | 0.931 | 0.135 | 0.046 | 0.0660 | 0.0356 |
| gbm_t-zero | 96 | 1125 | ⚠ | 0.708 | 0.926 | 0.115 | 0.036 | 0.0661 | 0.0359 |
| jump-historical | 96 | 1125 | ⚠ | 0.677 | 0.928 | 0.135 | 0.049 | 0.0659 | 0.0355 |
| jump-zero | 96 | 1125 | ⚠ | 0.688 | 0.932 | 0.125 | 0.035 | 0.0660 | 0.0359 |

### NVDA, h = 20d (97 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 96 | 209 | ⚠ | 0.843 | 0.909 | 0.065 | 0.060 | 0.0917 | 0.0746 |
| block_bootstrap-zero | 96 | 209 | ⚠ | 0.825 | 0.914 | 0.042 | 0.036 | 0.0941 | 0.0751 |
| bootstrap-historical | 96 | 209 | ⚠ | 0.846 | 0.921 | 0.065 | 0.053 | 0.0919 | 0.0748 |
| bootstrap-zero | 96 | 209 | ⚠ | 0.830 | 0.919 | 0.042 | 0.036 | 0.0943 | 0.0754 |
| fhs-historical | 96 | 209 | ⚠ | 0.814 | 0.908 | 0.068 | 0.054 | 0.0928 | 0.0743 |
| fhs-zero | 96 | 209 | ⚠ | 0.804 | 0.906 | 0.047 | 0.039 | 0.0949 | 0.0751 |
| garch-historical | 96 | 209 | ⚠ | 0.806 | 0.909 | 0.076 | 0.055 | 0.0932 | 0.0745 |
| garch-zero | 96 | 209 | ⚠ | 0.804 | 0.904 | 0.047 | 0.037 | 0.0951 | 0.0752 |
| gbm-historical | 96 | 209 | ⚠ | 0.851 | 0.925 | 0.063 | 0.051 | 0.0920 | 0.0751 |
| gbm-zero | 96 | 209 | ⚠ | 0.840 | 0.922 | 0.042 | 0.036 | 0.0942 | 0.0756 |
| gbm_t-historical | 96 | 209 | ⚠ | 0.840 | 0.923 | 0.068 | 0.051 | 0.0922 | 0.0750 |
| gbm_t-zero | 96 | 209 | ⚠ | 0.825 | 0.919 | 0.042 | 0.036 | 0.0946 | 0.0756 |
| jump-historical | 96 | 209 | ⚠ | 0.869 | 0.923 | 0.058 | 0.051 | 0.0920 | 0.0748 |
| jump-zero | 96 | 209 | ⚠ | 0.843 | 0.925 | 0.039 | 0.036 | 0.0945 | 0.0756 |

### NVDA, h = 60d (97 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 94 | 7 | ⚠ | 0.879 | 0.890 | 0.071 | 0.068 | 0.1602 | 0.1464 |
| block_bootstrap-zero | 94 | 7 | ⚠ | 0.843 | 0.877 | 0.032 | 0.014 | 0.1646 | 0.1697 |
| bootstrap-historical | 94 | 7 | ⚠ | 0.881 | 0.918 | 0.072 | 0.041 | 0.1606 | 0.1461 |
| bootstrap-zero | 94 | 7 | ⚠ | 0.863 | 0.877 | 0.032 | 0.014 | 0.1648 | 0.1710 |
| fhs-historical | 94 | 7 | ⚠ | 0.853 | 0.918 | 0.090 | 0.027 | 0.1607 | 0.1513 |
| fhs-zero | 94 | 7 | ⚠ | 0.815 | 0.849 | 0.047 | 0.014 | 0.1652 | 0.1743 |
| garch-historical | 94 | 7 | ⚠ | 0.853 | 0.918 | 0.088 | 0.027 | 0.1617 | 0.1497 |
| garch-zero | 94 | 7 | ⚠ | 0.820 | 0.877 | 0.047 | 0.014 | 0.1658 | 0.1742 |
| gbm-historical | 94 | 7 | ⚠ | 0.879 | 0.904 | 0.073 | 0.041 | 0.1611 | 0.1472 |
| gbm-zero | 94 | 7 | ⚠ | 0.864 | 0.890 | 0.034 | 0.014 | 0.1650 | 0.1714 |
| gbm_t-historical | 94 | 7 | ⚠ | 0.881 | 0.904 | 0.072 | 0.041 | 0.1611 | 0.1473 |
| gbm_t-zero | 94 | 7 | ⚠ | 0.860 | 0.877 | 0.034 | 0.014 | 0.1652 | 0.1721 |
| jump-historical | 94 | 7 | ⚠ | 0.892 | 0.918 | 0.067 | 0.041 | 0.1609 | 0.1478 |
| jump-zero | 94 | 7 | ⚠ | 0.872 | 0.904 | 0.032 | 0.014 | 0.1655 | 0.1723 |

### AMD, h = 5d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 98 | 1140 | ⚠ | 0.684 | 0.911 | 0.184 | 0.039 | 0.0834 | 0.0430 |
| block_bootstrap-zero | 98 | 1140 | ⚠ | 0.694 | 0.911 | 0.173 | 0.035 | 0.0816 | 0.0431 |
| bootstrap-historical | 98 | 1140 | ⚠ | 0.673 | 0.914 | 0.194 | 0.040 | 0.0836 | 0.0431 |
| bootstrap-zero | 98 | 1140 | ⚠ | 0.684 | 0.912 | 0.184 | 0.034 | 0.0818 | 0.0432 |
| fhs-historical | 98 | 1140 | ⚠ | 0.663 | 0.915 | 0.204 | 0.037 | 0.0838 | 0.0427 |
| fhs-zero | 98 | 1140 | ⚠ | 0.643 | 0.913 | 0.204 | 0.032 | 0.0822 | 0.0428 |
| garch-historical | 98 | 1140 | ⚠ | 0.663 | 0.917 | 0.204 | 0.036 | 0.0836 | 0.0427 |
| garch-zero | 98 | 1140 | ⚠ | 0.653 | 0.912 | 0.194 | 0.034 | 0.0820 | 0.0427 |
| gbm-historical | 98 | 1140 | ⚠ | 0.684 | 0.918 | 0.194 | 0.038 | 0.0828 | 0.0433 |
| gbm-zero | 98 | 1140 | ⚠ | 0.684 | 0.918 | 0.184 | 0.033 | 0.0811 | 0.0434 |
| gbm_t-historical | 98 | 1140 | ⚠ | 0.673 | 0.912 | 0.194 | 0.039 | 0.0838 | 0.0431 |
| gbm_t-zero | 98 | 1140 | ⚠ | 0.684 | 0.911 | 0.184 | 0.035 | 0.0820 | 0.0432 |
| jump-historical | 98 | 1140 | ⚠ | 0.673 | 0.911 | 0.194 | 0.040 | 0.0837 | 0.0430 |
| jump-zero | 98 | 1140 | ⚠ | 0.684 | 0.909 | 0.184 | 0.036 | 0.0819 | 0.0431 |

### AMD, h = 20d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 98 | 211 | ⚠ | 0.827 | 0.885 | 0.084 | 0.053 | 0.1113 | 0.0942 |
| block_bootstrap-zero | 98 | 211 | ⚠ | 0.829 | 0.886 | 0.069 | 0.046 | 0.1091 | 0.0939 |
| bootstrap-historical | 98 | 211 | ⚠ | 0.827 | 0.891 | 0.089 | 0.052 | 0.1110 | 0.0944 |
| bootstrap-zero | 98 | 211 | ⚠ | 0.834 | 0.890 | 0.071 | 0.046 | 0.1090 | 0.0940 |
| fhs-historical | 98 | 211 | ⚠ | 0.824 | 0.883 | 0.087 | 0.056 | 0.1110 | 9.0595 |
| fhs-zero | 98 | 211 | ⚠ | 0.816 | 0.886 | 0.074 | 0.045 | 0.1088 | 0.0940 |
| garch-historical | 98 | 211 | ⚠ | 0.814 | 0.880 | 0.089 | 0.058 | 0.1111 | 0.0944 |
| garch-zero | 98 | 211 | ⚠ | 0.811 | 0.884 | 0.077 | 0.046 | 0.1087 | 0.0938 |
| gbm-historical | 98 | 211 | ⚠ | 0.834 | 0.892 | 0.082 | 0.053 | 0.1108 | 0.0946 |
| gbm-zero | 98 | 211 | ⚠ | 0.834 | 0.891 | 0.071 | 0.045 | 0.1088 | 0.0941 |
| gbm_t-historical | 98 | 211 | ⚠ | 0.829 | 0.883 | 0.084 | 0.053 | 0.1113 | 0.0943 |
| gbm_t-zero | 98 | 211 | ⚠ | 0.819 | 0.888 | 0.082 | 0.045 | 0.1092 | 0.0939 |
| jump-historical | 98 | 211 | ⚠ | 0.834 | 0.890 | 0.084 | 0.051 | 0.1109 | 0.0942 |
| jump-zero | 98 | 211 | ⚠ | 0.834 | 0.894 | 0.071 | 0.043 | 0.1089 | 0.0941 |

### AMD, h = 60d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 98 | 5 | ⚠ | 0.844 | 0.820 | 0.070 | 0.082 | 0.1969 | 0.1977 |
| block_bootstrap-zero | 98 | 5 | ⚠ | 0.846 | 0.836 | 0.041 | 0.066 | 0.1906 | 0.2042 |
| bootstrap-historical | 98 | 5 | ⚠ | 0.846 | 0.820 | 0.065 | 0.082 | 0.1969 | 0.1982 |
| bootstrap-zero | 98 | 5 | ⚠ | 0.852 | 0.820 | 0.042 | 0.066 | 0.1906 | 0.2047 |
| fhs-historical | 98 | 5 | ⚠ | 0.840 | 0.836 | 0.069 | 0.082 | 34309848373.7220 | 0.1987 |
| fhs-zero | 98 | 5 | ⚠ | 0.838 | 0.852 | 0.047 | 0.049 | 0.1915 | 0.2048 |
| garch-historical | 98 | 5 | ⚠ | 0.837 | 0.852 | 0.075 | 0.066 | 0.2045 | 0.1984 |
| garch-zero | 98 | 5 | ⚠ | 0.833 | 0.836 | 0.048 | 0.066 | 0.1911 | 0.2041 |
| gbm-historical | 98 | 5 | ⚠ | 0.846 | 0.820 | 0.069 | 0.082 | 0.1968 | 0.1980 |
| gbm-zero | 98 | 5 | ⚠ | 0.854 | 0.820 | 0.044 | 0.066 | 0.1903 | 0.2041 |
| gbm_t-historical | 98 | 5 | ⚠ | 0.842 | 0.820 | 0.070 | 0.082 | 0.1970 | 0.1980 |
| gbm_t-zero | 98 | 5 | ⚠ | 0.851 | 0.820 | 0.044 | 0.066 | 0.1906 | 0.2048 |
| jump-historical | 98 | 5 | ⚠ | 0.860 | 0.820 | 0.057 | 0.082 | 0.1965 | 0.1967 |
| jump-zero | 98 | 5 | ⚠ | 0.858 | 0.836 | 0.040 | 0.066 | 0.1906 | 0.2040 |

### 4. Fit-window sensitivity (common origins)

### NVDA: CRPS by horizon / window (origins from 2007-01-05; h5: n_ind 1001, h20: n_ind 250, h60: n_ind 83 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.0362 | 0.0363 | 0.0364 | 0.0754 | 0.0746 | 0.0744 | 0.1526 | 0.1443 | 0.1434 |
| block_bootstrap-zero | 0.0366 | 0.0368 | 0.0368 | 0.0764 | 0.0772 | 0.0771 | 0.1573 | 0.1594 | 0.1586 |
| bootstrap-historical | 0.0363 | 0.0364 | 0.0365 | 0.0757 | 0.0747 | 0.0748 | 0.1532 | 0.1443 | 0.1437 |
| bootstrap-zero | 0.0366 | 0.0368 | 0.0370 | 0.0768 | 0.0774 | 0.0776 | 0.1576 | 0.1592 | 0.1589 |
| fhs-historical | 0.0359 | 0.0359 | 0.0359 | 0.0752 | 0.0739 | 0.0738 | 0.1531 | 0.3800 | 0.1445 |
| fhs-zero | 0.0363 | 0.0364 | 0.0364 | 0.0765 | 0.0768 | 0.0769 | 0.1579 | 0.1590 | 0.1592 |
| garch-historical | 0.0359 | 0.0358 | 0.0358 | 0.0756 | 0.0739 | 0.0737 | 0.1538 | 0.1433 | 0.1427 |
| garch-zero | 0.0363 | 0.0363 | 0.0363 | 0.0766 | 0.0766 | 0.0766 | 0.1583 | 0.1583 | 0.1580 |
| gbm-historical | 0.0364 | 0.0365 | 0.0368 | 0.0759 | 0.0748 | 0.0751 | 0.1535 | 0.1443 | 0.1438 |
| gbm-zero | 0.0366 | 0.0368 | 0.0372 | 0.0768 | 0.0773 | 0.0778 | 0.1574 | 0.1588 | 0.1589 |
| gbm_t-historical | 0.0363 | 0.0363 | 0.0365 | 0.0759 | 0.0747 | 0.0747 | 0.1536 | 0.1442 | 0.1437 |
| gbm_t-zero | 0.0366 | 0.0368 | 0.0370 | 0.0769 | 0.0773 | 0.0776 | 0.1576 | 0.1592 | 0.1592 |
| jump-historical | 0.0363 | 0.0363 | 0.0365 | 0.0756 | 0.0746 | 0.0749 | 0.1532 | 0.1440 | 0.1437 |
| jump-zero | 0.0366 | 0.0368 | 0.0370 | 0.0768 | 0.0773 | 0.0777 | 0.1576 | 0.1589 | 0.1590 |

### NVDA: cov90 by horizon / window (origins from 2007-01-05; h5: n_ind 1001, h20: n_ind 250, h60: n_ind 83 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.886 | 0.888 | 0.900 | 0.875 | 0.891 | 0.905 | 0.865 | 0.870 | 0.899 |
| block_bootstrap-zero | 0.893 | 0.885 | 0.906 | 0.873 | 0.878 | 0.894 | 0.823 | 0.816 | 0.841 |
| bootstrap-historical | 0.906 | 0.896 | 0.912 | 0.889 | 0.900 | 0.917 | 0.873 | 0.878 | 0.913 |
| bootstrap-zero | 0.908 | 0.897 | 0.916 | 0.886 | 0.891 | 0.904 | 0.849 | 0.841 | 0.867 |
| fhs-historical | 0.890 | 0.890 | 0.886 | 0.887 | 0.889 | 0.893 | 0.861 | 0.871 | 0.872 |
| fhs-zero | 0.893 | 0.884 | 0.888 | 0.882 | 0.881 | 0.878 | 0.823 | 0.828 | 0.821 |
| garch-historical | 0.890 | 0.887 | 0.893 | 0.880 | 0.888 | 0.898 | 0.859 | 0.871 | 0.878 |
| garch-zero | 0.888 | 0.887 | 0.897 | 0.878 | 0.886 | 0.881 | 0.820 | 0.834 | 0.828 |
| gbm-historical | 0.913 | 0.907 | 0.921 | 0.894 | 0.900 | 0.920 | 0.871 | 0.874 | 0.911 |
| gbm-zero | 0.917 | 0.908 | 0.925 | 0.886 | 0.892 | 0.904 | 0.849 | 0.843 | 0.867 |
| gbm_t-historical | 0.904 | 0.895 | 0.907 | 0.890 | 0.899 | 0.914 | 0.872 | 0.875 | 0.906 |
| gbm_t-zero | 0.902 | 0.897 | 0.913 | 0.883 | 0.886 | 0.902 | 0.845 | 0.841 | 0.858 |
| jump-historical | 0.905 | 0.898 | 0.904 | 0.898 | 0.905 | 0.916 | 0.883 | 0.879 | 0.910 |
| jump-zero | 0.907 | 0.893 | 0.910 | 0.891 | 0.891 | 0.907 | 0.858 | 0.842 | 0.868 |

### NVDA: VaR95 rate by horizon / window (origins from 2007-01-05; h5: n_ind 1001, h20: n_ind 250, h60: n_ind 83 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.067 | 0.062 | 0.058 | 0.070 | 0.053 | 0.052 | 0.082 | 0.062 | 0.053 |
| block_bootstrap-zero | 0.049 | 0.051 | 0.038 | 0.043 | 0.036 | 0.034 | 0.036 | 0.034 | 0.020 |
| bootstrap-historical | 0.059 | 0.063 | 0.054 | 0.062 | 0.057 | 0.046 | 0.079 | 0.061 | 0.049 |
| bootstrap-zero | 0.046 | 0.051 | 0.038 | 0.041 | 0.038 | 0.032 | 0.036 | 0.033 | 0.020 |
| fhs-historical | 0.067 | 0.067 | 0.069 | 0.058 | 0.057 | 0.054 | 0.087 | 0.072 | 0.065 |
| fhs-zero | 0.050 | 0.060 | 0.055 | 0.039 | 0.041 | 0.041 | 0.043 | 0.039 | 0.039 |
| garch-historical | 0.069 | 0.070 | 0.066 | 0.062 | 0.059 | 0.050 | 0.084 | 0.072 | 0.063 |
| garch-zero | 0.054 | 0.058 | 0.051 | 0.039 | 0.039 | 0.038 | 0.043 | 0.040 | 0.037 |
| gbm-historical | 0.056 | 0.055 | 0.050 | 0.060 | 0.054 | 0.046 | 0.078 | 0.064 | 0.051 |
| gbm-zero | 0.042 | 0.044 | 0.035 | 0.041 | 0.039 | 0.034 | 0.037 | 0.033 | 0.020 |
| gbm_t-historical | 0.060 | 0.062 | 0.058 | 0.061 | 0.055 | 0.047 | 0.078 | 0.063 | 0.053 |
| gbm_t-zero | 0.047 | 0.051 | 0.040 | 0.041 | 0.041 | 0.032 | 0.037 | 0.034 | 0.022 |
| jump-historical | 0.060 | 0.062 | 0.058 | 0.058 | 0.052 | 0.045 | 0.073 | 0.061 | 0.052 |
| jump-zero | 0.046 | 0.053 | 0.042 | 0.040 | 0.040 | 0.031 | 0.035 | 0.035 | 0.018 |

### AMD: CRPS by horizon / window (origins from 1988-02-12; h5: n_ind 1954, h20: n_ind 488, h60: n_ind 162)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.0466 | 0.0467 | 0.0466 | 0.1013 | 0.1005 | 0.0998 | 0.2080 | 0.2021 | 0.1990 |
| block_bootstrap-zero | 0.0465 | 0.0467 | 0.0467 | 0.1002 | 0.1003 | 0.1002 | 0.2016 | 0.2016 | 0.2009 |
| bootstrap-historical | 0.0466 | 0.0466 | 0.0466 | 0.1012 | 0.1003 | 0.0998 | 0.2079 | 0.2017 | 0.1993 |
| bootstrap-zero | 0.0465 | 0.0466 | 0.0466 | 0.1002 | 0.1002 | 0.1002 | 0.2017 | 0.2014 | 0.2013 |
| fhs-historical | 0.0463 | 0.0464 | 0.0462 | 3.9748 | 0.1261 | 0.0995 | 20589440660.7992 | 0.6460 | 1227415.9032 |
| fhs-zero | 0.0462 | 0.0464 | 0.0463 | 0.1001 | 0.1001 | 0.1000 | 0.2019 | 0.2016 | 0.2016 |
| garch-historical | 0.0464 | 0.0464 | 0.0462 | 0.1012 | 0.1003 | 0.0995 | 0.2120 | 37.7641 | 0.1988 |
| garch-zero | 0.0463 | 0.0464 | 0.0463 | 0.1001 | 0.1001 | 0.1000 | 0.2018 | 0.2016 | 0.2016 |
| gbm-historical | 0.0468 | 0.0468 | 0.0468 | 0.1014 | 0.1003 | 0.0998 | 0.2081 | 0.2016 | 0.1992 |
| gbm-zero | 0.0467 | 0.0468 | 0.0468 | 0.1003 | 0.1002 | 0.1002 | 0.2017 | 0.2012 | 0.2012 |
| gbm_t-historical | 0.0466 | 0.0466 | 0.0466 | 0.1014 | 0.1003 | 0.0998 | 0.2082 | 0.2018 | 0.1993 |
| gbm_t-zero | 0.0465 | 0.0466 | 0.0467 | 0.1003 | 0.1002 | 0.1003 | 0.2020 | 0.2015 | 0.2014 |
| jump-historical | 0.0465 | 0.0466 | 0.0466 | 0.1011 | 0.1003 | 0.0997 | 0.2075 | 0.2016 | 0.1991 |
| jump-zero | 0.0465 | 0.0466 | 0.0467 | 0.1003 | 0.1003 | 0.1002 | 0.2016 | 0.2014 | 0.2013 |

### AMD: cov90 by horizon / window (origins from 1988-02-12; h5: n_ind 1954, h20: n_ind 488, h60: n_ind 162)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.887 | 0.892 | 0.894 | 0.863 | 0.874 | 0.885 | 0.822 | 0.847 | 0.854 |
| block_bootstrap-zero | 0.887 | 0.888 | 0.890 | 0.863 | 0.876 | 0.883 | 0.827 | 0.836 | 0.843 |
| bootstrap-historical | 0.893 | 0.897 | 0.896 | 0.863 | 0.873 | 0.882 | 0.822 | 0.834 | 0.840 |
| bootstrap-zero | 0.891 | 0.892 | 0.893 | 0.866 | 0.873 | 0.879 | 0.828 | 0.830 | 0.823 |
| fhs-historical | 0.892 | 0.890 | 0.889 | 0.858 | 0.871 | 0.870 | 0.818 | 0.834 | 0.835 |
| fhs-zero | 0.892 | 0.888 | 0.886 | 0.860 | 0.861 | 0.867 | 0.826 | 0.821 | 0.821 |
| garch-historical | 0.895 | 0.888 | 0.892 | 0.858 | 0.869 | 0.870 | 0.820 | 0.837 | 0.840 |
| garch-zero | 0.890 | 0.888 | 0.891 | 0.859 | 0.864 | 0.868 | 0.821 | 0.826 | 0.826 |
| gbm-historical | 0.899 | 0.903 | 0.904 | 0.866 | 0.878 | 0.886 | 0.824 | 0.837 | 0.838 |
| gbm-zero | 0.898 | 0.902 | 0.900 | 0.868 | 0.876 | 0.884 | 0.833 | 0.834 | 0.829 |
| gbm_t-historical | 0.891 | 0.895 | 0.893 | 0.860 | 0.869 | 0.880 | 0.819 | 0.830 | 0.833 |
| gbm_t-zero | 0.892 | 0.890 | 0.889 | 0.862 | 0.869 | 0.877 | 0.829 | 0.828 | 0.824 |
| jump-historical | 0.891 | 0.892 | 0.892 | 0.866 | 0.879 | 0.884 | 0.833 | 0.840 | 0.842 |
| jump-zero | 0.889 | 0.886 | 0.887 | 0.871 | 0.878 | 0.885 | 0.836 | 0.836 | 0.834 |

### AMD: VaR95 rate by horizon / window (origins from 1988-02-12; h5: n_ind 1954, h20: n_ind 488, h60: n_ind 162)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.053 | 0.055 | 0.052 | 0.067 | 0.061 | 0.055 | 0.087 | 0.068 | 0.059 |
| block_bootstrap-zero | 0.049 | 0.050 | 0.050 | 0.057 | 0.048 | 0.047 | 0.056 | 0.047 | 0.046 |
| bootstrap-historical | 0.051 | 0.049 | 0.048 | 0.070 | 0.063 | 0.058 | 0.085 | 0.075 | 0.066 |
| bootstrap-zero | 0.047 | 0.047 | 0.045 | 0.057 | 0.050 | 0.048 | 0.057 | 0.052 | 0.053 |
| fhs-historical | 0.052 | 0.052 | 0.052 | 0.071 | 0.068 | 0.067 | 0.089 | 0.081 | 0.074 |
| fhs-zero | 0.046 | 0.047 | 0.050 | 0.057 | 0.058 | 0.051 | 0.057 | 0.057 | 0.055 |
| garch-historical | 0.050 | 0.051 | 0.051 | 0.071 | 0.069 | 0.067 | 0.090 | 0.081 | 0.072 |
| garch-zero | 0.047 | 0.048 | 0.046 | 0.056 | 0.056 | 0.053 | 0.059 | 0.056 | 0.054 |
| gbm-historical | 0.048 | 0.047 | 0.045 | 0.069 | 0.063 | 0.057 | 0.088 | 0.074 | 0.070 |
| gbm-zero | 0.045 | 0.044 | 0.043 | 0.056 | 0.050 | 0.046 | 0.058 | 0.052 | 0.055 |
| gbm_t-historical | 0.051 | 0.052 | 0.049 | 0.069 | 0.067 | 0.059 | 0.090 | 0.078 | 0.072 |
| gbm_t-zero | 0.047 | 0.048 | 0.046 | 0.059 | 0.054 | 0.049 | 0.057 | 0.053 | 0.056 |
| jump-historical | 0.052 | 0.052 | 0.049 | 0.068 | 0.062 | 0.057 | 0.081 | 0.072 | 0.068 |
| jump-zero | 0.048 | 0.049 | 0.047 | 0.054 | 0.048 | 0.047 | 0.054 | 0.049 | 0.050 |

### SMH: CRPS by horizon / window (origins from 2008-05-20; h5: n_ind 932, h20: n_ind 233, h60: n_ind 77 ⚠)

| model | h5/w500 | h5/w1000 | h5/w2000 | h20/w500 | h20/w1000 | h20/w2000 | h60/w500 | h60/w1000 | h60/w2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-historical | 0.0220 | 0.0219 | 0.0219 | 0.0434 | 0.0426 | 0.0424 | 0.0802 | 0.0743 | 0.0739 |
| block_bootstrap-zero | 0.0221 | 0.0221 | 0.0221 | 0.0438 | 0.0439 | 0.0440 | 0.0820 | 0.0823 | 0.0821 |
| bootstrap-historical | 0.0221 | 0.0220 | 0.0220 | 0.0437 | 0.0428 | 0.0428 | 0.0802 | 0.0749 | 0.0747 |
| bootstrap-zero | 0.0222 | 0.0222 | 0.0222 | 0.0442 | 0.0442 | 0.0443 | 0.0820 | 0.0822 | 0.0823 |
| fhs-historical | 0.0217 | 0.0217 | 0.0217 | 0.0431 | 0.0421 | 0.0421 | 0.0794 | 0.0734 | 0.0734 |
| fhs-zero | 0.0219 | 0.0219 | 0.0219 | 0.0436 | 0.0435 | 0.0436 | 0.0814 | 0.0813 | 0.0815 |
| garch-historical | 0.0218 | 0.0217 | 0.0217 | 0.0432 | 0.0422 | 0.0421 | 0.0796 | 0.0737 | 0.0737 |
| garch-zero | 0.0219 | 0.0219 | 0.0220 | 0.0439 | 0.0438 | 0.0438 | 0.0821 | 0.0820 | 0.0822 |
| gbm-historical | 0.0221 | 0.0220 | 0.0220 | 0.0437 | 0.0429 | 0.0428 | 0.0802 | 0.0750 | 0.0748 |
| gbm-zero | 0.0223 | 0.0222 | 0.0223 | 0.0443 | 0.0443 | 0.0443 | 0.0821 | 0.0823 | 0.0824 |
| gbm_t-historical | 0.0221 | 0.0220 | 0.0220 | 0.0437 | 0.0428 | 0.0428 | 0.0802 | 0.0750 | 0.0748 |
| gbm_t-zero | 0.0222 | 0.0222 | 0.0222 | 0.0443 | 0.0442 | 0.0443 | 0.0822 | 0.0824 | 0.0825 |
| jump-historical | 0.0221 | 0.0219 | 0.0219 | 0.0437 | 0.0428 | 0.0427 | 0.0802 | 0.0749 | 0.0747 |
| jump-zero | 0.0222 | 0.0222 | 0.0222 | 0.0441 | 0.0441 | 0.0442 | 0.0820 | 0.0822 | 0.0823 |

### SMH: cov90 by horizon / window (origins from 2008-05-20; h5: n_ind 932, h20: n_ind 233, h60: n_ind 77 ⚠)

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
| gbm-historical | 0.894 | 0.909 | 0.913 | 0.918 | 0.922 | 0.941 | 0.916 | 0.927 | 0.928 |
| gbm-zero | 0.900 | 0.898 | 0.903 | 0.920 | 0.921 | 0.922 | 0.926 | 0.912 | 0.900 |
| gbm_t-historical | 0.888 | 0.901 | 0.903 | 0.918 | 0.922 | 0.942 | 0.912 | 0.925 | 0.929 |
| gbm_t-zero | 0.892 | 0.899 | 0.896 | 0.921 | 0.917 | 0.919 | 0.928 | 0.913 | 0.895 |
| jump-historical | 0.888 | 0.900 | 0.899 | 0.922 | 0.927 | 0.939 | 0.919 | 0.931 | 0.931 |
| jump-zero | 0.895 | 0.892 | 0.900 | 0.916 | 0.919 | 0.919 | 0.928 | 0.916 | 0.899 |

### SMH: VaR95 rate by horizon / window (origins from 2008-05-20; h5: n_ind 932, h20: n_ind 233, h60: n_ind 77 ⚠)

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
| gbm-historical | 0.076 | 0.061 | 0.055 | 0.054 | 0.051 | 0.033 | 0.062 | 0.048 | 0.047 |
| gbm-zero | 0.061 | 0.059 | 0.050 | 0.039 | 0.034 | 0.027 | 0.029 | 0.024 | 0.024 |
| gbm_t-historical | 0.076 | 0.064 | 0.062 | 0.053 | 0.050 | 0.033 | 0.065 | 0.049 | 0.046 |
| gbm_t-zero | 0.064 | 0.057 | 0.054 | 0.038 | 0.034 | 0.027 | 0.027 | 0.023 | 0.025 |
| jump-historical | 0.078 | 0.063 | 0.060 | 0.051 | 0.046 | 0.032 | 0.058 | 0.045 | 0.042 |
| jump-zero | 0.063 | 0.058 | 0.049 | 0.037 | 0.034 | 0.026 | 0.026 | 0.022 | 0.023 |

### 5. GARCH volatility cap

Per forecast origin: share of fits with the cap active (non-stationary, persistence >= 0.999), mean share of simulated paths on which it bound, and share of origins where it bound on more than 1% of paths.

| ticker | window | model | origins | capped fits | paths hit | origins >1% hit |
|---|---:|---|---:|---:|---:|---:|
| AMD | 500 | fhs-historical | 2254 | 0.050 | 0.002 | 0.016 |
| AMD | 500 | fhs-zero | 2254 | 0.050 | 0.002 | 0.016 |
| AMD | 500 | garch-historical | 2254 | 0.050 | 0.002 | 0.016 |
| AMD | 500 | garch-zero | 2254 | 0.050 | 0.002 | 0.016 |
| AMD | 1000 | fhs-historical | 1954 | 0.022 | 0.000 | 0.000 |
| AMD | 1000 | fhs-zero | 1954 | 0.022 | 0.000 | 0.000 |
| AMD | 1000 | garch-historical | 1954 | 0.022 | 0.000 | 0.000 |
| AMD | 1000 | garch-zero | 1954 | 0.022 | 0.000 | 0.000 |
| AMD | 2000 | fhs-historical | 1954 | 0.050 | 0.000 | 0.000 |
| AMD | 2000 | fhs-zero | 1954 | 0.050 | 0.000 | 0.000 |
| AMD | 2000 | garch-historical | 1954 | 0.050 | 0.000 | 0.000 |
| AMD | 2000 | garch-zero | 1954 | 0.050 | 0.000 | 0.000 |
| NVDA | 500 | fhs-historical | 1301 | 0.039 | 0.000 | 0.000 |
| NVDA | 500 | fhs-zero | 1301 | 0.039 | 0.000 | 0.000 |
| NVDA | 500 | garch-historical | 1301 | 0.039 | 0.000 | 0.000 |
| NVDA | 500 | garch-zero | 1301 | 0.039 | 0.000 | 0.000 |
| NVDA | 1000 | fhs-historical | 1001 | 0.007 | 0.000 | 0.000 |
| NVDA | 1000 | fhs-zero | 1001 | 0.007 | 0.000 | 0.000 |
| NVDA | 1000 | garch-historical | 1001 | 0.007 | 0.000 | 0.000 |
| NVDA | 1000 | garch-zero | 1001 | 0.007 | 0.000 | 0.000 |
| NVDA | 2000 | fhs-historical | 1001 | 0.133 | 0.000 | 0.000 |
| NVDA | 2000 | fhs-zero | 1001 | 0.133 | 0.000 | 0.000 |
| NVDA | 2000 | garch-historical | 1001 | 0.133 | 0.000 | 0.000 |
| NVDA | 2000 | garch-zero | 1001 | 0.133 | 0.000 | 0.000 |
| SMH | 500 | fhs-historical | 1232 | 0.016 | 0.000 | 0.007 |
| SMH | 500 | fhs-zero | 1232 | 0.016 | 0.000 | 0.007 |
| SMH | 500 | garch-historical | 1232 | 0.016 | 0.000 | 0.008 |
| SMH | 500 | garch-zero | 1232 | 0.016 | 0.000 | 0.008 |
| SMH | 1000 | fhs-historical | 932 | 0.006 | 0.000 | 0.005 |
| SMH | 1000 | fhs-zero | 932 | 0.006 | 0.000 | 0.005 |
| SMH | 1000 | garch-historical | 932 | 0.006 | 0.000 | 0.006 |
| SMH | 1000 | garch-zero | 932 | 0.006 | 0.000 | 0.006 |
| SMH | 2000 | fhs-historical | 932 | 0.000 | 0.000 | 0.000 |
| SMH | 2000 | fhs-zero | 932 | 0.000 | 0.000 | 0.000 |
| SMH | 2000 | garch-historical | 932 | 0.000 | 0.000 | 0.000 |
| SMH | 2000 | garch-zero | 932 | 0.000 | 0.000 | 0.000 |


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

## Summary in plain English

- **5 days:** GARCH with Student-t shocks (or FHS, which uses the same volatility) is the best model,
  and it is the only clear, statistically solid win: about 1–1.7% lower CRPS than plain GBM on all three
  tickers (p < 0.001). Its 90% bands are close to right (0.89–0.90 coverage). Its VaR is breached slightly
  too often on NVDA and SMH (6.2–6.5%; AMD 4.9%).
- **20 days:** GARCH-historical and the stationary block bootstrap are marginally best (about 0.5% better
  than GBM). The edge is significant on only one or two of the three tickers, so in practice it is a tie.
- **60 days:** no model is reliably better than any other; the differences are small and not
  significant. Every model is somewhat too narrow at this horizon, and the zero-drift variants have
  better VaR rates (about 4%) than historical drift (7–8%).
- **Longer fit windows (1000–2000 days) calibrate better at 20 and 60 days.** For example, the mean
  VaR rate at 20 days falls from 5.3% to 4.2% and cov90 rises from 0.887 to 0.901. They barely change
  5-day results, and GARCH-historical is best in most window and horizon cells.
- **The GARCH volatility cap binds rarely.** It is active in 0–13% of fits per ticker and window, and
  binds on 0.2% of paths or fewer. Its restriction to non-stationary fits left AMD 2016–17 exposed (see
  "What failed").
- **What failed:** (1) FHS and GARCH paths explode on AMD 2016–17, which makes their mean CRPS
  meaningless there; this is a regression from my own cap change and needs a cap redesign and a rerun.
  (2) No model handles earnings weeks: the VaR is breached 2.5–4× too often. (3) Everything is too narrow at
  60 days, and the 60-day results are too thin (⚠) to rank the models.
