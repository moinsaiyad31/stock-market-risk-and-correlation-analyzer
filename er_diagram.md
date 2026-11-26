# Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    STOCKS ||--o{ DAILY_PRICES : "has daily quotes"
    STOCKS ||--o{ PORTFOLIO_ALLOCATIONS : "weighted in"
    STOCKS ||--o{ DATA_QUALITY_ISSUES : "audited for"

    STOCKS {
        TEXT ticker PK
        TEXT company_name
        TEXT sector
    }
    DAILY_PRICES {
        INTEGER price_id PK
        TEXT ticker FK
        DATE trade_date
        REAL open
        REAL high
        REAL low
        REAL adj_close
        INTEGER volume
    }
    PORTFOLIO_ALLOCATIONS {
        INTEGER portfolio_id PK
        TEXT portfolio_name
        TEXT ticker FK
        REAL weight
    }
    DATA_QUALITY_ISSUES {
        INTEGER issue_id PK
        TEXT ticker
        DATE trade_date
        TEXT issue_type
        TEXT raw_value
        TEXT resolution
    }
```

## Schema Design Notes
- **`stocks`**: Master dimension table keyed by NSE ticker (`RELIANCE.NS`, etc.) with `company_name` and `sector`.
- **`daily_prices`**: Fact table with composite `UNIQUE(ticker, trade_date)` constraint, `CHECK(adj_close > 0)` invariant, and covering index `idx_daily_prices_ticker_date` for fast window queries.
- **`v_daily_returns`**: SQL view computing daily simple returns via `LAG(adj_close) OVER (PARTITION BY ticker ORDER BY trade_date)`.
- **`portfolio_allocations`**: Stores optimized allocation weights (`Equal_Weight`, `Min_Variance`, `Max_Sharpe`) for downstream SQL portfolio return aggregation.
- **`data_quality_issues`**: Audit trail of all anomalies detected and resolved during ingestion.
