"""Rolling-origin backtest of forecast calibration.

At each origin t (a trading day), a fresh simulator is fit on the last
``window`` daily log returns ending at the close of t, simulated forward,
and compared with the realized closes at t + h for every horizon h. Only
information available at the close of t is used, so the forecast for any
later date never sees data from that date or beyond.

Forecasts made from origins closer together than the horizon overlap and
their errors are correlated. Coverage rates use every origin (they stay
unbiased), but the KS test on PIT and the Kupiec test on VaR use only a
subsample of origins spaced at least h trading days apart. The paired CRPS
comparison uses every origin with a HAC (Newey-West) variance instead.
"""

from __future__ import annotations

import math
from typing import Callable, Mapping

import numpy as np
import pandas as pd

from mcf import metrics
from mcf.simulators import Simulator

PERCENTILES = metrics.DEFAULT_PERCENTILES
VAR_LEVEL = 0.95


def run_backtest(
    prices: pd.Series,
    models: Mapping[str, Callable[[], Simulator]],
    horizons=(5, 20, 60),
    window: int = 500,
    step: int = 5,
    n_paths: int = 2000,
    seed: int = 42,
    start: str | pd.Timestamp | None = None,
    end: str | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Run the backtest; one row per (model, origin, horizon) with a realized value.

    ``models`` maps a name to a zero-argument factory returning an unfitted
    simulator. Every model gets the same random stream at a given origin
    (common random numbers), so differences between models are not noise
    from different draws. The stream is seeded by (``seed``, origin index),
    so an origin's forecast does not depend on which other origins are run.
    Rows record ``stationary`` / ``converged`` for models that report them
    (GARCH); they are empty for GBM.
    """
    if window < 2 or step < 1 or n_paths < 1:
        raise ValueError("window must be >= 2, step >= 1, n_paths >= 1")
    horizons = sorted({int(h) for h in horizons})
    if horizons[0] < 1:
        raise ValueError("horizons must be positive")
    H = horizons[-1]

    values = prices.to_numpy(dtype=float)
    tiny = np.finfo(float).tiny  # a simulated price that underflowed to 0 scores as log(tiny)
    dates = prices.index
    logret = np.diff(np.log(values))  # logret[j] is the return ending at price j + 1
    n = values.size

    # origins: need `window` returns up to t, and at least the shortest horizon realized
    first = window
    last = n - 1 - horizons[0]
    candidates = np.arange(first, last + 1)
    if start is not None:
        candidates = candidates[dates[candidates] >= pd.Timestamp(start)]
    if end is not None:
        candidates = candidates[dates[candidates] <= pd.Timestamp(end)]
    if candidates.size:
        candidates = candidates[(candidates - candidates[0]) % step == 0]
    if candidates.size == 0:
        raise ValueError("no backtest origins: history too short for this window/horizon/date range")

    rows = []
    for t in candidates:
        # returns ending at or before the close of t, dated by the close they end at
        r = pd.Series(logret[t - window:t], index=dates[t - window + 1:t + 1])
        S0 = values[t]
        h_avail = [h for h in horizons if t + h < n]
        for name, factory in models.items():
            model = factory().fit(r)
            rng = np.random.default_rng([int(seed), int(t)])
            flags = {"stationary": getattr(model, "stationary_", None),
                     "converged": getattr(model, "converged_", None)}
            paths = model.simulate(S0, H, n_paths, rng)
            flags["cap_path_share"] = getattr(model, "cap_path_share_", None)
            for h in h_avail:
                sim = paths[:, h]
                realized = values[t + h]
                q = np.percentile(sim, PERCENTILES)
                var_loss = S0 - np.quantile(sim, 1 - VAR_LEVEL)
                row = {
                    "model": name,
                    "origin_idx": int(t),
                    "origin": dates[t],
                    "horizon": h,
                    "target_date": dates[t + h],
                    "S0": S0,
                    "realized": realized,
                    "pit": metrics.pit(sim, realized),
                    "crps_log": metrics.crps_samples(np.log(np.maximum(sim, tiny) / S0), np.log(realized / S0)),
                    "var": var_loss,
                    "var_exceeded": bool(S0 - realized > var_loss),
                    **flags,
                }
                row.update({f"p{p:g}": v for p, v in zip(PERCENTILES, q)})
                rows.append(row)
    return pd.DataFrame(rows)


def independent_subsample(records: pd.DataFrame, step: int) -> pd.DataFrame:
    """Rows whose origins are at least ``horizon`` trading days apart (per model and horizon)."""
    parts = []
    for (_, h), g in records.groupby(["model", "horizon"], sort=False):
        stride = max(1, math.ceil(h / step))
        g = g.sort_values("origin_idx")
        parts.append(g.iloc[::stride])
    return pd.concat(parts) if parts else records.iloc[:0]


def _flag_share(g: pd.DataFrame, col: str) -> float:
    """Share of rows where a recorded fit flag is False; NaN if not recorded."""
    if col not in g:
        return float("nan")
    v = g[col].dropna()
    return float((~v.astype(bool)).mean()) if len(v) else float("nan")


def summarize(records: pd.DataFrame, step: int) -> pd.DataFrame:
    """Calibration summary per model and horizon.

    Columns: n (all origins), n_indep (non-overlapping origins used for the
    tests), cov50 / cov90 (share of realized values inside the 25-75 / 5-95
    bands; targets 0.50 / 0.90), pit_mean / pit_sd (targets 0.5 / 0.289;
    sd above target means bands too narrow), ks_p (KS test of PIT
    uniformity), var_rate (95% VaR exceedance rate over all origins; target
    0.05), var_rate_indep (the rate on the subsample the Kupiec test uses),
    kupiec_p, christ_ind_p / christ_cc_p (Christoffersen independence and
    conditional-coverage tests on the same non-overlapping origins, in time
    order; breach_after_breach is the count of consecutive breaches n11),
    crps / crps_median (mean / median CRPS of log(S_T / S0);
    lower is better), and
    nonstationary / nonconverged (share of fits so flagged; NaN for models
    that do not report it).
    """
    from scipy.stats import kstest

    indep = independent_subsample(records, step)
    out = []
    for (model, h), g in records.groupby(["model", "horizon"], sort=False):
        gi = indep[(indep["model"] == model) & (indep["horizon"] == h)]
        x = int(gi["var_exceeded"].sum())
        _, kup_p = metrics.kupiec_pof(x, len(gi), 1 - VAR_LEVEL)
        hits = gi.sort_values("origin_idx")["var_exceeded"].to_numpy(dtype=bool)  # time order
        _, ind_p, trans = metrics.christoffersen_independence(hits)
        _, cc_p = metrics.christoffersen_cc(hits, 1 - VAR_LEVEL)
        ks_p = kstest(gi["pit"], "uniform").pvalue if len(gi) >= 2 else float("nan")
        out.append({
            "model": model,
            "horizon": h,
            "n": len(g),
            "n_indep": len(gi),
            "cov50": float(((g["realized"] >= g["p25"]) & (g["realized"] <= g["p75"])).mean()),
            "cov90": float(((g["realized"] >= g["p5"]) & (g["realized"] <= g["p95"])).mean()),
            "pit_mean": float(g["pit"].mean()),
            "pit_sd": float(g["pit"].std(ddof=1)) if len(g) > 1 else float("nan"),
            "ks_p": float(ks_p),
            "var_rate": float(g["var_exceeded"].mean()),
            "var_rate_indep": float(gi["var_exceeded"].mean()) if len(gi) else float("nan"),
            "kupiec_p": kup_p,
            "christ_ind_p": ind_p,
            "christ_cc_p": cc_p,
            "breach_after_breach": trans["n11"],
            "crps": float(g["crps_log"].mean()),
            "crps_median": float(g["crps_log"].median()),
            "nonstationary": _flag_share(g, "stationary"),
            "nonconverged": _flag_share(g, "converged"),
        })
    return pd.DataFrame(out).sort_values(["horizon", "model"]).reset_index(drop=True)


def compare_crps(records: pd.DataFrame, step: int, baseline: str) -> pd.DataFrame:
    """Paired CRPS comparison (CRPS of log(S_T / S0)) of each model against ``baseline``, per horizon.

    Uses every origin and a Diebold-Mariano test with a Newey-West variance:
    with origins ``step`` days apart, h-day forecasts overlap for
    ceil(h / step) - 1 lags, and the HAC lag adds the usual
    floor(4 (n / 100)^(2/9)) on top for volatility-regime persistence.
    ``diff_pct`` is the mean CRPS difference relative to the baseline's mean
    CRPS (negative = better than baseline); ``p_value`` is two-sided.
    """
    out = []
    for h, g in records.groupby("horizon"):
        wide = g.pivot(index="origin_idx", columns="model", values="crps_log").dropna().sort_index()
        if baseline not in wide:
            continue
        n = len(wide)
        lag = max(1, math.ceil(h / step)) - 1 + int(4 * (n / 100) ** (2 / 9))
        for m in wide.columns:
            if m == baseline:
                continue
            d = (wide[m] - wide[baseline]).to_numpy()
            _, p = metrics.diebold_mariano(d, lag)
            out.append({"model": m, "baseline": baseline, "horizon": h, "n": n, "hac_lag": lag,
                        "diff_pct": float(100 * d.mean() / wide[baseline].mean()), "p_value": float(p)})
    return pd.DataFrame(out, columns=["model", "baseline", "horizon", "n", "hac_lag", "diff_pct", "p_value"])


# --- conditional and sensitivity analyses --------------------------------------

LOW_N_INDEP = 150  # results on fewer non-overlapping origins are flagged in reports


def flag_event_windows(records: pd.DataFrame, trading_days: pd.DatetimeIndex, event_days: pd.DatetimeIndex,
                       covered: tuple[pd.Timestamp, pd.Timestamp] | None = None, col: str = "earnings") -> pd.DataFrame:
    """Add ``col``: whether an event day falls in the forecast window (origin, origin + h].

    ``trading_days`` is the price index the backtest ran on (``origin_idx``
    indexes it). Windows not inside ``covered`` = (first, last) date with
    known events (default: first to last event day) get NaN, because
    whether they contain an event is unknown.
    """
    days = pd.DatetimeIndex(trading_days)
    ev = np.sort(days.searchsorted(pd.DatetimeIndex(event_days)))
    ev = ev[ev < len(days)]
    o = records["origin_idx"].to_numpy()
    end = o + records["horizon"].to_numpy()
    has = np.searchsorted(ev, end, side="right") - np.searchsorted(ev, o, side="right") > 0
    out = records.copy()
    flag = pd.Series(has, index=records.index, dtype=object)
    if covered is None and len(event_days):
        covered = (pd.DatetimeIndex(event_days).min(), pd.DatetimeIndex(event_days).max())
    if covered is not None:
        lo, hi = days.searchsorted(pd.Timestamp(covered[0])), days.searchsorted(pd.Timestamp(covered[1]), side="right") - 1
        flag[(o < lo) | (end > hi)] = None
    out[col] = flag
    return out


def split_summary(records: pd.DataFrame, step: int, col: str = "earnings") -> pd.DataFrame:
    """cov90, VaR exceedance rate and CRPS per model, horizon and value of the boolean ``col``.

    Rows with ``col`` missing are dropped. ``n_indep`` counts the
    non-overlapping origins (as in ``summarize``) that fall in each group.
    """
    rec = records[records[col].notna()].copy()
    rec[col] = rec[col].astype(bool)
    indep = independent_subsample(rec, step)
    out = []
    for (model, h, flag), g in rec.groupby(["model", "horizon", col], sort=True):
        gi = indep[(indep["model"] == model) & (indep["horizon"] == h) & (indep[col] == flag)]
        out.append({
            "model": model, "horizon": h, col: bool(flag), "n": len(g), "n_indep": len(gi),
            "cov90": float(((g["realized"] >= g["p5"]) & (g["realized"] <= g["p95"])).mean()),
            "var_rate": float(g["var_exceeded"].mean()),
            "crps": float(g["crps_log"].mean()),
            "crps_median": float(g["crps_log"].median()),
            "low_n": len(gi) < LOW_N_INDEP,
        })
    return pd.DataFrame(out)


def window_sensitivity(records_by_window: Mapping[int, pd.DataFrame], step: int) -> pd.DataFrame:
    """``summarize`` for each fit window, on the origins common to every window.

    Longer windows need more history, so their first origin is later; the
    comparison is restricted to the shared origins to be like for like.
    """
    common = None
    for rec in records_by_window.values():
        o = set(rec["origin_idx"].unique())
        common = o if common is None else common & o
    parts = []
    for w, rec in records_by_window.items():
        sub = rec[rec["origin_idx"].isin(common)]
        if len(sub) == 0:
            continue
        s = summarize(sub, step)
        s.insert(0, "window", w)
        parts.append(s)
    out = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    if len(out):
        out["low_n"] = out["n_indep"] < LOW_N_INDEP
    return out


def compare_windows(records_by_window: Mapping[int, pd.DataFrame], step: int, baseline: int) -> pd.DataFrame:
    """Paired CRPS comparison of each fit window against ``baseline``, per model and horizon.

    Uses the origins every window shares (so the same random draws, which
    depend only on the origin) and a Diebold-Mariano test with HAC
    variance as in ``compare_crps``. ``diff_pct`` < 0 means the window
    beats the baseline window.
    """
    common = None
    for rec in records_by_window.values():
        o = set(rec["origin_idx"].unique())
        common = o if common is None else common & o
    base = records_by_window[baseline]
    base = base[base["origin_idx"].isin(common)]
    out = []
    for w, rec in records_by_window.items():
        if w == baseline:
            continue
        rec = rec[rec["origin_idx"].isin(common)]
        for (model, h), g in rec.groupby(["model", "horizon"]):
            b = base[(base["model"] == model) & (base["horizon"] == h)].set_index("origin_idx")["crps_log"]
            a = g.set_index("origin_idx")["crps_log"]
            a, b = a.align(b, join="inner")
            if len(a) < 2:
                continue
            n = len(a)
            lag = max(1, math.ceil(h / step)) - 1 + int(4 * (n / 100) ** (2 / 9))
            d = (a - b).sort_index().to_numpy()
            _, p = metrics.diebold_mariano(d, lag)
            out.append({"model": model, "horizon": h, "window": w, "baseline_window": baseline, "n": n,
                        "diff_pct": float(100 * d.mean() / b.mean()), "p_value": float(p)})
    return pd.DataFrame(out, columns=["model", "horizon", "window", "baseline_window", "n", "diff_pct", "p_value"])


def cap_summary(records: pd.DataFrame) -> pd.DataFrame:
    """How often the GARCH volatility cap binds, per model (GARCH-family rows only).

    Per forecast origin (one fit each): ``nonstationary_fits`` is the share
    of fits with persistence >= 0.999, ``paths_hit`` the mean share of
    simulated paths on which the cap bound at least once, and
    ``origins_gt1pct`` the share of origins where it bound on more than 1%
    of paths.
    """
    if "cap_path_share" not in records:
        return pd.DataFrame()
    rec = records[records["cap_path_share"].notna()]
    out = []
    for model, g in rec.groupby("model", sort=True):
        per_origin = g.drop_duplicates("origin_idx")
        share = per_origin["cap_path_share"].astype(float)
        out.append({"model": model, "origins": len(per_origin),
                    "nonstationary_fits": float((~per_origin["stationary"].astype(bool)).mean()),
                    "paths_hit": float(share.mean()),
                    "origins_gt1pct": float((share > 0.01).mean())})
    return pd.DataFrame(out)


# --- multiple testing ---------------------------------------------------------------


def add_adjusted_pvalues(tests: pd.DataFrame, holm_family: str = "family", p_col: str = "p_value") -> pd.DataFrame:
    """Add ``p_holm`` (Holm within each ``holm_family`` group) and ``p_bh`` (Benjamini-Hochberg across all rows).

    Rows whose family is missing (NaN) get no Holm value; every finite
    p-value enters the Benjamini-Hochberg family.
    """
    out = tests.copy()
    out["p_holm"] = np.nan
    for _, g in out.groupby(holm_family, dropna=True):
        out.loc[g.index, "p_holm"] = metrics.holm_adjust(g[p_col].to_numpy())
    out["p_bh"] = metrics.benjamini_hochberg_adjust(out[p_col].to_numpy())
    return out
