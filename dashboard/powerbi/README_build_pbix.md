# Mandi Price Intelligence — build the .pbix in Power BI Desktop

Built 31 Dec 2026 in Power BI Desktop: Page 1 "Sell, Hold, or Move?"
(cards, best-paying markets bar, market table) and Page 2 "Trend & MSP"
(median trend line, soybean MSP Rs 5,708/quintal, premium card).
Data loads directly from GitHub raw URLs (Get Data > Web), so Refresh
pulls the latest auto-pull CSVs. Dark tech theme: `mandi_theme.json`
(View > Themes > Browse for themes, apply before adding visuals).
Note: dim_date has pull-day gaps, so it cannot be marked as a date table.

## 1. Load the data (star schema)
Get Data > Web, load all four CSVs from GitHub raw URLs under
`dashboard/powerbi/data/` (fact_prices, dim_market, dim_commodity, dim_date).

Set types: `date_key` = Date, prices = Decimal Number,
keys and flags = Whole Number.

## 2. Relationships (Model view)
- `fact_prices[market_key]` → `dim_market[market_key]` (many-to-one)
- `fact_prices[commodity_key]` → `dim_commodity[commodity_key]` (many-to-one)
- `fact_prices[date_key]` → `dim_date[date_key]` (many-to-one)
Do not mark dim_date as a date table: pull days have gaps.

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
