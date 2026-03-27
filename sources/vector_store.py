"""
Vector store — fetches document content from googly_vector_chunks in Supabase.
"""

from db import get_db


def fetch(doc_id: str) -> str | None:
    db = get_db()
    try:
        resp = db.table("googly_vector_chunks").select("content").eq("id", doc_id).single().execute()
        return resp.data["content"] if resp.data else None
    except Exception:
        return None
