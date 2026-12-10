"""
Puts the pipeline together for companies that PASS:
routing -> contact -> best signal -> score -> draft (New logo only).
The final list is re-ranked by score, so scale alone does not decide the order.
"""
from datetime import date
from typing import Optional

from pydantic import BaseModel

from config import EXISTING_CUSTOMERS
from models import Account, Signal, clean_account
from pipeline.contacts import ContactView, build_contact_view, priority_list
from pipeline.outreach import draft_message, pick_anchor
from pipeline.routing import NEW_LOGO, Routing, route_account
from pipeline.scale import ScaleResult
from pipeline.scoring import Score, best_signal, score_account


class Qualified(BaseModel):
    result: ScaleResult
    routing: Routing
    contact: ContactView
    signal: Optional[Signal] = None
    score: Score
    draft_to: str = ""
    draft: str = ""      # empty unless route is New logo


def build_shortlist(results: list[ScaleResult], accounts: list[Account],
                    today: Optional[date] = None) -> list[Qualified]:
    today = today or date.today()
    by_name = {a.company: a for a in accounts}
    out = []
    for r in results:
        if r.status != "PASS":
            continue
        account, _ = clean_account(by_name[r.company])
        routing = route_account(account)
        cv = build_contact_view(account, EXISTING_CUSTOMERS)
        signal = best_signal(account.signals, today)
        cv.best_signal = signal
        contact_text = (f"{cv.contact.name}, {cv.contact.title}" if cv.contact
                        else "No public contact found")
        score = score_account(r, cv.contact_points, contact_text, signal,
                              routing.incumbent_penalty, routing.incumbent_vendor, today,
                              account.signals)
        q = Qualified(result=r, routing=routing, contact=cv, signal=signal, score=score)
        if routing.route == NEW_LOGO:
            priorities = priority_list(cv.contact, account.signals)
            anchor_date, anchor_text = pick_anchor(account.signals, r.evidence)
            q.draft_to, q.draft = draft_message(account.company, account.segment, cv.contact,
                                                anchor_date, anchor_text,
                                                priorities[0] if priorities else "")
        out.append(q)
    return sorted(out, key=lambda q: q.score.total, reverse=True)
