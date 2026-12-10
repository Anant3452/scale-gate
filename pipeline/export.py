"""
CRM-ready export (CSV and XLSX). One row per company checked: passes first
(ranked by score), then rejections with their reason. Drafts are exported as
text only, marked "not sent". Nothing here sends anything.
"""
from io import BytesIO
from typing import Optional

import pandas as pd

from config import NO_CONTACT, NO_DATA
from pipeline.scoring import signal_strength
from pipeline.outreach import REVIEW_STATUSES
from pipeline.scale import PROXY_RANK, ScaleResult, fmt_users
from pipeline.shortlist import Qualified

CRM_COLUMNS = [
    "Company", "Segment", "App", "Play install band", "Scale metric name", "Scale value", "DAU",
    "DAU/MAU", "Proxy type", "Source URL", "Figure date", "Confidence", "Category rank", "Verdict",
    "Rejection reason", "Contact name", "Contact title", "Contact source", "Contact email", "Email source", "Buying signal",
    "Signal date", "Signal source", "Signal strength", "Why the signal matters (likely)", "Fit score", "Route", "Draft outreach (not sent)",
    "Review status",
]


def _scale_cells(r: ScaleResult) -> dict:
    b = r.basis
    if r.status == "PASS" and r.floor_estimate is not None:
        metric = f"{b.metric_name} (floor = installs x 10%, our heuristic)" if b else "Install floor"
        value = fmt_users(r.floor_estimate)
    else:
        metric = b.metric_name if b else NO_DATA
        value = fmt_users(b.value, b.value_qualifier) if b else NO_DATA
    daus = [e for e in r.evidence if e.metric_kind == "dau"]
    return {
        "Company": r.company, "Segment": r.segment, "App": r.app_name,
        "Play install band": r.play_install_band or NO_DATA,
        "Scale metric name": metric, "Scale value": value,
        "DAU": f"{fmt_users(daus[0].value)} ({daus[0].date})" if daus else NO_DATA,
        "DAU/MAU": r.dau_mau_note,
        "Proxy type": PROXY_RANK[b.source_type][1] if b else
                      (PROXY_RANK["install_band"][1] if r.play_install_band else ""),
        "Source URL": (b.source_url if b else r.play_band_source) or "",
        "Figure date": b.date if b else r.play_band_date,
        "Confidence": r.basis_confidence or "",
        "Category rank": f"#{r.rank} in {r.rank_chart}" if r.rank else "",
        "Verdict": r.status,
        "Rejection reason": "" if r.status == "PASS" else r.reason,
    }


def email_cells(found: Optional[dict]) -> tuple[str, str]:
    """Only what Hunter returned. No email means an empty cell, never a guessed address."""
    if not found or not found.get("email"):
        return "", ("Hunter: no email found" if found else "")
    how = "found on a public page" if found.get("provenance") == "found" else "inferred from email pattern"
    return found["email"], (f"Hunter ({found.get('checked', '')}): score {found.get('score')}, "
                            f"{how}, verification {found.get('verification')}")


def build_crm_table(results: list[ScaleResult], shortlist: list[Qualified],
                    drafts: Optional[dict] = None, statuses: Optional[dict] = None,
                    emails: Optional[dict] = None) -> pd.DataFrame:
    """drafts / statuses: edited text and review status per company, from the UI.
    emails: Hunter results per company (only for contacts someone looked up)."""
    drafts, statuses, emails = drafts or {}, statuses or {}, emails or {}
    rows = []
    for q in shortlist:
        row = _scale_cells(q.result)
        c, s = q.contact.contact, q.signal
        draft = drafts.get(q.result.company, q.draft)
        row.update({
            "Contact name": c.name if c else NO_CONTACT,
            "Contact title": c.title if c else "",
            "Contact source": c.source_url if c else "",
            "Contact email": email_cells(emails.get(q.result.company) if c else None)[0],
            "Email source": email_cells(emails.get(q.result.company) if c else None)[1],
            "Buying signal": s.summary if s else "No public buying signal found",
            "Signal date": s.date if s else "",
            "Signal source": s.source_url if s else "",
            "Signal strength": " · ".join(signal_strength(s)[:2]) if s else "",
            "Why the signal matters (likely)": signal_strength(s)[2] if s else "",
            "Fit score": q.score.total,
            "Route": q.routing.route,
            "Draft outreach (not sent)": draft,
            "Review status": statuses.get(q.result.company, REVIEW_STATUSES[0]) if draft else "",
        })
        rows.append(row)
    for r in results:
        if r.status != "PASS":
            rows.append({c: "" for c in CRM_COLUMNS} | _scale_cells(r))   # blanks, not NaN: keeps scores whole
    # Category rank is only filled when the Top-N bar is used (not shown in the UI): drop it if empty.
    columns = [c for c in CRM_COLUMNS
               if c != "Category rank" or any(row.get("Category rank") for row in rows)]
    return pd.DataFrame(rows, columns=columns).astype(object).fillna("")


def to_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")  # utf-8-sig so Excel shows ₹/– correctly


def to_xlsx(df: pd.DataFrame) -> bytes:
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xl:
        df.to_excel(xl, index=False, sheet_name="Scale Gate")
        ws = xl.sheets["Scale Gate"]
        for col in ws.columns:
            width = min(60, max(12, max(len(str(c.value or "")) for c in col) + 2))
            ws.column_dimensions[col[0].column_letter].width = width
        ws.freeze_panes = "B2"
    return buf.getvalue()
