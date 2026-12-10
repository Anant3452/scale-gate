"""
Step 6: first-touch outreach DRAFTS for "New logo" passes.

Hard rules:
  - Nothing is ever sent. There is no send button and no email/LinkedIn integration.
  - Every draft starts with status "Pending human review".
  - At most 90 words, anchored on the company's own dated signal, one ask (a 20-minute call).
  - Pain points are always "likely"; we never claim the company has a problem.
"""
import re
from typing import Optional

from models import Contact, ScaleEvidence, Signal
from pipeline.scale import fmt_users
from pipeline.scoring import is_departure_only, signal_kind, signal_month, signal_strength

DRAFT_BANNER = "DRAFT — not sent. Requires human review."
REVIEW_STATUSES = ["Pending human review", "Approved", "Rejected"]
MAX_WORDS = 90

# Fallback likely priority by segment when the contact's role gives none.
SEGMENT_PRIORITY = {
    "Bank": "moving more service and sales conversations into the app",
    "SFB": "moving more service and sales conversations into the app",
    "NBFC/lender": "faster onboarding and collections at scale",
    "Insurer": "renewals and claims conversations at scale",
    "Broker/wealth": "activating and retaining investors in-app",
    "Payments": "turning payment users into credit and wealth customers",
}

# Fallback role to address when no named contact exists.
SEGMENT_ROLE = {
    "Bank": "Head of Digital Banking",
    "SFB": "Head of Digital Banking",
    "NBFC/lender": "Head of Digital Lending",
    "Insurer": "Head of Customer Experience",
    "Broker/wealth": "Head of Product",
    "Payments": "Head of Product",
}


def word_count(text: str) -> int:
    return len(text.split())


PEOPLE_WORDS = ["leadership", "left", "relieved", "appointed", "hired", "cto", "takes expanded"]


def pick_anchor(signals: list[Signal], evidence: list[ScaleEvidence]) -> tuple[str, str]:
    """
    The dated fact a draft opens with, as (date, text).
    Prefer a company initiative (most recent first). People moves are a weaker opener
    (and departures are never used). Fall back to the company's own dated scale figure.
    """
    rank = {"Strong": 3, "Medium": 2}
    usable = [s for s in signals if not is_departure_only(s) and signal_kind(s) != "builds_own_ai"]
    initiatives = [s for s in usable if not any(w in s.summary.lower() for w in PEOPLE_WORDS)]
    arrivals = [s for s in usable if s not in initiatives]
    for group in (initiatives, arrivals):
        if group:
            s = max(group, key=lambda x: (rank.get(signal_strength(x)[0], 1),
                                          signal_month(x.date) or (0, 0)))
            return s.date, s.summary
    figures = [e for e in evidence if e.value is not None]
    if figures:
        e = figures[0]
        return e.date, f"{fmt_users(e.value, e.value_qualifier)} {e.metric_name}"
    return "", ""


def draft_message(company: str, segment: str, contact: Optional[Contact],
                  anchor_date: str, anchor_text: str, likely_priority: str = "") -> tuple[str, str]:
    """Returns (addressed_to, draft_text). Template-based; no facts are invented."""
    if contact:
        to = f"{contact.name}, {contact.title}"
        greeting = f"Hi {contact.name.split()[0]},"
    else:
        role = SEGMENT_ROLE.get(segment, "Head of Digital")
        to = f"{role} at {company} (name not found; verify before use)"
        greeting = "Hello,"

    if anchor_text:
        summary = anchor_text.rstrip(".")
        if word_count(summary) > 20:
            summary = " ".join(summary.split()[:20]) + "…"
        else:
            summary += "."
        hook = f"I noticed this update from {company} ({anchor_date}): {summary}"
    else:
        hook = f"I have been following {company}'s digital growth."

    priority = likely_priority or SEGMENT_PRIORITY.get(segment, "scaling customer conversations")
    body = _body(greeting, hook, priority)
    if word_count(body) > MAX_WORDS:  # keep the dated anchor, drop the detail
        hook = f"I noticed {company}'s recent update ({anchor_date or 'this year'})."
        body = _body(greeting, hook, priority)
    return to, body


def _body(greeting: str, hook: str, priority: str) -> str:
    return (
        f"{greeting}\n\n{hook} At your scale, a likely priority is {priority}, "
        f"without adding headcount.\n\n"
        f"RevRag puts AI relationship-manager agents inside BFSI apps (in-app, voice and WhatsApp) "
        f"for onboarding, sales, support and collections.\n\n"
        f"Would a 20-minute call in the next two weeks be useful to see if it fits?\n\n"
        f"[Your name], RevRag"
    )


# ---------------------------------------------------------------------------
# Optional: polish a draft with Claude (only when an API key exists).
# The facts must not change, so Python checks the result and falls back to the
# original if any check fails.
# ---------------------------------------------------------------------------
POLISH_PROMPT = """Improve the wording of this sales email draft. Rules:
- Keep every fact, number, date, name and company exactly as written. Add no new facts or claims.
- Keep the word "likely" wherever a pain point or priority is mentioned. Never state a problem as fact.
- Keep exactly one ask: a 20-minute call.
- Plain and specific, no hype, at most 90 words. Keep the greeting and the "[Your name], RevRag" sign-off.
Reply with the improved draft only.

DRAFT:
"""


def _facts(text: str) -> set[str]:
    """Numbers, years and capitalised words: things a polish must not add."""
    return set(re.findall(r"\d[\d.,]*\+?|[A-Z][A-Za-z0-9&.\-]+", text))


# Ordinary words that start a sentence or sign-off: capitalised, but never a new fact.
COMMON_WORDS = set("""I We Would Happy Best Thanks Thank Regards Hi Hello Hey Dear At If It The
Your You Our My This That These Those As With Given Since Many Most Could Can Are Is Do Does
How What When Where Why Let Looking Hope Quick Just Not And But So Here There Cheers Warm Kind
In On For To From Any Some Each Also Perhaps Maybe Open Free Worth Glad Keen Sure""".split())


def check_polish(original: str, polished: str) -> list[str]:
    """Reasons to reject a polished draft (empty list = OK)."""
    problems = []
    added = _facts(polished) - _facts(original) - COMMON_WORDS
    if added:
        problems.append("added new facts or names: " + ", ".join(sorted(added)[:5]))
    if word_count(polished) > MAX_WORDS:
        problems.append(f"too long ({word_count(polished)} words)")
    if "20-minute" not in polished:
        problems.append("lost the 20-minute call ask")
    if "likely" in original.lower() and "likely" not in polished.lower():
        problems.append("dropped the word 'likely'")
    return problems


def _finish(text: str, polished: str, by: str) -> tuple[str, str]:
    problems = check_polish(text, polished)
    if problems:
        return text, f"{by} polish rejected (" + "; ".join(problems) + "); kept the template draft."
    return polished, f"Polished by {by}. Facts checked against the template."


def _polish_gemini(text: str, why: str) -> tuple[str, str]:
    from integrations import IntegrationError, gemini
    if not gemini.available():
        return text, f"{why} kept the template draft."
    try:
        polished = gemini.generate(POLISH_PROMPT + text, timeout=60).strip()
    except IntegrationError as e:
        return text, f"{why} Gemini also failed ({e}); kept the template draft."
    return _finish(text, polished, "Gemini (Claude unavailable)")


def polish_draft(text: str, client=None) -> tuple[str, str]:
    """Returns (draft, note). Tries Claude, then Gemini if Claude has no working key.
    On any problem, returns the original draft and says why."""
    if client is None:
        return _polish_gemini(text, "No Claude key;")
    import anthropic
    from pipeline.research import FALLBACK_BETA, MODEL
    try:
        response = client.beta.messages.create(
            model=MODEL, max_tokens=2000, output_config={"effort": "low"},
            betas=[FALLBACK_BETA], fallbacks="default",
            messages=[{"role": "user", "content": POLISH_PROMPT + text}],
        )
    except anthropic.AuthenticationError:
        return _polish_gemini(text, "Claude key rejected;")
    except anthropic.APIError as e:
        return _polish_gemini(text, f"Claude failed ({type(e).__name__});")
    if response.stop_reason != "end_turn":
        return text, f"Polish stopped early ({response.stop_reason}); kept the template draft."
    polished = "".join(b.text for b in response.content if b.type == "text").strip()
    return _finish(text, polished, "Claude")
