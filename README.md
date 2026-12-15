# Scale Gate

**RevRag Quest 05: BFSI Scale Qualifier Agent**

RevRag puts AI relationship-manager agents inside the apps of Indian banks, lenders, insurers and
fintechs. Scale Gate decides which of those companies are big enough to be worth chasing.

It takes RevRag's ICP and a minimum scale bar (default **5M monthly active users, or a
company-reported equivalent**). It checks each company against the bar using the best public proxy
for active users, and rejects the ones that fail, with a reason. Only for the ones that pass does it
find a real contact, add a buying signal, score the account out of 100 and draft a first-touch
message. The output is one CRM-ready table (CSV or XLSX).

> A scale estimate is a **filter to focus effort, not an audited figure**. No message is ever sent.

---

## Live demo

**Link:** not deployed yet. Once it is, it will be `https://<app-name>.streamlit.app`.

To deploy on Streamlit Community Cloud:
1. Sign in at share.streamlit.io with GitHub, then choose **New app**.
2. Pick `Anant3452/scale-gate`, branch `main`, main file `app.py`.
3. Under **Advanced settings → Secrets**, paste the contents of `.streamlit/secrets.toml.example` with your real keys filled in. Leave out any key you don't have.
4. Click **Deploy**. Seed mode works without any keys.

Keys stay in the Secrets box and are never committed. `.streamlit/secrets.toml` is git-ignored.

## 1. Setup (about 5 minutes)

You need **Python 3.11 or newer**. Check with `python3 --version`.

```bash
cd scale-gate
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**API key (optional).** Seed mode works fully offline with no key. You only need a key for Live
mode (researching new companies) and the "Polish wording" button.

```bash
cp .env.example .env               # then open .env and paste your key after ANTHROPIC_API_KEY=
```

Never commit `.env`; it is already in `.gitignore`. Never paste the key into chats or slides.

## 2. Run it

```bash
streamlit run app.py               # opens http://localhost:8501
pytest                             # 39 tests, all offline
```

---

## 3. How it works

```
Company list ─► 1. Scale evidence ─► 2. PASS / FAIL ─► 3. Routing ─► 4. Contact + signal ─► 5. Score ─► 6. Draft ─► CRM export
                (best public proxy)   (+ reason)       (customer?     (sourced only)        (100 pts)   (New logo only,
                                                        competitor?)                                    never sent)
```

### Scale evidence: best proxy first

| Rank | Proxy | Confidence |
|---|---|---|
| 1 | Company filing / investor deck / annual report | High if under 12 months old and covers the whole user base, else Medium |
| 2 | Company press release | High (for that channel) |
| 3 | Exchange or regulator data (e.g. NSE active clients) | Medium |
| 4 | Credible news citing 1–3 | Medium |
| 5 | Google Play install band | **Ceiling only**, never an estimate |
| 6 | Modelled estimates (AppGoblin, Sensor Tower…) | Low |
| 7 | Review counts | Low |

### Pass / fail rules (in this order)

1. Any High or Medium active-user figure at or above the bar → **PASS**
2. Install ceiling below the bar → **FAIL** (MAU can never exceed lifetime installs)
3. Best figure below the bar → **FAIL: too small**
4. Only installs known → floor = installs × 10% (*our heuristic, Low confidence*); pass only if the floor reaches the bar
5. Nothing found → **NO DATA**. Never passed on paper fit alone.

Conflicting figures are shown side by side. DAU/MAU is only computed when both come from the same
source and period.

### Honesty rules built into the code

- **No invented numbers, companies, contacts or titles.** Anything without a source link is dropped
  before it reaches the screen, and so is any number without a date.
- **Metric names are never relabelled.** "Monthly transacting users", "NSE active clients" and
  "installs" are shown as the source wrote them, never as "MAU". A test checks this.
- **No contact found → "No public contact found"**, plus how to find one (warm referral, leadership
  page, LinkedIn titles).
- **Inferred priorities always say "Likely, based on role and public activity"**.
- **Drafts are never sent.** There is no send button and no email/LinkedIn integration. Every draft
  starts as "Pending human review".

### Routing (edit the lists in `config.py`)

- **Expansion:** existing RevRag customers (PhonePe, Bajaj Finance, Motilal Oswal, IIFL…). No cold draft.
- **Partner/Competitor:** sells competing AI agents (Paytm, since Paytm Intelligence, Sept 2026).
- **Incumbent vendor −10 points:** Groww (uses Ringg AI).
- **New logo:** everyone else. Gets a draft.

### Fit score (100 points, passes only)

| Factor | Points |
|---|---|
| Scale | ≥50M 30 · 20–50M 24 · 10–20M 18 · 5–10M 12 · below 5M 6 (only if you lower the bar) |
| Scale confidence | High 10 · Medium 6 · Low 2 |
| DAU/MAU | ≥40% 10 · 20–40% 6 · <20% 3 · unknown 0 |
| Buying signal | By what it says about need: **Strong** 25 (AI assistant / bot for customers, collections or call-centre automation, regulator or public service pressure) · **Medium** 15 (user-growth target or app relaunch, new leader *with* a stated digital/AI mandate) · **Weak** 5 (leadership change alone, builds its own AI agents, other news). 6–12 months old ×0.6; older or undated 5; none 0. +5 (max 25) when a second Strong/Medium signal of another type backs it up |
| ICP fit | Lender/insurer 15 · bank 12 · broker/wealth 10 · payments 6 |
| Contact | Leader in a relevant role 10 · CEO/CTO only 5 · none 0 |
| Adjustment | Incumbent voice-AI vendor −10 |

A new CTO alone is a **Weak** signal: a hire says nothing about need. A departure alone is Weak too.
Each signal card shows its tier and a "why it matters" line (an inference, so it starts with "Likely").
The research model labels each signal's type and quotes the source; a Strong label must be backed
by the source's own words, or the rule-based type is used instead.

### Live mode

Switch Mode to **Live** (top of the page), type company names in the "Live research" panel on the
Scale Gate tab, then press **Research**. Claude (`claude-sonnet-5-5`) with web
search researches each one and returns JSON. Python then re-checks everything. It drops items
without a source, **any source URL the search did not actually return**, and numbers without dates.
It decides confidence itself and never lets a metric become "MAU" unless the source says so.

Results are saved in `data/cache/`, and cached companies load **without a key**, so commit the
cache before demo day. `data/cache/kotak-mahindra-bank.json` is a real search from 10 Dec 2026.
Each new search costs API credit (up to 8 web lookups per company).

### Outside data sources (Live mode only; Seed mode never calls them)

| Source | What it adds | Key | Free-tier guard |
|---|---|---|---|
| Google Play (`google-play-scraper`) | Install band, rating, review count for the company's own app | none | cached 7 days |
| App Store (iTunes Search API) | iOS app and rating count | none | cached 7 days |
| Tavily | Fallback search when Claude's web search fails or is not allowed on the key | `TAVILY_API_KEY` | local cap 900 of 1,000 credits/month |
| Gemini | Reads Tavily results when Claude is unavailable (`gemini-3.5-flash-lite`, no Google Search grounding) | `GEMINI_API_KEY` | local cap 300 calls/month |
| SerpApi | Google Play top chart (Top free or Top grossing, Finance, India) for the **Top-N** bar | `SERPAPI_API_KEY` | one call per chart, cached a day; local cap 200 of 250/month |
| Hunter | Work email for a contact we already found from a public source, **on click only** | `HUNTER_API_KEY` | checks Hunter's remaining searches first; local cap 20 of 25/month; cached 90 days |

- An app only counts if its **developer** matches the company (legal-entity names are in
  `APP_DEVELOPER_ALIASES` in `config.py`). A look-alike app with the same title is ignored.
- The Play band read from the store replaces one read off a web page. It is still only a
  **ceiling**, used by the same rules as before. Ratings and review counts never decide a verdict.
- Hunter's answer is shown as-is: its score, whether the address was found on a page or inferred
  from a pattern, and its verification status. No email means none is shown; we never build one.
  Nothing is sent. Emails go into the export's "Contact email" and "Email source" columns.
- Tavily results go to Claude **without** web access, and the same URL check applies.
- **Top-N bar** (in code, `pipeline/rank.py`; not shown in the UI): PASS if the company's own app
  is in the top N of the chart; FAIL if lower; NO DATA if there is no chart. A rank is download
  momentum, never a user figure.
- Usage counts and cached answers live in `data/cache/integrations/`, which is in `.gitignore`
  (it holds work emails).
- Check every source live, with keys never printed and no Hunter credit used:

```bash
.venv/bin/python scripts/check_integrations.py
```

---

## 4. Three-minute demo script

**Before you start:** run the app and leave the bar at 5,000,000. The gate runs as soon as the page loads; there is no Run button.
Have the Scale Gate tab ready.

| Time | Show | Say |
|---|---|---|
| 0:00 | Headline "Which BFSI apps clear the bar?"; point to the footer line "filters, not audited figures" | "RevRag sells AI relationship managers to banks and fintechs. Only big apps are worth it, so Scale Gate checks 12 companies against a 5M monthly-active bar, using public evidence only." |
| 0:20 | **Scale Gate tab**: the "8 of 12 pass" line and the company list | "Each row is a company's best public figure against the 5M bar, with a link to its source. Notice the metric names: Paytm reports *monthly transacting users*, Angel One reports *NSE active clients*. We never relabel them as MAU." |
| 0:40 | **Clean pass:** PhonePe row; then **Evidence** → Sources disagree | "PhonePe passes easily, 301M MAU from its IPO filing. A newer report says 237.75M, so we show both side by side instead of quietly picking one." |
| 0:55 | **Marginal pass:** Angel One | "Angel One just clears the bar: 6.998M NSE active clients, Medium confidence because it's exchange data, not an app MAU." |
| 1:05 | **Fail:** red bars, then **Why 4 were rejected** | "AU Small Finance Bank has 1.94M MAU and Star Health about 1.7M: great ICP fit, but too small. Every rejection has a reason and a source." |
| 1:20 | **No data:** South Indian Bank | "South Indian Bank only shows a Play Store band of 5M+. Installs aren't users. Even our 10% floor gives 0.5M, so it's rejected as *no public data*. We never pass on paper fit." |
| 1:35 | **Bar flip:** click the **1M** chip under the input card | "If RevRag lowers the bar to 1M, AU SFB and Star Health flip to PASS instantly. The bar is a business decision, not hard-coded." Then click **5M** to set it back. |
| 1:50 | **Shortlist tab**: accounts ranked by fit score | "Passes are ranked by a 100-point score, not by size. Paytm is bigger than SBI but ranks lower: it now sells competing AI agents, so it's routed **Partner/Competitor**. PhonePe and Bajaj are existing customers, so they're **Expansion**, with no cold email." |
| 2:10 | **No contact:** ICICI Bank card | "ICICI passes on scale, but its digital head left in October. We don't invent a name: it says *No public contact found* and tells you how to find one. The draft is addressed to the role." |
| 2:25 | SBI card → open **Score breakdown**, then the draft | "Each point has its evidence. The draft is under 90 words, opens with a dated fact (YONO 2.0), says *likely*, never claims a problem, and asks for one 20-minute call. The red banner: draft, not sent, human review required." |
| 2:45 | **Export tab** → Download XLSX | "One CRM-ready table with sources, verdicts, scores, drafts and review status. Nothing is sent automatically. A human approves every message." |

**Backup lines if asked:**
- *"What if a company isn't in your list?"* → type it in **Add a company**: show Kotak (loads from cache, no Claude key needed). "No public active-user figure. The Play Store band is 50M+, so our 10% floor is 5M: a **Low-confidence** pass, exactly at the bar. Raise the bar to 10M and it drops out."
- *"Where do the numbers come from?"* → Scale Gate tab → "All evidence collected" expander.
- *"Groww?"* → Passes with 16.7M active users, but gets −10 because it already uses Ringg AI for voice.

---

## 5. Project map

```
app.py                  Streamlit UI (3 tabs: Scale Gate, Shortlist, Export)
ui.py                   Styling only: layout, colour tokens, dark mode, strip and diagram helpers
charts.py               Verdict colours and chart helpers (charts are not shown in the minimal UI)
config.py               Bar, ICP, routing lists, labels: edit here
models.py               Data shapes + validation (drop unsourced items)
data/seed_accounts.json Pre-researched evidence (Dec 2026), every figure with source + date
data/cache/             Live research results
pipeline/scale.py       Proxy ranking, confidence, ceiling/floor, PASS/FAIL
pipeline/routing.py     Expansion / Partner-Competitor / New logo, incumbent penalty
pipeline/contacts.py    Contact choice, "not found" advice, "likely" priorities
pipeline/scoring.py     100-point rubric, signal types and tiers
pipeline/outreach.py    Template drafts, optional polish (Claude, else Gemini) with fact check
pipeline/shortlist.py   Puts the pipeline together, ranks by score
pipeline/research.py    Live mode: Claude + web search (Tavily fallback), store data, validation, cache
integrations/           Google Play, App Store, Hunter, Tavily, SerpApi, Gemini: keys, cache, quota caps
pipeline/rank.py        Top-N bar: chart position per company
scripts/check_integrations.py  Live check of every outside source
pipeline/export.py      CRM CSV / XLSX
tests/                  62 offline tests (no network; real keys hidden)
```

## 6. Known limits (say these before a judge does)

- Seed figures were gathered in December 2026 and some are old (SBI's 54M MAU is from Feb 2022).
  **Re-check install bands and contacts live; roles and figures change.**
- The Top-N bar (code only) uses one Google Play chart (Finance, India; up to 50 apps). Insurers and banks
  may sit in other charts, and a chart moves daily.
- Contacts need LinkedIn verification before use; live contacts with old sources are flagged.
- The 10% install floor is our own heuristic, always labelled Low confidence.
- `google-play-scraper` is unofficial and can break when Google changes the page; failures show
  as a note and never block research.
