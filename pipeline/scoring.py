"""
Step 6: the 100-point fit score, for companies that PASS only.

  Scale              >=50M = 30; 20-50M = 24; 10-20M = 18; 5-10M = 12; below 5M = 6*
  Scale confidence   High 10; Medium 6; Low 2
  DAU/MAU            >=40% = 10; 20-40% = 6; <20% = 3; unknown = 0
  Buying signal      AI/CX/collections initiative or new digital leader: <=6 months = 25;
                     6-12 months = 15; older or generic = 5; none = 0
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

# Words that make a signal an AI / CX / collections initiative or a new digital leader.
RELEVANT_SIGNAL_WORDS = [
    "ai", "bot", "bots", "assistant", "agentic", "voice", "collection", "collections",
    "customer", "cx", "whatsapp", "digital", "app", "netbanking", "cto", "appointed",
    "hired", "new",
]

# A departure on its own is not "a new digital leader": it scores as generic.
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


def is_relevant_signal(signal: Signal) -> bool:
    if is_departure_only(signal):
        return False
    words = re.findall(r"[a-z0-9.]+", signal.summary.lower())
    return any(w in words for w in RELEVANT_SIGNAL_WORDS)


def signal_points(signal: Optional[Signal], today: date) -> tuple[int, str]:
    if signal is None:
        return 0, "No public buying signal found."
    age = months_ago(signal.date, today)
    label = f"{signal.summary} ({signal.date})"
    if not is_relevant_signal(signal):
        return 5, f"Generic signal: {label}"
    if age is None:
        return 5, f"Signal without a month, treated as older: {label}"
    if age <= 6:
        return 25, f"{label}, {age} months ago"
    if age <= 12:
        return 15, f"{label}, {age} months ago"
    return 5, f"{label}, {age} months ago (older than 12 months)"


def best_signal(signals: list[Signal], today: date) -> Optional[Signal]:
    """Highest-scoring signal; ties go to the most recent."""
    if not signals:
        return None

    def key(s):
        age = months_ago(s.date, today)
        return signal_points(s, today)[0], -(age if age is not None else 999)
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
                  today: Optional[date] = None) -> Score:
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

    pts, text = signal_points(signal, today)
    factors.append(Factor(name="Buying signal", points=pts, max_points=25, evidence=text))

    factors.append(Factor(name="ICP fit", points=ICP_POINTS.get(result.segment, 0), max_points=15,
                          evidence=result.segment))

    factors.append(Factor(name="Contact", points=contact_pts, max_points=10, evidence=contact_text))

    if incumbent_penalty:
        factors.append(Factor(name="Adjustment", points=incumbent_penalty, max_points=0,
                              evidence=f"Incumbent voice-AI vendor: {incumbent_vendor}"))

    return Score(total=sum(f.points for f in factors), factors=factors)
