"""RQ1 spatial check and spatial regression models (proposal 4.3).

For each city's RQ1 sample and outcome, using the M2 (demographics + income)
and M3 (+ district fixed effects) specifications from rq1_regressions.py:

1. Unweighted OLS with spatial diagnostics: Moran's I of residuals
   (999 permutations) and LM / robust-LM tests for lag vs error dependence.
2. Spatial error model (SEM, maximum likelihood): social-housing coefficient.
3. Spatial lag model (SLM, ML): direct and total impacts of social housing
   (the raw lag coefficient is not a marginal effect).
4. Moran's I of the SEM's spatially filtered residuals (should be ~0).
5. Sensitivity: SEM M2 with k = 4 neighbours instead of 8.

Spatial weights: k nearest neighbours of unit centroids, row-standardised.
  London     ONS MSOA 2021 centroids (British National Grid, metres)
  Amsterdam  centroids of CBS/PDOK 2022 buurt polygons (projected to metres)
  NYC        Census Gazetteer 2022 tract internal points (projected to metres)

PySAL's ML estimators do not take regression weights, so spatial models are
UNWEIGHTED; compare them with the unweighted OLS row, not with the
population-weighted results in rq1_coefficients.csv.

Outputs in results/rq1/spatial/.
Usage: python scripts/rq1_spatial.py
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from esda.moran import Moran
from libpysal.weights import KNN
from shapely.geometry import shape
from spreg import OLS, ML_Error, ML_Lag

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "results" / "rq1" / "spatial"
np.random.seed(410)
warnings.filterwarnings("ignore", category=RuntimeWarning)

SAMPLES = {"London": 2021, "Amsterdam": 2022, "New York City": 2022}
OUTCOMES = ["poor_health_pct", "obesity_pct", "inactivity_pct", "mental_distress_pct"]
EXPOSURE = "social_housing_pct"
DEMOG = ["age_65plus_pct", "age_child_pct", "minority_pct", "single_person_hh_pct", "log_pop_density"]
INCOME = ["log_income", "low_income_pct"]
K_MAIN, K_ALT = 8, 4


def to_metres(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Local equirectangular projection; accurate to <1% over a city."""
    r = 6_371_000
    return np.column_stack([np.radians(lon) * r * np.cos(np.radians(lat.mean())), np.radians(lat) * r])


def centroids() -> dict[str, pd.DataFrame]:
    ldn = pd.DataFrame([f["attributes"] for f in json.load(open(RAW / "london" / "msoa21_centroids_ew.json"))["features"]])
    ldn = ldn.set_index("MSOA21CD")[["BNG_E", "BNG_N"]].rename(columns={"BNG_E": "x", "BNG_N": "y"}).astype(float)

    gj = json.load(open(RAW / "amsterdam" / "pdok_buurten_2022_amsterdam.geojson", encoding="utf-8"))
    pts = {f["properties"]["buurtcode"]: shape(f["geometry"]).centroid for f in gj["features"]}
    ams = pd.DataFrame({"lon": [p.x for p in pts.values()], "lat": [p.y for p in pts.values()]}, index=list(pts))
    ams[["x", "y"]] = to_metres(ams.lat.to_numpy(), ams.lon.to_numpy())

    g = pd.read_csv(RAW / "nyc" / "gazetteer_2022_tracts_ny.txt", sep="\t", dtype={"GEOID": str})
    g.columns = g.columns.str.strip()
    g = g.set_index("GEOID")
    nyc = pd.DataFrame(index=g.index)
    nyc[["x", "y"]] = to_metres(g.INTPTLAT.to_numpy(float), g.INTPTLONG.to_numpy(float))
    return {"London": ldn, "Amsterdam": ams[["x", "y"]], "New York City": nyc}


def zscore(s: pd.Series) -> pd.Series:
    return (s - s.mean()) / s.std(ddof=0)


def coef(model, name):
    i = model.name_x.index(name)
    b = float(model.betas[i][0])
    se = float(model.std_err[i])
    p = float(model.z_stat[i][1]) if hasattr(model, "z_stat") else float(model.t_stat[i][1])
    return b, se, p


def lag_impacts(b: float, rho: float, w) -> tuple[float, float]:
    """Direct (mean diagonal of the spatial multiplier) and total impact for a row-standardised W."""
    W = w.full()[0]
    S = np.linalg.inv(np.eye(W.shape[0]) - rho * W)
    return b * float(np.mean(np.diag(S))), b / (1 - rho)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(ROOT / "data" / "processed" / "housing_health_combined.csv", low_memory=False)
    d = d[d.include_in_analysis & (d.wave == d.city.map(SAMPLES))].copy()
    d["log_income"] = np.log(d.income.where(d.income > 0))
    cents = centroids()
    est_rows, diag_rows = [], []

    for city in SAMPLES:
        c = d[d.city == city].copy()
        c["unit_id"] = c.unit_id.astype(str)
        income_vars = [v for v in INCOME if c[v].notna().any()]
        missing_xy = set(c.unit_id) - set(cents[city].index)
        if missing_xy:
            print(f"{city}: {len(missing_xy)} units without centroid dropped: {sorted(missing_xy)[:5]}")
        for outcome in OUTCOMES:
            if c[outcome].isna().all():
                continue
            cols = [outcome, EXPOSURE] + DEMOG + income_vars
            s = c.dropna(subset=cols + ["district_id"])
            s = s[s.unit_id.isin(cents[city].index)].reset_index(drop=True)
            xy = cents[city].loc[s.unit_id, ["x", "y"]].to_numpy()
            z = s[cols].apply(zscore)
            y = z[[outcome]].to_numpy()
            fe = pd.get_dummies(s.district_id, prefix="d", drop_first=True, dtype=float)
            specs = {"M2": z[[EXPOSURE] + DEMOG + income_vars],
                     "M3": pd.concat([z[[EXPOSURE] + DEMOG + income_vars], fe], axis=1)}

            for k in (K_MAIN, K_ALT):
                w = KNN.from_array(xy, k=k)
                w.transform = "r"
                for model, X in specs.items():
                    if k == K_ALT and model == "M3":
                        continue
                    names = list(X.columns)
                    Xa = X.to_numpy()
                    base = dict(city=city, outcome=outcome, model=model, k_neighbours=k, n=len(s))

                    ols = OLS(y, Xa, w=w, spat_diag=True, moran=True, name_x=names, name_y=outcome)
                    b, se, p = coef(ols, EXPOSURE)
                    est_rows.append({**base, "estimator": "OLS (unweighted)", "beta_std": b, "se": se, "p": p,
                                     "spatial_param": np.nan})
                    mi = Moran(ols.u.flatten(), w, permutations=999)

                    sem = ML_Error(y, Xa, w=w, name_x=names, name_y=outcome)
                    b, se, p = coef(sem, EXPOSURE)
                    est_rows.append({**base, "estimator": "SEM", "beta_std": b, "se": se, "p": p,
                                     "spatial_param": float(sem.lam)})
                    mi_sem = Moran(sem.e_filtered.flatten(), w, permutations=999)

                    diag = {**base,
                            "ols_moran_i": mi.I, "ols_moran_p": mi.p_sim,
                            "lm_lag": ols.lm_lag[0], "lm_lag_p": ols.lm_lag[1],
                            "lm_error": ols.lm_error[0], "lm_error_p": ols.lm_error[1],
                            "rlm_lag": ols.rlm_lag[0], "rlm_lag_p": ols.rlm_lag[1],
                            "rlm_error": ols.rlm_error[0], "rlm_error_p": ols.rlm_error[1],
                            "sem_lambda": float(sem.lam), "sem_resid_moran_i": mi_sem.I, "sem_resid_moran_p": mi_sem.p_sim,
                            "aic_ols": ols.aic if hasattr(ols, "aic") else np.nan, "aic_sem": sem.aic}

                    if k == K_MAIN:
                        slm = ML_Lag(y, Xa, w=w, name_x=names, name_y=outcome, spat_impacts=None)
                        b, se, p = coef(slm, EXPOSURE)
                        rho = float(slm.rho)
                        direct, total = lag_impacts(b, rho, w)
                        est_rows.append({**base, "estimator": "SLM direct impact", "beta_std": direct, "se": np.nan,
                                         "p": p, "spatial_param": rho})
                        est_rows.append({**base, "estimator": "SLM total impact", "beta_std": total, "se": np.nan,
                                         "p": p, "spatial_param": rho})
                        diag.update({"slm_rho": rho, "aic_slm": slm.aic})
                    diag_rows.append(diag)
                    print(f"{city:13s} {outcome:20s} {model} k={k}  OLS I={mi.I:.3f}  SEM lambda={float(sem.lam):.2f}  "
                          f"SEM-resid I={mi_sem.I:.3f}")

    est = pd.DataFrame(est_rows)
    est["ci_low"] = est.beta_std - 1.96 * est.se
    est["ci_high"] = est.beta_std + 1.96 * est.se
    est.round(4).to_csv(OUT / "rq1_spatial_coefficients.csv", index=False)
    pd.DataFrame(diag_rows).round(4).to_csv(OUT / "rq1_spatial_diagnostics.csv", index=False)


if __name__ == "__main__":
    main()
