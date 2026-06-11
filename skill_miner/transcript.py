"""Free transcript fetch via yt-dlp (no API key, no video download).

Supplements the paid Gemini watch: video audio is processed at low bitrate, so
exact wording (jargon, product names, numbers) is unreliable from audio alone.
A caption track anchors the wording for free. Strictly best-effort — any failure
returns ``None`` and the watch proceeds without a transcript.
"""

from __future__ import annotations

import json
import sys
import urllib.request

from yt_dlp import YoutubeDL

# Hard cap on transcript text sent to Gemini, so an unusually long video can't
# blow up the prompt. ~150k chars is roughly a 2-3h talk.
_MAX_CHARS = 150_000
_FETCH_TIMEOUT = 30  # seconds


def _pick_language(tracks: dict) -> str | None:
    """Prefer plain English, then any English variant, then whatever exists."""
    if not tracks:
        return None
    for lang in tracks:
        if lang == "en":
            return lang
    for lang in tracks:
        if lang.startswith("en"):
            return lang
    return next(iter(tracks))


def _pick_track(info: dict) -> tuple[dict, str] | None:
    """Return (format-entry, kind) for the best caption track, or None.

    Manual subtitles are preferred over auto-generated captions; within a track
    the ``json3`` format is required (timestamped and trivially parseable).
    """
    for key, kind in (("subtitles", "manual"), ("automatic_captions", "auto")):
        tracks = info.get(key) or {}
        lang = _pick_language(tracks)
        if not lang:
            continue
        for fmt in tracks[lang]:
            if fmt.get("ext") == "json3" and fmt.get("url"):
                return fmt, kind
    return None


def _format_events(payload: dict) -> str:
    """Render json3 caption events as '[mm:ss] text' lines."""
    lines: list[str] = []
    for event in payload.get("events", []):
        segs = event.get("segs")
        if not segs:
            continue
        text = " ".join("".join(s.get("utf8", "") for s in segs).split())
        if not text:
            continue
        start = int(event.get("tStartMs", 0)) // 1000
        h, rem = divmod(start, 3600)
        m, s = divmod(rem, 60)
        stamp = f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
        lines.append(f"[{stamp}] {text}")
    return "\n".join(lines)


def fetch_transcript(url: str) -> str | None:
    """Fetch a timestamped transcript for ``url``, or None if unavailable."""
    opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:  # noqa: BLE001
        print(f"[transcript] metadata fetch failed for {url}: {exc}", file=sys.stderr)
        return None
    if not isinstance(info, dict):
        return None

    picked = _pick_track(info)
    if not picked:
        print(f"[transcript] no caption track for {url}; proceeding without.", file=sys.stderr)
        return None
    fmt, kind = picked

    try:
        request = urllib.request.Request(fmt["url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=_FETCH_TIMEOUT) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        text = _format_events(payload)
    except Exception as exc:  # noqa: BLE001
        print(f"[transcript] caption download failed for {url}: {exc}", file=sys.stderr)
        return None
    if not text:
        return None

    if len(text) > _MAX_CHARS:
        text = text[:_MAX_CHARS] + "\n[transcript truncated]"
    print(f"[transcript] attached {kind} captions ({len(text)} chars).", file=sys.stderr)
    return text
