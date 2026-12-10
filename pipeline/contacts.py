"""
Contacts and buying signals for companies that pass.

Rules:
  - Never invent a name or title. Only sourced contacts survive validation.
  - If none is found, say "No public contact found" and suggest how to find one.
  - Priorities are inferred from role and public activity, and always labelled "likely".
"""
import re
from typing import Optional

from pydantic import BaseModel, Field

from config import NO_CONTACT
from models import Account, Contact, Signal, clean_account

# Words in a title that make someone a relevant buyer for AI relationship-manager agents.
RELEVANT_ROLE_WORDS = [
    "digital", "payment", "product", "customer", "experience", "cx", "collection",
    "growth", "marketing", "channel", "onboarding", "retention", "service",
    "operating officer", "coo", "lending", "distribution", "sales",
]
TOP_ONLY_WORDS = ["ceo", "chief executive", "cto", "chief technology"]

# Role word -> what that person likely cares about (shown as "likely", never as fact).
LIKELY_PRIORITIES = {
    "digital": "digital adoption and app engagement",
    "payment": "payments activation and repeat usage",
    "channel": "shifting service to self-serve digital channels",
    "product": "product engagement and conversion",
    "technology": "reliable, secure AI in core systems",
    "cto": "reliable, secure AI in core systems",
    "customer": "service cost and customer satisfaction",
    "collection": "collections efficiency",
    "growth": "conversion and cross-sell",
    "coo": "operating cost and scale of customer operations",
    "operating officer": "operating cost and scale of customer operations",
}


def _has(title: str, word: str) -> bool:
    return re.search(rf"\b{re.escape(word)}", title.lower()) is not None


def contact_points(contact: Optional[Contact]) -> int:
    """10 = named leader in a relevant role; 5 = only CEO/CTO; 0 = none."""
    if contact is None:
        return 0
    if any(_has(contact.title, w) for w in RELEVANT_ROLE_WORDS):
        return 10
    if any(_has(contact.title, w) for w in TOP_ONLY_WORDS):
        return 5
    return 5  # a named, sourced senior person outside the target roles


def pick_contact(account: Account) -> Optional[Contact]:
    """The sourced contact with the most relevant role, or None."""
    if not account.contacts:
        return None
    return max(account.contacts, key=contact_points)


def priority_list(contact: Optional[Contact], signals: list[Signal]) -> list[str]:
    """What this person likely cares about, inferred from role and public activity."""
    if contact is None:
        return []
    found = []
    for word, priority in LIKELY_PRIORITIES.items():
        if _has(contact.title, word) and priority not in found:
            found.append(priority)
    if any("ai" in s.summary.lower().split() for s in signals):
        found.append("scaling AI-led customer conversations")
    return found


def likely_priorities(contact: Optional[Contact], signals: list[Signal]) -> str:
    found = priority_list(contact, signals)
    if not found:
        return ""
    return "Likely, based on role and public activity: " + "; ".join(found[:3]) + "."


def contact_not_found_advice(account: Account, existing_customers: list[str]) -> list[str]:
    """Practical next steps when no public contact exists. Names nobody."""
    own_group = account.company.split()[0].lower()   # "Bajaj Finance" -> also skips "Bajaj Finserv"
    if any(c.lower() == account.company.lower() for c in existing_customers):
        first = (f"{account.company} is already a RevRag customer: ask RevRag's account owner "
                 f"for an intro to the leader of the next use case.")
    else:
        peers = ", ".join([c for c in existing_customers if not c.lower().startswith(own_group)][:3])
        first = (f"Ask an existing RevRag customer (e.g. {peers}) for a warm referral to "
                 f"{account.company}'s digital team.")
    return [
        first,
        f"Check {account.company}'s leadership / management team page and latest annual report.",
        f"Search LinkedIn for current titles such as 'Head of Digital', 'Chief Digital Officer' "
        f"or 'Head of Customer Experience' at {account.company}.",
        "Until a name is verified, address outreach to the role, not a person.",
    ]


class ContactView(BaseModel):
    contact: Optional[Contact] = None
    contact_points: int = 0
    display_name: str = NO_CONTACT
    likely_priorities: str = ""
    advice: list[str] = Field(default_factory=list)
    best_signal: Optional[Signal] = None


def build_contact_view(account: Account, existing_customers: list[str]) -> ContactView:
    account, _ = clean_account(account)  # unsourced contacts and signals never get through
    contact = pick_contact(account)
    signal = account.signals[0] if account.signals else None
    if contact is None:
        return ContactView(advice=contact_not_found_advice(account, existing_customers),
                           best_signal=signal)
    return ContactView(
        contact=contact, contact_points=contact_points(contact), display_name=contact.name,
        likely_priorities=likely_priorities(contact, account.signals), best_signal=signal,
    )
