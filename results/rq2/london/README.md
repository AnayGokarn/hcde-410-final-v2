# RQ2 London: change in social-renting share vs change in health, 2011 → 2021

**Question (RQ2 / H2):** In neighbourhoods where the social-housing share changed, did health change differently? H2 expected small or null coefficients.

| File | Contents |
|---|---|
| `scripts/rq2_london.py` | The first-difference models |
| `scripts/rq2_london_figure.py` | The figure |
| `london_changes_2011_2021.csv` | Per-unit changes |
| `rq2_london_coefficients.csv` | All estimates |
| `rq2_london_morans_i.csv` | Spatial check on residuals |
| `fig_rq2_london.png` / `.svg` | Scatter figure |

## Design

- **Units:** 982 harmonised MSOA units. The 19 split or merged groups are combined using the ONS exact-fit lookup, so each unit covers the same place in both censuses.
- **First differences:** each unit is compared with itself. That removes stable unmeasured differences between neighbourhoods: built form, estate design, reputation, long-run deprivation.
- **Outcome:** change in % bad/very bad health (2011 and 2021 Census, direct counts).
- **Estimation:** population-weighted by the 2011 population, HC1 SEs, with borough-clustered SEs as a check.
- **Models:**

| Model | What it adds |
|---|---|
| FD0 | Change in social-renting share only |
| FD1 | + changes in % 65+, % 0–14, % minority, % one-person households, log density |
| **FD2 (main)** | + change in log mean net household income |
| FD3 | + borough fixed effects (borough-specific trends) |
| FD2 + 2011 levels | + 2011 poor health and 2011 share (regression to the mean, differential trends) |

- **Decomposition** (exact): change in share = **stock change** (social households gained or lost, relative to 2021 households) + **dilution** (the share effect of all households growing or shrinking, e.g. new private building).

## What changed

**Share:** London's social-renting share fell slightly, from 24.1% to 23.1%, with stock flat at about 790,000 households.

| Per-unit change | Mean | SD | Range |
|---|---|---|---|
| Share | −1.1 pp | 2.9 pp | −19.7 to +6.4 pp |
| Bad/very bad health | −0.68 pp | 0.61 pp | – |

- 81 units lost more than 5 points of share; only 7 gained that much.
- Poor health fell almost everywhere. That reflects the 2021 Census as a whole and is absorbed by the intercept.

## Results

Percentage points of poor health per +1 pp change in social share [95% CI]:

| Model | β | 95% CI | SD-scaled |
|---|---|---|---|
| FD0 (raw) | +0.084 | [0.069, 0.100] | 0.40 |
| FD1 (+ demographic change) | +0.040 | [0.023, 0.057] | 0.19 |
| **FD2 (+ income change)** | **+0.039** | [0.021, 0.056] | 0.19 |
| FD3 (+ borough trends) | +0.044 | [0.026, 0.061] | 0.21 |
| FD2 + 2011 levels | +0.055 | [0.040, 0.071] | 0.26 |
| FD2 decomposed: stock change | +0.039 | [0.022, 0.056] | 0.19 |
| FD2 decomposed: dilution | +0.038 | [0.011, 0.066] | 0.21 |
| FD2, unweighted OLS | +0.042 | [0.029, 0.055] | 0.20 |
| FD2, spatial error model (unweighted) | +0.046 | [0.032, 0.059] | 0.22 |

- **Spatial check:** Moran's I of the FD2 residuals is 0.16 (p = 0.001). The spatial error model (λ = 0.46) removes it (residual I = −0.01) and leaves the estimate unchanged.
- **Clustering:** borough-clustered SEs give the same conclusions.

## What it shows

1. **Not null, but small.** Per +10 pp of social-renting share, poor health is about **+0.4 pp** higher. Since most units changed by only a few points, the implied health differences are around 0.1 pp. H2 expected "small or null": the size matches, but the relationship is clearly non-zero.
2. **Change matches cross-section almost exactly.** The within-neighbourhood estimate (+0.39 pp per 10 pp) equals the cross-sectional ones (2021: +0.42; 2011: +0.36). So **the cross-sectional association is not explained by stable neighbourhood characteristics** such as estate design or long-standing reputation. Those drop out of first differences, yet the association stays the same size.
3. **Both routes to a falling share matter equally.** Losing social homes (stock change) and gaining other households (dilution) give the same coefficient. If the housing itself mattered, you'd expect the two to differ. Both, however, change **who lives there** in the same direction: fewer needs-allocated households, more private renters or owners. So this pattern fits **compositional change** better than a housing effect.
4. **Robust:** to borough trends, 2011 levels, weighting and spatial dependence (+0.039 to +0.055).

## Interpretation and limits

- **Still selection.** First differences remove fixed place characteristics but not *time-varying* composition. When social homes are sold (Right to Buy, then resale or letting) or estates are regenerated, residents change. The health change follows the people, not necessarily the buildings. The demographic and income controls capture only part of that.
- **COVID-19.** The 2021 Census was taken during the pandemic. A city-wide shift is absorbed by the intercept, but differential pandemic effects across neighbourhoods could correlate with tenure.
- **Income measures differ.** 2011/12 is net weekly × 52 and 2021 is FYE2023 net annual; both are model-based. The change in log income mixes real change with method differences, so treat FD2 vs FD1 with care. They agree anyway (0.039 vs 0.040).
- **Council vs housing association.** Not separated in change: large-scale stock transfers from councils to housing associations make the split misleading over 2011–2021, so total social renting is used.
- **Ecological.** Neighbourhood-level only.

## For the final report

London's RQ2 strengthens one conclusion and narrows another:
- **Strengthened:** the London association is not an artefact of fixed neighbourhood differences.
- **Narrowed:** the most plausible reading is that social housing concentrates people with greater health needs, and areas where that concentration fell saw correspondingly smaller shares in poor health. This is consistent with selection and residualisation [7, 8] rather than a harmful effect of the housing.
