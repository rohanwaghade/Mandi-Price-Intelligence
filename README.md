# Mandi Price Intelligence — Sell, Hold, or Move?

An end-to-end data analytics system that helps a Maharashtra farmer decide whether to **sell today, hold, or move produce to another mandi**, based on daily Agmarknet prices, price spreads, volatility, forecasts, and net realisation after transport and commission.

> Status: Day 3 — second Maharashtra pull loaded into the star schema, with analytics and Power BI CSVs refreshed (22 Dec 2026). Findings below are only from data actually pulled and validated.

## Why this project

Maharashtra is India's onion belt, yet prices in producing markets such as Lasalgaon can trade far below consuming markets such as Mumbai. In December 2026, Maharashtra's median modal onion price was reported at ₹2,150/quintal (16 Dec, 48 reporting markets) against a national median of ₹3,500/quintal (18 Dec), while Lasalgaon red onion fell from ₹4,675/quintal (14 Nov) to ₹2,900/quintal (7 Dec). This project turns that spread into a decision.

## Scope (locked)

- **Hero commodity:** Onion — storable, so "hold" is a genuine option.
- **Supporting:** Tomato (highly perishable contrast) and soybean (storable, MSP floor).
- **Mandis:** Lasalgaon, Pimpalgaon Baswant, Nashik, Ahilyanagar, Kopargaon, Pune, Mumbai, Solapur.

## Data source

- Agmarknet daily prices via [data.gov.in](https://data.gov.in), resource `9ef84268-d588-465a-a308-a864a43d0070` ("Current Daily Price of Various Commodities from Various Markets (Mandi)").
- Fields: State, District, Market, Commodity, Variety, Grade, Arrival_Date, Min_Price, Max_Price, Modal_Price (₹/quintal).
- **Known limitation:** this feed has no arrivals quantity, weather, or MSP. Arrivals are a v2 enrichment from MSAMB/Agmarknet reports and will be labelled as such. No arrivals analysis is claimed in v1.
- API key is read from `.env` (`DATA_GOV_IN_API_KEY`) and is never committed.

## Architecture (planned)

```text
data.gov.in Agmarknet API
        │  Python ETL (etl/)
        ▼
data/raw/  →  cleaning & data-quality checks  →  data/processed/
        │
        ▼
PostgreSQL star schema (sql/)  fact_prices · dim_market · dim_commodity · dim_date
        │
        ├── SQL analytics: volatility, moving averages, mandi spreads, seasonality
        ├── Forecasting (models/): naive baseline vs Random Forest, 7/14-day, MAPE
        └── Decision engine: sell / hold / move on net realisation
                ├── Power BI dashboard (dashboard/)
                └── Streamlit app (app/)
```

## Repository layout

| Folder | Purpose |
|---|---|
| `etl/` | Ingestion and cleaning scripts |
| `sql/` | Schema and analytics queries |
| `models/` | Forecasting and decision-engine code |
| `dashboard/` | Power BI files and screenshots |
| `app/` | Streamlit app (`streamlit run app/streamlit_app.py`) |
| `tests/` | Cleaner regression tests (`python -m unittest discover -s tests`) |
| `data/raw/` | Untouched API pulls (git-ignored) |
| `data/processed/` | Cleaned datasets |
| `docs/` | Data dictionary and notes |

## Roadmap (10–14 days)

- Days 1–2: ingestion, cleaning, PostgreSQL star schema
- Days 3–4: SQL analytics, dashboard v1 (soybean + focus-coverage cards), Streamlit skeleton, cleaner regression tests
- Days 5–7: forecasting with honest baselines
- Days 8–9: sell/hold/move decision engine
- Days 10–12: Power BI dashboard + Streamlit app
- Days 13–14: README polish, screenshots, decision memo

## Key findings

**First pull — 20 Dec 2026 (Sunday evening, thin reporting):** Onion 21 rows / 17 markets, Tomato 16 / 16, Soybean 0 reported — later traced to a query-spelling miss: the feed calls it "Soyabean", so filtering on "Soybean" returns zero rows.

- Hero-clean onion (bulb onion only, unit-checked): **9 markets, median modal ₹2,200/quintal**, range ₹1,500 (Bhusaval) – ₹2,600 (Junnar Alephata).
- **₹500/quintal spread inside Pune itself:** Khadiki ₹2,000 vs Pimpri ₹2,350 vs Manjri ₹2,500 — the first real "Move?" signal, before transport/commission.
- Tomato hero-clean: 14 markets, median modal **₹1,200/quintal**.
- Data-quality trap caught: 5 of 21 "onion" rows were Onion Green, three priced ₹6/₹10/₹18 (per-kg/bunch units, not per-quintal). Cleaning now flags non-hero varieties and unit-suspect prices, and analysis runs on `is_hero_clean` only.
- Focus mandis Lasalgaon, Pimpalgaon, Nashik, Kopargaon, Mumbai and Solapur did not report in this pull; coverage is reported alongside every figure.

**Second pull — 22 Dec 2026 (evening):** Onion 51 rows / 43 markets, Tomato 30 rows / 29 markets, Soybean 87 rows / 84 markets (recovered the same evening once the feed's "Soyabean" spelling was found; the cleaner now normalises it to Soybean).

- Hero-clean onion: **26 rows / 25 markets, median modal ₹1,800/quintal**, range ₹900 (APMC Akola) – ₹3,000 (APMC Hingna), a ₹2,100/quintal best–worst spread before transport/commission.
- Vs the 20 Dec pull, the onion median moved ₹2,200/quintal (9 markets) → ₹1,800/quintal (25 markets); like-for-like across 5 matched markets, the median change was −₹300/quintal. Coverage differs sharply between pulls, and with only 2 pull days no trend is claimed.
- Hero-clean tomato: **25 rows / 24 markets, median modal ₹1,250/quintal**, vs ₹1,200/quintal (14 markets) on 20 Dec; like-for-like across 12 matched markets, the median change was +₹25/quintal.
- Pune internal onion spread (hero-clean): ₹750/quintal — Pimpri ₹2,250, Manjri ₹2,200, Moshi ₹1,500.
- Hero-clean soybean: **87 rows across 84 markets, median modal ₹7,250/quintal** (Yellow/FAQ median ₹7,250 across 53 rows; Other/Local ₹7,271 across 32), including Kopargaon ₹7,278, Lasalgaon ₹7,340 and Solapur ₹7,000. No data-quality flags on the soybean rows.
- Data-quality flags on 22 Dec: onion 17 wide-range rows, 8 non-hero (Onion Green) rows and 3 unit-suspect rows; tomato 5 wide-range rows. Headline figures use hero-clean rows only.
- Focus-mandi coverage (hero-clean, across onion/tomato/soybean): **7/8** — Kopargaon, Lasalgaon, Mumbai, Nashik, Pimpalgaon, Pune and Solapur reported; Ahilyanagar missing (its tomato row was wide-range flagged). The feed's "APMC Nasik" spelling is mapped to Nashik in the cleaner.

## Author

Rohan Waghade — M.Sc. Data Science & AI, JSPM University, Pune. Python · SQL · Power BI · Tableau · Excel.
