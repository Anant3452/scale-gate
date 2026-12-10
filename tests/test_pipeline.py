"""
Milestone 1 tests: scale evidence and pass/fail rules.
Run with:  pytest
"""
import re

import pytest

from models import Account, ScaleEvidence, clean_account, load_seed
from pipeline.scale import evaluate, parse_play_band, run_gate

BAR = 5_000_000


@pytest.fixture
def results():
    return {r.company: r for r in run_gate(load_seed(), BAR)}


def test_expected_passes(results):
    for name in ["PhonePe", "Paytm", "State Bank of India", "HDFC Bank", "ICICI Bank",
                 "Bajaj Finance", "Groww", "Angel One"]:
        assert results[name].status == "PASS", name


@pytest.mark.parametrize("name", ["AU Small Finance Bank", "Star Health Insurance",
                                  "Ujjivan Small Finance Bank"])
def test_too_small(results, name):
    r = results[name]
    assert r.status == "FAIL"
    assert r.reason_code == "too_small"
    assert "Too small" in r.reason


def test_south_indian_bank_never_passes(results):
    # Only a Play band ("5M+" = 5M to under 10M installs). No active-user figure,
    # and the 10% floor (0.5M) is below the bar, so it is rejected as no public data.
    r = results["South Indian Bank"]
    assert r.status == "NO DATA"
    assert "No public data found" in r.reason


def test_install_ceiling_rule():
    # "500K+" means under 1M installs, so MAU can never reach a 5M bar.
    acc = Account(company="Tiny Bank", segment="Bank", play_install_band="500K+",
                  play_band_source="https://play.google.com/x", play_band_date="Dec 2026")
    r = evaluate(acc, BAR)
    assert r.status == "FAIL"
    assert r.reason_code == "install_ceiling"
    assert "Install ceiling below bar" in r.reason


def test_play_band_parsing():
    assert parse_play_band("5M+") == (5_000_000, 10_000_000)
    assert parse_play_band("100,000+") == (100_000, 500_000)
    assert parse_play_band("") is None


def test_no_data_never_passes():
    r = evaluate(Account(company="Unknown Co", segment="Bank"), BAR)
    assert r.status == "NO DATA"
    assert r.reason_code == "no_data"


def test_low_confidence_alone_cannot_pass():
    acc = Account(company="Modelled Co", segment="Bank", scale_evidence=[ScaleEvidence(
        metric_name="Estimated MAU (modelled)", metric_kind="mau", value=20_000_000,
        date="Nov 2026", source_url="https://example.com", source_type="modelled", confidence="Low")])
    assert evaluate(acc, BAR).status == "FAIL"


def test_bar_of_1m_flips_au_and_star_health():
    at_1m = {r.company: r for r in run_gate(load_seed(), 1_000_000)}
    assert at_1m["AU Small Finance Bank"].status == "PASS"
    assert at_1m["Star Health Insurance"].status == "PASS"
    assert at_1m["Ujjivan Small Finance Bank"].status == "FAIL"


def test_evidence_without_source_is_dropped():
    acc = Account(company="X", segment="Bank", scale_evidence=[
        ScaleEvidence(metric_name="MAU", metric_kind="mau", value=50_000_000, date="Nov 2026",
                      source_url="", confidence="High"),
    ])
    cleaned, dropped = clean_account(acc)
    assert cleaned.scale_evidence == []
    assert dropped
    # ...and so it can never make a company pass.
    r = evaluate(acc, BAR)
    assert r.status == "NO DATA"
    assert r.evidence == []


def test_number_without_date_is_dropped():
    acc = Account(company="X", segment="Bank", scale_evidence=[
        ScaleEvidence(metric_name="MAU", metric_kind="mau", value=50_000_000, date="",
                      source_url="https://example.com", confidence="High")])
    assert evaluate(acc, BAR).status == "NO DATA"


def test_conflicting_phonepe_figures_are_both_shown(results):
    r = results["PhonePe"]
    assert len(r.conflicts) == 1
    assert "301.29M" in r.conflicts[0] and "237.75M" in r.conflicts[0]


def test_dau_mau_only_from_same_source_and_period(results):
    assert results["PhonePe"].dau_mau == pytest.approx(156.0 / 301.29)
    # Groww's DAU is compared with 3-month active users, not MAU, so DAU/MAU is unknown.
    assert results["Groww"].dau_mau is None
    assert results["Groww"].dau_mau_note.startswith("unknown")


def test_only_true_mau_is_labelled_mau(results):
    for r in results.values():
        for e in r.evidence:
            says_mau = re.search(r"\bMAU\b", e.metric_name) is not None
            assert says_mau == (e.metric_kind == "mau"), (r.company, e.metric_name)


# ---------------------------------------------------------------------------
# Milestone 2: routing and contacts
# ---------------------------------------------------------------------------
from config import EXISTING_CUSTOMERS, NO_CONTACT  # noqa: E402
from models import Contact  # noqa: E402
from pipeline.contacts import build_contact_view, contact_points  # noqa: E402
from pipeline.routing import EXPANSION, NEW_LOGO, PARTNER, route_account  # noqa: E402


@pytest.fixture
def seed():
    return {a.company: a for a in load_seed()}


def test_routing(seed):
    assert route_account(seed["PhonePe"]).route == EXPANSION
    assert route_account(seed["Bajaj Finance"]).route == EXPANSION
    assert route_account(seed["Paytm"]).route == PARTNER
    assert route_account(seed["HDFC Bank"]).route == NEW_LOGO


def test_groww_incumbent_penalty(seed):
    rt = route_account(seed["Groww"])
    assert rt.incumbent_vendor == "Ringg AI"
    assert rt.incumbent_penalty == -10
    assert route_account(seed["HDFC Bank"]).incumbent_penalty == 0


def test_icici_passes_with_no_contact(seed, results):
    assert results["ICICI Bank"].status == "PASS"
    cv = build_contact_view(seed["ICICI Bank"], EXISTING_CUSTOMERS)
    assert cv.contact is None
    assert cv.display_name == NO_CONTACT
    assert cv.contact_points == 0
    assert cv.advice  # suggests how to find one


def test_contact_points(seed):
    assert build_contact_view(seed["HDFC Bank"], EXISTING_CUSTOMERS).contact_points == 10
    assert build_contact_view(seed["State Bank of India"], EXISTING_CUSTOMERS).contact_points == 10
    assert build_contact_view(seed["Angel One"], EXISTING_CUSTOMERS).contact_points == 5  # CTO only


def test_contact_without_source_is_dropped():
    acc = Account(company="X", segment="Bank",
                  contacts=[Contact(name="Made Up", title="Head of Digital", source_url="")])
    cv = build_contact_view(acc, EXISTING_CUSTOMERS)
    assert cv.contact is None and cv.display_name == NO_CONTACT


def test_priorities_are_labelled_likely(seed):
    cv = build_contact_view(seed["HDFC Bank"], EXISTING_CUSTOMERS)
    assert cv.likely_priorities.startswith("Likely, based on role and public activity")


# ---------------------------------------------------------------------------
# Milestone 3: scoring, drafts, export
# ---------------------------------------------------------------------------
from datetime import date  # noqa: E402

import pandas as pd  # noqa: E402

from models import Signal  # noqa: E402
from pipeline.export import CRM_COLUMNS, build_crm_table, to_xlsx  # noqa: E402
from pipeline.outreach import DRAFT_BANNER, MAX_WORDS, word_count  # noqa: E402
from pipeline.scoring import signal_points  # noqa: E402
from pipeline.shortlist import build_shortlist  # noqa: E402

TODAY = date(2026, 12, 10)


@pytest.fixture
def shortlist():
    acc = load_seed()
    return {q.result.company: q for q in build_shortlist(run_gate(acc, BAR), acc, TODAY)}


def factor(q, name):
    return next(f.points for f in q.score.factors if f.name == name)


def test_groww_gets_incumbent_adjustment(shortlist):
    assert factor(shortlist["Groww"], "Adjustment") == -10
    assert all(f.name != "Adjustment" for f in shortlist["HDFC Bank"].score.factors)


def test_icici_contact_score_zero(shortlist):
    assert factor(shortlist["ICICI Bank"], "Contact") == 0


def test_rubric_points(shortlist):
    p = shortlist["PhonePe"]
    assert factor(p, "Scale") == 30 and factor(p, "DAU/MAU stickiness") == 10
    assert factor(shortlist["Angel One"], "Scale") == 12
    assert factor(shortlist["Angel One"], "Contact") == 5
    assert factor(shortlist["Bajaj Finance"], "ICP fit") == 15
    assert factor(shortlist["Bajaj Finance"], "Scale confidence") == 2  # floor estimate is Low
    for q in shortlist.values():
        assert q.score.total == sum(f.points for f in q.score.factors)
        assert q.score.total <= 100


def test_signal_recency():
    ai = Signal(summary="Launched AI voice bot for collections", date="Nov 2026", source_url="x")
    assert signal_points(ai, TODAY)[0] == 25
    assert signal_points(ai.model_copy(update={"date": "Mar 2026"}), TODAY)[0] == 15
    assert signal_points(ai.model_copy(update={"date": "Jan 2025"}), TODAY)[0] == 5
    assert signal_points(None, TODAY)[0] == 0
    departure = Signal(summary="Head of Digital left the role", date="Nov 2026", source_url="x")
    assert signal_points(departure, TODAY)[0] == 5  # a departure is not a new leader


def test_reranked_by_score_not_scale():
    acc = load_seed()
    ranked = build_shortlist(run_gate(acc, BAR), acc, TODAY)
    totals = [q.score.total for q in ranked]
    assert totals == sorted(totals, reverse=True)
    # Paytm (85M) is bigger than SBI (54M) but ranks below it.
    names = [q.result.company for q in ranked]
    assert names.index("State Bank of India") < names.index("Paytm")


def test_drafts_only_for_new_logos_and_short(shortlist):
    for q in shortlist.values():
        if q.routing.route == NEW_LOGO:
            assert q.draft and word_count(q.draft) <= MAX_WORDS
            assert "20-minute call" in q.draft
            assert "likely" in q.draft
        else:
            assert q.draft == ""
    assert "DRAFT" in DRAFT_BANNER and "not sent" in DRAFT_BANNER


def test_draft_without_contact_addresses_role(shortlist):
    q = shortlist["ICICI Bank"]
    assert q.draft.startswith("Hello,")
    assert "name not found" in q.draft_to


def test_export_columns_and_status(shortlist):
    acc = load_seed()
    results_ = run_gate(acc, BAR)
    sl = build_shortlist(results_, acc, TODAY)
    df = build_crm_table(results_, sl)
    cols = [c for c in CRM_COLUMNS if c != "Category rank"]     # empty without the Top-N bar
    assert list(df.columns) == cols
    assert len(df) == len(results_)
    scores = [v for v in df["Fit score"] if v != ""]
    assert scores and all(isinstance(v, int) for v in scores)   # whole numbers, not 71.0
    assert "" not in set(df["Play install band"]) | set(df["DAU"])   # "No public data found"
    drafted = df[df["Draft outreach (not sent)"] != ""]
    assert set(drafted["Review status"]) == {"Pending human review"}
    # Metric names in the export are never relabelled as MAU.
    sib = df[df["Company"] == "South Indian Bank"].iloc[0]
    assert sib["Verdict"] == "NO DATA" and sib["Rejection reason"]
    back = pd.read_excel(__import__("io").BytesIO(to_xlsx(df)))
    assert list(back.columns) == cols


def test_no_send_feature_exists():
    import pathlib
    code = " ".join(p.read_text() for p in pathlib.Path(".").rglob("*.py") if ".venv" not in str(p)
                    and "tests" not in str(p))
    for forbidden in ["smtplib", "sendgrid", "send_message(", "linkedin_api"]:
        assert forbidden not in code


# ---------------------------------------------------------------------------
# Milestone 4: live research (offline, with fake API responses; no key needed)
# ---------------------------------------------------------------------------
import json as _json  # noqa: E402
from types import SimpleNamespace as NS  # noqa: E402

from pipeline import research  # noqa: E402
from pipeline.outreach import check_polish  # noqa: E402

GOOD = {
    "company": "Test Bank", "segment": "Bank", "app_name": "Test App",
    "scale_evidence": [
        {"metric_name": "MAU", "metric_kind": "mau", "value": 12000000, "date": "Sep 2026",
         "source_url": "https://testbank.example/ir.pdf", "source_type": "filing", "quote": "12 million MAU"},
        {"metric_name": "Monthly transacting users", "metric_kind": "mau", "value": 9000000,
         "date": "Sep 2026", "source_url": "https://news.example/mtu", "source_type": "news"},
        {"metric_name": "MAU", "metric_kind": "mau", "value": 99000000, "date": "Sep 2026",
         "source_url": "https://made-up.example/fake", "source_type": "news"},
        {"metric_name": "MAU", "metric_kind": "mau", "value": 50000000, "date": "",
         "source_url": "https://testbank.example/ir.pdf", "source_type": "filing"},
        {"metric_name": "MAU", "metric_kind": "mau", "value": 70000000, "date": "Sep 2026",
         "source_url": "", "source_type": "filing"},
    ],
    "contacts": [{"name": "A Person", "title": "Head of Digital", "source_url": "https://news.example/mtu"},
                 {"name": "Ghost", "title": "CDO", "source_url": "https://made-up.example/x"}],
    "signals": [{"summary": "Launched AI chatbot", "date": "Nov 2026", "source_url": ""}],
}
SEARCHED = {"testbank.example/ir.pdf", "news.example/mtu"}


def fake_response(text, urls, stop="end_turn"):
    results = [NS(type="web_search_result", url=u) for u in urls]
    return NS(stop_reason=stop, container=None, content=[
        NS(type="server_tool_use"),
        NS(type="web_search_tool_result", content=results),
        NS(type="text", text=text, citations=None),
    ])


class FakeClient:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        return self.responses.pop(0)


@pytest.fixture(autouse=True)
def no_store_calls(monkeypatch):
    """Tests never call the real app stores."""
    monkeypatch.setattr(research, "store_lookup", lambda company, app_name="": ([], []))


@pytest.fixture
def tmp_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(research, "CACHE_DIR", tmp_path)
    return tmp_path


def test_live_validation_drops_untrusted_items():
    acc, dropped = research.build_account(GOOD, SEARCHED, "Test Bank")
    names = [(e.metric_name, e.value) for e in acc.scale_evidence]
    assert ("MAU", 12000000) in names
    assert all(v != 99000000 for _, v in names)          # URL not in search results
    assert all(v != 50000000 for _, v in names)          # number without a date
    assert all(v != 70000000 for _, v in names)          # no source URL
    mtu = next(e for e in acc.scale_evidence if e.metric_name == "Monthly transacting users")
    assert mtu.metric_kind != "mau"                      # never relabelled as MAU
    assert [c.name for c in acc.contacts] == ["A Person"]
    assert acc.signals == []                              # signal had no source
    assert all(e.confidence is None for e in acc.scale_evidence)   # our rules decide
    assert len(dropped) >= 4


def test_live_account_runs_through_gate():
    acc, _ = research.build_account(GOOD, SEARCHED, "Test Bank")
    r = evaluate(acc, BAR)
    assert r.status == "PASS" and r.basis_confidence == "High"   # recent filing, whole base


def test_live_nothing_survives_means_no_data():
    data = {"company": "Empty Co", "segment": "Bank",
            "scale_evidence": [{"metric_name": "MAU", "value": 9e7, "date": "2026", "source_url": ""}]}
    acc, _ = research.build_account(data, SEARCHED, "Empty Co")
    assert evaluate(acc, BAR).status == "NO DATA"


def test_research_with_fake_client_and_cache(tmp_cache):
    text = "Here you go:\n" + _json.dumps(GOOD)
    client = FakeClient([fake_response("", ["https://testbank.example/ir.pdf"], stop="pause_turn"),
                         fake_response(text, ["https://news.example/mtu"])])
    acc, dropped, origin = research.research_company("Test Bank", client=client)
    assert origin == "live web search"
    assert len(client.calls) == 2                       # resumed the paused turn
    assert client.calls[0]["model"] == research.MODEL
    assert client.calls[0]["tools"][0]["type"] == "web_search_20260318"
    assert acc.data_origin == "live" and acc.scale_evidence
    # Second call comes from the cache, with no API call at all.
    acc2, _, origin2 = research.research_company("Test Bank", client=FakeClient([]))
    assert origin2.startswith("cache")
    assert [e.value for e in acc2.scale_evidence] == [e.value for e in acc.scale_evidence]


def test_missing_key_gives_clear_error(monkeypatch, tmp_cache):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(research.ResearchError, match="API key"):
        research.research_company("Some Bank")


def test_non_json_reply_is_an_error(tmp_cache):
    client = FakeClient([fake_response("Sorry, I could not find anything.", [])])
    with pytest.raises(research.ResearchError, match="JSON"):
        research.research_company("Nothing Bank", client=client)


def test_polish_check_rejects_new_facts():
    original = "Hi Ana,\n\nAt your scale, a likely priority is growth. Would a 20-minute call help?"
    assert check_polish(original, original) == []
    assert check_polish(original, original + " You have 40M users.")      # new number
    assert check_polish(original, original.replace("likely ", ""))         # lost "likely"


def test_iso_signal_dates_are_read():
    from pipeline.scoring import signal_month
    assert signal_month("2026-11") == (2026, 11)
    assert signal_month("2026-07-18") == (2026, 7)
    ai = Signal(summary="Launched AI platform", date="2026-11", source_url="x")
    assert signal_points(ai, TODAY)[0] == 25


def test_old_live_contact_is_flagged():
    data = {"company": "Old Co", "segment": "Bank",
            "contacts": [{"name": "A B", "title": "Chief Digital Officer",
                          "source_url": "https://a.example/x", "date": "2023-07-27"}]}
    acc, _ = research.build_account(data, {"a.example/x"}, "Old Co")
    assert "role may have changed" in acc.contacts[0].note


def test_money_figures_are_never_user_counts():
    assert research.is_money_figure("Mobile Banking monthly volume", "volume has surpassed H 24,000 Crore", "users")
    assert research.is_money_figure("Customers", "₹ 1,000 crore disbursed", "users")
    assert research.is_money_figure("Deposits", "", "users")
    assert research.is_money_figure("Active users", "", "INR")
    assert not research.is_money_figure("Customers", "11,000,000+ Customers", "users")
    assert not research.is_money_figure("Monthly transacting users", "over 2 crore users", "users")
    assert not research.is_money_figure("NSE active clients", "1.2 crore active clients", "users")


def test_signal_tiers_need_not_news():
    from pipeline.scoring import signal_kind, signal_strength
    cto = Signal(summary="New CTO appointed; takes expanded role", date="Nov 2026", source_url="x")
    assert signal_kind(cto) == "leader_change" and signal_points(cto, TODAY)[0] == 5
    mandate = Signal(summary="New CTO hired to bring AI-led intelligence into core systems",
                     date="Nov 2026", source_url="x")
    assert signal_kind(mandate) == "leader_with_mandate" and signal_points(mandate, TODAY)[0] == 15
    own = Signal(summary="Launched agentic AI for banks and insurers", date="Nov 2026", source_url="x")
    assert signal_kind(own) == "builds_own_ai" and signal_points(own, TODAY)[0] == 5
    bot = Signal(summary="Launched an AI assistant for customers in 20 languages", date="Nov 2026",
                 source_url="x")
    assert signal_strength(bot)[0] == "Strong" and signal_strength(bot)[2].startswith("Likely")


def test_model_cannot_talk_a_weak_signal_up():
    from pipeline.scoring import signal_kind
    s = Signal(summary="New CTO appointed", date="Nov 2026", source_url="x", kind="ai_for_customers")
    assert signal_kind(s) == "leader_change"
    s = Signal(summary="New CTO appointed", date="Nov 2026", source_url="x", kind="leader_with_mandate")
    assert signal_kind(s) == "leader_change"            # no stated mandate in the source


def test_second_signal_backs_up_the_first():
    target = Signal(summary="App relaunched with a target of 50 crore users", date="Nov 2026",
                    source_url="x")
    mandate = Signal(summary="New Head of Digital hired to drive AI in customer service",
                     date="Oct 2026", source_url="x")
    pts, text = signal_points(target, TODAY, [target, mandate])
    assert pts == 20 and "backed by" in text
    weak = Signal(summary="CFO appointed", date="Nov 2026", source_url="x")
    assert signal_points(weak, TODAY, [weak, mandate])[0] == 5   # a weak signal gets no bonus


def test_title_that_names_the_area_is_a_mandate():
    from pipeline.scoring import signal_kind
    caio = Signal(summary="Bank is recruiting a Chief AI Officer", date="Nov 2026", source_url="x")
    assert signal_kind(caio) == "leader_with_mandate"


def test_signal_research_keeps_only_page_words_and_dates():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rs", "scripts/research_signals.py")
    rs = importlib.util.module_from_spec(spec); spec.loader.exec_module(rs)
    page = {"title": "PhonePe and AI", "published_date": "",
            "content": "For users who reach out, AI Voicebots and Smart IVR aim to cut waiting time. Other text."}
    assert rs.closest_sentence("AI Voicebots and Smart IVRs cut waiting", page["content"]).startswith("For users")
    assert rs.closest_sentence("PhonePe raised a new fund", page["content"]) == ""   # not on the page
    assert not rs.date_on_page("Apr 2026", page)                                     # Gemini's guess
    assert rs.date_on_page("Apr 2026", page | {"published_date": "2026-04-25"})
