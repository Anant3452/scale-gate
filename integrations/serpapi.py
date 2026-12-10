"""
SerpApi: Google Play top charts for the "Top-N in app-store category" bar.

One call returns a whole chart (up to 50 apps, e.g. Top free in Finance, India), so a refresh
covers every company at once. Results are cached for a day; the free plan has 250 searches a
month and we stop at a lower local cap.

A chart position measures recent download momentum in that store. It is never shown or used
as an active-user figure.
"""
from integrations.common import (IntegrationError, cache_get, cache_put, cap_from_env, get_key, has_key,
                                 http_json, now_label, quota_add, quota_check, quota_used, slug)

SERVICE = "SerpApi"
KEY_NAME = "SERPAPI_API_KEY"
URL = "https://serpapi.com/search.json"
CACHE_DAYS = 1
FREE_SEARCHES = 250

CHARTS = {"topselling_free": "Top free", "topgrossing": "Top grossing"}
CATEGORIES = {"FINANCE": "Finance"}
COUNTRIES = {"in": "India"}


def monthly_cap() -> int:
    return cap_from_env("SERPAPI_MONTHLY_CAP", 200)


def available() -> bool:
    return has_key(KEY_NAME)


def chart_label(chart: str, category: str, gl: str) -> str:
    return f"{CHARTS.get(chart, chart)} · {CATEGORIES.get(category, category)} · Google Play {COUNTRIES.get(gl, gl.upper())}"


def parse_chart(data: dict) -> list[dict]:
    """Chart entries in order; rank is the 1-based position SerpApi returned."""
    return [{"rank": i, "title": e.get("title", ""), "product_id": e.get("product_id", ""),
             "developer": e.get("author", ""), "downloads": e.get("downloads", ""),
             "link": e.get("link", "")}
            for i, e in enumerate(data.get("top_charts") or [], start=1)]


def top_chart(category: str = "FINANCE", chart: str = "topselling_free", gl: str = "in") -> dict:
    """{'entries': [...], 'label', 'checked', 'source'} for one Google Play chart. Cached a day."""
    if not available():
        raise IntegrationError("SerpApi: add SERPAPI_API_KEY to .env to use the Top-N bar.")
    key = slug("chart", category, chart, gl)
    cached = cache_get("serpapi", key, CACHE_DAYS)
    if cached is not None:
        return cached

    quota_check(SERVICE, monthly_cap())
    params = {"engine": "google_play", "store": "apps", "apps_category": category, "chart": chart,
              "gl": gl, "hl": "en", "api_key": get_key(KEY_NAME)}
    data = http_json(SERVICE, URL, params=params, timeout=40)
    quota_add(SERVICE)
    if data.get("error"):
        raise IntegrationError(f"SerpApi: {data['error']}")
    entries = parse_chart(data)
    if not entries:
        raise IntegrationError("SerpApi: no chart came back for this category and country.")
    result = {"entries": entries, "label": chart_label(chart, category, gl), "checked": now_label(),
              "source": f"https://play.google.com/store/apps/category/{category}?gl={gl}"}
    cache_put("serpapi", key, result)
    return result


def used_this_month() -> int:
    return quota_used(SERVICE)
