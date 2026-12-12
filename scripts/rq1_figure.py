"""RQ1 figure: how the social-housing coefficient changes as controls are added.

Left block of each panel: population-weighted M0-M3 (rq1_coefficients.csv).
Right block ("spatial check"): M2 refit UNWEIGHTED as OLS and as a spatial error
model, 8 nearest neighbours (spatial/rq1_spatial_coefficients.csv). Both are
unweighted so the OLS -> SEM step isolates the spatial correction.

Reads results/rq1/rq1_coefficients.csv and writes
results/rq1/fig_rq1_attenuation.png (and .svg). The coefficient table itself is the
figure's table view.

Usage: python scripts/rq1_figure.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "rq1"

# reference palette (dataviz skill), light mode; categorical slots 1-3 validate all-pairs
SURFACE, INK, INK2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#8a8984", "#e6e5e1"
CITY = {"London": "#2a78d6", "Amsterdam": "#eb6834", "New York City": "#1baf7a"}
MARKER = {"London": "o", "Amsterdam": "s", "New York City": "D"}  # secondary encoding
OFFSET = {"London": -0.12, "Amsterdam": 0.0, "New York City": 0.12}
MODELS = ["M0", "M1", "M2", "M3"]
MODEL_LABEL = ["M0\nraw", "M1\n+demog.", "M2\n+income", "M3\n+district"]
SPATIAL_X = {"OLS (unweighted)": 4.7, "SEM": 5.6}
SPATIAL_LABEL = ["OLS", "Spatial\nerror"]
DIVIDER_X = 4.15
PANELS = [("poor_health_pct", "Poor general health"), ("obesity_pct", "Obesity"),
          ("inactivity_pct", "Physical inactivity"), ("mental_distress_pct", "Poor mental health")]


def main() -> None:
    c = pd.read_csv(RES / "rq1_coefficients.csv")
    sp = pd.read_csv(RES / "spatial" / "rq1_spatial_coefficients.csv")
    sp = sp[(sp.model == "M2") & (sp.k_neighbours == 8) & sp.estimator.isin(SPATIAL_X)]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
                         "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), sharey=True, facecolor=SURFACE)
    axes = axes.flatten()
    for ax, (outcome, title) in zip(axes, PANELS):
        ax.set_facecolor(SURFACE)
        ax.axhline(0, color=INK2, lw=1, zorder=1)
        ax.axvline(DIVIDER_X, color=GRID, lw=1, zorder=1)
        for city, col in CITY.items():
            s = c[(c.city == city) & (c.outcome == outcome)].set_index("model").reindex(MODELS)
            if s.beta_std.isna().all():
                continue
            x = [i + OFFSET[city] for i in range(len(MODELS))]
            ax.vlines(x, s.ci_low, s.ci_high, color=col, lw=2, zorder=2)
            ax.plot(x, s.beta_std, color=col, lw=2, alpha=0.35, zorder=2)
            ax.scatter(x, s.beta_std, s=40, marker=MARKER[city], color=col, edgecolor=SURFACE,
                       linewidth=2, zorder=3, label=city)
            # spatial check: hollow markers, unweighted M2 OLS -> SEM
            q = sp[(sp.city == city) & (sp.outcome == outcome)].set_index("estimator").reindex(list(SPATIAL_X))
            xs = [SPATIAL_X[e] + OFFSET[city] for e in SPATIAL_X]
            ax.vlines(xs, q.ci_low, q.ci_high, color=col, lw=2, zorder=2)
            ax.plot(xs, q.beta_std, color=col, lw=2, alpha=0.35, zorder=2)
            ax.scatter(xs, q.beta_std, s=40, marker=MARKER[city], facecolor=SURFACE, edgecolor=col,
                       linewidth=2, zorder=3)
            if outcome == "poor_health_pct":
                ax.annotate(city, (xs[-1], q.beta_std.iloc[-1]), xytext=(8, 0), textcoords="offset points",
                            va="center", fontsize=8, color=INK2)
        ax.set_title(title, loc="left", fontsize=10, color=INK, pad=8)
        ax.set_xticks(list(range(len(MODELS))) + list(SPATIAL_X.values()), MODEL_LABEL + SPATIAL_LABEL, fontsize=8)
        ax.set_xlim(-0.4, 6.9)  # same range in every panel; right margin holds the city labels
        ax.text((DIVIDER_X + 6.0) / 2 - 0.1, 0.995, "Spatial check\n(M2, unweighted)", transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=7.5, color=MUTED)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(length=0)
        if outcome != "poor_health_pct":
            ax.text(0.02, 0.90, "No MSOA data for London", transform=ax.transAxes,
                    fontsize=7.5, color=MUTED, va="top")
    for a in (axes[0], axes[2]):
        a.set_ylabel("SD change in outcome per +1 SD social housing")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper left", ncol=3, frameon=False, fontsize=8.5,
               bbox_to_anchor=(0.005, 0.975))
    fig.suptitle("RQ1: association of neighbourhood social-housing share with health, raw and adjusted",
                 x=0.01, ha="left", fontsize=11, color=INK, y=0.995)
    fig.text(0.01, -0.02,
             "Filled markers: population-weighted least squares, within-city z-scores, 95% CI (HC1).\n"
             "Hollow markers (spatial check): M2 refit unweighted, as OLS and as a spatial error model (8 nearest neighbours;\n"
             "ML 95% CI), which removes residual spatial autocorrelation (Moran's I 0.15-0.74 -> about 0).\n"
             "London 2021 Census is a direct count; Amsterdam 2022 RIVM and NYC 2022 CDC PLACES are MODEL-BASED estimates.\n"
             "Ecological, neighbourhood-level associations - not effects on residents.",
             fontsize=7.5, color=INK2, va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.945), h_pad=2.5)
    for ext in ("png", "svg"):
        fig.savefig(RES / f"fig_rq1_attenuation.{ext}", dpi=200, bbox_inches="tight", facecolor=SURFACE)
    print("saved", RES / "fig_rq1_attenuation.png")


if __name__ == "__main__":
    main()
