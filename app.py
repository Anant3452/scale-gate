"""
Scale Gate: RevRag's BFSI scale qualifier.
Run with:  streamlit run app.py
"""
import pandas as pd
import streamlit as st

from config import (DEFAULT_SCALE_BAR, EXISTING_CUSTOMERS, FOOTER, ICP_SEGMENTS, NO_CONTACT,
                    NO_DATA, SEED_NOTE)
from models import Account, load_seed
from pipeline.export import build_crm_table, to_csv, to_xlsx
from pipeline.outreach import DRAFT_BANNER, MAX_WORDS, REVIEW_STATUSES, polish_draft, word_count
from pipeline.research import MODEL, ResearchError, get_client, has_api_key, research_company
from pipeline.routing import EXPANSION, NEW_LOGO, PARTNER
from pipeline.shortlist import build_shortlist
from pipeline.scale import PROXY_RANK, fmt_users, run_gate
import ui

st.set_page_config(page_title="Scale Gate · RevRag", layout="wide")
ui.inject_css(dark=st.session_state.get("dark", False))

BADGE_COLOURS = {
    "PASS": "color: #1A7F37; font-weight: 600",
    "FAIL": "color: #C9372C; font-weight: 600",
    "NO DATA": "color: #8A8A8E; font-weight: 600",
}


GITHUB_URL = "https://github.com/Anant3452/scale-gate"


def footer():
    ui.footer(FOOTER, f'RevRag · <a href="{GITHUB_URL}" target="_blank">GitHub</a>')


# ---------------------------------------------------------------------------
# Top bar, headline, then one input card with sample chips (no sidebar)
# ---------------------------------------------------------------------------
seed_accounts = load_seed()
seed_names = [a.company for a in seed_accounts]
BAR_PRESETS = {"1M": 1_000_000, "5M": 5_000_000, "10M": 10_000_000, "25M": 25_000_000}


def _toggle_dark():
    st.session_state["dark"] = not st.session_state.get("dark", False)


def _preset_chosen():
    label = st.session_state.get("bar_preset")
    if label:
        st.session_state["bar"] = BAR_PRESETS[label]


def _bar_typed():
    match = [k for k, v in BAR_PRESETS.items() if v == st.session_state["bar"]]
    st.session_state["bar_preset"] = match[0] if match else None


st.session_state.setdefault("bar", DEFAULT_SCALE_BAR)
st.session_state.setdefault("bar_preset", "5M")

brand_col, links_col, theme_col = st.columns([10, 1.4, 0.5], vertical_alignment="center")
with brand_col:
    ui.nav_brand()
with links_col:
    ui.nav_links(GITHUB_URL)
with theme_col:
    dark_on = st.session_state.get("dark", False)
    st.button("", icon=":material/light_mode:" if dark_on else ":material/dark_mode:",
              on_click=_toggle_dark, key="theme_btn", type="tertiary",
              help="Switch between light and dark mode")

ui.hero(
    "Find the apps big enough to", "matter.",
    "Check Indian BFSI companies against RevRag's scale bar using their best public user figure. "
    "Every rejection comes with a reason; every pass gets a contact and a draft.",
    f"A scale estimate is a filter, not an audited figure. {SEED_NOTE}",
)

with st.container(key="control_card"):
    bar_col, mode_col, filter_col = st.columns([3, 2, 3], vertical_alignment="bottom")
    with bar_col:
        bar = st.number_input(
            "Scale bar · monthly active users", min_value=100_000, max_value=500_000_000,
            step=500_000, format="%d", key="bar", on_change=_bar_typed,
            help="Default 5,000,000 MAU, or a company-reported equivalent.",
        )
    with mode_col:
        mode = st.segmented_control("Mode", ["Seed", "Live"], default="Seed", key="mode",
                                    help="Seed: 12 pre-researched companies, works offline. "
                                         "Live: research new companies with web search.") or "Seed"
    with filter_col:
        seg_n = len(st.session_state.get("segments", ICP_SEGMENTS))
        comp_n = len(st.session_state.get("companies", seed_names))
        seg_txt = "" if seg_n == len(ICP_SEGMENTS) else f" · {seg_n} segments"
        with st.popover(f"Filters · {comp_n} companies{seg_txt}", icon=":material/tune:",
                        width="stretch"):
            segments = st.multiselect("ICP segments", ICP_SEGMENTS, default=ICP_SEGMENTS,
                                      key="segments")
            companies = st.multiselect("Companies (seed list)", seed_names, default=seed_names,
                                       key="companies")
            bar_type = st.radio("Bar type", ["MAU", "Top-N in app-store category"])

_, label_col, chips_col, _ = st.columns([2.2, 1.1, 2.6, 2.2], vertical_alignment="center")
with label_col:
    ui.chips_label("Try a bar:")
with chips_col:
    st.pills("Try a bar", list(BAR_PRESETS), key="bar_preset", on_change=_preset_chosen,
             label_visibility="collapsed")

with st.container(key="results"):
    tab_gate, tab_short, tab_export, tab_how = st.tabs(
        ["Scale Gate", "Shortlist", "Export", "How it works"]
    )

# ---------------------------------------------------------------------------
# Live research (runs before the gate, so new companies are checked straight away)
# ---------------------------------------------------------------------------
st.session_state.setdefault("live_accounts", {})
st.session_state.setdefault("live_logs", {})
st.session_state.setdefault("live_errors", {})


def live_research_panel():
    new_names = st.text_area("Companies to research (one per line)", height=90,
                             placeholder="e.g. Kotak Mahindra Bank", key="new_names")
    names = list(dict.fromkeys(n.strip() for n in new_names.splitlines() if n.strip()))  # no duplicates
    st.caption(f"Each new company is researched by Claude ({MODEL}) with web search. "
               "Python then drops anything without a source URL, any URL the search did not "
               "return, and any number without a date. Results are cached in data/cache/.")
    if not has_api_key():
        st.warning("No API key found, so only companies already in data/cache/ can be loaded. "
                   "To research new ones, copy .env.example to .env, add your ANTHROPIC_API_KEY "
                   "and restart the app. Seed mode works without a key.")
    if names:
        refresh = st.checkbox("Search again (ignore cached results)")
        if st.button(f"Research {len(names)} new compan{'y' if len(names) == 1 else 'ies'}",
                     type="primary"):
            for name in names:
                with st.spinner(f"Researching {name}… (can take a minute or two)"):
                    try:
                        acc, dropped, origin = research_company(name, refresh=refresh)
                        st.session_state["live_accounts"][name] = acc.model_dump()
                        st.session_state["live_logs"][name] = (origin, dropped)
                        st.session_state["live_errors"].pop(name, None)
                    except ResearchError as e:
                        st.session_state["live_errors"][name] = str(e)
            st.rerun()  # re-run the gate with the new companies
    for name, err in st.session_state["live_errors"].items():
        st.error(f"{name}: {err}")
    for name, (origin, dropped) in st.session_state["live_logs"].items():
        acc = st.session_state["live_accounts"][name]
        st.write(f"- **{acc['company']}** ({acc['segment']}) from {origin}: "
                 f"{len(acc['scale_evidence'])} figure(s), {len(acc['contacts'])} contact(s), "
                 f"{len(acc['signals'])} signal(s) kept; {len(dropped)} item(s) dropped.")


# ---------------------------------------------------------------------------
# Run the gate (on load, and again whenever an input changes)
# ---------------------------------------------------------------------------
chosen = [a for a in seed_accounts if a.company in companies]
live_names = set()
if mode.startswith("Live"):
    for data in st.session_state.get("live_accounts", {}).values():
        acc = Account(**data)
        if acc.company not in {a.company for a in chosen}:
            chosen.append(acc)
            live_names.add(acc.company)
results = run_gate(chosen, bar, segments)  # runs on load; updates when any input changes
outside_icp = [a.company for a in chosen if a.segment not in segments]


# The main table shows only what a reader needs; every other detail is in "All evidence".
GATE_COLUMNS = ["Company", "Data", "Segment", "Verdict", "Scale metric (as reported)", "Value",
                "Figure date", "Confidence", "Source", "Reason"]


def gate_row(r):
    b = r.basis
    if r.floor_estimate is not None and r.status == "PASS":
        value = f"{fmt_users(r.floor_estimate)} floor (installs × 10%)"
    elif b is not None:
        value = fmt_users(b.value, b.value_qualifier)
    else:
        value = NO_DATA
    return {
        "Company": r.company,
        "Data": "Live" if r.company in live_names else "Seed",
        "Segment": r.segment,
        "App": r.app_name,
        "Verdict": r.status,
        "Scale metric (as reported)": b.metric_name if b else NO_DATA,
        "Value": value,
        "Figure date": b.date if b else (r.play_band_date or ""),
        "Confidence": r.basis_confidence or "",
        "Proxy type": PROXY_RANK[b.source_type][1] if b else
                      (PROXY_RANK["install_band"][1] if r.play_install_band else ""),
        "Source": (b.source_url if b else r.play_band_source) or None,
        "Play install band": r.play_install_band or "",
        "DAU/MAU": r.dau_mau_note,
        "Reason": r.reason,
    }


def evidence_rows(results_):
    rows = []
    for r in results_:
        for e in r.evidence:
            rows.append({
                "Company": r.company,
                "Metric (as reported)": e.metric_name,
                "Value": fmt_users(e.value, e.value_qualifier),
                "Date": e.date,
                "Period": e.period,
                "Confidence": e.confidence,
                "Proxy type": PROXY_RANK[e.source_type][1],
                "Whole user base?": "Yes" if e.covers_whole_base else "No (one channel / subset)",
                "Source": e.source_url,
                "Note": e.note,
            })
        if r.play_install_band:
            rows.append({
                "Company": r.company, "Metric (as reported)": "Google Play install band",
                "Value": r.play_install_band, "Date": r.play_band_date, "Period": "",
                "Confidence": "Low", "Proxy type": PROXY_RANK["install_band"][1],
                "Whole user base?": "Ceiling only", "Source": r.play_band_source,
                "Note": "Ceiling only, never an estimate.",
            })
    return rows


# ---------------------------------------------------------------------------
# Tab: Scale Gate
# ---------------------------------------------------------------------------
with tab_gate:
    if mode.startswith("Live"):
        with st.expander("Live research", expanded=True):
            live_research_panel()
    if bar_type != "MAU":
        st.warning("Category-rank data has not been collected yet. Verdicts still use the MAU bar.")
    if not results:
        st.info("No company selected. Open **Filters** above.")
    else:
        passes = [r for r in results if r.status == "PASS"]
        fails = [r for r in results if r.status != "PASS"]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Checked", len(results))
        ui.accent_metric(c2, f"PASS at {fmt_users(bar)}", len(passes))
        c3.metric("FAIL", sum(r.status == "FAIL" for r in results))
        c4.metric("NO DATA", sum(r.status == "NO DATA" for r in results))

        df = pd.DataFrame([gate_row(r) for r in results])
        order = {"PASS": 0, "FAIL": 1, "NO DATA": 2}
        df = df.sort_values("Verdict", key=lambda s: s.map(order), kind="stable")
        st.dataframe(
            df.style.map(lambda v: BADGE_COLOURS.get(v, ""), subset=["Verdict"]),
            column_order=GATE_COLUMNS if live_names else [c for c in GATE_COLUMNS if c != "Data"],
            column_config={"Source": st.column_config.LinkColumn("Source", display_text="Open ↗")},
            hide_index=True, width="stretch", height=(len(df) + 1) * 35 + 3,
        )
        st.caption("Metric names are shown exactly as each source reports them. "
                   "MTU, installs and active clients are never relabelled as MAU.")

        conflicted = [r for r in results if r.conflicts]
        if conflicted:
            st.subheader("Different figures for the same metric")
            st.caption("Shown side by side. We do not silently pick one; check dates and periods.")
            for r in conflicted:
                for c in r.conflicts:
                    st.warning(f"**{r.company}:** {c}")

        with st.expander("All evidence collected (every figure, with source)"):
            st.dataframe(
                pd.DataFrame(evidence_rows(results)),
                column_config={"Source": st.column_config.LinkColumn("Source", display_text="open source")},
                hide_index=True, width="stretch",
            )

        st.subheader("Rejected")
        if not fails:
            st.write("No company was rejected at this bar.")
        for r in fails:
            b = r.basis
            src = b.source_url if b else r.play_band_source
            figure = fmt_users(b.value, b.value_qualifier) + f" {b.metric_name}" if b else (
                f"Play band {r.play_install_band}" if r.play_install_band else NO_DATA)
            link = f" · [source]({src})" if src else ""
            st.markdown(f"- **{r.company}** ({r.status}): {r.reason}  \n  Figure: {figure}{link}")

        if outside_icp:
            st.caption("Not checked (outside the selected ICP segments): " + ", ".join(outside_icp))

        dropped = [d for r in results for d in r.dropped]
        if dropped:
            with st.expander(f"Validation log: {len(dropped)} item(s) dropped for missing source or date"):
                st.caption("Dropped items are never used or shown as data.")
                for d in dropped:
                    st.write("- " + d)
    footer()

# ---------------------------------------------------------------------------
# Tabs: Shortlist and Export
# ---------------------------------------------------------------------------
ROUTE_LABEL = {NEW_LOGO: "New logo", EXPANSION: "Expansion", PARTNER: "Partner / competitor"}

shortlist = build_shortlist(results, chosen) if results else []
st.session_state.setdefault("drafts", {})
st.session_state.setdefault("statuses", {})

def _polish(key):
    """Button callback: polish one draft; keeps the template if any fact check fails."""
    try:
        text, note = polish_draft(st.session_state[f"draft_{key}"], get_client())
    except ResearchError as e:
        text, note = st.session_state[f"draft_{key}"], str(e)
    st.session_state[f"draft_{key}"] = text
    st.session_state.setdefault("polish_notes", {})[key] = note


with tab_short:
    if not shortlist:
        st.info("No company passes at this bar.")
    else:
        c1, c2, c3 = st.columns(3)
        for col, label in zip((c1, c2, c3), (NEW_LOGO, EXPANSION, PARTNER)):
            col.metric(label, sum(q.routing.route == label for q in shortlist))
        st.caption("Ranked by fit score out of 100, so scale alone does not decide the order. "
                   "Contacts: verify on LinkedIn before use.")

        for rank, q in enumerate(shortlist, start=1):
            r, rt, cv = q.result, q.routing, q.contact
            with st.container(border=True):
                head, score_col = st.columns([4, 1])
                with head:
                    ui.card_title(rank, r.company, ROUTE_LABEL[rt.route])
                head.caption(f"{r.segment} · {r.app_name} · {rt.reason}")
                ui.accent_metric(score_col, "Fit score", f"{q.score.total}/100")

                with st.expander("Score breakdown"):
                    st.dataframe(
                        pd.DataFrame([{"Factor": f.name, "Points": f.points,
                                       "Max": str(f.max_points) if f.max_points else "—",
                                       "Evidence": f.evidence} for f in q.score.factors]),
                        hide_index=True, width="stretch",
                    )

                left, right = st.columns(2)
                with left:
                    st.markdown("**Contact**")
                    if cv.contact:
                        c = cv.contact
                        st.markdown(f"{c.name}, *{c.title}*  \n"
                                    f"[source]({c.source_url}) · {c.date} · {c.note}")
                        if cv.likely_priorities:
                            st.caption(cv.likely_priorities)
                    else:
                        st.markdown(f"**{NO_CONTACT}.** Next steps:")
                        for tip in cv.advice:
                            st.markdown(f"- {tip}")
                with right:
                    st.markdown("**Buying signal** (highest scoring)")
                    s = q.signal
                    if s:
                        st.markdown(f"{s.summary}  \n{s.date} · [source]({s.source_url})")
                    else:
                        st.markdown("No public buying signal found.")
                    if rt.incumbent_vendor:
                        src = f" ([source]({rt.incumbent_source}))" if rt.incumbent_source else ""
                        st.warning(f"Incumbent voice-AI vendor: {rt.incumbent_vendor}{src}. "
                                   f"{rt.incumbent_penalty} points.")

                if q.draft:
                    st.markdown("**First-touch draft**")
                    st.error(DRAFT_BANNER, icon="✉️")
                    st.caption(f"To: {q.draft_to}")
                    key = r.company
                    wkey = f"draft_{key}"
                    if wkey not in st.session_state:
                        st.session_state[wkey] = st.session_state["drafts"].get(key, q.draft)
                    text = st.text_area("Draft (editable)", height=230, key=wkey,
                                        label_visibility="collapsed")
                    st.session_state["drafts"][key] = text
                    if has_api_key():
                        st.button("Polish wording with Claude (facts unchanged)", key=f"polish_{key}",
                                  on_click=_polish, args=(key,))
                    note = st.session_state.get("polish_notes", {}).get(key)
                    if note:
                        st.caption(note)
                    words = word_count(text)
                    (st.caption if words <= MAX_WORDS else st.warning)(f"{words}/{MAX_WORDS} words")
                    current = st.session_state["statuses"].get(key, REVIEW_STATUSES[0])
                    st.session_state["statuses"][key] = st.selectbox(
                        "Review status", REVIEW_STATUSES, index=REVIEW_STATUSES.index(current),
                        key=f"status_{key}")
                elif rt.route == EXPANSION:
                    st.caption("No cold draft: existing customer. Hand to the account owner.")
                elif rt.route == PARTNER:
                    st.caption("No sales draft: sells competing AI agents. Review as a partner or competitor.")
    footer()

with tab_export:
    if not results:
        st.info("No company selected. Open **Filters** above.")
    else:
        crm = build_crm_table(results, shortlist, st.session_state["drafts"], st.session_state["statuses"])
        st.write(f"{len(crm)} rows: qualified accounts first (ranked by score), then rejections with reasons. "
                 "Drafts are exported as text with their review status. Nothing is sent.")
        st.dataframe(crm.astype(str), hide_index=True, width="stretch")
        c1, c2 = st.columns(2)
        c1.download_button("Download CSV", to_csv(crm), "scale_gate_crm.csv", "text/csv")
        c2.download_button("Download XLSX", to_xlsx(crm), "scale_gate_crm.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    footer()

# ---------------------------------------------------------------------------
# Tab: How it works
# ---------------------------------------------------------------------------
with tab_how:
    st.subheader("How a company passes")
    st.markdown(
        "**Evidence order:** filings → press releases → exchange data → news → Play install band "
        "→ modelled estimates → reviews.\n"
        "1. Any High/Medium active-user figure ≥ bar → **PASS**\n"
        "2. Install ceiling below bar → **FAIL** (MAU can never exceed lifetime installs)\n"
        "3. Best figure below bar → **FAIL: too small**\n"
        "4. Only installs known → floor = installs × 10% (our heuristic, Low); pass only if floor ≥ bar\n"
        "5. Nothing found → **FAIL: no public data found**. Never passed on paper fit alone."
    )
    st.subheader("What we never do")
    st.markdown(
        "- Invent a user figure, company, contact name or title.\n"
        "- Relabel MTU, installs or active clients as MAU.\n"
        "- Send a message. Every outreach is a draft with status *Pending human review*."
    )
    st.subheader("Modes")
    st.markdown(
        "- **Seed (offline):** 12 companies with sourced figures, no API key needed.\n"
        f"- **Live (web research):** switch Mode to Live and type company names in the Live research panel; Claude ({MODEL}) searches "
        "the web, and Python keeps only items with a source URL the search returned and a date."
    )
    footer()
