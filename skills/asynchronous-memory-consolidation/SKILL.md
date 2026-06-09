---
name: asynchronous-memory-consolidation
description: "Distill past transcripts into a structured memory store via batch processing."
---

# Asynchronous Memory Consolidation

Run an asynchronous batch job that uses a multi-agent setup to analyze past session transcripts, extract key information, deduplicate, and write a consolidated, structured output to a new memory store.

## Steps

1. Identify an input memory store and past session transcripts.
2. Launch an asynchronous batch job with specific extraction instructions.
3. Use sub-agents to analyze transcripts and extract relevant facts.
4. Consolidate findings into a new, structured output memory store.
5. Attach the new output store to subsequent agent sessions.

## Provenance

- **Source:** [Code w/ Claude: Agents that remember](https://www.youtube.com/watch?v=geUv4CjPpxI)
- **Timestamps:** 13:54, 15:22, 22:03
- **Usefulness score:** 7/10 (model: gemini-3.1-pro-preview)
- **Why skill-worthy:** Addresses context window limits and unbounded memory growth by periodically structuring and compressing historical data.
