# Public Housing and Public Health: A Three-City Comparison

**Anay Gokarn** · Human Centered Design & Engineering, University of Washington · HCDE 410 final project, 2026

This study asks whether neighbourhoods with more public or social housing have different health, whether health changed where social housing changed, and whether it matters if social housing is spatially concentrated or dispersed. It compares **London**, **Amsterdam** and **New York City** using open neighbourhood-level data from 2011–2022: about 7,400 neighbourhood-years across London MSOAs, Amsterdam buurten and NYC census tracts.

The study is observational and ecological. It describes **neighbourhood-level associations**, not effects of living in social housing.

> **Start here: [`final_report.ipynb`](final_report.ipynb)** is the main documentation: the full research report (introduction, related work, research questions, methodology, findings, discussion and limitations, reflection, conclusion, references) with code cells that load every table and figure. [`final_report.html`](final_report.html) is the same report with code hidden, for reading in a browser.

## Main findings

- **Raw:** in all three cities, neighbourhoods with more social housing report worse health on every indicator.
- **Adjusted for age, ethnicity, household type, density and income:**
  - **London:** the association persists (about +0.4 percentage points of bad/very bad health per +10 points of social renting) and survives every robustness check.
  - **NYC:** it falls to about zero, confirmed by directly surveyed data.
  - **Amsterdam:** inconclusive.
- **Measurement matters.** Amsterdam's and NYC's neighbourhood health figures are model-based estimates built from residents' demographics. Adjusted analyses of them mostly echo the model's inputs, and compared with direct surveys they overstate the raw social-housing gradient.
- **Change over time (London, 2011→2021):** change in social-renting share tracks change in health at the same rate as the cross-section, consistent with changes in *who lives there*.
- **Concentration (London):** concentrated social housing shows no health penalty compared with dispersed social housing.

The evidence fits selection and residualisation (social housing is allocated by need), not social housing harming health.

## What's in this repository

| Path | Contents |
|---|---|
| [`final_report.ipynb`](final_report.ipynb) | **Main documentation.** The research report as a notebook. Appendix A explains how to reproduce it; Appendix B re-fits the headline models inside the notebook and checks them against the saved results. |
| [`final_report.html`](final_report.html) | The same report, code hidden |
| [`proposal.ipynb`](proposal.ipynb) / [`proposal.html`](proposal.html) | The Final Project study plan that this report builds on (report §4.7 compares plan and outcome) |
| [`documentation.html`](documentation.html) | Technical documentation: detailed methods, every result table, and all source code in one page |
| [`data/raw/`](data/raw) | **Original datasets**, unchanged, by city (except the two files described in [Data not included](#data-not-included)) |
| [`data/processed/housing_health_combined.csv`](data/processed/housing_health_combined.csv) / [`.xlsx`](data/processed/housing_health_combined.xlsx) | **Cleaned and combined dataset**: one row per neighbourhood per wave, all three cities (7,437 rows × 52 columns). The `.xlsx` adds sheets with the data dictionary, sources, exclusion counts and the NYC tract crosswalk. |
| [`data/processed/nyc_tract_crosswalk_2010_2020.csv`](data/processed/nyc_tract_crosswalk_2010_2020.csv) | NYC 2010↔2020 tract crosswalk used to compare waves |
| [`data/data_dictionary.csv`](data/data_dictionary.csv), [`data/sources.csv`](data/sources.csv), [`data/README.md`](data/README.md) | Every column defined; every source with URL, licence and retrieval date; dataset structure and cleaning notes |
| [`scripts/`](scripts) | All code (Python), one script per step (see the pipeline below) |
| [`results/`](results) | Model outputs (CSV), figures (PNG/SVG) and a short README per analysis |
| [`limitations.md`](limitations.md) | What the data leave out (also in report §6.4) |
| [`requirements.txt`](requirements.txt) | Pinned package versions |
| [`LICENSE`](LICENSE) | MIT licence for the code |

## How to rerun the study

There are three levels of rerun, depending on how much you want to verify. All commands run from the repository root.

### 1. Set up (once)
Requires **Python 3.11+** (tested on Python 3.13.7, Windows 11). No API keys or accounts are needed.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install jupyterlab        # optional: only needed to open the notebook interactively
```

### 2a. Quick check: rerun the report only (~1 minute)
All model outputs in `results/` are committed, so the report can be regenerated without rerunning the models:

```bash
python scripts/build_final_report.py     # executes the notebook, rewrites final_report.ipynb and final_report.html
```

Or open `final_report.ipynb` in Jupyter (`jupyter lab`) or VS Code and choose **Restart Kernel and Run All**. The notebook must run with the repository root as its working directory (the default when you open it from there). **Appendix B** re-estimates the headline coefficients from `data/processed/housing_health_combined.csv` and fails with an error if they differ from the saved results.

### 2b. Full rerun: from raw data to report (most of the time is the spatial step, 15–30 minutes)

First download the two raw datasets that are not redistributed (see [Data not included](#data-not-included)):

```bash
python scripts/fetch_excluded_data.py --only bbga   # needed for the Amsterdam GGD cross-check (step 7)
python scripts/fetch_excluded_data.py --only nycha  # optional: not used in any analysis
```

Then run the pipeline **in this order**. Each step reads only `data/` and the outputs of earlier steps, and overwrites its own outputs in `results/`:

```bash
python scripts/build_dataset.py              # 1. data/raw -> data/processed (cleaning, harmonisation, crosswalks)
python scripts/rq1_regressions.py            # 2. RQ1 nested models M0-M3
python scripts/rq1_spatial.py                # 3. spatial diagnostics + spatial error/lag models (slow: 15-30 min)
python scripts/rq1_figure.py                 # 4. Figure 1
python scripts/rivm_check.py                 # 5. Amsterdam: RIVM model-input check
python scripts/chs_crosscheck.py             # 6. NYC: Community Health Survey vs PLACES
python scripts/ggd_amsterdam_crosscheck.py   # 7. Amsterdam: GGD survey vs RIVM (needs the BBGA download)
python scripts/london_robustness.py          # 8. London robustness checks
python scripts/london_robustness_figure.py   #    Figure 2
python scripts/rq2_london.py                 # 9. RQ2: London change 2011->2021
python scripts/rq2_london_figure.py          #    Figure 3
python scripts/rq3_concentration.py          # 10. RQ3: concentration (a few minutes)
python scripts/rq3_figure.py                 #    Figure 4
python scripts/build_documentation.py        # 11. -> documentation.html
python scripts/build_final_report.py         # 12. -> final_report.ipynb + final_report.html
```

### 3. Verifying the results
- **Determinism.** All random procedures (permutation tests, bootstraps, Local Moran's I) use a fixed seed (410), so a full rerun with the pinned package versions should reproduce the committed CSVs. If you use git, `git status` / `git diff results/` after a full rerun shows any file that changed.
- **Headline check.** Appendix B of the report recomputes the RQ1 M0 and M2 coefficients for every city and asserts that they match `results/rq1/rq1_coefficients.csv`.
- **Re-downloading the raw data (optional).** The raw files in `data/raw/` were downloaded once from the URLs in [`data/sources.csv`](data/sources.csv) (retrieved 28 Nov 2026). To refresh the NYC ACS data from the Census Bureau, run `python scripts/fetch_acs_nyc.py` (it streams about 650 MB of nationwide files and keeps about 1.5 MB). Providers sometimes revise published data, so re-downloaded files may differ slightly from the committed ones.

## Variables (summary)

Every model regresses a **health outcome** (higher = worse health) on the **social-housing share**, adding controls in nested steps: **M0** raw; **M1** + % aged 65+, % children, % minority, % one-person households, log density; **M2** (main) + log income and % low income/poverty; **M3** + district fixed effects. Models are population-weighted, with variables z-scored within each city. Report §4.3 gives each variable's definition in each city, and [`data/data_dictionary.csv`](data/data_dictionary.csv) defines every column of the combined dataset.

| | London | Amsterdam | NYC |
|---|---|---|---|
| Unit (waves) | MSOA (2011, 2021) | buurt (2016, 2022) | census tract (2019, 2022) |
| Headline outcome | % bad/very bad health, Census (**direct count**) | 100 − % good/very good perceived health, RIVM (**model-based**) | % fair/poor health, CDC PLACES (**model-based**) |
| Other outcomes | – | obesity, inactivity, poor mental health | obesity, inactivity, poor mental health |
| Exposure | % households renting from council or housing association | % dwellings owned by housing corporations | HUD public-housing units ÷ ACS housing units |
| Direct-survey check | – | GGD Amsterdam, 22 districts | NYC Community Health Survey, 42 UHF areas |

## Data sources and licences

All data are public and aggregated: no individual-level data are used. The table summarises each provider. [`data/sources.csv`](data/sources.csv) lists every dataset with its exact file, URL, licence, whether it is redistributed here, and its retrieval date (28 Nov 2026).

| Provider | Datasets used | Licence / terms | In this repo |
|---|---|---|---|
| Office for National Statistics (via Nomis and the ONS Geoportal) | Census 2011 and 2021 (tenure, general health, age, ethnicity, household composition, density, qualifications, NS-SeC); small-area income estimates; MSOA lookups and centroids | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) | ✅ |
| Ministry of Housing, Communities & Local Government | English Indices of Deprivation 2019 (File 7) | Open Government Licence v3.0 | ✅ |
| Statistics Netherlands (CBS) | Kerncijfers wijken en buurten 2016, 2022, 2024; buurt names | [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/) | ✅ |
| RIVM (published via CBS) | Gezondheid per wijk en buurt (50120NED, 50150NED) | CC-BY 4.0 | ✅ |
| CBS / PDOK | Wijk- en buurtkaart 2022 (Amsterdam buurt polygons) | CC-BY 4.0 (catalogue; the service metadata says CC0) | ✅ |
| Gemeente Amsterdam | GGW-gebieden boundaries (Kernregistratie gebieden) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) | ✅ |
| **Gemeente Amsterdam, Onderzoek en Statistiek** | **BBGA: GGD Amsterdam Gezondheidsmonitor 2022 figures by district** | **No licence stated** | ❌ see below |
| CDC | PLACES census-tract data, 2021 and 2024 releases | US Government work, public domain | ✅ |
| US Census Bureau | ACS 5-year (2015–19, 2018–22) summary files; Gazetteer; 2020↔2010 tract relationship file | US Government work, public domain | ✅ |
| US Dept. of Housing and Urban Development (HUD eGIS) | Public Housing Buildings; Housing Choice Vouchers by Tract; Picture of Subsidized Households snapshot | US Government work, public domain | ✅ |
| NYC Dept. of Health and Mental Hygiene ([EHDP-data](https://github.com/nychealth/EHDP-data)) | Community Health Survey indicators by UHF42; UHF42 boundaries; ZCTA→UHF lookup | Apache-2.0 (licence copy in [`data/raw/nyc/chs/LICENSE-EHDP-data.txt`](data/raw/nyc/chs/LICENSE-EHDP-data.txt)) | ✅ |
| **NYC Housing Authority (NYC Open Data)** | **NYCHA Development Data Book** | **NYC Open Data Terms of Use** ([overview](https://opendata.cityofnewyork.us/overview/), [terms](https://www.nyc.gov/main/terms-of-use)) | ❌ see below |

**Attribution:**
- Contains public sector information licensed under the Open Government Licence v3.0 (Office for National Statistics; Ministry of Housing, Communities & Local Government).
- Source: CBS, RIVM and PDOK (CC-BY 4.0).
- Source: NYC Department of Health and Mental Hygiene, Environment & Health Data Portal (Apache-2.0).

## Data not included

Two raw datasets are kept out of version control by [`.gitignore`](.gitignore), along with one file derived from them. `python scripts/fetch_excluded_data.py` downloads them to the expected paths. It reproduces the files used in this analysis exactly (checked 2 Dec 2026).

| File(s) | Source | Why it isn't included | How to get it |
|---|---|---|---|
| `data/raw/amsterdam/bbga/bbga_kerncijfers_health.json`, `bbga_indicatoren_definities.json` | City of Amsterdam, Basisbestand Gebieden Amsterdam (BBGA), Onderzoek en Statistiek: [API](https://api.data.amsterdam.nl/v1/bbga/) | **No licence is stated.** I checked the API dataset metadata, the national catalogue (data.overheid.nl) and the publisher's site ([onderzoek.amsterdam.nl](https://onderzoek.amsterdam.nl)). The data are public, but without a licence permission to redistribute isn't established. | `python scripts/fetch_excluded_data.py --only bbga`. The city marks this API as *deprecated*: if it stops working, download the BBGA tables from onderzoek.amsterdam.nl. |
| `results/rq1/ggd_amsterdam/gebied_analysis_frame.csv` | Derived from the BBGA files above | It contains the BBGA district values verbatim. Only summary statistics derived from them (coefficients, agreement measures) are committed. | Regenerated by `python scripts/ggd_amsterdam_crosscheck.py` |
| `data/raw/nyc/nycha_development_data_book.csv` | NYC Housing Authority, [Development Data Book](https://data.cityofnewyork.us/resource/evjd-dqpz) (NYC Open Data) | It's governed by the NYC Open Data Terms of Use rather than an open licence. It was downloaded for context but **isn't used in any analysis**, so there's no need to redistribute it. | `python scripts/fetch_excluded_data.py --only nycha` |

## Licence

The code in this repository is released under the [MIT License](LICENSE). The data in `data/raw/` remain under their providers' licences, listed above and in `data/sources.csv`. Derived datasets and results inherit the attribution requirements of the sources they are built from.
