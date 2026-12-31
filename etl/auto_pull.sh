#!/usr/bin/env bash
# Automated mandi pull, run by GitHub Actions (.github/workflows/mandi-pull.yml).
# Requires DATA_GOV_IN_API_KEY in the environment (repo secret in Actions).
set -e
export TZ=Asia/Kolkata
DATE=$(date +%Y%m%d)
export DATE
echo "Pull date (IST): $DATE"
if [ -z "$DATA_GOV_IN_API_KEY" ]; then echo "ERROR: DATA_GOV_IN_API_KEY secret is empty/missing"; exit 1; fi
echo "API key secret present (length ${#DATA_GOV_IN_API_KEY})"
pip install -q pandas requests python-dotenv
python etl/fetch_agmarknet.py --state Maharashtra --commodity Onion
python etl/fetch_agmarknet.py --state Maharashtra --commodity Tomato
python etl/fetch_agmarknet.py --state Maharashtra --commodity Soyabean

# Thin-pull guard: a morning/partial pull (mandis not yet reporting) must not
# overwrite the dashboard. Evening pulls return 100+ rows across crops.
TOTAL=$(python - <<'PYEOF'
import glob, json, os
total = 0
for f in glob.glob(f"data/raw/agmarknet_maharashtra_*_{os.environ.get('DATE','')}*.json"):
    try:
        d = json.load(open(f))
        total += len(d.get('records', d if isinstance(d, list) else []))
    except Exception:
        pass
print(total)
PYEOF
)
echo "Fetched records today: $TOTAL"
if [ "$TOTAL" -lt 20 ]; then
  echo "Thin pull (<20 records) - skipping clean/analytics/commit to protect dashboard."
  exit 0
fi

for f in data/raw/agmarknet_maharashtra_onion_*.json; do
  python etl/clean_agmarknet.py "$f" --stem "maharashtra_onion_${DATE}" || echo "Skipping empty onion pull"
done
for f in data/raw/agmarknet_maharashtra_tomato_*.json; do
  python etl/clean_agmarknet.py "$f" --stem "maharashtra_tomato_${DATE}" || echo "Skipping empty tomato pull"
done
for f in data/raw/agmarknet_maharashtra_soyabean_*.json; do
  python etl/clean_agmarknet.py "$f" --stem "maharashtra_soybean_${DATE}" || echo "Skipping empty soybean pull"
done
python etl/load_star_schema.py
python etl/run_analytics.py
python etl/export_powerbi_csvs.py
python -m unittest discover -s tests
git config user.name "mandi-pull-bot"
git config user.email "actions@github.com"
git add data/processed dashboard/dashboard_data.json docs/day3_analytics.md dashboard/powerbi/data
if git diff --cached --quiet; then
  echo "No changes to commit."
else
  git commit -m "Automated mandi pull $(date +%F): refresh processed data, analytics, dashboard, Power BI CSVs"
  git push
fi
