"""Offline tests for the outside data sources. No network, no keys, no quota spent."""
import pytest

from integrations import common, hunter, stores, tavily
from integrations.common import IntegrationError
from models import Account
from pipeline import research
from pipeline.export import CRM_COLUMNS, email_cells
from pipeline.scale import evaluate, parse_play_band


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "CACHE_DIR", tmp_path / "int")
    monkeypatch.setattr(common, "QUOTA_FILE", tmp_path / "int" / "quota.json")
    monkeypatch.setattr(research, "CACHE_DIR", tmp_path / "research")


# --- app stores -------------------------------------------------------------
def test_band_label_matches_gate_parser():
    for n, label in [(1_000_000_000, "1B+"), (5_000_000, "5M+"), (500_000, "500K+"), (10_000, "10K+")]:
        assert stores.band_label(n) == label
        assert parse_play_band(label)[0] == n
    assert stores.band_label(0) == ""


def test_developer_must_match_company():
    assert stores.developer_matches("HDFC Bank", "HDFC Bank Ltd.")
    assert stores.developer_matches("State Bank of India", "State Bank of India")
    assert not stores.developer_matches("Ujjivan Small Finance Bank", "AU Small Finance Bank Ltd")
    assert not stores.developer_matches("PhonePe", "Google LLC")
    assert stores.developer_matches("Groww", "Billionbrains Garage Ventures Limited")   # legal entity
    assert not stores.developer_matches("Groww", "Willemse France")                    # look-alike app
    assert not stores.developer_matches("Groww", "Groww Lookalike Studio")             # name in developer


def test_itunes_ignores_other_developers(monkeypatch):
    fake = {"results": [{"trackId": 1, "trackName": "Google Pay", "sellerName": "Google LLC",
                         "userRatingCount": 999, "averageUserRating": 4.6, "trackViewUrl": "https://a/1?uo=4"}]}
    monkeypatch.setattr(stores, "http_json", lambda *a, **k: fake)
    assert stores.itunes_lookup("PhonePe") is None          # no guess when nothing matches


def test_store_failure_never_blocks_research(monkeypatch):
    def boom(*a, **k):
        raise IntegrationError("Google Play: lookup failed (URLError).")
    monkeypatch.setattr(research, "store_lookup", stores.store_lookup)
    monkeypatch.setattr(stores, "play_lookup", boom)
    monkeypatch.setattr(stores, "itunes_lookup", lambda c, a="": None)
    acc = research.enrich_from_stores(Account(company="Test Bank", segment="Bank"))
    assert acc.app_intel == [] and len(acc.intel_notes) == 2


def test_play_band_feeds_gate_as_ceiling_only(monkeypatch):
    play = {"store": "Google Play", "app_id": "x", "title": "Test App", "developer": "Test Bank",
            "install_band": "500K+", "rating": 4.1, "ratings_count": 10, "reviews_count": 2,
            "url": "https://play.google.com/store/apps/details?id=x", "checked": "10 Dec 2026"}
    monkeypatch.setattr(research, "store_lookup", lambda c, a="": ([play], []))
    acc = research.enrich_from_stores(Account(company="Test Bank", segment="Bank"))
    assert acc.play_install_band == "500K+" and acc.play_band_source.startswith("https://play.google.com")
    r = evaluate(acc, 5_000_000)
    assert r.status == "FAIL" and r.reason_code == "install_ceiling"   # 500K+ band: ceiling 1M, below the bar
    assert all(e.metric_kind != "mau" for e in acc.scale_evidence)     # nothing became an MAU figure


# --- Hunter -----------------------------------------------------------------
def test_hunter_needs_key(monkeypatch):
    monkeypatch.delenv("HUNTER_API_KEY", raising=False)
    with pytest.raises(IntegrationError, match="HUNTER_API_KEY"):
        hunter.find_email("Jane Doe", "Test Bank")


def test_hunter_no_email_stays_missing():
    got = hunter.parse_finder({"data": {"email": None, "score": None}}, "Jane Doe", "Test Bank")
    assert got["email"] is None
    assert email_cells(got) == ("", "Hunter: no email found")
    assert "Contact email" in CRM_COLUMNS


def test_hunter_respects_caps(monkeypatch):
    monkeypatch.setenv("HUNTER_API_KEY", "test-not-real")
    monkeypatch.setenv("HUNTER_MONTHLY_CAP", "1")
    calls = []

    def fake_http(service, url, params=None, body=None, headers=None, timeout=25):
        calls.append(url)
        if url.endswith("/account"):
            return {"data": {"requests": {"searches": {"used": 0, "available": 25, "remaining": 25}}}}
        return {"data": {"email": "jane@testbank.example", "score": 91, "provenance": "found",
                         "verification": {"status": "valid"}, "sources": [{"uri": "https://x.example"}]}}
    monkeypatch.setattr(hunter, "http_json", fake_http)
    first = hunter.find_email("Jane Doe", "Test Bank")
    assert first["email"] == "jane@testbank.example" and first["verification"] == "valid"
    assert hunter.find_email("Jane Doe", "Test Bank") == first          # cached: no new call
    with pytest.raises(IntegrationError, match="allowance"):
        hunter.find_email("John Roe", "Test Bank")                      # local cap reached
    assert sum(u.endswith("/email-finder") for u in calls) == 1


def test_hunter_stops_when_account_is_empty(monkeypatch):
    monkeypatch.setenv("HUNTER_API_KEY", "test-not-real")
    monkeypatch.setattr(hunter, "http_json", lambda *a, **k: {"data": {"requests": {"searches": {
        "used": 25, "available": 25, "remaining": 0}}}})
    with pytest.raises(IntegrationError, match="no free searches"):
        hunter.find_email("Jane Doe", "Test Bank")


# --- Tavily fallback ----------------------------------------------------------
def test_tavily_fallback_keeps_url_check(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-not-real")
    monkeypatch.setattr(research, "store_lookup", lambda c, a="": ([], []))
    monkeypatch.setattr(tavily, "search", lambda q, max_results=6: [
        {"title": "Annual report", "url": "https://testbank.example/ar", "content": "12M MAU", "published_date": ""}])

    def fail(*a, **k):
        raise research.SearchFailed("This API key is not allowed to use web search.")
    reply = ('{"company": "Test Bank", "segment": "Bank", "scale_evidence": ['
             '{"metric_name": "MAU", "metric_kind": "mau", "value": 12000000, "date": "Mar 2026",'
             ' "source_url": "https://testbank.example/ar", "source_type": "filing"},'
             '{"metric_name": "MAU", "metric_kind": "mau", "value": 90000000, "date": "Mar 2026",'
             ' "source_url": "https://invented.example/x", "source_type": "news"}]}')
    monkeypatch.setattr(research, "_call_claude", fail)
    monkeypatch.setattr(research, "_call_claude_with_results", lambda client, company, results: reply)
    acc, dropped, origin = research.research_company("Test Bank", client=object())
    assert origin == "Tavily search (fallback)"
    assert [e.value for e in acc.scale_evidence] == [12000000]          # invented URL dropped
    assert any("not in search results" in d for d in dropped)


def test_tavily_cap(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-not-real")
    monkeypatch.setenv("TAVILY_MONTHLY_CAP", "0")
    with pytest.raises(IntegrationError, match="allowance"):
        tavily.search("anything")


def test_errors_never_show_the_key(monkeypatch):
    import urllib.error
    monkeypatch.setenv("HUNTER_API_KEY", "secret-should-not-leak")

    def raise_401(req, timeout, context):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, None)
    monkeypatch.setattr(common.urllib.request, "urlopen", raise_401)
    with pytest.raises(IntegrationError) as info:
        hunter.account_status()
    assert "secret" not in str(info.value) and "rejected" in str(info.value)


# --- SerpApi top charts and the Top-N bar --------------------------------------
from integrations import serpapi                     # noqa: E402
from models import load_seed                          # noqa: E402
from pipeline.rank import apply_rank                  # noqa: E402
from pipeline.scale import run_gate                   # noqa: E402

CHART = {"label": "Top free · Finance · Google Play India", "checked": "10 Dec 2026",
         "source": "https://play.google.com/store/apps/category/FINANCE?gl=in",
         "entries": serpapi.parse_chart({"top_charts": [
             {"title": "PhonePe UPI", "author": "PhonePe", "product_id": "com.phonepe.app", "link": "https://p/1"},
             {"title": "Groww", "author": "Groww Lookalike Studio", "product_id": "x.fake", "link": "https://p/x"},
             {"title": "Groww Stocks", "author": "Billionbrains Garage Ventures Limited", "product_id": "g", "link": "https://p/2"},
             {"title": "Paytm", "author": "Paytm - One97 Communications", "product_id": "p", "link": "https://p/3"},
         ]})}


def _gate(n, chart=CHART, problem=""):
    return {r.company: r for r in apply_rank(run_gate(load_seed(), 5_000_000), n, chart, problem)}


def test_rank_gate_verdicts():
    r = _gate(3)
    assert r["PhonePe"].status == "PASS" and r["PhonePe"].rank == 1
    assert r["Groww"].rank == 3                       # look-alike at #2 ignored; real developer at #3
    assert r["Paytm"].status == "FAIL" and r["Paytm"].reason_code == "rank_below"
    assert r["HDFC Bank"].status == "FAIL" and r["HDFC Bank"].reason_code == "not_in_chart"


def test_rank_gate_never_guesses_beyond_the_chart():
    r = _gate(10)                                     # chart has only 4 entries
    assert r["HDFC Bank"].status == "NO DATA" and r["HDFC Bank"].rank is None


def test_rank_gate_without_chart_is_no_data():
    r = _gate(25, chart=None, problem="SerpApi: add SERPAPI_API_KEY to .env to use the Top-N bar.")
    assert all(x.status == "NO DATA" for x in r.values())
    assert "SERPAPI_API_KEY" in r["PhonePe"].reason


def test_rank_is_never_a_user_figure():
    r = _gate(3)["PhonePe"]
    assert r.basis is None or "rank" not in r.basis.metric_name.lower()
    assert r.rank_chart.startswith("Top free")


def test_rank_only_pass_scores_without_crash():
    from pipeline.scoring import score_account
    r = _gate(3)["PhonePe"].model_copy(update={"basis": None, "floor_estimate": None})
    score = score_account(r, 10, "x", None, 0, "")
    assert score.factors[0].points == 0 and "rank" in score.factors[0].evidence


def test_serpapi_needs_key_and_respects_cap(monkeypatch):
    monkeypatch.delenv("SERPAPI_API_KEY", raising=False)
    with pytest.raises(IntegrationError, match="SERPAPI_API_KEY"):
        serpapi.top_chart()
    monkeypatch.setenv("SERPAPI_API_KEY", "test-not-real")
    monkeypatch.setenv("SERPAPI_MONTHLY_CAP", "0")
    with pytest.raises(IntegrationError, match="allowance"):
        serpapi.top_chart()


def test_serpapi_error_and_empty_chart(monkeypatch):
    monkeypatch.setenv("SERPAPI_API_KEY", "test-not-real")
    monkeypatch.setattr(serpapi, "http_json", lambda *a, **k: {"error": "Invalid API key."})
    with pytest.raises(IntegrationError, match="Invalid API key"):
        serpapi.top_chart()
    monkeypatch.setattr(serpapi, "http_json", lambda *a, **k: {"organic_results": []})
    with pytest.raises(IntegrationError, match="no chart"):
        serpapi.top_chart(chart="topgrossing")


# --- Gemini: reads Tavily results when Claude is unavailable ---------------------
from integrations import gemini                       # noqa: E402

GEM_REPLY = ('{"company": "Test Bank", "segment": "Bank", "scale_evidence": ['
             '{"metric_name": "MAU", "metric_kind": "mau", "value": 12000000, "date": "Mar 2026",'
             ' "source_url": "https://testbank.example/ar", "source_type": "filing"},'
             '{"metric_name": "MAU", "metric_kind": "mau", "value": 90000000, "date": "Mar 2026",'
             ' "source_url": "https://invented.example/x", "source_type": "news"}]}')


def _tavily_stub(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-not-real")
    monkeypatch.setattr(research, "store_lookup", lambda c, a="": ([], []))
    monkeypatch.setattr(tavily, "search", lambda q, max_results=6: [
        {"title": "Annual report", "url": "https://testbank.example/ar", "content": "12M MAU", "published_date": ""}])


def test_gemini_reads_tavily_when_claude_key_missing(monkeypatch, tmp_path):
    _tavily_stub(monkeypatch)
    monkeypatch.setattr(research, "CACHE_DIR", tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "test-not-real")
    seen = {}
    monkeypatch.setattr(gemini, "generate", lambda prompt: seen.setdefault("p", prompt) and GEM_REPLY)
    acc, dropped, origin = research.research_company("Test Bank")
    assert origin == "Tavily search + Gemini (fallback)"
    assert [e.value for e in acc.scale_evidence] == [12000000]           # invented URL dropped
    assert "no web access" in seen["p"] and "Never relabel" in seen["p"]   # same rules as Claude


def test_rejected_claude_key_falls_back_to_gemini(monkeypatch, tmp_path):
    _tavily_stub(monkeypatch)
    monkeypatch.setattr(research, "CACHE_DIR", tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "test-not-real")
    monkeypatch.setattr(gemini, "generate", lambda prompt: GEM_REPLY)

    def rejected(*a, **k):
        raise research.SearchFailed("The Claude API key in .env was rejected.")
    monkeypatch.setattr(research, "_call_claude", rejected)
    _, _, origin = research.research_company("Test Bank", client=object())
    assert origin == "Tavily search + Gemini (fallback)"
    saved = research.load_cached("Test Bank")          # the cache names the model that did the work
    assert saved["model"] == gemini.MODEL and saved["method"] == origin
    _, _, again = research.research_company("Test Bank")
    assert again.startswith("cache (") and "Gemini" in again
    assert research.model_for("live web search") == research.MODEL


def test_rejected_claude_key_without_gemini_is_clear(monkeypatch, tmp_path):
    _tavily_stub(monkeypatch)
    monkeypatch.setattr(research, "CACHE_DIR", tmp_path)

    def rejected(*a, **k):
        raise research.SearchFailed("The Claude API key in .env was rejected.")
    monkeypatch.setattr(research, "_call_claude", rejected)
    with pytest.raises(research.ResearchError, match="GEMINI_API_KEY"):
        research.research_company("Test Bank", client=object())


def test_gemini_output_text_and_cap(monkeypatch):
    data = {"steps": [{"type": "thought"},
                      {"type": "model_output", "content": [{"type": "text", "text": "{\"a\":"},
                                                           {"type": "text", "text": " 1}"}]}]}
    assert gemini.output_text(data) == '{"a": 1}'
    with pytest.raises(IntegrationError, match="GEMINI_API_KEY"):
        gemini.generate("x")
    monkeypatch.setenv("GEMINI_API_KEY", "test-not-real")
    monkeypatch.setenv("GEMINI_MONTHLY_CAP", "0")
    with pytest.raises(IntegrationError, match="allowance"):
        gemini.generate("x")


def test_polish_falls_back_to_gemini_and_keeps_fact_check(monkeypatch):
    from pipeline.outreach import polish_draft
    original = "Hi Ana,\n\nAt your scale, a likely priority is growth. Would a 20-minute call help?"
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(gemini, "generate", lambda prompt, timeout=60: original.replace("help", "be useful"))
    text, note = polish_draft(original, None)
    assert "be useful" in text and "Gemini" in note
    # a Gemini reply that adds a number is rejected; the template stays
    monkeypatch.setattr(gemini, "generate", lambda prompt, timeout=60: original + " You have 40M users.")
    text, note = polish_draft(original, None)
    assert text == original and "rejected" in note


def test_polish_without_any_key_keeps_template():
    from pipeline.outreach import polish_draft
    text, note = polish_draft("Hi. Would a 20-minute call help?", None)
    assert text.startswith("Hi.") and "kept the template" in note
