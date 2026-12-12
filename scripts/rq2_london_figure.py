"""RQ2 figure: change in social-renting share vs change in poor health, London MSOAs 2011 -> 2021.

Left: raw changes with the population-weighted FD0 line.
Right: partial-regression (Frisch-Waugh) view of FD2: both axes residualised on
the demographic and income changes, so the slope equals the FD2 coefficient.

Usage: python scripts/rq2_london_figure.py   (after scripts/rq2_london.py)
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "rq2" / "london"
SURFACE, INK, INK2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#8a8984", "#e6e5e1"
BLUE = "#2a78d6"
CTRL = ["d_age_65plus_pct", "d_age_child_pct", "d_minority_pct", "d_single_person_hh_pct", "d_log_density", "d_log_income"]


def resid(c, y, xs):
    return sm.WLS(c[y], sm.add_constant(c[xs]), weights=c.pop_2011).fit().resid


def wline(ax, x, y, w, label):
    f = sm.WLS(y, sm.add_constant(x), weights=w).fit()
    xs = np.linspace(x.min(), x.max(), 50)
    ax.plot(xs, f.params.iloc[0] + f.params.iloc[1] * xs, color=INK, lw=2, zorder=3)
    ax.text(0.98, 0.04, label.format(b=f.params.iloc[1]), transform=ax.transAxes, ha="right", va="bottom",
            fontsize=8.5, color=INK2, bbox=dict(boxstyle="round,pad=0.3", fc=SURFACE, ec=GRID))


def style(ax, title, xlabel, ylabel):
    ax.set_facecolor(SURFACE)
    ax.axhline(0, color=INK2, lw=1, zorder=1)
    ax.axvline(0, color=INK2, lw=1, zorder=1)
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(length=0)
    ax.set_title(title, loc="left", fontsize=10, color=INK, pad=8)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)


def main() -> None:
    c = pd.read_csv(RES / "london_changes_2011_2021.csv", index_col=0)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
                         "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.8), facecolor=SURFACE)
    size = 6 + 30 * c.pop_2011 / c.pop_2011.max()
    a1.scatter(c.d_share, c.d_poor, s=size, color=BLUE, alpha=0.35, linewidth=0, zorder=2)
    wline(a1, c.d_share, c.d_poor, c.pop_2011, "slope {b:+.3f} pp per pp")
    style(a1, "Raw change", "Change in social-renting share, 2011→2021 (pp)",
          "Change in % bad/very bad health (pp)")
    rx, ry = resid(c, "d_share", CTRL), resid(c, "d_poor", CTRL)
    a2.scatter(rx, ry, s=size, color=BLUE, alpha=0.35, linewidth=0, zorder=2)
    wline(a2, rx, ry, c.pop_2011, "slope {b:+.3f} pp per pp (= FD2)")
    style(a2, "After removing changes in age, ethnicity, household type, density and income",
          "Change in social-renting share, residualised (pp)", "Change in poor health, residualised (pp)")
    a2.title.set_fontsize(9)
    fig.suptitle("RQ2 London: neighbourhoods whose social-renting share fell saw poor health fall slightly more",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.text(0.01, 0.005,
             "982 harmonised MSOA units (19 split/merged groups combined); point size = 2011 population; population-weighted lines. "
             "Most units changed by only a few points\n(SD 2.9 pp), so the implied health differences are small "
             "(about 0.4 pp poor health per 10 pp share). Changes in share also change who lives there, "
             "so this is not an effect of the housing.",
             fontsize=7.5, color=INK2, va="bottom")
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    for ext in ("png", "svg"):
        fig.savefig(RES / f"fig_rq2_london.{ext}", dpi=200, facecolor=SURFACE, bbox_inches="tight")
    print("saved", RES / "fig_rq2_london.png")


if __name__ == "__main__":
    main()
