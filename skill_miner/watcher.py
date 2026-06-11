"""The watcher: have Gemini watch a YouTube video natively, in two passes.

Pass 1 (``watch_notes``) uses the official ``google-genai`` SDK's native URL
ingestion (``file_data`` with a YouTube URL) — no download — plus a free caption
transcript when one exists, and returns free-form exhaustive notes. This is the
only call that spends video tokens, so the pipeline gates batching behind
explicit approval.

Pass 2 (``extract_skills``) structures those notes into a WatchResult. It is a
cheap text-only call used by the standalone CLI; the ``/skillscribe`` agent flow
substitutes Claude for this pass instead.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .config import Config
from .schema import NOTES_PROMPT, STRUCTURING_PROMPT, WATCH_RESULT_SCHEMA
from .transcript import fetch_transcript

# Ordered fallbacks if the configured model id does not resolve. Kept within the
# Gemini 3 generation first (closest capability to the default 3.1-pro-preview)
# before dropping to 2.5, so a Pro-preview outage doesn't silently downgrade two
# generations. All ids verified available via models.list.
_FALLBACK_MODELS = [
    "gemini-3-pro-preview",
    "gemini-3-flash-preview",
    "gemini-2.5-pro",
    "gemini-2.5-flash",
]

_resolved_cache: dict[str, str] = {}


def _media_resolution_enum(name: str):
    """Map a config string ('low'/'medium'/'high') to the SDK enum."""
    from google.genai import types

    return {
        "low": types.MediaResolution.MEDIA_RESOLUTION_LOW,
        "medium": types.MediaResolution.MEDIA_RESOLUTION_MEDIUM,
        "high": types.MediaResolution.MEDIA_RESOLUTION_HIGH,
    }[name]


def _client(config: Config):
    from google import genai

    return genai.Client(api_key=config.api_key)


def resolve_model(client, configured: str) -> str:
    """Return a model id that actually resolves, falling back if needed.

    Tries the configured id first; on failure walks the fallback list. Logs which
    id is ultimately used so the operator is never silently switched.
    """
    if configured in _resolved_cache:
        return _resolved_cache[configured]

    candidates = [configured] + [m for m in _FALLBACK_MODELS if m != configured]
    last_err: Exception | None = None
    for candidate in candidates:
        try:
            client.models.get(model=candidate)
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            continue
        if candidate != configured:
            print(
                f"[watcher] model '{configured}' did not resolve; using '{candidate}' instead.",
                file=sys.stderr,
            )
        _resolved_cache[configured] = candidate
        return candidate

    raise RuntimeError(
        f"No usable Gemini model. Tried {candidates}. Last error: {last_err}. "
        "Set GEMINI_MODEL or --model to a model your key can access."
    )


def video_slug(url: str) -> str:
    """A filesystem-safe identifier for a video URL (the 11-char id if found)."""
    match = re.search(r"(?:v=|youtu\.be/|/shorts/|/live/)([A-Za-z0-9_-]{11})", url)
    if match:
        return match.group(1)
    return re.sub(r"[^A-Za-z0-9_-]+", "-", url).strip("-")[-40:] or "video"


def watch_notes(url: str, config: Config, *, client=None, model: str | None = None) -> dict:
    """Pass 1: watch a video and return exhaustive free-form notes.

    The ONE paid video call. A free caption transcript is attached as a text
    part when available, anchoring exact wording. ``client``/``model`` may be
    passed to reuse a client and a pre-resolved model across a batch.
    """
    from google.genai import types

    client = client or _client(config)
    model = model or resolve_model(client, config.model)

    parts = [types.Part(file_data=types.FileData(file_uri=url))]
    transcript = fetch_transcript(url)
    if transcript:
        parts.append(
            types.Part(
                text="MACHINE TRANSCRIPT (timestamped; may contain speech-recognition "
                "errors — trust the video for visuals, this for exact wording):\n\n" + transcript
            )
        )
    parts.append(types.Part(text=NOTES_PROMPT))

    response = client.models.generate_content(
        model=model,
        contents=types.Content(role="user", parts=parts),
        config=types.GenerateContentConfig(
            temperature=0.2,
            # Enforce low media resolution: ~3x cheaper video tokens. Plenty of
            # fidelity for extracting techniques; avoids large surprise bills.
            media_resolution=_media_resolution_enum(config.media_resolution),
        ),
    )

    notes = getattr(response, "text", None)
    if not notes:
        raise RuntimeError(f"Empty notes response from Gemini for {url} (possibly blocked or quota).")
    return {
        "video_url": url,
        "notes": notes,
        "transcript_chars": len(transcript) if transcript else 0,
        "_model": model,
        "_media_resolution": config.media_resolution,
    }


def save_notes(notes_result: dict, config: Config) -> Path:
    """Persist a notes pass to ``<output_dir>/_run/notes/<slug>.md``; return the path."""
    notes_dir = config.output_dir / "_run" / "notes"
    notes_dir.mkdir(parents=True, exist_ok=True)
    path = notes_dir / f"{video_slug(notes_result['video_url'])}.md"
    header = (
        f"<!-- source: {notes_result['video_url']} | model: {notes_result.get('_model')} "
        f"| transcript_chars: {notes_result.get('transcript_chars', 0)} -->\n\n"
    )
    path.write_text(header + notes_result["notes"], encoding="utf-8")
    return path


def extract_skills(notes: str, url: str, config: Config, *, client=None, model: str | None = None) -> dict:
    """Pass 2 (CLI fallback): structure notes into a WatchResult via a text-only call.

    No video tokens — this is cheap. The agent flow does this step with Claude
    instead; both follow STRUCTURING_PROMPT and WATCH_RESULT_SCHEMA.
    """
    from google.genai import types

    client = client or _client(config)
    model = model or resolve_model(client, config.model)

    response = client.models.generate_content(
        model=model,
        contents=types.Content(
            role="user",
            parts=[
                types.Part(text=STRUCTURING_PROMPT),
                types.Part(text=f"NOTES (video: {url}):\n\n{notes}"),
            ],
        ),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=WATCH_RESULT_SCHEMA,
            temperature=0.2,
        ),
    )

    result = _parse_response(response, url)
    # The model is asked for video_url in the schema, but it can only guess it
    # from the content and routinely hallucinates a wrong id. The input URL is
    # the only authoritative source, so force both fields to it.
    result["source_url"] = url
    result["video_url"] = url
    result["_model"] = model
    return result


def watch_url(url: str, config: Config, *, client=None, model: str | None = None) -> dict:
    """Watch a single video and return the parsed WatchResult dict (both passes).

    Pass 1 spends video tokens; pass 2 is a cheap text call. The notes pass
    output rides along under ``_notes`` for callers that want to persist it.
    """
    client = client or _client(config)
    model = model or resolve_model(client, config.model)

    notes_result = watch_notes(url, config, client=client, model=model)
    result = extract_skills(notes_result["notes"], url, config, client=client, model=model)
    result["_notes"] = notes_result["notes"]
    result["_transcript_chars"] = notes_result["transcript_chars"]
    result["_media_resolution"] = config.media_resolution
    return result


def _parse_response(response, url: str) -> dict:
    text = getattr(response, "text", None)
    if not text:
        raise RuntimeError(f"Empty response from Gemini for {url} (possibly blocked or quota).")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Gemini returned non-JSON for {url}: {exc}\n{text[:500]}") from exc
    # ensure the URL is present even if the model omitted it
    if not data.get("video_url"):
        data["video_url"] = url
    return data
