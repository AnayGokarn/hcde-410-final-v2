"""RIVM predictor check (empirical companion).

RIVM's buurt health estimates (XGBoost small-area model; Viljanen et al. 2022,
Int J Health Geogr 21:4) predict each adult's health from registry features
that include HOME OWNERSHIP (homeowner / renter without housing allowance /
renter with allowance), income, assets, education, income source, household
type, ethnicity, age, sex, marital status, plus x/y coordinates, and then
average the predictions per buurt.

So the estimates can only "see" social housing through renting (and the
housing allowance) and through the other features. Test: add the
neighbourhood owner-occupied share to M2. If the social-housing coefficient
in Amsterdam mostly disappears, the residual association is consistent with
being produced by the model's tenure term rather than an independent local
signal. London (direct Census count, owner-occupied share available) is the
benchmark. NYC is not included: owner-occupancy was not extracted from ACS,
and PLACES does not use tenure at all.

Same sample, weighting and z-scoring as rq1_regressions.py.
Output: results/rq1/rivm_check_tenure.csv
Usage: python scripts/rivm_check.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "rq1"
SAMPLES = {"London": 2021, "Amsterdam": 2022}
OUTCOMES = ["poor_health_pct", "obesity_pct", "inactivity_pct", "mental_distress_pct"]
EXPOSURE = "social_housing_pct"
DEMOG = ["age_65plus_pct", "age_child_pct", "minority_pct", "single_person_hh_pct", "log_pop_density"]
INCOME = ["log_income", "low_income_pct"]


def main() -> None:
    d = pd.read_csv(ROOT / "data" / "processed" / "housing_health_combined.csv", low_memory=False)
    d = d[d.include_in_analysis & (d.city.map(SAMPLES) == d.wave)].copy()
    d["log_income"] = np.log(d.income.where(d.income > 0))
    rows = []
    for city in SAMPLES:
        c = d[d.city == city]
        inc = [v for v in INCOME if c[v].notna().any()]
        for outcome in OUTCOMES:
            if c[outcome].isna().all():
                continue
            cols = [outcome, EXPOSURE, "owner_occupied_pct"] + DEMOG + inc
            s = c.dropna(subset=cols)
            z = (s[cols] - s[cols].mean()) / s[cols].std(ddof=0)
            r_ss = np.corrcoef(s[EXPOSURE], s.owner_occupied_pct)[0, 1]
            for spec, X in {"M2": [EXPOSURE] + DEMOG + inc,
                            "M2 + owner-occupied %": [EXPOSURE, "owner_occupied_pct"] + DEMOG + inc,
                            "Controls only (no social housing)": DEMOG + inc}.items():
                f = sm.WLS(z[outcome], sm.add_constant(z[X]), weights=s.population).fit(cov_type="HC1")
                b = f.params.get(EXPOSURE, np.nan)
                se = f.bse.get(EXPOSURE, np.nan)
                rows.append({"city": city, "outcome": outcome, "spec": spec, "n": len(s),
                             "beta_social": b, "ci_low": b - 1.96 * se, "ci_high": b + 1.96 * se,
                             "beta_owner": f.params.get("owner_occupied_pct", np.nan),
                             "r2": f.rsquared, "corr_social_owner": r_ss})
    out = pd.DataFrame(rows).round(4)
    out.to_csv(OUT / "rivm_check_tenure.csv", index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
