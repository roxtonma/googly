"""
API store — fetches cached response data from googly_api_sources in Supabase.
Returns the same formatted string shape as before so router.py is unchanged.
"""

import json
from db import get_db


def fetch(source_id: str) -> str | None:
    db = get_db()
    try:
        resp = (
            db.table("googly_api_sources")
            .select("source_name,retrieved_at,cached_data")
            .eq("id", source_id)
            .single()
            .execute()
        )
        if not resp.data or not resp.data.get("cached_data"):
            return None
        entry = resp.data
        return (
            f"Source: {entry['source_name']}\n"
            f"Retrieved at: {entry['retrieved_at'] or 'unknown'}\n"
            f"Data:\n{json.dumps(entry['cached_data'], indent=2)}"
        )
    except Exception:
        return None
