# RQ3: clustered vs spread-out social housing

Hypothesis H3 predicted that, after adjustment, the link between social housing and health would be better where social housing is spread out among mixed areas than where it's clustered together, with Amsterdam doing best. (The planned bike-lane test was an optional extra and isn't done here.)

| File | What it contains |
|---|---|
| `scripts/rq3_concentration.py` | Clustering measures and models |
| `scripts/rq3_figure.py` | The maps |
| `rq3_concentration_by_city.csv` | Clustering measures for each city |
| `rq3_coefficients.csv` | All model results |
| `rq3_unit_lisa_classes.csv` | For each area: whether it is in a cluster, and its neighbours' share of social housing |
| `fig_rq3_concentration_maps.png` / `.svg` | Maps |

## 1. How clustered is social housing? (all three cities)

These measures look at each area's 8 closest neighbours. An area counts as **"in a cluster"** if it has a high share of social housing, its neighbours do too, and the pattern is unlikely to be chance (p < 0.05).

| | London (MSOA) | Amsterdam (buurt) | New York (tract) |
|---|---|---|---|
| Clustering score (0 = random, 1 = fully clustered) | 0.49 | **0.27** | 0.17* |
| Areas in clusters | 176 of 1,002 | 46 of 361 | 71 of 2,204 |
| **% of all social housing that is in clusters** | 35% | **22%** | **44%** |
| High-share areas surrounded by low-share areas | 22 | 3 | 21 |
| Unevenness score (0 = evenly spread, 1 = fully separate) | 0.34 | 0.42† | 0.92 |
| Typical share where there is any social housing | 19.5% | 38.0% | 16.6% |

\* New York's clustering score is low only because most tracts have no public housing at all. The public housing that does exist sits in a few tight clusters: 44% of it is in clusters, and the unevenness score is 0.92.
† The unevenness score rises automatically when areas are smaller. Amsterdam's neighbourhoods average about 2,400 residents, against 8,800 for London's areas, so the clustering measures (clustering score, % in clusters) are the fairer way to compare cities.

Amsterdam's social housing is the least clustered. Rather than being packed into a few areas, it's spread across many neighbourhoods at high shares (38% is typical where it exists). New York's public housing is the most clustered, with London in between. That matches the cities' approaches described in the study plan: large tower developments in New York versus Amsterdam's mixed non-profit housing.

## 2. Does clustering change the link with health? (models)

London is the main test, because its health data are counted directly. New York comes second: its health data are model estimates, so any effect of neighbours can only reflect who lives there. Amsterdam is described but not modelled, because its adjusted health data reflect who lives there (see `../rq1/rivm_predictor_check.md`) and the survey data cover too few areas (22) to study clustering between neighbourhoods.

All models include the Model 2 factors (population and income), larger areas count for more, and results are on the common scale (0 = no link; around 0.1 small, 0.3 moderate, 0.5 or more large).

**London, % bad or very bad health (95% range in brackets):**

| Model | Own share of social housing | Neighbours' share | Combined effect of own and neighbours' share, or of being in a cluster |
|---|---|---|---|
| Main model (for comparison) | 0.55 [0.48, 0.61] | – | – |
| Adds neighbours' share | 0.61 [0.53, 0.70] | 0.04 [−0.01, 0.10] | **−0.12 [−0.17, −0.07]** |
| Same, but allowing the link to level off at high shares | 0.66 [0.59, 0.72] | 0.03 [−0.02, 0.07] | −0.08 [−0.17, +0.01] (levelling-off term −0.05, not significant) |
| Same, accounting for neighbouring areas (areas count equally) | 0.64 [0.59, 0.69] | 0.02 [−0.04, 0.08] | −0.11 [−0.14, −0.07] |
| Adds "in a cluster" | 0.63 [0.54, 0.71] | – | in a cluster × own share: **−0.31 [−0.46, −0.15]** |
| Only the quarter of areas with the most social housing (32.1% or more, 251 areas): in a cluster vs not | 0.26 [0.14, 0.38] | – | in a cluster: −0.03 [−0.29, +0.23] |

In **New York** (four estimated health measures; the full table is in the CSV), neighbours' share is about 0 for every measure except inactivity (−0.05), and the combined effects of own and neighbours' share are about 0. Among tracts with a lot of public housing (10% or more, 152 tracts), the difference between those in and out of clusters ranges from −0.08 to +0.01, and every range includes 0.

## What it shows

1. **H3 isn't supported in London.** There's no sign that clustered social housing goes with *worse* health than spread-out social housing. Once an area's own share is known, its neighbours' share adds nothing (about 0.03). And among areas with a lot of social housing, health in clusters and in areas surrounded by low-share areas didn't clearly differ after adjustment (−0.03, range −0.29 to +0.23).
2. **If anything, the opposite is true, but the pattern is fragile.** An area's own share is linked *less* strongly to poor health where its neighbours also have a lot of social housing (−0.12; −0.31 for being in a cluster). When the link is allowed to level off at high shares, though, the −0.12 shrinks to −0.08 and is no longer clearly different from zero, so it may simply reflect that levelling off rather than an effect of clustering. (I didn't run the same check on the "in a cluster" model, so its −0.31 hasn't been tested this way.) It's best read as "no evidence that clustering is harmful", not "clustering is protective".
3. **New York shows no consistent clustering pattern** in its estimated health data. Since PLACES is built from population data, that's expected and says nothing about the housing.
4. **Amsterdam's social housing is measurably more spread out**, so the first half of H3's starting point holds. But Amsterdam's health data can't test whether being spread out goes with better health.

## What it means, and its limits

- **The London result fits with RQ1 and RQ2.** Health tracks an area's *own* share of social housing, not the housing in the areas around it. That argues against the idea that concentrated poverty around social housing harms health, at least at the scale of these areas.
- **Area size.** London's areas (about 8,800 people) are larger than many estates, so clustering *within* an area (one large estate versus homes scattered across it) can't be seen here. Testing clustering at the scale of a single estate would need smaller areas.
- **Choices of definition.** Using the 8 closest neighbours and a p < 0.05 cut-off for clusters are standard choices, and the "adds neighbours' share" models don't depend on the cluster cut-off at all.
- **Neighbourhoods, at one point in time.** These are patterns across areas, not effects on residents.

## Technical notes

- Clustering score: global Moran's I of the share. Clusters: Local Moran's I (LISA) "high-high" class, 999 permutations, p < 0.05. Areas surrounded by low-share neighbours are the "high-low" class. Unevenness score: index of dissimilarity (social-renting vs other households).
- "Adds neighbours' share" is an SLX model: own share + the spatially lagged share (the average of the 8 nearest neighbours) + their interaction + Model 2 controls, with a squared own-share term as a check.
- Estimation: population-weighted least squares, z-scored within city, HC1 standard errors. The spatial version is an unweighted spatial error model.
