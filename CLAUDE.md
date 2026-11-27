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
- Default ticker SNDK (trades only from 2025-02-24); comparison tickers MU, WDC.
  Never splice pre-2016 SanDisk data.
- Run pytest before every commit; small commits with clear messages
