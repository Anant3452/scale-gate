"""
Live check of every outside data source. Run:  .venv/bin/python scripts/check_integrations.py

- Google Play and the App Store are called for real (free, no key).
- Hunter: only the free /account call (no search credit is used).
- Tavily: one basic search (1 of the 1,000 free monthly credits), only if a key is set.
- SerpApi: one chart search (1 of 250 free monthly searches), only if a key is set; cached a day.
- Claude: key presence only; Live research is tested from the app.
Keys are never printed.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from integrations import hunter, serpapi, tavily            # noqa: E402
from integrations.common import IntegrationError, has_key   # noqa: E402
from integrations.stores import itunes_lookup, play_lookup  # noqa: E402

rows, missing = [], []


def check(name, fn, key=None):
    if key and not has_key(key):
        rows.append((name, "AWAITING KEY", f"add {key} to .env"))
        missing.append(key)
        return
    try:
        rows.append((name, "WORKING", fn()))
    except IntegrationError as e:
        rows.append((name, "ERROR", str(e)))


def play():
    a = play_lookup("PhonePe")
    return f"{a['title']} · {a['install_band']} installs · {a['rating']}★" if a else "no matching app"


def ios():
    a = itunes_lookup("PhonePe")
    return f"{a['title']} · {a['ratings_count']:,} ratings" if a else "no matching app"


def hunter_check():
    s = hunter.account_status()
    return f"plan {s['plan']} · {s['searches_remaining']} of {s['searches_available']} searches left"


def tavily_check():
    return f"{len(tavily.search('PhonePe monthly active users', max_results=3))} results"


def serp_check():
    c = serpapi.top_chart()
    top = ", ".join(f"#{e['rank']} {e['title'][:24]}" for e in c["entries"][:3])
    return f"{len(c['entries'])} apps in {c['label']} · {top}"


check("Google Play", play)
check("App Store (iTunes)", ios)
check("Hunter", hunter_check, "HUNTER_API_KEY")
check("Tavily", tavily_check, "TAVILY_API_KEY")
check("SerpApi", serp_check, "SERPAPI_API_KEY")
rows.append(("Claude web search", "KEY SET" if has_key("ANTHROPIC_API_KEY") else "AWAITING KEY",
             "tested through Live research in the app"))
if not has_key("ANTHROPIC_API_KEY"):
    missing.append("ANTHROPIC_API_KEY")

width = max(len(r[0]) for r in rows)
for name, state, detail in rows:
    print(f"{name:<{width}}  {state:<13} {detail}")
print("\nMissing keys:", ", ".join(missing) if missing else "none")
