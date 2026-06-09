# SkillScribe Review

**Summary:** 1 keep / 1 revise / 0 discard (out of 2 skills).

Source video for both: *Code w/ Claude: Agents that remember* — https://www.youtube.com/watch?v=geUv4CjPpxI (model: gemini-3.1-pro-preview).

## Per-skill verdicts

### asynchronous-memory-consolidation — **keep** (score 7)
Source: *Code w/ Claude: Agents that remember*.
Concrete, reusable technique: an offline batch job that uses sub-agents to read past transcripts, extract and dedupe facts, and write a structured, compressed memory store that is then attached to future sessions. This directly addresses context-window and unbounded-growth problems and is distinct from the storage-plumbing skill below — it is the "what to do with the store over time" half. Steps are ordered and actionable; correctness is sound (consolidation as a separate async pass is a recognized pattern). Leave as-is.

### persistent-agent-memory-implementation — **revise** (score 6)
Source: *Code w/ Claude: Agents that remember*.
Worth keeping: it captures the concrete plumbing for cross-session recall (persistent store + mount into the session container + file-system tools like bash/grep so the agent can read/write). It is distinct from the consolidation skill (this is the storage substrate; that is the maintenance loop). However the body is slightly thin and risks reading as generic "give the agent a database." Concrete change to make it teachable and non-obvious: add a note on *memory layout and read discipline* — e.g., a conventional path/file scheme (a top-level `MEMORY.md` index plus topic files), and instruct the agent to read the index at session start and append (not overwrite) on save — so the skill teaches the convention, not just "mount a disk." No correctness issues; the revise is purely to sharpen scope and add the layout/read-on-start detail.

## Suggested Agents

### memory-equipped-agent-builder
One-line purpose: stand up an agent that recalls across isolated sessions and keeps that memory from rotting.
Composes: `persistent-agent-memory-implementation` + `asynchronous-memory-consolidation`.
What the composition adds: the first skill only gives an agent a raw place to read/write; the second only describes an offline cleanup pass. Combined, the agent-builder wires the live read/write path *and* schedules the consolidation job against the same store — delivering an end-to-end memory lifecycle (capture → persist → periodically distill → re-attach) that neither skill provides alone.
