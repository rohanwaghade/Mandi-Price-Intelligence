"""Clean raw Agmarknet JSON into an analysis-ready CSV + data-quality report.

Input : one or more raw JSON files saved by etl/fetch_agmarknet.py
        (10 fields: State, District, Market, Commodity, Variety, Grade,
         Arrival_Date, Min_Price, Max_Price, Modal_Price — INR/quintal)
Output: data/processed/<name>_clean.csv
        data/processed/<name>_dq_report.md
        data/processed/<name>_reporting_matrix.csv  (market x date, 1 = reported)

Rules (see docs/data_dictionary.md):
- Market variants stay distinct: Lasalgaon != Lasalgaon(Vinchur).
- Varieties/grades are never merged; modal prices are only comparable
  within the same variety + grade.
- Bad rows are flagged, not silently dropped or forward-filled.
- Always report how many markets reported alongside any average.

Usage:
    python etl/clean_agmarknet.py data/raw/agmarknet_maharashtra_onion_*.json
    python etl/clean_agmarknet.py            # defaults to newest file in data/raw/
"""

import argparse
import glob
import json
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "raw"
PROCESSED_DIR = REPO_ROOT / "data" / "processed"

# The 8 focus mandis locked for v1. Matching is by substring so yard
# variants (e.g. "Lasalgaon(Vinchur)", "Pune(Manjri)") are tagged to
# their focus mandi while keeping their own market name.
FOCUS_MANDIS = [
    "Lasalgaon",
    "Pimpalgaon",
    "Nashik",
    "Ahilyanagar",
    "Kopargaon",
    "Pune",
    "Mumbai",
    "Solapur",
]
# Older spellings seen in Agmarknet feeds for the same places.
ALIASES = {
    "Ahmednagar": "Ahilyanagar",
    "Pimpalgaon Baswant": "Pimpalgaon",
    "Nasik": "Nashik",  # feed spells it "APMC Nasik"
}

TEXT_COLS = ["State", "District", "Market", "Commodity", "Variety", "Grade"]
PRICE_COLS = ["Min_Price", "Max_Price", "Modal_Price"]
KEY_COLS = ["Arrival_Date", "Market", "Commodity", "Variety", "Grade"]

# A same-day min-to-max spread wider than this multiple is almost always
# a data-entry error (e.g. min 300 vs max 2,500), not a real market range.
WIDE_RANGE_MULTIPLE = 3.0

# Modal prices below this (INR/quintal) are almost certainly recorded in
# per-kg or per-bunch units (e.g. Onion Green at Rs 6/10/18), not per quintal.
UNIT_SANITY_MIN_MODAL = 100

# Varieties that must never enter hero-commodity analysis. Onion Green is a
# different product (spring onion, often per-bunch pricing), not bulb onion.
NON_HERO_VARIETIES = {"onion green"}

# Commodity spellings in the feed, normalised to the canonical project name.
# Agmarknet calls soybean "Soyabean" — filtering on "Soybean" returns zero
# rows, which is why the 20 and 22 Dec pulls reported no soybean.
COMMODITY_ALIASES = {"soyabean": "Soybean"}


def load_records(paths: list[Path]) -> pd.DataFrame:
    frames = []
    for path in paths:
        records = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(records, dict):  # tolerate a full API payload
            records = records.get("records", [])
        frame = pd.DataFrame(records)
        # The live API returns lowercase keys (state, market, modal_price…);
        # normalise to the documented Title_Case names.
        frame = frame.rename(
            columns={c: c.title() for c in frame.columns if c.islower()}
        )
        frame["source_file"] = path.name
        frames.append(frame)
    if not frames:
        raise SystemExit("No raw JSON files found. Run etl/fetch_agmarknet.py first.")
    frames = [f for f in frames if not f.empty]
    if not frames:
        raise SystemExit("EMPTY_PULL: raw file(s) contained zero records.")
    return pd.concat(frames, ignore_index=True)


def focus_mandi(market: str) -> str | None:
    for alias, canonical in ALIASES.items():
        if alias.lower() in market.lower():
            return canonical
    for name in FOCUS_MANDIS:
        if name.lower() in market.lower():
            return name
    return None


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in TEXT_COLS:
        df[col] = (
            df[col].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
        )
    df["Commodity"] = df["Commodity"].map(
        lambda c: COMMODITY_ALIASES.get(str(c).strip().lower(), c)
    )
    df["Arrival_Date"] = pd.to_datetime(
        df["Arrival_Date"], format="%d/%m/%Y", errors="coerce"
    )
    for col in PRICE_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["focus_mandi"] = df["Market"].fillna("").map(focus_mandi)
    df["is_focus_mandi"] = df["focus_mandi"].notna()
    df["price_range"] = df["Max_Price"] - df["Min_Price"]
    df["spread_pct_of_modal"] = (
        (df["price_range"] / df["Modal_Price"] * 100).round(1)
    )

    df["flag_missing_price"] = df[PRICE_COLS].isna().any(axis=1)
    df["flag_bad_date"] = df["Arrival_Date"].isna()
    df["flag_modal_outside_range"] = (
        (df["Modal_Price"] < df["Min_Price"]) | (df["Modal_Price"] > df["Max_Price"])
    ).fillna(False)
    df["flag_wide_range"] = (
        (df["Max_Price"] > WIDE_RANGE_MULTIPLE * df["Min_Price"])
        & (df["Min_Price"] > 0)
    ).fillna(False)
    df["flag_duplicate_key"] = df.duplicated(subset=KEY_COLS, keep=False)
    df["flag_unit_suspect"] = (df["Modal_Price"] < UNIT_SANITY_MIN_MODAL).fillna(False)
    df["flag_non_hero_variety"] = (
        df["Variety"].fillna("").str.lower().isin(NON_HERO_VARIETIES)
        | df["Commodity"].fillna("").str.lower().isin(NON_HERO_VARIETIES)
    )
    # Hero analysis set: clean rows excluding non-hero varieties/unit suspects.
    df["is_hero_clean"] = ~df[[c for c in df.columns if c.startswith("flag_")]].any(axis=1)

    quality_flags = [c for c in df.columns if c.startswith("flag_") and c != "flag_non_hero_variety"]
    df["is_clean"] = ~df[quality_flags].any(axis=1)
    return df.sort_values(
        ["Arrival_Date", "Market", "Commodity", "Variety"]
    ).reset_index(drop=True)


def dq_report(df: pd.DataFrame, stem: str) -> str:
    flag_cols = [c for c in df.columns if c.startswith("flag_")]
    lines = [
        f"# Data-quality report — {stem}",
        "",
        f"- Rows in: **{len(df)}** · clean rows: **{int(df['is_clean'].sum())}** "
        f"({df['is_clean'].mean():.1%})",
        f"- Date range: {df['Arrival_Date'].min():%Y-%m-%d} to "
        f"{df['Arrival_Date'].max():%Y-%m-%d}",
        f"- Markets reporting: **{df['Market'].nunique()}** "
        f"(focus mandis present: "
        f"{', '.join(sorted(df.loc[df['is_focus_mandi'], 'focus_mandi'].dropna().unique())) or 'none'})",
        f"- Commodities: {', '.join(sorted(df['Commodity'].dropna().unique()))}",
        f"- Varieties: {', '.join(sorted(df['Variety'].dropna().unique()))}",
        "",
        "## Flags (rows can carry more than one)",
        "",
    ]
    for col in flag_cols:
        lines.append(f"- `{col}`: {int(df[col].sum())} rows")
    lines += [
        "",
        "## Markets reporting per day",
        "",
        "| Date | Markets | Focus mandis |",
        "|---|---|---|",
    ]
    per_day = df.groupby("Arrival_Date").agg(
        markets=("Market", "nunique"),
        focus=("focus_mandi", "nunique"),
    )
    for date, row in per_day.iterrows():
        lines.append(f"| {date:%Y-%m-%d} | {row['markets']} | {row['focus']} |")
    lines += [
        "",
        "Reminder: never average modal prices across varieties/grades, and "
        "always show the reporting-market count next to any average. "
        "This feed has no arrivals quantity (v2 enrichment).",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="*", help="Raw JSON file(s); default: newest in data/raw/")
    parser.add_argument("--stem", default=None, help="Output name stem (default: from input)")
    args = parser.parse_args()

    if args.inputs:
        paths = [Path(p) for p in args.inputs]
    else:
        candidates = sorted(glob.glob(str(RAW_DIR / "*.json")))
        if not candidates:
            print("No raw JSON in data/raw/. Run etl/fetch_agmarknet.py first.",
                  file=sys.stderr)
            return 1
        paths = [Path(candidates[-1])]

    stem = args.stem or paths[0].stem.replace("agmarknet_", "")
    df = clean(load_records(paths))

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    clean_path = PROCESSED_DIR / f"{stem}_clean.csv"
    report_path = PROCESSED_DIR / f"{stem}_dq_report.md"
    matrix_path = PROCESSED_DIR / f"{stem}_reporting_matrix.csv"

    df.to_csv(clean_path, index=False)
    report_path.write_text(dq_report(df, stem), encoding="utf-8")
    matrix = (
        df.assign(reported=1)
        .pivot_table(index="Market", columns="Arrival_Date",
                     values="reported", aggfunc="max", fill_value=0)
    )
    matrix.to_csv(matrix_path)

    print(f"Rows: {len(df)}  clean: {int(df['is_clean'].sum())}  "
          f"markets: {df['Market'].nunique()}  "
          f"focus-mandi rows: {int(df['is_focus_mandi'].sum())}")
    for path in (clean_path, report_path, matrix_path):
        print(f"  wrote {path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
