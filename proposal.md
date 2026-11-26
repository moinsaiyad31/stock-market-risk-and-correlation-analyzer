# Project Proposal: Stock Market Risk and Correlation Analyzer

## 1. Problem Statement
Individual equities carry substantial idiosyncratic volatility, making concentrated holdings vulnerable to sharp drawdowns. Portfolio managers mitigate unsystematic risk by combining assets whose returns are imperfectly correlated ($\rho < 1$). This project builds an end-to-end statistical, relational-database, and algorithmic pipeline to quantify equity risk, measure cross-sector return correlations, optimize multi-asset allocations, and empirically test whether classical Gaussian portfolio theory holds under real-world fat-tailed return distributions.

## 2. Dataset
- **Scope:** 10 NSE-listed blue-chip stocks spanning 5 sectors (`RELIANCE.NS`, `TCS.NS`, `INFY.NS`, `HDFCBANK.NS`, `ICICIBANK.NS`, `SUNPHARMA.NS`, `DRREDDY.NS`, `ITC.NS`, `HINDUNILVR.NS`, `TATAMOTORS.NS`) over 504 daily trading sessions (~2 years).
- **Realism & Data Quality:** Simulated via Student-$t$ ($df=5$) correlated innovations with volatility clustering (`SEED=42`), plus 18 injected anomalies (missing values, duplicates, negative price, decimal-shift outlier) to validate automated data cleaning. A `--live` flag supports direct `yfinance` ingestion.

## 3. Hypotheses & Research Questions
- **H1 (Diversification Effect):** A minimum-variance multi-asset portfolio achieves strictly lower annualized volatility than the least volatile individual stock, and lower volatility than an equal-weight ($1/N$) allocation.
- **H2 (Portfolio Variance Identity):** Observed daily portfolio return variance matches the analytical matrix formula $\sigma_p^2 = \mathbf{w}^T \Sigma \mathbf{w}$ within sampling error.
- **H3 (Non-Normality & Fat Tails):** Daily stock returns reject the Gaussian null hypothesis under Shapiro-Wilk and Jarque-Bera tests ($\alpha = 0.05$) and exhibit $3\sigma$ tail-event frequencies exceeding the Normal prediction of $0.27\%$.

## 4. Planned Methods
- **DBMS:** Normalized SQLite schema (`stocks`, `daily_prices`, `portfolio_allocations`, `data_quality_issues`), `v_daily_returns` view using `LAG()`, and 6 analytical SQL queries.
- **DSA:** $O(n)$ sliding-window `collections.deque` algorithm for rolling volatility and rolling correlation, benchmarked against $O(n \cdot k)$ naive recomputation.
- **Statistics:** Descriptive metrics, 95% VaR & CVaR, Pearson vs. Spearman correlation matrices, SLSQP constrained optimization (Min-Variance & Max-Sharpe), 1,000-resample bootstrap 95% CIs, and Efficient Frontier simulation ($n=3,000$).

## 5. Expected Results
Intra-sector pairs (IT, Banking) will show high correlation ($r > 0.65$), while defensive sectors (Pharma, FMCG) will provide diversification against cyclical Automotive/Banking stocks, enabling a low-risk allocation around 10–11% annualized volatility despite individual stock volatilities of 15.5–30.2%.
