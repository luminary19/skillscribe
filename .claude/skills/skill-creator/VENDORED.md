# Vendored: skill-creator

This directory is a **bundled, lightly-modified copy** of Anthropic's official
`skill-creator` skill, vendored into SkillScribe so the package is self-contained:
anyone who clones this repo can run SkillScribe's Step 5 (harden each mined skill,
then optimize its triggering description and package it) **without separately
installing the skill-creator plugin**.

- **Upstream:** `skill-creator` plugin, `claude-plugins-official` marketplace (Anthropic).
- **Author:** Anthropic (support@anthropic.com).
- **License:** Apache License 2.0 — see `LICENSE.txt` in this directory.
- **Modifications (vs. upstream):**
  1. **Windows-compat patch — `claude` launcher** — `scripts/utils.py` adds a
     `claude_argv()` helper, and `scripts/run_eval.py` + `scripts/improve_description.py`
     use it instead of a bare `["claude", …]`. On native Windows `claude` is an npm
     `.cmd` shim that `subprocess` (shell=False) can't launch directly (WinError 2); the
     helper routes `.cmd`/`.bat` shims through `cmd /c`. Search the code for
     "Windows-compat patch".
  2. **Windows-compat patch — stdout streaming** — `scripts/run_eval.py` originally polled
     the `claude -p` pipe with `select.select()` + `os.read()`, which is POSIX-only:
     `select()` on a pipe (not a socket) raises `WinError 10038` on Windows, so under the
     `ProcessPoolExecutor` *every* query failed and all trigger rates came back 0.0,
     silently producing meaningless optimization scores. The read loop now consumes
     `process.stdout` as a blocking line iterator with a `threading.Timer` watchdog that
     kills the process on timeout (the helper `_kill_process`), preserving the early
     stream-event detection. Cross-platform; no `select`/`os.read`.
  3. **Pruned files** — the output-evaluation / A-B-testing machinery that SkillScribe's
     Step 5 doesn't use was removed (the eval-viewer, benchmark aggregation, and the
     grader/comparator/analyzer agents). The retained scripts cover description
     optimization (`run_loop`/`run_eval`/`improve_description`/`generate_report`),
     validation (`quick_validate`), and packaging (`package_skill`).
  Everything else is copied verbatim from the upstream `skills/skill-creator/` tree.

SkillScribe invokes this via the `Skill` tool as `skill-creator`. Because it lives
under this project's `.claude/skills/`, Claude Code auto-discovers it as a project
skill — no global install needed. If you also have the official plugin installed,
that copy (`skill-creator:skill-creator`) coexists; SkillScribe targets the bundled
one by its plain name.

To refresh this copy against a newer upstream, re-copy the plugin's
`skills/skill-creator/` tree over this directory, then re-apply the two modifications
above (the Windows-compat patch and the file pruning) and keep this file.
