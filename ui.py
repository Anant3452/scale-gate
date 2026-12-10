"""
Look and feel: a modern product page. Off-white background, slim top bar, centred headline
with one italic serif word, one white input card, sample chips, quiet footer. One purple accent.
Every colour is a token on :root, so dark mode only has to swap the tokens.
Only styling lives here; no logic.
"""
import html

import streamlit as st

LIGHT = """
  --bg: #FAFAF9; --surface: #FFFFFF; --surface-2: #F1F1EF; --line: #E7E5E4;
  --text: #1C1917; --muted: #78716C; --faint: #A8A29E; --accent: #6D4AFF;
  --raised: #FFFFFF; --input: #FFFFFF;
  --pass: #1A7F37; --fail: #D1453B; --nodata: #A8A29E;
  --glow-1: rgba(109,74,255,0.20); --glow-2: rgba(56,189,248,0.16); --grad-a: #6D4AFF; --grad-b: #38BDF8;
  --frame: #E7E5E4; --mark: #C4C0BC; --shadow: 0 1px 2px rgba(28,25,23,0.05), 0 4px 16px rgba(28,25,23,0.05);
"""
DARK = """
  --bg: #0F0F0F; --surface: #161616; --surface-2: #1F1F1F; --line: #2A2A2A;
  --text: #F5F5F4; --muted: #A8A29E; --faint: #78716C; --accent: #A08BFF;
  --raised: #333333; --input: #161616;
  --pass: #3FB950; --fail: #F47067; --nodata: #78716C;
  --glow-1: rgba(124,92,255,0.38); --glow-2: rgba(56,189,248,0.22); --grad-a: #A08BFF; --grad-b: #7DD3FC;
  --frame: #262626; --mark: #4A4A4A; --shadow: 0 1px 2px rgba(0,0,0,0.4), 0 4px 16px rgba(0,0,0,0.3);
"""

BASE = """
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@1&display=swap');
/* Type: Apple's system font first */
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp button, .stApp input, .stApp textarea, .stApp summary, [data-testid="stMetricValue"] {
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Inter", "Segoe UI", sans-serif !important;
  -webkit-font-smoothing: antialiased;
}
.stApp { background: var(--bg); color: var(--text); }
.stApp p, .stApp li, .stApp label, .stApp span, .stApp summary, .stApp h1, .stApp h2,
.stApp h3, .stApp h4 { color: var(--text); }
.block-container { padding-top: 1.2rem; padding-bottom: 4rem; max-width: 1120px; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stHeaderActionElements"] { display: none; }

/* Top bar */
.sg-brand { display: flex; align-items: center; gap: 0.6rem; }
.sg-mark { width: 30px; height: 30px; border-radius: 8px; background: var(--text); color: var(--bg);
  display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 0.95rem; }
.stApp .sg-brand-name { font-weight: 600 !important; font-size: 1.05rem !important; margin: 0; }

/* Hero: soft glow, hairline frame with + marks at the corners */
.sg-hero { position: relative; text-align: center; padding: 5rem 1rem 2.6rem 1rem; margin-top: 1.2rem;
  border-left: 1px solid var(--frame); border-right: 1px solid var(--frame);
  border-bottom: 1px solid var(--frame); isolation: isolate; }
.sg-hero::before { content: ""; position: absolute; inset: 0; z-index: -1; pointer-events: none;
  background: radial-gradient(ellipse 55% 60% at 50% 72%, var(--glow-1), transparent 70%),
              radial-gradient(ellipse 35% 40% at 62% 80%, var(--glow-2), transparent 70%); }
.sg-plus { position: absolute; width: 21px; height: 21px; pointer-events: none; }
.sg-plus::before, .sg-plus::after { content: ""; position: absolute; background: var(--mark); }
.sg-plus::before { left: 10px; top: 0; width: 1px; height: 21px; }
.sg-plus::after { top: 10px; left: 0; height: 1px; width: 21px; }
.sg-plus.bl { left: -11px; bottom: -11px; } .sg-plus.br { right: -11px; bottom: -11px; }
.stApp .sg-badge { display: inline-flex; align-items: center; gap: 0.5rem; padding: 0.35rem 0.95rem;
  border: 1px solid var(--line); border-radius: 999px; background: var(--surface); box-shadow: var(--shadow);
  font-size: 0.85rem !important; color: var(--text) !important; margin-bottom: 1.6rem; }
.sg-badge i { width: 7px; height: 7px; border-radius: 50%; background: var(--pass); display: inline-block;
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--pass) 25%, transparent); }
.stApp .sg-grad { background: linear-gradient(90deg, var(--grad-a), var(--grad-b));
  -webkit-background-clip: text; background-clip: text; color: transparent !important;
  -webkit-text-fill-color: transparent; }
.stApp .sg-hero h1 { font-size: 4rem !important; font-weight: 700 !important; letter-spacing: -0.045em;
  line-height: 1.05; margin: 0; padding: 0; color: var(--text); }
.stApp .sg-hero h1 em { font-family: 'Instrument Serif', Georgia, serif !important; font-style: italic;
  font-weight: 400; letter-spacing: -0.01em; padding-right: 0.08em;
  background: linear-gradient(90deg, var(--grad-a), var(--grad-b)); -webkit-background-clip: text;
  background-clip: text; color: transparent !important; -webkit-text-fill-color: transparent; }
.stApp .sg-hero p { font-size: 1.2rem !important; color: var(--muted) !important; max-width: 640px;
  margin: 1.1rem auto 0 auto; line-height: 1.5; }
.stApp .sg-hero .sg-note { font-size: 0.82rem !important; color: var(--faint) !important; margin-top: 0.7rem;
  max-width: none; }

/* The one input card */
.st-key-control_card { max-width: 900px; margin: 0 auto; background: var(--surface) !important;
  border: 1px solid var(--line) !important; border-radius: 18px !important; box-shadow: var(--shadow);
  padding: 1.1rem 1.3rem !important; }

/* Sample chips under the card */
.sg-chips-label { text-align: right; padding-top: 0.45rem; }
.stApp .sg-chips-label p { color: var(--muted) !important; font-size: 0.95rem !important; }
.st-key-bar_preset [data-testid="stButtonGroup"] [role="radiogroup"],
.st-key-bar_preset [role="radiogroup"] { background: transparent !important; padding: 0; gap: 0.5rem; }
.st-key-bar_preset [data-testid="stButtonGroup"] [role="radio"] { background: var(--surface) !important; border: 1px solid var(--line) !important;
  border-radius: 999px !important; padding: 0.3rem 0.95rem !important; box-shadow: none !important;
  color: var(--text) !important; }
.st-key-bar_preset [data-testid="stButtonGroup"] [role="radio"][aria-checked="true"]
  { border-color: var(--accent) !important; color: var(--accent) !important; }
.st-key-bar_preset [data-testid="stButtonGroup"] [role="radio"] p { color: inherit !important; }
.st-key-results { margin-top: 2.5rem; }

/* Section headings: small, quiet */
.stApp h3 { font-size: 1.05rem !important; font-weight: 600; letter-spacing: -0.01em;
  margin: 2rem 0 0.4rem 0; }
[data-testid="stCaptionContainer"] p, .stApp small { color: var(--muted) !important; }

/* Tabs as an Apple segmented control */
[data-testid="stTabs"] { margin-top: 1.2rem; }
[data-testid="stTabs"] [role="tablist"] { background: var(--surface-2); border-radius: 10px;
  padding: 3px; gap: 2px; width: fit-content; border: none !important; box-shadow: none !important; }
[data-testid="stTabs"] [role="tablist"]::after, [data-testid="stTabs"] [role="tablist"]::before,
[data-testid="stTab"]::after, [data-testid="stTab"]::before { display: none !important; }
[data-testid="stTabs"] .react-aria-SelectionIndicator { display: none !important; }
[data-testid="stTab"] { padding: 0.35rem 1rem !important; border-radius: 8px; border: none !important;
  margin: 0 !important; height: auto !important; }
[data-testid="stTab"] p { font-size: 0.9rem !important; font-weight: 500; color: var(--muted) !important; }
[data-testid="stTab"][aria-selected="true"] { background: var(--raised); box-shadow: var(--shadow); }
[data-testid="stTab"][aria-selected="true"] p { color: var(--text) !important; }
[data-testid="stTabs"] [role="tabpanel"] { padding-top: 1.6rem; }

/* Stat tiles: soft grey, no borders */
[data-testid="stMetric"] { background: var(--surface); border: 1px solid var(--line); border-radius: 14px;
  padding: 1rem 1.2rem; }
[data-testid="stMetricLabel"] p { font-size: 0.8rem !important; color: var(--muted) !important;
  font-weight: 500; }
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * { font-size: 1.9rem !important;
  font-weight: 600 !important; letter-spacing: -0.02em; color: var(--text) !important; }
[data-testid="stColumn"]:has(.sg-accent-next) [data-testid="stMetricValue"],
[data-testid="stColumn"]:has(.sg-accent-next) [data-testid="stMetricValue"] * { color: var(--accent) !important; }
[data-testid="stElementContainer"]:has(.sg-accent-next) { display: none; }

/* Inputs */
.stApp input, .stApp textarea { background: var(--input) !important; color: var(--text) !important; }
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"],
[data-baseweb="select"] > div { background: var(--input) !important; border-color: var(--line) !important;
  border-radius: 9px !important; }
[data-testid="stNumberInputStepDown"], [data-testid="stNumberInputStepUp"]
  { background: var(--input) !important; color: var(--text) !important; }

/* Buttons */
.stButton button, .stDownloadButton button { border-radius: 9px; font-weight: 500;
  background: var(--surface); color: var(--text); border: 1px solid var(--line); box-shadow: none; }
.stButton button:hover, .stDownloadButton button:hover { background: var(--surface-2);
  color: var(--text); border-color: var(--line); }
.stButton button[kind="primary"] { background: var(--text); color: var(--bg); border-color: var(--text); }
.stButton button p, .stDownloadButton button p { color: inherit !important; }

/* Theme button: a plain icon, top right */
.st-key-theme_btn { display: flex; justify-content: flex-start; }
.st-key-theme_btn button { background: transparent !important; border: none !important;
  color: var(--muted) !important; padding: 0.3rem !important; min-height: 0; }
.st-key-theme_btn button:hover { color: var(--text) !important; background: var(--surface) !important;
  border-radius: 8px; }
.st-key-theme_btn button span { font-size: 1.3rem !important; color: inherit !important; }

/* Control row: quiet labels, Seed/Live as a segmented control, Filters as a soft button */
.stApp [data-testid="stWidgetLabel"] p { font-size: 0.78rem !important; color: var(--muted) !important;
  font-weight: 500; }
[data-testid="stButtonGroup"] [role="radiogroup"] { background: var(--surface-2); border-radius: 10px;
  padding: 3px; gap: 2px; width: fit-content; }
[data-testid="stButtonGroup"] [role="radio"] { border: none !important; border-radius: 8px !important;
  background: transparent !important; color: var(--muted) !important; box-shadow: none !important;
  padding: 0.3rem 1rem !important; min-height: 0 !important; }
[data-testid="stButtonGroup"] [role="radio"][aria-checked="true"] { background: var(--raised) !important;
  color: var(--text) !important; box-shadow: var(--shadow) !important; }
[data-testid="stButtonGroup"] [role="radio"] p { color: inherit !important; font-weight: 500; }
[data-testid="stPopover"] button { background: var(--surface); border: 1px solid var(--line);
  border-radius: 9px; color: var(--text); }
[data-testid="stPopoverBody"] { background: var(--bg); }
[data-testid="stSidebarCollapsedControl"], [data-testid="stSidebar"] { display: none; }

/* Expanders and cards: soft surfaces */
[data-testid="stExpander"] details { border: 1px solid var(--line) !important; background: var(--surface);
  border-radius: 12px; }
[data-testid="stExpander"] summary:hover { color: var(--text); }
[data-testid="stVerticalBlockBorderWrapper"] { border: 1px solid var(--line) !important;
  border-radius: 16px !important; background: var(--surface); padding: 0.6rem 0.4rem; }

/* Tables */
[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; border: 1px solid var(--line); }


/* Small route / status pills */
.stApp .sg-pill { display: inline-block; font-size: 0.75rem !important; font-weight: 500; padding: 0.15rem 0.6rem;
  border-radius: 999px; background: var(--surface-2); color: var(--muted) !important; vertical-align: middle;
  margin-left: 0.5rem; }
.stApp .sg-card-title { font-size: 1.15rem !important; font-weight: 600 !important; letter-spacing: -0.015em; color: var(--text);
  margin: 0; }
.stApp .sg-rank { color: var(--faint) !important; font-weight: 500; margin-right: 0.35rem; }

/* Verdict strip: one proportional bar instead of four number tiles */
.sg-strip { background: var(--surface); border: 1px solid var(--line); border-radius: 16px;
  padding: 1.2rem 1.4rem; margin-bottom: 1.4rem; }
.stApp .sg-strip-head { font-size: 1rem !important; color: var(--muted) !important; margin: 0 0 0.8rem 0; }
.stApp .sg-strip-head b { font-size: 2rem; font-weight: 650; letter-spacing: -0.03em; color: var(--accent);
  margin-right: 0.35rem; }
.sg-bar { display: flex; height: 12px; border-radius: 999px; overflow: hidden; gap: 3px; }
.sg-bar span { display: block; border-radius: 999px; }
.sg-legend { display: flex; gap: 1.4rem; margin-top: 0.75rem; flex-wrap: wrap; }
.stApp .sg-legend span { font-size: 0.85rem !important; color: var(--muted) !important; }
.stApp .sg-legend b { color: var(--text) !important; font-weight: 600; margin-left: 0.2rem; }
.sg-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 0.4rem;
  vertical-align: middle; }

/* Compact rows (rejections, conflicts) */
.sg-rows { display: flex; flex-direction: column; gap: 0.15rem; }
.sg-row { display: flex; gap: 0.8rem; align-items: baseline; padding: 0.55rem 0;
  border-bottom: 1px solid var(--line); }
.sg-row:last-child { border-bottom: none; }
.stApp .sg-row .sg-co { font-weight: 600; color: var(--text) !important; min-width: 190px; font-size: 0.92rem !important; }
.stApp .sg-row .sg-why { color: var(--muted) !important; font-size: 0.88rem !important; flex: 1; }
.stApp .sg-row a { color: var(--accent) !important; font-size: 0.85rem !important; text-decoration: none;
  white-space: nowrap; }
.stApp .sg-tag { font-size: 0.7rem !important; font-weight: 600; padding: 0.1rem 0.5rem; border-radius: 999px;
  border: 1px solid currentColor; white-space: nowrap; }

/* Flow diagram (How it works) */
.sg-flow { display: flex; align-items: stretch; gap: 0.5rem; flex-wrap: wrap; margin: 0.6rem 0 0.4rem 0; }
.sg-step { flex: 1 1 160px; background: var(--surface); border: 1px solid var(--line); border-radius: 14px;
  padding: 0.9rem 1rem; display: flex; flex-direction: column; gap: 0.35rem; }
.stApp .sg-step .sg-num { width: 24px; height: 24px; border-radius: 50%; background: var(--surface-2);
  color: var(--muted) !important; font-size: 0.75rem !important; font-weight: 600; display: flex;
  align-items: center; justify-content: center; }
.stApp .sg-step .sg-t { font-weight: 600; font-size: 0.92rem !important; color: var(--text) !important; }
.stApp .sg-step .sg-d { font-size: 0.8rem !important; color: var(--muted) !important; flex: 1; }
.stApp .sg-arrow { align-self: center; color: var(--faint) !important; font-size: 1.1rem !important; }
.sg-chain { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem; margin: 0.5rem 0; }
.stApp .sg-chain span.sg-link { font-size: 0.82rem !important; padding: 0.25rem 0.7rem; border-radius: 999px;
  background: var(--surface); border: 1px solid var(--line); color: var(--text) !important; }
.stApp .sg-chain .sg-arrow { font-size: 0.85rem !important; }
.stApp .sg-chain .sg-end { font-size: 0.75rem !important; color: var(--faint) !important; }
.sg-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 0.7rem;
  margin: 0.5rem 0; }
.sg-card { background: var(--surface); border: 1px solid var(--line); border-radius: 14px; padding: 1rem 1.1rem; }
.stApp .sg-card .sg-ic { font-size: 1.3rem !important; line-height: 1; margin-bottom: 0.5rem; display: block;
  color: var(--accent) !important; }
.stApp .sg-card .sg-t { font-weight: 600; font-size: 0.95rem !important; color: var(--text) !important; display: block; }
.stApp .sg-card .sg-d { font-size: 0.82rem !important; color: var(--muted) !important; display: block;
  margin-top: 0.25rem; }

/* Company grid: a bordered wall of the companies checked (names only, never logos) */
.sg-wall { display: grid; grid-template-columns: 1.3fr 3fr; margin-top: 1.6rem; border-top: 1px solid var(--frame); border-left: 1px solid var(--frame);
  border-right: 1px solid var(--frame); border-bottom: 1px solid var(--frame); position: relative; }
.sg-wall-intro { display: flex; flex-direction: column; justify-content: center; padding: 1.5rem 1.6rem;
  border-right: 1px solid var(--frame); }
.stApp .sg-wall-intro p { margin: 0; color: var(--muted) !important; font-size: 0.95rem !important; line-height: 1.45; }
.stApp .sg-wall-intro b { font-weight: 600; }
.sg-cells { display: grid; grid-template-columns: repeat(4, 1fr); }
.sg-cell { padding: 1.05rem 1.1rem; border-right: 1px solid var(--frame); border-bottom: 1px solid var(--frame);
  display: flex; flex-direction: column; gap: 0.25rem; transition: background 0.2s; }
.sg-cell:nth-child(4n) { border-right: none; }
.sg-cell:nth-last-child(-n+4):nth-child(4n+1), .sg-cell:nth-last-child(-n+4):nth-child(4n+1) ~ .sg-cell
  { border-bottom: none; }
.sg-cell:hover { background: var(--surface); }
.stApp .sg-cell .sg-cn { font-weight: 600; font-size: 0.92rem !important; color: var(--text) !important;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.stApp .sg-cell .sg-cv { font-size: 0.78rem !important; color: var(--muted) !important; }
.sg-wall .sg-plus.bl { left: -11px; bottom: -11px; } .sg-wall .sg-plus.br { right: -11px; bottom: -11px; }
@media (max-width: 800px) { .sg-wall { grid-template-columns: 1fr; } .sg-cells { grid-template-columns: repeat(2, 1fr); }
  .sg-wall-intro { border-right: none; border-bottom: 1px solid var(--frame); } }

/* Section headings with one gradient phrase */
.stApp .sg-h { font-size: 1.35rem !important; font-weight: 650; letter-spacing: -0.025em; margin: 2.2rem 0 0.6rem 0;
  color: var(--text) !important; }

/* Active tab: a faint dotted shimmer, like a scan line */
@keyframes sg-shimmer { from { background-position: 0 0; } to { background-position: 24px 0; } }
[data-testid="stTab"][aria-selected="true"] {
  background-image: radial-gradient(color-mix(in srgb, var(--accent) 22%, transparent) 1px, transparent 1.2px);
  background-size: 6px 6px; animation: sg-shimmer 2.4s linear infinite; }
@media (prefers-reduced-motion: reduce) { [data-testid="stTab"][aria-selected="true"] { animation: none; } }

/* Footer */
.stApp .sg-footer, .stApp .sg-footer * { color: var(--faint) !important; font-size: 0.78rem !important; }
.sg-footer { display: flex; justify-content: space-between; gap: 1rem; padding-top: 1.2rem;
  margin-top: 4rem; }
"""

DARK_EXTRA = """
/* Dark only: alert boxes keep their meaning but stay readable (the draft banner must be) */
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) { background: #3A1720 !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) { background: #3A2E12 !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) { background: #13263F !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) { background: #133A26 !important; }
[data-testid="stAlertContainer"] p { color: #F1F1F6 !important; }
/* Tables are drawn on a canvas, so CSS colours can't reach them: invert them instead. */
[data-testid="stDataFrame"] { filter: invert(0.9) hue-rotate(180deg); border-color: #DDD; }
"""


def inject_css(dark=False):
    tokens = DARK if dark else LIGHT
    css = f"<style>:root {{{tokens}}}\n{BASE}\n{DARK_EXTRA if dark else ''}</style>"
    st.markdown(css, unsafe_allow_html=True)


def nav_brand():
    st.markdown('<div class="sg-brand"><div class="sg-mark">S</div>'
                '<p class="sg-brand-name">Scale Gate</p></div>', unsafe_allow_html=True)


PLUS = '<span class="sg-plus bl"></span><span class="sg-plus br"></span>'


def hero(before, accent, subtitle, note, badge=""):
    badge_html = f'<span class="sg-badge"><i></i>{badge}</span>' if badge else ""
    st.markdown(f'<div class="sg-hero">{badge_html}<h1>{before} <em>{accent}</em></h1><p>{subtitle}</p>'
                f'<p class="sg-note">{note}</p>{PLUS}</div>', unsafe_allow_html=True)


def chips_label(text):
    st.markdown(f'<div class="sg-chips-label"><p>{text}</p></div>', unsafe_allow_html=True)


def accent_metric(col, label, value):
    """A metric whose number uses the accent colour: only for the numbers that matter most."""
    with col:
        st.markdown('<div class="sg-accent-next"></div>', unsafe_allow_html=True)
        st.metric(label, value)


def card_title(rank, company, route):
    st.markdown(f'<p class="sg-card-title"><span class="sg-rank">{rank}</span>{company}'
                f'<span class="sg-pill">{route}</span></p>', unsafe_allow_html=True)


def footer(left, right):
    st.markdown(f'<div class="sg-footer"><span>{left}</span><span>{right}</span></div>',
                unsafe_allow_html=True)


VERDICT_VAR = {"PASS": "var(--pass)", "FAIL": "var(--fail)", "NO DATA": "var(--nodata)",
               "READY": "var(--pass)", "NEEDS KEY": "var(--nodata)"}


def _esc(text):
    return html.escape(str(text), quote=True)


def verdict_strip(counts, bar_label):
    """One proportional bar: PASS, FAIL and NO DATA shares, with the counts underneath."""
    total = sum(counts.values()) or 1
    segs = "".join(f'<span style="flex:{n};background:{VERDICT_VAR[v]}"></span>'
                   for v, n in counts.items() if n)
    legend = "".join(f'<span><i class="sg-dot" style="background:{VERDICT_VAR[v]}"></i>{v}<b>{n}</b></span>'
                     for v, n in counts.items())
    st.markdown(f'<div class="sg-strip"><p class="sg-strip-head"><b>{counts.get("PASS", 0)}</b>'
                f'of {total} companies pass at {_esc(bar_label)}</p><div class="sg-bar">{segs}</div>'
                f'<div class="sg-legend">{legend}</div></div>', unsafe_allow_html=True)


def tag(verdict):
    return f'<span class="sg-tag" style="color:{VERDICT_VAR.get(verdict, "var(--muted)")}">{_esc(verdict)}</span>'


def rows(items):
    """items: (company, tag_html, text, url or None). Compact one-line rows."""
    out = []
    for company, tag_html, text, url in items:
        link = f'<a href="{_esc(url)}" target="_blank">Source ↗</a>' if url else ""
        out.append(f'<div class="sg-row"><span class="sg-co">{_esc(company)}</span>{tag_html}'
                   f'<span class="sg-why">{_esc(text)}</span>{link}</div>')
    st.markdown(f'<div class="sg-rows">{"".join(out)}</div>', unsafe_allow_html=True)


def flow(steps):
    """steps: (title, detail, verdict). Numbered cards joined by arrows."""
    parts = []
    for i, (title, detail, verdict) in enumerate(steps, start=1):
        if i > 1:
            parts.append('<span class="sg-arrow">→</span>')
        tags = " ".join(tag(v.strip()) for v in verdict.split("/"))
        parts.append(f'<div class="sg-step"><span class="sg-num">{i}</span><span class="sg-t">{_esc(title)}</span>'
                     f'<span class="sg-d">{_esc(detail)}</span><div>{tags}</div></div>')
    st.markdown(f'<div class="sg-flow">{"".join(parts)}</div>', unsafe_allow_html=True)


def chain(items, start, end):
    """A ranked chain of chips: most trusted on the left."""
    links = '<span class="sg-arrow">›</span>'.join(f'<span class="sg-link">{_esc(t)}</span>' for t in items)
    st.markdown(f'<div class="sg-chain"><span class="sg-end">{_esc(start)}</span>{links}'
                f'<span class="sg-end">{_esc(end)}</span></div>', unsafe_allow_html=True)


def cards(items):
    """items: (icon, title, detail). A grid of small cards."""
    body = "".join(f'<div class="sg-card"><span class="sg-ic">{icon}</span><span class="sg-t">{_esc(t)}</span>'
                   f'<span class="sg-d">{_esc(d)}</span></div>' for icon, t, d in items)
    st.markdown(f'<div class="sg-cards">{body}</div>', unsafe_allow_html=True)


def heading(before, accent=""):
    """A section heading whose last phrase uses the gradient."""
    grad = f' <span class="sg-grad">{_esc(accent)}</span>' if accent else ""
    st.markdown(f'<p class="sg-h">{_esc(before)}{grad}</p>', unsafe_allow_html=True)


def company_wall(intro_html, cells):
    """cells: (company, verdict, figure text). Names only; a dot shows the verdict."""
    body = "".join(
        f'<div class="sg-cell" title="{_esc(c)}: {_esc(v)}"><span class="sg-cn">{_esc(c)}</span>'
        f'<span class="sg-cv"><i class="sg-dot" style="background:{VERDICT_VAR.get(v, "var(--muted)")}"></i>'
        f'{_esc(v)} · {_esc(fig)}</span></div>' for c, v, fig in cells)
    st.markdown(f'<div class="sg-wall"><div class="sg-wall-intro">{intro_html}</div>'
                f'<div class="sg-cells">{body}</div>{PLUS}</div>', unsafe_allow_html=True)
