# RQ3: concentrated vs dispersed social housing

**H3:** the adjusted association between social housing and health is more favourable where social housing is dispersed among mixed-tenure areas than where it is spatially concentrated. Amsterdam was expected to be the most favourable. The cycling-network moderator remains a stretch goal and is not tested here.

| File | Contents |
|---|---|
| `scripts/rq3_concentration.py` | Concentration measures and models |
| `scripts/rq3_figure.py` | The maps |
| `rq3_concentration_by_city.csv` | Concentration measures per city |
| `rq3_coefficients.csv` | All model estimates |
| `rq3_unit_lisa_classes.csv` | Per-unit cluster class and neighbours' share |
| `fig_rq3_concentration_maps.png` / `.svg` | Maps |

## 1. How concentrated is social housing? (descriptive, all three cities)

Measures use 8 nearest-neighbour weights and Local Moran's I classes (p < 0.05, 999 permutations). "Concentrated" means a high-high cluster: a high share surrounded by high-share neighbours.

| | London (MSOA) | Amsterdam (buurt) | NYC (tract) |
|---|---|---|---|
| Global Moran's I of share | 0.49 | **0.27** | 0.17* |
| Units in concentrated (high-high) clusters | 176 of 1,002 | 46 of 361 | 71 of 2,204 |
| **% of social stock in concentrated clusters** | 35% | **22%** | **44%** |
| Dispersed high-share outliers (high-low) | 22 | 3 | 21 |
| Index of dissimilarity (social vs other households) | 0.35 | 0.42† | 0.92 |
| Median share where any social housing | 19.5% | 38.0% | 16.6% |

\* NYC's global I is low only because most tracts have no public housing. Its stock sits in a few tight clusters: 44% is in concentrated clusters, and the dissimilarity index is 0.92.
† Dissimilarity rises mechanically with smaller units. Amsterdam's buurten average about 2,400 residents, against 8,800 per London MSOA. So the clustering measures (Moran's I, % of stock in clusters) are the fairer cross-city comparison.

**Reading:**
- **Amsterdam's corporation housing is the least spatially clustered.** It is spread across many buurten at high shares (median 38% where present), rather than packed into a few areas.
- **NYC's public housing is the most concentrated**, with London in between. This matches the housing models described in the proposal (§1.1): NYCHA tower developments vs Amsterdam's mixed corporation stock.

## 2. Does concentration change the association? (models)

- **London is the main test** (direct Census outcome).
- **NYC is secondary.** PLACES outcomes are model-based, so neighbour effects there can only reflect composition.
- **Amsterdam is descriptive only**: its adjusted outcomes are composition-driven (see `../rq1/rivm_predictor_check.md`), and the direct GGD data are too coarse (22 areas) for neighbourhood-scale clustering.

All models add the M2 controls. Population-weighted, within-city z-scores, HC1.

**London, % bad/very bad health (SD per SD [95% CI]):**

| Model | Own share | Neighbours' share | Own × neighbours' / × concentrated |
|---|---|---|---|
| M2 reference | 0.55 [0.48, 0.61] | – | – |
| SLX | 0.61 [0.53, 0.70] | 0.04 [−0.01, 0.10] | **−0.12 [−0.17, −0.07]** |
| SLX + own share² | 0.66 [0.59, 0.72] | 0.03 [−0.02, 0.07] | −0.08 [−0.17, +0.01] (own² −0.05, n.s.) |
| SLX, spatial error (unweighted) | 0.64 [0.59, 0.69] | 0.02 [−0.04, 0.08] | −0.11 [−0.14, −0.07] |
| LISA interaction | 0.63 [0.54, 0.71] | – | concentrated × own: **−0.31 [−0.46, −0.15]** |
| High-share MSOAs only (top quartile, n = 251): concentrated vs dispersed | 0.26 [0.14, 0.38] | – | concentrated: −0.03 [−0.29, +0.23] |

**NYC** (four PLACES outcomes; full table in the CSV):
- Neighbours' share is ≈ 0 for every outcome except inactivity (−0.05).
- SLX interactions are ≈ 0.
- High-share tracts (≥ 10% public housing, n = 152): concentrated vs dispersed differences are −0.08 to +0.01, all with CIs spanning 0.

## What it shows

1. **H3 is not supported in London.** There is no sign that concentrated social housing goes with *worse* health than dispersed social housing:
   - Neighbours' social share adds nothing once a neighbourhood's own share is known (≈ 0.03).
   - Among high-share MSOAs, those inside concentrated clusters and those that are dispersed outliers have the same adjusted health (−0.03 ± 0.26).
2. **If anything, the opposite.** Own share is associated *less* steeply with poor health where neighbours also have a lot of social housing (interaction −0.12; −0.31 for cluster membership). This pattern is fragile, though:
   - With a quadratic term it shrinks to −0.08 and loses significance.
   - So it may simply reflect the curve flattening at high shares, not a concentration effect.
   - Treat it as "no evidence of a concentration penalty", not "concentration is protective".
3. **NYC shows no consistent concentration pattern** in the (model-based) PLACES outcomes. Since PLACES is built from demographics, that is expected and uninformative about housing.
4. **Amsterdam's housing model is measurably more dispersed**, so the descriptive half of H3's premise holds. But Amsterdam's outcome data can't test whether dispersion goes with better health.

## Interpretation and limits

- **The London result fits the selection reading from RQ1 and RQ2.** Health tracks *who lives in the neighbourhood itself*, not the tenure of the surrounding area, which argues against a neighbourhood-level "concentrated poverty" effect on health at MSOA scale.
- **Scale.** MSOAs (~8,800 people) are larger than many estates. Concentration *within* an MSOA (a single large estate vs scattered homes) is invisible here, so finer LSOA-level data would be needed to test estate-scale concentration.
- **Different definitions.** The neighbour definition (8 nearest centroids) and the LISA cut-off (p < 0.05) are conventional choices. The SLX results do not depend on the LISA cut-off.
- **Ecological, cross-sectional.** Neighbourhood associations, not effects on residents.
