"""
Hunter.io: find the work email of a contact we ALREADY found from a public source.

- Only runs when a person clicks the button for one contact (the free plan has 25 searches a month).
- Before every search we ask Hunter's /account endpoint (free) how many searches remain, and we keep
  our own monthly cap below the free allowance. If either says no, we do not call.
- We show exactly what Hunter returns: the email, Hunter's own confidence score, whether it was
  found on a web page or inferred from the company's email pattern, and the verification status.
  If Hunter has no email, we say so. We never build an address ourselves.
- Nothing is ever sent to the address.
"""
from typing import Optional

from integrations.common import (IntegrationError, cache_get, cache_put, cap_from_env, get_key, has_key,
                                 http_json, now_label, quota_add, quota_check, quota_used, slug)

SERVICE = "Hunter"
KEY_NAME = "HUNTER_API_KEY"
BASE = "https://api.hunter.io/v2"
CACHE_DAYS = 90
FREE_SEARCHES = 25


def monthly_cap() -> int:
    return cap_from_env("HUNTER_MONTHLY_CAP", 20)


def available() -> bool:
    return has_key(KEY_NAME)


def _headers() -> dict:
    return {"X-API-KEY": get_key(KEY_NAME)}


def account_status() -> dict:
    """Searches used / remaining on the Hunter account. This call does not use credits."""
    if not available():
        raise IntegrationError("Hunter: no HUNTER_API_KEY in .env.")
    data = http_json(SERVICE, f"{BASE}/account", headers=_headers()).get("data", {})
    searches = (data.get("requests") or {}).get("searches") or {}
    return {"plan": data.get("plan_name", ""), "searches_used": searches.get("used"),
            "searches_available": searches.get("available"), "searches_remaining": searches.get("remaining"),
            "reset_date": data.get("reset_date", "")}


def cached_email(full_name: str, company: str) -> Optional[dict]:
    return cache_get("hunter", slug(full_name, company), CACHE_DAYS)


def parse_finder(payload: dict, full_name: str, company: str) -> dict:
    """Keep only what Hunter said. A missing email stays missing."""
    d = payload.get("data") or {}
    sources = [s.get("uri") for s in (d.get("sources") or []) if s.get("uri")]
    verification = (d.get("verification") or {}).get("status") or "unknown"
    return {
        "name": full_name, "company": company,
        "email": d.get("email") or None,
        "score": d.get("score"),
        "provenance": d.get("provenance") or d.get("source_type") or "",
        "verification": verification,
        "domain": d.get("domain") or "",
        "sources": sources[:3],
        "checked": now_label(),
    }


def find_email(full_name: str, company: str, domain: str = "") -> dict:
    """Ask Hunter for one person's work email. Cached; refuses to go over the free allowance."""
    if not available():
        raise IntegrationError("Hunter: add HUNTER_API_KEY to .env to look up emails.")
    if not full_name.strip() or len(full_name.split()) < 2:
        raise IntegrationError("Hunter: needs a first and last name.")
    cached = cached_email(full_name, company)
    if cached is not None:
        return cached

    quota_check(SERVICE, monthly_cap())
    remaining = account_status().get("searches_remaining")
    if remaining is not None and remaining < 1:
        raise IntegrationError("Hunter: the account has no free searches left this month.")

    params = {"full_name": full_name, **({"domain": domain} if domain else {"company": company})}
    try:
        payload = http_json(SERVICE, f"{BASE}/email-finder", params=params, headers=_headers(), timeout=30)
    except IntegrationError as e:
        if "nothing was found" in str(e):
            payload = {"data": {}}
        else:
            raise
    quota_add(SERVICE)
    result = parse_finder(payload, full_name, company)
    cache_put("hunter", slug(full_name, company), result)
    return result


def used_this_month() -> int:
    return quota_used(SERVICE)
