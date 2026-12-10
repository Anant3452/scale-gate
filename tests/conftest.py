"""Tests are offline: real keys from .env are hidden; a test that needs a key sets a fake one."""
import pytest

KEYS = ["ANTHROPIC_API_KEY", "TAVILY_API_KEY", "HUNTER_API_KEY", "SERPAPI_API_KEY", "GEMINI_API_KEY"]


@pytest.fixture(autouse=True)
def no_real_keys(monkeypatch):
    for k in KEYS:
        monkeypatch.delenv(k, raising=False)
