# Data

## The combined dataset

`processed/housing_health_combined.xlsx` (also available as `.csv`) is **one long table**. It has one row for each neighbourhood in each year of data, for all three cities.

| Sheet | What it contains |
|---|---|
| `data` | The dataset: 7,437 rows and 53 columns, with the same columns for every city |
| `dictionary` | Every column, and what it means in each city |
| `sources` | Every original dataset, with its file name, web address, licence and download date |
| `unit_counts` | For each city and year: the number of neighbourhoods, how many were excluded, and the % of residents excluded |
| `nyc_tract_crosswalk` | How New York's 2010 and 2020 census areas overlap and were matched (also saved as `processed/nyc_tract_crosswalk_2010_2020.csv`) |

| City | Neighbourhood unit | Years | Neighbourhoods (used in the analysis) |
|---|---|---|---|
| London | MSOA (statistical area) | 2011, 2021 | 983 (983), 1,002 (1,002) |
| Amsterdam | buurt (neighbourhood) | 2016, 2022 | 479 (341), 479 (361) |
| New York City | census tract | 2019, 2022 | 2,167 (2,091), 2,327 (2,204) |

**How the data are set up:**
- Health measures are the **% with worse health**, so a higher number always means worse health.
- Shares are percentages from 0 to 100.
- **No rows are deleted.** To keep only the neighbourhoods used in the analysis, filter on `include_in_analysis`. It is FALSE when a neighbourhood has fewer than 500 residents, no households, or missing housing or health data. The `exclusion_reason` column says which.
- Any value changed during cleaning is listed in the `data_quality_note` column.

### Comparing years (RQ2)

Neighbourhood boundaries sometimes change between years. Rows with the same `harmonised_unit_id` cover the same place in both years. Before comparing years, combine each year's rows by that ID: add up the counts, and average the percentages weighted by population.

| City | Matched areas | How they were matched |
|---|---|---|
| London | 982 | The official ONS table linking 2011 and 2021 areas. Areas that were split or merged are grouped together. |
| Amsterdam | 479 | Neighbourhood codes are the same in 2016 and 2022. |
| New York | 2,152 | The official Census table of how 2010 and 2020 tracts overlap. A 2010 tract and a 2020 tract are linked if they share at least 5% of either tract's land, and each linked group becomes one area. 2,014 areas are a single tract in both years; the largest contains 6 tracts. |

For New York, `harmonised_fit_pct` is the share of a tract's land that falls inside its matched area. It is 100% for all but a few tracts (the lowest is 92.3%). Overlaps smaller than 5% are just slivers along boundaries and are deliberately not linked: linking them would chain up to 21 tracts into one area. The 5% limit is set as `SLIVER` in `scripts/build_dataset.py`. Across matched areas, population changed little between 2019 and 2022: the middle value is +2%, and 90% of areas changed by between −13% and +21%.

## How to rebuild it

```
python scripts/fetch_acs_nyc.py     # only needed to download the New York census data again (downloads ~650 MB, keeps ~1.5 MB)
python scripts/build_dataset.py     # turns raw/ into processed/
```

The other original files were downloaded once from the web addresses listed in `sources.csv` and are kept unchanged in `raw/`.

**Not in the repository:** two datasets are left out (see `.gitignore`):
- the City of Amsterdam BBGA files (`raw/amsterdam/bbga/bbga_*.json`), because no licence is stated;
- the NYCHA Development Data Book (`raw/nyc/nycha_development_data_book.csv`), because it is covered by the NYC Open Data Terms of Use and is not used in the analysis.

Download them with `python scripts/fetch_excluded_data.py`. The `redistributed_in_repo` column of `sources.csv` marks them, and the main README explains why.

## Changes from the study plan

- **Amsterdam health data:** I used the RIVM release on 2022 boundaries (table 50120NED), not the 2024 one (50150NED). Its neighbourhood codes match the CBS figures for 2016 and 2022 exactly (all 479), so both years join directly by code. The 2024 CBS table is missing income for about 70% of neighbourhoods. Both 2024 tables are kept in `raw/` for future use.
- **New York public housing, 2022:** counts come from HUD's *Public Housing Buildings* dataset, which lists current buildings and already uses 2020 census areas. The planned HUD website (*Picture of Subsidized Households*) blocks automated downloads.
- **New York public housing, 2019:** a count of public housing alone was not available for this period. This year therefore has `all_hud_assisted_pct` (all federally assisted housing, December 2020 snapshot) and an empty `social_housing_pct`. So New York is not used for RQ2 (change over time), which covers London only.
- **New York health data, earlier year:** I used the 2021 PLACES release (based on a 2019 survey, before COVID-19) instead of 2012–16 data. The 2020 release has no general-health measure.
- **London income:** for 2021, the estimates for the year ending March 2023 (already on 2021 areas). For 2011, weekly 2011/12 income × 52 (not adjusted for inflation). The estimates for the year ending March 2020 are kept in `raw/` for extra checks.
- **London children:** `age_child_pct` covers ages 0–14, not 0–15, because the 2021 Census age groups don't split at 15.

## Not in the combined dataset

- New York has no consistent public-housing measure across the two years: 2019 has only all federally assisted housing, and 2022 has only public housing. So RQ2 covers London only.
- Borough-level health indicators for London (from the Fingertips website) and Amsterdam's bike-lane network (an optional extra) were not collected.
- The direct survey data used as checks (NYC Community Health Survey; Amsterdam health service figures from BBGA) are kept in `raw/` and joined in their own scripts (`scripts/chs_crosscheck.py`, `scripts/ggd_amsterdam_crosscheck.py`), because they cover different, larger areas.
- The NYCHA Development Data Book is downloaded but not joined. It has no census-area column, so it could only be linked through NYCHA's own development codes.
- The standardised values used in the models (the "common scale") are not stored, because they depend on which neighbourhoods are in each analysis. The analysis scripts calculate them.

## Things to keep in mind

- The PLACES (New York) and RIVM (Amsterdam) health numbers are **estimated by a model**, not measured directly. The `outcome_is_modelled` column marks them. London's health numbers come straight from the Census.
- Amsterdam's 2022 health data (surveyed in autumn 2022) and London's 2021 Census were collected during or just after COVID-19.
- Income, low income and ethnic minority are defined differently in each city (see the `*_measure` and `*_definition` columns). Don't compare their levels across cities.
- Statistics Netherlands rounds counts to the nearest 5. Some Amsterdam figures refer to earlier years than the table's year; for example, income is about 2 years behind.
