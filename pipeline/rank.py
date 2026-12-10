"""
The "Top-N in app-store category" bar.

Each company is matched to the chart by DEVELOPER name (the same strict match as the store
lookups), so a look-alike app never counts. Verdicts:
  - PASS     ranked within the top N
  - FAIL     ranked, but below N; or absent from a chart that is at least N long
  - NO DATA  no chart (no key, quota, error), or N is longer than the chart we have
The MAU evidence is kept on every result for context and scoring; it does not decide the verdict here.
"""
from typing import Optional

from integrations.stores import developer_matches
from pipeline.scale import ScaleResult


def best_rank(company: str, entries: list[dict]) -> Optional[dict]:
    hits = [e for e in entries if developer_matches(company, e.get("developer", ""))]
    return min(hits, key=lambda e: e["rank"]) if hits else None


def apply_rank(results: list[ScaleResult], n: int, chart: Optional[dict],
               problem: str = "") -> list[ScaleResult]:
    out = []
    for r in results:
        if chart is None:
            update = {"status": "NO DATA", "reason_code": "no_rank",
                      "reason": f"No category ranking available. {problem}".strip()}
        else:
            hit = best_rank(r.company, chart["entries"])
            length = len(chart["entries"])
            where = f"{chart['label']} ({chart['checked']})"
            if hit and hit["rank"] <= n:
                update = {"status": "PASS", "reason_code": "rank_pass",
                          "reason": f"#{hit['rank']} in {where}: within the top {n}."}
            elif hit:
                update = {"status": "FAIL", "reason_code": "rank_below",
                          "reason": f"#{hit['rank']} in {where}: below the top {n}."}
            elif n <= length:
                update = {"status": "FAIL", "reason_code": "not_in_chart",
                          "reason": f"Not in the top {length} of {where}, so not in the top {n}."}
            else:
                update = {"status": "NO DATA", "reason_code": "no_rank",
                          "reason": f"Not in the top {length} of {where}; the chart is too short "
                                    f"to judge a top-{n} bar."}
            if hit:
                update.update(rank=hit["rank"], rank_app=hit["title"], rank_source=hit["link"] or chart["source"])
            update["rank_chart"] = where
        out.append(r.model_copy(update=update))
    return out
