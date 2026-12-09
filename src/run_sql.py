"""Run every query in sql/analysis.sql and save each result to outputs/tables/<name>.csv."""
import math
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "water.db"
SQL_PATH = ROOT / "sql" / "analysis.sql"
OUT = ROOT / "outputs" / "tables"


def split_queries(text: str) -> dict[str, str]:
    parts = re.split(r"^-- name:\s*(\w+)\s*$", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    queries = split_queries(SQL_PATH.read_text(encoding="utf-8"))
    with sqlite3.connect(DB_PATH) as con:
        # Older SQLite builds ship without math functions; register them so the SQL runs everywhere.
        con.create_function("POWER", 2, math.pow)
        con.create_function("SQRT", 1, lambda x: math.sqrt(max(x, 0)) if x is not None else None)
        for name, sql in queries.items():
            df = pd.read_sql_query(sql, con)
            df.to_csv(OUT / f"{name}.csv", index=False)
            print(f"\n== {name} ==")
            print(df.to_string(index=False))


if __name__ == "__main__":
    main()
