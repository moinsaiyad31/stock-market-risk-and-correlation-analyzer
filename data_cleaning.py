"""
data_cleaning.py
Audits raw_nse_prices.csv for duplicates, missing values, non-positive prices,
and extreme decimal-shift spikes; logs every anomaly to data_quality_log.md
and loads the cleaned dataset into SQLite (data/stock_market.db).
"""

import os
import sqlite3
import pandas as pd
import numpy as np


def clean_and_load(
    raw_csv: str = "data/raw_nse_prices.csv",
    clean_csv: str = "data/cleaned_nse_prices.csv",
    log_md: str = "data/data_quality_log.md",
    db_path: str = "data/stock_market.db",
    schema_sql: str = "sql/schema.sql",
) -> pd.DataFrame:
    df = pd.read_csv(raw_csv)
    initial_rows = len(df)
    issues = []

    # 1. Exact/key duplicates on (ticker, trade_date)
    dup_mask = df.duplicated(subset=["ticker", "trade_date"], keep="first")
    n_dups = int(dup_mask.sum())
    if n_dups > 0:
        for _, r in df[dup_mask].iterrows():
            issues.append({
                "ticker": r["ticker"],
                "trade_date": r["trade_date"],
                "issue_type": "DUPLICATE_ROW",
                "raw_value": str(r["adj_close"]),
                "resolution": "Dropped duplicate record, keeping first occurrence",
            })
        df = df[~dup_mask].copy()

    # Sort chronologically per ticker
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    df = df.sort_values(["ticker", "trade_date"]).reset_index(drop=True)

    # 2. Non-positive prices (negative or zero)
    neg_mask = df["adj_close"] <= 0
    n_neg = int(neg_mask.sum())
    for idx in df[neg_mask].index:
        issues.append({
            "ticker": df.loc[idx, "ticker"],
            "trade_date": df.loc[idx, "trade_date"].strftime("%Y-%m-%d"),
            "issue_type": "NEGATIVE_OR_ZERO_PRICE",
            "raw_value": str(df.loc[idx, "adj_close"]),
            "resolution": "Replaced with NaN and forward-filled from prior trading day",
        })
        df.loc[idx, "adj_close"] = np.nan

    # 3. Extreme single-day price spike (> 300% jump followed by immediate reversal)
    n_spikes = 0
    for ticker, grp in df.groupby("ticker"):
        s = grp["adj_close"]
        med_ratio = s / s.rolling(5, center=True, min_periods=3).median()
        spike_idx = grp[(med_ratio > 3.0) | (med_ratio < 0.33)].index
        for idx in spike_idx:
            n_spikes += 1
            issues.append({
                "ticker": ticker,
                "trade_date": df.loc[idx, "trade_date"].strftime("%Y-%m-%d"),
                "issue_type": "DECIMAL_SHIFT_OUTLIER",
                "raw_value": str(df.loc[idx, "adj_close"]),
                "resolution": "Flagged >3x deviation from 5-day rolling median; set NaN and interpolated",
            })
            df.loc[idx, "adj_close"] = np.nan

    # 4. Missing values (including those set to NaN above)
    na_mask = df["adj_close"].isna()
    n_missing_total = int(na_mask.sum())
    n_missing_orig = n_missing_total - n_neg - n_spikes
    for idx in df[na_mask].index:
        if not any(
            i["ticker"] == df.loc[idx, "ticker"]
            and i["trade_date"] == df.loc[idx, "trade_date"].strftime("%Y-%m-%d")
            for i in issues
        ):
            issues.append({
                "ticker": df.loc[idx, "ticker"],
                "trade_date": df.loc[idx, "trade_date"].strftime("%Y-%m-%d"),
                "issue_type": "MISSING_PRICE",
                "raw_value": "NaN",
                "resolution": "Forward-filled (LOCF) then back-filled if leading day",
            })

    # Impute missing adj_close per ticker
    df["adj_close"] = df.groupby("ticker")["adj_close"].transform(lambda s: s.ffill().bfill())
    df["trade_date"] = df["trade_date"].dt.strftime("%Y-%m-%d")

    os.makedirs(os.path.dirname(clean_csv), exist_ok=True)
    df.to_csv(clean_csv, index=False)

    # Write Data-Quality Log
    with open(log_md, "w", encoding="utf-8") as f:
        f.write("# Data-Quality Log\n\n")
        f.write(f"- **Raw rows ingested:** {initial_rows}\n")
        f.write(f"- **Duplicate rows removed:** {n_dups}\n")
        f.write(f"- **Original missing `adj_close` values:** {n_missing_orig}\n")
        f.write(f"- **Non-positive price errors:** {n_neg}\n")
        f.write(f"- **Decimal-shift outliers (>3x 5-day median):** {n_spikes}\n")
        f.write(f"- **Final clean rows:** {len(df)} (10 tickers x {len(df)//10} trading days)\n\n")
        f.write("## Detailed Anomaly Register\n\n")
        f.write("| Ticker | Trade Date | Issue Type | Raw Value | Resolution |\n")
        f.write("|---|---|---|---|---|\n")
        for item in issues:
            f.write(
                f"| {item['ticker']} | {item['trade_date']} | {item['issue_type']} "
                f"| {item['raw_value']} | {item['resolution']} |\n"
            )

    # Load into SQLite database
    if os.path.exists(schema_sql):
        if os.path.exists(db_path):
            os.remove(db_path)
        conn = sqlite3.connect(db_path)
        with open(schema_sql, "r", encoding="utf-8") as sf:
            conn.executescript(sf.read())

        stocks_df = df[["ticker", "company_name", "sector"]].drop_duplicates().copy()
        stocks_df.to_sql("stocks", conn, if_exists="append", index=False)

        prices_df = df[["ticker", "trade_date", "open", "high", "low", "adj_close", "volume"]].copy()
        prices_df.to_sql("daily_prices", conn, if_exists="append", index=False)

        if issues:
            issues_df = pd.DataFrame(issues)
            issues_df.to_sql("data_quality_issues", conn, if_exists="append", index=False)

        conn.commit()
        conn.close()
        print(f"Loaded SQLite database: {db_path}")

    print(f"Cleaned data saved: {clean_csv} ({len(df)} rows, {len(issues)} issues logged)")
    return df


if __name__ == "__main__":
    clean_and_load()
