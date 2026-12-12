# RQ2 London: did health change when social housing changed? (2011 → 2021)

**Question (RQ2 / H2):** in neighbourhoods where the share of social housing changed, did health change differently? Hypothesis H2 expected a small link or none.

| File | What it contains |
|---|---|
| `scripts/rq2_london.py` | The analysis |
| `scripts/rq2_london_figure.py` | The figure |
| `london_changes_2011_2021.csv` | The change in each area |
| `rq2_london_coefficients.csv` | All results |
| `rq2_london_morans_i.csv` | Check for similarity between neighbouring areas |
| `fig_rq2_london.png` / `.svg` | Scatter chart |

## How it was done

- **Areas:** 982 matched London areas. Some areas were split or merged between the 2011 and 2021 Censuses. These 19 groups were combined using the official lookup table, so each area covers the same place in both years.
- **Comparing each area with itself:** looking at *changes* within each area removes the influence of things about a place that don't change, such as its buildings, estate design, reputation or long-term deprivation.
- **Health measure:** the change in % reporting bad or very bad health (2011 and 2021 Censuses, counted directly).
- **Weighting:** larger areas count for more, based on their 2011 population.
- **Models:**

| Model | What it adds |
|---|---|
| Model 0 | Change in the share of social renting only |
| Model 1 | + changes in % aged 65+, % children (0–14), % from an ethnic minority, % living alone, and population density |
| **Model 2 (main)** | + change in average household income |
| Model 3 | + borough-wide trends |
| Model 2 + 2011 levels | + each area's poor health and social-renting share in 2011 (in case areas that started high tended to fall more) |

- **Splitting the change in share** into two parts that add up exactly:
  - **social homes gained or lost**;
  - **other households arriving or leaving**: the effect on the share of all households growing or shrinking, for example when new private homes are built.

## What changed

**Social renting:** London's share fell slightly, from 24.1% to 23.1%. The number of social-renting households stayed at about 790,000.

| Change per area | Average | Typical spread (standard deviation) | Range |
|---|---|---|---|
| Social-renting share | −1.1 points | 2.9 points | −19.7 to +6.4 points |
| % in bad or very bad health | −0.68 points | 0.61 points | – |

- 81 areas lost more than 5 percentage points of social renting; only 7 gained that much.
- Poor health fell almost everywhere. That reflects the 2021 Census as a whole, and the analysis takes it into account.

## Results

Change in % poor health for every 1-point change in the social-renting share, with the 95% range of plausible values. The last column shows the same result on the common scale used elsewhere.

| Model | Result | 95% range | Common scale |
|---|---|---|---|
| Model 0 (no adjustment) | +0.085 | [0.069, 0.100] | 0.40 |
| Model 1 (+ changes in population) | +0.040 | [0.023, 0.058] | 0.19 |
| **Model 2 (+ change in income)** | **+0.039** | [0.021, 0.056] | 0.18 |
| Model 3 (+ borough trends) | +0.043 | [0.026, 0.061] | 0.21 |
| Model 2 + 2011 levels | +0.055 | [0.040, 0.071] | 0.26 |
| Model 2, split: social homes gained or lost | +0.039 | [0.022, 0.056] | 0.19 |
| Model 2, split: other households arriving or leaving | +0.038 | [0.011, 0.066] | 0.21 |
| Model 2, all areas count equally | +0.042 | [0.029, 0.055] | 0.20 |
| Model 2, accounting for neighbouring areas (all areas count equally) | +0.045 | [0.033, 0.059] | 0.22 |

- **Neighbouring areas:** the parts of the change the model could not explain were somewhat similar in neighbouring areas. A method that accounts for this removes the similarity and leaves the result unchanged.
- **Grouping by borough** when measuring uncertainty gives the same conclusions.

## What it shows

1. **Small, but not zero.** For every 10 extra percentage points of social renting, about **0.4 more people per 100** are in poor health. Since most areas changed by only a few points, the actual health differences are around 0.1 percentage points. H2 expected "small or none": the size fits, but the link is clearly not zero.
2. **The change over time matches the single-year comparison almost exactly.** Comparing each area with itself gives +0.39 per 10 points, the same as comparing areas with each other (2021: +0.42; 2011: +0.36). So **the link is not explained by fixed features of places**, such as estate design or long-standing reputation. Those features cancel out when an area is compared with itself, yet the link stays the same size.
3. **Both ways a share can fall matter equally.** Losing social homes and gaining other households give the same result. So the link follows the **share** of social renters in an area, not the number of social homes. It behaves like a difference in health between the people in social homes and everyone else. Area data cannot tell whether that difference comes from **who is given social housing** or from **the housing's effect on its own tenants**; both would produce this pattern.
4. **The result holds** when accounting for borough trends, 2011 starting levels, weighting and neighbouring areas (+0.039 to +0.055).

## What it means, and its limits

- **It is consistent with "who gets social housing", but cannot prove it.** Comparing an area with itself removes fixed features of the place, but not changes in who lives there. When social homes are sold (through Right to Buy, then resold or rented out) or estates are rebuilt, residents change. The health change follows the people, not necessarily the buildings. The population and income factors capture only part of that.
- **COVID-19.** The 2021 Census was taken during the pandemic. A change across the whole city is taken into account, but if the pandemic affected some areas more than others, and this was related to housing type, it could affect the result.
- **The income measures differ.** The 2011 figure is weekly income × 52 and the 2021 figure is annual income for the year ending March 2023; both are estimates. So the change in income mixes real change with changes in method. Models 1 and 2 should be compared with care, though they agree anyway (0.040 vs 0.039).
- **Council vs housing association are not separated** here. Between 2011 and 2021, many council homes were transferred to housing associations, which would make a split misleading. So total social renting is used.
- **Neighbourhoods, not people.** These are patterns across areas.

## What this means for the final report

London's change-over-time result strengthens one conclusion and narrows another:
- **Strengthened:** the London link is not caused by fixed differences between places.
- **Narrowed:** the link follows the share of social renters, not fixed features of places. The explanation most consistent with what is known about allocation is that social housing is home to more people with greater health needs, given out based on need and increasingly to the poorest households [7, 8]. An effect of the housing on its own tenants cannot be ruled out with area data.

## Technical notes

These are first-difference models (FD0–FD3, matching Models 0–3), estimated by population-weighted least squares with HC1 standard errors and borough-clustered standard errors as a check. The common scale is SD per SD. Moran's I of the Model 2 residuals is 0.16 (p = 0.001). The spatial error model (λ = 0.46) reduces it to −0.01. "Borough-wide trends" means borough fixed effects in the change model. References [7, 8] refer to the final report's reference list.
