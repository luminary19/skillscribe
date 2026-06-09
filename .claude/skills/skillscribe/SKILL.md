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

## 2. Cost gate (mandatory before any watch)

- **More than one video:** use `AskUserQuestion` to confirm before watching. Offer at minimum:
  *Watch all N* / *Dry-run (1 video, nothing written)* / *Cancel*. Do not proceed to a batch without an
  affirmative answer.
- **Exactly one video:** a brief confirmation is enough.
- If the user only wants to validate the pipeline, run a dry-run (watches one video, writes nothing):
  ```powershell
  .venv\Scripts\python.exe -m skill_miner run "<request>" --dry-run
  ```

## 3. Watch + generate

After approval, run the full chain (writes SKILL.md files for skills scoring ≥ threshold, logs the rest,
and appends to `skills/_run/manifest.json`):

```powershell
.venv\Scripts\python.exe -m skill_miner run "<request>" --yes
```

Prefer this single `run --yes` for batches. If you need finer control (e.g. confirm each video), drive the
discrete subcommands instead — `watch <url>` prints one video's raw JSON, and `generate <watch.json>`
writes its skills.

Watch the tool's stderr: it logs each skill written, each sub-threshold skill skipped, and the resolved
model id (if `gemini-3.1-pro-preview` was unavailable and it fell back, surface that to the user).

## 4. Triage + prune (reviewer subagent)

Once skills exist on disk, hand off to the reviewer subagent for fast triage:

> Spawn the `skillscribe-reviewer` agent (via the Agent tool) and point it at the `skills/` directory and
> `skills/_run/manifest.json`.

The reviewer reads every generated `skills/<kebab>/SKILL.md` plus the manifest rationale and:
- writes `skills/REVIEW.md` with a **keep / revise / discard** verdict and reasoning per skill, and a
  **## Suggested Agents** section proposing subagents composed from the kept skills;
- **deletes** the folders of skills it marks *discard*.

This is triage only — it decides what survives. The survivors are not yet polished to Claude's skill
standard; that is Step 5. If you do the triage inline instead of spawning the subagent, follow the same
contract exactly.

## 5. Harden each survivor with skill-creator (full loop)

For **each non-discarded skill** (keep *and* revise), run the **`skill-creator`** skill to bring the mined
draft up to Claude's skill format and quality. **This must run here, in the main agent** — invoke it with
the **Skill tool**, name `skill-creator`. That name resolves to the copy **bundled in this repo** at
`.claude/skills/skill-creator/` (no plugin install needed; if the user also has the `skill-creator:skill-creator`
plugin, either works). Its scripts (`scripts.run_loop`, `scripts.package_skill`, `eval-viewer/generate_review.py`)
run from that bundled directory. The `skillscribe-reviewer` subagent *cannot* do this — it has no Skill tool.
Process skills **one at a time**.

The mined `SKILL.md` is an existing draft, so enter skill-creator at its improve/eval stage rather than
authoring from scratch. Per skill, run skill-creator's loop:

1. **Draft 2–3 realistic test prompts** for the technique (the kind of request a real user would type).
2. **Run the test cases** — spawn with-skill *and* baseline subagents for each (skill-creator's Step 1–4),
   grade, and aggregate the benchmark.
3. **Open the eval viewer** (`eval-viewer/generate_review.py`) so the user reviews the outputs, then wait
   for their feedback. *(This human-review pause is intrinsic to the loop — do not skip it.)*
4. **Revise the `SKILL.md`** from the feedback + benchmark, and re-run until the user is satisfied or
   feedback is empty.
5. **Optimize the description** for triggering (`scripts/run_loop.py`), then apply `best_description` to
   the frontmatter.
6. **Package** the skill (`scripts/package_skill.py`) if a `present_files`/packaging path is available.

Preserve each skill's `## Provenance` section through the rewrite (source video, timestamps, score) — it is
SkillScribe's audit trail and skill-creator won't know to keep it.

**Throughput note (not a money gate):** the only metered, pay-per-use cost in SkillScribe is the Gemini
watch (Step 3, separate API key). This Step 5 loop runs entirely inside Claude Code on the user's
subscription — **no extra Gemini calls, no per-call dollar charges**. Its real costs are wall-clock time,
plan usage / rate-limit consumption (each skill fans out several subagent runs), and the user's review
attention. So: a single skill or a small set — just proceed. Before starting the loop over a **large**
batch of survivors, give the user a one-line heads-up that it's a long, interactive, per-skill process and
let them confirm or pick a subset.

## 6. Report

Summarize for the user: videos watched, skills written vs. skipped (with scores), what the review kept /
revised / discarded, how each survivor changed after the skill-creator loop (description/body/benchmark),
the Suggested Agents, and the paths to `skills/REVIEW.md` and the final `SKILL.md` folders (and any packaged
`.skill` files).

## Guardrails

- Never watch more than one video without explicit approval (the Gemini cost gate — that is the only
  metered-dollar step).
- The Step 5 skill-creator loop is subscription compute, not metered dollars — don't gate it as if it costs
  money; only flag time/attention before a large batch.
- Never write the API key to any file; it is environment-only.
- Only delete skill folders the reviewer explicitly marks *discard* — nothing else.
- Preserve the `## Provenance` block when skill-creator rewrites a skill.
- If a step errors twice, stop and surface it rather than guessing.
