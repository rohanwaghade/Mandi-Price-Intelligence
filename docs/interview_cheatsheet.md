# Mandi Price Intelligence — interview cheat-sheet

**30-second pitch:** I built an end-to-end pipeline that pulls Agmarknet mandi prices for Maharashtra every 2 days, cleans them with data-quality flags, loads a star schema, and answers one farmer question — sell, hold, or move? Onion is the hero crop; tomato and soybean support. I farm soybean myself, so I also benchmark mandi prices against MSP.

**Traps I caught (say these — they show real data work):**
- Feed spells it "Soyabean"; filtering "Soybean" returned zero rows and a false "no soybean" finding. Fixed + regression-tested.
- "Onion" rows included Onion Green at ₹6–18 (per-kg/bunch units). Hero-clean flag excludes non-bulb varieties and unit-suspect prices.
- Headline medians lie when coverage changes: onion +9.0% headline, ₹0 on matched markets. All comparisons are matched-market.
- Wide min–max ranges (>3×) flagged out of hero-clean; varieties never merged.

**Numbers to quote (28 Dec 2026, pull #5):** onion ₹1,825/q (22 markets), tomato ₹1,200 (19), soybean ₹7,312 (77), +28.1% over MSP ₹5,708, 77/78 rows above MSP. Momentum flat all crops; volatility onion ₹127 vs soybean ₹25. Pune reliability 5/5, Ahilyanagar 0/5.

**Design choices:** star schema (fact_prices + market/commodity/date dims); guarded momentum (no trend claimed below 5 pull days); forecast baselines with backtest MAE, labelled reference-only; net-realisation calculator (transport/commission/deduction, break-even modal price) so MOVE is decided on net, not headline.

**Honest limits:** feed has no arrivals quantity — never claimed; current-day only, missed days unrecoverable; dashboard local + Pages entry committed but hosting not enabled; Power BI package ready, .pbix to be authored in Desktop.

**If asked "what next":** arrivals enrichment (MSAMB), more states, weather overlay, WhatsApp price alerts for farmers.
