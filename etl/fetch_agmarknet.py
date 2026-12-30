"""Fetch daily mandi prices from Agmarknet via data.gov.in.

Resource: Current Daily Price of Various Commodities from Various Markets (Mandi)
Resource ID: 9ef84268-d588-465a-a308-a864a43d0070

Each record has 10 fields: State, District, Market, Commodity, Variety,
Grade, Arrival_Date, Min_Price, Max_Price, Modal_Price (INR/quintal).
Note: this feed has NO arrivals quantity — see README.

Usage:
    1. Register for a free API key at https://data.gov.in
    2. Copy .env.example to .env and set DATA_GOV_IN_API_KEY
    3. python etl/fetch_agmarknet.py --state Maharashtra --commodity Onion

Raw JSON is saved untouched under data/raw/ with a timestamp.
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
ENDPOINT = f"https://api.data.gov.in/resource/{RESOURCE_ID}"
PAGE_SIZE = 10  # larger pages returned 502s from this API (verified Dec 2026)

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "raw"


def fetch(api_key: str, filters: dict) -> list[dict]:
    """Pull all pages for the given filters and return the records."""
    records: list[dict] = []
    offset = 0
    while True:
        params = {
            "api-key": api_key,
            "format": "json",
            "limit": PAGE_SIZE,
            "offset": offset,
        }
        for key, value in filters.items():
            params[f"filters[{key}]"] = value

        response = requests.get(ENDPOINT, params=params, timeout=60,
                                headers={"User-Agent": "Mozilla/5.0"})
        if not response.ok:
            print(f"API error {response.status_code}: {response.text[:300]}")
        response.raise_for_status()
        payload = response.json()

        batch = payload.get("records", [])
        records.extend(batch)
        total = int(payload.get("total", len(records)))
        print(f"  fetched {len(records)}/{total} records")

        if len(records) >= total or not batch:
            break
        offset += PAGE_SIZE

    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", default="Maharashtra")
    parser.add_argument("--commodity", default="Onion")
    args = parser.parse_args()

    load_dotenv(REPO_ROOT / ".env")
    api_key = os.getenv("DATA_GOV_IN_API_KEY")
    if not api_key or api_key == "your_key_here":
        print(
            "Missing DATA_GOV_IN_API_KEY. Register free at https://data.gov.in, "
            "then copy .env.example to .env and add your key.",
            file=sys.stderr,
        )
        return 1

    filters = {"state": args.state, "commodity": args.commodity}
    print(f"Fetching {args.commodity} prices for {args.state} ...")
    records = fetch(api_key, filters)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = f"{args.state}_{args.commodity}".lower().replace(" ", "_")
    out_path = RAW_DIR / f"agmarknet_{slug}_{stamp}.json"
    out_path.write_text(json.dumps(records, indent=2), encoding="utf-8")

    markets = sorted({r.get("market", r.get("Market", "?")) for r in records})
    print(f"Saved {len(records)} records to {out_path.relative_to(REPO_ROOT)}")
    print(f"Markets reporting ({len(markets)}): {', '.join(markets)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
