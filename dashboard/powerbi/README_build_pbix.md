# Mandi Price Intelligence — build the .pbix in Power BI Desktop

There is no .pbix yet: the dashboard built so far (Day 3) is the HTML
skeleton in `dashboard/index.html`, fed by `dashboard_data.json`.
Power BI was the locked design direction, not a built file.
A .pbix can only be authored/saved by Power BI Desktop (Windows),
so this package gives you everything to create it in ~15 minutes,
then **File > Save As** produces the real `.pbix`.

## 1. Load the data (star schema, 20 Dec pull)
Get Data > Text/CSV, load all four files from `data/`:
- `fact_prices.csv` (37 rows)
- `dim_market.csv` (21 rows)
- `dim_commodity.csv` (8 rows)
- `dim_date.csv` (1 row)

Set types: `date_key` = Date, prices = Decimal Number,
keys and flags = Whole Number.

## 2. Relationships (Model view)
- `fact_prices[market_key]` → `dim_market[market_key]` (many-to-one)
- `fact_prices[commodity_key]` → `dim_commodity[commodity_key]` (many-to-one)
- `fact_prices[date_key]` → `dim_date[date_key]` (many-to-one)
Mark `dim_date` as the date table (Table tools > Mark as date table).

## 3. Measures
Paste the measures from `DAX_measures.dax` (Modeling > New measure).
They already implement the latest-pull-only logic and the
previous-pull comparison fixed on 22 Dec.

## 4. Page 1 — "Sell, Hold, or Move?" (matches dashboard v0)
- Slicer: `dim_commodity[commodity]` (single select, default Onion)
- Cards: Median Modal Price (Latest), Markets Reporting (Latest),
  Spread Best-Worst (Latest), Focus Coverage, Median Change vs Previous
- Bar chart: `dim_market[market_name]` vs modal price,
  filtered to latest date + `is_hero_clean = 1`, sorted descending
  (best-paying market on top)
- Table: market, variety, min / modal / max price, focus_mandi
- Text box: data-quality note — Onion Green excluded from hero onion,
  modal < Rs 100/quintal flagged unit-suspect

## 5. Later pages (need more pulls first)
- Trend: median modal by `dim_date[date_key]` (needs several pulls)
- Volatility: stdev of modal price by market (needs several pulls)
- Focus-mandi spread page once coverage is better than 1/8

## 6. Save and share
File > Save As > `Mandi_Price_Intelligence.pbix`, then it can be
committed to the GitHub repo under `dashboard/` and shown to recruiters.
Refresh: the every-2-days 8 pm pull re-exports these CSVs automatically
(`etl/export_powerbi_csvs.py`, wired into the pull job) and pushes them,
so in Power BI Desktop you only pull the repo and click Refresh.
