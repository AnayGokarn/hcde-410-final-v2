# RIVM predictor check (Amsterdam)

**Question:** Amsterdam's health outcomes are RIVM model estimates, not measurements. Which inputs does the model use, and what does that mean for RQ1?

## How the estimates are made

From the CBS/RIVM table documentation (50120NED) and the method paper:

> Viljanen, M., Meijerink, L., Zwakhals, L., & van de Kassteele, J. (2022). A machine learning approach to small area estimation: predicting the health, housing and well-being of the population of Netherlands. *International Journal of Health Geographics, 21*, 4. https://doi.org/10.1186/s12942-022-00304-5 (open access: PMC9169293)

**How the model works**
- **Method:** since the 2022 release, RIVM uses gradient-boosted trees (XGBoost). This replaces the STAR model of van de Kassteele et al. (2017) that the proposal cites, and the table re-estimates the earlier waves the same way.
- **Training data:** Gezondheidsmonitor survey respondents (539,895 in 2020), anonymously linked to CBS registry records.
- **Prediction:** the model predicts every adult's health from 14 registry features, then averages the predictions over the residents of each buurt.

**The 14 features (HeMo):**

| Level | Features |
|---|---|
| Individual | age, sex, ethnicity, marital status, highest education |
| Household | household type, household size, **income source** (incl. disability and social-assistance benefits), **home ownership** (*homeowner / rental without allowance / rental with housing allowance*), income percentile, assets percentile |
| Location | **x/y coordinates of the home address**, neighbourhood address density |

The CBS table text describes the 2022 inputs more loosely ("age, sex, origin, household composition, education, income, *woningtype*"). The exact feature set for the 2022 run may differ slightly from the paper.

## What that means

1. **Tenure is an input, but not "housing corporation".** The model sees owner versus renter, and whether a renter receives housing allowance (huurtoeslag), which is concentrated in social rent. It cannot tell corporation rent from private rent in any other way.
2. **The estimates contain no information about the housing environment beyond composition and location.** A buurt's estimate is a function of who lives there (the features above) plus a smooth spatial surface learned from the coordinates. Any association between social-housing share and RIVM health must therefore come from one of two sources:
   - (a) resident characteristics we don't control for: tenure and allowance, education, assets, income source (for example disability benefits), marital status; or
   - (b) the location surface.

   **It cannot reflect a local effect of the housing itself** unless that happens to be captured by the spatial surface.
3. **Our M1/M2 controls overlap heavily with the model's inputs**, so attenuation is partly mechanical. Controls alone (without social housing) explain **R² = 0.92** of RIVM poor health across buurten, against **0.66** for London's direct Census measure.
4. **The coordinate features explain the strong spatial autocorrelation** in Amsterdam (spatial-error λ = 0.48–0.91). The model deliberately smooths over space.

## Empirical companion test

`scripts/rivm_check.py` → `rivm_check_tenure.csv`. It adds the neighbourhood owner-occupied share (the closest observable to the model's tenure feature) to M2. Same sample, weights and z-scoring as RQ1.

| | M2 | M2 + owner-occupied % | Share absorbed |
|---|---|---|---|
| London: poor health (direct count) | 0.55 [0.48, 0.61] | 0.49 [0.42, 0.57] | 10% |
| Amsterdam: poor health | 0.35 [0.29, 0.41] | 0.29 [0.23, 0.35] | 17% |
| Amsterdam: obesity | 0.20 [0.12, 0.29] | 0.14 [0.05, 0.24] | 30% |
| Amsterdam: mental health | 0.20 [0.14, 0.25] | 0.11 [0.05, 0.16] | 46% |
| Amsterdam: inactivity | 0.03 [−0.07, 0.12] | 0.00 [−0.11, 0.10] | – |

Owner-occupancy absorbs more in Amsterdam than in London, consistent with a tenure term in the RIVM model. It doesn't remove the association. That is expected: the model's allowance category, education, assets and benefit-income features are richer than anything we can control for at buurt level, and none of them are in our data.

## Conclusion for the study

- **Amsterdam's adjusted association (~0.3 SD) should be read as composition, not as evidence about the housing.** It most likely reflects resident characteristics that the RIVM model uses and our controls don't capture (allowance receipt, education, benefit income).
- **The same logic applies to NYC's PLACES estimates**, which use age, sex, race/ethnicity, education and county poverty and no tenure. Their near-null adjusted association is expected by construction. The CHS cross-check is the way to test that.
- **London is the only city where the adjusted association can include a genuine local signal.** It is still subject to selection and confounding.
- **Amsterdam and NYC still support the *raw* comparisons** (where social housing is, and how health is distributed). They can't adjudicate the *Adjusted* Hypothesis. That should be stated explicitly in the final report.
- **Options for Amsterdam's adjusted analysis:**
  - (i) report it as descriptive of composition only;
  - (ii) look for direct GGD Amsterdam survey estimates at stadsdeel or gebied level as a cross-check (Amsterdam's own Gezondheidsmonitor reports); or
  - (iii) drop Amsterdam from the adjusted comparison and keep it for raw patterns and RQ3 context.
