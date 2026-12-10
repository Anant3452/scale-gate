"""
Data shapes used everywhere in Scale Gate.

Every scale figure keeps the metric name exactly as the source wrote it
("MAU", "Monthly transacting users", "NSE active clients", ...).
`metric_kind` is only used internally for the rules; it is never shown
as a replacement for the source's own wording.
"""
import json
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, Field

Confidence = Literal["High", "Medium", "Low"]
SourceType = Literal["filing", "press", "exchange", "news", "install_band", "modelled", "reviews"]

# What kind of number is it? Used by the rules, never displayed instead of metric_name.
#   mau                 - the source literally says MAU / monthly active users
#   dau                 - daily active users
#   monthly_transacting - monthly transacting users (MTU)
#   active_users        - other "active users" definitions (30-day, 3-month, one channel, subset)
#   active_clients      - exchange "active clients"
#   installs            - cumulative installs (never an active-user number)
#   other               - anything else; not used to pass the bar
MetricKind = Literal[
    "mau", "dau", "monthly_transacting", "active_users", "active_clients", "installs", "other"
]

# Kinds that count as "active users" for the pass/fail rule.
ACTIVE_KINDS = {"mau", "dau", "monthly_transacting", "active_users", "active_clients"}


class ScaleEvidence(BaseModel):
    metric_name: str                    # exactly as the source uses it
    metric_kind: MetricKind = "other"
    value: Optional[float] = None       # number of users
    value_qualifier: str = ""           # ">" (more than), "~" (about) or ""
    unit: str = "users"
    date: str = ""                      # date of the figure, as written by the source
    period: str = ""                    # reporting period; used to match DAU with MAU
    source_url: str = ""
    source_type: SourceType = "news"
    covers_whole_base: bool = True
    confidence: Optional[Confidence] = None
    quote: str = ""                     # under 15 words from the source, if captured
    note: str = ""


class Contact(BaseModel):
    name: str
    title: str
    source_url: str = ""
    date: str = ""
    note: str = "Verify on LinkedIn before use."


class Signal(BaseModel):
    summary: str
    date: str = ""
    source_url: str = ""
    kind: str = ""      # one of pipeline.scoring.SIGNAL_KINDS; empty = classify from the summary
    quote: str = ""     # under 15 words from the source, when the research model gives one


class AppIntel(BaseModel):
    """App-store context (Live mode). Ratings and review counts never pass or fail a company."""
    store: str                          # "Google Play" or "App Store"
    app_id: str = ""
    title: str = ""
    developer: str = ""
    install_band: str = ""              # Play only; a ceiling, never an estimate
    rating: Optional[float] = None
    ratings_count: Optional[int] = None
    reviews_count: Optional[int] = None
    url: str = ""
    checked: str = ""                   # date we read the store page


class Account(BaseModel):
    company: str
    segment: str
    app_name: str = ""
    play_install_band: str = ""         # e.g. "5M+"; a ceiling only, never an estimate
    play_band_date: str = ""
    play_band_source: str = ""
    scale_evidence: list[ScaleEvidence] = Field(default_factory=list)
    contacts: list[Contact] = Field(default_factory=list)
    signals: list[Signal] = Field(default_factory=list)
    incumbent_vendor: str = ""
    incumbent_source: str = ""
    notes: str = ""
    data_origin: str = "seed"           # "seed" or "live"
    app_intel: list[AppIntel] = Field(default_factory=list)
    intel_notes: list[str] = Field(default_factory=list)   # what the outside sources could not find


def clean_account(account: Account) -> tuple[Account, list[str]]:
    """
    Python-side validation (we do not trust any source, including our own seed):
      - drop any evidence, contact or signal without a source URL
      - drop any number without a date
    Returns the cleaned account and a list of what was dropped (for the audit log only;
    dropped items are never shown as data).
    """
    dropped = []
    kept_ev = []
    for ev in account.scale_evidence:
        if not ev.source_url.strip():
            dropped.append(f"{account.company}: evidence '{ev.metric_name}' dropped (no source URL)")
        elif ev.value is not None and not ev.date.strip():
            dropped.append(f"{account.company}: evidence '{ev.metric_name}' dropped (number without a date)")
        else:
            kept_ev.append(ev)

    kept_contacts = []
    for c in account.contacts:
        if c.source_url.strip():
            kept_contacts.append(c)
        else:
            dropped.append(f"{account.company}: contact dropped (no source URL)")

    kept_signals = []
    for s in account.signals:
        if s.source_url.strip():
            kept_signals.append(s)
        else:
            dropped.append(f"{account.company}: signal dropped (no source URL)")

    # Play band without a source is also dropped.
    band, band_src, band_date = account.play_install_band, account.play_band_source, account.play_band_date
    if band and not band_src.strip():
        dropped.append(f"{account.company}: Play install band dropped (no source URL)")
        band, band_src, band_date = "", "", ""

    cleaned = account.model_copy(update={
        "scale_evidence": kept_ev,
        "contacts": kept_contacts,
        "signals": kept_signals,
        "play_install_band": band,
        "play_band_source": band_src,
        "play_band_date": band_date,
    })
    return cleaned, dropped


SEED_PATH = Path(__file__).parent / "data" / "seed_accounts.json"


def load_seed(path: Path = SEED_PATH) -> list[Account]:
    """Load the pre-researched seed accounts from JSON."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Account(**item) for item in raw["accounts"]]
