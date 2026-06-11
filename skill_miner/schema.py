"""Watcher prompts and the structured WatchResult schema.

The watch is two-pass:

1. **Notes pass** (paid, video tokens): Gemini watches the video — optionally
   anchored by a free caption transcript — and produces free-form *exhaustive*
   technical notes. Unconstrained text is markedly richer than anything forced
   through a JSON schema in the same call.
2. **Structuring pass** (text only): the notes are distilled into a WatchResult.
   In the ``/skillscribe`` agent flow Claude does this locally (free); the
   standalone CLI falls back to a cheap Gemini text call with the same prompt.

The schema is expressed in the OpenAPI subset that ``google-genai`` accepts via
``GenerateContentConfig.response_schema``, so Gemini returns strict JSON we can
load directly. It is also the contract Claude follows when structuring notes.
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
                    "technique": {
                        "type": "string",
                        "description": "The concrete reusable technique, stated precisely.",
                    },
                    "details": {
                        "type": "string",
                        "description": (
                            "Exhaustive long-form explanation (several paragraphs): how the "
                            "technique works, why it works, design decisions and trade-offs "
                            "discussed, exact terminology, numbers, and tool/parameter names "
                            "from the video. Do not summarize away specifics."
                        ),
                    },
                    "steps": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": (
                            "Ordered steps to apply the technique. Each step must be specific "
                            "and self-contained — actionable without watching the video."
                        ),
                    },
                    "code_or_commands": {
                        "type": "array",
                        "description": (
                            "Every piece of code, shell command, config, or prompt text shown "
                            "or dictated in the video that supports this skill, verbatim."
                        ),
                        "items": {
                            "type": "object",
                            "properties": {
                                "timestamp": {"type": "string", "description": "Where it appears."},
                                "verbatim": {
                                    "type": "string",
                                    "description": "Exact text as shown/spoken — do not paraphrase.",
                                },
                                "context": {
                                    "type": "string",
                                    "description": "What it is and what it does.",
                                },
                            },
                            "required": ["verbatim", "context"],
                        },
                    },
                    "pitfalls": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Mistakes, caveats, and failure modes called out in the video.",
                    },
                    "prerequisites": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Tools, setup, or knowledge required before applying it.",
                    },
                    "example_use": {
                        "type": "string",
                        "description": (
                            "A concrete worked example of applying the technique — ideally the "
                            "one demonstrated in the video, retold completely."
                        ),
                    },
                    "key_quotes": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Short verbatim speaker quotes that capture the insight.",
                    },
                    "timestamps": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Supporting timestamps in the video.",
                    },
                    "score": {"type": "number", "description": "Usefulness 0-10."},
                    "rationale": {"type": "string", "description": "Why this is skill-worthy."},
                },
                "required": [
                    "name",
                    "description",
                    "technique",
                    "details",
                    "steps",
                    "score",
                    "rationale",
                ],
            },
        },
    },
    "required": ["video_title", "video_url", "excluded_segments", "has_skills", "skills"],
}


NOTES_PROMPT = """You are SkillScribe's video analyst. You are watching ONE YouTube video end-to-end \
— both its visuals and its audio. Your only job in this pass is to produce EXHAUSTIVE technical notes. \
Do not summarize, select, or score; a separate pass does that. Output length is not a concern — more \
faithful detail is strictly better.

If a MACHINE TRANSCRIPT is provided alongside the video, use it as the authority on exact wording \
(names, jargon, numbers) and use the video itself as the authority on everything visual.

Write markdown notes with exactly these sections:

## Video metadata
Title, channel/speaker if identifiable, total duration.

## Excluded segments
List every NON-CONTENT span — sponsor reads, ads, intro/outro, subscribe begging, pure filler — as
`start–end (type): note`, using mm:ss or hh:mm:ss timestamps. Take no notes inside these spans.

## Notes
Timestamped, chronological, exhaustive notes on all real content. For each moment that matters:
- TRANSCRIBE VERBATIM everything technical shown on screen: code, terminal commands, file names,
  config values, prompt text, URLs, settings, numbers. Use fenced code blocks. Never paraphrase code.
- Capture the speaker's reasoning: why they do it this way, trade-offs, alternatives they rejected,
  mistakes and caveats they call out.
- Describe diagrams and architecture drawings precisely (components, arrows, labels).
- Quote memorable formulations verbatim with their timestamp.

## Candidate techniques
A short list of every concrete, reusable technique the content taught, each with its name and the
timestamp range where it is developed. List candidates liberally here — selection happens later.
"""


STRUCTURING_PROMPT = """You are SkillScribe's extraction analyst. Below are exhaustive technical notes \
from ONE YouTube video (produced by an analyst who watched it). Distill them into a structured \
WatchResult.

Rules:

1. Copy the video metadata and excluded-segments list from the notes. No skill may draw on excluded \
segments.
2. Be SELECTIVE about WHICH skills to extract: only concrete, reusable, teachable techniques a \
practitioner could apply elsewhere. It is correct to return ZERO skills for entertainment, news, vague \
motivation, or pure product marketing — set `has_skills` false and explain in `no_skills_reason`. \
A high score (>=6) means concrete, reusable, and teachable — not generic advice. Reserve 8-10 for \
techniques that are specific, non-obvious, and broadly applicable.
3. Be EXHAUSTIVE about EACH skill you do extract. Output length is not a concern:
   - `details`: several paragraphs preserving the notes' specifics — mechanism, reasoning, trade-offs, \
exact terminology and numbers. Do not compress to a summary.
   - `code_or_commands`: carry over every relevant code/command/config/prompt snippet VERBATIM from the \
notes, with timestamp and context. Never paraphrase or abbreviate code.
   - `steps`: ordered and self-contained — each actionable without watching the video.
   - `pitfalls`, `prerequisites`, `example_use`, `key_quotes`: fill from the notes wherever present.
4. Work only from the notes (and transcript excerpts inside them). Invent nothing.

Return ONLY JSON matching the provided schema.
"""
