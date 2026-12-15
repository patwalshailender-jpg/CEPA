"""Look and feel layer for CEPA Finder (v2). Pure presentation: no data, no logic.

It is applied after the base CSS in app.py, so removing the single `st.markdown(theme.CSS_V2 ...)` line returns
the app to the earlier look. Flags are drawn as inline SVG (no emoji, no external images).
"""
from __future__ import annotations

import math


def _chakra(cx: float, cy: float, r: float) -> str:
    spokes = "".join(
        f'<line x1="{cx:.2f}" y1="{cy:.2f}" x2="{cx + r * math.cos(math.radians(i * 15)):.2f}" y2="{cy + r * math.sin(math.radians(i * 15)):.2f}" stroke="#000080" stroke-width=".45"/>'
        for i in range(24))
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#000080" stroke-width=".7"/>{spokes}<circle cx="{cx}" cy="{cy}" r="1" fill="#000080"/>'


def flag_india(h: int = 20) -> str:
    w = round(h * 1.5)
    return (f'<svg class="flag" width="{w}" height="{h}" viewBox="0 0 30 20" role="img" aria-label="Flag of India">'
            '<rect width="30" height="20" fill="#fff"/><rect width="30" height="6.67" fill="#FF9933"/><rect y="13.33" width="30" height="6.67" fill="#138808"/>'
            + _chakra(15, 10, 2.9) + '<rect width="30" height="20" fill="none" stroke="rgba(15,23,42,.18)" stroke-width=".6"/></svg>')


def flag_oman(h: int = 20) -> str:
    w = h * 2
    # white / red / green bands, red hoist band with a simplified white emblem (crossed swords and dagger)
    emblem = ('<g stroke="#fff" stroke-width=".9" stroke-linecap="round" fill="none"><path d="M4 3.2 12 11M12 3.2 4 11"/></g>'
              '<path d="M8 4.6c1.6 0 2.4 1.4 2 3.2-.3 1.2-1.1 2-2 2.6-.9-.6-1.7-1.4-2-2.6-.4-1.8.4-3.2 2-3.2z" fill="#fff"/><circle cx="8" cy="7.2" r=".7" fill="#C8102E"/>')
    return (f'<svg class="flag" width="{w}" height="{h}" viewBox="0 0 40 20" role="img" aria-label="Flag of Oman">'
            '<rect width="40" height="20" fill="#fff"/><rect y="6.67" width="40" height="6.67" fill="#DB161B"/><rect y="13.33" width="40" height="6.67" fill="#008000"/>'
            '<rect width="10" height="20" fill="#DB161B"/>' + emblem +
            '<rect width="40" height="20" fill="none" stroke="rgba(15,23,42,.18)" stroke-width=".6"/></svg>')


def flags_pair(direction: str, h: int = 20) -> str:
    """Two flags in the order of travel: India to Oman or Oman to India."""
    a, b = (flag_india(h), flag_oman(h)) if direction.startswith("India") else (flag_oman(h), flag_india(h))
    arrow = ('<svg class="flag-arrow" width="18" height="14" viewBox="0 0 18 14" aria-hidden="true"><path d="M1 7h14M10 2l5 5-5 5" fill="none" stroke="#0E7C86" stroke-width="1.8" '
             'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    return f'<span class="flags">{a}{arrow}{b}</span>'


def _ico(path: str, color: str = "currentColor") -> str:
    return f'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{path}</svg>'


ICONS = {
    "shield": _ico('<path d="M12 3l8 3v6c0 5-3.4 8-8 9-4.6-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>'),
    "route": _ico('<path d="M4 8h14M14 4l4 4-4 4"/><path d="M20 16H6M10 12l-4 4 4 4"/>'),
    "globe": _ico('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18"/>'),
    "doc": _ico('<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>'),
}


TAGLINE = {
    "en": "Two nations. One agreement. Every answer in one place.",
    "hi": "दो राष्ट्र। एक समझौता। हर उत्तर एक ही स्थान पर।",
    "ar": "دولتان. اتفاقية واحدة. كل الإجابات في مكان واحد.",
}
COUNTRY = {"en": ("INDIA", "OMAN"), "hi": ("भारत", "ओमान"), "ar": ("الهند", "عُمان")}


def country_title(lang: str, big: bool = True) -> str:
    """India in the tricolour, Oman in the colours of its flag, both set big and bold."""
    a, b = COUNTRY.get(lang, COUNTRY["en"])
    cls = ("ctitle big" if big else "ctitle") + ("" if lang == "en" else " nl") + (" rtl" if lang == "ar" else "")
    return (f'<div class="{cls}"><span class="nm in">{a}</span><svg class="swap" width="44" height="30" viewBox="0 0 44 30" aria-hidden="true">'
            '<path d="M4 10h32M29 3l7 7-7 7" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
            '<path d="M40 20H8M15 13l-7 7 7 7" fill="none" stroke="#C9A227" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
            f'<span class="nm om">{b}</span></div>')


WAVES = ('<svg class="waves" viewBox="0 0 1200 120" preserveAspectRatio="none" aria-hidden="true"><path d="M0 70c120-40 240-40 360 0s240 40 360 0 240-40 480 10v40H0z" fill="rgba(255,255,255,.07)"/>'
         '<path d="M0 90c150-36 300-36 450 0s300 36 450 0 200-20 300-6v36H0z" fill="rgba(201,162,39,.10)"/></svg>')
ROUTE = ('<svg class="route" viewBox="0 0 320 120" aria-hidden="true"><path d="M20 92C90 8 230 8 300 72" fill="none" stroke="rgba(255,255,255,.55)" stroke-width="2" stroke-dasharray="2 7" stroke-linecap="round"/>'
         '<circle cx="20" cy="92" r="6" fill="#FF9933" stroke="#fff" stroke-width="2"/><circle cx="300" cy="72" r="6" fill="#DB161B" stroke="#fff" stroke-width="2"/>'
         '<path d="M160 22l9 4-9 4-3-4z" fill="#C9A227"/></svg>')

# tab icons (stroke icons drawn as CSS masks, so they take the tab text colour)
_TAB_PATHS = [
    '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',                                   # overview: home
    '<path d="M3 7l9-4 9 4v10l-9 4-9-4z"/><path d="M3 7l9 4 9-4M12 11v10"/>',                                 # goods: box
    '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',                                                         # compare: bars
    '<path d="M12 3l8 3v6c0 5-3.4 8-8 9-4.6-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',                       # eligibility: shield
    '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/>',                      # passport: document
    '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',                                     # tax: receipt
    '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M3 13h18"/>',  # hub: briefcase
    '<path d="M4 5a2 2 0 0 1 2-2h12v16H6a2 2 0 0 0-2 2z"/><path d="M8 7h6M8 11h6"/>',                          # library: book
    '<circle cx="12" cy="12" r="9"/><path d="M12 8v.5M12 11v5"/>',                                           # help: info
]


def _mask(path: str) -> str:
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + path + '</svg>')
    from urllib.parse import quote
    return "url(\"data:image/svg+xml;utf8," + quote(svg) + "\")"


def tab_icon_css() -> str:
    rules = []
    for i, path in enumerate(_TAB_PATHS, start=1):
        rules.append(f'[class*="st-key-main_tabs"] [data-testid="stTab"]:nth-child({i})::before {{ -webkit-mask-image:{_mask(path)}; mask-image:{_mask(path)}; }}')
    return "\n".join(rules)


CSS_V2 = """
<style>
:root { --pb:#EAF4FB; --pb2:#DCEBF7; --pbline:#CFE0EE; --pbink:#0B2A4A; }
/* light powder-blue page with a faint dotted texture */
.stApp { background:
    radial-gradient(1000px 480px at 94% -6%, rgba(14,124,134,.10), transparent 62%),
    radial-gradient(900px 460px at -6% 2%, rgba(120,170,215,.16), transparent 62%),
    radial-gradient(rgba(18,50,92,.055) 1px, transparent 1.2px) 0 0/22px 22px,
    linear-gradient(180deg,#F3F9FE 0%,#EAF4FB 50%,#E3EFF8 100%) !important; background-attachment:fixed !important; }
/* boxes: crisp white, blue-grey border, teal accent on top */
.card, .guide, .kpi, .panel, .selbar, .summary, .step, .bchip, div[data-testid="stMetric"], [data-testid="stExpander"], [data-testid="stPlotlyChart"] { border-color:var(--pbline) !important; }
.card { border-radius:18px; border-top:3px solid #0E7C86 !important; box-shadow:0 6px 20px rgba(18,50,92,.07); }
.card:hover { box-shadow:0 12px 30px rgba(18,50,92,.12); transform:translateY(-1px); transition:all .18s ease; }
.guide { border-radius:16px; border-left:4px solid #0E7C86 !important; box-shadow:0 4px 14px rgba(18,50,92,.06); }
.guide:hover { box-shadow:0 10px 24px rgba(18,50,92,.11); transition:box-shadow .18s ease; }
.kpi { border-radius:16px; box-shadow:0 4px 14px rgba(18,50,92,.06); }
.summary { background:linear-gradient(180deg,#F1F8FC,#fff); border-color:#C9E0EF !important; }
.selbar { border-radius:16px; box-shadow:0 6px 18px rgba(18,50,92,.08); }
.st-key-cmdbar { background:rgba(255,255,255,.95); border:1px solid var(--pbline); box-shadow:0 10px 28px rgba(18,50,92,.09); }
[data-testid="stExpander"] summary { background:linear-gradient(180deg,#F7FBFE,#EEF6FC); border-radius:13px; }
[data-testid="stExpander"] summary:hover { background:#E6F1FA; }
[data-testid="stDataFrame"] { border-color:var(--pbline); box-shadow:0 3px 10px rgba(18,50,92,.05); }
/* tabs */
.stTabs [role="tablist"] { background:rgba(255,255,255,.96); border-color:var(--pbline); box-shadow:0 8px 22px rgba(18,50,92,.08); }
.stTabs [data-testid="stTab"]:hover { background:#E3F0FA; }
.stTabs [data-testid="stTab"][aria-selected="true"] { background:linear-gradient(120deg,#0B1F3A,#12325C 60%,#0E6E7E); }
/* hero: keeps the navy identity, adds a fine grid and a flag plate */
.hero { background:linear-gradient(120deg,#0B1F3A 0%,#12325C 50%,#0E7C86 100%); border:1px solid rgba(255,255,255,.12); }
.hero .grid-tex { position:absolute; inset:0; background:
    linear-gradient(rgba(255,255,255,.05) 1px, transparent 1px) 0 0/34px 34px, linear-gradient(90deg, rgba(255,255,255,.05) 1px, transparent 1px) 0 0/34px 34px;
    mask-image:linear-gradient(90deg,transparent 30%,#000 100%); -webkit-mask-image:linear-gradient(90deg,transparent 30%,#000 100%); pointer-events:none; }
.hero .flagplate { position:absolute; right:26px; top:22px; z-index:2; display:flex; align-items:center; gap:10px; background:rgba(255,255,255,.95); border:1px solid rgba(201,162,39,.7);
    border-radius:14px; padding:9px 14px; box-shadow:0 8px 22px rgba(0,0,0,.22); }
.hero .flagplate .lbl { color:#0B1F3A; font-weight:800; font-size:.74rem; letter-spacing:.06em; text-transform:uppercase; line-height:1.15; }
.hero .flagplate .lbl small { display:block; color:#64748B; font-weight:600; letter-spacing:.03em; text-transform:none; font-size:.72rem; }
.flags { display:inline-flex; align-items:center; gap:7px; vertical-align:middle; }
.flag { border-radius:3px; box-shadow:0 1px 4px rgba(15,23,42,.28); display:block; }
.chip { display:inline-flex; align-items:center; gap:7px; }
.chip svg { opacity:.92; }
.selbar .flags { margin-right:2px; }
.brandbar .name { color:#0B2A4A; }
/* buttons and inputs */
.stButton>button { border:1px solid #BFD5E6; background:#fff; transition:all .15s ease; }
.stButton>button:hover { border-color:#0E7C86; color:#0E7C86; box-shadow:0 4px 12px rgba(14,124,134,.18); transform:translateY(-1px); }
.stButton>button[kind="primary"] { background:linear-gradient(120deg,#0E7C86,#0B6C80); border-color:#0E7C86; color:#fff; }
.stButton>button[kind="primary"]:hover { color:#fff; box-shadow:0 6px 16px rgba(14,124,134,.35); }
div[data-baseweb="select"]>div, .stTextInput input, .stNumberInput input, .stTextArea textarea { background:#fff !important; border-color:#BFD5E6 !important; }
.st-key-noorfab button { background:linear-gradient(120deg,#0B1F3A,#12325C 60%,#0E6E7E); }
.disc { color:#5B7189; }
/* country title: India in the tricolour, Oman in the colours of its flag (horizontal bands, as on the flags) */
.ctitle { display:flex; align-items:center; gap:18px; flex-wrap:wrap; position:relative; z-index:1; margin:2px 0 6px 0; }
.ctitle .nm { font-weight:900; letter-spacing:.02em; line-height:1.02; font-size:2.6rem; -webkit-text-stroke:0; filter:drop-shadow(1.5px 0 0 #05172E) drop-shadow(-1.5px 0 0 #05172E) drop-shadow(0 1.5px 0 #05172E) drop-shadow(0 -1.5px 0 #05172E) drop-shadow(0 0 2px rgba(255,255,255,.7)) drop-shadow(0 4px 8px rgba(0,0,0,.45)); letter-spacing:.035em; }
.ctitle.big .nm { font-size:4.2rem; }
.ctitle .nm.in { background:linear-gradient(180deg,#FFB562 0%,#FF8F1F 31%,#FFFFFF 36%,#EAF0F8 63%,#27B04B 67%,#0C7A22 100%); -webkit-background-clip:text; background-clip:text; color:transparent; }
.ctitle .nm.om { background:linear-gradient(180deg,#FFFFFF 0%,#E8EEF7 31%,#FF3B45 36%,#C0111B 63%,#25AE55 67%,#087A35 100%); -webkit-background-clip:text; background-clip:text; color:transparent; }
.ctitle.nl .nm { -webkit-text-stroke:0; line-height:1.3; filter:drop-shadow(0 0 1.2px #05172E) drop-shadow(0 0 1.6px rgba(255,255,255,.7)) drop-shadow(0 4px 6px rgba(0,0,0,.4)); }
.ctitle.nl .nm.in { background:linear-gradient(90deg,#FFB562 0%,#FF8F1F 31%,#FFFFFF 36%,#EAF0F8 63%,#27B04B 67%,#0C7A22 100%); -webkit-background-clip:text; background-clip:text; }
.ctitle.nl.rtl .nm.in { background:linear-gradient(270deg,#FFB562 0%,#FF8F1F 31%,#FFFFFF 36%,#EAF0F8 63%,#27B04B 67%,#0C7A22 100%); -webkit-background-clip:text; background-clip:text; }
.ctitle.nl .nm.om { background:linear-gradient(90deg,#FF3B45 0%,#C0111B 31%,#FFFFFF 36%,#E8EEF7 63%,#25AE55 67%,#087A35 100%); -webkit-background-clip:text; background-clip:text; }
.ctitle.nl.rtl .nm.om { background:linear-gradient(270deg,#FF3B45 0%,#C0111B 31%,#FFFFFF 36%,#E8EEF7 63%,#25AE55 67%,#087A35 100%); -webkit-background-clip:text; background-clip:text; }
.ctitle .swap { flex:none; filter:drop-shadow(0 2px 4px rgba(0,0,0,.3)); }
.hero h1.app { position:relative; z-index:1; font-size:1.05rem !important; letter-spacing:.16em; text-transform:uppercase; color:#E8D48A !important; margin:0 0 2px 0 !important; font-weight:800; }
.hero .eyebrow { position:relative; z-index:1; display:inline-flex; align-items:center; gap:10px; font-weight:800; letter-spacing:.14em; text-transform:uppercase; font-size:.82rem; color:#E8D48A; margin-bottom:2px; }
.hero .eyebrow:before { content:""; width:28px; height:2px; background:#C9A227; border-radius:2px; }
.hero .tag { position:relative; z-index:1; font-size:1.35rem; font-weight:700; letter-spacing:-.01em; margin:4px 0 4px 0; color:#fff; }
.hero .tag em { font-style:normal; color:#F3D67A; }
.hero .waves { position:absolute; left:0; right:0; bottom:0; width:100%; height:70px; z-index:0; pointer-events:none; }
.hero .route { position:absolute; right:30px; bottom:74px; width:260px; opacity:.9; z-index:1; pointer-events:none; }
.hero { padding:26px 34px 30px 34px; }
/* brand bar: coloured country names */
.brandbar .name { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.brandbar .ctitle { margin:0; gap:9px; flex-wrap:nowrap; background:linear-gradient(120deg,#0B1F3A,#12325C 70%,#0E6E7E); padding:3px 14px 4px 14px; border-radius:12px; border:1.5px solid #C9A227; box-shadow:0 4px 12px rgba(11,31,58,.28); }
.brandbar .ctitle .nm { font-size:1.45rem; letter-spacing:.05em; -webkit-text-stroke:0; filter:drop-shadow(0 0 1.2px rgba(255,255,255,.65)) drop-shadow(0 2px 3px rgba(0,0,0,.45)); }
.brandbar .ctitle .swap { width:22px; height:15px; filter:none; }
.brandbar .ctitle.nl .nm { font-size:1.35rem; line-height:1.25; filter:drop-shadow(0 0 1.2px rgba(255,255,255,.65)) drop-shadow(0 2px 3px rgba(0,0,0,.45)); }
/* section headings get a short accent bar */
h2, h3 { position:relative; }
.stMarkdown h3:before, .stMarkdown h2:before { content:""; display:inline-block; width:5px; height:1em; margin-right:9px; border-radius:3px; vertical-align:-.12em; background:linear-gradient(180deg,#0E7C86,#C9A227); }
/* tab icons */
[class*="st-key-main_tabs"] [data-testid="stTab"]::before { content:""; display:inline-block; width:16px; height:16px; margin-right:6px; vertical-align:-3px; background:currentColor; -webkit-mask-repeat:no-repeat; mask-repeat:no-repeat; -webkit-mask-size:contain; mask-size:contain; }
[class*="st-key-main_tabs"] [data-testid="stTab"] { display:inline-flex; align-items:center; padding:10px 9px !important; }
[class*="st-key-main_tabs"] [data-testid="stTab"] p { font-size:.88rem; }
[class*="st-key-main_tabs"] [data-testid="stTab"][aria-selected="true"]::before { background:#fff; }
/* kpi and step polish */
.kpi { background:linear-gradient(180deg,#fff,#F5FAFE); position:relative; overflow:hidden; }
.kpi:after { content:""; position:absolute; right:-18px; top:-18px; width:70px; height:70px; border-radius:50%; background:radial-gradient(circle,rgba(14,124,134,.14),transparent 70%); }
.kpi .v { color:#0B2A4A; }
.step { background:linear-gradient(180deg,#fff,#F3F9FD); }
.step.on { background:linear-gradient(180deg,#fff,#E6F4F5); }
.disc { border-top:1px solid var(--pbline); padding-top:14px; }
@media (max-width: 900px) { .hero .route { display:none; } .ctitle.big .nm { font-size:2.9rem; } }
@media (max-width: 700px) { .hero .flagplate { position:relative; right:auto; top:auto; margin-bottom:12px; display:inline-flex; } }
/* round 5 polish: touch targets, hover lift, focus rings, tidy phone layout */
html { scroll-behavior:smooth; }
.kpi, .guide, .fx-tile, .fx-box { transition:transform .18s ease, box-shadow .18s ease; }
.kpi:hover, .guide:hover, .fx-tile:hover { transform:translateY(-2px); box-shadow:0 10px 24px rgba(18,50,92,.12); }
.kpi .v, .fx-tile .v, [data-testid="stDataFrame"], table { font-variant-numeric:tabular-nums; }
.stButton > button, .stDownloadButton > button, [data-testid="stLinkButton"] a { border-radius:12px !important; transition:transform .15s ease, box-shadow .15s ease, background .15s ease; }
.stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stLinkButton"] a:hover { transform:translateY(-1px); box-shadow:0 6px 16px rgba(14,124,134,.18); border-color:#0E7C86 !important; }
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] { background:linear-gradient(120deg,#0E7C86,#0B5E6B) !important; border:none !important; color:#fff !important; }
button:focus-visible, [role="tab"]:focus-visible, a:focus-visible, input:focus-visible { outline:3px solid rgba(201,162,39,.65) !important; outline-offset:2px; }
[data-baseweb="select"] > div, [data-baseweb="input"] > div, textarea { border-radius:12px !important; }
.note { box-shadow:0 2px 8px rgba(11,31,58,.04); }
::-webkit-scrollbar { height:6px; width:8px; } ::-webkit-scrollbar-thumb { background:#B9CBD9; border-radius:6px; }
@media (max-width: 700px) {
  .stTabs [role="tablist"] { flex-wrap:nowrap !important; overflow-x:auto; scrollbar-width:none; -webkit-overflow-scrolling:touch; scroll-snap-type:x proximity; }
  .stTabs [role="tablist"]::-webkit-scrollbar { display:none; }
  .stTabs [data-testid="stTab"] { flex:0 0 auto; scroll-snap-align:start; white-space:nowrap; min-height:44px; }
  .stepper { flex-wrap:nowrap; gap:4px; overflow-x:auto; }
  .step { min-width:0; flex:1 1 0; padding:8px 6px; gap:5px; font-size:.78rem; justify-content:center; }
  .step .n { width:20px; height:20px; font-size:.7rem; flex:0 0 auto; }
  .kpi:hover, .guide:hover, .fx-tile:hover { transform:none; }
  .block-container { padding-left:.8rem !important; padding-right:.8rem !important; }
}
/* round 6 polish: shorter hero so the tabs show sooner, calmer chat, clearer card edges */
.block-container { padding-top:1.1rem !important; }
.hero { padding:20px 30px 22px 30px; }
.hero .tag { font-size:1.22rem; }
.hero .waves { height:44px; }
.hero .route { bottom:46px; width:230px; }
.hero .chips { margin-top:10px; }
[data-testid="stChatMessage"] { border-radius:14px; padding:.55rem .8rem; background:#F4F9FC; border:1px solid var(--pbline); margin-bottom:.45rem; }
[data-testid="stChatMessage"]:has([data-testid*="user" i]) { background:#E8F4F5; border-color:#CBE5E8; }
[data-testid="stChatMessage"] p { line-height:1.5; font-size:.95rem; }
.st-key-noorfab button { box-shadow:0 8px 22px rgba(11,31,58,.28); }
.st-key-noorfab button:hover { box-shadow:0 12px 28px rgba(11,31,58,.34); }
.noor-head { padding-bottom:10px; }
[data-testid="stExpander"] { border-radius:14px; border-color:var(--pbline); }
.stTabs [role="tablist"] { padding:6px; }
.stTabs [data-testid="stTab"] { border-radius:12px; font-weight:600; }
h4 { letter-spacing:-.01em; }
@media (prefers-reduced-motion: reduce) { * { animation:none !important; transition:none !important; scroll-behavior:auto !important; } }
</style>
"""
CSS_V2 = CSS_V2.replace("</style>", tab_icon_css() + "\n</style>")
