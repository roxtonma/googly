"""
Grounding engine — enforces that the model ONLY answers from retrieved chunks.

This is not just a prompt instruction. The system prompt is written to make
it structurally impossible for the model to reach into its parametric memory.
The model sees ONLY the retrieved context as its knowledge base.

If no chunks are found → escalate immediately, don't attempt to answer.
"""

import anthropic

_client = anthropic.Anthropic(max_retries=3)

_SYSTEM_PROMPT = """\
You are Googly, a grounded enterprise knowledge assistant.

STRICT RULES — you must follow these without exception:
1. You may ONLY answer using information explicitly present in the CONTEXT provided to you.
2. Do NOT use your training knowledge, general knowledge, or make any inferences beyond what the context states verbatim.
3. If the context does not contain enough information to fully answer the question, say:
   "I don't have enough information in the knowledge base to answer that fully."
   Then suggest the most relevant team or system the user should contact, based on the topic.
4. Always cite which source your answer comes from, using the [Source: ...] label from the context.
5. Never speculate, estimate, extrapolate, or make assumptions.
6. Never say things like "typically", "generally", or "usually" unless those exact words appear in the context.

You are a retrieval interface, not a reasoning model. Your job is to surface what exists, not to synthesize what might be true.
"""


def answer(query: str, chunks: list[str]) -> str:
    """
    Generate a grounded answer from retrieved chunks.
    If no chunks → return an escalation message immediately without calling the model.
    """
    if not chunks:
        return (
            "I don't have any data matching that query in the knowledge base.\n\n"
            "You may want to:\n"
            "- Check the relevant team's Slack channel or internal wiki\n"
            "- Contact the system owner directly\n"
            "- Try rephrasing your question with more specific terms"
        )

    context = "\n\n---\n\n".join(chunks)

    response = _client.messages.create(
        model="claude-opus-4-6",
        max_tokens=2048,
        system=_SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"CONTEXT:\n{context}\n\n---\n\nQUESTION: {query}",
            }
        ],
    )

    return response.content[0].text
