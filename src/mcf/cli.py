"""Command-line interface: ``mcf forecast ...``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from mcf import data, metrics, plots
from mcf.simulators import DRIFTS, GBM


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mcf", description="Monte Carlo stock price forecasting")
    sub = parser.add_subparsers(dest="command", required=True)

    f = sub.add_parser("forecast", help="simulate the price distribution over a horizon")
    f.add_argument("--ticker", default="SNDK")
    f.add_argument("--horizon", type=int, default=20, help="trading days ahead (default 20)")
    f.add_argument("--paths", type=int, default=10_000, help="number of simulated paths")
    f.add_argument("--strike", type=float, default=None, help="strike K for P(S_T > K); default S0")
    f.add_argument("--drift", choices=DRIFTS, default="historical")
    f.add_argument("--risk-free", type=float, default=0.04,
                   help="annual continuously compounded rate for --drift risk_free (default 0.04)")
    f.add_argument("--seed", type=int, default=42)
    f.add_argument("--var-level", type=float, default=0.95)
    f.add_argument("--asof", default=None,
                   help="forecast date YYYY-MM-DD; fit uses only closes strictly before it")
    f.add_argument("--start", default=None, help="ignore prices before this date")
    f.add_argument("--refresh", action="store_true", help="re-download instead of using the cache")
    f.add_argument("--cache-dir", default=str(data.DEFAULT_CACHE_DIR))
    f.add_argument("--outdir", default="outputs")
    f.add_argument("--no-plots", action="store_true")
    return parser


def run_forecast(args: argparse.Namespace) -> dict:
    ticker = args.ticker.upper()
    prices = data.load_prices(ticker, start=args.start, cache_dir=args.cache_dir, refresh=args.refresh)
    hist = data.history_before(prices, args.asof)
    if len(hist) < 3:
        raise SystemExit(f"error: not enough price history for {ticker} before {args.asof}")

    origin = hist.index[-1]
    S0 = float(hist.iloc[-1])
    rets = data.log_returns(hist)
    model = GBM(drift=args.drift, risk_free_rate=args.risk_free).fit(rets)
    rng = np.random.default_rng(args.seed)
    paths = model.simulate(S0, args.horizon, args.paths, rng)
    terminal = paths[:, -1]

    strike = S0 if args.strike is None else float(args.strike)
    bands = metrics.percentile_bands(paths)
    p_above, p_se = metrics.prob_above(terminal, strike)
    var_loss, var_pct = metrics.value_at_risk(terminal, S0, args.var_level)

    lvl = f"{args.var_level:.0%}"
    lines = [
        f"{ticker}  GBM (drift={args.drift})  origin {origin:%Y-%m-%d}  S0 = {S0:,.2f}",
        f"fit: {model.n_obs_} daily log returns ({rets.index[0]:%Y-%m-%d} to {rets.index[-1]:%Y-%m-%d}), "
        f"vol {model.annual_volatility:.1%}/yr, drift mu {model.annual_drift:+.1%}/yr",
        f"simulation: {args.horizon} trading days, {args.paths:,} paths, seed {args.seed}",
        "",
        f"Terminal price percentiles (day {args.horizon}):",
    ]
    for col, val in bands.iloc[-1].items():
        lines.append(f"  {col:>4}  {val:>12,.2f}  ({val / S0 - 1:+.1%})")
    lines += [
        "",
        f"P(S_T > {strike:,.2f}) = {p_above:.4f}  (MC s.e. {p_se:.4f})",
        f"{lvl} VaR, 1 share over {args.horizon}d: {var_loss:,.2f}  ({var_pct:.1%} of S0)",
    ]

    files = []
    if not args.no_plots:
        outdir = Path(args.outdir)
        stem = f"{ticker}_{origin:%Y%m%d}_h{args.horizon}_{args.drift}"
        title = f"{ticker} GBM ({args.drift} drift), {args.horizon}-day forecast from {origin:%Y-%m-%d}"
        files.append(plots.fan_chart(bands, outdir / f"{stem}_fan.png", title,
                                     history=hist.iloc[-3 * args.horizon:], paths=paths))
        files.append(plots.terminal_histogram(terminal, S0, outdir / f"{stem}_hist.png",
                                              f"{ticker} terminal price, day {args.horizon} ({args.paths:,} paths)",
                                              strike=strike, var_loss=var_loss, var_level=args.var_level))
        lines.append("")
        lines += [f"saved {p}" for p in files]

    print("\n".join(lines))
    return {"S0": S0, "origin": origin, "bands": bands, "p_above": p_above,
            "var": var_loss, "strike": strike, "files": files, "model": model}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "forecast":
        run_forecast(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
