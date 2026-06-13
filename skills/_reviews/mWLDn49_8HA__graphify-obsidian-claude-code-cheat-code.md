# Review — Graphify + Obsidian + Claude Code = CHEAT CODE

- **Video:** Graphify + Obsidian + Claude Code = CHEAT CODE
- **Source:** https://www.youtube.com/watch?v=mWLDn49_8HA
- **Channel:** Chase AI
- **Reviewed:** 2026-06-13

**Summary:** 2 keep / 0 revise / 0 discard (out of 2 mined).

Both surviving skills generalize cleanly beyond the Graphify product walkthrough: they capture the
*integration discipline* and *graph-wiring principle* the speaker applied, not the tool's UI. Kept both.

## Skills

### vault-import — KEEP *(was bulk-import-integration-strategies-for-a-curated-obsidian-vault)*

- **Verdict:** keep
- **Score:** 7.5 (manifest)
- **Source:** Graphify + Obsidian + Claude Code = CHEAT CODE
- **Reasoning:** A concrete four-strategy decision framework (Standalone → Quarantine Dump → Harvest →
  Redistribute) organized along one clear axis — how much the import touches your curated main vault — with
  reversibility ordered alongside it. This is a teachable technique, not generic "be organized" advice: it
  names the failure mode (flooding a curated vault with hundreds of low-value stubs), gives a per-strategy
  trade-off, and includes the concrete promotion sequence (build Standalone first, then promote via
  Quarantine Dump, stripping the import's `.obsidian` and stray notes). Reusable for any bulk import of
  auto-generated markdown into a structured Obsidian/knowledge vault, well beyond Graphify.

### graph-wiring — KEEP *(was wire-concept-graph-stub-notes-back-to-their-source-documents)*

- **Verdict:** keep
- **Score:** 6.5 (manifest)
- **Source:** Graphify + Obsidian + Claude Code = CHEAT CODE
- **Reasoning:** A specific, non-obvious principle: a generated graph of bare concept stub-notes is "a map
  without the territory" — navigable but useless for retrieval — so pull the source corpus into the same
  vault and add a Source-doc link on every node so an agent can traverse concept → origin to reach real
  content. The skill correctly flags the many-concepts-per-document gotcha (145 docs → 591 nodes, so wiring
  is many-to-source, not one-to-one). Slightly narrower than vault-import (tied to the stub-export pattern)
  and the body could be tightened in refinement, but the technique is distinct and applies to any
  concept-extraction/graph tooling. Kept as-is for the user to decide.

## Suggested Agents

### graph-vault-importer

- **Purpose:** Safely turn an auto-generated concept-graph corpus into a usable, agent-navigable section of a
  curated Obsidian vault.
- **Composes:** `vault-import` + `graph-wiring`.
- **What the composition adds:** The two skills are sequential halves of one workflow. `vault-import` decides
  *where* the corpus lands and how reversibly (default to Standalone, then promote via Quarantine Dump);
  `graph-wiring` makes that corpus *useful* by pulling source docs in and linking every stub node to its
  origin. Run alone, `vault-import` produces a safely-penned but content-empty pile of stubs, and
  `graph-wiring` assumes the corpus is already placed somewhere sane. Composed, the agent imports without
  flooding the host vault *and* guarantees every node bottoms out in real content rather than an empty stub —
  the end-to-end "generate → place → wire → verify" loop neither skill delivers on its own.
