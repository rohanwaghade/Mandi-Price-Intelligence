-- Mandi Price Intelligence — first analysis queries (Day 1)
-- Run after the first Agmarknet pull is cleaned and loaded.
-- Every average is shown with its reporting-market count: a price move
-- on 3 markets is not the same story as a move on 40.
-- Prices are INR per quintal. No arrivals quantity exists in this feed.

-- 1) Daily Maharashtra onion picture: median modal price + coverage
SELECT
    date_key,
    COUNT(DISTINCT market_name) AS markets_reporting,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY modal_price) AS median_modal_price,
    MIN(modal_price) AS cheapest_market_price,
    MAX(modal_price) AS dearest_market_price
FROM vw_clean_prices
WHERE commodity = 'Onion'
GROUP BY date_key
ORDER BY date_key;

-- 2) Focus-mandi spread on the latest day: where is onion dearest?
WITH latest AS (SELECT MAX(date_key) AS d FROM vw_clean_prices WHERE commodity = 'Onion')
SELECT
    focus_mandi,
    market_name,
    variety,
    modal_price,
    modal_price - MIN(modal_price) OVER () AS spread_vs_cheapest,
    ROUND(100.0 * (modal_price - MIN(modal_price) OVER ())
          / NULLIF(MIN(modal_price) OVER (), 0), 1) AS spread_pct
FROM vw_clean_prices, latest
WHERE commodity = 'Onion' AND is_focus_mandi AND date_key = latest.d
ORDER BY modal_price DESC;

-- 3) ~7-day momentum per focus mandi (sell / hold signal input)
-- Pulls run every 2 days, so LAG(...,7) would compare ~14 days back.
-- Instead compare with the latest pull on or before 7 days ago, and
-- show the actual comparison date so the gap is never hidden.
WITH daily AS (
    SELECT date_key, focus_mandi,
           PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY modal_price) AS median_price
    FROM vw_clean_prices
    WHERE commodity = 'Onion' AND is_focus_mandi
    GROUP BY date_key, focus_mandi
)
SELECT
    d.date_key, d.focus_mandi, d.median_price,
    prev.date_key AS comparison_date,
    d.date_key - prev.date_key AS days_compared,
    prev.median_price AS price_then,
    ROUND(100.0 * (d.median_price - prev.median_price)
          / NULLIF(prev.median_price, 0), 1) AS change_pct
FROM daily d
LEFT JOIN LATERAL (
    SELECT date_key, median_price
    FROM daily
    WHERE focus_mandi = d.focus_mandi
      AND date_key <= d.date_key - INTERVAL '7 days'
    ORDER BY date_key DESC
    LIMIT 1
) prev ON TRUE
ORDER BY d.focus_mandi, d.date_key;

-- 4) Volatility: which mandi's onion price swings most? (30-day window)
SELECT
    focus_mandi,
    COUNT(*) AS market_days,
    ROUND(AVG(modal_price), 0) AS avg_modal_price,
    ROUND(STDDEV(modal_price), 0) AS price_stddev,
    ROUND(100.0 * STDDEV(modal_price) / NULLIF(AVG(modal_price), 0), 1) AS cv_pct
FROM vw_clean_prices
WHERE commodity = 'Onion' AND is_focus_mandi
  AND date_key >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY focus_mandi
ORDER BY cv_pct DESC;

-- 5) Supporting commodities at a glance (tomato, soybean)
SELECT
    commodity, date_key,
    COUNT(DISTINCT market_name) AS markets_reporting,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY modal_price) AS median_modal_price
FROM vw_clean_prices
WHERE commodity IN ('Tomato', 'Soybean')
GROUP BY commodity, date_key
ORDER BY commodity, date_key;
