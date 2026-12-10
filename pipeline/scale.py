"""
Step 2 and 3 of the pipeline: pick the best scale proxy and decide PASS / FAIL.

Rules (in this order):
  1. Any High/Medium active-user figure >= bar           -> PASS
  2. Install ceiling (most installs possible) < bar        -> FAIL: install ceiling below bar
  3. Best active-user figure < bar                         -> FAIL: too small
     (an active-user figure >= bar that is only Low        -> FAIL: only low-confidence evidence)
  4. Only installs known: floor = installs x 10%           -> PASS only if floor >= bar
  5. Nothing found                                         -> FAIL: no public data found

A scale estimate is a filter, not an audited figure.
"""
import re
from datetime import date
from typing import Optional

from pydantic import BaseModel, Field

from config import INSTALL_FLOOR_RATE, NO_DATA
from models import ACTIVE_KINDS, Account, ScaleEvidence, clean_account

CONF_RANK = {"High": 3, "Medium": 2, "Low": 1, None: 0}

# Proxy hierarchy from the brief (rank 1 = best).
PROXY_RANK = {
    "filing": (1, "Company filing / investor deck / annual report"),
    "press": (2, "Company press release"),
    "exchange": (3, "Exchange or regulator data"),
    "news": (4, "Credible news citing a primary source"),
    "install_band": (5, "Google Play install band (ceiling only)"),
    "modelled": (6, "Third-party modelled estimate"),
    "reviews": (7, "Review count / rating velocity"),
}

# Google Play shows install bands such as "5M+". The real count sits between that
# band and the next one, so "5M+" means 5M to just under 10M installs.
PLAY_BANDS = [
    1_000, 5_000, 10_000, 50_000, 100_000, 500_000,
    1_000_000, 5_000_000, 10_000_000, 50_000_000, 100_000_000, 500_000_000,
    1_000_000_000, 5_000_000_000, 10_000_000_000,
]


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def fmt_users(value: Optional[float], qualifier: str = "") -> str:
    """301290000 -> '301.29M', 6998000 -> '6.998M', 280000 -> '0.28M'."""
    if value is None:
        return NO_DATA
    if value >= 1_000_000_000:
        text = f"{value / 1e9:.3f}".rstrip("0").rstrip(".") + "B"
    else:
        text = f"{value / 1e6:.3f}".rstrip("0").rstrip(".") + "M"
    return f"{qualifier}{text}"


def parse_play_band(band: str) -> Optional[tuple[float, float]]:
    """'5M+' -> (5_000_000, 10_000_000). Returns (lowest, ceiling) or None."""
    if not band:
        return None
    text = band.strip().upper().replace(",", "").replace("+", "").replace(" ", "")
    match = re.fullmatch(r"([\d.]+)([KMB]?)", text)
    if not match:
        return None
    mult = {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[match.group(2)]
    low = float(match.group(1)) * mult
    higher = [b for b in PLAY_BANDS if b > low]
    ceiling = higher[0] if higher else low * 2
    return low, ceiling


def default_confidence(ev: ScaleEvidence, today: Optional[date] = None) -> str:
    """
    Confidence when a source did not come with one (used for live research).
    Follows the proxy table in the brief.
    """
    today = today or date.today()
    if ev.source_type == "filing":
        years = [int(y) for y in re.findall(r"(20\d\d)", ev.date)]
        recent = bool(years) and (today.year - max(years)) <= 1
        return "High" if (recent and ev.covers_whole_base) else "Medium"
    if ev.source_type == "press":
        return "High"        # High for that channel; covers_whole_base says which
    if ev.source_type in ("exchange", "news"):
        return "Medium"
    return "Low"             # install_band, modelled, reviews


def _label(ev: ScaleEvidence) -> str:
    """One-line description that keeps the source's own metric name."""
    return f"{fmt_users(ev.value, ev.value_qualifier)} {ev.metric_name} ({ev.date})"


# ---------------------------------------------------------------------------
# Result shape
# ---------------------------------------------------------------------------
class ScaleResult(BaseModel):
    company: str
    segment: str
    app_name: str = ""
    status: str                      # "PASS", "FAIL" or "NO DATA"
    reason_code: str                 # pass | too_small | install_ceiling | low_confidence_only | install_floor | no_data
    reason: str
    basis: Optional[ScaleEvidence] = None
    basis_confidence: Optional[str] = None
    floor_estimate: Optional[float] = None   # installs x 10% (our heuristic, Low)
    install_ceiling: Optional[float] = None
    conflicts: list[str] = Field(default_factory=list)
    dau_mau: Optional[float] = None
    dau_mau_note: str = "unknown"
    evidence: list[ScaleEvidence] = Field(default_factory=list)
    play_install_band: str = ""
    play_band_source: str = ""
    play_band_date: str = ""
    dropped: list[str] = Field(default_factory=list)
    # Top-N bar only: position in an app-store chart (download momentum, never users)
    rank: Optional[int] = None
    rank_app: str = ""
    rank_chart: str = ""
    rank_source: str = ""


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------
def find_conflicts(evidence: list[ScaleEvidence]) -> list[str]:
    """Two figures of the same kind from different sources that differ by more than 5%."""
    conflicts = []
    for i, a in enumerate(evidence):
        for b in evidence[i + 1:]:
            if a.metric_kind != b.metric_kind or a.value is None or b.value is None:
                continue
            if a.source_url == b.source_url:
                continue
            if abs(a.value - b.value) / max(a.value, b.value) > 0.05:
                conflicts.append(f"{_label(a)} vs {_label(b)}")
    return conflicts


def dau_mau_ratio(evidence: list[ScaleEvidence]) -> tuple[Optional[float], str]:
    """
    DAU/MAU only when DAU and MAU come from the same source and the same period.
    Anything else is 'unknown'. A DAU against another 'active' definition is
    described, but never called DAU/MAU.
    """
    daus = [e for e in evidence if e.metric_kind == "dau" and e.value]
    for d in daus:
        for m in evidence:
            if m.metric_kind == "mau" and m.value and m.source_url == d.source_url and m.period == d.period:
                return d.value / m.value, f"{d.value / m.value:.0%} (same source and period)"
    for d in daus:
        for m in evidence:
            if (m.metric_kind in ACTIVE_KINDS - {"dau", "mau"} and m.value
                    and m.source_url == d.source_url and m.period == d.period):
                return None, (f"unknown (DAU vs '{m.metric_name}' = {d.value / m.value:.0%}; "
                              f"not a DAU/MAU ratio)")
    return None, "unknown"


def evaluate(account: Account, bar: float, floor_rate: float = INSTALL_FLOOR_RATE) -> ScaleResult:
    """Decide PASS / FAIL for one company against the scale bar."""
    account, dropped = clean_account(account)
    evidence = list(account.scale_evidence)
    for ev in evidence:
        if ev.confidence is None:
            ev.confidence = default_confidence(ev)

    active = [e for e in evidence if e.metric_kind in ACTIVE_KINDS and e.value is not None]
    installs = [e for e in evidence if e.metric_kind == "installs" and e.value is not None]
    band = parse_play_band(account.play_install_band)

    ratio, ratio_note = dau_mau_ratio(evidence)
    base = dict(
        company=account.company, segment=account.segment, app_name=account.app_name,
        conflicts=find_conflicts(evidence), dau_mau=ratio, dau_mau_note=ratio_note,
        evidence=evidence, play_install_band=account.play_install_band,
        play_band_source=account.play_band_source, play_band_date=account.play_band_date,
        dropped=dropped,
    )

    # Install ceiling: MAU can never be higher than lifetime installs.
    ceilings = [e.value for e in installs]
    if band:
        ceilings.append(band[1])
    ceiling = min(ceilings) if ceilings else None
    base["install_ceiling"] = ceiling

    def best(items):
        return max(items, key=lambda e: (CONF_RANK[e.confidence], e.value))

    # Rule 1: a High/Medium active-user figure at or above the bar.
    strong = [e for e in active if e.confidence in ("High", "Medium") and e.value >= bar]
    if strong:
        pick = best(strong)
        return ScaleResult(
            **base, status="PASS", reason_code="pass", basis=pick, basis_confidence=pick.confidence,
            reason=f"{_label(pick)} is at or above the bar of {fmt_users(bar)}.",
        )

    # Rule 2: install ceiling below the bar.
    if ceiling is not None and ceiling < bar:
        return ScaleResult(
            **base, status="FAIL", reason_code="install_ceiling",
            basis=best(active) if active else None,
            basis_confidence=best(active).confidence if active else "Low",
            reason=(f"Install ceiling below bar: at most {fmt_users(ceiling)} lifetime installs, "
                    f"and MAU can never exceed installs (bar {fmt_users(bar)})."),
        )

    # Rule 3: we have active-user figures, but none good enough.
    if active:
        pick = best(active)
        if pick.value < bar:
            return ScaleResult(
                **base, status="FAIL", reason_code="too_small", basis=pick, basis_confidence=pick.confidence,
                reason=f"Too small: best figure is {_label(pick)}, below the bar of {fmt_users(bar)}.",
            )
        return ScaleResult(
            **base, status="FAIL", reason_code="low_confidence_only", basis=pick, basis_confidence=pick.confidence,
            reason=(f"Only Low-confidence evidence ({_label(pick)}). A High or Medium "
                    f"figure is needed to pass."),
        )

    # Rule 4: only installs known -> floor estimate (our heuristic, Low confidence).
    install_counts = [e.value for e in installs]
    if band:
        install_counts.append(band[0])
    if install_counts:
        known = max(install_counts)
        floor = known * floor_rate
        source_txt = (f"Play band {account.play_install_band}" if band and known == band[0]
                      else f"{fmt_users(known)} installs")
        if floor >= bar:
            return ScaleResult(
                **base, status="PASS", reason_code="pass", floor_estimate=floor, basis_confidence="Low",
                basis=installs[0] if installs else None,
                reason=(f"No active-user figure. Floor estimate {fmt_users(floor)} = {source_txt} x "
                        f"{floor_rate:.0%} (our heuristic, Low confidence) is at or above the bar."),
            )
        return ScaleResult(
            **base, status="NO DATA", reason_code="install_floor", floor_estimate=floor, basis_confidence="Low",
            basis=installs[0] if installs else None,
            reason=(f"{NO_DATA} on active users. Only {source_txt}; floor estimate "
                    f"{fmt_users(floor)} (installs x {floor_rate:.0%}, our heuristic) is below the bar. "
                    f"Never passed on paper fit alone."),
        )

    # Rule 5: no active-user or install figure at all.
    other = [e for e in evidence if e.value is not None]
    found = ("; found only " + ", ".join(_label(e) for e in other[:2])
             + " (not an active-user metric)") if other else ""
    return ScaleResult(
        **base, status="NO DATA", reason_code="no_data",
        reason=f"{NO_DATA} on active users{found}. Never passed on paper fit alone.",
    )


def run_gate(accounts: list[Account], bar: float, segments: Optional[list[str]] = None) -> list[ScaleResult]:
    """Evaluate every account in the chosen ICP segments."""
    chosen = [a for a in accounts if segments is None or a.segment in segments]
    return [evaluate(a, bar) for a in chosen]
