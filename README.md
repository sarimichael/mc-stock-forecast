# mc-stock-forecast

Probabilistic stock price forecasting with Monte Carlo simulation. The goal is
calibrated distributions of future prices, not point predictions of direction.

## Install

```bash
pip install -e ".[dev]"
```

## Usage

```bash
mcf forecast --ticker SNDK --horizon 20 --paths 10000 --strike 60
```

Prints percentile bands (5/25/50/75/95) of the terminal price, P(S_T > K) and
the 95% Value-at-Risk of holding one share over the horizon, and writes a fan
chart and a terminal-price histogram to `outputs/`. Downloads are cached in
`data/`.

Useful options: `--drift {historical,zero,risk_free}`, `--risk-free 0.04`,
`--seed 42`, `--asof YYYY-MM-DD` (forecast as of a past date; the model is fit
only on closes strictly before it), `--refresh` (ignore the cache).

## Tests

```bash
pytest
```
