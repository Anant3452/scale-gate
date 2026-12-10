"""
Charts for the app (Altair, which ships with Streamlit). Drawing only; no gate or scoring logic.

The scale chart never relabels a metric: the axis says "best public user figure", and each
bar's tooltip shows the metric name exactly as its source reports it.
"""
import altair as alt
import pandas as pd

from pipeline.scale import fmt_users

FONT = "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Inter', 'Segoe UI', sans-serif"

PALETTE = {
    False: {"PASS": "#1A7F37", "FAIL": "#D1453B", "NO DATA": "#A8A29E",
            "text": "#1C1917", "muted": "#78716C", "grid": "#ECEAE7", "rule": "#1C1917"},
    True: {"PASS": "#3FB950", "FAIL": "#F47067", "NO DATA": "#78716C",
           "text": "#F5F5F4", "muted": "#A8A29E", "grid": "#262626", "rule": "#F5F5F4"},
}
VERDICTS = ["PASS", "FAIL", "NO DATA"]


def plotted_figure(r):
    """The one number a company is drawn at, and what that number is. None if there is none."""
    if r.floor_estimate is not None and (r.status == "PASS" or r.basis is None):
        return r.floor_estimate, "Install floor (installs × 10%, our heuristic), not active users"
    if r.basis is not None and r.basis.value is not None:
        return r.basis.value, r.basis.metric_name
    if r.install_ceiling is not None:
        return r.install_ceiling, "Install ceiling (lifetime installs), not active users"
    return None, ""


def _style(chart, dark):
    p = PALETTE[dark]
    return (chart.configure(background="transparent", font=FONT)
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor=p["muted"], titleColor=p["muted"], gridColor=p["grid"],
                            domain=False, ticks=False, labelFontSize=12, titleFontSize=11,
                            titleFontWeight="normal", labelPadding=8))


def scale_chart(results, bar, dark=False):
    """Horizontal bars on a log scale: each company's best public figure against the bar."""
    p = PALETTE[dark]
    rows = []
    for r in results:
        value, metric = plotted_figure(r)
        if value is None:
            continue
        b = r.basis
        rows.append({
            "Company": r.company, "Verdict": r.status, "value": float(value), "base": 1e5,
            "Figure": fmt_users(value, b.value_qualifier if b and value == b.value else ""),
            "Metric (as reported)": metric,
            "Date": (b.date if b else r.play_band_date) or "",
            "Confidence": r.basis_confidence or "",
            "source": (b.source_url if b else r.play_band_source) or None,
        })
    if not rows:
        return None
    df = pd.DataFrame(rows).sort_values("value", ascending=False)
    order = df["Company"].tolist()
    top = max(df["value"].max(), bar) * 4
    low = min(1e5, df["value"].min() / 2, bar / 2)
    df["base"] = low
    ticks = [t for t in (1e4, 1e5, 1e6, 1e7, 1e8, 1e9) if low <= t <= top]

    x = alt.X("value:Q", scale=alt.Scale(type="log", domain=[low, top], nice=False),
              axis=alt.Axis(format="~s", values=ticks),
              title="Best public user figure (log scale) · hover a bar for the metric as reported")
    y = alt.Y("Company:N", sort=order, title=None,
              axis=alt.Axis(labelColor=p["text"], labelFontSize=13, labelLimit=220))
    colour = alt.Color("Verdict:N", scale=alt.Scale(domain=VERDICTS, range=[p[v] for v in VERDICTS]),
                       legend=None)
    tooltip = ["Company", "Verdict", "Figure", "Metric (as reported)", "Date", "Confidence"]

    bars = alt.Chart(df).mark_bar(height=16, cornerRadiusEnd=4).encode(
        x=x, x2="base:Q", y=y, color=colour, href="source:N", tooltip=tooltip)
    labels = alt.Chart(df).mark_text(align="left", dx=6, fontSize=12).encode(
        x="value:Q", y=alt.Y("Company:N", sort=order), text="Figure:N",
        color=alt.value(p["muted"]))
    line = pd.DataFrame({"bar": [bar], "label": [f"Bar {fmt_users(bar)}"]})
    rule = alt.Chart(line).mark_rule(strokeDash=[5, 4], strokeWidth=1.5, color=p["rule"]).encode(
        x="bar:Q")
    rule_label = alt.Chart(line).mark_text(align="left", dx=6, dy=-6, fontSize=12, fontWeight=600,
                                           color=p["rule"]).encode(x="bar:Q", y=alt.value(0),
                                                                   text="label:N")
    chart = (bars + labels + rule + rule_label).properties(height=max(120, 34 * len(df)))
    return _style(chart, dark)


def score_chart(shortlist, route_label, dark=False):
    """Fit score out of 100 per qualified company, coloured by route."""
    p = PALETTE[dark]
    df = pd.DataFrame([{"Company": q.result.company, "Score": q.score.total,
                        "Route": route_label[q.routing.route]} for q in shortlist])
    order = df.sort_values("Score", ascending=False)["Company"].tolist()
    routes = list(route_label.values())
    accent = "#A08BFF" if dark else "#6D4AFF"
    colours = [accent, "#64748B" if not dark else "#94A3B8", "#D97706" if not dark else "#F59E0B"]

    y = alt.Y("Company:N", sort=order, title=None,
              axis=alt.Axis(labelColor=p["text"], labelFontSize=13, labelLimit=220))
    bars = alt.Chart(df).mark_bar(height=16, cornerRadiusEnd=4).encode(
        x=alt.X("Score:Q", scale=alt.Scale(domain=[0, 100]), title="Fit score out of 100",
                axis=alt.Axis(values=[0, 25, 50, 75, 100])),
        y=y,
        color=alt.Color("Route:N", scale=alt.Scale(domain=routes, range=colours),
                        legend=alt.Legend(orient="top", title=None, labelColor=p["muted"],
                                          symbolType="circle", labelFontSize=12)),
        tooltip=["Company", "Score", "Route"])
    labels = alt.Chart(df).mark_text(align="left", dx=6, fontSize=12, fontWeight=600).encode(
        x="Score:Q", y=alt.Y("Company:N", sort=order), text="Score:Q", color=alt.value(p["text"]))
    return _style((bars + labels).properties(height=max(120, 34 * len(df))), dark)


def rank_chart(results, n, dark=False):
    """Chart position per ranked company (1 = top). Longer bar = better rank; dashed line at N."""
    p = PALETTE[dark]
    rows = [{"Company": r.company, "Verdict": r.status, "Rank": r.rank, "score": 51 - r.rank,
             "label": f"#{r.rank}", "App": r.rank_app, "Chart": r.rank_chart, "source": r.rank_source or None}
            for r in results if r.rank is not None]
    if not rows:
        return None
    df = pd.DataFrame(rows).sort_values("Rank")
    order = df["Company"].tolist()
    x = alt.X("score:Q", scale=alt.Scale(domain=[0, 50]), title="Chart position (left = #50, right = #1)",
              axis=alt.Axis(values=[1, 11, 26, 41, 50], labelExpr="'#' + (51 - datum.value)"))
    y = alt.Y("Company:N", sort=order, title=None,
              axis=alt.Axis(labelColor=p["text"], labelFontSize=13, labelLimit=220))
    colour = alt.Color("Verdict:N", scale=alt.Scale(domain=VERDICTS, range=[p[v] for v in VERDICTS]),
                       legend=None)
    bars = alt.Chart(df).mark_bar(height=16, cornerRadiusEnd=4).encode(
        x=x, y=y, color=colour, href="source:N", tooltip=["Company", "Rank", "App", "Chart", "Verdict"])
    labels = alt.Chart(df).mark_text(align="left", dx=6, fontSize=12).encode(
        x="score:Q", y=alt.Y("Company:N", sort=order), text="label:N", color=alt.value(p["muted"]))
    line = pd.DataFrame({"score": [51 - n - 0.5], "label": [f"Top {n}"]})
    rule = alt.Chart(line).mark_rule(strokeDash=[5, 4], strokeWidth=1.5, color=p["rule"]).encode(x="score:Q")
    rule_label = alt.Chart(line).mark_text(align="left", dx=6, dy=-6, fontSize=12, fontWeight=600,
                                           color=p["rule"]).encode(x="score:Q", y=alt.value(0), text="label:N")
    return _style((bars + labels + rule + rule_label).properties(height=max(120, 34 * len(df))), dark)
