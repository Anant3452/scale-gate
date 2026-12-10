"""
Look and feel: a calm, minimal tool layout. White page, dark text, one purple accent
used only for key numbers and the active tab. Only styling lives here; no logic.
"""
import streamlit as st

PURPLE = "#6D4AFF"
NAVY = "#0F172A"
SLATE = "#64748B"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp button, .stApp input, .stApp textarea, .stApp div[data-testid="stMetricValue"] {{
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
}}
.block-container {{ padding-top: 2.5rem; max-width: 1200px; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stHeaderActionElements"] {{ display: none; }}   /* heading link icons */

/* Header */
.sg-title {{ font-size: 1.9rem; font-weight: 700; color: {NAVY}; letter-spacing: -0.02em; margin: 0; }}
.sg-title span {{ color: {PURPLE}; }}
.sg-sub {{ color: {SLATE}; font-size: 1rem; margin: 0.25rem 0 0 0; }}
.sg-note {{ color: {SLATE}; font-size: 0.85rem; margin: 0.35rem 0 0.6rem 0; }}

/* Plain, small section headings */
.stApp h3 {{ font-size: 1.1rem; font-weight: 600; margin-top: 1.2rem; }}

/* Metrics: no boxes, just a label and a number; purple only where we ask for it */
[data-testid="stMetricValue"] {{ font-size: 1.9rem; font-weight: 700; }}
[data-testid="stMetricLabel"] p {{ color: {SLATE}; font-size: 0.85rem; }}
[data-testid="stColumn"]:has(.sg-accent-next) [data-testid="stMetricValue"] {{ color: {PURPLE}; }}
[data-testid="stElementContainer"]:has(.sg-accent-next) {{ display: none; }}

/* Buttons: rounded */
.stButton button, .stDownloadButton button {{ border-radius: 999px; font-weight: 600; }}
.stButton button[kind="primary"] {{ background: {NAVY}; border-color: {NAVY}; }}

/* Theme button: top right */
[data-testid="stColumn"]:has(.st-key-theme_btn) {{ display: flex; justify-content: flex-end; }}
.st-key-theme_btn {{ display: flex; justify-content: flex-end; }}

/* Bordered containers (shortlist cards) */
[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 14px; }}

/* Footer */
.sg-footer {{ color: {SLATE}; font-size: 0.8rem; padding-top: 1rem; margin-top: 2rem;
  border-top: 1px solid #EEEEF3; }}
</style>
"""


DARK_CSS = """
<style>
.stApp, [data-testid="stHeader"] { background: #0D0D14 !important; }
[data-testid="stSidebar"], [data-testid="stSidebarContent"] { background: #14141D !important; }
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp span, .stApp summary, [data-testid="stMetricValue"], .sg-title { color: #E6E6EF; }
.sg-sub, .sg-note, .sg-footer, [data-testid="stMetricLabel"] p, [data-testid="stCaptionContainer"] p
  { color: #9A9AB0 !important; }
.sg-footer { border-top-color: #26263A; }
.stApp input, .stApp textarea, [data-baseweb="input"], [data-baseweb="base-input"],
[data-baseweb="textarea"], [data-baseweb="select"] > div
  { background: #1B1B27 !important; color: #E6E6EF !important; border-color: #2E2E42 !important; }
[data-testid="stExpander"] details, [data-testid="stVerticalBlockBorderWrapper"]
  { border-color: #2E2E42 !important; }
.stButton button[kind="secondary"], .stDownloadButton button
  { background: #1B1B27; color: #E6E6EF; border-color: #2E2E42; }
.stButton button[kind="primary"] { background: #6D4AFF; border-color: #6D4AFF; }
.stTabs [role="tablist"] { border-bottom-color: #26263A; }
.sg-title span, [data-testid="stColumn"]:has(.sg-accent-next) [data-testid="stMetricValue"],
[data-testid="stColumn"]:has(.sg-accent-next) [data-testid="stMetricValue"] * { color: #9B85FF !important; }
[data-testid="stNumberInputStepDown"], [data-testid="stNumberInputStepUp"]
  { background: #1B1B27 !important; color: #E6E6EF !important; }
/* Alert boxes: dark backgrounds that keep their meaning (the draft banner must stay readable) */
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) { background: #3A1720 !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) { background: #3A2E12 !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) { background: #13263F !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) { background: #133A26 !important; }
[data-testid="stAlertContainer"] p { color: #F1F1F6 !important; }
/* Tables are drawn on a canvas, so CSS colours can't reach them: invert them instead. */
[data-testid="stDataFrame"] { filter: invert(0.92) hue-rotate(180deg); }
</style>
"""


def inject_css(dark=False):
    st.markdown(CSS + (DARK_CSS if dark else ""), unsafe_allow_html=True)


def header(subtitle, note):
    st.markdown(f'<p class="sg-title">Scale <span>Gate</span></p>'
                f'<p class="sg-sub">{subtitle}</p><p class="sg-note">{note}</p>',
                unsafe_allow_html=True)


def accent_metric(col, label, value):
    """A metric whose number is purple: used only for the numbers that matter most."""
    with col:
        st.markdown('<div class="sg-accent-next"></div>', unsafe_allow_html=True)
        st.metric(label, value)


def footer(text):
    st.markdown(f'<div class="sg-footer">{text}</div>', unsafe_allow_html=True)
