"""CEPA Finder: India-Oman CEPA simplifier (hackathon prototype).

Run:  streamlit run app.py
Optional AI:  set GEMINI_API_KEY in the environment or in .streamlit/secrets.toml
"""
from __future__ import annotations

import csv
import datetime as dt
import html
import io
import os
import urllib.parse
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ai
import core
from i18n import LANGS, t

st.set_page_config(page_title="CEPA Finder", layout="wide", initial_sidebar_state="collapsed")

# ----------------------------------------------------------------------------- design system
PALETTE = dict(ink="#10201E", muted="#5B6B68", bg="#F4F7F6", surface="#FFFFFF", line="#DCE5E3",
               primary="#0E5C57", primary2="#14857D", accent="#E09F3E", danger="#B3261E", ok="#1B7F4B", warn="#B7791F")

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Arabic:wght@400;600;700&family=Noto+Sans+Devanagari:wght@400;600;700&display=swap');
:root {{ --ink:{PALETTE['ink']}; --muted:{PALETTE['muted']}; --bg:{PALETTE['bg']}; --surface:{PALETTE['surface']};
        --line:{PALETTE['line']}; --primary:{PALETTE['primary']}; --primary2:{PALETTE['primary2']}; --accent:{PALETTE['accent']};
        --danger:{PALETTE['danger']}; --ok:{PALETTE['ok']}; --warn:{PALETTE['warn']}; }}
html, body, [class*="css"], .stApp {{ font-family:'Inter','Noto Sans Arabic','Noto Sans Devanagari',system-ui,sans-serif; color:var(--ink); }}
.stApp {{ background:var(--bg); }}
#MainMenu, footer, header[data-testid="stHeader"] {{ visibility:hidden; height:0; }}
.block-container {{ padding-top:1.2rem; padding-bottom:3rem; max-width:1180px; }}
.hero {{ background:linear-gradient(135deg,#0B3F3C 0%,#0E5C57 55%,#14857D 100%); color:#fff; border-radius:22px; padding:28px 32px;
        position:relative; overflow:hidden; box-shadow:0 14px 34px rgba(14,92,87,.22); margin-bottom:18px; }}
.hero:before {{ content:""; position:absolute; right:-60px; top:-60px; width:260px; height:260px; border-radius:50%;
        background:radial-gradient(circle at 30% 30%, rgba(224,159,62,.55), rgba(224,159,62,0) 70%); }}
.hero h1 {{ font-size:2.1rem; margin:0 0 4px 0; letter-spacing:-.02em; font-weight:700; color:#fff; }}
.hero p {{ margin:0; font-size:1.02rem; opacity:.92; max-width:760px; }}
.chips {{ margin-top:14px; display:flex; flex-wrap:wrap; gap:8px; }}
.chip {{ background:rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.28); padding:5px 12px; border-radius:999px; font-size:.82rem; }}
.card {{ background:var(--surface); border:1px solid var(--line); border-radius:18px; padding:20px 22px; box-shadow:0 2px 10px rgba(16,32,30,.05); margin-bottom:14px; }}
.card h3 {{ margin:0 0 4px 0; font-size:1.25rem; }}
.kpi {{ background:linear-gradient(180deg,#fff,#F7FAF9); border:1px solid var(--line); border-radius:16px; padding:14px 16px; height:100%; }}
.kpi .l {{ color:var(--muted); font-size:.78rem; text-transform:uppercase; letter-spacing:.06em; }}
.kpi .v {{ font-size:1.5rem; font-weight:700; margin-top:2px; }}
.kpi .s {{ color:var(--muted); font-size:.82rem; margin-top:2px; }}
.badge {{ display:inline-block; padding:3px 11px; border-radius:999px; font-size:.78rem; font-weight:600; color:#fff; margin-right:6px; }}
.b-A {{ background:var(--ok); }} .b-B {{ background:var(--primary2); }} .b-C {{ background:var(--warn); }}
.b-E {{ background:var(--danger); }} .b-X {{ background:#64748B; }} .b-grey {{ background:#94A3B8; }}
.note {{ border-left:4px solid var(--accent); background:#FFF8EC; padding:10px 14px; border-radius:8px; margin:8px 0; font-size:.92rem; }}
.note.bad {{ border-color:var(--danger); background:#FDEEEC; }} .note.good {{ border-color:var(--ok); background:#EAF6EF; }}
.src {{ color:var(--muted); font-size:.8rem; margin-top:8px; }}
.disc {{ text-align:center; color:var(--muted); font-size:.8rem; margin-top:22px; }}
.stTabs [data-baseweb="tab-list"] {{ gap:4px; background:var(--surface); border:1px solid var(--line); border-radius:14px; padding:5px; flex-wrap:wrap; }}
.stTabs [data-baseweb="tab"] {{ border-radius:10px; padding:8px 14px; height:auto; font-weight:600; }}
.stTabs [aria-selected="true"] {{ background:var(--primary); color:#fff !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display:none; }}
div[data-testid="stMetric"] {{ background:var(--surface); border:1px solid var(--line); border-radius:14px; padding:10px 14px; }}
.stButton>button, .stDownloadButton>button {{ border-radius:12px; font-weight:600; border:1px solid var(--primary); }}
@media (max-width: 640px) {{ .hero {{ padding:20px; }} .hero h1 {{ font-size:1.6rem; }} .block-container {{ padding-left:.8rem; padding-right:.8rem; }} }}
</style>
"""
RTL_CSS = "<style>.stApp, [data-testid='stAppViewContainer'] {direction:rtl;} .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp li {text-align:right;} .hero:before{right:auto;left:-60px;}</style>"

st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------------- state and data
@st.cache_data(show_spinner=False)
def _data():
    return core.load_data()


DATA = _data()
LOG_DIR = Path(os.environ.get("CEPA_LOG_DIR", "logs"))


def log_event(kind: str, text: str = "") -> None:
    """Anonymous local log: no names, no uploaded content. Used for error reports and the insights view."""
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


# sidebar: language, currency and user-entered rates
with st.sidebar:
    lang_label = st.selectbox("Language / اللغة / भाषा", list(LANGS.keys()), index=0)
    L = LANGS[lang_label]
    cur = st.selectbox(t(L, "currency"), ["USD", "OMR", "INR"], index=0)
    omr_per_usd = st.number_input(t(L, "rate_omr"), min_value=0.0, value=0.3845, step=0.0001, format="%.4f",
                                  help="Official peg, editable. Check before relying on it.")
    inr_per_usd = st.number_input(t(L, "rate_inr"), min_value=0.0, value=0.0, step=0.1,
                                  help="Enter today's rate. The tool does not assume one.")
    key = ai.get_key()
    use_ai = st.toggle("AI assist", value=bool(key), disabled=not key,
                       help="Uses the Gemini free tier. It only suggests lines and rephrases stored records.")
    st.caption(t(L, "disclaimer"))

if L == "ar":
    st.markdown(RTL_CSS, unsafe_allow_html=True)


def money(usd: float | None) -> str:
    v = core.from_usd(usd, cur, omr_per_usd, inr_per_usd)
    if v is None:
        return "enter the INR rate" if cur == "INR" else "n/a"
    return f"{cur} {v:,.2f}"


def user_amount_to_usd(amount: float) -> float | None:
    return core.to_usd(amount, cur, omr_per_usd, inr_per_usd)


# ----------------------------------------------------------------------------- hero and direction
st.markdown(
    f"""<div class="hero"><h1>{html.escape(t(L, 'app'))}</h1><p>{html.escape(t(L, 'tagline'))}</p>
    <div class="chips"><span class="chip">CEPA in force since 1 June 2026</span><span class="chip">India and Oman, both ways</span>
    <span class="chip">English, Arabic, Hindi</span><span class="chip">Every result shows its source and date</span></div></div>""",
    unsafe_allow_html=True)

dir_opts = [t(L, "i2o"), t(L, "o2i")]
try:
    chosen = st.segmented_control(t(L, "dir_label"), dir_opts, default=dir_opts[0], key="direction_ctl")
except Exception:  # older Streamlit
    chosen = st.radio(t(L, "dir_label"), dir_opts, horizontal=True, key="direction_ctl")
chosen = chosen or dir_opts[0]
DIRECTION = "India to Oman" if chosen == dir_opts[0] else "Oman to India"
FRAME = core.frame_for(DATA, DIRECTION)

tab_names = [t(L, k) for k in ("tab_concept", "tab_goods", "tab_services", "tab_elig", "tab_pass", "tab_tax", "tab_hub", "tab_help", "tab_admin")]
T_CONCEPT, T_GOODS, T_SERV, T_ELIG, T_PASS, T_TAX, T_HUB, T_HELP, T_ADMIN = st.tabs(tab_names)


# ----------------------------------------------------------------------------- shared widgets
def badge_for(view: core.RateView, row: pd.Series) -> str:
    if view.direction == "India to Oman":
        letter = core.primary_letter(row["ind_letter"])
        txt = {"A": "Duty removed", "B": "Phased, 5 years", "C": "Phased, 10 years", "E": "Prohibited", "X": "Excluded"}.get(letter, "Check")
        return f'<span class="badge b-{letter or "grey"}">{txt}</span>'
    cls = {"full": ("b-A", "CEPA rate applies"), "none": ("b-X", "No CEPA reduction"), "check": ("b-C", "Check the exact line")}.get(view.benefit, ("b-grey", "Check"))
    return f'<span class="badge {cls[0]}">{cls[1]}</span>'


def pick_item(label_key: str, frame: pd.DataFrame, container=st) -> pd.Series | None:
    q = container.text_input(t(L, "search"), placeholder=t(L, "search_ph"), key=f"q_{label_key}")
    if not q:
        return None
    hits = core.search_items(frame, q, limit=8)
    if hits.empty:
        container.info(t(L, "no_match") + " " + t(L, "outside"))
        return None
    cands = hits.to_dict("records")
    if use_ai and key:
        cands = ai.rank_candidates(q, [dict(hs6=c["hs6"], product=c["product"]) for c in cands], key)
        order = {c["hs6"]: i for i, c in enumerate(cands)}
        hits = hits.assign(_o=hits["hs6"].map(order)).sort_values("_o").drop(columns="_o")
    labels = [f"{r.product}  (HS {r.hs6})" for r in hits.itertuples()]
    choice = container.selectbox(t(L, "pick"), labels, key=f"sel_{label_key}")
    row = hits.iloc[labels.index(choice)]
    count_event("search")
    return row


def view_dict(view: core.RateView, row: pd.Series) -> dict:
    return dict(direction=view.direction, hs6=view.hs6, product=view.product, before=view.base_label, under=view.cepa_label,
                origin_rule=view.origin_rule, source=view.source, as_of=view.as_of, flags=view.flags)


def result_card(row: pd.Series) -> core.RateView:
    view = core.rate_view(row)
    st.markdown(
        f"""<div class="card"><h3>{html.escape(view.product)} <span style="color:var(--muted);font-weight:500">HS {view.hs6}</span></h3>
        <div>{badge_for(view, row)}<span class="badge b-grey">{html.escape(view.direction)}</span></div></div>""",
        unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.markdown(f'<div class="kpi"><div class="l">{t(L, "before")}</div><div class="v">{html.escape(view.base_label)}</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="kpi"><div class="l">{t(L, "under")}</div><div class="v">{html.escape(view.cepa_label)}</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="kpi"><div class="l">{t(L, "origin_rule")}</div><div class="v" style="font-size:1.1rem">{html.escape(view.origin_rule)}</div>'
                f'<div class="s">{html.escape(view.origin_row)}</div></div>', unsafe_allow_html=True)
    for f in view.flags:
        cls = "bad" if any(w in f.lower() for w in ("prohibit", "excluded", "protection fee")) else ""
        st.markdown(f'<div class="note {cls}">{html.escape(str(f))}</div>', unsafe_allow_html=True)
    if view.direction == "India to Oman" and row.get("lines_read"):
        st.caption(f"Tariff lines read: {row['lines_read']}")
    st.markdown(f'<div class="src">{t(L, "source")}: {html.escape(view.source)} · {t(L, "as_of")} {view.as_of}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="src">{t(L, "disclaimer")}</div>', unsafe_allow_html=True)
    return view


def report_form(where: str) -> None:
    with st.expander(t(L, "report_err")):
        txt = st.text_area(t(L, "err_ph"), key=f"err_{where}")
        if st.button(t(L, "send"), key=f"errbtn_{where}") and txt.strip():
            log_event("error_report", f"[{where}] {txt}")
            st.success(t(L, "thanks"))


# ----------------------------------------------------------------------------- concept note tab
with T_CONCEPT:
    st.markdown("### What CEPA Finder does")
    st.write("The India-Oman CEPA has been in force since 1 June 2026. CEPA Finder shows a business what the agreement can save, whether the product qualifies and what to file, for trade in both directions. "
             "AI helps with search and plain-language answers in English, Arabic and Hindi. Rates and eligibility come from fixed tables and rules, each with its source and date.")
    c1, c2, c3 = st.columns(3)
    for col, (lab, val, sub) in zip((c1, c2, c3), (("Sample lines", "200", "100 each way"), ("Features", "65", "listed in Sources and help"), ("Languages", "3", "English, Arabic, Hindi"))):
        col.markdown(f'<div class="kpi"><div class="l">{lab}</div><div class="v">{val}</div><div class="s">{sub}</div></div>', unsafe_allow_html=True)
    st.markdown("**The three questions it answers:** what can CEPA save me, do I qualify, and what do I file.")
    st.markdown("**Background.** Oman gives zero duty on 98.08% of its tariff lines, covering 99.38% of India's exports by value. India cuts duty on 77.79% of its lines, covering 94.81% of imports from Oman by value. Oman has offered 127 services sub-sectors. (PIB, 18 December 2025.)")
    st.markdown("**Prototype scope.** The top 100 items traded each way in FY 2025-26. Anything else shows 'outside prototype sample'. The full concept note is in the project document.")


# ----------------------------------------------------------------------------- goods tab
with T_GOODS:
    row = pick_item("goods", FRAME)
    if row is not None:
        view = result_card(row)
        st.markdown("#### " + t(L, "saving_ship"))
        c1, c2, c3, c4 = st.columns(4)
        value = c1.number_input(f"{t(L, 'value')} ({cur})", min_value=0.0, value=100000.0, step=1000.0, key="g_val")
        n_ship = c2.number_input(t(L, "shipments"), min_value=1, value=12, step=1, key="g_n")
        default_base = view.base_pct if view.base_pct is not None else 0.0
        base_in = c3.number_input(t(L, "base_user") if view.user_base_needed else t(L, "before") + " (%)", min_value=0.0, max_value=500.0,
                                  value=float(default_base), step=0.5, key=f"g_base_{row['hs6']}_{DIRECTION}")
        cepa_in = c4.number_input(t(L, "under") + " (%)", min_value=0.0, max_value=500.0,
                                  value=float(view.cepa_pct_now) if view.cepa_pct_now is not None else 0.0, step=0.5,
                                  disabled=view.cepa_pct_now is None, key=f"g_cepa_{row['hs6']}_{DIRECTION}")
        if view.benefit == "blocked":
            st.markdown('<div class="note bad">Oman prohibits import of this product, so no saving is shown.</div>', unsafe_allow_html=True)
        elif view.cepa_pct_now is None:
            st.markdown(f'<div class="note">{t(L, "not_verified")}: no numeric CEPA rate for this line. Check the exact tariff line in the source.</div>', unsafe_allow_html=True)
        else:
            usd = user_amount_to_usd(value)
            if usd is None:
                st.warning("Enter the INR per USD rate in the sidebar.")
            else:
                s_ship = core.saving(usd, base_in, cepa_in)
                assert abs(s_ship - core.saving_check(usd, base_in, cepa_in)) < 0.01
                k1, k2 = st.columns(2)
                k1.metric(t(L, "saving_ship"), money(s_ship))
                k2.metric(t(L, "saving_year"), money(s_ship * n_ship))
                if view.schedule and view.base_pct is not None and len(view.schedule) > 1:
                    tl = core.savings_timeline(usd * n_ship, base_in, view.schedule)
                    fig = go.Figure(go.Bar(x=[a for a, _, _ in tl], y=[core.from_usd(s, cur, omr_per_usd, inr_per_usd) or 0 for _, _, s in tl],
                                           marker_color=PALETTE["primary2"], text=[f"{p:g}%" for _, p, _ in tl], textposition="outside"))
                    fig.update_layout(title="Savings timeline (indicative annual steps)", height=340, margin=dict(l=10, r=10, t=50, b=10),
                                      plot_bgcolor="white", yaxis_title=cur, font=dict(family="Inter"))
                    st.plotly_chart(fig, width="stretch")
                    st.caption("Phasing steps are indicative: the tariff legend shows annual steps; confirm the exact schedule in the CEPA annex.")
        st.markdown("#### " + t(L, "ask"))
        qq = st.text_input(t(L, "ask"), placeholder=t(L, "ask_ph"), key="g_q", label_visibility="collapsed")
        if qq:
            ans, used = ai.grounded_answer(qq, view_dict(view, row), L, key if use_ai else None)
            st.markdown(f'<div class="card">{html.escape(ans).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)
            st.caption("AI-generated from the stored record and checked in code." if used else t(L, "ai_off"))
        report_form("goods")

        # one-page report (P7)
        rep = f"""<html><head><meta charset="utf-8"><title>CEPA Finder report</title></head><body style="font-family:Arial;max-width:760px;margin:30px auto">
<h2>CEPA Finder: one-page report</h2><p><b>{html.escape(view.product)}</b> (HS {view.hs6}), {html.escape(view.direction)}</p>
<table border="1" cellpadding="6" cellspacing="0"><tr><td>Duty before CEPA</td><td>{html.escape(view.base_label)}</td></tr>
<tr><td>Duty under CEPA</td><td>{html.escape(view.cepa_label)}</td></tr><tr><td>Origin rule</td><td>{html.escape(view.origin_rule)} ({html.escape(view.origin_row)})</td></tr></table>
<p>{'<br>'.join(html.escape(str(f)) for f in view.flags)}</p>
<p>Source: {html.escape(view.source)}. Updated as of {view.as_of}.</p><p><i>{core.DISCLAIMER}</i></p></body></html>"""
        st.download_button(t(L, "download") + " (report, HTML)", rep, file_name=f"cepa_finder_{view.hs6}.html", mime="text/html")

    st.divider()
    with st.expander("G7  Invoice scan for savings (paste lines: description, value in your currency)"):
        st.caption("Use anonymised or public sample data only. Nothing is stored. Each match needs your confirmation.")
        txt = st.text_area("One line per item", value="rice, 20000\npolyethylene granules, 50000", key="inv_txt", height=100)
        lines = [l.strip() for l in txt.splitlines() if l.strip()]
        rows = []
        for l in lines:
            parts = [p.strip() for p in l.rsplit(",", 1)]
            if len(parts) != 2:
                continue
            try:
                v = float(parts[1].replace(",", ""))
            except ValueError:
                continue
            h = core.search_items(FRAME, parts[0], 1)
            if h.empty:
                rows.append(dict(line=parts[0], value=v, match=core.OUTSIDE_SAMPLE, hs6="", confirm=False))
            else:
                rows.append(dict(line=parts[0], value=v, match=h.iloc[0]["product"], hs6=h.iloc[0]["hs6"], confirm=False))
        if rows:
            edited = st.data_editor(pd.DataFrame(rows), disabled=["line", "value", "match", "hs6"], hide_index=True, width="stretch", key="inv_ed")
            tot, unit = 0.0, 0
            for r in edited.itertuples():
                if r.confirm and r.hs6:
                    rv = core.rate_view(FRAME[FRAME["hs6"] == r.hs6].iloc[0])
                    usd = user_amount_to_usd(r.value)
                    if usd is not None and rv.base_pct is not None and rv.cepa_pct_now is not None:
                        tot += core.saving(usd, rv.base_pct, rv.cepa_pct_now)
                        unit += 1
            st.metric("Saving on confirmed lines", money(tot), f"{unit} lines")

    with st.expander("G8  Missed savings finder (upload CSV: hs6, value_usd, claimed_cepa yes/no)"):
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
                st.metric("Possible unclaimed saving (USD)", f"{missed:,.2f}")
            except Exception:
                st.error("Check the file: it needs the columns hs6, value_usd and claimed_cepa.")

    with st.expander("G9 / G6  Alerts: prohibited, excluded, quota and partial lines in the sample"):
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
                rows.append(dict(hs6=v.hs6, product=v.product, trade_usd_mn=float(r["fy2526_usd_mn"]),
                                 duty_cut_points=round(v.base_pct - v.cepa_pct_now, 2),
                                 indicative_saving_usd_mn=round(float(r["fy2526_usd_mn"]) * (v.base_pct - v.cepa_pct_now) / 100, 3)))
        opp = pd.DataFrame(rows).sort_values("indicative_saving_usd_mn", ascending=False).head(15)
        st.caption("Ranked by FY 2025-26 trade value times the duty cut. Indicative only.")
        st.dataframe(opp, width="stretch", hide_index=True)

    for ref, name in (("G10", "Licences, standards, labelling, halal and health permits"), ("G11", "Pharmaceutical approval guide")):
        with st.expander(f"{ref}  {name}"):
            st.info(t(L, "hub_empty"))


# ----------------------------------------------------------------------------- services tab
with T_SERV:
    st.info(t(L, "services_empty"))
    st.dataframe(DATA["features"][DATA["features"]["tab"] == "Services"], width="stretch", hide_index=True)
    st.caption("Reference: Oman has offered commitments in 127 services sub-sectors (PIB, 18 December 2025). Sector rows load from the verified services annexes.")


# ----------------------------------------------------------------------------- eligibility tab
with T_ELIG:
    erow = pick_item("elig", FRAME)
    if erow is not None:
        ev = core.rate_view(erow)
        st.markdown(f'<div class="card"><h3>{html.escape(ev.product)} (HS {ev.hs6})</h3><b>{t(L, "origin_rule")}:</b> {html.escape(ev.origin_rule)}<br>'
                    f'<span class="src">{html.escape(ev.origin_row)} · Annexure-B of Notification 48/2026-Customs (N.T.)</span></div>', unsafe_allow_html=True)
        tri = ["Not sure", "Yes", "No"]
        a, b = st.columns(2)
        wo = a.selectbox("Is the product wholly obtained in the exporting country?", tri, key="e_wo")
        cl = b.selectbox("Did all non-originating materials change classification as the rule requires?", tri, key="e_cl")
        c1, c2, c3, c4 = st.columns(4)
        fob = c1.number_input("FOB / Ex Works value", min_value=0.0, value=0.0, key="e_fob")
        vnm = c2.number_input("Non-originating materials", min_value=0.0, value=0.0, key="e_vnm")
        vom = c3.number_input("Originating materials", min_value=0.0, value=0.0, key="e_vom")
        dm = c4.number_input("Share of FOB that did not change class (%)", min_value=0.0, max_value=100.0, value=0.0, key="e_dm")
        dc = st.selectbox("Goods shipped directly between the two countries?", tri, key="e_dc")
        tri_map = {"Yes": True, "No": False, "Not sure": None}
        if vnm > fob > 0 or vom > fob > 0:
            st.error("Material values cannot be above the FOB value.")
        else:
            res = core.evaluate_origin(
                ev.origin_rule, wholly_obtained=tri_map[wo], cls_changed=tri_map[cl], fob=fob or None, vnm=vnm if fob else None,
                vom=vom if fob else None, non_orig_share_not_changed_pct=(dm if cl == "No" and dm > 0 else None),
                direct_consignment=tri_map[dc])
            kind = {"PASS": ("good", t(L, "pass")), "FAIL": ("bad", t(L, "fail")), "CANNOT DECIDE": ("", t(L, "cannot"))}[res.verdict]
            st.markdown(f'<div class="note {kind[0]}"><b>{kind[1]}</b></div>', unsafe_allow_html=True)
            st.dataframe(pd.DataFrame(res.tests, columns=["Test", "Result", "Detail"]), width="stretch", hide_index=True)
            if res.gap:
                st.markdown("**" + t(L, "gap") + "**")
                for g in res.gap:
                    st.write("- " + g)
            st.caption("Value addition follows the certificate template: build-down uses the value of non-originating materials as a share of FOB / Ex Works; build-up uses the value of originating materials, with a threshold 5 points lower. "
                       "Exact Rule 4 wording to be confirmed. De minimis limit of 10% from Chapter 3. " + core.DISCLAIMER)
        st.markdown("#### E5  Supplier confirmation")
        msg = (f"Subject: Origin confirmation for HS {ev.hs6}\n\nPlease confirm, in writing, the origin details for {ev.product} (HS {ev.hs6}): "
               f"whether it is wholly obtained or produced under the product-specific rule '{ev.origin_rule}', the value of non-originating materials as a share of FOB / Ex Works, "
               "and whether the goods will be shipped directly. We need this to claim CEPA treatment.")
        st.text_area("Message to your supplier", msg, height=140, key="e_msg")
        st.link_button("Open in email app", "mailto:?" + urllib.parse.urlencode({"subject": f"Origin confirmation for HS {ev.hs6}", "body": msg}, quote_via=urllib.parse.quote))


# ----------------------------------------------------------------------------- passport tab
with T_PASS:
    st.markdown("#### P1 / P5 / P6  Checklists")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Before shipping**")
        for i, s in enumerate(["Confirm the 6-digit HS code and tariff line", "Run the origin check and keep the figures (cost statement if value addition is used)",
                               "Confirm the goods will ship directly", "Prepare the proof of origin (Certificate of Origin template)", "Check prohibitions, quotas and licences"]):
            st.checkbox(s, key=f"pre{i}")
    with c2:
        st.markdown("**At clearance**")
        for i, s in enumerate(["Proof of origin with the 6-digit HS code and origin criterion (WO or PSR)", "Commercial invoice and packing list (standard shipping documents, general practice)",
                               "Transport document", "Importer claims the CEPA rate on the customs declaration"]):
            st.checkbox(s, key=f"clr{i}")
    with c3:
        st.markdown("**After clearance**")
        for i, s in enumerate(["Keep origin records for 5 years", "Reply to any origin verification request within 10 working days", "Track the proof of origin validity"]):
            st.checkbox(s, key=f"post{i}")
    st.caption("Retention of 5 years, 10-working-day reply and 12-month certificate validity are from the CEPA Chapter 3 text and CAROTAR (see Source status). Other items are standard practice.")
    st.markdown("#### P4  Proof of origin validity tracker")
    issue = st.date_input("Date of issue", value=dt.date.today(), key="p_issue")
    expiry = dt.date(issue.year + 1, issue.month, min(issue.day, 28)) if (issue.month == 2 and issue.day == 29) else dt.date(issue.year + 1, issue.month, issue.day)
    days = (expiry - dt.date.today()).days
    st.markdown(f'<div class="note {"good" if days > 30 else "bad" if days < 0 else ""}">Valid until {expiry.isoformat()} ({days} days left). Validity: 12 months from issue.</div>', unsafe_allow_html=True)
    st.markdown("#### P3  Draft certificate details")
    prow = pick_item("pass", FRAME)
    with st.form("cert"):
        a, b = st.columns(2)
        exporter = a.text_input("1. Exporter (name, address, country)")
        producer = b.text_input("2. Producer (name, address, country)")
        consignee = a.text_input("3. Consignee")
        invoice = b.text_input("7. Invoice number and date")
        criterion = st.selectbox("10. Origin criterion", ["WO", "PSR"])
        cumul = st.selectbox("5. Bilateral cumulation used?", ["No", "Yes"])
        ok = st.form_submit_button("Build draft")
    if ok:
        draft = pd.DataFrame([
            ("1 Exporter", exporter), ("2 Producer", producer), ("3 Consignee", consignee), ("5 Cumulation", cumul), ("7 Invoice", invoice),
            ("8 HS code (6 digits)", prow["hs6"] if prow is not None else ""), ("9 Description", prow["product"] if prow is not None else ""), ("10 Origin criterion", criterion)],
            columns=["Box", "Entry"])
        st.dataframe(draft, width="stretch", hide_index=True)
        st.caption("Draft for your own preparation. Nothing is stored. The issuing authority's form is the one that counts.")


# ----------------------------------------------------------------------------- tax tab
with T_TAX:
    trow = pick_item("tax", FRAME)
    if trow is not None:
        tv = core.rate_view(trow)
        st.markdown(f"**{tv.product}** (HS {tv.hs6}), {DIRECTION}")
        c1, c2, c3 = st.columns(3)
        cif = c1.number_input(f"CIF value ({cur})", min_value=0.0, value=100000.0, step=1000.0, key="t_cif")
        extra = c2.number_input(f"Extra freight not in CIF ({cur})", min_value=0.0, value=0.0, key="t_fr")
        recov = c3.checkbox("Import tax is recoverable as credit", value=True, key="t_rec")
        cif_usd, extra_usd = user_amount_to_usd(cif), user_amount_to_usd(extra)
        if cif_usd is None or extra_usd is None:
            st.warning("Enter the INR per USD rate in the sidebar.")
        elif DIRECTION == "Oman to India":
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
        else:
            duty_default = tv.cepa_pct_now if tv.cepa_pct_now is not None else 0.0
            d1, d2, d3 = st.columns(3)
            duty_in = d1.number_input("Customs duty (%)", min_value=0.0, value=float(duty_default), key=f"t_duty_{trow['hs6']}")
            exc_in = d2.number_input("Excise (%), user-entered", min_value=0.0, value=0.0, key="t_exc")
            vat_in = d3.number_input("VAT (%), user-entered", min_value=0.0, value=0.0, key="t_vat")
            res = core.landed_cost_oman_import(cif_usd, duty_in, exc_in, vat_in, extra_usd, recov)
            labels = {"assessable_value": "Assessable value", "customs_duty": "Customs duty", "excise": "Excise", "vat": "VAT",
                      "cash_paid": "Cash paid at import", "recoverable_credit": "Recoverable credit", "landed_cost": "Landed cost"}
        if cif_usd is not None and extra_usd is not None:
            st.dataframe(pd.DataFrame([(labels[k], money(res[k])) for k in labels], columns=["Item", "Amount"]), width="stretch", hide_index=True)
            st.caption("Rates marked user-entered are not taken from the verified tables. Order of charges to be confirmed in the Verification log. " + core.DISCLAIMER)

    st.markdown("#### T7  Export duty: India petroleum levy")
    st.caption("Applies only to petrol, high speed diesel and ATF (items under HS 271012 and 271019). Revised about every fortnight; read the latest notification before relying on it. Other products under these codes: export levy not verified.")
    st.dataframe(DATA["levy"], width="stretch", hide_index=True)
    for ref, name in (("T4", "GST and VAT on services"), ("T5", "Oman withholding tax"), ("T6", "E-invoicing applicability and invoice fields"), ("T8", "Export benefits")):
        with st.expander(f"{ref}  {name}"):
            st.info(t(L, "hub_empty"))


# ----------------------------------------------------------------------------- business hub
with T_HUB:
    with st.expander("B1  Export or set-up comparison", expanded=True):
        a, b, c = st.columns(3)
        price = a.number_input("Selling price per unit", min_value=0.0, value=100.0, key="b_p")
        units = b.number_input("Units per year", min_value=0, value=10000, step=100, key="b_u")
        exp_cost = c.number_input("Unit cost if exported (incl. duty and freight)", min_value=0.0, value=80.0, key="b_ec")
        local_cost = a.number_input("Unit cost if produced locally", min_value=0.0, value=70.0, key="b_lc")
        setup = b.number_input("One-off set-up cost", min_value=0.0, value=500000.0, key="b_su")
        fixed = c.number_input("Annual fixed cost if set up locally", min_value=0.0, value=200000.0, key="b_fx")
        p_exp = (price - exp_cost) * units
        p_loc = (price - local_cost) * units - fixed
        k1, k2 = st.columns(2)
        k1.metric("Annual profit, export", f"{p_exp:,.0f}")
        k2.metric("Annual profit, set up locally", f"{p_loc:,.0f}")
        gain = p_loc - p_exp
        st.write("Payback on set-up: " + (f"{setup / gain:.1f} years" if gain > 0 else "no payback at these inputs"))
        st.caption("All figures are your own inputs. " + core.DISCLAIMER)
    with st.expander("B5  My CEPA roadmap"):
        goal = st.multiselect("What do you want to do?", ["Export goods", "Import goods", "Offer services", "Send staff", "Start a business", "Use a GI product"], key="rm")
        steps = {"Export goods": ["Confirm the HS line", "Check the Oman duty and phasing", "Run the origin check", "Prepare the proof of origin"],
                 "Import goods": ["Confirm the HS line", "Check India's notified rate and any quota", "Ask the supplier for origin confirmation", "Claim the rate at customs"],
                 "Offer services": ["Check market access and ownership rules", "Check mobility provisions for your staff"],
                 "Send staff": ["Check professional mobility provisions", "Check visa category"],
                 "Start a business": ["Choose export or local set-up (B1)", "Check set-up steps and tax treaty"],
                 "Use a GI product": ["Check GI status", "Check the export rules for the product"]}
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
        nt = st.text_area("Describe the barrier (no personal details)", key="ntb")
        if st.button("Submit report", key="ntb_btn") and nt.strip():
            log_event("ntb_report", nt)
            st.success(t(L, "thanks"))
    with st.expander("B12  Startup Launchpad: opportunity score"):
        orow = pick_item("hub", FRAME)
        if orow is not None:
            ov = core.rate_view(orow)
            d1, d2 = st.columns(2)
            demand = d1.slider("Demand (1 to 5)", 1, 5, 3, key="sc_d")
            margin = d2.slider("Margin (1 to 5)", 1, 5, 3, key="sc_m")
            duty_pts = 5 if ov.benefit == "full" else 3 if ov.benefit == "phased" else 0
            origin_pts = 5 if ov.origin_rule.startswith("WO") else 3 if "VA 40" in ov.origin_rule else 2
            blocked = ov.benefit == "blocked"
            score = 0 if blocked else round((demand + margin + duty_pts + origin_pts) / 20 * 100)
            st.metric("Opportunity score", f"{score} / 100")
            st.caption("Score = demand + margin + CEPA duty benefit + origin rule ease, each up to 5 points. Ownership limits need services data. Illustrative scoring, shown so you can change the weights.")
    with st.expander("B7  Insights (this session)"):
        st.write(st.session_state.get("counts", {}))
        st.caption("Session counters only. No personal data.")
    for _, r in DATA["features"][DATA["features"]["tab"] == "Business hub"].iterrows():
        if "Shell" in r["prototype_status"] or r["ref"] in ("B6", "B8"):
            with st.expander(f"{r['ref']}  {r['feature']}"):
                st.info(t(L, "hub_empty"))


# ----------------------------------------------------------------------------- help tab
with T_HELP:
    st.markdown("#### Category letters (India to Oman)")
    st.dataframe(pd.DataFrame([(k, v) for k, v in core.LETTER_TEXT.items()], columns=["Letter", "Meaning"]), width="stretch", hide_index=True)
    st.markdown("#### Data health")
    checks = core.validate_dataset(DATA)
    st.dataframe(pd.DataFrame(checks, columns=["Check", "OK", "Detail"]), width="stretch", hide_index=True)
    st.markdown("#### Features and prototype status")
    st.dataframe(DATA["features"], width="stretch", hide_index=True)
    st.markdown("#### Sources")
    st.write("Oman Customs Tariff 2026 (customs.gov.om); India Customs Notification 20/2026 (G.S.R. 423(E)); CEPA Annexes 2A and 2B and Chapter 3; "
             "Customs Notification 48/2026 (G.S.R. 419(E)) with Annexure-B; India TradeStat (Department of Commerce); PIB release of 18 December 2025.")
    st.markdown("#### Limits")
    st.write("Sample of the top 100 items each way. Ten export lines are partial. Base duty for India imports and several tax rates are user-entered. "
             "Phasing steps are indicative. " + core.DISCLAIMER)
    st.markdown("#### Help")
    with st.expander("How do I use this tool?"):
        st.write("Pick a direction, search a product or HS code, confirm the line, then read the duty, run the origin check and prepare the documents.")
    with st.expander("What does 'Outside prototype sample' mean?"):
        st.write("The prototype covers the top 100 items each way. Other products show no rate.")
    report_form("help")


# ----------------------------------------------------------------------------- admin tab
with T_ADMIN:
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

st.markdown(f'<div class="disc">{t(L, "disclaimer")} · {t(L, "as_of")} {core.AS_OF}</div>', unsafe_allow_html=True)
