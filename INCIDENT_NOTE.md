# Incident note: store revenue pipeline

**Your name: Vlad Brebeanu**
**Date: 03/12/2026**

## Summary

The store revenue report had six faults: rerunning the pipeline doubled every
figure, no targets were shown because dates and store names were misread, store 2's April
target was duplicated, every payment on 30 April after 00:00:00 was missing, and payments for unreturned rentals
were dropped. 
All six are fixed. The pipeline now loads £60,797.86 from 14,414 payments across 6 rows,
each with a target, matching the source figures, and a second run gives the same totals.

Further, the dash board was also fixed to correctly show all months.
## Faults found


### Fault 1

#### Report
- **Symptom:** The Operations team sent a message; they reported at 07:45 that every figure in the table had doubled
                since the 07:30 rerun. We ran the pipeline twice in a row and confirmed this: the first run
                loaded £55,069.98 from 13,102 payments, and the second loaded £110,139.96 from 26,204 payments,
                with the check reporting that the totals did not match the source.
- **Root cause:** In `pipeline/load.py`, `load_table()` wrote the report with `df.to_sql(..., if_exists="append")`.
                Append adds the new rows on top of those already in the table, so each run left another full copy.
                The table held two copies of everything which doubled every total.
- **Fix:** Changed `if_exists="append"` to `if_exists="replace"`, so each run replaces the table with a fresh copy. 
- **Prevention:** Manually run the pipeline twice in a row as part of every release check. Or, add a unique key
                on `(store_id, month)` so the database rejects duplicate rows automatically. Or, add a test which
                asserts that the table's length, `len(df)`, remains as expected.

#### Code Block
In pipeline/load.py
```diff
def load_table(df: pd.DataFrame, table: str, engine: Engine, schema: str) -> int:
    """Write df to schema.table (just table in the offline fallback). Returns the rows written."""
    schema = schema if is_postgres(engine) else None
    with engine.begin() as conn:
-        df.to_sql(table, conn, schema=schema, if_exists="append", index=False)
+        df.to_sql(table, conn, schema=schema, if_exists="replace", index=False)
    return len(df)
```

### Fault 2

#### Report
- **Symptom:** Finance reported at 08:20 that the report did not show a single target, although targets had been
                sent for both stores for February, March and April.
                Every row in the table had an empty `target_gbp` and `pct_of_target`.
- **Root cause:** In `pipeline/transform.py`, `clean_targets()` parsed finance's `month_start` column with
                    `pd.to_datetime()` and no format. Finance writes dates as dd/mm/yyyy, but pandas read
                    them month first, so `01/02/2007` became 2 January 2007. Every target was given a
                    January month, so none matched the February to April rows in `add_targets()`.
- **Second Cause:** `clean_targets()` extracted the store number with the regex `Store (\d)`, which only
                    matches a capital S and one space. We also had `store 2` and `STORE-02`, so
                    those rows got a missing `store_id`.
- **Fix:** Added `format="%d/%m/%Y"` to `pd.to_datetime()`, so `01/02/2007` is read as 1 February 2007.
- **Second fix:** Changed the regex to `(?i)store.*?(\d+)`
- **Prevention:** Always give an explicit date format when parsing dates from a file.
                    Finished the test `test_clean_targets_reads_dates_day_first`, which checks that
                    `01/03/2007` becomes 1 March 2007. Add a check that warns when a report row has no target.
- **Second prevention:** Finished the test `test_clean_targets_reads_every_store_format`.
                            Fail the run if any `store_id` is missing after cleaning.




#### Code Block
In pipeline/transform.py
```diff
 def clean_targets(targets: pd.DataFrame) -> pd.DataFrame:
     """Turn finance's file into store_id, month and target_gbp."""
-    store_id = targets["store"].str.extract(r"Store (\d)")[0]
-    month_start = pd.to_datetime(targets["month_start"])
+    store_id = targets["store"].str.extract(r"(?i)store.*?(\d+)")[0]
+    month_start = pd.to_datetime(targets["month_start"], format="%d/%m/%Y")
     return pd.DataFrame({
         "store_id": pd.to_numeric(store_id).astype("Int64"),
         "month": month_start.dt.to_period("M").dt.to_timestamp(),
         "target_gbp": targets["target_gbp"],
     })
```


### Fault 3

#### Report
- **Symptom:** Finance reminded us at 08:25 that store 2's April target was resubmitted on 10 April,
                and that the later submission replaces the earlier one. Store 2 April appeared twice
                with the same revenue of £11,456.42, once with the old target of £13,500 and
                once with the new target of £14,500.
- **Root cause:** In `pipeline/transform.py`, `clean_targets()` was not dropping duplicates.
- **Fix:** Sorted the targets by `submitted`, oldest first, then kept only the last row for each store
                and month, so the most recent submission is kept. 
- **Prevention:**  Finish the test `test_clean_targets_keeps_only_the_latest_submission`, which checks
                    that only the later of two targets for the same store and month is kept.
                    Add a check that the report has exactly one row per store and month before it is loaded.

#### Code Block
In pipeline/transform.py
```diff
 def clean_targets(targets: pd.DataFrame) -> pd.DataFrame:
     """Turn finance's file into store_id, month and target_gbp."""
+    targets = targets.sort_values("submitted", kind="stable", ascending=True)  # oldest submission first; ties maintain file order
     store_id = targets["store"].str.extract(r"(?i)store.*?(\d+)")[0]
     month_start = pd.to_datetime(targets["month_start"], format="%d/%m/%Y")
     return pd.DataFrame({
         "store_id": pd.to_numeric(store_id).astype("Int64"),
         "month": month_start.dt.to_period("M").dt.to_timestamp(),
         "target_gbp": targets["target_gbp"],
-    })
+    }).drop_duplicates(subset=["store_id", "month"], keep="last")
```


### Fault 4

#### Report
- **Symptom:** The store 1 manager reported at 08:40 that April was about £3,000 below what the tills recorded.
                The report showed £11,379.15 from 2,685 payments for store 1 in April, against £14,423.39 in
                the fallback/payments.csv.
- **Root cause:** In `pipeline/extract.py`, `extract_payments()` filtered with `payment_date <= end` in both
                the SQL query and the offline fallback. `end` is `"2007-04-30"`, a date with no time,
                so it defaults to `2007-04-30 00:00:00`, the start of the day. So after April 30 midnight
                was excluded.
- **Fix:** In the SQL, changed the end condition to "before the start of the next day".
- **Prevention:** Filter timestamps with a half-open range: `>= start` and `< the day after end`. Add a test
                    that a payment at 18:00 on the last day of the period is extracted.

#### Code Block
In pipeline/extract.py
```diff
 WHERE p.payment_date >= :start
-  AND p.payment_date <= :end
+  AND p.payment_date < CAST(:end AS date) + INTERVAL '1 day'
```

```diff
-    in_period = (payments["payment_date"] >= start) & (payments["payment_date"] <= end)
+    in_period = ((payments["payment_date"] >= start)
+                 & (payments["payment_date"] < pd.Timestamp(end) + pd.Timedelta(days=1)))
```


### Fault 5:

- **Symptom:** Customer services reported at 09:05 that the report showed no payments for unreturned
                rentals in any month, although a film rented from store 2 in March had never come back
                but did have a payment associated to it.
- **Root cause:** In `pipeline/transform.py`, `clean_payments()` called `payments.dropna()` with no arguments,
                which drops a row if any column is empty. An empty `return_date` (`NaT`) was removed before
                the `unreturned` flag was calculated, and its payment was lost.
- **Fix:** Limited `dropna()` to the columns the report needs, so a payment with no return date is kept. but flagged as unreturned.
- **Prevention:** Finished the test `test_clean_payments_keeps_unreturned_rentals`, which checks that a payment with no return date
                is kept and flagged. 
                Never call `dropna()` without `subset=`: deciding in which columns a missing value makes the entire row invalid.

```diff
-    payments = payments.dropna()
+    payments = payments.dropna(subset=["payment_id", "amount", "payment_date", "store_id"])
```


### Fault 6

#### Report
- **Symptom:** The store 2 manager reported at 09:15 that after rerunning the dashboard it still stopped at March.
                The headline metric showed March 2007 and the chart had no April bar.
- **Root cause:** `app.py` read `data/snapshot/store_monthly_revenue.csv`, a saved snapshot of an old report. It never used
                the pipeline's output, so rerunning the dashboard or the pipeline could not change what it showed.
- **Fix:** `app.py` now builds the report with the pipeline's own extract and transform functions
                instead of reading the snapshot.
- **Prevention:** Show the date of the data upload on the dashboard.

#### Code Block
In app.py
```diff
-from pipeline.settings import ROOT
+from pipeline.db import get_engine
+from pipeline.extract import extract_payments, extract_targets
+from pipeline.settings import REPORT_END, REPORT_START
+from pipeline.transform import add_targets, clean_payments, clean_targets, summarise_by_store_month
```

```diff
-report = pd.read_csv(ROOT / "data" / "snapshot" / "store_monthly_revenue.csv", parse_dates=["month"])
+@st.cache_data(ttl=3600)
+def build_report() -> pd.DataFrame:
+    engine = get_engine()
+    payments = extract_payments(engine, REPORT_START, REPORT_END)
+    summary = summarise_by_store_month(clean_payments(payments))
+    return add_targets(summary, clean_targets(extract_targets()))
+
+report = build_report()
```



## Checks after the fixes

Paste the last lines that `python run_pipeline.py` prints on its second run, and the summary line
from `pytest`.

```
PostgreSQL is not available, so the pipeline is using the offline fallback.
  Reason: OperationalError
Extracted 14414 payments and 7 target rows
 store_id      month  revenue  payments  unreturned  target_gbp  pct_of_target
        1 2007-02-01  4136.19       981           0        4000          103.4
        2 2007-02-01  4215.65      1035           0        4100          102.8
        1 2007-03-01 11826.23      2777           0       12000           98.6
        2 2007-03-01 12060.33      2867           1       11800          102.2
        1 2007-04-01 14423.39      3361           0       14000          103.0
        2 2007-04-01 14136.07      3393           0       14500           97.5
Loaded 6 rows into xx_store_monthly_revenue
Loaded: £60,797.86 from 14,414 payments
Source: £60,797.86 from 14,414 payments
Totals match the source: True
```

```
8 passed in 0.40s
```
## Anything still open

- PostgreSQL was not reachable, so all fixes were verified with the offline fallback. Still needs checking against the live database.
