"""Export the star schema to dashboard/powerbi/data/*.csv.

Run after etl/load_star_schema.py on every pull so the Power BI
package never goes stale: Power BI Desktop then just needs Refresh
against the refreshed CSVs (no manual replace step).

Usage: python3 etl/export_powerbi_csvs.py
"""
import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "mandi.db"
OUT = ROOT / "dashboard" / "powerbi" / "data"

TABLES = {
    "fact_prices": "date_key, market_key, commodity_key",
    "dim_market": "market_key",
    "dim_commodity": "commodity_key",
    "dim_date": "date_key",
}


def main() -> int:
    if not DB.exists():
        print(f"missing {DB} — run etl/load_star_schema.py first", file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    try:
        for table, order in TABLES.items():
            cur = con.execute(f"SELECT * FROM {table} ORDER BY {order}")
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            path = OUT / f"{table}.csv"
            with path.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.writer(fh, lineterminator="\n")
                writer.writerow(cols)
                for row in rows:
                    writer.writerow("" if v is None else v for v in row)
            print(f"{path.relative_to(ROOT)}: {len(rows)} rows")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
