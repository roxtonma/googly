"""
Query router — the brain of the system.

Flow:
  1. Classify intent (domain + keywords) via Claude
  2. Look up the metadata catalog — find matching partitions
  3. Dispatch to the right source stores
  4. Return merged content chunks + the classified intent
"""

import json
import anthropic
from catalog import lookup
from sources import vector_store, sql_store, api_store

_client = anthropic.Anthropic(max_retries=3)

_INTENT_SYSTEM = """\
You are an intent classifier for an enterprise knowledge retrieval system.

Given a user query, extract:
- "domain": the most relevant domain from ["hr", "engineering", "finance", "marketing", "unknown"]
- "keywords": 3-6 specific keywords from the query that would help locate relevant data

Return ONLY a valid JSON object. No explanation, no markdown, no wrapping.
Example: {"domain": "finance", "keywords": ["revenue", "quarterly", "sales"]}
"""


def classify_intent(query: str) -> dict:
    """Use Claude to extract domain + keywords from a user query."""
    response = _client.messages.create(
        model="claude-opus-4-6",
        max_tokens=256,
        system=_INTENT_SYSTEM,
        messages=[{"role": "user", "content": query}],
    )
    try:
        return json.loads(response.content[0].text)
    except (json.JSONDecodeError, IndexError):
        return {"domain": "unknown", "keywords": []}


def dispatch(catalog_entries: list[dict]) -> list[str]:
    """
    Fetch content from source partitions identified by the catalog.
    Each partition uses its own retrieval strategy.
    """
    chunks = []

    for entry in catalog_entries:
        source_type = entry["source_type"]
        source_id = entry["id"]
        description = entry["description"]

        if source_type == "vector":
            content = vector_store.fetch(source_id)
        elif source_type == "sql":
            content = sql_store.fetch(source_id)
        elif source_type == "api":
            content = api_store.fetch(source_id)
        else:
            content = None

        if content:
            chunks.append(
                f"[Source: {description} | Partition: {source_type} | ID: {source_id}]\n"
                f"{content.strip()}"
            )

    return chunks


def route(query: str) -> tuple[list[str], dict]:
    """
    Full routing pipeline: classify → catalog lookup → dispatch.
    Returns (chunks, intent).
    """
    intent = classify_intent(query)
    catalog_entries = lookup(
        intent.get("domain", "unknown"),
        intent.get("keywords", [])
    )
    chunks = dispatch(catalog_entries)
    return chunks, intent
