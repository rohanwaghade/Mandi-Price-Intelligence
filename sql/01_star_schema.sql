-- Mandi Price Intelligence — PostgreSQL star schema (v1)
-- Grain of fact_prices: one row per market x commodity x variety x grade x day.
-- Prices are INR per quintal. This feed has NO arrivals quantity;
-- arrivals arrive as a v2 enrichment and get their own column then,
-- never back-filled with invented numbers.

CREATE TABLE IF NOT EXISTS dim_date (
    date_key        DATE PRIMARY KEY,
    day             SMALLINT NOT NULL,
    month           SMALLINT NOT NULL,
    month_name      TEXT     NOT NULL,
    year            SMALLINT NOT NULL,
    week_of_year    SMALLINT NOT NULL,
    day_of_week     SMALLINT NOT NULL,  -- 0 = Monday (PostgreSQL ISODOW - 1)
    is_weekend      BOOLEAN  NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_market (
    market_key      SERIAL PRIMARY KEY,
    market_name     TEXT NOT NULL,      -- as reported; variants stay distinct
    district        TEXT,
    state           TEXT NOT NULL DEFAULT 'Maharashtra',
    focus_mandi     TEXT,               -- one of the 8 v1 mandis, else NULL
    is_focus_mandi  BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (market_name, district, state)
);

CREATE TABLE IF NOT EXISTS dim_commodity (
    commodity_key   SERIAL PRIMARY KEY,
    commodity       TEXT NOT NULL,      -- Onion (hero) / Tomato / Soybean
    variety         TEXT NOT NULL,      -- e.g. Red / Pole / Local — never merged
    grade           TEXT NOT NULL,
    is_hero         BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (commodity, variety, grade)
);

CREATE TABLE IF NOT EXISTS fact_prices (
    date_key        DATE    NOT NULL REFERENCES dim_date (date_key),
    market_key      INTEGER NOT NULL REFERENCES dim_market (market_key),
    commodity_key   INTEGER NOT NULL REFERENCES dim_commodity (commodity_key),
    min_price       NUMERIC(10, 2),
    max_price       NUMERIC(10, 2),
    modal_price     NUMERIC(10, 2),
    price_range     NUMERIC(10, 2),
    spread_pct_of_modal NUMERIC(6, 1),
    -- Data-quality flags from etl/clean_agmarknet.py; flagged rows are
    -- loaded and excluded in analysis views, never silently dropped.
    flag_missing_price       BOOLEAN NOT NULL DEFAULT FALSE,
    flag_modal_outside_range BOOLEAN NOT NULL DEFAULT FALSE,
    flag_wide_range          BOOLEAN NOT NULL DEFAULT FALSE,
    flag_duplicate_key       BOOLEAN NOT NULL DEFAULT FALSE,
    flag_unit_suspect        BOOLEAN NOT NULL DEFAULT FALSE,
    flag_non_hero_variety    BOOLEAN NOT NULL DEFAULT FALSE,
    is_hero_clean   BOOLEAN NOT NULL DEFAULT TRUE,
    is_clean        BOOLEAN NOT NULL DEFAULT TRUE,
    source_file     TEXT,
    loaded_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (date_key, market_key, commodity_key)
);

CREATE INDEX IF NOT EXISTS idx_fact_prices_commodity_date
    ON fact_prices (commodity_key, date_key);
CREATE INDEX IF NOT EXISTS idx_fact_prices_market_date
    ON fact_prices (market_key, date_key);

-- Analysis-ready view: clean rows only, with the reporting-market count
-- every average must be shown alongside.
CREATE OR REPLACE VIEW vw_clean_prices AS
SELECT
    f.date_key,
    m.market_name,
    m.district,
    m.focus_mandi,
    m.is_focus_mandi,
    c.commodity,
    c.variety,
    c.grade,
    f.min_price,
    f.max_price,
    f.modal_price,
    f.spread_pct_of_modal,
    COUNT(DISTINCT f.market_key) OVER (
        PARTITION BY f.date_key, c.commodity, c.variety
    ) AS markets_reporting_that_day
FROM fact_prices f
JOIN dim_market    m ON m.market_key    = f.market_key
JOIN dim_commodity c ON c.commodity_key = f.commodity_key
WHERE f.is_hero_clean;
