"""Fetch NYC census-tract ACS 5-year controls without a Census API key.

The Census API now requires a key, so this streams the Census Bureau's public
summary files and keeps only rows for the five NYC counties.

* 2018-2022 wave (2020 tract boundaries): table-based summary files, one
  nationwide pipe-delimited file per table, streamed line by line.
* 2015-2019 wave (2010 tract boundaries): the sequence-based New York state
  tract file (zip, ~265 MB), downloaded to a temp dir, subset, then deleted.

Output: data/raw/nyc/acs5_<year>_nyc_tracts.csv (one row per tract, columns
named <TABLE>_E<NNN> as in the table-based files).

Usage: python scripts/fetch_acs_nyc.py
"""
from __future__ import annotations

import csv
import io
import shutil
import tempfile
import zipfile
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "nyc"
NYC_COUNTIES = ("36005", "36047", "36061", "36081", "36085")
TABLES = ["B01003", "B25001", "B19013", "C17002", "B01001", "B03002", "B11001"]


def fetch_2022() -> pd.DataFrame:
    base = "https://www2.census.gov/programs-surveys/acs/summary_file/2022/table-based-SF/data/5YRData"
    prefixes = tuple(f"1400000US{c}" for c in NYC_COUNTIES)
    merged: pd.DataFrame | None = None
    for t in TABLES:
        url = f"{base}/acsdt5y2022-{t.lower()}.dat"
        with requests.get(url, stream=True, timeout=600) as r:
            r.raise_for_status()
            r.encoding = "utf-8"
            lines = r.iter_lines(decode_unicode=True)
            header = next(lines).split("|")
            rows = [ln.split("|") for ln in lines if ln.startswith(prefixes)]
        df = pd.DataFrame(rows, columns=header)
        keep = ["GEO_ID"] + [c for c in df.columns if "_E" in c]
        df = df[keep]
        print(f"2022 {t}: {len(df)} tracts")
        merged = df if merged is None else merged.merge(df, on="GEO_ID", how="outer")
    assert merged is not None
    merged.insert(0, "GEOID", merged["GEO_ID"].str[-11:])
    return merged


def fetch_2019() -> pd.DataFrame:
    base = "https://www2.census.gov/programs-surveys/acs/summary_file/2019"
    lookup = pd.read_csv(
        f"{base}/documentation/user_tools/ACS_5yr_Seq_Table_Number_Lookup.txt",
        dtype=str, encoding="latin-1",
    )
    lookup.columns = [c.strip() for c in lookup.columns]
    tmp = Path(tempfile.mkdtemp())
    try:
        zpath = tmp / "ny.zip"
        with requests.get(f"{base}/data/5_year_by_state/NewYork_Tracts_Block_Groups_Only.zip",
                          stream=True, timeout=1200) as r:
            r.raise_for_status()
            with open(zpath, "wb") as f:
                shutil.copyfileobj(r.raw, f, length=1 << 20)
        z = zipfile.ZipFile(zpath)
        names = z.namelist()
        geo_name = next(n for n in names if n.lower().startswith("g20195ny") and n.lower().endswith(".csv"))
        geo = pd.read_csv(z.open(geo_name), header=None, dtype=str, encoding="latin-1")
        # Geography file: col 4 = LOGRECNO, col 2 = SUMLEVEL, col 48 = GEOID
        geo = geo[[2, 4, 48]].rename(columns={2: "SUMLEVEL", 4: "LOGRECNO", 48: "GEO_ID"})
        geo = geo[(geo.SUMLEVEL == "140") & geo.GEO_ID.str[-11:].str.startswith(NYC_COUNTIES)]
        out = geo[["LOGRECNO", "GEO_ID"]].copy()

        for t in TABLES:
            rows = lookup[lookup["Table ID"] == t]
            seq = int(rows["Sequence Number"].iloc[0])
            # cells have a numeric "Line Number"; the header row has the start position
            start = int(rows["Start Position"].dropna().iloc[0])
            cells = rows[rows["Line Number"].notna() & ~rows["Line Number"].str.contains(r"\.", na=False)]
            cells = cells[cells["Line Number"].str.strip().str.isdigit()]
            ncell = len(cells)
            fname = next(n for n in names if n.lower() == f"e20195ny{seq:04d}000.txt")
            est = pd.read_csv(z.open(fname), header=None, dtype=str, encoding="latin-1")
            # cols 0-5 = FILEID, FILETYPE, STUSAB, CHARITER, SEQUENCE, LOGRECNO
            sub = est[[5] + list(range(start - 1, start - 1 + ncell))]
            sub.columns = ["LOGRECNO"] + [f"{t}_E{int(n):03d}" for n in cells["Line Number"]]
            out = out.merge(sub, on="LOGRECNO", how="left")
            print(f"2019 {t}: seq {seq}, {ncell} cells")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out.insert(0, "GEOID", out["GEO_ID"].str[-11:])
    return out.drop(columns="LOGRECNO")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fetch_2022().to_csv(OUT / "acs5_2022_nyc_tracts.csv", index=False, quoting=csv.QUOTE_MINIMAL)
    fetch_2019().to_csv(OUT / "acs5_2019_nyc_tracts.csv", index=False, quoting=csv.QUOTE_MINIMAL)


if __name__ == "__main__":
    main()
