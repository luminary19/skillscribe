"""Hybrid command parser.

Turns a free-form request like::

    watch 5 videos on prompting released in 2025
    watch from https://youtube.com/@SomeChannel
    https://youtu.be/abc123 https://youtu.be/def456

into a structured :class:`Query`. Deterministic regex/keyword rules run first;
a single Gemini structured-output call is used only as a fallback when the rules
cannot confidently identify what to watch.
"""

from __future__ import annotations

import datetime as _dt
import json
import re
from dataclasses import asdict, dataclass, field

from .config import Config

DEFAULT_COUNT = 5

# --- URL classification -----------------------------------------------------
_URL_RE = re.compile(r"https?://[^\s]+", re.IGNORECASE)
_CHANNEL_RE = re.compile(r"youtube\.com/(@[\w.-]+|channel/[\w-]+|c/[\w.-]+|user/[\w.-]+)", re.IGNORECASE)
_VIDEO_RE = re.compile(r"(youtu\.be/|youtube\.com/(watch\?|playlist\?|shorts/))", re.IGNORECASE)

# --- count ------------------------------------------------------------------
_COUNT_RE = re.compile(r"\b(\d+)\s+videos?\b", re.IGNORECASE)
_SINGLE_RE = re.compile(r"\b(?:a|one|single)\s+video\b", re.IGNORECASE)

# --- dates ------------------------------------------------------------------
_YEAR_IN_RE = re.compile(r"\b(?:released|published|posted|uploaded|made)?\s*(?:in|from|during)\s+(\d{4})\b", re.IGNORECASE)
_AFTER_RE = re.compile(r"\b(?:after|since|newer than|past)\s+(\d{4})\b", re.IGNORECASE)
_BEFORE_RE = re.compile(r"\b(?:before|older than|prior to)\s+(\d{4})\b", re.IGNORECASE)
_BARE_YEAR_RE = re.compile(r"\b(20\d{2})\b")
_RELATIVE_RE = re.compile(r"\b(?:in the )?(?:last|past)\s+(\d+)\s+(day|week|month|year)s?\b", re.IGNORECASE)
_THIS_YEAR_RE = re.compile(r"\bthis year\b", re.IGNORECASE)
_LAST_YEAR_RE = re.compile(r"\blast year\b", re.IGNORECASE)

# leading verbs/prepositions to strip from the residual topic
_TOPIC_NOISE_RE = re.compile(
    r"^\s*(?:please\s+|can you\s+)?(?:go\s+)?(?:watch|find|search|look for|get|mine|scrape|review)\b",
    re.IGNORECASE,
)
_TOPIC_PREP_RE = re.compile(r"\b(?:videos?|on|about|for|regarding|covering|related to|from|of)\b", re.IGNORECASE)

# residue made only of these connectives is not a real topic
_STOPWORDS = {"and", "or", "the", "a", "an", "to", "with", "in", "&", "plus", "also"}


@dataclass
class Query:
    """Structured form of a watch request."""

    topic: str | None = None
    count: int = DEFAULT_COUNT
    date_filter: dict | None = None  # {"after": "YYYYMMDD"|None, "before": "YYYYMMDD"|None, "raw": str}
    channel: str | None = None
    source_urls: list[str] = field(default_factory=list)
    parsed_by: str = "rules"  # "rules" | "gemini"

    def to_dict(self) -> dict:
        return asdict(self)


def _year_range(year: int) -> dict:
    return {"after": f"{year}0101", "before": f"{year}1231"}


def _today() -> _dt.date:
    return _dt.date.today()


def _extract_dates(text: str, spans: list[tuple[int, int]]) -> dict | None:
    """Return a normalized date filter and record consumed spans."""
    for rx, build in (
        (_RELATIVE_RE, None),
        (_AFTER_RE, lambda y: {"after": f"{y}0101", "before": None}),
        (_BEFORE_RE, lambda y: {"after": None, "before": f"{y}1231"}),
        (_YEAR_IN_RE, lambda y: _year_range(y)),
    ):
        m = rx.search(text)
        if not m:
            continue
        spans.append(m.span())
        if rx is _RELATIVE_RE:
            n, unit = int(m.group(1)), m.group(2).lower()
            days = {"day": 1, "week": 7, "month": 30, "year": 365}[unit] * n
            after = _today() - _dt.timedelta(days=days)
            return {"after": after.strftime("%Y%m%d"), "before": None, "raw": m.group(0)}
        return {**build(m.group(1)), "raw": m.group(0)}

    m = _THIS_YEAR_RE.search(text)
    if m:
        spans.append(m.span())
        return {**_year_range(_today().year), "raw": m.group(0)}
    m = _LAST_YEAR_RE.search(text)
    if m:
        spans.append(m.span())
        return {**_year_range(_today().year - 1), "raw": m.group(0)}
    m = _BARE_YEAR_RE.search(text)
    if m:
        spans.append(m.span())
        return {**_year_range(int(m.group(1))), "raw": m.group(0)}
    return None


def _strip_spans(text: str, spans: list[tuple[int, int]]) -> str:
    """Remove the given spans (and any matched URLs) from text."""
    out = []
    last = 0
    for start, end in sorted(spans):
        if start < last:  # overlapping; skip
            continue
        out.append(text[last:start])
        last = end
    out.append(text[last:])
    return " ".join("".join(out).split())


def _residual_topic(text: str) -> str | None:
    cleaned = _TOPIC_NOISE_RE.sub("", text)
    # drop standalone preposition/noise words left dangling
    cleaned = _TOPIC_PREP_RE.sub(" ", cleaned)
    cleaned = re.sub(r"[\s,;.]+", " ", cleaned).strip(" ,;.-")
    if not cleaned:
        return None
    if all(tok.lower() in _STOPWORDS for tok in cleaned.split()):
        return None
    return cleaned


def parse_query(text: str, config: Config | None = None) -> Query:
    """Parse ``text`` into a :class:`Query`. Rules first, Gemini fallback."""
    spans: list[tuple[int, int]] = []

    # 1. URLs
    urls = _URL_RE.findall(text)
    channel: str | None = None
    source_urls: list[str] = []
    for url in urls:
        url = url.rstrip(".,;)")
        if _CHANNEL_RE.search(url):
            channel = channel or url
        elif _VIDEO_RE.search(url):
            source_urls.append(url)
        else:
            source_urls.append(url)
    for m in _URL_RE.finditer(text):
        spans.append(m.span())

    # 2. count
    count = DEFAULT_COUNT
    cm = _COUNT_RE.search(text)
    if cm:
        count = int(cm.group(1))
        spans.append(cm.span())
    elif _SINGLE_RE.search(text):
        count = 1
        spans.append(_SINGLE_RE.search(text).span())

    # 3. dates
    date_filter = _extract_dates(text, spans)

    # 4. topic = residual
    residual = _strip_spans(text, spans)
    topic = _residual_topic(residual)

    query = Query(
        topic=topic,
        count=count,
        date_filter=date_filter,
        channel=channel,
        source_urls=source_urls,
        parsed_by="rules",
    )

    # 5. confidence check -> Gemini fallback
    if _is_low_confidence(query) and config is not None and config.api_key:
        fallback = _gemini_parse(text, config)
        if fallback is not None:
            return fallback
    return query


def _is_low_confidence(q: Query) -> bool:
    """Rules failed to find anything concrete to watch."""
    return not q.topic and not q.channel and not q.source_urls


# --- Gemini fallback --------------------------------------------------------
_FALLBACK_SCHEMA = {
    "type": "object",
    "properties": {
        "topic": {"type": "string", "nullable": True},
        "count": {"type": "integer"},
        "date_after": {"type": "string", "nullable": True, "description": "YYYYMMDD or empty"},
        "date_before": {"type": "string", "nullable": True, "description": "YYYYMMDD or empty"},
        "channel": {"type": "string", "nullable": True, "description": "YouTube channel URL"},
        "source_urls": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["count"],
}

_FALLBACK_PROMPT = """Extract a YouTube watch request into structured fields.
Fields: topic (search subject, null if a channel/URLs are given instead),
count (how many videos, default 5), date_after / date_before as YYYYMMDD (null if
no date constraint), channel (a youtube.com channel URL if named), source_urls
(explicit video/playlist URLs). Today is {today}.

Request: {text}
"""


def _gemini_parse(text: str, config: Config) -> Query | None:
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=config.api_key)
        resp = client.models.generate_content(
            model=config.model,
            contents=_FALLBACK_PROMPT.format(today=_today().isoformat(), text=text),
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=_FALLBACK_SCHEMA,
                temperature=0,
            ),
        )
        data = json.loads(resp.text)
    except Exception as exc:  # noqa: BLE001 — fallback is best-effort
        import sys

        print(f"[parser] Gemini fallback failed ({exc}); using rules result.", file=sys.stderr)
        return None

    after = (data.get("date_after") or "").strip() or None
    before = (data.get("date_before") or "").strip() or None
    date_filter = None
    if after or before:
        date_filter = {"after": after, "before": before, "raw": "gemini"}
    return Query(
        topic=(data.get("topic") or None),
        count=int(data.get("count") or DEFAULT_COUNT),
        date_filter=date_filter,
        channel=(data.get("channel") or None),
        source_urls=list(data.get("source_urls") or []),
        parsed_by="gemini",
    )
