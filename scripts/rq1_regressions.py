"""RQ1: within-city cross-sectional association of social-housing share with health.

Proposal section 4.3. For each city's core cross-section (London 2021,
Amsterdam 2022, NYC 2022) and each available outcome, fit nested
population-weighted least-squares models:

    M0  outcome ~ social_housing                               (unadjusted)
    M1  M0 + demographics: % 65+, % children, % minority,
             % one-person households, log density
    M2  M1 + income: log(income) [+ % low income / poverty where available]
    M3  M2 + district fixed effects (London borough, Amsterdam wijk, NYC borough)

All four models use the SAME complete-case sample so the social-housing
coefficient is comparable across steps. Continuous variables are z-scored
within city (on that sample), so coefficients read "SD change in the outcome
per 1 SD more social housing" and can be compared across cities. A raw-unit
version ("percentage points of outcome per +10 pp social housing") is also
reported. SEs: HC1 (heteroskedasticity-robust) and, as a check,
cluster-robust by district.

Spatial check: Moran's I of M2/M3 residuals for NYC (8 nearest tract
centroids from the Census Gazetteer). London / Amsterdam centroids are not
downloaded yet.

Outputs in results/rq1/.
Usage: python scripts/rq1_regressions.py
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "rq1"
RNG = np.random.default_rng(410)
# Amsterdam M3 has more parameters (103) than wijk clusters (96), so statsmodels warns that the
# cluster-robust joint F-test is rank deficient. That F-test is not used; per-coefficient
# cluster SEs are still reported, with that caveat noted in results/rq1/README.md.
warnings.filterwarnings("ignore", message="covariance of constraints does not have full rank")

SAMPLES = {"London": 2021, "Amsterdam": 2022, "New York City": 2022}
OUTCOMES = {
    "poor_health_pct": "Poor general health",
    "obesity_pct": "Obesity",
    "inactivity_pct": "Physical inactivity",
    "mental_distress_pct": "Poor mental health",
}
EXPOSURE = "social_housing_pct"
DEMOG = ["age_65plus_pct", "age_child_pct", "minority_pct", "single_person_hh_pct", "log_pop_density"]
INCOME = ["log_income", "low_income_pct"]


def load() -> pd.DataFrame:
    d = pd.read_csv(ROOT / "data" / "processed" / "housing_health_combined.csv", low_memory=False)
    d = d[d.include_in_analysis & (d.wave == d.city.map(SAMPLES))].copy()
    d["log_income"] = np.log(d.income.where(d.income > 0))
    return d


def zscore(s: pd.Series) -> pd.Series:
    return (s - s.mean()) / s.std(ddof=0)


def fit(y, X, w, groups):
    m = sm.WLS(y, sm.add_constant(X, has_constant="add"), weights=w)
    hc = m.fit(cov_type="HC1")
    cl = m.fit(cov_type="cluster", cov_kwds={"groups": groups})
    return hc, cl


def morans_i(resid: np.ndarray, coords: np.ndarray, k: int = 8, perms: int = 999) -> tuple[float, float]:
    """Moran's I with row-standardised k-nearest-neighbour weights; permutation p (two-sided)."""
    lat = np.radians(coords[:, 0])
    xy = np.column_stack([coords[:, 1] * np.cos(lat.mean()), coords[:, 0]])
    dist = ((xy[:, None, :] - xy[None, :, :]) ** 2).sum(-1)
    np.fill_diagonal(dist, np.inf)
    nn = np.argsort(dist, axis=1)[:, :k]
    z = resid - resid.mean()

    def stat(v):
        return float((v * v[nn].mean(axis=1)).sum() / (v ** 2).sum())

    i_obs = stat(z)
    sims = np.array([stat(RNG.permutation(z)) for _ in range(perms)])
    p = (np.sum(np.abs(sims - sims.mean()) >= abs(i_obs - sims.mean())) + 1) / (perms + 1)
    return i_obs, float(p)


def nyc_coords(ids: pd.Series) -> np.ndarray:
    g = pd.read_csv(ROOT / "data" / "raw" / "nyc" / "gazetteer_2022_tracts_ny.txt", sep="\t", dtype={"GEOID": str})
    g.columns = g.columns.str.strip()
    g = g.set_index("GEOID")
    return g.loc[ids, ["INTPTLAT", "INTPTLONG"]].to_numpy(float)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = load()
    coef_rows, fit_rows, vif_rows, moran_rows, sample_rows = [], [], [], [], []
    tables = []

    for city in SAMPLES:
        c = data[data.city == city]
        income_vars = [v for v in INCOME if c[v].notna().any()]
        for outcome, label in OUTCOMES.items():
            if c[outcome].isna().all():
                continue
            cols = [outcome, EXPOSURE] + DEMOG + income_vars
            s = c.dropna(subset=cols + ["population", "district_id"]).copy()
            sample_rows.append({"city": city, "outcome": outcome, "eligible": len(c), "n": len(s),
                                "dropped_incomplete": len(c) - len(s),
                                "population": int(s.population.sum())})
            raw_sd_y, raw_sd_x = s[outcome].std(ddof=0), s[EXPOSURE].std(ddof=0)
            z = s[cols].apply(zscore)
            fe = pd.get_dummies(s.district_id, prefix="d", drop_first=True, dtype=float)
            specs = {
                "M0": [EXPOSURE],
                "M1": [EXPOSURE] + DEMOG,
                "M2": [EXPOSURE] + DEMOG + income_vars,
            }
            designs = {k: z[v] for k, v in specs.items()}
            designs["M3"] = pd.concat([z[specs["M2"]], fe], axis=1)
            for model, X in designs.items():
                hc, cl = fit(z[outcome], X, s.population, s.district_id)
                b, se = hc.params[EXPOSURE], hc.bse[EXPOSURE]
                coef_rows.append({
                    "city": city, "outcome": outcome, "outcome_label": label, "model": model, "n": len(s),
                    "beta_std": b, "se_hc1": se, "ci_low": b - 1.96 * se, "ci_high": b + 1.96 * se,
                    "p_hc1": hc.pvalues[EXPOSURE],
                    "se_cluster": cl.bse[EXPOSURE], "p_cluster": cl.pvalues[EXPOSURE],
                    "n_clusters": s.district_id.nunique(),
                    "pp_per_10pp_social": b * raw_sd_y / raw_sd_x * 10,
                    "pp_per_10pp_ci_low": (b - 1.96 * se) * raw_sd_y / raw_sd_x * 10,
                    "pp_per_10pp_ci_high": (b + 1.96 * se) * raw_sd_y / raw_sd_x * 10,
                })
                fit_rows.append({"city": city, "outcome": outcome, "model": model, "n": len(s),
                                 "k_params": int(hc.df_model) + 1, "r2": hc.rsquared, "adj_r2": hc.rsquared_adj})
                tables.append(f"\n{'=' * 90}\n{city} | {label} | {model}\n{'=' * 90}\n"
                              + str(hc.summary(slim=False)).split("Notes:")[0])
                if city == "New York City" and model in ("M2", "M3"):
                    i, p = morans_i(hc.resid.to_numpy(), nyc_coords(s.unit_id.astype(str)))
                    moran_rows.append({"city": city, "outcome": outcome, "model": model, "morans_i": i,
                                       "p_perm": p, "neighbours": "8 nearest tract centroids"})
            if outcome == "poor_health_pct":
                Xv = sm.add_constant(z[specs["M2"]])
                for j, v in enumerate(Xv.columns[1:], start=1):
                    vif_rows.append({"city": city, "variable": v, "vif": variance_inflation_factor(Xv.values, j)})

    coefs = pd.DataFrame(coef_rows)
    m0 = coefs[coefs.model == "M0"].set_index(["city", "outcome"]).beta_std
    coefs["attenuation_vs_M0_pct"] = [
        100 * (1 - r.beta_std / m0[(r.city, r.outcome)]) if r.model != "M0" else 0.0 for r in coefs.itertuples()
    ]
    round4 = lambda df: df.round(4)
    round4(coefs).to_csv(OUT / "rq1_coefficients.csv", index=False)
    round4(pd.DataFrame(fit_rows)).to_csv(OUT / "rq1_model_fit.csv", index=False)
    round4(pd.DataFrame(vif_rows)).to_csv(OUT / "rq1_vif_M2_poor_health.csv", index=False)
    round4(pd.DataFrame(moran_rows)).to_csv(OUT / "rq1_morans_i_nyc.csv", index=False)
    pd.DataFrame(sample_rows).to_csv(OUT / "rq1_samples.csv", index=False)
    (OUT / "rq1_full_tables.txt").write_text("".join(tables), encoding="utf-8")

    show = coefs.pivot_table(index=["city", "outcome"], columns="model", values="beta_std").round(3)
    print(show.to_string())
    print(pd.DataFrame(moran_rows).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
