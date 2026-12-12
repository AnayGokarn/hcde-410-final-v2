# How solid is the London result? (London checks for RQ1)

London gives the study's strongest evidence. Its health measure comes from the 2021 Census, which counts everyone directly, and the link between social housing and worse health remains after adjustment (Model 2 = 0.55 on the common scale). Each check below changes **one thing** compared with that main result.

| File | What it contains |
|---|---|
| `scripts/london_robustness.py` | The checks |
| `scripts/london_robustness_figure.py` | The figure |
| `london_robustness.csv` | All results |
| `london_exposure_control_correlations.csv` | How closely social housing moves with the other main factors |
| `fig_london_robustness.png` / `.svg` | Chart of every check |

## Results

Health measure: % reporting bad or very bad health. "Strength" is on the common scale (0 = no link; around 0.1 small, 0.3 moderate, 0.5 or more large), with the 95% range of plausible values. "Per 100" means how many more people per 100 are in poor health for every 10 extra percentage points of social housing.

| Type of check | What was changed | Strength | 95% range | Per 100 |
|---|---|---|---|---|
| Starting point | Model 0 (no adjustment) | 0.70 | [0.65, 0.76] | 0.54 |
| | **Model 2 (population + income): the main result** | **0.55** | [0.48, 0.61] | **0.42** |
| | Model 3 (compare only within the same borough) | 0.53 | [0.47, 0.60] | 0.41 |
| Definition of social housing | Council renting only | 0.34 | [0.28, 0.41] | 0.36 |
| | Housing-association renting only | 0.21 | [0.17, 0.26] | 0.31 |
| | Both together: council / housing association | 0.40 / 0.28 | | 0.42 / 0.42 |
| Weighting | All areas count equally | 0.54 | [0.48, 0.60] | 0.41 |
| Unusual areas | Remove the 1% of areas that influence the result most (11 areas) | 0.56 | [0.51, 0.61] | 0.43 |
| Extra factors | + more detailed age groups (15–29, 50–64, 75+) | 0.57 | [0.51, 0.64] | 0.44 |
| | + education and type of job (Census 2021) | 0.46 | [0.41, 0.51] | 0.35 |
| | + official income-deprivation measure (2019) † | 0.22 | [0.14, 0.29] | 0.17 |
| | Everything above at once, + comparing within boroughs † | 0.33 | [0.26, 0.41] | 0.26 |
| Health measure | % fair, bad or very bad health (Model 2) | 0.39 | [0.34, 0.44] | 0.69 |
| Area size | Whole boroughs, only 33 areas (income, age 65+, minority) | 0.78 | [0.28, 1.28] | 0.52 |
| Year | 2011 Census (before COVID-19), Model 2 | 0.43 | [0.36, 0.50] | 0.36 |

† These checks go too far; see point 5 below.

## What it shows

1. **The link held up under every check.** No range includes zero.
   - Weighting, unusual areas, detailed age groups, comparing within boroughs and year all leave it at **0.43–0.57**.
   - Whole boroughs give 0.78 [0.28, 1.28]: still a clear link, but uncertain because there are only 33 boroughs.
2. **It is not caused by COVID-19.** The 2011 Census gives 0.43: slightly smaller, but clearly present.
3. **It is not just about "bad" health.** With the broader "fair or worse" measure (closer to how New York and Amsterdam define poor health), it is 0.39, or 0.69 more people per 100 for every 10 extra percentage points of social renting.
4. **Council and housing-association renting look alike, household for household.**
   - For every 10 extra percentage points: council +0.36 per 100, housing association +0.31 per 100. Measured together, both give +0.42 per 100.
   - Housing association's smaller number on the common scale only reflects that its share varies less between areas.
   - So there is no sign that council estates in particular drive the link. That matters for RQ3.
5. **Education and jobs explain part of the link, but not all of it.**
   - Education and type of job reduce it by 16% (0.55 → 0.46). These are not health measures, though work status (for example, never having worked or being long-term unemployed) can partly reflect long-term illness.
   - The official income-deprivation measure reduces it by 60% (→ 0.22). However, this **goes too far (†)**:
     - The measure counts people receiving benefits, including a sickness and disability benefit (income-related ESA). So it partly measures poor health itself.
     - It moves almost in step with the share of social housing (correlation 0.86), because many people receiving benefits *are* social renters.
     - Adjusting for it comes close to adjusting for social housing itself.
   - Treat 0.22 as a cautious lower limit, not the best estimate.

**Bottom line for RQ1 in London:**
- **Best estimate:** a link of about **0.45–0.55** after adjustment. That is roughly 0.35–0.45 more people per 100 in bad or very bad health for every 10 extra percentage points of social renting. For comparison, in a typical area about 4 in 100 people report bad or very bad health.
- **Cautious lower limit:** about 0.2.
- **What it doesn't show:** that the housing affects health. The leading explanation is still that social housing is given out based on need, including priority for people with disabilities.

## Notes on the extra factors

- **Education and type of job (Census 2021):** % with no qualifications and % with a degree-level qualification (table TS067); % in semi-routine or routine jobs, and % who have never worked or are long-term unemployed (table TS062).
- **Official income-deprivation measure (English Indices of Deprivation 2019, income domain):**
  - **Areas:** it is published for smaller 2011 areas (LSOAs). Each one was matched to its 2011 MSOA using the official naming system (all 4,835 London LSOAs matched). Values were averaged by population and then carried over to the 2021 areas.
  - **Timing:** it describes about 2015/16, so it comes before the 2021 health data.
  - **Parts left out:** the employment and health parts of the index, because both count sickness and disability benefits or measure health directly.
- **Whole boroughs:** only 3 factors are used, because there are only 33 boroughs.

## Technical notes

Coefficients are SD of outcome per SD of exposure, from population-weighted least squares with HC1 standard errors (HC3 for the borough-level model). Influential areas were identified by Cook's distance. "Comparing within boroughs" means borough fixed effects.
