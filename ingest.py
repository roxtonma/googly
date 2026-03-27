"""
Ingestion helpers — called by server endpoints and seed.py.
Each function upserts into googly_catalog plus the relevant store table.
"""

from datetime import datetime, timezone
from db import get_db


def ingest_document(
    id: str,
    title: str,
    content: str,
    domain: str,
    keywords: list[str],
    description: str,
    access_scope: list[str] | None = None,
) -> None:
    db = get_db()
    db.table("googly_catalog").upsert({
        "id": id,
        "source_type": "vector",
        "domain": domain,
        "keywords": keywords,
        "description": description,
        "access_scope": access_scope or ["all"],
    }).execute()
    db.table("googly_vector_chunks").upsert({
        "id": id,
        "title": title,
        "content": content,
    }).execute()


def ingest_data(
    id: str,
    table_name: str,
    rows: list[dict],
    domain: str,
    keywords: list[str],
    description: str,
    schema_def: dict | None = None,
    access_scope: list[str] | None = None,
) -> None:
    db = get_db()
    db.table("googly_catalog").upsert({
        "id": id,
        "source_type": "sql",
        "domain": domain,
        "keywords": keywords,
        "description": description,
        "access_scope": access_scope or ["all"],
    }).execute()
    db.table("googly_sql_data").upsert({
        "id": id,
        "table_name": table_name,
        "schema_def": schema_def,
        "rows": rows,
    }).execute()


def register_source(
    id: str,
    source_name: str,
    domain: str,
    keywords: list[str],
    description: str,
    url: str | None = None,
    auth_header_name: str | None = None,
    auth_header_value: str | None = None,
    poll_interval_minutes: int = 60,
    cached_data: dict | None = None,
    retrieved_at: str | None = None,
    access_scope: list[str] | None = None,
    adapter: str | None = None,
    adapter_config: dict | None = None,
) -> None:
    db = get_db()
    now = datetime.now(timezone.utc).isoformat()
    db.table("googly_catalog").upsert({
        "id": id,
        "source_type": "api",
        "domain": domain,
        "keywords": keywords,
        "description": description,
        "access_scope": access_scope or ["all"],
    }).execute()
    is_active = bool(url or adapter)
    db.table("googly_api_sources").upsert({
        "id": id,
        "source_name": source_name,
        "url": url,
        "auth_header_name": auth_header_name,
        "auth_header_value": auth_header_value,
        "poll_interval_minutes": poll_interval_minutes,
        "next_poll_at": now if is_active else None,
        "cached_data": cached_data,
        "retrieved_at": retrieved_at,
        "is_active": is_active,
        "adapter": adapter,
        "adapter_config": adapter_config,
    }).execute()
