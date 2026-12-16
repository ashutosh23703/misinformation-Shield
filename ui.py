"""Misinformation Shield - AI-Powered Fake News Detection System

Streamlit frontend (single file). Talks to the existing FastAPI backend:
    POST http://127.0.0.1:8000/predict   json={"text": user_input}
    Response keys used: "prediction", "confidence"

Theme: modern Red & White newspaper edition (premium style).
Run with:  streamlit run ui.py
"""

import html as _html
import random
from datetime import date
from functools import lru_cache
from urllib.parse import quote

import requests
import streamlit as st

# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------
API_URL = "http://127.0.0.1:8000/predict"
REQUEST_TIMEOUT = 30  # seconds

PAGES = ["Home", "News Detection", "How It Works", "About Project", "Insights"]
PAGE_ICONS = {
    "Home": "🏠",
    "News Detection": "🔍",
    "How It Works": "⚙️",
    "About Project": "📘",
    "Insights": "📊",
}

SAMPLE_REAL = (
    "The national statistics office released its quarterly report on Tuesday, "
    "showing that the economy grew by 1.8 percent compared to the previous "
    "quarter. Officials said the growth was driven mainly by services and "
    "manufacturing, and that the full dataset is available on the agency's "
    "public website for independent review."
)
SAMPLE_FAKE = (
    "SHOCKING!!! Scientists SECRETLY confirm that drinking hot water with "
    "lemon cures every disease in just 3 days, and the government doesn't want "
    "you to know! Share this with everyone before it gets deleted forever!!!"
)

st.set_page_config(
    page_title="Misinformation Shield",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def render(markup: str) -> None:
    """Render HTML safely: strip indentation so Markdown never treats it as code."""
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def esc(value) -> str:
    """Escape any dynamic (user/backend) text before placing it in HTML."""
    return _html.escape(str(value), quote=True)


def go_to(page: str) -> None:
    """Callback used by buttons to switch page."""
    st.session_state["nav_page"] = page


def set_sample(text: str) -> None:
    """Callback used by sample buttons to fill the input box."""
    st.session_state["news_input"] = text
    st.session_state["result"] = None
    st.session_state["error"] = None


def clear_input() -> None:
    st.session_state["news_input"] = ""
    st.session_state["result"] = None
    st.session_state["error"] = None


def clear_history() -> None:
    st.session_state["history"] = []


def init_state() -> None:
    st.session_state.setdefault("nav_page", "Home")
    st.session_state.setdefault("news_input", "")
    st.session_state.setdefault("result", None)
    st.session_state.setdefault("error", None)
    st.session_state.setdefault("history", [])


SHIELD_SVG = """\
<svg viewBox="0 0 64 64" width="{s}" height="{s}" xmlns="http://www.w3.org/2000/svg">
<defs>
<linearGradient id="sg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#FCA5A5"/>
<stop offset="0.5" stop-color="#DC2626"/>
<stop offset="1" stop-color="#991B1B"/>
</linearGradient>
</defs>
<path d="M32 4 L56 13 V30 C56 45 46 56 32 61 C18 56 8 45 8 30 V13 Z"
fill="url(#sg)" opacity="0.16" stroke="url(#sg)" stroke-width="3" stroke-linejoin="round"/>
<path d="M32 12 L49 18 V30 C49 41 42 49 32 53 C22 49 15 41 15 30 V18 Z" fill="url(#sg)"/>
<path d="M32 12 L49 18 V30 C49 33 48.5 36 47.5 38.5 C42 33 36 28 32 12 Z" fill="#FFFFFF" opacity="0.14"/>
<path d="M23 32 L30 39 L42 25" fill="none" stroke="#FFFFFF" stroke-width="4.5"
stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""


def shield(size: int = 64) -> str:
    return SHIELD_SVG.replace("{s}", str(size))


# ----------------------------------------------------------------------------
# Styling  (Orange & White theme)
# ----------------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;0,800;0,900;1,600&display=swap');

@property --p  { syntax: '<number>';  inherits: false; initial-value: 0; }
@property --n  { syntax: '<integer>'; inherits: false; initial-value: 0; }

:root {
  --bg: #FFFFFF;
  --soft: #FEF2F2;
  --soft2: #FEE2E2;
  --card: #FFFFFF;
  --card-border: #E5E7EB;
  --text: #1F2937;
  --muted: #6B7280;
  --orange: #DC2626;
  --orange-dark: #B91C1C;
  --orange-deep: #991B1B;
  --orange-light: #FCA5A5;
  --green: #16A34A;
  --red: #DC2626;
  --shadow: 0 4px 14px rgba(31,41,55,0.06), 0 1px 3px rgba(31,41,55,0.05);
  --shadow-hover: 0 18px 40px rgba(220,38,38,0.18), 0 4px 10px rgba(31,41,55,0.06);
}

html { scroll-behavior: smooth; }
html, body, [class*="css"], .stApp { font-family: 'Inter', 'Segoe UI', sans-serif; }
::selection { background: #FCA5A5; color: #1F2937; }

.stApp {
  background:
    radial-gradient(circle at 1px 1px, rgba(220,38,38,0.075) 1px, transparent 0) 0 0 / 26px 26px,
    radial-gradient(800px 420px at 92% -6%, rgba(252,165,165,0.30), transparent 62%),
    radial-gradient(640px 420px at -6% 34%, rgba(254,226,226,0.75), transparent 62%),
    #FFFFFF !important;
  color: var(--text) !important;
}
[data-testid="stAppViewContainer"], [data-testid="stMain"] { background: transparent !important; }
[data-testid="stMarkdownContainer"] { color: var(--text); }

/* Scrollbar */
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: #FEF2F2; }
::-webkit-scrollbar-thumb { background: #FCA5A5; border-radius: 99px; border: 2px solid #FEF2F2; }
::-webkit-scrollbar-thumb:hover { background: #DC2626; }

/* Hide default Streamlit chrome */
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], .stDeployButton { display: none !important; visibility: hidden !important; }
header[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stSidebarCollapseButton"] button, [data-testid="stExpandSidebarButton"] { color: var(--text) !important; }
.block-container { padding-top: 2rem !important; padding-bottom: 2rem !important; max-width: 1200px; }

/* ---------------- Sidebar ---------------- */
section[data-testid="stSidebar"], section[data-testid="stSidebar"] > div { background: #FFFFFF !important; }
section[data-testid="stSidebar"] {
  border-right: 1px solid var(--card-border);
  box-shadow: 4px 0 24px rgba(220,38,38,0.06);
}
section[data-testid="stSidebar"]::before {
  content:""; position:absolute; top:0; left:0; right:0; height:4px; z-index:5;
  background: linear-gradient(90deg, #DC2626, #FCA5A5, #DC2626);
}
section[data-testid="stSidebar"] .block-container { padding-top: 1.4rem !important; }
.sb-brand {
  display:flex; align-items:center; gap:12px; padding: 14px; margin-bottom: 16px;
  border-radius: 18px; background: linear-gradient(135deg, #FEF2F2, #FEE2E2); border: 1px solid #FECACA;
}
.sb-brand .t1 { color: var(--text); font-weight:800; font-size:1.05rem; line-height:1.1; }
.sb-brand .t2 { color: var(--orange-deep); font-size:0.68rem; letter-spacing:.08em; text-transform:uppercase; font-weight:700; margin-top:3px; }
.sb-label { color: var(--muted); font-size:0.7rem; letter-spacing:.14em; text-transform:uppercase; margin: 6px 4px 8px; font-weight:700; }
.sb-note {
  margin-top: 18px; padding: 12px 14px; border-radius: 14px;
  background: var(--soft); border: 1px dashed #FCA5A5;
  color: #4B5563; font-size: 0.78rem; line-height: 1.5;
}
.sb-note b { color: var(--text); }
.sb-foot { margin-top: 14px; text-align:center; color: var(--muted); font-size: .72rem; letter-spacing:.04em; }
.sb-foot span { display:inline-block; width:8px; height:8px; border-radius:50%; background:#22C55E; margin-right:6px; box-shadow: 0 0 0 4px rgba(34,197,94,0.15); }

/* Sidebar radio as nav */
section[data-testid="stSidebar"] div[role="radiogroup"] { gap: 6px; display: flex; flex-direction: column; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label {
  width: 100%; padding: 12px 14px; border-radius: 14px; cursor: pointer;
  background: transparent; border: 1px solid transparent; transition: all .25s ease;
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child { display: none !important; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label p { color: var(--text); font-weight: 600; font-size: 0.95rem; margin: 0; }
section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
  background: var(--soft); border-color: #FECACA; transform: translateX(4px);
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
  background: linear-gradient(135deg, #EF4444, #B91C1C); border-color: #B91C1C;
  box-shadow: 0 10px 24px rgba(220,38,38,0.32); transform: translateX(4px);
}
section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p { color: #FFFFFF; }

/* ---------------- Typography ---------------- */
h1, h2, h3, h4 { color: var(--text) !important; font-weight: 800 !important; letter-spacing: -0.01em; }
p, li, span, label { color: inherit; }
.muted { color: var(--muted); }
.grad-text {
  background: linear-gradient(90deg, #DC2626, #B91C1C 45%, #EF4444 100%);
  background-size: 200% auto;
  -webkit-background-clip: text; background-clip: text; color: transparent !important;
  animation: shine 5s linear infinite;
}
.sec-head { margin: 30px 0 6px; animation: fadeUp .6s ease both; }
.sec-head h2 { font-size: 1.6rem; margin: 0 0 4px; }
.sec-head p { color: var(--muted); margin: 0; font-size: .97rem; }
.page-head { margin-bottom: 18px; animation: fadeUp .5s ease both; }
.page-head h1 { font-size: 2.2rem; margin: 6px 0 6px; font-weight: 900 !important; }
.page-head p { color: var(--muted); font-size: 1.02rem; margin: 0; max-width: 720px; line-height: 1.65; }

/* ---------------- Cards ---------------- */
.glass {
  position: relative; overflow: hidden;
  background: var(--card); border: 1px solid var(--card-border);
  border-radius: 22px; padding: 24px 26px; box-shadow: var(--shadow);
  transition: transform .35s ease, border-color .35s ease, box-shadow .35s ease;
  animation: fadeUp .6s ease both;
}
.glass::before {
  content:""; position:absolute; top:0; left:0; right:0; height:4px;
  background: linear-gradient(90deg, #DC2626, #FCA5A5);
  transform: scaleX(0); transform-origin: left; transition: transform .45s ease;
}
.glass::after {
  content:""; position:absolute; right:-50px; bottom:-50px; width:140px; height:140px; border-radius:50%;
  background: radial-gradient(circle, rgba(252,165,165,0.35), transparent 70%); pointer-events:none;
  transition: transform .5s ease;
}
.glass:hover { transform: translateY(-6px); border-color: #FCA5A5; box-shadow: var(--shadow-hover); }
.glass:hover::before { transform: scaleX(1); }
.glass:hover::after { transform: scale(1.4); }
.glass:hover .icon-box { transform: scale(1.1) rotate(-5deg); box-shadow: 0 10px 22px rgba(220,38,38,0.30); }
.glass h3 { margin: 12px 0 6px; font-size: 1.12rem; color: var(--text) !important; }
.glass p, .glass li { color: var(--muted); font-size: 0.93rem; line-height: 1.65; margin: 0; }
.glass b { color: var(--text); }
.glass ul { padding-left: 18px; margin: 8px 0 0; }
.glass li::marker { color: var(--orange); }
.icon-box {
  width: 56px; height: 56px; border-radius: 18px; display:flex; align-items:center; justify-content:center;
  font-size: 1.65rem; background: linear-gradient(135deg, #FEE2E2, #FECACA);
  border: 1px solid #FCA5A5; box-shadow: 0 6px 14px rgba(220,38,38,0.18);
  transition: transform .35s ease, box-shadow .35s ease;
}
.grid { display: grid; gap: 20px; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); margin: 14px 0 22px; }
.grid.wide { grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); }

/* ---------------- Hero ---------------- */
.hero {
  position: relative; overflow: hidden; border-radius: 32px; padding: 52px 46px;
  background: linear-gradient(135deg, #FFFFFF 0%, #FEF2F2 50%, #FEE2E2 100%);
  border: 1px solid #FECACA; box-shadow: 0 24px 60px rgba(220,38,38,0.18);
  animation: fadeUp .7s ease both;
}
.hero::before, .hero::after { content:""; position:absolute; border-radius:50%; filter: blur(60px); animation: drift 9s ease-in-out infinite alternate; }
.hero::before { width:300px; height:300px; background:#FCA5A5; top:-110px; right:-50px; opacity:.45; }
.hero::after { width:240px; height:240px; background:#EF4444; bottom:-120px; left:32%; animation-delay: -4s; opacity:.28; }
.hero-dots {
  position:absolute; inset:0; z-index:1; opacity:.55; pointer-events:none;
  background: radial-gradient(circle at 1px 1px, rgba(185,28,28,0.16) 1px, transparent 0) 0 0 / 22px 22px;
  -webkit-mask-image: linear-gradient(120deg, transparent 35%, #000 100%);
  mask-image: linear-gradient(120deg, transparent 35%, #000 100%);
}
.hero-inner { position: relative; z-index: 2; display:flex; align-items:center; justify-content: space-between; gap: 30px; flex-wrap: wrap; }
.hero-text { flex: 1 1 380px; }
.hero h1 { font-size: 3.3rem; line-height: 1.05; margin: 0 0 14px; color: var(--text) !important; font-weight: 900 !important; }
.hero p { color: #4B5563; font-size: 1.07rem; max-width: 580px; line-height: 1.7; margin: 0; }
.hero p b { color: var(--text); }
.badge {
  display:inline-flex; align-items:center; gap:8px; padding: 6px 15px; border-radius: 999px; font-size: .74rem; font-weight: 800;
  letter-spacing: .08em; text-transform: uppercase; color: var(--orange-deep);
  background: #FFFFFF; border: 1px solid #FCA5A5; margin-bottom: 16px; box-shadow: 0 4px 12px rgba(220,38,38,0.14);
}
.badge::before { content:""; width:8px; height:8px; border-radius:50%; background: var(--orange); animation: blink 1.6s ease-in-out infinite; }
.badge.demo { color: #92400E; background: #FEF3C7; border-color: #FCD34D; }
.badge.demo::before { background: #F59E0B; }
.pills { display:flex; flex-wrap:wrap; gap:10px; margin-top: 22px; }
.pill {
  padding: 7px 14px; border-radius: 999px; background: rgba(255,255,255,0.85); border: 1px solid #FECACA;
  font-size: .82rem; font-weight: 700; color: var(--text); box-shadow: 0 3px 10px rgba(31,41,55,0.05);
}
.pill::before { content:"✔"; color: var(--orange); margin-right: 7px; font-weight: 900; }
.hero-visual { position: relative; width: 300px; height: 290px; flex: 0 0 300px; display:flex; align-items:center; justify-content:center; margin: 0 auto; }
.hero-logo { position: relative; z-index: 3; animation: float 4s ease-in-out infinite; filter: drop-shadow(0 16px 26px rgba(220,38,38,0.42)); }
.orbit { position:absolute; width: 250px; height: 250px; border-radius:50%; border: 2px dashed rgba(220,38,38,0.40); animation: spin 30s linear infinite; }
.orbit.o2 { width: 180px; height: 180px; border-color: rgba(185,28,28,0.30); animation-direction: reverse; animation-duration: 22s; }
.glow { position:absolute; width:150px; height:150px; border-radius:50%; background: radial-gradient(circle, rgba(220,38,38,0.35), transparent 70%); animation: pulseglow 3s ease-in-out infinite; }
.chip {
  position:absolute; z-index:4; padding: 7px 14px; border-radius: 999px; background:#FFFFFF; border:1px solid #FECACA;
  font-size:.8rem; font-weight:700; color: var(--text); box-shadow: 0 8px 20px rgba(220,38,38,0.18);
  animation: float 5s ease-in-out infinite;
}
.chip.c1 { top: 18px; left: -6px; }
.chip.c2 { top: 70px; right: -14px; animation-delay: -1.5s; }
.chip.c3 { bottom: 24px; left: 6px; animation-delay: -3s; }

/* ---------------- Stats / counters ---------------- */
.stat { text-align: center; padding: 22px 16px; }
.stat .num-wrap { font-size: 2.6rem; font-weight: 900; line-height: 1; color: var(--orange-dark); }
.stat .lbl { margin-top: 8px; color: var(--muted); font-size: .86rem; font-weight: 600; }
.count { --target: 0; display: inline-block; animation: countup 1.6s ease-out forwards; counter-reset: n var(--n); }
.count::after { content: counter(n); }
@keyframes countup { from { --n: 0; } to { --n: var(--target); } }

/* ---------------- Flow preview (home) ---------------- */
.flow { display: flex; align-items: stretch; gap: 0; margin: 14px 0 22px; }
.flow-step {
  flex: 1 1 0; position: relative; background: #FFFFFF; border: 1px solid var(--card-border);
  border-radius: 18px; padding: 18px 14px; text-align: center; box-shadow: var(--shadow);
  transition: transform .3s ease, border-color .3s ease, box-shadow .3s ease; animation: fadeUp .6s ease both;
}
.flow-step:hover { transform: translateY(-5px); border-color: #FCA5A5; box-shadow: var(--shadow-hover); }
.flow-step .fi { font-size: 1.6rem; }
.flow-step .ft { font-weight: 800; font-size: .92rem; margin-top: 6px; color: var(--text); }
.flow-step .fd { font-size: .78rem; color: var(--muted); margin-top: 3px; line-height: 1.4; }
.flow-arrow { display:flex; align-items:center; justify-content:center; width: 34px; flex: 0 0 34px; color: var(--orange); font-weight: 900; font-size: 1.3rem; animation: nudge 1.6s ease-in-out infinite; }

/* ---------------- Timeline (how it works) ---------------- */
.timeline { position: relative; margin: 16px 0 26px; padding-left: 8px; }
.timeline::before {
  content:""; position:absolute; left: 33px; top: 20px; bottom: 20px; width: 3px; border-radius: 3px;
  background: linear-gradient(180deg, #DC2626, #FCA5A5 60%, #FEE2E2);
}
.tl-item { position: relative; display: flex; gap: 18px; align-items: flex-start; margin-bottom: 18px; animation: fadeUp .6s ease both; }
.tl-num {
  position: relative; z-index: 2; flex: 0 0 52px; height: 52px; border-radius: 50%;
  display:flex; align-items:center; justify-content:center; font-weight: 900; font-size: 1.1rem; color: #fff;
  background: linear-gradient(135deg, #EF4444, #B91C1C); border: 4px solid #FFFFFF;
  box-shadow: 0 8px 20px rgba(220,38,38,0.35);
}
.tl-item .glass { flex: 1 1 auto; padding: 18px 22px; }
.tl-item .glass h3 { margin-top: 0; }
.tl-tag { display:inline-block; font-size:.7rem; font-weight:800; letter-spacing:.08em; text-transform:uppercase; color: var(--orange-deep); background: var(--soft2); padding: 3px 10px; border-radius: 99px; margin-bottom: 6px; }

/* ---------------- CTA ---------------- */
.cta {
  position: relative; overflow: hidden; border-radius: 28px; padding: 38px 36px; text-align: center; margin: 26px 0 12px;
  background: linear-gradient(135deg, #EF4444 0%, #B91C1C 60%, #991B1B 100%); color: #fff;
  box-shadow: 0 22px 50px rgba(185,28,28,0.35); animation: fadeUp .6s ease both;
}
.cta::before { content:""; position:absolute; width:260px; height:260px; border-radius:50%; background: rgba(255,255,255,0.14); top:-120px; right:-60px; }
.cta::after { content:""; position:absolute; width:180px; height:180px; border-radius:50%; background: rgba(255,255,255,0.10); bottom:-90px; left:-40px; }
.cta h2 { color: #FFFFFF !important; font-size: 1.8rem; margin: 0 0 8px; position: relative; z-index: 2; }
.cta p { color: #FEE2E2; margin: 0; font-size: 1rem; position: relative; z-index: 2; }

/* ---------------- Streamlit widgets ---------------- */
.stTextArea textarea {
  border-radius: 18px !important; border: 1.5px solid var(--card-border) !important; background: #FFFFFF !important;
  color: var(--text) !important; font-size: 1rem !important; line-height: 1.65 !important; padding: 16px 18px !important;
  box-shadow: var(--shadow); transition: border-color .25s ease, box-shadow .25s ease;
}
.stTextArea textarea:focus { border-color: var(--orange) !important; box-shadow: 0 0 0 4px rgba(220,38,38,0.16) !important; }
.stTextArea label { display: none; }
.stButton > button {
  border-radius: 14px; font-weight: 700; padding: 0.6rem 1.2rem; border: 1.5px solid #FECACA;
  background: #FFFFFF; color: var(--orange-deep); transition: all .25s ease; box-shadow: 0 3px 10px rgba(31,41,55,0.05);
}
.stButton > button:hover { transform: translateY(-3px); border-color: var(--orange); background: var(--soft); color: var(--orange-deep); box-shadow: 0 10px 22px rgba(220,38,38,0.18); }
.stButton > button:active { transform: translateY(0) scale(.98); }
.stButton > button[kind="primary"], .stButton > button[data-testid="stBaseButton-primary"] {
  background: linear-gradient(135deg, #EF4444, #B91C1C); color: #FFFFFF; border: 1px solid #B91C1C;
  box-shadow: 0 10px 24px rgba(220,38,38,0.35); font-size: 1.02rem; padding: 0.75rem 1.4rem;
}
.stButton > button[kind="primary"] p, .stButton > button[data-testid="stBaseButton-primary"] p { color: #FFFFFF; }
.stButton > button[kind="primary"]:hover, .stButton > button[data-testid="stBaseButton-primary"]:hover {
  background: linear-gradient(135deg, #DC2626, #991B1B); color: #FFFFFF; transform: translateY(-4px) scale(1.01);
  box-shadow: 0 16px 34px rgba(185,28,28,0.45);
}

/* ---------------- Detection page ---------------- */
.counter-bar { display:flex; gap:10px; flex-wrap:wrap; margin: 6px 0 12px; }
.cnt { padding: 5px 13px; border-radius: 99px; background: var(--soft); border: 1px solid #FECACA; font-size: .8rem; font-weight: 700; color: var(--orange-deep); }
.panel-title { font-weight: 800; font-size: 1.05rem; margin: 4px 0 8px; color: var(--text); }
.hint { color: var(--muted); font-size: .82rem; margin-top: 4px; }

.empty-res {
  border: 2px dashed #FCA5A5; border-radius: 22px; padding: 46px 24px; text-align: center; background: rgba(255,247,237,0.6);
  animation: fadeUp .6s ease both;
}
.empty-res .big { font-size: 2.6rem; animation: float 4s ease-in-out infinite; display:inline-block; }
.empty-res h3 { margin: 10px 0 6px; font-size: 1.15rem; }
.empty-res p { color: var(--muted); margin: 0; font-size: .92rem; line-height: 1.6; }

.loader { border: 1px solid #FECACA; border-radius: 22px; padding: 40px 24px; text-align: center; background: linear-gradient(135deg, #FEF2F2, #FFFFFF); box-shadow: var(--shadow); }
.spinner { width: 58px; height: 58px; margin: 0 auto 16px; border-radius: 50%; border: 5px solid #FEE2E2; border-top-color: var(--orange); animation: spin 0.9s linear infinite; }
.loader h3 { margin: 0 0 4px; font-size: 1.1rem; }
.loader p { margin: 0; color: var(--muted); font-size: .9rem; }
.dots span { display:inline-block; width:7px; height:7px; margin: 0 2px; border-radius: 50%; background: var(--orange); animation: bounce 1.2s infinite ease-in-out; }
.dots span:nth-child(2) { animation-delay: .15s; }
.dots span:nth-child(3) { animation-delay: .3s; }

.result {
  --accent: #6B7280; --accent-soft: #F3F4F6; --accent-border: #D1D5DB;
  position: relative; overflow: hidden; border-radius: 24px; padding: 24px 26px; background: #FFFFFF;
  border: 1.5px solid var(--accent-border); box-shadow: 0 16px 40px rgba(31,41,55,0.08); animation: pop .6s ease both;
}
.result::before { content:""; position:absolute; left:0; top:0; bottom:0; width:6px; background: var(--accent); }
.result.res-real { --accent: #16A34A; --accent-soft: #DCFCE7; --accent-border: #86EFAC; }
.result.res-fake { --accent: #DC2626; --accent-soft: #FEE2E2; --accent-border: #FCA5A5; }
.result.res-unknown { --accent: #D97706; --accent-soft: #FEF3C7; --accent-border: #FCD34D; }
.res-top { display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; margin-bottom: 18px; }
.res-badge { padding: 7px 16px; border-radius: 999px; background: var(--accent-soft); color: var(--accent); font-weight: 900; font-size: .85rem; letter-spacing: .06em; border: 1px solid var(--accent-border); }
.res-src { font-size: .74rem; color: var(--muted); font-weight: 600; text-transform: uppercase; letter-spacing: .08em; }
.res-body { display:flex; align-items:center; gap: 24px; flex-wrap: wrap; }
.ring {
  --tp: 0; --tn: 0;
  width: 150px; height: 150px; border-radius: 50%; flex: 0 0 150px; display:flex; align-items:center; justify-content:center;
  background: conic-gradient(var(--accent) calc(var(--p) * 1%), #E5E7EB 0);
  animation: fillring 1.5s ease-out forwards; box-shadow: 0 10px 24px rgba(31,41,55,0.10);
}
.ring-in { width: 114px; height: 114px; border-radius: 50%; background: #FFFFFF; display:flex; flex-direction:column; align-items:center; justify-content:center; }
.ring-num { font-size: 2.1rem; font-weight: 900; color: var(--text); line-height: 1; animation: fillring 1.5s ease-out forwards; counter-reset: n var(--n); }
.ring-num::after { content: counter(n) "%"; }
.ring-in small { color: var(--muted); font-size: .7rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; margin-top: 4px; }
.res-info { flex: 1 1 200px; }
.res-info h3 { margin: 0 0 6px; font-size: 1.35rem; color: var(--accent) !important; }
.res-info p { margin: 0; color: var(--muted); font-size: .92rem; line-height: 1.6; }
.res-info .raw { margin-top: 10px; font-size: .8rem; color: #4B5563; background: #F9FAFB; border: 1px solid var(--card-border); border-radius: 10px; padding: 6px 10px; display:inline-block; }
.bar { height: 10px; background: #E5E7EB; border-radius: 99px; overflow: hidden; margin-top: 18px; }
.bar > i { display:block; height:100%; width: 0; border-radius: 99px; background: linear-gradient(90deg, var(--accent), var(--orange-light)); animation: growbar 1.4s ease-out forwards; }
.bar.orange > i { background: linear-gradient(90deg, #DC2626, #FCA5A5); }
.bar-lbl { display:flex; justify-content: space-between; font-size: .76rem; color: var(--muted); margin-top: 6px; font-weight: 600; }

.msg { border-radius: 16px; padding: 16px 18px; font-size: .93rem; line-height: 1.6; animation: pop .4s ease both; }
.msg b { display:block; margin-bottom: 3px; }
.msg.err { background: #FEF2F2; border: 1px solid #FCA5A5; color: #991B1B; }
.msg.warn { background: #FFFBEB; border: 1px solid #FCD34D; color: #92400E; }
.msg code { background: rgba(0,0,0,0.06); padding: 1px 6px; border-radius: 6px; font-size: .85em; }

/* ---------------- Insights ---------------- */
.hbar-row { margin: 14px 0; }
.hbar-top { display:flex; justify-content:space-between; font-size:.88rem; font-weight:700; color: var(--text); margin-bottom: 6px; }
.hbar-top span:last-child { color: var(--muted); font-weight: 600; }
.hbar { height: 12px; background: #F3F4F6; border-radius: 99px; overflow: hidden; }
.hbar > i { display:block; height:100%; width:0; border-radius: 99px; animation: growbar 1.3s ease-out forwards; }
.hbar.green > i { background: linear-gradient(90deg, #22C55E, #86EFAC); }
.hbar.red > i { background: linear-gradient(90deg, #EF4444, #FCA5A5); }
.hbar.amber > i { background: linear-gradient(90deg, #F59E0B, #FCD34D); }
.hbar.orange > i { background: linear-gradient(90deg, #DC2626, #FCA5A5); }
.scale { display:flex; height: 16px; border-radius: 99px; overflow: hidden; margin: 14px 0 8px; box-shadow: inset 0 0 0 1px #E5E7EB; }
.scale i { display:block; height:100%; }
.scale-lbl { display:flex; justify-content: space-between; font-size: .75rem; color: var(--muted); font-weight: 600; }

/* ---------------- Creative layer ---------------- */
/* Sidebar life */
section[data-testid="stSidebar"]::before { background-size: 200% 100%; animation: barflow 4s linear infinite; }
.sb-brand svg { animation: float 4s ease-in-out infinite; filter: drop-shadow(0 6px 10px rgba(220,38,38,0.35)); }
@keyframes barflow { to { background-position: 200% 0; } }

/* Rotating headline word */
.rotator { display: inline-block; height: 1.22em; line-height: 1.22; overflow: hidden; vertical-align: bottom; }
.rotator > span { display: block; animation: wordroll 9s cubic-bezier(.7,0,.3,1) infinite; }
@keyframes wordroll {
  0%, 22% { transform: translateY(0); }
  33%, 55% { transform: translateY(-100%); }
  66%, 88% { transform: translateY(-200%); }
  100% { transform: translateY(-300%); }
}

/* Floating sparks in hero */
.spark {
  position: absolute; bottom: -20px; border-radius: 50%; opacity: 0; z-index: 1; pointer-events: none;
  background: radial-gradient(circle, #FCA5A5, #DC2626); animation: rise linear infinite;
}
@keyframes rise {
  0% { transform: translateY(0) scale(.6); opacity: 0; }
  15% { opacity: .7; }
  100% { transform: translateY(-440px) scale(1.2); opacity: 0; }
}

/* Marquee ticker */
.ticker {
  overflow: hidden; margin: 22px 0 4px; border-radius: 16px; border: 1px solid #FECACA; padding: 12px 0;
  background: linear-gradient(90deg, #FEF2F2, #FFFFFF, #FEF2F2);
  -webkit-mask-image: linear-gradient(90deg, transparent, #000 6%, #000 94%, transparent);
  mask-image: linear-gradient(90deg, transparent, #000 6%, #000 94%, transparent);
}
.ticker-track { display: flex; width: max-content; animation: marquee 30s linear infinite; }
.ticker:hover .ticker-track { animation-play-state: paused; }
.ticker-track span { font-weight: 800; font-size: .86rem; color: var(--orange-deep); letter-spacing: .06em; text-transform: uppercase; white-space: nowrap; padding-right: 34px; }
.ticker-track span::before { content: "✦"; margin-right: 34px; color: var(--orange); }
@keyframes marquee { to { transform: translateX(-50%); } }

/* Scanner illustration */
.demo-split { display: grid; grid-template-columns: 1.3fr 1fr; gap: 20px; margin: 14px 0 22px; }
.scanbox { position: relative; overflow: hidden; border-radius: 22px; padding: 26px; background: #FFFFFF; border: 1px solid #FECACA; box-shadow: var(--shadow-hover); animation: fadeUp .6s ease both; }
.scan-text { font-size: 1.08rem; line-height: 2.1; margin: 12px 0 0; color: var(--text); position: relative; z-index: 2; }
.scan-text mark { background: #F3F4F6; color: #6B7280; padding: 2px 7px; border-radius: 8px; font-weight: 700; animation: hlflash 3.6s ease-in-out infinite; }
.scan-text mark:nth-of-type(2) { animation-delay: 1.2s; }
.scan-text mark:nth-of-type(3) { animation-delay: 2.4s; }
@keyframes hlflash {
  0%, 100% { background: #F3F4F6; color: #6B7280; box-shadow: none; }
  35%, 60% { background: #FEE2E2; color: #991B1B; box-shadow: 0 0 0 4px rgba(239,68,68,0.18); }
}
.scanbeam {
  position: absolute; left: 0; right: 0; height: 64px; z-index: 1; pointer-events: none;
  background: linear-gradient(180deg, transparent, rgba(220,38,38,0.26)); border-bottom: 2px solid #DC2626;
  animation: scan 3.6s ease-in-out infinite alternate;
}
@keyframes scan { from { top: -64px; } to { top: 100%; } }
.cue-list { display: flex; flex-direction: column; gap: 12px; }
.cue {
  display: flex; gap: 14px; align-items: center; padding: 16px 18px; border-radius: 16px; background: #FFFFFF;
  border: 1px solid var(--card-border); box-shadow: var(--shadow); transition: transform .3s ease, border-color .3s ease; animation: fadeUp .6s ease both;
}
.cue:hover { transform: translateX(8px); border-color: #FCA5A5; }
.cue .dot { flex: 0 0 12px; width: 12px; height: 12px; border-radius: 50%; background: #EF4444; animation: blink 1.6s ease-in-out infinite; }
.cue b { display: block; font-size: .95rem; color: var(--text); }
.cue small { color: var(--muted); font-size: .8rem; }
@media (max-width: 900px) { .demo-split { grid-template-columns: 1fr; } }

/* Button sheen + CTA pulse */
.stButton > button[kind="primary"], .stButton > button[data-testid="stBaseButton-primary"] { position: relative; overflow: hidden; }
.stButton > button[kind="primary"]::after, .stButton > button[data-testid="stBaseButton-primary"]::after {
  content: ""; position: absolute; top: 0; left: -70%; width: 50%; height: 100%; pointer-events: none;
  background: linear-gradient(120deg, transparent, rgba(255,255,255,0.45), transparent); transform: skewX(-20deg);
  animation: sheen 3.2s ease-in-out infinite;
}
.st-key-hero_cta button, .st-key-bottom_cta button { animation: ctapulse 2.4s ease-out infinite; }
@keyframes sheen { 0%, 60% { left: -70%; } 100% { left: 130%; } }
@keyframes ctapulse {
  0% { box-shadow: 0 10px 24px rgba(220,38,38,0.35), 0 0 0 0 rgba(220,38,38,0.45); }
  70%, 100% { box-shadow: 0 10px 24px rgba(220,38,38,0.35), 0 0 0 18px rgba(220,38,38,0); }
}

/* Staggered entrance */
.grid > :nth-child(2), .flow > :nth-child(3), .tl-item:nth-child(2) { animation-delay: .08s; }
.grid > :nth-child(3), .flow > :nth-child(5), .tl-item:nth-child(3) { animation-delay: .16s; }
.grid > :nth-child(4), .flow > :nth-child(7), .tl-item:nth-child(4) { animation-delay: .24s; }
.grid > :nth-child(5), .flow > :nth-child(9), .tl-item:nth-child(5) { animation-delay: .32s; }
.grid > :nth-child(6) { animation-delay: .40s; }
.cue:nth-child(2) { animation-delay: .1s; }
.cue:nth-child(3) { animation-delay: .2s; }

/* Timeline motion */
.timeline::before {
  background: linear-gradient(180deg, #DC2626, #FCA5A5, #DC2626, #FCA5A5, #DC2626);
  background-size: 100% 200%; animation: lineflow 3s linear infinite;
}
.tl-num::after { content: ""; position: absolute; inset: -4px; border-radius: 50%; border: 2px solid #DC2626; animation: ripple 2.4s ease-out infinite; }
.tl-item:nth-child(2) .tl-num::after { animation-delay: .4s; }
.tl-item:nth-child(3) .tl-num::after { animation-delay: .8s; }
.tl-item:nth-child(4) .tl-num::after { animation-delay: 1.2s; }
.tl-item:nth-child(5) .tl-num::after { animation-delay: 1.6s; }
@keyframes lineflow { to { background-position: 0 200%; } }
@keyframes ripple { 0% { transform: scale(1); opacity: .7; } 100% { transform: scale(1.7); opacity: 0; } }

/* Loader extras */
.loader { position: relative; overflow: hidden; }
.loader::after { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 3px; background: linear-gradient(90deg, transparent, #DC2626, transparent); animation: sweep 1.6s ease-in-out infinite; }
.cycle { position: relative; height: 1.6em; margin-top: 12px; }
.cycle span { position: absolute; inset: 0; opacity: 0; font-weight: 700; color: var(--orange-deep); font-size: .9rem; animation: cyc 4.5s infinite; }
.cycle span:nth-child(2) { animation-delay: 1.5s; }
.cycle span:nth-child(3) { animation-delay: 3s; }
@keyframes sweep { 0% { top: 0; opacity: .2; } 50% { top: 100%; opacity: 1; } 100% { top: 0; opacity: .2; } }
@keyframes cyc {
  0% { opacity: 0; transform: translateY(8px); }
  8%, 30% { opacity: 1; transform: translateY(0); }
  38%, 100% { opacity: 0; transform: translateY(-8px); }
}

/* Result flair */
.ring { animation: fillring 1.5s ease-out forwards, glowpulse 2.4s ease-in-out 1.5s infinite; }
@keyframes glowpulse { 0%, 100% { filter: drop-shadow(0 0 0 transparent); } 50% { filter: drop-shadow(0 0 14px var(--accent)); } }
.confetti { position: absolute; inset: 0; pointer-events: none; overflow: hidden; z-index: 3; }
.confetti i { position: absolute; top: -14px; width: 9px; height: 14px; border-radius: 3px; opacity: 0; animation: confall 2s ease-out forwards; }
@keyframes confall { 0% { opacity: 1; transform: translate(0,0) rotate(0); } 100% { opacity: 0; transform: translate(var(--dx), 340px) rotate(540deg); } }
.result.res-fake { animation: pop .6s ease both, shake .5s .35s ease both; }
.result.res-fake .res-badge { animation: blink 1.4s ease-in-out infinite; }
@keyframes shake { 0%,100% { transform: translateX(0); } 20% { transform: translateX(-7px); } 40% { transform: translateX(7px); } 60% { transform: translateX(-4px); } 80% { transform: translateX(4px); } }

/* Donut */
.donut-wrap { display: flex; align-items: center; gap: 28px; flex-wrap: wrap; margin-top: 8px; }
.donut { width: 170px; height: 170px; flex: 0 0 170px; border-radius: 50%; display: flex; align-items: center; justify-content: center; box-shadow: 0 12px 28px rgba(31,41,55,0.12); animation: donutin 1.1s cubic-bezier(.2,.8,.2,1) both; }
.donut-in { width: 120px; height: 120px; border-radius: 50%; background: #FFFFFF; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.donut-in b { font-size: 2rem; font-weight: 900; color: var(--text); line-height: 1; }
.donut-in small { color: var(--muted); font-size: .72rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; margin-top: 4px; }
.donut-bars { flex: 1 1 240px; }
@keyframes donutin { from { opacity: 0; transform: rotate(-140deg) scale(.7); } to { opacity: 1; transform: rotate(0) scale(1); } }

/* ---------------- Dark gradient sidebar + colourful nav ---------------- */
section[data-testid="stSidebar"] {
  background:
    radial-gradient(420px 280px at 0% 0%, rgba(220,38,38,0.30), transparent 62%),
    radial-gradient(420px 340px at 100% 100%, rgba(220,38,38,0.38), transparent 62%),
    linear-gradient(180deg, #140708, #1E0A0D 55%, #2C0B0E) !important;
  border-right: 1px solid rgba(255,255,255,0.08);
  box-shadow: 6px 0 30px rgba(27,21,48,0.28);
}
section[data-testid="stSidebar"] > div { background: transparent !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button { color: #FFFFFF !important; }
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: .55rem; }
.sb-brand { background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.16); box-shadow: 0 10px 30px rgba(0,0,0,0.25); }
.sb-brand .t1 { color: #FFFFFF; }
.sb-brand .t2 { color: #FCA5A5; }
.sb-label { color: #C9AEB2; }
.sb-note { background: rgba(255,255,255,0.06); border: 1px dashed rgba(252,165,165,0.5); color: #EAD8DA; }
.sb-note b { color: #FFFFFF; }
.sb-foot { color: #C9AEB2; }
.sb-foot span { background: #FCA5A5; box-shadow: 0 0 0 4px rgba(252,165,165,0.20); }

/* Nav buttons */
section[data-testid="stSidebar"] [class*="st-key-nav_"] button {
  width: 100%; min-height: 54px; justify-content: flex-start; gap: 14px; padding: 9px 12px;
  border-radius: 16px; border: 1px solid rgba(255,255,255,0.09); background: rgba(255,255,255,0.05);
  box-shadow: none; position: relative; overflow: hidden;
  transition: all .3s cubic-bezier(.2,.8,.2,1);
}
section[data-testid="stSidebar"] [class*="st-key-nav_"] button p { color: #E5E7EB !important; font-weight: 700; font-size: .97rem; margin: 0; }
section[data-testid="stSidebar"] [class*="st-key-nav_"] button::before {
  width: 38px; height: 38px; flex: 0 0 38px; border-radius: 12px; display: flex; align-items: center; justify-content: center;
  font-size: 1.15rem; box-shadow: 0 6px 14px rgba(0,0,0,0.30); transition: transform .3s ease;
}
section[data-testid="stSidebar"] [class*="st-key-nav_"] button::after {
  content: "›"; margin-left: auto; color: #FFFFFF; font-size: 1.3rem; font-weight: 800;
  opacity: 0; transform: translateX(-8px); transition: all .3s ease;
}
section[data-testid="stSidebar"] [class*="st-key-nav_"] button:hover {
  background: rgba(255,255,255,0.13); border-color: rgba(255,255,255,0.28); transform: translateX(6px); color: #FFFFFF;
}
section[data-testid="stSidebar"] [class*="st-key-nav_"] button:hover::before { transform: rotate(-8deg) scale(1.12); }
section[data-testid="stSidebar"] [class*="st-key-nav_"] button:hover::after { opacity: 1; transform: none; }
section[data-testid="stSidebar"] [class*="st-key-nav_"] button:focus { outline: none; }
@keyframes slidein { from { opacity: 0; transform: translateX(-22px); } to { opacity: 1; transform: none; } }
@keyframes navglow {
  0%, 100% { box-shadow: 0 10px 24px var(--glow); }
  50% { box-shadow: 0 14px 36px var(--glow), 0 0 0 4px rgba(255,255,255,0.08); }
}
@keyframes growline { from { width: 0; } to { width: 90px; } }

/* Page header takes on the active page colour */
.page-head::after {
  content: ""; display: block; height: 4px; width: 90px; border-radius: 99px; margin-top: 16px;
  background: linear-gradient(90deg, var(--page-c1, #DC2626), var(--page-c2, #EF4444)); animation: growline 1s ease both;
}
.page-head .badge { border-color: var(--page-c1, #FCA5A5); }
.page-head .badge::before { background: var(--page-c1, #DC2626); }


/* ================= Newspaper edition layer (red & white) ================= */
:root { --ink: #111827; --paper: #FFFDFB; --crimson: #B91C1C; --red: #DC2626; --serif: 'Playfair Display', Georgia, 'Times New Roman', serif; }

.stApp {
  background:
    radial-gradient(760px 460px at 100% 0%, rgba(220,38,38,0.13), transparent 62%),
    radial-gradient(620px 420px at 0% 100%, rgba(254,226,226,0.80), transparent 62%),
    linear-gradient(rgba(255,253,251,0.93), rgba(255,253,251,0.93)),
    url("__NEWSPRINT__") 0 0 / 1100px auto fixed,
    #FFFDFB !important;
}

h1, h2, h3, h4, .hero h1, .page-head h1, .sec-head h2, .cta h2, .glass h3, .res-info h3,
.stat .num-wrap, .sb-brand .t1, .donut-in b, .panel-title, .empty-res h3, .loader h3 { font-family: var(--serif) !important; }
.hero h1 { letter-spacing: -0.02em; }

/* Masthead */
.mast { margin: 0 0 24px; animation: fadeUp .6s ease both; }
.mast-top {
  display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding: 8px 2px;
  border-top: 4px solid var(--ink); border-bottom: 1px solid var(--ink);
  font-size: .7rem; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; color: #374151;
}
.mast-top .live { color: var(--red); display: inline-flex; align-items: center; gap: 8px; }
.mast-top .live::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: var(--red); animation: blink 1.1s ease-in-out infinite; box-shadow: 0 0 0 4px rgba(220,38,38,0.2); }
.mast-title { display: flex; align-items: center; justify-content: center; gap: 16px; padding: 16px 0 4px; text-align: center; }
.mast-title svg { flex: 0 0 auto; animation: float 4s ease-in-out infinite; filter: drop-shadow(0 8px 14px rgba(220,38,38,0.35)); }
.mast-title .name { font-family: var(--serif); font-weight: 900; font-size: clamp(1.7rem, 5vw, 3.6rem); line-height: 1; letter-spacing: -0.02em; color: var(--ink); }
.mast-title .name em { color: var(--red); font-style: italic; }
.mast-sub { text-align: center; font-family: var(--serif); font-style: italic; color: var(--muted); font-size: 1rem; padding: 4px 0 14px; }
.mast-rule { border-top: 3px double var(--ink); }
.mast.compact { margin-bottom: 16px; }

/* Hero as a framed front page */
.hero {
  border-radius: 10px; border: 1px solid var(--ink); margin: 6px 6px 0;
  background: linear-gradient(135deg, rgba(255,255,255,0.96) 0%, rgba(254,242,242,0.94) 55%, rgba(254,226,226,0.92) 100%);
  box-shadow: 0 0 0 5px #FFFDFB, 0 0 0 6px var(--ink), 0 28px 60px rgba(220,38,38,0.20);
}
.hero .badge { background: var(--red); color: #FFFFFF; border-color: var(--red); border-radius: 4px; box-shadow: 0 6px 16px rgba(220,38,38,0.35); }
.hero .badge::before { background: #FFFFFF; }
.hero p { font-family: var(--serif); font-size: 1.12rem; }
.pill { border-radius: 4px; border-color: var(--ink); background: #FFFFFF; }

/* Newspaper clipping with stamp */
.clipping {
  position: absolute; z-index: 4; right: -14px; bottom: -6px; width: 140px; padding: 12px 12px 18px;
  background: #FFFDFB; border: 1px solid #D1D5DB; box-shadow: 0 16px 32px rgba(17,24,39,0.24);
  transform: rotate(7deg); animation: sway 6s ease-in-out infinite;
}
.clipping b { display: block; font-family: var(--serif); font-size: .74rem; font-weight: 900; letter-spacing: .06em; border-bottom: 2px solid var(--ink); padding-bottom: 5px; margin-bottom: 8px; color: var(--ink); }
.clipping i { display: block; height: 4px; border-radius: 2px; background: #D1D5DB; margin: 7px 0; }
.clipping i:nth-of-type(2) { width: 86%; }
.clipping i:nth-of-type(3) { width: 64%; }
.clipping i:nth-of-type(4) { width: 92%; }
.stamp {
  display: inline-block; font-family: var(--serif); font-weight: 900; letter-spacing: .14em; text-transform: uppercase;
  border: 3px double currentColor; border-radius: 6px; padding: 3px 11px; color: var(--red);
  background: rgba(255,255,255,0.88); transform: rotate(-14deg); white-space: nowrap; pointer-events: none;
}
.clipping .stamp { position: absolute; left: 14px; bottom: 16px; font-size: 1.1rem; animation: stamploop 5s ease-in infinite; }
.ring { position: relative; }
.ring .stamp { position: absolute; right: -36px; bottom: -6px; font-size: .95rem; animation: stampslam .75s cubic-bezier(.2,.9,.3,1.2) .9s both; }
.stamp.s-real { color: #15803D; }
.stamp.s-fake { color: var(--red); }
.stamp.s-unknown { color: #B45309; }
@keyframes sway { 0%, 100% { transform: rotate(7deg) translateY(0); } 50% { transform: rotate(4deg) translateY(-8px); } }
@keyframes stampslam {
  0% { opacity: 0; transform: rotate(-14deg) scale(2.6); }
  55% { opacity: 1; transform: rotate(-14deg) scale(.92); }
  75% { transform: rotate(-14deg) scale(1.06); }
  100% { opacity: 1; transform: rotate(-14deg) scale(1); }
}
@keyframes stamploop {
  0%, 6% { opacity: 0; transform: rotate(-14deg) scale(2.6); }
  14% { opacity: 1; transform: rotate(-14deg) scale(.92); }
  19% { opacity: 1; transform: rotate(-14deg) scale(1.06); }
  24%, 82% { opacity: 1; transform: rotate(-14deg) scale(1); }
  94%, 100% { opacity: 0; transform: rotate(-14deg) scale(1); }
}

/* Breaking-news ticker */
.ticker {
  display: flex; align-items: stretch; padding: 0; border: 0; border-radius: 6px; margin: 26px 0 4px;
  background: linear-gradient(90deg, #7F1D1D, #B91C1C 40%, #DC2626);
  -webkit-mask-image: none; mask-image: none; box-shadow: 0 12px 26px rgba(185,28,28,0.30);
}
.ticker-label {
  flex: 0 0 auto; display: flex; align-items: center; gap: 9px; padding: 0 18px; background: var(--ink); color: #FFFFFF;
  font-weight: 900; font-size: .78rem; letter-spacing: .16em; text-transform: uppercase; z-index: 2;
}
.ticker-label::before { content: ""; width: 9px; height: 9px; border-radius: 50%; background: #EF4444; box-shadow: 0 0 0 4px rgba(239,68,68,0.30); animation: blink 1s ease-in-out infinite; }
.ticker-view { overflow: hidden; flex: 1 1 auto; padding: 12px 0; }
.ticker-track span { color: #FFFFFF; text-transform: none; letter-spacing: .02em; font-size: .9rem; }
.ticker-track span::before { color: #FCA5A5; }

/* Newspaper section heads */
.sec-head { margin: 36px 0 12px; }
.sec-head h2 { display: flex; align-items: center; gap: 12px; border-bottom: 1px solid var(--ink); padding-bottom: 8px; }
.sec-head h2::before { content: ""; flex: 0 0 12px; height: 26px; background: var(--red); }
.sec-head p { margin-top: 8px; }
.page-head { border-top: 3px double var(--ink); padding-top: 16px; }
.page-head h1 { font-size: 2.6rem; }
.page-head .badge { border-radius: 4px; background: var(--red); color: #FFFFFF; border-color: var(--red); }
.page-head .badge::before { background: #FFFFFF; }

/* Columns of text, drop cap and pull quote */
.edition {
  column-count: 3; column-gap: 36px; column-rule: 1px solid #D1D5DB; margin: 14px 0 8px;
  font-family: var(--serif); font-size: 1.02rem; line-height: 1.75; text-align: justify; hyphens: auto;
  animation: fadeUp .7s ease both;
}
.edition p { margin: 0 0 14px; color: #374151; }
.edition h4 { font-size: .95rem; margin: 0 0 6px; text-transform: uppercase; letter-spacing: .1em; color: var(--red) !important; break-after: avoid; }
.edition h4:first-child + p::first-letter { float: left; font-size: 3.7rem; line-height: .8; padding: 7px 10px 0 0; font-weight: 900; color: var(--red); }
.pullquote {
  position: relative; margin: 20px 0 8px; padding: 22px 30px; text-align: center; border-top: 3px solid var(--ink); border-bottom: 1px solid var(--ink);
  font-family: var(--serif); font-style: italic; font-weight: 600; font-size: 1.55rem; line-height: 1.4; color: var(--red);
  background: linear-gradient(90deg, transparent, rgba(254,226,226,0.55), transparent);
}
.pullquote::before { content: "\\201C"; position: absolute; left: 14px; top: -6px; font-size: 5rem; line-height: 1; color: rgba(220,38,38,0.25); font-style: normal; }
@media (max-width: 900px) { .edition { column-count: 2; } }
@media (max-width: 640px) { .edition { column-count: 1; } .pullquote { font-size: 1.2rem; padding: 18px 16px; } .clipping { transform: rotate(5deg) scale(.85); } }

/* Colour-graded card icons: red, ink, rose, gold */
.grid > .glass:nth-child(4n+2) .icon-box { background: linear-gradient(135deg, #F3F4F6, #D1D5DB); border-color: #9CA3AF; box-shadow: 0 6px 14px rgba(17,24,39,0.18); }
.grid > .glass:nth-child(4n+2)::before { background: linear-gradient(90deg, #111827, #6B7280); }
.grid > .glass:nth-child(4n+3) .icon-box { background: linear-gradient(135deg, #FFE4E6, #FDA4AF); border-color: #FB7185; box-shadow: 0 6px 14px rgba(225,29,72,0.22); }
.grid > .glass:nth-child(4n+3)::before { background: linear-gradient(90deg, #E11D48, #FDA4AF); }
.grid > .glass:nth-child(4n+4) .icon-box { background: linear-gradient(135deg, #FEF3C7, #FDE68A); border-color: #FCD34D; box-shadow: 0 6px 14px rgba(217,119,6,0.20); }
.grid > .glass:nth-child(4n+4)::before { background: linear-gradient(90deg, #D97706, #FCD34D); }
.glass, .flow-step, .cue, .scanbox, .result, .loader, .msg { border-radius: 14px; }
.glass { border-top: 3px solid var(--ink); }
.glass:hover { border-top-color: var(--red); }

/* Left-aligned nav labels, 4-up stat rows */
section[data-testid="stSidebar"] [class*="st-key-nav_"] button > div { width: 100%; justify-content: flex-start; text-align: left; }
section[data-testid="stSidebar"] [class*="st-key-nav_"] button p { text-align: left; }
.grid.stats { grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); }

/* Footer */
.foot { margin-top: 40px; }
.foot-rule { border-top: 3px double var(--ink); }
.foot-row { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding: 12px 2px 4px; font-size: .78rem; color: var(--muted); font-weight: 600; }

/* Sidebar masthead touches */
.sb-brand { border-radius: 12px; }
section[data-testid="stSidebar"] .sb-brand .t1 { font-size: 1.1rem; }

/* ================= Polish layer: notepad, press, spectrum, bento ================= */
/* Reporter's notepad input */
.stTextArea textarea {
  font-family: Georgia, 'Times New Roman', serif !important; font-size: 1.05rem !important;
  line-height: 32px !important; padding: 10px 20px 10px 66px !important;
  background-color: #FFFEFB !important; background-attachment: local !important;
  background-position: 0 0, 0 10px !important;
  background-image:
    linear-gradient(90deg, transparent 50px, rgba(220,38,38,0.50) 50px, rgba(220,38,38,0.50) 52px, transparent 52px),
    repeating-linear-gradient(transparent 0, transparent 31px, rgba(220,38,38,0.15) 31px, rgba(220,38,38,0.15) 32px) !important;
  border: 1.5px solid var(--ink) !important; border-radius: 10px !important;
  box-shadow: 8px 8px 0 rgba(17,24,39,0.10) !important;
}
.stTextArea textarea:focus { box-shadow: 8px 8px 0 rgba(220,38,38,0.22), 0 0 0 3px rgba(220,38,38,0.18) !important; border-color: var(--red) !important; }
.stButton > button:focus-visible { outline: 3px solid rgba(220,38,38,0.35); outline-offset: 2px; }

/* Printing-press loader */
.press { display: flex; justify-content: center; margin: 0 auto 18px; }
.sheet { position: relative; display: block; width: 96px; padding: 16px 14px 12px; background: #FFFDFB; border: 1.5px solid var(--ink); border-radius: 4px; box-shadow: 6px 6px 0 rgba(17,24,39,0.12); animation: sheetbob 1.8s ease-in-out infinite; overflow: hidden; }
.sheet i { display: block; height: 5px; margin: 0 0 9px; border-radius: 3px; background: linear-gradient(90deg, var(--ink), var(--ink)) no-repeat #E5E7EB; background-size: 0 100%; animation: typeline 1.8s ease-in-out infinite; }
.sheet i:nth-child(1) { width: 100%; }
.sheet i:nth-child(2) { width: 82%; animation-delay: .15s; }
.sheet i:nth-child(3) { width: 94%; animation-delay: .3s; }
.sheet i:nth-child(4) { width: 70%; animation-delay: .45s; }
.sheet i:nth-child(5) { width: 88%; animation-delay: .6s; }
.sheet b { position: absolute; left: 0; right: 0; height: 22px; top: -22px; background: linear-gradient(180deg, transparent, rgba(220,38,38,0.35)); border-bottom: 2px solid var(--red); animation: scan 1.8s ease-in-out infinite alternate; }
@keyframes typeline { 0% { background-size: 0 100%; } 55%, 100% { background-size: 100% 100%; } }
@keyframes sheetbob { 0%, 100% { transform: translateY(0) rotate(-1.5deg); } 50% { transform: translateY(-6px) rotate(1.5deg); } }

/* Credibility spectrum */
.spectrum { margin-top: 22px; padding-top: 16px; border-top: 1px dashed #D1D5DB; }
.spec-bar { position: relative; height: 12px; border-radius: 99px; background: linear-gradient(90deg, #DC2626, #FCA5A5 38%, #E5E7EB 50%, #86EFAC 62%, #16A34A); box-shadow: inset 0 0 0 1px rgba(17,24,39,0.08); }
.spec-pin { position: absolute; top: 50%; left: 50%; width: 22px; height: 22px; margin: -11px 0 0 -11px; border-radius: 50%; background: #FFFFFF; border: 4px solid var(--ink); box-shadow: 0 6px 14px rgba(17,24,39,0.35); animation: pinmove 1.4s cubic-bezier(.2,.8,.2,1) .4s forwards; }
.spec-lbl { display: flex; justify-content: space-between; margin-top: 10px; font-size: .72rem; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.spec-note { margin-top: 4px; font-size: .72rem; color: var(--muted); }
@keyframes pinmove { from { left: 50%; } to { left: var(--x); } }

/* Bento features */
.bento { display: grid; gap: 20px; margin: 14px 0 8px; grid-template-columns: 1.15fr 1fr 1fr; grid-template-areas: "main b c" "main d d"; }
.bento > .bt-main { grid-area: main; }
.bento > .glass:nth-of-type(1), .bento > .glass:nth-child(2) { grid-area: b; }
.bento > .glass:nth-child(3) { grid-area: c; }
.bento > .glass:nth-child(4) { grid-area: d; }
.bento > .glass { margin: 0; }
.bt-main {
  position: relative; overflow: hidden; border-radius: 14px; padding: 30px 28px; color: #FFFFFF;
  background: radial-gradient(420px 260px at 100% 0%, rgba(220,38,38,0.55), transparent 65%), linear-gradient(160deg, #111827 0%, #2B0B0E 100%);
  box-shadow: 0 22px 46px rgba(17,24,39,0.30); border-top: 3px solid var(--red); animation: fadeUp .6s ease both;
  display: flex; flex-direction: column; justify-content: flex-end; min-height: 300px; transition: transform .35s ease, box-shadow .35s ease;
}
.bt-main:hover { transform: translateY(-6px); box-shadow: 0 30px 56px rgba(220,38,38,0.28); }
.bt-mark { position: absolute; top: 18px; right: -18px; opacity: .22; animation: float 5s ease-in-out infinite; }
.bt-kicker { position: relative; font-size: .7rem; font-weight: 800; letter-spacing: .16em; text-transform: uppercase; color: #FCA5A5; margin-bottom: 8px; }
.bt-main h3 { position: relative; color: #FFFFFF !important; font-size: 1.9rem; margin: 0 0 10px; }
.bt-main p { position: relative; color: #E5E7EB; font-size: .97rem; line-height: 1.7; margin: 0 0 16px; max-width: 420px; }
.bt-link { position: relative; font-weight: 800; font-size: .85rem; color: #FFFFFF; border-bottom: 2px solid var(--red); align-self: flex-start; padding-bottom: 2px; }
@media (max-width: 900px) { .bento { grid-template-columns: 1fr 1fr; grid-template-areas: "main main" "b c" "d d"; } .bt-main { min-height: 240px; } }
@media (max-width: 640px) { .bento { grid-template-columns: 1fr; grid-template-areas: "main" "b" "c" "d"; } }

.result .bar > i { background: linear-gradient(90deg, var(--accent), var(--accent-border)); }

/* Ornament divider */
.orn { display: flex; align-items: center; gap: 16px; margin: 30px 0 6px; color: var(--red); font-size: .9rem; letter-spacing: .5em; }
.orn::before, .orn::after { content: ""; flex: 1; height: 1px; background: linear-gradient(90deg, transparent, var(--ink)); }
.orn::after { background: linear-gradient(270deg, transparent, var(--ink)); }

/* Scroll-reveal (progressive enhancement: Chrome/Edge) */
@supports (animation-timeline: view()) {
  .grid > .glass, .flow-step, .cue, .tl-item, .edition, .pullquote, .scanbox, .cta {
    animation: reveal linear backwards; animation-timeline: view(); animation-range: entry 0% entry 38%;
  }
}
@keyframes reveal { from { opacity: 0; transform: translateY(34px) scale(.97); } to { opacity: 1; transform: none; } }

/* ---------------- Animations ---------------- */
@keyframes fadeUp { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: translateY(0); } }
@keyframes pop { from { opacity: 0; transform: scale(.96); } to { opacity: 1; transform: scale(1); } }
@keyframes float { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-10px); } }
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes shine { to { background-position: 200% center; } }
@keyframes blink { 0%,100% { opacity: 1; transform: scale(1); } 50% { opacity: .35; transform: scale(.8); } }
@keyframes drift { from { transform: translate(0,0); } to { transform: translate(-30px, 24px); } }
@keyframes pulseglow { 0%,100% { transform: scale(1); opacity: .8; } 50% { transform: scale(1.25); opacity: .45; } }
@keyframes bounce { 0%,80%,100% { transform: scale(.6); opacity: .5; } 40% { transform: scale(1.1); opacity: 1; } }
@keyframes nudge { 0%,100% { transform: translateX(0); } 50% { transform: translateX(5px); } }
@keyframes fillring { to { --p: var(--tp); --n: var(--tn); } }
@keyframes growbar { to { width: var(--w); } }

/* ---------------- Responsive ---------------- */
@media (max-width: 900px) {
  .hero { padding: 34px 24px; border-radius: 26px; }
  .hero h1 { font-size: 2.3rem; }
  .hero-visual { width: 240px; height: 240px; flex-basis: 240px; }
  .orbit { width: 210px; height: 210px; }
  .orbit.o2 { width: 150px; height: 150px; }
  .flow { flex-direction: column; }
  .flow-arrow { width: 100%; flex-basis: 28px; transform: rotate(90deg); height: 28px; }
  .page-head h1 { font-size: 1.8rem; }
}
@media (max-width: 640px) {
  .block-container { padding-left: 1rem !important; padding-right: 1rem !important; }
  .hero h1 { font-size: 1.9rem; }
  .hero p { font-size: .98rem; }
  .grid, .grid.wide { grid-template-columns: 1fr; }
  .res-body { justify-content: center; text-align: center; }
  .cta { padding: 28px 20px; }
  .cta h2 { font-size: 1.4rem; }
  .chip { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  * { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; transition-duration: 0.01ms !important; }
}
</style>
"""


# ----------------------------------------------------------------------------
# Reusable UI components
# ----------------------------------------------------------------------------
@lru_cache(maxsize=1)
def newsprint_uri() -> str:
    """Inline SVG of greeked newspaper columns (headlines, photo boxes, body text)
    used as a faint full-page background. No external image is needed."""
    rnd = random.Random(11)
    w, h, cols = 1100, 780, 4
    colw = (w - 60) / cols
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<g fill="#111827">',
        f'<rect x="30" y="12" width="{w - 60}" height="3"/><rect x="30" y="19" width="{w - 60}" height="1"/>',
    ]
    for c in range(cols):
        x = 30 + c * colw + 10
        cw = colw - 20
        if c:
            out.append(f'<rect x="{x - 10:.1f}" y="28" width="1" height="{h - 48}"/>')
        y = 36
        for k in range(2 + c % 2):
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{cw * (0.96 - 0.17 * k):.1f}" height="13"/>')
            y += 19
        y += 8
        if c % 2 == 0:
            out.append(
                f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="118" fill="none" stroke="#111827" stroke-width="1.5"/>'
                f'<path d="M{x:.1f} {y + 118} L{x + cw * 0.38:.1f} {y + 58} L{x + cw * 0.58:.1f} {y + 90} '
                f'L{x + cw * 0.78:.1f} {y + 46} L{x + cw:.1f} {y + 118} Z" opacity=".55"/>'
            )
            y += 130
        while y < h - 24:
            if rnd.random() < 0.14:
                out.append(f'<rect x="{x:.1f}" y="{y + 2}" width="{cw * 0.5:.1f}" height="9"/>')
                y += 22
                continue
            for _ in range(rnd.randint(5, 9)):
                if y >= h - 20:
                    break
                ln = cw if rnd.random() > 0.14 else cw * rnd.uniform(0.4, 0.8)
                out.append(f'<rect x="{x:.1f}" y="{y}" width="{ln:.1f}" height="3" opacity=".7"/>')
                y += 8
            y += 10
    out.append("</g></svg>")
    return "data:image/svg+xml;charset=utf-8," + quote("".join(out))


def masthead(page: str) -> None:
    """Newspaper masthead: full on Home, a slim dateline bar on the other pages."""
    today = date.today().strftime("%A, %d %B %Y")
    full = page == "Home"
    title = ""
    rule = ""
    if full:
        title = (
            f'<div class="mast-title">{shield(54)}'
            '<span class="name">The Misinformation <em>Shield</em></span></div>'
            '<div class="mast-sub">Fake-news detection, powered by NLP and machine learning</div>'
        )
        rule = '<div class="mast-rule"></div>'
    render(
        f'<div class="mast{"" if full else " compact"}"><div class="mast-top">'
        f'<span class="live">Live edition</span><span>{esc(page)}</span><span>{today}</span></div>'
        f"{title}{rule}</div>"
    )


def footer() -> None:
    render(
        '<div class="foot"><div class="foot-rule"></div><div class="foot-row">'
        "<span>© Misinformation Shield · MCA Final-Year Project</span>"
        "<span>Predictions are model outputs, not fact-checks. Always verify with trusted sources.</span>"
        "</div></div>"
    )


def card(icon: str, title: str, body: str, tip: str = "") -> str:
    """Static (trusted) card markup."""
    t = f' title="{esc(tip)}"' if tip else ""
    return (
        f'<div class="glass"{t}><div class="icon-box">{icon}</div>'
        f"<h3>{title}</h3><p>{body}</p></div>"
    )


def bullet_card(icon: str, title: str, items: list) -> str:
    lis = "".join(f"<li>{i}</li>" for i in items)
    return (
        f'<div class="glass"><div class="icon-box">{icon}</div>'
        f"<h3>{title}</h3><ul>{lis}</ul></div>"
    )


def grid(cards: list, wide: bool = False) -> None:
    render(f'<div class="grid{" wide" if wide else ""}">{"".join(cards)}</div>')


def section_head(title: str, sub: str = "") -> None:
    s = f"<p>{sub}</p>" if sub else ""
    render(f'<div class="sec-head"><h2>{title}</h2>{s}</div>')


def page_head(badge: str, title: str, sub: str) -> None:
    render(
        f'<div class="page-head"><span class="badge">{badge}</span>'
        f"<h1>{title}</h1><p>{sub}</p></div>"
    )


def sparks(n: int = 14) -> str:
    """Deterministic floating particles for the hero background."""
    out = []
    for i in range(n):
        left = (i * 37 + 11) % 97
        size = 4 + (i * 5) % 9
        dur = 7 + (i * 3) % 7
        delay = -((i * 13) % 11)
        out.append(
            f'<i class="spark" style="left:{left}%;width:{size}px;height:{size}px;'
            f'animation-duration:{dur}s;animation-delay:{delay}s"></i>'
        )
    return "".join(out)


def ticker(items: list, label: str = "Breaking") -> str:
    track = "".join(f"<span>{i}</span>" for i in items) * 2
    return (
        f'<div class="ticker"><div class="ticker-label">{label}</div>'
        f'<div class="ticker-view"><div class="ticker-track">{track}</div></div></div>'
    )


def confetti(kind: str) -> str:
    """Short celebratory burst, shown only for a Real result."""
    if kind != "real":
        return ""
    colors = ["#DC2626", "#22C55E", "#FCA5A5", "#16A34A", "#EF4444"]
    bits = [
        f'<i style="left:{(i * 53 + 7) % 100}%;background:{colors[i % 5]};'
        f'animation-delay:{(i % 6) * 0.08:.2f}s;--dx:{((i * 29) % 60) - 30}px"></i>'
        for i in range(18)
    ]
    return '<div class="confetti">' + "".join(bits) + "</div>"


def stat_card(value: int, label: str, suffix: str = "") -> str:
    return (
        f'<div class="glass stat"><div class="num-wrap">'
        f'<span class="count" style="--target:{int(value)}"></span>{suffix}</div>'
        f'<div class="lbl">{label}</div></div>'
    )


def cta_button(label: str, key: str, target: str = "News Detection") -> None:
    c1, _ = st.columns([1, 2])
    with c1:
        st.button(
            label, key=key, type="primary", on_click=go_to, args=(target,),
            use_container_width=True,
        )


# ----------------------------------------------------------------------------
# Backend + result handling
# ----------------------------------------------------------------------------
def call_backend(text: str):
    """POST to the existing FastAPI backend. Returns (data, error_message)."""
    try:
        resp = requests.post(API_URL, json={"text": text}, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
    except requests.exceptions.Timeout:
        return None, (
            f"The request timed out after {REQUEST_TIMEOUT} seconds. "
            "The backend may be busy or the text may be too long. Please try again."
        )
    except requests.exceptions.ConnectionError:
        return None, (
            "Could not connect to the backend. Make sure the FastAPI server is "
            f"running at {API_URL.rsplit('/', 1)[0]} (e.g. "
            "<code>uvicorn main:app --reload</code>)."
        )
    except requests.exceptions.HTTPError:
        code = resp.status_code if resp is not None else "unknown"
        return None, f"The backend returned an error (HTTP {code}). Please check the server logs."
    except requests.exceptions.RequestException as exc:
        return None, f"Unexpected request error: {esc(exc)}"

    try:
        data = resp.json()
    except ValueError:
        return None, "The backend returned a response that is not valid JSON."

    if not isinstance(data, dict) or "prediction" not in data:
        return None, "The backend response is missing the expected <code>prediction</code> key."
    return data, None


def classify(prediction) -> str:
    """Map the backend label to a visual class: real / fake / unknown."""
    p = str(prediction).strip().lower()
    if "fake" in p or "false" in p:
        return "fake"
    if "real" in p or "true" in p:
        return "real"
    return "unknown"


def confidence_percent(conf):
    """Return the backend confidence as a 0-100 float, or None if unavailable.
    Values in [0, 1] are treated as fractions; larger values as percentages."""
    try:
        value = float(conf)
    except (TypeError, ValueError):
        return None
    if value != value:  # NaN
        return None
    if 0.0 <= value <= 1.0:
        value *= 100.0
    return max(0.0, min(100.0, value))


STAMP_TEXT = {"real": "Real", "fake": "Fake", "unknown": "Unknown"}

RESULT_META = {
    "real": ("✅ REAL NEWS", "Real News",
             "The model considers this text consistent with credible, genuine reporting."),
    "fake": ("🚫 FAKE NEWS", "Fake News",
             "The model found patterns that resemble misleading or fabricated content."),
    "unknown": ("❔ UNKNOWN", "Unknown Result",
                "The backend returned a label this interface does not recognise as Real or Fake."),
}


def result_card(result: dict) -> str:
    prediction = result.get("prediction")
    confidence = result.get("confidence")
    kind = classify(prediction)
    badge, title, desc = RESULT_META[kind]
    pct = confidence_percent(confidence)
    stamp = f'<span class="stamp s-{kind}">{STAMP_TEXT[kind]}</span>'

    if pct is None:
        ring = (
            '<div class="ring" style="--p:0"><div class="ring-in">'
            '<span class="ring-num" style="animation:none;counter-reset:none">N/A</span>'
            f"<small>confidence</small></div>{stamp}</div>"
        )
        bar = ""
        raw_conf = "not provided"
    else:
        ring = (
            f'<div class="ring" style="--tp:{pct:.2f};--tn:{round(pct)}">'
            f'<div class="ring-in"><span class="ring-num"></span><small>confidence</small></div>{stamp}</div>'
        )
        bar = (
            f'<div class="bar"><i style="--w:{pct:.2f}%"></i></div>'
            f'<div class="bar-lbl"><span>0%</span><span>Confidence: {pct:.2f}%</span><span>100%</span></div>'
        )
        raw_conf = esc(confidence)

    spectrum = ""
    if pct is not None and kind in ("real", "fake"):
        pos = 50 + pct / 2 if kind == "real" else 50 - pct / 2
        spectrum = (
            '<div class="spectrum"><div class="spec-bar">'
            f'<i class="spec-pin" style="--x:{pos:.1f}%"></i></div>'
            '<div class="spec-lbl"><span>Fake</span><span>Uncertain</span><span>Real</span></div>'
            '<div class="spec-note">Pin position is derived from the predicted label and its confidence.</div></div>'
        )

    return (
        f'<div class="result res-{kind}">{confetti(kind)}'
        f'<div class="res-top"><span class="res-badge">{badge}</span>'
        f'<span class="res-src">Live backend response</span></div>'
        f'<div class="res-body">{ring}'
        f'<div class="res-info"><h3>{title}</h3><p>{desc}</p>'
        f'<span class="raw">prediction = {esc(prediction)} &nbsp;|&nbsp; confidence = {raw_conf}</span></div>'
        f"</div>{bar}{spectrum}</div>"
    )


LOADER_HTML = """
<div class="loader">
<div class="press"><span class="sheet"><i></i><i></i><i></i><i></i><i></i><b></b></span></div>
<h3>Setting the story in type…</h3>
<p>Sending text to the detection model <span class="dots"><span></span><span></span><span></span></span></p>
<div class="cycle"><span>🧹 Cleaning text</span><span>🔢 Extracting features</span><span>🤖 Running the model</span></div>
</div>
"""


# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
# Per-page colour identity: (icon, gradient start, gradient end, glow colour)
NAV_STYLE = {
    "Home": (PAGE_ICONS["Home"], "#DC2626", "#EF4444", "rgba(220,38,38,0.55)"),
    "News Detection": (PAGE_ICONS["News Detection"], "#B91C1C", "#DC2626", "rgba(185,28,28,0.55)"),
    "How It Works": (PAGE_ICONS["How It Works"], "#9F1239", "#E11D48", "rgba(190,18,60,0.55)"),
    "About Project": (PAGE_ICONS["About Project"], "#4B5563", "#9CA3AF", "rgba(156,163,175,0.40)"),
    "Insights": (PAGE_ICONS["Insights"], "#7F1D1D", "#B91C1C", "rgba(127,29,29,0.60)"),
}


def nav_css(active: str) -> str:
    """Per-item icon tiles, entrance animation and the active-page highlight."""
    rules = []
    for i, page in enumerate(PAGES):
        icon, c1, c2, _ = NAV_STYLE[page]
        rules.append(f".st-key-nav_{i}{{animation:slidein .5s ease {i * 0.07:.2f}s both;}}")
        rules.append(
            f'.st-key-nav_{i} button::before{{content:"{icon}";'
            f"background:linear-gradient(135deg,{c1},{c2});}}"
        )
    a = PAGES.index(active)
    _, c1, c2, glow = NAV_STYLE[active]
    p = f'section[data-testid="stSidebar"] div.st-key-nav_{a}'
    rules.append(
        f"{p} button{{--glow:{glow};background:linear-gradient(135deg,{c1},{c2}) !important;"
        f"border-color:transparent !important;transform:translateX(6px);"
        f"animation:navglow 2.4s ease-in-out infinite;}}"
    )
    rules.append(f"{p} button p{{color:#FFFFFF !important;}}")
    rules.append(
        f"{p} button::before{{background:rgba(255,255,255,0.24) !important;"
        f"box-shadow:inset 0 0 0 1px rgba(255,255,255,0.45);}}"
    )
    rules.append(
        f'{p} button::after{{content:"●" !important;opacity:1 !important;transform:none !important;'
        f"font-size:.7rem;animation:blink 1.6s ease-in-out infinite;}}"
    )
    rules.append(f":root{{--page-c1:{c1};--page-c2:{c2};}}")
    return "<style>" + "".join(rules) + "</style>"


def render_sidebar() -> None:
    with st.sidebar:
        render(
            f"""
            <div class="sb-brand">
            {shield(42)}
            <div><div class="t1">Misinformation Shield</div>
            <div class="t2">AI Fake News Detection</div></div>
            </div>
            <div class="sb-label">Navigation</div>
            """
        )
        for i, page in enumerate(PAGES):
            st.button(
                page, key=f"nav_{i}", on_click=go_to, args=(page,),
                use_container_width=True,
            )
        render(
            """
            <div class="sb-note"><b>💡 Tip:</b> Paste a full news paragraph for the most
            reliable analysis. Very short text gives the model less to work with.</div>
            <div class="sb-foot"><span></span>Endpoint · 127.0.0.1:8000</div>
            """
        )
    render(nav_css(st.session_state["nav_page"]))


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
def page_home() -> None:
    render(
        f"""
        <div class="hero"><div class="hero-dots"></div>{sparks()}
        <div class="hero-inner">
        <div class="hero-text">
        <span class="badge">Breaking • AI-Powered • NLP</span>
        <h1>Catch <span class="rotator"><span class="grad-text">fake news</span><span class="grad-text">viral hoaxes</span><span class="grad-text">false claims</span><span class="grad-text">fake news</span></span><br>before it spreads.</h1>
        <p>Misinformation Shield analyzes news text with <b>Natural Language Processing</b> and a
        trained <b>machine learning model</b> to classify it as Real or Fake, with a confidence
        score, in seconds.</p>
        <div class="pills"><span class="pill">Instant analysis</span>
        <span class="pill">Confidence score</span><span class="pill">NLP powered</span></div>
        </div>
        <div class="hero-visual">
        <div class="glow"></div><div class="orbit"></div><div class="orbit o2"></div>
        <div class="hero-logo">{shield(150)}</div>
        <span class="chip c1">✅ Real</span><span class="chip c2">🚫 Fake</span><span class="chip c3">🧠 NLP</span>
        <div class="clipping"><b>BREAKING NEWS</b><i></i><i></i><i></i><i></i><span class="stamp">Fake</span></div>
        </div></div></div>
        """
    )
    st.write("")
    cta_button("🚀  Start Detecting News", key="hero_cta")

    render(ticker([
        "Paste an article, get a verdict and confidence score",
        "Text is cleaned, converted to features and classified",
        "Built with Python, FastAPI and Streamlit",
        "A first-pass screening tool, not a final fact-check",
        "Always verify important claims with trusted sources",
    ]))

    section_head("Project at a glance", "Facts about this application (not model performance metrics).")
    render(
        '<div class="grid stats">'
        + stat_card(5, "Application pages")
        + stat_card(2, "Classes: Real & Fake")
        + stat_card(5, "Pipeline stages")
        + stat_card(1, "REST prediction endpoint")
        + "</div>"
    )

    section_head("Today's edition", "What the project does, in plain language.")
    render(
        """
        <div class="edition">
        <h4>The problem</h4>
        <p>False stories travel faster than fact-checkers can respond. A reader scrolling through a feed
        rarely has time to verify every headline, and sensational wording is designed to be shared
        before it is questioned.</p>
        <h4>The approach</h4>
        <p>Misinformation Shield screens the language of an article. The text is cleaned, converted into
        numerical features and passed to a trained machine-learning classifier that returns a Real or
        Fake label.</p>
        <h4>The verdict</h4>
        <p>Every label arrives with the model's own confidence score. Treat it as a first-pass signal,
        not a final ruling, and cross-check important claims with trusted sources.</p>
        </div>
        <div class="pullquote">Read the label together with its confidence, never the label alone.</div>
        """
    )

    section_head("Powerful features", "Everything you need to check an article quickly.")
    render(
        f"""
        <div class="bento">
        <div class="bt-main"><div class="bt-mark">{shield(150)}</div>
        <span class="bt-kicker">Lead feature</span>
        <h3>Instant detection</h3>
        <p>Paste any article and receive a Real or Fake verdict from the trained model in moments,
        together with the model's own confidence score.</p>
        <span class="bt-link">Press “Analyze News” to try it →</span></div>
        {card("📈", "Confidence score", "Every prediction carries the model's confidence so you can judge how strong the signal is.", "Real backend value")}
        {card("🧠", "NLP powered", "Text is cleaned and turned into numerical features that capture how an article is written.", "Natural Language Processing")}
        {card("🔌", "API driven", "The interface talks to a FastAPI backend through one simple JSON prediction endpoint.", "FastAPI")}
        </div>
        <div class="orn"><span>✦ ✦ ✦</span></div>
        """
    )

    section_head(
        "See the shield in action",
        "An animated illustration of wording that often raises suspicion. Not a real prediction.",
    )
    render(
        """
        <div class="demo-split">
        <div class="scanbox"><div class="scanbeam"></div>
        <span class="badge demo">Animated illustration</span>
        <p class="scan-text">Scientists <mark>SECRETLY</mark> confirm that this cures
        <mark>every disease</mark> in just 3 days. <mark>Share before it gets deleted!!!</mark></p></div>
        <div class="cue-list">
        <div class="cue"><span class="dot"></span><div><b>Sensational wording</b><small>Loud, emotional language</small></div></div>
        <div class="cue"><span class="dot"></span><div><b>Absolute claims</b><small>"Cures everything", "always", "never"</small></div></div>
        <div class="cue"><span class="dot"></span><div><b>Pressure to share</b><small>Urgency instead of evidence</small></div></div>
        </div></div>
        """
    )

    section_head("How it works", "A quick look at the detection pipeline.")
    steps = [
        ("📝", "Input", "Paste article"),
        ("🧹", "Preprocess", "Clean text"),
        ("🔤", "Features", "Vectorize"),
        ("🤖", "Predict", "ML model"),
        ("🏷️", "Result", "Label + score"),
    ]
    parts = []
    for i, (ic, t, d) in enumerate(steps):
        parts.append(
            f'<div class="flow-step"><div class="fi">{ic}</div><div class="ft">{t}</div><div class="fd">{d}</div></div>'
        )
        if i < len(steps) - 1:
            parts.append('<div class="flow-arrow">→</div>')
    render(f'<div class="flow">{"".join(parts)}</div>')

    render(
        """
        <div class="cta"><h2>Ready to verify what you read?</h2>
        <p>Paste a news article and let Misinformation Shield analyze it.</p></div>
        """
    )
    cta_button("🔍  Analyze an Article Now", key="bottom_cta")


def page_detection() -> None:
    page_head(
        "Core Feature", 'News <span class="grad-text">Detection</span>',
        "Paste a news article below, or try a sample, then press Analyze. "
        "Results shown here come directly from the backend model.",
    )

    left, right = st.columns([1.15, 1], gap="large")

    with left:
        render('<div class="panel-title">📰 Article text</div>')
        st.text_area(
            "Article text", key="news_input", height=300,
            placeholder="Paste or type the news article here…",
            label_visibility="collapsed",
        )
        text = st.session_state.get("news_input", "") or ""
        chars = len(text)
        words = len(text.split())
        render(
            f'<div class="counter-bar"><span class="cnt">🔤 {chars} characters</span>'
            f'<span class="cnt">📝 {words} words</span></div>'
            '<div class="hint">Counters update when you click outside the box or press Ctrl+Enter.</div>'
        )

        b1, b2, b3 = st.columns(3)
        with b1:
            st.button("✅ Real sample", key="s_real", on_click=set_sample, args=(SAMPLE_REAL,), use_container_width=True)
        with b2:
            st.button("🚫 Fake sample", key="s_fake", on_click=set_sample, args=(SAMPLE_FAKE,), use_container_width=True)
        with b3:
            st.button("🧹 Clear", key="s_clear", on_click=clear_input, use_container_width=True)

        analyze = st.button("🔍  Analyze News", key="analyze", type="primary", use_container_width=True)

    with right:
        render('<div class="panel-title">🎯 Prediction result</div>')
        slot = st.empty()

        if analyze:
            clean = (st.session_state.get("news_input") or "").strip()
            if not clean:
                st.session_state["result"] = None
                st.session_state["error"] = "empty"
            else:
                slot.markdown(LOADER_HTML, unsafe_allow_html=True)
                data, err = call_backend(clean)
                if err:
                    st.session_state["result"] = None
                    st.session_state["error"] = err
                else:
                    st.session_state["result"] = data
                    st.session_state["error"] = None
                    st.session_state["history"].append(
                        {
                            "kind": classify(data.get("prediction")),
                            "pct": confidence_percent(data.get("confidence")),
                        }
                    )

        error = st.session_state.get("error")
        result = st.session_state.get("result")

        if error == "empty":
            slot.markdown(
                '<div class="msg warn"><b>⚠️ No text to analyze</b>'
                "Please paste a news article or load a sample before pressing Analyze.</div>",
                unsafe_allow_html=True,
            )
        elif error:
            slot.markdown(
                f'<div class="msg err"><b>❌ Analysis failed</b>{error}</div>',
                unsafe_allow_html=True,
            )
        elif result:
            slot.markdown(result_card(result), unsafe_allow_html=True)
        else:
            slot.markdown(
                '<div class="empty-res"><div class="big">🛡️</div>'
                "<h3>Your result will appear here</h3>"
                "<p>Enter an article and press <b>Analyze News</b> to see the prediction "
                "and confidence score returned by the model.</p></div>",
                unsafe_allow_html=True,
            )

    section_head("How to read the result", "A quick guide to interpreting what the model returns.")
    grid([
        card("✅", "Real News", "The model judged the text as consistent with genuine reporting. A higher confidence means a stronger signal."),
        card("🚫", "Fake News", "The text resembles misleading content. Always cross-check important claims with trusted sources."),
        card("❔", "Unknown", "Shown when the backend returns a label other than Real or Fake. The raw label is displayed for transparency."),
        card("📈", "Confidence", "The model's own certainty for its prediction. It is not a guarantee of truth. Treat low values with extra caution."),
    ])


def page_how_it_works() -> None:
    page_head(
        "The Pipeline", 'How It <span class="grad-text">Works</span>',
        "From raw text to a final verdict: the five stages every article passes through.",
    )

    steps = [
        ("1", "Preprocessing", "Text cleaning", "🧹",
         "The raw article is cleaned: lower-casing, removing punctuation, URLs and noise, and stripping common stop-words so only meaningful words remain."),
        ("2", "NLP", "Language understanding", "🔤",
         "Natural Language Processing breaks text into tokens and normalizes words so the computer can work with the language of the article."),
        ("3", "Feature Extraction", "Text → numbers", "🔢",
         "Words are converted into numerical vectors (for example TF-IDF) that represent how important each word is within the article."),
        ("4", "Model Prediction", "Machine learning", "🤖",
         "A trained classifier compares the feature vector with patterns learned from labelled examples of real and fake news."),
        ("5", "Classification", "Final verdict", "🏷️",
         "The model outputs a label (Real or Fake) together with a confidence value, which this interface displays exactly as received."),
    ]
    items = []
    for num, title, tag, icon, body in steps:
        items.append(
            f'<div class="tl-item"><div class="tl-num">{num}</div>'
            f'<div class="glass"><span class="tl-tag">{tag}</span>'
            f"<h3>{icon} {title}</h3><p>{body}</p></div></div>"
        )
    render(f'<div class="timeline">{"".join(items)}</div>')

    section_head("Machine learning & NLP in simple language")
    grid([
        card("🧠", "What is Machine Learning?",
             "Instead of writing rules by hand, we show a program thousands of labelled articles. It learns which patterns tend to appear in real news and in fake news."),
        card("💬", "What is NLP?",
             "Natural Language Processing is the field that lets computers read and make sense of human language: splitting sentences, spotting important words and measuring style."),
        card("🎓", "Training vs Prediction",
             "Training happens once, offline, on a dataset. Prediction happens every time you press Analyze: the saved model scores your new text."),
        card("⚖️", "Why a confidence score?",
             "Models are rarely 100% sure. The score tells you how strongly the model leans toward its answer so you can decide how much to trust it."),
    ], wide=True)


def page_about() -> None:
    page_head(
        "Documentation", 'About <span class="grad-text">Project</span>',
        "Misinformation Shield: an AI-powered fake news detection system built as an MCA final-year project.",
    )

    grid([
        card("📌", "Project Overview",
             "A web application that classifies news text as Real or Fake using NLP and a machine learning model, served through a FastAPI backend and presented via a Streamlit interface."),
        card("❗", "Problem Statement",
             "False information spreads faster than it can be fact-checked manually. An automated first-pass screening tool helps readers question suspicious content early."),
    ], wide=True)

    section_head("Objectives & technology")
    grid([
        bullet_card("🎯", "Objectives", [
            "Detect whether a news article is Real or Fake",
            "Provide a confidence score with every prediction",
            "Offer a clean, easy-to-use web interface",
            "Expose the model through a simple REST API",
        ]),
        bullet_card("🛠️", "Technologies Used", [
            "<b>Python</b> – core language",
            "<b>Streamlit</b> – frontend interface",
            "<b>FastAPI</b> – backend REST API",
            "<b>NLP + Machine Learning</b> – detection model",
            "<b>Requests</b> – frontend ↔ backend calls",
        ]),
    ], wide=True)

    section_head("Strengths & trade-offs")
    grid([
        bullet_card("✨", "Key Features", [
            "Real / Fake classification with confidence",
            "Sample articles for quick demonstration",
            "Clear error and connection messages",
            "Responsive, modern interface",
        ]),
        bullet_card("👍", "Advantages", [
            "Fast, automated first-pass screening",
            "Easy to use, no technical knowledge needed",
            "Modular design: UI and model are separate",
            "Lightweight and simple to deploy locally",
        ]),
        bullet_card("⚠️", "Limitations", [
            "Judges writing patterns, not factual accuracy",
            "Quality depends on the training dataset",
            "Works best on English news-style text",
            "Not a replacement for human fact-checking",
        ]),
        bullet_card("🚀", "Future Enhancements", [
            "Source / URL credibility checks",
            "Multi-language support",
            "Explainability: highlight influential words",
            "Prediction history and report export",
        ]),
    ])


def page_insights() -> None:
    page_head(
        "Analytics", '<span class="grad-text">Insights</span> Dashboard',
        "Live statistics from your analyses in this session, plus clearly labelled illustrative explainers.",
    )

    history = st.session_state.get("history", [])
    total = len(history)
    n_real = sum(1 for h in history if h["kind"] == "real")
    n_fake = sum(1 for h in history if h["kind"] == "fake")
    n_unk = total - n_real - n_fake
    pcts = [h["pct"] for h in history if h["pct"] is not None]
    avg = sum(pcts) / len(pcts) if pcts else None

    section_head("Your session", "Computed from actual backend responses during this session.")
    avg_txt = f"{avg:.1f}%" if avg is not None else "—"
    render(
        '<div class="grid stats">'
        + stat_card(total, "Articles analyzed")
        + stat_card(n_real, "Predicted Real")
        + stat_card(n_fake, "Predicted Fake")
        + f'<div class="glass stat"><div class="num-wrap">{avg_txt}</div><div class="lbl">Average confidence</div></div>'
        + "</div>"
    )

    if total:
        def row(label, n, cls):
            w = 100 * n / total
            return (
                f'<div class="hbar-row"><div class="hbar-top"><span>{label}</span><span>{n} of {total}</span></div>'
                f'<div class="hbar {cls}"><i style="--w:{w:.1f}%"></i></div></div>'
            )
        a = 100 * n_real / total
        b = a + 100 * n_fake / total
        donut = (
            f'<div class="donut" style="background:conic-gradient(#22C55E 0 {a:.2f}%,'
            f'#EF4444 {a:.2f}% {b:.2f}%,#F59E0B {b:.2f}% 100%)">'
            f'<div class="donut-in"><b>{total}</b><small>analyses</small></div></div>'
        )
        rows = (
            row("Real", n_real, "green")
            + row("Fake", n_fake, "red")
            + (row("Unknown", n_unk, "amber") if n_unk else "")
        )
        render(
            '<div class="glass"><h3>📊 Real vs Fake (this session)</h3>'
            f'<div class="donut-wrap">{donut}<div class="donut-bars">{rows}</div></div></div>'
        )
        st.write("")
        st.button("🗑️ Reset session statistics", key="reset_hist", on_click=clear_history)
    else:
        render(
            '<div class="empty-res"><div class="big">📭</div><h3>No analyses yet</h3>'
            "<p>Run an article through <b>News Detection</b> and your real results will be charted here.</p></div>"
        )

    section_head("Understanding confidence")
    render(
        """
        <div class="glass">
        <span class="badge demo">Explainer • Illustrative</span>
        <h3>How to interpret a confidence score</h3>
        <p>Confidence is the model's certainty about its own prediction. The bands below are a
        general reading guide, not thresholds produced by this model.</p>
        <div class="scale"><i style="width:40%;background:#FCA5A5"></i><i style="width:30%;background:#FCD34D"></i><i style="width:30%;background:#86EFAC"></i></div>
        <div class="scale-lbl"><span>Low – verify manually</span><span>Moderate – use judgement</span><span>High – stronger signal</span></div>
        </div>
        """
    )

    section_head("Classification workflow insights")
    grid([
        card("🧹", "Cleaner text, better signal", "Preprocessing removes noise so the model focuses on meaningful words."),
        card("🔢", "Features drive decisions", "The model never sees raw words, only numerical features derived from them."),
        card("⚖️", "Label + certainty", "Always read the label together with its confidence, never the label alone."),
    ])

    section_head("Typical language signals", "Qualitative guide only.")
    def sig(label, level, w, cls):
        return (
            f'<div class="hbar-row"><div class="hbar-top"><span>{label}</span><span>{level}</span></div>'
            f'<div class="hbar {cls}"><i style="--w:{w}%"></i></div></div>'
        )
    render(
        '<div class="glass"><span class="badge demo">Illustrative demo • Not model performance</span>'
        "<h3>What often differs between fake and real writing</h3>"
        "<p>These bars are a conceptual illustration of common tendencies, not measured values from this project's model or dataset.</p>"
        + sig("Sensational / emotional wording (fake tends higher)", "Illustrative", 85, "red")
        + sig("Excessive CAPS and punctuation (fake tends higher)", "Illustrative", 70, "red")
        + sig("Named sources and data (real tends higher)", "Illustrative", 80, "green")
        + sig("Neutral, measured tone (real tends higher)", "Illustrative", 75, "green")
        + "</div>"
    )


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main() -> None:
    init_state()
    render(CSS.replace("__NEWSPRINT__", newsprint_uri()))
    render_sidebar()
    masthead(st.session_state["nav_page"])

    pages = {
        "Home": page_home,
        "News Detection": page_detection,
        "How It Works": page_how_it_works,
        "About Project": page_about,
        "Insights": page_insights,
    }
    pages.get(st.session_state["nav_page"], page_home)()
    footer()


main()