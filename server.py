"""
Googly FastAPI server — exposes the routing + grounding pipeline over HTTP.
Runs on port 8001 to avoid conflict with the Story Arc backend on 8000.

Run from: side-stuff/googly/
    source venv/Scripts/activate
    uvicorn server:app --port 8001 --reload
"""

import sys
import os

# Allow imports from the googly package root
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from router import dispatch
from catalog import lookup
from agent import chat as agent_chat
import ingest as _ingest
from monitor import start_scheduler, refresh_source
from db import get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield


app = FastAPI(title="Googly API", version="2.0.0", lifespan=lifespan)

_GOOGLY_API_KEY = os.environ.get("GOOGLY_API_KEY", "")
_ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "*").split(",")


@app.middleware("http")
async def require_api_key(request: Request, call_next):
    if request.url.path == "/health":
        return await call_next(request)
    if _GOOGLY_API_KEY and request.headers.get("X-Googly-Key") != _GOOGLY_API_KEY:
        return JSONResponse({"detail": "Unauthorized"}, status_code=401)
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=_ALLOWED_ORIGINS,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"],
)


# ── Request / Response models ─────────────────────────────────────────────────

class QueryRequest(BaseModel):
    query: str


class QueryResponse(BaseModel):
    answer: str
    intent: dict
    sources_matched: int
    partition_types: list[str]
    chunks: list[str]


class BrowseRequest(BaseModel):
    domain: str
    keywords: list[str]


class BrowseResponse(BaseModel):
    chunks: list[str]
    sources_matched: int
    partition_types: list[str]


class IngestDocumentRequest(BaseModel):
    id: str
    title: str
    content: str
    domain: str
    keywords: list[str]
    description: str
    access_scope: list[str] = ["all"]


class IngestDataRequest(BaseModel):
    id: str
    table_name: str
    rows: list[dict]
    domain: str
    keywords: list[str]
    description: str
    schema_def: dict | None = None
    access_scope: list[str] = ["all"]


class RegisterSourceRequest(BaseModel):
    id: str
    source_name: str
    url: str | None = None
    domain: str
    keywords: list[str]
    description: str
    auth_header_name: str | None = None
    auth_header_value: str | None = None
    poll_interval_minutes: int = 60
    access_scope: list[str] = ["all"]
    adapter: str | None = None
    adapter_config: dict | None = None


# ── Core endpoints ────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "googly", "version": "2.0.0"}


@app.post("/query", response_model=QueryResponse)
def query_endpoint(req: QueryRequest):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="query cannot be empty")

    import json as _json
    answer_text, tool_calls = agent_chat(req.query)

    chunks = [
        f"[Source: {t['tool']} | Partition: agent | ID: {i}]\n{_json.dumps(t['input'], indent=2)}"
        for i, t in enumerate(tool_calls)
    ]

    return QueryResponse(
        answer=answer_text,
        intent={"domain": "agent", "keywords": [t["tool"] for t in tool_calls]},
        sources_matched=len(tool_calls),
        partition_types=list(dict.fromkeys(t["tool"] for t in tool_calls)),
        chunks=chunks,
    )


@app.post("/browse", response_model=BrowseResponse)
def browse_endpoint(req: BrowseRequest):
    catalog_entries = lookup(req.domain, req.keywords)
    chunks = dispatch(catalog_entries)

    partition_types = []
    for chunk in chunks:
        for part in chunk.split("|"):
            if "Partition:" in part:
                partition_types.append(part.replace("Partition:", "").strip().rstrip("]"))

    return BrowseResponse(
        chunks=chunks,
        sources_matched=len(chunks),
        partition_types=partition_types,
    )


# ── Ingestion endpoints ───────────────────────────────────────────────────────

@app.post("/ingest/document", status_code=201)
def ingest_document(req: IngestDocumentRequest):
    """Add or update a text document in the vector store."""
    _ingest.ingest_document(
        id=req.id,
        title=req.title,
        content=req.content,
        domain=req.domain,
        keywords=req.keywords,
        description=req.description,
        access_scope=req.access_scope,
    )
    return {"status": "ok", "id": req.id}


@app.post("/ingest/data", status_code=201)
def ingest_data(req: IngestDataRequest):
    """Add or update structured (tabular) data in the SQL store."""
    _ingest.ingest_data(
        id=req.id,
        table_name=req.table_name,
        rows=req.rows,
        domain=req.domain,
        keywords=req.keywords,
        description=req.description,
        schema_def=req.schema_def,
        access_scope=req.access_scope,
    )
    return {"status": "ok", "id": req.id}


# ── Source / monitoring endpoints ─────────────────────────────────────────────

@app.post("/sources/register", status_code=201)
def register_source(req: RegisterSourceRequest):
    """Register a live URL as a monitored API source."""
    _ingest.register_source(
        id=req.id,
        source_name=req.source_name,
        url=req.url,
        domain=req.domain,
        keywords=req.keywords,
        description=req.description,
        auth_header_name=req.auth_header_name,
        auth_header_value=req.auth_header_value,
        poll_interval_minutes=req.poll_interval_minutes,
        access_scope=req.access_scope,
        adapter=req.adapter,
        adapter_config=req.adapter_config,
    )
    return {"status": "ok", "id": req.id, "poll_interval_minutes": req.poll_interval_minutes}


@app.post("/sources/{source_id}/refresh")
def refresh_source_endpoint(source_id: str):
    """Immediately poll a registered API source and update its cached data."""
    try:
        data = refresh_source(source_id)
        return {"status": "ok", "id": source_id, "retrieved_keys": list(data.keys()) if isinstance(data, dict) else []}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Poll failed: {e}")


@app.get("/catalog")
def get_catalog():
    """List all registered catalog entries."""
    db = get_db()
    resp = db.table("googly_catalog").select("*").order("domain").execute()
    return {"entries": resp.data or [], "total": len(resp.data or [])}
