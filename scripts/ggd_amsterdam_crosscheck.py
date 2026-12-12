"""Amsterdam cross-check: GGD Amsterdam direct survey estimates vs RIVM model estimates.

RIVM buurt estimates are built from residents' registry characteristics plus
location (see results/rq1/rivm_predictor_check.md), so their adjusted
social-housing association describes composition. The City of Amsterdam's
Basisbestand Gebieden Amsterdam (BBGA) publishes GGD Amsterdam Gezondheidsmonitor
2022 figures for the 22 GGW-gebieden. BBGA's definitions state that only the
wijk/buurt figures are RIVM estimates.

Steps
0. VERIFY the gebied figures are independent of RIVM: compare them with
   population-weighted aggregates of the RIVM buurt estimates for the same
   gebied. If identical (to rounding), stop: they are RIVM aggregates.
1. Assign each CBS 2022 buurt (our unit) to a GGW-gebied by point-in-polygon of
   a representative point of its PDOK 2022 polygon. Gebied GS25 (Weesp,
   Driemond) is dropped: Weesp joined Amsterdam after the CBS 2022 boundaries.
2. Aggregate exposure (corporation dwellings / dwellings), controls
   (population-weighted) and the RIVM outcomes to gebied.
3. Fit identical models with the GGD and the RIVM outcome on the same 24 areas:
     M0       social housing only
     M2-lite  + log income, % low-income households, % 65+, % non-Western   (main)
   Population-weighted LS, z-scored within the areas, HC3 SEs; bootstrap
   (2,000) of beta_GGD - beta_RIVM.

Outcome pairs (2022; identical definitions in both sources, adults 18+)
  poor health    100 - % (very) good perceived health
  overweight     % BMI >= 25 (overweight incl. obesity)
  inactivity     100 - % meeting the 2017 activity guideline
  mental         % high risk of anxiety/depression (K10)

Outputs: results/rq1/ggd_amsterdam/
Usage: python scripts/ggd_amsterdam_crosscheck.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from shapely.geometry import shape
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "amsterdam"
OUT = ROOT / "results" / "rq1" / "ggd_amsterdam"
RNG = np.random.default_rng(410)

# key: (BBGA indicator, reverse?, RIVM 50120NED column, reverse?, label)
PAIRS = {
    "poor_health": ("WZGEZOND_P", True, "ErvarenGezondheidGoedZeerGoed_4", True, "Poor general health"),
    "overweight": ("WZZWAAR_P", False, "Overgewicht_9", False, "Overweight incl. obesity (BMI ≥ 25)"),
    "inactivity": ("WZBEWEEG_P", True, "VoldoetAanBeweegrichtlijn_5", True, "Physical inactivity"),
    "mental": ("WZDEPR_P", False, "HoogRisicoOpAngstOfDepressie_25", False, "Poor mental health (K10)"),
}
CONTROLS = ["log_income", "low_income_pct", "age_65plus_pct", "minority_pct"]


def buurt_to_gebied() -> pd.Series:
    g = json.load(open(RAW / "bbga" / "ggwgebieden.geojson", encoding="utf-8"))
    polys = [(f["properties"]["code"], shape(f["geometry"])) for f in g["features"]]
    tree = STRtree([p for _, p in polys])
    b = json.load(open(RAW / "pdok_buurten_2022_amsterdam.geojson", encoding="utf-8"))
    out, nearest = {}, 0
    for f in b["features"]:
        pt = shape(f["geometry"]).representative_point()
        hits = [i for i in tree.query(pt) if polys[i][1].contains(pt)]
        if not hits:
            hits, nearest = [tree.nearest(pt)], nearest + 1
        out[f["properties"]["buurtcode"]] = polys[hits[0]][0]
    print(f"buurten assigned: {len(out)} ({nearest} by nearest polygon)")
    return pd.Series(out, name="gebied")


def ggd_values() -> pd.DataFrame:
    k = pd.DataFrame(json.load(open(RAW / "bbga" / "bbga_kerncijfers_health.json", encoding="utf-8")))
    k = k[(k.jaar == 2022) & (k.gebiedcode15.str.match(r"^G[A-Z]\d\d$"))]
    w = k.pivot_table(index="gebiedcode15", columns="indicatorDefinitieId", values="waarde")
    out = pd.DataFrame(index=w.index)
    for key, (ind, rev, *_rest) in PAIRS.items():
        out[f"ggd_{key}"] = 100 - w[ind] if rev else w[ind]
    return out


def gebied_frame(b2g: pd.Series) -> pd.DataFrame:
    d = pd.read_csv(ROOT / "data" / "processed" / "housing_health_combined.csv", low_memory=False)
    d = d[(d.city == "Amsterdam") & (d.wave == 2022) & (d.population.fillna(0) > 0)].copy()
    d["gebied"] = d.unit_id.map(b2g)
    r = pd.DataFrame(json.load(open(RAW / "rivm_50120NED_gezondheid_indeling2022_amsterdam.json", encoding="utf-8")))
    r = r[(r.Leeftijd == "20300") & (r.Perioden == "2022JJ00")].assign(code=lambda x: x.WijkenEnBuurten.str.strip())
    r = r.set_index("code")
    for key, (_, _, col, rev, _) in PAIRS.items():
        v = r[col].reindex(d.unit_id).to_numpy()
        d[f"rivm_{key}"] = 100 - v if rev else v
    d["log_income"] = np.log(d.income.where(d.income > 0))

    def wmean(g, col):
        m = g[col].notna()
        return np.average(g.loc[m, col], weights=g.loc[m, "population"]) if m.any() else np.nan

    rows = []
    for gb, g in d.groupby("gebied"):
        row = {"gebied": gb, "population": g.population.sum(), "buurten": len(g),
               "social_housing_pct": 100 * g.social_housing_count.sum() / g.loc[g.social_housing_count.notna(), "dwellings"].sum()}
        for c in CONTROLS + [f"rivm_{k}" for k in PAIRS]:
            row[c] = wmean(g, c)
        rows.append(row)
    return pd.DataFrame(rows).set_index("gebied")


def beta(df, y, xs):
    cols = [y, "social_housing_pct"] + xs
    z = (df[cols] - df[cols].mean()) / df[cols].std(ddof=0)
    f = sm.WLS(z[y], sm.add_constant(z[["social_housing_pct"] + xs]), weights=df.population).fit(cov_type="HC3")
    return f.params["social_housing_pct"], f.bse["social_housing_pct"], f.rsquared


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    b2g = buurt_to_gebied()
    u = gebied_frame(b2g).join(ggd_values(), how="inner").drop(index="GS25", errors="ignore")
    u.round(4).to_csv(OUT / "gebied_analysis_frame.csv")
    b2g.rename_axis("cbs_buurtcode_2022").to_csv(OUT / "buurt2022_to_ggwgebied.csv")
    # GGD publishes no estimates for very small gebieden (2022: GF06, GT21; ~1-3k residents)
    no_ggd = u[[f"ggd_{k}" for k in PAIRS]].isna().all(axis=1)
    print(f"gebieden without GGD estimates (dropped): {list(u.index[no_ggd])}")
    u = u[~no_ggd]
    print(f"gebieden in analysis: {len(u)}; population {u.population.sum():,.0f}")

    # Step 0: are GGD gebied figures independent of RIVM?
    ver = []
    for key, (*_, label) in PAIRS.items():
        diff = u[f"ggd_{key}"] - u[f"rivm_{key}"]
        ver.append({"outcome": label, "pearson_r": np.corrcoef(u[f"ggd_{key}"], u[f"rivm_{key}"])[0, 1],
                    "mean_abs_diff_pp": diff.abs().mean(), "max_abs_diff_pp": diff.abs().max(),
                    "share_identical_within_0.5pp": (diff.abs() <= 0.5).mean(),
                    "ggd_mean": u[f"ggd_{key}"].mean(), "rivm_mean": u[f"rivm_{key}"].mean()})
    ver = pd.DataFrame(ver).round(3)
    ver.to_csv(OUT / "ggd_vs_rivm_agreement.csv", index=False)
    print(ver.to_string(index=False))

    rows = []
    for key, (*_, label) in PAIRS.items():
        gy, ry = f"ggd_{key}", f"rivm_{key}"
        s = u.dropna(subset=[gy, ry, "social_housing_pct"] + CONTROLS)
        for spec, xs in {"M0": [], "M2-lite": CONTROLS}.items():
            bg, seg, r2g = beta(s, gy, xs)
            br, ser, r2r = beta(s, ry, xs)
            diffs = []
            for _ in range(2000):
                bs = s.iloc[RNG.choice(len(s), len(s), replace=True)]
                try:
                    diffs.append(beta(bs, gy, xs)[0] - beta(bs, ry, xs)[0])
                except Exception:
                    continue
            for src, b_, se_, r2_ in [("GGD (direct survey)", bg, seg, r2g), ("RIVM (model-based)", br, ser, r2r)]:
                rows.append({"outcome": label, "spec": spec, "source": src, "n": len(s), "beta_std": b_,
                             "ci_low": b_ - 1.96 * se_, "ci_high": b_ + 1.96 * se_, "r2": r2_})
            rows.append({"outcome": label, "spec": spec, "source": "Difference GGD - RIVM (bootstrap)", "n": len(s),
                         "beta_std": bg - br, "ci_low": np.nanpercentile(diffs, 2.5),
                         "ci_high": np.nanpercentile(diffs, 97.5), "r2": np.nan})
    c = pd.DataFrame(rows).round(4)
    c.to_csv(OUT / "ggd_vs_rivm_coefficients.csv", index=False)
    c["est"] = c.apply(lambda r: f"{r.beta_std:+.2f} [{r.ci_low:+.2f}, {r.ci_high:+.2f}]", axis=1)
    print(c.pivot_table(index=["outcome", "spec"], columns="source", values="est", aggfunc="first").to_string())
    print(c[~c.source.str.startswith("Diff")].pivot_table(index=["outcome", "spec"], columns="source", values="r2").round(2))


if __name__ == "__main__":
    main()
