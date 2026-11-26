# Data-Quality Log

- **Raw rows ingested:** 5044
- **Duplicate rows removed:** 4
- **Original missing `adj_close` values:** 12
- **Non-positive price errors:** 1
- **Decimal-shift outliers (>3x 5-day median):** 1
- **Final clean rows:** 5040 (10 tickers x 504 trading days)

## Detailed Anomaly Register

| Ticker | Trade Date | Issue Type | Raw Value | Resolution |
|---|---|---|---|---|
| HINDUNILVR.NS | 2026-01-21 | DUPLICATE_ROW | 3040.16 | Dropped duplicate record, keeping first occurrence |
| DRREDDY.NS | 2025-12-01 | DUPLICATE_ROW | 5078.6 | Dropped duplicate record, keeping first occurrence |
| HDFCBANK.NS | 2025-09-11 | DUPLICATE_ROW | 1344.37 | Dropped duplicate record, keeping first occurrence |
| DRREDDY.NS | 2024-12-09 | DUPLICATE_ROW | 5527.47 | Dropped duplicate record, keeping first occurrence |
| TCS.NS | 2026-03-31 | NEGATIVE_OR_ZERO_PRICE | -4373.8 | Replaced with NaN and forward-filled from prior trading day |
| HINDUNILVR.NS | 2026-10-01 | DECIMAL_SHIFT_OUTLIER | 36368.4 | Flagged >3x deviation from 5-day rolling median; set NaN and interpolated |
| DRREDDY.NS | 2026-06-17 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
| HDFCBANK.NS | 2026-06-12 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
| HINDUNILVR.NS | 2025-01-30 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
| HINDUNILVR.NS | 2025-09-30 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
| HINDUNILVR.NS | 2026-03-02 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
| HINDUNILVR.NS | 2026-03-18 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
| INFY.NS | 2026-06-09 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
| RELIANCE.NS | 2025-03-04 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
| RELIANCE.NS | 2026-02-18 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
| SUNPHARMA.NS | 2026-02-20 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
| TATAMOTORS.NS | 2025-10-02 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
| TCS.NS | 2024-11-18 | MISSING_PRICE | NaN | Forward-filled (LOCF) then back-filled if leading day |
