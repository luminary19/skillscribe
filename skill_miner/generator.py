"""Skill generator: turn watcher output into Claude Code SKILL.md folders.

Skills scoring at or above the threshold are written to
``<output_dir>/<kebab-name>/SKILL.md`` (YAML frontmatter + body + a Provenance
section). Sub-threshold skills are logged, not written. Every run appends to
``<output_dir>/_run/manifest.json`` — the record the review agent reads.
"""

from __future__ import annotations

import datetime as _dt
import json
import re
import sys
from pathlib import Path

from .config import Config

_MANIFEST_SUBDIR = "_run"
_MANIFEST_NAME = "manifest.json"


def _kebab(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "unnamed-skill"


def _yaml_escape(text: str) -> str:
    """Quote a scalar for a frontmatter value."""
    cleaned = " ".join(str(text).split())
    return '"' + cleaned.replace('"', "'") + '"'


def _unique_dir(base: Path, slug: str) -> Path:
    """Return a non-existing skill dir, suffixing to avoid clobbering prior runs."""
    candidate = base / slug
    n = 2
    while candidate.exists():
        candidate = base / f"{slug}-{n}"
        n += 1
    return candidate


def _render_skill_md(skill: dict, result: dict, model: str | None) -> str:
    name = skill.get("name", "Unnamed Skill")
    slug = _kebab(name)
    description = skill.get("description", "").strip()
    technique = skill.get("technique", "").strip()
    steps = skill.get("steps") or []
    timestamps = skill.get("timestamps") or []
    score = skill.get("score")
    rationale = skill.get("rationale", "").strip()

    source_title = result.get("video_title", "Unknown video")
    source_url = result.get("video_url") or result.get("source_url", "")

    lines = [
        "---",
        f"name: {slug}",
        f"description: {_yaml_escape(description or name)}",
        "---",
        "",
        f"# {name}",
        "",
        technique or description,
        "",
    ]
    if steps:
        lines.append("## Steps")
        lines.append("")
        lines.extend(f"{i}. {s}" for i, s in enumerate(steps, 1))
        lines.append("")
    lines.append("## Provenance")
    lines.append("")
    lines.append(f"- **Source:** [{source_title}]({source_url})")
    if timestamps:
        lines.append(f"- **Timestamps:** {', '.join(timestamps)}")
    if score is not None:
        suffix = f" (model: {model})" if model else ""
        lines.append(f"- **Usefulness score:** {score}/10{suffix}")
    if rationale:
        lines.append(f"- **Why skill-worthy:** {rationale}")
    lines.append("")
    return "\n".join(lines)


def _load_manifest(path: Path) -> dict:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {"runs": []}


def generate_from_watch(result: dict, config: Config) -> dict:
    """Write accepted skills from one WatchResult; log the rest. Update manifest."""
    output_dir = config.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    model = result.get("_model")

    written: list[dict] = []
    skipped: list[dict] = []

    for skill in result.get("skills", []):
        score = skill.get("score")
        name = skill.get("name", "Unnamed Skill")
        if score is None or float(score) < config.threshold:
            skipped.append({"name": name, "score": score, "reason": "below threshold"})
            print(
                f"[generator] skipped '{name}' (score {score} < {config.threshold}).",
                file=sys.stderr,
            )
            continue
        skill_dir = _unique_dir(output_dir, _kebab(name))
        skill_dir.mkdir(parents=True, exist_ok=True)
        skill_path = skill_dir / "SKILL.md"
        skill_path.write_text(_render_skill_md(skill, result, model), encoding="utf-8")
        written.append(
            {
                "name": name,
                "score": score,
                "path": str(skill_path),
                "rationale": skill.get("rationale", ""),
            }
        )
        print(f"[generator] wrote {skill_path}", file=sys.stderr)

    summary = {
        "source_title": result.get("video_title"),
        "source_url": result.get("video_url") or result.get("source_url"),
        "model": model,
        "has_skills": result.get("has_skills"),
        "no_skills_reason": result.get("no_skills_reason"),
        "excluded_segments": result.get("excluded_segments", []),
        "written": written,
        "skipped": skipped,
        "threshold": config.threshold,
    }
    _append_manifest(config, summary)
    return summary


def _append_manifest(config: Config, summary: dict) -> None:
    manifest_dir = config.output_dir / _MANIFEST_SUBDIR
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = manifest_dir / _MANIFEST_NAME
    manifest = _load_manifest(manifest_path)
    manifest["runs"].append({"at": _dt.datetime.now().isoformat(timespec="seconds"), **summary})
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")


def generate_from_file(source: str, config: Config) -> dict:
    """Load a WatchResult JSON (path or '-' for stdin) and generate skills."""
    if source == "-":
        raw = sys.stdin.read()
    else:
        raw = Path(source).read_text(encoding="utf-8")
    result = json.loads(raw)
    return generate_from_watch(result, config)
