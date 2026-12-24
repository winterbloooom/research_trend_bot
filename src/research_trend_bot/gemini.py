"""Gemini API client construction."""

from __future__ import annotations

from google import genai
from google.genai import types

from research_trend_bot.config import get_gemini_api_key

# The SDK defaults to v1, which rejects system_instruction for some models and
# does not serve the `-latest` model aliases.
API_VERSION = "v1beta"

# Without a limit, a stalled request blocks until the CI job is killed and no
# email goes out. A timeout is retried like any other transient error.
REQUEST_TIMEOUT_MS = 120_000


def create_client() -> genai.Client:
    """Create the Gemini client used by every pipeline entry point."""
    return genai.Client(
        api_key=get_gemini_api_key(),
        http_options=types.HttpOptions(
            api_version=API_VERSION, timeout=REQUEST_TIMEOUT_MS
        ),
    )
