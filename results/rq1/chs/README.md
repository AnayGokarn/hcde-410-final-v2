# New York check: survey data (Community Health Survey) vs model estimates (CDC PLACES)

**Question:** in New York, the link between social housing and health is about zero after adjustment. Is that real, or is it caused by PLACES estimating neighbourhood health from population and income?

Script: `scripts/chs_crosscheck.py`. Files in this folder:

| File | What it contains |
|---|---|
| `chs_vs_places_coefficients.csv` | Results for both data sources, plus the difference between them |
| `chs_vs_places_agreement.csv` | How closely the survey and the estimates agree across the 42 areas |
| `uhf42_analysis_frame.csv` | The data used for the analysis, one row per area |
| `tract2020_to_uhf42.csv` | Which of the 42 areas each census tract belongs to |

## How it was done

- **Areas:** the NYC Community Health Survey is a telephone survey run by the city health department, reaching roughly 200 adults per area per year. It publishes results for 42 large neighbourhoods (called UHF neighbourhoods).
- **Matching areas:** each 2020 census tract is assigned to one of the 42 areas based on where its centre point falls. 27 of 2,327 tracts fall in water or on a boundary, and go to the nearest area.
- **Social housing and other factors:** public-housing apartments as a % of all homes in each area. The other factors are averages of the tract values, weighted by population.
- **PLACES:** the estimates are combined into the same 42 areas, weighted by population.
- **Comparison:** the same analysis was run with the survey data and with the PLACES estimates, on **exactly the same areas and with the same factors**:
  - No adjustment (Model 0);
  - Adjusted, main version (income, % in poverty, % aged 65+, % minority);
  - Adjusted, full version (all seven RQ1 factors; a lot for only 42 areas, so used only as a check).
- **Uncertainty:** the difference between the two sources has a 95% range based on resampling the areas 2,000 times.

| Health measure | Survey (CHS) | Model estimates (PLACES 2024 release, based on 2022 data) |
|---|---|---|
| Poor general health | % not rating their health excellent, very good or good, 2022 | % fair or poor health |
| Obesity | % with a body mass index of 30+, 2022 | % obese |
| Physical inactivity | % with no exercise in the past 30 days, 2022 | % no exercise in free time |
| Poor mental health* | % with current depression (based on a standard questionnaire), 2021–22 combined | % with frequent mental distress |

\* The two sources measure mental health differently, so compare only the general pattern.

## Results

**How closely the two sources agree across the 42 areas** (correlation, where 1 = perfect agreement):
- obesity 0.88
- inactivity 0.81
- poor health 0.72
- mental health 0.33 (different measures)

The survey marks 4–12 of the 42 results as based on few responses.

**Strength of the link between social housing and worse health (common scale, 95% range in brackets):**

| Health measure | Adjustment | Survey (direct) | PLACES (estimated) | Difference |
|---|---|---|---|---|
| Poor general health | none | +0.19 [−0.09, +0.47] | +0.36 [+0.03, +0.68] | −0.17 [−0.40, +0.09] |
| | main | −0.07 [−0.34, +0.20] | −0.11 [−0.21, −0.01] | +0.03 [−0.33, +0.26] |
| | full | −0.03 [−0.39, +0.34] | −0.10 [−0.19, −0.00] | +0.07 [−0.39, +0.38] |
| Obesity | none | +0.25 [−0.01, +0.52] | +0.27 [−0.08, +0.62] | −0.01 [−0.20, +0.19] |
| | main | +0.11 [−0.09, +0.31] | −0.05 [−0.34, +0.24] | +0.16 [−0.09, +0.41] |
| Physical inactivity | none | +0.01 [−0.34, +0.35] | +0.17 [−0.15, +0.49] | −0.16 [−0.38, +0.07] |
| | main | −0.07 [−0.46, +0.32] | −0.13 [−0.30, +0.03] | +0.06 [−0.27, +0.36] |
| Poor mental health* | none | +0.26 [−0.09, +0.61] | +0.47 [+0.19, +0.74] | −0.21 [−0.56, +0.16] |
| | main | +0.07 [−0.44, +0.58] | −0.03 [−0.15, +0.09] | +0.10 [−0.34, +0.56] |

**How much of the differences between areas the factors alone explain (main adjustment):**

| Health measure | PLACES | Survey |
|---|---|---|
| Poor health | 95% | 58% |
| Inactivity | 86% | 61% |
| Mental health | 89% | 23% |
| Obesity | 65% | 60% |

## What it shows

1. **New York's "no link" result does not seem to be caused by the estimates.**
   - At the scale of these 42 large areas, the survey data also show no clear link after adjustment. Every adjusted survey result is between −0.07 and +0.11, and every range includes zero.
   - For general health, the top of the survey range is +0.20. But these areas are far larger than census tracts or London's areas, and the scale is calculated within these 42 areas, so this **cannot be compared directly with London's 0.55**. What it does show is that the estimates are not hiding a sizeable link at this scale.
   - For the other measures, the ranges are too wide to rule much out.
2. **The PLACES estimates mostly repeat population and income.** The factors explain 86–95% of the differences in PLACES across areas, compared with 23–61% for the survey. This matches what I found for the RIVM estimates in Amsterdam: estimated health data leave little room for anything else to explain.
3. **PLACES may make the basic gap look bigger, but this is not clear.** Before adjustment, the link is stronger with PLACES than with the survey for poor health, inactivity and mental health. Every one of these differences is within the range of chance; they only point the same way. (In Amsterdam the same pattern *is* clear for two measures; see `../ggd_amsterdam/`.)
4. **After adjustment, PLACES shows a slightly *weaker* link than the survey** (differences of +0.03 to +0.16, all ranges including zero). There is no sign that PLACES hides a link with worse health.

## Limits

- **Few areas.** With 42 areas, the ranges are wide. Not finding a link is not the same as proving there is none.
- **Large areas.** The 42 areas average about 205,000 residents, which dilutes public housing: the typical area has 2.0% public housing, and the highest has 23.1%. PLACES itself gives −0.11 at this scale, compared with +0.03 for census tracts, so area size matters.
- **The survey is also an estimate** with some random error, and 4–12 areas are based on few responses.
- **Mental health is measured differently** in the two sources, so that row is only a rough guide.

## What this means for the study

New York can be reported as showing **no meaningful link after adjustment**, and direct survey data for 42 large areas point the same way. This supports, but does not prove, the near-zero result for census tracts. Together with the RIVM check:

- **London** has directly counted health data and a link that remains after adjustment (about 0.5).
- **New York** has survey support (at a larger scale) for a near-zero link after adjustment.
- **Amsterdam:** its neighbourhood estimates reflect who lives there. The Amsterdam survey check (`../ggd_amsterdam/README.md`) confirms the basic link but is too uncertain (22 areas) to settle the adjusted one, so it is reported as inconclusive.

## Technical notes

Estimation: population-weighted least squares, z-scored within the 42 areas, HC3 standard errors. The difference between sources uses a paired bootstrap (2,000 resamples of areas). Tracts were assigned by point-in-polygon on Census internal points. Agreement is Pearson's r. The "how much the factors explain" figures are R² values.
