#!/usr/bin/env bash
# Automated mandi pull, run by GitHub Actions (.github/workflows/mandi-pull.yml).
# Requires DATA_GOV_IN_API_KEY in the environment (repo secret in Actions).
set -e
export TZ=Asia/Kolkata
DATE=$(date +%Y%m%d)
echo "Pull date (IST): $DATE"
if [ -z "$DATA_GOV_IN_API_KEY" ]; then echo "ERROR: DATA_GOV_IN_API_KEY secret is empty/missing"; exit 1; fi
echo "API key secret present (length ${#DATA_GOV_IN_API_KEY})"
pip install -q pandas requests python-dotenv
python etl/fetch_agmarknet.py --state Maharashtra --commodity Onion
python etl/fetch_agmarknet.py --state Maharashtra --commodity Tomato
python etl/fetch_agmarknet.py --state Maharashtra --commodity Soyabean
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
