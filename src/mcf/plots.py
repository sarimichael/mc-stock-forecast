"""Fan chart and terminal-price histogram (PNG, matplotlib Agg)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

BLUE = "#257de0"
ORANGE = "#f47230"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"


def _style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=TEXT_2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def fan_chart(
    bands: pd.DataFrame,
    out_path: str | Path,
    title: str,
    history: pd.Series | None = None,
    paths: np.ndarray | None = None,
    n_sample_paths: int = 30,
    marks: list[int] | None = None,
) -> Path:
    """Shaded 5-95 / 25-75 bands and median, with optional recent history.

    ``marks`` are horizons (steps) to flag with a faint vertical line.
    """
    out_path = Path(out_path)
    fig, ax = plt.subplots(figsize=(9, 5), dpi=150)
    _style(ax)
    steps = bands.index.to_numpy()

    if paths is not None and n_sample_paths:
        for row in paths[: min(n_sample_paths, len(paths))]:
            ax.plot(steps, row, color=TEXT_2, alpha=0.12, linewidth=0.6, zorder=1)

    ax.fill_between(steps, bands["p5"], bands["p95"], color=BLUE, alpha=0.15, linewidth=0, label="5–95%", zorder=2)
    ax.fill_between(steps, bands["p25"], bands["p75"], color=BLUE, alpha=0.30, linewidth=0, label="25–75%", zorder=3)
    ax.plot(steps, bands["p50"], color=BLUE, linewidth=2, label="Median", zorder=4)

    if history is not None and len(history):
        x = np.arange(-len(history) + 1, 1)
        ax.plot(x, history.to_numpy(), color=TEXT, linewidth=1.5, label="History", zorder=4)
    ax.axvline(0, color=TEXT_2, linewidth=0.8, linestyle=":", zorder=1)
    for h in marks or []:
        if 0 < h < steps[-1]:
            ax.axvline(h, color=GRID, linewidth=0.8, zorder=1)
            ax.annotate(f"{h}d", (h, 0), xycoords=ax.get_xaxis_transform(), xytext=(2, 2),
                        textcoords="offset points", fontsize=7, color=TEXT_2)

    last = steps[-1]
    for col in ("p5", "p50", "p95"):
        ax.annotate(f"{col}  {bands[col].iloc[-1]:,.2f}", (last, bands[col].iloc[-1]),
                    xytext=(6, 0), textcoords="offset points", va="center", fontsize=8, color=TEXT)

    ax.set_xlim(right=last * 1.12 if last > 0 else None)
    ax.set_title(title, loc="left", fontsize=11, color=TEXT)
    ax.set_xlabel("Trading days from forecast origin", color=TEXT_2, fontsize=9)
    ax.set_ylabel("Price", color=TEXT_2, fontsize=9)
    ax.legend(loc="upper left", frameon=False, fontsize=8, labelcolor=TEXT)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def terminal_histogram(
    terminal: np.ndarray,
    S0: float,
    out_path: str | Path,
    title: str,
    strike: float | None = None,
    var_loss: float | None = None,
    var_level: float = 0.95,
    bins: int = 80,
) -> Path:
    """Histogram of terminal prices with S0, strike and VaR threshold marked."""
    out_path = Path(out_path)
    fig, ax = plt.subplots(figsize=(9, 5), dpi=150)
    _style(ax)
    # Show the central 99.8%; values outside are dropped from view, not piled
    # into the edge bins.
    lo, hi = np.percentile(terminal, [0.1, 99.9])
    counts, _, _ = ax.hist(terminal, bins=bins, range=(lo, hi), color=BLUE, edgecolor="white", linewidth=0.5)
    ax.set_ylim(0, counts.max() * 1.5)  # headroom so labels sit above the bars

    marks = [(S0, f"S0 {S0:,.2f}", TEXT_2, "--")]
    if strike is not None:
        p = float(np.mean(terminal > strike))
        marks.append((strike, f"K {strike:,.2f}  P(S_T>K) {p:.1%}", TEXT, "-"))
    if var_loss is not None:
        marks.append((S0 - var_loss, f"{var_level:.0%} VaR  {var_loss:,.2f} ({var_loss / S0:.1%})", ORANGE, "--"))
    trans = ax.get_xaxis_transform()  # x in data units, y in axes fraction
    for i, (x, label, color, ls) in enumerate(sorted(marks)):
        ax.axvline(x, color=color, linestyle=ls, linewidth=1.5)
        ax.annotate(label, (x, 0.96 - 0.075 * i), xycoords=trans, xytext=(4, 0), textcoords="offset points",
                    fontsize=8, color=TEXT, va="top",
                    bbox=dict(boxstyle="square,pad=0.15", facecolor="white", edgecolor="none"))

    ax.set_title(title, loc="left", fontsize=11, color=TEXT)
    ax.set_xlabel("Terminal price (central 99.8% of paths shown)", color=TEXT_2, fontsize=9)
    ax.set_ylabel("Paths", color=TEXT_2, fontsize=9)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


SERIES = [BLUE, ORANGE, "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]


def pit_histograms(records: pd.DataFrame, out_path: str | Path, title: str, bins: int = 10) -> Path:
    """Grid of PIT histograms: one row per model, one column per horizon.

    A calibrated forecast gives flat bars at density 1. A U shape means the
    bands are too narrow; a hump means too wide; a slope means biased drift.
    """
    out_path = Path(out_path)
    models = list(dict.fromkeys(records["model"]))
    horizons = sorted(records["horizon"].unique())
    fig, axes = plt.subplots(len(models), len(horizons), figsize=(3.2 * len(horizons), 2.4 * len(models) + 0.6),
                             dpi=150, squeeze=False, sharex=True, sharey=True)
    for i, m in enumerate(models):
        for j, h in enumerate(horizons):
            ax = axes[i][j]
            _style(ax)
            pits = records.loc[(records["model"] == m) & (records["horizon"] == h), "pit"]
            ax.hist(pits, bins=bins, range=(0, 1), density=True, color=BLUE, edgecolor="white", linewidth=0.8)
            ax.axhline(1.0, color=TEXT, linestyle="--", linewidth=1)
            if i == 0:
                ax.set_title(f"{h}-day horizon", fontsize=9, color=TEXT)
            if j == 0:
                ax.set_ylabel(f"{m}\ndensity", fontsize=8, color=TEXT_2)
            if i == len(models) - 1:
                ax.set_xlabel("PIT", fontsize=8, color=TEXT_2)
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, color=TEXT)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def calibration_curve(records: pd.DataFrame, out_path: str | Path, title: str) -> Path:
    """Empirical vs nominal coverage of central intervals, one panel per horizon.

    Points below the diagonal mean intervals are too narrow (overconfident).
    """
    from mcf.metrics import central_coverage

    out_path = Path(out_path)
    models = list(dict.fromkeys(records["model"]))
    horizons = sorted(records["horizon"].unique())
    levels = np.linspace(0.1, 0.9, 9)
    fig, axes = plt.subplots(1, len(horizons), figsize=(3.6 * len(horizons), 4.3), dpi=150,
                             squeeze=False, sharey=True)
    for j, h in enumerate(horizons):
        ax = axes[0][j]
        _style(ax)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.plot([0, 1], [0, 1], color=TEXT_2, linestyle="--", linewidth=1, label="Perfect calibration")
        for k, m in enumerate(models):
            pits = records.loc[(records["model"] == m) & (records["horizon"] == h), "pit"].to_numpy()
            ax.plot(levels, central_coverage(pits, levels), color=SERIES[k % len(SERIES)], linewidth=2,
                    marker="o", markersize=4, label=m)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_aspect("equal")
        ax.set_title(f"{h}-day horizon", fontsize=9, color=TEXT)
        ax.set_xlabel("Nominal central interval", fontsize=8, color=TEXT_2)
        if j == 0:
            ax.set_ylabel("Share of realized prices inside", fontsize=8, color=TEXT_2)
    axes[0][0].legend(loc="upper left", frameon=False, fontsize=7, labelcolor=TEXT)
    fig.suptitle(title, x=0.01, ha="left", fontsize=11, color=TEXT)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path)
    plt.close(fig)
    return out_path
