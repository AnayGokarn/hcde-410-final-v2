"""RQ2 (London): did health change differently where the social-housing share changed, 2011 -> 2021?

Design (proposal 4.3, H2): first differences on harmonised MSOA units, so
stable unmeasured differences between neighbourhoods (built form, reputation,
long-run deprivation) drop out.

Data: the 2011 and 2021 Census rows of data/processed/housing_health_combined.csv,
aggregated to harmonised_unit_id (982 units; split/merged MSOAs grouped via the
ONS exact-fit lookup). Counts are summed; percentages are re-derived from
population- (or household-) weighted means.

Models (population-weighted by the 2011 population, HC1 SEs; borough-clustered SEs as a check)
  FD0  d(poor health) ~ d(social share)
  FD1  + d(% 65+), d(% 0-14), d(% minority), d(% one-person hh), d(log density)
  FD2  + d(log mean net household income)         [main]
  FD3  + borough fixed effects (borough-specific trends)
  FD2+base  FD2 + 2011 levels of poor health and social share (regression to the mean / differential trends)

Decomposition of the change in share (exact):  d(S/H) = (S21 - S11)/H21  +  S11 (1/H21 - 1/H11)
  stock change   social-rented households gained or lost, relative to 2021 households
  dilution       share change from growth/decline in all households (e.g. new private building)

Units: coefficients in percentage points of poor health per +1 pp change in social share
(also SD-scaled). Moran's I of FD2 residuals with 8 nearest MSOA-2021 centroids.

Outputs: results/rq2/london/
Usage: python scripts/rq2_london.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from esda.moran import Moran
from libpysal.weights import KNN

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "rq2" / "london"
np.random.seed(410)

PCT_POP = ["poor_health_pct", "age_65plus_pct", "age_child_pct", "minority_pct"]
PCT_HH = ["single_person_hh_pct"]


def harmonised_panel() -> pd.DataFrame:
    d = pd.read_csv(ROOT / "data" / "processed" / "housing_health_combined.csv", low_memory=False)
    l = d[d.city == "London"].copy()
    l["area_km2"] = l.population / l.pop_density_km2
    l["log_income"] = np.log(l.income)

    def agg(g):
        r = {"population": g.population.sum(), "households": g.households.sum(),
             "social": g.social_housing_count.sum(), "area_km2": g.area_km2.sum(),
             "district_id": g.district_id.mode().iloc[0], "n_msoa": len(g)}
        for c in PCT_POP:
            r[c] = np.average(g[c], weights=g.population)
        for c in PCT_HH + ["log_income"]:
            r[c] = np.average(g[c], weights=g.households)
        return pd.Series(r)

    p = l.groupby(["harmonised_unit_id", "wave"]).apply(agg).unstack("wave")
    return p


def build_changes(p: pd.DataFrame) -> pd.DataFrame:
    w11, w21 = 2011, 2021
    c = pd.DataFrame(index=p.index)
    S11, S21 = p[("social", w11)].astype(float), p[("social", w21)].astype(float)
    H11, H21 = p[("households", w11)].astype(float), p[("households", w21)].astype(float)
    c["share_2011"] = 100 * S11 / H11
    c["share_2021"] = 100 * S21 / H21
    c["d_share"] = c.share_2021 - c.share_2011
    c["d_stock"] = 100 * (S21 - S11) / H21
    c["d_dilution"] = 100 * S11 * (1 / H21 - 1 / H11)
    assert np.allclose(c.d_stock + c.d_dilution, c.d_share)
    c["poor_2011"] = p[("poor_health_pct", w11)]
    c["d_poor"] = p[("poor_health_pct", w21)] - p[("poor_health_pct", w11)]
    for v in ["age_65plus_pct", "age_child_pct", "minority_pct", "single_person_hh_pct", "log_income"]:
        c[f"d_{v}"] = p[(v, w21)] - p[(v, w11)]
    c["d_log_density"] = (np.log(p[("population", w21)].astype(float) / p[("area_km2", w21)].astype(float))
                          - np.log(p[("population", w11)].astype(float) / p[("area_km2", w11)].astype(float)))
    c["pop_2011"] = p[("population", w11)].astype(float)
    c["hh_growth_pct"] = 100 * (H21 / H11 - 1)
    c["social_count_change"] = S21 - S11
    c["district_id"] = p[("district_id", w21)]
    c["n_msoa_2011"] = p[("n_msoa", w11)]
    c["n_msoa_2021"] = p[("n_msoa", w21)]
    return c


D_DEMOG = ["d_age_65plus_pct", "d_age_child_pct", "d_minority_pct", "d_single_person_hh_pct", "d_log_density"]


def fit(c, y, xs, fe=False):
    X = c[xs]
    if fe:
        X = pd.concat([X, pd.get_dummies(c.district_id, prefix="b", drop_first=True, dtype=float)], axis=1)
    X = sm.add_constant(X)
    m = sm.WLS(c[y], X, weights=c.pop_2011)
    return m.fit(cov_type="HC1"), m.fit(cov_type="cluster", cov_kwds={"groups": c.district_id})


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    c = build_changes(harmonised_panel())
    c.round(5).to_csv(OUT / "london_changes_2011_2021.csv")
    print(f"units: {len(c)}; split/merged groups: {int(((c.n_msoa_2011 > 1) | (c.n_msoa_2021 > 1)).sum())}")
    print(c[["d_share", "d_stock", "d_dilution", "d_poor", "hh_growth_pct"]].describe().round(2).to_string())

    specs = {
        "FD0": (["d_share"], False),
        "FD1": (["d_share"] + D_DEMOG, False),
        "FD2 (main)": (["d_share"] + D_DEMOG + ["d_log_income"], False),
        "FD3 (+ borough trends)": (["d_share"] + D_DEMOG + ["d_log_income"], True),
        "FD2 + 2011 levels": (["d_share"] + D_DEMOG + ["d_log_income", "poor_2011", "share_2011"], False),
        "FD2, decomposed": (["d_stock", "d_dilution"] + D_DEMOG + ["d_log_income"], False),
        "FD3, decomposed": (["d_stock", "d_dilution"] + D_DEMOG + ["d_log_income"], True),
    }
    rows = []
    sd_y = c.d_poor.std(ddof=0)
    for name, (xs, fe) in specs.items():
        hc, cl = fit(c, "d_poor", xs, fe)
        for v in [x for x in xs if x in ("d_share", "d_stock", "d_dilution")]:
            b, se = hc.params[v], hc.bse[v]
            rows.append({"model": name, "variable": v, "n": int(hc.nobs), "beta_pp_per_pp": b,
                         "ci_low": b - 1.96 * se, "ci_high": b + 1.96 * se, "p_hc1": hc.pvalues[v],
                         "se_cluster": cl.bse[v], "p_cluster": cl.pvalues[v],
                         "beta_std": b * c[v].std(ddof=0) / sd_y, "r2": hc.rsquared})
        if name == "FD2 (main)":
            main_fit = hc
    res = pd.DataFrame(rows)
    res.round(4).to_csv(OUT / "rq2_london_coefficients.csv", index=False)

    # spatial check on FD2 residuals (harmonised unit centroid = mean of its 2021 MSOA centroids)
    cents = pd.DataFrame([f["attributes"] for f in json.load(open(ROOT / "data" / "raw" / "london" / "msoa21_centroids_ew.json"))["features"]]).set_index("MSOA21CD")
    d = pd.read_csv(ROOT / "data" / "processed" / "housing_health_combined.csv", low_memory=False)
    m21 = d[(d.city == "London") & (d.wave == 2021)][["unit_id", "harmonised_unit_id"]]
    xy = m21.join(cents[["BNG_E", "BNG_N"]], on="unit_id").groupby("harmonised_unit_id")[["BNG_E", "BNG_N"]].mean().loc[c.index]
    w = KNN.from_array(xy.to_numpy(), k=8)
    w.transform = "r"
    mi = Moran(main_fit.resid.loc[c.index].to_numpy(), w, permutations=999)
    pd.DataFrame([{"model": "FD2 (main)", "morans_i": mi.I, "p_perm": mi.p_sim, "neighbours": "8 nearest"}]).round(4).to_csv(
        OUT / "rq2_london_morans_i.csv", index=False)

    # spatial error model for FD2 (unweighted; compare with unweighted OLS)
    from spreg import ML_Error, OLS as SOLS
    xs = ["d_share"] + D_DEMOG + ["d_log_income"]
    y = c[["d_poor"]].to_numpy()
    X = c[xs].to_numpy()
    ols_u = SOLS(y, X, name_x=xs)
    sem = ML_Error(y, X, w=w, name_x=xs)
    mi_sem = Moran(sem.e_filtered.flatten(), w, permutations=999)
    for est, mdl in [("OLS (unweighted)", ols_u), ("SEM (unweighted)", sem)]:
        i = mdl.name_x.index("d_share")
        b, se = float(mdl.betas[i][0]), float(mdl.std_err[i])
        rows.append({"model": f"FD2, {est}", "variable": "d_share", "n": len(c), "beta_pp_per_pp": b,
                     "ci_low": b - 1.96 * se, "ci_high": b + 1.96 * se,
                     "p_hc1": float((mdl.z_stat if hasattr(mdl, "z_stat") else mdl.t_stat)[i][1]),
                     "se_cluster": np.nan, "p_cluster": np.nan, "beta_std": b * c.d_share.std(ddof=0) / sd_y,
                     "r2": np.nan})
    res = pd.DataFrame(rows)
    res.round(4).to_csv(OUT / "rq2_london_coefficients.csv", index=False)
    print(f"SEM lambda = {float(sem.lam):.2f}; SEM residual Moran's I = {mi_sem.I:.3f} (p = {mi_sem.p_sim:.3f})")

    with pd.option_context("display.width", 200):
        print(res.round(3).to_string(index=False))
    print(f"Moran's I of FD2 residuals: {mi.I:.3f} (p = {mi.p_sim:.3f})")


if __name__ == "__main__":
    main()
