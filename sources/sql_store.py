"""
SQL store — fetches tabular data from googly_sql_data in Supabase.
Returns the same formatted string shape as before so router.py is unchanged.
"""

import json
from db import get_db


def fetch(source_id: str) -> str | None:
    db = get_db()
    try:
        resp = (
            db.table("googly_sql_data")
            .select("table_name,schema_def,rows")
            .eq("id", source_id)
            .single()
            .execute()
        )
        if not resp.data:
            return None
        entry = resp.data
        schema_str = ", ".join(
            f"{k}: {v}" for k, v in (entry["schema_def"] or {}).items()
        )
        return (
            f"Table: {entry['table_name']}\n"
            f"Schema: {schema_str}\n"
            f"Rows:\n{json.dumps(entry['rows'], indent=2)}"
        )
    except Exception:
        return None
