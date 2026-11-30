"""Command-line interface: ``mcf forecast ...``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from mcf import backtest, data, metrics, plots
from mcf.simulators import DRIFTS, FHS, GARCH, GBMT, MODELS, Bootstrap, MertonJump, make_simulator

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
    f.add_argument("--model", choices=MODELS, default="gbm", help="simulator (default gbm)")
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
    _add_garch_options(f)

    b = sub.add_parser("backtest", help="rolling-origin calibration backtest")
    b.add_argument("--ticker", default=DEFAULT_TICKER)
    b.add_argument("--horizon", type=int, nargs="+", default=list(DEFAULT_HORIZONS),
                   help="trading days ahead; one or more (default 5 20 60)")
    b.add_argument("--model", choices=MODELS, nargs="+", default=["gbm", "garch"],
                   help="simulators to compare (default: gbm garch)")
    b.add_argument("--drift", choices=DRIFTS, nargs="+", default=["historical"],
                   help="drift variants to compare (default: historical)")
    b.add_argument("--risk-free", type=float, default=0.04)
    b.add_argument("--window", type=int, default=data.DEFAULT_WINDOW, help="fit window in daily returns")
    b.add_argument("--step", type=int, default=5, help="trading days between forecast origins (default 5)")
    b.add_argument("--paths", type=int, default=2000, help="simulated paths per origin (default 2000)")
    b.add_argument("--seed", type=int, default=42)
    b.add_argument("--start", default=None, help="first origin date")
    b.add_argument("--end", default=None, help="last origin date")
    b.add_argument("--refresh", action="store_true")
    b.add_argument("--cache-dir", default=str(data.DEFAULT_CACHE_DIR))
    b.add_argument("--outdir", default="outputs")
    b.add_argument("--no-plots", action="store_true")
    _add_garch_options(b)
    return parser


def _add_garch_options(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("model options")
    g.add_argument("--dist", choices=("t", "normal"), default="t", help="GARCH shock distribution (default t)")
    g.add_argument("--asymmetric", action="store_true",
                   help="GJR-GARCH: negative shocks raise volatility more than positive ones")
    g.add_argument("--block-size", type=float, default=None,
                   help="block_bootstrap mean block length in days (default: round(window^(1/3)))")


GARCH_FAMILY = ("garch", "fhs")


def model_kwargs(model: str, args: argparse.Namespace) -> dict:
    """Constructor options from the command line that apply to ``model``."""
    if model in GARCH_FAMILY:
        return {"dist": args.dist, "asymmetric": args.asymmetric}
    if model == "block_bootstrap" and getattr(args, "block_size", None) is not None:
        return {"block_size": args.block_size}
    return {}


def _factory(model: str, drift: str, args: argparse.Namespace):
    kw = model_kwargs(model, args)
    return lambda: make_simulator(model, drift=drift, risk_free_rate=args.risk_free, **kw)


def model_label(model: str, args: argparse.Namespace) -> str:
    garch = f"{'GJR-' if args.asymmetric else ''}GARCH(1,1)-{args.dist}"
    labels = {
        "gbm": "GBM",
        "gbm_t": "GBM-t",
        "jump": "Merton jump-diffusion",
        "garch": garch,
        "fhs": f"FHS ({garch} volatility, bootstrapped residuals)",
        "bootstrap": "iid bootstrap",
        "block_bootstrap": "stationary block bootstrap",
    }
    return labels[model]


def describe_fit(model) -> str:
    if isinstance(model, GARCH):
        nu = f", nu {model.nu_:.1f}" if model.dist == "t" else ""
        conv = "" if model.converged_ else "  [optimizer did not converge]"
        cap = "  [non-stationary fit: volatility capped]" if model.capped_ else ""
        text = (f"next-day vol {model.annual_volatility:.1%}/yr, long-run vol "
                f"{model.long_run_annual_volatility:.1%}/yr, persistence {model.persistence:.3f}{nu}{conv}{cap}")
        if isinstance(model, FHS):
            text += f"\n     shocks resampled from {model.residuals_.size} standardized residuals"
        if model.drift == "historical":
            text += (f"\n     log drift {model.mean_log_return_ * model.periods_per_year:+.1%}/yr"
                     f"{_drift_caveat(model)}")
        return text
    if isinstance(model, MertonJump):
        text = (f"diffusion vol {model.sigma_d_ * np.sqrt(model.periods_per_year):.1%}/yr, "
                f"{model.jumps_per_year:.1f} jumps/yr ({model.n_jumps_} in window), "
                f"jump size {model.mu_j_:+.1%} ± {model.s_j_:.1%}, total vol {model.annual_volatility:.1%}/yr, "
                f"log drift {model.annual_log_drift:+.1%}/yr")
        if model.drift == "historical":
            text += _drift_caveat(model)
        return text
    if isinstance(model, Bootstrap):
        kind = (f"stationary bootstrap, mean block {model.block_size_:g} days" if model.block
                else "iid bootstrap")
        text = (f"{kind} of {model.n_obs_} returns: vol {model.annual_volatility:.1%}/yr, "
                f"log drift {model.annual_log_drift:+.1%}/yr")
        if model.drift == "historical":
            text += _drift_caveat(model)
        return text
    text = (f"vol {model.annual_volatility:.1%}/yr, log drift {model.annual_log_drift:+.1%}/yr "
            f"(arithmetic mu {model.annual_drift:+.1%}/yr)")
    if isinstance(model, GBMT):
        text += f", Student-t shocks nu {model.nu_:.1f}"
    if model.drift == "historical":
        text += _drift_caveat(model)
    return text


def _drift_caveat(model) -> str:
    """Historical drift is an estimate, and a noisy one: say how noisy."""
    return (f"\n     historical drift is a directional view: 1 s.e. of the fitted drift is "
            f"±{model.drift_standard_error:.1%}/yr")


def format_summary(summary) -> str:
    cols = ["n", "n_indep", "cov50", "cov90", "var_rate", "var_rate_indep", "kupiec_p", "pit_mean", "pit_sd",
            "ks_p", "crps"]
    heads = ["n", "n_ind", "cov50", "cov90", "VaR95", "VaR95ind", "kupiec_p", "pit_mean", "pit_sd", "ks_p", "CRPS"]
    target = ["", "", "0.50", "0.90", "0.05", "0.05", "(p)", "0.50", "0.289", "(p)", "lower"]
    w = 9
    lw = max(12, int(summary["model"].str.len().max()) + 2)
    lines = []
    for h, g in summary.groupby("horizon"):
        lines.append(f"{f'h = {h}d':<{lw + 2}}" + "".join(f"{c:>{w}}" for c in heads))
        for _, row in g.iterrows():
            cells = []
            for c in cols:
                v = row[c]
                if c in ("n", "n_indep"):
                    cells.append(f"{int(v):>{w}}")
                elif c == "crps":
                    cells.append(f"{v:>{w}.4f}")
                else:
                    cells.append(f"{v:>{w}.3f}")
            lines.append(f"  {row['model']:<{lw}}" + "".join(cells))
        lines.append(f"  {'target':<{lw}}" + "".join(f"{t:>{w}}" for t in target))
        lines.append("")
    return "\n".join(lines)


def run_backtest_cmd(args: argparse.Namespace) -> dict:
    ticker = args.ticker.upper()
    prices = data.load_prices(ticker, cache_dir=args.cache_dir, refresh=args.refresh)
    data.log_returns(prices)  # one pass of the gap / split / length checks on the full history
    models = {f"{m}-{d}": _factory(m, d, args) for m in args.model for d in args.drift}
    records = backtest.run_backtest(prices, models, horizons=args.horizon, window=args.window,
                                    step=args.step, n_paths=args.paths, seed=args.seed,
                                    start=args.start, end=args.end)
    summary = backtest.summarize(records, step=args.step)

    origins = records["origin"]
    lines = [
        f"{ticker} backtest: {', '.join(model_label(m, args) for m in args.model)}, fit window {args.window}, origins every {args.step} trading days, "
        f"{args.paths:,} paths, seed {args.seed}",
        f"origins {origins.min():%Y-%m-%d} to {origins.max():%Y-%m-%d} "
        f"({records['origin_idx'].nunique():,} origins; tests use non-overlapping origins only)",
        "",
        format_summary(summary),
    ]
    comparison = None
    if len(models) > 1:
        baseline = next(iter(models))
        comparison = backtest.compare_crps(records, step=args.step, baseline=baseline)
        lines.append(f"CRPS vs {baseline} (all origins; negative = better; Diebold-Mariano, HAC variance)")
        for _, row in comparison.iterrows():
            lines.append(f"  {row['model']:<20} h={int(row['horizon']):>3}d  {row['diff_pct']:+6.1f}%  "
                         f"p = {row['p_value']:.3f}  (n = {int(row['n'])}, HAC lag {int(row['hac_lag'])})")
        lines.append("")
    n_tests = 2 * len(summary) + (0 if comparison is None else len(comparison))
    flagged = summary.dropna(subset=["nonstationary"]).groupby("model")[["nonstationary", "nonconverged"]].max()
    for m, row in flagged.iterrows():
        if row["nonstationary"] > 0 or row["nonconverged"] > 0:
            lines.append(f"{m}: {row['nonstationary']:.1%} of fits non-stationary (volatility capped), "
                         f"{row['nonconverged']:.1%} did not converge")
    lines += [
        "cov50/cov90: share of realized prices inside the 25-75 / 5-95 bands. VaR95: share of",
        "losses beyond the 95% VaR over all origins; VaR95ind: the same on the non-overlapping",
        "origins that kupiec_p tests. pit_sd above 0.289 means bands too narrow. CRPS of S_T/S0.",
        f"kupiec_p / ks_p: a small p is evidence of miscalibration; p > 0.05 is only a failure to",
        f"reject (power is low with few non-overlapping origins), not evidence of calibration.",
        f"{n_tests} p-values are shown, none adjusted for multiple testing.",
    ]

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    stem = f"{ticker}_backtest_w{args.window}_s{args.step}"
    files = [outdir / f"{stem}_records.csv", outdir / f"{stem}_summary.csv"]
    records.to_csv(files[0], index=False)
    summary.to_csv(files[1], index=False)
    if not args.no_plots:
        files.append(plots.pit_histograms(records, outdir / f"{stem}_pit.png",
                                          f"{ticker} PIT histograms, all origins (flat = consistent with calibration)"))
        files.append(plots.calibration_curve(records, outdir / f"{stem}_calibration.png",
                                             f"{ticker} interval calibration, window {args.window}"))
    lines.append("")
    lines += [f"saved {p}" for p in files]
    print("\n".join(lines))
    return {"records": records, "summary": summary, "comparison": comparison, "files": files}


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
    model = _factory(args.model, args.drift, args)().fit(rets)
    label = model_label(args.model, args)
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
        f"{ticker}  {label} (drift={args.drift})  origin {origin:%Y-%m-%d}  S0 = {S0:,.2f}",
        f"fit: {window_desc} daily log returns ({rets.index[0]:%Y-%m-%d} to {rets.index[-1]:%Y-%m-%d})",
        f"     {describe_fit(model)}",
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
    lines.append("  (± is Monte Carlo error only; it excludes parameter and model uncertainty)")
    if args.asof:
        lines.append("  prices are split- and dividend-adjusted as of the download date, so S0, the")
        lines.append("  strike and the VaR are in adjusted units, not the prices traded at the time")

    files = []
    if not args.no_plots:
        outdir = Path(args.outdir)
        stem = f"{ticker}_{origin:%Y%m%d}_{args.model}_{args.drift}"
        title = f"{ticker} {label} ({args.drift} drift), forecast from {origin:%Y-%m-%d}"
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
    elif args.command == "backtest":
        run_backtest_cmd(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
