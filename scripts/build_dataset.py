"""Clean, harmonise and combine the three-city housing & health data.

Reads the unchanged raw downloads in data/raw/<city>/ and writes ONE long
table (one row per neighbourhood per wave) to:

    data/processed/housing_health_combined.csv
    data/processed/housing_health_combined.xlsx   (sheets: data, dictionary,
                                                   sources, unit_counts)

Conventions (proposal section 4.2):
* All health outcomes are "% with WORSE health" (higher = worse).
* Shares are percentages 0-100.
* Units are kept, not dropped: `include_in_analysis` / `exclusion_reason`
  flag units with < 500 residents, no housing denominator, or a missing
  exposure / headline outcome.

Usage: python scripts/build_dataset.py
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
MIN_POP = 500

COLUMNS = [
    # identifiers
    "row_id", "city", "country", "wave", "unit_type", "unit_id", "unit_name",
    "district_id", "district_name", "boundary_vintage", "harmonised_unit_id", "harmonised_fit_pct",
    "health_data_year", "housing_data_year", "controls_data_year",
    # size / denominators
    "population", "households", "dwellings",
    # exposure
    "social_housing_pct", "social_housing_definition", "social_housing_count",
    "council_rent_pct", "housing_assoc_rent_pct", "vouchers_pct", "all_hud_assisted_pct",
    "public_housing_median_build_year",
    "owner_occupied_pct", "private_rent_pct",
    # outcomes (higher = worse)
    "poor_health_pct", "obesity_pct", "inactivity_pct", "mental_distress_pct",
    "depression_pct", "loneliness_pct", "outcome_source", "outcome_is_modelled",
    # active travel (Amsterdam only)
    "cycles_to_work_school_pct",
    # controls
    "income", "income_measure", "income_currency", "low_income_pct", "low_income_measure",
    "age_65plus_pct", "age_child_pct", "age_child_definition",
    "minority_pct", "minority_definition",
    "single_person_hh_pct", "pop_density_km2", "log_pop_density",
    # quality flags
    "include_in_analysis", "exclusion_reason", "data_quality_note",
]


def pct(num, den):
    num = pd.to_numeric(num, errors="coerce")
    den = pd.to_numeric(den, errors="coerce")
    return (100 * num / den.where(den > 0)).round(3)


# ----------------------------------------------------------------- London ---

def _nomis_2011(table: str) -> pd.DataFrame:
    d = pd.read_csv(RAW / "london" / f"census2011-{table}-london-msoa.csv")
    w = d.pivot_table(index="GEOGRAPHY_CODE", columns="CELL_NAME", values="OBS_VALUE", aggfunc="first")
    w.columns.name = None
    return w


def _census2021(table: str) -> pd.DataFrame:
    with zipfile.ZipFile(RAW / "london" / f"census2021-{table}.zip") as z:
        d = pd.read_csv(z.open(f"census2021-{table}-msoa.csv"))
    d.columns = [c.replace("; measures: Value", "") for c in d.columns]
    return d.set_index("geography code")


def _ons_income(path: Path, sheet: str) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name=sheet, header=None)
    hdr = raw.index[raw.iloc[:, 0].astype(str).str.strip() == "MSOA code"][0]
    d = raw.iloc[hdr + 1:].copy()
    d.columns = [str(c).strip() for c in raw.iloc[hdr]]
    return d.dropna(subset=["MSOA code"])


def _london_harmonised_ids(codes11, codes21) -> dict[str, str]:
    """Union-find over the ONS exact-fit 2011<->2021 lookup.

    Each connected group of 2011/2021 MSOAs (unchanged, split or merged)
    becomes one harmonised unit, named after its smallest 2011 code.
    """
    lk = json.load(open(RAW / "london" / "msoa11_msoa21_exactfit_london.json"))
    edges = [(f["attributes"]["MSOA11CD"], f["attributes"]["MSOA21CD"]) for f in lk["features"]]
    best = json.load(open(RAW / "london" / "msoa11_msoa21_lookup_london.json"))
    edges += [(f["attributes"]["MSOA11CD"], f["attributes"]["MSOA21CD"]) for f in best["features"]]
    parent: dict[str, str] = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in edges:
        parent[find("11:" + a)] = find("21:" + b)
    for c in codes11:
        find("11:" + c)
    for c in codes21:
        find("21:" + c)
    groups: dict[str, list[str]] = {}
    for node in list(parent):
        groups.setdefault(find(node), []).append(node)
    out = {}
    for members in groups.values():
        c11 = sorted(m[3:] for m in members if m.startswith("11:"))
        name = "LDN_H_" + (c11[0] if c11 else sorted(m[3:] for m in members)[0])
        for m in members:
            out[m] = name
    return out


def build_london() -> pd.DataFrame:
    # ---- 2021 ----
    inc23 = _ons_income(RAW / "london" / "income_fye2023.xlsx", "Net annual income")
    inc23 = inc23[inc23["Region code"] == "E12000007"].set_index("MSOA code")
    ten = _census2021("ts054")
    hl = _census2021("ts037")
    age = _census2021("ts007a")
    eth = _census2021("ts021")
    hh = _census2021("ts003")
    den = _census2021("ts006")
    ids21 = inc23.index
    t = ten.loc[ids21]
    a = age.loc[ids21]
    l21 = pd.DataFrame(index=ids21)
    l21["unit_name"] = t["geography"]
    l21["district_id"] = inc23["Local authority code"]
    l21["district_name"] = inc23["Local authority name"]
    l21["population"] = hl.loc[ids21, "General health: Total: All usual residents"]
    l21["households"] = t["Tenure of household: Total: All households"]
    soc = t["Tenure of household: Social rented"]
    l21["social_housing_count"] = soc
    l21["social_housing_pct"] = pct(soc, l21.households)
    l21["council_rent_pct"] = pct(t["Tenure of household: Social rented: Rents from council or Local Authority"], l21.households)
    l21["housing_assoc_rent_pct"] = pct(t["Tenure of household: Social rented: Other social rented"], l21.households)
    l21["owner_occupied_pct"] = pct(t["Tenure of household: Owned"] + t["Tenure of household: Shared ownership"], l21.households)
    l21["private_rent_pct"] = pct(t["Tenure of household: Private rented"], l21.households)
    l21["poor_health_pct"] = pct(hl.loc[ids21, "General health: Bad health"] + hl.loc[ids21, "General health: Very bad health"], l21.population)
    over65 = a[[c for c in a.columns if c.startswith("Age: Aged") and any(k in c for k in ["65 to", "70 to", "75 to", "80 to", "85 years"])]].sum(axis=1)
    child = a[["Age: Aged 4 years and under", "Age: Aged 5 to 9 years", "Age: Aged 10 to 14 years"]].sum(axis=1)
    l21["age_65plus_pct"] = pct(over65, a["Age: Total"])
    l21["age_child_pct"] = pct(child, a["Age: Total"])
    e = eth.loc[ids21]
    l21["minority_pct"] = (100 - pct(e["Ethnic group: White"], e["Ethnic group: Total: All usual residents"])).round(3)
    h = hh.loc[ids21]
    l21["single_person_hh_pct"] = pct(h["Household composition: One person household"], h["Household composition: Total"])
    l21["pop_density_km2"] = den.loc[ids21, "Population Density: Persons per square kilometre"]
    net_col = next(c for c in inc23.columns if "net) annual income" in c)  # "Disposable (net) annual income (£)"
    assert "net" in net_col.lower() and "income" in net_col.lower(), net_col
    l21["income"] = pd.to_numeric(inc23[net_col], errors="coerce")
    l21["income_measure"] = "Mean net (disposable) annual household income, FYE2023 (model-based)"
    l21["wave"] = 2021
    l21["boundary_vintage"] = "MSOA 2021"
    l21["health_data_year"] = "2021"
    l21["housing_data_year"] = "2021"
    l21["controls_data_year"] = "2021 (income FYE2023)"

    # ---- 2011 ----
    ten11 = _nomis_2011("ks402ew")
    hl11 = _nomis_2011("ks301ew")
    age11 = _nomis_2011("ks102ew")
    eth11 = _nomis_2011("ks201ew")
    hh11 = _nomis_2011("ks105ew")
    den11 = _nomis_2011("qs102ew")
    names11 = pd.read_csv(RAW / "london" / "census2011-ks402ew-london-msoa.csv").drop_duplicates("GEOGRAPHY_CODE").set_index("GEOGRAPHY_CODE")["GEOGRAPHY_NAME"]
    best = json.load(open(RAW / "london" / "msoa11_msoa21_lookup_london.json"))
    lad = pd.DataFrame([f["attributes"] for f in best["features"]]).set_index("MSOA11CD")
    inc12 = pd.read_csv(RAW / "london" / "income_2011_12_netweekly.csv", skiprows=4, encoding="latin-1")
    inc12.columns = [c.strip() for c in inc12.columns]
    inc12 = inc12.dropna(subset=["MSOA code"]).set_index("MSOA code")
    wk = [c for c in inc12.columns if c.startswith("Net weekly income")][0]
    ids11 = ten11.index
    l11 = pd.DataFrame(index=ids11)
    l11["unit_name"] = names11.reindex(ids11)
    l11["district_id"] = lad["LAD22CD"].reindex(ids11)
    l11["district_name"] = lad["LAD22NM"].reindex(ids11)
    l11["population"] = hl11["All categories: Long-term health problem or disability"]
    l11["households"] = ten11["All households"]
    l11["social_housing_count"] = ten11["Social rented"]
    l11["social_housing_pct"] = pct(ten11["Social rented"], l11.households)
    l11["council_rent_pct"] = pct(ten11["Social rented: Rented from council (Local Authority)"], l11.households)
    l11["housing_assoc_rent_pct"] = pct(ten11["Social rented: Other"], l11.households)
    l11["owner_occupied_pct"] = pct(ten11["Owned"] + ten11["Shared ownership (part owned and part rented)"], l11.households)
    l11["private_rent_pct"] = pct(ten11["Private rented"], l11.households)
    l11["poor_health_pct"] = pct(hl11["Bad health"] + hl11["Very bad health"], l11.population)
    tot = age11["All usual residents"]
    l11["age_65plus_pct"] = pct(age11[["Age 65 to 74", "Age 75 to 84", "Age 85 to 89", "Age 90 and over"]].sum(axis=1), tot)
    l11["age_child_pct"] = pct(age11[["Age 0 to 4", "Age 5 to 7", "Age 8 to 9", "Age 10 to 14"]].sum(axis=1), tot)
    l11["minority_pct"] = (100 - pct(eth11["White"], eth11["All usual residents"])).round(3)
    l11["single_person_hh_pct"] = pct(hh11["One person household"], hh11["All categories: Household composition"])
    l11["pop_density_km2"] = den11["Density (number of persons per hectare)"] * 100
    l11["income"] = pd.to_numeric(inc12[wk].reindex(ids11).astype(str).str.replace(",", ""), errors="coerce") * 52
    l11["income_measure"] = "Mean net weekly household income 2011/12 x 52 (model-based; nominal)"
    l11["wave"] = 2011
    l11["boundary_vintage"] = "MSOA 2011"
    l11["health_data_year"] = "2011"
    l11["housing_data_year"] = "2011"
    l11["controls_data_year"] = "2011 (income 2011/12)"

    hmap = _london_harmonised_ids(ids11, ids21)
    l11["harmonised_unit_id"] = [hmap["11:" + c] for c in ids11]
    l21["harmonised_unit_id"] = [hmap["21:" + c] for c in ids21]

    df = pd.concat([l11, l21]).rename_axis("unit_id").reset_index()
    df["city"] = "London"
    df["country"] = "UK"
    df["unit_type"] = "MSOA"
    df["social_housing_definition"] = "% households in social rent (council + housing association), Census"
    df["outcome_source"] = "ONS Census self-reported general health (full count)"
    df["outcome_is_modelled"] = False
    df["income_currency"] = "GBP"
    df["age_child_definition"] = "% aged 0-14"
    df["minority_definition"] = "% not White (all White groups), Census"
    return df


# -------------------------------------------------------------- Amsterdam ---

def _load_json(path: Path) -> pd.DataFrame:
    d = pd.DataFrame(json.load(open(path, encoding="utf-8")))
    for c in d.columns:
        if d[c].dtype == object or str(d[c].dtype).startswith("str"):
            d[c] = d[c].str.strip()
    return d


def build_amsterdam() -> pd.DataFrame:
    names = _load_json(RAW / "amsterdam" / "cbs_85318NED_wijkenenbuurten_names_amsterdam.json")
    names = names.set_index("Key")["Title"]
    rivm = _load_json(RAW / "amsterdam" / "rivm_50120NED_gezondheid_indeling2022_amsterdam.json")
    rivm = rivm[rivm.Leeftijd == "20300"]  # adults 18+
    specs = {
        2016: ("cbs_kerncijfers_2016_83487NED_amsterdam.json", {"inc": "GemiddeldInkomenPerInwoner_66", "low": "HuishoudensMetEenLaagInkomen_72"}),
        2022: ("cbs_kerncijfers_2022_85318NED_amsterdam.json", {"inc": "GemiddeldInkomenPerInwoner_72", "low": "HuishoudensMetEenLaagInkomen_78"}),
    }
    parts = []
    for year, (fname, v) in specs.items():
        k = _load_json(RAW / "amsterdam" / fname)
        k = k[k.SoortRegio_2 == "Buurt"].set_index("WijkenEnBuurten")
        r = rivm[(rivm.Perioden == f"{year}JJ00") & (rivm.SoortRegio_2 == "Buurt")].set_index("WijkenEnBuurten")
        r = r.reindex(k.index)
        d = pd.DataFrame(index=k.index)
        d["unit_name"] = names.reindex(k.index)
        d["district_id"] = ["WK" + c[2:8] for c in k.index]
        d["district_name"] = names.reindex(d.district_id).values
        d["population"] = k["AantalInwoners_5"]
        d["households"] = k["HuishoudensTotaal_28"]
        d["dwellings"] = k["Woningvoorraad_34"]
        d["social_housing_pct"] = k["InBezitWoningcorporatie_42"]
        d["social_housing_count"] = (k["InBezitWoningcorporatie_42"] / 100 * k["Woningvoorraad_34"]).round()
        d["owner_occupied_pct"] = k["Koopwoningen_40"]
        d["private_rent_pct"] = k["InBezitOverigeVerhuurders_43"]
        # 50120NED column names (indeling 2022 release)
        d["poor_health_pct"] = (100 - r["ErvarenGezondheidGoedZeerGoed_4"]).round(3)
        d["obesity_pct"] = r["ErnstigOvergewicht_10"]  # "ernstig overgewicht" = BMI >= 30
        d["inactivity_pct"] = (100 - r["VoldoetAanBeweegrichtlijn_5"]).round(3)
        d["mental_distress_pct"] = r["HoogRisicoOpAngstOfDepressie_25"]
        d["loneliness_pct"] = r["Eenzaam_27"]
        d["cycles_to_work_school_pct"] = r["FietsenNaarSchoolOfWerk_36"]
        d["income"] = k[v["inc"]] * 1000
        d["low_income_pct"] = k[v["low"]]
        d["age_65plus_pct"] = pct(k["k_65JaarOfOuder_12"], k["AantalInwoners_5"])
        d["age_child_pct"] = pct(k["k_0Tot15Jaar_8"], k["AantalInwoners_5"])
        d["minority_pct"] = pct(k["NietWestersTotaal_18"], k["AantalInwoners_5"])
        d["single_person_hh_pct"] = pct(k["Eenpersoonshuishoudens_29"], k["HuishoudensTotaal_28"])
        d["pop_density_km2"] = k["Bevolkingsdichtheid_33"]
        d["wave"] = year
        d["health_data_year"] = str(year)
        d["housing_data_year"] = f"{year} (CBS Kerncijfers {year}; ownership ref. 1 Jan)"
        d["controls_data_year"] = f"CBS Kerncijfers {year} (income lags ~2 yrs)"
        parts.append(d)
    df = pd.concat(parts).rename_axis("unit_id").reset_index()
    df["harmonised_unit_id"] = "AMS_H_" + df["unit_id"]  # codes identical 2016-2022
    df["city"] = "Amsterdam"
    df["country"] = "Netherlands"
    df["unit_type"] = "buurt"
    df["boundary_vintage"] = "CBS wijk- en buurtindeling 2016/2022 (identical codes)"
    df["social_housing_definition"] = "% dwellings owned by housing corporations (woningcorporaties), CBS"
    df["outcome_source"] = "RIVM/GGD Gezondheid per wijk en buurt (50120NED), adults 18+"
    df["outcome_is_modelled"] = True
    df["income_measure"] = "Mean income per resident (CBS)"
    df["income_currency"] = "EUR"
    df["low_income_measure"] = "% private households with low income (CBS)"
    df["age_child_definition"] = "% aged 0-14"
    df["minority_definition"] = "% non-Western migration background (CBS)"
    return df


# -------------------------------------------------------------------- NYC ---

BOROUGHS = {"36005": "Bronx", "36047": "Brooklyn", "36061": "Manhattan", "36081": "Queens", "36085": "Staten Island"}


def _arcgis(prefix: str, offsets) -> pd.DataFrame:
    rows = []
    for o in offsets:
        rows += [f["attributes"] for f in json.load(open(RAW / "nyc" / f"{prefix}_{o}.json"))["features"]]
    return pd.DataFrame(rows)


def _acs(year: int) -> pd.DataFrame:
    a = pd.read_csv(RAW / "nyc" / f"acs5_{year}_nyc_tracts.csv", dtype=str).set_index("GEOID")
    a = a.drop(columns=[c for c in a.columns if c == "GEO_ID"]).apply(pd.to_numeric, errors="coerce")
    a = a.mask(a < -100000)  # Census sentinel values (e.g. -666666666) -> missing
    out = pd.DataFrame(index=a.index)
    out["population"] = a["B01003_E001"]
    out["households"] = a["B11001_E001"]
    out["dwellings"] = a["B25001_E001"]
    out["income"] = a["B19013_E001"]
    out["low_income_pct"] = pct(a["C17002_E002"] + a["C17002_E003"], a["C17002_E001"])
    m65 = [f"B01001_E{i:03d}" for i in list(range(20, 26)) + list(range(44, 50))]
    kid = [f"B01001_E{i:03d}" for i in list(range(3, 7)) + list(range(27, 31))]
    out["age_65plus_pct"] = pct(a[m65].sum(axis=1), a["B01001_E001"])
    out["age_child_pct"] = pct(a[kid].sum(axis=1), a["B01001_E001"])
    out["minority_pct"] = (100 - pct(a["B03002_E003"], a["B03002_E001"])).round(3)
    out["single_person_hh_pct"] = pct(a["B11001_E008"], a["B11001_E001"])
    return out


def _gaz(year: int) -> pd.Series:
    g = pd.read_csv(RAW / "nyc" / f"gazetteer_{year}_tracts_ny.txt", sep="\t", dtype={"GEOID": str})
    g.columns = g.columns.str.strip()
    return g.set_index("GEOID")["ALAND"] / 1e6  # km2


def _places(fname: str) -> pd.DataFrame:
    p = pd.read_csv(RAW / "nyc" / fname, dtype={"tractfips": str}).set_index("tractfips")
    out = pd.DataFrame(index=p.index)
    out["poor_health_pct"] = p["ghlth_crudeprev"]
    out["obesity_pct"] = p["obesity_crudeprev"]
    out["inactivity_pct"] = p["lpa_crudeprev"]
    out["mental_distress_pct"] = p["mhlth_crudeprev"]
    out["depression_pct"] = p["depression_crudeprev"]
    if "isolation_crudeprev" in p:
        out["loneliness_pct"] = p["isolation_crudeprev"]
    return out


SLIVER = 0.05  # overlaps smaller than 5% of BOTH tracts' land are treated as boundary slivers


def nyc_tract_crosswalk() -> tuple[pd.DataFrame, dict[str, str], dict[str, float]]:
    """2010 <-> 2020 NYC tract crosswalk from the Census relationship file.

    Returns (edges, harmonised id per "10:"/"20:"-prefixed GEOID, land-fit per node).
    A 2010 and a 2020 tract are linked when their shared land is >= SLIVER of
    either tract; each connected group is one harmonised unit, named
    NYC_H_<smallest 2020 GEOID>. fit = share of the tract's land that lies in
    tracts of its own harmonised unit (1.0 = perfect nesting).
    """
    r = pd.read_csv(RAW / "nyc" / "tab20_tract20_tract10_st36.txt", sep="|", dtype=str, encoding="utf-8-sig")
    for c in ["AREALAND_TRACT_20", "AREALAND_TRACT_10", "AREALAND_PART"]:
        r[c] = r[c].astype(float)
    nyc = tuple(BOROUGHS)
    r = r[r.GEOID_TRACT_20.str[:5].isin(nyc) & r.GEOID_TRACT_10.fillna("").str[:5].isin(nyc)]
    r = r[r.AREALAND_PART > 0].copy()
    r["share_of_2010"] = r.AREALAND_PART / r.AREALAND_TRACT_10
    r["share_of_2020"] = r.AREALAND_PART / r.AREALAND_TRACT_20
    r["linked"] = (r.share_of_2010 >= SLIVER) | (r.share_of_2020 >= SLIVER)

    parent: dict[str, str] = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in zip(r.GEOID_TRACT_10, r.GEOID_TRACT_20):
        find("10:" + a), find("20:" + b)
    for a, b in r.loc[r.linked, ["GEOID_TRACT_10", "GEOID_TRACT_20"]].itertuples(index=False):
        parent[find("10:" + a)] = find("20:" + b)
    groups: dict[str, list[str]] = {}
    for node in list(parent):
        groups.setdefault(find(node), []).append(node)
    hid = {}
    for members in groups.values():
        c20 = sorted(m[3:] for m in members if m.startswith("20:")) or sorted(m[3:] for m in members)
        for m in members:
            hid[m] = "NYC_H_" + c20[0]
    r["same_unit"] = [hid["10:" + a] == hid["20:" + b] for a, b in zip(r.GEOID_TRACT_10, r.GEOID_TRACT_20)]
    fit = {}
    for col, pre, share in [("GEOID_TRACT_10", "10:", "share_of_2010"), ("GEOID_TRACT_20", "20:", "share_of_2020")]:
        s = (r[share] * r.same_unit).groupby(r[col]).sum()
        fit.update({pre + k: round(min(v, 1.0) * 100, 2) for k, v in s.items()})
    r["harmonised_unit_id"] = [hid["20:" + b] for b in r.GEOID_TRACT_20]
    edges = r[["GEOID_TRACT_10", "GEOID_TRACT_20", "AREALAND_PART", "share_of_2010", "share_of_2020",
               "linked", "harmonised_unit_id"]].rename(columns={"AREALAND_PART": "shared_land_m2"})
    edges[["share_of_2010", "share_of_2020"]] = edges[["share_of_2010", "share_of_2020"]].round(4)
    return edges.sort_values(["harmonised_unit_id", "GEOID_TRACT_20", "GEOID_TRACT_10"]), hid, fit


def build_nyc() -> pd.DataFrame:
    # ---- 2022 wave: 2020 tracts ----
    acs22 = _acs(2022)
    d22 = acs22.join(_places("places_2024release_nyc_tracts.csv"), how="left")
    b = _arcgis("hud_ph_buildings_nyc", (0, 1000))
    b["GEOID"] = b.STATE2KX + b.CNTY2KX + b.TRACT2KX
    b["build_year"] = pd.to_datetime(b.DOFA_ACTUAL_DT, unit="ms", errors="coerce").dt.year
    ph = b.groupby("GEOID").agg(ph_units=("TOTAL_UNITS", "sum"))
    yr = b.dropna(subset=["build_year"]).groupby("GEOID").apply(
        lambda g: np.repeat(g.build_year.values, g.TOTAL_UNITS.clip(lower=1).values.astype(int)).astype(float)
    )
    ph["public_housing_median_build_year"] = yr.map(np.median)
    ph_units = ph.ph_units.reindex(d22.index).fillna(0)  # tract with no PH building = 0 units
    d22["social_housing_count"] = ph_units
    d22["social_housing_pct"] = pct(ph_units, d22.dwellings)
    d22["public_housing_median_build_year"] = ph["public_housing_median_build_year"].reindex(d22.index)
    hcv = _arcgis("hud_hcv_tract_nyc", (0, 1000, 2000)).set_index("GEOID")
    d22["vouchers_pct"] = pct(hcv.HCV_PUBLIC.reindex(d22.index), d22.dwellings)
    d22["pop_density_km2"] = (d22.population / _gaz(2022).reindex(d22.index)).round(1)
    d22["wave"] = 2022
    d22["boundary_vintage"] = "Census tract 2020"
    d22["health_data_year"] = "2022 (PLACES 2024 release, BRFSS 2022)"
    d22["housing_data_year"] = "2025 HUD PH building inventory / ACS 2018-2022 dwellings"
    d22["controls_data_year"] = "ACS 2018-2022"
    d22["social_housing_definition"] = "HUD public-housing units (NYCHA) / ACS housing units"
    d22["outcome_source"] = "CDC PLACES 2024 release (crude prevalence, adults 18+)"

    # ---- 2019 wave: 2010 tracts ----
    acs19 = _acs(2019)
    d19 = acs19.join(_places("places_2021release_nyc_tracts.csv"), how="left")
    psh = _arcgis("hud_psh_tract_dec2020_nyc", (0, 1000)).set_index("code")
    hud_units = psh.total_units.reindex(d19.index).fillna(0)
    d19["all_hud_assisted_pct"] = pct(hud_units, d19.dwellings)
    d19["pop_density_km2"] = (d19.population / _gaz(2019).reindex(d19.index)).round(1)
    d19["wave"] = 2019
    d19["boundary_vintage"] = "Census tract 2010"
    d19["health_data_year"] = "2019 (PLACES 2021 release, BRFSS 2019)"
    d19["housing_data_year"] = "Dec 2020 HUD Picture of Subsidized Households (all programs only)"
    d19["controls_data_year"] = "ACS 2015-2019"
    d19["social_housing_definition"] = "Not available for this wave (see all_hud_assisted_pct)"
    d19["outcome_source"] = "CDC PLACES 2021 release (crude prevalence, adults 18+)"

    df = pd.concat([d19, d22]).rename_axis("unit_id").reset_index()
    df["unit_id"] = df["unit_id"].astype(str)
    df["district_id"] = df["unit_id"].str[:5]
    df["district_name"] = df["district_id"].map(BOROUGHS)
    tract = df["unit_id"].str[5:]
    df["unit_name"] = "Census Tract " + (tract.str[:4].astype(int).astype(str) + np.where(tract.str[4:] != "00", "." + tract.str[4:], "")) + ", " + df["district_name"]
    _, hid, fit = nyc_tract_crosswalk()
    key = np.where(df.wave == 2019, "10:", "20:") + df.unit_id
    df["harmonised_unit_id"] = [hid.get(k, pd.NA) for k in key]
    df["harmonised_fit_pct"] = [fit.get(k, np.nan) for k in key]
    df["city"] = "New York City"
    df["country"] = "USA"
    df["unit_type"] = "census tract"
    df["outcome_is_modelled"] = True
    df["income_measure"] = "Median household income (ACS, nominal)"
    df["income_currency"] = "USD"
    df["low_income_measure"] = "% persons below poverty line (ACS C17002)"
    df["age_child_definition"] = "% aged 0-17"
    df["minority_definition"] = "% not non-Hispanic White (ACS B03002)"
    return df


# ------------------------------------------------------------ combine ---

def flag(df: pd.DataFrame) -> pd.DataFrame:
    reasons = pd.Series("", index=df.index)
    exposure = df["social_housing_pct"].where(df.city != "New York City", df["social_housing_pct"].fillna(df["all_hud_assisted_pct"]))

    def add(mask, text):
        reasons.loc[mask] = reasons.loc[mask].where(reasons.loc[mask] == "", reasons.loc[mask] + "; ") + text

    add(df.population.fillna(0) < MIN_POP, f"population < {MIN_POP}")
    add(df.households.fillna(0) <= 0, "no households")
    add(exposure.isna() & (df.households.fillna(0) > 0), "exposure missing/suppressed")
    add(df.poor_health_pct.isna(), "headline outcome missing")
    df["exclusion_reason"] = reasons.replace("", pd.NA)
    df["include_in_analysis"] = reasons == ""
    return df


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.concat([build_london(), build_amsterdam(), build_nyc()], ignore_index=True)
    # London (ONS exact-fit lookup) and Amsterdam (identical codes) nest perfectly
    df.loc[df.city != "New York City", "harmonised_fit_pct"] = 100.0
    # sanity: shares must be within [0, 100].
    #  * 100 < x <= 101: rounding of published counts (CBS rounds to 5) -> clip to 100
    #  * x > 101 or x < 0: inconsistent numerator/denominator -> set missing
    # every change is recorded in data_quality_note
    notes = pd.Series("", index=df.index)
    for c in [c for c in df.columns if c.endswith("_pct")]:
        v = pd.to_numeric(df[c], errors="coerce")
        clip = (v > 100) & (v <= 101)
        bad = (v < 0) | (v > 101)
        for mask, text in [(clip, "clipped to 100 (rounding)"), (bad, "set missing (>100%, source inconsistency)")]:
            if mask.any():
                notes[mask] += [f"{c}={x:.1f} {text}; " for x in v[mask]]
                print(f"{c}: {mask.sum()} value(s) {text}")
        df.loc[clip, c] = 100.0
        df.loc[bad, c] = np.nan
    df["data_quality_note"] = notes.str.rstrip("; ").replace("", pd.NA)
    df["log_pop_density"] = np.log(pd.to_numeric(df.pop_density_km2, errors="coerce").where(lambda s: s > 0)).round(4)
    df = flag(df)
    df = df.sort_values(["city", "wave", "unit_id"]).reset_index(drop=True)
    prefix = df.city.map({"London": "LDN", "Amsterdam": "AMS", "New York City": "NYC"})
    df["row_id"] = prefix + "_" + df.wave.astype(str) + "_" + df.unit_id
    df = df.reindex(columns=COLUMNS)
    assert df.row_id.is_unique

    df.to_csv(OUT / "housing_health_combined.csv", index=False)
    crosswalk = nyc_tract_crosswalk()[0]
    crosswalk.to_csv(OUT / "nyc_tract_crosswalk_2010_2020.csv", index=False)

    dictionary = pd.read_csv(ROOT / "data" / "data_dictionary.csv")
    sources = pd.read_csv(ROOT / "data" / "sources.csv")
    counts = (df.groupby(["city", "wave"])
                .agg(units=("row_id", "size"), included=("include_in_analysis", "sum"),
                     population=("population", "sum"))
                .reset_index())
    inc_pop = df[df.include_in_analysis].groupby(["city", "wave"]).population.sum()
    counts["excluded"] = counts.units - counts.included
    counts["pct_population_excluded"] = (100 * (1 - counts.set_index(["city", "wave"]).index.map(inc_pop) / counts.population)).round(2)
    with pd.ExcelWriter(OUT / "housing_health_combined.xlsx", engine="openpyxl") as xw:
        df.to_excel(xw, sheet_name="data", index=False)
        dictionary.to_excel(xw, sheet_name="dictionary", index=False)
        sources.to_excel(xw, sheet_name="sources", index=False)
        counts.to_excel(xw, sheet_name="unit_counts", index=False)
        crosswalk.to_excel(xw, sheet_name="nyc_tract_crosswalk", index=False)
        for ws in xw.book.worksheets:
            ws.freeze_panes = "B2"
            for col in ws.columns:
                width = max(len(str(c.value)) if c.value is not None else 0 for c in col[:200])
                ws.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 60)
            ws.auto_filter.ref = ws.dimensions
    print(counts.to_string(index=False))
    print(f"\nWrote {len(df)} rows x {df.shape[1]} cols to {OUT}")


if __name__ == "__main__":
    main()
