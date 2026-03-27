"""
Googly — Enterprise Knowledge Assistant (v1 CLI)

Run:
    ANTHROPIC_API_KEY=your_key python main.py

The system will:
  1. Take your question
  2. Classify intent (domain + keywords) via Claude
  3. Look up the metadata catalog to find relevant source partitions
  4. Fetch content from those partitions only
  5. Pass the retrieved chunks to Claude as the ONLY context
  6. Return a grounded answer (or an escalation if no data found)
"""

import os
import sys
from router import route
from grounding import answer


def print_separator():
    print("\n" + "─" * 60 + "\n")


def main():
    print("\n╔══════════════════════════════════════════════════════════╗")
    print("║        Googly — Enterprise Knowledge Assistant           ║")
    print("║        v1 · Skeleton + Mock Data                        ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print("\nAvailable knowledge domains: hr · engineering · finance · marketing")
    print("Try: 'What are the onboarding benefits?' or 'How did Q2 revenue perform?'")
    print("Type 'exit' to quit.\n")

    while True:
        try:
            query = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\nGoodbye.")
            break

        if not query:
            continue
        if query.lower() in ("exit", "quit", "q"):
            print("Goodbye.")
            break

        print("\nRouting...")

        try:
            chunks, intent = route(query)
        except Exception as e:
            print(f"[Router error] {e}")
            continue

        domain = intent.get("domain", "unknown")
        keywords = intent.get("keywords", [])
        print(f"Intent → domain: {domain} | keywords: {keywords}")
        print(f"Sources matched: {len(chunks)}")

        if chunks:
            print(f"Partitions hit: {', '.join(c.split('|')[1].strip().replace('Partition: ', '') for c in chunks)}")

        print_separator()

        try:
            response = answer(query, chunks)
        except Exception as e:
            print(f"[Grounding error] {e}")
            continue

        print(f"Googly: {response}")
        print_separator()


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY environment variable not set.")
        print("Run with: ANTHROPIC_API_KEY=your_key python main.py")
        sys.exit(1)
    main()
