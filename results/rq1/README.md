# RQ1: Is social housing linked to health? (one point in time)

Within each city, is the share of social housing in a neighbourhood linked to its health once we account for who lives there and their income? That's the question this folder answers.

The main models are in `scripts/rq1_regressions.py` and the figure in `scripts/rq1_figure.py`; both read `data/processed/housing_health_combined.csv`.

## How it was done

| | London | Amsterdam | New York |
|---|---|---|---|
| Year | 2021 Census | 2022 | 2022 |
| Number of areas | 1,002 MSOAs | 360 buurten (neighbourhoods) | 2,191 census tracts |
| Health measures | poor general health only (other measures aren't published for small areas) | 4 measures, estimated by a model (RIVM) | 4 measures, estimated by a model (CDC PLACES) |
| Income factors (Model 2) | average household income after tax | average income per resident + % low-income households | typical (median) household income + % in poverty |
| Areas compared within (Model 3) | 33 boroughs | 96 districts (wijken) | 5 boroughs |

The models build up in steps. Model 0 has no adjustment. Model 1 adds % aged 65+, % children, % from an ethnic minority, % living alone, and population density (people per square kilometre). Model 2 also adds income, and Model 3 compares areas only with others in the same borough or district.

The method is regression, with larger areas counting for more so that every resident counts equally. All four models use the same areas in each city, so their results can be compared directly. To compare across cities, every measure is put on a common scale within its city, where 0 means no link and, roughly, 0.1 is small, 0.3 moderate and 0.5 or more large.

## Results: poor general health

The table shows how strongly social housing is linked to poor health on the common scale, with the 95% range of plausible values in brackets. The "everyday terms" column translates Model 2 into how many more people per 100 are in poor health for every 10 extra percentage points of social housing.

| City | Model 0 (no adjustment) | Model 1 | Model 2 (main) | Model 3 | Model 2 in everyday terms | How much the link shrank from Model 0 to Model 2 |
|---|---|---|---|---|---|---|
| London | 0.70 (0.65, 0.76) | 0.84 | 0.55 (0.48, 0.61) | 0.53 | +0.42 per 100 | 22% |
| Amsterdam | 0.93 (0.87, 0.98) | 0.49 | 0.35 (0.29, 0.41) | 0.32 | +0.98 per 100 | 62% |
| New York | 0.40 (0.36, 0.43) | 0.20 | 0.03 (0.01, 0.05) | 0.04 | +0.16 per 100 | 93% |

For the other health measures, which only Amsterdam and New York have, adjusting for population and income shrinks the link by 74% or more (for New York obesity, it falls slightly below zero). In New York, obesity, inactivity and mental distress all drop to about 0. In Amsterdam, inactivity drops to about 0, while obesity (0.20) and poor mental health (0.20) still show a link with worse health.

Files in this folder:
- `rq1_coefficients.csv`: all results and ranges.
- `rq1_model_fit.csv`: how well each model fits.
- `rq1_full_tables.txt`: the full statistical output.
- `rq1_samples.csv`: how many areas and residents each analysis uses, and how many were dropped for missing data (1 in Amsterdam and 13 in New York, for missing income).
- `rq1_vif_M2_poor_health.csv`: a check that the factors in Model 2 aren't too closely related to each other (all values below 5).
- `rq1_morans_i_nyc.csv`: an early check of similarity between neighbouring New York tracts, since superseded by the `spatial/` results below.
- `rivm_check_tenure.csv`: results for the RIVM input check (see `rivm_predictor_check.md`).

## What this says about the hypotheses

The **"raw" hypothesis is supported**: in every city and for every measure, more social housing goes with worse health before adjustment.

The **"adjusted" hypothesis gets a mixed result.** New York fits it, with the link close to zero once income is included. In Amsterdam, the link shrinks by about two-thirds but still points to worse health. In London, it barely shrinks. Because the hypothesis would only be proven wrong if a link with worse health remained in *all three* cities, it isn't rejected outright, but London clearly contradicts it. Since then, the survey checks have added to the picture. The Amsterdam survey check (`ggd_amsterdam/`) is too uncertain to confirm or rule out Amsterdam's adjusted link, so the final report treats Amsterdam's adjusted result as **inconclusive**, and the New York survey check (`chs/`) also shows no clear link after adjustment.

One surprise: **London's link grows when population factors are added** (Model 1), mainly because of age. London's social-housing areas have fewer older residents, and older people report worse health, so until age is accounted for, the link looks smaller than it is.

## Read this before drawing conclusions

1. **Estimated health data can create the shrinking.** PLACES (New York) and RIVM (Amsterdam) estimate neighbourhood health *from* population and income, which is much the same thing Models 1 and 2 adjust for. On their own (without social housing), the population and income factors explain up to 88% of the differences in New York's estimated health and 86–92% in Amsterdam's, compared with 66% for London's directly counted measure. So the near-total shrinking in those cities may partly be the estimation model repeating its own inputs. London's health measure comes straight from the Census, which makes it the fairest test, and London is where the link remains most. (I looked into this further in `rivm_predictor_check.md`, `chs/` and `ggd_amsterdam/`.)
2. **Neighbouring areas are similar** in all three cities, but accounting for this doesn't change the conclusions (see below).
3. **London's income measure is weaker.** There's no low-income share, and the income figure is itself an estimate, so other forms of deprivation may still be influencing the result. Poor health can also *lead to* more social housing, because UK allocation gives priority to people with disabilities. (London is tested further in `london_robustness/`.)
4. **Amsterdam's Model 3 is close to its limits.** Comparing 360 neighbourhoods within 96 districts leaves very little information, so treat Model 2 as Amsterdam's main adjusted result.
5. **These are patterns across neighbourhoods**, not effects of social housing on the people who live there.

## Accounting for neighbouring areas

The script is `scripts/rq1_spatial.py`, and its results are in `spatial/rq1_spatial_coefficients.csv` and `spatial/rq1_spatial_diagnostics.csv`.

Each area's neighbours are its 8 closest areas, based on the location of their centre points. These methods can't weight areas by population, so they all treat every area equally; compare them with the "standard model" column below, which is also unweighted.

In every city, the parts of health the main model couldn't explain were similar in neighbouring areas (scores of 0.30 in London, 0.15–0.45 in Amsterdam and 0.28–0.74 in New York, where 0 means no similarity). The best-fitting method treats this similarity as shared, unmeasured local influences (a "spatial error model"), and once it's used, the similarity disappears (scores between −0.05 and 0.03).

**Strength of the link, Model 2, areas not weighted (common scale)**

| | Standard model | Accounting for neighbours (95% range) | How strongly neighbours' unexplained parts are linked (0 = not at all) | Same, using 4 neighbours |
|---|---|---|---|---|
| London: poor health | 0.54 | 0.60 (0.55, 0.65) | 0.64 | 0.58 |
| Amsterdam: poor health | 0.33 | 0.35 (0.31, 0.40) | 0.48 | 0.35 |
| Amsterdam: obesity | 0.20 | 0.29 (0.23, 0.35) | 0.82 | 0.25 |
| Amsterdam: inactivity | 0.05 | 0.14 (0.08, 0.20) | 0.91 | 0.08 |
| Amsterdam: mental health | 0.21 | 0.18 (0.14, 0.22) | 0.81 | 0.19 |
| New York: poor health | 0.03 | 0.06 (0.04, 0.08) | 0.65 | 0.05 |
| New York: obesity | 0.00 | 0.04 (0.03, 0.05) | 0.95 | 0.04 |
| New York: inactivity | 0.01 | 0.05 (0.04, 0.07) | 0.80 | 0.04 |
| New York: mental health | 0.02 | 0.04 (0.02, 0.07) | 0.75 | 0.04 |

Most results change little, and the order London > Amsterdam > New York holds. The exceptions are in Amsterdam, where inactivity and obesity rise (0.05 → 0.14 and 0.20 → 0.29) and mental health falls slightly (0.21 → 0.18). New York's link is now clearly above zero, but still small: about 0.04–0.06, compared with 0.25–0.40 before adjustment. Amsterdam inactivity is the one unstable result, at 0.14 with 8 neighbours but 0.08 with 4.

Two sets of results shouldn't be used:
- **Amsterdam Model 3 with neighbours accounted for.** The model breaks down, because the district comparison and the neighbour adjustment end up competing for the same information. Use Model 2 for Amsterdam.
- **"Total impact" figures from the alternative "spatial lag" model** (for example, 0.39 for New York obesity). The checks favour the spatial error model, and the lag model exaggerates these totals.

## Technical notes

- Estimation: population-weighted least squares on one complete-case sample per city; variables z-scored within city; coefficients are SD of outcome per SD of share. Standard errors are HC1, with district-clustered standard errors as a check. All Model 2 variance inflation factors are below 5.
- Spatial weights: 8 nearest neighbours, row-standardised. Centre points: ONS MSOA 2021 centroids (London), CBS/PDOK 2022 buurt polygon centroids (Amsterdam), Census Gazetteer tract points (New York).
- Similarity scores are Moran's I of the Model 2 residuals. Robust Lagrange multiplier tests favoured error dependence over lag dependence in every case. The spatial error model (SEM) had the lowest AIC everywhere except Amsterdam inactivity in Model 3. The "how strongly neighbours' unexplained parts are linked" column is the SEM's λ, which is not bounded to 0–1.
- Amsterdam Model 3 SEM: λ reaches the −1 boundary for poor health and mental health, so these estimates are invalid. The spatial lag model has ρ around 0.8, which inflates total impacts.
