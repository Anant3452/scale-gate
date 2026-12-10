"""
App-store intelligence from two free sources (no key needed):
  - Google Play, via the open-source google-play-scraper library (unofficial; can break)
  - Apple's iTunes Search API (official, free, about 20 calls a minute)

What we use, and what we never do:
  - The Play install band (e.g. "10M+") is a CEILING for lifetime installs, never an active-user
    figure. It goes into the gate exactly as the existing rules already treat a Play band.
  - Ratings and review counts are shown as app context only. They never pass or fail a company.
  - An app is only accepted if its developer / seller name matches the company. No match means
    "not found", never a guess.
"""
import re
from typing import Optional

from config import APP_DEVELOPER_ALIASES
from integrations.common import IntegrationError, cache_get, cache_put, http_json, now_label, slug

STORE_CACHE_DAYS = 7
GENERIC_WORDS = {
    "bank", "banking", "limited", "ltd", "pvt", "private", "the", "of", "and", "india", "indian",
    "finance", "financial", "services", "small", "company", "co", "insurance", "general", "life",
    "health", "app", "mobile", "securities", "broking", "technologies", "technology", "payments",
}


def name_tokens(name: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", (name or "").lower())
    return {w for w in words if w not in GENERIC_WORDS and len(w) > 1}


def developer_matches(company: str, developer: str) -> bool:
    """True when the developer shares a distinctive word with the company (e.g. 'hdfc', 'phonepe')."""
    dev_words = name_tokens(developer)
    aliases = APP_DEVELOPER_ALIASES.get(company, [])
    if aliases:                                  # the brand publishes under a legal entity:
        return any(name_tokens(a) <= dev_words for a in aliases)   # only that entity counts
    company_words = name_tokens(company)
    if not company_words:                       # e.g. "State Bank of India" keeps "state"
        return False
    return bool(company_words & dev_words)


def band_label(min_installs: Optional[int]) -> str:
    """1_000_000_000 -> '1B+', 5_000_000 -> '5M+', 500_000 -> '500K+'."""
    if not min_installs or min_installs <= 0:
        return ""
    for size, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if min_installs >= size:
            value = min_installs / size
            text = f"{value:.0f}" if value == int(value) else f"{value:.1f}".rstrip("0").rstrip(".")
            return f"{text}{suffix}+"
    return f"{min_installs}+"


# ---------------------------------------------------------------------------
# Google Play
# ---------------------------------------------------------------------------
def play_lookup(company: str, app_name: str = "") -> Optional[dict]:
    """The company's largest matching Play app, or None. Raises IntegrationError on failure."""
    key = slug("play", company, app_name)
    cached = cache_get("play", key, STORE_CACHE_DAYS)
    if cached is not None:
        return cached.get("app")

    try:
        from google_play_scraper import app as play_app, search as play_search
        hits = play_search(app_name or company, lang="en", country="in", n_hits=5)
        if app_name and not any(developer_matches(company, h.get("developer", "")) for h in hits):
            hits = play_search(company, lang="en", country="in", n_hits=5)
        matching = [h for h in hits if h.get("appId") and developer_matches(company, h.get("developer", ""))]
        best = None
        for h in matching[:3]:
            detail = play_app(h["appId"], lang="en", country="in")
            if best is None or (detail.get("minInstalls") or 0) > (best.get("minInstalls") or 0):
                best = detail
    except Exception as e:                        # the library raises many kinds of errors
        raise IntegrationError(f"Google Play: lookup failed ({type(e).__name__}).") from None

    result = None
    if best:
        result = {
            "store": "Google Play", "app_id": best.get("appId", ""), "title": best.get("title", ""),
            "developer": best.get("developer", ""), "install_band": band_label(best.get("minInstalls")),
            "rating": round(best["score"], 2) if best.get("score") else None,
            "ratings_count": best.get("ratings"), "reviews_count": best.get("reviews"),
            "url": f"https://play.google.com/store/apps/details?id={best.get('appId', '')}",
            "checked": now_label(),
        }
    cache_put("play", key, {"app": result})
    return result


# ---------------------------------------------------------------------------
# Apple App Store (iTunes Search API)
# ---------------------------------------------------------------------------
ITUNES_URL = "https://itunes.apple.com/search"


def itunes_lookup(company: str, app_name: str = "") -> Optional[dict]:
    """The company's best-rated matching iOS app in the Indian store, or None."""
    key = slug("itunes", company, app_name)
    cached = cache_get("itunes", key, STORE_CACHE_DAYS)
    if cached is not None:
        return cached.get("app")

    seen, matching = set(), []
    for term in [t for t in (app_name, company) if t]:
        data = http_json("App Store", ITUNES_URL,
                         params={"term": term, "country": "in", "entity": "software", "limit": 10})
        for r in data.get("results", []):
            if r.get("trackId") in seen:
                continue
            seen.add(r.get("trackId"))
            if developer_matches(company, r.get("sellerName", "")):
                matching.append(r)
        if matching:
            break

    result = None
    if matching:
        best = max(matching, key=lambda r: r.get("userRatingCount") or 0)
        result = {
            "store": "App Store", "app_id": best.get("bundleId", ""), "title": best.get("trackName", ""),
            "developer": best.get("sellerName", ""),
            "rating": round(best["averageUserRating"], 2) if best.get("averageUserRating") else None,
            "ratings_count": best.get("userRatingCount"),
            "url": (best.get("trackViewUrl") or "").split("?")[0],
            "checked": now_label(),
        }
    cache_put("itunes", key, {"app": result})
    return result


def store_lookup(company: str, app_name: str = "") -> tuple[list[dict], list[str]]:
    """Both stores. Returns (apps found, problems). One store failing never stops the other."""
    apps, problems = [], []
    for fn, label in ((play_lookup, "Google Play"), (itunes_lookup, "App Store")):
        try:
            found = fn(company, app_name)
            if found:
                apps.append(found)
            else:
                problems.append(f"{label}: no app found whose developer matches {company}.")
        except IntegrationError as e:
            problems.append(str(e))
    return apps, problems
