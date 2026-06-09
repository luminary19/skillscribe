"""Full chain orchestration: discover -> watch -> generate.

``--dry-run`` watches exactly ONE video and writes nothing (the cost-checkpoint
unit). A real batch (more than one video) requires explicit approval so paid
calls are never made silently.
"""

from __future__ import annotations

import sys

from .config import Config
from .discovery import discover
from .generator import generate_from_watch
from .parser import parse_query
from .watcher import resolve_model, watch_url


class ApprovalRequired(RuntimeError):
    """Raised when a batch watch is attempted without approval."""


def run_pipeline(request: str, config: Config, *, dry_run: bool = False, approved: bool = False) -> dict:
    query = parse_query(request, config)
    refs = discover(query, config)
    if not refs:
        return {"query": query.to_dict(), "videos": [], "error": "no videos matched"}

    from google import genai

    client = genai.Client(api_key=config.api_key)
    model = resolve_model(client, config.model)

    if dry_run:
        ref = refs[0]
        print(f"[pipeline] dry-run: watching ONE video ({ref.url}); nothing will be written.", file=sys.stderr)
        result = watch_url(ref.url, config, client=client, model=model)
        return {
            "dry_run": True,
            "query": query.to_dict(),
            "model": model,
            "discovered": len(refs),
            "watched": ref.to_dict(),
            "watch_result": result,
        }

    if len(refs) > 1 and not approved:
        raise ApprovalRequired(
            f"{len(refs)} videos would be watched — each is a paid Gemini call. "
            "Re-run with --yes to approve the batch, or use --dry-run for a single video."
        )

    runs = []
    for ref in refs:
        print(f"[pipeline] watching {ref.url}", file=sys.stderr)
        result = watch_url(ref.url, config, client=client, model=model)
        summary = generate_from_watch(result, config)
        runs.append(summary)

    return {
        "dry_run": False,
        "query": query.to_dict(),
        "model": model,
        "discovered": len(refs),
        "runs": runs,
        "manifest": str(config.output_dir / "_run" / "manifest.json"),
    }
