"""Tests for pipeline/transform.py. Run from the repo folder with:  pytest

The first four tests already pass. Below them are four unfinished tests, named todo_test_...,
which pytest skips because their names don't start with test_. To finish one: rename it to
test_..., replace the pytest.fail line with your assert, and run pytest again.
"""
import pandas as pd
import pytest

from pipeline.transform import add_targets, clean_payments, clean_targets, summarise_by_store_month


def make_payments(return_dates):
    """A small payments table, one payment per return date given."""
    n = len(return_dates)
    return pd.DataFrame({
        "payment_id": range(1, n + 1),
        "amount": [2.99] * n,
        "payment_date": pd.to_datetime(["2007-03-15 10:00"] * n),
        "return_date": pd.to_datetime(return_dates),
        "store_id": [1] * n,
    })


def make_targets(stores, month_starts, submitted=None):
    """A small targets table in the same layout as finance's CSV file."""
    n = len(stores)
    return pd.DataFrame({
        "store": stores,
        "month_start": month_starts,
        "target_gbp": [5000 + 100 * i for i in range(n)],
        "submitted": submitted or ["2007-01-19"] * n,
    })


# ---------------------------------------------------------------- tests that already pass

def test_clean_payments_adds_the_month():
    payments = clean_payments(make_payments(["2007-03-20"]))
    assert payments["month"].tolist() == [pd.Timestamp("2007-03-01")]


def test_summarise_counts_payments_per_store_and_month():
    summary = summarise_by_store_month(clean_payments(make_payments(["2007-03-20", "2007-03-21"])))
    assert summary["payments"].tolist() == [2]
    assert summary["revenue"].round(2).tolist() == [5.98]


def test_clean_targets_reads_the_store_number():
    targets = clean_targets(make_targets(["Store 1"], ["01/01/2007"]))
    assert targets["store_id"].tolist() == [1]


def test_add_targets_works_out_the_percentage():
    summary = pd.DataFrame({"store_id": [1], "month": [pd.Timestamp("2007-03-01")],
                            "revenue": [5500.0], "payments": [10], "unreturned": [0]})
    targets = pd.DataFrame({"store_id": pd.array([1], dtype="Int64"),
                            "month": [pd.Timestamp("2007-03-01")], "target_gbp": [5000]})
    report = add_targets(summary, targets)
    assert report["pct_of_target"].tolist() == [110.0]


# ---------------------------------------------------------------- unfinished tests: your turn

def test_clean_targets_reads_dates_day_first():
    """Finance writes dates as dd/mm/yyyy: 01/03/2007 is 1 March 2007."""
    targets = clean_targets(make_targets(["Store 1"], ["01/03/2007"]))
    assert targets["month"].tolist() == [pd.Timestamp("2007-03-01")]


def test_clean_targets_reads_every_store_format():
    """Finance types the store in different ways. All three of these are store 2."""
    targets = clean_targets(make_targets(["Store 2", "store 2", "STORE-02"],
                                         ["01/03/2007", "01/04/2007", "01/05/2007"]))
    assert targets["store_id"].to_list() == [2, 2, 2]


def test_clean_targets_keeps_only_the_latest_submission():
    """Two targets for the same store and month: the one submitted later replaces the other."""
    targets = clean_targets(make_targets(["Store 2", "Store 2"], ["01/04/2007", "01/04/2007"],
                                         submitted=["2007-03-16", "2007-04-10"]))

    assert len(targets) == 1
    assert targets.to_dict("records") == [
        {"store_id": 2, "month": pd.Timestamp("2007-04-01"), "target_gbp": 5100}
    ]
    # refer to `make_targets` function


def todo_test_clean_payments_keeps_unreturned_rentals():
    """A payment whose film hasn't come back yet is still revenue."""
    payments = clean_payments(make_payments(["2007-03-20", None]))
    pytest.fail("Write your assert, then delete this line")
