"""RQ3: does the social-housing / health association depend on spatial concentration?

H3: the adjusted association is more favourable where social housing is
dispersed among mixed-tenure areas than where it is spatially concentrated.

1. Descriptive concentration per city (core cross-sections):
   - global Moran's I of the social-housing share (8 nearest neighbours)
   - Local Moran's I (LISA, 999 permutations, p < 0.05): "high-high" units =
     high share surrounded by high-share neighbours = CONCENTRATED clusters
   - share of the social stock located in high-high clusters
   - index of dissimilarity between social and other households (0 = even, 1 = fully separated)
2. Models (London = main test, direct outcome; NYC = secondary, PLACES outcomes are
   model-based so neighbour effects can only reflect composition; Amsterdam =
   descriptive only, see results/rq1/rivm_predictor_check.md):
   SLX   y ~ own share + neighbours' share (W x) + own x neighbours' + M2 controls
         H3 predicts a POSITIVE interaction (own share worse where surrounded by social housing)
   LISA  y ~ own share + concentrated (high-high) + own x concentrated + M2 controls
   High-share subgroup (London top quartile; NYC tracts with >= 10% public housing):
         y ~ concentrated (vs dispersed high-share) + own share + M2 controls
   Population-weighted LS, within-city z-scores (dummies left 0/1), HC1 SEs.
   London SLX also refit as a spatial error model (unweighted) as a check.

Outputs: results/rq3/
Usage: python scripts/rq3_concentration.py
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from esda.moran import Moran, Moran_Local
from libpysal.weights import KNN, lag_spatial

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from rq1_spatial import centroids  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = ROOT / "results" / "rq3"
SAMPLES = {"London": 2021, "Amsterdam": 2022, "New York City": 2022}
DEMOG = ["age_65plus_pct", "age_child_pct", "minority_pct", "single_person_hh_pct", "log_pop_density"]
OUTCOMES = {"London": ["poor_health_pct"],
            "New York City": ["poor_health_pct", "obesity_pct", "inactivity_pct", "mental_distress_pct"]}


def prepare(d: pd.DataFrame, cents: dict, city: str):
    c = d[(d.city == city) & (d.wave == SAMPLES[city]) & d.include_in_analysis].copy()
    c["unit_id"] = c.unit_id.astype(str)
    c = c[c.unit_id.isin(cents[city].index)].dropna(subset=["social_housing_pct"]).reset_index(drop=True)
    xy = cents[city].loc[c.unit_id, ["x", "y"]].to_numpy()
    w = KNN.from_array(xy, k=8)
    w.transform = "r"
    x = c.social_housing_pct.to_numpy()
    c["nbr_share"] = lag_spatial(w, x)
    lm = Moran_Local(x, w, permutations=999, seed=410)
    sig = lm.p_sim < 0.05
    c["lisa"] = np.select([sig & (lm.q == 1), sig & (lm.q == 3), sig & (lm.q == 4), sig & (lm.q == 2)],
                          ["High-high (concentrated)", "Low-low", "High-low (dispersed outlier)", "Low-high"], "Not significant")
    c["concentrated"] = (c.lisa == "High-high (concentrated)").astype(float)
    c["log_income"] = np.log(c.income.where(c.income > 0))
    return c, w


def describe(c: pd.DataFrame, w, city: str) -> dict:
    x = c.social_housing_pct.to_numpy()
    s = c.social_housing_count.fillna(0).to_numpy()
    tot = (c.dwellings if city != "London" else c.households).to_numpy()
    o = np.clip(tot - s, 0, None)
    dis = 0.5 * np.nansum(np.abs(s / np.nansum(s) - o / np.nansum(o)))
    mi = Moran(x, w, permutations=999)
    return {"city": city, "units": len(c), "global_morans_i": mi.I, "p_perm": mi.p_sim,
            "dissimilarity_index": dis,
            "high_high_units": int((c.lisa == "High-high (concentrated)").sum()),
            "pct_social_stock_in_high_high": 100 * s[c.concentrated == 1].sum() / s.sum(),
            "high_low_units": int((c.lisa == "High-low (dispersed outlier)").sum()),
            "units_with_any_social": int((x > 0).sum()),
            "median_share_where_any": float(np.median(x[x > 0]))}


def zfit(df, y, cont, dummies=(), inter=()):
    """WLS on within-sample z-scores of continuous vars; dummies kept 0/1; interactions built from z / dummies."""
    Z = (df[[y] + cont] - df[[y] + cont].mean()) / df[[y] + cont].std(ddof=0)
    X = Z[cont].copy()
    for dmy in dummies:
        X[dmy] = df[dmy]
    for a, b in inter:
        X[f"{a} x {b}"] = X[a] * X[b]
    return sm.WLS(Z[y], sm.add_constant(X), weights=df.population).fit(cov_type="HC1")


def collect(rows, city, outcome, model, m, terms, n):
    for t in terms:
        b, se = m.params[t], m.bse[t]
        rows.append({"city": city, "outcome": outcome, "model": model, "term": t, "n": n, "beta": b,
                     "ci_low": b - 1.96 * se, "ci_high": b + 1.96 * se, "p": m.pvalues[t], "r2": m.rsquared})


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(ROOT / "data" / "processed" / "housing_health_combined.csv", low_memory=False)
    cents = centroids()
    desc, rows, units = [], [], []
    for city in SAMPLES:
        c, w = prepare(d, cents, city)
        desc.append(describe(c, w, city))
        units.append(c[["city", "unit_id", "social_housing_pct", "nbr_share", "lisa"]])
        if city not in OUTCOMES:
            continue
        inc = ["log_income"] + (["low_income_pct"] if c.low_income_pct.notna().any() else [])
        hi_cut = c.social_housing_pct.quantile(0.75) if city == "London" else 10.0
        for y in OUTCOMES[city]:
            s = c.dropna(subset=[y] + DEMOG + inc).reset_index(drop=True)
            ctrl = DEMOG + inc
            m = zfit(s, y, ["social_housing_pct"] + ctrl)
            collect(rows, city, y, "M2 (reference)", m, ["social_housing_pct"], len(s))
            m = zfit(s, y, ["social_housing_pct", "nbr_share"] + ctrl, inter=[("social_housing_pct", "nbr_share")])
            collect(rows, city, y, "SLX", m, ["social_housing_pct", "nbr_share", "social_housing_pct x nbr_share"], len(s))
            # is the interaction just curvature in own share? add own share squared
            m = zfit(s, y, ["social_housing_pct", "nbr_share"] + ctrl,
                     inter=[("social_housing_pct", "nbr_share"), ("social_housing_pct", "social_housing_pct")])
            collect(rows, city, y, "SLX + own share squared", m,
                    ["social_housing_pct", "nbr_share", "social_housing_pct x nbr_share", "social_housing_pct x social_housing_pct"], len(s))
            m = zfit(s, y, ["social_housing_pct"] + ctrl, dummies=["concentrated"], inter=[("social_housing_pct", "concentrated")])
            collect(rows, city, y, "LISA interaction", m, ["social_housing_pct", "concentrated", "social_housing_pct x concentrated"], len(s))
            hs = s[s.social_housing_pct >= hi_cut].reset_index(drop=True)
            m = zfit(hs, y, ["social_housing_pct"] + ctrl, dummies=["concentrated"])
            collect(rows, city, y, f"High-share subgroup (share >= {hi_cut:.1f}%): concentrated vs dispersed",
                    m, ["concentrated", "social_housing_pct"], len(hs))
            if city == "London":
                from spreg import ML_Error
                Z = (s[[y, "social_housing_pct", "nbr_share"] + ctrl] - s[[y, "social_housing_pct", "nbr_share"] + ctrl].mean()) \
                    / s[[y, "social_housing_pct", "nbr_share"] + ctrl].std(ddof=0)
                Z["social_housing_pct x nbr_share"] = Z.social_housing_pct * Z.nbr_share
                xs = ["social_housing_pct", "nbr_share", "social_housing_pct x nbr_share"] + ctrl
                xy = cents[city].loc[s.unit_id, ["x", "y"]].to_numpy()
                ws = KNN.from_array(xy, k=8)
                ws.transform = "r"
                sem = ML_Error(Z[[y]].to_numpy(), Z[xs].to_numpy(), w=ws, name_x=xs)
                for t in xs[:3]:
                    i = sem.name_x.index(t)
                    b, se = float(sem.betas[i][0]), float(sem.std_err[i])
                    rows.append({"city": city, "outcome": y, "model": "SLX, spatial error (unweighted)", "term": t,
                                 "n": len(s), "beta": b, "ci_low": b - 1.96 * se, "ci_high": b + 1.96 * se,
                                 "p": float(sem.z_stat[i][1]), "r2": np.nan})
        # mean outcome by class (descriptive)
    desc = pd.DataFrame(desc).round(3)
    res = pd.DataFrame(rows).round(4)
    desc.to_csv(OUT / "rq3_concentration_by_city.csv", index=False)
    res.to_csv(OUT / "rq3_coefficients.csv", index=False)
    pd.concat(units).to_csv(OUT / "rq3_unit_lisa_classes.csv", index=False)
    with pd.option_context("display.width", 220, "display.max_colwidth", 70):
        print(desc.to_string(index=False))
        print(res[["city", "outcome", "model", "term", "n", "beta", "ci_low", "ci_high", "p"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
