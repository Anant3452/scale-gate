"""
Find buying signals for companies (signals only; scale and contacts are untouched).

  python scripts/research_signals.py PhonePe "State Bank of India" ...

Two Tavily searches per company, read by Gemini (or Claude, if its key works). A signal is kept
only if its URL came from the search results AND its quote appears word for word in that page's
text. Writes proposals to data/signal_proposals.json for a human to review before anything
goes into the seed data.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from integrations import gemini, tavily  # noqa: E402
from models import Signal  # noqa: E402
from pipeline.research import extract_json, format_results  # noqa: E402
from pipeline.scoring import SIGNAL_KINDS, signal_kind  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "data" / "signal_proposals.json"

QUERIES = [
    "{c} AI chatbot voice bot customer service automation collections 2026",
    "{c} hiring conversational AI OR new lending insurance product launch OR partnership 2026",
]

PROMPT = """You find BUYING SIGNALS for RevRag, which sells AI relationship-manager agents
(voice, chat, WhatsApp) to Indian BFSI apps for onboarding, sales, service and collections.
Company: {c}. Today is Dec 2026.

Use ONLY the search results below. A buying signal shows a NEED for AI agents that talk to
customers. Kinds, strongest first: {kinds}.
- builds_own_ai = the company sells AI agents to others (a competitor, not a buyer).
- leader_change = a hire or exit with no stated mandate (weak: include only if nothing else).
- The signal must be about {c} itself, not a peer or the industry.

Rules: never invent. summary = one sentence stating only what the source says. quote = under
20 words copied EXACTLY, character for character, from that result's text. date = "Mon YYYY" as
the source gives it (empty if none). Up to 4 signals, strongest first. If none, return [].

Reply with ONE JSON object: {{"signals": [{{"summary": "", "date": "", "source_url": "",
"kind": "", "quote": ""}}]}}

Search results:

{results}"""


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[‘’“”\"'`]", "", text)).strip().lower()


def date_on_page(date: str, page: dict) -> bool:
    """The month and year (or just the year, for "YYYY") must appear in the page or its publish date."""
    from pipeline.scoring import signal_month
    ym = signal_month(date)
    pub = page.get("published_date", "") or ""
    text = (page.get("title", "") + " " + page.get("content", "")).lower()
    if ym is None:
        return bool(re.search(r"20\d\d", date)) and date[-4:] in text + pub
    y, m = ym
    names = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
    if pub.startswith(f"{y}-{m:02d}"):
        return True
    return bool(re.search(rf"\b{names[m - 1]}\w*[ ,.\d]*{y}\b", text))


def closest_sentence(quote: str, page: str) -> str:
    """The page sentence holding at least 80% of the quote's words (min 4 words), trimmed to 25
    words. Empty if none: then the signal is dropped."""
    def stems(text):
        return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9]+", text.lower())}
    words = stems(quote)
    if len(words) < 4:
        return ""
    best, best_share = "", 0.0
    for sent in re.split(r"(?<=[.!?])\s+|\n+|\[\.\.\.\]", page):
        share = len(words & stems(sent)) / len(words)
        if share > best_share:
            best, best_share = sent.strip(), share
    return " ".join(best.split()[:25]) if best_share >= 0.8 else ""


def research(company: str) -> dict:
    results, seen = [], set()
    for q in QUERIES:
        for r in tavily.search(q.format(c=company)):
            if r["url"] not in seen:
                seen.add(r["url"])
                results.append(r)
    by_url = {r["url"]: r for r in results}
    text = gemini.generate(PROMPT.format(c=company, kinds=", ".join(SIGNAL_KINDS),
                                         results=format_results(results)))
    raw = extract_json(text).get("signals", [])
    kept, dropped = [], []
    for s in raw:
        url, quote = s.get("source_url", ""), s.get("quote", "")
        page = by_url.get(url)
        if not page:
            dropped.append(f"URL not in search results: {url}")
            continue
        page_text = page.get("title", "") + ". " + page.get("content", "")
        if not quote or norm(quote) not in norm(page_text):
            real = closest_sentence(quote, page_text)
            if not real:
                dropped.append(f"quote not found on the page: {quote[:80]!r}")
                continue
            quote = real                     # the page's own words, never the model's paraphrase
        date = s.get("date", "")
        if date and not date_on_page(date, page):
            dropped.append(f"date {date!r} not on the page; kept the signal without a date")
            date = ""
        sig = Signal(summary=s.get("summary", ""), date=date, source_url=url,
                     kind=s.get("kind", "") if s.get("kind") in SIGNAL_KINDS else "", quote=quote)
        kept.append(sig.model_dump() | {"scored_as": signal_kind(sig)})
    return {"searched": len(results), "kept": kept, "dropped": dropped}


if __name__ == "__main__":
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    for company in sys.argv[1:]:
        try:
            out[company] = research(company)
        except Exception as e:  # one failure should not stop the batch
            out[company] = {"error": f"{type(e).__name__}: {e}"}
        r = out[company]
        print(f"{company}: {len(r.get('kept', []))} kept, {len(r.get('dropped', []))} dropped"
              + (f" ERROR {r['error']}" if "error" in r else ""))
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"Tavily used {tavily.used_this_month()}, Gemini used {gemini.used_this_month()}")
