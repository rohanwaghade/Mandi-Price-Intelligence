# Data dictionary

Source: Agmarknet via data.gov.in, resource `9ef84268-d588-465a-a308-a864a43d0070`.
Prices are in ₹ per quintal.

| Field | Type | Notes |
|---|---|---|
| State | text | e.g. Maharashtra |
| District | text | District of the market |
| Market | text | Mandi/yard name. Keep variants distinct — e.g. Lasalgaon and Lasalgaon(Vinchur) are different yards. |
| Commodity | text | Onion (hero), Tomato, Soybean |
| Variety | text | e.g. Red / Pole / Local for onion. Never compare modal prices across varieties as if identical. |
| Grade | text | Quality grade as reported |
| Arrival_Date | date | Reporting date (dd/mm/yyyy in the feed) |
| Min_Price | number | Minimum price, ₹/quintal |
| Max_Price | number | Maximum price, ₹/quintal |
| Modal_Price | number | Most-traded price, ₹/quintal. Flag rows where modal falls outside [min, max]. |

## Known limitations

- **No arrivals quantity** in this feed. Arrivals are a v2 enrichment from MSAMB/Agmarknet reports.
- **No weather or MSP** in this feed.
- Reporting is uneven: some mandis skip days. Always report how many markets reported alongside any average, and mark imputed values instead of silently forward-filling.
- The resource is current-day oriented; historical backfill needs date-window pulls from Agmarknet reports, validated by row counts per window.
