"""Download the raw data that is NOT redistributed in this repository.

Two sources are kept out of version control (see .gitignore and README):

1. City of Amsterdam, Basisbestand Gebieden Amsterdam (BBGA), Onderzoek en
   Statistiek. No licence is stated for it, so it is not redistributed.
   Used by scripts/ggd_amsterdam_crosscheck.py (GGD direct-survey cross-check).
     -> data/raw/amsterdam/bbga/bbga_kerncijfers_health.json
     -> data/raw/amsterdam/bbga/bbga_indicatoren_definities.json
2. NYCHA Development Data Book (NYC Open Data). Governed by the NYC Open Data
   Terms of Use rather than an open licence; downloaded for context but NOT
   used in any analysis.
     -> data/raw/nyc/nycha_development_data_book.csv

Usage:
  python scripts/fetch_excluded_data.py              # both
  python scripts/fetch_excluded_data.py --only bbga  # just what the analysis needs
  python scripts/fetch_excluded_data.py --out-dir <folder>   # write somewhere else (e.g. to test)

Note: the BBGA API (api.data.amsterdam.nl/v1/bbga) is marked "deprecated" in
the city's dataset metadata. If it disappears, the same tables are published by
Onderzoek en Statistiek at https://onderzoek.amsterdam.nl (BBGA download).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
BBGA = "https://api.data.amsterdam.nl/v1/bbga"
BBGA_INDICATORS = ["WZGEZOND_P", "WZDEPR_P", "WZBEWEEG_P", "WZZWAAR_P", "BEVTOTAAL"]
NYCHA = "https://data.cityofnewyork.us/resource/evjd-dqpz.csv?$limit=50000"


def paged(url: str, key: str) -> list[dict]:
    rows = []
    while url:
        d = requests.get(url, timeout=120).json()
        rows += d["_embedded"][key]
        url = d["_links"].get("next", {}).get("href")
    for r in rows:
        r.pop("_links", None)
    return rows


def fetch_bbga(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    defs = paged(f"{BBGA}/indicatoren_definities/?_format=json&_pageSize=1000", "indicatoren_definities")
    (out / "bbga_indicatoren_definities.json").write_text(json.dumps(defs, ensure_ascii=False), encoding="utf-8")
    vals = []
    for ind in BBGA_INDICATORS:
        vals += paged(f"{BBGA}/kerncijfers/?_format=json&_pageSize=5000&indicatorDefinitieId={ind}", "kerncijfers")
    (out / "bbga_kerncijfers_health.json").write_text(json.dumps(vals, ensure_ascii=False), encoding="utf-8")
    print(f"BBGA: {len(defs)} indicator definitions, {len(vals)} values -> {out}")


def fetch_nycha(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    r = requests.get(NYCHA, timeout=120)
    r.raise_for_status()
    (out / "nycha_development_data_book.csv").write_bytes(r.content)
    print(f"NYCHA Development Data Book: {len(r.content):,} bytes -> {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=["bbga", "nycha"])
    ap.add_argument("--out-dir", type=Path, help="write both outputs here instead of data/raw/...")
    a = ap.parse_args()
    if a.only in (None, "bbga"):
        fetch_bbga(a.out_dir or ROOT / "data" / "raw" / "amsterdam" / "bbga")
    if a.only in (None, "nycha"):
        fetch_nycha(a.out_dir or ROOT / "data" / "raw" / "nyc")


if __name__ == "__main__":
    main()
