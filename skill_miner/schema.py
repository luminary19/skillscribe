"""Watcher response schema and extraction prompt.

The schema is expressed in the OpenAPI subset that ``google-genai`` accepts via
``GenerateContentConfig.response_schema``, so Gemini returns strict JSON we can
load directly.
"""

from __future__ import annotations

# OpenAPI-subset schema for one video's analysis.
WATCH_RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "video_title": {"type": "string"},
        "video_url": {"type": "string"},
        "video_duration": {"type": "string", "description": "Total runtime, e.g. '12:30'."},
        "excluded_segments": {
            "type": "array",
            "description": "Non-content spans ignored for skill extraction.",
            "items": {
                "type": "object",
                "properties": {
                    "start": {"type": "string", "description": "Timestamp mm:ss or hh:mm:ss."},
                    "end": {"type": "string"},
                    "type": {
                        "type": "string",
                        "description": "sponsor | ad | intro | outro | subscribe_beg | filler | other",
                    },
                    "note": {"type": "string"},
                },
                "required": ["start", "end", "type"],
            },
        },
        "has_skills": {"type": "boolean"},
        "no_skills_reason": {
            "type": "string",
            "description": "Why nothing was extracted (when has_skills is false).",
        },
        "skills": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Concise skill name."},
                    "description": {"type": "string", "description": "One-line summary."},
                    "technique": {"type": "string", "description": "The concrete reusable technique."},
                    "steps": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Actionable steps to apply the technique.",
                    },
                    "timestamps": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Supporting timestamps in the video.",
                    },
                    "score": {"type": "number", "description": "Usefulness 0-10."},
                    "rationale": {"type": "string", "description": "Why this is skill-worthy."},
                },
                "required": ["name", "description", "technique", "steps", "score", "rationale"],
            },
        },
    },
    "required": ["video_title", "video_url", "excluded_segments", "has_skills", "skills"],
}


EXTRACTION_PROMPT = """You are SkillScribe's video analyst. You are watching ONE YouTube video \
end-to-end — both its visuals and its audio. Your job is to SELECTIVELY mine genuinely reusable, \
teachable skills from it. Most of most videos is filler; extract only what is worth keeping.

Do the following:

1. Watch and reason over the entire video (video + audio together).
2. Identify NON-CONTENT segments and report them in `excluded_segments` with start/end timestamps and a \
type (sponsor, ad, intro, outro, subscribe_beg, filler, other). IGNORE everything inside these segments \
when extracting skills — no skill may come from a sponsor read, ad, intro/outro, or subscribe begging.
3. Decide SELECTIVELY whether the remaining content teaches any concrete, reusable technique a \
practitioner could apply elsewhere. It is correct and expected to return ZERO skills for videos that are \
entertainment, news, vague motivation, or pure product marketing. If you extract nothing, set \
`has_skills` to false and explain why in `no_skills_reason`.
4. For each real skill you DO extract, provide: a short `name`, a one-line `description`, the concrete \
`technique`, ordered `steps` to apply it, supporting `timestamps`, a `score` from 0-10 for how useful \
and reusable it is, and a `rationale` for why it is skill-worthy.

Be strict. A high score (>=6) means: concrete, reusable, and teachable — not generic advice. Reserve \
8-10 for techniques that are specific, non-obvious, and broadly applicable.

Return ONLY JSON matching the provided schema.
"""
