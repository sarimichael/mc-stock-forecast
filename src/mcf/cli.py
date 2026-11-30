"""Command-line interface: ``mcf forecast ...``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from mcf import backtest, data, metrics, plots
from mcf.simulators import (ALL_MODELS, DRIFTS, FHS, GARCH, GBMT, MODELS, Bootstrap, GARCHEarn,
                            GARCHEarnEmpirical, GARCHParamUncertainty, GARCHVolOfVol, MertonJump, make_simulator)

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
    f.add_argument("--model", choices=ALL_MODELS, default="garch", help="simulator (default garch)")
    f.add_argument("--drift", choices=DRIFTS, default="zero", help="drift (default zero)")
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
    b.add_argument("--model", choices=ALL_MODELS, nargs="+", default=["gbm", "garch"],
                   help="simulators to compare (default: gbm garch)")
    b.add_argument("--drift", choices=DRIFTS, nargs="+", default=["zero"],
                   help="drift variants to compare (default: zero)")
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

    st = sub.add_parser("study", help="all models x drifts on several tickers: main results, earnings split, "
                                      "window sensitivity and GARCH cap statistics")
    st.add_argument("--tickers", nargs="+", default=["NVDA", "AMD", "SMH"])
    st.add_argument("--earnings-tickers", nargs="*", default=["NVDA", "AMD"],
                    help="tickers to split by earnings windows (default NVDA AMD)")
    st.add_argument("--model", choices=ALL_MODELS, nargs="+", default=list(MODELS))
    st.add_argument("--drift", choices=DRIFTS, nargs="+", default=["historical", "zero"])
    st.add_argument("--risk-free", type=float, default=0.04)
    st.add_argument("--windows", type=int, nargs="+", default=[500, 1000, 2000],
                    help="fit windows; the first is the main one (default 500 1000 2000)")
    st.add_argument("--horizon", type=int, nargs="+", default=list(DEFAULT_HORIZONS))
    st.add_argument("--step", type=int, default=5)
    st.add_argument("--paths", type=int, default=2000)
    st.add_argument("--seed", type=int, default=42)
    st.add_argument("--workers", type=int, default=4)
    st.add_argument("--cache-dir", default=str(data.DEFAULT_CACHE_DIR))
    st.add_argument("--outdir", default="outputs/study")
    st.add_argument("--start", default=None,
                    help="first origin date of the main-window run (default: as soon as the window allows)")
    st.add_argument("--holdout", action="store_true",
                    help="run the frozen holdout tickers with the main study's settings (see RESULTS.md); "
                         "sets tickers, earnings tickers, zero drift, window 500, first origin and outdir")
    _add_garch_options(st)

    iv = sub.add_parser("iv", help="compare GARCH forecast vol with at-the-money implied vol from option chains")
    iv.add_argument("--ticker", default=DEFAULT_TICKER)
    iv.add_argument("--horizon", type=int, nargs="+", default=list(DEFAULT_HORIZONS))
    iv.add_argument("--window", type=int, default=data.DEFAULT_WINDOW)
    iv.add_argument("--paths", type=int, default=50_000)
    iv.add_argument("--seed", type=int, default=42)
    iv.add_argument("--risk-free", type=float, default=0.04)
    iv.add_argument("--cache-dir", default=str(data.DEFAULT_CACHE_DIR))
    iv.add_argument("--outdir", default="outputs/iv")
    _add_garch_options(iv)

    mt = sub.add_parser("multitest", help="Holm / Benjamini-Hochberg adjustment of every reported Diebold-Mariano "
                                          "test, and the development-vs-holdout chart")
    mt.add_argument("--study-dir", default="outputs/study")
    mt.add_argument("--holdout-dir", default="outputs/holdout")
    mt.add_argument("--extra", nargs="*", default=[],
                    help="NAME=DIR:BASELINE[:earnings]: backtest records (DIR/TICKER_records.csv.gz) of later "
                         "variants, compared against BASELINE (and within earnings windows with :earnings)")
    mt.add_argument("--window", type=int, default=data.DEFAULT_WINDOW)
    mt.add_argument("--step", type=int, default=5)
    mt.add_argument("--cache-dir", default=str(data.DEFAULT_CACHE_DIR))
    mt.add_argument("--outdir", default="outputs/multitest")
    mt.add_argument("--chart-dir", default="docs/img")

    ch = sub.add_parser("charts", help="README charts from mcf study / mcf iv outputs into docs/img/")
    ch.add_argument("--ticker", default=DEFAULT_TICKER)
    ch.add_argument("--study-dir", default="outputs/study")
    ch.add_argument("--iv-dir", default="outputs/iv")
    ch.add_argument("--window", type=int, default=data.DEFAULT_WINDOW)
    ch.add_argument("--paths", type=int, default=20_000)
    ch.add_argument("--seed", type=int, default=42)
    ch.add_argument("--cache-dir", default=str(data.DEFAULT_CACHE_DIR))
    ch.add_argument("--outdir", default="docs/img")
    _add_garch_options(ch)
    return parser


# Frozen out-of-sample tickers (RESULTS.md, "Holdout tickers"). Never used to choose a model or setting.
HOLDOUT_TICKERS = ("INTC", "QCOM", "MU", "TXN", "JPM", "KO", "XOM", "SPY")
HOLDOUT_NO_EARNINGS = ("SPY",)  # index ETF: no earnings dates, garch_earn is N/A
HOLDOUT_FIRST_ORIGIN = "2001-01-16"  # NVDA's first origin in the main study
# What the holdout run may differ from the main study in; everything else must be identical.
HOLDOUT_OVERRIDES = ("tickers", "earnings_tickers", "drift", "windows", "start", "outdir", "holdout")


def holdout_args(args: argparse.Namespace) -> argparse.Namespace:
    """The holdout study: the given study settings with only HOLDOUT_OVERRIDES replaced."""
    out = argparse.Namespace(**vars(args))
    out.tickers = list(HOLDOUT_TICKERS)
    out.earnings_tickers = [t for t in HOLDOUT_TICKERS if t not in HOLDOUT_NO_EARNINGS]
    out.drift = ["zero"]
    out.windows = [data.DEFAULT_WINDOW]
    out.start = HOLDOUT_FIRST_ORIGIN
    out.outdir = "outputs/holdout"
    out.holdout = True
    return out


def _add_garch_options(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("model options")
    g.add_argument("--dist", choices=("t", "normal"), default="t", help="GARCH shock distribution (default t)")
    g.add_argument("--asymmetric", action="store_true",
                   help="GJR-GARCH: negative shocks raise volatility more than positive ones")
    g.add_argument("--block-size", type=float, default=None,
                   help="block_bootstrap mean block length in days (default: round(window^(1/3)))")
    g.add_argument("--earn-scale", choices=("raw", "vol"), default=None,
                   help="garch_earn_emp: draw past earnings moves as they were (raw) or scaled to today's vol (vol)")
    g.add_argument("--vov", type=float, default=None,
                   help="garch_vov: sd of the log long-run variance level across paths (default: the model's)")


GARCH_FAMILY = ("garch", "garch_earn", "fhs", "garch_pu", "garch_vov", "garch_earn_emp")
EARNINGS_MODELS = ("garch_earn", "garch_earn_emp")


def earnings_context(ticker: str, prices, cache_dir) -> dict:
    """Earnings reaction days and trading calendar for ``garch_earn`` (no events if no dates exist)."""
    import warnings

    try:
        ann = data.load_earnings_dates(ticker, cache_dir=cache_dir)
    except Exception as exc:
        warnings.warn(f"{ticker}: no earnings dates ({exc}); garch_earn runs without earnings jumps")
        return {"earnings_days": pd.DatetimeIndex([]), "trading_days": prices.index, "history": _history(prices)}
    # announcements after the last close map onto weekdays beyond it
    cal = prices.index.append(pd.bdate_range(prices.index[-1] + pd.Timedelta(days=1), periods=400))
    return {"earnings_days": data.earnings_reaction_days(ann, cal), "trading_days": prices.index,
            "history": _history(prices)}


def _history(prices) -> pd.Series:
    """Daily log returns dated by the close they end at (garch_earn_emp reads only dates <= its origin)."""
    return np.log(prices).diff().dropna()


def model_kwargs(model: str, args: argparse.Namespace, context: dict | None = None) -> dict:
    """Constructor options from the command line (and earnings context) that apply to ``model``."""
    if model == "garch_earn":
        ctx = {k: v for k, v in (context or {}).items() if k != "history"}
        return {"dist": args.dist, "asymmetric": args.asymmetric, **ctx}
    if model == "garch_earn_emp":
        kw = {"dist": args.dist, "asymmetric": args.asymmetric, **(context or {})}
        if getattr(args, "earn_scale", None):
            kw["scale"] = args.earn_scale
        return kw
    if model == "garch_vov" and getattr(args, "vov", None) is not None:
        return {"dist": args.dist, "asymmetric": args.asymmetric, "vov": args.vov}
    if model in GARCH_FAMILY:
        return {"dist": args.dist, "asymmetric": args.asymmetric}
    if model == "block_bootstrap" and getattr(args, "block_size", None) is not None:
        return {"block_size": args.block_size}
    return {}


def _factory(model: str, drift: str, args: argparse.Namespace, context: dict | None = None):
    kw = model_kwargs(model, args, context)
    return lambda: make_simulator(model, drift=drift, risk_free_rate=args.risk_free, **kw)


def model_label(model: str, args: argparse.Namespace) -> str:
    garch = f"{'GJR-' if args.asymmetric else ''}GARCH(1,1)-{args.dist}"
    labels = {
        "gbm": "GBM",
        "gbm_t": "GBM-t",
        "jump": "Merton jump-diffusion",
        "garch": garch,
        "garch_earn": f"{garch} + earnings jumps",
        "fhs": f"FHS ({garch} volatility, bootstrapped residuals)",
        "bootstrap": "iid bootstrap",
        "block_bootstrap": "stationary block bootstrap",
        "garch_pu": f"{garch} with parameter uncertainty (block-bootstrap refits)",
        "garch_vov": f"{garch} with an uncertain long-run vol level",
        "garch_earn_emp": f"{garch} + earnings moves drawn from past earnings days",
    }
    return labels[model]


def describe_fit(model) -> str:
    if isinstance(model, GARCH):
        nu = f", nu {model.nu_:.1f}" if model.dist == "t" else ""
        conv = "" if model.converged_ else "  [optimizer did not converge]"
        cap = "  [non-stationary fit]" if not model.stationary_ else ""
        text = (f"next-day vol {model.annual_volatility:.1%}/yr, long-run vol "
                f"{model.long_run_annual_volatility:.1%}/yr, persistence {model.persistence:.3f}{nu}{conv}{cap}")
        if isinstance(model, GARCHEarnEmpirical) and model.empirical_:
            text += (f"\n     earnings moves drawn from {model.n_past_events} past earnings days "
                     f"({model.scale} scale)")
        elif isinstance(model, GARCHEarn):
            text += (f"\n     earnings jump ±{model.jump_vol:.1%} (from {model.n_events_} earnings days in the "
                     "fit window)")
        if isinstance(model, FHS):
            text += f"\n     shocks resampled from {model.residuals_.size} standardized residuals"
        if isinstance(model, GARCHParamUncertainty):
            text += (f"\n     parameters re-estimated on {model.n_batches} block-bootstrap resamples "
                     f"(mean block {model.block_size_:g} days), one per batch of paths")
        if isinstance(model, GARCHVolOfVol):
            text += f"\n     long-run variance level varies across paths: sd of its log {model.vov:g}"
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
            "ks_p", "crps", "crps_median"]
    heads = ["n", "n_ind", "cov50", "cov90", "VaR95", "VaR95ind", "kupiec_p", "pit_mean", "pit_sd", "ks_p", "CRPS",
             "CRPSmed"]
    target = ["", "", "0.50", "0.90", "0.05", "0.05", "(p)", "0.50", "0.289", "(p)", "lower", "lower"]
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
                elif c in ("crps", "crps_median"):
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
    ctx = earnings_context(ticker, prices, args.cache_dir) if set(EARNINGS_MODELS) & set(args.model) else None
    models = {f"{m}-{d}": _factory(m, d, args, ctx) for m in args.model for d in args.drift}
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
            lines.append(f"{m}: {row['nonstationary']:.1%} of fits non-stationary, "
                         f"{row['nonconverged']:.1%} did not converge")
    lines += [
        "cov50/cov90: share of realized prices inside the 25-75 / 5-95 bands. VaR95: share of",
        "losses beyond the 95% VaR over all origins; VaR95ind: the same on the non-overlapping",
        "origins that kupiec_p tests. pit_sd above 0.289 means bands too narrow. CRPS (mean, median) of log(S_T/S0).",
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


def _study_job(ticker: str, window: int, start, opts: dict) -> pd.DataFrame:
    """One (ticker, window) backtest of every model x drift; runs in a worker process."""
    import warnings

    args = argparse.Namespace(**opts)
    warnings.simplefilter("ignore")
    prices = data.load_prices(ticker, cache_dir=args.cache_dir)
    ctx = None
    if set(EARNINGS_MODELS) & set(args.model):
        # tickers without earnings dates (ETFs) get no events: never invent or guess dates
        ctx = (earnings_context(ticker, prices, args.cache_dir)
               if ticker in [t.upper() for t in args.earnings_tickers]
               else {"earnings_days": pd.DatetimeIndex([]), "trading_days": prices.index})
    models = {f"{m}-{d}": _factory(m, d, args, ctx) for m in args.model for d in args.drift}
    rec = backtest.run_backtest(prices, models, horizons=args.horizon, window=window, step=args.step,
                                n_paths=args.paths, seed=args.seed, start=start)
    rec.insert(0, "ticker", ticker)
    rec.insert(1, "window", window)
    return rec


def _fmt(v, kind: str) -> str:
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return ""
    if kind == "int":
        return f"{int(v)}"
    if kind == "pct":
        return f"{v:+.1f}%"
    if kind == "crps":
        return f"{v:.4f}"
    if kind == "p":
        return f"{v:.3f}"
    if kind == "rate":
        return f"{v:.3f}"
    return str(v)


def markdown_table(df: pd.DataFrame, cols: list[tuple[str, str, str]]) -> str:
    """Markdown table; ``cols`` are (column, header, kind) with kind in int/pct/crps/p/rate/str."""
    head = "| " + " | ".join(h for _, h, _ in cols) + " |"
    sep = "|" + "|".join("---:" if k not in ("str",) else "---" for _, _, k in cols) + "|"
    rows = ["| " + " | ".join(_fmt(r[c], k) for c, _, k in cols) + " |" for _, r in df.iterrows()]
    return "\n".join([head, sep, *rows])


def _flag(n_indep) -> str:
    return "⚠" if n_indep < backtest.LOW_N_INDEP else ""


def run_study(args: argparse.Namespace) -> dict:
    """Main results, earnings split, window sensitivity and cap statistics; writes outputs/study/."""
    import math
    from concurrent.futures import ProcessPoolExecutor

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    tickers = [t.upper() for t in args.tickers]
    earn_tickers = [t.upper() for t in args.earnings_tickers if t.upper() in tickers]
    windows = list(dict.fromkeys(args.windows))
    main_w, max_w = windows[0], max(windows)
    prices = {t: data.load_prices(t, cache_dir=args.cache_dir) for t in tickers}  # fill the cache once
    earnings = {t: data.load_earnings_dates(t, cache_dir=args.cache_dir) for t in earn_tickers}

    jobs = []
    for t in tickers:
        jobs.append((t, main_w, args.start))
        # sensitivity runs start where every window has history, on the main run's origin grid
        s_idx = main_w + math.ceil((max_w - main_w) / args.step) * args.step
        for w in windows[1:]:
            if s_idx < len(prices[t]) - min(args.horizon):
                s = prices[t].index[s_idx]
                jobs.append((t, w, max(s, pd.Timestamp(args.start)) if args.start else s))
    opts = vars(args).copy()
    opts.pop("func", None)
    records = {}
    if args.workers > 1:
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(_study_job, t, w, st, opts): (t, w) for t, w, st in jobs}
            for f, key in futs.items():
                records[key] = f.result()
    else:
        for t, w, st in jobs:
            records[(t, w)] = _study_job(t, w, st, opts)
    for (t, w), rec in records.items():
        rec.to_csv(outdir / f"{t}_w{w}_records.csv.gz", index=False)

    baseline = f"{args.model[0]}-{args.drift[0]}"
    out = ["# Study tables", "",
           f"Models: {', '.join(args.model)}; drifts: {', '.join(args.drift)}; origins every {args.step} "
           f"trading days; {args.paths:,} paths; seed {args.seed}. ⚠ = fewer than {backtest.LOW_N_INDEP} "
           "non-overlapping origins.", ""]

    # 1. main results (main window, all origins)
    mains, comps = [], []
    for t in tickers:
        rec = records[(t, main_w)]
        summ = backtest.summarize(rec, args.step)
        comp = backtest.compare_crps(rec, args.step, baseline)
        summ = summ.merge(comp[["model", "horizon", "diff_pct", "p_value"]], on=["model", "horizon"], how="left")
        summ.loc[summ["model"] == baseline, "diff_pct"] = 0.0
        summ.insert(0, "ticker", t)
        summ["flag"] = summ["n_indep"].map(_flag)
        mains.append(summ)
        comp.insert(0, "ticker", t)
        comps.append(comp)
    main = pd.concat(mains, ignore_index=True)
    main.to_csv(outdir / "main_summary.csv", index=False)
    cols = [("model", "model", "str"), ("n_indep", "n_ind", "int"), ("flag", "", "str"),
            ("cov50", "cov50", "rate"), ("cov90", "cov90", "rate"), ("var_rate", "VaR95", "rate"),
            ("kupiec_p", "kupiec_p", "p"), ("christ_ind_p", "Chr ind p", "p"), ("christ_cc_p", "Chr cc p", "p"),
            ("pit_mean", "pit_mean", "rate"), ("pit_sd", "pit_sd", "rate"),
            ("ks_p", "ks_p", "p"), ("crps", "CRPS", "crps"), ("crps_median", "CRPS med", "crps"),
            ("diff_pct", f"vs {baseline}", "pct"),
            ("p_value", "DM p", "p")]
    out += [f"## 1. Main results (window {main_w}, all origins)", "",
            "Targets: cov50 0.50, cov90 0.90, VaR95 0.05, pit_mean 0.50, pit_sd 0.289. Chr ind / cc p: "
            "Christoffersen independence and conditional-coverage tests of the 95% VaR breaches (non-overlapping "
            "origins, time order). `vs` is the mean CRPS "
            f"difference against {baseline} (negative = better); DM p is the Diebold-Mariano HAC p-value. "
            "CRPS is scored on log(S_T / S0); CRPS med is the median over origins.", ""]
    for t in tickers:
        for h in sorted(main["horizon"].unique()):
            g = main[(main["ticker"] == t) & (main["horizon"] == h)].sort_values("crps")
            span = records[(t, main_w)]
            out += [f"### {t}, h = {h}d (origins {span['origin'].min():%Y-%m-%d} to {span['origin'].max():%Y-%m-%d})",
                    "", markdown_table(g, cols), ""]

    # ranking across tickers
    rank = (main.groupby(["horizon", "model"])
            .agg(mean_diff_pct=("diff_pct", "mean"), mean_cov90=("cov90", "mean"), mean_var=("var_rate", "mean"),
                 min_n_indep=("n_indep", "min"))
            .reset_index().sort_values(["horizon", "mean_diff_pct"]))
    rank["flag"] = rank["min_n_indep"].map(_flag)
    rank.to_csv(outdir / "ranking.csv", index=False)
    out += ["## 2. Ranking across tickers", "",
            f"Mean over {', '.join(tickers)} of the CRPS difference vs {baseline} (equal weight), with mean "
            "cov90 and VaR95 rate.", ""]
    for h in sorted(rank["horizon"].unique()):
        g = rank[rank["horizon"] == h]
        out += [f"### h = {h}d", "", markdown_table(g, [
            ("model", "model", "str"), ("mean_diff_pct", f"CRPS vs {baseline}", "pct"),
            ("mean_cov90", "cov90", "rate"), ("mean_var", "VaR95", "rate"),
            ("min_n_indep", "min n_ind", "int"), ("flag", "", "str")]), ""]

    # 3. earnings split
    out += [f"## 3. Earnings windows (window {main_w})", "",
            "Forecast windows (origin, origin + h] that contain an earnings reaction day vs those that do not.", ""]
    splits = []
    for t in earn_tickers:
        rec = records[(t, main_w)]
        ann = earnings[t]
        react = data.earnings_reaction_days(ann, prices[t].index)
        rec = backtest.flag_event_windows(rec, prices[t].index, react, covered=(ann.min(), ann.max()))
        sp = backtest.split_summary(rec, args.step)
        sp.insert(0, "ticker", t)
        splits.append(sp)
        wide = sp.pivot_table(index=["model", "horizon"], columns="earnings",
                              values=["n_indep", "cov90", "var_rate", "crps", "crps_median"]).reset_index()
        wide.columns = [a if not b and b is not False else f"{a}_{'yes' if b else 'no'}" for a, b in wide.columns]
        wide["flag"] = [("⚠" if min(a, b) < backtest.LOW_N_INDEP else "")
                        for a, b in zip(wide["n_indep_yes"], wide["n_indep_no"])]
        for h in sorted(wide["horizon"].unique()):
            g = wide[wide["horizon"] == h].sort_values("model")
            out += [f"### {t}, h = {h}d ({len(react)} reaction days)", "", markdown_table(g, [
                ("model", "model", "str"), ("n_indep_yes", "n_ind earn", "int"), ("n_indep_no", "n_ind no", "int"),
                ("flag", "", "str"), ("cov90_yes", "cov90 earn", "rate"), ("cov90_no", "cov90 no", "rate"),
                ("var_rate_yes", "VaR95 earn", "rate"), ("var_rate_no", "VaR95 no", "rate"),
                ("crps_yes", "CRPS earn", "crps"), ("crps_no", "CRPS no", "crps"),
                ("crps_median_yes", "CRPSmed earn", "crps"), ("crps_median_no", "CRPSmed no", "crps")]), ""]
    if splits:
        pd.concat(splits, ignore_index=True).to_csv(outdir / "earnings_split.csv", index=False)

    # 4. window sensitivity
    sens_all = []
    if len(windows) > 1:
        out += ["## 4. Fit-window sensitivity (common origins)", ""]
        for t in tickers:
            recs = {w: records[(t, w)] for w in windows if (t, w) in records}
            if len(recs) < 2:
                continue
            sens = backtest.window_sensitivity(recs, args.step)
            sens.insert(0, "ticker", t)
            sens_all.append(sens)
            first = recs[windows[-1]]["origin"].min()
            for metric, kind, title in (("crps", "crps", "CRPS"), ("crps_median", "crps", "median CRPS"),
                                        ("cov90", "rate", "cov90"),
                                        ("var_rate", "rate", "VaR95 rate")):
                wide = sens.pivot_table(index="model", columns=["horizon", "window"], values=metric)
                n_ind = sens.groupby("horizon")["n_indep"].min()
                wide.columns = [f"h{h}/w{w}" for h, w in wide.columns]
                wide = wide.reset_index()
                c = [("model", "model", "str")] + [(x, x, kind) for x in wide.columns if x != "model"]
                note = ", ".join(f"h{h}: n_ind {int(n)}{' ⚠' if n < backtest.LOW_N_INDEP else ''}"
                                 for h, n in n_ind.items())
                out += [f"### {t}: {title} by horizon / window (origins from {first:%Y-%m-%d}; {note})", "",
                        markdown_table(wide, c), ""]
        if sens_all:
            pd.concat(sens_all, ignore_index=True).to_csv(outdir / "window_sensitivity.csv", index=False)
        wcomp = []
        for t in tickers:
            recs = {w: records[(t, w)] for w in windows if (t, w) in records}
            if len(recs) > 1:
                c = backtest.compare_windows(recs, args.step, baseline=main_w)
                c.insert(0, "ticker", t)
                wcomp.append(c)
        if wcomp:
            wc = pd.concat(wcomp, ignore_index=True).sort_values(["model", "horizon", "window", "ticker"])
            wc.to_csv(outdir / "window_comparison.csv", index=False)
            out += [f"### Windows vs {main_w} days: paired CRPS (common origins, Diebold-Mariano HAC)", "",
                    "Negative = the longer window scores better than the main window.", "",
                    markdown_table(wc, [("model", "model", "str"), ("horizon", "h", "int"), ("window", "window", "int"),
                                        ("ticker", "ticker", "str"), ("n", "n", "int"),
                                        ("diff_pct", f"CRPS vs w{main_w}", "pct"), ("p_value", "DM p", "p")]), ""]

    # 5. cap statistics
    caps = []
    for (t, w), rec in sorted(records.items()):
        c = backtest.cap_summary(rec)
        if len(c):
            c.insert(0, "window", w)
            c.insert(0, "ticker", t)
            caps.append(c)
    if caps:
        cap = pd.concat(caps, ignore_index=True)
        cap.to_csv(outdir / "cap_summary.csv", index=False)
        out += ["## 5. GARCH volatility cap", "",
                "The cap (variance <= 25 x max(sample variance, conditional variance at the origin)) applies to "
                "every fit. Per forecast origin: share of non-stationary fits (persistence >= 0.999), mean share "
                "of simulated paths on which the cap bound, and share of origins where it bound on more than 1% "
                "of paths.", "", markdown_table(cap, [
                    ("ticker", "ticker", "str"), ("window", "window", "int"), ("model", "model", "str"),
                    ("origins", "origins", "int"), ("nonstationary_fits", "non-stationary fits", "rate"),
                    ("paths_hit", "paths hit", "rate"), ("origins_gt1pct", "origins >1% hit", "rate")]), ""]

    (outdir / "tables.md").write_text("\n".join(out))
    print("\n".join(out))
    return {"records": records, "main": main, "ranking": rank, "dir": outdir}


def run_iv(args: argparse.Namespace) -> dict:
    """GARCH-t (and garch_earn) forecast vol vs ATM implied vol; options-implied earnings move."""
    ticker = args.ticker.upper()
    chains, spot, quoted = data.download_option_chains(ticker)
    prices = data.load_prices(ticker, cache_dir=args.cache_dir)
    last_close = prices.index[-1]
    S0 = float(prices.iloc[-1])
    rets = data.log_returns(prices, window=args.window)
    args.drift = "zero"
    ctx = earnings_context(ticker, prices, args.cache_dir)
    garch = _factory("garch", "zero", args)().fit(rets)
    earn = _factory("garch_earn", "zero", args, ctx)().fit(rets)

    exp = pd.DataFrame({"expiry": sorted(chains["expiry"].unique())})
    exp["h"] = [data.trading_days_between(last_close, e) for e in exp["expiry"]]
    close = (exp["expiry"] + pd.Timedelta(hours=16)).dt.tz_localize(data.MARKET_TZ)
    exp["T"] = (close - quoted).dt.total_seconds() / (365 * 86400)
    exp = exp[(exp["h"] >= 1) & (exp["T"] > 0)].reset_index(drop=True)
    exp["atm_iv"] = [metrics.atm_implied_vol(chains[chains["expiry"] == e], spot, T, args.risk_free)
                     for e, T in zip(exp["expiry"], exp["T"])]
    exp = exp[np.isfinite(exp["atm_iv"])].reset_index(drop=True)
    exp["iv_sd"] = exp["atm_iv"] * np.sqrt(exp["T"])

    H = int(max(exp["h"].max(), max(args.horizon)))
    sims = {}
    for name, m in (("garch", garch), ("garch_earn", earn)):
        paths = m.simulate(S0, H, args.paths, np.random.default_rng(args.seed))
        sims[name] = np.log(paths / S0).std(axis=0)
    rows = []
    for target in args.horizon:
        e = exp.iloc[(exp["h"] - target).abs().argmin()]
        h = int(e["h"])
        rows.append({"target": target, "expiry": e["expiry"], "h": h, "cal_days": e["T"] * 365,
                     "atm_iv": e["atm_iv"], "iv_sd": e["iv_sd"],
                     "garch_sd": sims["garch"][h], "earn_sd": sims["garch_earn"][h],
                     "garch_ann": sims["garch"][h] * np.sqrt(252 / h),
                     "ratio": sims["garch"][h] / e["iv_sd"], "ratio_earn": sims["garch_earn"][h] / e["iv_sd"]})
    table = pd.DataFrame(rows)

    react = ctx["earnings_days"]
    upcoming = react[react > last_close]
    event = None
    if len(upcoming):
        d = upcoming[0]
        h_e = data.trading_days_between(last_close, d)
        before, after = exp[exp["expiry"] < d], exp[exp["expiry"] >= d]
        if h_e <= max(args.horizon) and len(before) and len(after):
            b_, a_ = before.iloc[-1], after.iloc[0]
            ca = chains[(chains["expiry"] == a_["expiry"])]
            k = ca["strike"].iloc[(ca["strike"] - spot).abs().argmin()]
            q = ca[ca["strike"] == k]
            straddle = float(((q["bid"] + q["ask"]) / 2).sum())
            past = prices.index[prices.index.isin(react)][-8:]
            moves = np.log(prices / prices.shift(1)).loc[past]
            i_after = int(after.index[0])
            event = {"reaction_day": d, "h": h_e, "before": b_["expiry"], "iv_before": b_["atm_iv"],
                     "after": a_["expiry"], "iv_after": a_["atm_iv"],
                     "implied_move": metrics.event_move_forward_variance(exp["T"], exp["atm_iv"], i_after),
                     "implied_move_flat": metrics.event_implied_move(b_["atm_iv"], b_["T"], a_["atm_iv"], a_["T"]),
                     "straddle_pct": straddle / spot, "model_jump": earn.jump_vol,
                     "past_abs_move": float(moves.abs().mean()), "past_sd": float(np.sqrt((moves**2).mean())),
                     "n_past": len(past)}

    lines = [f"{ticker} implied vs GARCH-t forecast volatility (quotes {quoted:%Y-%m-%d %H:%M} New York, spot "
             f"{spot:,.2f}; model fit on {garch.n_obs_} returns to {last_close:%Y-%m-%d}, zero drift, "
             f"{args.paths:,} paths)", "",
             markdown_table(table, [
                 ("target", "target h", "int"), ("expiry", "expiry", "str"), ("h", "trading days", "int"),
                 ("atm_iv", "ATM IV (ann.)", "rate"), ("iv_sd", "IV sd to expiry", "rate"),
                 ("garch_sd", "GARCH-t sd", "rate"), ("earn_sd", "garch_earn sd", "rate"),
                 ("garch_ann", "GARCH-t ann. vol", "rate"), ("ratio", "GARCH/IV", "rate"),
                 ("ratio_earn", "garch_earn/IV", "rate")]).replace(" 00:00:00", ""), ""]
    if event:
        lines += [f"Next earnings reaction day {event['reaction_day']:%Y-%m-%d} ({event['h']} trading days ahead):",
                  "", markdown_table(pd.DataFrame([event]), [
                      ("before", "expiry before", "str"), ("iv_before", "IV before", "rate"),
                      ("after", "expiry after", "str"), ("iv_after", "IV after", "rate"),
                      ("implied_move", "implied event sd (fwd var)", "rate"),
                      ("implied_move_flat", "implied event sd (flat vol)", "rate"),
                      ("straddle_pct", "straddle / S", "rate"),
                      ("model_jump", "garch_earn jump sd", "rate"),
                      ("past_abs_move", f"mean |move|, last {event['n_past']}", "rate"),
                      ("past_sd", f"rms move, last {event['n_past']}", "rate")]).replace(" 00:00:00", ""), ""]
    else:
        lines += ["No earnings reaction day within the horizons covered by listed expiries.", ""]
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / f"{ticker}_iv.md").write_text("\n".join(lines))
    table.to_csv(outdir / f"{ticker}_iv.csv", index=False)
    exp.to_csv(outdir / f"{ticker}_iv_term_structure.csv", index=False)
    print("\n".join(lines))
    return {"table": table, "event": event, "term": exp, "garch": garch, "garch_earn": earn}


def _read_records(directory: Path, pattern: str) -> dict[str, pd.DataFrame]:
    """Records files ``TICKER_...`` in ``directory`` matching ``pattern``, keyed by ticker."""
    return {f.name.split("_")[0]: pd.read_csv(f) for f in sorted(Path(directory).glob(pattern))}


def _dm(rec: pd.DataFrame, baseline: str, step: int, models=None) -> pd.DataFrame:
    r = rec if models is None else rec[rec["model"].isin(list(models) + [baseline])]
    return backtest.compare_crps(r, step, baseline)


def collect_dm_tests(args: argparse.Namespace) -> pd.DataFrame:
    """Every Diebold-Mariano comparison reported in RESULTS.md, recomputed from saved records.

    Columns: group (which table it belongs to), family ("dev" / "holdout" for
    the headline model-vs-GBM comparisons that get a Holm adjustment, else
    NaN), sample, ticker, model, baseline, horizon, window, subset, n,
    diff_pct, p_value. A test that appears in two tables is kept once.
    """
    step, w = args.step, args.window
    rows = []

    def add(df, **cols):
        if len(df):
            rows.append(df.assign(**cols))

    dev = _read_records(args.study_dir, f"*_w{w}_records.csv.gz")
    for t, rec in dev.items():
        zero = [m for m in rec["model"].unique() if m.endswith("-zero")]
        add(_dm(rec, "gbm-zero", step, zero), group="headline: zero-drift models vs gbm-zero", family="dev",
            sample="dev", ticker=t, window=w, subset="all")
        add(_dm(rec, "gbm-historical", step), group="main study vs gbm-historical", family=np.nan, sample="dev",
            ticker=t, window=w, subset="all")
        recs = {int(f.name.split("_w")[1].split("_")[0]): pd.read_csv(f)
                for f in sorted(Path(args.study_dir).glob(f"{t}_w*_records.csv.gz"))}
        if len(recs) > 1:
            c = backtest.compare_windows(recs, step, baseline=w)
            c = c.rename(columns={"baseline_window": "baseline"}).assign(baseline=lambda d: d["model"] + f" w{w}")
            add(c, group="window sensitivity vs window 500", family=np.nan, sample="dev", ticker=t, subset="all")
    hold = _read_records(args.holdout_dir, f"*_w{w}_records.csv.gz")
    for t, rec in hold.items():
        models = [m for m in rec["model"].unique() if m.endswith("-zero")]
        if t in HOLDOUT_NO_EARNINGS:
            models = [m for m in models if not m.startswith("garch_earn")]  # N/A: no earnings dates
        r = rec[rec["model"].isin(models)]
        add(_dm(r, "gbm-zero", step), group="headline: zero-drift models vs gbm-zero", family="holdout",
            sample="holdout", ticker=t, window=w, subset="all")
        if t not in HOLDOUT_NO_EARNINGS:
            add(_dm(rec, "garch-zero", step, ["garch_earn-zero"]), group="garch_earn vs garch (holdout)",
                family=np.nan, sample="holdout", ticker=t, window=w, subset="all")
    for spec in args.extra:
        name, rest = spec.split("=", 1)
        parts = rest.split(":")
        directory, baseline, earn = parts[0], parts[1], len(parts) > 2 and parts[2] == "earnings"
        sample = "holdout" if "holdout" in name else "dev"
        for t, rec in _read_records(directory, "*_records.csv*").items():
            add(_dm(rec, baseline, step), group=name, family=np.nan, sample=sample, ticker=t, window=w,
                subset="all")
            if earn:
                prices = data.load_prices(t, cache_dir=args.cache_dir)
                ann = data.load_earnings_dates(t, cache_dir=args.cache_dir)
                react = data.earnings_reaction_days(ann, prices.index)
                fl = backtest.flag_event_windows(rec, prices.index, react, covered=(ann.min(), ann.max()))
                add(_dm(fl[fl["earnings"] == True], baseline, step), group=name, family=np.nan,  # noqa: E712
                    sample=sample, ticker=t, window=w, subset="earnings windows")
    tests = pd.concat(rows, ignore_index=True)
    pair = [tuple(sorted((a, b))) for a, b in zip(tests["model"], tests["baseline"])]
    tests["pair"] = [" vs ".join(x) for x in pair]
    tests = tests.drop_duplicates(["sample", "ticker", "horizon", "window", "subset", "pair"]).drop(columns="pair")
    return backtest.add_adjusted_pvalues(tests.reset_index(drop=True))


def run_multitest(args: argparse.Namespace) -> dict:
    """Adjust every reported DM p-value; write outputs/multitest/ and the holdout chart."""
    tests = collect_dm_tests(args)
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    tests.to_csv(out / "dm_tests.csv", index=False)
    head = tests[tests["family"].isin(["dev", "holdout"])]
    lines = ["# Multiple-testing adjustment", "",
             f"{len(tests)} distinct Diebold-Mariano tests; Holm within the dev ({int((head.family == 'dev').sum())}) "
             f"and holdout ({int((head.family == 'holdout').sum())}) headline families; Benjamini-Hochberg across all "
             f"{len(tests)}.", ""]
    for fam, g in head.groupby("family", sort=False):
        lines += [f"## {fam}: tickers significantly better / worse than gbm-zero at 5%", "",
                  "| model | h | n | raw better / worse | Holm better / worse | BH better / worse |",
                  "|---|---:|---:|---|---|---|"]
        for (m, h), x in g.groupby(["model", "horizon"]):
            def cnt(col):
                s = x[col] < 0.05
                return f"{int((s & (x.diff_pct < 0)).sum())} / {int((s & (x.diff_pct > 0)).sum())}"
            lines.append(f"| {m} | {h} | {len(x)} | {cnt('p_value')} | {cnt('p_holm')} | {cnt('p_bh')} |")
        lines.append("")
    by_group = tests.groupby("group").agg(tests=("p_value", "size"), raw=("p_value", lambda s: int((s < .05).sum())),
                                          bh=("p_bh", lambda s: int((s < .05).sum()))).reset_index()
    lines += ["## All reported tests by table (p < 0.05: raw vs Benjamini-Hochberg)", "",
              markdown_table(by_group, [("group", "table", "str"), ("tests", "tests", "int"),
                                        ("raw", "raw p<0.05", "int"), ("bh", "BH q<0.05", "int")]), ""]
    (out / "tables.md").write_text("\n".join(lines))
    files = [out / "dm_tests.csv", out / "tables.md"]
    chart = head[head["model"].isin(["garch-zero", "garch_earn-zero"])]
    if chart["family"].nunique() == 2:
        files.append(plots.holdout_crps_chart(
            chart, ["garch-zero", "garch_earn-zero"], ["GARCH-t", "GARCH-t + earnings jump"],
            Path(args.chart_dir) / "holdout_crps.png",
            "CRPS vs GBM by horizon: development tickers vs held-out tickers"))
    print("\n".join(lines))
    for f in files:
        print(f"saved {f}")
    return {"tests": tests, "files": files}


def run_charts(args: argparse.Namespace) -> list[Path]:
    """Regenerate the README charts (PNG) from saved study and implied-vol outputs."""
    ticker = args.ticker.upper()
    out, sd, ivd = Path(args.outdir), Path(args.study_dir), Path(args.iv_dir)
    files = []
    prices = data.load_prices(ticker, cache_dir=args.cache_dir)
    rets = data.log_returns(prices, window=args.window)
    S0 = float(prices.iloc[-1])
    args.risk_free = getattr(args, "risk_free", 0.04)
    garch = _factory("garch", "zero", args)().fit(rets)
    H = 60
    paths = garch.simulate(S0, H, args.paths, np.random.default_rng(args.seed))
    files.append(plots.fan_chart(metrics.percentile_bands(paths), out / "forecast_fan.png",
                                 f"{ticker} 60-day forecast from {prices.index[-1]:%Y-%m-%d}: GARCH(1,1)-t, zero drift",
                                 history=prices.iloc[-120:], paths=paths, marks=[5, 20, 60]))

    main = pd.read_csv(sd / "main_summary.csv")
    zero = main[main["model"].str.endswith("-zero")].copy()
    base = zero[zero["model"] == "gbm-zero"].set_index(["ticker", "horizon"])["crps"]
    zero["rel"] = [100 * (c / base[(t, h)] - 1) for t, h, c in zip(zero["ticker"], zero["horizon"], zero["crps"])]
    rank = zero.groupby(["horizon", "model"])["rel"].mean().rename("mean_diff_pct").reset_index()
    rank["model"] = rank["model"].str.replace("-zero", "", regex=False)
    files.append(plots.crps_skill_chart(rank, out / "crps_vs_gbm.png",
                                        "Mean CRPS vs GBM (zero drift, NVDA / AMD / SMH average)", "GBM"))

    split = pd.read_csv(sd / "earnings_split.csv")
    split = split[split["horizon"].isin([5, 20])]
    files.append(plots.earnings_coverage_chart(
        split, ["garch-zero", "garch_earn-zero"], ["GARCH-t", "GARCH-t + earnings jump"],
        out / "earnings_coverage.png", "90% band coverage with and without an earnings day in the window"))

    rec = pd.read_csv(sd / f"{ticker}_w{args.window}_records.csv.gz")
    keep = ["gbm-zero", "garch-zero", "garch_earn-zero"]
    rec = rec[rec["model"].isin(keep)]
    rec = rec.assign(model=pd.Categorical(rec["model"], keep)).sort_values("model")
    rec["model"] = rec["model"].astype(str)
    files.append(plots.calibration_curve(rec, out / "calibration.png",
                                         f"{ticker} interval calibration (window {args.window}, all origins)"))

    term = pd.read_csv(ivd / f"{ticker}_iv_term_structure.csv")
    term = term[term["h"] <= 130]
    Hm = int(term["h"].max())
    p2 = garch.simulate(S0, Hm, args.paths, np.random.default_rng(args.seed))
    sd_model = np.log(p2[:, 1:] / S0).std(axis=0)
    files.append(plots.vol_term_chart(term["h"].to_numpy(), term["iv_sd"].to_numpy(), np.arange(1, Hm + 1),
                                      sd_model, out / "iv_vs_garch.png",
                                      f"{ticker}: options vs GARCH-t, sd of the log return to each horizon"))
    for f in files:
        print(f"saved {f}")
    return files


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
    ctx = earnings_context(ticker, prices, args.cache_dir) if args.model in EARNINGS_MODELS else None
    model = _factory(args.model, args.drift, args, ctx)().fit(rets)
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
    elif args.command == "study":
        run_study(holdout_args(args) if args.holdout else args)
    elif args.command == "iv":
        run_iv(args)
    elif args.command == "charts":
        run_charts(args)
    elif args.command == "multitest":
        run_multitest(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
