# Vendored: skill-creator

This directory is a **bundled, unmodified copy** of Anthropic's official
`skill-creator` skill, vendored into SkillScribe so the package is self-contained:
anyone who clones this repo can run SkillScribe's Step 5 (harden each mined skill
with the full skill-creator eval/iterate loop) **without separately installing the
skill-creator plugin**.

- **Upstream:** `skill-creator` plugin, `claude-plugins-official` marketplace (Anthropic).
- **Author:** Anthropic (support@anthropic.com).
- **License:** Apache License 2.0 — see `LICENSE.txt` in this directory.
- **Modifications:** none. Files are copied verbatim from the upstream plugin's
  `skills/skill-creator/` tree.

SkillScribe invokes this via the `Skill` tool as `skill-creator`. Because it lives
under this project's `.claude/skills/`, Claude Code auto-discovers it as a project
skill — no global install needed. If you also have the official plugin installed,
that copy (`skill-creator:skill-creator`) coexists; SkillScribe targets the bundled
one by its plain name.

To refresh this copy against a newer upstream, re-copy the plugin's
`skills/skill-creator/` tree over this directory and keep this file.
