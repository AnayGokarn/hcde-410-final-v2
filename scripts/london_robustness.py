"""London RQ1 robustness checks (proposal 4.4).

London is the study's strongest evidence: a direct full-count health outcome
and a persistent adjusted association (M2 = 0.55 SD). Each check below
changes ONE thing relative to the population-weighted M2 baseline on the
2021 MSOA cross-section (unless stated), with the outcome % bad/very bad
health, within-sample z-scores and HC1 SEs, as in rq1_regressions.py.

  exposure split   council-only and housing-association-only renting (separately, then jointly)
  unweighted       OLS without population weights
  influence trim   drop the 1% of MSOAs with the largest Cook's distance in M2
  detailed age     + % 15-29, % 50-64, % 75+ (reference 30-49; 0-14 and 65+ already in)
  Census SES       + % no qualifications, % degree-level (L4+), % routine/semi-routine (NS-SeC L12-13),
                   % never worked / long-term unemployed (L14)        [Census 2021 TS067, TS062]
  IMD income       + IMD 2019 income-deprivation rate (LSOA, population-weighted to MSOA).
                   Employment and health domains are NOT used: both count sickness/disability benefits.
  kitchen sink     M2 + detailed age + Census SES + IMD income + borough fixed effects
  broader outcome  % fair, bad or very bad health (closer to NYC "fair/poor" and Amsterdam "not good")
  borough scale    33 boroughs, M0 and a 3-control model (n is too small for M2)
  2011             the same M0/M2 on the 2011 Census (pre-COVID; 2011 MSOAs, income 2011/12)

Outputs: results/rq1/london_robustness/
Usage: python scripts/london_robustness.py
"""
from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "london"
OUT = ROOT / "results" / "rq1" / "london_robustness"
DEMOG = ["age_65plus_pct", "age_child_pct", "minority_pct", "single_person_hh_pct", "log_pop_density"]
M2 = DEMOG + ["log_income"]
Y = "poor_health_pct"


def census2021(table: str) -> pd.DataFrame:
    with zipfile.ZipFile(RAW / f"census2021-{table}.zip") as z:
        d = pd.read_csv(z.open(f"census2021-{table}-msoa.csv"))
    d.columns = [c.replace("; measures: Value", "") for c in d.columns]
    return d.set_index("geography code")


def pct(a, b):
    return 100 * a / b


def extras_2021(ids: pd.Index) -> pd.DataFrame:
    x = pd.DataFrame(index=ids)
    age = census2021("ts007a").loc[ids]
    col = lambda lo, hi: [c for c in age.columns if c.startswith("Age: Aged") and any(
        f"{a} to" in c or f"Aged {a} years and over" in c for a in range(lo, hi + 1, 5))]
    x["age_15_29_pct"] = pct(age[col(15, 25)].sum(axis=1), age["Age: Total"])
    x["age_50_64_pct"] = pct(age[col(50, 60)].sum(axis=1), age["Age: Total"])
    x["age_75plus_pct"] = pct(age[col(75, 85)].sum(axis=1), age["Age: Total"])
    q = census2021("ts067").loc[ids]
    qt = q["Highest level of qualification: Total: All usual residents aged 16 years and over"]
    x["no_qual_pct"] = pct(q["Highest level of qualification: No qualifications"], qt)
    x["degree_pct"] = pct(q["Highest level of qualification: Level 4 qualifications and above"], qt)
    n = census2021("ts062").loc[ids]
    nc = lambda key: [c for c in n.columns if key in c][0]
    nt = n[nc("Total: All usual residents aged 16")]
    x["routine_pct"] = pct(n[nc("L12 Semi-routine")] + n[nc("L13 Routine")], nt)
    x["never_worked_pct"] = pct(n[nc("L14.1 and L14.2")], nt)
    hl = census2021("ts037").loc[ids]
    x["fair_or_worse_pct"] = pct(hl["General health: Fair health"] + hl["General health: Bad health"]
                                 + hl["General health: Very bad health"], hl["General health: Total: All usual residents"])
    return x


def imd_income(d21: pd.DataFrame, all_rows: pd.DataFrame) -> pd.Series:
    """IMD 2019 income rate: LSOA11 -> MSOA11 (name convention) -> MSOA21 via harmonised units."""
    imd = pd.read_csv(RAW / "imd2019_file7_all_scores.csv")
    names = pd.read_csv(RAW / "census2011-ks402ew-london-msoa.csv").drop_duplicates("GEOGRAPHY_CODE")
    imd["MSOA11CD"] = imd["LSOA name (2011)"].str[:-1].map(names.set_index("GEOGRAPHY_NAME").GEOGRAPHY_CODE)
    imd = imd.dropna(subset=["MSOA11CD"])
    pop = "Total population: mid 2015 (excluding prisoners)"
    m11 = imd.groupby("MSOA11CD").apply(lambda g: np.average(g["Income Score (rate)"], weights=g[pop]))
    pop11 = imd.groupby("MSOA11CD")[pop].sum()
    l11 = all_rows[(all_rows.city == "London") & (all_rows.wave == 2011)].set_index("unit_id")
    h = pd.DataFrame({"h": l11.harmonised_unit_id, "v": m11.reindex(l11.index), "w": pop11.reindex(l11.index)})
    per_h = h.groupby("h").apply(lambda g: np.average(g.v, weights=g.w))
    return 100 * d21.harmonised_unit_id.map(per_h)


def fit(df, y, xs, weights=True, fe=None, cov="HC1"):
    cols = list(dict.fromkeys([y] + xs))
    z = (df[cols] - df[cols].mean()) / df[cols].std(ddof=0)
    X = z[xs]
    if fe is not None:
        X = pd.concat([X, pd.get_dummies(df[fe], prefix="fe", drop_first=True, dtype=float)], axis=1)
    w = df.population if weights else np.ones(len(df))
    m = sm.WLS(z[y], sm.add_constant(X), weights=w).fit(cov_type=cov)
    return m


def row(check, spec, m, df, var="social_housing_pct", y=Y):
    b, se = m.params[var], m.bse[var]
    scale = df[y].std(ddof=0) / df[var].std(ddof=0) * 10
    return {"check": check, "spec": spec, "n": int(m.nobs), "variable": var, "beta_std": b,
            "ci_low": b - 1.96 * se, "ci_high": b + 1.96 * se, "p": m.pvalues[var],
            "pp_per_10pp": b * scale, "r2": m.rsquared}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    allr = pd.read_csv(ROOT / "data" / "processed" / "housing_health_combined.csv", low_memory=False)
    d = allr[(allr.city == "London") & allr.include_in_analysis].copy()
    d["log_income"] = np.log(d.income)
    d21 = d[d.wave == 2021].set_index("unit_id")
    d21 = d21.join(extras_2021(d21.index))
    d21["imd_income_pct"] = imd_income(d21, allr)
    AGE = ["age_15_29_pct", "age_50_64_pct", "age_75plus_pct"]
    SES = ["no_qual_pct", "degree_pct", "routine_pct", "never_worked_pct"]
    assert d21[["social_housing_pct", Y] + M2 + AGE + SES + ["imd_income_pct"]].notna().all().all()
    S = ["social_housing_pct"]
    rows = []

    # baseline
    for spec, xs, fe in [("M0", S, None), ("M2 (baseline)", S + M2, None), ("M3 (+ borough FE)", S + M2, "district_id")]:
        rows.append(row("Baseline", spec, fit(d21, Y, xs, fe=fe), d21))
    # exposure split
    rows.append(row("Exposure", "Council renting only (M2)", fit(d21, Y, ["council_rent_pct"] + M2), d21, "council_rent_pct"))
    rows.append(row("Exposure", "Housing association only (M2)", fit(d21, Y, ["housing_assoc_rent_pct"] + M2), d21, "housing_assoc_rent_pct"))
    mj = fit(d21, Y, ["council_rent_pct", "housing_assoc_rent_pct"] + M2)
    rows.append(row("Exposure", "Both jointly: council (M2)", mj, d21, "council_rent_pct"))
    rows.append(row("Exposure", "Both jointly: housing association (M2)", mj, d21, "housing_assoc_rent_pct"))
    # weighting
    rows.append(row("Weighting", "Unweighted M2", fit(d21, Y, S + M2, weights=False), d21))
    # influence
    # Cook's distance for the weighted M2: WLS == OLS on sqrt(weight)-scaled data
    cols = [Y] + S + M2
    z = (d21[cols] - d21[cols].mean()) / d21[cols].std(ddof=0)
    sw = np.sqrt(d21.population.to_numpy())
    Xw = sm.add_constant(z[S + M2]).to_numpy() * sw[:, None]
    cooks = sm.OLS(z[Y].to_numpy() * sw, Xw).fit().get_influence().cooks_distance[0]
    keep = cooks < np.quantile(cooks, 0.99)
    rows.append(row("Influence", f"Drop top 1% Cook's D ({(~keep).sum()} MSOAs)", fit(d21[keep], Y, S + M2), d21[keep]))
    # controls
    rows.append(row("Controls", "+ detailed age bands", fit(d21, Y, S + M2 + AGE), d21))
    rows.append(row("Controls", "+ Census SES (education, NS-SeC)", fit(d21, Y, S + M2 + SES), d21))
    rows.append(row("Controls", "+ IMD 2019 income deprivation", fit(d21, Y, S + M2 + ["imd_income_pct"]), d21))
    rows.append(row("Controls", "Kitchen sink (age + SES + IMD + borough FE)",
                    fit(d21, Y, S + M2 + AGE + SES + ["imd_income_pct"], fe="district_id"), d21))
    # outcome definition
    rows.append(row("Outcome", "Fair/bad/very bad health, M0", fit(d21, "fair_or_worse_pct", S), d21, y="fair_or_worse_pct"))
    rows.append(row("Outcome", "Fair/bad/very bad health, M2", fit(d21, "fair_or_worse_pct", S + M2), d21, y="fair_or_worse_pct"))
    # borough scale
    b = d21.assign(sh=d21.social_housing_count, hh=d21.households, ph=d21.poor_health_pct * d21.population / 100)
    g = b.groupby("district_id").agg(sh=("sh", "sum"), hh=("hh", "sum"), ph=("ph", "sum"), population=("population", "sum"))
    for c in ["log_income", "age_65plus_pct", "minority_pct"]:
        g[c] = b.groupby("district_id").apply(lambda x: np.average(x[c], weights=x.population))
    g["social_housing_pct"] = 100 * g.sh / g.hh
    g[Y] = 100 * g.ph / g.population
    rows.append(row("Scale", "Borough level (n=33), M0", fit(g, Y, S, cov="HC3"), g))
    rows.append(row("Scale", "Borough level (n=33), + income, 65+, minority", fit(g, Y, S + ["log_income", "age_65plus_pct", "minority_pct"], cov="HC3"), g))
    # 2011
    d11 = d[d.wave == 2011]
    rows.append(row("Year", "2011 Census, M0", fit(d11, Y, S), d11))
    rows.append(row("Year", "2011 Census, M2", fit(d11, Y, S + M2), d11))

    r = pd.DataFrame(rows).round(4)
    r.to_csv(OUT / "london_robustness.csv", index=False)
    with pd.option_context("display.width", 200):
        print(r[["check", "spec", "n", "variable", "beta_std", "ci_low", "ci_high", "pp_per_10pp", "r2"]].round(3).to_string(index=False))
    corr = d21[["social_housing_pct", "council_rent_pct", "housing_assoc_rent_pct", "imd_income_pct", "log_income",
                "no_qual_pct", "never_worked_pct"]].corr().round(2)
    corr.to_csv(OUT / "london_exposure_control_correlations.csv")
    print(corr.to_string())


if __name__ == "__main__":
    main()
