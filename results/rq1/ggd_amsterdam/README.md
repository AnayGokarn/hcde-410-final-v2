# Amsterdam check: survey data (Amsterdam health service) vs model estimates (RIVM)

RIVM's neighbourhood estimates are built from residents' characteristics, so Amsterdam's adjusted result mostly describes who lives there (see `../rivm_predictor_check.md`). This check asks whether directly surveyed data from the Amsterdam health service (GGD) tell a different story.

The script is `scripts/ggd_amsterdam_crosscheck.py`. Files in this folder:

| File | What it contains |
|---|---|
| `ggd_vs_rivm_coefficients.csv` | Results for both data sources, plus the difference between them |
| `ggd_vs_rivm_agreement.csv` | How closely the survey and the estimates agree across districts |
| `gebied_analysis_frame.csv` | The data used for the analysis, one row per district (**not included in the repository**; see below) |
| `buurt2022_to_ggwgebied.csv` | Which district each neighbourhood belongs to |

## The search (with a time limit)

I gave myself a fixed amount of time to find direct survey data for areas inside Amsterdam. Here's what turned up:

| Source | Result |
|---|---|
| National survey tables (CBS 85563NED, RIVM 50119NED) | Only cover whole cities and health-service regions. Nothing for areas inside Amsterdam. |
| City of Amsterdam statistics database (BBGA) | **Usable.** It has the Amsterdam health service's 2022 survey results for 25 districts (GGW-gebieden) and 8 boroughs. Its documentation says that only the smaller neighbourhood figures are RIVM estimates. |

## Are the district figures really separate from the RIVM estimates?

Rather than take the documentation's word for it, I tested this. I compared each district's survey figure with the population-weighted average of the RIVM estimates for the neighbourhoods inside it. The two are related, with correlations of 0.75–0.88, but far from identical: they're 2.7–4.1 percentage points apart on average and up to 9.5–11.8 points apart, and only 0–23% of districts agree to within 0.5 points. So these really are **the health service's own survey results, not RIVM's estimates added up.**

## How it was done

I assigned each 2022 neighbourhood to a district based on where its centre point falls. Eight of the 481 areas on the 2022 map go to the nearest district instead; the map has 481 areas because it includes two areas of open water as well as the 479 neighbourhoods in the dataset. The result matches the city's official 2022 district populations to within 2%.

Three districts are left out. Weesp and Driemond joined Amsterdam after the 2022 boundaries used here, and the health service publishes no results for Sloterdijk Nieuw-West (about 1,100 residents) or Bijlmer-West (about 2,600). That leaves **22 districts**, home to 877,000 residents.

The health measures are defined the same way in both sources (adults 18+, 2022): poor self-rated health; overweight (a body mass index of 25 or more); not meeting the exercise guideline; and high risk of anxiety or depression. Note that this uses *overweight including obesity*, not obesity alone.

I compared the two sources with no adjustment and then adjusted for income, % low-income households, % aged 65+ and % with a non-Western migration background. The 95% range for the difference between them comes from resampling 2,000 times.

## Results

**Strength of the link between social housing and worse health (common scale, 95% range in brackets):**

| Health measure | Adjustment | Survey (direct) | RIVM (estimated) | Difference |
|---|---|---|---|---|
| Poor general health | none | +0.61 [+0.25, +0.96] | +0.85 [+0.67, +1.03] | **−0.24 [−0.52, −0.04]** |
| | adjusted | +0.06 [−0.69, +0.81] | +0.25 [+0.07, +0.43] | −0.19 [−0.98, +0.53] |
| Overweight | none | +0.61 [+0.27, +0.95] | +0.75 [+0.43, +1.07] | **−0.14 [−0.33, −0.01]** |
| | adjusted | −0.38 [−1.34, +0.57] | −0.01 [−0.31, +0.30] | −0.38 [−1.00, +0.27] |
| Physical inactivity | none | +0.69 [+0.34, +1.03] | +0.67 [+0.33, +1.01] | +0.01 [−0.12, +0.16] |
| | adjusted | −0.13 [−0.71, +0.44] | −0.12 [−0.40, +0.16] | −0.01 [−0.82, +0.60] |
| Poor mental health | none | +0.56 [+0.12, +1.00] | +0.77 [+0.51, +1.03] | −0.21 [−0.50, +0.01] |
| | adjusted | −0.28 [−1.09, +0.54] | +0.06 [−0.20, +0.33] | −0.34 [−0.96, +0.31] |

**How much of the differences between districts the factors alone explain (adjusted model):**

| Health measure | RIVM | Survey |
|---|---|---|
| Poor health | 97% | 70% |
| Overweight | 91% | 78% |
| Inactivity | 91% | 81% |
| Mental health | 92% | 64% |

## What it shows

1. **The basic link is real in the survey data.** Across districts, more social housing goes with worse surveyed health on all four measures (+0.56 to +0.69 before adjustment).
2. **The RIVM estimates make the basic gap look bigger.** For poor health, the link with RIVM is 0.24 stronger than with the survey, and the range doesn't include zero. Overweight shows the same (−0.14 [−0.33, −0.01]), and mental health nearly does. New York's PLACES estimates point the same way, but none of the differences there is clear. So the evidence that model estimates exaggerate how closely health follows social housing is **clear in Amsterdam and suggestive in New York**. A likely reason is that the models estimate health from the same characteristics that determine who gets social housing.
3. **After adjustment, the survey data show no clear link**, with results from −0.38 to +0.06. But with only 22 districts, the ranges are about ±0.7 wide. They **can't rule out a link as strong as London's** (0.55; the poor-health range reaches +0.81), and they can't confirm there's no link either.
4. **RIVM again mostly repeats the adjustment factors**, which explain 91–97% of its differences, against 64–81% for the survey.

## Decision for the study

I carried out the search for direct data, so the fallback in my plan applies, and it now has better support. Amsterdam contributes the basic patterns, which the survey data back up. For the adjusted comparison, Amsterdam is reported as **inconclusive**: the RIVM neighbourhood result (about 0.3) reflects who lives there by design, and the district survey data lean towards no link but are too uncertain (22 areas) to decide. As a finding across cities, "model estimates can exaggerate the basic gap" is clear in Amsterdam (two of four measures) and points the same way in New York without being clear. The final report discusses this in Section 5.3.

## Limits

- **Few areas.** There are only 22 districts. The health service marks some results internally as uncertain, but the city database doesn't publish their ranges.
- **Weighting isn't documented.** The survey figures come from the same 2022 national health survey that RIVM's model uses, so the years match, but the city database doesn't explain exactly how the health service weights its district figures.
- **Combined factors.** The other factors are population-weighted averages of neighbourhood figures, not exact district figures.
- **Licence.** The city database doesn't state a licence for these figures, so the original files, and `gebied_analysis_frame.csv` (which contains the district figures exactly as published), are **not included in the repository**. To recreate them, run `python scripts/fetch_excluded_data.py --only bbga` and then this folder's script. See "Data not included" in the main README.

## Technical notes

Estimation: population-weighted least squares, z-scored within the 22 districts, HC3 standard errors. The difference between sources uses a paired bootstrap (2,000 resamples). Neighbourhoods were assigned to districts by point-in-polygon. District codes left out: GS25 (Weesp, Driemond), GF06 and GT21. The mental-health measure is the K10 scale. The "how much the factors explain" figures are R² values.
