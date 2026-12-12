# Amsterdam check: survey data (Amsterdam health service) vs model estimates (RIVM)

**Question:** RIVM's neighbourhood estimates are built from residents' characteristics, so Amsterdam's adjusted result describes who lives there (see `../rivm_predictor_check.md`). Does directly surveyed data from the Amsterdam health service (GGD) tell a different story?

Script: `scripts/ggd_amsterdam_crosscheck.py`. Files in this folder:

| File | What it contains |
|---|---|
| `ggd_vs_rivm_coefficients.csv` | Results for both data sources, plus the difference between them |
| `ggd_vs_rivm_agreement.csv` | How closely the survey and the estimates agree across districts |
| `gebied_analysis_frame.csv` | The data used for the analysis, one row per district (**not included in the repository**; see below) |
| `buurt2022_to_ggwgebied.csv` | Which district each neighbourhood belongs to |

## The search (with a time limit)

| Source | Result |
|---|---|
| National survey tables (CBS 85563NED, RIVM 50119NED) | Only cover whole cities and health-service regions. Nothing for areas inside Amsterdam. |
| City of Amsterdam statistics database (BBGA) | **Usable.** It has the Amsterdam health service's 2022 survey results for 25 districts (GGW-gebieden) and 8 boroughs. Its documentation says that only the smaller neighbourhood figures are RIVM estimates. |

## Are the district figures really separate from the RIVM estimates?

I tested this rather than trusting the documentation. I compared each district's survey figure with the average of the RIVM estimates for the neighbourhoods inside it, weighted by population:

- **Correlation:** 0.75–0.88 (they are related, but far from identical).
- **Gap:** 2.7–4.1 percentage points apart on average, and up to 9.5–11.8 points.
- **Exact matches:** only 0–23% of districts agree to within 0.5 points.

So they are **the health service's own survey results, not RIVM's estimates added up.**

## How it was done

- **Matching areas:** each 2022 neighbourhood is assigned to a district based on where its centre point falls (8 of 481 go to the nearest district; the 2022 map has 481 areas because it includes two areas of open water as well as the 479 neighbourhoods in the dataset). The result matches the city's official 2022 district populations to within 2%.
- **Districts left out:**
  - Weesp and Driemond: Weesp joined Amsterdam after the 2022 boundaries used here.
  - Sloterdijk Nieuw-West (about 1,100 residents) and Bijlmer-West (about 2,600): the health service publishes no results for them.
  - That leaves **22 districts** (877,000 residents).
- **The health measures are defined the same way in both sources** (adults 18+, 2022): poor self-rated health; overweight (body mass index of 25 or more); not meeting the exercise guideline; and high risk of anxiety or depression. Note that this uses *overweight including obesity*, not obesity alone.
- **Comparison:**
  - No adjustment;
  - Adjusted: income, % low-income households, % aged 65+, % with a non-Western migration background.
- **Uncertainty:** the difference between the two sources has a 95% range based on resampling 2,000 times.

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
2. **The RIVM estimates make the basic gap look bigger.** For poor health, the link with RIVM is 0.24 stronger than with the survey, and the range does not include zero. Overweight shows the same (−0.14 [−0.33, −0.01]), and mental health nearly does. New York's PLACES estimates point the same way, but there none of the differences is clear. So the evidence that model estimates exaggerate how closely health follows social housing is **clear in Amsterdam and suggestive in New York**. A likely reason is that they estimate health from the same characteristics that determine who gets social housing.
3. **After adjustment, the survey data show no clear link.** The survey results range from −0.38 to +0.06. But with only 22 districts, the ranges are about ±0.7 wide. They **cannot rule out a link as strong as London's** (0.55; the poor-health range reaches +0.81), and they can't confirm there is no link either.
4. **RIVM again mostly repeats the adjustment factors** (91–97% explained, compared with 64–81% for the survey).

## Decision for the study

The search for direct data was carried out, so the planned fallback applies, now with better support:

- **Basic patterns:** Amsterdam contributes them, and the survey data support them.
- **Adjusted comparison:** Amsterdam is reported as **inconclusive**.
  - The RIVM neighbourhood result (about 0.3) reflects who lives there, by design.
  - The district survey data lean towards no link but are too uncertain (22 areas) to decide.
- **Finding across cities:** "model estimates can exaggerate the basic gap" is clear in Amsterdam (two of four measures) and points the same way, without being clear, in New York. The final report discusses this in Section 5.3.

## Limits

- **Few areas.** Only 22 districts. The health service marks some results internally as uncertain, but the city database does not publish their ranges.
- **Weighting not documented.** The survey figures come from the same 2022 national health survey that RIVM's model uses, so the years match. But the city database does not explain exactly how the health service weights its district figures.
- **Combined factors.** The other factors are population-weighted averages of neighbourhood figures, not exact district figures.
- **Licence.** The city database does not state a licence for these figures. So the original files, and `gebied_analysis_frame.csv` (which contains the district figures exactly as published), are **not included in the repository**. Run `python scripts/fetch_excluded_data.py --only bbga`, then this folder's script, to recreate them. See the main README, "Data not included".

## Technical notes

Estimation: population-weighted least squares, z-scored within the 22 districts, HC3 standard errors. The difference between sources uses a paired bootstrap (2,000 resamples). Neighbourhoods were assigned to districts by point-in-polygon. District codes left out: GS25 (Weesp, Driemond), GF06 and GT21. The mental-health measure is the K10 scale. The "how much the factors explain" figures are R² values.
