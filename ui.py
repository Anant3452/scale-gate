"""
Look and feel: a quiet, Apple/Notion-style tool layout.
System font, generous spacing, soft grey surfaces instead of borders, one purple accent.
Every colour is a token on :root, so dark mode only has to swap the tokens.
Only styling lives here; no logic.
"""
import streamlit as st

LIGHT = """
  --bg: #FFFFFF; --surface: #F7F7F8; --surface-2: #EFEFF1; --line: #E8E8EC;
  --text: #1D1D1F; --muted: #6E6E73; --faint: #A1A1A6; --accent: #6D4AFF;
  --input: #FFFFFF; --shadow: 0 1px 2px rgba(0,0,0,0.06), 0 1px 1px rgba(0,0,0,0.03);
"""
DARK = """
  --bg: #111113; --surface: #1A1A1D; --surface-2: #232327; --line: #2A2A2F;
  --text: #F5F5F7; --muted: #A1A1A6; --faint: #6E6E73; --accent: #9B85FF;
  --input: #1A1A1D; --shadow: 0 1px 2px rgba(0,0,0,0.5);
"""

BASE = """
/* Type: Apple's system font first */
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp button, .stApp input, .stApp textarea, .stApp summary, [data-testid="stMetricValue"] {
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Inter", "Segoe UI", sans-serif !important;
  -webkit-font-smoothing: antialiased;
}
.stApp { background: var(--bg); color: var(--text); }
.stApp p, .stApp li, .stApp label, .stApp span, .stApp summary, .stApp h1, .stApp h2,
.stApp h3, .stApp h4 { color: var(--text); }
.block-container { padding-top: 3rem; padding-bottom: 4rem; max-width: 1120px; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stHeaderActionElements"] { display: none; }

/* Header */
.stApp .sg-title { font-size: 2.5rem !important; font-weight: 700 !important; letter-spacing: -0.035em; line-height: 1.1;
  color: var(--text); margin: 0; }
.stApp .sg-sub { font-size: 1.05rem !important; color: var(--muted) !important; margin: 0.5rem 0 0 0; max-width: 680px;
  line-height: 1.5; }
.stApp .sg-note { font-size: 0.82rem !important; color: var(--faint) !important; margin: 0.6rem 0 1.4rem 0; }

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
[data-testid="stTab"][aria-selected="true"] { background: var(--bg); box-shadow: var(--shadow); }
[data-testid="stTab"][aria-selected="true"] p { color: var(--text) !important; }
[data-testid="stTabs"] [role="tabpanel"] { padding-top: 1.6rem; }

/* Stat tiles: soft grey, no borders */
[data-testid="stMetric"] { background: var(--surface); border-radius: 14px; padding: 1rem 1.2rem; }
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
.st-key-theme_btn { display: flex; justify-content: flex-end; padding-top: 0.4rem; }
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
[data-testid="stButtonGroup"] [role="radio"][aria-checked="true"] { background: var(--bg) !important;
  color: var(--text) !important; box-shadow: var(--shadow) !important; }
[data-testid="stButtonGroup"] [role="radio"] p { color: inherit !important; font-weight: 500; }
[data-testid="stPopover"] button { background: var(--surface); border: 1px solid var(--line);
  border-radius: 9px; color: var(--text); }
[data-testid="stPopoverBody"] { background: var(--bg); }
[data-testid="stSidebarCollapsedControl"], [data-testid="stSidebar"] { display: none; }

/* Expanders and cards: soft surfaces */
[data-testid="stExpander"] details { border: none !important; background: var(--surface);
  border-radius: 12px; }
[data-testid="stExpander"] summary:hover { color: var(--text); }
[data-testid="stVerticalBlockBorderWrapper"] { border: 1px solid var(--line) !important;
  border-radius: 16px !important; background: var(--bg); padding: 0.6rem 0.4rem; }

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
.sg-footer { padding-top: 1.2rem; margin-top: 3rem;
  border-top: 1px solid var(--line); }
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


def header(subtitle, note):
    st.markdown(f'<p class="sg-title">Scale Gate</p><p class="sg-sub">{subtitle}</p>'
                f'<p class="sg-note">{note}</p>', unsafe_allow_html=True)


def accent_metric(col, label, value):
    """A metric whose number uses the accent colour: only for the numbers that matter most."""
    with col:
        st.markdown('<div class="sg-accent-next"></div>', unsafe_allow_html=True)
        st.metric(label, value)


def card_title(rank, company, route):
    st.markdown(f'<p class="sg-card-title"><span class="sg-rank">{rank}</span>{company}'
                f'<span class="sg-pill">{route}</span></p>', unsafe_allow_html=True)


def footer(text):
    st.markdown(f'<div class="sg-footer">{text}</div>', unsafe_allow_html=True)
