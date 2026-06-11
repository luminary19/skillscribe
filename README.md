<!-- ╔══════════════════════════════════════════════════════════════════════╗ -->
<!-- ║                          S K I L L S C R I B E                         ║ -->
<!-- ╚══════════════════════════════════════════════════════════════════════╝ -->

<div align="center">

<a href="https://github.com/luminary19/skillscribe">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=700&size=42&pause=1000&color=6366F1&center=true&vCenter=true&width=620&height=80&lines=SkillScribe;Write.+Track.+Master." alt="SkillScribe" />
</a>

<p>
  <em>Turn what you learn into a record you can actually see.</em>
</p>

<br/>

<!-- ░░░ live, auto-updating badge row ░░░ -->

<a href="https://github.com/luminary19/skillscribe/stargazers">
  <img alt="Stars" src="https://img.shields.io/github/stars/luminary19/skillscribe?style=for-the-badge&logo=github&logoColor=white&label=STARS&labelColor=0D1117&color=6366F1" />
</a>
<a href="https://github.com/luminary19/skillscribe/blob/main/LICENSE">
  <img alt="License" src="https://img.shields.io/github/license/luminary19/skillscribe?style=for-the-badge&logo=opensourceinitiative&logoColor=white&label=LICENSE&labelColor=0D1117&color=22C55E" />
</a>
<a href="#-tools">
  <img alt="Tools" src="https://img.shields.io/badge/TOOLS-Claude_%E2%98%85_Gemini-F59E0B?style=for-the-badge&logo=toolbox&logoColor=white&labelColor=0D1117" />
</a>
<a href="https://github.com/luminary19/skillscribe/releases">
  <img alt="Changelog" src="https://img.shields.io/github/v/release/luminary19/skillscribe?style=for-the-badge&logo=keepachangelog&logoColor=white&label=CHANGELOG&labelColor=0D1117&color=EC4899&display_name=tag&sort=semver" />
</a>

<br/>
<br/>

<!-- ░░░ quick nav ░░░ -->

<a href="#-tools"><b>Tools</b></a> &nbsp;•&nbsp;
<a href="https://github.com/luminary19/skillscribe/releases"><b>Changelog</b></a> &nbsp;•&nbsp;
<a href="https://github.com/luminary19/skillscribe/blob/main/LICENSE"><b>License</b></a> &nbsp;•&nbsp;
<a href="https://github.com/luminary19/skillscribe/issues"><b>Issues</b></a>

<img src="https://raw.githubusercontent.com/Anmol-Baranwal/Cool-GIFs-For-GitHub/main/Rainbow%20Line/rainbow_2.gif" width="100%" height="3px" alt="" />

</div>

## 🧰 Tools

SkillScribe currently works alongside these AI coding tools:

<p>
  <img alt="Claude" src="https://img.shields.io/badge/Claude-D97757?style=for-the-badge&logo=anthropic&logoColor=white&labelColor=0D1117" />
  <img alt="Gemini" src="https://img.shields.io/badge/Gemini-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white&labelColor=0D1117" />
</p>

| Tool | Vendor | Status |
| :--- | :--- | :--- |
| **Claude** | Anthropic | ✅ Supported |
| **Gemini** | Google | ✅ Supported |

> More integrations on the way — see the [Changelog](https://github.com/luminary19/skillscribe/releases).

## 🛠️ How it works

SkillScribe watches YouTube videos with **Gemini** (natively, via URL — no downloading) and selectively
mines the reusable techniques into **Claude Code skills**. Most of a talk is filler, ads, and intros;
SkillScribe extracts only what's worth keeping, scores it, and prunes the rest.

The watch is **two-pass**: Gemini's one paid video call produces exhaustive timestamped notes (verbatim
code/commands, quotes, reasoning — anchored by a free caption transcript fetched via yt-dlp), then the
notes are structured into scored skills. In the agent flow Claude does that structuring for free; the
standalone CLI uses a cheap Gemini text-only call instead.

```
request ─▶ discover ─▶ watch (Gemini) ─▶ structure ─▶ generate ─▶ triage + prune ─▶ harden + optimize
 "watch 5    (yt-dlp)    exhaustive notes:    notes →     score-     keep/revise/      3 rounds, skill-creator
  videos on              video+audio+free     skills      gated      discard +         guidelines: rewrite body
  prompting"             transcript; excludes (Claude,    per tech   Suggested Agents  + trigger-rich description
                         ads/intros           free)
```

Two layers:

- **Agent surface** — a callable `/skillscribe` Claude Code skill plus a `skillscribe-reviewer` subagent
  (`.claude/`). This is what you invoke; it orchestrates the loop and confirms cost before watching, then
  runs the official **`skill-creator`** skill on each survivor to bring it up to Claude's skill standard.
- **Tool layer** — the `skill_miner` Python package the agent drives, with deterministic subcommands.

## 🚀 Usage

### As a Claude Code agent (recommended)

From the repo, just ask:

```
/skillscribe watch 5 videos on prompting released in 2025
```

The agent discovers the videos, shows them with a cost estimate, **asks before watching** (each video is a
paid Gemini call), generates skills, triages them into `skills/` with a `skills/REVIEW.md`, then refines each
survivor — three rounds (default) of hardening the body and optimizing the description using `skill-creator`'s authoring
guidelines (no eval/A-B testing). That refinement runs on your Claude subscription — no extra Gemini cost.

### Directly via the CLI

```powershell
# one-time setup
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:GEMINI_API_KEY = "<your-key>"        # environment only; never written to a file

# free steps (no API calls)
.venv\Scripts\python.exe -m skill_miner parse    "watch 5 videos on prompting released in 2025"
.venv\Scripts\python.exe -m skill_miner discover "watch 5 videos on prompting released in 2025"

# paid steps
.venv\Scripts\python.exe -m skill_miner run "watch 5 videos on claude code tips" --dry-run   # 1 video, writes nothing
.venv\Scripts\python.exe -m skill_miner run "watch 5 videos on claude code tips" --yes        # full batch
```

**Subcommands:** `parse` · `discover` · `watch <url>` (add `--notes-only` to stop after the paid notes
pass — saved to `skills/_run/notes/` — and structure them with a stronger model) · `generate <watch.json>` · `run`.
**Global flags:** `--model` (default `gemini-3.1-pro-preview`) · `--threshold` (default `6`) · `--output-dir` (default `skills`) · `--media-resolution` (default `low`).

> ⚠️ Each watched video is a paid Gemini API call. To keep costs predictable, video is sent at **low media
> resolution by default** (~3× fewer tokens than high — roughly **$0.25 for a 15-min video** vs. ~$1.20).
> Raise it only if you need it: `--media-resolution high`. `--dry-run` watches exactly one video and writes
> nothing; a real batch (more than one video) requires `--yes`. `GEMINI_API_KEY` is read from the environment only.

## 📦 Requirements

- Python 3.11+ (developed on 3.14)
- A `GEMINI_API_KEY` ([Google AI Studio](https://aistudio.google.com/apikey))
- Dependencies: [`google-genai`](https://pypi.org/project/google-genai/), [`yt-dlp`](https://pypi.org/project/yt-dlp/), and [`PyYAML`](https://pypi.org/project/PyYAML/) (used by the bundled skill-creator) — all pinned in `requirements.txt`
- **No plugin install required** — the `skill-creator` skill is bundled into the repo (Step 5), so cloning is enough.

## 🧩 Bundled skill-creator

SkillScribe vendors Anthropic's official **`skill-creator`** skill into `.claude/skills/skill-creator/`
so the package is self-contained: Step 5 (refining each mined skill against skill-creator's authoring
guidelines) works for anyone who clones the repo, with no separate plugin install. Claude Code auto-discovers it as the
project skill `skill-creator`. It's copied **unmodified** under the **Apache License 2.0** — see
`.claude/skills/skill-creator/LICENSE.txt` and `VENDORED.md` in that folder for provenance and how to
refresh it. © Anthropic.
