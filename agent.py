"""
Agentic chat engine — Claude with tools.

Claude decides at query time what data to fetch and how to answer.
Tools available:
  - search_knowledge_base  : searches internal catalog (HR, finance, engineering, marketing)
  - get_google_trends      : live Google Trends via pytrends
  - fetch_url              : any public HTTP REST endpoint
"""

import json
import logging

import anthropic
import httpx

from catalog import lookup
from router import dispatch

logger = logging.getLogger(__name__)

_client = anthropic.Anthropic(max_retries=3)

_SYSTEM = """\
You are Googly, an enterprise knowledge assistant with access to real data tools.

RULES:
1. Always use your tools to retrieve actual data before answering. Never rely on training knowledge.
2. If a question could be answered by multiple tools, call all relevant ones.
3. Be specific and cite which tool and source your answer comes from.
4. If no tool returns useful data, say so clearly — don't fabricate.
5. For trend or market questions, prefer get_google_trends with well-chosen keywords.
6. For internal company data (HR, finance, engineering), use search_knowledge_base.
7. For live public data (news, APIs, feeds), use fetch_url.
8. Never use emojis. Use plain markdown (bold, headers, lists) for formatting.
"""

_TOOLS = [
    {
        "name": "search_knowledge_base",
        "description": (
            "Search the internal knowledge base. Covers HR policies, finance/revenue data, "
            "engineering architecture and incidents, marketing metrics. "
            "Use this for any question about internal company data."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "enum": ["hr", "engineering", "finance", "marketing", "unknown"],
                    "description": "The most relevant domain for the query.",
                },
                "keywords": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "3-6 specific keywords to search for.",
                },
            },
            "required": ["domain", "keywords"],
        },
    },
    {
        "name": "get_google_trends",
        "description": (
            "Fetch live Google Trends interest-over-time data for given keywords. "
            "Use this for market trends, topic popularity, competitive research, "
            "or any question about what people are searching for."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "keywords": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "1-5 keywords or topics to compare.",
                },
                "timeframe": {
                    "type": "string",
                    "description": "Time range. Examples: 'today 3-m', 'today 12-m', 'today 5-y', '2024-01-01 2024-12-31'.",
                    "default": "today 3-m",
                },
                "geo": {
                    "type": "string",
                    "description": "Region code. Empty string for worldwide, 'US' for United States, 'GB' for UK, etc.",
                    "default": "",
                },
            },
            "required": ["keywords"],
        },
    },
    {
        "name": "fetch_url",
        "description": (
            "Fetch data from any public HTTP API or web endpoint. "
            "Use this for live news feeds, public APIs (HackerNews, Reddit, GitHub, etc.), "
            "or any URL-accessible data source. Returns raw response text (capped at 8000 chars)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The full URL to fetch.",
                },
                "headers": {
                    "type": "object",
                    "description": "Optional HTTP headers as key-value pairs.",
                },
            },
            "required": ["url"],
        },
    },
]


def _run_tool(name: str, inputs: dict) -> str:
    try:
        if name == "search_knowledge_base":
            entries = lookup(inputs["domain"], inputs["keywords"])
            chunks = dispatch(entries)
            if not chunks:
                return "No matching data found in the knowledge base for those keywords."
            return "\n\n".join(chunks)

        elif name == "get_google_trends":
            from adapters.google_trends import fetch as trends_fetch
            data = trends_fetch({
                "keywords":  inputs["keywords"],
                "timeframe": inputs.get("timeframe", "today 3-m"),
                "geo":       inputs.get("geo", ""),
            })
            return json.dumps(data)

        elif name == "fetch_url":
            headers = inputs.get("headers") or {}
            r = httpx.get(inputs["url"], headers=headers, timeout=15, follow_redirects=True)
            r.raise_for_status()
            text = r.text[:8000]
            # Try to pretty-print JSON responses
            try:
                return json.dumps(json.loads(text), indent=2)[:8000]
            except Exception:
                return text

        else:
            return f"Unknown tool: {name}"

    except Exception as e:
        logger.error("Tool %s failed: %s", name, e)
        return f"Tool error: {e}"


def chat(query: str) -> tuple[str, list[dict]]:
    """
    Run the agentic chat loop.
    Returns (answer_text, tool_calls) where tool_calls is [{tool, input}, ...].
    """
    messages: list[dict] = [{"role": "user", "content": query}]
    tool_calls: list[dict] = []
    max_rounds = 6  # guard against infinite loops

    for _ in range(max_rounds):
        response = _client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system=_SYSTEM,
            tools=_TOOLS,
            messages=messages,
        )

        if response.stop_reason == "end_turn":
            text = next(
                (b.text for b in response.content if hasattr(b, "text")),
                "No response generated.",
            )
            return text, tool_calls

        # Collect and execute tool calls
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                logger.info("Agent calling tool: %s %s", block.name, block.input)
                result = _run_tool(block.name, block.input)
                tool_calls.append({"tool": block.name, "input": block.input})
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                })

        if not tool_results:
            # No tool calls but also not end_turn — extract whatever text exists
            text = next(
                (b.text for b in response.content if hasattr(b, "text")),
                "No response generated.",
            )
            return text, tool_calls

        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})

    # Exceeded max rounds — return whatever the last response said
    text = next(
        (b.text for b in response.content if hasattr(b, "text")),
        "Response limit reached.",
    )
    return text, tool_calls
