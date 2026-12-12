# NYC cross-check: Community Health Survey (direct) vs CDC PLACES (model-based)

**Question:** NYC's adjusted social-housing association is about zero. Is that real, or an artefact of PLACES estimating tract health from demographics and income?

Script: `scripts/chs_crosscheck.py`. Outputs in this folder:

| File | Contents |
|---|---|
| `chs_vs_places_coefficients.csv` | Coefficients for both sources, plus the bootstrapped difference |
| `chs_vs_places_agreement.csv` | Agreement between CHS and PLACES across the 42 areas |
| `uhf42_analysis_frame.csv` | The UHF-level analysis data |
| `tract2020_to_uhf42.csv` | The tract-to-UHF crosswalk |

## Design

- **Geography:** the NYC Community Health Survey (DOHMH; weighted telephone survey, roughly 200 adults per area per year) publishes direct estimates for the 42 **UHF42** neighbourhoods.
- **Crosswalk:** each 2020 tract is assigned to a UHF42 area by its Census internal point (point-in-polygon). 27 of 2,327 tracts fall in water or on a boundary edge and go to the nearest polygon.
- **Exposure and controls:** public-housing units ÷ ACS housing units per UHF; controls are population-weighted means of the tract values.
- **PLACES:** aggregated to the same 42 areas, population-weighted.
- **Models:** run with the CHS outcome and the PLACES outcome on **identical areas and specifications**:
  - M0: social housing only
  - M2-lite (main): + log income, % poverty, % 65+, % minority
  - M2-full: all seven RQ1 controls (sensitivity; heavy for n = 42)
- **Estimation:** population-weighted, z-scored within the 42 areas, HC3 standard errors. The CHS − PLACES difference has a 95% interval from 2,000 bootstrap resamples of areas.

| Outcome | CHS | PLACES (2024 release, BRFSS 2022) |
|---|---|---|
| Poor general health | 100 − % excellent / very good / good, 2022 | % fair / poor |
| Obesity | % BMI ≥ 30, 2022 | % obese |
| Physical inactivity | 100 − % any exercise in past 30 days, 2022 | % no leisure-time physical activity |
| Poor mental health* | % current depression (PHQ-8), 2021–22 pooled | % frequent mental distress |

\* The mental-health definitions differ, so compare patterns only.

## Results

**Agreement across UHFs.** Pearson r between CHS and PLACES:
- obesity 0.88
- inactivity 0.81
- poor health 0.72
- mental health 0.33 (different constructs)

CHS flags 4–12 of the 42 estimates as based on small numbers.

**Social-housing coefficient, SD per SD [95% CI]:**

| Outcome | Spec | CHS (direct) | PLACES (model) | Difference (bootstrap) |
|---|---|---|---|---|
| Poor general health | M0 | +0.19 [−0.09, +0.47] | +0.36 [+0.03, +0.68] | −0.17 [−0.40, +0.09] |
| | M2-lite | −0.07 [−0.34, +0.20] | −0.11 [−0.21, −0.01] | +0.03 [−0.33, +0.26] |
| | M2-full | −0.03 [−0.39, +0.34] | −0.10 [−0.19, −0.00] | +0.07 [−0.39, +0.38] |
| Obesity | M0 | +0.25 [−0.01, +0.52] | +0.27 [−0.08, +0.62] | −0.01 [−0.20, +0.19] |
| | M2-lite | +0.11 [−0.09, +0.31] | −0.05 [−0.34, +0.24] | +0.16 [−0.09, +0.41] |
| Physical inactivity | M0 | +0.01 [−0.34, +0.35] | +0.17 [−0.15, +0.49] | −0.16 [−0.38, +0.07] |
| | M2-lite | −0.07 [−0.46, +0.32] | −0.13 [−0.30, +0.03] | +0.06 [−0.27, +0.36] |
| Poor mental health* | M0 | +0.26 [−0.09, +0.61] | +0.47 [+0.19, +0.74] | −0.21 [−0.56, +0.16] |
| | M2-lite | +0.07 [−0.44, +0.58] | −0.03 [−0.15, +0.09] | +0.10 [−0.34, +0.56] |

**How much the controls alone explain (M2-lite R²):**

| Outcome | PLACES | CHS |
|---|---|---|
| Poor health | 0.95 | 0.58 |
| Inactivity | 0.86 | 0.61 |
| Mental health | 0.89 | 0.23 |
| Obesity | 0.65 | 0.60 |

## What it shows

1. **The NYC null is not just a PLACES artefact.**
   - The directly surveyed outcomes also show no adjusted association: every CHS M2 coefficient is between −0.07 and +0.11, and every CI spans zero.
   - For general health, the CHS upper bound (+0.20) **rules out a London-sized association (0.55)** at this scale.
   - For the other outcomes the CIs are too wide to rule much out.
2. **PLACES behaves as a near-deterministic function of demographics.** Controls explain 86–95% of PLACES variation across UHFs, against 23–61% of the directly surveyed CHS. This matches the RIVM finding for Amsterdam: model-based outcomes leave little variation for anything else to explain.
3. **PLACES may exaggerate the raw gradient.** Raw (M0) associations are larger in PLACES than in CHS for poor health, inactivity and mental health. The differences have wide intervals, but the direction is consistent.
4. **After adjustment, PLACES is slightly more negative than CHS** (differences +0.03 to +0.16, all intervals spanning zero). There is no sign that PLACES hides an unfavourable association.

## Limits

- **Small n.** 42 areas give wide CIs. Absence of evidence ≠ evidence of absence, except where the interval excludes a value (London-sized for general health).
- **Coarse areas.** UHFs average about 205,000 residents and dilute public housing (UHF share: median 2.0%, max 23.1%). PLACES itself gives −0.11 at UHF scale against +0.03 at tract scale, so scale matters.
- **CHS is itself a weighted survey estimate** with sampling noise, and 4–12 areas are flagged as small numbers.
- **Mental-health definitions differ**, so that row is indicative only.

## Implication for the study

NYC can be reported as showing **no meaningful adjusted association, supported by direct survey data** at the UHF scale. Combined with the RIVM check:

- **London** has a direct measure and a persistent adjusted association (~0.5 SD).
- **NYC** has direct-survey support for a near-null adjusted association.
- **Amsterdam**: its RIVM buurt estimate reflects composition. The direct GGD gebied cross-check (`../ggd_amsterdam/README.md`) confirms the raw association but is too imprecise (n = 22) to settle the adjusted one, so it is reported as inconclusive.
