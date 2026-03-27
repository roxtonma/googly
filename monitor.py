"""
Background scheduler — polls registered API sources when they come due.

Flow (every 60 seconds):
  1. Fetch all active api sources from googly_api_sources
  2. Filter to those where next_poll_at <= now (or is NULL)
  3. For each: HTTP GET the url, store response in cached_data
  4. Update last_polled_at, next_poll_at, last_error
"""

import logging
from datetime import datetime, timezone, timedelta

import httpx
from apscheduler.schedulers.background import BackgroundScheduler

from db import get_db

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def _parse_dt(iso: str | None) -> datetime | None:
    if not iso:
        return None
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def poll_due_sources() -> None:
    db = get_db()
    now = datetime.now(timezone.utc)

    try:
        resp = db.table("googly_api_sources").select("*").eq("is_active", True).execute()
        sources = resp.data or []
    except Exception as e:
        logger.error("monitor: failed to fetch sources: %s", e)
        return

    due = [
        s for s in sources
        if s.get("url") and (
            _parse_dt(s.get("next_poll_at")) is None
            or _parse_dt(s["next_poll_at"]) <= now
        )
    ]

    for source in due:
        sid = source["id"]
        try:
            if source.get("adapter"):
                from adapters import fetch as adapter_fetch
                data = adapter_fetch(source["adapter"], source.get("adapter_config") or {})
            else:
                headers: dict[str, str] = {}
                if source.get("auth_header_name") and source.get("auth_header_value"):
                    headers[source["auth_header_name"]] = source["auth_header_value"]
                r = httpx.get(source["url"], headers=headers, timeout=15)
                r.raise_for_status()
                data = r.json()

            next_poll = now + timedelta(minutes=source["poll_interval_minutes"])
            db.table("googly_api_sources").update({
                "cached_data": data,
                "retrieved_at": now.isoformat(),
                "last_polled_at": now.isoformat(),
                "next_poll_at": next_poll.isoformat(),
                "last_error": None,
            }).eq("id", sid).execute()
            logger.info("monitor: polled %s OK", sid)

        except Exception as e:
            logger.error("monitor: failed to poll %s: %s", sid, e)
            try:
                db.table("googly_api_sources").update({
                    "last_error": str(e),
                    "last_polled_at": now.isoformat(),
                }).eq("id", sid).execute()
            except Exception:
                pass


def refresh_source(source_id: str) -> dict:
    """Immediately poll a single source. Used by the /sources/{id}/refresh endpoint."""
    db = get_db()
    resp = db.table("googly_api_sources").select("*").eq("id", source_id).single().execute()
    source = resp.data
    if not source:
        raise ValueError(f"Source '{source_id}' not found")
    if not source.get("url"):
        raise ValueError(f"Source '{source_id}' has no URL configured")

    now = datetime.now(timezone.utc)
    if source.get("adapter"):
        from adapters import fetch as adapter_fetch
        data = adapter_fetch(source["adapter"], source.get("adapter_config") or {})
    else:
        headers: dict[str, str] = {}
        if source.get("auth_header_name") and source.get("auth_header_value"):
            headers[source["auth_header_name"]] = source["auth_header_value"]
        r = httpx.get(source["url"], headers=headers, timeout=15)
        r.raise_for_status()
        data = r.json()

    next_poll = now + timedelta(minutes=source["poll_interval_minutes"])
    db.table("googly_api_sources").update({
        "cached_data": data,
        "retrieved_at": now.isoformat(),
        "last_polled_at": now.isoformat(),
        "next_poll_at": next_poll.isoformat(),
        "last_error": None,
    }).eq("id", source_id).execute()

    return data


def start_scheduler() -> None:
    global _scheduler
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(poll_due_sources, "interval", seconds=60, id="poll_sources")
    _scheduler.start()
    logger.info("Googly monitor scheduler started (polling every 60s)")
