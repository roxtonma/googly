"""
Metadata catalog — queries googly_catalog in Supabase.
Returns the same list[dict] shape as before so router.py is unchanged.
"""

from db import get_db


def lookup(domain: str, keywords: list[str]) -> list[dict]:
    """
    Find catalog entries matching a domain and/or keyword set.
    Fetches all entries and filters in Python (catalog is small).
    """
    db = get_db()
    resp = db.table("googly_catalog").select("*").execute()
    entries: list[dict] = resp.data or []

    keywords_lower = [k.lower() for k in keywords]
    domain_lower = domain.lower()

    results = []
    for entry in entries:
        domain_match = entry["domain"] == domain_lower
        keyword_match = any(k in (entry["keywords"] or []) for k in keywords_lower)
        if domain_match or keyword_match:
            results.append(entry)

    return results
