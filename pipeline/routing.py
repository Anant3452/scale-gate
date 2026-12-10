"""
Step 5: routing checks, run only for companies that PASS the scale gate.

  Existing RevRag customer       -> "Expansion"
  Sells competing AI agents      -> "Partner/Competitor"
  Everyone else                  -> "New logo"
  Known incumbent voice-AI vendor -> -10 points later in scoring

The lists live in config.py so they are easy to edit.
"""
from typing import Optional

from pydantic import BaseModel

from config import COMPETITORS, EXISTING_CUSTOMERS, INCUMBENT_PENALTY, INCUMBENT_VENDORS
from models import Account

NEW_LOGO = "New logo"
EXPANSION = "Expansion"
PARTNER = "Partner/Competitor"


class Routing(BaseModel):
    route: str
    reason: str
    incumbent_vendor: str = ""
    incumbent_source: str = ""
    incumbent_penalty: int = 0


def _match(name: str, names) -> Optional[str]:
    """Case-insensitive match of a company name against a list of names."""
    key = name.strip().lower()
    for n in names:
        if n.strip().lower() == key:
            return n
    return None


def route_account(account: Account) -> Routing:
    if _match(account.company, EXISTING_CUSTOMERS):
        route, reason = EXPANSION, "Existing RevRag customer: grow the account, not a cold first touch."
    elif (hit := _match(account.company, COMPETITORS)):
        route, reason = PARTNER, f"Sells competing AI agents: {COMPETITORS[hit]}."
    else:
        route, reason = NEW_LOGO, "Not a customer or competitor."

    vendor = account.incumbent_vendor
    hit = _match(account.company, INCUMBENT_VENDORS)
    if not vendor and hit:
        vendor = INCUMBENT_VENDORS[hit]
    return Routing(
        route=route, reason=reason,
        incumbent_vendor=vendor, incumbent_source=account.incumbent_source,
        incumbent_penalty=INCUMBENT_PENALTY if vendor else 0,
    )
