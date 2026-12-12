"""Forest plot of the London robustness checks (results/rq1/london_robustness/).

Usage: python scripts/london_robustness_figure.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "rq1" / "london_robustness"
SURFACE, INK, INK2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#8a8984", "#e6e5e1"
BLUE = "#2a78d6"  # categorical slot 1 (London's colour in fig_rq1_attenuation)

LABELS = {
    "M0": "Raw (M0)",
    "M2 (baseline)": "Baseline: M2 (demographics + income)",
    "M3 (+ borough FE)": "+ borough fixed effects (M3)",
    "Council renting only (M2)": "Exposure: council renting only",
    "Housing association only (M2)": "Exposure: housing association only",
    "Unweighted M2": "Unweighted",
    "+ detailed age bands": "+ detailed age bands",
    "+ Census SES (education, NS-SeC)": "+ education & occupation class",
    "+ IMD 2019 income deprivation": "+ IMD income deprivation †",
    "Kitchen sink (age + SES + IMD + borough FE)": "Kitchen sink (all controls + borough FE) †",
    "Fair/bad/very bad health, M2": "Outcome: fair, bad or very bad health",
    "Borough level (n=33), + income, 65+, minority": "Borough level, n = 33 (3 controls)",
    "2011 Census, M2": "2011 Census (pre-COVID)",
}


def main() -> None:
    r = pd.read_csv(RES / "london_robustness.csv")
    r["spec_lbl"] = r.spec.map(lambda s: LABELS.get(s) or ("Influence: " + s.replace("Drop top 1% Cook's D", "drop top 1% Cook's D")
                                                           if s.startswith("Drop") else None))
    r = r.dropna(subset=["spec_lbl"])
    order = [LABELS["M0"], LABELS["M2 (baseline)"]] + [l for l in r.spec_lbl if l not in (LABELS["M0"], LABELS["M2 (baseline)"])]
    r = r.set_index("spec_lbl").loc[order].reset_index()
    base = r.loc[r.spec == "M2 (baseline)", "beta_std"].iloc[0]

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
                         "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
    fig, ax = plt.subplots(figsize=(8.6, 6.4), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    y = list(range(len(r)))[::-1]
    ax.axvline(0, color=INK2, lw=1, zorder=1)
    ax.axvline(base, color=BLUE, lw=1, ls=(0, (3, 3)), alpha=0.6, zorder=1)
    for yi, row in zip(y, r.itertuples()):
        is_base = row.spec == "M2 (baseline)"
        ax.hlines(yi, row.ci_low, row.ci_high, color=BLUE, lw=2, zorder=2)
        ax.scatter(row.beta_std, yi, s=60 if is_base else 40, color=BLUE if row.spec != "M0" else SURFACE,
                   edgecolor=BLUE, linewidth=2, zorder=3)
        ax.text(1.02, yi, f"{row.beta_std:.2f}", va="center", ha="left", fontsize=8.5, color=INK2,
                fontweight="bold" if is_base else "normal", transform=ax.get_yaxis_transform())
    ax.set_yticks(y, r.spec_lbl, fontsize=8.5)
    for t in ax.get_yticklabels():
        if t.get_text().startswith("Baseline"):
            t.set_fontweight("bold")
    ax.set_xlim(-0.05, 1.3)
    ax.set_xlabel("SD change in % bad/very bad health per +1 SD social housing (95% CI)")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0)
    fig.suptitle("London: the social-housing association survives every robustness check", x=0.01, ha="left",
                 fontsize=11, color=INK)
    fig.text(0.01, 0.005,
             "MSOAs, 2021 Census unless noted; population-weighted, within-sample z-scores, HC1 (borough: HC3). Dashed line = baseline M2. "
             "Hollow marker = raw.\nCouncil / housing-association rows are per SD of that narrower share; per +10 percentage points they are "
             "similar (+0.36 vs +0.31 pp poor health).\n† IMD income deprivation counts benefit recipients (incl. disability-related ESA), who are concentrated "
             "in social housing (r = 0.86 with the exposure),\nso it partly over-controls: treat these rows as a conservative lower bound. "
             "Neighbourhood-level associations, not effects on residents.",
             fontsize=7.5, color=INK2, va="bottom")
    fig.tight_layout(rect=(0, 0.095, 0.95, 0.97))
    for ext in ("png", "svg"):
        fig.savefig(RES / f"fig_london_robustness.{ext}", dpi=200, facecolor=SURFACE, bbox_inches="tight")
    print("saved", RES / "fig_london_robustness.png")


if __name__ == "__main__":
    main()
