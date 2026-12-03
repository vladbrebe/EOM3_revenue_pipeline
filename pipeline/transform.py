"""Transform: small functions that take and return DataFrames. No database here."""
from __future__ import annotations

import pandas as pd


def clean_payments(payments: pd.DataFrame) -> pd.DataFrame:
    """Remove incomplete and repeated rows, then add the month and an unreturned flag."""
    payments = payments.dropna(subset=["payment_id", "amount", "payment_date", "store_id"])
    payments = payments.drop_duplicates(subset="payment_id")
    return payments.assign(
        month=payments["payment_date"].dt.to_period("M").dt.to_timestamp(),
        unreturned=payments["return_date"].isna(),
    )


def summarise_by_store_month(payments: pd.DataFrame) -> pd.DataFrame:
    """One row per store and month: revenue, payments, and payments for unreturned rentals."""
    return (payments
            .groupby(["store_id", "month"], as_index=False)
            .agg(revenue=("amount", "sum"),
                 payments=("payment_id", "count"),
                 unreturned=("unreturned", "sum")))


def clean_targets(targets: pd.DataFrame) -> pd.DataFrame:
    """Turn finance's file into store_id, month and target_gbp."""
    targets = targets.sort_values("submitted", kind="stable", ascending=True) # sorts rows, oldest first. Ties maintains relative file order
    store_id = targets["store"].str.extract(r"(?i)store.*?(\d+)")[0]
    month_start = pd.to_datetime(targets["month_start"], format="%d/%m/%Y")
    return pd.DataFrame({
        "store_id": pd.to_numeric(store_id).astype("Int64"),
        "month": month_start.dt.to_period("M").dt.to_timestamp(),
        "target_gbp": targets["target_gbp"],
    }).drop_duplicates(subset=["store_id", "month"], keep="last")


def add_targets(summary: pd.DataFrame, targets: pd.DataFrame) -> pd.DataFrame:
    """Put each store and month's target next to its revenue, with revenue as a % of target."""
    report = summary.merge(targets, on=["store_id", "month"], how="left")
    report["pct_of_target"] = (report["revenue"] / report["target_gbp"] * 100).round(1)
    report["revenue"] = report["revenue"].round(2)
    return report.sort_values(["month", "store_id"]).reset_index(drop=True)
