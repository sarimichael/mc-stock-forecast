# Results: model comparison on NVDA, AMD and SMH, with an 8-ticker holdout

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

### Holdout results (run 2026-11-30, `mcf study --holdout`)

Origins 2001-01-16 to 2026-11-19 (1,301 per ticker; prices through 2026-11-27). Non-overlapping
origins: 1,301 at 5 days, 325 at 20, **108 at 60 (⚠ on every ticker)**. Each non-ETF ticker has
97–99 earnings reaction days in the downloaded dates (2002 onwards). SPY has none, so its
`garch_earn` column is N/A. The development numbers below come from a rerun of the main study at
the same settings (zero drift, window 500), which reproduced the zero-drift figures already in this
file exactly.

#### CRPS vs GBM with zero drift (holdout)

Each cell: mean CRPS change against gbm-zero (negative = better), with the Diebold-Mariano
p-value (Newey-West variance). The last column counts tickers where the difference is significant
at 5%. There are 168 p-values here, none adjusted for multiple testing.

**h = 5 days** (n_ind 1301–1301)

| model | INTC | QCOM | MU | TXN | JPM | KO | XOM | SPY | mean | better / worse (p<0.05) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| block_bootstrap-zero | -0.78% (p=0.012) | -1.09% (p<0.001) | -0.31% (p=0.121) | -0.77% (p=0.002) | -1.75% (p=0.007) | -1.41% (p<0.001) | -1.44% (p<0.001) | -2.15% (p<0.001) | -1.21% | 7 / 0 of 8 |
| bootstrap-zero | -0.32% (p=0.034) | -0.48% (p<0.001) | -0.10% (p=0.129) | -0.38% (p<0.001) | -0.66% (p<0.001) | -0.81% (p<0.001) | -0.64% (p<0.001) | -1.06% (p<0.001) | -0.56% | 7 / 0 of 8 |
| fhs-zero | -1.47% (p<0.001) | -1.84% (p<0.001) | -1.54% (p<0.001) | -1.64% (p<0.001) | -4.64% (p<0.001) | -2.81% (p<0.001) | -2.25% (p<0.001) | -5.13% (p<0.001) | -2.67% | 8 / 0 of 8 |
| garch-zero | -1.52% (p<0.001) | -1.77% (p<0.001) | -1.54% (p<0.001) | -1.51% (p<0.001) | -4.61% (p<0.001) | -2.77% (p<0.001) | -2.18% (p=0.001) | -4.67% (p<0.001) | -2.57% | 8 / 0 of 8 |
| garch_earn-zero | -2.50% (p<0.001) | -2.43% (p<0.001) | -1.80% (p<0.001) | -1.79% (p<0.001) | -4.76% (p<0.001) | -2.85% (p<0.001) | -2.27% (p<0.001) | N/A | -2.63% | 7 / 0 of 7 |
| gbm_t-zero | -0.36% (p=0.028) | -0.56% (p<0.001) | -0.09% (p=0.278) | -0.38% (p<0.001) | -0.93% (p=0.010) | -0.92% (p<0.001) | -0.77% (p<0.001) | -1.11% (p<0.001) | -0.64% | 7 / 0 of 8 |
| jump-zero | -0.23% (p=0.202) | -0.63% (p<0.001) | -0.02% (p=0.778) | -0.38% (p=0.002) | -0.76% (p=0.006) | -0.85% (p<0.001) | -0.73% (p<0.001) | -1.27% (p<0.001) | -0.61% | 6 / 0 of 8 |

**h = 20 days** (n_ind 325–325)

| model | INTC | QCOM | MU | TXN | JPM | KO | XOM | SPY | mean | better / worse (p<0.05) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| block_bootstrap-zero | -1.11% (p<0.001) | -0.80% (p=0.016) | -0.72% (p=0.003) | -1.14% (p=0.001) | -2.34% (p<0.001) | -1.71% (p<0.001) | -2.02% (p<0.001) | -2.68% (p<0.001) | -1.57% | 8 / 0 of 8 |
| bootstrap-zero | -0.17% (p=0.035) | +0.01% (p=0.924) | -0.08% (p=0.067) | -0.12% (p=0.088) | -0.22% (p=0.002) | -0.43% (p<0.001) | -0.21% (p<0.001) | -0.49% (p<0.001) | -0.21% | 5 / 0 of 8 |
| fhs-zero | -0.75% (p=0.091) | -0.77% (p=0.104) | -1.59% (p=0.006) | -1.48% (p<0.001) | -4.10% (p<0.001) | -1.52% (p=0.017) | -1.73% (p=0.003) | -4.45% (p<0.001) | -2.05% | 6 / 0 of 8 |
| garch-zero | -0.69% (p=0.110) | -0.82% (p=0.070) | -1.45% (p=0.012) | -1.32% (p=0.003) | -4.03% (p<0.001) | -1.38% (p=0.027) | -1.62% (p=0.006) | -3.44% (p<0.001) | -1.84% | 6 / 0 of 8 |
| garch_earn-zero | -1.08% (p=0.013) | -1.08% (p=0.010) | -1.24% (p=0.031) | -1.19% (p=0.004) | -4.08% (p<0.001) | -1.14% (p=0.056) | -1.57% (p=0.007) | N/A | -1.63% | 6 / 0 of 7 |
| gbm_t-zero | -0.21% (p=0.039) | -0.16% (p=0.120) | -0.02% (p=0.681) | -0.15% (p=0.038) | -0.65% (p=0.004) | -0.57% (p<0.001) | -0.44% (p=0.001) | -0.63% (p=0.003) | -0.35% | 6 / 0 of 8 |
| jump-zero | -0.10% (p=0.293) | +0.08% (p=0.522) | +0.10% (p=0.164) | +0.03% (p=0.795) | -0.14% (p=0.351) | -0.36% (p=0.001) | -0.29% (p=0.005) | -0.88% (p<0.001) | -0.19% | 3 / 0 of 8 |

**h = 60 days** (n_ind 108–108, ⚠)

| model | INTC | QCOM | MU | TXN | JPM | KO | XOM | SPY | mean | better / worse (p<0.05) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| block_bootstrap-zero | -1.07% (p=0.003) ⚠ | -0.91% (p=0.043) ⚠ | -0.34% (p=0.239) ⚠ | -1.47% (p=0.003) ⚠ | -1.97% (p=0.016) ⚠ | -1.75% (p=0.001) ⚠ | -2.46% (p<0.001) ⚠ | -2.72% (p<0.001) ⚠ | -1.59% | 7 / 0 of 8 |
| bootstrap-zero | -0.12% (p=0.078) ⚠ | -0.00% (p=0.971) ⚠ | -0.02% (p=0.578) ⚠ | -0.07% (p=0.291) ⚠ | -0.06% (p=0.250) ⚠ | -0.25% (p=0.022) ⚠ | -0.12% (p=0.007) ⚠ | -0.32% (p=0.001) ⚠ | -0.12% | 3 / 0 of 8 |
| fhs-zero | -0.29% (p=0.644) ⚠ | -0.21% (p=0.748) ⚠ | -0.54% (p=0.508) ⚠ | -1.40% (p=0.023) ⚠ | -3.92% (p=0.017) ⚠ | -1.65% (p=0.056) ⚠ | -1.32% (p=0.068) ⚠ | -3.99% (p<0.001) ⚠ | -1.66% | 3 / 0 of 8 |
| garch-zero | -0.13% (p=0.835) ⚠ | -0.22% (p=0.710) ⚠ | -0.34% (p=0.692) ⚠ | -0.98% (p=0.098) ⚠ | -3.82% (p=0.019) ⚠ | -1.29% (p=0.113) ⚠ | -1.32% (p=0.063) ⚠ | -2.33% (p=0.004) ⚠ | -1.30% | 2 / 0 of 8 |
| garch_earn-zero | +0.01% (p=0.986) ⚠ | +0.01% (p=0.980) ⚠ | -0.27% (p=0.754) ⚠ | -0.49% (p=0.344) ⚠ | -3.80% (p=0.019) ⚠ | -0.95% (p=0.201) ⚠ | -1.18% (p=0.095) ⚠ | N/A | -0.95% | 1 / 0 of 7 |
| gbm_t-zero | -0.15% (p=0.196) ⚠ | +0.01% (p=0.910) ⚠ | -0.01% (p=0.869) ⚠ | -0.08% (p=0.111) ⚠ | -0.37% (p=0.047) ⚠ | -0.32% (p=0.005) ⚠ | -0.17% (p=0.190) ⚠ | -0.28% (p=0.129) ⚠ | -0.17% | 2 / 0 of 8 |
| jump-zero | +0.04% (p=0.678) ⚠ | +0.30% (p=0.036) ⚠ | +0.16% (p=0.092) ⚠ | +0.23% (p=0.069) ⚠ | +0.32% (p=0.063) ⚠ | +0.07% (p=0.635) ⚠ | +0.15% (p=0.109) ⚠ | -0.48% (p<0.001) ⚠ | +0.10% | 1 / 1 of 8 |

#### Development vs holdout side by side

Mean CRPS change against gbm-zero, averaged over tickers (and the number significantly better / worse):

| model | 5d dev | 5d holdout | 20d dev | 20d holdout | 60d dev ⚠ | 60d holdout ⚠ |
|---|---:|---:|---:|---:|---:|---:|
| garch_earn-zero | −1.58% (3/0 of 3) | −2.63% (7/0 of 7) | −0.63% (1/0) | −1.63% (6/0 of 7) | +0.06% (0/0) | −0.95% (1/0 of 7) |
| fhs-zero | −1.30% (3/0) | −2.67% (8/0 of 8) | −0.69% (1/0) | −2.05% (6/0) | −0.32% (0/0) | −1.66% (3/0) |
| garch-zero | −1.25% (3/0) | −2.57% (8/0) | −0.57% (1/0) | −1.84% (6/0) | −0.09% (0/0) | −1.30% (2/0) |
| block_bootstrap-zero | −0.51% (2/0) | −1.21% (7/0) | −0.55% (1/0) | −1.57% (8/0) | −0.33% (0/0) | −1.59% (7/0) |
| bootstrap-zero | −0.35% (2/0) | −0.56% (7/0) | −0.15% (1/0) | −0.21% (5/0) | −0.10% (1/0) | −0.12% (3/0) |
| gbm_t-zero | −0.26% (2/0) | −0.64% (7/0) | −0.03% (0/0) | −0.35% (6/0) | +0.05% (0/0) | −0.17% (2/0) |
| jump-zero | −0.33% (2/0) | −0.61% (6/0) | −0.04% (0/0) | −0.19% (3/0) | +0.14% (0/1) | +0.10% (1/1) |

Calibration, mean over tickers (targets: cov50 0.50, cov90 0.90, VaR95 0.05):

| model | sample | 5d cov50 / cov90 / VaR | 20d cov50 / cov90 / VaR | 60d cov50 / cov90 / VaR |
|---|---|---|---|---|
| gbm-zero | dev | 0.561 / 0.911 / 4.5% | 0.529 / 0.899 / 4.4% | 0.474 / 0.881 / 4.1% |
| gbm-zero | holdout | 0.586 / 0.913 / 4.4% | 0.569 / 0.922 / 3.7% | 0.543 / 0.926 / 3.0% |
| garch-zero | dev | 0.488 / 0.894 / 5.0% | 0.479 / 0.882 / 4.5% | 0.434 / 0.857 / 4.5% |
| garch-zero | holdout | 0.505 / 0.900 / 4.9% | 0.496 / 0.911 / 4.2% | 0.489 / 0.912 / 3.2% |
| garch_earn-zero | dev | 0.498 / 0.902 / 4.7% | 0.492 / 0.893 / 4.1% | 0.445 / 0.875 / 4.1% |
| garch_earn-zero | holdout | 0.519 / 0.909 / 4.4% | 0.521 / 0.918 / 3.8% | 0.518 / 0.920 / 2.8% |

#### Earnings weeks: garch vs garch_earn (holdout)

Forecast windows that contain an earnings reaction day (⚠: 97–98 non-overlapping origins each).
The last column is garch_earn in windows without earnings, to show it is not simply wider everywhere.

| ticker | h | n_ind earn | cov90 garch | cov90 garch_earn | VaR95 garch | VaR95 garch_earn | cov90 no-earn (garch_earn) |
|---|---:|---:|---:|---:|---:|---:|---:|
| INTC | 5 | 97 ⚠ | 0.680 | **0.856** | 0.206 | **0.072** | 0.908 |
| QCOM | 5 | 98 ⚠ | 0.633 | **0.806** | 0.173 | **0.102** | 0.922 |
| MU | 5 | 98 ⚠ | 0.724 | **0.867** | 0.133 | **0.071** | 0.898 |
| TXN | 5 | 98 ⚠ | 0.714 | **0.888** | 0.143 | **0.051** | 0.926 |
| JPM | 5 | 98 ⚠ | 0.745 | **0.847** | 0.102 | **0.061** | 0.911 |
| KO | 5 | 98 ⚠ | 0.745 | **0.878** | 0.112 | **0.061** | 0.903 |
| XOM | 5 | 98 ⚠ | 0.745 | **0.867** | 0.153 | **0.102** | 0.912 |
| INTC | 20 | 97 ⚠ | 0.812 | **0.861** | 0.093 | **0.077** | 0.923 |
| QCOM | 20 | 98 ⚠ | 0.824 | **0.883** | 0.071 | **0.054** | 0.937 |
| MU | 20 | 98 ⚠ | 0.885 | **0.911** | 0.054 | **0.051** | 0.906 |
| TXN | 20 | 98 ⚠ | 0.872 | **0.911** | 0.048 | **0.028** | 0.951 |
| JPM | 20 | 98 ⚠ | 0.875 | **0.901** | 0.043 | **0.033** | 0.928 |
| KO | 20 | 98 ⚠ | 0.862 | **0.878** | 0.056 | **0.048** | 0.935 |
| XOM | 20 | 98 ⚠ | 0.883 | **0.898** | 0.061 | **0.054** | 0.925 |

Paired CRPS of garch_earn-zero against garch-zero (holdout, Diebold-Mariano HAC): at 5 days it is
lower on all 7 tickers (−0.08% to −1.0%), significantly on INTC (−1.0%, p<0.001), QCOM (−0.67%,
p=0.004) and MU (−0.27%, p=0.048; MU does not survive the Benjamini-Hochberg adjustment, see
"Multiple-testing adjustment"). At 20 and 60 days it is no better (−0.4% to +0.5%, smallest
p = 0.05, TXN at 60 days, where it is *worse*).

#### What held out of sample, and what didn't

**Held:**
1. **GARCH-type models beat GBM at 5 days.** garch, fhs and garch_earn are significantly better
   on all 8 holdout tickers (7 of 7 for garch_earn), and by more than on the development tickers:
   about −2.6% against −1.3%. The gain is largest on the calmer names (JPM −4.6%, SPY −4.7 to
   −5.1%), where volatility regimes matter most relative to the average.
2. **GBM's 5-day bands are too wide in the middle**, with a cov50 of 0.586 (dev 0.561), while
   GARCH-t is close to target: cov50 0.505, cov90 0.900, VaR 4.9%.
3. **Earnings weeks break plain GARCH, and garch_earn mostly fixes it.** In 5-day earnings
   windows GARCH-t's 90% band covers 0.63–0.75. garch_earn lifts that to 0.81–0.89 on all 7
   tickers and roughly halves VaR breaches, without widening the non-earnings windows (cov90
   0.90–0.93).
4. **The remaining earnings gap repeats too.** As on AMD, garch_earn's 95% VaR is still breached
   more than 5% of the time in earnings weeks: 10.2% on QCOM and XOM, about 6–7% on INTC, MU, JPM
   and KO. Only TXN (5.1%) is on target.

**Stronger than on the development tickers:**
5. **20 days:** GARCH-type models are significantly better than GBM on 6 of 8 holdout tickers
   (about −1.6% to −2.1%), against 1 of 3 in development. NVDA and AMD were the hard cases, not
   the typical ones. *After multiple-testing adjustment: 2 of 8 under Holm (JPM, SPY), 4–5 of 8
   under BH.*

**Did not hold:**
6. **"Every model is too narrow at 60 days."** On the holdout, GARCH-t's 60-day 90% band covers
   0.912 and GBM's 0.926, and the VaR is breached only 3% of the time, so the bands are if anything
   slightly too wide. The 60-day under-coverage (dev cov90 0.857 for GARCH-t) looks specific to
   NVDA, AMD and SMH. Stage 3 works out why using those three tickers only.
7. **"garch_earn is the best model at 5 days."** On the holdout it ties with fhs and garch on
   average (−2.63% against −2.67% and −2.57%). Its edge over garch is real but small, and
   significant only on the three semiconductors with the biggest earnings moves.
8. **The ranking at 60 days.** On the development tickers nothing beat GBM at 60 days. On the
   holdout the block bootstrap is significantly better on 7 of 8 (−1.6%) and fhs on 3 of 8, still
   with only 108 independent periods per ticker (⚠).

Safeguard check: no runaway paths. The largest single-forecast CRPS is 1.03 (gbm_t on MU), from
real crashes. The variance cap bound on more than 1% of paths at up to 19% of origins (QCOM and SPY
garch) and trims the extreme tail there.

## Christoffersen VaR independence test (Stage 2)

The Kupiec test asks only whether the 95% VaR is breached 5% of the time. The Christoffersen (1998)
tests add **when**: a model can have the right breach rate while its breaches bunch together in
volatile weeks, which is exactly when a risk limit matters.

- **Independence (LR_ind, χ²(1)):** the breach indicator is treated as a two-state Markov chain.
  H0 is P(breach | breach last period) = P(breach | no breach last period).
- **Conditional coverage (LR_cc = LR_pof + LR_ind, χ²(2)):** the breach rate is 5% *and* breaches
  are independent.
- **Overlap:** both tests use only non-overlapping origins, the same subsample as the Kupiec test
  (every origin at 5 days, every 4th at 20, every 12th at 60), in time order. "Last period" is
  therefore the previous non-overlapping forecast: last week at 5 days, the previous 20- or 60-day
  block otherwise. Overlapping forecasts would make breaches cluster mechanically.
- **Code:** `metrics.christoffersen_independence` / `christoffersen_cc`, unit-tested against
  hand-computed examples. The columns `christ_ind_p`, `christ_cc_p` and `breach_after_breach`
  are in every backtest summary.

All 11 tickers, zero drift, window 500 (dev: NVDA, AMD, SMH; holdout: the other 8). Each cell is
the independence p / conditional-coverage p, with **bold** for cc p < 0.05. There are 528 p-values,
none adjusted for multiple testing.

**h = 5 days** (non-overlapping origins: 1232, 1301, 2254)

| model | NVDA | AMD | SMH | INTC | QCOM | MU | TXN | JPM | KO | XOM | SPY | ind rejects | cc rejects |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gbm-zero | 0.036 / **0.008** | 0.034 / **0.037** | 0.095 / 0.194 | 0.226 / 0.420 | 0.449 / 0.103 | 0.008 / **0.018** | 0.051 / **0.020** | 0.123 / 0.153 | 0.003 / **0.002** | 0.094 / 0.086 | <0.001 / **0.002** | 5 of 11 | 6 of 11 |
| gbm_t-zero | 0.027 / **0.031** | 0.006 / **0.012** | 0.056 / 0.091 | 0.408 / 0.688 | 0.574 / 0.745 | 0.012 / **0.019** | 0.070 / **0.044** | 0.012 / **0.040** | 0.004 / **0.004** | 0.054 / 0.103 | 0.005 / **0.015** | 6 of 11 | 7 of 11 |
| jump-zero | 0.023 / **0.021** | 0.010 / **0.025** | 0.056 / 0.091 | 0.165 / 0.379 | 0.819 / 0.412 | 0.008 / **0.018** | 0.036 / **0.008** | 0.180 / 0.300 | <0.001 / **<0.001** | 0.123 / 0.153 | 0.001 / **0.005** | 6 of 11 | 6 of 11 |
| garch-zero | 0.146 / 0.348 | 0.518 / 0.467 | 0.895 / 0.706 | 0.901 / 0.818 | 0.501 / 0.771 | 0.995 / 0.685 | 0.491 / 0.141 | 0.465 / 0.619 | 0.007 / **0.027** | 0.156 / 0.353 | 0.932 / 0.870 | 1 of 11 | 1 of 11 |
| garch_earn-zero | 0.046 / 0.079 | 0.285 / 0.083 | 0.895 / 0.706 | 0.358 / 0.379 | 0.775 / 0.480 | 0.716 / 0.929 | 0.593 / **0.007** | 0.775 / 0.480 | 0.009 / **0.032** | 0.242 / 0.333 | N/A | 2 of 10 | 2 of 10 |
| fhs-zero | 0.186 / 0.405 | 0.750 / 0.382 | 0.660 / 0.893 | 0.404 / 0.701 | 0.612 / 0.711 | 0.284 / 0.157 | 0.416 / 0.074 | 0.252 / 0.480 | 0.009 / **0.032** | 0.204 / 0.361 | 0.747 / 0.550 | 1 of 11 | 1 of 11 |
| bootstrap-zero | 0.027 / **0.031** | 0.006 / **0.012** | 0.475 / 0.608 | 0.226 / 0.420 | 0.361 / 0.189 | 0.008 / **0.018** | 0.051 / **0.020** | 0.023 / 0.061 | 0.002 / **<0.001** | 0.081 / 0.063 | <0.001 / **0.002** | 6 of 11 | 6 of 11 |
| block_bootstrap-zero | 0.046 / 0.079 | 0.002 / **0.009** | 0.284 / 0.358 | 0.373 / 0.667 | 0.537 / 0.766 | 0.009 / **0.019** | 0.180 / 0.300 | 0.202 / 0.359 | 0.004 / **0.010** | 0.085 / 0.199 | 0.012 / **0.040** | 5 of 11 | 4 of 11 |

**h = 20 days** (non-overlapping origins: 308, 325, 563)

| model | NVDA | AMD | SMH | INTC | QCOM | MU | TXN | JPM | KO | XOM | SPY | ind rejects | cc rejects |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gbm-zero | 0.411 / 0.376 | 0.014 / **0.027** | 0.218 / 0.091 | 0.857 / 0.966 | 0.379 / 0.249 | 0.227 / 0.458 | 0.425 / 0.169 | 0.297 / 0.403 | 0.297 / 0.403 | 0.536 / 0.573 | 0.039 / 0.118 | 2 of 11 | 1 of 11 |
| gbm_t-zero | 0.492 / 0.548 | 0.014 / **0.027** | 0.218 / 0.091 | 0.952 / 0.907 | 0.337 / 0.332 | 0.170 / 0.383 | 0.473 / 0.103 | 0.297 / 0.403 | 0.297 / 0.403 | 0.625 / 0.747 | 0.078 / 0.193 | 1 of 11 | 1 of 11 |
| jump-zero | 0.492 / 0.548 | 0.046 / 0.089 | 0.218 / 0.091 | 0.670 / 0.867 | 0.379 / 0.249 | 0.337 / 0.332 | 0.473 / 0.103 | 0.379 / 0.249 | 0.337 / 0.332 | 0.536 / 0.573 | 0.039 / 0.118 | 2 of 11 | 0 of 11 |
| garch-zero | 0.248 / 0.504 | 0.890 / 0.759 | 0.355 / 0.314 | 0.954 / 0.791 | 0.337 / 0.332 | 0.297 / 0.403 | 0.379 / 0.249 | 0.227 / 0.458 | 0.811 / 0.970 | 0.536 / 0.573 | 0.379 / 0.538 | 0 of 11 | 0 of 11 |
| garch_earn-zero | 0.317 / 0.420 | 0.748 / 0.892 | 0.355 / 0.314 | 0.952 / 0.907 | 0.337 / 0.332 | 0.297 / 0.403 | 0.425 / 0.169 | 0.261 / 0.447 | 0.717 / 0.889 | 0.452 / 0.397 | N/A | 0 of 10 | 0 of 10 |
| fhs-zero | 0.195 / 0.431 | 0.819 / 0.841 | 0.395 / 0.455 | 0.952 / 0.907 | 0.261 / 0.447 | 0.297 / 0.403 | 0.337 / 0.332 | 0.227 / 0.458 | 0.906 / 0.975 | 0.536 / 0.573 | 0.717 / 0.889 | 0 of 11 | 0 of 11 |
| bootstrap-zero | 0.492 / 0.548 | 0.014 / **0.027** | 0.218 / 0.091 | 0.670 / 0.867 | 0.297 / 0.403 | 0.261 / 0.447 | 0.425 / 0.169 | 0.297 / 0.403 | 0.337 / 0.332 | 0.536 / 0.573 | 0.056 / 0.158 | 1 of 11 | 1 of 11 |
| block_bootstrap-zero | 0.579 / 0.722 | 0.026 / **0.029** | 0.283 / 0.181 | 0.763 / 0.954 | 0.717 / 0.889 | 0.197 / 0.434 | 0.452 / 0.397 | 0.227 / 0.458 | 0.297 / 0.403 | 0.811 / 0.970 | 0.043 / 0.065 | 2 of 11 | 1 of 11 |

**h = 60 days** (non-overlapping origins: 102, 108, 187)

| model | NVDA | AMD | SMH | INTC | QCOM | MU | TXN | JPM | KO | XOM | SPY | ind rejects | cc rejects |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gbm-zero | 0.313 / 0.581 | 0.396 / 0.627 | 0.776 / 0.268 | 0.052 / 0.078 | 0.677 / 0.472 | 0.200 / 0.433 | 0.016 / **0.013** | 0.677 / 0.472 | 0.677 / 0.472 | 0.891 / 0.060 | 0.577 / 0.695 | 1 of 11 | 1 of 11 |
| gbm_t-zero | 0.313 / 0.581 | 0.339 / 0.628 | 0.888 / 0.077 | 0.052 / 0.078 | 0.677 / 0.472 | 0.200 / 0.433 | 0.016 / **0.013** | 0.677 / 0.472 | 0.677 / 0.472 | 0.891 / 0.060 | 0.577 / 0.695 | 1 of 11 | 1 of 11 |
| jump-zero | 0.484 / 0.770 | 0.396 / 0.627 | 0.776 / 0.268 | 0.052 / 0.078 | 0.677 / 0.472 | 0.113 / 0.231 | 0.016 / **0.013** | 0.677 / 0.472 | 0.677 / 0.472 | 0.891 / 0.060 | 0.577 / 0.695 | 1 of 11 | 1 of 11 |
| garch-zero | 0.322 / 0.487 | 0.434 / 0.731 | 0.888 / 0.077 | 0.052 / 0.078 | 0.577 / 0.695 | 0.200 / 0.433 | 0.052 / 0.078 | 0.783 / 0.222 | 0.783 / 0.222 | 0.677 / 0.472 | 0.677 / 0.472 | 0 of 11 | 0 of 11 |
| garch_earn-zero | 0.322 / 0.487 | 0.243 / 0.360 | 0.888 / 0.077 | 0.052 / 0.078 | 0.577 / 0.695 | 0.052 / 0.078 | 0.052 / 0.078 | 0.783 / 0.222 | 0.783 / 0.222 | 0.677 / 0.472 | N/A | 0 of 10 | 0 of 10 |
| fhs-zero | 0.322 / 0.487 | 0.434 / 0.731 | 0.888 / 0.077 | 0.052 / 0.078 | 0.577 / 0.695 | 0.200 / 0.433 | 0.052 / 0.078 | 0.783 / 0.222 | 0.783 / 0.222 | 0.677 / 0.472 | 0.783 / 0.222 | 0 of 11 | 0 of 11 |
| bootstrap-zero | 0.484 / 0.770 | 0.339 / 0.628 | 0.776 / 0.268 | 0.052 / 0.078 | 0.677 / 0.472 | 0.200 / 0.433 | 0.016 / **0.013** | 0.677 / 0.472 | 0.677 / 0.472 | 0.891 / 0.060 | 0.577 / 0.695 | 1 of 11 | 1 of 11 |
| block_bootstrap-zero | 0.200 / 0.433 | 0.286 / 0.553 | 0.776 / 0.268 | 0.113 / 0.231 | 0.677 / 0.472 | 0.200 / 0.433 | 0.016 / **0.013** | 0.677 / 0.472 | 0.783 / 0.222 | 0.783 / 0.222 | 0.577 / 0.695 | 1 of 11 | 1 of 11 |

Back-to-back breaches summed over the 11 tickers, against the number expected if breaches were
independent at each ticker's own rate (Σ (n_ind − 1) · rate²):

| model | 5d observed / expected | 20d observed / expected | 60d observed / expected ⚠ |
|---|---:|---:|---:|
| gbm-zero | 69 / 30.1 (2.3×) | 13 / 7.3 (1.8×) | 4 / 1.5 |
| gbm_t-zero | 78 / 35.0 (2.2×) | 13 / 8.0 (1.6×) | 4 / 1.5 |
| jump-zero | 75 / 32.3 (2.3×) | 12 / 6.6 (1.8×) | 3 / 1.3 |
| bootstrap-zero | 71 / 30.8 (2.3×) | 13 / 7.3 (1.8×) | 3 / 1.5 |
| block_bootstrap-zero | 74 / 36.1 (2.1×) | 16 / 9.3 (1.7×) | 4 / 1.6 |
| garch-zero | 46 / 36.5 (1.3×) | 10 / 8.6 (1.2×) | 4 / 1.7 |
| fhs-zero | 46 / 34.8 (1.3×) | 9 / 8.3 (1.1×) | 4 / 1.6 |
| garch_earn-zero (10 tickers) | 39 / 27.6 (1.4×) | 6 / 6.5 (0.9×) | 4 / 1.3 |

**What it shows:**
1. **At 5 days, constant-volatility models get the rate right but the timing wrong.** GBM, GBM-t,
   jump, and both bootstraps fail Kupiec on only 0–3 of 11 tickers. They fail independence on 5–6
   of 11, with about 2.3× as many back-to-back breaches as independence implies. After one bad
   week another is likely, and these models don't react. This holds on the holdout as well as the
   development tickers (MU, TXN, KO and SPY reject for GBM).
2. **GARCH-type models pass.** garch and fhs reject independence on 1 of 11 tickers (KO, which every
   model fails) and have 1.3× the independent count. garch_earn rejects independence on 2 of 10
   (KO, and NVDA marginally at p = 0.046) and conditional coverage on 2 (KO and TXN). Volatility clustering is what removes the breach clustering. It is the
   strongest evidence so far for GARCH that does not rest on CRPS.
3. **At 20 and 60 days the tests have little power.** With 308–563 and 102–187 non-overlapping
   forecasts there are only 6–16 and 3–4 back-to-back breaches in total. Rejections are rare for
   every model (0–2 of 11), and the 60-day ratios rest on a handful of events (⚠).
4. **The 60-day VaR is conservative.** Over all 11 tickers it is breached about 3% of the time on
   non-overlapping origins, against 5%. That matches the holdout finding that 60-day bands are not
   too narrow outside NVDA, AMD and SMH.

## 60-day bands (Stage 3)

The main study found every model's 60-day bands too narrow on NVDA, AMD and SMH (GARCH-t,
zero drift: cov90 0.857). The holdout (Stage 1) did *not* show it (0.912). Everything in this
section up to "Holdout check" was developed on NVDA, AMD and SMH only.

### Diagnosis (NVDA, AMD, SMH; GARCH-t and GBM, zero drift; non-overlapping 60-day origins)

Each origin was re-simulated with the backtest's own seeds, and the realized 60-day log return
and realized variance (sum of squared daily log returns) were compared with the model's
simulated distribution of both.

| check | NVDA (n=108) | AMD (n=187) | SMH (n=102) | reading |
|---|---:|---:|---:|---|
| outcomes above the 95th percentile (target 0.05) | 0.120 | 0.086 | 0.029 | misses are mostly on the upside |
| outcomes below the 5th percentile (target 0.05) | 0.065 | 0.048 | 0.010 | |
| mean standardized error (log return − median) / sd | +0.43 | +0.19 | +0.31 | the outcome sits 0.2–0.4 sd above the median |
| sd of standardized error | 1.21 | 1.11 | 0.86 | the width is right on average (SMH too wide) |
| mean log(realized variance / predicted) | −0.14 | −0.12 | −0.09 | GARCH over-predicts the variance *level* slightly |
| sd of log(realized / predicted variance): realized vs model | 0.64 vs 0.48 | 0.56 vs 0.44 | 0.60 vs 0.43 | **future variance is more uncertain than GARCH thinks** |
| realized variance outside the model's own 5–95% range (target 0.10) | 0.24 | 0.22 | 0.28 | |
| kurtosis of return / √(realized variance) | −0.49 | −0.33 | −0.16 | no fat tails once volatility is known |
| GARCH refit on 10 block-bootstrap resamples: sd of mixture / sd of point fit | 1.085 | 1.035 | 1.090 | parameter uncertainty adds 3–9% to the sd |

What I find:
1. **The biggest part is direction, not width.** On NVDA and AMD the outcomes beat the zero-drift
   median by 0.2–0.4 sd on average, and upside misses are about twice the downside ones. These
   three tickers rose enormously over the sample. Fixing that would need a drift forecast, which
   the project has already rejected as noise (and would be tuning to hindsight). So it is left alone.
2. **Vol-of-vol is the width problem.** GARCH's future variance is too predictable: realized
   60-day variance falls outside the model's 90% range 22–28% of the time. A GARCH(1,1)'s
   long-run level is a single number estimated from 500 days, and regimes shift more than that.
3. **Tails are not the problem.** Returns divided by their realized volatility are thinner-tailed
   than normal. The fat 60-day tails come from mixing over volatility levels, which point 2 covers.
4. **Parameter uncertainty is real but small:** +3.5% to +9% on the 60-day sd.

### Candidates (new models; existing models unchanged)

- **(a) `garch_pu` — parameter uncertainty.** The paths are split into 10 batches. Each batch
  re-estimates GARCH on a stationary block-bootstrap resample of the fit window (mean block 8
  days), puts the refit on the real window's current volatility, and simulates. This was the
  suggested fix. The diagnosis says it can only add a few percent of width.
- **(b) `garch_vov` — uncertain long-run volatility (diagnosis 2).** Each path gets its own long-run
  level, ω_k = ω · exp(vov·ξ − vov²/2) with ξ ~ N(0,1), so the mean ω is unchanged. Today's
  volatility is known, so day 1 is untouched, and the effect grows with the horizon. vov is the
  only setting, and two values were tried on the development tickers: 0.5 and 1.0. The diagnosis's
  variance gap (√(0.6² − 0.45²) ≈ 0.4 in log variance, with the long-run level weighing about 0.4
  at 60 days) points to about 1.0.

### Rules fixed before the holdout check

- **Choice (development tickers only):** the candidate with the lowest ticker-averaged mean 60-day
  CRPS against garch-zero, provided it is not significantly worse (DM p < 0.05) at 5 or 20 days
  on any development ticker. Exactly one candidate goes to the holdout, once.
- **Default change (holdout):** `forecast`'s default (garch, zero drift) changes only if, on the 8
  holdout tickers, the chosen variant's mean 60-day CRPS against garch-zero is negative, it is
  significantly better (DM p < 0.05) on at least 5 of 8 tickers, and it is significantly worse
  at 5 or 20 days on none. Otherwise it stays an optional model.

### Development results (NVDA, AMD, SMH; zero drift, window 500, shared draws)

**h = 5 days: CRPS vs garch-zero**

| model | NVDA | AMD | SMH | mean | better / worse (p<0.05) |
|---|---:|---:|---:|---:|---|
| garch_pu-zero | +0.23% (p=0.231) | +0.18% (p=0.209) | +0.45% (p=0.069) | +0.28% | 0 / 0 of 3 |
| garch_vov0.5-zero | +0.01% (p=0.040) | +0.00% (p=0.781) | +0.01% (p=0.024) | +0.01% | 0 / 2 of 3 |
| garch_vov1.0-zero | +0.05% (p=0.012) | +0.05% (p=0.185) | +0.02% (p=0.013) | +0.04% | 0 / 2 of 3 |

**h = 20 days: CRPS vs garch-zero**

| model | NVDA | AMD | SMH | mean | better / worse (p<0.05) |
|---|---:|---:|---:|---:|---|
| garch_pu-zero | -0.19% (p=0.602) | +0.11% (p=0.597) | +0.45% (p=0.228) | +0.12% | 0 / 0 of 3 |
| garch_vov0.5-zero | +0.03% (p=0.124) | +0.03% (p=0.385) | +0.01% (p=0.535) | +0.02% | 0 / 0 of 3 |
| garch_vov1.0-zero | +0.13% (p=0.052) | +0.25% (p=0.029) | +0.05% (p=0.455) | +0.14% | 0 / 1 of 3 |

**h = 60 days: CRPS vs garch-zero**

| model | NVDA | AMD | SMH | mean | better / worse (p<0.05) |
|---|---:|---:|---:|---:|---|
| garch_pu-zero | -0.45% (p=0.499) | +0.25% (p=0.289) | +0.52% (p=0.392) | +0.10% | 0 / 0 of 3 |
| garch_vov0.5-zero | +0.02% (p=0.757) | +0.05% (p=0.424) | -0.02% (p=0.730) | +0.02% | 0 / 0 of 3 |
| garch_vov1.0-zero | +0.16% (p=0.432) | +0.43% (p=0.081) | +0.02% (p=0.896) | +0.21% | 0 / 0 of 3 |

**Calibration (mean over tickers)**

| model | h | cov50 | cov90 | VaR95 | pit_sd | Kupiec rejects | Christoffersen cc rejects |
|---|---:|---:|---:|---:|---:|---:|---:|
| garch-zero | 5 | 0.488 | 0.894 | 0.050 | 0.290 | 0 of 3 | 0 of 3 |
| garch_pu-zero | 5 | 0.501 | 0.905 | 0.045 | 0.286 | 0 of 3 | 1 of 3 |
| garch_vov0.5-zero | 5 | 0.486 | 0.894 | 0.050 | 0.290 | 0 of 3 | 0 of 3 |
| garch_vov1.0-zero | 5 | 0.481 | 0.892 | 0.051 | 0.292 | 0 of 3 | 0 of 3 |
| garch-zero | 20 | 0.479 | 0.882 | 0.045 | 0.289 | 0 of 3 | 0 of 3 |
| garch_pu-zero | 20 | 0.494 | 0.895 | 0.043 | 0.283 | 0 of 3 | 0 of 3 |
| garch_vov0.5-zero | 20 | 0.472 | 0.882 | 0.045 | 0.291 | 0 of 3 | 0 of 3 |
| garch_vov1.0-zero | 20 | 0.459 | 0.877 | 0.047 | 0.295 | 0 of 3 | 0 of 3 |
| garch-zero | 60 | 0.434 | 0.857 | 0.045 | 0.291 | 1 of 3 | 0 of 3 |
| garch_pu-zero | 60 | 0.458 | 0.878 | 0.040 | 0.283 | 1 of 3 | 0 of 3 |
| garch_vov0.5-zero | 60 | 0.424 | 0.856 | 0.045 | 0.293 | 1 of 3 | 0 of 3 |
| garch_vov1.0-zero | 60 | 0.396 | 0.846 | 0.045 | 0.301 | 1 of 3 | 0 of 3 |

**60-day misses (all origins): share above p95 / below p5**

- garch-zero: NVDA 0.129/0.049; AMD 0.111/0.059; SMH 0.052/0.028
- garch_pu-zero: NVDA 0.109/0.034; AMD 0.104/0.059; SMH 0.034/0.027
- garch_vov0.5-zero: NVDA 0.132/0.047; AMD 0.114/0.058; SMH 0.052/0.029
- garch_vov1.0-zero: NVDA 0.143/0.047; AMD 0.128/0.059; SMH 0.057/0.029

**Choice: `garch_pu`.** By the rule above:
- **vov = 0.5 is out.** It is significantly worse at 5 days on NVDA and SMH. The differences are
  only +0.01%, but common random numbers make them detectable.
- **vov = 1.0 is out.** It is significantly worse at 5 days on NVDA and SMH, and at 20 days on AMD.
- **garch_pu is the only eligible candidate.** It was chosen by elimination, not because it won.
  Its mean 60-day CRPS is +0.10% (not significant on any ticker). What it improves is calibration:
  60-day cov90 0.857 → 0.878, cov50 0.434 → 0.458, VaR breaches 4.5% → 4.0%, and fewer upside
  misses (NVDA 12.9% → 10.9% above the 95th percentile).

**Why `garch_vov` made things worse.** A mean-preserving lognormal spread of the long-run level
lowers the *typical* path's level (the median ω is exp(−vov²/2) = 0.61 × ω at vov = 1.0) and
lengthens the far tail. So the 90% band gets *narrower* (cov90 0.857 → 0.846) while more mass sits
beyond it. Centring it higher instead would contradict diagnosis row 5 (GARCH already
over-predicts the variance level), so it was not pursued.

### Holdout check (run once: `garch_pu` on the 8 holdout tickers)

The same settings as Stage 1. The garch-zero baseline reproduces the Stage 1 run exactly.

**h = 5 days: CRPS vs garch-zero**

| model | INTC | QCOM | MU | TXN | JPM | KO | XOM | SPY | mean | better / worse (p<0.05) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| garch_pu-zero | +0.21% (p=0.266) | +0.30% (p=0.152) | +0.65% (p=0.006) | +0.27% (p=0.160) | +1.13% (p<0.001) | +0.41% (p=0.154) | +0.11% (p=0.728) | +0.77% (p=0.003) | +0.48% | 0 / 3 of 8 |

**h = 20 days: CRPS vs garch-zero**

| model | INTC | QCOM | MU | TXN | JPM | KO | XOM | SPY | mean | better / worse (p<0.05) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| garch_pu-zero | +0.04% (p=0.897) | +0.25% (p=0.462) | +0.78% (p=0.059) | +0.51% (p=0.100) | +1.67% (p=0.002) | +0.09% (p=0.840) | +0.34% (p=0.401) | +1.12% (p=0.006) | +0.60% | 0 / 2 of 8 |

**h = 60 days: CRPS vs garch-zero**

| model | INTC | QCOM | MU | TXN | JPM | KO | XOM | SPY | mean | better / worse (p<0.05) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| garch_pu-zero | -0.20% (p=0.685) | +0.26% (p=0.592) | +0.38% (p=0.581) | +0.72% (p=0.148) | +2.79% (p=0.023) | +0.71% (p=0.306) | +0.68% (p=0.185) | +1.34% (p=0.028) | +0.84% | 0 / 2 of 8 |

**Calibration (mean over tickers)**

| model | h | cov50 | cov90 | VaR95 | pit_sd | Kupiec rejects | Christoffersen cc rejects |
|---|---:|---:|---:|---:|---:|---:|---:|
| garch-zero | 5 | 0.505 | 0.900 | 0.049 | 0.286 | 0 of 8 | 1 of 8 |
| garch_pu-zero | 5 | 0.521 | 0.910 | 0.045 | 0.281 | 1 of 8 | 1 of 8 |
| garch-zero | 20 | 0.496 | 0.911 | 0.042 | 0.281 | 0 of 8 | 0 of 8 |
| garch_pu-zero | 20 | 0.524 | 0.923 | 0.037 | 0.273 | 1 of 8 | 0 of 8 |
| garch-zero | 60 | 0.489 | 0.912 | 0.032 | 0.274 | 0 of 8 | 0 of 8 |
| garch_pu-zero | 60 | 0.520 | 0.926 | 0.029 | 0.264 | 1 of 8 | 1 of 8 |

**60-day misses (all origins): share above p95 / below p5**

- garch-zero: INTC 0.064/0.045; QCOM 0.065/0.027; MU 0.078/0.041; TXN 0.042/0.029; JPM 0.060/0.027; KO 0.060/0.029; XOM 0.057/0.028; SPY 0.021/0.030
- garch_pu-zero: INTC 0.053/0.040; QCOM 0.043/0.024; MU 0.060/0.047; TXN 0.039/0.023; JPM 0.048/0.021; KO 0.056/0.029; XOM 0.040/0.019; SPY 0.019/0.028

**Verdict: no default change.** On the holdout `garch_pu` is worse than plain GARCH at every
horizon (mean CRPS +0.48%, +0.60% and +0.84% at 5/20/60 days). It is significantly worse on
3, 2 and 2 of 8 tickers and significantly better on none, so it fails every part of the rule.
The reason is the one Stage 1 already showed: outside NVDA, AMD and SMH the 60-day bands are
not too narrow, so extra width costs sharpness (holdout 60-day cov90 0.912 → 0.926, VaR breaches
3.2% → 2.9%). `garch_pu` and `garch_vov` stay as optional models (`--model garch_pu`,
`--model garch_vov`) and are not recommended.

**Conclusion on the 60-day bands:** the under-coverage in the main study was mostly NVDA, AMD and
SMH beating a zero-drift median during an exceptional run. It is a hindsight effect of the ticker
choice, not a width problem a variance model should fix. The vol-of-vol gap is real, but closing
it by widening every forecast does not pay under a proper scoring rule.

## Earnings weeks with empirical jumps (Stage 4)

`garch_earn` adds a normal jump on earnings days, with its size estimated from the about 8
reports inside the 500-day window. AMD's 5-day VaR in earnings weeks was still breached 10.2% of
the time. Stage 4 tries the ticker's own past earnings-day moves instead.

**`garch_earn_emp`:** the volatility model is GARCH-t. On a simulated earnings reaction day the
price move is **drawn from the ticker's past earnings-day moves**: every reaction day on or before
the origin with 60 days of history before it (about 4–100 events, not about 8). That day's GARCH
shock still drives the variance recursion, so one earnings move does not inflate later volatility
(the same as garch_earn). Two flavours:
- `raw`: the past move e_E = r_E − (mean of the 60 days before) as it was.
- `vol`: e_E divided by the sd of the 60 days before it, times the path's GARCH volatility that
  day, so a move from a calm era is scaled to today's regime.

With zero drift the day's constant makes E[exp(move)] = 1 under the empirical draws. With fewer
than 4 usable past events the model falls back to garch_earn. Only dates on or before the origin
are read from the full history. A test rewrites every return after the origin and asserts that
the fitted events and the simulated paths are unchanged.

**Flavour rule (fixed before running, NVDA and AMD only):** the flavour whose 5-day earnings-week
VaR breach rate is closest to 5% on average, provided its overall 5-day CRPS is not significantly
worse than garch_earn's on either ticker.

### Development results (NVDA, AMD)

**h = 5 days, windows with an earnings day** (cov90 target 0.90, VaR95 target 0.05)

| ticker | n_ind | cov90 garch | cov90 garch_earn | cov90 garch_earn_emp_raw | cov90 garch_earn_emp_vol | VaR95 garch | VaR95 garch_earn | VaR95 garch_earn_emp_raw | VaR95 garch_earn_emp_vol |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NVDA | 96 ⚠ | 0.667 | 0.896 | 0.948 | 0.938 | 0.125 | 0.042 | 0.021 | 0.010 |
| AMD | 98 ⚠ | 0.653 | 0.847 | 0.816 | 0.857 | 0.194 | 0.102 | 0.122 | 0.112 |
| **mean** | | **0.660** | **0.871** | **0.882** | **0.897** | **0.159** | **0.072** | **0.072** | **0.061** |

Windows without earnings (mean): garch-zero: cov90 0.910, VaR 0.040; garch_earn-zero: cov90 0.910, VaR 0.040; garch_earn_emp_raw-zero: cov90 0.910, VaR 0.040; garch_earn_emp_vol-zero: cov90 0.910, VaR 0.040

**h = 20 days, windows with an earnings day** (cov90 target 0.90, VaR95 target 0.05)

| ticker | n_ind | cov90 garch | cov90 garch_earn | cov90 garch_earn_emp_raw | cov90 garch_earn_emp_vol | VaR95 garch | VaR95 garch_earn | VaR95 garch_earn_emp_raw | VaR95 garch_earn_emp_vol |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| NVDA | 96 ⚠ | 0.804 | 0.877 | 0.924 | 0.898 | 0.047 | 0.024 | 0.013 | 0.018 |
| AMD | 98 ⚠ | 0.811 | 0.883 | 0.890 | 0.885 | 0.077 | 0.048 | 0.048 | 0.051 |
| **mean** | | **0.807** | **0.880** | **0.907** | **0.892** | **0.062** | **0.036** | **0.031** | **0.035** |

Windows without earnings (mean): garch-zero: cov90 0.894, VaR 0.042; garch_earn-zero: cov90 0.894, VaR 0.042; garch_earn_emp_raw-zero: cov90 0.894, VaR 0.042; garch_earn_emp_vol-zero: cov90 0.894, VaR 0.042

**CRPS vs garch_earn-zero, all windows**

| model | h | NVDA | AMD |
|---|---:|---:|---:|
| garch-zero | 5 | +0.38% (p=0.204) | +0.64% (p<0.001) |
| garch-zero | 20 | +0.02% (p=0.954) | +0.15% (p=0.251) |
| garch-zero | 60 | -0.25% (p=0.456) | -0.19% (p=0.137) |
| garch_earn_emp_raw-zero | 5 | +0.08% (p=0.617) | +0.17% (p=0.035) |
| garch_earn_emp_raw-zero | 20 | +0.02% (p=0.919) | +0.07% (p=0.277) |
| garch_earn_emp_raw-zero | 60 | -0.25% (p=0.250) | -0.06% (p=0.415) |
| garch_earn_emp_vol-zero | 5 | -0.02% (p=0.924) | +0.09% (p=0.227) |
| garch_earn_emp_vol-zero | 20 | +0.07% (p=0.734) | +0.12% (p=0.048) |
| garch_earn_emp_vol-zero | 60 | +0.08% (p=0.728) | +0.14% (p=0.036) |

**CRPS vs garch_earn-zero, earnings windows only**

| model | h | NVDA | AMD |
|---|---:|---:|---:|
| garch-zero | 5 | +3.20% (p=0.182) | +8.52% (p=0.001) |
| garch-zero | 20 | +0.05% (p=0.952) | +0.79% (p=0.205) |
| garch-zero | 60 | -0.31% (p=0.454) | -0.38% (p=0.133) |
| garch_earn_emp_raw-zero | 5 | +0.71% (p=0.679) | +2.32% (p=0.038) |
| garch_earn_emp_raw-zero | 20 | +0.06% (p=0.930) | +0.36% (p=0.237) |
| garch_earn_emp_raw-zero | 60 | -0.30% (p=0.251) | -0.11% (p=0.413) |
| garch_earn_emp_vol-zero | 5 | -0.16% (p=0.926) | +1.26% (p=0.267) |
| garch_earn_emp_vol-zero | 20 | +0.21% (p=0.773) | +0.63% (p=0.049) |
| garch_earn_emp_vol-zero | 60 | +0.10% (p=0.729) | +0.28% (p=0.033) |

**Choice: `vol`.** Its mean earnings-week VaR breach rate is 6.1% (raw 7.2%), and it is not
significantly worse than garch_earn at 5 days (NVDA p = 0.92, AMD p = 0.23). raw is significantly
worse at 5 days on AMD (p = 0.035).

**But it does not fix AMD.** The average hides a split:
- On NVDA the empirical moves over-correct: 1.0% VaR breaches and cov90 0.938 in earnings weeks
  (too wide).
- On AMD, the case this stage was meant to fix, breaches are 11.2%, slightly *worse* than
  garch_earn's 10.2%.

AMD's past earnings moves, rescaled by the volatility before each one, are not large enough
relative to its current volatility. Its worst earnings weeks are bigger than its own history
suggests. Windows without earnings are unchanged by construction (identical to garch).

### Holdout check (run once: `garch_earn_emp`, vol flavour, on the 7 holdout tickers with earnings dates)

The same settings as Stage 1. SPY has no earnings dates and is not included.

**h = 5 days, windows with an earnings day** (cov90 target 0.90, VaR95 target 0.05)

| ticker | n_ind | cov90 garch | cov90 garch_earn | cov90 garch_earn_emp | VaR95 garch | VaR95 garch_earn | VaR95 garch_earn_emp |
|---|---:|---:|---:|---:|---:|---:|---:|
| INTC | 97 ⚠ | 0.680 | 0.856 | 0.845 | 0.206 | 0.072 | 0.093 |
| QCOM | 98 ⚠ | 0.633 | 0.806 | 0.827 | 0.173 | 0.102 | 0.092 |
| MU | 98 ⚠ | 0.724 | 0.867 | 0.878 | 0.133 | 0.071 | 0.051 |
| TXN | 98 ⚠ | 0.714 | 0.888 | 0.888 | 0.143 | 0.051 | 0.020 |
| JPM | 98 ⚠ | 0.745 | 0.847 | 0.847 | 0.102 | 0.061 | 0.071 |
| KO | 98 ⚠ | 0.745 | 0.878 | 0.898 | 0.112 | 0.061 | 0.051 |
| XOM | 98 ⚠ | 0.745 | 0.867 | 0.857 | 0.153 | 0.102 | 0.102 |
| **mean** | | **0.712** | **0.858** | **0.863** | **0.146** | **0.074** | **0.069** |

Windows without earnings (mean): garch-zero: cov90 0.911, VaR 0.042; garch_earn-zero: cov90 0.911, VaR 0.042; garch_earn_emp-zero: cov90 0.911, VaR 0.042

**h = 20 days, windows with an earnings day** (cov90 target 0.90, VaR95 target 0.05)

| ticker | n_ind | cov90 garch | cov90 garch_earn | cov90 garch_earn_emp | VaR95 garch | VaR95 garch_earn | VaR95 garch_earn_emp |
|---|---:|---:|---:|---:|---:|---:|---:|
| INTC | 97 ⚠ | 0.812 | 0.861 | 0.863 | 0.093 | 0.077 | 0.070 |
| QCOM | 98 ⚠ | 0.824 | 0.883 | 0.880 | 0.071 | 0.054 | 0.046 |
| MU | 98 ⚠ | 0.885 | 0.911 | 0.898 | 0.054 | 0.051 | 0.051 |
| TXN | 98 ⚠ | 0.872 | 0.911 | 0.911 | 0.048 | 0.028 | 0.028 |
| JPM | 98 ⚠ | 0.875 | 0.901 | 0.890 | 0.043 | 0.033 | 0.036 |
| KO | 98 ⚠ | 0.862 | 0.878 | 0.885 | 0.056 | 0.048 | 0.043 |
| XOM | 98 ⚠ | 0.883 | 0.898 | 0.893 | 0.061 | 0.054 | 0.056 |
| **mean** | | **0.859** | **0.892** | **0.889** | **0.061** | **0.049** | **0.047** |

Windows without earnings (mean): garch-zero: cov90 0.929, VaR 0.031; garch_earn-zero: cov90 0.929, VaR 0.031; garch_earn_emp-zero: cov90 0.929, VaR 0.031

**CRPS vs garch_earn-zero, all windows**

| model | h | INTC | QCOM | MU | TXN | JPM | KO | XOM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| garch-zero | 5 | +1.01% (p<0.001) | +0.67% (p=0.004) | +0.27% (p=0.048) | +0.29% (p=0.191) | +0.16% (p=0.064) | +0.08% (p=0.702) | +0.10% (p=0.301) |
| garch-zero | 20 | +0.40% (p=0.120) | +0.27% (p=0.267) | -0.21% (p=0.090) | -0.13% (p=0.526) | +0.05% (p=0.391) | -0.25% (p=0.228) | -0.05% (p=0.481) |
| garch-zero | 60 | -0.14% (p=0.588) | -0.23% (p=0.243) | -0.07% (p=0.570) | -0.49% (p=0.050) | -0.02% (p=0.705) | -0.35% (p=0.136) | -0.14% (p=0.092) |
| garch_earn_emp-zero | 5 | +0.08% (p=0.570) | +0.04% (p=0.828) | +0.10% (p=0.223) | +0.01% (p=0.912) | +0.11% (p=0.182) | -0.13% (p=0.360) | -0.01% (p=0.929) |
| garch_earn_emp-zero | 20 | +0.05% (p=0.778) | +0.02% (p=0.909) | -0.01% (p=0.914) | -0.10% (p=0.403) | +0.19% (p=0.003) | -0.23% (p=0.143) | +0.01% (p=0.913) |
| garch_earn_emp-zero | 60 | +0.22% (p=0.041) | +0.10% (p=0.417) | +0.18% (p=0.069) | +0.01% (p=0.946) | +0.17% (p=0.013) | -0.03% (p=0.865) | +0.01% (p=0.798) |

**CRPS vs garch_earn-zero, earnings windows only**

| model | h | INTC | QCOM | MU | TXN | JPM | KO | XOM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| garch-zero | 5 | +7.27% (p=0.003) | +5.25% (p=0.001) | +2.51% (p=0.030) | +2.45% (p=0.185) | +1.69% (p=0.042) | +0.69% (p=0.665) | +1.01% (p=0.443) |
| garch-zero | 20 | +1.11% (p=0.113) | +0.79% (p=0.225) | -0.67% (p=0.097) | -0.37% (p=0.549) | +0.17% (p=0.419) | -0.74% (p=0.194) | -0.17% (p=0.522) |
| garch-zero | 60 | -0.16% (p=0.587) | -0.26% (p=0.243) | -0.08% (p=0.567) | -0.56% (p=0.050) | -0.02% (p=0.703) | -0.40% (p=0.133) | -0.16% (p=0.092) |
| garch_earn_emp-zero | 5 | +0.60% (p=0.621) | +0.28% (p=0.811) | +0.94% (p=0.265) | +0.10% (p=0.919) | +1.15% (p=0.117) | -1.15% (p=0.318) | -0.05% (p=0.945) |
| garch_earn_emp-zero | 20 | +0.13% (p=0.775) | +0.05% (p=0.910) | -0.03% (p=0.924) | -0.29% (p=0.401) | +0.63% (p=0.009) | -0.70% (p=0.099) | +0.02% (p=0.917) |
| garch_earn_emp-zero | 60 | +0.25% (p=0.038) | +0.11% (p=0.419) | +0.20% (p=0.069) | +0.01% (p=0.946) | +0.18% (p=0.013) | -0.03% (p=0.863) | +0.01% (p=0.797) |

**Verdict: no improvement over garch_earn, so it stays an optional model.**
- **Earnings weeks, 5 days:** cov90 0.858 → 0.863 and VaR breaches 7.4% → 6.9% on average. That
  is within noise, and per ticker it splits both ways: better on QCOM, MU, KO and TXN (TXN now too
  conservative at 2.0%), worse on INTC (7.2% → 9.3%) and JPM.
- **CRPS:** no 5-day difference on any ticker (all p > 0.18). It is slightly but significantly
  worse at 20 or 60 days on INTC and JPM (+0.2%). *After adjustment only JPM at 20 days
  survives.*

**What Stage 4 shows about earnings risk.** Both approaches take the earnings-week 90% band from
about 0.71 to about 0.86 and roughly halve VaR breaches. Neither gets the 95% VaR breach rate down
to 5%: it is about 7% on the holdout, 10–11% on AMD. Drawing from 25 years of a ticker's own
reports instead of about 8 does not close the gap. The remaining shortfall is not about estimating
the jump size better; earnings-week tails are fatter than any single ticker's past says. Every
earnings subgroup rests on 96–98 independent windows (⚠), so a 7% breach rate is about 7 breaches
out of 98.

## Multiple-testing adjustment

The study and the stages above print hundreds of Diebold-Mariano p-values, none of them adjusted.
Here they are adjusted, recomputed from the saved records by `mcf multitest` (outputs in
`outputs/multitest/`; `dm_tests.csv` has every test with raw, Holm and BH p-values).

- **Holm (family-wise error rate)** within each headline family. Each family is every zero-drift
  model against GBM with zero drift, per ticker and per horizon:
  - development: 7 models × 3 tickers × 3 horizons = **63 tests**;
  - holdout: 7 × 8 × 3, minus SPY's three N/A garch_earn rows = **165 tests**.
- **Benjamini-Hochberg (false discovery rate)** across **all 822 distinct DM tests reported in
  this file**: both headline families, the main study against gbm-historical, the window
  comparisons, garch_earn vs garch, and the Stage 3 and Stage 4 comparisons (including the
  earnings-window subsets). A comparison that appears in two tables is counted once.
- Code: `metrics.holm_adjust` and `metrics.benjamini_hochberg_adjust`, unit-tested against
  hand-computed examples.
- **Reproducibility note:** the main study was re-run for this (prices re-downloaded from Yahoo,
  same 2026-11-27 last close).
  - Every DM p-value in the main-results tables and the holdout reproduced exactly.
  - In the window-sensitivity table, 55 of 288 p-values moved by up to 0.04 (GARCH-type fits on
    1000- and 2000-day windows, most likely from tiny differences in the re-downloaded adjusted
    closes).
  - Two of those cross 0.05 (SMH, 5 days, window 1000, garch- and garch_earn-historical: 0.049 →
    0.051). Neither is a headline claim, and neither survives adjustment either way.
  - The adjusted values below use the re-run.

### How many tests survive

| table in this file | tests | raw p < 0.05 | BH q < 0.05 |
|---|---:|---:|---:|
| headline: zero-drift models vs gbm-zero | 228 | 134 | 111 |
| main study vs gbm-historical | 135 | 40 | 29 |
| window sensitivity vs window 500 | 288 | 94 | 36 |
| garch_earn vs garch (holdout) | 21 | 3 | 2 |
| Stage 3 dev: variants vs garch | 27 | 5 | 0 |
| Stage 3 holdout: garch_pu vs garch | 24 | 7 | 5 |
| Stage 4 dev: vs garch_earn | 36 | 8 | 2 |
| Stage 4 holdout: vs garch_earn | 63 | 11 | 4 |
| **all** | **822** | **302** | **189** |

With 822 tests, BH at q = 0.05 keeps every test with a raw p up to about 0.011.

### Headline families: raw / Holm / BH p-values

Each cell: CRPS change vs gbm-zero · raw p / **Holm p** (bold when < 0.05) / BH q.

**Development (NVDA, AMD, SMH), Holm over 63 tests**

| model | h | NVDA | AMD | SMH |
|---|---:|---|---|---|
| garch-zero | 5 | -1.28% · <.001 / **.025** / .005 | -0.87% · <.001 / **.015** / .003 | -1.60% · <.001 / **.007** / .002 |
| garch-zero | 20 | -0.14% · .777 / 1.000 / .878 | -0.30% · .315 / 1.000 / .496 | -1.27% · .009 / .383 / .042 |
| garch-zero | 60 | +0.60% · .435 / 1.000 / .629 | -0.05% · .883 / 1.000 / .941 | -0.81% · .258 / 1.000 / .432 |
| garch_earn-zero | 5 | -1.65% · <.001 / **.001** / <.001 | -1.49% · <.001 / **<.001** / <.001 | -1.60% · <.001 / **.007** / .002 |
| garch_earn-zero | 20 | -0.16% · .718 / 1.000 / .835 | -0.45% · .141 / 1.000 / .284 | -1.27% · .009 / .383 / .042 |
| garch_earn-zero | 60 | +0.85% · .182 / 1.000 / .341 | +0.14% · .659 / 1.000 / .802 | -0.81% · .258 / 1.000 / .432 |
| fhs-zero | 5 | -1.17% · .004 / .174 / .021 | -0.89% · <.001 / **.023** / .004 | -1.85% · <.001 / **<.001** / <.001 |
| fhs-zero | 20 | -0.11% · .843 / 1.000 / .922 | -0.29% · .371 / 1.000 / .560 | -1.67% · <.001 / **.041** / .006 |
| fhs-zero | 60 | +0.50% · .541 / 1.000 / .718 | -0.02% · .948 / 1.000 / .974 | -1.42% · .053 / 1.000 / .140 |
| block_bootstrap-zero | 5 | -0.34% · .163 / 1.000 / .313 | -0.40% · .006 / .256 / .030 | -0.78% · <.001 / **.036** / .006 |
| block_bootstrap-zero | 20 | -0.40% · .153 / 1.000 / .303 | -0.20% · .193 / 1.000 / .354 | -1.04% · .002 / .079 / .011 |
| block_bootstrap-zero | 60 | -0.13% · .689 / 1.000 / .817 | -0.16% · .464 / 1.000 / .651 | -0.70% · .102 / 1.000 / .229 |
| bootstrap-zero | 5 | -0.33% · .050 / 1.000 / .136 | -0.43% · <.001 / **<.001** / <.001 | -0.28% · <.001 / **.031** / .006 |
| bootstrap-zero | 20 | -0.14% · .395 / 1.000 / .589 | -0.14% · .148 / 1.000 / .296 | -0.17% · .005 / .212 / .025 |
| bootstrap-zero | 60 | -0.12% · .442 / 1.000 / .633 | -0.08% · .430 / 1.000 / .626 | -0.12% · .020 / .833 / .073 |
| gbm_t-zero | 5 | -0.33% · .006 / .275 / .031 | -0.31% · <.001 / **.018** / .003 | -0.14% · .054 / 1.000 / .142 |
| gbm_t-zero | 20 | -0.00% · .994 / 1.000 / .997 | -0.04% · .542 / 1.000 / .718 | -0.05% · .342 / 1.000 / .532 |
| gbm_t-zero | 60 | +0.11% · .126 / 1.000 / .266 | +0.05% · .414 / 1.000 / .610 | -0.01% · .754 / 1.000 / .861 |
| jump-zero | 5 | -0.28% · .108 / 1.000 / .239 | -0.43% · <.001 / **.002** / <.001 | -0.28% · .004 / .179 / .021 |
| jump-zero | 20 | +0.11% · .511 / 1.000 / .694 | -0.09% · .300 / 1.000 / .480 | -0.16% · .054 / 1.000 / .143 |
| jump-zero | 60 | +0.44% · .026 / 1.000 / .087 | -0.00% · .965 / 1.000 / .980 | -0.01% · .954 / 1.000 / .974 |

**Holdout (8 tickers), Holm over 165 tests**

| model | h | INTC | QCOM | MU | TXN | JPM | KO | XOM | SPY |
|---|---:|---|---|---|---|---|---|---|---|
| garch-zero | 5 | -1.52% · <.001 / **.004** / <.001 | -1.77% · <.001 / **<.001** / <.001 | -1.54% · <.001 / **.028** / .003 | -1.51% · <.001 / **.001** / <.001 | -4.61% · <.001 / **<.001** / <.001 | -2.77% · <.001 / **.003** / <.001 | -2.18% · .001 / .146 / .010 | -4.67% · <.001 / **<.001** / <.001 |
| garch-zero | 20 | -0.69% · .110 / 1.000 / .243 | -0.82% · .070 / 1.000 / .169 | -1.45% · .012 / .886 / .050 | -1.32% · .003 / .269 / .018 | -4.03% · <.001 / **.017** / .002 | -1.38% · .027 / 1.000 / .090 | -1.62% · .006 / .486 / .030 | -3.44% · <.001 / **<.001** / <.001 |
| garch-zero | 60 | -0.13% · .835 / 1.000 / .919 | -0.22% · .710 / 1.000 / .832 | -0.34% · .692 / 1.000 / .819 | -0.98% · .098 / 1.000 / .223 | -3.82% · .019 / 1.000 / .068 | -1.29% · .113 / 1.000 / .247 | -1.32% · .063 / 1.000 / .162 | -2.33% · .004 / .349 / .022 |
| garch_earn-zero | 5 | -2.50% · <.001 / **<.001** / <.001 | -2.43% · <.001 / **<.001** / <.001 | -1.80% · <.001 / **.004** / <.001 | -1.79% · <.001 / **<.001** / <.001 | -4.76% · <.001 / **<.001** / <.001 | -2.85% · <.001 / **.003** / <.001 | -2.27% · <.001 / .088 / .006 | N/A |
| garch_earn-zero | 20 | -1.08% · .013 / .946 / .053 | -1.08% · .010 / .745 / .043 | -1.24% · .031 / 1.000 / .099 | -1.19% · .004 / .349 / .022 | -4.08% · <.001 / **.014** / .002 | -1.14% · .056 / 1.000 / .146 | -1.57% · .007 / .561 / .034 | N/A |
| garch_earn-zero | 60 | +0.01% · .986 / 1.000 / .993 | +0.01% · .980 / 1.000 / .990 | -0.27% · .754 / 1.000 / .861 | -0.49% · .344 / 1.000 / .533 | -3.80% · .019 / 1.000 / .068 | -0.95% · .201 / 1.000 / .364 | -1.18% · .095 / 1.000 / .218 | N/A |
| fhs-zero | 5 | -1.47% · <.001 / **.016** / .002 | -1.84% · <.001 / **<.001** / <.001 | -1.54% · <.001 / **.032** / .003 | -1.64% · <.001 / **<.001** / <.001 | -4.64% · <.001 / **<.001** / <.001 | -2.81% · <.001 / **<.001** / <.001 | -2.25% · <.001 / .084 / .006 | -5.13% · <.001 / **<.001** / <.001 |
| fhs-zero | 20 | -0.75% · .091 / 1.000 / .213 | -0.77% · .104 / 1.000 / .232 | -1.59% · .006 / .472 / .030 | -1.48% · <.001 / .086 / .006 | -4.10% · <.001 / **.016** / .002 | -1.52% · .017 / 1.000 / .063 | -1.73% · .003 / .251 / .016 | -4.45% · <.001 / **<.001** / <.001 |
| fhs-zero | 60 | -0.29% · .644 / 1.000 / .793 | -0.21% · .748 / 1.000 / .858 | -0.54% · .508 / 1.000 / .691 | -1.40% · .023 / 1.000 / .079 | -3.92% · .017 / 1.000 / .064 | -1.65% · .056 / 1.000 / .147 | -1.32% · .068 / 1.000 / .168 | -3.99% · <.001 / **.001** / <.001 |
| block_bootstrap-zero | 5 | -0.78% · .012 / .886 / .050 | -1.09% · <.001 / **.032** / .003 | -0.31% · .121 / 1.000 / .260 | -0.77% · .002 / .201 / .014 | -1.75% · .007 / .561 / .034 | -1.41% · <.001 / **.015** / .002 | -1.44% · <.001 / **.007** / <.001 | -2.15% · <.001 / **.007** / <.001 |
| block_bootstrap-zero | 20 | -1.11% · <.001 / **.013** / .002 | -0.80% · .016 / 1.000 / .062 | -0.72% · .003 / .251 / .016 | -1.14% · .001 / .133 / .009 | -2.34% · <.001 / .051 / .005 | -1.71% · <.001 / **.004** / <.001 | -2.02% · <.001 / **.002** / <.001 | -2.68% · <.001 / **.004** / <.001 |
| block_bootstrap-zero | 60 | -1.07% · .003 / .265 / .017 | -0.91% · .043 / 1.000 / .120 | -0.34% · .239 / 1.000 / .411 | -1.47% · .003 / .299 / .020 | -1.97% · .016 / 1.000 / .063 | -1.75% · .001 / .146 / .010 | -2.46% · <.001 / **.026** / .003 | -2.72% · <.001 / **.006** / <.001 |
| bootstrap-zero | 5 | -0.32% · .034 / 1.000 / .104 | -0.48% · <.001 / **.011** / .001 | -0.10% · .129 / 1.000 / .269 | -0.38% · <.001 / **.014** / .002 | -0.66% · <.001 / .068 / .006 | -0.81% · <.001 / **<.001** / <.001 | -0.64% · <.001 / **<.001** / <.001 | -1.06% · <.001 / **<.001** / <.001 |
| bootstrap-zero | 20 | -0.17% · .035 / 1.000 / .106 | +0.01% · .924 / 1.000 / .963 | -0.08% · .067 / 1.000 / .167 | -0.12% · .088 / 1.000 / .208 | -0.22% · .002 / .151 / .010 | -0.43% · <.001 / **.002** / <.001 | -0.21% · <.001 / .073 / .006 | -0.49% · <.001 / **.002** / <.001 |
| bootstrap-zero | 60 | -0.12% · .078 / 1.000 / .187 | -0.00% · .971 / 1.000 / .983 | -0.02% · .578 / 1.000 / .745 | -0.07% · .291 / 1.000 / .471 | -0.06% · .250 / 1.000 / .424 | -0.25% · .022 / 1.000 / .077 | -0.12% · .007 / .589 / .036 | -0.32% · .001 / .123 / .009 |
| gbm_t-zero | 5 | -0.36% · .028 / 1.000 / .091 | -0.56% · <.001 / **.018** / .002 | -0.09% · .278 / 1.000 / .455 | -0.38% · <.001 / **.014** / .002 | -0.93% · .010 / .785 / .046 | -0.92% · <.001 / **<.001** / <.001 | -0.77% · <.001 / **.002** / <.001 | -1.11% · <.001 / **.018** / .002 |
| gbm_t-zero | 20 | -0.21% · .039 / 1.000 / .113 | -0.16% · .120 / 1.000 / .259 | -0.02% · .681 / 1.000 / .817 | -0.15% · .038 / 1.000 / .111 | -0.65% · .004 / .325 / .021 | -0.57% · <.001 / **.002** / <.001 | -0.44% · .001 / .133 / .009 | -0.63% · .003 / .251 / .016 |
| gbm_t-zero | 60 | -0.15% · .196 / 1.000 / .357 | +0.01% · .910 / 1.000 / .961 | -0.01% · .869 / 1.000 / .932 | -0.08% · .111 / 1.000 / .243 | -0.37% · .047 / 1.000 / .129 | -0.32% · .005 / .395 / .025 | -0.17% · .190 / 1.000 / .351 | -0.28% · .129 / 1.000 / .268 |
| jump-zero | 5 | -0.23% · .202 / 1.000 / .364 | -0.63% · <.001 / **.010** / .001 | -0.02% · .778 / 1.000 / .878 | -0.38% · .002 / .155 / .011 | -0.76% · .006 / .510 / .031 | -0.85% · <.001 / **<.001** / <.001 | -0.73% · <.001 / **.003** / <.001 | -1.27% · <.001 / **.001** / <.001 |
| jump-zero | 20 | -0.10% · .293 / 1.000 / .471 | +0.08% · .522 / 1.000 / .705 | +0.10% · .164 / 1.000 / .315 | +0.03% · .795 / 1.000 / .892 | -0.14% · .351 / 1.000 / .542 | -0.36% · .001 / .135 / .009 | -0.29% · .005 / .407 / .026 | -0.88% · <.001 / **<.001** / <.001 |
| jump-zero | 60 | +0.04% · .678 / 1.000 / .817 | +0.30% · .036 / 1.000 / .109 | +0.16% · .092 / 1.000 / .213 | +0.23% · .069 / 1.000 / .169 | +0.32% · .063 / 1.000 / .161 | +0.07% · .635 / 1.000 / .783 | +0.15% · .109 / 1.000 / .240 | -0.48% · <.001 / .053 / .005 |

### Which headline claims survive

1. **5-day: GARCH-type models beat GBM — survives.**
   - On the holdout, garch and fhs survive Holm on 7 of 8 tickers and garch_earn on 6 of 7. The
     one that drops is **XOM** (Holm p 0.146 for garch, 0.088 for garch_earn), which still passes
     BH (q 0.010 / 0.006).
   - In development, garch and garch_earn survive Holm on 3 of 3, and fhs on 2 of 3 (NVDA Holm
     p 0.174).
   - This is the result that holds up under every correction.
2. **20-day: "significantly better on 6 of 8 holdout tickers" — weakened.** Under Holm only **JPM
   and SPY** survive for garch (and fhs; JPM only for garch_earn). Under BH it is 4 of 8 (garch),
   5 of 8 (fhs) and 4 of 7 (garch_earn). In development, SMH survives BH for all three but Holm
   only for fhs (0.041). Honest version: GARCH-type models are better on average at 20 days, and
   reliably so only on the calmest names.
3. **60-day: no model beats GBM — confirmed.** No GARCH-type result survives Holm on either sample.
   The block bootstrap's "7 of 8 on the holdout" falls to 2 of 8 under Holm (XOM, SPY) and 5 of 8
   under BH.
4. **garch_earn beats garch at 5 days on INTC, QCOM, MU (holdout).** INTC (q 0.004) and QCOM
   (q 0.023) survive BH; **MU (q 0.132) does not**.
5. **Stage 3: garch_pu is worse on the holdout — survives in part.** 5 of the 7 raw rejections
   survive BH (JPM at 5 and 20 days, MU at 5, SPY at 5 and 20); the two 60-day ones do not. It
   never beats garch either way, so the decision is unchanged.
6. **Stage 4: garch_earn_emp vs garch_earn.**
   - Of its 12 raw rejections, only JPM at 20 days survives BH (worse: q 0.020 overall, 0.042
     in earnings windows). The 60-day INTC/JPM differences do not.
   - The development differences that drove the flavour choice (AMD) do not survive either.
   - "No improvement" stands; "significantly worse at 20/60 on INTC and JPM" should read "worse
     at 20 days on JPM".
7. **Earnings-window gains of garch_earn over garch survive where they were large:** AMD 5 days
   (q 0.009), INTC (0.020) and QCOM (0.010) in the Stage 4 tables.
8. **Window decision: AMD window 1000 worse at 5 days** (raw p 0.007) survives BH (q 0.033), so
   the reason for keeping 500 days stands.
9. **Main study vs gbm-historical:** 29 of 40 raw rejections survive BH.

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

### Holdout, Christoffersen, 60-day variants, empirical earnings (Stages 1–5)

- **Stage 1: a frozen holdout, run once with the main study's settings.** Eight tickers
  (INTC, QCOM, MU, TXN, JPM, KO, XOM, SPY) were written into this file and committed (`1889642`)
  before any of their data was used. `mcf study --holdout` reuses every forecast and scoring
  setting of the main study; a test enforces that, and only the tickers, zero drift, window 500 and
  the first origin (2001-01-16) differ. Why: every model and setting so far was chosen on NVDA, AMD
  and SMH, so their results are partly in-sample. Outcome: the 5-day GARCH gains and the
  earnings-week fix held; the 60-day under-coverage and garch_earn's 5-day lead did not.
- **Stage 1: no dates for ETFs.** A ticker outside `--earnings-tickers` gets no earnings events,
  instead of whatever Yahoo returns for an ETF. SPY's garch_earn is reported as N/A, not as a copy
  of garch.
- **Stage 2: Christoffersen tests on non-overlapping origins, in time order.** These are the same
  origins as Kupiec, so "the previous period" is the previous non-overlapping forecast. Why:
  overlapping 20- and 60-day windows would make breaches cluster mechanically. Outcome: at 5 days,
  constant-volatility models fail independence on 5–6 of 11 tickers (about 2.3× the
  back-to-back breaches independence implies) while GARCH-type models fail on 1. That is
  evidence for GARCH that does not depend on CRPS.
- **Stage 3: diagnose before fixing; choose on development tickers; one holdout run; a pre-set bar
  for changing the default.** The diagnosis found the 60-day misses mostly one-sided (zero drift
  against NVDA/AMD/SMH's run), plus too little vol-of-vol, not tails, and only 3–9% from
  parameter uncertainty.
  - `garch_vov` narrowed the 90% band on the development tickers (mean-preserving lognormal: the
    typical path got calmer).
  - `garch_pu` was the only candidate eligible under the rule and failed on the holdout: worse at
    every horizon, significantly so on 2–3 of 8 tickers, better on none.
  - Decision: **the default stays garch**; both variants are optional (`--model garch_pu` /
    `garch_vov`) and not recommended. Why: outside the three development tickers the 60-day bands
    are already slightly wide (cov90 0.912, VaR 3.2%), so adding width costs CRPS.
- **Stage 4: empirical earnings moves, developed on NVDA/AMD, flavour by a pre-set rule, one
  holdout run.** `garch_earn_emp` draws the earnings-day move from every past report on or before
  the origin; the `vol` flavour rescales each one to today's volatility. A test proves no
  look-ahead.
  - On development data it over-corrected NVDA and did not fix AMD (11.2% VaR breaches against
    garch_earn's 10.2%).
  - On the holdout it matched garch_earn: earnings-week VaR breaches 6.9% against 7.4%, mixed per
    ticker, no CRPS gain.
  - Decision: **garch_earn stays the earnings model**; garch_earn_emp is optional. Why: no
    out-of-sample gain, and it is more complex.
- **Stage 5: charts.** The underlying numbers of the five README charts did not change. The
  development rerun reproduced the main study's zero-drift numbers exactly, and the new models are
  not in the charted set, so the charts were not regenerated.
- **Multiple testing (after Stage 5).** Holm within the two headline families (development 63
  tests, holdout 165) and Benjamini-Hochberg across all 822 reported DM tests. Why Holm for the
  headline: those are the claims the README makes, so they should hold family-wise. Why BH for the
  rest: with 822 tests a family-wise bound is too strict to be informative. Outcome: the 5-day
  claim survives both; the 20-day holdout claim and garch_earn's MU edge do not survive Holm. The
  README now states the adjusted results.
- **New models are not added to the study's default model list.** `MODELS` stays the eight from
  the main study; `garch_pu`, `garch_vov` and `garch_earn_emp` are in `VARIANTS`. Re-running
  `mcf study` therefore reproduces the published tables.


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
   independent origins (⚠). *Update (Stages 1 and 4):* the same pattern holds on the 7 holdout
   tickers (earnings-week VaR breaches about 7%), and drawing from every past report instead
   (`garch_earn_emp`) does not close the gap.
3. **All models are too narrow at 60 days.** Mean cov90 is 0.872 and cov50 0.466. With historical
   drift the 60-day VaR breach rate is 7–9%; with zero drift it is about 4%. *Update (Stages 1 and
   3):* this does not hold out of sample. On the 8 holdout tickers GARCH-t's 60-day cov90 is 0.912.
   On NVDA, AMD and SMH the misses are mostly on the upside (zero drift against a huge run), and
   both widening fixes failed.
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
- **Out of sample (8 holdout tickers, Stages 1–4):**
  - The 5-day result is the strongest one: GARCH-type models beat GBM on all 8 holdout tickers, by
    about 2.6%.
  - Their VaR breaches don't cluster, while constant-volatility models' breaches do (Christoffersen).
  - The earnings-week fix also held (90% coverage about 0.71 → 0.86).
  - The "too narrow at 60 days" finding did not: it came from NVDA, AMD and SMH beating a zero-drift
    median during their run, and both widening fixes (parameter uncertainty, vol-of-vol) made the
    holdout worse.
  - Earnings-week VaR stays at about 7% breaches, and drawing from 25 years of past reports did not
    lower it.

## Holdout tables (out-of-sample, `mcf study --holdout`)

Models: gbm, gbm_t, jump, garch, garch_earn, fhs, bootstrap, block_bootstrap; drifts: zero; origins every 5 trading days; 2,000 paths; seed 42. ⚠ = fewer than 150 non-overlapping origins.

### H. 1. Main results (window 500, all origins)

Targets: cov50 0.50, cov90 0.90, VaR95 0.05, pit_mean 0.50, pit_sd 0.289. `vs` is the mean CRPS difference against gbm-zero (negative = better); DM p is the Diebold-Mariano HAC p-value. CRPS is scored on log(S_T / S0); CRPS med is the median over origins.

#### INTC, h = 5d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch_earn-zero | 1301 |  | 0.515 | 0.906 | 0.044 | 0.296 | 0.522 | 0.283 | 0.003 | 0.0277 | 0.0186 | -2.5% | 0.000 |
| garch-zero | 1301 |  | 0.494 | 0.893 | 0.054 | 0.534 | 0.521 | 0.290 | 0.002 | 0.0280 | 0.0184 | -1.5% | 0.000 |
| fhs-zero | 1301 |  | 0.491 | 0.890 | 0.051 | 0.904 | 0.517 | 0.292 | 0.004 | 0.0280 | 0.0183 | -1.5% | 0.000 |
| block_bootstrap-zero | 1301 |  | 0.510 | 0.885 | 0.051 | 0.904 | 0.517 | 0.289 | 0.028 | 0.0282 | 0.0186 | -0.8% | 0.012 |
| gbm_t-zero | 1301 |  | 0.547 | 0.892 | 0.051 | 0.805 | 0.522 | 0.282 | 0.001 | 0.0283 | 0.0190 | -0.4% | 0.028 |
| bootstrap-zero | 1301 |  | 0.549 | 0.897 | 0.047 | 0.603 | 0.519 | 0.282 | 0.003 | 0.0283 | 0.0190 | -0.3% | 0.034 |
| jump-zero | 1301 |  | 0.543 | 0.891 | 0.051 | 0.904 | 0.520 | 0.283 | 0.004 | 0.0283 | 0.0190 | -0.2% | 0.202 |
| gbm-zero | 1301 |  | 0.581 | 0.902 | 0.047 | 0.603 | 0.520 | 0.272 | 0.000 | 0.0284 | 0.0195 | +0.0% |  |

#### INTC, h = 20d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 325 |  | 0.505 | 0.888 | 0.044 | 0.949 | 0.531 | 0.287 | 0.027 | 0.0567 | 0.0371 | -1.1% | 0.000 |
| garch_earn-zero | 325 |  | 0.525 | 0.903 | 0.049 | 0.661 | 0.536 | 0.278 | 0.003 | 0.0567 | 0.0382 | -1.1% | 0.013 |
| fhs-zero | 325 |  | 0.493 | 0.889 | 0.052 | 0.661 | 0.530 | 0.290 | 0.040 | 0.0569 | 0.0375 | -0.8% | 0.091 |
| garch-zero | 325 |  | 0.497 | 0.888 | 0.054 | 0.495 | 0.534 | 0.288 | 0.007 | 0.0569 | 0.0373 | -0.7% | 0.110 |
| gbm_t-zero | 325 |  | 0.529 | 0.903 | 0.045 | 0.661 | 0.535 | 0.278 | 0.001 | 0.0572 | 0.0387 | -0.2% | 0.039 |
| bootstrap-zero | 325 |  | 0.534 | 0.904 | 0.042 | 0.747 | 0.533 | 0.277 | 0.003 | 0.0572 | 0.0387 | -0.2% | 0.035 |
| jump-zero | 325 |  | 0.532 | 0.907 | 0.042 | 0.747 | 0.533 | 0.276 | 0.001 | 0.0573 | 0.0390 | -0.1% | 0.293 |
| gbm-zero | 325 |  | 0.545 | 0.906 | 0.044 | 0.850 | 0.534 | 0.274 | 0.001 | 0.0573 | 0.0392 | +0.0% |  |

#### INTC, h = 60d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 108 | ⚠ | 0.505 | 0.885 | 0.043 | 0.518 | 0.555 | 0.287 | 0.074 | 0.0958 | 0.0671 | -1.1% | 0.003 |
| fhs-zero | 108 | ⚠ | 0.481 | 0.893 | 0.043 | 0.249 | 0.549 | 0.290 | 0.058 | 0.0966 | 0.0703 | -0.3% | 0.644 |
| gbm_t-zero | 108 | ⚠ | 0.524 | 0.905 | 0.039 | 0.249 | 0.557 | 0.277 | 0.066 | 0.0967 | 0.0699 | -0.2% | 0.196 |
| garch-zero | 108 | ⚠ | 0.488 | 0.891 | 0.045 | 0.249 | 0.553 | 0.288 | 0.063 | 0.0967 | 0.0700 | -0.1% | 0.835 |
| bootstrap-zero | 108 | ⚠ | 0.528 | 0.905 | 0.035 | 0.249 | 0.556 | 0.276 | 0.074 | 0.0968 | 0.0701 | -0.1% | 0.078 |
| gbm-zero | 108 | ⚠ | 0.529 | 0.904 | 0.039 | 0.249 | 0.557 | 0.275 | 0.093 | 0.0969 | 0.0699 | +0.0% |  |
| garch_earn-zero | 108 | ⚠ | 0.522 | 0.919 | 0.032 | 0.249 | 0.555 | 0.277 | 0.062 | 0.0969 | 0.0705 | +0.0% | 0.986 |
| jump-zero | 108 | ⚠ | 0.535 | 0.909 | 0.033 | 0.249 | 0.557 | 0.273 | 0.079 | 0.0969 | 0.0702 | +0.0% | 0.678 |

#### QCOM, h = 5d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch_earn-zero | 1301 |  | 0.543 | 0.913 | 0.043 | 0.239 | 0.527 | 0.276 | 0.000 | 0.0267 | 0.0183 | -2.4% | 0.000 |
| fhs-zero | 1301 |  | 0.522 | 0.905 | 0.046 | 0.515 | 0.524 | 0.282 | 0.000 | 0.0269 | 0.0181 | -1.8% | 0.000 |
| garch-zero | 1301 |  | 0.527 | 0.900 | 0.048 | 0.793 | 0.527 | 0.282 | 0.000 | 0.0269 | 0.0180 | -1.8% | 0.000 |
| block_bootstrap-zero | 1301 |  | 0.520 | 0.905 | 0.048 | 0.696 | 0.523 | 0.283 | 0.002 | 0.0271 | 0.0178 | -1.1% | 0.000 |
| jump-zero | 1301 |  | 0.556 | 0.915 | 0.042 | 0.190 | 0.522 | 0.271 | 0.000 | 0.0272 | 0.0183 | -0.6% | 0.000 |
| gbm_t-zero | 1301 |  | 0.561 | 0.911 | 0.047 | 0.603 | 0.525 | 0.271 | 0.000 | 0.0272 | 0.0183 | -0.6% | 0.000 |
| bootstrap-zero | 1301 |  | 0.563 | 0.920 | 0.041 | 0.114 | 0.523 | 0.269 | 0.000 | 0.0272 | 0.0183 | -0.5% | 0.000 |
| gbm-zero | 1301 |  | 0.605 | 0.926 | 0.038 | 0.046 | 0.523 | 0.258 | 0.000 | 0.0274 | 0.0186 | +0.0% |  |

#### QCOM, h = 20d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch_earn-zero | 325 |  | 0.518 | 0.921 | 0.039 | 0.258 | 0.545 | 0.274 | 0.001 | 0.0540 | 0.0391 | -1.1% | 0.010 |
| garch-zero | 325 |  | 0.495 | 0.904 | 0.044 | 0.258 | 0.545 | 0.283 | 0.002 | 0.0542 | 0.0386 | -0.8% | 0.070 |
| block_bootstrap-zero | 325 |  | 0.499 | 0.907 | 0.050 | 0.747 | 0.539 | 0.284 | 0.001 | 0.0542 | 0.0381 | -0.8% | 0.016 |
| fhs-zero | 325 |  | 0.499 | 0.904 | 0.043 | 0.558 | 0.543 | 0.282 | 0.003 | 0.0542 | 0.0388 | -0.8% | 0.104 |
| gbm_t-zero | 325 |  | 0.541 | 0.918 | 0.043 | 0.258 | 0.540 | 0.270 | 0.001 | 0.0545 | 0.0394 | -0.2% | 0.120 |
| gbm-zero | 325 |  | 0.566 | 0.924 | 0.039 | 0.157 | 0.538 | 0.264 | 0.000 | 0.0546 | 0.0396 | +0.0% |  |
| bootstrap-zero | 325 |  | 0.552 | 0.921 | 0.041 | 0.392 | 0.538 | 0.268 | 0.001 | 0.0546 | 0.0394 | +0.0% | 0.924 |
| jump-zero | 325 |  | 0.552 | 0.926 | 0.037 | 0.157 | 0.538 | 0.267 | 0.001 | 0.0547 | 0.0398 | +0.1% | 0.522 |

#### QCOM, h = 60d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 108 | ⚠ | 0.499 | 0.918 | 0.030 | 0.249 | 0.570 | 0.278 | 0.088 | 0.0911 | 0.0684 | -0.9% | 0.043 |
| garch-zero | 108 | ⚠ | 0.498 | 0.908 | 0.027 | 0.518 | 0.574 | 0.279 | 0.041 | 0.0917 | 0.0688 | -0.2% | 0.710 |
| fhs-zero | 108 | ⚠ | 0.509 | 0.914 | 0.025 | 0.518 | 0.573 | 0.277 | 0.037 | 0.0917 | 0.0700 | -0.2% | 0.748 |
| bootstrap-zero | 108 | ⚠ | 0.550 | 0.936 | 0.024 | 0.249 | 0.567 | 0.262 | 0.006 | 0.0919 | 0.0706 | -0.0% | 0.971 |
| gbm-zero | 108 | ⚠ | 0.558 | 0.938 | 0.024 | 0.249 | 0.567 | 0.260 | 0.005 | 0.0919 | 0.0705 | +0.0% |  |
| gbm_t-zero | 108 | ⚠ | 0.543 | 0.934 | 0.026 | 0.249 | 0.568 | 0.264 | 0.009 | 0.0919 | 0.0705 | +0.0% | 0.910 |
| garch_earn-zero | 108 | ⚠ | 0.536 | 0.926 | 0.022 | 0.518 | 0.575 | 0.267 | 0.016 | 0.0919 | 0.0694 | +0.0% | 0.980 |
| jump-zero | 108 | ⚠ | 0.560 | 0.937 | 0.022 | 0.249 | 0.567 | 0.260 | 0.009 | 0.0922 | 0.0712 | +0.3% | 0.036 |

#### MU, h = 5d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch_earn-zero | 1301 |  | 0.500 | 0.897 | 0.051 | 0.904 | 0.525 | 0.288 | 0.004 | 0.0415 | 0.0290 | -1.8% | 0.000 |
| fhs-zero | 1301 |  | 0.492 | 0.881 | 0.060 | 0.110 | 0.523 | 0.293 | 0.023 | 0.0416 | 0.0288 | -1.5% | 0.000 |
| garch-zero | 1301 |  | 0.491 | 0.886 | 0.055 | 0.384 | 0.525 | 0.293 | 0.010 | 0.0416 | 0.0288 | -1.5% | 0.000 |
| block_bootstrap-zero | 1301 |  | 0.500 | 0.885 | 0.057 | 0.265 | 0.522 | 0.289 | 0.013 | 0.0421 | 0.0284 | -0.3% | 0.121 |
| bootstrap-zero | 1301 |  | 0.514 | 0.885 | 0.056 | 0.321 | 0.524 | 0.285 | 0.003 | 0.0422 | 0.0293 | -0.1% | 0.129 |
| gbm_t-zero | 1301 |  | 0.509 | 0.883 | 0.058 | 0.216 | 0.525 | 0.286 | 0.002 | 0.0422 | 0.0292 | -0.1% | 0.278 |
| jump-zero | 1301 |  | 0.512 | 0.884 | 0.056 | 0.321 | 0.525 | 0.286 | 0.004 | 0.0423 | 0.0291 | -0.0% | 0.778 |
| gbm-zero | 1301 |  | 0.537 | 0.889 | 0.056 | 0.321 | 0.524 | 0.280 | 0.000 | 0.0423 | 0.0296 | +0.0% |  |

#### MU, h = 20d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-zero | 325 |  | 0.485 | 0.900 | 0.041 | 0.392 | 0.543 | 0.286 | 0.041 | 0.0803 | 0.0570 | -1.6% | 0.006 |
| garch-zero | 325 |  | 0.491 | 0.901 | 0.041 | 0.392 | 0.544 | 0.286 | 0.036 | 0.0804 | 0.0571 | -1.4% | 0.012 |
| garch_earn-zero | 325 |  | 0.514 | 0.909 | 0.040 | 0.392 | 0.545 | 0.280 | 0.025 | 0.0806 | 0.0575 | -1.2% | 0.031 |
| block_bootstrap-zero | 325 |  | 0.504 | 0.889 | 0.046 | 0.949 | 0.539 | 0.285 | 0.042 | 0.0810 | 0.0566 | -0.7% | 0.003 |
| bootstrap-zero | 325 |  | 0.532 | 0.902 | 0.042 | 0.558 | 0.543 | 0.277 | 0.019 | 0.0815 | 0.0584 | -0.1% | 0.067 |
| gbm_t-zero | 325 |  | 0.532 | 0.904 | 0.043 | 0.850 | 0.544 | 0.277 | 0.013 | 0.0816 | 0.0582 | -0.0% | 0.681 |
| gbm-zero | 325 |  | 0.537 | 0.905 | 0.042 | 0.747 | 0.543 | 0.275 | 0.006 | 0.0816 | 0.0585 | +0.0% |  |
| jump-zero | 325 |  | 0.531 | 0.908 | 0.039 | 0.258 | 0.544 | 0.276 | 0.014 | 0.0817 | 0.0585 | +0.1% | 0.164 |

#### MU, h = 60d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-zero | 108 | ⚠ | 0.445 | 0.883 | 0.040 | 0.858 | 0.570 | 0.297 | 0.004 | 0.1493 | 0.1051 | -0.5% | 0.508 |
| garch-zero | 108 | ⚠ | 0.440 | 0.881 | 0.041 | 0.858 | 0.571 | 0.297 | 0.004 | 0.1496 | 0.1052 | -0.3% | 0.692 |
| block_bootstrap-zero | 108 | ⚠ | 0.457 | 0.860 | 0.052 | 0.858 | 0.569 | 0.298 | 0.004 | 0.1496 | 0.1063 | -0.3% | 0.239 |
| garch_earn-zero | 108 | ⚠ | 0.460 | 0.895 | 0.036 | 0.249 | 0.572 | 0.290 | 0.002 | 0.1497 | 0.1054 | -0.3% | 0.754 |
| bootstrap-zero | 108 | ⚠ | 0.474 | 0.891 | 0.047 | 0.858 | 0.570 | 0.288 | 0.006 | 0.1501 | 0.1087 | -0.0% | 0.578 |
| gbm_t-zero | 108 | ⚠ | 0.473 | 0.896 | 0.046 | 0.858 | 0.571 | 0.288 | 0.006 | 0.1501 | 0.1088 | -0.0% | 0.869 |
| gbm-zero | 108 | ⚠ | 0.478 | 0.895 | 0.045 | 0.858 | 0.570 | 0.287 | 0.003 | 0.1501 | 0.1086 | +0.0% |  |
| jump-zero | 108 | ⚠ | 0.477 | 0.898 | 0.043 | 0.518 | 0.571 | 0.285 | 0.005 | 0.1503 | 0.1092 | +0.2% | 0.092 |

#### TXN, h = 5d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch_earn-zero | 1301 |  | 0.533 | 0.925 | 0.032 | 0.002 | 0.528 | 0.274 | 0.000 | 0.0235 | 0.0166 | -1.8% | 0.000 |
| fhs-zero | 1301 |  | 0.523 | 0.915 | 0.038 | 0.033 | 0.526 | 0.279 | 0.001 | 0.0235 | 0.0162 | -1.6% | 0.000 |
| garch-zero | 1301 |  | 0.520 | 0.912 | 0.039 | 0.064 | 0.527 | 0.279 | 0.000 | 0.0235 | 0.0163 | -1.5% | 0.000 |
| block_bootstrap-zero | 1301 |  | 0.523 | 0.902 | 0.045 | 0.435 | 0.527 | 0.281 | 0.001 | 0.0237 | 0.0162 | -0.8% | 0.002 |
| gbm_t-zero | 1301 |  | 0.555 | 0.921 | 0.040 | 0.086 | 0.528 | 0.269 | 0.000 | 0.0238 | 0.0165 | -0.4% | 0.000 |
| jump-zero | 1301 |  | 0.563 | 0.918 | 0.037 | 0.023 | 0.528 | 0.269 | 0.000 | 0.0238 | 0.0165 | -0.4% | 0.002 |
| bootstrap-zero | 1301 |  | 0.561 | 0.918 | 0.038 | 0.046 | 0.527 | 0.268 | 0.000 | 0.0238 | 0.0166 | -0.4% | 0.000 |
| gbm-zero | 1301 |  | 0.588 | 0.922 | 0.038 | 0.046 | 0.526 | 0.261 | 0.000 | 0.0239 | 0.0168 | +0.0% |  |

#### TXN, h = 20d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-zero | 325 |  | 0.522 | 0.928 | 0.031 | 0.258 | 0.547 | 0.274 | 0.002 | 0.0461 | 0.0334 | -1.5% | 0.001 |
| garch-zero | 325 |  | 0.528 | 0.928 | 0.032 | 0.157 | 0.548 | 0.274 | 0.004 | 0.0461 | 0.0337 | -1.3% | 0.003 |
| garch_earn-zero | 325 |  | 0.552 | 0.940 | 0.026 | 0.088 | 0.548 | 0.265 | 0.001 | 0.0462 | 0.0343 | -1.2% | 0.004 |
| block_bootstrap-zero | 325 |  | 0.510 | 0.901 | 0.037 | 0.258 | 0.551 | 0.280 | 0.006 | 0.0462 | 0.0338 | -1.1% | 0.001 |
| gbm_t-zero | 325 |  | 0.565 | 0.936 | 0.027 | 0.045 | 0.548 | 0.262 | 0.000 | 0.0467 | 0.0350 | -0.2% | 0.038 |
| bootstrap-zero | 325 |  | 0.570 | 0.938 | 0.025 | 0.088 | 0.548 | 0.261 | 0.000 | 0.0467 | 0.0352 | -0.1% | 0.088 |
| gbm-zero | 325 |  | 0.578 | 0.939 | 0.026 | 0.088 | 0.547 | 0.258 | 0.000 | 0.0468 | 0.0352 | +0.0% |  |
| jump-zero | 325 |  | 0.569 | 0.937 | 0.025 | 0.045 | 0.549 | 0.260 | 0.000 | 0.0468 | 0.0350 | +0.0% | 0.795 |

#### TXN, h = 60d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 108 | ⚠ | 0.488 | 0.899 | 0.032 | 0.086 | 0.596 | 0.274 | 0.000 | 0.0786 | 0.0606 | -1.5% | 0.003 |
| fhs-zero | 108 | ⚠ | 0.501 | 0.930 | 0.027 | 0.249 | 0.589 | 0.263 | 0.001 | 0.0787 | 0.0598 | -1.4% | 0.023 |
| garch-zero | 108 | ⚠ | 0.502 | 0.929 | 0.029 | 0.249 | 0.590 | 0.264 | 0.000 | 0.0790 | 0.0601 | -1.0% | 0.098 |
| garch_earn-zero | 108 | ⚠ | 0.526 | 0.943 | 0.023 | 0.249 | 0.589 | 0.256 | 0.000 | 0.0794 | 0.0608 | -0.5% | 0.344 |
| gbm_t-zero | 108 | ⚠ | 0.545 | 0.939 | 0.025 | 0.086 | 0.588 | 0.253 | 0.000 | 0.0797 | 0.0619 | -0.1% | 0.111 |
| bootstrap-zero | 108 | ⚠ | 0.550 | 0.938 | 0.023 | 0.086 | 0.588 | 0.252 | 0.000 | 0.0797 | 0.0620 | -0.1% | 0.291 |
| gbm-zero | 108 | ⚠ | 0.553 | 0.937 | 0.025 | 0.086 | 0.587 | 0.252 | 0.000 | 0.0798 | 0.0620 | +0.0% |  |
| jump-zero | 108 | ⚠ | 0.558 | 0.942 | 0.021 | 0.086 | 0.588 | 0.250 | 0.001 | 0.0800 | 0.0624 | +0.2% | 0.069 |

#### JPM, h = 5d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch_earn-zero | 1301 |  | 0.487 | 0.907 | 0.043 | 0.239 | 0.532 | 0.288 | 0.000 | 0.0226 | 0.0154 | -4.8% | 0.000 |
| fhs-zero | 1301 |  | 0.482 | 0.900 | 0.048 | 0.696 | 0.531 | 0.290 | 0.000 | 0.0226 | 0.0154 | -4.6% | 0.000 |
| garch-zero | 1301 |  | 0.483 | 0.899 | 0.046 | 0.515 | 0.532 | 0.291 | 0.000 | 0.0226 | 0.0154 | -4.6% | 0.000 |
| block_bootstrap-zero | 1301 |  | 0.498 | 0.890 | 0.046 | 0.515 | 0.527 | 0.288 | 0.001 | 0.0233 | 0.0156 | -1.8% | 0.007 |
| gbm_t-zero | 1301 |  | 0.534 | 0.893 | 0.048 | 0.793 | 0.531 | 0.279 | 0.000 | 0.0235 | 0.0161 | -0.9% | 0.010 |
| jump-zero | 1301 |  | 0.537 | 0.895 | 0.045 | 0.435 | 0.532 | 0.277 | 0.000 | 0.0235 | 0.0163 | -0.8% | 0.006 |
| bootstrap-zero | 1301 |  | 0.540 | 0.899 | 0.046 | 0.515 | 0.531 | 0.275 | 0.000 | 0.0235 | 0.0162 | -0.7% | 0.001 |
| gbm-zero | 1301 |  | 0.583 | 0.907 | 0.043 | 0.239 | 0.529 | 0.266 | 0.000 | 0.0237 | 0.0165 | +0.0% |  |

#### JPM, h = 20d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-zero | 325 |  | 0.496 | 0.911 | 0.040 | 0.747 | 0.562 | 0.281 | 0.000 | 0.0442 | 0.0309 | -4.1% | 0.000 |
| garch_earn-zero | 325 |  | 0.495 | 0.918 | 0.038 | 0.558 | 0.563 | 0.279 | 0.000 | 0.0442 | 0.0309 | -4.1% | 0.000 |
| garch-zero | 325 |  | 0.490 | 0.911 | 0.041 | 0.747 | 0.563 | 0.282 | 0.000 | 0.0442 | 0.0309 | -4.0% | 0.000 |
| block_bootstrap-zero | 325 |  | 0.521 | 0.894 | 0.047 | 0.747 | 0.558 | 0.279 | 0.000 | 0.0450 | 0.0318 | -2.3% | 0.000 |
| gbm_t-zero | 325 |  | 0.551 | 0.916 | 0.038 | 0.392 | 0.560 | 0.269 | 0.000 | 0.0458 | 0.0327 | -0.7% | 0.004 |
| bootstrap-zero | 325 |  | 0.566 | 0.918 | 0.039 | 0.392 | 0.560 | 0.265 | 0.000 | 0.0460 | 0.0331 | -0.2% | 0.002 |
| jump-zero | 325 |  | 0.560 | 0.925 | 0.036 | 0.157 | 0.561 | 0.264 | 0.000 | 0.0460 | 0.0333 | -0.1% | 0.351 |
| gbm-zero | 325 |  | 0.582 | 0.917 | 0.039 | 0.392 | 0.558 | 0.262 | 0.000 | 0.0461 | 0.0332 | +0.0% |  |

#### JPM, h = 60d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-zero | 108 | ⚠ | 0.495 | 0.912 | 0.026 | 0.086 | 0.599 | 0.270 | 0.000 | 0.0765 | 0.0556 | -3.9% | 0.017 |
| garch-zero | 108 | ⚠ | 0.488 | 0.913 | 0.027 | 0.086 | 0.600 | 0.271 | 0.000 | 0.0766 | 0.0558 | -3.8% | 0.019 |
| garch_earn-zero | 108 | ⚠ | 0.494 | 0.920 | 0.026 | 0.086 | 0.600 | 0.268 | 0.000 | 0.0766 | 0.0560 | -3.8% | 0.019 |
| block_bootstrap-zero | 108 | ⚠ | 0.502 | 0.905 | 0.032 | 0.249 | 0.598 | 0.271 | 0.001 | 0.0781 | 0.0580 | -2.0% | 0.016 |
| gbm_t-zero | 108 | ⚠ | 0.531 | 0.924 | 0.028 | 0.249 | 0.599 | 0.259 | 0.000 | 0.0794 | 0.0591 | -0.4% | 0.047 |
| bootstrap-zero | 108 | ⚠ | 0.539 | 0.927 | 0.026 | 0.249 | 0.598 | 0.256 | 0.000 | 0.0796 | 0.0594 | -0.1% | 0.250 |
| gbm-zero | 108 | ⚠ | 0.542 | 0.929 | 0.026 | 0.249 | 0.597 | 0.255 | 0.000 | 0.0797 | 0.0597 | +0.0% |  |
| jump-zero | 108 | ⚠ | 0.540 | 0.928 | 0.028 | 0.249 | 0.599 | 0.254 | 0.000 | 0.0799 | 0.0596 | +0.3% | 0.063 |

#### KO, h = 5d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch_earn-zero | 1301 |  | 0.547 | 0.902 | 0.048 | 0.696 | 0.532 | 0.274 | 0.000 | 0.0131 | 0.0086 | -2.8% | 0.000 |
| fhs-zero | 1301 |  | 0.532 | 0.894 | 0.048 | 0.696 | 0.529 | 0.280 | 0.000 | 0.0131 | 0.0085 | -2.8% | 0.000 |
| garch-zero | 1301 |  | 0.534 | 0.892 | 0.051 | 0.805 | 0.533 | 0.279 | 0.000 | 0.0131 | 0.0085 | -2.8% | 0.000 |
| block_bootstrap-zero | 1301 |  | 0.537 | 0.897 | 0.045 | 0.361 | 0.525 | 0.279 | 0.002 | 0.0132 | 0.0087 | -1.4% | 0.000 |
| gbm_t-zero | 1301 |  | 0.580 | 0.914 | 0.040 | 0.086 | 0.532 | 0.268 | 0.000 | 0.0133 | 0.0091 | -0.9% | 0.000 |
| jump-zero | 1301 |  | 0.574 | 0.914 | 0.039 | 0.064 | 0.529 | 0.269 | 0.000 | 0.0133 | 0.0091 | -0.8% | 0.000 |
| bootstrap-zero | 1301 |  | 0.578 | 0.919 | 0.038 | 0.033 | 0.528 | 0.267 | 0.000 | 0.0133 | 0.0092 | -0.8% | 0.000 |
| gbm-zero | 1301 |  | 0.617 | 0.920 | 0.039 | 0.064 | 0.530 | 0.258 | 0.000 | 0.0134 | 0.0097 | +0.0% |  |

#### KO, h = 20d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 325 |  | 0.542 | 0.907 | 0.033 | 0.392 | 0.554 | 0.276 | 0.002 | 0.0261 | 0.0184 | -1.7% | 0.000 |
| fhs-zero | 325 |  | 0.522 | 0.908 | 0.038 | 0.850 | 0.558 | 0.278 | 0.001 | 0.0261 | 0.0181 | -1.5% | 0.017 |
| garch-zero | 325 |  | 0.521 | 0.911 | 0.037 | 0.949 | 0.562 | 0.277 | 0.000 | 0.0262 | 0.0182 | -1.4% | 0.027 |
| garch_earn-zero | 325 |  | 0.536 | 0.915 | 0.035 | 0.747 | 0.560 | 0.270 | 0.000 | 0.0262 | 0.0185 | -1.1% | 0.056 |
| gbm_t-zero | 325 |  | 0.573 | 0.924 | 0.033 | 0.392 | 0.558 | 0.262 | 0.000 | 0.0264 | 0.0195 | -0.6% | 0.000 |
| bootstrap-zero | 325 |  | 0.584 | 0.928 | 0.029 | 0.258 | 0.555 | 0.261 | 0.000 | 0.0264 | 0.0197 | -0.4% | 0.000 |
| jump-zero | 325 |  | 0.579 | 0.933 | 0.029 | 0.258 | 0.555 | 0.260 | 0.000 | 0.0264 | 0.0196 | -0.4% | 0.001 |
| gbm-zero | 325 |  | 0.591 | 0.924 | 0.032 | 0.392 | 0.557 | 0.258 | 0.000 | 0.0265 | 0.0199 | +0.0% |  |

#### KO, h = 60d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 108 | ⚠ | 0.538 | 0.895 | 0.033 | 0.086 | 0.592 | 0.266 | 0.000 | 0.0439 | 0.0327 | -1.7% | 0.001 |
| fhs-zero | 108 | ⚠ | 0.519 | 0.910 | 0.029 | 0.086 | 0.596 | 0.265 | 0.000 | 0.0440 | 0.0325 | -1.6% | 0.056 |
| garch-zero | 108 | ⚠ | 0.524 | 0.911 | 0.029 | 0.086 | 0.599 | 0.264 | 0.000 | 0.0441 | 0.0327 | -1.3% | 0.113 |
| garch_earn-zero | 108 | ⚠ | 0.542 | 0.920 | 0.028 | 0.086 | 0.597 | 0.257 | 0.000 | 0.0443 | 0.0332 | -0.9% | 0.201 |
| gbm_t-zero | 108 | ⚠ | 0.555 | 0.915 | 0.032 | 0.249 | 0.593 | 0.253 | 0.000 | 0.0446 | 0.0345 | -0.3% | 0.005 |
| bootstrap-zero | 108 | ⚠ | 0.562 | 0.912 | 0.032 | 0.249 | 0.590 | 0.252 | 0.000 | 0.0446 | 0.0348 | -0.2% | 0.022 |
| gbm-zero | 108 | ⚠ | 0.565 | 0.916 | 0.032 | 0.249 | 0.591 | 0.250 | 0.000 | 0.0447 | 0.0350 | +0.0% |  |
| jump-zero | 108 | ⚠ | 0.570 | 0.915 | 0.033 | 0.249 | 0.590 | 0.250 | 0.000 | 0.0447 | 0.0349 | +0.1% | 0.635 |

#### XOM, h = 5d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| garch_earn-zero | 1301 |  | 0.507 | 0.910 | 0.045 | 0.361 | 0.528 | 0.284 | 0.000 | 0.0173 | 0.0122 | -2.3% | 0.001 |
| fhs-zero | 1301 |  | 0.510 | 0.901 | 0.046 | 0.515 | 0.525 | 0.286 | 0.001 | 0.0173 | 0.0121 | -2.3% | 0.001 |
| garch-zero | 1301 |  | 0.505 | 0.901 | 0.048 | 0.793 | 0.528 | 0.286 | 0.000 | 0.0173 | 0.0122 | -2.2% | 0.001 |
| block_bootstrap-zero | 1301 |  | 0.507 | 0.900 | 0.047 | 0.603 | 0.524 | 0.288 | 0.012 | 0.0175 | 0.0120 | -1.4% | 0.000 |
| gbm_t-zero | 1301 |  | 0.548 | 0.917 | 0.045 | 0.361 | 0.528 | 0.273 | 0.000 | 0.0176 | 0.0125 | -0.8% | 0.000 |
| jump-zero | 1301 |  | 0.548 | 0.912 | 0.043 | 0.239 | 0.527 | 0.273 | 0.000 | 0.0176 | 0.0125 | -0.7% | 0.000 |
| bootstrap-zero | 1301 |  | 0.551 | 0.917 | 0.041 | 0.114 | 0.526 | 0.272 | 0.000 | 0.0176 | 0.0126 | -0.6% | 0.000 |
| gbm-zero | 1301 |  | 0.579 | 0.925 | 0.042 | 0.148 | 0.527 | 0.265 | 0.000 | 0.0177 | 0.0132 | +0.0% |  |

#### XOM, h = 20d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 325 |  | 0.492 | 0.900 | 0.038 | 0.949 | 0.545 | 0.285 | 0.008 | 0.0351 | 0.0247 | -2.0% | 0.000 |
| fhs-zero | 325 |  | 0.498 | 0.916 | 0.039 | 0.392 | 0.544 | 0.282 | 0.007 | 0.0352 | 0.0247 | -1.7% | 0.003 |
| garch-zero | 325 |  | 0.493 | 0.913 | 0.039 | 0.392 | 0.546 | 0.282 | 0.002 | 0.0352 | 0.0249 | -1.6% | 0.006 |
| garch_earn-zero | 325 |  | 0.505 | 0.918 | 0.037 | 0.258 | 0.546 | 0.280 | 0.003 | 0.0352 | 0.0251 | -1.6% | 0.007 |
| gbm_t-zero | 325 |  | 0.563 | 0.928 | 0.035 | 0.558 | 0.546 | 0.268 | 0.001 | 0.0356 | 0.0260 | -0.4% | 0.001 |
| jump-zero | 325 |  | 0.565 | 0.930 | 0.034 | 0.392 | 0.545 | 0.266 | 0.001 | 0.0357 | 0.0264 | -0.3% | 0.005 |
| bootstrap-zero | 325 |  | 0.569 | 0.927 | 0.034 | 0.392 | 0.544 | 0.266 | 0.001 | 0.0357 | 0.0264 | -0.2% | 0.001 |
| gbm-zero | 325 |  | 0.574 | 0.929 | 0.034 | 0.392 | 0.545 | 0.264 | 0.001 | 0.0358 | 0.0268 | +0.0% |  |

#### XOM, h = 60d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 108 | ⚠ | 0.540 | 0.915 | 0.022 | 0.086 | 0.574 | 0.269 | 0.005 | 0.0582 | 0.0401 | -2.5% | 0.000 |
| garch-zero | 108 | ⚠ | 0.544 | 0.916 | 0.028 | 0.249 | 0.572 | 0.265 | 0.005 | 0.0589 | 0.0411 | -1.3% | 0.063 |
| fhs-zero | 108 | ⚠ | 0.550 | 0.917 | 0.026 | 0.249 | 0.570 | 0.265 | 0.009 | 0.0589 | 0.0410 | -1.3% | 0.068 |
| garch_earn-zero | 108 | ⚠ | 0.550 | 0.916 | 0.028 | 0.249 | 0.572 | 0.263 | 0.004 | 0.0590 | 0.0412 | -1.2% | 0.095 |
| gbm_t-zero | 108 | ⚠ | 0.589 | 0.939 | 0.020 | 0.018 | 0.571 | 0.251 | 0.001 | 0.0596 | 0.0431 | -0.2% | 0.190 |
| bootstrap-zero | 108 | ⚠ | 0.594 | 0.939 | 0.019 | 0.018 | 0.570 | 0.250 | 0.001 | 0.0596 | 0.0436 | -0.1% | 0.007 |
| gbm-zero | 108 | ⚠ | 0.596 | 0.943 | 0.018 | 0.018 | 0.570 | 0.249 | 0.001 | 0.0597 | 0.0436 | +0.0% |  |
| jump-zero | 108 | ⚠ | 0.594 | 0.943 | 0.017 | 0.018 | 0.570 | 0.247 | 0.000 | 0.0598 | 0.0439 | +0.2% | 0.109 |

#### SPY, h = 5d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-zero | 1301 |  | 0.492 | 0.912 | 0.044 | 0.296 | 0.539 | 0.284 | 0.000 | 0.0122 | 0.0084 | -5.1% | 0.000 |
| garch-zero | 1301 |  | 0.483 | 0.918 | 0.047 | 0.603 | 0.546 | 0.285 | 0.000 | 0.0122 | 0.0084 | -4.7% | 0.000 |
| garch_earn-zero | 1301 |  | 0.483 | 0.918 | 0.047 | 0.603 | 0.546 | 0.285 | 0.000 | 0.0122 | 0.0084 | -4.7% | 0.000 |
| block_bootstrap-zero | 1301 |  | 0.501 | 0.891 | 0.048 | 0.793 | 0.534 | 0.286 | 0.000 | 0.0126 | 0.0083 | -2.2% | 0.000 |
| jump-zero | 1301 |  | 0.559 | 0.909 | 0.046 | 0.515 | 0.535 | 0.269 | 0.000 | 0.0127 | 0.0088 | -1.3% | 0.000 |
| gbm_t-zero | 1301 |  | 0.544 | 0.902 | 0.055 | 0.455 | 0.542 | 0.272 | 0.000 | 0.0127 | 0.0087 | -1.1% | 0.000 |
| bootstrap-zero | 1301 |  | 0.569 | 0.911 | 0.045 | 0.361 | 0.536 | 0.267 | 0.000 | 0.0127 | 0.0088 | -1.1% | 0.000 |
| gbm-zero | 1301 |  | 0.602 | 0.915 | 0.048 | 0.696 | 0.537 | 0.258 | 0.000 | 0.0128 | 0.0092 | +0.0% |  |

#### SPY, h = 20d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-zero | 325 |  | 0.471 | 0.935 | 0.039 | 0.747 | 0.574 | 0.278 | 0.000 | 0.0244 | 0.0178 | -4.4% | 0.000 |
| garch-zero | 325 |  | 0.451 | 0.934 | 0.044 | 0.495 | 0.582 | 0.279 | 0.000 | 0.0246 | 0.0181 | -3.4% | 0.000 |
| garch_earn-zero | 325 |  | 0.451 | 0.934 | 0.044 | 0.495 | 0.582 | 0.279 | 0.000 | 0.0246 | 0.0181 | -3.4% | 0.000 |
| block_bootstrap-zero | 325 |  | 0.494 | 0.891 | 0.053 | 0.246 | 0.571 | 0.283 | 0.000 | 0.0248 | 0.0174 | -2.7% | 0.000 |
| jump-zero | 325 |  | 0.572 | 0.933 | 0.040 | 0.949 | 0.566 | 0.257 | 0.000 | 0.0253 | 0.0188 | -0.9% | 0.000 |
| gbm_t-zero | 325 |  | 0.552 | 0.926 | 0.045 | 0.661 | 0.573 | 0.262 | 0.000 | 0.0254 | 0.0188 | -0.6% | 0.003 |
| bootstrap-zero | 325 |  | 0.572 | 0.931 | 0.042 | 0.850 | 0.568 | 0.258 | 0.000 | 0.0254 | 0.0188 | -0.5% | 0.000 |
| gbm-zero | 325 |  | 0.579 | 0.934 | 0.042 | 0.949 | 0.568 | 0.255 | 0.000 | 0.0255 | 0.0192 | +0.0% |  |

#### SPY, h = 60d (origins 2001-01-16 to 2026-11-19)

| model | n_ind |  | cov50 | cov90 | VaR95 | kupiec_p | pit_mean | pit_sd | ks_p | CRPS | CRPS med | vs gbm-zero | DM p |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fhs-zero | 108 | ⚠ | 0.443 | 0.949 | 0.027 | 0.086 | 0.619 | 0.266 | 0.000 | 0.0427 | 0.0325 | -4.0% | 0.000 |
| block_bootstrap-zero | 108 | ⚠ | 0.450 | 0.911 | 0.038 | 0.518 | 0.618 | 0.273 | 0.000 | 0.0433 | 0.0327 | -2.7% | 0.000 |
| garch-zero | 108 | ⚠ | 0.426 | 0.949 | 0.030 | 0.249 | 0.628 | 0.266 | 0.000 | 0.0434 | 0.0333 | -2.3% | 0.004 |
| garch_earn-zero | 108 | ⚠ | 0.426 | 0.949 | 0.030 | 0.249 | 0.628 | 0.266 | 0.000 | 0.0434 | 0.0333 | -2.3% | 0.004 |
| jump-zero | 108 | ⚠ | 0.530 | 0.944 | 0.031 | 0.518 | 0.608 | 0.248 | 0.000 | 0.0443 | 0.0346 | -0.5% | 0.000 |
| bootstrap-zero | 108 | ⚠ | 0.524 | 0.944 | 0.032 | 0.518 | 0.610 | 0.250 | 0.000 | 0.0443 | 0.0346 | -0.3% | 0.001 |
| gbm_t-zero | 108 | ⚠ | 0.500 | 0.942 | 0.032 | 0.518 | 0.614 | 0.253 | 0.000 | 0.0444 | 0.0344 | -0.3% | 0.129 |
| gbm-zero | 108 | ⚠ | 0.525 | 0.945 | 0.032 | 0.518 | 0.610 | 0.249 | 0.000 | 0.0445 | 0.0347 | +0.0% |  |

### H. 2. Ranking across tickers

Mean over INTC, QCOM, MU, TXN, JPM, KO, XOM, SPY of the CRPS difference vs gbm-zero (equal weight), with mean cov90 and VaR95 rate.

#### h = 5d

| model | CRPS vs gbm-zero | cov90 | VaR95 | min n_ind |  |
|---|---:|---:|---:|---:|---|
| garch_earn-zero | -2.9% | 0.910 | 0.044 | 1301 |  |
| fhs-zero | -2.7% | 0.900 | 0.047 | 1301 |  |
| garch-zero | -2.6% | 0.900 | 0.049 | 1301 |  |
| block_bootstrap-zero | -1.2% | 0.894 | 0.048 | 1301 |  |
| gbm_t-zero | -0.6% | 0.904 | 0.048 | 1301 |  |
| jump-zero | -0.6% | 0.905 | 0.045 | 1301 |  |
| bootstrap-zero | -0.6% | 0.908 | 0.044 | 1301 |  |
| gbm-zero | +0.0% | 0.913 | 0.044 | 1301 |  |

#### h = 20d

| model | CRPS vs gbm-zero | cov90 | VaR95 | min n_ind |  |
|---|---:|---:|---:|---:|---|
| fhs-zero | -2.0% | 0.911 | 0.040 | 325 |  |
| garch_earn-zero | -1.9% | 0.920 | 0.038 | 325 |  |
| garch-zero | -1.8% | 0.911 | 0.042 | 325 |  |
| block_bootstrap-zero | -1.6% | 0.897 | 0.044 | 325 |  |
| gbm_t-zero | -0.4% | 0.919 | 0.039 | 325 |  |
| bootstrap-zero | -0.2% | 0.921 | 0.037 | 325 |  |
| jump-zero | -0.2% | 0.925 | 0.035 | 325 |  |
| gbm-zero | +0.0% | 0.922 | 0.037 | 325 |  |

#### h = 60d

| model | CRPS vs gbm-zero | cov90 | VaR95 | min n_ind |  |
|---|---:|---:|---:|---:|---|
| fhs-zero | -1.7% | 0.913 | 0.030 | 108 | ⚠ |
| block_bootstrap-zero | -1.6% | 0.899 | 0.035 | 108 | ⚠ |
| garch-zero | -1.3% | 0.912 | 0.032 | 108 | ⚠ |
| garch_earn-zero | -1.1% | 0.924 | 0.028 | 108 | ⚠ |
| gbm_t-zero | -0.2% | 0.924 | 0.031 | 108 | ⚠ |
| bootstrap-zero | -0.1% | 0.924 | 0.030 | 108 | ⚠ |
| gbm-zero | +0.0% | 0.926 | 0.030 | 108 | ⚠ |
| jump-zero | +0.1% | 0.927 | 0.028 | 108 | ⚠ |

### H. 3. Earnings windows (window 500)

Forecast windows (origin, origin + h] that contain an earnings reaction day vs those that do not.

#### INTC, h = 5d (98 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 97 | 1129 | ⚠ | 0.701 | 0.900 | 0.196 | 0.040 | 0.0547 | 0.0248 | 0.0317 | 0.0168 |
| bootstrap-zero | 97 | 1129 | ⚠ | 0.711 | 0.911 | 0.186 | 0.036 | 0.0542 | 0.0250 | 0.0304 | 0.0172 |
| fhs-zero | 97 | 1129 | ⚠ | 0.691 | 0.903 | 0.196 | 0.041 | 0.0553 | 0.0246 | 0.0294 | 0.0168 |
| garch-zero | 97 | 1129 | ⚠ | 0.680 | 0.908 | 0.206 | 0.043 | 0.0551 | 0.0246 | 0.0303 | 0.0169 |
| garch_earn-zero | 97 | 1129 | ⚠ | 0.856 | 0.908 | 0.072 | 0.043 | 0.0514 | 0.0246 | 0.0320 | 0.0169 |
| gbm-zero | 97 | 1129 | ⚠ | 0.691 | 0.919 | 0.196 | 0.035 | 0.0537 | 0.0251 | 0.0303 | 0.0178 |
| gbm_t-zero | 97 | 1129 | ⚠ | 0.701 | 0.906 | 0.196 | 0.041 | 0.0542 | 0.0250 | 0.0309 | 0.0172 |
| jump-zero | 97 | 1129 | ⚠ | 0.701 | 0.905 | 0.196 | 0.040 | 0.0543 | 0.0250 | 0.0305 | 0.0172 |

#### INTC, h = 20d (98 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 97 | 209 | ⚠ | 0.817 | 0.921 | 0.082 | 0.024 | 0.0684 | 0.0486 | 0.0411 | 0.0338 |
| bootstrap-zero | 97 | 209 | ⚠ | 0.858 | 0.927 | 0.075 | 0.024 | 0.0685 | 0.0493 | 0.0409 | 0.0353 |
| fhs-zero | 97 | 209 | ⚠ | 0.809 | 0.926 | 0.093 | 0.031 | 0.0692 | 0.0485 | 0.0405 | 0.0343 |
| garch-zero | 97 | 209 | ⚠ | 0.812 | 0.923 | 0.093 | 0.032 | 0.0690 | 0.0487 | 0.0406 | 0.0344 |
| garch_earn-zero | 97 | 209 | ⚠ | 0.861 | 0.923 | 0.077 | 0.032 | 0.0683 | 0.0487 | 0.0426 | 0.0344 |
| gbm-zero | 97 | 209 | ⚠ | 0.856 | 0.929 | 0.077 | 0.025 | 0.0684 | 0.0495 | 0.0413 | 0.0357 |
| gbm_t-zero | 97 | 209 | ⚠ | 0.853 | 0.927 | 0.080 | 0.026 | 0.0685 | 0.0493 | 0.0411 | 0.0354 |
| jump-zero | 97 | 209 | ⚠ | 0.861 | 0.928 | 0.075 | 0.024 | 0.0684 | 0.0494 | 0.0415 | 0.0357 |

#### INTC, h = 60d (98 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 97 | 5 | ⚠ | 0.881 | 0.871 | 0.046 | 0.032 | 0.0937 | 0.0828 | 0.0638 | 0.0595 |
| bootstrap-zero | 97 | 5 | ⚠ | 0.899 | 0.919 | 0.038 | 0.016 | 0.0947 | 0.0846 | 0.0657 | 0.0613 |
| fhs-zero | 97 | 5 | ⚠ | 0.887 | 0.903 | 0.047 | 0.016 | 0.0944 | 0.0834 | 0.0659 | 0.0602 |
| garch-zero | 97 | 5 | ⚠ | 0.884 | 0.903 | 0.049 | 0.016 | 0.0946 | 0.0838 | 0.0662 | 0.0615 |
| garch_earn-zero | 97 | 5 | ⚠ | 0.916 | 0.903 | 0.035 | 0.016 | 0.0947 | 0.0838 | 0.0672 | 0.0615 |
| gbm-zero | 97 | 5 | ⚠ | 0.897 | 0.919 | 0.042 | 0.016 | 0.0948 | 0.0849 | 0.0662 | 0.0615 |
| gbm_t-zero | 97 | 5 | ⚠ | 0.898 | 0.919 | 0.042 | 0.016 | 0.0946 | 0.0845 | 0.0659 | 0.0612 |
| jump-zero | 97 | 5 | ⚠ | 0.904 | 0.903 | 0.036 | 0.016 | 0.0948 | 0.0847 | 0.0666 | 0.0628 |

#### QCOM, h = 5d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 1139 | ⚠ | 0.684 | 0.924 | 0.153 | 0.038 | 0.0475 | 0.0236 | 0.0294 | 0.0159 |
| bootstrap-zero | 98 | 1139 | ⚠ | 0.704 | 0.939 | 0.143 | 0.032 | 0.0471 | 0.0238 | 0.0297 | 0.0168 |
| fhs-zero | 98 | 1139 | ⚠ | 0.622 | 0.928 | 0.163 | 0.035 | 0.0479 | 0.0233 | 0.0298 | 0.0163 |
| garch-zero | 98 | 1139 | ⚠ | 0.633 | 0.922 | 0.173 | 0.037 | 0.0479 | 0.0234 | 0.0298 | 0.0162 |
| garch_earn-zero | 98 | 1139 | ⚠ | 0.806 | 0.922 | 0.102 | 0.037 | 0.0455 | 0.0234 | 0.0306 | 0.0162 |
| gbm-zero | 98 | 1139 | ⚠ | 0.714 | 0.945 | 0.143 | 0.029 | 0.0467 | 0.0240 | 0.0291 | 0.0172 |
| gbm_t-zero | 98 | 1139 | ⚠ | 0.684 | 0.930 | 0.163 | 0.037 | 0.0471 | 0.0238 | 0.0294 | 0.0167 |
| jump-zero | 98 | 1139 | ⚠ | 0.694 | 0.935 | 0.143 | 0.032 | 0.0471 | 0.0237 | 0.0300 | 0.0167 |

#### QCOM, h = 20d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 211 | ⚠ | 0.832 | 0.937 | 0.079 | 0.038 | 0.0620 | 0.0462 | 0.0406 | 0.0333 |
| bootstrap-zero | 98 | 211 | ⚠ | 0.855 | 0.948 | 0.061 | 0.032 | 0.0619 | 0.0469 | 0.0422 | 0.0353 |
| fhs-zero | 98 | 211 | ⚠ | 0.824 | 0.938 | 0.069 | 0.031 | 0.0620 | 0.0461 | 0.0403 | 0.0338 |
| garch-zero | 98 | 211 | ⚠ | 0.824 | 0.937 | 0.071 | 0.031 | 0.0620 | 0.0460 | 0.0408 | 0.0340 |
| garch_earn-zero | 98 | 211 | ⚠ | 0.883 | 0.937 | 0.054 | 0.031 | 0.0615 | 0.0460 | 0.0421 | 0.0340 |
| gbm-zero | 98 | 211 | ⚠ | 0.860 | 0.949 | 0.061 | 0.031 | 0.0619 | 0.0469 | 0.0426 | 0.0354 |
| gbm_t-zero | 98 | 211 | ⚠ | 0.849 | 0.944 | 0.066 | 0.034 | 0.0620 | 0.0467 | 0.0421 | 0.0349 |
| jump-zero | 98 | 211 | ⚠ | 0.860 | 0.951 | 0.061 | 0.029 | 0.0620 | 0.0469 | 0.0421 | 0.0354 |

#### QCOM, h = 60d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 5 | ⚠ | 0.911 | 0.950 | 0.031 | 0.037 | 0.0891 | 0.0851 | 0.0656 | 0.0534 |
| bootstrap-zero | 98 | 5 | ⚠ | 0.932 | 0.950 | 0.024 | 0.037 | 0.0897 | 0.0860 | 0.0682 | 0.0558 |
| fhs-zero | 98 | 5 | ⚠ | 0.908 | 0.938 | 0.026 | 0.025 | 0.0896 | 0.0849 | 0.0664 | 0.0560 |
| garch-zero | 98 | 5 | ⚠ | 0.901 | 0.938 | 0.029 | 0.025 | 0.0896 | 0.0847 | 0.0661 | 0.0572 |
| garch_earn-zero | 98 | 5 | ⚠ | 0.921 | 0.938 | 0.024 | 0.025 | 0.0898 | 0.0847 | 0.0670 | 0.0572 |
| gbm-zero | 98 | 5 | ⚠ | 0.933 | 0.963 | 0.025 | 0.025 | 0.0897 | 0.0860 | 0.0679 | 0.0565 |
| gbm_t-zero | 98 | 5 | ⚠ | 0.928 | 0.963 | 0.027 | 0.025 | 0.0897 | 0.0863 | 0.0674 | 0.0563 |
| jump-zero | 98 | 5 | ⚠ | 0.932 | 0.963 | 0.023 | 0.025 | 0.0899 | 0.0861 | 0.0680 | 0.0566 |

#### MU, h = 5d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 1144 | ⚠ | 0.776 | 0.893 | 0.133 | 0.050 | 0.0593 | 0.0398 | 0.0412 | 0.0270 |
| bootstrap-zero | 98 | 1144 | ⚠ | 0.786 | 0.892 | 0.122 | 0.050 | 0.0594 | 0.0399 | 0.0415 | 0.0281 |
| fhs-zero | 98 | 1144 | ⚠ | 0.724 | 0.892 | 0.133 | 0.053 | 0.0601 | 0.0391 | 0.0435 | 0.0271 |
| garch-zero | 98 | 1144 | ⚠ | 0.724 | 0.898 | 0.133 | 0.049 | 0.0602 | 0.0391 | 0.0432 | 0.0270 |
| garch_earn-zero | 98 | 1144 | ⚠ | 0.867 | 0.898 | 0.071 | 0.049 | 0.0588 | 0.0391 | 0.0433 | 0.0270 |
| gbm-zero | 98 | 1144 | ⚠ | 0.786 | 0.895 | 0.122 | 0.050 | 0.0592 | 0.0399 | 0.0408 | 0.0283 |
| gbm_t-zero | 98 | 1144 | ⚠ | 0.765 | 0.891 | 0.133 | 0.051 | 0.0594 | 0.0399 | 0.0413 | 0.0277 |
| jump-zero | 98 | 1144 | ⚠ | 0.776 | 0.891 | 0.122 | 0.050 | 0.0594 | 0.0399 | 0.0413 | 0.0279 |

#### MU, h = 20d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 212 | ⚠ | 0.867 | 0.895 | 0.069 | 0.035 | 0.0830 | 0.0786 | 0.0566 | 0.0553 |
| bootstrap-zero | 98 | 212 | ⚠ | 0.883 | 0.908 | 0.061 | 0.033 | 0.0834 | 0.0789 | 0.0586 | 0.0564 |
| fhs-zero | 98 | 212 | ⚠ | 0.878 | 0.907 | 0.056 | 0.033 | 0.0819 | 0.0778 | 0.0554 | 0.0562 |
| garch-zero | 98 | 212 | ⚠ | 0.885 | 0.906 | 0.054 | 0.034 | 0.0821 | 0.0779 | 0.0561 | 0.0563 |
| garch_earn-zero | 98 | 212 | ⚠ | 0.911 | 0.906 | 0.051 | 0.034 | 0.0826 | 0.0779 | 0.0571 | 0.0563 |
| gbm-zero | 98 | 212 | ⚠ | 0.883 | 0.913 | 0.061 | 0.033 | 0.0836 | 0.0790 | 0.0586 | 0.0565 |
| gbm_t-zero | 98 | 212 | ⚠ | 0.883 | 0.910 | 0.061 | 0.034 | 0.0836 | 0.0790 | 0.0589 | 0.0562 |
| jump-zero | 98 | 212 | ⚠ | 0.888 | 0.914 | 0.056 | 0.031 | 0.0836 | 0.0791 | 0.0585 | 0.0568 |

#### MU, h = 60d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 97 | 6 | ⚠ | 0.854 | 0.859 | 0.056 | 0.014 | 0.1476 | 0.1563 | 0.1038 | 0.1076 |
| bootstrap-zero | 97 | 6 | ⚠ | 0.886 | 0.901 | 0.050 | 0.014 | 0.1481 | 0.1564 | 0.1064 | 0.1113 |
| fhs-zero | 97 | 6 | ⚠ | 0.875 | 0.930 | 0.044 | 0.000 | 0.1471 | 0.1565 | 0.1022 | 0.1115 |
| garch-zero | 97 | 6 | ⚠ | 0.873 | 0.915 | 0.045 | 0.000 | 0.1474 | 0.1566 | 0.1027 | 0.1097 |
| garch_earn-zero | 97 | 6 | ⚠ | 0.890 | 0.915 | 0.040 | 0.000 | 0.1475 | 0.1566 | 0.1032 | 0.1097 |
| gbm-zero | 97 | 6 | ⚠ | 0.889 | 0.915 | 0.049 | 0.000 | 0.1481 | 0.1561 | 0.1067 | 0.1108 |
| gbm_t-zero | 97 | 6 | ⚠ | 0.891 | 0.915 | 0.050 | 0.000 | 0.1481 | 0.1563 | 0.1062 | 0.1101 |
| jump-zero | 97 | 6 | ⚠ | 0.893 | 0.915 | 0.047 | 0.000 | 0.1483 | 0.1565 | 0.1065 | 0.1106 |

#### TXN, h = 5d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 1141 | ⚠ | 0.704 | 0.918 | 0.143 | 0.038 | 0.0372 | 0.0211 | 0.0273 | 0.0151 |
| bootstrap-zero | 98 | 1141 | ⚠ | 0.755 | 0.932 | 0.102 | 0.032 | 0.0369 | 0.0213 | 0.0265 | 0.0154 |
| fhs-zero | 98 | 1141 | ⚠ | 0.714 | 0.929 | 0.143 | 0.030 | 0.0372 | 0.0210 | 0.0276 | 0.0149 |
| garch-zero | 98 | 1141 | ⚠ | 0.714 | 0.926 | 0.143 | 0.032 | 0.0372 | 0.0210 | 0.0280 | 0.0148 |
| garch_earn-zero | 98 | 1141 | ⚠ | 0.888 | 0.926 | 0.051 | 0.032 | 0.0363 | 0.0210 | 0.0288 | 0.0148 |
| gbm-zero | 98 | 1141 | ⚠ | 0.755 | 0.936 | 0.102 | 0.033 | 0.0368 | 0.0214 | 0.0261 | 0.0158 |
| gbm_t-zero | 98 | 1141 | ⚠ | 0.755 | 0.934 | 0.102 | 0.035 | 0.0369 | 0.0213 | 0.0262 | 0.0153 |
| jump-zero | 98 | 1141 | ⚠ | 0.765 | 0.930 | 0.092 | 0.032 | 0.0369 | 0.0213 | 0.0266 | 0.0154 |

#### TXN, h = 20d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 211 | ⚠ | 0.865 | 0.915 | 0.038 | 0.037 | 0.0518 | 0.0407 | 0.0382 | 0.0301 |
| bootstrap-zero | 98 | 211 | ⚠ | 0.898 | 0.954 | 0.031 | 0.024 | 0.0521 | 0.0413 | 0.0388 | 0.0312 |
| fhs-zero | 98 | 211 | ⚠ | 0.880 | 0.948 | 0.043 | 0.025 | 0.0518 | 0.0404 | 0.0385 | 0.0300 |
| garch-zero | 98 | 211 | ⚠ | 0.872 | 0.951 | 0.048 | 0.025 | 0.0519 | 0.0405 | 0.0382 | 0.0301 |
| garch_earn-zero | 98 | 211 | ⚠ | 0.911 | 0.951 | 0.028 | 0.025 | 0.0520 | 0.0405 | 0.0399 | 0.0301 |
| gbm-zero | 98 | 211 | ⚠ | 0.901 | 0.955 | 0.031 | 0.025 | 0.0521 | 0.0413 | 0.0385 | 0.0317 |
| gbm_t-zero | 98 | 211 | ⚠ | 0.898 | 0.951 | 0.031 | 0.026 | 0.0520 | 0.0412 | 0.0384 | 0.0312 |
| jump-zero | 98 | 211 | ⚠ | 0.895 | 0.954 | 0.031 | 0.023 | 0.0521 | 0.0413 | 0.0387 | 0.0314 |

#### TXN, h = 60d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 5 | ⚠ | 0.893 | 0.921 | 0.033 | 0.032 | 0.0774 | 0.0806 | 0.0577 | 0.0688 |
| bootstrap-zero | 98 | 5 | ⚠ | 0.932 | 0.984 | 0.025 | 0.016 | 0.0783 | 0.0811 | 0.0593 | 0.0703 |
| fhs-zero | 98 | 5 | ⚠ | 0.925 | 0.952 | 0.029 | 0.016 | 0.0770 | 0.0805 | 0.0568 | 0.0706 |
| garch-zero | 98 | 5 | ⚠ | 0.924 | 0.952 | 0.031 | 0.016 | 0.0773 | 0.0809 | 0.0576 | 0.0710 |
| garch_earn-zero | 98 | 5 | ⚠ | 0.939 | 0.952 | 0.025 | 0.016 | 0.0777 | 0.0809 | 0.0585 | 0.0710 |
| gbm-zero | 98 | 5 | ⚠ | 0.931 | 0.984 | 0.027 | 0.016 | 0.0784 | 0.0812 | 0.0596 | 0.0698 |
| gbm_t-zero | 98 | 5 | ⚠ | 0.933 | 0.984 | 0.027 | 0.016 | 0.0783 | 0.0811 | 0.0595 | 0.0704 |
| jump-zero | 98 | 5 | ⚠ | 0.936 | 0.984 | 0.022 | 0.016 | 0.0785 | 0.0813 | 0.0592 | 0.0702 |

#### JPM, h = 5d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 1140 | ⚠ | 0.724 | 0.904 | 0.092 | 0.042 | 0.0287 | 0.0224 | 0.0204 | 0.0151 |
| bootstrap-zero | 98 | 1140 | ⚠ | 0.755 | 0.910 | 0.092 | 0.043 | 0.0290 | 0.0227 | 0.0232 | 0.0154 |
| fhs-zero | 98 | 1140 | ⚠ | 0.745 | 0.912 | 0.112 | 0.041 | 0.0280 | 0.0217 | 0.0200 | 0.0146 |
| garch-zero | 98 | 1140 | ⚠ | 0.745 | 0.911 | 0.102 | 0.041 | 0.0280 | 0.0217 | 0.0202 | 0.0146 |
| garch_earn-zero | 98 | 1140 | ⚠ | 0.847 | 0.911 | 0.061 | 0.041 | 0.0276 | 0.0217 | 0.0194 | 0.0146 |
| gbm-zero | 98 | 1140 | ⚠ | 0.765 | 0.918 | 0.092 | 0.039 | 0.0290 | 0.0229 | 0.0229 | 0.0160 |
| gbm_t-zero | 98 | 1140 | ⚠ | 0.755 | 0.904 | 0.092 | 0.046 | 0.0290 | 0.0226 | 0.0220 | 0.0152 |
| jump-zero | 98 | 1140 | ⚠ | 0.755 | 0.906 | 0.092 | 0.042 | 0.0289 | 0.0227 | 0.0224 | 0.0155 |

#### JPM, h = 20d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 211 | ⚠ | 0.857 | 0.909 | 0.043 | 0.047 | 0.0445 | 0.0438 | 0.0327 | 0.0303 |
| bootstrap-zero | 98 | 211 | ⚠ | 0.883 | 0.931 | 0.033 | 0.042 | 0.0456 | 0.0448 | 0.0351 | 0.0315 |
| fhs-zero | 98 | 211 | ⚠ | 0.875 | 0.928 | 0.043 | 0.034 | 0.0437 | 0.0429 | 0.0327 | 0.0292 |
| garch-zero | 98 | 211 | ⚠ | 0.875 | 0.928 | 0.043 | 0.036 | 0.0437 | 0.0430 | 0.0328 | 0.0293 |
| garch_earn-zero | 98 | 211 | ⚠ | 0.901 | 0.928 | 0.033 | 0.036 | 0.0436 | 0.0430 | 0.0328 | 0.0293 |
| gbm-zero | 98 | 211 | ⚠ | 0.885 | 0.929 | 0.033 | 0.042 | 0.0457 | 0.0450 | 0.0350 | 0.0318 |
| gbm_t-zero | 98 | 211 | ⚠ | 0.883 | 0.929 | 0.031 | 0.042 | 0.0453 | 0.0447 | 0.0347 | 0.0313 |
| jump-zero | 98 | 211 | ⚠ | 0.893 | 0.937 | 0.031 | 0.039 | 0.0455 | 0.0449 | 0.0353 | 0.0318 |

#### JPM, h = 60d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 5 | ⚠ | 0.899 | 0.929 | 0.033 | 0.036 | 0.0784 | 0.0688 | 0.0576 | 0.0454 |
| bootstrap-zero | 98 | 5 | ⚠ | 0.921 | 0.964 | 0.028 | 0.018 | 0.0800 | 0.0703 | 0.0593 | 0.0471 |
| fhs-zero | 98 | 5 | ⚠ | 0.905 | 0.946 | 0.027 | 0.018 | 0.0767 | 0.0679 | 0.0550 | 0.0462 |
| garch-zero | 98 | 5 | ⚠ | 0.907 | 0.946 | 0.029 | 0.018 | 0.0768 | 0.0676 | 0.0549 | 0.0461 |
| garch_earn-zero | 98 | 5 | ⚠ | 0.915 | 0.946 | 0.028 | 0.018 | 0.0768 | 0.0676 | 0.0549 | 0.0461 |
| gbm-zero | 98 | 5 | ⚠ | 0.923 | 0.964 | 0.027 | 0.018 | 0.0800 | 0.0703 | 0.0596 | 0.0480 |
| gbm_t-zero | 98 | 5 | ⚠ | 0.918 | 0.964 | 0.030 | 0.018 | 0.0797 | 0.0700 | 0.0590 | 0.0479 |
| jump-zero | 98 | 5 | ⚠ | 0.922 | 0.964 | 0.030 | 0.018 | 0.0803 | 0.0708 | 0.0594 | 0.0475 |

#### KO, h = 5d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 1140 | ⚠ | 0.765 | 0.904 | 0.102 | 0.041 | 0.0200 | 0.0123 | 0.0131 | 0.0082 |
| bootstrap-zero | 98 | 1140 | ⚠ | 0.796 | 0.927 | 0.102 | 0.033 | 0.0199 | 0.0124 | 0.0131 | 0.0087 |
| fhs-zero | 98 | 1140 | ⚠ | 0.735 | 0.905 | 0.112 | 0.044 | 0.0199 | 0.0121 | 0.0137 | 0.0080 |
| garch-zero | 98 | 1140 | ⚠ | 0.745 | 0.903 | 0.112 | 0.048 | 0.0199 | 0.0121 | 0.0139 | 0.0080 |
| garch_earn-zero | 98 | 1140 | ⚠ | 0.878 | 0.903 | 0.061 | 0.048 | 0.0198 | 0.0121 | 0.0137 | 0.0080 |
| gbm-zero | 98 | 1140 | ⚠ | 0.776 | 0.930 | 0.112 | 0.034 | 0.0200 | 0.0125 | 0.0132 | 0.0092 |
| gbm_t-zero | 98 | 1140 | ⚠ | 0.765 | 0.924 | 0.112 | 0.035 | 0.0200 | 0.0124 | 0.0131 | 0.0087 |
| jump-zero | 98 | 1140 | ⚠ | 0.765 | 0.924 | 0.102 | 0.035 | 0.0199 | 0.0124 | 0.0130 | 0.0087 |

#### KO, h = 20d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 211 | ⚠ | 0.837 | 0.936 | 0.056 | 0.023 | 0.0288 | 0.0236 | 0.0200 | 0.0167 |
| bootstrap-zero | 98 | 211 | ⚠ | 0.867 | 0.954 | 0.054 | 0.018 | 0.0290 | 0.0239 | 0.0217 | 0.0181 |
| fhs-zero | 98 | 211 | ⚠ | 0.849 | 0.937 | 0.056 | 0.028 | 0.0287 | 0.0237 | 0.0205 | 0.0164 |
| garch-zero | 98 | 211 | ⚠ | 0.862 | 0.935 | 0.056 | 0.027 | 0.0288 | 0.0237 | 0.0209 | 0.0165 |
| garch_earn-zero | 98 | 211 | ⚠ | 0.878 | 0.935 | 0.048 | 0.027 | 0.0290 | 0.0237 | 0.0214 | 0.0165 |
| gbm-zero | 98 | 211 | ⚠ | 0.867 | 0.948 | 0.054 | 0.023 | 0.0292 | 0.0240 | 0.0219 | 0.0185 |
| gbm_t-zero | 98 | 211 | ⚠ | 0.865 | 0.948 | 0.054 | 0.024 | 0.0291 | 0.0238 | 0.0216 | 0.0178 |
| jump-zero | 98 | 211 | ⚠ | 0.875 | 0.957 | 0.051 | 0.019 | 0.0291 | 0.0239 | 0.0218 | 0.0180 |

#### KO, h = 60d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 94 | 9 | ⚠ | 0.882 | 0.975 | 0.037 | 0.008 | 0.0439 | 0.0319 | 0.0324 | 0.0265 |
| bootstrap-zero | 94 | 9 | ⚠ | 0.899 | 0.983 | 0.036 | 0.008 | 0.0445 | 0.0330 | 0.0343 | 0.0277 |
| fhs-zero | 94 | 9 | ⚠ | 0.902 | 1.000 | 0.033 | 0.000 | 0.0440 | 0.0328 | 0.0324 | 0.0249 |
| garch-zero | 94 | 9 | ⚠ | 0.903 | 0.992 | 0.034 | 0.000 | 0.0441 | 0.0330 | 0.0326 | 0.0251 |
| garch_earn-zero | 94 | 9 | ⚠ | 0.914 | 0.992 | 0.032 | 0.000 | 0.0443 | 0.0330 | 0.0331 | 0.0251 |
| gbm-zero | 94 | 9 | ⚠ | 0.903 | 0.983 | 0.036 | 0.008 | 0.0446 | 0.0332 | 0.0346 | 0.0278 |
| gbm_t-zero | 94 | 9 | ⚠ | 0.902 | 0.992 | 0.036 | 0.008 | 0.0444 | 0.0330 | 0.0341 | 0.0278 |
| jump-zero | 94 | 9 | ⚠ | 0.903 | 0.983 | 0.037 | 0.008 | 0.0446 | 0.0332 | 0.0345 | 0.0281 |

#### XOM, h = 5d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 1139 | ⚠ | 0.776 | 0.909 | 0.133 | 0.040 | 0.0225 | 0.0171 | 0.0176 | 0.0117 |
| bootstrap-zero | 98 | 1139 | ⚠ | 0.796 | 0.925 | 0.122 | 0.034 | 0.0226 | 0.0172 | 0.0169 | 0.0124 |
| fhs-zero | 98 | 1139 | ⚠ | 0.755 | 0.911 | 0.143 | 0.039 | 0.0226 | 0.0169 | 0.0173 | 0.0119 |
| garch-zero | 98 | 1139 | ⚠ | 0.745 | 0.912 | 0.153 | 0.040 | 0.0226 | 0.0169 | 0.0177 | 0.0119 |
| garch_earn-zero | 98 | 1139 | ⚠ | 0.867 | 0.912 | 0.102 | 0.040 | 0.0224 | 0.0169 | 0.0176 | 0.0119 |
| gbm-zero | 98 | 1139 | ⚠ | 0.827 | 0.932 | 0.112 | 0.036 | 0.0227 | 0.0173 | 0.0173 | 0.0130 |
| gbm_t-zero | 98 | 1139 | ⚠ | 0.806 | 0.924 | 0.133 | 0.038 | 0.0226 | 0.0172 | 0.0168 | 0.0122 |
| jump-zero | 98 | 1139 | ⚠ | 0.786 | 0.921 | 0.133 | 0.036 | 0.0226 | 0.0172 | 0.0167 | 0.0122 |

#### XOM, h = 20d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 211 | ⚠ | 0.883 | 0.907 | 0.051 | 0.033 | 0.0361 | 0.0348 | 0.0269 | 0.0242 |
| bootstrap-zero | 98 | 211 | ⚠ | 0.908 | 0.933 | 0.048 | 0.030 | 0.0366 | 0.0355 | 0.0278 | 0.0261 |
| fhs-zero | 98 | 211 | ⚠ | 0.888 | 0.928 | 0.061 | 0.030 | 0.0363 | 0.0348 | 0.0262 | 0.0242 |
| garch-zero | 98 | 211 | ⚠ | 0.883 | 0.925 | 0.061 | 0.031 | 0.0363 | 0.0349 | 0.0264 | 0.0242 |
| garch_earn-zero | 98 | 211 | ⚠ | 0.898 | 0.925 | 0.054 | 0.031 | 0.0364 | 0.0349 | 0.0266 | 0.0242 |
| gbm-zero | 98 | 211 | ⚠ | 0.908 | 0.936 | 0.051 | 0.029 | 0.0367 | 0.0355 | 0.0283 | 0.0262 |
| gbm_t-zero | 98 | 211 | ⚠ | 0.908 | 0.933 | 0.051 | 0.031 | 0.0365 | 0.0354 | 0.0277 | 0.0254 |
| jump-zero | 98 | 211 | ⚠ | 0.908 | 0.937 | 0.051 | 0.029 | 0.0367 | 0.0354 | 0.0276 | 0.0259 |

#### XOM, h = 60d (99 reaction days)

| model | n_ind earn | n_ind no |  | cov90 earn | cov90 no | VaR95 earn | VaR95 no | CRPS earn | CRPS no | CRPSmed earn | CRPSmed no |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| block_bootstrap-zero | 98 | 5 | ⚠ | 0.912 | 0.948 | 0.022 | 0.017 | 0.0590 | 0.0539 | 0.0401 | 0.0399 |
| bootstrap-zero | 98 | 5 | ⚠ | 0.935 | 0.948 | 0.020 | 0.017 | 0.0603 | 0.0554 | 0.0437 | 0.0424 |
| fhs-zero | 98 | 5 | ⚠ | 0.912 | 0.948 | 0.027 | 0.017 | 0.0596 | 0.0549 | 0.0407 | 0.0419 |
| garch-zero | 98 | 5 | ⚠ | 0.910 | 0.948 | 0.029 | 0.017 | 0.0596 | 0.0552 | 0.0408 | 0.0430 |
| garch_earn-zero | 98 | 5 | ⚠ | 0.911 | 0.948 | 0.029 | 0.017 | 0.0597 | 0.0552 | 0.0410 | 0.0430 |
| gbm-zero | 98 | 5 | ⚠ | 0.940 | 0.948 | 0.019 | 0.017 | 0.0604 | 0.0555 | 0.0437 | 0.0426 |
| gbm_t-zero | 98 | 5 | ⚠ | 0.935 | 0.948 | 0.021 | 0.017 | 0.0603 | 0.0551 | 0.0430 | 0.0427 |
| jump-zero | 98 | 5 | ⚠ | 0.939 | 0.948 | 0.018 | 0.017 | 0.0605 | 0.0555 | 0.0439 | 0.0421 |

### H. 5. GARCH volatility cap

The cap (variance <= 25 x max(sample variance, conditional variance at the origin)) applies to every fit. Per forecast origin: share of non-stationary fits (persistence >= 0.999), mean share of simulated paths on which the cap bound, and share of origins where it bound on more than 1% of paths.

| ticker | window | model | origins | non-stationary fits | paths hit | origins >1% hit |
|---|---:|---|---:|---:|---:|---:|
| INTC | 500 | fhs-zero | 1301 | 0.079 | 0.003 | 0.077 |
| INTC | 500 | garch-zero | 1301 | 0.079 | 0.003 | 0.083 |
| INTC | 500 | garch_earn-zero | 1301 | 0.079 | 0.003 | 0.083 |
| JPM | 500 | fhs-zero | 1301 | 0.094 | 0.003 | 0.060 |
| JPM | 500 | garch-zero | 1301 | 0.094 | 0.003 | 0.078 |
| JPM | 500 | garch_earn-zero | 1301 | 0.094 | 0.003 | 0.078 |
| KO | 500 | fhs-zero | 1301 | 0.032 | 0.002 | 0.055 |
| KO | 500 | garch-zero | 1301 | 0.032 | 0.002 | 0.069 |
| KO | 500 | garch_earn-zero | 1301 | 0.032 | 0.002 | 0.069 |
| MU | 500 | fhs-zero | 1301 | 0.081 | 0.000 | 0.000 |
| MU | 500 | garch-zero | 1301 | 0.081 | 0.000 | 0.000 |
| MU | 500 | garch_earn-zero | 1301 | 0.081 | 0.000 | 0.000 |
| QCOM | 500 | fhs-zero | 1301 | 0.063 | 0.012 | 0.174 |
| QCOM | 500 | garch-zero | 1301 | 0.063 | 0.009 | 0.192 |
| QCOM | 500 | garch_earn-zero | 1301 | 0.063 | 0.009 | 0.192 |
| SPY | 500 | fhs-zero | 1301 | 0.131 | 0.004 | 0.173 |
| SPY | 500 | garch-zero | 1301 | 0.131 | 0.005 | 0.184 |
| SPY | 500 | garch_earn-zero | 1301 | 0.131 | 0.005 | 0.184 |
| TXN | 500 | fhs-zero | 1301 | 0.032 | 0.001 | 0.024 |
| TXN | 500 | garch-zero | 1301 | 0.032 | 0.002 | 0.048 |
| TXN | 500 | garch_earn-zero | 1301 | 0.032 | 0.002 | 0.048 |
| XOM | 500 | fhs-zero | 1301 | 0.021 | 0.002 | 0.041 |
| XOM | 500 | garch-zero | 1301 | 0.021 | 0.002 | 0.051 |
| XOM | 500 | garch_earn-zero | 1301 | 0.021 | 0.002 | 0.051 |
