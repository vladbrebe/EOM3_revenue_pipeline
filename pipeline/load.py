"""Load: write the report to the database."""
from __future__ import annotations

import pandas as pd
from sqlalchemy.engine import Engine

from pipeline.db import is_postgres


def load_table(df: pd.DataFrame, table: str, engine: Engine, schema: str) -> int:
    """Write df to schema.table (just table in the offline fallback). Returns the rows written."""
    schema = schema if is_postgres(engine) else None
    with engine.begin() as conn:
        df.to_sql(table, conn, schema=schema, if_exists="replace", index=False)
    return len(df)
