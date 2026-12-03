# Incident note: store revenue pipeline

**Your name: Vlad Brebeanu**
**Date: 03/12/2026**

## Summary

In two or three sentences: what was wrong with the report, and what state is it in now?

First `if_exists="append"`

## Faults found

Fix 1. We change `if_exists="append"` to `if_exists="replace"`` in the `to_sql()` function.
Otherwise, every subsequent run of the pipeline would duplicate the data
```python
def load_table(df: pd.DataFrame, table: str, engine: Engine, schema: str) -> int:
    """Write df to schema.table (just table in the offline fallback). Returns the rows written."""
    schema = schema if is_postgres(engine) else None
    with engine.begin() as conn:
        df.to_sql(table, conn, schema=schema, if_exists="replace", index=False)
    return len(df)
```

### Fault 1

- **Symptom:** what someone saw, and which message it explains.
- **Root cause:** the file and function, and why the code gave the wrong result.
- **Fix:** what you changed.
- **Prevention:** a test, a check or a habit that would catch this next time.

## Checks after the fixes

Paste the last lines that `python run_pipeline.py` prints on its second run, and the summary line
from `pytest`.

```
(paste here)
```

## Anything still open

Faults you suspect but didn't fix, or questions you would ask the business.
