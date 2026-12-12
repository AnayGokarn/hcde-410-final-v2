# Data

## Output

`processed/housing_health_combined.xlsx` (also as `.csv`) is **one long table**: one row per neighbourhood per wave, for all three cities.

| Sheet | Contents |
|---|---|
| `data` | 7,437 rows × 52 columns (harmonised variables) |
| `dictionary` | Every column, with what it means in each city |
| `sources` | Every raw dataset, its file, URL, licence and retrieval date |
| `unit_counts` | Units, exclusions and % population excluded per city-wave |
| `nyc_tract_crosswalk` | Every 2010↔2020 NYC tract overlap: shared land, share of each tract, whether it was linked, harmonised unit (also `processed/nyc_tract_crosswalk_2010_2020.csv`) |

### Comparing waves (RQ2)

Rows with the same `harmonised_unit_id` are the same place in both waves. Before differencing, aggregate each wave to that ID, summing counts and population-weighting the percentages.

| City | Harmonised units | Method |
|---|---|---|
| London | 982 | ONS exact-fit 2011↔2021 MSOA lookup. Split or merged MSOAs are grouped. |
| Amsterdam | 479 | Buurt codes are identical in 2016 and 2022. |
| NYC | 2,152 | Census 2020 relationship file. A 2010 and a 2020 tract are linked when they share ≥ 5% of either tract's land, and each connected group is one unit. 2,014 units are a single tract in both years; the largest has 6 tracts. |

For NYC, `harmonised_fit_pct` is the share of a tract's land that falls inside its unit. It is 100 for all but a handful of tracts (minimum 92.3%). Overlaps under 5% are boundary slivers and are deliberately not linked: linking them would chain up to 21 tracts into one unit. The 5% threshold is `SLIVER` in `scripts/build_dataset.py`. Per unit, the 2022/2019 population ratio has a median of 1.02 (5th–95th percentile 0.87–1.21).

| City | Unit | Waves | Units (included) |
|---|---|---|---|
| London | MSOA | 2011, 2021 | 983 (983), 1,002 (1,002) |
| Amsterdam | buurt | 2016, 2022 | 479 (341), 479 (361) |
| New York City | census tract | 2019, 2022 | 2,167 (2,091), 2,327 (2,204) |

Conventions: outcomes are **% with worse health** (higher = worse), and shares are 0–100. No rows are deleted. Use `include_in_analysis` to filter. It is FALSE when a unit has < 500 residents, no households, a missing or suppressed exposure, or a missing headline outcome (`exclusion_reason` says which). Values changed during cleaning are listed in `data_quality_note`.

## Rebuild

```
python scripts/fetch_acs_nyc.py     # only needed to re-download ACS (streams ~650 MB, saves ~1.5 MB)
python scripts/build_dataset.py     # raw/ -> processed/
```

The other raw files were downloaded once from the APIs listed in `sources.csv` and are kept unchanged in `raw/`.

**Not in the repository:** the City of Amsterdam BBGA files (`raw/amsterdam/bbga/bbga_*.json`, no licence stated) and the NYCHA Development Data Book (`raw/nyc/nycha_development_data_book.csv`, NYC Open Data Terms of Use; unused) are excluded by `.gitignore`. Download them with `python scripts/fetch_excluded_data.py`. The `redistributed_in_repo` column of `sources.csv` marks them, and the root README explains why.

## Changes from the proposal (section 3 / 4.2)

- **Amsterdam boundaries:** I used the RIVM *indeling 2022* release (50120NED), not *indeling 2024* (50150NED). Its buurt codes match CBS Kerncijfers 2016 and 2022 exactly (all 479), so both waves join by code with no crosswalk. The 2024 Kerncijfers table is missing income for ~70% of buurten. Both 2024 tables are kept in `raw/` for later.
- **NYC exposure, 2022 wave:** public-housing units come from HUD's *Public Housing Buildings* layer (current inventory, already on 2020 tracts). The HUD *Picture of Subsidized Households* site blocks automated downloads.
- **NYC 2019 wave:** a public-housing-only count by tract was not available for that period. This wave therefore has `all_hud_assisted_pct` (HUD Dec 2020 snapshot, all programmes) and an empty `social_housing_pct`. NYC remains exploratory for RQ2, as planned.
- **NYC early outcomes:** PLACES 2021 release (BRFSS 2019, pre-COVID) instead of 2012–16. The 2020 release has no general-health measure.
- **London income:** FYE2023 (already on 2021 MSOAs) for 2021. 2011/12 net weekly × 52 for 2011 (nominal, not inflation-adjusted). FYE2020 is kept in `raw/` for sensitivity checks.
- **London children:** `age_child_pct` is 0–14, not 0–15, because the 2021 age bands don't split at 15.

## Not in the combined dataset

- NYC change analysis has no consistent exposure. The 2019 wave has only all-HUD-assisted housing; 2022 has public housing only. RQ2 is therefore London only.
- Borough-level Fingertips indicators (London) and the Amsterdam *Fietsnetwerk* (stretch goal) were not collected.
- The direct-survey cross-check data (NYC Community Health Survey, GGD Amsterdam via BBGA) are kept in `raw/` and joined in their own analysis scripts (`scripts/chs_crosscheck.py`, `scripts/ggd_amsterdam_crosscheck.py`), because they use different, coarser areas.
- NYCHA Development Data Book is downloaded but not joined: it has no tract field, so PACT/RAD status can only be linked by AMP code.
- Within-city z-scores are not stored. They depend on the analysis sample, so they are computed in the analysis scripts.

## Caveats to carry forward

- PLACES and RIVM outcomes are **model-based** (`outcome_is_modelled`). London is a direct census count.
- Amsterdam 2022 outcomes (survey autumn 2022) and the London 2021 Census fall during or just after COVID-19.
- Income, low-income and minority definitions differ by city (see `*_measure` / `*_definition` columns). Don't compare their levels across cities.
- CBS publishes counts rounded to 5, and some Amsterdam variables refer to earlier years than the table year (income lags about 2 years).
