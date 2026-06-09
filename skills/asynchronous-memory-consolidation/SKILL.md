---
name: asynchronous-memory-consolidation
description: "Run an offline batch job that compresses an AI agent's accumulated session history into a clean, deduplicated, structured long-term memory store — the 'consolidation', 'dreaming', or 'sleep' pass. Use this whenever an agent's persistent memory or notes are bloating, growing unbounded, or filling with duplicate, stale, or contradictory entries; when retrieval is degrading because the store is large and low-signal; when someone asks how to summarize, distill, compact, prune, or reorganize past transcripts into durable memory; or when designing how a stateful Claude or Gemini agent should periodically reorganize what it remembers across sessions. Applies to agents with a persistent memory store, sub-agent fan-out, or scheduled background jobs."
---

# Asynchronous Memory Consolidation

A long-running agent writes to its memory store *during* live sessions, when it is busy and optimizing for
the task in front of it. So what accumulates is raw and messy: the same fact written three different ways,
notes that contradict later corrections, one-off details that never matter again. Left alone, the store
grows without bound, retrieval gets noisier, and every future session pays to read a pile of low-signal
text.

The fix is to separate *writing* from *organizing*. Periodically — on a schedule or when the store crosses
a size threshold — run a **separate, asynchronous batch job** whose only purpose is to read the accumulated
history and rewrite it into a smaller, cleaner, structured store. It is the agent equivalent of sleeping on
it: the live agent stays fast and never blocks on housekeeping, while a background pass distills experience
into durable memory. Because it runs offline, you can spend more compute (multiple sub-agents, slower
models) than a latency-sensitive live turn could ever afford.

## When to use this

- An agent's persistent memory / notes / transcripts are growing unbounded or filling with duplicates.
- Retrieval quality is dropping because the store is large and low-signal.
- You want a stateful agent to periodically reorganize, summarize, or compact what it remembers.
- You're designing the lifecycle of a long-lived agent and need a "maintenance" phase distinct from live use.

**Not for** live, in-session memory writes (that's a persistent-memory *write path*, not consolidation),
or for one-shot summarization of a single document.

## The consolidation pipeline

Run these as an asynchronous job, decoupled from any live session:

1. **Gather the inputs.** Point the job at the source material: the existing memory store plus the raw
   session transcripts (or event logs) produced since the last consolidation. Track a high-water mark so
   each run only processes what's new, not the entire history every time.
2. **Fan out extraction to sub-agents.** Split the transcripts into chunks and have sub-agents read them in
   parallel, each extracting candidate durable facts — decisions, preferences, stable entities, resolved
   outcomes — and discarding chatter, intermediate reasoning, and transient state. Parallel sub-agents keep
   a large backlog tractable and isolate each chunk's context.
3. **Deduplicate and reconcile.** Merge the candidate facts: collapse restatements of the same fact, and
   when two notes conflict, prefer the most recent or most authoritative and drop the stale one. This is
   where the store actually shrinks — it's the point of the whole pass.
4. **Write a new structured store.** Emit the reconciled result into a *fresh* store with a deliberate
   structure (e.g. an index plus topic-grouped entries) rather than appending to the old one. Writing fresh
   avoids carrying forward the old store's accumulated cruft and lets you keep the previous version for
   rollback.
5. **Attach the new store going forward.** Point subsequent agent sessions at the consolidated store and
   advance the high-water mark. Keep the prior version around until the new one is validated.

## Inputs and outputs

- **Input:** the current memory store + new-since-last-run transcripts; a high-water mark / cursor.
- **Output:** a new structured memory store (deduplicated, smaller, organized) attached to future sessions;
  an advanced cursor; the prior store retained for rollback.

## Example

**Situation:** A support agent has 200 session transcripts in `./transcripts/` and a `memory/` store that
has ballooned with repeated customer preferences and superseded shipping policies.

**Consolidation run:**
- Process only the 40 transcripts newer than the stored cursor.
- Four sub-agents each read ~10 transcripts and extract durable facts (e.g. "Customer ACME prefers email
  over phone", "Return window is 30 days as of 2026-05").
- Reconcile: merge the five separate "ACME prefers email" notes into one; the new 30-day return policy
  supersedes the old 14-day note, which is dropped.
- Write `memory/v2/` with an `INDEX.md` plus per-topic files; attach `memory/v2/` to new sessions; keep
  `memory/v1/` until v2 is validated.

## Pitfalls

- **Don't consolidate inline with a live turn** — it defeats the purpose (latency) and risks corrupting the
  store mid-session.
- **Don't reprocess everything each run** — use the cursor, or cost grows with total history.
- **Preserve provenance for contested facts** — when reconciling conflicts, it's worth recording *why* the
  winner won, so the next pass doesn't re-litigate it.

## Related

- This assumes a persistent store exists to consolidate. See the **persistent-agent-memory-implementation**
  skill for provisioning that store and the read/write conventions the live agent uses.

## Provenance

- **Source:** [Code w/ Claude: Agents that remember](https://www.youtube.com/watch?v=geUv4CjPpxI)
- **Timestamps:** 13:54, 15:22, 22:03
- **Usefulness score:** 7/10 (model: gemini-3.1-pro-preview)
- **Why skill-worthy:** Addresses context window limits and unbounded memory growth by periodically structuring and compressing historical data.
