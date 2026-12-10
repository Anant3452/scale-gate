"""
Outside data sources for Live mode. Seed mode never calls any of them.

    stores  - Google Play (google-play-scraper) and Apple App Store (iTunes Search API); no key
    hunter  - work-email finder for contacts already found from public sources (HUNTER_API_KEY)
    tavily  - fallback web search for Live research (TAVILY_API_KEY)
    gemini  - reads Tavily results when Claude is unavailable (GEMINI_API_KEY)
"""
from integrations.common import IntegrationError, has_key


def status() -> list[dict]:
    """One row per data source, for the status panel. Makes no network calls."""
    from integrations import gemini, hunter, serpapi, tavily
    rows = [
        {"name": "Claude web search", "role": "Live research (first choice)",
         "key": "ANTHROPIC_API_KEY", "ready": has_key("ANTHROPIC_API_KEY"), "usage": ""},
        {"name": "Tavily", "role": "Fallback search when Claude's web search fails",
         "key": "TAVILY_API_KEY", "ready": tavily.available(),
         "usage": f"{tavily.used_this_month():g} / {tavily.monthly_cap()} credits this month"},
        {"name": "Gemini", "role": "Reads Tavily results when Claude is unavailable (3.5 Flash Lite)",
         "key": "GEMINI_API_KEY", "ready": gemini.available(),
         "usage": f"{gemini.used_this_month()} / {gemini.monthly_cap()} calls this month"},
        {"name": "Google Play", "role": "Install band, rating, review count",
         "key": "", "ready": True, "usage": "No key needed"},
        {"name": "App Store", "role": "iOS app, rating count",
         "key": "", "ready": True, "usage": "No key needed"},
        {"name": "SerpApi", "role": "Google Play top charts for the Top-N bar",
         "key": "SERPAPI_API_KEY", "ready": serpapi.available(),
         "usage": f"{serpapi.used_this_month()} / {serpapi.monthly_cap()} searches this month"},
        {"name": "Hunter", "role": "Work email for a sourced contact (on click)",
         "key": "HUNTER_API_KEY", "ready": hunter.available(),
         "usage": f"{hunter.used_this_month()} / {hunter.monthly_cap()} searches this month"},
    ]
    return rows


__all__ = ["IntegrationError", "status"]
