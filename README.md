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

Defaults: ticker NVDA, horizons 5/20/60 trading days, fit on the last 500
daily log returns, historical drift, seed 42. For each horizon it prints
percentile bands (5/25/50/75/95) of the price, P(S_T > K) with its Monte Carlo
standard error, and the 95% Value-at-Risk of holding one share. It writes a fan
chart and one terminal-price histogram per horizon to `outputs/`. Downloads
are cached in `data/`. Comparison tickers: AMD, SMH.

Prices are yfinance adjusted closes, so NVDA's 4:1 (2021) and 10:1 (2024)
splits are already folded in. A warning is raised if any one-day move looks
like an unadjusted split, if trading days are missing, or if fewer than 250
returns are available.

Options: `--drift {historical,zero,risk_free}`, `--risk-free 0.04`,
`--window N` (0 = all history), `--seed`, `--asof YYYY-MM-DD` (forecast as of a
past date; only closes strictly before it are used), `--refresh` (ignore the
cache), `--no-plots`.

## Tests

```bash
pytest
```
