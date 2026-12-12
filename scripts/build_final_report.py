"""Build the final report notebook from the analysis outputs.

Writes final_report.ipynb (narrative markdown + code cells that load every
figure and table from results/), executes it, and exports final_report.html
with code cells hidden.

Narrative numbers are written by hand and must be revised if results change;
tables and figures are always read from the result files. Appendix B
re-estimates the headline models inside the notebook and checks them against
results/rq1/rq1_coefficients.csv.

Usage: python scripts/build_final_report.py
"""
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbconvert import HTMLExporter

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "final_report.ipynb"
HTML = ROOT / "final_report.html"

cells = []
md = lambda s: cells.append(nbformat.v4.new_markdown_cell(s.strip("\n")))
code = lambda s: cells.append(nbformat.v4.new_code_cell(s.strip("\n")))

# =========================================================================== front matter
md(r"""
# Public Housing and Public Health: A Three-City Comparison
### Neighbourhood social housing and health in London, Amsterdam and New York City, 2011–2022

**Anay Gokarn**<br>
Human Centered Design & Engineering, University of Washington<br>
HCDE 410: Human-Centered Data Science (final project)<br>
2026

---

**Table of contents**

- [Abstract](#abstract)
1. [Introduction](#intro)
2. [Background and related work](#background)
3. [Research questions and hypotheses](#rqs)
4. [Methodology](#methods)
   - 4.1 Study design and why it was chosen · 4.2 Data · 4.3 Variables · 4.4 Data preparation · 4.5 Analytical methods · 4.6 Human-centred and ethical design choices · 4.7 How the study built on the plan
5. [Findings](#findings)
   - 5.1 RQ1: the raw and adjusted association · 5.2 Spatial dependence · 5.3 Are the Amsterdam and NYC results artefacts of how health is measured? · 5.4 London robustness · 5.5 RQ2: change over time · 5.6 RQ3: concentrated vs dispersed social housing
6. [Discussion and implications](#discussion)
   - 6.1 The hypotheses · 6.2 What the evidence points to · 6.3 Why these findings matter · 6.4 Limitations · 6.5 Future research
7. [Reflection: human-centred data science in practice](#reflection)
8. [Conclusion](#conclusion)
9. [References](#references)
- [Appendix A: Reproducing this study](#appendix-a)
- [Appendix B: Re-estimating the headline result in this notebook](#appendix-b)

*How to read this notebook.* The text is the report. The code cells load every table and figure from the analysis outputs in `results/`, which the scripts in `scripts/` produce from the raw data in `data/raw/`. Appendix A explains how to rerun everything; Appendix B re-fits the headline models here so that a reader can check them without running the full pipeline.
""")

# =========================================================================== abstract
md(r"""
<a id="abstract"></a>
## Abstract

About 1.1 million homes in London, Amsterdam and New York City are social or public housing, and the people who live in them are often described, in news coverage and policy debate, through statistics about their neighbourhoods' health. This study asks what those statistics actually show. Using open, neighbourhood-level data for about 7,400 neighbourhood-years (2011–2022), it asks whether neighbourhoods with more social housing have worse health once their residents' age, ethnicity, household type, density and income are taken into account (RQ1); whether health changed where the social-housing share changed (RQ2); and whether it matters if social housing is spatially concentrated or dispersed (RQ3).

**Findings.**
- **Raw:** in all three cities, neighbourhoods with more social housing report worse health on every indicator (0.25–0.93 SD per SD).
- **Adjusted:** the cities diverge. In **London** the association persists (0.55 SD, about +0.4 percentage points of bad/very bad health per +10 points of social renting) and survives every robustness check. In **New York City** it falls to about zero, and directly surveyed data confirm this. In **Amsterdam** it is inconclusive.
- **Measurement matters as much as housing.** Amsterdam's and NYC's neighbourhood health figures are *model-based estimates built from residents' demographics*. Adjusting for those same characteristics shrinks the association mechanically, and compared with direct surveys these estimates overstate the raw social-housing gradient.
- **Change (London 2011→2021):** changes in the social-renting share track changes in health at the same rate as the cross-section, whether the share changed because social homes were lost or because other households arrived.
- **Concentration (London):** concentrated social housing shows no health penalty compared with dispersed social housing.

**Interpretation.** The evidence fits **selection and residualisation** (social housing is allocated by need, so it houses more people in poor health), not social housing or its concentration harming health. All results are **neighbourhood-level associations**, not effects on the people who live there.
""")

# =========================================================================== 1 introduction
md(r"""
<a id="intro"></a>
## 1. Introduction

### 1.1 Why this matters, and to whom
Housing is one of the strongest social determinants of health. Affordable, stable and well-maintained housing can lower stress, reduce exposure to hazards such as damp, mould, pests and overcrowding, and leave more income for food and healthcare [1–3]. Social housing (homes let below market rent by public bodies or non-profit landlords, allocated by need) is the main way cities try to provide that housing to people the market does not serve. In the three cities studied here it is a large part of everyday life:

| | Social-housing stock in this study's data | Share of the local stock |
|---|---|---|
| **London** | ≈ 791,000 households renting from a council or housing association (2021 Census) | ≈ 23% of households |
| **Amsterdam** | ≈ 185,000 dwellings owned by non-profit housing corporations (*woningcorporaties*, 2022) | ≈ 41% of dwellings |
| **New York City** | ≈ 146,000 public-housing units (HUD inventory, 2022) | ≈ 4% of housing units |

These homes are the subject of active, consequential decisions: London's continued stock loss through Right to Buy and estate regeneration; the transfer of NYCHA developments to private management under RAD/PACT [17]; and Dutch debates about how much of the stock housing corporations should keep and for whom. Health statistics are part of those debates. When a neighbourhood with a lot of social housing has worse health, that fact is read in very different ways: as evidence that estates are unhealthy places that should be demolished or "mixed", as evidence that residents' needs are not being met, or as evidence about the people themselves.

The people most affected by how these numbers are read are **tenants**, who carry the stigma of "bad estate" narratives and whose homes are at stake in regeneration decisions. Other groups depend on reading them correctly too:
- **planners and housing providers**, choosing between large estates and scattered sites, or between regeneration and repair;
- **public-health departments**, deciding where to put services;
- **researchers and data producers**, who increasingly rely on *model-based* neighbourhood health estimates whose behaviour in this kind of analysis is rarely checked.

### 1.2 The problem
The raw pattern ("more social housing, worse health") is consistent with very different realities. Social housing might harm health (poor maintenance, concentrated poverty), protect it (affordability, security), or simply house people who already have greater health needs, because allocation prioritises low income, disability and other needs (*selection* and *residualisation* [7, 8]). Each reading implies a different policy response. The existing evidence is mostly from single countries, mostly person-level, and rarely asks whether the *form* of social housing (concentrated estates vs dispersed homes) matters. Whether the cities' very different housing models go with different health patterns is an open question.

### 1.3 What this study does
This study compares three cities with contrasting models of social housing:
- **Amsterdam:** a very large non-profit sector, mixed into ordinary, dense, cycling-oriented neighbourhoods.
- **New York City:** public housing concentrated in large, ageing NYCHA developments.
- **London:** council and housing-association homes, from post-war estates to recent mixed-tenure schemes.

It estimates, within each city, how much of the raw gap remains once differences in *who lives there* are accounted for. It also tests whether that answer depends on how neighbourhood health is measured. The study is **observational and ecological**: the unit is the neighbourhood, not the person. It describes and compares associations; it does not estimate the causal effect of living in social housing. Making that distinction clear, and refusing to let the numbers say more than they can, is itself one of the human-centred aims of this work.
""")

# =========================================================================== 2 background
md(r"""
<a id="background"></a>
## 2. Background and Related Work

### 2.1 Housing as a determinant of health
Housing affects health through physical conditions (damp, pests, overcrowding), affordability, stability (eviction, lease security) and neighbourhood context (safety, services, walkability) [1, 3]. Krieger and Higgins frame housing as a core public-health issue [1]. Systematic reviews find that housing improvements targeted at people in poor housing tend to improve health, especially mental and respiratory health, although the evidence is often weak [2, 3].

**How this informs the study.** For social housing these pathways point in opposite directions: affordability and security should help, while poor physical condition and concentrated poverty could hurt. The net association could plausibly be null, and it could differ between cities. That is why RQ3 asks about the *type* of social-housing environment instead of treating social housing as one thing.

### 2.2 Evidence on public and assisted housing
- **United States.** Fenelon et al. linked national health-survey data to HUD records and compared current public-housing residents with people who would enter assistance within two years. Current residents had *lower* odds of fair/poor self-rated health and psychological distress [4]. On the other hand, children in NYC public housing have the highest asthma prevalence of any housing type in the city [5].
- **Moving to Opportunity.** In this randomised experiment, public-housing families offered vouchers to move to low-poverty neighbourhoods had lower rates of extreme obesity and diabetes [6]. Neighbourhood context around public housing matters, separately from the home itself.
- **UK residualisation.** Over decades, social housing in the UK has become increasingly concentrated among lower-income and more disadvantaged households [7, 8]. That alone would produce a raw association with poor health.

**How this informs the study.** My original proposal had one hypothesis: neighbourhoods with more public housing would be healthier. This literature changed it. Because allocation is by need, I expected a *raw* association with worse health that says nothing on its own about the housing. That led to separate Raw and Adjusted hypotheses (§3) and to the nested-model design (§4.5).

### 2.3 Mixed tenure and concentration
Mixing tenures is a policy goal in all three cities, in the hope of reducing the harms of concentrated poverty. Systematic reviews find the benefits of tenure mix unclear and often overstated: reviews tend to report positive effects even when primary studies are weak [9]. Dutch and Swedish work finds that housing mix does not automatically produce social mix or better outcomes for low-income households [10].

**How this informs the study.** RQ3 tests concentration directly with a measurable spatial indicator, and H3 is stated so that the data could reject the assumption that the dispersed (Amsterdam-style) model is better.

### 2.4 Active transport and the built environment
Activity-friendly neighbourhoods are associated with substantially more physical activity [11], and high Dutch cycling rates are linked to dedicated, connected infrastructure [12]. This motivated a planned (stretch) test of cycling infrastructure as a moderator of the housing–inactivity association. It was not completed (§4.7).

### 2.5 Methodological literature
- **Model-based health estimates.** The NYC (CDC PLACES) and Amsterdam (RIVM) neighbourhood health figures are modelled from survey data and demographics, not measured directly [13–15, 23]. They may hide, or create, associations with housing.
- **Ecological fallacy.** Associations between area-level rates do not describe how individuals are affected [18].
- **Modifiable areal unit problem.** Results can change with the size and shape of the units [19].
- **Spatial autocorrelation.** Neighbouring areas resemble each other, which overstates the precision of ordinary regression [20, 21].
- **Self-rated health.** Self-rated general health, the headline outcome, is a strong independent predictor of mortality [22], which justifies using it as the outcome all three cities share.

**How this informs the study.** Each issue maps to a design decision: within-city standardised comparisons (MAUP, different definitions), neighbourhood-level wording throughout (ecological fallacy), spatial diagnostics and models (autocorrelation), and, most consequentially, checks of the model-based outcomes against directly surveyed data (§4.5, §5.3).

### 2.6 Human-centred data science
This project also draws on human-centred data science, which treats data as made by people, about people, for purposes, and asks analysts to attend to the context in which data were produced and to whom an analysis affects [26]. Two ideas shaped it most: asking *who is counted and who is missing* from a dataset, and how classification choices carry values [27]; and documenting where each dataset comes from and how it was made [28]. Section 7 reflects on how these ideas played out.
""")

# =========================================================================== 3 RQs
md(r"""
<a id="rqs"></a>
## 3. Research Questions and Hypotheses

| | Research question | Analysis |
|---|---|---|
| **RQ1** | Within each city, is a neighbourhood's social-housing share associated with its health once income, age structure, ethnicity/migration background and density are accounted for? How much of the raw gap do those characteristics explain? | Nested cross-sectional models (§5.1–5.4) |
| **RQ2** | Where the social-housing share changed, did health change differently? | First differences, London 2011→2021 (§5.5) |
| **RQ3** | Does the association depend on whether social housing is spatially concentrated or dispersed? | Spatial concentration measures and models (§5.6) |

Each question was focused into a falsifiable hypothesis in the study plan, before any models were run:

| Hypothesis | Prediction | What would falsify it |
|---|---|---|
| **Raw** (RQ1) | In all three cities, neighbourhoods with more social housing have *worse* average health on every indicator, reflecting who social housing is allocated to (selection), not an effect of the housing. | A null or favourable raw association in any city or indicator. |
| **Adjusted** (RQ1) | After controlling for income and demographic composition, the association shrinks to null or becomes slightly favourable. | An unfavourable association that remains after adjustment in all three cities. |
| **H2** (RQ2) | Changes in social-housing share are only weakly associated with changes in health. | A clear, substantial change–change association. |
| **H3** (RQ3) | The adjusted association is more favourable where social housing is dispersed and mixed than where it is concentrated, and Amsterdam is the most favourable. | No difference, or a less favourable association for dispersed housing. |
""")

# =========================================================================== 4 methodology
md(r"""
<a id="methods"></a>
## 4. Methodology

### 4.1 Study design and why it was chosen
The design has three layers, one per research question, each building on the last:

1. **Within-city cross-sectional regression (RQ1).** Running models *within* each city avoids comparing incompatible health measures across countries, and gives hundreds to thousands of observations per city instead of n = 3. Coefficients are standardised within city so that the *strength* of association can be compared even though definitions differ.
2. **Within-neighbourhood change (RQ2).** Comparing each neighbourhood with itself over time (first differences) removes stable unmeasured differences between places, such as built form, estate design or reputation, which are a major source of confounding in RQ1.
3. **Effect heterogeneity by spatial form (RQ3).** Testing whether the association differs where social housing is concentrated versus dispersed.

**Why an ecological, open-data design?** Person-level linked health and housing data exist in some countries, but they require restricted access that was not feasible for this project, and they raise far greater privacy risks. Neighbourhood aggregates published by statistical agencies are open, disclosure-controlled and comparable across cities. The cost is that the study can only make neighbourhood-level claims, and the report is written to respect that limit (§4.6).

**Why this sequence of controls?** The nested models (M0→M3) are designed to *show* how much of the raw gap each group of characteristics accounts for, rather than reporting only one "adjusted" number. That makes the selection argument visible and lets a reader see how the conclusion depends on each modelling choice.

Tools: Python (`pandas`, `numpy`, `statsmodels`, PySAL `libpysal`/`esda`/`spreg`, `shapely`, `matplotlib`). Exact versions are pinned in `requirements.txt`.

### 4.2 Data
All data are public and aggregated. Raw files are stored unchanged in `data/raw/`. One script (`scripts/build_dataset.py`) cleans, harmonises and combines them into a single long table, `data/processed/housing_health_combined.csv` (also `.xlsx`, with a data dictionary, source list and exclusion counts): one row per neighbourhood per wave.

| | London | Amsterdam | New York City |
|---|---|---|---|
| **Unit** | MSOA (~8,800 residents) | buurt (~2,400) | Census tract (~3,900) |
| **Waves** | 2011, 2021 | 2016, 2022 | 2019, 2022 |
| **Main sources** | ONS Census 2011 and 2021 (full counts); ONS small-area income estimates | CBS Kerncijfers wijken en buurten; RIVM Gezondheid per wijk en buurt | CDC PLACES; US Census ACS 5-year; HUD public-housing inventory |
| **Direct-survey check** | – (the Census outcome is already direct) | GGD Amsterdam Gezondheidsmonitor 2022 (22 districts, via the city's BBGA database) | NYC Community Health Survey 2022 (42 UHF neighbourhoods) |

Every dataset, with its URL, licence, retrieval date and whether it is redistributed in the repository, is listed in `data/sources.csv` (and summarised in the README).
""")

code(r"""
# Setup: every table and figure below is read from the analysis outputs (see Appendix A).
from pathlib import Path
import pandas as pd
from IPython.display import Image, display, Markdown
pd.set_option("display.max_colwidth", 80)
ROOT = Path.cwd()
RES = ROOT / "results"

def fmt(x, d=2):
    x = 0.0 if round(x, d) == 0 else x  # avoid "−0.00"
    return f"{x:.{d}f}".replace("-", "−")

def fmt_ci(b, lo, hi, d=2):
    return f"{fmt(b, d)} [{fmt(lo, d)}, {fmt(hi, d)}]"

d = pd.read_csv(ROOT / "data/processed/housing_health_combined.csv", low_memory=False)
units = (d.groupby(["city", "wave"]).agg(units=("row_id", "size"), included=("include_in_analysis", "sum"),
                                         population=("population", "sum")).reset_index())
display(Markdown("**Table 1. Units and population by city and wave in the combined dataset.**"))
units
""")

md(r"""
### 4.3 Variables

Every model has the same structure: a **health outcome** regressed on the **social-housing share** (the exposure), with **control variables** added step by step. The controls separate the association between social housing and health from differences in *who lives* in a neighbourhood and *what kind of place* it is.

**Outcomes.** All are coded so that **higher = worse health**, as a % of adults (London: all residents).

| Outcome | London | Amsterdam | NYC |
|---|---|---|---|
| **Poor general health** (headline) | % bad or very bad general health, Census (**direct count**) | 100 − % good/very good perceived health, RIVM (**model-based**) | % fair or poor health, CDC PLACES (**model-based**) |
| **Obesity** | – (not available at MSOA level) | % BMI ≥ 30 | % obese |
| **Physical inactivity** | – | 100 − % meeting the activity guideline | % no leisure-time physical activity |
| **Poor mental health** | – | % high risk of anxiety/depression (K10) | % frequent mental distress |

**Exposure.**

| | London | Amsterdam | NYC |
|---|---|---|---|
| **Social-housing share** | % of households renting from the council or a housing association | % of dwellings owned by housing corporations | HUD public-housing units ÷ ACS housing units |

**Controls,** added in nested steps:

| Model | Adds | Variables | Why it is controlled for |
|---|---|---|---|
| **M0** | – | exposure only | The raw association |
| **M1** | Demographics and place | % aged 65+; % children (0–14; NYC 0–17); % minority (London % not White; Amsterdam % non-Western migration background; NYC % not non-Hispanic White); % one-person households; log population density | Health differs by age, ethnicity and household type. These groups are also unevenly represented in social housing, and density captures urban form. |
| **M2** (main) | Income | log income (London mean net household income; Amsterdam mean income per resident; NYC median household income) and % low income (Amsterdam % low-income households; NYC % in poverty; not available for London) | Social housing is allocated by need, and low income is strongly linked to poor health. This is the main confounder. |
| **M3** | District | district fixed effects (33 London boroughs, 96 Amsterdam wijken, 5 NYC boroughs) | Compares neighbourhoods only with others in the same district |

**Variables used in specific analyses.**

| Analysis | Additional or alternative variables |
|---|---|
| **Spatial models** (§5.2) | Neighbours defined by the 8 nearest neighbourhood centroids |
| **Outcome-measure checks** (§5.3) | Directly surveyed outcomes (NYC Community Health Survey; GGD Amsterdam). % owner-occupied, to test RIVM's tenure input. A reduced control set, "M2-lite", for the small samples: log income, % low income/poverty, % 65+, % minority. |
| **London robustness** (§5.4) | Alternative exposures: % council renting, % housing-association renting. Extra controls: % aged 15–29 / 50–64 / 75+; % with no qualifications and % degree-level; % in routine/semi-routine occupations and % never worked / long-term unemployed (NS-SeC); IMD 2019 income-deprivation rate. Alternative outcome: % fair, bad or very bad health. |
| **RQ2: change** (§5.5) | The *change* (2011→2021) in every outcome, exposure and control, per harmonised neighbourhood. The change in share is split into **stock change** and **dilution**. A sensitivity check adds the 2011 levels of poor health and share. |
| **RQ3: concentration** (§5.6) | **Neighbours' share** (average share of the 8 nearest neighbourhoods) and its interaction with own share. **Concentrated** (in a Local Moran's I high-high cluster). Index of dissimilarity (descriptive). |
| **In the dataset, not modelled** | NYC housing-voucher and all-HUD-assisted shares; depression; loneliness; Amsterdam cycling to work or school (the planned cycling moderator) |

Definitions differ between countries, so the study compares **within-city standardised associations** and never absolute levels across cities. Every column is defined in `data/data_dictionary.csv`.

### 4.4 Data preparation
- **Raw data kept unchanged.** Every download is stored as received; all cleaning happens in code, so every change can be audited.
- **Exclusions are flagged, not deleted.** Units with fewer than 500 residents, no households, or a missing or suppressed exposure or headline outcome get `include_in_analysis = FALSE` and an `exclusion_reason`. That excludes 0% of London's population, about 2.2% of Amsterdam's and 0.2–0.3% of NYC's. Reporting the *population* excluded, not just the number of units, shows how many people each choice leaves out.
- **Values out of range.** Shares above 100% (8 cases) are clipped (≤ 101%, rounding) or set to missing, and each change is recorded in `data_quality_note`.
- **Boundary changes** (for RQ2):
  - **London:** 2011 and 2021 MSOAs are linked through the ONS exact-fit lookup (982 harmonised units).
  - **Amsterdam:** buurt codes are identical in 2016 and 2022.
  - **NYC:** 2010 and 2020 tracts are linked through the Census relationship file (2,152 harmonised units; overlaps under 5% of a tract's land are treated as boundary slivers).

### 4.5 Analytical methods

**RQ1: cross-sectional association.**
- **Samples:** the core cross-section in each city: London 2021 (n = 1,002 MSOAs), Amsterdam 2022 (n = 360 buurten), NYC 2022 (n = 2,191 tracts).
- **Estimation:** population-weighted least squares on one complete-case sample per city, so M0–M3 are directly comparable. Population weighting means each *person*, not each administrative unit, counts equally. Continuous variables are z-scored within city, so coefficients read as *SD change in the outcome per +1 SD of social-housing share*. A raw-unit version (percentage points per +10 points of share) is also reported. HC1 robust standard errors; district-clustered SEs as a check. All M2 variance inflation factors are below 5.
- **Spatial dependence:** Moran's I of residuals (8 nearest neighbours), then spatial error and spatial lag models (PySAL `spreg`).

**Checking the outcome measures.** Three checks test whether the Amsterdam and NYC results are driven by how their health data are made. They were added after the first results (§5.3 explains why and how):
1. **RIVM predictor check:** which characteristics the Amsterdam estimates are built from, and whether adding owner-occupancy absorbs the association.
2. **NYC Community Health Survey:** the same models with directly surveyed outcomes vs PLACES, on identical areas (42 UHF neighbourhoods), with a 2,000-resample bootstrap for the difference.
3. **GGD Amsterdam:** the same paired design with directly surveyed GGD district estimates vs RIVM (22 districts).

**London robustness.** London has the only direct full-count outcome, so its result is tested hardest. Each check changes one thing relative to M2: exposure (council vs housing association); estimation (unweighted; dropping the top 1% by Cook's distance); controls (detailed age bands; Census education and occupation class; the IMD 2019 income domain; everything together); outcome (fair, bad or very bad health); scale (borough level, n = 33); and year (2011 Census, pre-COVID).

**RQ2: change over time (London).** First differences on 982 harmonised MSOA units, 2011→2021. Models FD0–FD3 mirror M0–M3 using *changes* in each variable. The change in share is split exactly into **stock change** (social homes gained or lost) and **dilution** (all households growing or shrinking). If the two components have the same coefficient, the association is more plausibly about *who lives there* than about the homes themselves.

**RQ3: concentration.** Global Moran's I of the share; Local Moran's I (LISA) to identify *concentrated* clusters (high share among high-share neighbours); the share of stock in those clusters; the index of dissimilarity [24]. In London: an SLX specification [25] (own share + neighbours' share + their interaction + M2 controls, with a quadratic check), LISA-class interactions, and a comparison of concentrated vs dispersed high-share MSOAs.

**Interpreting uncertainty.** Because many models are estimated, the report focuses on the size of each association and its confidence interval, and on whether patterns agree across checks, rather than counting significant results.

### 4.6 Human-centred and ethical design choices
These choices were set out in the study plan and shaped the analysis, not only the write-up:
- **Avoiding stigma.** Social-housing communities are often portrayed negatively, and the Raw Hypothesis predicted an unflattering pattern. The report always shows raw and adjusted results together; attributes patterns to allocation, funding and structure rather than to residents; and **does not rank or name "worst" neighbourhoods**. Maps show where social housing clusters, never neighbourhood health rankings.
- **Respecting the ecological fallacy.** Every finding is worded as "neighbourhoods with more social housing…", never "social-housing residents…".
- **Being honest about modelled data.** Figures and tables flag which outcomes are model-based. When the first results suggested those estimates might be driving the conclusions, I treated this as a question to investigate rather than a footnote (§5.3).
- **Privacy.** Only public, aggregated, disclosure-controlled data are used. No individual-level data are used or created.
- **Respecting data licences.** Each source's licence was checked. Two datasets without an open licence (the City of Amsterdam BBGA health figures, and the NYCHA Development Data Book, which is unused) are **not redistributed**. A script downloads them from their publisher instead, and a derived file that contains the BBGA values verbatim is excluded too.
- **Weighting by people.** Population weighting makes results represent residents rather than administrative units of very different sizes.
- **Transparency about AI assistance.** An AI assistant was used for parts of the work; how, and how its output was verified, is described in §5.3 and §7.
- **Generalisability.** Three wealthy Western cities do not represent social housing globally; the report says so wherever it generalises.

### 4.7 How the study built on the plan
This report builds directly on the Final Project study plan (`proposal.ipynb`). The research questions and hypotheses are unchanged. The table below compares what was planned with what was done.

| Planned | What happened | Why |
|---|---|---|
| RQ1 nested models M0–M3 in all three cities, population-weighted, robust SEs | **Done as planned** | – |
| Spatial diagnostics; spatial model "if needed" | **Done**: Moran's I, spatial error and lag models in every city | Residuals clustered in every city |
| NYC cross-check with the Community Health Survey; RIVM predictor check | **Done, and extended** with a third check (GGD Amsterdam direct survey) | First results suggested model-based outcomes were driving the attenuation |
| Amsterdam outcomes from the RIVM 2024-boundary release (50150NED) | Used the 2022-boundary release (50120NED) | Its codes match CBS exactly for both waves; the 2024 CBS table lacks income for ~70% of buurten. The RIVM estimates are now produced by an XGBoost model [23], not the 2017 STAR model the plan cited [15]. |
| NYC exposure from HUD *Picture of Subsidized Households* | HUD *Public Housing Buildings* inventory | The HUD site blocks automated downloads |
| ACS controls via the Census API | ACS bulk summary files | The API now requires a key; bulk files keep the pipeline reproducible without one |
| RQ2 in London (primary), Amsterdam (secondary), NYC (exploratory) | **London only** | Amsterdam's change data are composition-only (§5.3); NYC has no consistent public-housing exposure in both waves |
| Robustness: unweighted, Cook's distance, council vs housing association, pre-COVID wave, coarser units | **Done for London** (incl. borough scale and 2011 Census) | London is the case where adjusted results are interpretable |
| Robustness: NYC vouchers/all-HUD exposure; Amsterdam *wijk* and NYC NTA aggregation; alternative income measures | **Not done** | Once the model-based outcomes were shown to be uninterpretable after adjustment, these refinements could not change the conclusion; time went to the direct-survey checks instead |
| RQ3 concentration with Local Moran's I | **Done**, plus an SLX model and dissimilarity index | – |
| Stretch: cycling-network moderator (Amsterdam) | **Not done** | Amsterdam's model-based inactivity outcome cannot test it (§5.3); the cycling share is in the dataset for future work |
| Presentation: one main figure per RQ, raw next to adjusted, modelled data flagged | **Done** (Figures 1–4) | – |
""")

# =========================================================================== 5 findings
md(r"""
<a id="findings"></a>
## 5. Findings

### 5.1 RQ1: the raw association and how it changes with adjustment

**Raw.** In every city and for every outcome, more social housing goes with worse health (M0, 0.25–0.93 SD; all CIs exclude zero). The Raw Hypothesis is supported.

**Adjusted.** The cities then diverge (Figure 1, Table 2):
- **London** shrinks only 22%, to **0.55 SD**. It *rises* at M1 (0.70 → 0.84), because London's social-housing areas are younger and more ethnically diverse, and those groups report better health (a suppression effect).
- **Amsterdam** shrinks 62% to **0.35 SD** for general health, and 74–95% for the other outcomes.
- **NYC** shrinks 93% or more, to **about zero** (0.03).
- **District fixed effects (M3)** change little in London and NYC: the association holds *within* boroughs.

In raw units, London's M2 estimate means about **+0.4 percentage points** of bad/very bad health for every +10 points of social renting.
""")
code(r"""
display(Image(filename=str(RES / "rq1/fig_rq1_attenuation.png"), width=900))
c = pd.read_csv(RES / "rq1/rq1_coefficients.csv")
c["est"] = [fmt_ci(b, lo, hi) for b, lo, hi in zip(c.beta_std, c.ci_low, c.ci_high)]
t2 = c.pivot_table(index=["city", "outcome_label"], columns="model", values="est", aggfunc="first")
t2["M2: pp per +10 pp"] = c[c.model == "M2"].set_index(["city", "outcome_label"]).pp_per_10pp_social.map(fmt)
display(Markdown("**Table 2. Social-housing coefficient (SD per SD [95% CI], HC1), population-weighted. "
                 "Positive = more social housing goes with worse health.**"))
t2
""")
md(r"""
**Figure 1.** Social-housing coefficient as controls are added, by outcome and city. Hollow markers show the spatial check (§5.2). London's outcome is a direct Census count; Amsterdam's and NYC's are model-based estimates.

### 5.2 Spatial dependence
- **Clustering:** residuals cluster spatially in every city (Moran's I 0.15–0.74). The spatial error model fits best in every case except Amsterdam inactivity at M3, and it removes the clustering (residual I between −0.05 and 0.03).
- **Effect on results:** the social-housing coefficients stay the same or rise slightly (Table 3), and the city ordering London > Amsterdam > NYC holds.
- **NYC:** its adjusted association becomes small but clearly above zero (about 0.04–0.06 SD).
""")
code(r"""
sp = pd.read_csv(RES / "rq1/spatial/rq1_spatial_coefficients.csv")
sp = sp[(sp.model == "M2") & (sp.k_neighbours == 8) & sp.estimator.isin(["OLS (unweighted)", "SEM"])]
sp["est"] = [fmt_ci(b, lo, hi) if pd.notna(lo) else f"{b:.2f}" for b, lo, hi in zip(sp.beta_std, sp.ci_low, sp.ci_high)]
t3 = sp.pivot_table(index=["city", "outcome"], columns="estimator", values="est", aggfunc="first")
display(Markdown("**Table 3. M2 social-housing coefficient, unweighted OLS vs spatial error model (8 nearest neighbours).**"))
t3
""")

md(r"""
### 5.3 Are the Amsterdam and NYC results artefacts of how health is measured?

**Why the checks were needed.** The study plan already flagged that the NYC and Amsterdam health figures are model-based estimates, not measurements (plan §2.5). The first RQ1 results made this concrete. Adjusting for demographics and income shrank the association by 93% or more in NYC and by 62–95% in Amsterdam, but by only 22% in London, the one city with a directly counted outcome. The controls alone also explained an unusually large share of the modelled outcomes: R² up to 0.88 in NYC and 0.93–0.98 in Amsterdam, against 0.78 in London. Two explanations fit these patterns:
- the cities genuinely differ, or
- the modelled outcomes are partly built *from* the same characteristics used as controls, so adjustment removes their variation mechanically.

The checks below were designed to tell these apart. They followed in sequence, each prompted by what the previous one found.

**Step 1: what are the Amsterdam estimates made of?**
- **Table documentation.** The CBS/RIVM metadata for table 50120NED said that since the 2022 release, RIVM produces the buurt figures with a machine-learning model (XGBoost), replacing the 2017 STAR model cited in the study plan [15]. It named the inputs only loosely and pointed to a 2022 method paper [23].
- **Method paper.** Its methods section lists all 14 inputs:
  - individual: age, sex, ethnicity, marital status, education;
  - household: type, size, income source (including disability benefits), **home ownership** (owner / renter / renter with housing allowance), income, assets;
  - location: the home's x/y coordinates and address density.
- **Empirical test.** Because tenure is an input, the neighbourhood owner-occupied share was added to M2 for Amsterdam, with London as a benchmark (`scripts/rivm_check.py`).

**Step 2: is the NYC null a PLACES artefact?** CDC's PLACES documentation shows that its tract estimates come from age, sex, race/ethnicity, education and county poverty [13, 14]. That raised the same concern. A directly surveyed benchmark was needed:
- **Data.** The NYC Community Health Survey [16] publishes weighted estimates for the 42 United Hospital Fund (UHF) neighbourhoods, available with UHF boundaries in the Health Department's open-data repository.
- **Crosswalk.** Each 2020 tract was assigned to a UHF area by its Census internal point (point-in-polygon; 27 of 2,327 by nearest polygon).
- **Models.** The same models were run with the CHS outcome and with PLACES aggregated to the identical 42 areas. A bootstrap (2,000 resamples) gives an interval for the difference (`scripts/chs_crosscheck.py`).

**Step 3: is there a direct benchmark for Amsterdam?** The search was time-boxed, with a fallback of reporting Amsterdam's adjusted result as describing composition only.
- **National tables** of the direct, survey-weighted Gezondheidsmonitor (CBS 85563NED, RIVM 50119NED) stop at municipality level.
- **City data.** The City of Amsterdam's statistics database (BBGA) publishes GGD Amsterdam's 2022 survey figures for the city's 22 districts (GGW-gebieden). Its indicator definitions say that only *wijk/buurt* figures are RIVM estimates.
- **Independence check.** Rather than relying on that wording, each district figure was compared with the population-weighted average of the RIVM buurt estimates inside it. They differed by 2.7–4.1 points on average, so they are GGD's own estimates.
- **Area assignment.** Buurten were assigned to districts spatially; the assignment reproduces the city's official district populations to within 2%.
- **Models.** The same paired design as NYC was run on the 22 districts (`scripts/ggd_amsterdam_crosscheck.py`).

**Use of AI.** An AI assistant (Claude, by Anthropic) was used to carry out these outcome-measure checks. It located and read the method documentation (the CBS/RIVM table metadata, the RIVM method paper and the BBGA indicator definitions), identified which inputs each model uses, found the direct-survey data sources, and wrote and ran the analysis scripts. Each factual claim about how the outcomes are made is cited to its primary source [13, 14, 16, 23] so it can be checked independently, and every result is produced by the scripts named above and is reproducible from the raw data (Appendix A).

**What the model inputs imply.** A RIVM buurt estimate or a PLACES tract estimate holds **no information about the housing beyond who lives there and where**. Adjusting for demographics and income therefore removes much of its variation by construction. Our controls explain R² ≈ 0.92 of RIVM poor health and up to 0.95 of PLACES (at UHF level), against 0.66 for London's Census measure. Adding the owner-occupied share, the closest observable to RIVM's tenure input, absorbs 17–46% of Amsterdam's adjusted association, against 10% for London's direct measure. That fits tenure being a model input, but it cannot remove the association entirely, because RIVM's richer inputs (housing allowance, education, assets, benefit income) are not available at buurt level.

**Results of the direct-survey cross-checks** (Table 4), comparing the same models on identical areas:
- **NYC (CHS, 42 areas):** the directly surveyed data also show **no adjusted association** (poor health −0.07 [−0.34, +0.20]). That rules out a London-sized association for general health. **The NYC null is real**, not a PLACES artefact.
- **Amsterdam (GGD, 22 districts):** the **raw association holds** in the direct data (+0.56 to +0.69 SD). The adjusted estimates (−0.38 to +0.06) are too imprecise (±0.7 SD) to settle, so **Amsterdam's adjusted result is inconclusive.**
- **In both cities, the model-based estimates overstate the raw gradient** compared with direct surveys: Amsterdam poor health, RIVM 0.85 vs GGD 0.61 (difference −0.24 [−0.52, −0.04]); NYC, PLACES 0.36 vs CHS 0.19. A plausible mechanism is that the models impute health from the same characteristics that sort people into social housing.
""")
code(r"""
rows = []
chs = pd.read_csv(RES / "rq1/chs/chs_vs_places_coefficients.csv")
ggd = pd.read_csv(RES / "rq1/ggd_amsterdam/ggd_vs_rivm_coefficients.csv")
for city, df, direct, model, n in [("NYC (42 UHF areas)", chs[chs.spec.isin(["M0", "M2-lite"])], "CHS (direct survey)", "PLACES (model-based)", 42),
                                   ("Amsterdam (22 districts)", ggd, "GGD (direct survey)", "RIVM (model-based)", 22)]:
    for (o, s), g in df.groupby(["outcome", "spec"], sort=False):
        g = g.set_index("source")
        diff = [i for i in g.index if i.startswith("Difference")][0]
        rows.append({"City": city, "Outcome": o, "Model": s,
                     "Direct survey": fmt_ci(*g.loc[direct, ["beta_std", "ci_low", "ci_high"]]),
                     "Model-based": fmt_ci(*g.loc[model, ["beta_std", "ci_low", "ci_high"]]),
                     "Difference (bootstrap)": fmt_ci(*g.loc[diff, ["beta_std", "ci_low", "ci_high"]])})
display(Markdown("**Table 4. Social-housing coefficient with directly surveyed vs model-based outcomes on identical areas "
                 "(SD per SD [95% CI]). M2-lite = + log income, % poverty/low income, % 65+, % minority.**"))
pd.DataFrame(rows)
""")

md(r"""
### 5.4 London robustness

London is the strongest evidence: a direct full-count outcome and a persistent association. **It survives every check** (Figure 2; all CIs exclude zero).
- **Little change:** weighting, influential observations, detailed age bands, borough effects and scale leave it at 0.53–0.57 SD (borough level 0.78, with a wide interval).
- **Not a COVID artefact:** the 2011 Census gives 0.43. It also holds for the broader "fair or worse" outcome (0.39), which is closer to the other cities' definitions.
- **Council vs housing association:** they look alike per household (+0.36 vs +0.31 pp poor health per +10 pp).
- **Socio-economic controls explain part of it.**
  - Census education and occupation class, which contain no health information, reduce it by 16% (to 0.46).
  - The IMD income domain reduces it by 60% (to 0.22), but this partly *over-controls*: the domain counts benefit recipients, including a disability-related benefit, and correlates 0.86 with the exposure. It is best read as a conservative lower bound.

**Best estimate:** about 0.45–0.55 SD, roughly +0.35–0.45 percentage points of bad/very bad health per +10 points of social renting, where the median MSOA has about 4% bad/very bad health.
""")
code(r"""
display(Image(filename=str(RES / "rq1/london_robustness/fig_london_robustness.png"), width=760))
""")
md(r"""
**Figure 2.** London social-housing coefficient across robustness checks (full table: `results/rq1/london_robustness/london_robustness.csv`).

### 5.5 RQ2: change over time (London 2011→2021)

**What changed.** London's social-renting share fell slightly, from 24.1% to 23.1%, with stock flat at about 790,000 households. Per-unit changes were modest (SD 2.9 points): 81 neighbourhoods lost more than 5 points and 7 gained that much.

**Results** (Figure 3, Table 5):
- **Size.** Within neighbourhoods, a fall in social-renting share went with a slightly larger fall in poor health: **+0.039 pp per +1 pp** [0.021, 0.056] after adjusting for changes in demographics and income. That is small in absolute terms (typical implied differences ~0.1 pp) but clearly non-zero.
- **The same as the cross-section.** +0.39 pp per 10 pp, against +0.42 (2021) and +0.36 (2011). So **stable neighbourhood characteristics do not explain London's association**.
- **Both ways a share can fall give the same result.** Losing social homes (+0.039) and gaining other households (+0.038) give equal coefficients. Both change *who lives there* in the same direction, which fits compositional change better than a housing effect.
- **Robustness.** It holds with borough trends, 2011 levels, unweighted estimation and a spatial error model (+0.039 to +0.055).
""")
code(r"""
display(Image(filename=str(RES / "rq2/london/fig_rq2_london.png"), width=900))
r2 = pd.read_csv(RES / "rq2/london/rq2_london_coefficients.csv")
r2["β (pp per pp) [95% CI]"] = [fmt_ci(b, lo, hi, 3) for b, lo, hi in zip(r2.beta_pp_per_pp, r2.ci_low, r2.ci_high)]
display(Markdown("**Table 5. RQ2 first-difference estimates: percentage points of poor health per +1 pp change in social-renting share.**"))
r2[["model", "variable", "n", "β (pp per pp) [95% CI]", "beta_std"]].round(3)
""")
md(r"""
**Figure 3.** Change in social-renting share vs change in % bad/very bad health, 982 harmonised London neighbourhoods. Left: raw. Right: after removing changes in demographics and income (the slope equals the FD2 estimate).

### 5.6 RQ3: concentrated vs dispersed social housing

**How concentrated is social housing?** (Figure 4, Table 6)
- **Amsterdam's corporation housing is the least spatially clustered:** Moran's I 0.27, with 22% of stock in concentrated clusters.
- **NYC's public housing is the most concentrated:** 44% of stock in concentrated clusters, dissimilarity index 0.92.
- **London** is in between.

This matches the three housing models described in §1.3. Amsterdam's higher dissimilarity than London's is a unit-size effect.

**Does concentration change the association? (London)** No evidence that it does:
- Neighbours' social share adds nothing once a neighbourhood's own share is known (0.04 [−0.01, 0.10]).
- Among high-share MSOAs, concentrated and dispersed ones have the same adjusted health (−0.03 [−0.29, +0.23]).
- If anything, own share is associated less steeply with poor health where neighbours also have a lot of social housing (interaction −0.12). But this shrinks and loses significance with a quadratic term (−0.08 [−0.17, +0.01]), so it may simply be the curve flattening at high shares.

**Other cities.** NYC shows no consistent pattern in its model-based outcomes. Amsterdam's outcomes cannot test the health side.
""")
code(r"""
display(Image(filename=str(RES / "rq3/fig_rq3_concentration_maps.png"), width=950))
dsc = pd.read_csv(RES / "rq3/rq3_concentration_by_city.csv")
display(Markdown("**Table 6. Spatial concentration of social housing (8 nearest neighbours; concentrated = Local Moran's I high-high, p < 0.05).**"))
display(dsc[["city", "units", "global_morans_i", "pct_social_stock_in_high_high", "high_high_units", "high_low_units",
             "dissimilarity_index", "median_share_where_any"]].round(2))
r3 = pd.read_csv(RES / "rq3/rq3_coefficients.csv")
r3 = r3[r3.city == "London"].copy()
r3["β [95% CI]"] = [fmt_ci(b, lo, hi) for b, lo, hi in zip(r3.beta, r3.ci_low, r3.ci_high)]
display(Markdown("**Table 7. London RQ3 models (% bad/very bad health; SD per SD, M2 controls).**"))
r3[["model", "term", "n", "β [95% CI]"]]
""")
md(r"""
**Figure 4.** Local Moran's I classes of the social-housing share. Orange: concentrated clusters. Blue: dispersed high-share outliers. The maps show where social housing is, not where health is worse: neighbourhoods are deliberately not ranked by health (§4.6).
""")

# =========================================================================== 6 discussion
md(r"""
<a id="discussion"></a>
## 6. Discussion and Implications

### 6.1 The hypotheses

| Hypothesis | Verdict | Basis |
|---|---|---|
| **Raw:** more social housing → worse health, all cities and indicators | **Supported** | All 9 city-outcome raw coefficients are positive (0.25–0.93 SD), and the raw association is confirmed by direct surveys in Amsterdam and NYC |
| **Adjusted:** shrinks to null or slightly favourable | **Mixed; the cities test it unequally** | **NYC:** null, supported by direct survey data. **London:** a persistent unfavourable association (~0.5 SD) that survives every check. **Amsterdam:** inconclusive. Not falsified by the plan's own criterion, which requires an unfavourable association in all three cities. |
| **H2:** changes only weakly associated | **Partly supported** | London: small in absolute terms but clearly non-zero, and the same size as the cross-section |
| **H3:** dispersed more favourable than concentrated; Amsterdam most favourable | **Not supported (London); untestable elsewhere** | No concentration penalty in London. Amsterdam is the most dispersed, but its outcomes cannot test the health side. |

### 6.2 What the evidence points to
London is where the data are best, and its three results point the same way:
1. The association **persists after adjustment** but is reduced by socio-economic controls.
2. It is the **same size when each neighbourhood is compared with itself over time**, so fixed features of places (estate design, reputation) do not explain it.
3. It depends on the **neighbourhood's own share, not its neighbours'**, which argues against a neighbourhood-level "concentrated poverty" health effect at this scale.

**Losing social homes and gaining other households move health equally.** Both change who lives in the neighbourhood. This pattern is most consistent with **selection and residualisation** [7, 8]: social housing is allocated by need, including priority for disability in UK allocation, so neighbourhoods with more of it house more people in poorer health.

**Why NYC differs from London.** NYC's near-null adjusted association, confirmed by direct survey data, may reflect several things: public housing is a much smaller share of NYC's stock; it is concentrated in a few developments that tract-level controls capture well; or allocation and tenure patterns differ. These data cannot separate those explanations.

**The evidence does not show** that social housing harms or protects health. Findings like Fenelon et al. [4], where residents fare better than comparable people about to enter assistance, are compatible with these results; they answer a person-level question this study cannot.

### 6.3 Why these findings matter
**For tenants and public debate.** The raw statistic that neighbourhoods with more social housing are less healthy is real, but on this evidence it describes *who social housing serves*, not what it does to them. Presenting it without that context risks reinforcing the stigma of "unhealthy estates" and can be used to justify demolition or sell-offs that would not improve anyone's health. This study gives a careful, sourced basis for resisting that reading.

**For planners and public-health departments** (with all the limits of ecological data):
- **Social-housing areas need health services.** Neighbourhoods with more social housing have more residents in poor health, whatever the cause. That is an argument for targeting care and prevention there, not for treating the housing as the problem.
- **Tenure mix alone is unlikely to change neighbourhood health.** Concentration showed no independent association in London, and changes in share mainly move the population, not health. Policies that "dilute" social housing may change a neighbourhood's statistics without improving the health of the people who were living there.

**For researchers and data producers: a methodological finding.** Model-based small-area health estimates (RIVM, CDC PLACES) are now the default neighbourhood health data in many countries. This study shows two consequences for housing research:
- **They cannot test adjusted hypotheses.** Their adjusted associations are close to deterministic functions of the controls, because the controls are, in large part, the model's inputs.
- **They overstate raw social-housing gradients compared with direct surveys**, in both cities where both were available.

Cross-city comparisons of housing and health should report what kind of outcome data each city contributes, and wherever possible check model-based results against direct surveys, even coarse ones. Producers of these estimates could help by publishing, alongside each release, which inputs it uses and a warning about analyses that condition on those inputs.

<a id="limitations"></a>
### 6.4 Limitations
**Design and inference.**
- **Ecological and observational.** All results are neighbourhood-level associations [18]. None estimates the effect of living in social housing.
- **Selection and reverse causation.** Allocation by need means poor health can cause a high social-housing share. Controls and first differences reduce, but cannot remove, this. Even the main interpretation (selection) depends on comparisons the data cannot make, such as how the same households would fare in insecure private renting, overcrowding or homelessness. It is a plausible reading, not a demonstrated one.

**Measurement.**
- Amsterdam's and NYC's tract- and buurt-level outcomes are model-based; adjusted results for them describe composition only.
- The direct-survey checks rely on few areas (42 and 22), so their intervals are wide.
- London's obesity, inactivity and mental-health outcomes are not available at MSOA level, so London answers RQ1 for general health only.
- London's baseline income control is a modelled mean. Stronger controls either reduce the association modestly (education, occupation) or partly over-control (IMD income).
- **Housing conditions are invisible.** Damp, mould and repair backlogs, likely the most direct housing–health pathway, are not measured consistently in any city, so very different homes are reduced to a single "share".

**Scale, definitions and time.**
- MSOAs are larger than many estates, so estate-scale concentration is invisible; unit sizes also differ across cities [19].
- Social renting, housing-corporation ownership and HUD public housing are different constructs; so are the income and minority measures.
- London's 2021 Census and the 2022 Dutch and US surveys were collected during or soon after COVID-19. London's 2011 result (0.43) suggests this does not drive the cross-sectional finding.
- RQ2 covers London only.

**Who and what the data leave out.**
- **Tenants' own perspectives** are absent: there is no data on how residents experience their homes or what they value, such as security, affordability or belonging.
- **Several groups are under-counted or missing:** people without a stable home; people living in institutions, whom the modelled Amsterdam and NYC estimates exclude by design; people that phone and online health surveys struggle to reach; residents of the smallest neighbourhoods, which the analysis excludes; children outside London; and, most importantly, **people who need social housing but are still waiting for it**.
- **The measures carry particular values.** Health is defined through a short list of deficit indicators chosen by agencies (poor self-rated health, BMI-based obesity, inactivity and distress), and people are sorted into official ethnic and migration categories, including a Dutch "non-Western" label that Statistics Netherlands has since stopped using.
- **Three wealthy, Western, data-rich cities** represent neither most of the world's social housing nor places without open data.

Because the measures capture problems rather than benefits, the results should be read as evidence about who is housed where and how agencies measure health, not as a verdict on social housing or the communities that live in it.

### 6.5 Future research
- **Person-level, longitudinal data.** Linked records (e.g. the ONS Longitudinal Study in England, or CBS microdata in the Netherlands, both available under restricted access) could follow people before and after they enter social housing, separating selection from any effect of the housing.
- **Housing conditions.** Adding measures of damp, mould, repairs and building age (e.g. NYCHA physical-needs assessments, the English Housing Survey) would test the pathway this study cannot see.
- **Finer scale.** Estate-scale units (London LSOAs or output areas, NYC developments) would show whether concentration matters at a scale MSOAs hide.
- **Better direct health data.** Direct survey estimates for more, smaller areas, or small-area models that *exclude* tenure and its correlates from their inputs, would let Amsterdam and NYC answer the adjusted question.
- **Policy changes as natural experiments.** NYCHA's RAD/PACT conversions and London estate regenerations change management, investment or tenure at known dates, which could support stronger before–after designs.
- **Tenants as partners.** Participatory and qualitative work with tenants and tenant organisations could define what "health" and "good housing" mean to the people affected, and test whether agency indicators capture it.
- **The remaining planned analyses:** the cycling moderator, alternative NYC exposures (vouchers, all HUD-assisted housing) and further aggregation checks.
""")

# =========================================================================== 7 reflection
md(r"""
<a id="reflection"></a>
## 7. Reflection: Human-Centred Data Science in Practice

Human-centred data science asks analysts to remember that data are produced by people, about people, and that analyses act back on people [26]. Looking back, these principles shaped the project at every stage, sometimes as deliberate choices and sometimes as course corrections.

**Choosing the question.** I started (in the A4 proposal) with a hopeful hypothesis: neighbourhoods with more public housing would be healthier. Reading the residualisation literature [7, 8] made me realise that a simple comparison would mostly measure *who social housing is for*, and that reporting it naively could feed the "unhealthy estates" narrative tenants already face. So I split the hypothesis into Raw and Adjusted versions, designed nested models that make selection visible, and wrote down in advance what would falsify each hypothesis. Classmates' feedback that US data would be hard to find and that city comparisons need to account for confounding pushed me towards NYC's richer data and towards within-city comparisons rather than ranking cities against each other.

**Understanding where the data came from.** The most important finding of the project came from asking how the data were made. NYC's adjusted null looked like a clean result. I could have reported it and moved on. But the study plan had flagged that PLACES and RIVM health figures are model outputs, and the first results (controls explaining up to 98% of an "outcome") suggested the models were echoing their own inputs. Reading the method documentation showed that RIVM uses home ownership itself as an input [23], and PLACES uses the same demographics I was controlling for [13, 14]. Treating datasets as artefacts with a history, rather than as neutral measurements [28], changed what the study could claim: Amsterdam's adjusted result became "inconclusive" instead of a finding, and NYC's null was confirmed only once a directly surveyed source agreed.

**Who is counted and who is missing.** Thinking about who is absent from the data [27] changed both the methods and the write-up. Exclusions are flagged rather than deleted, and reported as the share of *population* excluded, not just the number of units. Population weighting makes each resident count equally rather than each administrative unit. In writing the limitations (§6.4) I tried to name concretely who the data cannot see: people waiting for social housing, people without a stable home, people in institutions, and tenants' own views of their homes. That list is the clearest statement of what this study cannot say, and it is why the conclusion is framed as evidence about allocation and measurement, not a verdict on social housing.

**Avoiding harm to the people described.** Several decisions were made specifically to avoid stigmatising social-housing communities: raw and adjusted results are always shown together; findings are worded at the neighbourhood level, never as claims about residents; patterns are attributed to allocation and structure; and the maps show where social housing clusters, never which neighbourhoods are "worst". I also chose not to build neighbourhood health rankings at all, even though the data would have allowed it, because a ranking is easy to lift out of context.

**Respecting data owners and terms of use.** All data are public and aggregated, but "public" is not the same as "free to redistribute". I checked each source's licence. The City of Amsterdam's district health figures have no stated licence, so the repository does not redistribute them (or a derived file containing them verbatim) and instead includes a script that downloads them from the publisher. The same applies to an NYC dataset under non-open terms that I ended up not using.

**Transparency, reproducibility and accountability.** The pipeline keeps raw files unchanged, records every cleaning change in the data itself, pins software versions, and regenerates every table and figure in this report from code, so another person can audit each step. Where the work departed from the plan, §4.7 says so and why, including analyses I planned but did not do. I used an AI assistant for parts of the work, including reading model documentation and writing analysis scripts. I treated its output as something to verify, not trust: claims about how the health data are made are cited to primary sources, and the results come from scripts anyone can rerun. Appendix B re-fits the headline models in this notebook for the same reason.

**What I would do differently.** The biggest gap is that the people the study is about had no voice in it. Every measure came from an agency's definition of health and housing. If I continued this work, I would start by talking with tenant organisations about what they would want such an analysis to show and how it might be used, before choosing indicators. I would also check outcome provenance before running models rather than after, which would have saved time and focused the design earlier.
""")

# =========================================================================== 8 conclusion
md(r"""
<a id="conclusion"></a>
## 8. Conclusion

This study asked three questions about London, Amsterdam and New York City: whether neighbourhoods with more social housing have worse health once their residents' characteristics are accounted for (RQ1), whether health changed where social housing changed (RQ2), and whether concentrated social housing differs from dispersed social housing (RQ3).

- **RQ1.** Before adjustment, neighbourhoods with more social housing have worse health in every city and on every indicator (Raw Hypothesis supported). After adjustment, the answer depends on the city and, just as much, on how health is measured. In **London**, with a direct Census measure, the association persists (about 0.5 SD) through every robustness check. In **NYC**, directly surveyed data show no adjusted association. In **Amsterdam**, the model-based outcomes cannot answer the question and the direct data are too coarse to.
- **RQ2.** In London, changes in social-renting share track small changes in health at the same rate as the cross-section, whether homes were lost or other households arrived: a pattern of changing composition.
- **RQ3.** In London, concentration carries no additional health penalty. Amsterdam's housing is the most dispersed, but its data cannot test whether that helps.

Taken together, the evidence is most consistent with social housing **housing people with greater health needs**, rather than social housing or its concentration making neighbourhoods less healthy.

**What this study shows about human-centred data science.** The same neighbourhood statistic can stigmatise a community or direct help towards it, depending on how carefully it is read. Three lessons stand out for readers. First, *ask how the data were made*: here, the default neighbourhood health data in two of three cities turned out to be partly built from the very characteristics being controlled for, which nearly produced a confident but unsupported conclusion. Second, *state what the data cannot see*: the people waiting for housing, the condition of the homes, and tenants' own experiences are all outside these datasets, and that limits what any conclusion can claim. Third, *design the analysis around the people it describes*: decisions about wording, maps, rankings and data sharing are not presentation details but part of whether an analysis helps or harms.
""")

# =========================================================================== 9 references
md(r"""
<a id="references"></a>
## 9. References

1. Krieger, J., & Higgins, D. L. (2002). Housing and health: Time again for public health action. *American Journal of Public Health, 92*(5), 758–768. https://doi.org/10.2105/AJPH.92.5.758
2. Thomson, H., Thomas, S., Sellstrom, E., & Petticrew, M. (2013). Housing improvements for health and associated socio-economic outcomes. *Cochrane Database of Systematic Reviews*, CD008657. https://doi.org/10.1002/14651858.CD008657.pub2
3. Gibson, M., Petticrew, M., Bambra, C., Sowden, A. J., Wright, K. E., & Whitehead, M. (2011). Housing and health inequalities: A synthesis of systematic reviews of interventions aimed at different pathways linking housing and health. *Health & Place, 17*(1), 175–184. https://doi.org/10.1016/j.healthplace.2010.09.011
4. Fenelon, A., Mayne, P., Simon, A. E., Rossen, L. M., Helms, V., Lloyd, P., Sperling, J., & Steffen, B. L. (2017). Housing assistance programs and adult health in the United States. *American Journal of Public Health, 107*(4), 571–578. https://doi.org/10.2105/AJPH.2016.303649
5. Northridge, J., Ramirez, O. F., Stingone, J. A., & Claudio, L. (2010). The role of housing type and housing quality in urban children with asthma. *Journal of Urban Health, 87*(2), 211–224. https://pmc.ncbi.nlm.nih.gov/articles/PMC2845835
6. Ludwig, J., Sanbonmatsu, L., Gennetian, L., et al. (2011). Neighborhoods, obesity, and diabetes: A randomized social experiment. *New England Journal of Medicine, 365*(16), 1509–1519. https://doi.org/10.1056/NEJMsa1103216
7. Pearce, J., & Vine, J. (2014). Quantifying residualisation: The changing nature of social housing in the UK. *Journal of Housing and the Built Environment, 29*(4), 657–675. https://doi.org/10.1007/s10901-013-9372-3
8. Forrest, R., & Murie, A. (1983). Residualization and council housing: Aspects of the changing social relations of housing tenure. *Journal of Social Policy, 12*(4), 453–468.
9. Bond, L., Sautkina, E., & Kearns, A. (2011). Mixed messages about mixed tenure: Do reviews tell the real story? *Housing Studies, 26*(1), 69–94. https://doi.org/10.1080/02673037.2010.512752
10. Musterd, S., & Andersson, R. (2005). Housing mix, social mix, and social opportunities. *Urban Affairs Review, 40*(6), 761–790. https://doi.org/10.1177/1078087405276006
11. Sallis, J. F., Cerin, E., Conway, T. L., et al. (2016). Physical activity in relation to urban environments in 14 cities worldwide: A cross-sectional study. *The Lancet, 387*(10034), 2207–2217. https://doi.org/10.1016/S0140-6736(15)01284-2
12. Pucher, J., & Buehler, R. (2008). Making cycling irresistible: Lessons from the Netherlands, Denmark and Germany. *Transport Reviews, 28*(4), 495–528. https://doi.org/10.1080/01441640701806612
13. Centers for Disease Control and Prevention. PLACES: Methodology and FAQs. https://www.cdc.gov/places/methodology/index.html
14. Zhang, X., Holt, J. B., Yun, S., Lu, H., Greenlund, K. J., & Croft, J. B. (2015). Validation of multilevel regression and poststratification methodology for small area estimation of health indicators from the Behavioral Risk Factor Surveillance System. *American Journal of Epidemiology, 182*(2), 127–137. https://doi.org/10.1093/aje/kwv002
15. van de Kassteele, J., Zwakhals, L., Breugelmans, O., Ameling, C., & van den Brink, C. (2017). Estimating the prevalence of 26 health-related indicators at neighbourhood level in the Netherlands using structured additive regression. *International Journal of Health Geographics, 16*, 23. https://doi.org/10.1186/s12942-017-0097-5
16. NYC Department of Health and Mental Hygiene. Environment & Health Data Portal / Community Health Survey. https://a816-dohbesp.nyc.gov/IndicatorPublic/ (data: https://github.com/nychealth/EHDP-data)
17. City Limits (2023, Aug 15). NYCHA's RAD/PACT and Preservation Trust plans, explained. https://citylimits.org/2023/08/15/nychas-rad-pact-and-preservation-trust-plans-explained/
18. Robinson, W. S. (1950). Ecological correlations and the behavior of individuals. *American Sociological Review, 15*(3), 351–357. https://doi.org/10.2307/2087176
19. Openshaw, S. (1984). *The Modifiable Areal Unit Problem*. Concepts and Techniques in Modern Geography 38. Geo Books.
20. Anselin, L. (1995). Local indicators of spatial association—LISA. *Geographical Analysis, 27*(2), 93–115. https://doi.org/10.1111/j.1538-4632.1995.tb00338.x
21. Anselin, L., & Rey, S. J. (2014). *Modern Spatial Econometrics in Practice: A Guide to GeoDa, GeoDaSpace and PySAL*. GeoDa Press.
22. Idler, E. L., & Benyamini, Y. (1997). Self-rated health and mortality: A review of twenty-seven community studies. *Journal of Health and Social Behavior, 38*(1), 21–37. https://doi.org/10.2307/2955359
23. Viljanen, M., Meijerink, L., Zwakhals, L., & van de Kassteele, J. (2022). A machine learning approach to small area estimation: Predicting the health, housing and well-being of the population of Netherlands. *International Journal of Health Geographics, 21*, 4. https://doi.org/10.1186/s12942-022-00304-5
24. Massey, D. S., & Denton, N. A. (1988). The dimensions of residential segregation. *Social Forces, 67*(2), 281–315. https://doi.org/10.2307/2579183
25. Halleck Vega, S., & Elhorst, J. P. (2015). The SLX model. *Journal of Regional Science, 55*(3), 339–363. https://doi.org/10.1111/jors.12188
26. Aragon, C., Guha, S., Kogan, M., Muller, M., & Neff, G. (2022). *Human-Centered Data Science: An Introduction*. MIT Press.
27. D'Ignazio, C., & Klein, L. F. (2020). *Data Feminism*. MIT Press. https://data-feminism.mitpress.mit.edu/
28. Gebru, T., Morgenstern, J., Vecchione, B., Vaughan, J. W., Wallach, H., Daumé III, H., & Crawford, K. (2021). Datasheets for datasets. *Communications of the ACM, 64*(12), 86–92. https://doi.org/10.1145/3458723

*Data sources (ONS/Nomis Census, ONS income estimates and lookups, CBS, RIVM, PDOK, City of Amsterdam BBGA, CDC PLACES, US Census ACS and Gazetteer, HUD eGIS, NYC Open Data, NYC DOHMH EHDP, English Indices of Deprivation 2019) are listed with URLs, licences and retrieval dates in `data/sources.csv`.*
""")

# =========================================================================== appendix A
md(r"""
<a id="appendix-a"></a>
## Appendix A: Reproducing this study

The repository README gives full setup instructions. In short, from the repository root (Python 3.11+, tested on 3.13.7):

```
pip install -r requirements.txt
python scripts/fetch_excluded_data.py --only bbga   # data that can't be redistributed (Amsterdam GGD check)
```

Then run the pipeline in order. Each step reads only the outputs of earlier steps:

| Step | Script | Reads | Writes |
|---|---|---|---|
| 1 | `build_dataset.py` | `data/raw/` | `data/processed/` (combined dataset, dictionary, crosswalks) |
| 2 | `rq1_regressions.py` | processed dataset | `results/rq1/` coefficients, fit, VIF, full tables |
| 3 | `rq1_spatial.py` (15–30 min) | processed dataset, centroids | `results/rq1/spatial/` |
| 4 | `rq1_figure.py` | steps 2–3 | Figure 1 |
| 5 | `rivm_check.py` | processed dataset | `results/rq1/rivm_check_tenure.csv` |
| 6 | `chs_crosscheck.py` | processed dataset, `data/raw/nyc/chs/` | `results/rq1/chs/` |
| 7 | `ggd_amsterdam_crosscheck.py` | processed dataset, BBGA files | `results/rq1/ggd_amsterdam/` |
| 8 | `london_robustness.py`, `london_robustness_figure.py` | processed dataset, London raw files | `results/rq1/london_robustness/`, Figure 2 |
| 9 | `rq2_london.py`, `rq2_london_figure.py` | processed dataset | `results/rq2/london/`, Figure 3 |
| 10 | `rq3_concentration.py`, `rq3_figure.py` | processed dataset | `results/rq3/`, Figure 4 |
| 11 | `build_documentation.py` | everything above | `documentation.html` (full methods, all tables, all source code) |
| 12 | `build_final_report.py` | everything above | this notebook and `final_report.html` |

All result files are committed, so this notebook can also be rerun on its own (Kernel → Restart & Run All, from the repository root) without rerunning the models. Random procedures (permutation tests, bootstraps) use fixed seeds.

**Data:** original downloads are in `data/raw/` (by city); the cleaned and combined dataset is `data/processed/housing_health_combined.csv` / `.xlsx`; every column is defined in `data/data_dictionary.csv`; every source is in `data/sources.csv`.
""")

# =========================================================================== appendix B
md(r"""
<a id="appendix-b"></a>
## Appendix B: Re-estimating the headline result in this notebook

To make the central result auditable without running the pipeline, the cell below re-fits the RQ1 raw (M0) and main adjusted (M2) models for poor general health directly from the combined dataset, using the same specification as `scripts/rq1_regressions.py`: the core wave per city, complete cases, variables z-scored within city, population-weighted least squares, HC1 standard errors. It then compares the estimates with the saved results.
""")
code(r"""
import numpy as np
import statsmodels.api as sm

SAMPLES = {"London": 2021, "Amsterdam": 2022, "New York City": 2022}
DEMOG = ["age_65plus_pct", "age_child_pct", "minority_pct", "single_person_hh_pct", "log_pop_density"]
Y, X0 = "poor_health_pct", "social_housing_pct"

a = d[d.include_in_analysis & (d.wave == d.city.map(SAMPLES))].copy()
a["log_income"] = np.log(a.income.where(a.income > 0))
rows = []
for city in SAMPLES:
    cc = a[a.city == city]
    income = [v for v in ["log_income", "low_income_pct"] if cc[v].notna().any()]
    cols = [Y, X0] + DEMOG + income
    s = cc.dropna(subset=cols + ["population", "district_id"])
    z = (s[cols] - s[cols].mean()) / s[cols].std(ddof=0)
    for model, xs in {"M0": [X0], "M2": [X0] + DEMOG + income}.items():
        f = sm.WLS(z[Y], sm.add_constant(z[xs]), weights=s.population).fit(cov_type="HC1")
        rows.append({"city": city, "model": model, "n": len(s), "beta_recomputed": f.params[X0],
                     "ci_low": f.conf_int(0.05).loc[X0, 0], "ci_high": f.conf_int(0.05).loc[X0, 1]})

saved = pd.read_csv(RES / "rq1/rq1_coefficients.csv")
check = pd.DataFrame(rows).merge(
    saved.loc[saved.outcome == Y, ["city", "model", "beta_std"]].rename(columns={"beta_std": "beta_saved"}),
    on=["city", "model"])
check["abs_difference"] = (check.beta_recomputed - check.beta_saved).abs()
display(Markdown("**Table B1. Headline coefficients re-estimated in this notebook vs the saved results "
                 "(poor general health, SD per SD).**"))
display(check.round(4))
assert (check.abs_difference < 1e-3).all(), "Re-estimated coefficients do not match results/rq1/rq1_coefficients.csv"
print("All re-estimated coefficients match the saved results.")
""")


def main() -> None:
    nb = nbformat.v4.new_notebook(cells=cells, metadata={
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"}})
    NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}}).execute()
    nbformat.write(nb, NB)
    exporter = HTMLExporter()
    exporter.exclude_input = True
    exporter.exclude_input_prompt = True
    exporter.exclude_output_prompt = True
    body, _ = exporter.from_notebook_node(nb)
    HTML.write_text(body, encoding="utf-8")
    print(f"wrote {NB.name} and {HTML.name} ({HTML.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
