"""
generate_charts.py
Generates publication-grade figures (220 DPI) for Project 13 report and slides:
1. correlation_heatmap.png  - 10x10 Pearson correlation matrix
2. two_asset_risk_curve.png - Two-asset portfolio risk vs correlation (rho in [-1, 1])
3. efficient_frontier.png   - 3,000 random portfolios, Efficient Frontier, Min-Var & Max-Sharpe
4. normality_fat_tails.png  - Return histogram vs Normal curve + Q-Q plot for TCS.NS & Min-Var Portfolio
5. rolling_metrics.png      - 21-day rolling volatility & 63-day rolling correlation (DSA deque)
"""

import json
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

from stats_analysis import load_returns_from_db, optimize_portfolios, TRADING_DAYS

plt.rcParams.update({
    "font.size": 10.5,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.5,
})


def make_charts():
    out_dir = "reports/figures"
    os.makedirs(out_dir, exist_ok=True)
    returns = load_returns_from_db()
    tickers = list(returns.columns)
    short_names = [t.replace(".NS", "") for t in tickers]

    with open("reports/stats_summary.json", "r") as f:
        summary = json.load(f)

    # 1. Correlation Heatmap
    corr = returns.corr(method="pearson")
    corr.index = short_names
    corr.columns = short_names
    fig, ax = plt.subplots(figsize=(7.0, 5.4))
    mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
    sns.heatmap(
        corr, mask=mask, annot=True, fmt=".2f", cmap="RdBu_r",
        vmin=-0.2, vmax=1.0, center=0.3, linewidths=0.6,
        cbar_kws={"shrink": 0.82, "label": "Pearson Correlation (r)"},
        ax=ax,
    )
    ax.set_title("Cross-Sector Daily Return Correlation Matrix (10 NSE Stocks)")
    plt.tight_layout()
    fig.savefig(f"{out_dir}/correlation_heatmap.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    # 2. Two-Asset Portfolio Risk vs Correlation Curve
    s1, s2 = 0.2178, 0.1935  # INFY (21.78%) & SUNPHARMA (19.35%)
    rhos = [-1.0, -0.5, 0.0, 0.25, 0.74, 1.0]
    w1 = np.linspace(0, 1, 200)
    fig, ax = plt.subplots(figsize=(6.8, 4.0))
    colors = ["#0f766e", "#0284c7", "#1e3a5f", "#64748b", "#d97706", "#dc2626"]
    for rho, col in zip(rhos, colors):
        port_vol = np.sqrt((w1**2)*(s1**2) + ((1-w1)**2)*(s2**2) + 2*w1*(1-w1)*rho*s1*s2) * 100
        ax.plot(w1 * 100, port_vol, label=f"ρ = {rho:+.2f}", lw=2.1, color=col)
    ax.set_xlabel("Allocation to Stock A (%)")
    ax.set_ylabel("Annualized Portfolio Volatility (%)")
    ax.set_title("Two-Asset Portfolio Risk Curve Across Correlation Regimes")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3, frameon=True)
    plt.tight_layout()
    fig.savefig(f"{out_dir}/two_asset_risk_curve.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    # 3. Efficient Frontier (Stretch Goal)
    mean_ann = returns.mean().values * TRADING_DAYS
    cov_ann = returns.cov().values * TRADING_DAYS
    opt = optimize_portfolios(mean_ann, cov_ann, tickers)
    rp = opt["random_portfolios"]
    fr = pd.DataFrame(opt["frontier"])

    fig, ax = plt.subplots(figsize=(6.8, 4.4))
    sc = ax.scatter(
        rp["vol_pct"], rp["ret_pct"], c=rp["sharpe"], cmap="viridis",
        alpha=0.55, s=16, edgecolors="none", label="Random Portfolios (n=3,000)"
    )
    plt.colorbar(sc, ax=ax, shrink=0.88, label="Sharpe Ratio")
    ax.plot(fr["ann_volatility_pct"], fr["ann_return_pct"], "r--", lw=2.2, label="Efficient Frontier")

    for key, label, marker, col in [
        ("equal_weight", "Equal Weight (1/N)", "s", "#475569"),
        ("min_variance", "Min Variance", "D", "#0f766e"),
        ("max_sharpe", "Max Sharpe", "*", "#dc2626"),
    ]:
        p = opt[key]
        ax.scatter(
            p["ann_volatility_pct"], p["ann_return_pct"],
            marker=marker, s=140 if marker == "*" else 90, color=col,
            edgecolors="white", linewidths=1.2, zorder=10,
            label=f"{label} ({p['ann_volatility_pct']:.1f}%, {p['ann_return_pct']:.1f}%)",
        )
    ax.set_xlabel("Annualized Volatility (%)")
    ax.set_ylabel("Annualized Return (%)")
    ax.set_title("Multi-Asset Efficient Frontier & Optimal Portfolios")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="upper left", fontsize=8.5, frameon=True, framealpha=0.92)
    plt.tight_layout()
    fig.savefig(f"{out_dir}/efficient_frontier.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    # 4. Normality & Fat Tails (Histogram + Q-Q Plot for TCS.NS)
    r_tcs = returns["TCS.NS"].values * 100.0
    mu, sd = np.mean(r_tcs), np.std(r_tcs, ddof=1)
    x_grid = np.linspace(r_tcs.min(), r_tcs.max(), 300)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 3.6))
    ax1.hist(r_tcs, bins=38, density=True, color="#1e3a5f", alpha=0.72, edgecolor="white", label="Observed")
    ax1.plot(x_grid, stats.norm.pdf(x_grid, mu, sd), "r-", lw=2.0, label="Normal Fit")
    ax1.set_title("TCS.NS Return Distribution")
    ax1.set_xlabel("Daily Return (%)")
    ax1.set_ylabel("Density")
    ax1.legend(frameon=True, fontsize=8.5)
    ax1.grid(True, linestyle="--", alpha=0.3)

    (osm, osr), (slope, intercept, _) = stats.probplot(r_tcs, dist="norm")
    ax2.scatter(osm, osr, s=12, color="#0284c7", alpha=0.7, label="Quantiles")
    ax2.plot(osm, slope * osm + intercept, "r-", lw=1.8, label="Normal Line")
    ax2.set_title("Normal Q-Q Plot (TCS.NS Fat Tails)")
    ax2.set_xlabel("Theoretical Quantiles")
    ax2.set_ylabel("Observed Returns (%)")
    ax2.legend(frameon=True, fontsize=8.5)
    ax2.grid(True, linestyle="--", alpha=0.3)
    plt.tight_layout()
    fig.savefig(f"{out_dir}/normality_fat_tails.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    # 5. Rolling Volatility & Rolling Correlation (DSA Deque Output)
    roll = pd.read_csv("reports/rolling_metrics.csv")
    roll["trade_date"] = pd.to_datetime(roll["trade_date"])

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(6.8, 4.4), sharex=True)
    ax1.plot(roll["trade_date"], roll["TATAMOTORS_21d_vol_pct"], color="#dc2626", lw=1.5, label="TATAMOTORS (Cyclical)")
    ax1.plot(roll["trade_date"], roll["ITC_21d_vol_pct"], color="#0f766e", lw=1.5, label="ITC (Defensive)")
    ax1.set_ylabel("21-Day Ann. Vol (%)")
    ax1.set_title("Rolling Volatility & Dynamic Correlation (O(n) Deque Window)")
    ax1.legend(loc="upper right", fontsize=8.5, frameon=True)
    ax1.grid(True, linestyle="--", alpha=0.3)

    ax2.plot(roll["trade_date"], roll["TCS_INFY_63d_corr"], color="#1e3a5f", lw=1.6, label="TCS vs INFY (Intra-IT)")
    ax2.plot(roll["trade_date"], roll["SUNPHARMA_TATAMOTORS_63d_corr"], color="#d97706", lw=1.6, label="SUNPHARMA vs TATAMOTORS")
    ax2.axhline(0, color="#64748b", lw=0.9, ls="--")
    ax2.set_ylabel("63-Day Correlation (r)")
    ax2.set_xlabel("Trade Date")
    ax2.legend(loc="lower right", fontsize=8.5, frameon=True)
    ax2.grid(True, linestyle="--", alpha=0.3)
    plt.tight_layout()
    fig.savefig(f"{out_dir}/rolling_metrics.png", dpi=220, bbox_inches="tight")
    plt.close(fig)

    print("Generated all 5 figures in reports/figures/")


if __name__ == "__main__":
    make_charts()
