# London RQ1 robustness checks

London is the study's strongest evidence: a direct full-count health outcome (2021 Census) and a persistent adjusted association (M2 = 0.55 SD). Each check changes **one thing** relative to that population-weighted M2 baseline.

| File | Contents |
|---|---|
| `scripts/london_robustness.py` | The checks |
| `scripts/london_robustness_figure.py` | The figure |
| `london_robustness.csv` | All estimates |
| `london_exposure_control_correlations.csv` | Correlations between the exposure and key controls |
| `fig_london_robustness.png` / `.svg` | Forest plot |

## Results

Outcome: % bad/very bad health. Coefficient in SD per SD [95% CI]; pp = percentage points of poor health per +10 pp of the exposure.

| Check | Specification | β | 95% CI | pp per +10 pp |
|---|---|---|---|---|
| Baseline | M0 (raw) | 0.70 | [0.65, 0.76] | 0.54 |
| | **M2 (demographics + income)** | **0.55** | [0.48, 0.61] | **0.42** |
| | M3 (+ borough fixed effects) | 0.53 | [0.47, 0.60] | 0.41 |
| Exposure | Council renting only | 0.34 | [0.28, 0.41] | 0.36 |
| | Housing association only | 0.21 | [0.17, 0.26] | 0.31 |
| | Both jointly: council / HA | 0.40 / 0.28 | | 0.42 / 0.42 |
| Weighting | Unweighted | 0.54 | [0.48, 0.60] | 0.41 |
| Influence | Drop top 1% Cook's D (11 MSOAs) | 0.56 | [0.51, 0.61] | 0.43 |
| Controls | + detailed age bands (15–29, 50–64, 75+) | 0.57 | [0.51, 0.64] | 0.44 |
| | + education & occupation class (Census 2021) | 0.46 | [0.41, 0.51] | 0.35 |
| | + IMD 2019 income deprivation † | 0.22 | [0.14, 0.29] | 0.17 |
| | Kitchen sink (all of the above + borough FE) † | 0.33 | [0.26, 0.41] | 0.26 |
| Outcome | % fair, bad or very bad health (M2) | 0.39 | [0.34, 0.44] | 0.69 |
| Scale | Borough level, n = 33 (income, 65+, minority) | 0.78 | [0.28, 1.28] | 0.52 |
| Year | 2011 Census (pre-COVID), M2 | 0.43 | [0.36, 0.50] | 0.36 |

## What it shows

1. **The association survives every check.** Every interval excludes zero.
   - Weighting, outliers, detailed age, borough effects, scale and year all leave it at **0.43–0.57 SD** (borough level 0.78 with a wide interval).
2. **It is not a COVID artefact.** The 2011 Census gives 0.43, slightly smaller but clearly present.
3. **It is not specific to "bad" health.** With the broader "fair or worse" outcome (closer to NYC's and Amsterdam's definitions) it is 0.39 SD, or +0.69 pp per +10 pp social renting.
4. **Council and housing-association renting look alike per household.**
   - Per +10 pp: council +0.36 pp, housing association +0.31 pp. Entered jointly, both give +0.42 pp.
   - The smaller SD-scaled HA coefficient only reflects housing association renting's narrower spread.
   - So there's no sign that council estates in particular drive the association. That's relevant to RQ3.
5. **Socio-economic controls explain part of it, not all.**
   - Census education and occupation class, which contain no health information, reduce it by 16% (0.55 → 0.46).
   - IMD income deprivation reduces it by 60% (→ 0.22), but this is **partly over-control (†)**:
     - The income domain counts benefit recipients, including income-related ESA (a sickness/disability benefit). So it carries health information itself.
     - It correlates **0.86** with social-housing share, because benefit recipients largely *are* social renters.
     - Controlling for it comes close to controlling for the exposure.
   - Treat 0.22 as a conservative lower bound, not the best estimate.

**Bottom line for RQ1 in London:**
- **Best estimate:** an adjusted association of about **0.45–0.55 SD**, roughly +0.35–0.45 pp in bad/very bad health per +10 pp social renting, against a median of ~4%.
- **Conservative lower bound:** about 0.2 SD.
- **What it doesn't show:** a health effect of the housing. Selection by need (including disability priority in allocation) remains the leading explanation.

## Notes on the controls

- **Census SES:** TS067 % no qualifications and % Level 4+; TS062 % semi-routine/routine (L12–13) and % never worked / long-term unemployed (L14).
- **IMD 2019 income domain:**
  - **Geography:** published per 2011 LSOA. Each LSOA is mapped to its 2011 MSOA by the ONS naming convention (all 4,835 London LSOAs matched). The values are population-weighted to MSOA, then carried to 2021 MSOAs through the harmonised units.
  - **Timing:** it refers to about 2015/16, so it predates the 2021 outcome.
  - **Domains left out:** the employment and health domains, because both count sickness/disability benefits or health directly.
- **Borough level:** only 3 controls are used because n = 33. HC3 SEs.
