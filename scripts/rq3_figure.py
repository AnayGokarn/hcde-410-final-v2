"""RQ3 maps: where social housing is spatially concentrated (LISA classes), per city.

Points are unit centroids (London MSOA, Amsterdam buurt, NYC tract), coloured by
Local Moran's I class of the social-housing share (results/rq3/rq3_unit_lisa_classes.csv).

Usage: python scripts/rq3_figure.py   (after scripts/rq3_concentration.py)
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from rq1_spatial import centroids  # noqa: E402

RES = ROOT / "results" / "rq3"
SURFACE, INK, INK2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#8a8984", "#e6e5e1"
CLASS = {  # draw order: background first
    "Low-low": ("#dcdbd6", 6, "Low share, low-share neighbours"),
    "Not significant": ("#c3c2bc", 6, "No significant cluster"),
    "Low-high": ("#a9a8a1", 8, "Low share, high-share neighbours"),
    "High-low (dispersed outlier)": ("#2a78d6", 16, "High share among low-share neighbours (dispersed)"),
    "High-high (concentrated)": ("#eb6834", 16, "High share among high-share neighbours (concentrated)"),
}


def main() -> None:
    u = pd.read_csv(RES / "rq3_unit_lisa_classes.csv", dtype={"unit_id": str})
    desc = pd.read_csv(RES / "rq3_concentration_by_city.csv").set_index("city")
    cents = centroids()
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK})
    fig, axes = plt.subplots(1, 3, figsize=(13, 5.2), facecolor=SURFACE)
    for ax, city in zip(axes, ["London", "Amsterdam", "New York City"]):
        c = u[u.city == city].join(cents[city], on="unit_id")
        ax.set_facecolor(SURFACE)
        for cls, (col, size, _) in CLASS.items():
            s = c[c.lisa == cls]
            ax.scatter(s.x, s.y, s=size, color=col, linewidth=0, zorder=3 if "High" in cls else 2)
        dd = desc.loc[city]
        ax.set_title(f"{city}", loc="left", fontsize=10.5, color=INK, pad=22)
        ax.text(0, 1.015, f"Moran's I {dd.global_morans_i:.2f} · {dd.pct_social_stock_in_high_high:.0f}% of social stock in concentrated clusters",
                transform=ax.transAxes, fontsize=8, color=INK2, va="bottom")
        ax.set_aspect("equal")
        ax.set_anchor("N")  # top-align maps of different shapes so titles line up
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
    handles = [plt.Line2D([], [], marker="o", ls="", color=col, markersize=7 if "High" in cls else 5, label=lbl)
               for cls, (col, _, lbl) in reversed(list(CLASS.items()))]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 0.06))
    fig.suptitle("RQ3: how spatially concentrated is social housing?", x=0.01, ha="left", fontsize=11.5, color=INK)
    fig.text(0.01, 0.005,
             "Points are neighbourhood centroids (London MSOAs 2021, Amsterdam buurten 2022, NYC tracts 2020), coloured by Local Moran's I class of the "
             "social-housing share\n(8 nearest neighbours, 999 permutations, p < 0.05). Exposure definitions differ by city (social renting / corporation "
             "dwellings / HUD public housing). Maps not to a common scale.",
             fontsize=7.5, color=INK2, va="bottom")
    fig.tight_layout(rect=(0, 0.13, 1, 0.95))
    for ext in ("png", "svg"):
        fig.savefig(RES / f"fig_rq3_concentration_maps.{ext}", dpi=200, facecolor=SURFACE, bbox_inches="tight")
    print("saved", RES / "fig_rq3_concentration_maps.png")


if __name__ == "__main__":
    main()
