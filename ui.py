"""
Look and feel, matched to revrag.ai: purple banner, big headline with one purple word,
small pill labels above section titles, rounded cards with large purple numbers,
dark pill-shaped buttons. Only styling lives here; no logic.
"""
import streamlit as st

PURPLE = "#6D4AFF"
NAVY = "#0F172A"
SLATE = "#64748B"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp button,
.stApp input, .stApp textarea, .stApp div[data-testid="stMetricValue"], .sg-banner, .sg-hero, .sg-section {{
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
}}
.block-container {{ padding-top: 3.6rem; max-width: 1280px; }}
[data-testid="stHeader"] {{ background: transparent; }}

/* Announcement banner */
.sg-banner {{
  background: linear-gradient(90deg, #5B2EE0 0%, #7B4DFF 100%); color: #fff;
  text-align: center; padding: 0.7rem 1rem; border-radius: 14px; font-size: 0.95rem;
  margin-bottom: 0.4rem;
}}
.sg-banner b {{ text-decoration: underline; text-underline-offset: 3px; }}

/* Hero */
.sg-hero {{ text-align: center; padding: 2.2rem 0 1.2rem 0;
  background: radial-gradient(ellipse at top, #F3EFFF 0%, rgba(255,255,255,0) 65%); }}
.sg-hero h1 {{ font-size: 3.4rem; line-height: 1.1; font-weight: 600; color: {NAVY};
  letter-spacing: -0.02em; margin: 0; padding: 0; }}
.sg-hero p {{ color: {SLATE}; font-size: 1.15rem; max-width: 760px; margin: 1rem auto 0 auto; }}
.sg-accent {{ color: {PURPLE}; }}

/* Section pill + title */
.sg-section {{ text-align: center; margin: 1.6rem 0 1rem 0; }}
.sg-pill {{ display: inline-block; background: #F3EFFF; border: 1px solid #DCD3FF; color: {PURPLE};
  border-radius: 999px; padding: 0.25rem 0.9rem; font-size: 0.75rem; font-weight: 600;
  letter-spacing: 0.14em; text-transform: uppercase; }}
.sg-section h2 {{ font-size: 2rem; font-weight: 500; color: {NAVY}; margin: 0.6rem 0 0 0;
  letter-spacing: -0.01em; }}
.sg-section p {{ color: {SLATE}; margin: 0.4rem auto 0 auto; max-width: 720px; }}

/* Metrics as stat cards with big purple numbers */
[data-testid="stMetric"] {{ background: #fff; border: 1px solid #ECEAF5; border-radius: 20px;
  padding: 1.1rem 1rem; text-align: center; box-shadow: 0 1px 2px rgba(15,23,42,0.03); }}
[data-testid="stMetricValue"] {{ color: {PURPLE}; font-size: 2.6rem; font-weight: 700;
  justify-content: center; }}
[data-testid="stMetric"] label, [data-testid="stMetricLabel"] {{ display: flex; justify-content: center;
  width: 100%; color: {SLATE}; }}
[data-testid="stMetricValue"] {{ display: flex; width: 100%; }}
[data-testid="stMetricLabel"] p {{ font-size: 0.95rem; }}

/* Buttons: dark pills */
.stButton button, .stDownloadButton button {{ border-radius: 999px; padding: 0.5rem 1.4rem;
  font-weight: 600; }}
.stButton button[kind="primary"], .stDownloadButton button {{ background: {NAVY}; color: #fff;
  border: 1px solid {NAVY}; }}
.stButton button[kind="primary"]:hover, .stDownloadButton button:hover {{ background: #1E293B;
  color: #fff; border-color: #1E293B; }}

/* Tabs: centred, purple underline */
[data-testid="stTabs"] [role="tablist"] {{ justify-content: center; gap: 2rem; }}
[data-testid="stTabs"] [role="tab"] p {{ font-size: 1.05rem; color: {SLATE}; }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p {{ color: {NAVY}; font-weight: 600; }}

/* Bordered containers (shortlist cards) */
[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 22px; }}

/* Sidebar */
[data-testid="stSidebar"] {{ background: #FAF9FF; border-right: 1px solid #ECEAF5; }}

/* Footer */
.sg-footer {{ text-align: center; color: {SLATE}; font-size: 0.85rem; padding: 1.5rem 0 0.5rem 0;
  border-top: 1px solid #ECEAF5; margin-top: 2rem; }}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def banner(html):
    st.markdown(f'<div class="sg-banner">{html}</div>', unsafe_allow_html=True)


def hero(before, accent, after, subtitle):
    st.markdown(
        f'<div class="sg-hero"><h1>{before} <span class="sg-accent">{accent}</span> {after}</h1>'
        f"<p>{subtitle}</p></div>",
        unsafe_allow_html=True,
    )


def section(pill, title, accent="", subtitle=""):
    """Pill label, then a title whose last part can be purple, like revrag.ai's sections."""
    acc = f' <span class="sg-accent">{accent}</span>' if accent else ""
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(f'<div class="sg-section"><span class="sg-pill">{pill}</span>'
                f"<h2>{title}{acc}</h2>{sub}</div>", unsafe_allow_html=True)


def footer(text):
    st.markdown(f'<div class="sg-footer">{text}</div>', unsafe_allow_html=True)
