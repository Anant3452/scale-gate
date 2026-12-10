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
from pipeline.rank import apply_rank
from pipeline.shortlist import build_shortlist
from pipeline.scale import PROXY_RANK, fmt_users, run_gate
import charts
import integrations
from integrations import gemini, hunter, serpapi
from integrations.common import IntegrationError
import ui

st.set_page_config(page_title="Scale Gate · RevRag", layout="wide")
ui.inject_css(dark=st.session_state.get("dark", False))

BADGE_COLOURS = {
    "PASS": "color: #1A7F37; font-weight: 600",
    "FAIL": "color: #C9372C; font-weight: 600",
    "NO DATA": "color: #8A8A8E; font-weight: 600",
}


def footer():
    ui.footer(FOOTER, "RevRag")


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
st.session_state.setdefault("live_accounts", {})
st.session_state.setdefault("live_logs", {})
st.session_state.setdefault("live_errors", {})

brand_col, theme_col = st.columns([12, 0.5], vertical_alignment="center")
with brand_col:
    ui.nav_brand()
with theme_col:
    dark_on = st.session_state.get("dark", False)
    st.button("", icon=":material/light_mode:" if dark_on else ":material/dark_mode:",
              on_click=_toggle_dark, key="theme_btn", type="tertiary",
              help="Switch between light and dark mode")
ui.theme_reveal()
ui.dither()

ui.hero(
    "Find the apps big enough to", "matter.",
    "Check Indian BFSI apps against a scale bar. Every pass gets a contact and a draft.",
    "",
    badge="BFSI scale qualifier · data checked Dec 2026",
)

def _add_company():
    """Search-bar submit: a seed company is re-selected; any other is researched (cache first)."""
    name = st.session_state.get("add_name", "").strip()
    st.session_state["add_name"] = ""
    st.session_state["add_msg"] = None
    if not name:
        return
    seed_hit = next((n for n in seed_names if n.lower() == name.lower()), None)
    if seed_hit:
        picked = st.session_state.get("companies", list(seed_names))
        if seed_hit not in picked:
            st.session_state["companies"] = picked + [seed_hit]
        st.session_state["add_msg"] = ("info", f"{seed_hit} is in the sample list and is selected.")
        return
    try:
        with st.spinner(f"Researching {name}… (up to a minute or two)"):
            acc, dropped, origin = research_company(name)
    except ResearchError as e:
        st.session_state["live_errors"][name] = str(e)
        st.session_state["add_msg"] = ("error", f"{name}: {e}")
        return
    st.session_state["live_accounts"][acc.company] = acc.model_dump()
    st.session_state["live_logs"][acc.company] = (origin, dropped)
    st.session_state["live_errors"].pop(name, None)
    st.session_state["add_msg"] = ("success", f"Added {acc.company} from {origin}: "
                                   f"{len(acc.scale_evidence)} sourced figure(s).")


with st.container(key="control_card"):
    st.text_input("Add a company", key="add_name", icon=":material/search:",
                  placeholder="Search a company to add, e.g. Kotak Mahindra Bank, then press Enter",
                  label_visibility="collapsed", on_change=_add_company)
    if st.session_state.get("add_msg"):
        kind, text = st.session_state["add_msg"]
        getattr(st, kind)(text)
    bar_col, mode_col, filter_col = st.columns([3, 2, 3], vertical_alignment="bottom")
    with bar_col:
        bar = st.number_input(
            "Scale bar · monthly active users", min_value=100_000, max_value=500_000_000,
            step=500_000, format="%d", key="bar", on_change=_bar_typed,
            help="Default 5,000,000 MAU, or a company-reported equivalent.",
        )
    with mode_col:
        mode = st.segmented_control("Mode", ["Seed", "Live"], default="Seed", key="mode",
                                    help="Seed: works offline with the sample list. Live: shows the research "
                                         "log and lets you add several companies at once. "
                                         "Companies added with the search bar count in both.") or "Seed"
    with filter_col:
        seg_n = len(st.session_state.get("segments", ICP_SEGMENTS))
        comp_n = (len(st.session_state.get("companies", seed_names))
                  + len(st.session_state.get("live_accounts", {})))
        seg_txt = "" if seg_n == len(ICP_SEGMENTS) else f" · {seg_n} segments"
        with st.popover(f"Filters · {comp_n} companies{seg_txt}", icon=":material/tune:",
                        width="stretch"):
            segments = st.multiselect("ICP segments", ICP_SEGMENTS, default=ICP_SEGMENTS,
                                      key="segments")
            companies = st.multiselect("Sample companies (pre-researched)", seed_names,
                                       default=seed_names, key="companies")
            added = list(st.session_state.get("live_accounts", {}))
            if added:
                keep = st.multiselect("Companies you added", added, default=added)
                for gone in set(added) - set(keep):
                    st.session_state["live_accounts"].pop(gone, None)
                    st.session_state["live_logs"].pop(gone, None)
            bar_type = st.radio("Bar type", ["MAU", "Top-N in app-store category"])
            top_n, rank_chart_id = 25, "topselling_free"
            if bar_type != "MAU":
                top_n = st.number_input("Top N (Google Play, Finance, India)", 1, 50, 25, key="top_n",
                                        help="A chart has at most 50 apps. Rank shows download "
                                             "momentum, not users.")
                rank_chart_id = st.selectbox("Chart", list(serpapi.CHARTS),
                                             format_func=serpapi.CHARTS.get, key="rank_chart")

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


def live_research_panel():
    new_names = st.text_area("Companies to research (one per line)", height=90,
                             placeholder="e.g. Kotak Mahindra Bank", key="new_names")
    names = list(dict.fromkeys(n.strip() for n in new_names.splitlines() if n.strip()))  # no duplicates
    st.caption(f"Each new company is researched by Claude ({MODEL}) with web search. "
               "Python then drops anything without a source URL, any URL the search did not "
               "return, and any number without a date. Results are cached in data/cache/.")
    if not has_api_key() and not gemini.available():
        st.warning("No Claude or Gemini key found, so only companies already in data/cache/ can "
                   "be loaded. Add ANTHROPIC_API_KEY (or TAVILY_API_KEY + GEMINI_API_KEY) to .env "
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
        apps = acc.get("app_intel", [])
        if apps:
            ui.rows([(a["store"], "", app_line(a), a["url"]) for a in apps])
        for note in acc.get("intel_notes", []):
            st.caption(note)
    with st.expander("Data sources: keys and free-tier usage"):
        source_status()


def app_line(a):
    """One line of store context. Ratings are context only; they never decide a verdict."""
    parts = [a.get("title") or "", f"by {a['developer']}" if a.get("developer") else ""]
    if a.get("install_band"):
        parts.append(f"{a['install_band']} installs (a ceiling, not users)")
    if a.get("rating"):
        parts.append(f"{a['rating']}★ from {a.get('ratings_count') or 0:,} ratings")
    parts.append(f"checked {a.get('checked', '')}")
    return " · ".join(p for p in parts if p)


def source_status():
    rows = []
    for r in integrations.status():
        if r["ready"]:
            state = "READY"
        else:
            state = "NEEDS KEY"
        detail = f"{r['role']}. {r['usage']}" if r["ready"] else f"{r['role']}. Add {r['key']} to .env."
        rows.append((r["name"], ui.tag(state), detail, None))
    ui.rows(rows)
    st.caption("Keys are read from .env only. Local monthly caps stay below each free tier, "
               "and every result is cached, so no paid usage is ever triggered.")


# ---------------------------------------------------------------------------
# Run the gate (on load, and again whenever an input changes)
# ---------------------------------------------------------------------------
chosen = [a for a in seed_accounts if a.company in companies]
live_names = set()
for data in st.session_state["live_accounts"].values():   # added via the search bar; both modes
    acc = Account(**data)
    if acc.company not in {a.company for a in chosen}:
        chosen.append(acc)
        live_names.add(acc.company)
results = run_gate(chosen, bar, segments)  # runs on load; updates when any input changes
rank_mode = bar_type != "MAU"
rank_problem = ""
if rank_mode:
    try:
        rank_data = serpapi.top_chart(chart=rank_chart_id)
    except IntegrationError as e:
        rank_data, rank_problem = None, str(e)
    results = apply_rank(results, int(top_n), rank_data, rank_problem)
outside_icp = [a.company for a in chosen if a.segment not in segments]



# The main table shows only what a reader needs; every other detail is in "All evidence".
GATE_COLUMNS = ["Company", "Data", "Segment", "Verdict", "Scale metric (as reported)", "Value",
                "Figure date", "Confidence", "Source", "Reason"]


SHORT_LABEL = {
    "too_small": "Too small", "install_ceiling": "Install ceiling below bar",
    "low_confidence_only": "Only low-confidence figures", "install_floor": "Install floor below bar",
    "no_data": "No public figure",
}


def short_reason(r, bar_):
    """A few words for the row; the full reason shows on hover and in the details table."""
    if r.reason_code in ("rank_pass", "rank_below", "not_in_chart", "no_rank"):
        return r.reason
    value, metric = charts.plotted_figure(r)
    label = SHORT_LABEL.get(r.reason_code, r.status)
    if value is None:
        return label
    from_basis = r.basis is not None and value == r.basis.value
    qual = r.basis.value_qualifier if from_basis else ""
    if not from_basis:
        metric = "estimated from installs"
    metric = metric if len(metric) <= 34 else metric[:32].rstrip() + "…"
    return f"{label}: {fmt_users(value, qual)} {metric} vs {fmt_users(bar_)} bar"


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
    if rank_mode and rank_problem:
        st.warning(rank_problem)
    if not results:
        st.info("No company selected. Open **Filters** above.")
    else:
        dark = st.session_state.get("dark", False)
        counts = {v: sum(r.status == v for r in results) for v in charts.VERDICTS}
        ui.verdict_line(counts, f"top {int(top_n)}" if rank_mode else fmt_users(bar))

        if rank_mode:
            chart = charts.rank_chart(results, int(top_n), dark)
            if chart is not None:
                st.altair_chart(chart, theme=None, width="stretch")
            unranked = [r.company for r in results if r.rank is None]
            if unranked:
                st.caption("Not in the chart: " + ", ".join(unranked))
            st.caption("Rank = position in a Google Play chart: recent download momentum, not users.")
        else:
            chart = charts.scale_chart(results, bar, dark)
            if chart is not None:
                st.altair_chart(chart, theme=None, width="stretch")
            unplotted = [r.company for r in results if charts.plotted_figure(r)[0] is None]
            if unplotted:
                st.caption("Not on the chart (no public figure at all): " + ", ".join(unplotted))

        fails = [r for r in results if r.status != "PASS"]
        if fails:
            ui.heading(f"Why {len(fails)} {'was' if len(fails) == 1 else 'were'}", "rejected")
            rej = [(r.company, ui.tag(r.status), short_reason(r, bar),
                    (r.rank_source or (r.basis.source_url if r.basis else r.play_band_source)) or None, r.reason)
                   for r in fails]
            ui.rows(rej[:4])
            if len(rej) > 4:
                with st.expander(f"Show {len(rej) - 4} more"):
                    ui.rows(rej[4:])

        conflicted = [(r.company, c) for r in results for c in r.conflicts]
        with st.expander("Show all details (table, every figure collected, conflicting sources)"):
            if conflicted:
                st.markdown("**Sources disagree.** Both figures are kept; check dates and periods.")
                ui.rows([(co, ui.tag("CHECK"), c, None) for co, c in conflicted])
            df = pd.DataFrame([gate_row(r) for r in results])
            order = {"PASS": 0, "FAIL": 1, "NO DATA": 2}
            df = df.sort_values("Verdict", key=lambda s_: s_.map(order), kind="stable")
            st.dataframe(
                df.style.map(lambda v: BADGE_COLOURS.get(v, ""), subset=["Verdict"]),
                column_order=GATE_COLUMNS if live_names else [c for c in GATE_COLUMNS if c != "Data"],
                column_config={"Source": st.column_config.LinkColumn("Source", display_text="Open ↗")},
                hide_index=True, width="stretch", height=(len(df) + 1) * 35 + 3,
            )
            st.caption("Metric names are shown exactly as each source reports them. "
                       f"MTU, installs and active clients are never relabelled as MAU. {SEED_NOTE}")
            store_rows = [{"Company": a.company, "Store": i.store, "App": i.title, "Developer": i.developer,
                           "Install band": i.install_band, "Rating": i.rating, "Ratings": i.ratings_count,
                           "Checked": i.checked, "Link": i.url}
                          for a in chosen for i in a.app_intel]
            if store_rows:
                st.caption("App-store context (Live mode). Ratings never decide a verdict.")
                st.dataframe(pd.DataFrame(store_rows), hide_index=True, width="stretch",
                             column_config={"Link": st.column_config.LinkColumn("Link", display_text="Open ↗")})
            st.dataframe(
                pd.DataFrame(evidence_rows(results)),
                column_config={"Source": st.column_config.LinkColumn("Source", display_text="Open ↗")},
                hide_index=True, width="stretch",
            )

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


st.session_state.setdefault("emails", {})
st.session_state.setdefault("email_errors", {})


def _find_email(company, name):
    """Button callback: one Hunter search for one sourced contact."""
    try:
        st.session_state["emails"][company] = hunter.find_email(name, company)
        st.session_state["email_errors"].pop(company, None)
    except IntegrationError as e:
        st.session_state["email_errors"][company] = str(e)


def email_block(company, name):
    found = st.session_state["emails"].get(company) or hunter.cached_email(name, company)
    if found:
        st.session_state["emails"][company] = found
        if found.get("email"):
            how = "found on a public page" if found.get("provenance") == "found" else "inferred from the email pattern"
            src = f" · [where Hunter saw it]({found['sources'][0]})" if found.get("sources") else ""
            st.markdown(f"`{found['email']}`  \nHunter score {found.get('score')} · {how} · "
                        f"verification: {found.get('verification')}{src}")
        else:
            st.caption("Hunter found no work email for this contact. None is guessed.")
    elif hunter.available():
        st.button("Find work email (Hunter)", key=f"hunter_{company}", on_click=_find_email,
                  args=(company, name), help="Uses 1 free Hunter search. Nothing is sent.")
    else:
        st.caption("Add HUNTER_API_KEY to .env to look up a work email.")
    err = st.session_state["email_errors"].get(company)
    if err:
        st.warning(err)


with tab_short:
    if not shortlist:
        st.info("No company passes at this bar.")
    else:
        st.altair_chart(charts.score_chart(shortlist, ROUTE_LABEL, st.session_state.get("dark", False)),
                        theme=None, width="stretch")
        st.caption("Ranked by fit score, not by scale alone. Verify contacts on LinkedIn before use.")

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
                        email_block(r.company, c.name)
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
        crm = build_crm_table(results, shortlist, st.session_state["drafts"], st.session_state["statuses"],
                              st.session_state["emails"])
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
    ui.heading("How a company", "passes")
    ui.flow([
        ("Strong figure ≥ bar", "A High or Medium confidence active-user figure", "PASS"),
        ("Installs below bar", "Active users can never exceed lifetime installs", "FAIL"),
        ("Best figure below bar", "Too small at this bar", "FAIL"),
        ("Only installs known", "Floor = installs × 10% (our heuristic, Low)", "PASS / NO DATA"),
        ("Nothing found", "Never passed on paper fit alone", "NO DATA"),
    ])
    ui.heading("Which evidence", "wins")
    ui.chain(["Filings", "Press releases", "Exchange data", "News", "Play install band",
              "Modelled estimates", "Reviews"], "Most trusted", "Least")
    ui.heading("What we", "never do")
    ui.cards([
        ("⊘", "No invented figures", "No made-up user figure, company, contact name or title."),
        ("≠", "No relabelled metrics", "MTU, installs and active clients are never shown as MAU."),
        ("✉", "Nothing is sent", "Every message is a draft marked Pending human review."),
    ])
    ui.heading("Data sources", "(Live mode)")
    source_status()
    ui.heading("Modes")
    ui.cards([
        ("◐", "Seed · offline", f"12 companies with sourced figures. No API key needed. {SEED_NOTE}"),
        ("◉", "Live · web research", f"Claude ({MODEL}) searches the web; Python keeps only items "
                                     "with a returned source URL and a date."),
    ])
    footer()
