# mc-stock-forecast
Probabilistic stock price forecasting with Monte Carlo. Goal: calibrated
distributions, NOT point predictions of direction.

- Python 3.11+, numpy, pandas, scipy, arch, yfinance, matplotlib, pytest
- Layout: src/mcf/{data,simulators,metrics,backtest,plots,cli}.py
- Every simulator: fit(log_returns) -> self; simulate(S0, horizon, n_paths, rng)
  -> array (n_paths, horizon+1)
- NO look-ahead: fit only on data strictly before the forecast date
- Seeded np.random.Generator everywhere; results reproducible
- Cache downloads in data/ (gitignored); outputs go to outputs/
- Default ticker NVDA (history since 1999). Always use split-adjusted
  prices: NVDA split 4:1 in 2021 and 10:1 in 2024. Comparison tickers
  AMD and SMH. Default fit window 500 trading days; horizons 5, 20, 60.
- Run pytest before every commit; small commits with clear messages
