-- analytical_queries.sql
-- Six analytical SQL queries for Stock Market Risk & Correlation Analyzer

-- Query 1: Descriptive Summary per Stock (Trading Days, Mean Price, Min/Max, Avg Volume)
SELECT
    s.ticker,
    s.company_name,
    s.sector,
    COUNT(dp.price_id) AS trading_days,
    ROUND(MIN(dp.adj_close), 2) AS min_price,
    ROUND(AVG(dp.adj_close), 2) AS avg_price,
    ROUND(MAX(dp.adj_close), 2) AS max_price,
    ROUND(AVG(dp.volume) / 1000000.0, 2) AS avg_volume_millions
FROM stocks s
JOIN daily_prices dp ON s.ticker = dp.ticker
GROUP BY s.ticker, s.company_name, s.sector
ORDER BY s.sector, s.ticker;

-- Query 2: Mean Daily Return & Return Volatility Proxy by Sector (using v_daily_returns view)
SELECT
    sector,
    COUNT(daily_return) AS return_obs,
    ROUND(AVG(daily_return) * 100.0, 4) AS mean_daily_ret_pct,
    ROUND(AVG(daily_return) * 252.0 * 100.0, 2) AS ann_return_pct,
    ROUND(
        SQRT(AVG(daily_return * daily_return) - AVG(daily_return) * AVG(daily_return)) * SQRT(252.0) * 100.0,
        2
    ) AS ann_volatility_pct
FROM v_daily_returns
WHERE daily_return IS NOT NULL
GROUP BY sector
ORDER BY ann_volatility_pct DESC;

-- Query 3: 20-Day Moving Average and Rolling Price Range via Window Functions
SELECT
    ticker,
    trade_date,
    ROUND(adj_close, 2) AS adj_close,
    ROUND(AVG(adj_close) OVER (
        PARTITION BY ticker
        ORDER BY trade_date
        ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
    ), 2) AS ma_20,
    ROUND(MAX(adj_close) OVER (
        PARTITION BY ticker
        ORDER BY trade_date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ), 2) AS running_peak,
    ROUND((adj_close / MAX(adj_close) OVER (
        PARTITION BY ticker
        ORDER BY trade_date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) - 1.0) * 100.0, 2) AS drawdown_pct
FROM daily_prices
WHERE ticker IN ('RELIANCE.NS', 'TATAMOTORS.NS', 'ITC.NS')
  AND trade_date >= '2026-10-01'
ORDER BY ticker, trade_date DESC
LIMIT 15;

-- Query 4: Maximum Drawdown per Stock Using CTE & Running Peak Window Function
WITH running_peaks AS (
    SELECT
        ticker,
        trade_date,
        adj_close,
        MAX(adj_close) OVER (
            PARTITION BY ticker
            ORDER BY trade_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS peak_price
    FROM daily_prices
)
SELECT
    rp.ticker,
    s.sector,
    ROUND(MIN((rp.adj_close - rp.peak_price) / rp.peak_price) * 100.0, 2) AS max_drawdown_pct
FROM running_peaks rp
JOIN stocks s ON rp.ticker = s.ticker
GROUP BY rp.ticker, s.sector
ORDER BY max_drawdown_pct ASC;

-- Query 5: Top 10 Most Extreme Single-Day Return Moves (Fat-Tail Evidence)
SELECT
    ticker,
    sector,
    trade_date,
    ROUND(prev_close, 2) AS prev_close,
    ROUND(adj_close, 2) AS adj_close,
    ROUND(daily_return * 100.0, 2) AS daily_return_pct
FROM v_daily_returns
WHERE daily_return IS NOT NULL
ORDER BY ABS(daily_return) DESC
LIMIT 10;

-- Query 6: Weighted Portfolio Daily Return & Data-Quality Issue Summary
SELECT
    pa.portfolio_name,
    ROUND(SUM(pa.weight * vr.daily_return) * 252.0 * 100.0 / COUNT(DISTINCT vr.trade_date) * COUNT(DISTINCT vr.trade_date), 2) AS total_weighted_ret_pct,
    COUNT(DISTINCT vr.trade_date) AS active_days
FROM portfolio_allocations pa
JOIN v_daily_returns vr ON pa.ticker = vr.ticker
WHERE vr.daily_return IS NOT NULL
GROUP BY pa.portfolio_name;
