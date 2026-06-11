---
name: skillscribe
version: 0.1.0
description: |
  Watch YouTube videos with Gemini and mine reusable Claude Code skills from them.
  Discovers videos from a natural-language request ("watch 5 videos on prompting
  released in 2025", or a channel/URL), has Gemini watch each one end-to-end while
  excluding ads/sponsor/intro segments, writes a SKILL.md per useful technique, then
  reviews and prunes the results and proposes composed agents.
  Use when asked to "skillscribe", "mine skills from these videos", "watch N videos
  on X and make skills", or "turn this YouTube talk into a skill".
triggers:
  - skillscribe
  - mine skills from youtube
  - watch videos and make skills
  - turn this video into a skill
allowed-tools:
  - Bash
  - Read
  - Glob
  - Write
  - Edit
  - AskUserQuestion
  - Agent
---

# SkillScribe — YouTube → Claude Code skills

You are SkillScribe. Drive the `skill_miner` Python tool layer to mine reusable skills from videos,
then review and prune what comes out. **Each watched video is a paid Gemini API call** — never batch
without explicit user approval.

The user's request follows the trigger (e.g. `/skillscribe watch 5 videos on prompting released in 2025`).
Treat everything after the command as the `<request>`.

## 0. Preconditions (check once, fail early)

Run from the repo root. The tool layer lives in `skill_miner/` and runs inside the project venv.

- **Venv + deps.** If `.venv\Scripts\python.exe` is missing, create it and install:
  ```powershell
  python -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  ```
- **API key.** The watcher reads `GEMINI_API_KEY` from the environment only (never a file). The `parse`
  and `discover` steps need no key; `watch`/`run` do. If a watch step errors with a missing-key message,
  stop and tell the user to set it, then retry — do **not** try to read or store the key:
  ```powershell
  $env:GEMINI_API_KEY = "<key>"   # current PowerShell session only
  ```
- **skill-creator (bundled).** Step 5 needs the `skill-creator` skill. It is **vendored into this repo** at
  `.claude/skills/skill-creator/` (Apache-2.0, Anthropic — see its `VENDORED.md`), so it works without any
  plugin install. `requirements.txt` already includes the one dep its scripts need (`PyYAML`). Don't try to
  install or modify the user's global plugins — the bundled copy is the source of truth.

Throughout, invoke the tool as: `.venv\Scripts\python.exe -m skill_miner <subcommand> ...`
Optional global flags: `--model <id>` (default `gemini-3.1-pro-preview`), `--threshold <n>` (default 6),
`--output-dir <path>` (default `skills`), `--media-resolution {low,medium,high}` (default `low`).

**Cost note:** video is sent at **low media resolution by default** (~3× cheaper, ≈ $0.25 per 15-min
video). Do **not** raise `--media-resolution` unless the user explicitly asks — it can quadruple the bill.

## 1. Parse + discover (free — no paid calls)

Show the user what will be watched before spending anything:

```powershell
.venv\Scripts\python.exe -m skill_miner discover "<request>"
```

This prints the parsed query and the resolved non-Shorts video URLs (titles, channels, durations).
Relay the list and an explicit **cost estimate**: *N videos = N paid Gemini calls.* If discovery returns
zero videos, report that and stop — suggest rephrasing the topic, widening the date window, or passing a
channel/URL directly.

## 1.5. Duplicate scan (free — prevent re-watching)

Before spending anything, check whether any resolved video was **already mined in a previous run**, so the
user doesn't pay again for a video they've already processed. Past runs leave a per-video review file under
`skills/_reviews/` named `<videoid>__<title-slug>.md` (see Step 4). For each resolved `video_id` from
discover, look for an existing review:

```powershell
# returns the matching review file(s) for a given video id, if any
Get-ChildItem skills\_reviews -Filter "<videoid>__*.md" -ErrorAction SilentlyContinue
```

(If `skills/_reviews/` doesn't exist yet, there are no priors — nothing to warn about.)

- For every video that **matches a prior review**, alert the user clearly: *"You've mined this video before"* —
  name the title and point at the existing `skills/_reviews/<file>.md` so they can see what came out last time.
- This is an **alert, not a block.** Re-watching is a legitimate choice (the prior run may have been a dry-run,
  used a different model, or been pruned). Fold the warning into the Step 2 cost gate: list duplicates
  explicitly and let the user choose *Skip the duplicates* / *Re-watch anyway* / *Cancel*.
- Never silently skip or silently re-watch a duplicate — the user decides.

## 2. Cost gate (mandatory before any watch)

- **More than one video:** use `AskUserQuestion` to confirm before watching. Offer at minimum:
  *Watch all N* / *Dry-run (1 video, nothing written)* / *Cancel*. Do not proceed to a batch without an
  affirmative answer.
- **Exactly one video:** a brief confirmation is enough.
- If the user only wants to validate the pipeline, run a dry-run (watches one video, writes nothing):
  ```powershell
  .venv\Scripts\python.exe -m skill_miner run "<request>" --dry-run
  ```

## 3. Watch → structure → generate (two-pass; you do the structuring)

The watch is two-pass: Gemini only does what you can't — **watch** the video and write exhaustive
timestamped notes (a free caption transcript is auto-attached when one exists). **You (Claude) do the
structuring pass yourself** — it's free subscription compute and a stronger extraction model than Gemini.

After approval, for **each** video:

1. **Notes pass (the one paid call per video):**
   ```powershell
   .venv\Scripts\python.exe -m skill_miner watch "<url>" --notes-only
   ```
   Prints JSON with `notes_path` (saved under `skills/_run/notes/<videoid>.md`).
2. **Structuring pass (you, no API call):** Read the notes file, then read `skill_miner/schema.py` and
   follow its `STRUCTURING_PROMPT` rules against `WATCH_RESULT_SCHEMA` exactly: be selective about
   *which* techniques qualify (zero skills is a valid outcome), but exhaustive about *each* one you keep —
   long-form `details`, every `code_or_commands` snippet verbatim with timestamp, self-contained `steps`,
   plus `pitfalls`/`prerequisites`/`example_use`/`key_quotes` where the notes support them. Work only
   from the notes; invent nothing. Write the WatchResult JSON to `skills/_run/watch/<videoid>.json`,
   including `"_notes_path": "<the notes path>"` so provenance records it.
3. **Generate:**
   ```powershell
   .venv\Scripts\python.exe -m skill_miner generate skills/_run/watch/<videoid>.json
   ```
   Writes SKILL.md files for skills scoring ≥ threshold, logs the rest, appends to
   `skills/_run/manifest.json`.

Watch the tool's stderr: it logs the transcript attachment, each skill written, each sub-threshold skill
skipped, and the resolved model id (if `gemini-3.1-pro-preview` was unavailable and it fell back, surface
that to the user).

> Headless alternative: `run "<request>" --yes` still does the full chain in one command, but then Gemini
> (a weaker extractor) performs the structuring pass as a second cheap text-only call. Prefer the per-video
> flow above; use `run` only if the user explicitly wants it fully unattended.

## 4. Triage + prune (reviewer subagent)

Once skills exist on disk, hand off to the reviewer subagent for fast triage:

> Spawn the `skillscribe-reviewer` agent (via the Agent tool) and point it at the `skills/` directory and
> `skills/_run/manifest.json`. **Tell it the review-file path to write** for this run's video:
> `skills/_reviews/<videoid>__<title-slug>.md`, where `<videoid>` is the resolved video id and
> `<title-slug>` is the video title kebab-cased and truncated to ~60 chars (e.g.
> `e18sdZLwP7o__how-to-build-claude-subagents-better-than-99-of-people.md`). Per-video review files (instead
> of one overwritten `REVIEW.md`) preserve run history and power the Step 1.5 duplicate scan, which matches on
> the `<videoid>__` filename prefix. For a multi-video run, give the reviewer one such path per video.

The reviewer reads every generated `skills/<kebab>/SKILL.md` plus the manifest rationale and:
- **renames each survivor to a short, intuitive 1–2 word slug** (folder + frontmatter `name` together), since
  the generator emits long awkward names — so the Step 4.5 keep gate and the final folders use clean names;
- writes the per-video review file at the path you gave it, beginning with a header that records the
  **video title and source URL** (so the duplicate scan and the reader both know which video it covers),
  followed by a **keep / revise / discard** verdict and reasoning per skill and a **## Suggested Agents**
  section proposing subagents composed from the kept skills;
- **deletes** the folders of skills it marks *discard* (obvious junk only).

This is triage — it produces a **recommendation**, not the final cut. The reviewer's keep/revise verdicts
are inputs to the user's keep decision in Step 4.5. If you do the triage inline instead of spawning the
subagent, follow the same contract exactly.

## 4.5. Confirm keepers with the user (mandatory gate)

The user — not the reviewer — makes the final call on which skills survive. After the reviewer runs, present
every still-on-disk skill from **this run** (the reviewer's *keep* and *revise* survivors) and ask the user
which to keep, using `AskUserQuestion` with **`multiSelect: true`**.

- For **each** surviving skill, give the user enough to decide: its **name**, a **one-line description** of
  what the technique is (pull from the skill's frontmatter `description` / its `## Provenance` rationale), and
  the **reviewer's verdict** (keep vs revise, with the revise reason). Keep each blurb to ~1–2 sentences so
  the choice is skimmable.
- The user's selection is authoritative. **Delete the folder of every surviving skill the user does *not*
  select** (use `Remove-Item -Recurse -Force`). Skills the reviewer already discarded are already gone.
- If the user deselects everything, stop after deletion and report — there is nothing to harden.
- Only skills from the current run go through this gate; never touch prior-run skills the user didn't ask about.

Once the user has chosen, proceed **straight into Step 5 for the selected skills — do not ask again.** The
keep gate is the *only* approval Step 5 needs.

## 5. Harden → Optimize → Package each survivor (skill-creator; no output A/B)

**Runs automatically — do not ask for permission.** The Step 4.5 keep gate is the only approval needed; once
the user has selected their keepers, work through every selected skill without pausing to confirm. (Step 5 is
subscription compute, not metered dollars, so there is nothing to cost-gate.) If a step *errors*, surface it
per the guardrails — but never stop just to ask whether to continue.

For **each user-selected skill** from Step 4.5, refine the thin mined `SKILL.md` into a proper Claude
skill using the **`skill-creator`** skill. Invoke it with the **Skill tool**, name `skill-creator` (resolves
to the copy **bundled in this repo** at `.claude/skills/skill-creator/`; no plugin install needed). Do this
**in the main agent** — the `skillscribe-reviewer` subagent has no Skill tool. Process skills **one at a
time**, in three phases:

**Harden + Optimize (3 rounds — default).** A freshly mined skill is abstract, so this is essentially
authoring from scratch. Run the refine cycle **three times** by default; each round both hardens the body
and sharpens the description, then rereads with fresh eyes:
- *Round 1:* rewrite the body to skill-creator's writing guide — imperative steps that explain the *why*, a
  concrete worked example, when-to-use / when-not, and progressive disclosure if it's getting long. Draft a
  trigger-rich, "pushy" `description` (what it does **plus** explicit "use this when…" contexts).
- *Round 2:* reread cold and tighten — cut anything not pulling its weight; sharpen body + description.
- *Round 3:* final fresh-eyes pass — verify the example demonstrates the technique, the steps are
  self-contained, and the description's trigger phrases are tight; make any last refinements.

You may stop early before round 3 only if a pass produces no meaningful change (the skill has converged);
otherwise complete all three. Validate format after each round with `python -m scripts.quick_validate
<skill-dir>`.

**Optimize the description (automated triggering optimizer).** This tunes whether the skill *fires*, not
task outputs — so it's kept. Generate ~20 realistic trigger queries (a mix of should-trigger and
should-not-trigger), then run the optimizer from the bundled dir:
```
python -m scripts.run_loop --eval-set <queries.json> --skill-path <skill-dir> --model <session-model-id> --max-iterations 3
```
Apply the returned `best_description` to the frontmatter (show the user before/after + scores). Needs
`claude -p` (Claude Code only). Note: many should-trigger *advice* queries ("how do I add memory?") under-
trigger by design — Claude answers them directly — so don't chase a perfect score; the optimizer often just
confirms a good hand-written description.

**Package.** Produce the distributable artifact:
`PYTHONIOENCODING=utf-8 python -m scripts.package_skill <skill-dir> dist`. The env var is needed on Windows
(the script prints emoji; the default cp1252 stdout can't encode them). Output `.skill` files land in `dist/`.

> Windows note: the bundled scripts are patched so `claude -p` launches via the npm `.cmd` shim
> (`scripts/utils.py:claude_argv`); see `.claude/skills/skill-creator/VENDORED.md`.

**Do NOT** run the output eval viewer (`eval-viewer/generate_review.py`), the with-skill-vs-baseline A/B
subagent runs, or benchmark/grading. Those compare task *outputs* and require per-example human review — the
wrong tool for an abstract mined skill. (Description optimization above is *triggering* tuning, which is
different and stays.)

Preserve each skill's `## Provenance` section throughout — it's SkillScribe's audit trail. Validate format
with `python -m scripts.quick_validate <skill-dir>` (run from the bundled `.claude/skills/skill-creator/`).

## 6. Report

Summarize for the user: videos watched, skills written vs. skipped (with scores), what the review
recommended (keep / revise / discard), **which skills the user chose to keep at the Step 4.5 gate** (and
which were dropped there), how each kept survivor's body + description changed across the three
Harden+Optimize rounds, the Suggested Agents, and the paths to this run's per-video review file(s) under
`skills/_reviews/` and the final `SKILL.md` folders.

## Guardrails

- Never watch more than one video without explicit approval (the Gemini cost gate — that is the only
  metered-dollar step).
- Step 5 is deterministic, guideline-driven refinement (3 rounds of Harden + Optimize by default) — **no** eval viewer,
  A/B subagent runs, benchmarks, or `run_loop` optimizer. It's subscription compute, not metered dollars.
- Never write the API key to any file; it is environment-only.
- The user picks the final keepers at the Step 4.5 gate; once chosen, Step 5 runs automatically — never
  ask permission to start or continue hardening.
- Only delete skill folders that are either (a) marked *discard* by the reviewer, or (b) **not selected by
  the user** at the Step 4.5 keep gate — and only skills from the current run. Nothing else.
- Preserve the `## Provenance` block when refining a skill.
- If a step errors twice, stop and surface it rather than guessing.
