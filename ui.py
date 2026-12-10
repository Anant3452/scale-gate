"""
Look and feel: a modern product page. Off-white background, slim top bar, centred headline
with one italic serif word, one white input card, sample chips, quiet footer. One purple accent.
Every colour is a token on :root, so dark mode only has to swap the tokens.
Only styling lives here; no logic.
"""
import streamlit as st

LIGHT = """
  --bg: #FAFAF9; --surface: #FFFFFF; --surface-2: #F1F1EF; --line: #E7E5E4;
  --text: #1C1917; --muted: #78716C; --faint: #A8A29E; --accent: #6D4AFF;
  --raised: #FFFFFF; --input: #FFFFFF; --shadow: 0 1px 2px rgba(28,25,23,0.05), 0 4px 16px rgba(28,25,23,0.05);
"""
DARK = """
  --bg: #0F0F0F; --surface: #161616; --surface-2: #1F1F1F; --line: #2A2A2A;
  --text: #F5F5F4; --muted: #A8A29E; --faint: #78716C; --accent: #A08BFF;
  --raised: #333333; --input: #161616; --shadow: 0 1px 2px rgba(0,0,0,0.4), 0 4px 16px rgba(0,0,0,0.3);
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
.sg-navlinks { display: flex; justify-content: flex-end; align-items: center; gap: 0.4rem; }
.stApp .sg-navlinks a { color: var(--muted) !important; text-decoration: none; font-size: 0.95rem;
  display: inline-flex; align-items: center; gap: 0.35rem; }
.stApp .sg-navlinks a:hover { color: var(--text) !important; }

/* Hero */
.sg-hero { text-align: center; padding: 5.5rem 0 2rem 0; }
.stApp .sg-hero h1 { font-size: 4rem !important; font-weight: 700 !important; letter-spacing: -0.045em;
  line-height: 1.05; margin: 0; padding: 0; color: var(--text); }
.stApp .sg-hero h1 em { font-family: 'Instrument Serif', Georgia, serif !important; font-style: italic;
  font-weight: 400; letter-spacing: -0.01em; color: var(--accent) !important; }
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


GITHUB_ICON = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
               'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 22v-4a4.8 '
               '4.8 0 0 0-1-3.5c3 0 6-2 6-5.5.08-1.25-.27-2.48-1-3.5.28-1.15.28-2.35 0-3.5 0 0-1 0-3 '
               '1.5-2.64-.5-5.36-.5-8 0C6 2 5 2 5 2c-.3 1.15-.3 2.35 0 3.5A5.4 5.4 0 0 0 4 9c0 3.5 3 '
               '5.5 6 5.5-.39.49-.68 1.05-.85 1.65-.17.6-.22 1.23-.15 1.85v4"/><path d="M9 18c-4.51 '
               '2-5-2-7-2"/></svg>')


def nav_links(github_url):
    st.markdown(f'<div class="sg-navlinks"><a href="{github_url}" target="_blank">{GITHUB_ICON}GitHub</a>'
                '</div>', unsafe_allow_html=True)


def hero(before, accent, subtitle, note):
    st.markdown(f'<div class="sg-hero"><h1>{before} <em>{accent}</em></h1><p>{subtitle}</p>'
                f'<p class="sg-note">{note}</p></div>', unsafe_allow_html=True)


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
