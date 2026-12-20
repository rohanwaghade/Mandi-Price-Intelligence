# Mandi Price Intelligence — Sell, Hold, or Move?

An end-to-end data analytics system that helps a Maharashtra farmer decide whether to **sell today, hold, or move produce to another mandi**, based on daily Agmarknet prices, price spreads, volatility, forecasts, and net realisation after transport and commission.

> Status: Day 1 — repository scaffold and ingestion setup (20 Dec 2026). Findings will be added only from data actually pulled and validated.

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
| `app/` | Streamlit app |
| `data/raw/` | Untouched API pulls (git-ignored) |
| `data/processed/` | Cleaned datasets |
| `docs/` | Data dictionary and notes |

## Roadmap (10–14 days)

- Days 1–2: ingestion, cleaning, PostgreSQL star schema
- Days 3–4: SQL analytics
- Days 5–7: forecasting with honest baselines
- Days 8–9: sell/hold/move decision engine
- Days 10–12: Power BI dashboard + Streamlit app
- Days 13–14: README polish, screenshots, decision memo

## Key findings

Coming — after the first validated data pull.

## Author

Rohan Waghade — M.Sc. Data Science & AI, JSPM University, Pune. Python · SQL · Power BI · Tableau · Excel.
