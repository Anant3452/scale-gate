"""
Look and feel: a modern product page. Off-white background, slim top bar, centred headline
with one italic serif word, one white input card, sample chips, quiet footer. One purple accent.
Every colour is a token on :root, so dark mode only has to swap the tokens.
Only styling lives here; no logic.
"""
import html
import json
from pathlib import Path

import streamlit as st

LIGHT = """
  --bg: #FAFAF9; --surface: #FFFFFF; --surface-2: #F1F1EF; --line: #E7E5E4;
  --text: #1C1917; --muted: #78716C; --faint: #A8A29E; --accent: #6D4AFF;
  --s1: #2563EB; --s2: #0D9488; --s3: #B7791F; --s4: #DB2777; --s5: #7C3AED; --s6: #0891B2;
  --raised: #FFFFFF; --input: #FFFFFF;
  --pass: #1A7F37; --fail: #D1453B; --nodata: #A8A29E;
  --glow-1: rgba(109,74,255,0.20); --glow-2: rgba(56,189,248,0.16); --grad-a: #6D4AFF; --grad-b: #38BDF8;
  --dither-low: #c4b5fd; --dither-mid: #7c3aed; --dither-high: #4c1d95;
  --frame: #E7E5E4; --mark: #C4C0BC; --shadow: 0 1px 2px rgba(28,25,23,0.05), 0 4px 16px rgba(28,25,23,0.05);
"""
DARK = """
  --bg: #0F0F0F; --surface: #161616; --surface-2: #1F1F1F; --line: #2A2A2A;
  --text: #F5F5F4; --muted: #A8A29E; --faint: #78716C; --accent: #A08BFF;
  --s1: #60A5FA; --s2: #2DD4BF; --s3: #FBBF24; --s4: #F472B6; --s5: #A78BFA; --s6: #22D3EE;
  --raised: #333333; --input: #161616;
  --pass: #3FB950; --fail: #F47067; --nodata: #78716C;
  --glow-1: rgba(124,92,255,0.38); --glow-2: rgba(56,189,248,0.22); --grad-a: #A08BFF; --grad-b: #7DD3FC;
  --dither-low: #2e1065; --dither-mid: #8b5cf6; --dither-high: #ede9fe;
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
.sg-hero { position: relative; text-align: center; padding: 3rem 1rem 2.2rem 1rem; margin-top: 0.8rem;
  border-left: 1px solid var(--frame); border-right: 1px solid var(--frame);
  border-bottom: 1px solid var(--frame); isolation: isolate; }
.sg-hero::before { content: ""; position: absolute; inset: 0; z-index: -1; pointer-events: none;
  background: radial-gradient(ellipse 55% 60% at 50% 72%, var(--glow-1), transparent 70%),
              radial-gradient(ellipse 35% 40% at 62% 80%, var(--glow-2), transparent 70%); }
/* Dither (Magic UI, horizon): a canvas behind the hero text; the CSS glow is the fallback */
.sg-hero .sg-dither { position: absolute; left: 0; right: 0; bottom: 0; width: 100%; height: 7rem;
  z-index: -1; pointer-events: none; image-rendering: pixelated; }   /* its own strip, under the text */
.sg-hero.sg-has-dither::before { display: none; }
.sg-hero.sg-has-dither { padding-bottom: 7.6rem; }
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
.sg-tier { display: inline-block; font-size: 0.72rem; font-weight: 650; letter-spacing: 0.02em;
  padding: 0.1rem 0.55rem; border-radius: 999px; border: 1px solid currentColor; margin-right: 0.5rem; }
.sg-tier-strong { color: var(--pass); } .sg-tier-medium { color: var(--s3); } .sg-tier-weak { color: var(--muted); }
.sg-tier-label { font-size: 0.85rem; color: var(--muted); }
.sg-score { border: 1px solid var(--line); border-radius: 14px; padding: 1rem 1.2rem; margin: 0.6rem 0 1rem 0;
  background: var(--surface); }
.sg-score-h { font-weight: 650; font-size: 1.05rem; color: var(--text); margin-bottom: 0.6rem; }
.sg-score-b { display: flex; align-items: center; gap: 1.6rem; flex-wrap: wrap; }
.sg-donut { width: 150px; height: 150px; flex: none; }
.sg-donut circle { transition: stroke-dashoffset .6s ease; }
.sg-donut-n { font-size: 22px; font-weight: 700; fill: var(--text); text-anchor: middle; dominant-baseline: middle; }
.sg-donut-l { font-size: 7.5px; fill: var(--muted); text-anchor: middle; }
.sg-score ul { list-style: none; margin: 0; padding: 0; flex: 1; min-width: 240px;
  display: grid; grid-template-columns: 1fr; gap: 0.35rem; }
.sg-score li { display: grid; grid-template-columns: 12px auto 1fr; column-gap: 0.55rem; align-items: baseline;
  margin: 0; padding: 0; font-size: 0.92rem; color: var(--text); }
.sg-score li i { width: 11px; height: 11px; border-radius: 3px; display: inline-block; align-self: center; }
.sg-score li i.neg { background: var(--fail, #DC2626); }
.sg-score li b { font-weight: 700; } .sg-score li b small { color: var(--faint); font-weight: 500; }
.sg-score li b.neg { color: var(--fail, #DC2626); }
.sg-score li .ev { grid-column: 2 / 4; font-size: 0.78rem; color: var(--faint); white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis; }
.sg-score li .nm { white-space: nowrap; }
.stApp h1.sg-title { font-size: 2.6rem !important; font-weight: 650 !important; letter-spacing: -0.035em;
  line-height: 1.1 !important; color: var(--text) !important; margin: 1.4rem 0 1.6rem 0 !important; padding: 0 !important; }
.stApp h1.sg-title em { font-family: 'Instrument Serif', Georgia, serif !important; font-style: italic;
  font-weight: 400 !important; background: linear-gradient(90deg, var(--grad-a), var(--grad-b));
  -webkit-background-clip: text; background-clip: text; color: transparent !important; padding-right: 0.08em; }
@media (max-width: 640px) { .stApp h1.sg-title { font-size: 1.9rem !important; } }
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

/* Shine border on the input card (ported from Magic UI's ShineBorder): a radial gradient,
   masked to a thin ring, whose background slowly drifts. */
.st-key-control_card { position: relative; }
.st-key-control_card::before { content: ""; position: absolute; inset: 0; border-radius: inherit;
  pointer-events: none; padding: 1.5px; z-index: 0;
  background-image: radial-gradient(transparent, transparent, var(--grad-a), var(--grad-b), #FE8FB5,
                    transparent, transparent);
  background-size: 300% 300%;
  -webkit-mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
  -webkit-mask-composite: xor; mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
  mask-composite: exclude; will-change: background-position;
  animation: sg-shine 14s infinite linear; }
@keyframes sg-shine { 0% { background-position: 0% 0%; } 50% { background-position: 100% 100%; }
  to { background-position: 0% 0%; } }
@media (prefers-reduced-motion: reduce) { .st-key-control_card::before { animation: none; } }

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
.st-key-results { margin-top: 0.75rem; }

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
[data-testid="stTextInputRootElement"] { background: var(--input) !important; border-color: var(--line) !important; }
[data-testid="stTextInputRootElement"] [data-testid="stIconMaterial"] { color: var(--muted) !important; }
.stApp input::placeholder { color: var(--faint) !important; opacity: 1; }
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
.sg-summary { display: flex; align-items: baseline; gap: 1.2rem; flex-wrap: wrap; margin: 0.2rem 0 0.4rem 0; }
.stApp .sg-summary .sg-sum-head { font-size: 1.05rem !important; color: var(--muted) !important; margin: 0; }
.stApp .sg-summary .sg-sum-head b { font-size: 1.6rem; font-weight: 650; letter-spacing: -0.03em;
  color: var(--accent); margin-right: 0.3rem; }
.stApp .sg-summary span.sg-leg { font-size: 0.85rem !important; color: var(--muted) !important; }
.stApp .sg-summary span.sg-leg b { color: var(--text) !important; font-weight: 600; margin-left: 0.15rem; }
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

/* Kinetic text (ported from Magic UI's KineticText): each letter thickens on hover,
   its neighbours a little less, with a short transition. Pure CSS. */
.sg-kt { --kt-pad: calc(1em / 12); --kt-stroke: calc(1em * 125 / 6000); }
.sg-kt .sg-w { display: inline-block; white-space: nowrap; }
.stApp .sg-hero h1 .sg-l { display: inline-block; font-weight: 300 !important;
  -webkit-text-stroke-width: var(--kt-stroke); -webkit-text-stroke-color: transparent;
  will-change: font-weight, padding; cursor: default;
  transition: font-weight 0.4s, -webkit-text-stroke-color 0.4s, padding 0.4s; }
.stApp .sg-hero h1 .sg-l:hover { padding-inline: var(--kt-pad); font-weight: 900 !important;
  -webkit-text-stroke-color: currentColor; -webkit-text-stroke-width: calc(var(--kt-stroke) * 2); }
.stApp .sg-hero h1 .sg-l:has(+ .sg-l + .sg-l:hover) { font-weight: 400 !important; }
.stApp .sg-hero h1 .sg-l:has(+ .sg-l:hover) { padding-inline: var(--kt-pad); font-weight: 600 !important; }
.stApp .sg-hero h1 .sg-l:hover + .sg-l { padding-inline: var(--kt-pad); font-weight: 600 !important; }
.stApp .sg-hero h1 .sg-l:hover + .sg-l + .sg-l { font-weight: 400 !important; }
.sg-sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
@media (prefers-reduced-motion: reduce) { .stApp .sg-hero h1 .sg-l { transition: none; } }

/* Section headings with one gradient phrase */
.stApp .sg-h { font-size: 1.35rem !important; font-weight: 650; letter-spacing: -0.025em; margin: 2.2rem 0 0.6rem 0;
  color: var(--text) !important; }

/* Theme switch reveal (Magic UI AnimatedThemeToggler): the browser cross-fade is replaced
   by a clip-path circle animated from script. */
::view-transition-old(root), ::view-transition-new(root) { animation: none; mix-blend-mode: normal; }
.st-key-theme_vt, .st-key-dither_js { display: none !important; }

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


def kinetic(text):
    """Letters as spans for the kinetic hover; words stay unbroken; screen readers get plain text."""
    words = []
    for word in text.split():
        letters = "".join(f'<span class="sg-l">{html.escape(ch)}</span>' for ch in word)
        words.append(f'<span class="sg-w" aria-hidden="true">{letters}</span>')
    return f'<span class="sg-kt">{" ".join(words)}<span class="sg-sr">{html.escape(text)}</span></span>'


def hero(before, accent, subtitle, note, badge=""):
    badge_html = f'<span class="sg-badge"><i></i>{badge}</span>' if badge else ""
    note_html = f'<p class="sg-note">{note}</p>' if note else ""
    st.markdown(f'<div class="sg-hero">{badge_html}<h1>{kinetic(before)} <em>{accent}</em></h1><p>{subtitle}</p>'
                f'{note_html}{PLUS}</div>', unsafe_allow_html=True)


def headline(before, accent):
    """One plain line: the page's only heading. No subtitle, frame or glow."""
    st.markdown(f'<h1 class="sg-title">{_esc(before)} <em>{_esc(accent)}</em></h1>',
                unsafe_allow_html=True)


SCORE_COLORS = ["var(--s1)", "var(--s2)", "var(--s3)", "var(--s4)", "var(--s5)", "var(--s6)"]


def score_donut(total, factors):
    """Fit score as a donut: one slice per factor's earned points, grey for points not earned.
    Legend shows points / max and the evidence behind each factor."""
    parts = [(n, p, m, e) for n, p, m, e in factors if m > 0]
    adjust = [(n, p, e) for n, p, m, e in factors if m == 0 and p]
    arcs, start = [], 0.0
    for i, (_, pts, _, _) in enumerate(parts):
        if pts > 0:
            arcs.append(f'<circle r="40" cx="50" cy="50" pathLength="100" stroke="{SCORE_COLORS[i % 6]}" '
                        f'stroke-dasharray="{pts} {100 - pts}" stroke-dashoffset="{-start}"></circle>')
            start += pts
    if start < 100:
        arcs.append(f'<circle r="40" cx="50" cy="50" pathLength="100" stroke="var(--surface-2)" '
                    f'stroke-dasharray="{100 - start} {start}" stroke-dashoffset="{-start}"></circle>')
    svg = (f'<svg viewBox="0 0 100 100" class="sg-donut" role="img" aria-label="Fit score {total} of 100">'
           f'<g transform="rotate(-90 50 50)" fill="none" stroke-width="13">{"".join(arcs)}</g>'
           f'<text x="50" y="50" class="sg-donut-n">{total}</text>'
           f'<text x="50" y="64" class="sg-donut-l">of 100</text></svg>')
    rows = "".join(
        f'<li title="{_esc(ev)}"><i style="background:{SCORE_COLORS[i % 6]}"></i>'
        f'<span class="nm">{_esc(n)}</span><b>{p}<small>/{m}</small></b>'
        f'<span class="ev">{_esc(ev)}</span></li>'
        for i, (n, p, m, ev) in enumerate(parts))
    rows += "".join(
        f'<li title="{_esc(ev)}"><i class="neg"></i><span class="nm">{_esc(n)}</span>'
        f'<b class="neg">{p}</b><span class="ev">{_esc(ev)}</span></li>' for n, p, ev in adjust)
    st.markdown(f'<div class="sg-score"><div class="sg-score-h">Fit score</div>'
                f'<div class="sg-score-b">{svg}<ul>{rows}</ul></div></div>', unsafe_allow_html=True)


def signal_tier(tier, label):
    st.markdown(f'<span class="sg-tier sg-tier-{tier.lower()}">{_esc(tier)}</span>'
                f'<span class="sg-tier-label">{_esc(label)}</span>', unsafe_allow_html=True)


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


def verdict_line(counts, bar_label):
    """One line above the chart: how many pass, and the counts by verdict."""
    total = sum(counts.values())
    legend = "".join(f'<span class="sg-leg"><i class="sg-dot" style="background:{VERDICT_VAR[v]}"></i>'
                     f'{v}<b>{n}</b></span>' for v, n in counts.items())
    st.markdown(f'<div class="sg-summary"><p class="sg-sum-head"><b>{counts.get("PASS", 0)}</b>'
                f'of {total} pass at {_esc(bar_label)}</p>{legend}</div>', unsafe_allow_html=True)


def tag(verdict):
    return f'<span class="sg-tag" style="color:{VERDICT_VAR.get(verdict, "var(--muted)")}">{_esc(verdict)}</span>'


def rows(items):
    """items: (company, tag_html, text, url or None[, full text shown on hover]). Compact rows."""
    out = []
    for item in items:
        company, tag_html, text, url = item[:4]
        hover = f' title="{_esc(item[4])}"' if len(item) > 4 and item[4] else ""
        link = f'<a href="{_esc(url)}" target="_blank">Source ↗</a>' if url else ""
        out.append(f'<div class="sg-row"{hover}><span class="sg-co">{_esc(company)}</span>{tag_html}'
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



# Ported from Magic UI's AnimatedThemeToggler (circle variant, 400 ms, ease-in-out).
# Streamlit switches themes on the server, so the update callback waits until the new
# background colour is actually applied (max 3 s) before the browser takes the new snapshot.
THEME_REVEAL_JS = """
<script>
(function () {
  const P = window.parent, D = P.document;
  if (P.__sgThemeReveal) return;
  P.__sgThemeReveal = true;
  const bg = () => { const a = D.querySelector('.stApp'); return a ? P.getComputedStyle(a).backgroundColor : ''; };
  D.addEventListener('click', function (e) {
    const btn = e.target.closest && e.target.closest('.st-key-theme_btn button');
    if (!btn || typeof D.startViewTransition !== 'function') return;
    if (D.documentElement.dataset.sgThemeVt === 'active') return;
    if (P.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const W = P.innerWidth, H = P.innerHeight, r = btn.getBoundingClientRect();
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    const maxR = Math.hypot(Math.max(x, W - x), Math.max(y, H - y));
    const at = (x / W * 100) + '% ' + (y / H * 100) + '%';
    const radius = (maxR / (Math.hypot(W, H) / Math.SQRT2) * 100) + '%';
    const clipPath = ['circle(0% at ' + at + ')', 'circle(' + radius + ' at ' + at + ')'];
    const before = bg();
    D.documentElement.dataset.sgThemeVt = 'active';
    const t = D.startViewTransition(() => new Promise((done) => {
      const start = performance.now();
      (function wait() {
        if (bg() !== before || performance.now() - start > 3000) done();
        else setTimeout(wait, 30);
      })();
    }));
    t.ready.then(() => {
      D.documentElement.animate({ clipPath: clipPath }, {
        duration: 400, easing: 'ease-in-out', fill: 'forwards',
        pseudoElement: '::view-transition-new(root)' });
    }).catch(() => {});
    t.finished.finally(() => { delete D.documentElement.dataset.sgThemeVt; }).catch(() => {});
  }, true);
})();
</script>
"""


DITHER_JS = (Path(__file__).parent / "assets" / "dither.js").read_text()


def dither():
    """Installs the hero's Dither background once per page (a fixed local script, never user input)."""
    loader = ("<script>const d = window.parent.document;"
              "if (!window.parent.__sgDither) { const s = d.createElement('script');"
              f"s.textContent = {json.dumps(DITHER_JS)}; d.head.appendChild(s); }}</script>")
    with st.container(key="dither_js"):
        st.iframe(loader, height=1)


def theme_reveal():
    """Installs the circular reveal once per page; the host element is hidden."""
    with st.container(key="theme_vt"):          # fixed script written here; never user input
        st.iframe(THEME_REVEAL_JS, height=1)
