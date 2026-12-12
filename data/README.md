# Data

## The combined dataset

`processed/housing_health_combined.xlsx` (also available as `.csv`) is **one long table**, with a row for each neighbourhood in each year of data, for all three cities. The Excel file has a few extra sheets to help you find your way around:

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

A few things about how the data are set up. Health measures are always the **% with worse health**, so a higher number means worse health, and shares are percentages from 0 to 100. **No rows have been deleted.** If you only want the neighbourhoods used in the analysis, filter on `include_in_analysis`: it's FALSE when a neighbourhood has fewer than 500 residents, no households, or missing housing or health data, and the `exclusion_reason` column tells you which. Any value I changed during cleaning is listed in the `data_quality_note` column.

### Comparing years (RQ2)

Neighbourhood boundaries sometimes change between years. Rows that share a `harmonised_unit_id` cover the same place in both years, so before comparing years, combine each year's rows by that ID: add up the counts, and average the percentages weighted by population.

| City | Matched areas | How they were matched |
|---|---|---|
| London | 982 | The official ONS table linking 2011 and 2021 areas. Areas that were split or merged are grouped together. |
| Amsterdam | 479 | Neighbourhood codes are the same in 2016 and 2022. |
| New York | 2,152 | The official Census table of how 2010 and 2020 tracts overlap. A 2010 tract and a 2020 tract are linked if they share at least 5% of either tract's land, and each linked group becomes one area. 2,014 areas are a single tract in both years; the largest contains 6 tracts. |

For New York, `harmonised_fit_pct` is the share of a tract's land that falls inside its matched area. It's 100% for all but a few tracts, and the lowest is 92.3%. Overlaps smaller than 5% are just slivers along boundaries, and I deliberately didn't link them, because doing so would chain up to 21 tracts into one area. (The 5% limit is set as `SLIVER` in `scripts/build_dataset.py`.) Across the matched areas, population changed little between 2019 and 2022: the middle value is +2%, and 90% of areas changed by between −13% and +21%.

## How to rebuild it

```
python scripts/fetch_acs_nyc.py     # only needed to download the New York census data again (downloads ~650 MB, keeps ~1.5 MB)
python scripts/build_dataset.py     # turns raw/ into processed/
```

The other original files were downloaded once from the web addresses in `sources.csv` and are kept unchanged in `raw/`.

Two datasets aren't in the repository (see `.gitignore`). The City of Amsterdam BBGA files (`raw/amsterdam/bbga/bbga_*.json`) are left out because no licence is stated. The NYCHA Development Data Book (`raw/nyc/nycha_development_data_book.csv`) is covered by the NYC Open Data Terms of Use, and I didn't use it in the analysis anyway. You can download both with `python scripts/fetch_excluded_data.py`; the `redistributed_in_repo` column of `sources.csv` marks them, and the main README explains why they're excluded.

## Changes from the study plan

A few data choices changed between the study plan and the final analysis:

- **Amsterdam health data:** I used the RIVM release on 2022 boundaries (table 50120NED) rather than the 2024 one (50150NED). Its neighbourhood codes match the CBS figures for 2016 and 2022 exactly (all 479), so both years join directly by code, whereas the 2024 CBS table is missing income for about 70% of neighbourhoods. I've kept both 2024 tables in `raw/` for future use.
- **New York public housing, 2022:** the counts come from HUD's *Public Housing Buildings* dataset, which lists current buildings and already uses 2020 census areas. The HUD website I'd planned to use (*Picture of Subsidized Households*) blocks automated downloads.
- **New York public housing, 2019:** a count of public housing on its own wasn't available for this period, so this year has `all_hud_assisted_pct` (all federally assisted housing, December 2020 snapshot) and an empty `social_housing_pct`. That's why New York isn't used for RQ2 (change over time), which covers London only.
- **New York health data, earlier year:** I used the 2021 PLACES release (based on a 2019 survey, before COVID-19) instead of 2012–16 data, because the 2020 release has no general-health measure.
- **London income:** for 2021, I used the estimates for the year ending March 2023 (already on 2021 areas). For 2011, I used weekly 2011/12 income × 52, not adjusted for inflation. The estimates for the year ending March 2020 are kept in `raw/` for extra checks.
- **London children:** `age_child_pct` covers ages 0–14 rather than 0–15, because the 2021 Census age groups don't split at 15.

## Not in the combined dataset

Some things are deliberately missing from the combined table:

- New York has no consistent public-housing measure across the two years (2019 has only all federally assisted housing, and 2022 has only public housing), so RQ2 covers London only.
- I didn't collect borough-level health indicators for London (from the Fingertips website) or Amsterdam's bike-lane network (an optional extra).
- The direct survey data used as checks (the NYC Community Health Survey and the Amsterdam health service figures from BBGA) cover different, larger areas, so they're kept in `raw/` and joined in their own scripts (`scripts/chs_crosscheck.py`, `scripts/ggd_amsterdam_crosscheck.py`).
- The NYCHA Development Data Book is downloaded but not joined. It has no census-area column, so it could only be linked through NYCHA's own development codes.
- The standardised values used in the models (the "common scale") aren't stored, because they depend on which neighbourhoods are in each analysis. The analysis scripts calculate them.

## Things to keep in mind

- The PLACES (New York) and RIVM (Amsterdam) health figures are **estimated by a model**, not measured directly; the `outcome_is_modelled` column marks them. London's health figures come straight from the Census.
- Amsterdam's 2022 health data (surveyed in autumn 2022) and London's 2021 Census were both collected during or just after COVID-19.
- Income, low income and ethnic minority are defined differently in each city (see the `*_measure` and `*_definition` columns), so don't compare their levels across cities.
- Statistics Netherlands rounds counts to the nearest 5. Some Amsterdam figures also refer to earlier years than the table's year; income, for example, is about 2 years behind.
