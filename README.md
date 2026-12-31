# Mandi Price Intelligence — Sell, Hold, or Move?

An end-to-end data analytics system that helps a Maharashtra farmer decide whether to **sell today, hold, or move produce to another mandi**, based on daily Agmarknet prices, price spreads, volatility, forecasts, and net realisation after transport and commission.

> **Status:** Core build complete (Day 10, 29 Dec 2026). Pull #6 landed 30 Dec 2026 (onion median ₹1,850/quintal across 26 markets, matched-market change ₹0 vs 28 Dec; tomato ₹1,300 across 20 markets, matched +₹100; soybean pull failed that evening with data.gov.in 500/504 errors, so the latest soybean figure remains 28 Dec); pulls continue every 2 days at 8 pm IST. **Live dashboard: https://rohanwaghade.github.io/Mandi-Price-Intelligence/** (GitHub Pages, auto-updates after every pull push; verified live 29 Dec 2026). Power BI dashboard built 31 Dec 2026 (2 pages: Sell/Hold/Move + Trend & MSP, dark tech theme in `dashboard/powerbi/mandi_theme.json`, Sell/Hold/Move signal card on both dashboards (MOVE when best market pays 15%+ over median, else SELL/HOLD from median change vs previous pull; indicative, net-of-transport check required), data loads from GitHub raw URLs so Refresh pulls the latest auto-pull CSVs). GitHub Actions auto-pull verified working 31 Dec 2026 (every 2 days 8 pm IST, thin-pull guard so partial morning data never blanks the dashboard). Findings below are only from data actually pulled and validated.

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

## Architecture

```text
data.gov.in Agmarknet API
        │  Python ETL (etl/)
        ▼
data/raw/  →  cleaning & data-quality checks  →  data/processed/
        │
        ▼
Star schema (SQLite mirror + SQL in sql/)  fact_prices · dim_market · dim_commodity · dim_date
        │
        ├── SQL analytics: volatility, moving averages, mandi spreads, seasonality
        ├── Forecasting baselines (etl/forecast.py): naive / moving average / trend, backtest MAE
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
| `tests/` | Cleaner + MSP benchmark regression tests (`python -m unittest discover -s tests`) |
| `data/raw/` | Untouched API pulls (git-ignored) |
| `data/processed/` | Cleaned datasets |
| `docs/` | Data dictionary and notes |

## Roadmap (10–14 days)

- Days 1–2: ingestion, cleaning, star schema
- Days 3–4: SQL analytics, dashboard v1 (soybean + focus-coverage cards), Streamlit skeleton, cleaner regression tests
- Day 5: soybean MSP benchmark, SQL analytics v2 (focus-mandi table, variety comparison), dashboard v2
- Day 6: price-history table across pull days (descriptive only, gaps shown, no trend claimed), focus-mandi reporting-reliability score, dashboard v3, analytics v3, 18 tests
- Day 8: momentum/volatility engine (`etl/momentum.py`) + Sell/Hold/Move signal rules, guarded below 5 pull days so no trend is claimed early; activates automatically at pull #5; 29 tests
- Day 7: net-realisation calculator (`etl/net_realisation.py`) — transport/commission/deduction-adjusted net price, MOVE/STAY verdict and break-even modal price, wired into the Streamlit app; 24 tests
- Day 9: forecasting baselines (`etl/forecast.py` — naive, 3-pull moving average, linear trend, each with backtest MAE and caveat) and the real Sell/Hold/Move signal wired into the Streamlit app; 35 tests
- Day 10: wrap-up — README findings from 5 pull days, interview cheat-sheet, resume bullets; core complete. Remaining: Power BI `.pbix` in Desktop (owner step, parked by choice); GitHub Pages enabled by owner 29 Dec 2026

## Findings after 5 pull days (20–28 Dec 2026)

- **Headline medians move with coverage; matched markets tell the truth.** Onion headline rose ₹1,675 → ₹1,825/quintal on 28 Dec (+9.0%), yet the 11 markets present in both pulls changed ₹0 — the "rise" was which mandis reported. Every comparison in this project therefore shows matched-market change beside the headline.
- **Soybean trades well above MSP.** 28 Dec median ₹7,312/quintal (77 markets) is +28.1% over the ₹5,708/quintal MSP (Soybean Yellow, KMS 2026–27); 77/78 rows above the floor. Modal price is not net realisation after moisture, transport and commission.
- **Momentum is flat, volatility differs.** At 5 pull days: onion/tomato/soybean all flat on matched markets; volatility onion ₹127, tomato ₹11, soybean ₹25/quintal — onion is the risk crop, soybean the stable one.
- **Reporting reliability is a finding, not a footnote.** Pune reported 5/5 pull days; Lasalgaon/Mumbai/Nashik 4/5; Ahilyanagar 0/5. Any "Maharashtra price" that hides coverage is misleading.
- **Forecast baselines stay humble.** Best backtest: onion naive (MAE ₹181), tomato 3-pull moving average (MAE ₹60), soybean moving average (MAE ₹51). Reference only, not predictions.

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
- Hero-clean soybean: **87 rows across 84 markets, median modal ₹7,250/quintal** (hero-clean variety medians: Yellow ₹7,231 across 54 markets/55 rows; Other ₹7,270 across 32 markets), including Kopargaon ₹7,278, Lasalgaon ₹7,340 and Solapur ₹7,000. No data-quality flags on the soybean rows.
- **Soybean vs MSP (Day 5 benchmark):** MSP for Soybean (Yellow), Kharif Marketing Season 2026–27, is ₹5,708/quintal (CCEA/PIB, 13 May 2026). The 22 Dec median ₹7,250/quintal sits **₹1,542 (+27.0%) above MSP**, with 86/87 rows (98.9%) above the floor; focus mandis Lasalgaon +28.6%, Kopargaon +27.5%, Solapur +22.6%. Modal price is not net realisation after moisture, transport and commission, and one pull day is not a trend.
- Data-quality flags on 22 Dec: onion 17 wide-range rows, 8 non-hero (Onion Green) rows and 3 unit-suspect rows; tomato 5 wide-range rows. Headline figures use hero-clean rows only.
- Focus-mandi coverage (hero-clean, across onion/tomato/soybean): **7/8** — Kopargaon, Lasalgaon, Mumbai, Nashik, Pimpalgaon, Pune and Solapur reported; Ahilyanagar missing (its tomato row was wide-range flagged). The feed's "APMC Nasik" spelling is mapped to Nashik in the cleaner.

**Third pull — 24 Dec 2026 (evening):** Onion 63 rows / 49 markets, Tomato 31 rows / 30 markets, Soybean 83 rows / 83 markets.

- Hero-clean onion: **28 rows / 24 markets, median modal ₹1,650/quintal**, range ₹900 (APMC Dhule) – ₹3,000 (APMC Hingna), a ₹2,100/quintal best–worst spread before transport/commission. Vs 22 Dec, the median moved ₹1,800/quintal (25 markets) → ₹1,650/quintal (24 markets), −₹150 (−8.3%); like-for-like across 18 matched markets, the median change was −₹175/quintal. With only 3 pull days, no trend is claimed.
- Pune internal onion spread (hero-clean) narrowed to ₹150/quintal — Manjri ₹2,000, APMC Pune ₹1,900, Pimpri ₹1,850 (3 markets).
- Hero-clean tomato: **26 rows / 25 markets, median modal ₹1,100/quintal**, vs ₹1,250/quintal (24 markets) on 22 Dec, −₹150 (−12.0%); like-for-like across 18 matched markets, the median change was ₹0/quintal, so the headline move reflects which markets reported, not a matched-market fall.
- Hero-clean soybean: **83 rows across 83 markets, median modal ₹7,200/quintal** (Yellow ₹7,220 across 51 markets; Other ₹7,200 across 32 markets), vs ₹7,250/quintal (84 markets) on 22 Dec, −₹50 (−0.7%); like-for-like across 59 matched markets, the median change was −₹5/quintal. No data-quality flags on the soybean rows.
- **Soybean vs MSP:** the 24 Dec median ₹7,200/quintal sits **₹1,492 (+26.1%) above MSP** of ₹5,708/quintal (Soybean Yellow, Kharif Marketing Season 2026–27, CCEA/PIB, 13 May 2026), with 83/83 rows (100.0%) above the floor; focus mandis Lasalgaon +29.0% (2 markets), Solapur +25.1% (1 market), Kopargaon +24.6% (1 market). Modal price is not net realisation after moisture, transport and commission.
- Data-quality flags on 24 Dec: onion 23 wide-range rows, 8 non-hero (Onion Green) rows, 4 duplicate-key rows and 3 unit-suspect rows; tomato 5 wide-range rows. Headline figures use hero-clean rows only.
- Focus-mandi coverage (hero-clean, across onion/tomato/soybean): **7/8** — Kopargaon, Lasalgaon, Mumbai, Nashik, Pimpalgaon, Pune and Solapur reported; Ahilyanagar missing.

**Fourth pull — 26 Dec 2026 (evening):** Onion 32 rows / 27 markets, Tomato 22 rows / 21 markets, Soybean 60 rows / 60 markets.

- Hero-clean onion: **18 rows / 16 markets, median modal ₹1,675/quintal**, range ₹900 (APMC Dhule) – ₹3,000 (APMC Vaduj), a ₹2,100/quintal best–worst spread before transport/commission. Vs 24 Dec, the median moved ₹1,650/quintal (24 markets) → ₹1,675/quintal (16 markets), +₹25 (+1.5%); like-for-like across 14 matched markets, the median change was ₹0/quintal. With only 4 pull days, no trend is claimed.
- Hero-clean tomato: **22 rows / 21 markets, median modal ₹1,250/quintal**, vs ₹1,100/quintal (25 markets) on 24 Dec, +₹150 (+13.6%); like-for-like across 17 matched markets, the median change was ₹0/quintal, so the headline move reflects which markets reported, not a matched-market rise.
- Hero-clean soybean: **60 rows across 60 markets, median modal ₹7,250/quintal** (Yellow ₹7,265 across 36 markets; Other ₹7,250 across 24 markets), vs ₹7,200/quintal (83 markets) on 24 Dec, +₹50 (+0.7%); like-for-like across 42 matched markets, the median change was +₹50/quintal. No data-quality flags on the soybean or tomato rows.
- **Soybean vs MSP:** the 26 Dec median ₹7,250/quintal sits **₹1,542 (+27.0%) above MSP** of ₹5,708/quintal (Soybean Yellow, Kharif Marketing Season 2026–27, CCEA/PIB, 13 May 2026), with 60/60 rows (100.0%) above the floor; Kopargaon, the only focus mandi with hero-clean soybean in this pull, was +26.9% (1 market). Modal price is not net realisation after moisture, transport and commission.
- Data-quality flags on 26 Dec: onion 10 wide-range rows, 4 non-hero (Onion Green) rows and 1 unit-suspect row. Headline figures use hero-clean rows only.
- Focus-mandi coverage (hero-clean, across onion/tomato/soybean): **5/8** — Kopargaon, Lasalgaon, Mumbai, Nashik and Pune reported; Pimpalgaon, Ahilyanagar and Solapur missing from hero-clean (Pimpalgaon and Solapur onion rows were present in the raw pull but wide-range flagged). Reporting reliability across 4 pull days: Pune 4/4; Kopargaon, Lasalgaon, Mumbai and Nashik 3/4; Pimpalgaon and Solapur 2/4; Ahilyanagar 0/4.

**Fifth pull — 28 Dec 2026 (evening):** Onion 50 rows / 43 markets, Tomato 26 rows / 25 markets, Soybean 78 rows / 77 markets.

- Hero-clean onion: **23 rows / 22 markets, median modal ₹1,825/quintal**, range ₹1,150 (APMC Chattrapati Sambhajinagar) – ₹4,000 (APMC Karad, Halva), a ₹2,850/quintal best–worst spread before transport/commission. Vs 26 Dec, the median moved ₹1,675/quintal (16 markets) → ₹1,825/quintal (22 markets), +₹150 (+9.0%); like-for-like across 11 matched markets, the median change was ₹0/quintal, so the headline rise reflects which markets reported, not a matched-market rise.
- Hero-clean tomato: **20 rows / 19 markets, median modal ₹1,200/quintal**, vs ₹1,250/quintal (21 markets) on 26 Dec, −₹50 (−4.0%); like-for-like across 15 matched markets, the median change was ₹0/quintal.
- Hero-clean soybean: **78 rows across 77 markets, median modal ₹7,312/quintal** (Yellow ₹7,325 across 52 markets/53 rows; Other ₹7,284 across 25 markets), vs ₹7,250/quintal (60 markets) on 26 Dec, +₹62 (+0.8%); like-for-like across 35 matched markets, the median change was ₹0/quintal. No data-quality flags on the soybean rows.
- **Soybean vs MSP:** the 28 Dec median ₹7,312/quintal sits **₹1,604 (+28.1%) above MSP** of ₹5,708/quintal (Soybean Yellow, Kharif Marketing Season 2026–27, CCEA/PIB, 13 May 2026), with 77/78 rows (98.7%) above the floor; focus mandis Lasalgaon +31.4% (3 markets), Solapur +28.8% (1 market). Modal price is not net realisation after moisture, transport and commission.
- **Momentum (5 pull days, indicative only):** all three crops flat on the latest matched-market change (₹0/quintal); two-pull momentum onion ₹0, tomato ₹0, soybean +₹50; volatility onion ₹127, tomato ₹11, soybean ₹25.
- Data-quality flags on 28 Dec: onion 21 wide-range rows, 6 non-hero (Onion Green) rows, 2 duplicate-key rows and 2 unit-suspect rows; tomato 6 wide-range rows. Headline figures use hero-clean rows only.
- Focus-mandi coverage (hero-clean, across onion/tomato/soybean): **6/8** — Lasalgaon, Mumbai, Nashik, Pimpalgaon, Pune and Solapur reported; Ahilyanagar and Kopargaon missing from hero-clean. Reporting reliability across 5 pull days: Pune 5/5; Lasalgaon, Mumbai and Nashik 4/5; Kopargaon, Pimpalgaon and Solapur 3/5; Ahilyanagar 0/5.

## Author

Rohan Waghade — M.Sc. Data Science & AI, JSPM University, Pune. Python · SQL · Power BI · Tableau · Excel.
