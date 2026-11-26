"""
fetch_data.py
Generates a realistic 2-year (504 trading days) multi-sector NSE daily price dataset
with fat tails, volatility clustering, and realistic data-quality anomalies (for offline
reproducibility with SEED=42), or downloads live data via yfinance when --live is passed.
"""

import argparse
import os
import numpy as np
import pandas as pd

SEED = 42

STOCKS_META = [
    ("RELIANCE.NS", "Reliance Industries Ltd", "Energy & Conglomerate", 2450.0, 0.14, 0.24),
    ("TCS.NS", "Tata Consultancy Services", "IT Services", 3650.0, 0.13, 0.21),
    ("INFY.NS", "Infosys Ltd", "IT Services", 1520.0, 0.12, 0.23),
    ("HDFCBANK.NS", "HDFC Bank Ltd", "Banking & Finance", 1620.0, 0.11, 0.20),
    ("ICICIBANK.NS", "ICICI Bank Ltd", "Banking & Finance", 1040.0, 0.15, 0.23),
    ("SUNPHARMA.NS", "Sun Pharmaceutical Ind", "Pharmaceuticals", 1280.0, 0.16, 0.22),
    ("DRREDDY.NS", "Dr. Reddy's Laboratories", "Pharmaceuticals", 5650.0, 0.12, 0.21),
    ("ITC.NS", "ITC Ltd", "FMCG", 445.0, 0.13, 0.18),
    ("HINDUNILVR.NS", "Hindustan Unilever Ltd", "FMCG", 2510.0, 0.09, 0.17),
    ("TATAMOTORS.NS", "Tata Motors Ltd", "Automotive", 780.0, 0.18, 0.32),
]


def build_correlation_matrix(n: int = 10) -> np.ndarray:
    """Construct a realistic positive-definite cross-sector correlation matrix."""
    # Sectors: 0:Energy, 1-2:IT, 3-4:Bank, 5-6:Pharma, 7-8:FMCG, 9:Auto
    corr = np.full((n, n), 0.22)
    np.fill_diagonal(corr, 1.0)

    # Intra-sector correlations (high)
    pairs = [(1, 2, 0.74), (3, 4, 0.71), (5, 6, 0.62), (7, 8, 0.58)]
    for i, j, val in pairs:
        corr[i, j] = corr[j, i] = val

    # Cross-sector nuances (defensive Pharma/FMCG vs Cyclicals)
    low_pairs = [(1, 5, 0.08), (1, 7, 0.10), (2, 5, 0.07), (5, 9, 0.05), (7, 9, 0.09), (8, 9, 0.06)]
    for i, j, val in low_pairs:
        corr[i, j] = corr[j, i] = val

    # Cyclical linkage (Bank-Auto-Energy)
    high_cross = [(0, 3, 0.45), (0, 4, 0.42), (0, 9, 0.40), (3, 9, 0.44), (4, 9, 0.47)]
    for i, j, val in high_cross:
        corr[i, j] = corr[j, i] = val

    # Ensure PSD
    eigvals, eigvecs = np.linalg.eigh(corr)
    eigvals = np.maximum(eigvals, 1e-6)
    corr = eigvecs @ np.diag(eigvals) @ eigvecs.T
    d = np.sqrt(np.diag(corr))
    corr = corr / np.outer(d, d)
    return corr


def generate_offline_data(output_dir: str, seed: int = SEED) -> str:
    rng = np.random.default_rng(seed)
    n_days = 504
    dates = pd.bdate_range(start="2024-11-01", periods=n_days, freq="B")
    n_stocks = len(STOCKS_META)
    corr = build_correlation_matrix(n_stocks)
    L = np.linalg.cholesky(corr)

    # Student-t (df=5) correlated innovations + simple GARCH(1,1)-style vol clustering
    df = 5.0
    t_scale = np.sqrt((df - 2.0) / df)  # standardize variance to 1
    z_indep = rng.standard_normal((n_days, n_stocks))
    chi2_draws = rng.chisquare(df, size=(n_days, 1))
    t_indep = z_indep / np.sqrt(chi2_draws / df) * t_scale
    eps = t_indep @ L.T

    # Volatility clustering multiplier
    vol_mult = np.ones(n_days)
    for t in range(1, n_days):
        shock = np.mean(eps[t - 1] ** 2)
        vol_mult[t] = np.sqrt(0.10 + 0.12 * shock + 0.78 * (vol_mult[t - 1] ** 2))

    records = []
    for idx, (ticker, name, sector, s0, mu_ann, sigma_ann) in enumerate(STOCKS_META):
        mu_d = mu_ann / 252.0
        sig_d = sigma_ann / np.sqrt(252.0)
        rets = mu_d + sig_d * vol_mult * eps[:, idx]
        prices = np.empty(n_days)
        prices[0] = s0
        for t in range(1, n_days):
            prices[t] = prices[t - 1] * np.exp(rets[t])

        volumes = rng.integers(1_200_000, 12_500_000, size=n_days)
        for t in range(n_days):
            close_p = round(float(prices[t]), 2)
            open_p = round(close_p * (1 + rng.normal(0, 0.004)), 2)
            high_p = round(max(open_p, close_p) * (1 + abs(rng.normal(0, 0.006))), 2)
            low_p = round(min(open_p, close_p) * (1 - abs(rng.normal(0, 0.006))), 2)
            records.append({
                "trade_date": dates[t].strftime("%Y-%m-%d"),
                "ticker": ticker,
                "company_name": name,
                "sector": sector,
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "adj_close": close_p,
                "volume": int(volumes[t]),
            })

    df_out = pd.DataFrame(records)

    # Inject realistic data-quality issues (logged and cleaned in data_cleaning.py)
    # 1. Missing adj_close values (12 cells)
    missing_indices = rng.choice(df_out.index, size=12, replace=False)
    df_out.loc[missing_indices, "adj_close"] = np.nan

    # 2. Negative price error (1 row)
    neg_idx = int(rng.choice(df_out[df_out["adj_close"].notna()].index, size=1)[0])
    df_out.loc[neg_idx, "adj_close"] = -abs(df_out.loc[neg_idx, "adj_close"])

    # 3. 10x decimal-shift spike typo (1 row)
    spike_candidates = df_out[(df_out["adj_close"].notna()) & (df_out.index != neg_idx)].index
    spike_idx = int(rng.choice(spike_candidates, size=1)[0])
    df_out.loc[spike_idx, "adj_close"] = round(df_out.loc[spike_idx, "adj_close"] * 10.0, 2)

    # 4. Duplicate rows (4 rows)
    dup_rows = df_out.sample(n=4, random_state=seed)
    df_out = pd.concat([df_out, dup_rows], ignore_index=True)

    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, "raw_nse_prices.csv")
    df_out.to_csv(out_path, index=False)
    print(f"Generated offline dataset: {out_path} ({len(df_out)} rows, {n_stocks} tickers)")
    return out_path


def download_live_data(output_dir: str) -> str:
    import yfinance as yf
    tickers = [s[0] for s in STOCKS_META]
    raw = yf.download(tickers, period="2y", group_by="ticker", auto_adjust=True)
    records = []
    for ticker, name, sector, *_ in STOCKS_META:
        sub = raw[ticker].reset_index()
        for _, row in sub.iterrows():
            records.append({
                "trade_date": pd.to_datetime(row["Date"]).strftime("%Y-%m-%d"),
                "ticker": ticker,
                "company_name": name,
                "sector": sector,
                "open": round(float(row["Open"]), 2),
                "high": round(float(row["High"]), 2),
                "low": round(float(row["Low"]), 2),
                "adj_close": round(float(row["Close"]), 2),
                "volume": int(row["Volume"]) if pd.notna(row["Volume"]) else 0,
            })
    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, "raw_nse_prices.csv")
    pd.DataFrame(records).to_csv(out_path, index=False)
    print(f"Downloaded live dataset: {out_path}")
    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Download live prices via yfinance")
    parser.add_argument("--out", default="data", help="Output directory")
    args = parser.parse_args()
    if args.live:
        download_live_data(args.out)
    else:
        generate_offline_data(args.out)
