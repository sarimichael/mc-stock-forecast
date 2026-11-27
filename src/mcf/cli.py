"""Command-line interface: ``mcf forecast ...``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from mcf import data, metrics, plots
from mcf.simulators import DRIFTS, GBM

DEFAULT_TICKER = "NVDA"
DEFAULT_HORIZONS = (5, 20, 60)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mcf", description="Monte Carlo stock price forecasting")
    sub = parser.add_subparsers(dest="command", required=True)

    f = sub.add_parser("forecast", help="simulate the price distribution over one or more horizons")
    f.add_argument("--ticker", default=DEFAULT_TICKER)
    f.add_argument("--horizon", type=int, nargs="+", default=list(DEFAULT_HORIZONS),
                   help="trading days ahead; one or more (default 5 20 60)")
    f.add_argument("--paths", type=int, default=10_000, help="number of simulated paths")
    f.add_argument("--strike", type=float, default=None, help="strike K for P(S_T > K); default S0")
    f.add_argument("--drift", choices=DRIFTS, default="historical")
    f.add_argument("--risk-free", type=float, default=0.04,
                   help="annual continuously compounded rate for --drift risk_free (default 0.04)")
    f.add_argument("--window", type=int, default=data.DEFAULT_WINDOW,
                   help=f"fit on the last N daily returns (default {data.DEFAULT_WINDOW}; 0 = all history)")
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
    horizons = sorted(set(args.horizon))
    if horizons[0] < 1:
        raise SystemExit("error: --horizon values must be positive")
    H = horizons[-1]

    prices = data.load_prices(ticker, start=args.start, cache_dir=args.cache_dir, refresh=args.refresh)
    hist = data.history_before(prices, args.asof)
    if len(hist) < 3:
        raise SystemExit(f"error: not enough price history for {ticker} before {args.asof}")

    origin = hist.index[-1]
    S0 = float(hist.iloc[-1])
    rets = data.log_returns(hist, window=args.window or None)
    model = GBM(drift=args.drift, risk_free_rate=args.risk_free).fit(rets)
    rng = np.random.default_rng(args.seed)
    paths = model.simulate(S0, H, args.paths, rng)  # one set of paths; read each horizon off it

    strike = S0 if args.strike is None else float(args.strike)
    bands = metrics.percentile_bands(paths)
    results = {}
    for h in horizons:
        terminal = paths[:, h]
        p_above, p_se = metrics.prob_above(terminal, strike)
        var_loss, var_pct = metrics.value_at_risk(terminal, S0, args.var_level)
        results[h] = {"percentiles": bands.loc[h], "p_above": p_above, "p_se": p_se,
                      "var": var_loss, "var_pct": var_pct}

    window_desc = f"last {model.n_obs_}" if args.window else f"all {model.n_obs_}"
    lines = [
        f"{ticker}  GBM (drift={args.drift})  origin {origin:%Y-%m-%d}  S0 = {S0:,.2f}",
        f"fit: {window_desc} daily log returns ({rets.index[0]:%Y-%m-%d} to {rets.index[-1]:%Y-%m-%d}), "
        f"vol {model.annual_volatility:.1%}/yr, drift mu {model.annual_drift:+.1%}/yr",
        f"simulation: {args.paths:,} paths, seed {args.seed}",
        "",
    ]
    colw = 18
    lines.append(f"{'horizon (trading days)':<24}" + "".join(f"{f'{h}d':>{colw}}" for h in horizons))
    for col in bands.columns:
        cells = "".join(
            f"{f'{results[h]['percentiles'][col]:,.2f} ({results[h]['percentiles'][col] / S0 - 1:+.1%})':>{colw}}"
            for h in horizons)
        lines.append(f"  {col:<22}{cells}")
    lines.append(f"  {f'P(S_T > {strike:,.2f})':<22}"
                 + "".join(f"{f'{results[h]['p_above']:.4f} ±{results[h]['p_se']:.4f}':>{colw}}" for h in horizons))
    lvl = f"{args.var_level:.0%} VaR (1 share)"
    lines.append(f"  {lvl:<22}"
                 + "".join(f"{f'{results[h]['var']:,.2f} ({results[h]['var_pct']:.1%})':>{colw}}" for h in horizons))
    lines.append("  (± is the Monte Carlo standard error)")

    files = []
    if not args.no_plots:
        outdir = Path(args.outdir)
        stem = f"{ticker}_{origin:%Y%m%d}_{args.drift}"
        title = f"{ticker} GBM ({args.drift} drift), forecast from {origin:%Y-%m-%d}"
        files.append(plots.fan_chart(bands, outdir / f"{stem}_h{H}_fan.png", title,
                                     history=hist.iloc[-2 * H:], paths=paths, marks=horizons))
        for h in horizons:
            files.append(plots.terminal_histogram(
                paths[:, h], S0, outdir / f"{stem}_h{h}_hist.png",
                f"{ticker} price after {h} trading days ({args.paths:,} paths)",
                strike=strike, var_loss=results[h]["var"], var_level=args.var_level))
        lines.append("")
        lines += [f"saved {p}" for p in files]

    print("\n".join(lines))
    return {"S0": S0, "origin": origin, "bands": bands, "horizons": horizons, "results": results,
            "strike": strike, "files": files, "model": model, "returns": rets}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "forecast":
        run_forecast(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
