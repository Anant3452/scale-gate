"""
Live research mode: research ONE company with Claude + the web search tool.

Claude is asked for JSON only. Nothing it returns is trusted as-is; Python checks it:
  - drop any evidence, contact or signal without a source URL
  - drop any source URL that did not actually come back from the web search
  - drop any number without a date
  - never let a metric be called "MAU" unless the source's own name says MAU
  - confidence is assigned by our rules, not by the model
If nothing survives, the verdict is "No public data found".

Results are cached in data/cache/ so a demo never re-runs a search.
"""
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

from config import ICP_SEGMENTS
from integrations import gemini, tavily
from pipeline.scoring import SIGNAL_KINDS
from integrations.common import IntegrationError
from integrations.stores import store_lookup
from models import Account, AppIntel, Contact, ScaleEvidence, Signal, clean_account
from pipeline.scoring import months_ago

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

MODEL = "claude-sonnet-5-5"           # current Sonnet (checked against Anthropic docs, Dec 2026)
WEB_SEARCH_TOOL = {"type": "web_search_20260318", "name": "web_search", "max_uses": 8}
FALLBACK_BETA = "server-side-fallback-2026-07-01"
CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"

SOURCE_TYPES = ["filing", "press", "exchange", "news", "install_band", "modelled", "reviews"]
METRIC_KINDS = ["mau", "dau", "monthly_transacting", "active_users", "active_clients", "installs", "other"]

SYSTEM_PROMPT = """You research Indian banking, financial services and insurance (BFSI) companies
for RevRag, which sells AI relationship-manager agents. Use web search. Today is <<TODAY>>.

Find, for the company named by the user:
1. Its scale: monthly/daily active users or the closest public proxy. Prefer, in order: company
   filings / investor decks / annual reports / earnings calls; company press releases; exchange or
   regulator data (e.g. NSE active clients); credible news citing those; the Google Play install
   band (a ceiling only); third-party modelled estimates; review counts.
2. Its Google Play install band, with the Play Store URL.
3. Named leaders in digital, product, customer experience, payments, lending or collections roles.
4. Buying signals that show a NEED for AI agents that talk to customers, strongest first:
   AI assistants / chatbots / voice bots for customers; collections or call-centre automation;
   regulator or public pressure on customer service (penalties, complaint data); job openings for
   conversational AI, CX automation or collections; stated goals to cut service cost; partnerships
   with AI or CX vendors; new product lines (lending, insurance, wealth, cards); growth targets,
   app relaunches, IPOs or fundraises; new digital/CX/collections leaders WITH a stated mandate.
   A leadership change alone is weak: include it only if nothing stronger exists.

HARD RULES (breaking any of them makes the output useless):
- Never invent a number, company, person, title or URL. Every item needs the URL you found it at.
- metric_name is copied exactly as the source writes it ("Monthly transacting users", "NSE active
  clients", "cumulative installs"). Never relabel a metric as MAU. Use metric_kind "mau" only if the
  source itself says MAU or "monthly active users".
- value is a plain number of users (e.g. 54000000), or null if no number. Every number needs a date.
- If you find nothing for a field, leave its list empty. An empty answer is better than a guess.
- quote: under 15 words copied from the source.
- Write dates as "Mon YYYY" or "DD Mon YYYY" (e.g. "Nov 2026"), the date the source gives.
- Signal summaries state only what the source says, in one sentence. No interpretation or
  opinions ("this suggests...", "likely..."). Give each signal a kind from: <<SIGNALS>>
  (builds_own_ai = the company sells AI agents to others; leader_change = a hire or exit with no
  stated mandate), and a quote of under 15 words from the source that shows it.
- segment must be one of: <<SEGMENTS>>.

Reply with ONE JSON object and nothing else, in this shape:
{
  "company": "", "segment": "", "app_name": "",
  "scale_evidence": [{"metric_name": "", "metric_kind": "<<KINDS>>",
      "value": null, "unit": "users", "date": "", "period": "", "source_url": "",
      "source_type": "<<SOURCES>>", "covers_whole_base": true, "quote": ""}],
  "play_install_band": "", "play_band_source_url": "",
  "contacts": [{"name": "", "title": "", "source_url": "", "date": ""}],
  "signals": [{"summary": "", "date": "", "source_url": "", "kind": "<<SIGNAL1>>", "quote": ""}],
  "notes": ""
}"""


def build_system_prompt() -> str:
    return (SYSTEM_PROMPT.replace("<<TODAY>>", datetime.now().strftime("%d %b %Y"))
            .replace("<<SEGMENTS>>", ", ".join(ICP_SEGMENTS))
            .replace("<<KINDS>>", "|".join(METRIC_KINDS))
            .replace("<<SOURCES>>", "|".join(SOURCE_TYPES))
            .replace("<<SIGNALS>>", ", ".join(SIGNAL_KINDS))
            .replace("<<SIGNAL1>>", "|".join(SIGNAL_KINDS)))


class ResearchError(Exception):
    """A problem the UI should show to the user in plain words."""


class SearchFailed(ResearchError):
    """Claude's web search could not be used; the Tavily fallback may help."""


# ---------------------------------------------------------------------------
# What we accept back from the model (loose on purpose; Python does the checking)
# ---------------------------------------------------------------------------
class RawEvidence(BaseModel):
    metric_name: str = ""
    metric_kind: str = "other"
    value: Optional[float] = None
    unit: str = "users"
    date: str = ""
    period: str = ""
    source_url: str = ""
    source_type: str = "news"
    covers_whole_base: bool = True
    quote: str = ""


class RawResearch(BaseModel):
    company: str = ""
    segment: str = ""
    app_name: str = ""
    scale_evidence: list[RawEvidence] = Field(default_factory=list)
    play_install_band: str = ""
    play_band_source_url: str = ""
    contacts: list[dict] = Field(default_factory=list)
    signals: list[dict] = Field(default_factory=list)
    notes: str = ""


# ---------------------------------------------------------------------------
# Pure helpers (tested offline)
# ---------------------------------------------------------------------------
def _norm_url(url: str) -> str:
    url = (url or "").strip().lower()
    url = re.sub(r"^https?://", "", url)
    url = re.sub(r"^www\.", "", url)
    return url.split("#")[0].rstrip("/")


def read_response(blocks) -> tuple[str, set[str]]:
    """From Claude's content blocks: the final text, and every URL web search actually returned."""
    texts, urls = [], set()
    for b in blocks:
        btype = getattr(b, "type", "")
        if btype == "web_search_tool_result":
            content = getattr(b, "content", None)
            if isinstance(content, list):            # a list means success; an object means an error
                for r in content:
                    if getattr(r, "url", None):
                        urls.add(_norm_url(r.url))
        elif btype == "text":
            texts.append(b.text)
            for c in getattr(b, "citations", None) or []:
                if getattr(c, "url", None):
                    urls.add(_norm_url(c.url))
    return "".join(texts), urls


def extract_json(text: str) -> dict:
    """Pull the JSON object out of the model's reply."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ResearchError("Claude did not return JSON. Try again or use Seed mode.")
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        raise ResearchError(f"Claude returned JSON that could not be read ({e.msg}).") from e


def _says_mau(name: str) -> bool:
    return bool(re.search(r"\bMAU\b", name)) or "monthly active" in name.lower()


MONEY_WORDS = re.compile(r"\b(volume|value|amount|aum|deposits?|advances|disburs\w*|loan book|"
                         r"revenue|profit|gmv|tpv|premiums?)\b", re.I)
MONEY_SIGNS = re.compile(r"(₹|\bRs\.?\s?\d|\bINR\b|\bUSD\b|\$\s?\d|\bH\s\d)")  # "H 24,000": rupee glyph in PDFs


def is_money_figure(metric_name: str, quote: str, unit: str) -> bool:
    """A transaction, balance or revenue figure is not a user count, whatever the model labelled it."""
    return (bool(MONEY_WORDS.search(metric_name or "")) or bool(MONEY_SIGNS.search(quote or ""))
            or (unit or "users").strip().lower() not in ("users", "user", "customers", "clients", ""))


def build_account(data: dict, searched_urls: set[str], company: str) -> tuple[Account, list[str]]:
    """Turn the model's JSON into a validated Account. Returns (account, dropped-items log)."""
    try:
        raw = RawResearch(**data)
    except ValidationError as e:
        raise ResearchError(f"Claude's answer did not match the expected shape: {e.errors()[0]['msg']}")

    dropped = []

    def seen(url: str) -> bool:
        # Only trust URLs the search actually returned. If we have no search record
        # (e.g. an old cache), fall back to the source-URL check in clean_account.
        return not searched_urls or _norm_url(url) in searched_urls

    evidence = []
    for e in raw.scale_evidence:
        if e.source_url and not seen(e.source_url):
            dropped.append(f"{company}: evidence '{e.metric_name}' dropped (URL not in search results)")
            continue
        if is_money_figure(e.metric_name, e.quote, e.unit):
            dropped.append(f"{company}: evidence '{e.metric_name}' dropped (a money figure, not users)")
            continue
        kind = e.metric_kind if e.metric_kind in METRIC_KINDS else "other"
        if kind == "mau" and not _says_mau(e.metric_name):
            kind = "active_users"                       # never relabel as MAU
        evidence.append(ScaleEvidence(
            metric_name=e.metric_name or "Unnamed metric", metric_kind=kind, value=e.value,
            unit=e.unit, date=e.date, period=e.period or e.date, source_url=e.source_url,
            source_type=e.source_type if e.source_type in SOURCE_TYPES else "news",
            covers_whole_base=e.covers_whole_base,
            quote=" ".join(e.quote.split()[:14]),
            confidence=None,                            # our rules decide, not the model
            note="Live research; verify before use.",
        ))

    contacts = []
    for c in raw.contacts:
        url = str(c.get("source_url", ""))
        if not (c.get("name") and c.get("title")):
            continue
        if url and not seen(url):
            dropped.append(f"{company}: contact dropped (URL not in search results)")
            continue
        cdate = str(c.get("date", ""))
        note = "Verify on LinkedIn before use."
        age = months_ago(cdate, datetime.now().date())
        if age is not None and age > 12:
            note = f"Source is {age} months old; role may have changed. Verify on LinkedIn before use."
        contacts.append(Contact(name=str(c["name"]), title=str(c["title"]), source_url=url,
                                date=cdate, note=note))

    signals = []
    for s in raw.signals:
        url = str(s.get("source_url", ""))
        if not s.get("summary"):
            continue
        if url and not seen(url):
            dropped.append(f"{company}: signal dropped (URL not in search results)")
            continue
        kind = str(s.get("kind", "")).strip()
        signals.append(Signal(summary=str(s["summary"]), date=str(s.get("date", "")), source_url=url,
                              kind=kind if kind in SIGNAL_KINDS else "",
                              quote=str(s.get("quote", ""))[:200]))

    band, band_src = raw.play_install_band, raw.play_band_source_url
    if band and band_src and not seen(band_src):
        dropped.append(f"{company}: Play band dropped (URL not in search results)")
        band, band_src = "", ""

    account = Account(
        company=raw.company or company,
        segment=raw.segment if raw.segment in ICP_SEGMENTS else (raw.segment or "Unknown"),
        app_name=raw.app_name, play_install_band=band, play_band_source=band_src,
        play_band_date=datetime.now().strftime("%b %Y") if band else "",
        scale_evidence=evidence, contacts=contacts, signals=signals,
        notes=raw.notes, data_origin="live",
    )
    account, more = clean_account(account)     # no source URL / number without a date
    return account, dropped + more


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
def _cache_path(company: str) -> Path:
    slug = re.sub(r"[^a-z0-9]+", "-", company.lower()).strip("-")
    return CACHE_DIR / f"{slug}.json"


def load_cached(company: str) -> Optional[dict]:
    path = _cache_path(company)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def model_for(method: str) -> str:
    """The model that read the sources for this research method."""
    return gemini.MODEL if "Gemini" in method else MODEL


def save_cache(company: str, data: dict, searched_urls: set[str], method: str = "live web search") -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"company": company, "researched_at": datetime.now().isoformat(timespec="minutes"),
               "model": model_for(method), "method": method,
               "searched_urls": sorted(searched_urls), "data": data}
    _cache_path(company).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# The API call
# ---------------------------------------------------------------------------
def has_api_key() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY", "").strip())


def get_client():
    if not has_api_key():
        raise ResearchError("Live mode needs an Anthropic API key. Copy .env.example to .env, "
                            "put your key after ANTHROPIC_API_KEY=, and restart the app. "
                            "Seed mode works without a key.")
    import anthropic
    return anthropic.Anthropic()


def _call_claude(client, company: str) -> tuple[str, set[str]]:
    import anthropic
    system = build_system_prompt()
    messages = [{"role": "user", "content": f"Research this company: {company}"}]
    params = dict(model=MODEL, max_tokens=16000, system=system, tools=[WEB_SEARCH_TOOL],
                  output_config={"effort": "medium"},
                  betas=[FALLBACK_BETA], fallbacks="default")  # re-run on a fallback model if declined
    all_blocks, container = [], None
    try:
        response = client.beta.messages.create(messages=messages, **params)
        for _ in range(5):                                  # resume long search turns, capped
            all_blocks.extend(response.content)
            if getattr(response, "container", None):
                container = response.container.id
            if response.stop_reason != "pause_turn":
                break
            messages.append({"role": "assistant", "content": response.content})
            extra = {"container": container} if container else {}
            response = client.beta.messages.create(messages=messages, **params, **extra)
    except anthropic.AuthenticationError:
        raise SearchFailed("The Claude API key in .env was rejected.")
    except anthropic.PermissionDeniedError:
        raise SearchFailed("This API key is not allowed to use web search. Enable it in the Claude Console.")
    except anthropic.RateLimitError:
        raise SearchFailed("Rate limited by the API. Wait a minute and try again.")
    except anthropic.APIConnectionError:
        raise ResearchError("Could not reach the Anthropic API. Check the internet connection.")
    except anthropic.APIStatusError as e:
        raise SearchFailed(f"The API returned an error ({e.status_code}). Try again or use Seed mode.")

    if response.stop_reason == "pause_turn":
        raise SearchFailed("The search took too long and was stopped. Try again.")
    if response.stop_reason == "refusal":
        raise ResearchError("Claude declined this request. Try a different company name.")
    text, _ = read_response(response.content)
    _, urls = read_response(all_blocks)
    return text, urls


def format_results(results: list[dict]) -> str:
    lines = []
    for i, r in enumerate(results, start=1):
        date = f" ({r['published_date']})" if r.get("published_date") else ""
        lines.append(f"[{i}] {r['title']}{date}\nURL: {r['url']}\n{r['content']}")
    return "\n\n".join(lines)


NO_WEB = ("You have no web access: use ONLY the search results the user supplies, "
          "and only their URLs.")


def results_prompt(company: str, results: list[dict]) -> str:
    return (f"Research this company: {company}\n\nSearch results (from Tavily):\n\n"
            f"{format_results(results)}")


def _call_gemini_with_results(company: str, results: list[dict]) -> str:
    """Fallback: Gemini reads Tavily results (no web access). Same prompt and rules as Claude."""
    prompt = build_system_prompt().replace("Use web search.", NO_WEB) + "\n\n" + results_prompt(company, results)
    try:
        return gemini.generate(prompt)
    except IntegrationError as e:
        raise ResearchError(f"Fallback research failed. {e}")


def _call_claude_with_results(client, company: str, results: list[dict]) -> str:
    """Fallback: Claude reads Tavily results, with no web access of its own."""
    import anthropic
    system = build_system_prompt().replace("Use web search.", NO_WEB)
    content = results_prompt(company, results)
    try:
        response = client.messages.create(model=MODEL, max_tokens=8000, system=system,
                                          output_config={"effort": "medium"},
                                          messages=[{"role": "user", "content": content}])
    except anthropic.APIError as e:
        raise ResearchError(f"Fallback research failed ({type(e).__name__}). Try again later.")
    if response.stop_reason == "refusal":
        raise ResearchError("Claude declined this request. Try a different company name.")
    return "".join(b.text for b in response.content if getattr(b, "type", "") == "text")


def tavily_results(company: str) -> tuple[list[dict], set[str]]:
    results, seen = [], set()
    for q in tavily.research_queries(company):
        for r in tavily.search(q):
            if _norm_url(r["url"]) not in seen:
                seen.add(_norm_url(r["url"]))
                results.append(r)
    if not results:
        raise ResearchError("Tavily found no pages for this company either.")
    return results, seen


def tavily_research(client, company: str) -> tuple[str, set[str]]:
    """Tavily search, read by Claude."""
    results, seen = tavily_results(company)
    return _call_claude_with_results(client, company, results), seen


# ---------------------------------------------------------------------------
# App stores (no key): Play install band and ratings, App Store ratings
# ---------------------------------------------------------------------------
def enrich_from_stores(account: Account) -> Account:
    """Add store data. The Play band read straight from the store replaces one read from a web page.
    Any failure becomes a note; it never blocks research."""
    apps, notes = store_lookup(account.company, account.app_name)
    update = {"app_intel": [AppIntel(**a) for a in apps], "intel_notes": notes}
    play = next((a for a in apps if a["store"] == "Google Play" and a.get("install_band")), None)
    if play:
        update.update(play_install_band=play["install_band"], play_band_source=play["url"],
                      play_band_date=datetime.now().strftime("%b %Y"))
        if not account.app_name:
            update["app_name"] = play["title"]
    return account.model_copy(update=update)


def _fallback(client, company: str, first: SearchFailed) -> tuple[str, set[str], str]:
    """Claude's web search failed: Tavily finds pages, then Gemini (or Claude) reads them."""
    if not tavily.available():
        raise ResearchError(f"{first} Add TAVILY_API_KEY to .env to enable the fallback search.")
    try:
        results, urls = tavily_results(company)
    except IntegrationError as e:
        raise ResearchError(f"{first} Fallback search: {e}")
    claude_rejected = "rejected" in str(first) or "No Claude API key" in str(first)
    if gemini.available():
        try:
            return _call_gemini_with_results(company, results), urls, "Tavily search + Gemini (fallback)"
        except ResearchError as e:
            if claude_rejected or client is None:
                raise ResearchError(f"{first} {e}")
    elif claude_rejected or client is None:
        raise ResearchError(f"{first} Add GEMINI_API_KEY to .env, or fix the Claude key.")
    return _call_claude_with_results(client, company, results), urls, "Tavily search (fallback)"


def research_company(company: str, refresh: bool = False, client=None) -> tuple[Account, list[str], str]:
    """
    Research one company. Returns (account, dropped-items log, where it came from).
    Uses the cache unless refresh=True.
    """
    company = company.strip()
    if not company:
        raise ResearchError("Empty company name.")
    cached = None if refresh else load_cached(company)
    if cached:
        account, dropped = build_account(cached["data"], set(cached.get("searched_urls", [])), company)
        how = f", {cached['method']}" if cached.get("method") else ""
        return enrich_from_stores(account), dropped, f"cache ({cached['researched_at']}{how})"

    origin = "live web search"
    claude_ok = has_api_key() or client is not None
    try:
        if not claude_ok:
            raise SearchFailed("No Claude API key in .env.")
        client = client or get_client()
        text, urls = _call_claude(client, company)
    except SearchFailed as first:
        text, urls, origin = _fallback(client, company, first)
    data = extract_json(text)
    save_cache(company, data, urls, origin)
    account, dropped = build_account(data, urls, company)
    return enrich_from_stores(account), dropped, origin
