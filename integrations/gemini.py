"""
Gemini: reads Tavily search results and extracts the same JSON Claude would, when Claude is
unavailable (no key, key rejected, or search refused).

Model gemini-3.5-flash-lite through the Interactions API (checked against Google's docs, Dec 2026).
No Google Search grounding: on this project's tier its quota is zero, so Gemini only sees the
Tavily results we pass in, and Python keeps only figures whose URL is among them.
"""
from integrations.common import (IntegrationError, cap_from_env, get_key, has_key, http_json,
                                 quota_add, quota_check, quota_used)

SERVICE = "Gemini"
KEY_NAME = "GEMINI_API_KEY"
MODEL = "gemini-3.5-flash-lite"
URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
API_REVISION = "2026-05-20"


def monthly_cap() -> int:
    return cap_from_env("GEMINI_MONTHLY_CAP", 300)


def available() -> bool:
    return has_key(KEY_NAME)


def output_text(data: dict) -> str:
    """Concatenate the text blocks of every model_output step."""
    return "".join(c.get("text", "")
                   for s in data.get("steps") or [] if s.get("type") == "model_output"
                   for c in s.get("content") or [] if c.get("type") == "text")


def generate(prompt: str, timeout: float = 120) -> str:
    if not available():
        raise IntegrationError("Gemini: add GEMINI_API_KEY to .env to use it.")
    quota_check(SERVICE, monthly_cap())
    data = http_json(SERVICE, URL, body={"model": MODEL, "input": prompt},
                     headers={"x-goog-api-key": get_key(KEY_NAME), "Api-Revision": API_REVISION},
                     timeout=timeout)
    quota_add(SERVICE)
    text = output_text(data)
    if not text.strip():
        raise IntegrationError("Gemini: the reply had no text.")
    return text


def used_this_month() -> int:
    return quota_used(SERVICE)
