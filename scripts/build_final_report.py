"""Build the final report notebook from the analysis outputs.

Writes final_report.ipynb (the report text plus code cells that load every
figure and table from results/), runs it, and exports final_report.html
with the code hidden.

The numbers in the text are typed by hand and must be updated if the results
change. Tables and figures are always read from the result files. Appendix B
re-runs the main models inside the notebook and checks them against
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
### Social housing and health in the neighbourhoods of London, Amsterdam and New York City, 2011–2022

**Anay Gokarn**<br>
Human Centered Design & Engineering, University of Washington<br>
HCDE 410: Human-Centered Data Science (final project)<br>
2026

---

**Table of contents**

- [Summary](#abstract)
1. [Introduction](#intro)
2. [Background and related work](#background)
3. [Research questions and hypotheses](#rqs)
4. [Methodology](#methods)
   - 4.1 Study design · 4.2 Data · 4.3 What was measured · 4.4 Preparing the data · 4.5 How each question was analysed · 4.6 Ethical and human-centred choices · 4.7 How the study built on the plan · 4.8 Feedback and how I used it
5. [Findings](#findings)
   - 5.1 RQ1: is social housing linked to health? · 5.2 Do neighbouring areas affect the results? · 5.3 Is the health data itself shaping the results? · 5.4 How solid is the London result? · 5.5 RQ2: change over time · 5.6 RQ3: clustered vs spread-out social housing
6. [Discussion and implications](#discussion)
   - 6.1 The hypotheses · 6.2 What the evidence points to · 6.3 Why these findings matter · 6.4 Limitations · 6.5 Future research
7. [Reflection: human-centred data science in practice](#reflection)
8. [Conclusion](#conclusion)
9. [References](#references)
- [Appendix A: How to reproduce this study](#appendix-a)
- [Appendix B: Re-checking the main result in this notebook](#appendix-b)
- [Appendix C: Technical notes](#appendix-c)
- [Appendix D: Glossary](#appendix-d)

*How to read this notebook.* The text is the report. The code cells load every table and figure from the `results/` folder. The scripts in `scripts/` create those results from the original data in `data/raw/`. Technical details are kept to Appendix C, and Appendix D explains the terms used.
""")

# =========================================================================== summary
md(r"""
<a id="abstract"></a>
## Summary

About 1.1 million homes in London, Amsterdam and New York City are social or public housing. These are homes rented below market price and given to people based on need. Statistics about the health of social-housing neighbourhoods are often used in news stories and policy debates. This study asks what those statistics really show.

I used free, public data on about 7,400 neighbourhoods (counting each neighbourhood once per year of data, 2011–2022) to answer three questions:
1. Do neighbourhoods with more social housing have worse health, once we account for who lives there (age, ethnicity, household type, population density and income)?
2. When the amount of social housing in a neighbourhood changed, did its health change too?
3. Does it matter whether social housing is clustered together or spread out?

**What I found**
- **Before accounting for who lives there:** in all three cities, neighbourhoods with more social housing have worse health on every measure.
- **After accounting for who lives there, the cities differ:**
  - **London:** the link remains. For every 10 extra percentage points of social housing, about 0.4 more people in every 100 report bad or very bad health. This held up under every check I tried.
  - **New York City:** the link mostly disappears. Direct survey data for 42 large areas also show no clear link, so this does not seem to be caused by the estimated health data.
  - **Amsterdam:** the data cannot give a clear answer.
- **The type of health data matters as much as the housing.** In Amsterdam and New York, neighbourhood health numbers are not counted directly. A computer model estimates them, partly from residents' age, income and other traits. When I adjust for those same traits, the link shrinks almost automatically. In Amsterdam, the estimates also made the basic gap between social-housing areas and other areas clearly larger than the survey did; New York pointed the same way, but not clearly.
- **Change over time (London, 2011→2021):** health moved with the share of social housing at the same rate as in the single-year comparison, so fixed features of places (such as buildings or reputation) do not explain the link.
- **Clustering (London):** clustered social housing was not linked to worse health than spread-out social housing.

**What it means.** The evidence is consistent with social housing being linked to worse health mainly because it is given to people who already have greater health needs, though neighbourhood data cannot rule out an effect of the housing on its own tenants. It does not suggest that clustering social housing together makes neighbourhoods less healthy. All results describe **neighbourhoods**, not the individual people who live in them.
""")

# =========================================================================== 1 introduction
md(r"""
<a id="intro"></a>
## 1. Introduction

### 1.1 Why this matters, and to whom
Where people live has a large effect on their health. Affordable, stable and well-kept homes can lower stress. They reduce contact with hazards like damp, mould, pests and overcrowding, and they leave more money for food and healthcare [1–3]. Social housing is the main way cities try to provide this kind of home to people the private market does not serve. In the three cities studied here, it is a big part of everyday life:

| | Social housing in this study's data | Share of all homes |
|---|---|---|
| **London** | about 791,000 households renting from a council or housing association (2021 Census) | about 23% of households |
| **Amsterdam** | about 185,000 homes owned by non-profit housing corporations (*woningcorporaties*, 2022) | about 41% of homes |
| **New York City** | about 146,000 public-housing apartments (federal housing data, 2022) | about 4% of homes |

Important decisions are being made about these homes right now. In London, social homes continue to be sold to tenants (the Right to Buy scheme) or demolished and rebuilt [29]. In New York, public-housing buildings are being moved to private management [17]. In the Netherlands, there is ongoing debate about how many homes housing corporations should keep, and for whom. Health statistics are part of these debates. If a neighbourhood with a lot of social housing has worse health, people read that in very different ways. Some see it as proof that estates are unhealthy and should be torn down or "mixed". Others see it as proof that residents' needs are not being met, or as a judgement about the residents themselves.

The people most affected by how these numbers are read are **tenants**. They carry the stigma of "bad estate" stories, and their homes are at stake when redevelopment is decided. Other groups also need to read the numbers correctly:
- **city planners and housing providers**, who choose between large estates and homes spread across many areas, or between rebuilding and repairing;
- **public-health departments**, who decide where to place services;
- **researchers and the agencies that publish data**, who increasingly use *estimated* neighbourhood health numbers without checking how they behave in studies like this one.

### 1.2 The problem
The basic pattern ("more social housing, worse health") fits several very different explanations:
- social housing might **harm** health, for example through poor repairs or concentrated poverty;
- it might **protect** health, through low rents and secure tenancies;
- or it might simply **house people who already have greater health needs**, because it is given out based on low income, disability and other needs. Researchers call this *selection*. When social housing increasingly goes to the poorest households over time, they call it *residualisation* [7, 8].

Each explanation points to a different policy. Most existing studies look at one country, follow individual people rather than places, and rarely ask whether the *form* of social housing matters (large estates vs homes spread out). We do not yet know whether cities with very different approaches to social housing show different health patterns.

### 1.3 What this study does
This study compares three cities with very different approaches:
- **Amsterdam:** a very large non-profit sector, mixed into ordinary, dense neighbourhoods built around cycling.
- **New York City:** public housing grouped into large, ageing developments.
- **London:** council and housing-association homes, from post-war estates to recent schemes that mix social and private homes.

Within each city, I measure how much of the health gap remains once differences in *who lives there* are accounted for. I also test whether the answer depends on how neighbourhood health is measured. The study looks at **neighbourhoods, not individual people**, and it describes patterns rather than proving cause and effect. It cannot say what living in social housing does to a person's health. Making this clear, and not letting the numbers claim more than they can, is one of the main human-centred goals of this work.
""")

# =========================================================================== 2 background
md(r"""
<a id="background"></a>
## 2. Background and Related Work

### 2.1 How housing affects health
Housing affects health in several ways [1, 3]:
- **physical conditions:** damp, pests, overcrowding;
- **affordability:** how much money is left after rent;
- **stability:** the risk of eviction and how secure a tenancy is;
- **the neighbourhood:** safety, services, and how easy it is to walk around.

Krieger and Higgins argue that housing is a core public-health issue [1]. Reviews of many studies find that improving the homes of people in poor housing tends to improve their health, especially mental and breathing-related health. However, the evidence is often weak [2, 3].

**How this shaped my study.** For social housing, these effects can pull in opposite directions. Low rents and secure tenancies should help health. Poor building conditions and concentrated poverty could hurt it. The overall result could be close to zero, and it could differ between cities. That is why my third question asks about the *type* of social housing instead of treating all social housing as the same.

### 2.2 What we know about public and social housing
- **United States.** Fenelon and colleagues compared current public-housing residents with people who would move into public housing within the next two years. The current residents were *less* likely to report poor health or serious psychological distress [4]. On the other hand, children in New York's public housing have the highest asthma rates of any housing type in the city [5].
- **Moving to Opportunity.** In this US experiment, families in public housing were randomly offered vouchers to move to lower-poverty neighbourhoods. Those who were offered vouchers later had lower rates of severe obesity and diabetes [6]. This suggests that the neighbourhood around public housing matters, not just the home itself.
- **United Kingdom.** Over several decades, social housing in the UK has gone more and more to the lowest-income and most disadvantaged households [7, 8]. That alone would make social-housing areas look less healthy.

**How this shaped my study.** My first proposal had one hypothesis: neighbourhoods with more public housing would be healthier. Reading these studies changed my mind. Because social housing goes to people based on need, I now expected social-housing areas to look less healthy at first, for reasons that say nothing about the housing itself. That led to separate hypotheses for the results *before* and *after* accounting for who lives there (Section 3). It also led to a step-by-step design, adding one group of factors at a time (Section 4.5).

### 2.3 Mixing social and private housing
All three cities aim to mix social and private homes in the same areas, hoping this reduces the harms of concentrated poverty. However, reviews find that the benefits of mixing are unclear and often overstated [9]. Studies from the Netherlands and Sweden find that mixing housing types does not automatically mix people socially or improve life for low-income households [10].

**How this shaped my study.** My third question tests clustering directly with a measurable indicator. I wrote the hypothesis so that the data could prove wrong the idea that the spread-out Amsterdam approach is better.

### 2.4 Walking, cycling and the built environment
People are much more physically active in neighbourhoods that make walking easy [11]. High cycling rates in the Netherlands are linked to safe, connected bike lanes [12]. I planned an optional extra test of whether bike infrastructure changes the link between social housing and physical activity. I did not complete it (Section 4.7).

### 2.5 Measurement choices and pitfalls when studying neighbourhoods
- **Estimated health data.** In New York (by the US Centers for Disease Control and Prevention's PLACES project) and Amsterdam (by RIVM, the Dutch National Institute for Public Health and the Environment), neighbourhood health numbers are estimated by a statistical model from survey data and residents' characteristics. They are not measured directly [13–15, 23]. This can hide a link with housing, or create one.
- **Neighbourhoods are not individuals.** A pattern across neighbourhoods does not tell us about any single person. Assuming it does is called the *ecological fallacy* [18].
- **Results can depend on how areas are drawn.** Larger or differently shaped areas can give different results [19].
- **Neighbouring areas are similar.** Ignoring this makes results look more certain than they are [20, 21].
- **A strength: self-rated health is a good measure.** How people rate their own health strongly predicts how long they live [22]. This supports using it as the main measure, which all three cities have.

**How this shaped my study.** Each pitfall led to a design choice:
- I compare results within each city rather than between cities.
- I describe findings at the neighbourhood level throughout.
- I run extra checks that account for neighbouring areas.
- Most importantly, I compare the estimated health numbers with directly surveyed data (Sections 4.5 and 5.3).

### 2.6 Human-centred data science
This project also draws on human-centred data science. That approach treats data as made by people, about people, for a purpose, and asks analysts to think about how data were produced and who an analysis affects [26]. Two ideas shaped my work most:
- asking *who is counted and who is missing* in a dataset, and how the categories used carry values [27];
- documenting where each dataset comes from and how it was made [28].

Section 7 reflects on how these ideas played out.
""")

# =========================================================================== 3 RQs
md(r"""
<a id="rqs"></a>
## 3. Research Questions and Hypotheses

| | Research question | Where it is answered |
|---|---|---|
| **RQ1** | Within each city, is the share of social housing in a neighbourhood linked to its health, once income, age, ethnicity or migration background, household type and population density are accounted for? How much of the gap do those factors explain? | Sections 5.1–5.4 |
| **RQ2** | Where the share of social housing changed, did health change differently? | London, 2011→2021 (Section 5.5) |
| **RQ3** | Does the link depend on whether social housing is clustered together or spread out? | Section 5.6 |

Before running any analysis, I turned each question into a hypothesis that the data could prove wrong. These were written in the study plan:

| Hypothesis | Prediction | What would prove it wrong |
|---|---|---|
| **"Raw" hypothesis** (RQ1) | In all three cities, neighbourhoods with more social housing have *worse* average health on every measure. This would reflect who social housing is given to, not an effect of the housing. | Any city or measure where more social housing goes with equal or better health. |
| **"Adjusted" hypothesis** (RQ1) | Once income and population make-up are accounted for, the link shrinks to zero or reverses slightly, towards better health. | A link with worse health that remains after adjustment in all three cities. |
| **H2** (RQ2) | Changes in the share of social housing are only weakly linked to changes in health. | A clear, sizeable link between the two changes. |
| **H3** (RQ3) | The link is better for health where social housing is spread out and mixed than where it is clustered, and Amsterdam does best. | No difference, or a worse link where social housing is spread out. |
""")

# =========================================================================== 4 methodology
md(r"""
<a id="methods"></a>
## 4. Methodology

### 4.1 Study design, and why I chose it
The study has three parts, one for each question. Each builds on the last.

1. **Comparing neighbourhoods within each city at one point in time (RQ1).** I compare neighbourhoods *within* each city, not across cities, because each country measures health differently. This also gives hundreds or thousands of neighbourhoods per city instead of just three cities. To compare the *strength* of the link across cities, I put every measure on a common scale (explained in Section 5.1).
2. **Comparing each neighbourhood with itself over time (RQ2).** Comparing the same place in 2011 and 2021 removes the influence of things about a place that do not change, such as its buildings, layout or reputation. These things are hard to measure and could otherwise bias the first part.
3. **Clustered vs spread-out social housing (RQ3).** Testing whether the link differs where social housing is grouped together.

**Why neighbourhood data rather than data on individual people?** Data that link individual people's health and housing exist in some countries. However, they require special access that was not possible for this project, and they carry much greater privacy risks. Neighbourhood totals published by statistics agencies are free, protect privacy, and can be compared across cities. The cost is that the study can only make claims about neighbourhoods, and the report is written to respect that limit (Section 4.6).

**Why add factors one step at a time?** Instead of reporting one final "adjusted" number, I add groups of factors step by step (Models 0 to 3, described in Section 4.3). This *shows* how much of the gap each group explains. It makes the "who gets social housing" explanation visible, and lets readers see how the conclusion depends on each choice.

**Tools:** Python, with the `pandas`, `numpy`, `statsmodels`, PySAL (`libpysal`, `esda`, `spreg`), `shapely` and `matplotlib` packages. Exact versions are listed in `requirements.txt`.

### 4.2 Data
All data are public and contain only neighbourhood totals, never information about individual people. The original files are stored unchanged in `data/raw/`. One script (`scripts/build_dataset.py`) cleans them and combines them into a single table, `data/processed/housing_health_combined.csv` (also available as an Excel file with extra sheets explaining every column, every source and what was excluded). The table has one row for each neighbourhood in each year of data.

| | London | Amsterdam | New York City |
|---|---|---|---|
| **Neighbourhood unit** | MSOA, an official statistical area (about 8,800 residents) | buurt, an official neighbourhood (about 2,400) | census tract (about 3,900) |
| **Years** | 2011, 2021 | 2016, 2022 | 2019, 2022 |
| **Main sources** | UK Census 2011 and 2021 (counts of everyone); official local income estimates from the Office for National Statistics (ONS) | Statistics Netherlands (CBS) neighbourhood figures; RIVM neighbourhood health estimates | CDC PLACES health estimates; US Census American Community Survey; federal public-housing records (HUD) |
| **Direct survey used as a check** | not needed (the Census already counts everyone directly) | Amsterdam health service (GGD) survey, 2022 (22 districts) | NYC Community Health Survey, 2022 (42 neighbourhoods) |

Every dataset is listed in `data/sources.csv` with its web address, licence, download date, and whether it is included in the repository. The README summarises this.
""")

code(r"""
# Setup: every table and figure below is read from the analysis results (see Appendix A).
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
units.columns = ["City", "Year", "Neighbourhoods", "Neighbourhoods used in the analysis", "Residents"]
display(Markdown("**Table 1. Number of neighbourhoods and residents in each city and year.**"))
units
""")

md(r"""
### 4.3 What was measured

Every analysis has the same basic shape. It asks how a **health measure** changes with the **share of social housing**, while accounting for **other factors** that could explain the link. These factors are added step by step.

**Health measures.** All are written so that **a higher number means worse health**. Each is a percentage of adults (in London, of all residents).

| Health measure | London | Amsterdam | New York City |
|---|---|---|---|
| **Poor general health** (main measure) | % who say their health is bad or very bad, from the Census (**counted directly**) | % who do *not* say their health is good or very good (**estimated by a model**) | % who say their health is fair or poor (**estimated by a model**) |
| **Obesity** | not available for small areas | % with a body mass index of 30 or more (the Amsterdam survey check uses overweight, 25 or more) | % obese |
| **Physical inactivity** | not available | % *not* meeting the national exercise guideline | % doing no exercise in their free time |
| **Poor mental health** | not available | % at high risk of anxiety or depression | % with frequent mental distress |

**Share of social housing** (the main thing being studied).

| | London | Amsterdam | New York City |
|---|---|---|---|
| **Definition** | % of households renting from the council or a housing association | % of homes owned by non-profit housing corporations | public-housing apartments as a % of all homes |

**Other factors (confounding variables), added step by step.** These are factors that could affect both how much social housing an area has and its health, and so could make the two look linked when they are not.

| Step | Adds | Factors | Why |
|---|---|---|---|
| **Model 0** | nothing | share of social housing only | Shows the basic, unadjusted link |
| **Model 1** | who lives there, and what kind of place it is | % aged 65+; % children; % from an ethnic minority (each country defines this differently); % living alone; population density (people per square kilometre) | Health differs by age, ethnicity and household type. These groups are also not spread evenly across social housing. |
| **Model 2** (main model) | income | average or typical income, and the % with low income (where available) | Social housing is given out based on need, and low income is strongly linked to poor health. This is the most important factor to account for. |
| **Model 3** | location | compares neighbourhoods only with others in the same borough or district | Removes differences between whole boroughs |

**Extra measures used in specific checks.**

| Check | What was added |
|---|---|
| **Neighbouring areas** (Section 5.2) | Each neighbourhood's 8 closest neighbours |
| **Is the health data shaping the results?** (Section 5.3) | Directly surveyed health data for NYC and Amsterdam; the % of homes that are owner-occupied in Amsterdam; a shorter list of factors for these small samples |
| **How solid is the London result?** (Section 5.4) | Council and housing-association renting measured separately; more detailed age groups; education and type of job; an official measure of income deprivation; a broader health measure (fair, bad or very bad health) |
| **Change over time** (Section 5.5) | The *change* from 2011 to 2021 in every measure. The change in social-housing share is split into two parts: social homes gained or lost, and other households arriving or leaving. |
| **Clustering** (Section 5.6) | The average social-housing share of each neighbourhood's 8 closest neighbours, and whether the neighbourhood sits in a cluster of high-share areas |
| **Collected but not analysed** | NYC housing vouchers and all federally assisted housing; depression; loneliness; cycling to work or school in Amsterdam |

Because definitions differ between countries, I compare how *strong* the link is within each city, never the actual levels across cities. Every column in the dataset is explained in `data/data_dictionary.csv`.

### 4.4 Preparing the data
- **Original data kept unchanged.** Every download is stored exactly as received. All cleaning happens in code, so every change can be checked.
- **Excluded neighbourhoods are marked, not deleted.** I left out neighbourhoods with fewer than 500 residents, no households, or missing housing or health data. They stay in the dataset with a note explaining why. This leaves out 0% of London's residents, about 2.2% of Amsterdam's and 0.2–0.3% of New York's. I report the number of *people* left out, not just the number of areas, to show who each choice excludes.
- **Impossible values.** In 8 cases a percentage was above 100%. One (100.8%) was a rounding issue and was capped at 100%. The other seven (124–568%) were clearly errors in the source data and were set to missing. Each change is recorded in the dataset's `data_quality_note` column.
- **Missing income.** A further 1 Amsterdam neighbourhood and 13 New York tracts have no income figure. They drop out of the RQ1 models, so every model for a city uses exactly the same areas (360 and 2,191 rather than the 361 and 2,204 in Table 1).
- **Changing boundaries** (needed for RQ2):
  - **London:** official lookup tables link the 2011 and 2021 areas (982 matched areas).
  - **Amsterdam:** neighbourhood codes are the same in 2016 and 2022.
  - **New York:** official Census files link the 2010 and 2020 tracts (2,152 matched areas). Tiny overlaps of less than 5% of an area were ignored.

### 4.5 How each question was analysed

**RQ1: is social housing linked to health?**
- **Which data:** the most recent year in each city: London 2021 (1,002 areas), Amsterdam 2022 (360 neighbourhoods), New York 2022 (2,191 tracts).
- **Method:** a regression, a standard statistical method that measures how one thing changes with another while holding other factors constant. Larger neighbourhoods count for more, so that every *resident* counts equally rather than every area. I report the results in two ways: on a common scale that allows comparison between cities (Section 5.1), and in percentage points.
- **Neighbouring areas:** I tested whether nearby neighbourhoods have similar results that the main model misses, and re-ran the analysis with methods that account for this.

**Is the health data itself shaping the results?** I added three checks after seeing the first results (Section 5.3 explains why):
1. **What goes into the Amsterdam estimates?** I read the method behind the RIVM health estimates, and tested whether adding home ownership changes the result.
2. **New York survey check:** I ran the same analysis using directly surveyed health data (the NYC Community Health Survey) and the estimated data, on the same 42 areas.
3. **Amsterdam survey check:** the same comparison using the Amsterdam health service's own survey (22 districts).

**How solid is the London result?** London is the only city where health is counted directly, so I tested its result the hardest. Each check changed one thing:
- how social housing is defined (council vs housing association);
- whether areas are weighted by population, and whether unusual areas are removed;
- adding education, type of job, and an official income-deprivation measure;
- using a broader health measure;
- using whole boroughs instead of small areas;
- using the 2011 Census, from before COVID-19.

**RQ2: change over time (London).** I compared each of 982 London areas in 2011 and 2021. I asked whether areas where the social-housing share changed also saw health change, while accounting for changes in the other factors. The change in share was split into two parts:
- social homes gained or lost;
- the total number of households growing or shrinking.

If both parts have the same link with health, the link behaves like a difference between the people in social homes and the people in other homes. It would then not be tied to the number of social homes or to the buildings themselves. Neighbourhood data cannot tell whether that difference comes from *who is housed* or from the housing's effect on its own tenants.

**RQ3: clustered vs spread-out social housing.** I used standard measures of geographic clustering to find areas where high-share neighbourhoods sit next to each other [20, 24]. In London, I then tested three things [25]:
- whether neighbours' social housing matters once a neighbourhood's own share is known;
- whether the link differs inside clusters;
- whether high-share areas inside and outside clusters differ in health.

**Uncertainty.** I ran many analyses, so I focus on how big each link is, how certain it is, and whether different checks agree. I do not simply count how many results pass a statistical test. Appendix C gives the technical details of every method.

### 4.6 Ethical and human-centred choices
I set out these choices in the study plan, and they shaped the analysis, not just the write-up.
- **Avoiding stigma.** Social-housing communities are often shown in a negative light, and I expected the basic results to look unflattering. So the report always shows results before and after adjustment side by side. It explains patterns through how housing is allocated and funded, not through residents' behaviour. It **does not rank or name "worst" neighbourhoods**: the maps show where social housing is clustered, never which areas have the worst health.
- **Neighbourhoods, not people.** Every finding is written as "neighbourhoods with more social housing…", never "social-housing residents…".
- **Being honest about estimated data.** Tables and figures say which health numbers are estimates. When the first results suggested those estimates might be driving the conclusions, I investigated rather than adding a footnote (Section 5.3).
- **Privacy.** I used only public data that contain neighbourhood totals. No data on individual people were used or created.
- **Respecting data licences.** I checked each source's licence. Two datasets do not have an open licence: the City of Amsterdam's district health figures, and a New York housing dataset that I ended up not using. These are **not shared in the repository**. Instead, a script downloads them from the original publisher. A file built from the Amsterdam data is also left out.
- **Counting people equally.** Larger neighbourhoods count for more, so results represent residents rather than areas of very different sizes.
- **Being open about AI use.** I used an AI assistant (Claude, by Anthropic) throughout this project:
  - to find and read the method documents and data sources, and to identify what goes into each health-estimate model;
  - to write and run the data-preparation and analysis scripts in `scripts/`;
  - to help draft and revise the text of this report and the README files, including rewriting them in plain language, and to review the documents for errors.

  I made the decisions about the questions, the hypotheses, the design and what to claim, and I treated the AI's output as something to check rather than trust. Every claim about how the data are made is cited to its original source. Every number comes from a script that anyone can rerun from the original data (Appendix A), and Appendix B re-checks the main result inside this notebook.
- **Not over-generalising.** Three wealthy Western cities do not represent social housing worldwide, and I say so wherever I generalise.

### 4.7 How the study built on the plan
This report builds directly on my Final Project study plan (`proposal.ipynb`). The research questions and hypotheses did not change. The table compares what I planned with what I did.

| Planned | What happened | Why |
|---|---|---|
| Step-by-step models (0–3) in all three cities | **Done as planned** | – |
| Check for similarity between neighbouring areas | **Done**, in every city | – |
| NYC survey check; check of what goes into the Amsterdam estimates | **Done, plus a third check** (Amsterdam survey) | The first results suggested the estimated health data were driving the findings |
| Amsterdam health data on 2024 boundaries | Used the version on 2022 boundaries | It matches the other Amsterdam data exactly. The 2024 data were missing income for about 70% of neighbourhoods. I also found that these estimates are now made with a machine-learning method [23], not the older method my plan described [15]. |
| NYC public-housing counts from one federal source | Used a different federal source | The planned website blocks automated downloads |
| NYC population data through the Census website's data service | Downloaded the full Census files instead | The data service now requires a personal access key; the full files keep the study reproducible without one |
| Change over time in London, Amsterdam and NYC | **London only** | Amsterdam's estimated health data cannot show real change (Section 5.3). NYC does not have the same public-housing measure in both years. |
| Robustness checks: weighting, unusual areas, council vs housing association, pre-COVID year, larger areas | **Done for London**, including whole boroughs and the 2011 Census | London is the city where adjusted results can be trusted |
| Robustness checks: other NYC housing measures; larger areas in Amsterdam and NYC; other income measures | **Not done** | Once the estimated health data turned out not to support adjusted results, these checks could not change the conclusion. I spent the time on the survey checks instead. |
| Clustering analysis | **Done**, with extra measures | – |
| Optional extra: bike-lane test in Amsterdam | **Not done** | Amsterdam's estimated exercise data cannot test it (Section 5.3). The cycling data are in the dataset for future work. |
| Presentation: one main chart per question, results before and after adjustment shown together, estimated data labelled | **Done** (Figures 1–4) | – |

### 4.8 Feedback and how I used it
I received feedback at two points: a feedback session on my work in progress, and questions after my final presentation. The table shows each piece of feedback and what I did with it.

| Feedback | Where it came from | What I did | Where to find it |
|---|---|---|---|
| **Add an overview of the confounding variables.** A confounding variable is a factor, such as income or age, that affects both how much social housing an area has and its health. It can make the two look linked when they are not. | Feedback session | **Done.** The report now lists every confounding variable in one table, grouped by the step at which it is added (Models 0–3), with the reason each one is included. The README has a short version, and every column is defined in `data/data_dictionary.csv`. | Section 4.3 ("Other factors, added step by step"); README, "What was measured"; Appendix D (glossary) |
| **Explain how to run the study.** | Feedback session | **Done.** The README gives step-by-step instructions: setting up, rerunning only the report (under 1 minute), and rerunning everything from the original data in a fixed order of 12 steps, with how long each step takes. It also explains how to check that the results match. Appendix A of this report repeats the order of the scripts, and Appendix B rechecks the main results inside this notebook. | README, "How to rerun the study"; Appendices A and B |
| **Maybe the higher concentration of social housing in London is what leads to worse health.** | Presentation | **Tested, using the RQ3 analysis.** If concentration were the cause, areas surrounded by other high-share areas, or inside clusters, should have worse health than their own share would predict. They did not. Neighbours' share added nothing (0.04, range [−0.01, 0.10]). Among high-share areas, health inside and outside clusters did not clearly differ. If anything, the link was weaker inside clusters. So there is no evidence that concentration *across neighbouring areas* drives London's result. One part of the idea cannot be tested here: concentration *within* an area (one large estate vs homes scattered through it), because London's areas are bigger than most estates. | Sections 5.6 and 6.4; future research in Section 6.5 |
| **Analyse an additional city, since some results are inconclusive.** | Presentation | **Not done, because of time.** Finding, cleaning and matching the data for one city took a large part of the project. A new city would need the same work, plus its own survey check. I added it to future research. Section 5.3 shows that a new city would only help if it has **directly measured neighbourhood health data**. Amsterdam is inconclusive because its health numbers are model estimates, and another city with estimated data would run into the same problem. | Section 6.5 |
""")

# =========================================================================== 5 findings
md(r"""
<a id="findings"></a>
## 5. Findings

**How to read the numbers.** Each city measures social housing and health differently, so I put every measure on a common scale before comparing cities. On this scale, **0 means no link**, and positive numbers mean more social housing goes with worse health. The scale is measured in *standard deviations*, the typical amount by which neighbourhoods differ from the city average. **A value of 0.5 means** that a neighbourhood one standard deviation above average in social housing has health half a standard deviation worse than a neighbourhood that is average in social housing but otherwise alike. One standard deviation of social housing is about 15 percentage points in London, 26 in Amsterdam and 13 in New York. Roughly, values around 0.1 are small, around 0.3 are moderate, and 0.5 or more are large. Numbers in square brackets, such as [0.48, 0.61], are a **95% range of plausible values** (a confidence interval). If the range does not include 0, the link is unlikely to be due to chance alone.

### 5.1 RQ1: is social housing linked to health?

**Before adjustment (Model 0).** In every city and for every health measure, more social housing goes with worse health. The strength ranges from 0.25 to 0.93, and none of the ranges include zero. The "raw" hypothesis is supported.

**After adjustment, the cities go different ways** (Figure 1, Table 2):
- **London:** the link shrinks by only 22%, to **0.55**. In everyday terms, for every 10 extra percentage points of social housing, about **0.4 more people in every 100** report bad or very bad health.
  - Surprisingly, the link first *grows* when population factors are added (from 0.70 to 0.84). This is mainly because of age. London's social-housing areas have fewer older residents, and older people report worse health, so without accounting for age the link looks smaller than it is.
- **Amsterdam:** the link shrinks by 62%, to **0.35**, for general health, and by 74–95% for the other measures.
- **New York City:** the link shrinks by 93% or more, to **about zero** (0.03).
- **Comparing only within the same borough (Model 3)** changes little in London and New York. The link exists *within* boroughs, not just between them.
""")
code(r"""
display(Image(filename=str(RES / "rq1/fig_rq1_attenuation.png"), width=900))
c = pd.read_csv(RES / "rq1/rq1_coefficients.csv")
c["est"] = [fmt_ci(b, lo, hi) for b, lo, hi in zip(c.beta_std, c.ci_low, c.ci_high)]
t2 = c.pivot_table(index=["city", "outcome_label"], columns="model", values="est", aggfunc="first")
t2["pp"] = c[c.model == "M2"].set_index(["city", "outcome_label"]).pp_per_10pp_social.map(fmt)
t2 = t2.rename(columns={"M0": "Model 0: no adjustment", "M1": "Model 1: + who lives there",
                        "M2": "Model 2: + income (main)", "M3": "Model 3: within the same borough",
                        "pp": "Model 2 in everyday terms: extra % in poor health per +10 points of social housing"})
t2.index.names = ["City", "Health measure"]
t2.columns.name = None
display(Markdown("**Table 2. Strength of the link between social housing and worse health, as factors are added "
                 "(common scale, 0 = no link; 95% range in brackets).**"))
t2
""")
md(r"""
**Figure 1.** How the strength of the link changes as factors are added (M0 = Model 0, through M3 = Model 3), by health measure and city. Hollow markers show the result when neighbouring areas are accounted for (Section 5.2). London's health measure is counted directly; Amsterdam's and New York's are estimated by a model.

### 5.2 Do neighbouring areas affect the results?
- **Neighbouring areas are similar.** In every city, the parts of health the model could not explain were similar in nearby neighbourhoods. When I used methods that account for this, the similarity disappeared.
- **Most results change little** (Table 3). The exceptions are in Amsterdam: the links for inactivity and obesity rise (0.05 → 0.14 and 0.20 → 0.29), and the link for mental health falls slightly (0.21 → 0.18). The order of the cities stays the same: London strongest, then Amsterdam, then New York.
- **New York:** the adjusted link becomes small but clearly above zero (about 0.04–0.06).
""")
code(r"""
sp = pd.read_csv(RES / "rq1/spatial/rq1_spatial_coefficients.csv")
sp = sp[(sp.model == "M2") & (sp.k_neighbours == 8) & sp.estimator.isin(["OLS (unweighted)", "SEM"])]
sp["est"] = [fmt_ci(b, lo, hi) if pd.notna(lo) else f"{b:.2f}" for b, lo, hi in zip(sp.beta_std, sp.ci_low, sp.ci_high)]
sp["outcome"] = sp.outcome.map({"poor_health_pct": "Poor general health", "obesity_pct": "Obesity",
                                "inactivity_pct": "Physical inactivity", "mental_distress_pct": "Poor mental health"})
t3 = sp.pivot_table(index=["city", "outcome"], columns="estimator", values="est", aggfunc="first")
t3 = t3.rename(columns={"OLS (unweighted)": "Standard model", "SEM": "Model that accounts for neighbouring areas"})
t3.index.names = ["City", "Health measure"]
t3.columns.name = None
display(Markdown("**Table 3. Main model (Model 2), with and without accounting for neighbouring areas "
                 "(common scale, 95% range in brackets; areas not weighted by population).**"))
t3
""")

md(r"""
### 5.3 Is the health data itself shaping the results?

**Why I checked.** My study plan already warned that New York's and Amsterdam's health numbers are estimates made by a model, not direct measurements. The first results made this concern concrete:
- Accounting for population and income shrank the link by 93% or more in New York and by 62–95% in Amsterdam. In London, the only city where health is counted directly, it shrank by only 22%.
- The factors I adjusted for explained an unusually large part of the estimated health numbers *on their own*, without social housing: up to 88% of the differences between neighbourhoods in New York and 86–92% in Amsterdam, compared with 66% in London.

Two explanations fit these patterns:
- the cities really are different; or
- the estimated health numbers are partly *built from* the same factors I was adjusting for, so adjusting for them removes the differences almost automatically.

I ran three checks, one after another, to tell these apart.

**Step 1: what goes into the Amsterdam estimates?**
- **The data documentation** said that since 2022, the Dutch public-health institute (RIVM) has produced the neighbourhood figures with a machine-learning method. It pointed to a 2022 research paper for details [23].
- **The research paper** lists all 14 pieces of information the method uses:
  - about each person: age, sex, ethnicity, marital status, education;
  - about each household: type, size, source of income (including disability benefits), **whether the home is owned or rented** (and whether rent is subsidised), income, savings and assets;
  - about the location: the exact position of the home and how built-up the area is.
- **A test.** Because home ownership is one of the inputs, I added the share of owner-occupied homes to my main model for Amsterdam, and compared this with London (`scripts/rivm_check.py`).

**Step 2: is New York's "no link" result caused by the estimates?** CDC's documentation shows that its neighbourhood estimates are built from age, sex, race and ethnicity, education and poverty [13, 14], which raised the same concern. I needed directly surveyed data to compare against:
- **Data.** The NYC Community Health Survey [16] publishes results for 42 neighbourhoods. I found these, with their boundaries, in the city health department's public data repository.
- **Matching areas.** I assigned each census tract to one of the 42 survey neighbourhoods based on its location.
- **Comparison.** I ran the same analysis with the survey data and with the estimated data, on exactly the same 42 areas. I used a resampling method to measure how certain the difference between them is (`scripts/chs_crosscheck.py`).

**Step 3: is there direct survey data for Amsterdam?** I gave myself a time limit. If I found nothing, I would report Amsterdam's adjusted result as describing only population make-up.
- **National survey results** stop at the level of whole cities.
- **City data.** The City of Amsterdam's statistics database (BBGA) publishes its health service's (GGD's) own 2022 survey results for 25 city districts, 22 of which could be used. Its documentation says that only the smaller-area figures are model estimates.
- **Checking that claim.** I compared each district's figure with the average of the model estimates for the neighbourhoods inside it. They differed by 2.7–4.1 percentage points on average, which indicates that the district figures are separate survey results, not the same model estimates.
- **Matching areas.** I assigned neighbourhoods to districts by location. The result matches the city's official district populations to within 2%.
- **Comparison.** I ran the same comparison as in New York on the 22 districts (`scripts/ggd_amsterdam_crosscheck.py`).

**Use of AI.** As with the rest of the project (Section 4.6), an AI assistant helped find the documents and data for these checks and wrote and ran the scripts. Every claim about how the health data are made is cited to its original source [13, 14, 16, 23] so it can be checked, and every result can be reproduced from the scripts named above.

**What this means.** An estimated health number for an Amsterdam or New York neighbourhood contains **no information about the housing beyond who lives there and where**. Adjusting for population and income therefore removes most of its variation by design. The factors I adjusted for explain, on their own, about 92% of the differences in Amsterdam's estimated poor health and 88% in New York's. For London's directly counted measure, the figure is 66%.

Adding the share of owner-occupied homes, the closest thing I could measure to the home-ownership input, removed 17–46% of Amsterdam's remaining link, compared with 10% in London. That fits with home ownership being one of the model's inputs. It cannot remove the link entirely, because other inputs (such as rent subsidies, savings and benefits) are not published for neighbourhoods.

**Results of the survey comparisons** (Table 4), using the same analysis on the same areas:
- **New York (42 areas):** at the scale of 42 large neighbourhoods (about 205,000 residents each), the survey data also show **no clear link after adjustment** (poor health −0.07, range [−0.34, +0.20]). So New York's "no link" result does not seem to be an artefact of the estimated data. Because these areas are so much larger than census tracts, this number cannot be compared directly with London's.
- **Amsterdam (22 districts):** the **basic link holds** in the survey data (+0.56 to +0.69; the obesity row here uses *overweight including obesity*, since that is what the district survey publishes). However, the adjusted results (−0.38 to +0.06) are too uncertain to interpret, with ranges about ±0.7 wide. **Amsterdam's adjusted result is therefore inconclusive.**
- **In Amsterdam, the estimated data made the basic gap clearly larger** than the survey data did for poor health (0.85 vs 0.61; difference −0.24, range [−0.52, −0.04]) and overweight (difference −0.14, range [−0.33, −0.01]). **New York pointed the same way** (poor health 0.36 vs 0.19), but its differences were within the range of chance. A likely reason is that the models estimate health from the same characteristics that determine who gets social housing.
""")
code(r"""
rows = []
chs = pd.read_csv(RES / "rq1/chs/chs_vs_places_coefficients.csv")
ggd = pd.read_csv(RES / "rq1/ggd_amsterdam/ggd_vs_rivm_coefficients.csv")
spec_label = {"M0": "No adjustment", "M2-lite": "Adjusted (income, poverty, age 65+, minority)"}
for city, df, direct, model, n in [("New York (42 areas)", chs[chs.spec.isin(["M0", "M2-lite"])], "CHS (direct survey)", "PLACES (model-based)", 42),
                                   ("Amsterdam (22 districts)", ggd, "GGD (direct survey)", "RIVM (model-based)", 22)]:
    for (o, s), g in df.groupby(["outcome", "spec"], sort=False):
        g = g.set_index("source")
        diff = [i for i in g.index if i.startswith("Difference")][0]
        rows.append({"City": city, "Health measure": o, "Adjustment": spec_label.get(s, s),
                     "Survey data": fmt_ci(*g.loc[direct, ["beta_std", "ci_low", "ci_high"]]),
                     "Model estimates": fmt_ci(*g.loc[model, ["beta_std", "ci_low", "ci_high"]]),
                     "Difference (survey − estimates)": fmt_ci(*g.loc[diff, ["beta_std", "ci_low", "ci_high"]])})
display(Markdown("**Table 4. Strength of the link using directly surveyed vs model-estimated health data, on the same areas "
                 "(common scale, 95% range in brackets).**"))
display(pd.DataFrame(rows))
display(Markdown("*Notes.* New York: \"Poor mental health\\*\" compares depression in the survey with frequent mental distress "
                 "in the estimates, so only the general pattern is comparable. Amsterdam: \"BMI ≥ 25\" means overweight "
                 "including obesity (body mass index 25 or more); \"K10\" is a standard 10-question scale for anxiety and depression."))
""")

md(r"""
### 5.4 How solid is the London result?

London gives the strongest evidence: health is counted directly, and the link remains after adjustment. **It held up under every check** (Figure 2), and no range included zero.
- **Little change:** weighting, removing unusual areas, more detailed age groups and comparing within boroughs all left the result at 0.53–0.57.
- **Whole boroughs** gave 0.78 [0.28, 1.28]: still a clear link, but uncertain because there are only 33 boroughs.
- **Not caused by COVID-19:** the 2011 Census, from long before the pandemic, gives 0.43. The result also holds for a broader measure ("fair, bad or very bad health"), at 0.39. That measure is closer to how the other cities define poor health.
- **Council vs housing-association homes** look similar: +0.36 vs +0.31 extra people per 100 in poor health for every 10 extra percentage points.
- **Some of the link is explained by education and jobs:**
  - Adding education and type of job reduces it by 16% (to 0.46). These are not health measures, though work status (for example, long-term unemployment) can partly reflect long-term illness.
  - Adding an official income-deprivation measure reduces it by 60% (to 0.22). However, this goes too far. That measure counts people receiving benefits, including a disability benefit, so it partly measures poor health itself. It also moves very closely with social housing (a correlation of 0.86). It is best read as a cautious lower limit.

**Best estimate:** about 0.45–0.55 on the common scale. That is roughly 0.35–0.45 more people per 100 in bad or very bad health for every 10 extra percentage points of social renting. For comparison, in a typical London area about 4 in 100 people report bad or very bad health.
""")
code(r"""
display(Image(filename=str(RES / "rq1/london_robustness/fig_london_robustness.png"), width=760))
""")
md(r"""
**Figure 2.** Strength of London's link under each check (common scale). The full table is in `results/rq1/london_robustness/london_robustness.csv`.

### 5.5 RQ2: change over time (London, 2011→2021)

**What changed.** London's share of social renting fell slightly, from 24.1% to 23.1%, while the number of social-renting households stayed at about 790,000. Changes in individual areas were modest: 81 areas lost more than 5 percentage points and 7 gained that much.

**Results** (Figure 3, Table 5):
- **Size.** Where the social-renting share fell, the share of people in poor health fell slightly more. After accounting for changes in population and income, each 1-point change in social renting went with a **0.039-point** change in poor health (range [0.021, 0.056]). This is small in everyday terms, typically around 0.1 percentage points, but clearly not zero.
- **The same as the single-year comparison.** That is 0.39 points per 10 points of social renting, compared with 0.42 in 2021 and 0.36 in 2011. So **the London link is not explained by fixed features of places**, such as their buildings or reputation.
- **Both ways a share can change give the same result.** Losing social homes (0.039) and gaining other households (0.038) are linked to health equally. So the link follows the *share* of social renters in an area, not the number of social homes. It behaves like a difference in health between the people in social homes and everyone else. Neighbourhood data cannot tell whether that difference comes from who is given social housing or from the housing's effect on its tenants (Section 6.4).
- **The result holds** when accounting for borough-wide trends, 2011 starting levels, weighting, and neighbouring areas (0.039 to 0.055).
""")
code(r"""
display(Image(filename=str(RES / "rq2/london/fig_rq2_london.png"), width=900))
r2 = pd.read_csv(RES / "rq2/london/rq2_london_coefficients.csv")
r2_labels = {
    ("FD0", "d_share"): "No adjustment",
    ("FD1", "d_share"): "+ changes in who lives there",
    ("FD2 (main)", "d_share"): "+ change in income (main result)",
    ("FD3 (+ borough trends)", "d_share"): "Main + borough-wide trends",
    ("FD2 + 2011 levels", "d_share"): "Main + 2011 starting levels",
    ("FD2, decomposed", "d_stock"): "Main, split: social homes gained or lost",
    ("FD2, decomposed", "d_dilution"): "Main, split: other households arriving or leaving",
    ("FD3, decomposed", "d_stock"): "Main + borough trends, split: social homes gained or lost",
    ("FD3, decomposed", "d_dilution"): "Main + borough trends, split: other households arriving or leaving",
    ("FD2, OLS (unweighted)", "d_share"): "Main, areas not weighted by population",
    ("FD2, SEM (unweighted)", "d_share"): "Main, accounting for neighbouring areas (not weighted)",
}
t5 = pd.DataFrame({
    "Model": [r2_labels.get((m, v), f"{m} / {v}") for m, v in zip(r2.model, r2.variable)],
    "Areas": r2.n,
    "Change in % poor health per +1 point change in social renting [95% range]":
        [fmt_ci(b, lo, hi, 3) for b, lo, hi in zip(r2.beta_pp_per_pp, r2.ci_low, r2.ci_high)]})
display(Markdown("**Table 5. Change over time in London, 2011→2021: how much poor health changed for each "
                 "1-point change in the share of social renting.**"))
t5
""")
md(r"""
**Figure 3.** Change in the share of social renting vs change in % bad or very bad health, for 982 London areas. Left: before adjustment. Right: after removing the effect of changes in population and income. The slope of the line on the right is the main result in Table 5.

### 5.6 RQ3: clustered vs spread-out social housing

**How clustered is social housing in each city?** (Figure 4, Table 6)
- **Amsterdam's social housing is the least clustered:** 22% of it sits in clusters of high-share neighbourhoods.
- **New York's public housing is the most clustered:** 44% of it sits in clusters, and it is very unevenly spread across the city (unevenness score 0.92 out of 1).
- **London** is in between.

This matches the three cities' approaches described in Section 1.3. New York's *clustering score* in Table 6 is the lowest only because most tracts have no public housing at all; where public housing exists, it is tightly clustered (44% in clusters). Amsterdam's higher unevenness score than London's is likely partly because its neighbourhoods are smaller, since this score rises automatically for smaller areas.

**Does clustering change the link with health? (London)** I found no evidence that clustered social housing goes with *worse* health:
- Once an area's own share of social housing is known, its neighbours' share adds nothing (0.04, range [−0.01, 0.10]).
- Among areas with a lot of social housing, health inside and outside clusters did not clearly differ after adjustment (−0.03, range [−0.29, +0.23]).
- If anything, the link with an area's own share was *weaker* where its neighbours also had a lot of social housing (−0.12, range [−0.17, −0.07]), and weaker inside clusters (−0.31, range [−0.46, −0.15]). This may reflect the link levelling off at very high shares: when I allowed for that in the first model, the −0.12 shrank to −0.08 (range [−0.17, +0.01]). I did not run the same check on the cluster model, so read these as "no sign that clustering is harmful", not as "clustering protects health".

In Table 7, the rows marked "×" show whether the link with an area's own share changes with its neighbours' share, with being in a cluster, or with its own share (levelling off). A negative number means the link is weaker there.

**Other cities.** New York shows no consistent pattern in its estimated health data. Amsterdam's estimated data cannot test the health side.
""")
code(r"""
display(Image(filename=str(RES / "rq3/fig_rq3_concentration_maps.png"), width=950))
dsc = pd.read_csv(RES / "rq3/rq3_concentration_by_city.csv")
t6 = dsc[["city", "units", "global_morans_i", "pct_social_stock_in_high_high", "high_high_units", "high_low_units",
          "dissimilarity_index", "median_share_where_any"]].round(2)
t6.columns = ["City", "Neighbourhoods", "Clustering score (0 = random, 1 = fully clustered)",
              "% of social housing in clusters", "Neighbourhoods in clusters",
              "High-share neighbourhoods surrounded by low-share ones", "Unevenness score (0 = even, 1 = fully separate)",
              "Typical share where there is any social housing (%)"]
display(Markdown("**Table 6. How clustered social housing is in each city.**"))
display(t6)
r3 = pd.read_csv(RES / "rq3/rq3_coefficients.csv")
r3 = r3[r3.city == "London"].copy()
model_label = {"M2 (reference)": "Main model (for comparison)",
               "SLX": "Adds neighbours' share",
               "SLX + own share squared": "Adds neighbours' share + allows levelling off",
               "LISA interaction": "Adds 'in a cluster'",
               "High-share subgroup (share >= 32.1%): concentrated vs dispersed": "Only areas with 32.1%+ social housing",
               "SLX, spatial error (unweighted)": "Adds neighbours' share, accounting for neighbouring areas (not weighted)"}
term_label = {"social_housing_pct": "Own share of social housing",
              "nbr_share": "Neighbours' share of social housing",
              "social_housing_pct x nbr_share": "Own share × neighbours' share",
              "social_housing_pct x social_housing_pct": "Own share × own share (levelling off)",
              "concentrated": "In a cluster",
              "social_housing_pct x concentrated": "Own share × in a cluster"}
t7 = pd.DataFrame({"Model": r3.model.map(model_label).fillna(r3.model),
                   "Factor": r3.term.map(term_label).fillna(r3.term),
                   "Areas": r3.n,
                   "Strength [95% range]": [fmt_ci(b, lo, hi) for b, lo, hi in zip(r3.beta, r3.ci_low, r3.ci_high)]})
display(Markdown("**Table 7. London: does clustering change the link? (% bad or very bad health; common scale; "
                 "all models include the main model's factors).**"))
t7
""")
md(r"""
**Figure 4.** Where social housing clusters in each city. Orange: clusters of neighbourhoods with a lot of social housing. Blue: neighbourhoods with a lot of social housing surrounded by neighbourhoods with little. The maps show where social housing is, not where health is worse. I deliberately did not rank neighbourhoods by health (Section 4.6).
""")

# =========================================================================== 6 discussion
md(r"""
<a id="discussion"></a>
## 6. Discussion and Implications

### 6.1 The hypotheses

| Hypothesis | Result | Why |
|---|---|---|
| **"Raw":** more social housing goes with worse health, in every city and measure | **Supported** | All 9 city-and-measure results show worse health (0.25–0.93). The Amsterdam district survey confirms this. The New York survey points the same way for three of four measures, but its ranges include zero. |
| **"Adjusted":** the link shrinks to zero or reverses slightly | **Mixed: the cities test it unequally** | **New York:** no link, supported by survey data for 42 large areas. **London:** a link with worse health remains (about 0.5) and survives every check, so London clearly contradicts the hypothesis. **Amsterdam:** inconclusive. The hypothesis survives only because the test I set in the plan required a remaining link in *all three* cities; in hindsight, that was a weak test. |
| **H2:** changes are only weakly linked | **Partly supported** | In London the link is small in everyday terms but clearly not zero, and the same size as in the single-year comparison |
| **H3:** spread-out social housing does better than clustered; Amsterdam does best | **Not supported in London; could not be tested elsewhere** | No extra health penalty for clustering in London. Amsterdam is the most spread out, but its data cannot test the health side. |

### 6.2 What the evidence points to
London has the best data, and its three results all point the same way:
1. The link **remains after adjustment**, but education and job type explain part of it.
2. It is **the same size when each area is compared with itself over time**. So fixed features of places, like estate design or reputation, do not explain it.
3. It depends on an area's **own** share of social housing, **not its neighbours'**. This argues against the idea that concentrated poverty around social housing harms health, at least at this scale.

**Losing social homes and gaining other households change health equally.** This shows the link follows the share of social renters in an area, but on its own it cannot say *why* social renters' health differs. Together with the three points above, the pattern is consistent with the explanation that social housing **is given to people with greater needs**, which best fits what is known about how social housing is allocated [7, 8]. In the UK, for example, people with disabilities get priority. So areas with more social housing are home to more people in poor health. An effect of the housing on its own tenants cannot be ruled out with neighbourhood data (Section 6.4).

**Why New York differs from London.** Several things could explain why New York shows almost no link after adjustment:
- public housing is a much smaller share of homes in New York;
- it is grouped into a few large developments, which the population factors may capture well;
- who gets public housing, and how long people stay, may differ.

These data cannot tell these explanations apart.

**What the evidence does not show.** It does not show that social housing harms *or* protects health. Studies like Fenelon and colleagues' [4], which found that residents are healthier than similar people about to move in, fit with these results. They answer a question about individual people that this study cannot.

### 6.3 Why these findings matter
**For tenants and public debate.** The basic statistic, that neighbourhoods with more social housing are less healthy, is real. On this evidence, though, it describes *who social housing serves*, not what it does to them. Presenting it without that context can strengthen the stigma of "unhealthy estates". It can also be used to justify demolition or sell-offs that would not improve anyone's health. This study gives a careful, sourced basis for questioning that reading.

**For planners and public-health departments** (keeping in mind that this is neighbourhood data):
- **Social-housing areas need health services.** These neighbourhoods have more residents in poor health, whatever the cause. That is a reason to put care and prevention there, not a reason to treat the housing as the problem.
- **Mixing housing types alone is unlikely to change neighbourhood health.** In London, clustering was not linked to worse health, and changes in the share of social housing mainly moved people around rather than changing health. Policies that "dilute" social housing may improve an area's statistics without improving the health of the people who lived there.

**For researchers and data publishers.** Estimated neighbourhood health numbers, like RIVM's in the Netherlands and CDC PLACES in the US, are now the standard data in many countries. This study shows two problems with using them to study housing:
- **They cannot answer questions about adjusted links.** After adjustment, the results mostly repeat the model's own inputs, because the factors being adjusted for are largely what the model was built from.
- **They can make the basic gap between social-housing areas and other areas look bigger** than direct surveys do. This was clear in Amsterdam for two of four measures; New York pointed the same way, but not clearly.

Studies that compare housing and health across cities should say what kind of health data each city provides. Where possible, they should check estimated data against direct surveys, even surveys that cover only large areas. Publishers of these estimates could help by listing the inputs each release uses, along with a warning about studies that adjust for those inputs.

<a id="limitations"></a>
### 6.4 Limitations
**What the design can and cannot show.**
- **Neighbourhoods, not people.** All results describe patterns across neighbourhoods [18]. None measures what living in social housing does to a person.
- **Cause and effect can run both ways.** Because social housing is given out based on need, poor health can *lead to* an area having more social housing. Adjusting for other factors and comparing areas over time reduce this problem but cannot remove it. Even my main explanation depends on comparisons the data cannot make, such as how the same households would fare in insecure private renting, overcrowding or homelessness. It is a likely explanation, not a proven one.

**How things were measured.**
- Amsterdam's and New York's neighbourhood health numbers are estimates. For them, adjusted results describe only population make-up.
- The survey checks cover only a few areas (42 and 22), so their results are uncertain.
- In London, obesity, exercise and mental-health data are not available for small areas, so London answers RQ1 for general health only.
- London's main income measure is itself an estimate. Stronger measures either reduce the link a little (education, jobs) or go too far (the income-deprivation measure).
- **Housing conditions are not measured.** Damp, mould and repair backlogs are probably the most direct way housing affects health. No city measures them consistently, so very different homes are reduced to a single "share".

**Area size, definitions and timing.**
- London's areas are larger than many estates, so clustering at the scale of a single estate cannot be seen. Area sizes also differ between cities [19].
- Social renting in London, housing-corporation homes in Amsterdam and public housing in New York are different things. Income and minority measures also differ.
- London's 2021 Census and the 2022 Dutch and US surveys took place during or soon after COVID-19. London's 2011 result (0.43) suggests this does not drive the main finding.
- The change-over-time question covers London only.

**Who and what the data leave out.**
- **Tenants' own views are missing.** There is no data on how residents experience their homes, or what they value, such as security, affordability or belonging.
- **Several groups are under-counted or missing:**
  - people without a stable home;
  - people living in care homes and other institutions, whom the Amsterdam and New York estimates leave out by design;
  - people that phone and online health surveys struggle to reach;
  - residents of the smallest neighbourhoods, which the analysis excludes;
  - children, outside London;
  - and, most importantly, **people who need social housing but are still waiting for it**.
- **The measures carry particular values.** Health is defined by a short list of problems chosen by government agencies: poor self-rated health, obesity based on body mass index, inactivity and distress. People are sorted into official ethnic and migration categories, including a Dutch "non-Western" label that Statistics Netherlands has since stopped using.
- **Three wealthy, Western cities with good data** do not represent most of the world's social housing, or places without open data.

Because the measures capture problems rather than benefits, the results should be read as evidence about who is housed where and how agencies measure health. They are not a verdict on social housing or the communities that live in it.

### 6.5 Future research
- **Data on individual people over time.** Linked records, such as the Office for National Statistics (ONS) Longitudinal Study in England or Statistics Netherlands' secure data, are available to approved researchers. They could follow people before and after they move into social housing, and separate "who gets social housing" from any effect of the housing itself.
- **Housing conditions.** Adding data on damp, mould, repairs and building age would test the link this study cannot see. Possible sources include the New York City Housing Authority's (NYCHA's) building condition assessments and the English Housing Survey.
- **Smaller areas.** Data at the scale of single estates or developments would show whether clustering matters at a scale this study could not see.
- **Better direct health data.** Survey results for more and smaller areas would help Amsterdam and New York answer the adjusted question. So would estimates built *without* housing and related factors as inputs.
- **Policy changes as natural experiments.** New York's transfers of public housing to private management, and London's estate redevelopments, happen at known dates. They could support stronger before-and-after studies.
- **Tenants as partners.** Interviews and research done *with* tenants and tenant organisations could define what "health" and "good housing" mean to the people affected, and test whether official measures capture it.
- **Another city.** As suggested after my presentation (Section 4.8), adding a city would test whether London's pattern is unusual. To help with the inconclusive results, it should be a city that publishes **directly measured** health data for small areas (for example, from a census or a large local survey), not model estimates.
- **Remaining planned analyses:** the bike-lane test, other New York housing measures, and checks with larger areas.
""")

# =========================================================================== 7 reflection
md(r"""
<a id="reflection"></a>
## 7. Reflection: Human-Centred Data Science in Practice

Human-centred data science asks analysts to remember that data are produced by people, about people, and that analyses affect people [26]. Looking back, these ideas shaped every stage of this project. Sometimes they were deliberate choices; sometimes they were course corrections.

**Choosing the question.** I started, in my first proposal, with a hopeful hypothesis: neighbourhoods with more public housing would be healthier. Reading about how social housing has come to serve the poorest households [7, 8] made me realise that a simple comparison would mostly measure *who social housing is for*. Reporting it carelessly could feed the "unhealthy estates" story that tenants already face. So I split the hypothesis into "raw" and "adjusted" versions. I designed the step-by-step models to make this visible, and I wrote down in advance what would prove each hypothesis wrong. Classmates pointed out that US data would be hard to find and that comparing cities needs care. That pushed me towards New York's richer data and towards comparing neighbourhoods within each city rather than ranking cities. Later feedback (Section 4.8) shaped the project too. A feedback session asked for a clear overview of the confounding variables and of how to rerun the study, which made the work easier for others to check. A question after my presentation, whether concentration itself causes worse health, was one the RQ3 analysis could answer directly.

**Understanding where the data came from.** The most important finding of the project came from asking how the data were made. New York's "no link" result looked clean, and I could have reported it and moved on. But my plan had flagged that the American and Dutch health numbers are model estimates. The first results also looked suspicious: the population and income factors alone explained up to 92% of the differences in "health" between neighbourhoods. Reading the method documents showed that the Dutch model uses home ownership itself as an input [23], and the American model uses the same population factors I was adjusting for [13, 14]. Treating datasets as things with a history, rather than as neutral measurements [28], changed what I could claim. Amsterdam's adjusted result became "inconclusive" instead of a finding. New York's result was accepted only once a direct survey pointed the same way.

**Who is counted and who is missing.** Thinking about who is absent from the data [27] changed both the methods and the write-up:
- I marked excluded areas instead of deleting them, and reported the share of *people* excluded, not just the number of areas.
- I weighted areas by population so that each resident counts equally.
- In the limitations (Section 6.4), I named who the data cannot see: people waiting for social housing, people without a stable home, people in institutions, and tenants' own views of their homes.

That list is the clearest statement of what this study cannot say. It is why the conclusion is about how housing is allocated and how health is measured, not a verdict on social housing.

**Avoiding harm to the people described.** Several decisions were made specifically to avoid stigmatising social-housing communities:
- results before and after adjustment are always shown together;
- findings describe neighbourhoods, never residents;
- patterns are explained through how housing is allocated, not through people's behaviour;
- the maps show where social housing is, never which neighbourhoods are "worst".

I also chose not to build neighbourhood health rankings at all, even though the data would have allowed it, because a ranking is easy to take out of context.

**Respecting data owners and terms of use.** All the data are public, but "public" does not always mean "free to share". I checked each source's licence. The City of Amsterdam's district health figures have no stated licence, so the repository does not include them, or a file built from them. Instead, it includes a script that downloads them from the city. The same applies to a New York dataset under restrictive terms that I ended up not using.

**Openness and accountability.** The project is built so that someone else can check every step:
- the original files are kept unchanged;
- every cleaning change is recorded in the data itself;
- software versions are fixed;
- every table and figure in this report is regenerated from code.

Where the work departed from the plan, Section 4.7 says so and explains why, including analyses I planned but did not do.

I used an AI assistant throughout the project, for research, code and writing (Section 4.6 lists exactly what for). I treated its output as something to check, not something to trust. Claims about how the health data are made are cited to original sources, the results come from scripts anyone can rerun, and Appendix B re-checks the main result inside this notebook. I also had a separate AI review pass check the documents against the results files, which caught several numbers and claims I then corrected.

**What I would do differently.** The biggest gap is that the people this study is about had no voice in it. Every measure came from a government agency's idea of health and housing. If I continued this work, I would start by talking with tenant organisations about what they would want such a study to show and how it might be used, before choosing measures. I would also check how the health data were made *before* running the main analysis rather than after. That would have saved time and focused the design earlier.
""")

# =========================================================================== 8 conclusion
md(r"""
<a id="conclusion"></a>
## 8. Conclusion

This study asked three questions about London, Amsterdam and New York City:
- **RQ1:** do neighbourhoods with more social housing have worse health, once their residents' characteristics are accounted for?
- **RQ2:** did health change where social housing changed?
- **RQ3:** does clustered social housing differ from spread-out social housing?

**What I found:**
- **RQ1.** Before adjustment, neighbourhoods with more social housing have worse health in every city and on every measure: **the "raw" hypothesis is supported**. After adjustment, the answer depends on the city, and just as much on how health is measured. **The "adjusted" hypothesis is contradicted in London, supported in New York and inconclusive in Amsterdam:**
  - in **London**, where health is counted directly, the link remains (about 0.5 on the common scale) through every check;
  - in **New York**, the link is about zero, and survey data for 42 large areas also show no clear link;
  - in **Amsterdam**, the estimated health data cannot answer the question, and the survey data cover too few areas to.
- **RQ2. H2 is partly supported.** In London, health changed along with the share of social housing. The link was small in everyday terms but not zero, and the same size as in the single-year comparison, so fixed features of places do not explain it.
- **RQ3. H3 is not supported in London.** Clustering brought no extra health penalty. Amsterdam's social housing is the most spread out, but its data cannot show whether that helps.

Taken together, the evidence is most consistent with social housing **being home to people with greater health needs**, though neighbourhood data cannot rule out some effect of the housing itself. The evidence does not support the idea that clustering social housing makes neighbourhoods less healthy.

**What this study shows about human-centred data science.** The same neighbourhood statistic can either stigmatise a community or direct help towards it, depending on how carefully it is read. Three lessons stand out:
1. **Ask how the data were made.** Here, the standard neighbourhood health data in two of the three cities turned out to be partly built from the very factors being adjusted for. This nearly led to a confident but unsupported conclusion.
2. **Say what the data cannot see.** People waiting for housing, the condition of the homes, and tenants' own experiences are all missing from these datasets. That limits what any conclusion can claim.
3. **Design the analysis around the people it describes.** Choices about wording, maps, rankings and data sharing are not just presentation details. They are part of whether an analysis helps or harms.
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

29. Ministry of Housing, Communities and Local Government. *Social housing sales and demolitions 2023-24: England* (accredited official statistics). https://www.gov.uk/government/statistics/social-housing-sales-and-demolitions-2023-24-england

**Data sources** (all downloaded 28 November 2026; full file lists, licences and whether each is included in the repository are in `data/sources.csv`)

- D1. Office for National Statistics. *Census 2021* tables TS054 (tenure), TS037 (general health), TS007a (age), TS021 (ethnic group), TS003 (household composition), TS006 (population density), TS067 (qualifications), TS062 (NS-SeC), MSOA level. Via Nomis. https://www.nomisweb.co.uk/sources/census_2021_bulk (Open Government Licence v3.0)
- D2. Office for National Statistics. *Census 2011* tables KS402EW, KS301EW, KS102EW, KS201EW, KS105EW, QS102EW, London MSOAs. Via the Nomis API. https://www.nomisweb.co.uk/ (OGL v3.0)
- D3. Office for National Statistics. *Income estimates for small areas, England and Wales* (financial year ending 2023, and 2011/12). https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/earningsandworkinghours/datasets/smallareaincomeestimatesformiddlelayersuperoutputareasenglandandwales (OGL v3.0)
- D4. Office for National Statistics. MSOA 2011→2021 and MSOA→local authority lookups; MSOA 2021 boundary centroids. Open Geography Portal. https://geoportal.statistics.gov.uk/ (OGL v3.0)
- D5. Ministry of Housing, Communities and Local Government. *English Indices of Deprivation 2019*, File 7. https://www.gov.uk/government/statistics/english-indices-of-deprivation-2019 (OGL v3.0)
- D6. Statistics Netherlands (CBS). *Kerncijfers wijken en buurten* 2016 (83487NED) and 2022 (85318NED). https://opendata.cbs.nl/ (CC BY 4.0)
- D7. RIVM, GGDs and CBS. *Gezondheid per wijk en buurt 2012–2022* (50120NED). https://dataderden.cbs.nl/ODataApi/OData/50120NED (CC BY 4.0)
- D8. CBS / PDOK. *Wijk- en buurtkaart 2022*. https://service.pdok.nl/cbs/wijkenbuurten/2022/wfs/v1_0 (CC BY 4.0)
- D9. City of Amsterdam, Onderzoek en Statistiek. *Basisbestand Gebieden Amsterdam (BBGA)*, GGD Amsterdam Gezondheidsmonitor 2022 indicators. https://api.data.amsterdam.nl/v1/bbga/ (no licence stated; not redistributed)
- D10. City of Amsterdam. *GGW-gebieden* boundaries (2022). https://api.data.amsterdam.nl/v1/gebieden/ggwgebieden/ (CC0 1.0)
- D11. Centers for Disease Control and Prevention. *PLACES: Local Data for Better Health*, census tract data, 2024 and 2021 releases. https://data.cdc.gov/ (public domain)
- D12. US Census Bureau. *American Community Survey 5-year estimates*, 2018–2022 and 2015–2019; 2020→2010 tract relationship file; Gazetteer files. https://www2.census.gov/ (public domain)
- D13. US Department of Housing and Urban Development (HUD). *Public Housing Buildings*; *Housing Choice Vouchers by Tract*; *Picture of Subsidized Households* (2020). HUD eGIS. https://hudgis-hud.opendata.arcgis.com/ (public domain)
- D14. NYC Department of Health and Mental Hygiene. *Environment & Health Data Portal* data, including Community Health Survey indicators and UHF42 boundaries. https://github.com/nychealth/EHDP-data (Apache-2.0)
- D15. New York City Housing Authority. *NYCHA Development Data Book* (January 2025). NYC Open Data. https://data.cityofnewyork.us/ (NYC Open Data terms; not redistributed; collected but not used)
""")

# =========================================================================== appendix A
md(r"""
<a id="appendix-a"></a>
## Appendix A: How to reproduce this study

The README in the repository has full setup instructions. In short, from the main project folder (Python 3.11 or newer; tested on 3.13.7):

```
pip install -r requirements.txt
python scripts/fetch_excluded_data.py --only bbga   # downloads data that can't be shared in the repository (needed for the Amsterdam survey check)
```

Then run the scripts in this order. Each step uses only the data and the outputs of earlier steps:

| Step | Script | Uses | Creates |
|---|---|---|---|
| 1 | `build_dataset.py` | `data/raw/` | `data/processed/` (combined dataset, column descriptions, area-matching tables) |
| 2 | `rq1_regressions.py` | combined dataset | `results/rq1/` (main RQ1 results) |
| 3 | `rq1_spatial.py` (15–30 min) | combined dataset, area locations | `results/rq1/spatial/` (neighbouring-area checks) |
| 4 | `rq1_figure.py` | steps 2–3 | Figure 1 |
| 5 | `rivm_check.py` | combined dataset | `results/rq1/rivm_check_tenure.csv` |
| 6 | `chs_crosscheck.py` | combined dataset, `data/raw/nyc/chs/` | `results/rq1/chs/` (New York survey check) |
| 7 | `ggd_amsterdam_crosscheck.py` | combined dataset, Amsterdam survey files | `results/rq1/ggd_amsterdam/` (Amsterdam survey check) |
| 8 | `london_robustness.py`, `london_robustness_figure.py` | combined dataset, London raw files | `results/rq1/london_robustness/`, Figure 2 |
| 9 | `rq2_london.py`, `rq2_london_figure.py` | combined dataset | `results/rq2/london/`, Figure 3 |
| 10 | `rq3_concentration.py`, `rq3_figure.py` | combined dataset | `results/rq3/`, Figure 4 |
| 11 | `build_documentation.py` | everything above | `documentation.html` (detailed technical documentation and all code) |
| 12 | `build_final_report.py` | everything above | this notebook and `final_report.html` |

All results are saved in the repository, so you can also rerun just this notebook (in Jupyter: **Restart Kernel and Run All**, from the main project folder) without rerunning the analysis. Steps that involve randomness use a fixed starting value ("seed"), so they give the same results every time.

**Data:** the original downloads are in `data/raw/` (by city). The cleaned, combined dataset is `data/processed/housing_health_combined.csv` (or `.xlsx`). Every column is explained in `data/data_dictionary.csv`, and every source is listed in `data/sources.csv`.
""")

# =========================================================================== appendix B
md(r"""
<a id="appendix-b"></a>
## Appendix B: Re-checking the main result in this notebook

So that anyone can check the central result without running the whole analysis, the code below recalculates the main RQ1 results for poor general health (Model 0 and Model 2) directly from the combined dataset. It uses exactly the same method as `scripts/rq1_regressions.py` (described in Appendix C), then compares the results with the saved ones. If they do not match, the code stops with an error.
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
assert (check.abs_difference < 1e-3).all(), "Recalculated results do not match results/rq1/rq1_coefficients.csv"

shown = check.round(4).replace({"model": {"M0": "Model 0: no adjustment", "M2": "Model 2: main"}})
shown.columns = ["City", "Model", "Areas", "Recalculated here", "95% range: low", "95% range: high",
                 "Saved result", "Difference"]
display(Markdown("**Table B1. Main results recalculated in this notebook vs the saved results "
                 "(poor general health, common scale).**"))
display(shown)
print("All recalculated results match the saved results.")
""")
md(r"""
The text of this report types some numbers by hand. The code below checks the main ones against the result files, so the text cannot quietly drift away from the results. If any number no longer matches, it stops with an error.
""")
code(r"""
def get(df, **kw):
    m = pd.Series(True, index=df.index)
    for k, v in kw.items():
        m &= df[k] == v
    assert m.sum() == 1, kw
    return df[m].iloc[0]

rq1 = pd.read_csv(RES / "rq1/rq1_coefficients.csv")
rivm = pd.read_csv(RES / "rq1/rivm_check_tenure.csv")
rq2 = pd.read_csv(RES / "rq2/london/rq2_london_coefficients.csv")
rq3 = pd.read_csv(RES / "rq3/rq3_coefficients.csv")
chs = pd.read_csv(RES / "rq1/chs/chs_vs_places_coefficients.csv")
ggd = pd.read_csv(RES / "rq1/ggd_amsterdam/ggd_vs_rivm_coefficients.csv")
ph = "poor_health_pct"
typed = [  # (where it appears, number in the text, value in the results, decimals)
    ("London Model 0", 0.70, get(rq1, city="London", outcome=ph, model="M0").beta_std, 2),
    ("London Model 2", 0.55, get(rq1, city="London", outcome=ph, model="M2").beta_std, 2),
    ("Amsterdam Model 2", 0.35, get(rq1, city="Amsterdam", outcome=ph, model="M2").beta_std, 2),
    ("New York Model 2", 0.03, get(rq1, city="New York City", outcome=ph, model="M2").beta_std, 2),
    ("London: factors alone explain", 0.66, get(rivm, city="London", spec="Controls only (no social housing)").r2, 2),
    ("Amsterdam: factors alone explain", 0.92, get(rivm, city="Amsterdam", outcome=ph, spec="Controls only (no social housing)").r2, 2),
    ("RQ2 main result", 0.039, get(rq2, model="FD2 (main)").beta_pp_per_pp, 3),
    ("RQ2 social homes gained or lost", 0.039, get(rq2, model="FD2, decomposed", variable="d_stock").beta_pp_per_pp, 3),
    ("RQ2 other households", 0.038, get(rq2, model="FD2, decomposed", variable="d_dilution").beta_pp_per_pp, 3),
    ("RQ3 own × neighbours' share", -0.12, get(rq3, city="London", model="SLX", term="social_housing_pct x nbr_share").beta, 2),
    ("RQ3 own share × in a cluster", -0.31, get(rq3, city="London", model="LISA interaction", term="social_housing_pct x concentrated").beta, 2),
    ("NYC survey, adjusted poor health", -0.07, get(chs, outcome="Poor general health", spec="M2-lite", source="CHS (direct survey)").beta_std, 2),
    ("Amsterdam survey vs estimates, poor health", -0.24,
     ggd[(ggd.spec == "M0") & ggd.source.str.startswith("Difference") & ggd.outcome.str.contains("Poor general health")].beta_std.iloc[0], 2),
]
chk = pd.DataFrame(typed, columns=["Number in the text", "Typed", "From results", "Decimals"])
chk["Matches"] = [round(r, k) == t for t, r, k in zip(chk.Typed, chk["From results"], chk.Decimals)]
assert chk.Matches.all(), chk[~chk.Matches]
display(Markdown("**Table B2. Hand-typed headline numbers checked against the result files.**"))
display(chk.drop(columns="Decimals").round(4))
print("All checked numbers in the text match the result files.")
""")

# =========================================================================== appendix C
md(r"""
<a id="appendix-c"></a>
## Appendix C: Technical notes

This appendix gives the exact methods, for readers who want to check or repeat the analysis. `documentation.html` and the scripts give the full detail.

**RQ1 models.**
- **Method:** population-weighted least squares regression, fitted separately for each city and health measure. Models 0–3 all use the same complete-case sample, so their results can be compared.
- **Common scale:** all continuous variables are standardised (z-scored) within each city on the analysis sample. Coefficients are standard deviations of the outcome per standard deviation of social-housing share. Results are also converted to percentage points of the outcome per 10 percentage points of social housing.
- **Uncertainty:** standard errors are heteroskedasticity-robust (HC1). Standard errors clustered by district are reported as a check.
- **Controls:** income enters as the natural log. Model 3 adds district fixed effects (33 London boroughs, 96 Amsterdam *wijken*, 5 NYC boroughs). All Model 2 variance inflation factors are below 5.
- **"How much the factors explain"** in Sections 5.3 and 7 is the R² of a population-weighted model containing only the Model 2 controls (no social-housing share), from `results/rq1/rivm_check_tenure.csv` for London and Amsterdam and recomputed the same way for New York. Model 2 R² values *including* social housing are in `results/rq1/rq1_model_fit.csv`. The survey checks report R² for the shorter list of controls on 42 or 22 areas.

**Neighbouring areas (spatial dependence).**
- Neighbours are the 8 nearest neighbourhood centres (row-standardised k-nearest-neighbour weights).
- Similarity between neighbouring areas is measured by Moran's I of the regression residuals, with permutation tests (999 permutations). Residual Moran's I ranged from 0.15 to 0.74, and from −0.05 to 0.03 after spatial models.
- The spatial error model (SEM) and spatial lag model (SLM) were fitted with PySAL `spreg`, unweighted. The SEM fitted best in every case except Amsterdam inactivity in Model 3.

**Survey checks.**
- NYC: census tracts were assigned to the 42 United Hospital Fund (UHF) neighbourhoods by point-in-polygon on Census internal points; 27 of 2,327 tracts were assigned to the nearest polygon. PLACES estimates were population-weighted to UHF areas.
- Amsterdam: 2022 *buurten* were assigned to GGW districts spatially (the 2022 map has 481 polygons: the 479 neighbourhoods in the dataset plus two areas of open water). 22 of 25 districts have usable GGD survey estimates.
- Because the samples are small, a shorter list of controls ("M2-lite": log income, % low income or poverty, % 65+, % minority) is used.
- Differences between survey-based and model-based coefficients use a paired bootstrap with 2,000 resamples.

**London robustness.** Cook's distance identified the top 1% most influential areas (11 MSOAs). The income-deprivation measure is the IMD 2019 income domain, moved from LSOA to MSOA by population weighting. The borough-level model uses only three controls (income, % 65+, % minority) because there are only 33 boroughs.

**RQ2 (change over time).** First-difference models (FD0–FD3, mirroring Models 0–3) on 982 harmonised MSOA units. The change in social-renting share is split exactly into a stock component (change in social-renting households) and a dilution component (change in total households). Sensitivity checks add borough trends (borough fixed effects in differences), 2011 levels of poor health and share, and an unweighted spatial error model.

**RQ3 (clustering).**
- **Clustering score:** global Moran's I of the social-housing share.
- **Clusters:** Local Moran's I (LISA) with 999 permutations. "In a cluster" means a high-high cluster at p < 0.05. Blue areas on the maps are high-low outliers.
- **Unevenness score:** the index of dissimilarity [24].
- **London models:** an SLX specification [25], meaning own share + spatially lagged (neighbours') share + their interaction + Model 2 controls, with an added squared own-share term as a check. Also LISA-class interactions, and a comparison of high-high vs other areas among MSOAs with a share of 32.1% or more.

**Reproducibility.** Random procedures use seed 410. Software versions are pinned in `requirements.txt`.
""")

# =========================================================================== appendix D
md(r"""
<a id="appendix-d"></a>
## Appendix D: Glossary

| Term | Meaning in this report |
|---|---|
| **Social housing / public housing** | Homes rented below market price by a government body or non-profit landlord and given to people based on need. In London: council and housing-association homes. In Amsterdam: homes owned by non-profit housing corporations. In New York: federally funded public housing, mostly run by the New York City Housing Authority (NYCHA). |
| **Share of social housing** | The percentage of households (London) or homes (Amsterdam, New York) in a neighbourhood that are social housing |
| **Neighbourhood** | The small statistical areas used in each city: MSOAs in London, *buurten* in Amsterdam, census tracts in New York |
| **Accounting for / adjusting for** | Using statistics to compare neighbourhoods as if they were alike in other ways (such as age and income), to see whether a link remains |
| **Confounding variable** | A factor, such as income or age, that affects both the share of social housing and health, and so can make them look linked. The models account for these (Section 4.3). |
| **Raw / unadjusted** | The link before accounting for any other factors |
| **Regression** | A standard statistical method that measures how one thing changes with another while holding other factors constant |
| **Common scale** | Measures converted so they can be compared across cities (standard deviations). 0 = no link; around 0.1 = small; 0.3 = moderate; 0.5 or more = large |
| **Percentage points** | The difference between two percentages. Going from 4% to 5% is 1 percentage point. |
| **95% range (confidence interval)** | The range of values the true result plausibly falls within. If it does not include 0, the link is unlikely to be due to chance alone. |
| **Model-estimated health data** | Neighbourhood health numbers calculated by a statistical model from surveys and residents' characteristics, rather than counted or surveyed directly in each neighbourhood (RIVM in Amsterdam, CDC PLACES in New York) |
| **Direct survey / direct count** | Health data collected by asking people directly. The UK Census asks everyone; the NYC and Amsterdam surveys ask a sample of residents. |
| **Selection** | Social housing being given to people based on need, so its residents already differ from others, including in health |
| **Residualisation** | The long-term trend of social housing going more and more to the lowest-income households |
| **Ecological fallacy** | The mistake of assuming that a pattern across areas also applies to each individual person |
| **Clustered / spread out** | Whether neighbourhoods with a lot of social housing sit next to each other (clustered) or are mixed among neighbourhoods with little (spread out) |
| **Weighted by population** | Larger neighbourhoods count for more in the analysis, so that every resident counts equally |
| **Robustness check** | Repeating an analysis with one thing changed, to see whether the result still holds |
| **Reproducible** | Anyone can rerun the code on the same data and get the same results |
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
