# Project 13: Stock Market Risk and Correlation Analyzer

**Course:** Probability & Statistics (BTech CSE) — School of Engineering, JG University  
**Random Seed:** `42` (reproducible offline pipeline + optional live `yfinance` mode)

## Folder Structure
```text
project13_stock_risk_analyzer/
├── data/
│   ├── raw_nse_prices.csv          # 5,044 raw rows (10 NSE tickers, 504 trading days + injected anomalies)
│   ├── cleaned_nse_prices.csv      # 5,040 clean rows after deduplication & outlier imputation
│   ├── data_quality_log.md         # Full audit register of 18 detected anomalies
│   └── stock_market.db             # SQLite relational database (tables + v_daily_returns view)
├── sql/
│   ├── schema.sql                  # DDL: stocks, daily_prices, portfolio_allocations, v_daily_returns
│   ├── analytical_queries.sql      # 6 analytical SQL queries (aggregations, joins, CTEs, window functions)
│   └── er_diagram.md               # Mermaid ER diagram and schema documentation
├── src/
│   ├── fetch_data.py               # Offline realistic generator (SEED=42) or --live yfinance downloader
│   ├── data_cleaning.py            # Data-quality audit, cleaning, and SQLite loader
│   ├── dsa_rolling.py              # O(n) deque sliding-window volatility/correlation + O(nk) benchmark
│   ├── stats_analysis.py           # Descriptive stats, correlation, portfolio optimization, Theory vs Exp
│   └── generate_charts.py          # Generates 5 publication-grade figures in reports/figures/
├── notebooks/
│   └── analysis_walkthrough.ipynb  # Interactive walkthrough of EDA, tests, and efficient frontier
├── reports/
│   ├── proposal.md                 # Project proposal (problem, hypotheses, methods, expected results)
│   ├── descriptive_stats.csv       # Per-stock return, volatility, VaR, CVaR, skewness, kurtosis, tests
│   ├── pearson_correlation.csv     # 10x10 Pearson correlation matrix
│   ├── spearman_correlation.csv    # 10x10 Spearman rank correlation matrix
│   ├── stats_summary.json          # Portfolio weights, Theory-vs-Experiment, and DSA benchmark results
│   └── figures/                    # 220 DPI PNG charts
├── README.md
└── requirements.txt
```

## Quickstart & Run Instructions
```bash
pip install -r requirements.txt

# 1. Generate reproducible offline data (or pass --live for Yahoo Finance)
python3 src/fetch_data.py

# 2. Clean anomalies, write data_quality_log.md, and populate SQLite DB
python3 src/data_cleaning.py

# 3. Run statistical analysis, portfolio optimization, Theory-vs-Experiment, & DSA benchmark
python3 src/stats_analysis.py

# 4. Generate all 5 visualization figures
python3 src/generate_charts.py
```
