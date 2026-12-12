# Public Housing and Public Health: A Three-City Comparison

**Anay Gokarn** · Human Centered Design & Engineering, University of Washington · HCDE 410 final project, 2026

Do neighbourhoods with more social housing (homes rented below market price and allocated according to need) have worse health? And if so, is that about the housing, or about who lives there? This project looks at that question in **London**, **Amsterdam** and **New York City**, using free, public data from 2011–2022 on about 7,400 neighbourhoods (each counted once for every year of data). It also asks whether health changed when the amount of social housing changed, and whether it matters if social housing is clustered together or spread out.

Everything here is about **neighbourhoods, not individual people**. The study describes patterns; it can't tell you what living in social housing does to a person's health.

> **Start here: [`final_report.ipynb`](final_report.ipynb).** This notebook is the main documentation. It holds the full report (introduction, background, research questions, methods, the feedback I received and how I used it, findings, discussion and limitations, reflection, conclusion and references), along with the code that loads every table and figure. If you'd rather read it in a browser, [`final_report.html`](final_report.html) is the same report with the code hidden.

## Main findings

Before accounting for who lives there, the pattern is the same in all three cities: neighbourhoods with more social housing have worse health on every measure.

Once age, ethnicity, household type, population density and income are taken into account, the cities part ways:
- **In London, the link remains.** For every 10 extra percentage points of social housing, about 0.4 more people in every 100 report bad or very bad health, and that held up under every check I tried.
- **In New York, it mostly disappears.** Direct survey data for 42 large areas also show no clear link, so this doesn't seem to be a quirk of the estimated health data.
- **In Amsterdam, the data can't give a clear answer.**

A big part of that difference is the health data itself. In Amsterdam and New York, neighbourhood health figures aren't counted directly; a computer model estimates them, partly from residents' age, income and other characteristics. Adjusting for those same characteristics mostly just repeats what went into the model. In Amsterdam, the estimates also made the basic health gap clearly larger than a direct survey did. New York pointed the same way, though not clearly.

Looking at change over time in London (2011→2021), health moved with the share of social housing at the same rate I found when comparing areas in a single year, so fixed features of places, such as their buildings or reputation, don't explain the link. And in London, clustered social housing was no worse for health than spread-out social housing.

Overall, the evidence is most consistent with social-housing areas having worse health mainly because social housing is given to people with greater needs. Neighbourhood data can't rule out some effect of the housing on its own tenants, but there's no sign that clustering social housing is harmful.

## What's in this repository

| Path | What it contains |
|---|---|
| [`final_report.ipynb`](final_report.ipynb) | **Main documentation**: the full report as a notebook. Appendix A explains how to reproduce it. Appendix B recalculates the main results inside the notebook and checks that they, and the main numbers typed in the text, match the saved results. Appendix C gives the technical details of every method. Appendix D is a glossary of terms. |
| [`final_report.html`](final_report.html) | The same report with the code hidden |
| [`proposal.ipynb`](proposal.ipynb) / [`proposal.html`](proposal.html) | The study plan this report builds on (report Section 4.7 compares the plan with what was done) |
| [`documentation.html`](documentation.html) | Detailed technical documentation: full methods, every results table, and all the code on one page |
| [`data/raw/`](data/raw) | **Original datasets**, unchanged, sorted by city (except two files explained under [Data not included](#data-not-included)) |
| [`data/processed/housing_health_combined.csv`](data/processed/housing_health_combined.csv) / [`.xlsx`](data/processed/housing_health_combined.xlsx) | **Cleaned and combined dataset**: one row per neighbourhood per year, for all three cities (7,437 rows, 53 columns). The Excel version has extra sheets explaining each column, each source, what was excluded, and how New York's areas were matched between years. |
| [`data/processed/nyc_tract_crosswalk_2010_2020.csv`](data/processed/nyc_tract_crosswalk_2010_2020.csv) | Table matching New York's 2010 and 2020 census areas, used to compare years |
| [`data/data_dictionary.csv`](data/data_dictionary.csv), [`data/sources.csv`](data/sources.csv), [`data/README.md`](data/README.md) | What every column means; every source with its web address, licence and download date; how the dataset is organised and cleaned |
| [`scripts/`](scripts) | All the code (Python), one script per step (see the list below) |
| [`results/`](results) | Results tables (CSV), figures (PNG and SVG) and a short explanation (README) for each analysis |
| [`limitations.md`](limitations.md) | What the data leave out (also in report Section 6.4) |
| [`requirements.txt`](requirements.txt) | The exact versions of the Python packages used |
| [`LICENSE`](LICENSE) | MIT licence for the code |

## How to rerun the study

You can check the work at three levels, depending on how far you want to go. Run every command from the main project folder.

### 1. Set up (once)
You'll need **Python 3.11 or newer** (I tested on Python 3.13.7, Windows 11). No accounts or access keys are needed.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install jupyterlab        # optional: only needed to open the notebook yourself
```

### 2a. Quick check: rerun the report only (under 1 minute)
All the results are already saved in `results/`, so you can rebuild the report without redoing the analysis:

```bash
python scripts/build_final_report.py     # runs the notebook and rewrites final_report.ipynb and final_report.html
```

Alternatively, open `final_report.ipynb` in Jupyter (`jupyter lab`) or VS Code and choose **Restart Kernel and Run All**. The notebook needs to run from the main project folder, which is the default if you open it from there. **Appendix B** recalculates the main results from the combined dataset and stops with an error if they don't match the saved ones.

### 2b. Full rerun: from the original data to the report (most of the time goes on step 3, which takes 15–30 minutes)

First, download the two datasets that can't be shared in this repository (see [Data not included](#data-not-included)):

```bash
python scripts/fetch_excluded_data.py --only bbga   # needed for the Amsterdam survey check (step 7)
python scripts/fetch_excluded_data.py --only nycha  # optional: not used in any analysis
```

Then run the scripts **in this order**. Each one uses only `data/` and the results of earlier steps, and replaces its own files in `results/`:

```bash
python scripts/build_dataset.py              # 1. clean and combine the original data into data/processed
python scripts/rq1_regressions.py            # 2. RQ1: main models (Models 0-3)
python scripts/rq1_spatial.py                # 3. checks that account for neighbouring areas (slow: 15-30 min)
python scripts/rq1_figure.py                 # 4. Figure 1
python scripts/rivm_check.py                 # 5. Amsterdam: what goes into the health estimates
python scripts/chs_crosscheck.py             # 6. New York: survey data vs estimates
python scripts/ggd_amsterdam_crosscheck.py   # 7. Amsterdam: survey data vs estimates (needs the download above)
python scripts/london_robustness.py          # 8. London: extra checks
python scripts/london_robustness_figure.py   #    Figure 2
python scripts/rq2_london.py                 # 9. RQ2: London change, 2011-2021
python scripts/rq2_london_figure.py          #    Figure 3
python scripts/rq3_concentration.py          # 10. RQ3: clustering (a few minutes)
python scripts/rq3_figure.py                 #    Figure 4
python scripts/build_documentation.py        # 11. creates documentation.html
python scripts/build_final_report.py         # 12. creates final_report.ipynb and final_report.html
```

### 3. Checking the results
Every step that involves randomness uses a fixed starting value (seed 410), so a full rerun with the package versions in `requirements.txt` should reproduce the saved results exactly. If you use git, `git status` or `git diff` will show you any file that changed. A few files always change, because they contain the run date or are rebuilt from scratch: `results/rq1/rq1_full_tables.txt` (dates in the statistical output), the `.svg` figures (creation date), `documentation.html`, `final_report.ipynb` and `final_report.html`. A change anywhere else in `results/` would mean a result is different.

Appendix B of the report adds a second safety net. It recalculates the main RQ1 results for every city and checks them against `results/rq1/rq1_coefficients.csv`, and it checks the main numbers typed in the report's text against the result files.

You don't need to download the original data again, but you can. The files in `data/raw/` were downloaded once, on 28 November 2026, from the web addresses in [`data/sources.csv`](data/sources.csv). To fetch the New York census data again, run `python scripts/fetch_acs_nyc.py`; it downloads about 650 MB of national files and keeps about 1.5 MB. Bear in mind that data providers sometimes revise published figures, so a fresh download may differ slightly from the saved files.

## What was measured, including the confounding variables (summary)

Every analysis asks how a **health measure** (set up so that a higher number means worse health) changes with the **share of social housing**. Along the way, it accounts for **confounding variables**: factors that affect both how much social housing an area has and how healthy it is, and so could make the two look linked when they aren't. These are added in steps, and report Section 4.3 explains why each one is included:
- **Model 0:** no adjustment.
- **Model 1:** adds age (% aged 65+, % children), % from an ethnic minority, % living alone, and population density (people per square kilometre).
- **Model 2** (the main model): also adds income and % with low income.
- **Model 3:** compares neighbourhoods only with others in the same borough or district.

Larger neighbourhoods count for more, so that every resident counts equally. Report Section 4.3 defines every measure for each city, and [`data/data_dictionary.csv`](data/data_dictionary.csv) explains every column in the dataset.

| | London | Amsterdam | New York |
|---|---|---|---|
| Neighbourhood unit (years) | MSOA, a statistical area of about 8,800 people (2011, 2021) | buurt, a neighbourhood of about 2,400 people (2016, 2022) | census tract, about 3,900 people (2019, 2022) |
| Main health measure | % reporting bad or very bad health in the Census (**counted directly**) | % not reporting good health (**estimated by a model**) | % reporting fair or poor health (**estimated by a model**) |
| Other health measures | – | obesity, physical inactivity, poor mental health | obesity, physical inactivity, poor mental health |
| Share of social housing | % of households renting from a council or housing association | % of homes owned by non-profit housing corporations | public-housing apartments as a % of all homes |
| Direct survey used as a check | – | Amsterdam health service survey, 22 districts | NYC Community Health Survey, 42 neighbourhoods |

## Data sources and licences

All the data are public and contain only neighbourhood totals; no information about individual people is used. The table below summarises each data provider, and [`data/sources.csv`](data/sources.csv) has the full list: every dataset with its file name, web address, licence, whether it's included in this repository, and the date it was downloaded (28 November 2026).

| Provider | Data used | Licence or terms | Included here? |
|---|---|---|---|
| UK Office for National Statistics (via Nomis and the ONS Geoportal) | Census 2011 and 2021 (housing type, general health, age, ethnicity, household type, population density, education, type of job); local income estimates; area lookup tables and locations | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) | ✅ |
| UK Ministry of Housing, Communities & Local Government | English Indices of Deprivation 2019 | Open Government Licence v3.0 | ✅ |
| Statistics Netherlands (CBS) | Neighbourhood key figures 2016, 2022 and 2024; neighbourhood names | [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/) | ✅ |
| RIVM, the Dutch public-health institute (published via CBS) | Neighbourhood health estimates (tables 50120NED and 50150NED) | CC-BY 4.0 | ✅ |
| CBS / PDOK | Amsterdam neighbourhood boundaries, 2022 | CC-BY 4.0 (the data catalogue says CC-BY; the service itself says CC0) | ✅ |
| City of Amsterdam | District boundaries | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | ✅ |
| **City of Amsterdam, Research and Statistics (BBGA database)** | **Amsterdam health service (GGD) 2022 survey results by district** | **No licence stated** | ❌ see below |
| US Centers for Disease Control and Prevention (CDC) | PLACES neighbourhood health estimates, 2021 and 2024 releases | US government work, public domain | ✅ |
| US Census Bureau | American Community Survey 5-year data (2015–19, 2018–22); area locations; table matching 2010 and 2020 areas | US government work, public domain | ✅ |
| US Department of Housing and Urban Development (HUD) | Public-housing buildings; housing vouchers by area; snapshot of all assisted housing | US government work, public domain | ✅ |
| NYC Department of Health and Mental Hygiene ([EHDP-data](https://github.com/nychealth/EHDP-data)) | Community Health Survey results for 42 neighbourhoods; their boundaries; ZIP code lookup | Apache-2.0 (licence copy in [`data/raw/nyc/chs/LICENSE-EHDP-data.txt`](data/raw/nyc/chs/LICENSE-EHDP-data.txt)) | ✅ |
| **NYC Housing Authority (NYC Open Data)** | **NYCHA Development Data Book** | **NYC Open Data Terms of Use** ([overview](https://opendata.cityofnewyork.us/overview/), [terms](https://www.nyc.gov/main/terms-of-use)) | ❌ see below |

**Credits required by the licences:**
- Contains public sector information licensed under the Open Government Licence v3.0 (Office for National Statistics; Ministry of Housing, Communities & Local Government).
- Source: CBS, RIVM and PDOK (CC-BY 4.0).
- Source: NYC Department of Health and Mental Hygiene, Environment & Health Data Portal (Apache-2.0).

## Data not included

Two of the original datasets, and one file made from them, aren't in the repository (they're listed in [`.gitignore`](.gitignore)). Running `python scripts/fetch_excluded_data.py` downloads them to the right place; I checked on 2 December 2026 that it produces exactly the files used in this analysis.

| File(s) | Source | Why it isn't included | How to get it |
|---|---|---|---|
| `data/raw/amsterdam/bbga/bbga_kerncijfers_health.json`, `bbga_indicatoren_definities.json` | City of Amsterdam statistics database (BBGA): [data service](https://api.data.amsterdam.nl/v1/bbga/) | **No licence is stated.** I checked the data service, the national data catalogue (data.overheid.nl) and the publisher's website ([onderzoek.amsterdam.nl](https://onderzoek.amsterdam.nl)). The data are public, but without a licence I don't have clear permission to share them. | `python scripts/fetch_excluded_data.py --only bbga`. The city says this data service will be retired; if it stops working, download the BBGA tables from onderzoek.amsterdam.nl. |
| `results/rq1/ggd_amsterdam/gebied_analysis_frame.csv` | Made from the BBGA files above | It contains the BBGA district figures exactly as published. Only results calculated from them are included. | Recreated by `python scripts/ggd_amsterdam_crosscheck.py` |
| `data/raw/nyc/nycha_development_data_book.csv` | NYC Housing Authority, [Development Data Book](https://data.cityofnewyork.us/resource/evjd-dqpz) (NYC Open Data) | It is covered by the NYC Open Data Terms of Use, not an open licence. I downloaded it for background but **did not use it in any analysis**, so there is no need to share it. | `python scripts/fetch_excluded_data.py --only nycha` |

## Licence

The code in this repository is released under the [MIT License](LICENSE). The data in `data/raw/` remain under their providers' licences, listed above and in `data/sources.csv`, and anything made from them needs to credit the same sources.
