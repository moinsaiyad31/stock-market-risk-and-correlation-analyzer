-- schema.sql
-- Relational schema for Stock Market Risk & Correlation Analyzer (Project 13)

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS stocks (
    ticker TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    sector TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_prices (
    price_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    trade_date DATE NOT NULL,
    open REAL NOT NULL,
    high REAL NOT NULL,
    low REAL NOT NULL,
    adj_close REAL NOT NULL CHECK (adj_close > 0),
    volume INTEGER NOT NULL CHECK (volume >= 0),
    UNIQUE (ticker, trade_date),
    FOREIGN KEY (ticker) REFERENCES stocks(ticker) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_daily_prices_ticker_date
    ON daily_prices (ticker, trade_date);

CREATE TABLE IF NOT EXISTS portfolio_allocations (
    portfolio_id INTEGER PRIMARY KEY AUTOINCREMENT,
    portfolio_name TEXT NOT NULL,
    ticker TEXT NOT NULL,
    weight REAL NOT NULL CHECK (weight >= 0.0 AND weight <= 1.0),
    FOREIGN KEY (ticker) REFERENCES stocks(ticker) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS data_quality_issues (
    issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    trade_date DATE NOT NULL,
    issue_type TEXT NOT NULL,
    raw_value TEXT,
    resolution TEXT NOT NULL
);

-- Returns View using SQL Window Function LAG()
CREATE VIEW IF NOT EXISTS v_daily_returns AS
SELECT
    dp.ticker,
    s.company_name,
    s.sector,
    dp.trade_date,
    dp.adj_close,
    LAG(dp.adj_close) OVER (PARTITION BY dp.ticker ORDER BY dp.trade_date) AS prev_close,
    CASE
        WHEN LAG(dp.adj_close) OVER (PARTITION BY dp.ticker ORDER BY dp.trade_date) IS NOT NULL
        THEN (dp.adj_close - LAG(dp.adj_close) OVER (PARTITION BY dp.ticker ORDER BY dp.trade_date))
             / LAG(dp.adj_close) OVER (PARTITION BY dp.ticker ORDER BY dp.trade_date)
        ELSE NULL
    END AS daily_return
FROM daily_prices dp
JOIN stocks s ON dp.ticker = s.ticker;
