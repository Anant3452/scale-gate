"""
Shared plumbing for outside data sources: keys, HTTPS, caching and quota tracking.

- Keys come only from environment variables (loaded from .env). They are never printed,
  logged, cached or put in an error message.
- Every call is cached on disk, so a demo or a rerun never spends quota twice.
- Services with a free monthly allowance have a local cap set below that allowance. When the
  cap is reached we stop calling, so the free tier can never be exceeded.
"""
import hashlib
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Optional

import certifi
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

CACHE_DIR = ROOT / "data" / "cache" / "integrations"
QUOTA_FILE = CACHE_DIR / "quota.json"

# Verified certificates from certifi (python.org builds on macOS ship without a CA bundle).
SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
os.environ.setdefault("SSL_CERT_FILE", certifi.where())   # for google-play-scraper's urllib calls

USER_AGENT = "ScaleGate/1.0 (research tool)"


class IntegrationError(Exception):
    """A problem to show the user in plain words. Never contains a key."""


def get_key(name: str) -> str:
    return os.getenv(name, "").strip()


def has_key(name: str) -> bool:
    return bool(get_key(name))


def slug(*parts: str) -> str:
    text = "-".join(p for p in parts if p).lower()
    short = re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:60]
    return f"{short}-{hashlib.sha1(text.encode()).hexdigest()[:8]}"


def now_label() -> str:
    return datetime.now().strftime("%d %b %Y")


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
def cache_get(service: str, key: str, max_age_days: float) -> Optional[dict]:
    path = CACHE_DIR / service / f"{key}.json"
    if not path.exists():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    if time.time() - payload.get("saved", 0) > max_age_days * 86400:
        return None
    return payload["data"]


def cache_put(service: str, key: str, data: dict) -> None:
    folder = CACHE_DIR / service
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{key}.json").write_text(
        json.dumps({"saved": time.time(), "data": data}, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# Quota: a local monthly counter per service
# ---------------------------------------------------------------------------
def _month() -> str:
    return datetime.now().strftime("%Y-%m")


def _read_quota() -> dict:
    if QUOTA_FILE.exists():
        return json.loads(QUOTA_FILE.read_text(encoding="utf-8"))
    return {}


def quota_used(service: str) -> int:
    entry = _read_quota().get(service, {})
    return entry.get("used", 0) if entry.get("month") == _month() else 0


def quota_check(service: str, cap: int) -> None:
    """Raise before a call that would go over our local cap for this month."""
    if quota_used(service) >= cap:
        raise IntegrationError(f"{service}: this month's free allowance in Scale Gate ({cap} calls) "
                               "is used up. Cached results still work.")


def quota_add(service: str, n: float = 1) -> None:
    data = _read_quota()
    entry = data.get(service, {})
    if entry.get("month") != _month():
        entry = {"month": _month(), "used": 0}
    entry["used"] = entry.get("used", 0) + n
    data[service] = entry
    QUOTA_FILE.parent.mkdir(parents=True, exist_ok=True)
    QUOTA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def cap_from_env(name: str, default: int) -> int:
    try:
        return max(0, int(os.getenv(name, default)))
    except ValueError:
        return default


# ---------------------------------------------------------------------------
# HTTPS
# ---------------------------------------------------------------------------
def http_json(service: str, url: str, params: Optional[dict] = None, body: Optional[dict] = None,
              headers: Optional[dict] = None, timeout: float = 25) -> dict:
    """GET (or POST when body is given) and parse JSON. Errors never include the URL's query,
    because some services take the key as a query parameter."""
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method="POST" if data else "GET")
    req.add_header("User-Agent", USER_AGENT)
    req.add_header("Accept", "application/json")
    if data:
        req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        friendly = {
            401: "the API key was rejected. Check it in .env and restart the app",
            403: "access was refused (check the key and the plan)",
            404: "nothing was found",
            429: "the rate limit or monthly allowance was reached. Try again later",
            432: "the free monthly allowance is used up",
            451: "the request was refused for legal reasons",
        }.get(e.code, f"the service returned an error ({e.code})")
        raise IntegrationError(f"{service}: {friendly}.") from None
    except urllib.error.URLError:
        raise IntegrationError(f"{service}: could not connect. Check the internet connection.") from None
    except (TimeoutError, json.JSONDecodeError):
        raise IntegrationError(f"{service}: no usable answer (timeout or unreadable reply).") from None
