# RQ1: Cross-sectional results (first pass)

Within each city, is a neighbourhood's social-housing share associated with its health once demographics and income are accounted for?

Scripts: `scripts/rq1_regressions.py` (models) and `scripts/rq1_figure.py` (figure). Both read `data/processed/housing_health_combined.csv`.

## Design

| | London | Amsterdam | NYC |
|---|---|---|---|
| Wave | 2021 Census | 2022 | 2022 |
| Units (n) | 1,002 MSOAs | 360 buurten | 2,191 tracts |
| Outcomes | poor general health only (no MSOA data for others) | 4 outcomes, model-based (RIVM) | 4 outcomes, model-based (PLACES) |
| M2 income controls | log mean net household income | log mean income per resident + % low-income households | log median household income + % in poverty |
| M3 districts | 33 boroughs | 96 wijken | 5 boroughs |

- **Models:** M0 is unadjusted. M1 adds % aged 65+, % children, % minority, % one-person households and log density. M2 adds income. M3 adds district fixed effects.
- **Estimation:** population-weighted least squares on one complete-case sample per city, so the M0–M3 coefficients are directly comparable. Variables are z-scored within city.
- **Standard errors:** HC1, with district-clustered SEs as a check.
- **Collinearity:** VIF < 5 for every M2 variable.

## Results: poor general health

Coefficient on social-housing share: SD change in the outcome per +1 SD social housing, with 95% CI. The pp column is percentage points of the outcome per +10 pp social housing.

| City | M0 raw | M1 | M2 | M3 | M2 pp per +10 pp | Shrinkage M0→M2 |
|---|---|---|---|---|---|---|
| London | 0.70 (0.65, 0.76) | 0.84 | 0.55 (0.48, 0.61) | 0.53 | +0.42 pp | 22% |
| Amsterdam | 0.93 (0.87, 0.98) | 0.49 | 0.35 (0.29, 0.41) | 0.32 | +0.98 pp | 62% |
| NYC | 0.40 (0.36, 0.43) | 0.20 | 0.03 (0.01, 0.05) | 0.04 | +0.16 pp | 93% |

For the other outcomes (Amsterdam and NYC only), M2 shrinks the association by 74–99%:
- **NYC:** obesity, inactivity and mental distress are all about 0 at M2.
- **Amsterdam:** inactivity is about 0 (CI crosses 0). Obesity (0.20) and mental distress (0.20) remain unfavourable.

All coefficients and CIs are in `rq1_coefficients.csv`, model fit in `rq1_model_fit.csv`, and full regression tables (appendix) in `rq1_full_tables.txt`.

## What this says about the hypotheses

- **Raw Hypothesis: supported.** In every city and for every outcome, more social housing goes with worse health before adjustment.
- **Adjusted Hypothesis: mixed.**
  - **NYC:** fits it. The association is close to null after income.
  - **Amsterdam:** the association shrinks by about two-thirds but stays clearly unfavourable.
  - **London:** it barely shrinks.
  - The hypothesis is false only if the association stays unfavourable in *all three* cities, so it isn't rejected outright. It is not supported in London or Amsterdam.
- **London M1 rises above M0.** Social-housing areas in London are younger and more ethnically diverse, and those groups report better health. Controlling for them uncovers more of the gap (a suppression effect).

## Read before interpreting

1. **Modelled outcomes can create the shrinkage.** PLACES (NYC) and RIVM (Amsterdam) estimate neighbourhood health *from* demographics and income, much like M1/M2 do. Their R² reaches 0.88 (NYC) and 0.93–0.98 (Amsterdam). Near-total attenuation there may partly be the estimation model echoing itself (proposal 2.5). London's outcome is a direct census count, which makes it the cleanest test. London is also where the association persists most.
2. **Spatial autocorrelation.** It is present in all three cities, and accounting for it does not change the conclusions. See *Spatial models* below.
3. **London's income control is weaker.** It has no low-income share, and the income figure is a model-based mean. Residual confounding by deprivation is likely, as is reverse causation (UK allocation prioritises disability, proposal 4.5).
4. **Amsterdam M3 is nearly saturated** (96 wijk effects for 360 buurten). District-clustered SEs there rest on 96 clusters with more parameters than clusters. Treat M2 as Amsterdam's main adjusted estimate.
5. **These are neighbourhood-level associations**, not effects of social housing on its residents.

## Spatial models

Script: `scripts/rq1_spatial.py`. Outputs: `spatial/rq1_spatial_coefficients.csv` and `spatial/rq1_spatial_diagnostics.csv`.

**Setup**
- **Neighbours:** the 8 nearest centroids, row-standardised. Centroids are ONS MSOA 2021 centroids (London), CBS/PDOK 2022 buurt polygon centroids (Amsterdam) and Census Gazetteer tract points (NYC).
- **Weighting:** PySAL's maximum-likelihood models can't weight by population, so every spatial model is unweighted. Compare them with the unweighted OLS column below.

**Diagnostics**
- **Moran's I of OLS M2 residuals:** 0.30 London, 0.15–0.45 Amsterdam, 0.28–0.74 NYC.
- **The error model fits best.** The robust LM test for error dependence is far larger than for lag dependence in every case. The error model also has the lowest AIC everywhere except Amsterdam inactivity M3.
- **SEM removes the clustering:** its residual Moran's I is between −0.05 and 0.03.

**Social-housing coefficient, M2, unweighted (SD per SD)**

| | OLS | Spatial error model (95% CI) | λ | SEM with 4 neighbours |
|---|---|---|---|---|
| London: poor health | 0.54 | 0.60 (0.55, 0.65) | 0.64 | 0.58 |
| Amsterdam: poor health | 0.33 | 0.35 (0.31, 0.40) | 0.48 | 0.35 |
| Amsterdam: obesity | 0.20 | 0.29 (0.23, 0.35) | 0.82 | 0.25 |
| Amsterdam: inactivity | 0.05 | 0.14 (0.08, 0.20) | 0.91 | 0.08 |
| Amsterdam: mental health | 0.21 | 0.18 (0.14, 0.22) | 0.81 | 0.19 |
| NYC: poor health | 0.03 | 0.06 (0.04, 0.08) | 0.65 | 0.05 |
| NYC: obesity | 0.00 | 0.04 (0.03, 0.05) | 0.95 | 0.04 |
| NYC: inactivity | 0.01 | 0.05 (0.04, 0.07) | 0.80 | 0.04 |
| NYC: mental health | 0.02 | 0.04 (0.02, 0.07) | 0.75 | 0.04 |

**What changes**
- **Nothing that matters for RQ1.** Accounting for spatial dependence leaves the social-housing coefficient the same or slightly larger, and the ranking London > Amsterdam > NYC holds.
- **NYC's association is now clearly non-zero but still small.** About 0.04–0.06 SD, compared with 0.25–0.40 SD raw.
- **Amsterdam inactivity is the one fragile result.** It is 0.14 with 8 neighbours but 0.08 with 4.

**Do not use**
- **Amsterdam M3 SEM.** λ hits the −1 boundary for poor health and mental health. With 96 wijk effects for 360 buurten, the fixed effects absorb the spatial structure and the estimate is degenerate. Use M2 for Amsterdam.
- **Lag-model total impacts as effects** (e.g. NYC obesity 0.39). The diagnostics favour the error model, and a lag model with ρ around 0.8 inflates the totals.

## Not done yet (proposal 4.3–4.4)

- NYC cross-check against the Community Health Survey (UHF level)
- RIVM predictor check (does the RIVM model use tenure?)
- Sensitivity checks: coarser units, unweighted, Cook's distance trim, vouchers / council-only exposures, pre-COVID waves
