"""Load the raw CSV files into a SQLite database with tidy (long) tables.

Tables
------
regions              region_en, region_ar, population_share_2022_pct
per_capita           region_en, year, lpcd            (2009-2018, GASTAT)
per_capita_2022      region_en, lpcd                  (2022, MEWA yearbook via Alzahrani & Tawfik 2025)
sector_consumption   sector, year, million_m3         (2010-2018, GASTAT / MEWA)
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "processed" / "water.db"


def load():
    wide = pd.read_csv(RAW / "per_capita_by_region_2009_2018.csv")
    per_capita = wide.melt(
        id_vars=["region_en", "region_ar"], var_name="year", value_name="lpcd"
    )
    per_capita["year"] = per_capita["year"].astype(int)

    regions = (
        wide[["region_en", "region_ar"]]
        .merge(pd.read_csv(RAW / "population_share_2022.csv"), on="region_en", how="left")
        .rename(columns={"population_share_pct": "population_share_2022_pct"})
    )

    sector = pd.read_csv(RAW / "consumption_by_sector_2010_2018.csv").melt(
        id_vars="sector", var_name="year", value_name="million_m3"
    )
    sector["year"] = sector["year"].astype(int)

    pc2022 = pd.read_csv(RAW / "per_capita_by_region_2022.csv").rename(
        columns={"lpcd_2022": "lpcd"}
    )
    return regions, per_capita[["region_en", "year", "lpcd"]], pc2022, sector


def main():
    regions, per_capita, pc2022, sector = load()
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    DB_PATH.unlink(missing_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        regions.to_sql("regions", con, index=False)
        per_capita.to_sql("per_capita", con, index=False)
        pc2022.to_sql("per_capita_2022", con, index=False)
        sector.to_sql("sector_consumption", con, index=False)
        con.execute("CREATE INDEX idx_pc ON per_capita(region_en, year)")
    print(f"Built {DB_PATH.relative_to(ROOT)}: "
          f"{len(per_capita)} per-capita rows, {len(sector)} sector rows")


if __name__ == "__main__":
    main()
