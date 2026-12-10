"""
Tavily: a fallback web search for Live research.

Claude's own web search is the first choice. Tavily is used only when that search fails, is not
allowed on the API key, or returns nothing. Tavily results then go to Claude WITHOUT web search,
and the same URL check applies: any item whose URL Tavily did not return is dropped.

The free plan has 1,000 credits a month (a basic search costs 1). We keep a lower local cap and
stop when it is reached, so the free tier is never exceeded.
"""
from integrations.common import (IntegrationError, cache_get, cache_put, cap_from_env, get_key, has_key,
                                 http_json, quota_add, quota_check, quota_used, slug)

SERVICE = "Tavily"
KEY_NAME = "TAVILY_API_KEY"
URL = "https://api.tavily.com/search"
CACHE_DAYS = 7
FREE_CREDITS = 1000


def monthly_cap() -> int:
    return cap_from_env("TAVILY_MONTHLY_CAP", 900)


def available() -> bool:
    return has_key(KEY_NAME)


def search(query: str, max_results: int = 6) -> list[dict]:
    """One basic search (1 credit). Returns [{title, url, content, published_date}]."""
    if not available():
        raise IntegrationError("Tavily: no TAVILY_API_KEY in .env.")
    key = slug(query, str(max_results))
    cached = cache_get("tavily", key, CACHE_DAYS)
    if cached is not None:
        return cached["results"]

    quota_check(SERVICE, monthly_cap())
    body = {"query": query, "search_depth": "basic", "max_results": max_results,
            "include_answer": False, "include_raw_content": False, "include_usage": True}
    data = http_json(SERVICE, URL, body=body, headers={"Authorization": f"Bearer {get_key(KEY_NAME)}"})
    credits = (data.get("usage") or {}).get("credits", 1)
    quota_add(SERVICE, credits if isinstance(credits, (int, float)) else 1)
    results = [{"title": r.get("title", ""), "url": r.get("url", ""), "content": r.get("content", ""),
                "published_date": r.get("published_date", "")}
               for r in data.get("results", []) if r.get("url")]
    cache_put("tavily", key, {"results": results})
    return results


def research_queries(company: str) -> list[str]:
    """The few searches that cover what Live research needs (scale, people, signals)."""
    return [
        f"{company} monthly active users app users annual report",
        f"{company} chief digital officer OR head of digital OR chief customer officer",
        f"{company} AI customer experience initiative 2026",
    ]


def used_this_month() -> float:
    return quota_used(SERVICE)
