# Incident note: store revenue pipeline

**Your name: Vlad Brebeanu**
**Date: 03/12/2026**

## Summary

In two or three sentences: what was wrong with the report, and what state is it in now?

First `if_exists="append"`

## Faults found


### Fault 1

- **Symptom:** When the Pipeline is being ran twice in a row it appends duplicate data instead of replacing the existing table
- **Root cause:** In .\pipeline\load.py file, the `df.to_sql()` function.
- **Fix:** Changed `if_exists="append"` instead of `if_exists="replace"` in the function parameters
- **Prevention:** Run the pipeline twice in a row and verify that it returns the same output both times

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
