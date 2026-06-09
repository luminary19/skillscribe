"""Configuration: env vars with CLI-flag overrides.

Precedence for every setting: explicit CLI flag > environment variable > default.
The Gemini API key is read from the environment ONLY and is never written to disk.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MODEL = "gemini-3.1-pro-preview"
DEFAULT_THRESHOLD = 6.0
DEFAULT_OUTPUT_DIR = "skills"
# Low media resolution keeps video token cost ~3x lower (~100 vs ~300 tokens/sec).
# Enforced by default so a single watch can't quietly run up a large bill.
DEFAULT_MEDIA_RESOLUTION = "low"
_MEDIA_RESOLUTIONS = ("low", "medium", "high")


class ConfigError(RuntimeError):
    """Raised when configuration is invalid (e.g. missing API key)."""


@dataclass
class Config:
    api_key: str
    model: str = DEFAULT_MODEL
    threshold: float = DEFAULT_THRESHOLD
    output_dir: Path = Path(DEFAULT_OUTPUT_DIR)
    media_resolution: str = DEFAULT_MEDIA_RESOLUTION

    @classmethod
    def load(
        cls,
        *,
        model: str | None = None,
        threshold: float | None = None,
        output_dir: str | None = None,
        media_resolution: str | None = None,
        require_key: bool = True,
    ) -> "Config":
        """Build a Config from CLI overrides falling back to env then defaults.

        If ``require_key`` is False the key may be empty — used by subcommands
        (``parse`` rules-only, ``discover``) that make no paid Gemini calls.
        """
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if require_key and not api_key:
            raise ConfigError(
                "GEMINI_API_KEY is not set. Export it in your shell before running "
                "a step that calls Gemini, e.g. (PowerShell):\n"
                '    $env:GEMINI_API_KEY = "<your-key>"\n'
                "The key is read from the environment only and never written to any file."
            )

        resolved_model = model or os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL

        resolved_threshold = threshold
        if resolved_threshold is None:
            env_threshold = os.environ.get("SKILLSCRIBE_THRESHOLD")
            resolved_threshold = float(env_threshold) if env_threshold else DEFAULT_THRESHOLD

        resolved_output = output_dir or os.environ.get("SKILLSCRIBE_OUTPUT_DIR") or DEFAULT_OUTPUT_DIR

        resolved_media = (
            media_resolution
            or os.environ.get("SKILLSCRIBE_MEDIA_RESOLUTION")
            or DEFAULT_MEDIA_RESOLUTION
        ).lower()
        if resolved_media not in _MEDIA_RESOLUTIONS:
            raise ConfigError(
                f"media_resolution must be one of {_MEDIA_RESOLUTIONS}, got '{resolved_media}'."
            )

        return cls(
            api_key=api_key,
            model=resolved_model,
            threshold=float(resolved_threshold),
            output_dir=Path(resolved_output),
            media_resolution=resolved_media,
        )
