"""
Step 6: the 100-point fit score, for companies that PASS only.

  Scale              >=50M = 30; 20-50M = 24; 10-20M = 18; 5-10M = 12; below 5M = 6*
  Scale confidence   High 10; Medium 6; Low 2
  DAU/MAU            >=40% = 10; 20-40% = 6; <20% = 3; unknown = 0
  Buying signal      By type, then age (see SIGNAL_KINDS):
                       Strong  (AI for customers, collections automation, service pressure,
                                hiring for AI/CX, cost-to-serve goal, AI/CX vendor partnership) 25
                       Medium  (growth target / relaunch / IPO / fundraise, new product line,
                                new leader WITH a stated mandate) 15
                       Weak    (leadership change alone, own competing AI, other news)        5
                     6-12 months old: x0.6. Older, or no month: 5. None: 0.
                     +5 (max 25) when a second Strong/Medium signal of another type, from the
                     last 12 months, backs it up.
  ICP fit            Lender/insurer 15; bank 12; broker/wealth 10; payments-only 6
  Contact            Named leader in a relevant role 10; only CEO/CTO 5; none 0
  Adjustment         Incumbent voice-AI vendor -10

  * The brief's bands start at 5M. "Below 5M = 6" only matters when the bar is lowered.

Each factor keeps the evidence behind it, so the UI can show the breakdown.
"""
import re
from datetime import date
from typing import Optional

from pydantic import BaseModel, Field

from models import Signal
from pipeline.scale import ScaleResult, fmt_users

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}

# Buying-signal types. Points depend on what the signal says about NEED for AI agents that talk
# to customers, not on whether it is news. "why" is shown on the card; it is an inference, so it
# starts with "Likely".
SIGNAL_KINDS = {
    "ai_for_customers": ("Strong", 25, "AI assistant, chatbot or voice bot for customers",
                         "Likely already buying conversational AI for customers, so AI agents that "
                         "sell, service or collect in the app are an easy next step."),
    "collections_automation": ("Strong", 25, "Collections or call-centre automation",
                               "Likely a direct use case: collections and call-centre calls are what "
                               "voice and chat agents take over first."),
    "service_pressure": ("Strong", 25, "Regulator or public pressure on customer service",
                         "Likely needs to answer more customers, faster, without adding headcount."),
    "hiring_ai_cx": ("Strong", 25, "Hiring for conversational AI, CX automation or collections",
                     "Likely building this capability now: budget is set and the team is forming."),
    "cost_to_serve": ("Strong", 25, "Stated goal to cut service cost or automate support",
                      "Likely measured on cost per customer, which AI agents lower directly."),
    "ai_vendor_partnership": ("Strong", 25, "Partnership with an AI or CX vendor",
                              "Likely has budget and intent for AI in customer conversations; check "
                              "whether the vendor competes with RevRag."),
    "new_product_line": ("Medium", 15, "New product line (lending, insurance, wealth, cards)",
                         "Likely new customers to onboard and explain products to: a fit for "
                         "AI agents that sell and service."),
    "growth_target": ("Medium", 15, "Growth target, app relaunch, IPO or fundraise",
                      "Likely more customers to onboard and engage than human teams can cover."),
    "leader_with_mandate": ("Medium", 15, "New leader with a stated digital or AI mandate",
                            "Likely reviewing tools and vendors in their first year in the role."),
    "builds_own_ai": ("Weak", 5, "Builds and sells its own AI agents",
                      "More a partner or competitor than a buyer."),
    "leader_change": ("Weak", 5, "Leadership change with no stated mandate",
                      "A hire or exit alone says nothing about need: worth watching, not acting on."),
    "other": ("Weak", 5, "Other news", "No clear link to a need for AI agents."),
}
STRONG_EVIDENCE = re.compile(r"\b(ai|bots?|chatbots?|voice|assistant|agents?|agentic|genai|"
                             r"collections?|recovery|call[- ]?cent(?:re|er)|penalty|penalised|"
                             r"penalized|complaints?|grievances?|automat\w*|conversational|"
                             r"cost[- ]to[- ]serve|machine learning|llm)\b", re.I)
PEOPLE = re.compile(r"\b(appoint\w*|hired?|joins?|named|cto|cio|cdo|head of|chief|leadership|"
                    r"left|relieved|resign\w*|stepped down|exit\w*|takes)\b", re.I)
MANDATE = re.compile(r"\b(to (bring|lead|drive|build|scale)|mandate|charged with|tasked|"
                     r"chief ai officer|head of (ai|artificial intelligence|customer experience|cx|"
                     r"collections))\b", re.I)   # a title that names the area states the mandate

# A departure on its own is not "a new digital leader".
DEPARTURE_WORDS = ["left", "relieved", "resigned", "stepped down", "exit"]
ARRIVAL_WORDS = ["new", "appointed", "hired", "takes"]

ICP_POINTS = {"NBFC/lender": 15, "Insurer": 15, "Bank": 12, "SFB": 12, "Broker/wealth": 10, "Payments": 6}
CONF_POINTS = {"High": 10, "Medium": 6, "Low": 2}


class Factor(BaseModel):
    name: str
    points: int
    max_points: int
    evidence: str


class Score(BaseModel):
    total: int
    factors: list[Factor] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Signals
# ---------------------------------------------------------------------------
def signal_month(text: str) -> Optional[tuple[int, int]]:
    """'15 Dec 2025' -> (2025, 12); 'Oct–Nov 2026' -> (2026, 11); '2026-07-18' -> (2026, 7).
    Year-only -> None."""
    iso = re.search(r"(20\d\d)-(\d{1,2})(?:-\d{1,2})?", text)
    if iso and 1 <= int(iso.group(2)) <= 12:
        return int(iso.group(1)), int(iso.group(2))
    years = re.findall(r"20\d\d", text)
    months = [MONTHS[m] for m in re.findall(r"[A-Za-z]{3}", text.lower()) if m in MONTHS]
    if not years or not months:
        return None
    return int(years[-1]), months[-1]


def months_ago(text: str, today: date) -> Optional[int]:
    ym = signal_month(text)
    if ym is None:
        return None
    return (today.year - ym[0]) * 12 + (today.month - ym[1])


def is_departure_only(signal: Signal) -> bool:
    text = signal.summary.lower()
    words = re.findall(r"[a-z0-9.]+", text)
    return any(w in text for w in DEPARTURE_WORDS) and not any(w in words for w in ARRIVAL_WORDS)


def classify(signal: Signal) -> str:
    """Rule-based type, used when the research model gave no valid type (and for old caches)."""
    t = f"{signal.summary} {signal.quote}"
    low = t.lower()
    if re.search(r"\b(for banks|for insurers|for (other )?(lenders|businesses|enterprises)|sells?|"
                 r"platform for)\b", low) and STRONG_EVIDENCE.search(t):
        return "builds_own_ai"
    if PEOPLE.search(t) and not re.search(r"\b(launch\w*|rolls? out|deploy\w*)\b", low):
        if is_departure_only(signal):
            return "leader_change"
        return "leader_with_mandate" if MANDATE.search(t) and STRONG_EVIDENCE.search(t) else "leader_change"
    if re.search(r"\b(hiring|hires for|job (post|opening)s?|recruit\w*|openings?)\b", low) \
            and STRONG_EVIDENCE.search(t):
        return "hiring_ai_cx"
    if re.search(r"\b(partner\w*|ties up|tie-up|alliance|collaborat\w*)\b", low) and STRONG_EVIDENCE.search(t):
        return "ai_vendor_partnership"
    if re.search(r"\b(cost[- ]to[- ]serve|cost of service|cut (support|service) costs?|"
                 r"reduce (support|service|operating) costs?|cost (savings|efficien\w*))\b", low):
        return "cost_to_serve"
    if re.search(r"\b(collections?|recovery|call[- ]?cent(?:re|er))\b", low):
        return "collections_automation"
    if re.search(r"\b(penalt\w*|penalised|penalized|complaints?|grievances?|ombudsman)\b", low):
        return "service_pressure"
    if STRONG_EVIDENCE.search(t):
        return "ai_for_customers"
    if re.search(r"\b(enters?|forays?|launch\w*|rolls? out|introduc\w*)\b.*\b(lending|loans?|"
                 r"credit|insurance|wealth|mutual funds?|cards?|stockbroking|bnpl)\b", low):
        return "new_product_line"
    if re.search(r"\b(target|relaunch\w*|launched|rewrite|revamp\w*|2\.0|crore users|ipo|drhp|"
                 r"raises?|raised|funding|fundraise|listing)\b", low):
        return "growth_target"
    return "other"


def signal_kind(signal: Signal) -> str:
    """The research model's type, if valid. A Strong type must be backed by the words of the
    summary or quote; otherwise the rule-based type wins (no talking a weak signal up)."""
    kind = signal.kind if signal.kind in SIGNAL_KINDS else ""
    if not kind:
        return classify(signal)
    if SIGNAL_KINDS[kind][0] == "Strong" and not STRONG_EVIDENCE.search(f"{signal.summary} {signal.quote}"):
        return classify(signal)
    if kind == "leader_with_mandate" and not MANDATE.search(f"{signal.summary} {signal.quote}"):
        return "leader_change"
    return kind


def signal_strength(signal: Signal) -> tuple[str, str, str]:
    """(tier, type label, why it matters)."""
    tier, _, label, why = SIGNAL_KINDS[signal_kind(signal)]
    return tier, label, why


def _base_points(signal: Signal, today: date) -> int:
    tier, pts, _, _ = SIGNAL_KINDS[signal_kind(signal)]
    age = months_ago(signal.date, today)
    if tier == "Weak" or age is None or age > 12:
        return 5
    return pts if age <= 6 else round(pts * 0.6)


def signal_points(signal: Optional[Signal], today: date,
                  others: Optional[list[Signal]] = None) -> tuple[int, str]:
    if signal is None:
        return 0, "No public buying signal found."
    tier, label, _ = signal_strength(signal)
    age = months_ago(signal.date, today)
    when = ("no month given" if age is None else "this month" if age == 0
            else "1 month ago" if age == 1 else f"{age} months ago")
    pts = _base_points(signal, today)
    text = f"{tier}: {label}, {when}"
    if tier != "Weak" and age is not None and age > 12:
        text += " (older than 12 months)"
    backers = [o for o in (others or []) if o is not signal
               and signal_kind(o) != signal_kind(signal)
               and SIGNAL_KINDS[signal_kind(o)][0] != "Weak"
               and (months_ago(o.date, today) is not None and months_ago(o.date, today) <= 12)]
    if backers and tier != "Weak" and pts < 25:
        pts = min(25, pts + 5)
        lab = signal_strength(backers[0])[1]
        text += f"; +5, backed by: {lab[0].lower()}{lab[1:]}"
    return pts, text


def best_signal(signals: list[Signal], today: date) -> Optional[Signal]:
    """Highest-scoring signal; ties go to the stronger type, then the most recent."""
    if not signals:
        return None
    rank = {"Strong": 2, "Medium": 1, "Weak": 0}

    def key(s):
        age = months_ago(s.date, today)
        return _base_points(s, today), rank[signal_strength(s)[0]], -(age if age is not None else 999)
    return max(signals, key=key)


# ---------------------------------------------------------------------------
# Factors
# ---------------------------------------------------------------------------
def scale_points(value: float) -> int:
    if value >= 50_000_000:
        return 30
    if value >= 20_000_000:
        return 24
    if value >= 10_000_000:
        return 18
    if value >= 5_000_000:
        return 12
    return 6


def dau_mau_points(ratio: Optional[float]) -> int:
    if ratio is None:
        return 0
    if ratio >= 0.40:
        return 10
    if ratio >= 0.20:
        return 6
    return 3


def score_account(result: ScaleResult, contact_pts: int, contact_text: str,
                  signal: Optional[Signal], incumbent_penalty: int, incumbent_vendor: str,
                  today: Optional[date] = None, all_signals: Optional[list[Signal]] = None) -> Score:
    today = today or date.today()
    factors = []

    # Scale: the figure that passed the gate (or the floor estimate for installs-only).
    if result.floor_estimate is not None and result.status == "PASS":
        value = result.floor_estimate
        text = f"Floor estimate {fmt_users(value)} (installs x 10%, our heuristic)"
    elif result.basis is not None and result.basis.value is not None:
        b = result.basis
        value = b.value
        text = f"{fmt_users(b.value, b.value_qualifier)} {b.metric_name} ({b.date})"
    else:                                   # passed on category rank with no public user figure
        value = None
        text = f"No public user figure; passed on rank: {result.reason}"
    factors.append(Factor(name="Scale", points=scale_points(value) if value is not None else 0,
                          max_points=30, evidence=text))

    conf = result.basis_confidence or "Low"
    factors.append(Factor(name="Scale confidence", points=CONF_POINTS[conf], max_points=10,
                          evidence=f"{conf} confidence"))

    factors.append(Factor(name="DAU/MAU stickiness", points=dau_mau_points(result.dau_mau),
                          max_points=10, evidence=result.dau_mau_note))

    pts, text = signal_points(signal, today, all_signals)
    factors.append(Factor(name="Buying signal", points=pts, max_points=25, evidence=text))

    factors.append(Factor(name="ICP fit", points=ICP_POINTS.get(result.segment, 0), max_points=15,
                          evidence=result.segment))

    factors.append(Factor(name="Contact", points=contact_pts, max_points=10, evidence=contact_text))

    if incumbent_penalty:
        factors.append(Factor(name="Adjustment", points=incumbent_penalty, max_points=0,
                              evidence=f"Incumbent voice-AI vendor: {incumbent_vendor}"))

    return Score(total=sum(f.points for f in factors), factors=factors)
