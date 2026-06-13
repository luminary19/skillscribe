---
name: vault-import
description: "Choose how to merge a large auto-generated markdown corpus — knowledge-graph exports (e.g. Graphify), bulk AI-generated notes, imported docs, scraped web clippings, a Notion/Roam dump — into a curated Obsidian (or other markdown) vault without flooding it. Weighs four integration strategies (Standalone, Quarantine Dump, Harvest, Redistribute) along one axis: how much the import touches your main vault, trading reversibility for coherence. Use this whenever you're about to bulk-import hundreds or thousands of generated notes into an existing vault, importing a Graphify or knowledge-graph output into Obsidian, worried a big import will swamp your templates / Dataview / graph view, or deciding where generated notes should live and how reversibly."
---

# Bulk-Importing a Generated Corpus into a Curated Vault

You have an Obsidian vault you've carefully structured — folders, naming conventions, frontmatter, Dataview queries, templates, a graph view that actually means something. Now you have a large pile of *auto-generated* markdown to bring in: a knowledge-graph export (e.g. Graphify), a batch of AI-written notes, imported documentation, scraped web clippings, an exported Notion/Roam dump. Often hundreds or thousands of files carrying their own web of links.

Dumping that straight into your vault is the mistake. A few hundred low-value notes will swamp your graph view, pollute your Dataview queries, and bury the structure you maintain. The real decision isn't *whether* to import — it's **how much the import should touch your main vault**, which trades directly against how reversible the import is and how coherent the result feels.

This skill gives you four strategies along that one axis. Pick one *deliberately* before you import, instead of discovering the consequences after.

## When to use this

- You're about to bring a large generated markdown corpus into an existing, curated vault.
- The corpus is big enough to matter — roughly hundreds of notes, or enough that it would visibly change your graph, search, or Dataview results.
- You care about your vault's structure and don't want it flooded.

**When not to bother:** a handful of notes, a throwaway vault, or a corpus you'll read once and delete — just dump those and move on. The ceremony here is for protecting a vault you've invested in.

## The four strategies

They sit on a single axis — **how much does the import touch your main vault?** As you go down the list, integration increases and reversibility decreases.

| # | Strategy | What you do | Touches main vault? | Reversibility |
|---|----------|-------------|---------------------|---------------|
| 1 | **Standalone** | Generate the corpus into its *own* separate vault; open it only when you want it | No | Trivial — just don't open it |
| 2 | **Quarantine Dump** | Drop the whole output into ONE subfolder of the main vault, excluded from your machinery | Yes, but penned | Delete the one folder |
| 3 | **Harvest** | Build Standalone first, then pull only the relevant notes into the main vault | Yes — only the keepers | Remove the keepers |
| 4 | **Redistribute** | Pull everything in and re-file each note into the right existing folder, matching your naming + frontmatter | Yes — fully assimilated | Hard — it's one-way |

**1. Standalone.** The corpus lives in its own vault directory and never touches your main one. You still get the Obsidian ecosystem — UI, plugins, graph view — but in a sandbox. Right when you want to *reference* something while keeping it siloed (a codebase graph, a docs set). Many generators support this directly (e.g. an `--obsidian-dir <path>` flag that writes a standalone vault).

**2. Quarantine Dump.** Drop the entire output into a single, clearly named subfolder of your main vault (e.g. `imports/<name>/`) and make sure your machinery — templates, Dataview, automations, ideally graph-view filters — *excludes* that folder. The win is reversibility: because everything is penned in one place, if you dislike how it fits you delete that one folder and your vault is exactly as before. Good when you want the corpus searchable and link-reachable from your vault but aren't ready to commit to integrating it.

**3. Harvest.** Build Standalone first (#1), then pull *only the notes you actually want* into your main vault, filing them properly as you go. Touches the main vault, but only with keepers. Good when the corpus is mostly noise around a valuable subset — e.g. you only want the notes about one subsystem. An agent (Claude Code) shines here: point it at the standalone vault and have it copy in just the relevant notes.

**4. Redistribute.** Pull the whole corpus in and re-file every note into wherever it belongs in your existing structure, rewriting names and frontmatter to match your conventions. The most work and the hardest to undo — the notes are scattered throughout your vault rather than penned in one place, so there's no single folder to delete. But it produces the most coherent result: the import becomes indistinguishable from notes you wrote yourself. Reserve it for a corpus you're confident belongs fully assimilated, and back up first.

## How to choose

Walk down the axis and stop at the first that fits:

1. **Want it in your main vault at all?** No → **Standalone** (the default for "I just want to browse this in Obsidian").
2. **Want it reachable but reversible as a block?** → **Quarantine Dump**.
3. **Want only a curated slice, not the whole thing?** → **Harvest**.
4. **Want it fully woven in, and you're sure?** → **Redistribute** (back up first).

When in doubt, **start lower on the axis.** You can always promote later — Standalone → Quarantine → Harvest/Redistribute — but you can't easily un-scatter a Redistribute.

## Recommended workflow: build standalone, then promote

The safest path is layered: **generate Standalone first, inspect it, then promote** to a deeper strategy only once you've seen what you're actually dealing with. Every early step stays reversible.

When you promote an imported vault *into* a host vault, clean up the artifacts a standalone vault carries that would collide with the host:

- **Strip the import's own `.obsidian/` config folder** — you don't want its settings, plugins, or hotkeys overwriting your vault's.
- **Remove stray notes** the generator left behind (a default daily note, a scratch file).
- Keep the import penned under its subfolder unless you're deliberately Redistributing.

## Pitfalls

- **Flooding.** Dumping a large corpus directly into a curated vault swamps your graph view, Dataview queries, and search with hundreds of low-value notes. This is the whole problem the four strategies exist to prevent.
- **Redistribute is one-way.** Once notes are scattered into your folders with rewritten names/frontmatter, there's no single folder to delete — you can't cleanly back it out. Don't reach for it first.
- **Colliding config.** A promoted vault's leftover `.obsidian/` config or stray daily note can clobber or clutter the host vault. Strip them during the move.
- **Stub-only notes.** Generated corpora — especially knowledge-graph exports — are often just titles + links with no real content. They inflate your note count without adding value, which argues for keeping them Standalone or Quarantined rather than Redistributed, unless you also wire each note to its real source content.

## Worked example

Someone wanted the official Claude Code documentation (171 pages) as a browsable knowledge graph inside Obsidian, without polluting their "command center" main vault. They:

1. Ran a knowledge-graph tool (Graphify) over the docs, producing ~590 concept notes and ~685 links.
2. Generated them as a **Standalone** vault first (`graphify-out/cc-docs/`) and opened it to inspect — fully reversible.
3. Once satisfied, **promoted via Quarantine Dump** into `the-vault/graph-imports/claude-code-docs/` — one subfolder, excluded from their machinery. During the move the import's `.obsidian` config was stripped and a stray daily note removed.

Result: *"Real vault untouched. Everything outside it, exactly as planned."* The whole 600-note corpus is searchable and link-reachable from the vault, yet quarantined to one deletable folder — and because they built Standalone first, every step until the final promotion was reversible.

## Provenance

- **Source:** [Graphify + Obsidian + Claude Code = CHEAT CODE](https://www.youtube.com/watch?v=mWLDn49_8HA)
- **Watch notes:** skills\_run\notes\mWLDn49_8HA.md
- **Timestamps:** 06:41-08:38, 08:39-10:50, 10:51-12:39, 13:50-16:25
- **Usefulness score:** 7.5/10
- **Why skill-worthy:** A concrete, non-obvious decision framework organized along a single clear axis (how much the import touches your main vault), with explicit trade-offs and reversibility ordering. Reusable far beyond Graphify: it applies to any bulk import of auto-generated markdown into a curated Obsidian/knowledge vault.
