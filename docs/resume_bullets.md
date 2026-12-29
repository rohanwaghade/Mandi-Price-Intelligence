# Resume bullets — Mandi Price Intelligence

- Built an end-to-end mandi price pipeline (Python, Agmarknet/data.gov.in API) pulling onion, tomato and soybean prices across Maharashtra every 2 days into a star schema, with data-quality flags for unit errors, non-hero varieties and wide price ranges; 35 automated tests.
- Designed matched-market price comparisons that separate real price movement from reporting-coverage mix (caught a +9.0% headline onion "rise" that was ₹0 like-for-like), plus momentum/volatility and forecast baselines with backtest error.
- Benchmarked soybean mandi prices against MSP (median ₹7,312/quintal, +28.1% over ₹5,708 MSP, 77 markets) and built a net-realisation Sell/Hold/Move decision tool (Streamlit) adjusting for transport and commission.
