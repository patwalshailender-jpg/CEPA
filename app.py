"""CEPA Finder: India-Oman CEPA simplifier (hackathon prototype).

Run:  streamlit run app.py
Optional AI:  set GEMINI_API_KEY in the environment or in .streamlit/secrets.toml
"""
from __future__ import annotations

import csv
import datetime as dt
import html
import os
import urllib.parse
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ai
import assistant_data as noor
import theme
import core
import extras
import compliance
import glossary_data
import flowui
import invoiceui
try:
    import hubui
except Exception:  # a missing file must not stop the whole app
    hubui = None
import trans
from i18n import t


def _debug_detail(e) -> None:
    """Only with ?debug=1 in the address: shows the real error under the short note, so the owner can read it."""
    try:
        if st.query_params.get("debug") == "1":
            st.exception(e)
    except Exception:  # noqa: BLE001
        pass


def _guard(fn):
    """Cards never show a traceback: any error becomes a short note and the rest of the page keeps working."""
    import functools, logging

    @functools.wraps(fn)
    def wrapper(*a, **k):
        try:
            return fn(*a, **k)
        except Exception as e:  # noqa: BLE001
            if any(c.__name__ in ("ScriptControlException", "RerunException", "StopException") for c in type(e).__mro__):
                raise
            logging.getLogger("cepa").exception("section failed: %s", fn.__name__)
            st.info("This section could not be loaded right now. The rest of the app is not affected. Please refresh the page; if it stays like this, use the report box in Sources and help.")
            _debug_detail(e)
    return wrapper


import contextlib


@contextlib.contextmanager
def _safe_block():
    """Wraps a whole tab block: an error becomes a short note and the other tabs keep working."""
    import logging
    try:
        yield
    except Exception as e:  # noqa: BLE001
        if any(c.__name__ in ("ScriptControlException", "RerunException", "StopException") for c in type(e).__mro__):
            raise
        logging.getLogger("cepa").exception("tab block failed")
        st.info("Part of this tab could not be loaded right now. The rest of the app is not affected. Please refresh the page.")


def _link_btn(label, url, key=None, **kw):
    """st.link_button with a key only where this Streamlit version accepts one (older versions raised TypeError and hid the whole section)."""
    try:
        return st.link_button(label, url, key=key, **kw)
    except TypeError:
        return st.link_button(label, url, **kw)


def _fragment(fn):
    """Runs a tab body as a Streamlit fragment: a tick, a slider or a text box reruns only that part, so the page responds at once."""
    wrapped = _guard(fn)
    frag = getattr(st, "fragment", None)
    return frag(wrapped) if frag else wrapped


def _hub(name: str, *a) -> None:
    """Calls a card from hubui; if the file is missing or the card fails, shows a short note instead of an error."""
    fn = getattr(hubui, name, None) if hubui is not None else None
    if fn is None:
        st.info("This card could not be loaded right now. The rest of the app is not affected. Please refresh the page.")
        return
    fn(*a)

st.set_page_config(page_title="CEPA Finder · India-Oman", layout="wide", initial_sidebar_state="collapsed")

# ----------------------------------------------------------------------------- design system
C = dict(navy="#0B1F3A", navy2="#12325C", teal="#0E7C86", teal_l="#E6F4F5", gold="#C9A227", bg="#F4F6FA", ink="#0F172A", muted="#64748B",
         line="#E2E8F0", ok="#15803D", warn="#B45309", bad="#B91C1C", slate="#475569")
CAT_COLOR = {"removed": C["ok"], "phased": C["teal"], "excluded": C["slate"], "prohibited": C["bad"], "check": C["warn"]}
CAT_WORD = {"removed": "Duty removed", "phased": "Phased to zero", "excluded": "Excluded", "prohibited": "Prohibited", "check": "Check the line"}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Noto+Sans+Arabic:wght@400;600;700&family=Noto+Sans+Devanagari:wght@400;600;700&display=swap');
:root {{ --navy:{C['navy']}; --navy2:{C['navy2']}; --teal:{C['teal']}; --tealL:{C['teal_l']}; --gold:{C['gold']}; --bg:{C['bg']}; --ink:{C['ink']};
        --muted:{C['muted']}; --line:{C['line']}; --ok:{C['ok']}; --warn:{C['warn']}; --bad:{C['bad']}; }}
html, body, [class*="css"], .stApp {{ font-family:'Inter','Noto Sans Arabic','Noto Sans Devanagari',system-ui,sans-serif; color:var(--ink); }}
.stApp {{ background:
    radial-gradient(1100px 520px at 92% -8%, rgba(14,124,134,.13), transparent 62%),
    radial-gradient(900px 480px at -8% 4%, rgba(18,50,92,.11), transparent 60%),
    linear-gradient(180deg,#F8FAFD 0%,#EDF1F7 55%,#E8EEF5 100%); background-attachment:fixed; }}
.stApp:before {{ content:""; position:fixed; left:0; right:0; top:0; height:5px; z-index:99; background:linear-gradient(90deg,#0B1F3A,#0E7C86 55%,#C9A227); }}
.st-key-cmdbar {{ background:rgba(255,255,255,.92); border:1px solid var(--line); border-radius:20px; padding:14px 18px 8px 18px; box-shadow:0 10px 30px rgba(11,31,58,.08); backdrop-filter:blur(6px); margin-bottom:10px; }}
.st-key-cmdbar [data-testid="stExpander"] {{ border:none; background:transparent; }}
.selbar {{ display:flex; flex-wrap:wrap; align-items:center; gap:14px; background:#fff; border:1px solid var(--line); border-left:6px solid var(--teal); border-radius:16px; padding:12px 18px; margin:6px 0 14px 0; box-shadow:0 6px 18px rgba(11,31,58,.06); animation:fadeUp .35s ease both; }}
.selbar .k {{ font-size:.7rem; text-transform:uppercase; letter-spacing:.09em; color:var(--muted); font-weight:700; }}
.selbar .big {{ font-weight:800; font-size:1.05rem; letter-spacing:-.01em; }}
.selbar .sep {{ width:1px; align-self:stretch; background:var(--line); }}
.basket {{ display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin:0 0 8px 2px; }}
.basket .k {{ font-size:.72rem; text-transform:uppercase; letter-spacing:.09em; color:var(--muted); font-weight:700; margin-right:6px; }}
.bchip {{ background:#fff; border:1px solid var(--line); border-radius:999px; padding:4px 12px; font-size:.82rem; color:#334155; }}
.bchip.on {{ background:var(--navy); color:#fff; border-color:var(--navy); }}
#MainMenu, footer, header[data-testid="stHeader"] {{ visibility:hidden; height:0; }}
.block-container {{ padding-top:.9rem; padding-bottom:3rem; max-width:1240px; }}
@keyframes fadeUp {{ from {{ opacity:0; transform:translateY(8px); }} to {{ opacity:1; transform:none; }} }}
@keyframes glow {{ 0%,100% {{ opacity:.55; }} 50% {{ opacity:.9; }} }}
.brandbar {{ display:flex; align-items:center; gap:12px; padding:4px 2px 10px 2px; }}
.brandbar .name {{ font-weight:800; font-size:1.25rem; letter-spacing:-.02em; color:var(--navy); }}
.brandbar .sub {{ color:var(--muted); font-size:.82rem; margin-top:-2px; }}
.hero {{ background:linear-gradient(120deg,#0B1F3A 0%,#12325C 48%,#0E7C86 100%); color:#fff; border-radius:24px; padding:28px 34px; position:relative; overflow:hidden;
        box-shadow:0 18px 40px rgba(11,31,58,.22); margin-bottom:16px; animation:fadeUp .5s ease both; }}
.hero:before {{ content:""; position:absolute; right:-80px; top:-90px; width:320px; height:320px; border-radius:50%;
        background:radial-gradient(circle at 35% 35%, rgba(201,162,39,.65), rgba(201,162,39,0) 68%); animation:glow 6s ease-in-out infinite; }}
.hero:after {{ content:""; position:absolute; left:-60px; bottom:-120px; width:380px; height:380px; border-radius:50%; background:radial-gradient(circle, rgba(14,124,134,.55), rgba(14,124,134,0) 70%); }}
.hero h1 {{ font-size:2.15rem; margin:0 0 6px 0; letter-spacing:-.03em; font-weight:800; color:#fff; position:relative; z-index:1; }}
.hero p {{ margin:0; font-size:1.04rem; opacity:.92; max-width:780px; position:relative; z-index:1; }}
.chips {{ margin-top:16px; display:flex; flex-wrap:wrap; gap:8px; position:relative; z-index:1; }}
.chip {{ background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.26); padding:5px 13px; border-radius:999px; font-size:.8rem; backdrop-filter:blur(4px); }}
.panel {{ background:#fff; border:1px solid var(--line); border-radius:20px; padding:16px 18px 6px 18px; box-shadow:0 6px 22px rgba(15,23,42,.06); margin-bottom:12px; }}
.card {{ background:#fff; border:1px solid var(--line); border-radius:20px; padding:20px 24px; box-shadow:0 4px 16px rgba(15,23,42,.05); margin-bottom:14px; animation:fadeUp .45s ease both; }}
.card:hover {{ box-shadow:0 10px 28px rgba(15,23,42,.09); }}
.card h3 {{ margin:0 0 4px 0; font-size:1.3rem; letter-spacing:-.02em; }}
.card .hs {{ color:var(--muted); font-weight:500; }}
.kpi {{ background:#fff; border:1px solid var(--line); border-top:4px solid var(--teal); border-radius:16px; padding:14px 16px; height:100%; animation:fadeUp .5s ease both; }}
.kpi.gold {{ border-top-color:var(--gold); }} .kpi.navy {{ border-top-color:var(--navy); }}
.kpi .l {{ color:var(--muted); font-size:.74rem; text-transform:uppercase; letter-spacing:.08em; font-weight:600; }}
.kpi .v {{ font-size:1.55rem; font-weight:800; margin-top:4px; letter-spacing:-.02em; line-height:1.15; }}
.kpi .s {{ color:var(--muted); font-size:.82rem; margin-top:4px; }}
.badge {{ display:inline-block; padding:4px 12px; border-radius:999px; font-size:.76rem; font-weight:700; color:#fff; margin-right:6px; letter-spacing:.02em; }}
.note {{ border-left:4px solid var(--gold); background:#FFFBEB; padding:10px 14px; border-radius:10px; margin:8px 0; font-size:.92rem; }}
.note.bad {{ border-color:var(--bad); background:#FEF2F2; }} .note.good {{ border-color:var(--ok); background:#F0FDF4; }} .note.info {{ border-color:var(--teal); background:var(--tealL); }}
.summary {{ background:linear-gradient(180deg,#F3FAFB,#fff); border:1px solid #CDE7EA; border-radius:16px; padding:16px 20px; margin:10px 0 6px 0; font-size:1.02rem; line-height:1.6; }}
.summary .t {{ font-size:.74rem; text-transform:uppercase; letter-spacing:.08em; color:var(--teal); font-weight:700; margin-bottom:4px; }}
.src {{ color:var(--muted); font-size:.8rem; margin-top:8px; }}
.disc {{ text-align:center; color:var(--muted); font-size:.8rem; margin-top:26px; }}
.stepper {{ display:flex; gap:8px; margin:6px 0 14px 0; flex-wrap:wrap; }}
.step {{ flex:1; min-width:120px; background:#fff; border:1px solid var(--line); border-radius:14px; padding:10px 14px; display:flex; align-items:center; gap:10px; font-weight:600; color:var(--muted); }}
.step .n {{ width:26px; height:26px; border-radius:50%; background:#E2E8F0; color:#475569; display:flex; align-items:center; justify-content:center; font-size:.8rem; font-weight:700; }}
.step.on {{ color:var(--navy); border-color:var(--teal); box-shadow:0 4px 12px rgba(14,124,134,.15); }} .step.on .n {{ background:var(--teal); color:#fff; }}
.guide {{ background:#fff; border:1px solid var(--line); border-radius:18px; padding:16px 18px; height:100%; margin-bottom:12px; animation:fadeUp .45s ease both; }}
.guide .r {{ display:inline-block; background:var(--tealL); color:var(--teal); border-radius:8px; padding:2px 9px; font-size:.74rem; font-weight:700; margin-bottom:6px; }}
.guide h4 {{ margin:0 0 6px 0; font-size:1.02rem; }} .guide p {{ margin:0 0 10px 0; color:#334155; font-size:.92rem; line-height:1.5; }}
.stTabs [role="tablist"] {{ gap:6px; background:#fff; border:1px solid var(--line); border-radius:16px; padding:6px; flex-wrap:wrap; box-shadow:0 6px 18px rgba(11,31,58,.06); }}
.stTabs [data-testid="stTab"] {{ border-radius:11px; padding:10px 16px !important; height:auto; font-weight:600; color:#334155; }}
.stTabs [data-testid="stTab"]:hover {{ background:#EEF4F7; }}
.stTabs [data-testid="stTab"][aria-selected="true"] {{ background:linear-gradient(120deg,var(--navy),var(--navy2)); color:#fff !important; box-shadow:0 4px 12px rgba(11,31,58,.25); }}
.stTabs [data-testid="stTab"][aria-selected="true"] p {{ color:#fff !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display:none; }}
[data-testid="stExpander"] {{ background:#fff; border:1px solid var(--line) !important; border-radius:14px !important; box-shadow:0 3px 10px rgba(11,31,58,.04); }}
[data-testid="stPlotlyChart"] {{ background:#fff; border:1px solid var(--line); border-radius:16px; padding:6px; box-shadow:0 3px 10px rgba(11,31,58,.04); }}
[data-testid="stDataFrame"] {{ border:1px solid var(--line); border-radius:12px; overflow:hidden; }}
div[data-testid="stMetric"] {{ background:#fff; border:1px solid var(--line); border-radius:16px; padding:12px 16px; }}
.stButton>button, .stDownloadButton>button, .stLinkButton>a {{ border-radius:12px; font-weight:600; }}
.stButton>button[kind="primary"] {{ background:var(--teal); border-color:var(--teal); }}
div[data-baseweb="select"]>div, .stTextInput input, .stNumberInput input, .stTextArea textarea {{ border-radius:12px !important; }}
.st-key-noorfab {{ position:fixed; right:22px; bottom:22px; z-index:1000; width:auto !important; }}
.st-key-noorfab button {{ background:linear-gradient(120deg,#0B1F3A,#12325C); color:#fff; border:2px solid #C9A227; border-radius:999px; padding:10px 20px; box-shadow:0 10px 28px rgba(11,31,58,.35); font-weight:700; }}
.st-key-noorfab button p {{ color:#fff; }}
div[data-testid="stPopoverBody"] {{ min-width:min(430px,92vw); border-radius:18px; }}
.noor-head {{ display:flex; align-items:center; gap:10px; padding:2px 0 8px 0; border-bottom:1px solid var(--line); margin-bottom:6px; }}
.noor-head span {{ color:var(--muted); font-size:.8rem; }}
.noor-av {{ width:38px; height:38px; border-radius:50%; background:linear-gradient(135deg,#0B1F3A,#0E7C86); color:#fff; display:flex; align-items:center; justify-content:center; font-weight:800; border:2px solid #C9A227; }}
@media (max-width: 700px) {{ .hero {{ padding:20px; }} .hero h1 {{ font-size:1.6rem; }} .block-container {{ padding-left:.8rem; padding-right:.8rem; }} .kpi .v {{ font-size:1.3rem; }} }}
</style>
"""
RTL_CSS = "<style>.stApp, [data-testid='stAppViewContainer'] {direction:rtl;} .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp li {text-align:right;} .hero:before{right:auto;left:-80px;} .hero .flagplate{right:auto;left:26px;} .hero .route{display:none;} .hero .waves{transform:scaleX(-1);} .kpi{text-align:right;}</style>"
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(theme.CSS_V2, unsafe_allow_html=True)  # look and feel layer; delete this line to return to the earlier look

LOGO = """<svg width="46" height="46" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="CEPA Finder"><defs><linearGradient id="lg" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#12325C"/><stop offset="1" stop-color="#0B1F3A"/></linearGradient></defs>
<path d="M24 2.5 42 8.6v14.2c0 11-7.6 18.8-18 22.7C13.6 41.6 6 33.8 6 22.8V8.6z" fill="url(#lg)" stroke="#C9A227" stroke-width="1.7" stroke-linejoin="round"/>
<circle cx="24" cy="11.5" r="2.1" fill="#C9A227"/><path d="M24 13.6V34" stroke="#fff" stroke-width="2" stroke-linecap="round"/>
<path d="M11.5 17.2h25" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/>
<path d="M13 17.5 8.6 27.2M13 17.5l4.4 9.7M35 17.5l-4.4 9.7M35 17.5l4.4 9.7" stroke="#fff" stroke-opacity=".75" stroke-width="1.1" stroke-linecap="round"/>
<path d="M7.6 27.2h10.8c-.3 3.4-2.6 5.2-5.4 5.2s-5.1-1.8-5.4-5.2z" fill="#C9A227"/><path d="M29.6 27.2h10.8c-.3 3.4-2.6 5.2-5.4 5.2s-5.1-1.8-5.4-5.2z" fill="#C9A227"/>
<path d="M17.5 36.2h13" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/></svg>"""


# ----------------------------------------------------------------------------- data and helpers
@st.cache_data(show_spinner=False)
def _data():
    return core.load_data()


DATA = _data()
LOG_DIR = Path(os.environ.get("CEPA_LOG_DIR", "logs"))

LINKS = {
    "I2O": [("Oman Customs Tariff 2026 (IND column)", "https://www.customs.gov.om/media/gmglqkjb/2026-4.pdf"),
            ("CEPA goods schedule of Oman (Annex 2B)", "https://www.commerce.gov.in/files/2025-12/17062025_Final-2B-Oman-Goods-Schedule-Clean-uploaded.pdf"),
            ("Origin rules: Notification 48/2026 (Gazette of India)", "https://egazette.gov.in/WriteReadData/2026/272953.pdf"),
            ("India trade data (TradeStat)", "https://tradestat.commerce.gov.in/ftspcc/export_commodity_wise"),
            ("Oman trade data by product, country and customs outlet (Manafeth, NCSI)", "https://manafeth.ncsi.gov.om/")],
    "O2I": [("India's concessions: Notification 20/2026 (private copy)", "https://sjexim.services/wp-content/uploads/2026/06/cst-20-2026.pdf"),
            ("CEPA goods schedule of India (Annex 2A)", "https://www.commerce.gov.in/files/2025-12/17062025_Final-Updated_2A-India-Goods-Schedule-Cleanv2-uploaded.pdf"),
            ("Origin rules: Notification 48/2026 (Gazette of India)", "https://egazette.gov.in/WriteReadData/2026/272953.pdf"),
            ("India trade data (TradeStat)", "https://tradestat.commerce.gov.in/ftspcc/export_commodity_wise"),
            ("Oman trade data by product, country and customs outlet (Manafeth, NCSI)", "https://manafeth.ncsi.gov.om/")],
}


def log_event(kind: str, text: str = "") -> None:
    """Anonymous local log: no names, no uploaded content."""
    try:
        LOG_DIR.mkdir(exist_ok=True)
        p = LOG_DIR / "events.csv"
        new = not p.exists()
        with open(p, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["utc_time", "kind", "text"])
            w.writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), kind, text[:500]])
    except Exception:
        pass


def count_event(kind: str) -> None:
    st.session_state.setdefault("counts", {})
    st.session_state["counts"][kind] = st.session_state["counts"].get(kind, 0) + 1


def style_fig(fig: go.Figure, height: int = 340, title: str | None = None) -> go.Figure:
    title = trans.tx(title, L) if title else title
    if fig.layout.xaxis.title.text:
        fig.update_xaxes(title_text=trans.tx(fig.layout.xaxis.title.text, L))
    if fig.layout.yaxis.title.text:
        fig.update_yaxes(title_text=trans.tx(fig.layout.yaxis.title.text, L))
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=48 if title else 16, b=10), plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, sans-serif", color=C["ink"]), title=dict(text=title, font=dict(size=15)) if title else None,
                      hoverlabel=dict(bgcolor="white", font_size=13))
    fig.update_xaxes(showgrid=False, linecolor=C["line"])
    fig.update_yaxes(gridcolor="#EEF2F7", zeroline=False)
    return fig


# apply a pending selection (set by a click) before widgets are built
if "_pending" in st.session_state:
    for k, v in st.session_state.pop("_pending").items():
        st.session_state[k] = v

# ----------------------------------------------------------------------------- top bar and settings
trans.install()
LANG_BTNS = {"English": "en", "हिन्दी": "hi", "العربية": "ar"}
b1, b2, b3 = st.columns([4, 2.4, 1.4])
with b2:
    lang_label = st.segmented_control("Language", list(LANG_BTNS), default="English", key="lang_ctl", label_visibility="collapsed") or "English"
L = LANG_BTNS[lang_label]
st.session_state["_L"] = L
with b3:
    with st.popover(t(L, "settings"), width="stretch"):
        cur = st.selectbox(t(L, "currency"), ["USD", "OMR", "INR"], index=0, key="cur")
        omr_per_usd = st.number_input(t(L, "rate_omr"), min_value=0.0, value=0.3845, step=0.0001, format="%.4f", help="Official peg, editable. Check before relying on it.")
        inr_per_usd = st.number_input(t(L, "rate_inr"), min_value=0.0, value=0.0, step=0.1, help="Enter today's rate. The tool does not assume one.")
        key = ai.get_key()
        use_ai = st.toggle("AI assist", value=bool(key), disabled=not key, help="Uses the Gemini free tier. It helps the chat assistant understand typed questions and ranks product matches. It never sets a rate or writes an answer.")
        st.caption(t(L, "disclaimer"))
with b1:
    st.markdown(f'<div class="brandbar">{LOGO}<div><div class="name">{html.escape(t(L, "app"))} <span style="color:var(--teal)">·</span> {theme.country_title(L, False)}</div>'
                f'<div class="sub">CEPA duty, origin and documents in one place</div></div></div>', unsafe_allow_html=True)
if L == "ar":
    st.markdown(RTL_CSS, unsafe_allow_html=True)


def money(usd: float | None) -> str:
    v = core.from_usd(usd, cur, omr_per_usd, inr_per_usd)
    if v is None:
        return "enter the INR rate" if cur == "INR" else "n/a"
    return f"{cur} {v:,.0f}" if abs(v) >= 1000 else f"{cur} {v:,.2f}"


def user_amount_to_usd(amount: float) -> float | None:
    return core.to_usd(amount, cur, omr_per_usd, inr_per_usd)


st.markdown(
    f"""<div class="hero"><div class="grid-tex"></div>{theme.WAVES}{theme.ROUTE}
    <div class="flagplate">{theme.flag_india(22)}{theme.flag_oman(22)}<div class="lbl">India · Oman<small>CEPA in force 1 June 2026</small></div></div>
    <h1 class="app">{html.escape(t(L, 'app'))}</h1>{theme.country_title(L)}
    <div class="tag">{html.escape(theme.TAGLINE.get(L, theme.TAGLINE['en']))}</div><p>{html.escape(t(L, 'tagline'))}</p>
    <div class="chips"><span class="chip">{theme.ICONS['shield']}CEPA in force since 1 June 2026</span><span class="chip">{theme.ICONS['route']}India to Oman and Oman to India</span>
    <span class="chip">{theme.ICONS['globe']}English · العربية · हिन्दी</span><span class="chip">{theme.ICONS['doc']}Every result shows its source and date</span></div></div>""", unsafe_allow_html=True)

# ----------------------------------------------------------------------------- global pickers and the basket (up to 5 items)
MAX_ITEMS = 5
dir_opts = [t(L, "i2o"), t(L, "o2i")]
_g_other = {"India to Oman": "pick_India to Oman", "Oman to India": "pick_Oman to India"}

with st.container(key="cmdbar"):
    pc1, pc2, pc3 = st.columns([1.6, 2.2, 1.7])
    with pc1:
        try:
            chosen = st.segmented_control(t(L, "dir_label"), dir_opts, default=dir_opts[0], key="direction_ctl")
        except Exception:
            chosen = st.radio(t(L, "dir_label"), dir_opts, horizontal=True, key="direction_ctl")
    chosen = chosen or dir_opts[0]
    DIRECTION = "India to Oman" if chosen == dir_opts[0] else "Oman to India"
    FRAME = core.frame_for(DATA, DIRECTION)
    HOST, HOSTADJ, ANNEX = ("Oman", "Omani", "Annex 8B") if DIRECTION == "India to Oman" else ("India", "Indian", "Annex 8A")
    SERV = DATA["services"] if DIRECTION == "India to Oman" else DATA["services_in"]
    MOBS = core.MOBILITY if DIRECTION == "India to Oman" else core.MOBILITY_IN
    SCHED_URL = ("https://www.commerce.gov.in/files/2025-12/17062025-Final-8B-Oman-Services-Schedule-Clean-uploaded.pdf" if DIRECTION == "India to Oman"
                 else "https://www.commerce.gov.in/files/2025-12/17062025-Final-8A-India-Service-Schedule-Clean-uploaded.pdf")
    SERV_LABELS = [f"{r['sector']}  ·  {r['cpc']}" for _, r in SERV.iterrows()] if not SERV.empty else []
    SV_KEY = f"pick_sv_{DIRECTION}"
    LABELS = [core.item_label(r) for _, r in FRAME.iterrows()]
    PICK_KEY = f"pick_{DIRECTION}"
    n_sv_now = len(st.session_state.get(SV_KEY) or [])
    n_g_now = len(st.session_state.get(PICK_KEY) or [])
    with pc2:
        picks = st.multiselect(t(L, "pick_goods"), LABELS, key=PICK_KEY, max_selections=MAX_ITEMS,
                               placeholder=f"Up to {MAX_ITEMS} items, {DIRECTION}: type a name or an HS code")
    with pc3:
        spicks = st.multiselect(t(L, "pick_services"), SERV_LABELS, key=SV_KEY, max_selections=MAX_ITEMS, placeholder="Type a sector name")
    with st.expander(t(L, "search_words")):
        qw = st.text_input(t(L, "search"), placeholder=t(L, "search_ph"), key="q_words", label_visibility="collapsed")
        if qw:
            hits = core.search_items(FRAME, qw, limit=6)
            if hits.empty:
                st.info(t(L, "no_match") + " " + t(L, "outside"))
            else:
                cands = [dict(hs6=r["hs6"], product=r["product"]) for _, r in hits.iterrows()]
                if use_ai and key:
                    cands = ai.rank_candidates(qw, cands, key)

                def _choose(lab):
                    cur_list = list(st.session_state.get(PICK_KEY) or [])
                    if lab not in cur_list and len(cur_list) + len(st.session_state.get(SV_KEY) or []) < MAX_ITEMS:
                        st.session_state[PICK_KEY] = cur_list + [lab]
                for c in cands:
                    lab = f"{c['hs6']}  ·  {c['product']}"
                    st.button(lab, key=f"cand_{c['hs6']}", on_click=_choose, args=(lab,))

# the basket: goods first, then services; never more than MAX_ITEMS in total
BASKET = [("goods", lab) for lab in (picks or []) if lab in LABELS][:MAX_ITEMS]
BASKET += [("service", lab) for lab in (spicks or []) if lab in SERV_LABELS][: MAX_ITEMS - len(BASKET)]
GOODS_ITEMS = [FRAME.iloc[LABELS.index(l)] for k, l in BASKET if k == "goods"]
SERV_ITEMS = [SERV.iloc[SERV_LABELS.index(l)] for k, l in BASKET if k == "service"]
BASKET_LABELS = [l for _, l in BASKET]
if len(picks or []) + len(spicks or []) > MAX_ITEMS:
    st.warning(f"The basket holds {MAX_ITEMS} items in total. Only the first {MAX_ITEMS} are used; remove one to make room.")
if len(BASKET) > 1:
    if st.session_state.get("focus") not in BASKET_LABELS:
        st.session_state.pop("focus", None)
    focus = st.radio(t(L, "working_on"), BASKET_LABELS, horizontal=True, key="focus")
elif BASKET:
    focus = BASKET_LABELS[0]
else:
    focus = None
FOCUS_KIND = dict((l, k) for k, l in BASKET).get(focus)
SEL = FRAME.iloc[LABELS.index(focus)] if FOCUS_KIND == "goods" else None
VIEW = core.rate_view(SEL) if SEL is not None else None
SROW = SERV.iloc[SERV_LABELS.index(focus)] if FOCUS_KIND == "service" else None
MODE = "goods" if SEL is not None else "service" if SROW is not None else "none"
if MODE != "none":
    count_event("selection")


def add_to_basket(hs_label: str) -> None:
    """Used by chart clicks: add a goods line to the basket (kept at MAX_ITEMS in total)."""
    cur_list = list(st.session_state.get(PICK_KEY) or [])
    if hs_label not in cur_list and len(cur_list) + len(st.session_state.get(SV_KEY) or []) < MAX_ITEMS:
        st.session_state["_pending"] = {PICK_KEY: cur_list + [hs_label]}
        try:
            st.rerun(scope="app")
        except TypeError:
            st.rerun()


step_on = [True, MODE != "none", MODE != "none", MODE != "none"]
st.markdown('<div class="stepper">' + "".join(
    f'<div class="step {"on" if on else ""}"><span class="n">{i + 1}</span>{html.escape(t(L, k))}</div>'
    for i, (on, k) in enumerate(zip(step_on, ("step_find", "step_duty", "step_qualify", "step_file")))) + "</div>", unsafe_allow_html=True)

if len(BASKET) > 1:
    chips = "".join(f'<span class="bchip {"on" if l == focus else ""}">{html.escape(l[:44])}</span>' for _, l in BASKET)
    st.markdown(f'<div class="basket"><span class="k">Your basket ({len(BASKET)} of {MAX_ITEMS})</span>{chips}</div>', unsafe_allow_html=True)
if MODE == "goods":
    _v = VIEW
    st.markdown(f'<div class="selbar">{theme.flags_pair(DIRECTION)}<div class="sep"></div><div><div class="k">Your selection · goods</div><div class="big">{html.escape(_v.product)}</div></div><div class="sep"></div>'
                f'<div><div class="k">HS code</div><div class="big">{_v.hs6}</div></div><div class="sep"></div>'
                f'<div><div class="k">{html.escape(DIRECTION)}</div><div class="big">{html.escape(_v.base_label[:28])} → {html.escape(_v.cepa_label[:34])}</div></div><div class="sep"></div>'
                f'<div><div class="k">Origin rule</div><div class="big">{html.escape(_v.origin_rule)}</div></div></div>', unsafe_allow_html=True)
elif MODE == "service":
    st.markdown(f'<div class="selbar" style="border-left-color:#C9A227">{theme.flags_pair(DIRECTION)}<div class="sep"></div><div><div class="k">Your selection · service</div><div class="big">{html.escape(str(SROW["sector"]))}</div></div><div class="sep"></div>'
                f'<div><div class="k">CPC</div><div class="big">{html.escape(str(SROW["cpc"]))}</div></div><div class="sep"></div>'
                f'<div><div class="k">Foreign ownership in {HOST}</div><div class="big">{html.escape(str(SROW["mode3_foreign_equity"]))}</div></div></div>', unsafe_allow_html=True)

TAB_KEYS = ("tab_overview", "tab_goods", "tab_compare", "tab_elig", "tab_pass", "tab_tax", "tab_hub", "tab_lib", "tab_help", "tab_admin")
import hmac


def _admin_secret() -> str:
    try:
        return str(st.secrets.get("ADMIN_PASSWORD", "") or "")
    except Exception:
        return os.environ.get("ADMIN_PASSWORD", "")


# The Admin tab does not exist for visitors. It needs the secret ADMIN_PASSWORD and the address ending in ?admin=1
ADMIN_OK = bool(st.session_state.get("admin_ok"))
_tab_keys = TAB_KEYS[:-1] + (("tab_admin",) if ADMIN_OK else ())


def goto(tab_key: str) -> None:
    """Open another tab of this app (used by every 'Open the ... tab' button and by the assistant)."""
    st.session_state["_goto_tab"] = tab_key
    st.session_state["_tab_nonce"] = st.session_state.get("_tab_nonce", 0) + 1


_goto = st.session_state.get("_goto_tab")
_labels = [t(L, k) for k in _tab_keys]
_default = t(L, _goto) if _goto in _tab_keys else _labels[0]
try:
    _tabs = st.tabs(_labels, key=f"main_tabs_{st.session_state.get('_tab_nonce', 0)}_{L}", default=_default)
except TypeError:   # older Streamlit: the tab buttons then only name the tab to open
    _tabs = st.tabs(_labels)


def goto_button(label: str, tab_key: str, key: str) -> None:
    """Opens another tab. It reruns the whole app (not only the part of the page the button sits in)."""
    if st.button(label, key=key):
        goto(tab_key)
        try:
            st.rerun(scope="app")
        except TypeError:
            st.rerun()


_GB: dict = {}


def tab_name(tab_key: str) -> str:
    return t(L, tab_key)
T_OV, T_GOODS, T_COMP, T_ELIG, T_PASS, T_TAX, T_HUB, T_LIB, T_HELP = _tabs[:9]
T_ADMIN = _tabs[9] if ADMIN_OK else None


# ----------------------------------------------------------------------------- shared components
def need_item() -> bool:
    if SEL is None:
        st.markdown(f'<div class="note info">{html.escape(t(L, "pick_prompt"))}</div>', unsafe_allow_html=True)
        return False
    return True


def badge_html(view: core.RateView) -> str:
    cat = core.category_of(view)
    return f'<span class="badge" style="background:{CAT_COLOR[cat]}">{CAT_WORD[cat]}</span>'


def kpi(label: str, value: str, sub: str = "", cls: str = "") -> str:
    return f'<div class="kpi {cls}"><div class="l">{html.escape(label)}</div><div class="v">{html.escape(value)}</div><div class="s">{html.escape(sub)}</div></div>'


def plain_summary(view: core.RateView, row: pd.Series) -> str:
    p, rule = html.escape(view.product), html.escape(view.origin_rule)
    if view.direction == "India to Oman":
        if view.benefit == "full":
            s = f"{p} (HS {view.hs6}) going from India to Oman: Oman's duty of {html.escape(view.base_label)} is removed from 1 June 2026. To claim the zero duty the goods must be originating: {rule}."
        elif view.benefit == "phased":
            s = f"{p} (HS {view.hs6}) going to Oman: duty of {html.escape(view.base_label)} is cut in yearly steps to zero ({html.escape(view.cepa_label)}). Origin rule: {rule}."
        elif view.benefit == "blocked":
            s = f"{p} (HS {view.hs6}): Oman prohibits the import of this line, so CEPA gives no benefit. Check the exact tariff line before shipping."
        elif view.benefit == "none" and "protection fee" in view.base_label:
            s = f"{p} (HS {view.hs6}): Oman charges a {html.escape(view.base_label)} and the CEPA reduction does not apply. Do not budget a duty saving for this product."
        elif view.benefit == "none":
            s = f"{p} (HS {view.hs6}): this line is excluded from the CEPA reduction, so the normal duty ({html.escape(view.base_label)}) still applies."
        else:
            s = f"{p} (HS {view.hs6}): the CEPA treatment for this line needs checking in the tariff. Origin rule: {rule}."
    else:
        s = (f"{p} (HS {view.hs6}) coming from Oman to India: India applies {html.escape(view.cepa_label)} under Notification 20/2026, against a base duty of "
             f"{html.escape(view.base_label)}. Origin rule: {rule}.")
    if view.partial:
        s += " Only some tariff lines of this subheading were verified."
    return s


def link_row(links: list, prefix: str) -> None:
    cols = st.columns(min(len(links), 4)) if links else []
    for i, (lab, url) in enumerate(links[:4]):
        with cols[i]:
            st.link_button(lab, url, width="stretch")


_GC: dict = {}


def item_label_now() -> str:
    if MODE == "goods":
        return f"{VIEW.product} (HS {VIEW.hs6})"
    if MODE == "service":
        return str(SROW["sector"])
    return ""


def guide_card(ref: str, title: str) -> None:
    """A guide is never blank: reviewed points, the basic summary, a note for the selected product or service, and official links."""
    _GC[ref] = _GC.get(ref, 0) + 1
    gc = extras.guide_content(ref, DATA["guides"], DATA["guide_reviews"], DATA.get("features"), DIRECTION)
    badge_col = {"Reviewed": C["ok"], "Partly reviewed": C["warn"]}.get(gc["status"], "#94A3B8")
    with st.container(border=True):
        st.markdown(f'<span class="guide" style="display:inline;border:none;padding:0;margin:0;background:none;box-shadow:none;animation:none"><span class="r">{ref}</span></span> <span class="badge" style="background:{badge_col}">{html.escape(gc["status"])}</span>'
                    f'<h4 style="margin:4px 0 6px 0">{html.escape(title)}</h4>', unsafe_allow_html=True)
        def _gh(txt: str) -> None:
            st.markdown(f'<div style="font-weight:700;color:#0B2A4A;font-size:.78rem;letter-spacing:.05em;text-transform:uppercase;margin:10px 0 3px 0">{html.escape(txt)}</div>', unsafe_allow_html=True)
        if gc["bullets"]:
            _gh("What the official sources say")
            st.markdown("".join(
                (f'<div style="font-weight:700;color:#0E7C86;font-size:.9rem;margin:10px 0 1px 0">{html.escape(h)}</div>' if h else "")
                + f'<p style="color:#334155;font-size:.92rem;margin:0 0 6px 0">{html.escape(b)}</p>'
                for h, b in gc.get("points") or [("", x) for x in gc["bullets"]]), unsafe_allow_html=True)
        if gc["what"]:
            _gh("What this guide covers")
            st.markdown(f'<p style="color:#334155;font-size:.92rem;margin:0 0 6px 0">{html.escape(gc["what"])}</p>', unsafe_allow_html=True)
        it = item_label_now()
        if it:
            hint = extras.item_hint(ref, it, VIEW.hs6 if MODE == "goods" else "", HOST)
            if hint:
                _gh("For your selection")
                st.markdown(f'<div class="note info"><b>{html.escape(it)}, {html.escape(DIRECTION)}:</b> {html.escape(hint)}</div>', unsafe_allow_html=True)
        for head, val in (("Sources read", gc["sources_read"]), ("Read on", gc["read_on"]), ("Beyond this guide: where to find it", gc["not_covered"])):
            if val:
                _gh(head)
                st.caption(val)
        if gc["fallback"]:
            st.caption("No topic-specific link is stored for this guide, so the main official sources for this agreement are shown. This tool has not verified more on this topic.")
        st.markdown(f'<div class="src" style="margin:0 0 6px 0">{html.escape(t(L, "official_links"))}</div>', unsafe_allow_html=True)
        for n, (lab, url) in enumerate(gc["links"][:6]):
            host = urllib.parse.urlparse(url).netloc.replace("www.", "")
            lab = lab if len(lab) >= 8 else host
            _link_btn(lab[:70], url, key=f"gl_{ref}_{_GC[ref]}_{n}", width="stretch")


def report_form(where: str) -> None:
    with st.expander(t(L, "report_err")):
        txt = st.text_area(t(L, "err_ph"), key=f"err_{where}")
        if st.button(t(L, "send"), key=f"errbtn_{where}") and txt.strip():
            log_event("error_report", f"[{where}] {txt}")
            st.success(t(L, "thanks"))


def select_from_chart(ev, labels_by_hs: dict) -> None:
    try:
        pts = ev.selection.points if ev and ev.selection else []
        if pts:
            cd = pts[0].get("customdata")
            hs = cd[0] if isinstance(cd, (list, tuple)) else cd
            lab = labels_by_hs.get(str(hs))
            if lab:
                add_to_basket(lab)
    except Exception:
        pass


# ----------------------------------------------------------------------------- service detail (used in the Product or service tab)
def _m12(r) -> str:
    m1, m2 = r.get("mode1"), r.get("mode2")
    if pd.isna(m1) or pd.isna(m2):
        return "Not yet verified"
    if str(m1) == str(m2):
        return "Mode 1: " + str(m1) + "; mode 2: " + str(m2) if str(m1) != "None" else "None for both"
    return "Mode 1: " + str(m1) + "; mode 2: " + str(m2)


@_guard
def render_service(grid: bool = True):
    who = "Indian service suppliers entering Oman" if DIRECTION == "India to Oman" else "Omani service suppliers entering India"
    st.markdown(f'<div class="note info">Services have no HS codes. They are classified by sector (CPC codes). Official bilateral services trade is not published as a top-100 list, '
                f'so this tab lists the sectors in {HOST}\'s CEPA commitments ({ANNEX}), which apply to {who}.</div>', unsafe_allow_html=True)
    if SERV.empty:
        st.info(t(L, "services_empty"))
    else:
        if DIRECTION == "Oman to India":
            st.markdown('<div class="note info">General points in India\'s schedule (Annex 8A, read from the official PDF): business visitors have access in all committed sectors; intra-corporate transferees in sectors where mode 3 is committed, unless the sector says otherwise; and the market-access and national-treatment limits of the Consolidated FDI Policy and FEMA apply in addition. India lists only the sectors it has committed; a sector that is not listed has no commitment.</div>', unsafe_allow_html=True)
        st.link_button(f"{HOST}'s services schedule ({ANNEX})", SCHED_URL)
        srow = SROW
        if srow is None:
            st.markdown(f'<div class="note info">{html.escape(t(L, "pick_services"))} above, or choose a sector below.</div>', unsafe_allow_html=True)
        else:
            lim = core.equity_limit_pct(srow["mode3_foreign_equity"])
            st.markdown(f'<div class="card"><h3>{html.escape(srow["sector"])}</h3><span class="badge" style="background:{C["teal"]}">{html.escape(srow["group"])}</span>'
                        f'{"" if str(srow["cpc"]).startswith("Not stated") else '<span class="badge" style="background:#94A3B8">' + html.escape(str(srow["cpc"])) + '</span>'}</div>', unsafe_allow_html=True)
            s1, s2, s3 = st.columns(3)
            s1.markdown(kpi("Foreign ownership (mode 3)", str(srow["mode3_foreign_equity"]), f"Commercial presence in {HOST}", "gold"), unsafe_allow_html=True)
            s2.markdown(kpi("Movement of staff (mode 4)", str(srow["mode4"]), "See the staff check below", "navy"), unsafe_allow_html=True)
            s3.markdown(kpi("Cross-border and consumption abroad (modes 1 and 2)", _m12(srow), f"{ANNEX}, market access column"), unsafe_allow_html=True)
            if isinstance(srow["note"], str) and srow["note"]:
                st.markdown(f'<div class="note">{html.escape(srow["note"])}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="summary"><div class="t">{html.escape(t(L, "summary"))}</div>For {html.escape(srow["sector"].lower())}, {HOST}\'s schedule on commercial presence (mode 3) reads: {html.escape(str(srow["mode3_foreign_equity"]))}. '
                        f'Moving staff follows the general rules for business visitors, transferees and contract suppliers (below). Cross-border supply (mode 1): {html.escape(str(srow["mode1"]))}. Consumption abroad (mode 2): {html.escape(str(srow["mode2"]))}.</div>', unsafe_allow_html=True)
            st.markdown("#### S5  Can my firm work there? Quick check")
            own = st.slider(f"Foreign ownership you want in the {HOSTADJ} company (%)", 0, 100, 51, key="s_own")
            verdict, detail = core.check_equity(own, srow["mode3_foreign_equity"])
            cls = {"WITHIN LIMIT": "good", "ABOVE LIMIT": "bad", "CANNOT DECIDE": ""}[verdict]
            st.markdown(f'<div class="note {cls}"><b>{verdict.title()}.</b> {html.escape(detail)}</div>', unsafe_allow_html=True)
            st.caption("Source: " + str(srow["source"]))
        st.markdown(f"#### S4  Moving staff to {HOST}")
        cat = st.selectbox("Who is moving?", list(MOBS.keys()), key="s_mob")
        period, note = MOBS[cat]
        m1, m2 = st.columns([1, 2])
        m1.markdown(kpi("Stay allowed", period, f"{HOST}'s horizontal commitments", "navy"), unsafe_allow_html=True)
        m2.markdown(f'<div class="note info">{html.escape(note)}</div>', unsafe_allow_html=True)
        if grid:
            render_service_grid()
        st.markdown("#### S1 to S3  All sectors")
        grp = st.multiselect("Filter by group", sorted(SERV["group"].unique()), key="s_grp")
        view_df = SERV[SERV["group"].isin(grp)] if grp else SERV
        st.dataframe(view_df[["group", "sector", "cpc", "mode3_foreign_equity", "read_status"]].rename(columns={"mode3_foreign_equity": "Foreign ownership (mode 3)"}), width="stretch", hide_index=True)
        limits = SERV["mode3_foreign_equity"].map(lambda x: core.equity_limit_pct(x)).dropna()
        fig = go.Figure(go.Histogram(x=limits, nbinsx=5, marker_color=C["teal"]))
        style_fig(fig, 240, "Scheduled foreign-ownership limits across the sectors read")
        fig.update_xaxes(title="Maximum foreign ownership (%)")
        st.plotly_chart(fig, width="stretch")
    st.caption("The official guides for this topic are in the CEPA Library tab.")





# ----------------------------------------------------------------------------- browse and select (goods top 100, all scheduled service sectors)
def _room() -> int:
    return MAX_ITEMS - len(st.session_state.get(PICK_KEY) or []) - len(st.session_state.get(SV_KEY) or [])


def _pick_goods_cb(lab: str) -> None:
    cur_l = list(st.session_state.get(PICK_KEY) or [])
    if lab in cur_l:
        return
    if _room() <= 0:
        st.toast(f"The basket holds {MAX_ITEMS} items. Remove one first.")
        return
    st.session_state[PICK_KEY] = cur_l + [lab]


def _pick_service_cb(lab: str) -> None:
    cur_l = list(st.session_state.get(SV_KEY) or [])
    if lab in cur_l:
        return
    if _room() <= 0:
        st.toast(f"The basket holds {MAX_ITEMS} items. Remove one first.")
        return
    st.session_state[SV_KEY] = cur_l + [lab]


def _goods_table_cb() -> None:
    ev = st.session_state.get(f"bg_{DIRECTION}")
    try:
        rows = ev["selection"]["rows"] if ev else []
    except Exception:  # noqa: BLE001
        rows = []
    for r in rows:
        if 0 <= r < len(LABELS):
            _pick_goods_cb(LABELS[r])


@_guard
def render_goods_browser() -> None:
    n = len(FRAME)
    st.markdown(f'<div class="note info">These are the top {n} goods lines by trade value for <b>{html.escape(DIRECTION)}</b>. Tick the box at the start of a row to add it to your basket (up to {MAX_ITEMS} items in all).</div>', unsafe_allow_html=True)
    df = pd.DataFrame({"Rank": FRAME["rank"].values, "Product": FRAME["product"].values, "HS code": FRAME["hs6"].values,
                       "Trade FY 2025-26 (USD mn)": FRAME["fy2526_usd_mn"].astype(float).round(1).values,
                       "CEPA position": [CAT_WORD[core.category_of(core.rate_view(r))] for _, r in FRAME.iterrows()]})
    st.dataframe(df, width="stretch", hide_index=True, height=420, key=f"bg_{DIRECTION}", on_select=_goods_table_cb, selection_mode="single-row")


@_guard
def render_service_grid() -> None:
    """Card grid of every sector in the host country's services schedule, each with a Select button."""
    if SERV.empty:
        st.warning("The services data file is missing from the app. Upload data/services.csv and data/services_india.csv to the repository.")
        return
    sv = SERV.reset_index(drop=True)
    st.markdown(f'<div class="note info">{HOST}\'s services schedule ({ANNEX}) lists <b>{len(sv)} sectors</b> in {sv["group"].nunique()} groups, for {HOSTADJ} commitments to {"Indian" if DIRECTION == "India to Oman" else "Omani"} suppliers. '
                f'There is no official top-100 services list, so every scheduled sector is shown. Select up to {MAX_ITEMS} items in all.</div>', unsafe_allow_html=True)
    f1, f2 = st.columns([1.2, 1])
    q = f1.text_input("Search sectors", key=f"svq_{DIRECTION}", placeholder="for example legal, software, banking, transport")
    grp = f2.multiselect("Group", sorted(sv["group"].unique()), key=f"svg_{DIRECTION}")
    df = sv
    if grp:
        df = df[df["group"].isin(grp)]
    if q.strip():
        ql = q.strip().lower()
        df = df[df["sector"].str.lower().str.contains(ql, regex=False) | df["group"].str.lower().str.contains(ql, regex=False)]
    nkey = f"svn_{DIRECTION}"
    shown = st.session_state.get(nkey, 12)
    chosen_now = set(st.session_state.get(SV_KEY) or [])
    cols = st.columns(3)
    for k, (idx, r) in enumerate(df.head(shown).iterrows()):
        lab = SERV_LABELS[idx]
        lim = core.equity_limit_pct(r["mode3_foreign_equity"])
        with cols[k % 3]:
            with st.container(border=True):
                st.markdown(f'<span class="badge" style="background:{C["teal"]}">{html.escape(str(r["group"]))}</span>'
                            f'<div style="font-weight:700;margin:6px 0 2px 0;line-height:1.3">{html.escape(str(r["sector"]))}</div>'
                            f'<div class="src" style="margin:0">{html.escape(str(r["cpc"]))}</div>'
                            f'<div style="font-size:.86rem;margin-top:6px">Foreign ownership: <b>{html.escape(str(r["mode3_foreign_equity"]))}</b></div>', unsafe_allow_html=True)
                st.button("Selected" if lab in chosen_now else "Select", key=f"svsel_{DIRECTION}_{idx}", on_click=_pick_service_cb, args=(lab,),
                          disabled=lab in chosen_now, width="stretch")
    st.caption(f"Showing {min(shown, len(df))} of {len(df)} sectors.")
    if len(df) > shown:
        st.button("Show 12 more", key=f"svmore_{DIRECTION}", on_click=lambda: st.session_state.__setitem__(nkey, shown + 12))


@_guard
def render_browse() -> None:
    st.markdown("### Browse and select")
    which = st.radio("Browse", [f"Goods: top {len(FRAME)}", f"Services: all {len(SERV)} sectors"], horizontal=True, key=f"browse_mode_{DIRECTION}", label_visibility="collapsed")
    if which.startswith("Goods"):
        render_goods_browser()
    else:
        render_service_grid()

# ----------------------------------------------------------------------------- service-mode helpers and invoice generator
def service_eligibility() -> None:
    st.markdown('<div class="note info">Rules of origin apply to goods. For a service the questions are: how much of the local company may you own, and what staff may you send.</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="card"><h3>{html.escape(str(SROW["sector"]))}</h3><b>Foreign ownership in {HOST}:</b> {html.escape(str(SROW["mode3_foreign_equity"]))}</div>', unsafe_allow_html=True)
    own = st.slider(f"Foreign ownership you want in the {HOSTADJ} company (%)", 0, 100, 51, key="e_own")
    verdict, detail = core.check_equity(own, SROW["mode3_foreign_equity"])
    cls = {"WITHIN LIMIT": "good", "ABOVE LIMIT": "bad", "CANNOT DECIDE": ""}[verdict]
    st.markdown(f'<div class="note {cls}"><b>{verdict.title()}.</b> {html.escape(detail)}</div>', unsafe_allow_html=True)
    cat = st.selectbox(f"Who is moving to {HOST}?", list(MOBS.keys()), key="e_mob")
    period, note = MOBS[cat]
    m1, m2 = st.columns([1, 2])
    m1.markdown(kpi("Stay allowed", period, f"{HOST}'s horizontal commitments", "navy"), unsafe_allow_html=True)
    m2.markdown(f'<div class="note info">{html.escape(note)}</div>', unsafe_allow_html=True)
    st.caption("Source: " + str(SROW["source"]) + " " + core.DISCLAIMER)


def service_passport() -> None:
    lim = str(SROW["mode3_foreign_equity"])
    tag = f"{__import__('zlib').crc32(str(SROW['sector']).encode())}_{DIRECTION}"
    st.markdown('<div class="note info">A certificate of origin is for goods. For a service, prepare the points below. Items marked standard practice are not taken from the CEPA text. '
                'Tick each step; the tool shows your readiness and the next action.</div>', unsafe_allow_html=True)
    pre = [(f"Confirm the sector and CPC code in {HOST}'s schedule: {SROW['sector']} ({SROW['cpc']})", "Product or service"),
           (f"If you will set up a company, check the ownership limit: {lim}", "Check eligibility"),
           ("Decide the staff category: business visitor, transferee, contract supplier or professional", "Product or service"),
           (f"Check sector licensing with the {HOSTADJ} authority (standard practice)", "")]
    mid = [(f"Written contract with the {HOSTADJ} client (standard practice)", ""), ("Right visa or permit for each staff member (see the official sources below)", ""),
           ("Invoice for the service (use the invoice generator in the Tax and invoicing tab)", "Tax and invoicing")]
    post = [("Keep contracts, invoices and permits on file (standard practice)", ""), ("Track permit expiry against the stay allowed for the staff category", "")]
    goto_for = {"Product or service": "tab_goods", "Check eligibility": "tab_elig", "CEPA Passport": "tab_pass", "Tax and invoicing": "tab_tax"}
    ticked, rows, open_steps = 0, [], []
    cols = [st.container() for _ in range(3)]
    for col, title, items, pfx in zip(cols, ("Before you start", "While delivering", "After"), (pre, mid, post), ("spre", "smid", "spost")):
        with col:
            st.markdown(f"**{title}**")
            for i, (x, place) in enumerate(items):
                ok_ = st.checkbox(x, key=f"{pfx}{i}_{tag}")
                ticked += int(ok_)
                rows.append(dict(item=str(SROW["sector"]), direction=DIRECTION, stage=title, step=x, source="Host schedule or standard practice", done=ok_))
                if not ok_:
                    open_steps.append((title, x, place))
    total = len(pre) + len(mid) + len(post)
    st.progress(ticked / total, text=f"{ticked} of {total} steps ticked")
    if ticked == total:
        st.markdown('<div class="note good"><b>Readiness: all steps done.</b> Keep the file on record.</div>', unsafe_allow_html=True)
    else:
        stg, txt, plc = open_steps[0]
        st.markdown(f'<div class="note"><b>Readiness: {ticked} of {total} steps done.</b> Next action: {html.escape(txt)}</div>', unsafe_allow_html=True)
        if plc in goto_for:
            goto_button(f"Open the {plc} tab", goto_for[plc], key=f"sp_goto_{tag}")
    st.download_button("Download action pack (Excel)", extras.build_action_pack_xlsx(rows, [], f"CEPA service action pack, {DIRECTION}"), file_name="CEPA_service_action_pack.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="sap_dl")
    st.caption("The official guides for this topic are in the CEPA Library tab.")


INCOTERMS = ["EXW", "FCA", "FAS", "FOB", "CFR", "CIF", "CPT", "CIP", "DAP", "DPU", "DDP"]


@_fragment
def render_invoice() -> None:
    """Invoice generator: GST export invoice, Oman VAT tax invoice, e-invoice drafts and return feeds (screen in invoiceui.py, rules in invoicing.py)."""
    is_service = MODE == "service"
    if MODE == "goods":
        desc, code, code_label, rule = VIEW.product, VIEW.hs6, "HS code", VIEW.origin_rule
        items_ = [(core.rate_view(r).product, core.rate_view(r).hs6) for r in GOODS_ITEMS]
    elif is_service:
        desc, code, code_label, rule = str(SROW["sector"]), str(SROW["cpc"]), "CPC", ""
        items_ = [(str(r["sector"]), str(r["cpc"])) for r in SERV_ITEMS]
    else:
        desc, code, code_label, rule = "", "", "HS code", ""
        items_ = [(desc, code)]
        st.caption("Pick a product or a service above to fill the description and code automatically.")
    origin_note = ""
    if MODE == "goods":
        crit = "; ".join(f"HS {core.rate_view(r).hs6}: {core.rate_view(r).origin_rule}" for r in GOODS_ITEMS) or f"HS {code}: {rule}"
        origin_note = (f"<p><b>Preferential treatment under the India-Oman CEPA, if claimed.</b> Origin criterion by line: {html.escape(crit)} (Annexure-B, Notification 48/2026-Customs (N.T.)). "
                       f"Proof of origin reference: ________</p>")
    tag = f"{MODE}_{code}_{DIRECTION}_{abs(hash(tuple(BASKET_LABELS))) % 100000}"
    invoiceui.render(mode=MODE, direction=DIRECTION, items=items_, code_label=code_label, origin_note=origin_note, currencies=["USD", "OMR", "INR"], cur_default=cur,
                     incoterms=INCOTERMS, disclaimer=core.DISCLAIMER, tag=tag)


# ----------------------------------------------------------------------------- overview tab
with T_OV, _safe_block():
    fr = FRAME.copy()
    fr["view"] = [core.rate_view(r) for _, r in fr.iterrows()]
    fr["cat"] = [core.category_of(v) for v in fr["view"]]
    fr["trade"] = fr["fy2526_usd_mn"].astype(float)
    counts = fr["cat"].value_counts().to_dict()
    cols = st.columns(5)
    for col, (cat, cls) in zip(cols, (("removed", ""), ("phased", ""), ("excluded", "navy"), ("prohibited", "gold"), ("check", "gold"))):
        col.markdown(kpi(CAT_WORD[cat], str(counts.get(cat, 0)), "of the 100 items", cls), unsafe_allow_html=True)
    st.markdown("")
    left, right = st.columns([1.6, 1])
    with left:
        top = fr.sort_values("trade", ascending=False).head(20).iloc[::-1]
        fig = go.Figure(go.Bar(y=[f"{h}  {p[:34]}" for h, p in zip(top["hs6"], top["product"])], x=top["trade"], orientation="h",
                               marker_color=[CAT_COLOR[c] for c in top["cat"]], customdata=top[["hs6"]].values,
                               marker_line_width=[3 if h in {r["hs6"] for r in GOODS_ITEMS} else 0 for h in top["hs6"]], marker_line_color="#C9A227",
                               hovertemplate="%{y}<br>FY 2025-26: USD %{x:,.1f} million<extra></extra>"))
        style_fig(fig, 560, f"Top 20 by trade value, {DIRECTION} (click a bar to add it to your basket)")
        fig.update_xaxes(title="USD million, FY 2025-26")
        ev = st.plotly_chart(fig, on_select="rerun", selection_mode="points", key=f"ov_bar_{DIRECTION}", width="stretch")
        select_from_chart(ev, {r["hs6"]: core.item_label(r) for _, r in FRAME.iterrows()})
    with right:
        pie = go.Figure(go.Pie(labels=[trans.tx(CAT_WORD[c], L) for c in counts], values=list(counts.values()), hole=.62, sort=False,
                               marker=dict(colors=[CAT_COLOR[c] for c in counts]), textinfo="value"))
        style_fig(pie, 300, "How CEPA treats the 100 items")
        st.plotly_chart(pie, width="stretch")
        tot = fr["trade"].sum()
        st.markdown(kpi("Trade covered by the sample", f"USD {tot:,.0f} million", "FY 2025-26, India's Department of Commerce data", "navy"), unsafe_allow_html=True)
    st.markdown('<div class="note info">CEPA has been in force since 1 June 2026. Oman gives zero duty on 98.08% of its tariff lines; India liberalises 77.79% of its lines. '
                'Pick a product above and every tab updates. Source: PIB, 18 December 2025.</div>', unsafe_allow_html=True)


# ----------------------------------------------------------------------------- goods tab
@_fragment
def _goods_interactive(view, row) -> None:
    """Saving calculator, quick questions and report: a change here reruns only this part."""
    st.markdown("### " + t(L, "saving_ship"))
    cA, cB = st.columns([1, 1.25])
    with cA:
        value = st.slider(f"{t(L, 'value')} ({cur})", 1000, 5_000_000, 100_000, step=1000, key="g_val_sl")
        value = st.number_input("Exact value", min_value=0.0, value=float(value), step=1000.0, key="g_val")
        n_ship = st.slider(t(L, "shipments"), 1, 52, 12, key="g_n")
        default_base = view.base_pct if view.base_pct is not None else 0.0
        base_in = st.number_input(t(L, "base_user") if view.user_base_needed else t(L, "before") + " (%)", min_value=0.0, max_value=500.0,
                                  value=float(default_base), step=0.5, key=f"g_base_{row['hs6']}_{DIRECTION}")
        cepa_in = st.number_input(t(L, "under") + " (%)", min_value=0.0, max_value=500.0, value=float(view.cepa_pct_now) if view.cepa_pct_now is not None else 0.0,
                                  step=0.5, disabled=view.cepa_pct_now is None, key=f"g_cepa_{row['hs6']}_{DIRECTION}")
    with cB:
        if view.benefit == "blocked":
            st.markdown('<div class="note bad">Oman prohibits import of this product, so no saving is shown.</div>', unsafe_allow_html=True)
        elif view.cepa_pct_now is None:
            st.markdown(f'<div class="note">{t(L, "not_verified")}: no numeric CEPA rate for this line.</div>', unsafe_allow_html=True)
        else:
            usd = user_amount_to_usd(value)
            if usd is None:
                st.warning("Enter the INR per USD rate in Settings.")
            else:
                s_ship = core.saving(usd, base_in, cepa_in)
                assert abs(s_ship - core.saving_check(usd, base_in, cepa_in)) < 0.01
                m1, m2 = st.columns(2)
                m1.markdown(kpi(t(L, "saving_ship"), money(s_ship), f"{base_in:g}% to {cepa_in:g}%", "gold"), unsafe_allow_html=True)
                m2.markdown(kpi(t(L, "saving_year"), money(s_ship * n_ship), f"{n_ship} shipments", "gold"), unsafe_allow_html=True)
                fig = go.Figure(go.Bar(x=["Before CEPA", "Under CEPA"], y=[base_in, cepa_in], marker_color=[C["slate"], C["teal"]],
                                       text=[f"{base_in:g}%", f"{cepa_in:g}%"], textposition="outside"))
                style_fig(fig, 240, "Duty rate, before and under CEPA")
                fig.update_yaxes(title="%", rangemode="tozero")
                st.plotly_chart(fig, width="stretch")
    if view.cepa_pct_now is not None and view.schedule and len(view.schedule) > 1 and view.base_pct is not None:
        usd = user_amount_to_usd(value)
        if usd is not None:
            tl = core.savings_timeline(usd * n_ship, base_in, view.schedule)
            fig = go.Figure(go.Bar(x=[a for a, _, _ in tl], y=[core.from_usd(s, cur, omr_per_usd, inr_per_usd) or 0 for _, _, s in tl], marker_color=C["teal"],
                                   text=[f"{p:g}%" for _, p, _ in tl], textposition="outside", hovertemplate="%{x}<br>Saving: %{y:,.0f}<extra></extra>"))
            style_fig(fig, 340, "Saving by year as the duty phases down (indicative steps)")
            fig.update_yaxes(title=cur)
            st.plotly_chart(fig, width="stretch")
            st.caption("Phasing steps are indicative annual steps; confirm the exact schedule in the CEPA annex.")

    st.markdown("### " + t(L, "ask"))
    rec = dict(direction=view.direction, hs6=view.hs6, product=view.product, before=view.base_label, under=view.cepa_label, origin_rule=view.origin_rule,
               source=view.source, as_of=view.as_of, flags=view.flags, benefit=view.benefit, base_pct=view.base_pct, cepa_pct_now=view.cepa_pct_now,
               schedule=[[a, b] for a, b in (view.schedule or [])])
    try:
        quick = st.pills("Quick questions", ["How soon does the duty reach zero?", "Do I need an origin certificate?", "What should I check first?"], key="g_pills", label_visibility="collapsed")
    except Exception:
        quick = None
    qq = st.text_input(t(L, "ask"), placeholder=t(L, "ask_ph"), key="g_q", label_visibility="collapsed")
    q = qq or quick
    if q:
        ans, used = ai.grounded_answer(q, rec, L, key if use_ai else None)
        st.markdown(f'<div class="card">{html.escape(ans).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)
        st.caption("AI-generated from the stored record and checked in code." if used else "Built from this product's stored record and the sources named in it. No estimate is added." if ai.detect_intent(q) else t(L, "ai_off"))
    report_form("goods")
    rep = f"""<html><head><meta charset="utf-8"><title>CEPA Finder report</title></head><body style="font-family:Arial;max-width:760px;margin:30px auto">
        <h2>CEPA Finder: one-page report</h2><p><b>{html.escape(view.product)}</b> (HS {view.hs6}), {html.escape(view.direction)}</p>
        <table border="1" cellpadding="6" cellspacing="0"><tr><td>Duty before CEPA</td><td>{html.escape(view.base_label)}</td></tr>
        <tr><td>Duty under CEPA</td><td>{html.escape(view.cepa_label)}</td></tr><tr><td>Origin rule</td><td>{html.escape(view.origin_rule)} ({html.escape(view.origin_row)})</td></tr></table>
        <p>{'<br>'.join(html.escape(str(f)) for f in view.flags)}</p><p>Source: {html.escape(view.source)}. Updated as of {view.as_of}.</p><p><i>{core.DISCLAIMER}</i></p></body></html>"""
    st.download_button(t(L, "download") + " (report, HTML)", rep, file_name=f"cepa_finder_{view.hs6}.html", mime="text/html")


with T_GOODS, _safe_block():
    if MODE == "service":
        render_service()
    else:
        if not need_item():
            render_browse()
        else:
            view, row = VIEW, SEL
            st.markdown(f'<div class="card"><h3>{html.escape(view.product)} <span class="hs">HS {view.hs6}</span></h3>{badge_html(view)}'
                        f'<span class="badge" style="background:#94A3B8">{html.escape(view.direction)}</span></div>', unsafe_allow_html=True)
            k1, k2, k3, k4 = st.columns(4)
            k1.markdown(kpi(t(L, "before"), view.base_label), unsafe_allow_html=True)
            k2.markdown(kpi(t(L, "under"), view.cepa_label, "", "gold"), unsafe_allow_html=True)
            k3.markdown(kpi(t(L, "origin_rule"), view.origin_rule, view.origin_row, "navy"), unsafe_allow_html=True)
            k4.markdown(kpi("Trade FY 2025-26", f"USD {float(row['fy2526_usd_mn']):,.1f} mn", f"FY 2024-25: {float(row['fy2425_usd_mn']):,.1f} mn"), unsafe_allow_html=True)
            for f in view.flags:
                cls = "bad" if any(w in str(f).lower() for w in ("prohibit", "excluded", "protection fee")) else ""
                st.markdown(f'<div class="note {cls}">{html.escape(str(f))}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="summary"><div class="t">{html.escape(t(L, "summary"))}</div>{plain_summary(view, row)}</div>', unsafe_allow_html=True)
            st.caption(t(L, "official_links"))
            link_row(LINKS["I2O" if DIRECTION == "India to Oman" else "O2I"], "goods")
            st.markdown(f'<div class="src">{t(L, "source")}: {html.escape(view.source)} · {t(L, "as_of")} {view.as_of} · {t(L, "disclaimer")}</div>', unsafe_allow_html=True)

            _goods_interactive(view, row)

        st.divider()
        st.info("More goods tools, the pharmaceutical approval steps and all guides are now in the CEPA Library tab.")
        goto_button("Open the CEPA Library tab", "tab_lib", key="goods_to_lib")


    # ----------------------------------------------------------------------------- services tab
    if MODE == "none":
        st.markdown("### Services")
        render_service(grid=False)


# ----------------------------------------------------------------------------- compare tab (up to 5 items)
def _set_focus(lab: str) -> None:
    st.session_state["focus"] = lab


def _saving_for(view: core.RateView, usd_value: float | None):
    if view.benefit == "blocked":
        return None, "Prohibited"
    if usd_value is None or view.base_pct is None or view.cepa_pct_now is None or view.benefit not in ("full", "phased"):
        return None, "Not yet verified"
    return core.saving(usd_value, view.base_pct, view.cepa_pct_now), ""


@_guard
def render_compare() -> None:
    n_total = len(BASKET)
    st.markdown(f'<div class="note info">Comparing {n_total} items from your basket. Click "Open in detail" to make one the item every other tab follows.</div>', unsafe_allow_html=True)
    if GOODS_ITEMS:
        st.markdown("### Goods")
        c1, c2 = st.columns(2)
        val = c1.number_input(f"Shipment value for each item ({cur})", min_value=0.0, value=100000.0, step=1000.0, key="cmp_val")
        nsh = c2.slider(t(L, "shipments"), 1, 52, 12, key="cmp_n")
        usd = user_amount_to_usd(val)
        if usd is None:
            st.warning("Enter the INR per USD rate in Settings.")
        rows = []
        for r in GOODS_ITEMS:
            v = core.rate_view(r)
            sav, why = _saving_for(v, usd)
            cut = round(v.base_pct - v.cepa_pct_now, 2) if (v.base_pct is not None and v.cepa_pct_now is not None) else None
            rows.append(dict(HS=v.hs6, Product=v.product, Treatment=CAT_WORD[core.category_of(v)], **{"Duty before": v.base_label, "Under CEPA": v.cepa_label,
                             "Cut (points)": cut, "Origin rule": v.origin_rule, "Trade FY 2025-26 (USD mn)": float(r["fy2526_usd_mn"]),
                             "Saving per shipment": None if sav is None else core.from_usd(sav, cur, omr_per_usd, inr_per_usd),
                             "Saving per year": None if sav is None else core.from_usd(sav * nsh, cur, omr_per_usd, inr_per_usd), "Notes": why or "; ".join(map(str, v.flags))}))
        gdf = pd.DataFrame(rows)
        st.dataframe(gdf, width="stretch", hide_index=True, column_config={"Saving per shipment": st.column_config.NumberColumn(format="%.2f"), "Saving per year": st.column_config.NumberColumn(format="%.2f"),
                                                                           "Trade FY 2025-26 (USD mn)": st.column_config.NumberColumn(format="%.1f")})
        g1, g2 = st.columns(2)
        names = [f"{x['HS']} {x['Product'][:22]}" for x in rows]
        pb = [core.rate_view(r).base_pct for r in GOODS_ITEMS]
        pc = [core.rate_view(r).cepa_pct_now for r in GOODS_ITEMS]
        fig = go.Figure()
        fig.add_trace(go.Bar(name="Before CEPA", x=names, y=[0 if x is None else x for x in pb], marker_color=C["slate"]))
        fig.add_trace(go.Bar(name="Under CEPA", x=names, y=[0 if x is None else x for x in pc], marker_color=C["teal"]))
        fig.update_layout(barmode="group", legend=dict(orientation="h", y=1.12))
        style_fig(fig, 320, "Duty rate (%), before and under CEPA")
        g1.plotly_chart(fig, width="stretch")
        sav_year = [x["Saving per year"] or 0 for x in rows]
        fig2 = go.Figure(go.Bar(x=names, y=sav_year, marker_color=C["gold"], text=[f"{v:,.0f}" for v in sav_year], textposition="outside"))
        style_fig(fig2, 320, f"Indicative saving per year ({cur})")
        g2.plotly_chart(fig2, width="stretch")
        if any(sav_year):
            best = max(range(len(rows)), key=lambda i: sav_year[i])
            st.markdown(f'<div class="note good"><b>Largest indicative saving:</b> {html.escape(rows[best]["Product"])} (HS {rows[best]["HS"]}), about {cur} {sav_year[best]:,.0f} a year at {nsh} shipments of {cur} {val:,.0f}. '
                        f'Based on the same value for every item; use your own values in the Product tab.</div>', unsafe_allow_html=True)
        st.download_button("Download goods comparison (CSV)", gdf.to_csv(index=False), file_name="cepa_goods_comparison.csv", mime="text/csv", key="cmp_csv")
    if SERV_ITEMS:
        st.markdown("### Services")
        srows = []
        for r in SERV_ITEMS:
            srows.append({"Sector": r["sector"], "CPC": r["cpc"], "Group": r["group"], "Foreign ownership (mode 3)": r["mode3_foreign_equity"],
                          "Limit (%)": core.equity_limit_pct(r["mode3_foreign_equity"]), "Staff (mode 4)": r["mode4"], "Modes 1 and 2": _m12(r)})
        sdf = pd.DataFrame(srows)
        st.dataframe(sdf, width="stretch", hide_index=True)
        if sdf["Limit (%)"].notna().any():
            fig3 = go.Figure(go.Bar(x=[x[:30] for x in sdf["Sector"]], y=sdf["Limit (%)"].fillna(0), marker_color=C["teal"]))
            style_fig(fig3, 280, "Maximum foreign ownership allowed (%)")
            st.plotly_chart(fig3, width="stretch")
        st.download_button("Download services comparison (CSV)", sdf.to_csv(index=False), file_name="cepa_services_comparison.csv", mime="text/csv", key="cmp_csv_s")
    st.markdown("#### Open one item in detail")
    cols = st.columns(len(BASKET))
    for col, (_, lab) in zip(cols, BASKET):
        col.button(lab[:30], key=f"open_{lab}", on_click=_set_focus, args=(lab,), width="stretch", type="primary" if lab == focus else "secondary")
    st.caption("All figures come from the same verified tables as the Product tab. " + core.DISCLAIMER)


with T_COMP, _safe_block():
    if len(BASKET) < 2:
        st.markdown('<div class="note info">Compare up to 5 products or services side by side. Pick two or more in the boxes at the top, in any mix of goods and services. '
                    'Every other tab then follows the item you choose under "Working on".</div>', unsafe_allow_html=True)
        if BASKET:
            st.caption("You have 1 item so far.")
    else:
        render_compare()


# ----------------------------------------------------------------------------- eligibility tab
@_fragment
def _frag_t_elig() -> None:
    global a, b, c1, c2, c3, c4, cl, dc, dm, down, ev, fig, fob, g, kind, msg, ov_rows, r, req, res, tri, tri_map, up, vnm, vom, wo
    if len(BASKET) > 1:
        ov_rows = [dict(Item=core.rate_view(r).product, Code=core.rate_view(r).hs6, Rule=core.rate_view(r).origin_rule, Source=core.rate_view(r).origin_row) for r in GOODS_ITEMS]
        ov_rows += [dict(Item=r["sector"], Code=str(r["cpc"]), Rule="Ownership " + str(r["mode3_foreign_equity"]), Source=ANNEX) for r in SERV_ITEMS]
        with st.expander("Origin rule or ownership limit for every item in your basket", expanded=True):
            st.dataframe(pd.DataFrame(ov_rows), width="stretch", hide_index=True)
            st.caption('The detailed test below is for the item chosen under "Working on".')
    if MODE == "service":
        service_eligibility()
    elif need_item():
        ev = VIEW
        st.markdown(f'<div class="card"><h3>{html.escape(ev.product)} <span class="hs">HS {ev.hs6}</span></h3><b>{t(L, "origin_rule")}:</b> {html.escape(ev.origin_rule)}'
                    f'<div class="src">{html.escape(ev.origin_row)} · Annexure-B of Notification 48/2026-Customs (N.T.)</div></div>', unsafe_allow_html=True)
        tri = ["Not sure", "Yes", "No"]
        a, b = st.columns(2)
        wo = a.segmented_control("Wholly obtained in the exporting country?", tri, default="Not sure", key="e_wo") if hasattr(st, "segmented_control") else a.selectbox("Wholly obtained?", tri)
        cl = b.segmented_control("Did all non-originating materials change classification as required?", tri, default="Not sure", key="e_cl") if hasattr(st, "segmented_control") else b.selectbox("Classification change?", tri)
        wo, cl = wo or "Not sure", cl or "Not sure"
        c1, c2, c3, c4 = st.columns(4)
        fob = c1.number_input("FOB / Ex Works value", min_value=0.0, value=0.0, key="e_fob")
        vnm = c2.number_input("Non-originating materials", min_value=0.0, value=0.0, key="e_vnm")
        vom = c3.number_input("Originating materials", min_value=0.0, value=0.0, key="e_vom")
        dm = c4.number_input("Share of FOB that did not change class (%)", min_value=0.0, max_value=100.0, value=0.0, key="e_dm")
        dc = st.segmented_control("Goods shipped directly between the two countries?", tri, default="Not sure", key="e_dc") if hasattr(st, "segmented_control") else "Not sure"
        dc = dc or "Not sure"
        tri_map = {"Yes": True, "No": False, "Not sure": None}
        if (vnm > fob > 0) or (vom > fob > 0):
            st.error("Material values cannot be above the FOB value.")
        else:
            res = core.evaluate_origin(ev.origin_rule, wholly_obtained=tri_map[wo], cls_changed=tri_map[cl], fob=fob or None, vnm=vnm if fob else None,
                                       vom=vom if fob else None, non_orig_share_not_changed_pct=(dm if cl == "No" and dm > 0 else None), direct_consignment=tri_map[dc])
            kind = {"PASS": ("good", t(L, "pass")), "FAIL": ("bad", t(L, "fail")), "CANNOT DECIDE": ("info", t(L, "cannot"))}[res.verdict]
            st.markdown(f'<div class="note {kind[0]}" style="font-size:1.1rem"><b>{kind[1]}</b></div>', unsafe_allow_html=True)
            if fob > 0:
                down, up = core.value_addition(fob, vnm, vom)
                fig = go.Figure()
                fig.add_trace(go.Bar(x=["Build-down value addition", "Build-up value addition"], y=[down, up], marker_color=[C["teal"], C["navy2"]], text=[f"{down:.1f}%", f"{up:.1f}%"], textposition="outside"))
                req = [a.get("va") for a in core.parse_rule(ev.origin_rule).alternatives if a.get("va") is not None]
                if req:
                    fig.add_hline(y=req[0], line_dash="dash", line_color=C["gold"], annotation_text=f"Build-down needs {req[0]:g}%")
                    fig.add_hline(y=req[0] - 5, line_dash="dot", line_color=C["slate"], annotation_text=f"Build-up needs {req[0] - 5:g}%", annotation_position="bottom right")
                style_fig(fig, 300, "Value addition against the rule")
                fig.update_yaxes(range=[0, 105], title="%")
                st.plotly_chart(fig, width="stretch")
            st.dataframe(pd.DataFrame(res.tests, columns=["Test", "Result", "Detail"]), width="stretch", hide_index=True)
            if res.gap:
                st.markdown("**" + t(L, "gap") + "**")
                for g in res.gap:
                    st.write("- " + g)
            st.caption("Value addition follows the certificate template (build-down from non-originating materials, build-up from originating materials, threshold 5 points lower). Exact Rule 4 wording to be confirmed. De minimis limit 10%. " + core.DISCLAIMER)
        st.markdown("#### E5  Ask your supplier to confirm")
        msg = (f"Subject: Origin confirmation for HS {ev.hs6}\n\nPlease confirm, in writing, the origin details for {ev.product} (HS {ev.hs6}): whether it is wholly obtained or produced under the "
               f"product-specific rule '{ev.origin_rule}', the value of non-originating materials as a share of FOB / Ex Works, and whether the goods will be shipped directly. We need this to claim CEPA treatment.")
        st.text_area("Message to your supplier", msg, height=140, key="e_msg")
        st.link_button("Open in email app", "mailto:?" + urllib.parse.urlencode({"subject": f"Origin confirmation for HS {ev.hs6}", "body": msg}, quote_via=urllib.parse.quote))


with T_ELIG, _safe_block():
    _frag_t_elig()


# ----------------------------------------------------------------------------- passport tab
@_fragment
def _frag_t_pass_1() -> None:
    global a, a_, a_i, acts, ap_issue, ap_ver, b, cls_, col, cols, consignee, criterion, cumul, d1, d2, days, done_all, done_by, draft, dstr, expiry, exporter, goto_for, invoice, issue, key_dates, meaning, n_it, nxt_, ok, ok_, open_steps, pack_rows, place0, place_, plc, producer, r, r_, sk, src_, stage, stage0, status_, steps_by_stage, stg, stp, text0, text_, title_, tot_all, tot_by, txt, v_, wi, work_items, x
    if MODE == "service":
        service_passport()
    else:
        if len(GOODS_ITEMS) > 1:
            st.markdown("#### Documents by item")
            st.dataframe(pd.DataFrame([dict(HS=core.rate_view(r).hs6, Product=core.rate_view(r).product, **{"Origin criterion": core.rate_view(r).origin_rule,
                                            "Proof of origin": "Required to claim CEPA rate", "Notes": "; ".join(map(str, core.rate_view(r).flags))}) for r in GOODS_ITEMS]),
                         width="stretch", hide_index=True)
        st.markdown("#### P1, P5, P6  Your action pack")
        st.markdown('<div class="note info">Tick each step as you finish it. For every product in your basket the tool shows your <b>readiness</b>, the <b>next action</b>, the steps that are still open and the key dates. '
                    'The Excel action pack at the end holds your ticks. Nothing is sent or stored by the tool.</div>', unsafe_allow_html=True)
        d1, d2 = st.columns(2)
        ap_issue = d1.date_input("Proof of origin issue date (or planned date)", value=dt.date.today(), key=f"ap_issue_{DIRECTION}")
        ap_ver = d2.date_input("Verification request received on (leave as today if none)", value=dt.date.today(), key=f"ap_ver_{DIRECTION}")
        key_dates = [(extras.add_years(ap_issue, 1).isoformat(), "Proof of origin valid until (12 months from issue)"),
                     (extras.add_years(ap_issue, 5).isoformat(), "Keep origin records at least until (5 years; check the CEPA text for when the period starts)"),
                     (extras.working_days_after(ap_ver, 10).isoformat(), "Reply to an origin verification request by (10 working days, Monday to Friday counted; check public holidays)")]
        for dstr, meaning in key_dates:
            st.write(f"**{dstr}**: {meaning}")
        steps_by_stage = extras.passport_steps(DIRECTION)
        pack_rows = []
        goto_for = {"Product or service": "tab_goods", "Check eligibility": "tab_elig", "CEPA Passport": "tab_pass", "Tax and invoicing": "tab_tax"}
        work_items = []
        for r_ in GOODS_ITEMS:
            v_ = core.rate_view(r_)
            work_items.append(dict(tag=f"{v_.hs6}_{DIRECTION}", name=f"{v_.product} (HS {v_.hs6})", origin_rule=v_.origin_rule, flags=list(v_.flags), benefit=v_.benefit))
        if not work_items:
            work_items.append(dict(tag=f"general_{DIRECTION}", name="General checklist (no product picked)", origin_rule="", flags=[], benefit=""))
        for n_it, wi in enumerate(work_items):
            with st.expander(wi["name"], expanded=(n_it == 0)):
                done_by, tot_by, open_steps = {}, {}, []
                cols = st.columns(3)
                for col, (stage, stp) in zip(cols, steps_by_stage.items()):
                    with col:
                        st.markdown(f"**{stage}**")
                        tot_by[stage] = len(stp)
                        done_by[stage] = 0
                        for sk, text_, place_, src_ in stp:
                            ok_ = st.checkbox(text_, key=f"ck_{wi['tag']}_{sk}")
                            done_by[stage] += int(ok_)
                            pack_rows.append(dict(item=wi["name"], direction=DIRECTION, stage=stage, step=text_, source=src_, done=ok_))
                            if not ok_:
                                open_steps.append((stage, text_, place_))
                acts = extras.item_actions(dict(origin_rule=wi["origin_rule"], flags=wi["flags"], benefit=wi["benefit"]), DIRECTION)
                if acts:
                    st.markdown("**Actions specific to this product**")
                    for a_i, a_ in enumerate(acts):
                        ok_ = st.checkbox(a_, key=f"ck_{wi['tag']}_ia{a_i}")
                        pack_rows.append(dict(item=wi["name"], direction=DIRECTION, stage="Product-specific", step=a_, source="From the rate and origin data for this line", done=ok_))
                        if not ok_:
                            open_steps.append(("Product-specific", a_, ""))
                status_, nxt_ = extras.readiness(done_by, tot_by)
                tot_all = sum(tot_by.values()) + len(acts)
                done_all = sum(done_by.values()) + sum(1 for r_ in pack_rows if r_["item"] == wi["name"] and r_["stage"] == "Product-specific" and r_["done"])
                cls_ = "good" if status_ == "All steps done" else "bad" if status_.startswith("Not ready") else ""
                st.markdown(f'<div class="note {cls_}"><b>Readiness: {html.escape(status_)}.</b> {html.escape(nxt_)}</div>', unsafe_allow_html=True)
                st.progress(done_all / tot_all if tot_all else 0.0, text=f"{done_all} of {tot_all} steps done")
                if open_steps:
                    stage0, text0, place0 = open_steps[0]
                    st.markdown(f"**Next action:** {html.escape(text0)}", unsafe_allow_html=True)
                    if place0 in goto_for:
                        goto_button(f"Open the {place0} tab", goto_for[place0], key=f"pg_{wi['tag']}")
                    with st.expander(f"All {len(open_steps)} open steps"):
                        for stg, txt, plc in open_steps:
                            st.write(f"- [{stg}] {txt}" + (f" (in the {plc} tab)" if plc else ""))
        title_ = f"CEPA action pack, {DIRECTION}"
        st.download_button("Download action pack (Excel)", extras.build_action_pack_xlsx(pack_rows, key_dates, title_), file_name="CEPA_action_pack.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="ap_dl")
        st.caption("Retention of 5 years, the 10-working-day reply and 12-month validity are from the CEPA text and CAROTAR; supporting document code 861020 is from CBIC ICES Advisory 33/2026. Other items are standard practice.")
        st.markdown("#### P4  Proof of origin validity tracker")
        issue = st.date_input("Date of issue", value=dt.date.today(), key="p_issue")
        try:
            expiry = issue.replace(year=issue.year + 1)
        except ValueError:
            expiry = issue.replace(year=issue.year + 1, day=28)
        days = (expiry - dt.date.today()).days
        st.markdown(f'<div class="note {"good" if days > 30 else "bad" if days < 0 else ""}">Valid until {expiry.isoformat()} ({days} days left). Validity: 12 months from issue.</div>', unsafe_allow_html=True)
        st.markdown("#### P3  Draft certificate details")
        if SEL is None:
            st.markdown(f'<div class="note info">{html.escape(t(L, "pick_prompt"))}</div>', unsafe_allow_html=True)
        with st.form("cert"):
            a, b = st.columns(2)
            exporter = a.text_input("1. Exporter (name, address, country)")
            producer = b.text_input("2. Producer (name, address, country)")
            consignee = a.text_input("3. Consignee")
            invoice = b.text_input("7. Invoice number and date")
            criterion = st.selectbox("10. Origin criterion", ["WO", "PSR"])
            cumul = st.selectbox("5. Bilateral cumulation used?", ["No", "Yes"])
            ok = st.form_submit_button("Build draft", type="primary")
        if ok:
            draft = pd.DataFrame([("1 Exporter", exporter), ("2 Producer", producer), ("3 Consignee", consignee), ("5 Cumulation", cumul), ("7 Invoice", invoice),
                                  ] + [x for r in (GOODS_ITEMS or []) for x in (("8 HS code (6 digits)", r["hs6"]), ("9 Description", r["product"]), ("10 Origin criterion", criterion))],
                                 columns=["Box", "Entry"])
            st.dataframe(draft, width="stretch", hide_index=True)
            st.download_button("Download draft (CSV)", draft.to_csv(index=False), file_name="certificate_draft.csv", mime="text/csv")
            st.caption("Draft for your own preparation. Nothing is stored. The issuing authority's form is the one that counts.")
        st.caption("The official guides for this topic are in the CEPA Library tab.")


with T_PASS, _safe_block():
    _frag_t_pass_1()


# ----------------------------------------------------------------------------- tax tab
@_fragment
def _frag_t_tax_1() -> None:
    global a_, aidc, aidc_in, b_, bcd, bcd_in, c1, c2, c3, cif, cif_usd, col, color, d1, d2, d3, d4, duty_default, duty_in, exc_in, extra, extra_usd, fig, igst_in, k, k1, k2, k3, labels, lc_rows, lev, name, p, parts, r, recov, res, rr, sws_in, trow, tv, v, vat_in, wf
    if MODE == "service":
        st.markdown('<div class="note info">Services do not attract customs duty. The tax questions are GST or VAT, withholding tax and invoicing. Use the guides in the CEPA Library tab, then the invoice generator.</div>', unsafe_allow_html=True)
        st.caption("The official guides for GST, VAT, withholding tax and e-invoicing are in the CEPA Library tab.")
        goto_button("Open the CEPA Library tab", "tab_lib", key="tax_to_lib")
    else:
        if need_item():
            tv, trow = VIEW, SEL
            st.markdown(f"**{tv.product}** (HS {tv.hs6}), {DIRECTION}")
            c1, c2, c3 = st.columns(3)
            cif = c1.number_input(f"CIF value ({cur})", min_value=0.0, value=100000.0, step=1000.0, key="t_cif")
            extra = c2.number_input(f"Extra freight not in CIF ({cur})", min_value=0.0, value=0.0, key="t_fr")
            recov = c3.checkbox("Import tax is recoverable as credit", value=True, key="t_rec")
            cif_usd, extra_usd = user_amount_to_usd(cif), user_amount_to_usd(extra)
            if cif_usd is None or extra_usd is None:
                st.warning("Enter the INR per USD rate in Settings.")
            else:
                if DIRECTION == "Oman to India":
                    bcd = trow["cepa_bcd_pct"] if pd.notna(trow["cepa_bcd_pct"]) and trow["cepa_bcd_pct"] != "" else None
                    aidc = trow["cepa_aidc_pct"] if pd.notna(trow["cepa_aidc_pct"]) and trow["cepa_aidc_pct"] != "" else None
                    d1, d2, d3, d4 = st.columns(4)
                    bcd_in = d1.number_input("Basic duty (%)", min_value=0.0, value=float(bcd) if bcd is not None else 0.0, key=f"t_bcd_{trow['hs6']}")
                    aidc_in = d2.number_input("AIDC (%)", min_value=0.0, value=float(aidc) if aidc is not None else 0.0, key=f"t_aidc_{trow['hs6']}")
                    sws_in = d3.number_input("Surcharge on basic duty (%), user-entered", min_value=0.0, value=0.0, key="t_sws")
                    igst_in = d4.number_input("IGST (%), user-entered", min_value=0.0, value=0.0, key="t_igst")
                    if bcd is None:
                        st.markdown(f'<div class="note">{t(L, "not_verified")}: no basic duty in the data for this line. Enter it yourself.</div>', unsafe_allow_html=True)
                    res = core.landed_cost_india_import(cif_usd, bcd_in, aidc_in, sws_in, igst_in, extra_usd, recov)
                    labels = {"assessable_value": "Assessable value", "basic_duty": "Basic duty", "aidc": "AIDC", "surcharge": "Surcharge", "igst": "IGST",
                              "cash_paid": "Cash paid at import", "recoverable_credit": "Recoverable credit", "landed_cost": "Landed cost"}
                    parts = [("Assessable value", res["assessable_value"]), ("Basic duty", res["basic_duty"]), ("AIDC", res["aidc"]), ("Surcharge", res["surcharge"]), ("IGST", res["igst"]), ("Credit recovered", -res["recoverable_credit"])]
                else:
                    duty_default = tv.cepa_pct_now if tv.cepa_pct_now is not None else 0.0
                    d1, d2, d3 = st.columns(3)
                    duty_in = d1.number_input("Customs duty (%)", min_value=0.0, value=float(duty_default), key=f"t_duty_{trow['hs6']}")
                    exc_in = d2.number_input("Excise (%), user-entered", min_value=0.0, value=0.0, key="t_exc")
                    vat_in = d3.number_input("VAT (%), user-entered", min_value=0.0, value=0.0, key="t_vat")
                    res = core.landed_cost_oman_import(cif_usd, duty_in, exc_in, vat_in, extra_usd, recov)
                    labels = {"assessable_value": "Assessable value", "customs_duty": "Customs duty", "excise": "Excise", "vat": "VAT", "cash_paid": "Cash paid at import",
                              "recoverable_credit": "Recoverable credit", "landed_cost": "Landed cost"}
                    parts = [("Assessable value", res["assessable_value"]), ("Customs duty", res["customs_duty"]), ("Excise", res["excise"]), ("VAT", res["vat"]), ("Credit recovered", -res["recoverable_credit"])]
                k1, k2, k3 = st.columns(3)
                k1.markdown(kpi("Cash paid at import", money(res["cash_paid"]), "", "navy"), unsafe_allow_html=True)
                k2.markdown(kpi("Recoverable credit", money(res["recoverable_credit"]), "", ""), unsafe_allow_html=True)
                k3.markdown(kpi("Landed cost", money(res["landed_cost"]), "", "gold"), unsafe_allow_html=True)
                wf = go.Figure(go.Waterfall(x=[p[0] for p in parts] + ["Landed cost"], measure=["absolute"] + ["relative"] * (len(parts) - 1) + ["total"],
                                            y=[core.from_usd(p[1], cur, omr_per_usd, inr_per_usd) or 0 for p in parts] + [0], connector=dict(line=dict(color=C["line"])),
                                            increasing=dict(marker=dict(color=C["teal"])), decreasing=dict(marker=dict(color=C["ok"])), totals=dict(marker=dict(color=C["navy2"]))))
                style_fig(wf, 340, "How the landed cost builds up")
                wf.update_yaxes(title=cur)
                st.plotly_chart(wf, width="stretch")
                st.dataframe(pd.DataFrame([(labels[k], money(res[k])) for k in labels], columns=["Item", "Amount"]), width="stretch", hide_index=True)
                st.caption("Rates marked user-entered are not taken from the verified tables. Order of charges to be confirmed in the Verification log. " + core.DISCLAIMER)
        if MODE == "goods" and len(GOODS_ITEMS) > 1 and cif_usd is not None and extra_usd is not None:
            st.markdown("#### Landed cost for every goods item in your basket")
            lc_rows = []
            for r in GOODS_ITEMS:
                v = core.rate_view(r)
                if DIRECTION == "Oman to India":
                    b_ = r["cepa_bcd_pct"] if pd.notna(r["cepa_bcd_pct"]) and r["cepa_bcd_pct"] != "" else None
                    a_ = r["cepa_aidc_pct"] if pd.notna(r["cepa_aidc_pct"]) and r["cepa_aidc_pct"] != "" else 0.0
                    if b_ is None:
                        lc_rows.append({"HS": v.hs6, "Product": v.product, "Duty used": "Not yet verified", "Cash paid at import": None, "Landed cost": None}); continue
                    rr = core.landed_cost_india_import(cif_usd, float(b_), float(a_), sws_in, igst_in, extra_usd, recov)
                    lc_rows.append({"HS": v.hs6, "Product": v.product, "Duty used": f"Basic {b_}% + AIDC {a_}%", "Cash paid at import": core.from_usd(rr["cash_paid"], cur, omr_per_usd, inr_per_usd), "Landed cost": core.from_usd(rr["landed_cost"], cur, omr_per_usd, inr_per_usd)})
                else:
                    if v.cepa_pct_now is None:
                        lc_rows.append({"HS": v.hs6, "Product": v.product, "Duty used": "Not yet verified", "Cash paid at import": None, "Landed cost": None}); continue
                    rr = core.landed_cost_oman_import(cif_usd, v.cepa_pct_now, exc_in, vat_in, extra_usd, recov)
                    lc_rows.append({"HS": v.hs6, "Product": v.product, "Duty used": v.cepa_label, "Cash paid at import": core.from_usd(rr["cash_paid"], cur, omr_per_usd, inr_per_usd), "Landed cost": core.from_usd(rr["landed_cost"], cur, omr_per_usd, inr_per_usd)})
            st.dataframe(pd.DataFrame(lc_rows), width="stretch", hide_index=True, column_config={"Cash paid at import": st.column_config.NumberColumn(format="%.2f"), "Landed cost": st.column_config.NumberColumn(format="%.2f")})
            st.caption(f"Same CIF value ({cur} {cif:,.0f}) and the same user-entered rates for every item. Change them above.")
        st.markdown("#### T7  Export duty: India petroleum levy")
        st.markdown('<div class="note">Applies only to petrol, high speed diesel and ATF (items under HS 271012 and 271019). Revised about every fortnight; read the latest notification before relying on it. Other products under these codes: export levy not verified.</div>', unsafe_allow_html=True)
        lev = DATA["levy"]
        fig = go.Figure()
        for col, name, color in (("diesel_saed_inr_per_litre", "Diesel", C["navy2"]), ("atf_saed_inr_per_litre", "ATF", C["teal"]), ("petrol_saed_inr_per_litre", "Petrol", C["gold"])):
            fig.add_trace(go.Scatter(x=lev["effective_from"], y=lev[col], mode="lines+markers", name=name, line=dict(color=color, width=3, shape="hv")))
        style_fig(fig, 300, "India's export levy on fuels, rupees per litre, by effective date")
        st.plotly_chart(fig, width="stretch")
        st.dataframe(lev, width="stretch", hide_index=True)
        st.caption("The official guides for this topic are in the CEPA Library tab.")


with T_TAX, _safe_block():
    _frag_t_tax_1()


@_fragment
def _tone_of(q: str) -> str:
    ql = q.lower()
    if any(k in ql for k in ("not received", "export duty", "time limit")):
        return "warn"
    if any(k in ql for k in ("tax treatment", "zero rate", "export without", "place of supply")):
        return "ok"
    return ""


def _pos_lanes(rows: list) -> str:
    """Group the place-of-supply rows into an India lane and an Oman lane, one numbered box per rule."""
    lanes = []
    for side, head in (("India", "india"), ("Oman", "oman")):
        part = [r for r in rows if r["party"].startswith(side)]
        if not part:
            continue
        steps = [dict(title=r["question"], body=r["answer"], src=(r["source"], r["url"]), tone=_tone_of(r["question"])) for r in part]
        who = part[0]["party"]
        lanes.append(flowui.lane_html(who, "rules read on official pages", steps, head=head, wide=True))
    return "".join(lanes)


def render_gst_einvoice() -> None:
    """T4 place of supply and zero-rating, T6 e-invoicing start dates. Box and flow layout; sources read 15 Dec 2026."""
    st.markdown("#### T4  GST and VAT: place of supply and zero-rating")
    st.markdown('<div class="note info">Pick the kind of supply. Each side of the deal gets its own lane of numbered boxes, read left to right, with the official source in each box. It does not compute tax and does not assume a rate; enter the IGST or VAT rate yourself where it is asked. '
                f'Sources read on {compliance.AS_OF}.</div>', unsafe_allow_html=True)
    a, b = st.columns(2)
    sup = a.radio("What are you supplying?", ["Goods", "Services"], index=1 if MODE == "service" else 0, horizontal=True, key="pos_sup")
    kind = None
    if sup == "Services":
        kind = b.selectbox("Kind of service", list(compliance.SERVICE_KINDS), key="pos_kind")
    rows = compliance.place_of_supply(DIRECTION, sup, kind)
    if sup == "Services" and DIRECTION == "India to Oman":
        flowui.decision("Export of services: all five conditions must be met", "IGST Act section 2(6)", compliance.EXPORT_SERVICE_CONDITIONS,
                        "The supply is an export of services and is zero-rated under section 16 (export under LUT without IGST, or on payment of IGST and refund).",
                        "The supply is not an export of services and is taxable. Check the route with your chartered accountant.",
                        src=compliance.SRC["igst2"] if "igst2" in compliance.SRC else None)
    flowui.raw(_pos_lanes(rows))
    st.caption("Demonstration only, not tax advice. Check the full section text and your own facts, and use a chartered accountant for a decision.")

    st.markdown("#### T6  E-invoicing: when do I have to start?")
    st.markdown('<div class="note info">India: reporting to the Invoice Registration Portal applies above Rs 5 crore aggregate turnover (T6 guide in the CEPA Library tab). '
                'Oman: Tax Authority Decision 189/2026 makes e-invoicing compulsory for VAT-registered businesses from 1 April 2027 or 1 October 2027.</div>', unsafe_allow_html=True)
    flowui.tiles([("Oman wave 1", "1 April 2027", "Decision 189/2026, Article 3"), ("Oman wave 2", "1 October 2027", "Decision 189/2026, Article 3"),
                  ("India threshold", "Above Rs 5 crore", "Notification 10/2023-Central Tax")])
    e1, e2 = st.columns(2)
    with e1:
        st.markdown("**Oman (Fawtara)**")
        reg = st.checkbox("The business is VAT-registered in Oman", value=True, key="einv_reg")
        s1 = st.number_input("Annual supplies, April 2026 to March 2027 (OMR)", min_value=0.0, value=0.0, step=100000.0, key="einv_s1")
        s2 = st.number_input("Expected annual supplies, April 2027 to March 2028 (OMR)", min_value=0.0, value=0.0, step=100000.0, key="einv_s2")
        res = compliance.oman_einvoice(reg, s1, s2)
    with e2:
        st.markdown("**India (IRP)**")
        tov = st.number_input("Aggregate annual turnover (Rs crore)", min_value=0.0, value=0.0, step=1.0, key="einv_in")
        ir = compliance.india_einvoice(tov)
    om_steps = [dict(title="Your result", body=res["text"], tone="ok" if res["applies"] else "warn")]
    om_steps += [dict(title=f"Note {i}", body=n, tone="navy") for i, n in enumerate(compliance.OMAN_EINV_NOTES, 1)]
    if res["sources"]:
        om_steps[0]["src"] = tuple(res["sources"][0])
    in_steps = [dict(title="Your result", body=ir["text"], tone="ok" if ir["applies"] else "warn", src=("GST Council and PIB (Notification 10/2023-Central Tax)", ""))]
    flowui.raw(flowui.lane_html("Oman: Fawtara e-invoicing", "Tax Authority Decision 189/2026", om_steps, head="oman", wide=True)
               + flowui.lane_html("India: Invoice Registration Portal", "reporting above Rs 5 crore", in_steps, head="india", wide=True))
    for lab, url in res["sources"][1:]:
        st.caption(f"Source: [{lab}]({url})")
    st.caption("Decision 189/2026 was issued on 3 Aug 2026 and published on 9 Aug 2026. Its Article 3 sets 1 April 2027 and 1 October 2027, and the current Tax Authority FAQ gives the same dates. The older introduction page with four undated phases is superseded. For a special case, ask fawtara@taxoman.gov.om.")

with T_TAX, _safe_block():
    st.divider()
    render_gst_einvoice()
    st.divider()
    render_invoice()
    st.divider()
    _hub("render_t8", DIRECTION)



# ----------------------------------------------------------------------------- B12: five-country start-up comparison
@_guard
def render_startup_compare() -> None:
    home = "India" if DIRECTION == "India to Oman" else "Oman"
    st.markdown("#### Where should I start? Oman, UAE, Saudi Arabia, India or China")
    st.markdown(f'<div class="note info">Your direction is <b>{html.escape(DIRECTION)}</b>, so your home country is <b>{home}</b> and the treaty check uses {home}. '
                'Facts below were read from official or trusted sources (links under the table). Anything that was not read shows <b>Not yet verified</b>. '
                'Scores for support, policy, openness and export opportunity are your own judgment. This is a screening aid, not advice to invest.</div>', unsafe_allow_html=True)
    facts = pd.DataFrame([dict(Parameter=p, **vals) for p, vals, _lab, _url in extras.FACTS])
    num = pd.DataFrame([dict(Parameter=p, **{c: (f"{v:,.2f}" if abs(v) < 100 else f"{v:,.0f}") for c, v in vals.items()}) for p, vals in extras.NUMERIC.items()])
    st.markdown("##### Verified facts")
    st.table(pd.concat([num, facts], ignore_index=True)[["Parameter"] + extras.COUNTRIES].astype(str).set_index("Parameter"))  # st.table wraps long cells, so no text is cut off
    with st.expander("Sources for this table"):
        _link_btn(extras.NUMERIC_SRC[0][:80], extras.NUMERIC_SRC[1], key="cmp_src_num")
        for n_, (p_, _v, lab_, url_) in enumerate(extras.FACTS):
            _link_btn(f"{p_}: {lab_}"[:90], url_, key=f"cmp_src_{n_}")
        st.caption(f"Read on {extras.READ_ON}. Company tax and VAT figures are headline rates; the notes in each cell give the conditions. Doing Business 2020 is the last edition of that series; newer B-READY scores were not read.")

    st.markdown("##### Step 1: scores for the facts (automatic, 1 to 5)")
    auto = extras.auto_scores(home)
    st.dataframe(auto.style.format("{:.1f}", na_rep="n/a"), width="stretch")
    st.caption("5 is best. Tax and VAT: lower scores higher. Size and income are scored on a log scale across the five countries. A blank means the fact was not read for that country; it is left out, not guessed.")

    st.markdown("##### Step 2: your judgment (1 to 5, default 3)")
    jdf = pd.DataFrame(3, index=extras.JUDGMENT_PARAMS, columns=extras.COUNTRIES)
    jed = st.data_editor(jdf, key=f"cmp_judge_{DIRECTION}", width="stretch",
                         column_config={c: st.column_config.NumberColumn(c, min_value=1, max_value=5, step=1) for c in extras.COUNTRIES})
    st.markdown("##### Step 3: how much each parameter matters to you (0 to 5)")
    params = [p for p, _ in extras.OBJECTIVE_PARAMS] + extras.JUDGMENT_PARAMS
    wdf = pd.DataFrame({"Weight": [3] * len(params)}, index=params)
    wed = st.data_editor(wdf, key=f"cmp_w_{DIRECTION}", width="stretch", column_config={"Weight": st.column_config.NumberColumn("Weight", min_value=0, max_value=5, step=1)})
    weights = {p: float(wed.loc[p, "Weight"]) for p in params}
    allsc = pd.concat([auto, jed.astype(float)])
    total = extras.weighted_total(allsc, weights)
    res = pd.DataFrame({"Country": total.index, "Score (0 to 100)": total.values})
    res = res.sort_values("Score (0 to 100)", ascending=False, na_position="last").reset_index(drop=True)
    figc = go.Figure(go.Bar(x=res["Country"], y=res["Score (0 to 100)"], marker_color=[C["gold"] if c == "Oman" or c == "India" else C["teal"] for c in res["Country"]],
                            text=res["Score (0 to 100)"], textposition="outside"))
    style_fig(figc, 300, "Opportunity score by country (your weights and judgment)")
    figc.update_yaxes(range=[0, 110])
    st.plotly_chart(figc, width="stretch")
    if res["Score (0 to 100)"].notna().any():
        top_ = res.iloc[0]
        st.markdown(f'<div class="note info">Highest score on your weights: <b>{html.escape(str(top_["Country"]))}</b> ({top_["Score (0 to 100)"]}). Change the weights or your judgment and the order changes. '
                    f'It does not account for your product, your contacts or the law of your sector.</div>', unsafe_allow_html=True)

    st.markdown("##### Step 4: profit by country from your own prices and costs")
    e1, e2, e3, e4 = st.columns(4)
    price = e1.number_input("Selling price per unit", min_value=0.0, value=100.0, key="cmp_price")
    units = e2.number_input("Units per year", min_value=0.0, value=10000.0, step=500.0, key="cmp_units")
    ucost = e3.number_input("Unit cost (before freight and duty)", min_value=0.0, value=60.0, key="cmp_ucost")
    e4.markdown("All amounts in one currency of your choice. VAT or GST is a pass-through and is left out.")
    edf = pd.DataFrame({"Unit cost": [ucost] * 5, "Freight per unit": [0.0] * 5, "Import duty %": [5.0, 5.0, 5.0, 0.0, 0.0], "Fixed cost per year": [0.0] * 5,
                        "Company tax %": [extras.CIT[c] for c in extras.COUNTRIES]}, index=extras.COUNTRIES)
    eed = st.data_editor(edf, key=f"cmp_econ_{DIRECTION}_{ucost}", width="stretch")
    st.caption("Import duty is pre-filled at 5% for Oman, UAE and Saudi Arabia (GCC common external tariff on the CIF value; many goods differ) and 0 for India and China, where you must enter the duty for your product. "
               "Company tax is the headline rate; UAE 9% applies above AED 375,000 of profit. Tax is not charged on a loss.")
    econ = pd.DataFrame([extras.economics(c, price, units, float(eed.loc[c, "Unit cost"]), float(eed.loc[c, "Freight per unit"]), float(eed.loc[c, "Import duty %"]),
                                          float(eed.loc[c, "Fixed cost per year"]), float(eed.loc[c, "Company tax %"])) for c in extras.COUNTRIES])
    econ_show = econ.rename(columns={"country": "Country", "unit_margin": "Margin per unit", "margin_pct": "Margin %", "profit_before_tax": "Profit before tax", "tax": "Tax",
                                     "profit_after_tax": "Profit after tax", "net_margin_pct": "Net margin %"})
    st.dataframe(econ_show, width="stretch", hide_index=True)
    figp = go.Figure(go.Bar(x=econ["country"], y=econ["profit_after_tax"], marker_color=C["teal"], text=[f"{v:,.0f}" for v in econ["profit_after_tax"]], textposition="outside"))
    style_fig(figp, 280, "Profit after tax per year")
    st.plotly_chart(figp, width="stretch")
    buf = pd.concat([num, facts], ignore_index=True)[["Parameter"] + extras.COUNTRIES]
    st.download_button("Download comparison (CSV)", buf.to_csv(index=False) + "\n" + res.to_csv(index=False) + "\n" + econ_show.to_csv(index=False), file_name="startup_comparison.csv", mime="text/csv", key="cmp_dl")
    st.caption(core.DISCLAIMER + " Figures are public data read on " + extras.READ_ON + " plus your inputs.")

# ----------------------------------------------------------------------------- business hub
@_fragment
def _frag_t_hub() -> None:
    global a, b, b_labels, b_pick, bar, c, c1_, c2_, d1, d2, demand, dm, dp, duty_pts, ev_, exp_cost, f1, f2, fig, figb, fixed, g, gain, gauge, goal, lab_, lim_sv, lm, local_cost, margin, mg, n_, nt, op, op_, origin_pts, ov, own_pts, p_exp, p_loc, price, r, s, sc_names, sc_vals, score, setup, steps, stp, units, url_, v_
    with st.expander("B1  Export or set-up comparison", expanded=True):
        a, b, c = st.columns(3)
        price = a.number_input("Selling price per unit", min_value=0.0, value=100.0, key="b_p")
        units = b.slider("Units per year", 0, 100000, 10000, step=500, key="b_u")
        exp_cost = c.number_input("Unit cost if exported (incl. duty and freight)", min_value=0.0, value=80.0, key="b_ec")
        local_cost = a.number_input("Unit cost if produced locally", min_value=0.0, value=70.0, key="b_lc")
        setup = b.number_input("One-off set-up cost", min_value=0.0, value=500000.0, key="b_su")
        fixed = c.number_input("Annual fixed cost if set up locally", min_value=0.0, value=200000.0, key="b_fx")
        p_exp, p_loc = (price - exp_cost) * units, (price - local_cost) * units - fixed
        fig = go.Figure(go.Bar(x=["Export", "Set up locally"], y=[p_exp, p_loc], marker_color=[C["slate"], C["teal"]], text=[f"{p_exp:,.0f}", f"{p_loc:,.0f}"], textposition="outside"))
        style_fig(fig, 280, "Annual profit")
        st.plotly_chart(fig, width="stretch")
        gain = p_loc - p_exp
        st.markdown(f'<div class="note info">Payback on set-up: <b>{f"{setup / gain:.1f} years" if gain > 0 else "no payback at these inputs"}</b>. All figures are your own inputs. {core.DISCLAIMER}</div>', unsafe_allow_html=True)
    with st.expander("B5  My CEPA roadmap"):
        goal = st.multiselect("What do you want to do?", ["Export goods", "Import goods", "Offer services", "Send staff", "Start a business", "Use a GI product"], key="rm")
        steps = {"Export goods": ["Confirm the HS line", "Check the Oman duty and phasing", "Run the origin check", "Prepare the proof of origin"],
                 "Import goods": ["Confirm the HS line", "Check India's notified rate and any quota", "Ask the supplier for origin confirmation", "Claim the rate at customs"],
                 "Offer services": ["Check market access and ownership rules", "Check mobility provisions for your staff"], "Send staff": ["Check professional mobility provisions", "Check visa category"],
                 "Start a business": ["Choose export or local set-up (B1)", "Check set-up steps and tax treaty"], "Use a GI product": ["Check GI status", "Check the export rules for the product"]}
        for g in goal:
            st.markdown(f"**{g}**")
            for s in steps[g]:
                st.write("- " + s)
    with st.expander("B9  Freight, Incoterms and exchange rate comparison"):
        a, b = st.columns(2)
        f1 = a.number_input("Quote A: freight + insurance", min_value=0.0, value=0.0, key="fa")
        f2 = b.number_input("Quote B: freight + insurance", min_value=0.0, value=0.0, key="fb")
        st.write(f"Quote B minus Quote A: {f2 - f1:,.2f}")
        st.caption("Your own quotes. The tool holds no freight rates.")
    with st.expander("B10  Non-tariff barrier report"):
        st.markdown(f'<div class="note info">Choose the kind of barrier. The tool then shows the steps, the evidence to collect, where to raise it and the CEPA reference, for <b>{html.escape(DIRECTION)}</b> '
                    f'(the barrier arises in {HOST}). {html.escape(extras.BARRIER_NOTE)}</div>', unsafe_allow_html=True)
        b_labels = [b["label"] for b in extras.BARRIERS]
        b_pick = st.selectbox("What kind of barrier is it?", b_labels, key="ntb_type")
        bar = extras.BARRIERS[b_labels.index(b_pick)]
        st.markdown(f"**What it is.** {bar['what']}")
        st.markdown("**Steps**")
        for n_, stp in enumerate(bar["steps"], 1):
            st.write(f"{n_}. {stp}")
        st.markdown("**Evidence to collect**")
        for ev_ in bar["evidence"]:
            st.write(f"- {ev_}")
        st.markdown("**Where to raise it** (official or trade-body channels)")
        for n_, (lab_, url_) in enumerate(bar["where"]):
            _link_btn(lab_[:80], url_, key=f"ntb_l_{bar['key']}_{n_}", width="stretch")
        st.caption("CEPA reference: " + bar["cepa"])
        nt = st.text_area("Describe what happened (no personal details)", key="ntb")
        c1_, c2_ = st.columns(2)
        if c1_.button("Submit report", key="ntb_btn", width="stretch") and nt.strip():
            log_event("ntb_report", f"[{bar['key']}] {nt}")
            st.success(t(L, "thanks"))
        c2_.download_button("Download a note to send yourself", extras.barrier_note_text(bar, item_label_now(), DIRECTION, nt), file_name="barrier_note.txt", mime="text/plain", key="ntb_dl", width="stretch")
    with st.expander("B12  Startup Launchpad: opportunity score"):
        if MODE == "none":
            st.markdown(f'<div class="note info">{html.escape(t(L, "pick_prompt"))}</div>', unsafe_allow_html=True)
        elif MODE == "service":
            lim_sv = core.equity_limit_pct(SROW["mode3_foreign_equity"])
            own_pts = 5 if lim_sv == 100 else 4 if (lim_sv and lim_sv >= 70) else 2 if lim_sv else 1
            d1, d2 = st.columns(2)
            demand = d1.slider("Demand (1 to 5)", 1, 5, 3, key="sc_ds")
            margin = d2.slider("Margin (1 to 5)", 1, 5, 3, key="sc_ms")
            score = round((demand + margin + own_pts + 3) / 20 * 100)
            gauge = go.Figure(go.Indicator(mode="gauge+number", value=score, gauge=dict(axis=dict(range=[0, 100]), bar=dict(color=C["teal"]),
                                           steps=[dict(range=[0, 40], color="#FEE2E2"), dict(range=[40, 70], color="#FEF3C7"), dict(range=[70, 100], color="#DCFCE7")])))
            style_fig(gauge, 240, f"Opportunity score: {SROW['sector'][:50]}")
            st.plotly_chart(gauge, width="stretch")
            st.caption("Score = demand + margin + ownership room (from the host country's schedule) + 3 points for staff mobility rules, out of 20. Illustrative weights.")
        else:
            ov = VIEW
            d1, d2 = st.columns(2)
            demand = d1.slider("Demand (1 to 5)", 1, 5, 3, key="sc_d")
            margin = d2.slider("Margin (1 to 5)", 1, 5, 3, key="sc_m")
            duty_pts = 5 if ov.benefit == "full" else 3 if ov.benefit == "phased" else 0
            origin_pts = 5 if ov.origin_rule.startswith("WO") else 3 if "VA 40" in ov.origin_rule else 2
            score = 0 if ov.benefit == "blocked" else round((demand + margin + duty_pts + origin_pts) / 20 * 100)
            gauge = go.Figure(go.Indicator(mode="gauge+number", value=score, gauge=dict(axis=dict(range=[0, 100]), bar=dict(color=C["teal"]),
                                           steps=[dict(range=[0, 40], color="#FEE2E2"), dict(range=[40, 70], color="#FEF3C7"), dict(range=[70, 100], color="#DCFCE7")])))
            style_fig(gauge, 240, f"Opportunity score: {ov.product}")
            st.plotly_chart(gauge, width="stretch")
            st.caption("Score = demand + margin + CEPA duty benefit + origin-rule ease, each up to 5 points. Ownership limits come from the Services tab. Illustrative weights.")
        if len(BASKET) > 1:
            dm = st.session_state.get("sc_d", st.session_state.get("sc_ds", 3)); mg = st.session_state.get("sc_m", st.session_state.get("sc_ms", 3))
            sc_names, sc_vals = [], []
            for r in GOODS_ITEMS:
                v_ = core.rate_view(r)
                dp = 5 if v_.benefit == "full" else 3 if v_.benefit == "phased" else 0
                op = 5 if v_.origin_rule.startswith("WO") else 3 if "VA 40" in v_.origin_rule else 2
                sc_names.append(f"{v_.hs6} {v_.product[:20]}"); sc_vals.append(0 if v_.benefit == "blocked" else round((dm + mg + dp + op) / 20 * 100))
            for r in SERV_ITEMS:
                lm = core.equity_limit_pct(r["mode3_foreign_equity"])
                op_ = 5 if lm == 100 else 4 if (lm and lm >= 70) else 2 if lm else 1
                sc_names.append(str(r["sector"])[:24]); sc_vals.append(round((dm + mg + op_ + 3) / 20 * 100))
            figb = go.Figure(go.Bar(x=sc_names, y=sc_vals, marker_color=C["teal"], text=sc_vals, textposition="outside"))
            style_fig(figb, 280, "Opportunity score for every item in your basket (same demand and margin)")
            figb.update_yaxes(range=[0, 110])
            st.plotly_chart(figb, width="stretch")
        st.divider()
        render_startup_compare()
    st.divider()
    _hub("render_b2", DIRECTION)
    st.divider()
    _hub("render_b8", DIRECTION)
    st.divider()
    st.info("The geographical indication tools (directory, tag checker, export and registration guides), the pharmaceutical approval steps and every guide are in the CEPA Library tab.")
    goto_button("Open the CEPA Library tab", "tab_lib", key="hub_to_lib")


with T_HUB, _safe_block():
    _frag_t_hub()


# ----------------------------------------------------------------------------- P8 draft purchase order, P9 letter of credit application
@_fragment
def render_po_lc() -> None:
    st.markdown("#### P8  Draft purchase order (English only)")
    st.markdown('<div class="note info">Fill in the boxes; the tool builds a draft purchase order with the CEPA origin clause for your direction. '
                'Totals are calculated in code. It is a draft for a lawyer and both parties to review. Nothing is stored or sent.</div>', unsafe_allow_html=True)
    cur_po = st.selectbox("Currency", ["USD", "OMR", "INR", "AED", "EUR"], key="po_cur")
    seller_c, buyer_c = ("India", "Oman") if DIRECTION == "India to Oman" else ("Oman", "India")
    c1, c2 = st.columns(2)
    buyer_name = c1.text_input(f"Buyer name ({buyer_c})", key="po_bn")
    buyer_addr = c1.text_area("Buyer address", height=70, key="po_ba")
    buyer_tax = c1.text_input("Buyer tax or registration number", key="po_bt")
    seller_name = c2.text_input(f"Seller name ({seller_c})", key="po_sn")
    seller_addr = c2.text_area("Seller address", height=70, key="po_sa")
    seller_tax = c2.text_input("Seller tax or registration number", key="po_st")
    d1, d2, d3 = st.columns(3)
    po_no = d1.text_input("PO number", key="po_no")
    po_date = d2.date_input("PO date", value=dt.date.today(), key="po_dt")
    inc = d3.selectbox("Incoterms 2020", compliance.INCOTERMS, index=compliance.INCOTERMS.index("CIF"), key="po_inc")
    e1, e2 = st.columns(2)
    place = e1.text_input("Named place of delivery (port or place)", key="po_pl")
    deliv = e2.date_input("Delivery by", value=dt.date.today() + dt.timedelta(days=60), key="po_dd")
    pay = st.text_input("Payment terms (for example: letter of credit at sight)", key="po_pay")
    default_lines = pd.DataFrame([dict(desc=(VIEW.product if MODE == "goods" and VIEW is not None else ""), hs6=(VIEW.hs6 if MODE == "goods" and VIEW is not None else ""), qty=1.0, unit="kg", price=0.0)])
    lines_df = st.data_editor(default_lines, num_rows="dynamic", width="stretch", key=f"po_lines_{DIRECTION}",
                              column_config={"desc": "Description", "hs6": "HS code (6 digits)", "qty": st.column_config.NumberColumn("Quantity", min_value=0.0),
                                             "unit": "Unit", "price": st.column_config.NumberColumn("Unit price", min_value=0.0)})
    notes = st.text_area("Other terms (optional)", height=70, key="po_notes")
    def _txt(v):
        return "" if v is None or (isinstance(v, float) and v != v) else str(v)

    def _num(v):
        return 0.0 if v is None or v != v else float(v)
    lines = [dict(desc=_txt(r.desc), hs6=_txt(r.hs6), qty=_num(r.qty), unit=_txt(r.unit), price=_num(r.price)) for r in lines_df.itertuples()]
    po = dict(direction=DIRECTION, currency=cur_po, buyer_name=buyer_name, buyer_address=buyer_addr, buyer_tax_id=buyer_tax, seller_name=seller_name, seller_address=seller_addr,
              seller_tax_id=seller_tax, po_number=po_no, po_date=po_date.isoformat(), incoterm=inc, delivery_place=place, delivery_date=deliv.isoformat(), payment_terms=pay, notes=notes, lines=lines)
    total, _rows = compliance.po_totals(lines)
    st.metric(f"PO total ({cur_po})", f"{total:,.2f}")
    po_txt = compliance.build_po_text(po)
    with st.expander("Preview the draft PO"):
        st.text(po_txt)
    q1, q2 = st.columns(2)
    q1.download_button("Download PO draft (text)", po_txt, file_name="CEPA_draft_purchase_order.txt", mime="text/plain", key="po_dl_txt")
    docx_bytes = compliance.build_po_docx(po)
    if docx_bytes:
        q2.download_button("Download PO draft (Word)", docx_bytes, file_name="CEPA_draft_purchase_order.docx",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", key="po_dl_docx")

    st.markdown("#### P9  Letter of credit application details (English only)")
    st.markdown('<div class="note info">Collects the details your bank asks for, checks the dates and cover against UCP 600, and gives you a draft to carry to the bank. '
                'It is not an application; the bank\'s own form and credit policy decide. Nothing is stored or sent.</div>', unsafe_allow_html=True)
    l1, l2 = st.columns(2)
    app_n = l1.text_input(f"Applicant (buyer, {buyer_c})", value=buyer_name, key="lc_an")
    app_a = l1.text_area("Applicant address", value=buyer_addr, height=70, key="lc_aa")
    ben_n = l2.text_input(f"Beneficiary (seller, {seller_c})", value=seller_name, key="lc_bn")
    ben_a = l2.text_area("Beneficiary address", value=seller_addr, height=70, key="lc_ba")
    m1, m2, m3 = st.columns(3)
    lc_cur = m1.selectbox("Currency", ["USD", "OMR", "INR", "AED", "EUR"], key="lc_cur")
    lc_amt = m2.number_input("Credit amount", min_value=0.0, value=float(total), step=1000.0, key="lc_amt")
    avail = m3.selectbox("Available by", ["Payment at sight", "Deferred payment", "Acceptance", "Negotiation"], key="lc_av")
    n1, n2, n3 = st.columns(3)
    ship = n1.date_input("Latest shipment date", value=dt.date.today() + dt.timedelta(days=45), key="lc_ship")
    exp = n2.date_input("Expiry date", value=dt.date.today() + dt.timedelta(days=75), key="lc_exp")
    pres = n3.number_input("Presentation period after shipment (days)", min_value=1, value=21, step=1, key="lc_pres")
    o1, o2, o3 = st.columns(3)
    pl = o1.text_input("Port of loading", key="lc_pol")
    pd_ = o2.text_input("Port of discharge", key="lc_pod")
    exp_pl = o3.text_input("Place of expiry", value=f"{seller_c} (beneficiary's bank)", key="lc_epl")
    p1, p2, p3, p4 = st.columns(4)
    lc_inc = p1.selectbox("Incoterms 2020", compliance.INCOTERMS, index=compliance.INCOTERMS.index(inc), key="lc_inc")
    transport = p2.selectbox("Transport", ["Sea", "Air", "Road", "Multimodal"], key="lc_tr")
    partial = p3.selectbox("Partial shipments", ["Allowed", "Not allowed"], key="lc_ps")
    tranship = p4.selectbox("Transhipment", ["Allowed", "Not allowed"], key="lc_th")
    goods_txt = st.text_area("Description of goods (must match the invoice)", value="; ".join(l["desc"] for l in lines if l["desc"]), height=70, key="lc_goods")
    docs_default = ["Commercial invoice", "Packing list", "Bill of lading or other transport document", "Proof of origin (CEPA)"] + (["Insurance document"] if lc_inc in ("CIF", "CIP") else [])
    docs = st.multiselect("Documents required", compliance.LC_DOCUMENTS, default=docs_default, key=f"lc_docs_{lc_inc}")
    extra_t = st.text_area("Other terms (each must be backed by a named document)", height=60, key="lc_extra")
    confirm = st.selectbox("Confirmation", ["Without confirmation", "Confirm (confirming bank to be named)"], key="lc_conf")
    charges = st.text_input("Bank charges", value="Each side bears the charges of its own bank", key="lc_chg")
    lc = dict(direction=DIRECTION, date=dt.date.today().isoformat(), applicant=app_n, applicant_address=app_a, beneficiary=ben_n, beneficiary_address=ben_a, currency=lc_cur, amount=lc_amt,
              available_by=avail, latest_shipment=ship, expiry=exp, presentation_days=int(pres), port_load=pl, port_discharge=pd_, expiry_place=exp_pl, incoterm=lc_inc, transport=transport,
              partial=partial, tranship=tranship, goods=goods_txt, documents=docs, extra_terms=extra_t, confirm=confirm, charges=charges)
    for lvl, msg in compliance.lc_checks(lc):
        cls = {"error": "bad", "warn": "", "info": "info"}[lvl]
        st.markdown(f'<div class="note {cls}">{html.escape(msg)}</div>', unsafe_allow_html=True)
    if DIRECTION == "Oman to India":
        st.markdown('<div class="note info">For Oman to India, ask the beneficiary to supply the proof of origin and tell the importer to declare supporting document code 861020 in the Bill of Entry (CBIC ICES Advisory 33/2026).</div>', unsafe_allow_html=True)
    lc_txt = compliance.build_lc_text(lc)
    with st.expander("Preview the LC application details"):
        st.text(lc_txt)
    r1, r2 = st.columns(2)
    r1.download_button("Download LC details (text)", lc_txt, file_name="CEPA_LC_application_details.txt", mime="text/plain", key="lc_dl_txt")
    lcd = compliance.build_lc_docx(lc)
    if lcd:
        r2.download_button("Download LC details (Word)", lcd, file_name="CEPA_LC_application_details.docx",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", key="lc_dl_docx")
    st.caption("Source: ICC UCP 600, articles 6, 14, 18 and 28 (ICC digital library). " + compliance.DEMO)


with T_PASS, _safe_block():
    st.divider()
    render_po_lc()


@_guard
def render_goods_tools() -> None:
    """G7, G8, G6/G9 and G12 (moved from the Product tab; the code is unchanged)."""
    st.markdown("#### More goods tools")
    with st.expander("G7  Invoice scan for savings"):
        st.caption("Use anonymised or public sample data only. Nothing is stored. Each match needs your confirmation.")
        txt = st.text_area("One line per item: description, value in your currency", value="rice, 20000\npolyethylene granules, 50000", key="inv_txt", height=100)
        rows = []
        for l in [x.strip() for x in txt.splitlines() if x.strip()]:
            parts = [p.strip() for p in l.rsplit(",", 1)]
            if len(parts) != 2:
                continue
            try:
                v = float(parts[1].replace(",", ""))
            except ValueError:
                continue
            h = core.search_items(FRAME, parts[0], 1)
            rows.append(dict(line=parts[0], value=v, match=core.OUTSIDE_SAMPLE if h.empty else h.iloc[0]["product"], hs6="" if h.empty else h.iloc[0]["hs6"], confirm=False))
        if rows:
            edited = st.data_editor(pd.DataFrame(rows), disabled=["line", "value", "match", "hs6"], hide_index=True, width="stretch", key="inv_ed")
            tot, n_ok = 0.0, 0
            for r in edited.itertuples():
                if r.confirm and r.hs6:
                    rv = core.rate_view(FRAME[FRAME["hs6"] == r.hs6].iloc[0])
                    usd = user_amount_to_usd(r.value)
                    if usd is not None and rv.base_pct is not None and rv.cepa_pct_now is not None:
                        tot += core.saving(usd, rv.base_pct, rv.cepa_pct_now)
                        n_ok += 1
            st.markdown(kpi("Saving on confirmed lines", money(tot), f"{n_ok} lines" if n_ok else "Tick Confirm and enter a value on a line to see the saving", "gold"), unsafe_allow_html=True)
    with st.expander("G8  Missed savings finder (CSV: hs6, value_usd, claimed_cepa)"):
        up = st.file_uploader("Past shipments (CSV)", type=["csv"], key="missed_up")
        if up is not None:
            try:
                dfm = pd.read_csv(up, dtype={"hs6": str})
                assert {"hs6", "value_usd", "claimed_cepa"} <= set(dfm.columns)
                out, missed = [], 0.0
                for r in dfm.itertuples():
                    m = FRAME[FRAME["hs6"] == r.hs6]
                    if m.empty:
                        out.append((r.hs6, core.OUTSIDE_SAMPLE, 0.0)); continue
                    rv = core.rate_view(m.iloc[0])
                    s = core.saving(float(r.value_usd), rv.base_pct, rv.cepa_pct_now) if (rv.base_pct is not None and rv.cepa_pct_now is not None and rv.benefit in ("full", "phased")) else 0.0
                    if str(r.claimed_cepa).lower() in ("no", "n", "false", "0"):
                        missed += s
                    out.append((r.hs6, rv.cepa_label, s))
                st.dataframe(pd.DataFrame(out, columns=["hs6", "CEPA treatment", "possible saving (USD)"]), width="stretch")
                st.markdown(kpi("Possible unclaimed saving (USD)", f"{missed:,.2f}", "", "gold"), unsafe_allow_html=True)
            except Exception:
                st.error("Check the file: it needs the columns hs6, value_usd and claimed_cepa.")
    with st.expander("G6 and G9  Alerts: prohibited, excluded, quota and partial lines"):
        flagged = []
        for _, r in FRAME.iterrows():
            v = core.rate_view(r)
            if v.benefit in ("blocked", "none", "check") or v.flags:
                flagged.append(dict(hs6=v.hs6, product=v.product, treatment=v.cepa_label, notes="; ".join(map(str, v.flags))))
        st.dataframe(pd.DataFrame(flagged), width="stretch", hide_index=True)
    with st.expander("G12  Opportunity finder"):
        rows = []
        for _, r in FRAME.iterrows():
            v = core.rate_view(r)
            if v.base_pct and v.cepa_pct_now is not None and v.benefit in ("full", "phased"):
                rows.append(dict(hs6=v.hs6, product=v.product, trade_usd_mn=float(r["fy2526_usd_mn"]), duty_cut_points=round(v.base_pct - v.cepa_pct_now, 2),
                                 indicative_saving_usd_mn=round(float(r["fy2526_usd_mn"]) * (v.base_pct - v.cepa_pct_now) / 100, 3)))
        opp = pd.DataFrame(rows).sort_values("indicative_saving_usd_mn", ascending=False).head(15) if rows else pd.DataFrame()
        st.caption("Ranked by FY 2025-26 trade value times the duty cut. Indicative only.")
        st.dataframe(opp, width="stretch", hide_index=True)


# ----------------------------------------------------------------------------- CEPA Library
LIB_GROUPS = (
    ("Goods", (("G6", "Quota alerts"), ("G9", "Restricted goods and trade remedies"), ("G10", "Licences, standards, labelling, halal and health permits"), ("G11", "Pharmaceutical approval guide"))),
    ("Services", (("S5", "Can my firm or staff work there? Official sources"),)),
    ("Origin, tax and invoicing", (("P2", "Where to apply for the proof of origin, and its validity"), ("T4", "GST and VAT on services"), ("T5", "Oman withholding tax"),
                                   ("T6", "E-invoicing applicability and invoice fields"), ("T8", "Export benefits"))),
    ("Business", (("B2", "Starting a business in Oman or India"), ("B3", "Tax and double taxation treaty guide"), ("B4", "RBI overseas investment checklist"), ("B6", "Change alerts"),
                  ("B8", "Transfer pricing and customs valuation alerts"), ("B11", "Advance ruling guidance"), ("B14", "Startup support: Startup India and Oman Riyada"))),
    ("Geographical indications", (("B13", "GI product directory"), ("B15", "GI tag checker"), ("B16", "GI export guide"), ("B17", "GI registration guide"))),
)
LIB_TOOLS = {  # ref -> where the working tool is
    "G6": "Table in this tab (G6 and G9 alerts)", "G9": "Table in this tab (G6 and G9 alerts)", "G11": "Step-by-step tool in this tab",
    "T4": "Tax and invoicing tab", "T6": "Tax and invoicing tab", "T8": "Tax and invoicing tab (EPCG calculator)", "P2": "CEPA Passport tab",
    "B2": "Business hub tab (closed-activity checker)", "B8": "Business hub tab (valuation alerts)", "B13": "Directory in this tab", "B15": "Tag checker in this tab",
    "B16": "Guide in this tab", "B17": "Guide in this tab", "B6": "Circular 43/2026 summary in this tab",
}


def library_table() -> pd.DataFrame:
    rv = DATA["guide_reviews"]
    status = {} if rv is None or len(rv) == 0 else dict(zip(rv["ref"], rv["review_status"]))
    rows = []
    for grp, items in LIB_GROUPS:
        for ref, title in items:
            rows.append({"Ref": ref, "Guide": title, "Topic": grp, "Review status": status.get(ref, "Summary and official links"), "Working tool": LIB_TOOLS.get(ref, "Guide only")})
    for ref, title, where in (("G7", "Invoice scan for savings", "Tool in this tab"), ("G8", "Missed savings finder", "Tool in this tab"),
                              ("G12", "Opportunity finder", "Tool in this tab")):
        rows.append({"Ref": ref, "Guide": title, "Topic": "Tools", "Review status": "Tool (no external source)", "Working tool": where})
    return pd.DataFrame(rows)


@_fragment
def render_library() -> None:
    st.markdown("### CEPA Library")
    st.markdown('<div class="note info">All the official guides, with their sources, and the extra tools in one place. Each guide shows what the official sources say, what it covers, what was read and when. Pick the topic below.</div>', unsafe_allow_html=True)
    st.dataframe(library_table(), width="stretch", hide_index=True)
    names = [g for g, _ in LIB_GROUPS] + ["Tools"]
    tabs = st.tabs(names)
    for tab, (grp, items) in zip(tabs, list(LIB_GROUPS) + [("Tools", ())]):
        with tab:
            if grp == "Tools":
                render_goods_tools()
                st.divider()
                _hub("render_g11", DIRECTION)
                st.divider()
                with st.expander("CBIC Circular 43/2026-Customs: what it means for CEPA claims (read 15 Dec 2026)"):
                    for pt in compliance.CIRCULAR_43:
                        st.write("- " + pt)
                    st.caption(compliance.CIRCULAR_43_NOTE + " Official PDF: [CBIC](" + compliance.SRC["circ43pdf"][1] + "). Public notice: [Mundra Customs](" + compliance.SRC["circ43mundra"][1] + ").")
                continue
            if grp == "Geographical indications":
                _hub("render_gi", DIRECTION)
                st.divider()
            gcols = st.columns(2)
            for i, (ref, title) in enumerate(items):
                with gcols[i % 2]:
                    guide_card(ref, title)


with T_LIB, _safe_block():
    render_library()


# ----------------------------------------------------------------------------- help tab
@_fragment
def _frag_t_help() -> None:
    global _, _gl, _lc, a, c, cols_show, d_, data_srcs, feat, fpick, frow, guide_pdf, inv, k, lb1, lb2, lb3, lc1, lc2, lc3, leg, lg1, lg2, links, mc, n_links, opts, r, r1, r2, r3, reg, regv, tgt, ty, v, x
    st.markdown("#### Legend: what the letters and labels mean")
    lg1, lg2 = st.tabs(["India to Oman (category letters)", "Oman to India (Annex 2A modalities)"])
    with lg1:
        _lc = extras.legend_counts(DATA["exports"], DATA["imports"]).astype(str); st.table(_lc.set_index(_lc.columns[0]))
        st.caption("Source: Oman Customs Tariff 2026, IND column, and Annex 2B of the CEPA. The count is the number of the 100 lines in this tool's sample under each letter.")
    with lg2:
        mc = extras.modality_counts(DATA["imports"])
        leg = pd.DataFrame(extras.INDIA_MODALITY_LEGEND, columns=["Abbreviation", "Meaning", "What it means for you"])
        leg["Lines in the sample"] = [mc.get(a, "") for a in leg["Abbreviation"]]
        st.table(leg.astype(str).set_index("Abbreviation"))
        st.caption("Source: legend printed in Annex 2A of the CEPA (Schedule of Specific Tariff Commitments of India); the sample shows India's first-year rates from Notification 20/2026-Customs.")
    lc1, lc2, lc3 = st.columns(3)
    with lc1:
        st.markdown("**Result badges**")
        st.table(pd.DataFrame(extras.BADGE_LEGEND, columns=["Badge", "Meaning", "Where"]).set_index("Badge"))
    with lc2:
        st.markdown("**Origin criteria**")
        st.table(pd.DataFrame(extras.ORIGIN_LEGEND, columns=["Code", "Meaning"]).set_index("Code"))
    with lc3:
        st.markdown("**Feature status**")
        st.table(pd.DataFrame(extras.STATUS_LEGEND, columns=["Status", "Meaning"]).set_index("Status"))
    lb1, lb2, lb3 = st.columns(3)
    with lb1:
        goto_button("Open the Product or service tab", "tab_goods", "lg_go1")
    with lb2:
        goto_button("Open the Check eligibility tab", "tab_elig", "lg_go2")
    with lb3:
        goto_button("Open the CEPA Passport tab", "tab_pass", "lg_go3")

    st.markdown("#### All 67 features and how to use them")
    feat = DATA["features"].copy()
    inv = {v: k for k, v in extras.TAB_OF.items() if v}
    feat["Where in the app"] = feat["tab"].map(lambda x: ("Product or service" if x in ("Goods", "Services") else x))
    cols_show = [c for c in ("ref", "feature", "Where in the app", "how_to_use", "prototype_status") if c in feat.columns]
    st.markdown("**Feature finder**: choose a feature to see how to use it, and open the tab where it lives.")
    opts = [f"{r['ref']}  {r['feature']}" for _, r in feat.iterrows()]
    fpick = st.selectbox("Feature", opts, key="feat_pick", label_visibility="collapsed")
    frow = feat.iloc[opts.index(fpick)]
    st.markdown(f'<div class="card"><h3>{html.escape(str(frow["ref"]))}  {html.escape(str(frow["feature"]))}</h3>'
                f'<p><b>Where:</b> {html.escape(str(frow["Where in the app"]))} &nbsp; <b>Status:</b> {html.escape(str(frow["prototype_status"]))}</p>'
                f'<p><b>How to use:</b> {html.escape(str(frow["how_to_use"]))}</p><p><b>Who uses it:</b> {html.escape(str(frow["who_uses_it"]))}</p></div>', unsafe_allow_html=True)
    tgt = extras.TAB_OF.get(str(frow["tab"]))
    if tgt:
        goto_button(f"Open the {t(L, tgt)} tab", tgt, "feat_go")
    else:
        st.caption("This feature is for staff and is not shown to visitors.")
    st.dataframe(feat[cols_show], width="stretch", hide_index=True)
    guide_pdf = Path(__file__).parent / "docs" / "CEPA_Finder_How_to_use.pdf"
    if guide_pdf.exists():
        st.download_button("Download the how-to guide (PDF, with screenshots)", guide_pdf.read_bytes(), file_name="CEPA_Finder_How_to_use.pdf", mime="application/pdf", key="howto_dl")

    st.markdown("#### Technical terms explained")
    st.table(pd.DataFrame(extras.GLOSSARY, columns=["Term", "Plain meaning"]).set_index("Term"))

    st.markdown("#### Sources register")
    data_srcs = sorted({str(x) for k in ("imports", "exports", "services", "services_in") for x in DATA[k].get("source", pd.Series(dtype=str)).dropna().unique()})
    reg = extras.build_sources_register(DATA["guides"], DATA["guide_reviews"], LINKS, extras.extra_sources(), data_srcs)
    n_links = int((reg["Link"] != "").sum())
    r1, r2, r3 = st.columns(3)
    r1.markdown(kpi("Entries in the register", str(len(reg)), "Counted by the program from the data, guides and links", "navy"), unsafe_allow_html=True)
    r2.markdown(kpi("With a web link", str(n_links), "Official or trusted pages"), unsafe_allow_html=True)
    r3.markdown(kpi("Marked official", str(int((reg["Type"] == "Official").sum())), "Government or international body", "gold"), unsafe_allow_html=True)
    st.markdown('<div class="note info">This register lists the sources the app actually uses. During research many more pages were read and some were rejected as unreliable; those are not counted here. '
                'The numbers above are produced by the program each time the app starts, not typed by hand.</div>', unsafe_allow_html=True)
    ty = st.multiselect("Show types", sorted(reg["Type"].unique()), key="reg_type")
    regv = reg[reg["Type"].isin(ty)] if ty else reg
    st.dataframe(regv, width="stretch", hide_index=True, column_config={"Link": st.column_config.LinkColumn("Link")})
    st.download_button("Download the register (CSV)", reg.to_csv(index=False), file_name="cepa_finder_sources.csv", mime="text/csv", key="reg_dl")

    st.markdown("#### Limits and guardrails")
    st.markdown("**What the tool will and will not do**")
    st.dataframe(pd.DataFrame(extras.GUARDRAILS, columns=["Guardrail", "How it works"]), width="stretch", hide_index=True)
    st.markdown("**Important notices**")
    for d_ in extras.DISCLAIMERS:
        st.write("- " + d_)
    st.write("Scope: top 100 goods items each way (all 100 export lines were read in full against the Oman tariff), the sectors in Oman's schedule (Annex 8B) and India's schedule (Annex 8A). "
             "Base duty for India imports and several tax rates are entered by you. " + core.DISCLAIMER)
    with st.expander("How do I use this tool?"):
        st.write("Pick a direction, pick a product from the list or browse the top 100, then read the duty, run the origin check, prepare the documents and see the tax. Every tab follows your pick. Ask "+noor.name(L)+", the assistant at the bottom right, if you are unsure where to go.")
    with st.expander("What does 'Outside prototype sample' mean?"):
        st.write("The prototype covers the top 100 goods items each way. Other products show no rate.")
    with st.expander("Hindi and Arabic wording: official terms used and how to report a fix"):
        st.write("Hindi and Arabic text in this tool is a draft translation until a native speaker confirms it. The terms below were taken from Indian and Omani government pages so that the same concept is worded the same way everywhere. Use the report form below for any wording fix.")
        _gl = pd.DataFrame([{"Concept": r["concept"], "Hindi": r["hi"] or "not found on an official page", "Arabic": r["ar"] or "not found on an official page"} for r in glossary_data.GLOSSARY])
        st.table(_gl.set_index("Concept"))
        for r in glossary_data.GLOSSARY:
            links = []
            if r["hi_url"]:
                links.append(f"[Hindi: {r['hi_src']}]({r['hi_url']})")
            if r["ar_url"]:
                links.append(f"[Arabic: {r['ar_src']}]({r['ar_url']})")
            st.caption(f"{r['concept']}: " + " | ".join(links) + (f". {r['note']}" if r["note"] else ""))
    report_form("help")


with T_HELP, _safe_block():
    _frag_t_help()


# ----------------------------------------------------------------------------- admin tab
if ADMIN_OK:
  with T_ADMIN:
      st.markdown("#### Data health (staff only)")
      st.dataframe(pd.DataFrame(core.validate_dataset(DATA), columns=["Check", "OK", "Detail"]), width="stretch", hide_index=True)
      st.markdown("#### C9  Rate update by Excel or CSV upload")
      kind = st.selectbox("Dataset", ["imports", "exports"], key="up_kind")
      up = st.file_uploader("Upload .xlsx or .csv", type=["xlsx", "csv"], key="up_file")
      if up is not None:
          try:
              df_up = pd.read_excel(up, dtype={"hs6": str}) if up.name.endswith("xlsx") else pd.read_csv(up, dtype={"hs6": str})
              errs = core.validate_upload(df_up, kind)
              if errs:
                  st.error("Not accepted:\n- " + "\n- ".join(errs))
              else:
                  st.success(f"{len(df_up)} rows passed the checks. Staged for review (not applied automatically).")
                  st.dataframe(df_up.head(20), width="stretch")
          except Exception as e:  # noqa: BLE001
              st.error(f"Could not read the file: {e}")


if not ADMIN_OK and _admin_secret() and "admin" in st.query_params:
    with st.expander("Staff sign-in"):
        _pw = st.text_input("Password", type="password", key="admin_pw")
        if _pw and hmac.compare_digest(_pw, _admin_secret()):
            st.session_state["admin_ok"] = True
            st.rerun()
        elif _pw:
            st.error("Wrong password.")


# --- the help assistant (chat box at the bottom right)
def _noor_say(role: str, text: str, qid: str | None = None) -> None:
    st.session_state.setdefault("noor_msgs", []).append(dict(role=role, text=text, qid=qid))


def _noor_answer(qid: str) -> None:
    row = noor.get(qid)
    if not row:
        return
    _noor_say("user", row[4][L][0])
    _noor_say("assistant", row[4][L][1], qid)
    count_event("assistant")


def _noor_ask() -> None:
    q = (st.session_state.get("noor_q") or "").strip()
    st.session_state["noor_q"] = ""
    if not q:
        return
    low = q.lower()
    if any(w in low for w in ("thank", "bye", "no thanks", "that is all", "that's all", "धन्यवाद", "शुक्रिया", "شكرا", "شكراً", "مع السلامة")):
        _noor_say("user", q)
        _noor_say("assistant", noor.UI[L]["close"])
        return
    sm = noor.smalltalk(q, L)
    if sm:  # a greeting or other basic conversation gets a friendly reply, with a few questions to start from
        _noor_say("user", q)
        _noor_say("assistant", sm)
        st.session_state["noor_alt"] = [qid for qid, _ in noor.question_list(L)[:3]]
        return
    ids = noor.match(q, L)
    if not ids and use_ai and key:
        ids = ai.pick_faq(q, noor.question_list(L)[:], key)
    if ids:
        _noor_say("user", q)
        row = noor.get(ids[0])
        _noor_say("assistant", row[4][L][1], ids[0])
        st.session_state["noor_alt"] = ids[1:]
    else:
        _noor_say("user", q)
        _noor_say("assistant", noor.UI[L]["nomatch"])
        st.session_state["noor_alt"] = [qid for qid, _ in noor.question_list(L)[:3]]


def _noor_reset() -> None:
    st.session_state["noor_msgs"] = []
    st.session_state["noor_topic"] = None
    st.session_state["noor_alt"] = []


def _noor_topic(tp: str | None) -> None:
    st.session_state["noor_topic"] = tp


@_guard
def render_noor() -> None:
    ui = noor.UI[L]
    if st.session_state.get("noor_lang") != L:  # new language: new greeting and the name for that language
        st.session_state["noor_lang"] = L
        st.session_state["noor_msgs"] = []
    if not st.session_state.get("noor_msgs"):
        st.session_state["noor_msgs"] = [dict(role="assistant", text=ui["hello"], qid=None)]
    with st.container(key="noorfab"):
        with st.popover(ui["open"], icon=":material/support_agent:"):
            st.markdown(f'<div class="noor-head"><div class="noor-av">{html.escape(noor.name(L)[:1])}</div><div><b>{html.escape(ui["title"])}</b><br><span>CEPA Finder</span></div></div>', unsafe_allow_html=True)
            box = st.container(height=240, border=False)
            with box:
                for m in st.session_state["noor_msgs"][-12:]:
                    with st.chat_message(m["role"], avatar=":material/support_agent:" if m["role"] == "assistant" else ":material/person:"):
                        st.write(m["text"])
                        if m["role"] == "assistant" and m.get("qid"):
                            row = noor.get(m["qid"])
                            if row and row[2]:
                                st.button(f"{ui['go']}: {t(L, row[2])}", key=f"nz_go_{m['qid']}_{id(m)}", on_click=goto, args=(row[2],), type="primary")
                            st.caption(ui["more"])
            with st.form("noor_form", clear_on_submit=False, border=False):
                st.text_input(ui["type_ph"], key="noor_q", label_visibility="collapsed", placeholder=ui["type_ph"])
                st.form_submit_button(ui["send"], on_click=_noor_ask)
            alts = st.session_state.get("noor_alt") or []
            if alts:
                for qid_ in alts:
                    st.button(noor.get(qid_)[4][L][0], key=f"nz_alt_{qid_}", on_click=_noor_answer, args=(qid_,), width="stretch")
            tp = st.session_state.get("noor_topic")
            tcols = st.columns(3)
            for n_, (tid, labels) in enumerate(noor.TOPICS.items()):
                tcols[n_ % 3].button(labels[L], key=f"nz_tp_{tid}", on_click=_noor_topic, args=(tid,), type="primary" if tp == tid else "secondary", width="stretch")
            if tp:
                st.caption(ui["popular"])
                for qid_, qtxt in noor.question_list(L, tp):
                    st.button(qtxt, key=f"nz_q_{qid_}", on_click=_noor_answer, args=(qid_,), width="stretch")
            c1, c2 = st.columns(2)
            c1.button(ui["clear"], key="nz_clear", on_click=_noor_reset, width="stretch")
            c2.button("OK, " + {"en": "that is all", "hi": "बस इतना ही", "ar": "هذا كل شيء"}[L], key="nz_done", on_click=_noor_say, args=("assistant", ui["close"]), width="stretch")

render_noor()
st.markdown(f'<div class="disc">{t(L, "disclaimer")} · {t(L, "as_of")} {core.AS_OF}</div>', unsafe_allow_html=True)
