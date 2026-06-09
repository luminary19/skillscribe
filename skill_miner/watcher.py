"""The watcher: have Gemini watch a YouTube video natively and extract skills.

Uses the official ``google-genai`` SDK's native URL ingestion (``file_data`` with
a YouTube URL) — no download. Each call here is a paid request, so the pipeline
gates batching behind explicit approval.
"""

from __future__ import annotations

import json
import sys

from .config import Config
from .schema import EXTRACTION_PROMPT, WATCH_RESULT_SCHEMA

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


def watch_url(url: str, config: Config, *, client=None, model: str | None = None) -> dict:
    """Watch a single video URL and return the parsed WatchResult dict.

    One paid Gemini call. ``client``/``model`` may be passed to reuse a client and
    a pre-resolved model across a batch.
    """
    from google.genai import types

    client = client or _client(config)
    model = model or resolve_model(client, config.model)

    contents = types.Content(
        role="user",
        parts=[
            types.Part(file_data=types.FileData(file_uri=url)),
            types.Part(text=EXTRACTION_PROMPT),
        ],
    )
    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=WATCH_RESULT_SCHEMA,
            temperature=0.2,
            # Enforce low media resolution: ~3x cheaper video tokens. Plenty of
            # fidelity for extracting techniques; avoids large surprise bills.
            media_resolution=_media_resolution_enum(config.media_resolution),
        ),
    )

    result = _parse_response(response, url)
    # The model is asked for video_url in the schema, but it can only guess it
    # from the content and routinely hallucinates a wrong id. The input URL is
    # the only authoritative source, so force both fields to it.
    result["source_url"] = url
    result["video_url"] = url
    result["_model"] = model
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
