# Incident note: store revenue pipeline

**Your name: Vlad Brebeanu**
**Date: 03/12/2026**

## Summary

In two or three sentences: what was wrong with the report, and what state is it in now?

First `if_exists="append"`

## Faults found



### Fault 1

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

For this fault we made changes in the following code block, found in pipeline/load.py
```python
def load_table(df: pd.DataFrame, table: str, engine: Engine, schema: str) -> int:
    """Write df to schema.table (just table in the offline fallback). Returns the rows written."""
    schema = schema if is_postgres(engine) else None
    with engine.begin() as conn:
        df.to_sql(table, conn, schema=schema, if_exists="replace", index=False)
    return len(df)
```

### Fault 2


## Checks after the fixes

Paste the last lines that `python run_pipeline.py` prints on its second run, and the summary line
from `pytest`.

```
(paste here)
```

## Anything still open

Faults you suspect but didn't fix, or questions you would ask the business.
