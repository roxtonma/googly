# Googly — Enterprise Knowledge Retrieval Tool

> An internal tool that lets employees ask questions across company knowledge — documents, databases, and APIs — and always get answers grounded in real data, never fabricated.

---

## Intention

Most companies are drowning in information but starving for answers. Data lives in a dozen different places — wikis, spreadsheets, APIs, internal tools — and employees either can't find it, don't know it exists, or get inconsistent answers depending on who they ask.

This tool is an attempt to fix that. The idea is simple: one place to ask a question, grounded answers every time, and when the system doesn't know — it says so and points you in the right direction.

Inspired by tools like McKinsey's Lilli, but built for a general employee base — not just analysts.

**Who it's for:** Any employee in the org, regardless of technical level.

**What it is not:** A content generator, a summarizer, or a chatbot that makes things up. It only tells you what it actually knows.

---

## The Problem (Plain English)

When an employee wants to answer a business question — say, "how did our last product launch perform in emerging markets?" — they currently have to:

1. Remember which system has that data (is it in Confluence? A dashboard? A spreadsheet someone owns?)
2. Know how to query it (SQL? A specific tool's UI? Ask a data analyst?)
3. Cross-reference multiple sources manually if the answer spans more than one system
4. Hope the answer they get isn't out of date

This is slow, inconsistent, and depends heavily on who you know. Junior employees are at a constant disadvantage. Senior employees get interrupted constantly because they know where things live.

The deeper problem: even if you gave everyone access to every system, they still couldn't ask a question across all of them at once. The systems don't talk to each other.

---

## Initial Approach

### The Core Idea: Two-Dimensional Partitioning

Rather than dumping all data into one giant table (which breaks at scale and is inefficient to query), data is organized along two dimensions:

**Dimension 1 — Source**
Each data source (e.g., Google Trends, internal sales DB, Confluence, HR system) gets its own partition with its own storage strategy optimized for that data type:

| Source type | Storage strategy |
|---|---|
| Internal documents (PDFs, wikis, slides) | Vector database — chunked and embedded for semantic search |
| Structured databases (SQL, spreadsheets) | Columnar store or sharded relational DB |
| External APIs (Google Trends, market data) | Live query or short-term cache |
| Internal APIs | Live query with auth layer |

**Dimension 2 — Domain + Keywords (Metadata Catalog)**
Every piece of ingested data is tagged with:
- **Domain label** — e.g., `marketing`, `finance`, `engineering`, `hr`
- **Keywords** — e.g., `"startup, business growth, customer acquisition"`
- **Source** — where it came from
- **Freshness** — when it was last updated
- **Access scope** — who is allowed to see it

This metadata lives in a central catalog. When a user asks a question, the system reads the catalog first to decide which partitions to even bother querying — instead of blindly hitting everything.

### The Query Router

The layer sitting between the user and the data:

```
User question (chat or structured UI)
        ↓
Intent classification — what domain(s) is this about?
        ↓
Catalog lookup — which partitions match?
        ↓
Partition dispatch — query only the relevant stores
        ↓
Result merge + grounding check
        ↓
Answer (with source citation) or escalation
```

### Grounding — The Non-Negotiable

The system is architecturally constrained to only answer from what it retrieves. The model is never given the freedom to reach into its own training knowledge. If retrieved results don't contain an answer:

- The system says it doesn't know
- It points the user to the most likely source to check manually
- It does not guess

This is enforced at the prompt/context level — the model only sees retrieved chunks as its input, nothing else.

---

## Architecture Overview (Technical)

```
┌─────────────────────────────────────────────────────┐
│                     UI Layer                        │
│   Chat interface (NL input)  |  Structured UI       │
│   (exploratory queries)      |  (preset queries)    │
└────────────────────┬────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────┐
│                  Query Router                       │
│  1. Classify intent (domain + keywords)             │
│  2. Lookup metadata catalog                         │
│  3. Dispatch to relevant source partitions          │
│  4. Merge + rank results                            │
│  5. Ground check → answer or escalate               │
└──────┬──────────────┬───────────────┬───────────────┘
       │              │               │
┌──────▼──────┐ ┌─────▼──────┐ ┌─────▼──────────────┐
│  Vector DB  │ │ Columnar / │ │  API Gateway        │
│  (docs,     │ │ Sharded DB │ │  (internal +        │
│  wikis,     │ │ (SQL data, │ │   external APIs,    │
│  PDFs)      │ │ structured)│ │   live or cached)   │
└──────┬──────┘ └─────┬──────┘ └─────┬──────────────┘
       │              │               │
┌──────▼──────────────▼───────────────▼───────────────┐
│               Metadata Catalog                      │
│  source | domain | keywords | freshness | access    │
└─────────────────────────────────────────────────────┘
```

**Key components:**

- **Metadata Catalog** — Central registry. Every ingested data chunk or row has an entry here. This is what makes routing possible without querying everything.
- **Vector DB** — Handles unstructured text. Documents are chunked, embedded, and stored. Retrieval is semantic (meaning-based), not keyword-based.
- **Columnar / Sharded DB** — Handles structured data at scale. Sharding happens within this layer when row counts demand it.
- **API Gateway** — Wraps internal and external APIs. Handles auth, rate limiting, and optional short-term caching.
- **Query Router** — The brain. Reads intent, consults the catalog, dispatches queries, merges results.
- **Grounding Layer** — Enforces that the model context window only contains retrieved data. No free generation.

---

## Open Questions

1. **Data freshness** — Which sources need real-time querying vs. periodic indexing? This affects both architecture and cost.
2. **Labeling pipeline** — Who or what classifies ingested data into domains + keywords? Manual tagging doesn't scale; automated classification introduces noise.
3. **What does "escalate" look like in practice?** — A link to a source doc? Route to a human? Trigger a support ticket?
4. **Access control enforcement** — Where exactly in the stack does permission checking happen? At the catalog? At the partition? Both?
5. **Feedback loop** — Can users flag bad or missing answers? Does that feed back into improving the catalog or retrieval quality?

---

## Getting Started (v1)

**Install dependencies:**
```bash
pip install -r requirements.txt
```

**Run:**
```bash
ANTHROPIC_API_KEY=your_key python main.py
```

**File structure:**
```
googly/
├── main.py              # CLI entry point
├── router.py            # Intent classification + catalog lookup + dispatch
├── grounding.py         # Grounding enforcer — model only sees retrieved chunks
├── catalog.py           # Metadata catalog (domain, keywords, source pointers)
├── sources/
│   ├── vector_store.py  # Mock doc store (internal wikis, runbooks)
│   ├── sql_store.py     # Mock SQL store (revenue, incidents)
│   └── api_store.py     # Mock API store (Google Trends, CRM)
└── requirements.txt
```

**Try these example queries:**
- `What are the onboarding benefits for new employees?` → hits hr / vector partition
- `How did Q2 revenue perform by region?` → hits finance / sql partition
- `What are the current startup trends?` → hits marketing / api partition
- `Were there any P1 incidents this year?` → hits engineering / sql partition
- `What is the weather in Paris?` → no match, escalates (grounding working correctly)

---

## Findings Log

*This section is updated as the project evolves. New entries are added at the top.*

### [2026-03-26] — Web UI integrated into winky-cats-store

- FastAPI server added (`server.py`, port 8000) — wraps existing `route()` + `answer()` with no logic duplication
- New route `/googly` added to winky-cats-store, protected by the same `NEXT_PUBLIC_STORY_ARC_ALLOWED_EMAILS` allowlist as Story Arc
- `next.config.js` extended with `/googly-api/*` → `http://localhost:8000` rewrite (same pattern as story-arc)
- Chat UI matches the site's dark glassmorphism design system — CSS Modules, pink accents, glass cards
- Each assistant response shows a collapsible routing trace (domain, keywords, sources, partitions)
- Example query chips on empty state to lower the barrier for first-time users
- `GOOGLY_API_URL` env var supported for production deployment override

### [2026-03-25] — v1 skeleton built and working

- Full pipeline wired: intent classification → catalog lookup → partition dispatch → grounded answer
- Two Claude calls per query: one for intent classification, one for grounded answering
- Grounding is enforced architecturally: the model receives ONLY retrieved chunks as context — no free generation from parametric memory
- Escalation path confirmed: queries with no catalog match return a helpful "I don't know" + redirect, without calling the model for an answer
- Mock data covers 4 domains across 3 source types (vector, sql, api) — routing correctly distinguishes between them
- Labeling pipeline is still manual (hardcoded in catalog.py) — needs automation before real ingestion can work

### [2026-03-25] — Initial scope and approach established

- Confirmed: single-org, general employee base, dual UI (chat + structured)
- Confirmed: grounding is non-negotiable — escalate on unknown, never fabricate
- Key architectural decision: two-dimensional partitioning (by source + by domain/keyword metadata)
- Pushed back on sharding as the top-level architecture — sharding is valid within the structured DB partition, but the broader challenge is cross-source federation, which sharding doesn't address
- Metadata catalog + query router identified as the central design challenge
- Labeling pipeline flagged as the hardest unsolved problem in the ingestion layer
