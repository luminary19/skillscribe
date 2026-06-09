"""Video discovery via yt-dlp (no API key, no download).

Resolves a :class:`~skill_miner.parser.Query` into concrete YouTube video URLs:
keyword search (``ytsearchN:``), a channel's uploads, or explicit URLs passed
through. Shorts are skipped unless explicitly requested, and an optional
upload-date window is applied.
"""

from __future__ import annotations

import sys
from dataclasses import asdict, dataclass

from yt_dlp import YoutubeDL

from .config import Config
from .parser import Query

# Pull extra candidates when we must post-filter by date, since flat search
# results are not date-ordered and some get rejected.
_DATE_OVERSAMPLE = 5


@dataclass
class VideoRef:
    url: str
    video_id: str
    title: str | None = None
    channel: str | None = None
    duration: int | None = None  # seconds
    upload_date: str | None = None  # YYYYMMDD

    def to_dict(self) -> dict:
        return asdict(self)


def _canonical_url(entry: dict) -> str | None:
    vid = entry.get("id")
    if entry.get("ie_key") in (None, "Youtube") and vid and "/" not in vid:
        return f"https://www.youtube.com/watch?v={vid}"
    return entry.get("url") or entry.get("webpage_url")


def _is_short(entry: dict, url: str) -> bool:
    if "/shorts/" in (url or "") or "/shorts/" in (entry.get("url") or ""):
        return True
    dur = entry.get("duration")
    return dur is not None and dur < 60


def _flat_entries(target: str, limit: int) -> list[dict]:
    """Flat-extract up to ``limit`` entries from a search/channel/playlist target."""
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": "in_playlist",
        "playlistend": limit,
    }
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(target, download=False)
    entries = info.get("entries") if isinstance(info, dict) else None
    if entries is None:  # a single video target
        entries = [info]
    return [e for e in entries if e]


def _fetch_upload_date(url: str) -> str | None:
    """Lightweight metadata fetch for a single video (no download)."""
    opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False, process=False)
    except Exception:  # noqa: BLE001
        return None
    return info.get("upload_date") if isinstance(info, dict) else None


def _passes_date(upload_date: str | None, date_filter: dict) -> bool:
    if not upload_date:
        return False
    after, before = date_filter.get("after"), date_filter.get("before")
    if after and upload_date < after:
        return False
    if before and upload_date > before:
        return False
    return True


def _ref_from_entry(entry: dict, url: str) -> VideoRef:
    return VideoRef(
        url=url,
        video_id=entry.get("id") or "",
        title=entry.get("title"),
        channel=entry.get("channel") or entry.get("uploader"),
        duration=entry.get("duration"),
        upload_date=entry.get("upload_date"),
    )


def _targets(query: Query) -> list[tuple[str, int]]:
    """Return (target, oversample-limit) pairs to extract from."""
    if query.source_urls:
        return [(u, 1) for u in query.source_urls]
    over = query.count * (_DATE_OVERSAMPLE if query.date_filter else 1)
    if query.channel:
        channel = query.channel.rstrip("/")
        if not channel.endswith("/videos"):
            channel += "/videos"
        return [(channel, over)]
    if query.topic:
        return [(f"ytsearch{over}:{query.topic}", over)]
    return []


def discover(query: Query, config: Config | None = None) -> list[VideoRef]:
    """Resolve ``query`` into a list of concrete, de-duplicated VideoRefs."""
    targets = _targets(query)
    if not targets:
        raise ValueError("Nothing to discover: query has no topic, channel, or source URLs.")

    results: list[VideoRef] = []
    seen: set[str] = set()
    for target, limit in targets:
        try:
            entries = _flat_entries(target, limit)
        except Exception as exc:  # noqa: BLE001
            print(f"[discovery] failed to extract '{target}': {exc}", file=sys.stderr)
            continue

        for entry in entries:
            url = _canonical_url(entry)
            if not url or url in seen:
                continue
            if _is_short(entry, url):
                continue

            upload_date = entry.get("upload_date")
            if query.date_filter:
                if upload_date is None:
                    upload_date = _fetch_upload_date(url)
                    entry["upload_date"] = upload_date
                if not _passes_date(upload_date, query.date_filter):
                    continue

            seen.add(url)
            results.append(_ref_from_entry(entry, url))
            if len(results) >= query.count and not query.source_urls:
                break
        if len(results) >= query.count and not query.source_urls:
            break

    return results[: query.count] if not query.source_urls else results
