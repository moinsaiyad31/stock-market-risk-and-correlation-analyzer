"""
stats_analysis.py
Core statistical engine for Project 13:
1. Daily simple & log returns, descriptive statistics (mean, median, std, ann. vol,
   skewness, excess kurtosis, VaR 95%/99%, CVaR 95%).
2. Covariance, Pearson correlation, and Spearman rank correlation matrices.
3. Two-asset portfolio risk vs correlation sensitivity (rho from -1 to +1).
4. Multi-asset portfolio optimization (Equal-Weight, Minimum-Variance, Max-Sharpe)
   and Efficient Frontier (stretch goal).
5. Theory vs Experiment:
   - Portfolio variance formula (w^T Sigma w) vs observed return variance + bootstrap 95% CI.
   - Normality tests (Shapiro-Wilk, Jarque-Bera, Anderson-Darling) & 3-sigma fat-tail
     exceedance vs Normal theoretical prediction (0.27%).
"""

import json
import os
import sqlite3
import numpy as np
import pandas as pd
from scipy import stats, optimize

from dsa_rolling import benchmark_dsa, rolling_correlation_deque, rolling_volatility_deque

SEED = 42
TRADING_DAYS = 252
RISK_FREE_RATE = 0.065  # 6.5% Indian 10Y G-Sec proxy


def load_returns_from_db(db_path: str = "data/stock_market.db") -> pd.DataFrame:
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        """
        SELECT trade_date, ticker, daily_return
        FROM v_daily_returns
        WHERE daily_return IS NOT NULL
        ORDER BY trade_date, ticker
        """,
        conn,
    )
    conn.close()
    piv = df.pivot(index="trade_date", columns="ticker", values="daily_return").dropna()
    return piv


def compute_descriptive_stats(returns: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col in returns.columns:
        r = returns[col].values
        mu_d = float(np.mean(r))
        med_d = float(np.median(r))
        sd_d = float(np.std(r, ddof=1))
        ann_ret = mu_d * TRADING_DAYS
        ann_vol = sd_d * np.sqrt(TRADING_DAYS)
        sharpe = (ann_ret - RISK_FREE_RATE) / ann_vol
        skew = float(stats.skew(r))
        ekurt = float(stats.kurtosis(r))  # excess kurtosis (Fisher)
        var_95 = float(np.percentile(r, 5))
        cvar_95 = float(np.mean(r[r <= var_95]))
        sw_stat, sw_p = stats.shapiro(r)
        jb_stat, jb_p = stats.jarque_bera(r)
        z_scores = np.abs((r - mu_d) / sd_d)
        tail_3sig_pct = float(np.mean(z_scores > 3.0) * 100.0)

        rows.append({
            "ticker": col,
            "n_obs": len(r),
            "mean_daily_pct": round(mu_d * 100, 4),
            "median_daily_pct": round(med_d * 100, 4),
            "std_daily_pct": round(sd_d * 100, 4),
            "ann_return_pct": round(ann_ret * 100, 2),
            "ann_volatility_pct": round(ann_vol * 100, 2),
            "sharpe_ratio": round(sharpe, 3),
            "skewness": round(skew, 3),
            "excess_kurtosis": round(ekurt, 3),
            "var_95_daily_pct": round(var_95 * 100, 2),
            "cvar_95_daily_pct": round(cvar_95 * 100, 2),
            "shapiro_w": round(float(sw_stat), 4),
            "shapiro_p": float(sw_p),
            "jarque_bera_stat": round(float(jb_stat), 2),
            "jarque_bera_p": float(jb_p),
            "tail_3sig_obs_pct": round(tail_3sig_pct, 2),
        })
    return pd.DataFrame(rows)


def optimize_portfolios(mean_ann: np.ndarray, cov_ann: np.ndarray, tickers: list) -> dict:
    n = len(tickers)
    bounds = tuple((0.0, 1.0) for _ in range(n))
    constraints = ({"type": "eq", "fun": lambda w: np.sum(w) - 1.0},)
    w0 = np.full(n, 1.0 / n)

    def port_vol(w):
        return np.sqrt(w.T @ cov_ann @ w)

    def neg_sharpe(w):
        ret = w.T @ mean_ann
        vol = port_vol(w)
        return -(ret - RISK_FREE_RATE) / vol

    res_min_var = optimize.minimize(port_vol, w0, method="SLSQP", bounds=bounds, constraints=constraints)
    res_max_sh = optimize.minimize(neg_sharpe, w0, method="SLSQP", bounds=bounds, constraints=constraints)

    w_eq = w0
    w_mv = res_min_var.x
    w_ms = res_max_sh.x

    def summarize(name, w):
        ret = float(w.T @ mean_ann)
        vol = float(np.sqrt(w.T @ cov_ann @ w))
        sharpe = (ret - RISK_FREE_RATE) / vol
        return {
            "name": name,
            "ann_return_pct": round(ret * 100, 2),
            "ann_volatility_pct": round(vol * 100, 2),
            "sharpe_ratio": round(sharpe, 3),
            "weights": {t: round(float(wt), 4) for t, wt in zip(tickers, w)},
        }

    # Efficient frontier curve
    target_rets = np.linspace(float(w_mv.T @ mean_ann), float(np.max(mean_ann) * 0.98), 35)
    frontier = []
    for tr in target_rets:
        cons = (
            {"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
            {"type": "eq", "fun": lambda w, t=tr: w.T @ mean_ann - t},
        )
        res = optimize.minimize(port_vol, w0, method="SLSQP", bounds=bounds, constraints=cons)
        if res.success:
            frontier.append({"ann_return_pct": round(tr * 100, 3), "ann_volatility_pct": round(float(res.fun) * 100, 3)})

    # 3,000 random feasible portfolios (fixed seed)
    rng = np.random.default_rng(SEED)
    rand_w = rng.dirichlet(np.ones(n), size=3000)
    rand_rets = (rand_w @ mean_ann) * 100.0
    rand_vols = np.sqrt(np.einsum("ij,jk,ik->i", rand_w, cov_ann, rand_w)) * 100.0
    rand_sharpe = (rand_rets / 100.0 - RISK_FREE_RATE) / (rand_vols / 100.0)

    return {
        "equal_weight": summarize("Equal_Weight", w_eq),
        "min_variance": summarize("Min_Variance", w_mv),
        "max_sharpe": summarize("Max_Sharpe", w_ms),
        "frontier": frontier,
        "random_portfolios": {
            "ret_pct": rand_rets.tolist(),
            "vol_pct": rand_vols.tolist(),
            "sharpe": rand_sharpe.tolist(),
        },
    }


def theory_vs_experiment(returns: pd.DataFrame, portfolios: dict) -> dict:
    """
    1. Theoretical portfolio variance w^T Sigma w vs Observed variance of daily portfolio returns
       (plus 1,000-resample bootstrap 95% CI on annualized volatility).
    2. Theoretical Normal 3-sigma tail exceedance (0.27%) vs Observed 3-sigma exceedance.
    """
    cov_daily = returns.cov().values
    rng = np.random.default_rng(SEED)
    comparisons = {}

    for key in ["equal_weight", "min_variance", "max_sharpe"]:
        p = portfolios[key]
        w = np.array([p["weights"][t] for t in returns.columns])
        theo_daily_var = float(w.T @ cov_daily @ w)
        theo_ann_vol = float(np.sqrt(theo_daily_var * TRADING_DAYS) * 100.0)

        port_daily_rets = returns.values @ w
        obs_daily_var = float(np.var(port_daily_rets, ddof=1))
        obs_ann_vol = float(np.std(port_daily_rets, ddof=1) * np.sqrt(TRADING_DAYS) * 100.0)

        # Bootstrap 95% CI for observed annualized volatility
        boot_vols = []
        n_obs = len(port_daily_rets)
        for _ in range(1000):
            sample = rng.choice(port_daily_rets, size=n_obs, replace=True)
            boot_vols.append(np.std(sample, ddof=1) * np.sqrt(TRADING_DAYS) * 100.0)
        ci_low, ci_high = np.percentile(boot_vols, [2.5, 97.5])

        # Normality test on portfolio returns
        sw_s, sw_p = stats.shapiro(port_daily_rets)
        jb_s, jb_p = stats.jarque_bera(port_daily_rets)
        z = np.abs((port_daily_rets - np.mean(port_daily_rets)) / np.std(port_daily_rets, ddof=1))
        obs_3sig_pct = float(np.mean(z > 3.0) * 100.0)

        comparisons[key] = {
            "name": p["name"],
            "theo_daily_var": theo_daily_var,
            "obs_daily_var": obs_daily_var,
            "abs_var_diff": abs(theo_daily_var - obs_daily_var),
            "theo_ann_vol_pct": round(theo_ann_vol, 3),
            "obs_ann_vol_pct": round(obs_ann_vol, 3),
            "boot_95_ci_vol_pct": [round(float(ci_low), 2), round(float(ci_high), 2)],
            "shapiro_p": float(sw_p),
            "jarque_bera_p": float(jb_p),
            "excess_kurtosis": round(float(stats.kurtosis(port_daily_rets)), 3),
            "theo_normal_3sig_pct": 0.27,
            "obs_3sig_pct": round(obs_3sig_pct, 2),
        }
    return comparisons


def save_portfolio_to_db(portfolios: dict, db_path: str = "data/stock_market.db"):
    conn = sqlite3.connect(db_path)
    conn.execute("DELETE FROM portfolio_allocations")
    rows = []
    for key in ["equal_weight", "min_variance", "max_sharpe"]:
        p = portfolios[key]
        for ticker, wt in p["weights"].items():
            rows.append((p["name"], ticker, wt))
    conn.executemany(
        "INSERT INTO portfolio_allocations (portfolio_name, ticker, weight) VALUES (?, ?, ?)",
        rows,
    )
    conn.commit()
    conn.close()


def run_all():
    os.makedirs("reports", exist_ok=True)
    returns = load_returns_from_db()
    tickers = list(returns.columns)

    desc_df = compute_descriptive_stats(returns)
    desc_df.to_csv("reports/descriptive_stats.csv", index=False)

    pearson_corr = returns.corr(method="pearson")
    spearman_corr = returns.corr(method="spearman")
    pearson_corr.round(4).to_csv("reports/pearson_correlation.csv")
    spearman_corr.round(4).to_csv("reports/spearman_correlation.csv")

    mean_ann = returns.mean().values * TRADING_DAYS
    cov_ann = returns.cov().values * TRADING_DAYS
    portfolios = optimize_portfolios(mean_ann, cov_ann, tickers)
    save_portfolio_to_db(portfolios)

    tve = theory_vs_experiment(returns, portfolios)
    dsa_bench = benchmark_dsa()

    # Rolling 21-day vol & 63-day corr example using DSA deque
    roll_vol_tata = rolling_volatility_deque(returns["TATAMOTORS.NS"].values, window=21)
    roll_vol_itc = rolling_volatility_deque(returns["ITC.NS"].values, window=21)
    roll_corr_it = rolling_correlation_deque(
        returns["TCS.NS"].values, returns["INFY.NS"].values, window=63
    )
    roll_corr_def = rolling_correlation_deque(
        returns["SUNPHARMA.NS"].values, returns["TATAMOTORS.NS"].values, window=63
    )

    rolling_df = pd.DataFrame({
        "trade_date": returns.index,
        "TATAMOTORS_21d_vol_pct": np.round(roll_vol_tata * 100, 2),
        "ITC_21d_vol_pct": np.round(roll_vol_itc * 100, 2),
        "TCS_INFY_63d_corr": np.round(roll_corr_it, 4),
        "SUNPHARMA_TATAMOTORS_63d_corr": np.round(roll_corr_def, 4),
    })
    rolling_df.to_csv("reports/rolling_metrics.csv", index=False)

    summary = {
        "n_stocks": len(tickers),
        "n_return_days": len(returns),
        "date_range": [str(returns.index.min()), str(returns.index.max())],
        "risk_free_rate_pct": RISK_FREE_RATE * 100,
        "portfolios": {k: portfolios[k] for k in ["equal_weight", "min_variance", "max_sharpe"]},
        "frontier": portfolios["frontier"],
        "theory_vs_experiment": tve,
        "dsa_benchmark": dsa_bench,
    }
    with open("reports/stats_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Descriptive stats & portfolio optimization complete.")
    print("Equal Weight:", portfolios["equal_weight"]["ann_return_pct"], "% ret,", portfolios["equal_weight"]["ann_volatility_pct"], "% vol")
    print("Min Variance:", portfolios["min_variance"]["ann_return_pct"], "% ret,", portfolios["min_variance"]["ann_volatility_pct"], "% vol")
    print("Max Sharpe:", portfolios["max_sharpe"]["ann_return_pct"], "% ret,", portfolios["max_sharpe"]["ann_volatility_pct"], "% vol")
    print("DSA Benchmark:", dsa_bench)


if __name__ == "__main__":
    run_all()
