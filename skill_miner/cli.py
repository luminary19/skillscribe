"""Command-line entrypoint for the SkillScribe tool layer.

Subcommands (driven by the ``/skillscribe`` agent, or usable directly):

    parse "<request>"        Print the parsed Query as JSON. No network unless
                             rules are low-confidence and a key is present.
    discover "<request>"     Resolve to concrete video URLs. No paid calls.
    watch <url>              Two-pass watch: one paid video call producing
                             exhaustive notes (saved under <output>/_run/notes/),
                             then a cheap text call structuring them; prints the
                             WatchResult JSON. --notes-only stops after the notes
                             pass so a stronger model (Claude) can structure them.
    generate <watch.json>    Write SKILL.md(s) above threshold + update manifest.
    run "<request>"          Full chain. --dry-run watches exactly one video and
                             writes nothing; batch (>1) requires --yes.

Global flags: --model, --threshold, --output-dir.
"""

from __future__ import annotations

import argparse
import json
import sys

from .config import Config, ConfigError


def _add_global_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--model", default=None, help="Gemini model id (default: gemini-3.1-pro-preview / $GEMINI_MODEL)")
    p.add_argument("--threshold", type=float, default=None, help="Usefulness score gate (default: 6)")
    p.add_argument("--output-dir", default=None, help="Where SKILL.md folders are written (default: ./skills)")
    p.add_argument(
        "--media-resolution",
        choices=("low", "medium", "high"),
        default=None,
        help="Video token resolution (default: low — ~3x cheaper than high).",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="skill_miner", description="SkillScribe video -> skill tool layer.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_parse = sub.add_parser("parse", help="Parse a request into a structured Query.")
    p_parse.add_argument("request")
    _add_global_flags(p_parse)

    p_disc = sub.add_parser("discover", help="Resolve a request into concrete video URLs.")
    p_disc.add_argument("request")
    _add_global_flags(p_disc)

    p_watch = sub.add_parser("watch", help="Watch one video with Gemini; print raw JSON.")
    p_watch.add_argument("url")
    p_watch.add_argument(
        "--notes-only",
        action="store_true",
        help="Stop after the notes pass (the only paid video call); print the notes "
        "path so a stronger model can do the structuring pass.",
    )
    _add_global_flags(p_watch)

    p_gen = sub.add_parser("generate", help="Generate SKILL.md(s) from a watch-result JSON file (or '-').")
    p_gen.add_argument("watch_json", help="Path to a WatchResult JSON file, or '-' for stdin.")
    _add_global_flags(p_gen)

    p_run = sub.add_parser("run", help="Full chain: discover -> watch -> generate.")
    p_run.add_argument("request")
    p_run.add_argument("--dry-run", action="store_true", help="Watch exactly one video; write nothing.")
    p_run.add_argument("--yes", action="store_true", help="Approve watching more than one video (paid).")
    _add_global_flags(p_run)

    return parser


def _config_from_args(args: argparse.Namespace, *, require_key: bool) -> Config:
    return Config.load(
        model=getattr(args, "model", None),
        threshold=getattr(args, "threshold", None),
        output_dir=getattr(args, "output_dir", None),
        media_resolution=getattr(args, "media_resolution", None),
        require_key=require_key,
    )


def _print_json(obj) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def cmd_parse(args: argparse.Namespace) -> int:
    from .parser import parse_query

    # rules-only unless a key happens to be present (fallback is opt-in by env)
    config = _config_from_args(args, require_key=False)
    query = parse_query(args.request, config)
    _print_json(query.to_dict())
    return 0


def cmd_discover(args: argparse.Namespace) -> int:
    from .discovery import discover
    from .parser import parse_query

    config = _config_from_args(args, require_key=False)
    query = parse_query(args.request, config)
    refs = discover(query, config)
    _print_json(
        {
            "query": query.to_dict(),
            "count": len(refs),
            "videos": [r.to_dict() for r in refs],
        }
    )
    if not refs:
        print("[discover] no videos matched the query.", file=sys.stderr)
    return 0


def cmd_watch(args: argparse.Namespace) -> int:
    from .watcher import extract_skills, save_notes, watch_notes

    config = _config_from_args(args, require_key=True)
    notes_result = watch_notes(args.url, config)
    notes_path = save_notes(notes_result, config)

    if args.notes_only:
        _print_json(
            {
                "video_url": args.url,
                "notes_path": str(notes_path),
                "transcript_chars": notes_result["transcript_chars"],
                "model": notes_result["_model"],
                "media_resolution": notes_result["_media_resolution"],
            }
        )
        return 0

    result = extract_skills(notes_result["notes"], args.url, config)
    result["_notes_path"] = str(notes_path)
    result["_transcript_chars"] = notes_result["transcript_chars"]
    result["_media_resolution"] = config.media_resolution
    _print_json(result)
    return 0


def cmd_generate(args: argparse.Namespace) -> int:
    from .generator import generate_from_file

    config = _config_from_args(args, require_key=False)
    written = generate_from_file(args.watch_json, config)
    _print_json(written)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    from .pipeline import ApprovalRequired, run_pipeline

    config = _config_from_args(args, require_key=True)
    try:
        result = run_pipeline(args.request, config, dry_run=args.dry_run, approved=args.yes)
    except ApprovalRequired as exc:
        print(f"approval required: {exc}", file=sys.stderr)
        return 3
    _print_json(result)
    return 0


_DISPATCH = {
    "parse": cmd_parse,
    "discover": cmd_discover,
    "watch": cmd_watch,
    "generate": cmd_generate,
    "run": cmd_run,
}


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        return _DISPATCH[args.command](args)
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:  # pragma: no cover
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
