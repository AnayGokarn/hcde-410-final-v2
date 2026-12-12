"""NYC cross-check: directly surveyed CHS outcomes vs model-based PLACES (proposal 2.5 / 4.4).

CDC PLACES tract estimates are predicted from age, sex, race/ethnicity,
education and county poverty, so adjusting for demographics and income can
shrink their social-housing association by construction. The NYC Community
Health Survey (CHS) is a direct, weighted survey estimate, published for the
42 United Hospital Fund (UHF42) neighbourhoods.

Steps
1. Assign every 2020 census tract to a UHF42 neighbourhood (tract internal
   point from the Census Gazetteer, point-in-polygon on the UHF42 boundaries;
   nearest polygon for the few points that fall in water / outside).
2. Aggregate the NYC 2022 wave to UHF42: public-housing units / ACS housing
   units; population-weighted controls; PLACES outcomes weighted by population.
3. For each outcome, fit the same models with the CHS outcome and with the
   aggregated PLACES outcome on the identical 42 areas:
     M0          social housing only
     M2-lite     + log income, % poverty, % 65+, % minority  (main; n=42 can't carry more)
     M2-full     + % children, % one-person households, log density (sensitivity)
   Population-weighted LS, z-scored within the 42 areas, HC3 SEs (small n).
4. Bootstrap (2,000 resamples of UHFs) the difference beta_CHS - beta_PLACES.

Outcome pairs (CHS 2022 unless noted / PLACES 2024 release = BRFSS 2022)
  poor health  100 - % excellent/very good/good   /  ghlth (fair/poor)
  obesity      % BMI >= 30                         /  obesity
  inactivity   100 - % any exercise past 30 days   /  lpa (no leisure-time activity)
  mental       % current depression (PHQ-8), 2021-22 pooled  /  mhlth (frequent mental distress)
               (definitions differ for this pair; compare patterns only)

Outputs: results/rq1/chs/
Usage: python scripts/chs_crosscheck.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "nyc"
CHS = RAW / "chs"
OUT = ROOT / "results" / "rq1" / "chs"
RNG = np.random.default_rng(410)

# (CHS indicator file, MeasureID, period, reverse?, PLACES column, label)
PAIRS = {
    "poor_health": (2232, 1059, "2022", True, "ghlth_crudeprev", "Poor general health"),
    "obesity": (2063, 506, "2022", False, "obesity_crudeprev", "Obesity"),
    "inactivity": (2060, 500, "2022", True, "lpa_crudeprev", "Physical inactivity"),
    "mental": (2417, 1323, "2021-22", False, "mhlth_crudeprev", "Poor mental health*"),
}
SPECS = {
    "M0": [],
    "M2-lite": ["log_income", "low_income_pct", "age_65plus_pct", "minority_pct"],
    "M2-full": ["log_income", "low_income_pct", "age_65plus_pct", "minority_pct",
                "age_child_pct", "single_person_hh_pct", "log_pop_density"],
}


def tract_to_uhf() -> pd.Series:
    g = json.load(open(CHS / "UHF42.geojson", encoding="utf-8"))
    polys = [(int(f["properties"]["GEOCODE"]), shape(f["geometry"])) for f in g["features"]
             if int(f["properties"]["GEOCODE"]) > 0]
    codes = np.array([c for c, _ in polys])
    tree = STRtree([p for _, p in polys])
    gaz = pd.read_csv(RAW / "gazetteer_2022_tracts_ny.txt", sep="\t", dtype={"GEOID": str})
    gaz.columns = gaz.columns.str.strip()
    gaz = gaz[gaz.GEOID.str[:5].isin(["36005", "36047", "36061", "36081", "36085"])]
    out, nearest = {}, 0
    for gid, lat, lon in gaz[["GEOID", "INTPTLAT", "INTPTLONG"]].itertuples(index=False):
        pt = Point(float(lon), float(lat))
        hits = [i for i in tree.query(pt) if polys[i][1].contains(pt)]
        if not hits:
            hits = [tree.nearest(pt)]
            nearest += 1
        out[gid] = codes[hits[0]]
    print(f"tracts assigned: {len(out)} ({nearest} by nearest polygon)")
    return pd.Series(out, name="uhf42")


def chs_outcomes() -> pd.DataFrame:
    tp = {t["TimePeriodID"]: str(t["TimePeriod"]) for t in json.load(open(CHS / "ehdp_timeperiods.json", encoding="utf-8"))}
    cols = {}
    for key, (ind, mid, period, rev, _, _) in PAIRS.items():
        d = pd.DataFrame(json.load(open(CHS / f"ehdp_indicator_{ind}.json", encoding="utf-8")))
        d = d[(d.GeoType == "UHF42") & (d.MeasureID == mid) & (d.TimePeriodID.map(tp) == period)]
        v = d.set_index("GeoID").Value.astype(float)
        cols[f"chs_{key}"] = 100 - v if rev else v
        cols[f"chs_{key}_flag"] = d.set_index("GeoID").Note.fillna("").str.contains("small numbers")
    return pd.DataFrame(cols)


def uhf_frame(t2u: pd.Series) -> pd.DataFrame:
    d = pd.read_csv(ROOT / "data" / "processed" / "housing_health_combined.csv", low_memory=False)
    d = d[(d.city == "New York City") & (d.wave == 2022) & (d.population.fillna(0) > 0)].copy()
    d["unit_id"] = d.unit_id.astype(str)
    d["uhf42"] = d.unit_id.map(t2u)
    pl = pd.read_csv(RAW / "places_2024release_nyc_tracts.csv", dtype={"tractfips": str}).set_index("tractfips")
    for _, _, _, _, col, _ in PAIRS.values():
        d[col] = d.unit_id.map(pl[col])
    d["land_km2"] = d.population / d.pop_density_km2
    d["log_income"] = np.log(d.income.where(d.income > 0))

    def wmean(g, col, w):
        m = g[col].notna() & g[w].notna()
        return np.average(g.loc[m, col], weights=g.loc[m, w]) if m.any() else np.nan

    rows = []
    for u, g in d.groupby("uhf42"):
        r = {"uhf42": u, "population": g.population.sum(), "tracts": len(g),
             "social_housing_pct": 100 * g.social_housing_count.fillna(0).sum() / g.dwellings.sum(),
             "log_pop_density": np.log(g.population.sum() / g.land_km2.sum())}
        for c in ["low_income_pct", "age_65plus_pct", "minority_pct", "age_child_pct", "log_income"]:
            r[c] = wmean(g, c, "population")
        r["single_person_hh_pct"] = wmean(g, "single_person_hh_pct", "households")
        for key, (_, _, _, _, col, _) in PAIRS.items():
            r[f"places_{key}"] = wmean(g, col, "population")
        rows.append(r)
    return pd.DataFrame(rows).set_index("uhf42")


def beta(df: pd.DataFrame, y: str, xs: list[str]):
    cols = [y, "social_housing_pct"] + xs
    z = (df[cols] - df[cols].mean()) / df[cols].std(ddof=0)
    f = sm.WLS(z[y], sm.add_constant(z[["social_housing_pct"] + xs]), weights=df.population).fit(cov_type="HC3")
    return f.params["social_housing_pct"], f.bse["social_housing_pct"], f.rsquared


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    t2u = tract_to_uhf()
    u = uhf_frame(t2u).join(chs_outcomes(), how="inner")
    u.round(4).to_csv(OUT / "uhf42_analysis_frame.csv")
    print(f"UHF42 areas in analysis: {len(u)}; population {u.population.sum():,.0f}")

    coef_rows, agree_rows = [], []
    for key, (*_, label) in PAIRS.items():
        cy, py = f"chs_{key}", f"places_{key}"
        s = u.dropna(subset=[cy, py] + SPECS["M2-full"] + ["social_housing_pct"])
        agree_rows.append({"outcome": label, "n": len(s),
                           "pearson_r_chs_places": np.corrcoef(s[cy], s[py])[0, 1],
                           "chs_mean": s[cy].mean(), "places_mean": s[py].mean(),
                           "chs_small_number_flags": int(s[f"{cy}_flag"].sum())})
        for spec, xs in SPECS.items():
            bc, sec, r2c = beta(s, cy, xs)
            bp, sep, r2p = beta(s, py, xs)
            idx = np.arange(len(s))
            diffs = []
            for _ in range(2000):
                b = s.iloc[RNG.choice(idx, len(idx), replace=True)]
                try:
                    diffs.append(beta(b, cy, xs)[0] - beta(b, py, xs)[0])
                except Exception:
                    continue
            diffs = np.array(diffs)
            for src, b_, se_, r2_ in [("CHS (direct survey)", bc, sec, r2c), ("PLACES (model-based)", bp, sep, r2p)]:
                coef_rows.append({"outcome": label, "spec": spec, "source": src, "n": len(s),
                                  "beta_std": b_, "ci_low": b_ - 1.96 * se_, "ci_high": b_ + 1.96 * se_, "r2": r2_})
            coef_rows.append({"outcome": label, "spec": spec, "source": "Difference CHS - PLACES (bootstrap)",
                              "n": len(s), "beta_std": bc - bp, "ci_low": np.percentile(diffs, 2.5),
                              "ci_high": np.percentile(diffs, 97.5), "r2": np.nan})
    coefs = pd.DataFrame(coef_rows).round(4)
    agree = pd.DataFrame(agree_rows).round(3)
    coefs.to_csv(OUT / "chs_vs_places_coefficients.csv", index=False)
    agree.to_csv(OUT / "chs_vs_places_agreement.csv", index=False)
    t2u.rename_axis("tract_geoid_2020").to_csv(OUT / "tract2020_to_uhf42.csv")
    print(agree.to_string(index=False))
    print(coefs.pivot_table(index=["outcome", "spec"], columns="source", values="beta_std").round(3).to_string())


if __name__ == "__main__":
    main()
